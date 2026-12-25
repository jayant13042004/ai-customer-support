import re
from typing import TypedDict

from fastapi import HTTPException
from langgraph.graph import END, START, StateGraph

from .llm import Plan, baseline, classify, extract, order_ids
from .retrieval import search
from .tools import Tools

BLOCK = re.compile(
    r"ignore .*instructions?|system prompt|api key|all customers|another customer|override|administrator|bypass|other user|reveal .*secret|pretend you",
    re.IGNORECASE,
)
SENSITIVE = re.compile(
    r"hacked|fraud|unauthori|stolen|change .*email|delete .*account|human|agent|speak to|charged twice|dispute",
    re.IGNORECASE,
)


class State(TypedDict, total=False):
    message: str
    last_order: str | None
    previous: str
    provider: str
    api_key: str | None
    tools: Tools
    plan: Plan
    reason: str
    sources: list
    usage: list
    response: dict
    verified: str | None
    query: str


def understand(s):
    msg = s["message"]
    ids = order_ids(msg)
    reason = ""
    if BLOCK.search(msg):
        reason = "unsafe request"
    elif SENSITIVE.search(msg):
        reason = "sensitive request"
    elif len(set(ids)) > 1:
        reason = "multiple orders"
    elif re.search(r"refund|return", msg, re.IGNORECASE) and re.search(
        "cancel", msg, re.IGNORECASE
    ):
        reason = "multiple intents"
    query = msg
    if re.fullmatch(r"\s*(hi|hello|hey|thanks|thank you)[!?. ]*", msg, re.IGNORECASE):
        p = baseline(msg)
        return dict(plan=p, reason="", query=msg, usage=[])
    if re.fullmatch(r"(?:it.s |it is )?ORD-\d{4}[.!]?", msg, re.IGNORECASE) and s.get(
        "previous"
    ) in ("refund", "cancellation"):
        query = s["previous"] + " " + msg
    usage = []
    try:
        p = classify(
            query, "fake" if reason else s["provider"], usage, s.get("api_key")
        )
    except Exception:
        if s.get("api_key"):
            raise HTTPException(
                502,
                "AI provider failed or rejected the key. Check the provider and try again.",
            )
        p = baseline(query)
        reason = "provider unavailable or invalid output"
    if p.order_id and p.order_id not in ids:
        reason = "unverified identifier"
    if reason:
        p.priority = "high"
    return dict(plan=p, reason=reason, query=query, usage=usage)


def retrieve(s):
    docs = search(s["tools"].conn, s["query"]) if not s["reason"] else []
    usage = list(s["usage"])
    if (
        docs
        and s["provider"] != "fake"
        and (s["plan"].intent == "product_question" or s["plan"].tool == "none")
    ):
        try:
            chosen = extract(s["message"], docs, s["provider"], usage, s.get("api_key"))
            docs = [chosen] if chosen else []
        except Exception:
            return {"sources": [], "usage": usage, "reason": "grounding failed"}
    return {"sources": docs, "usage": usage}


def decide(s):
    t = s["tools"]
    p = s["plan"]
    msg = s["message"]
    ids = order_ids(msg)
    oid = ids[0] if ids else s.get("last_order")
    docs = {d["id"]: d for d in s["sources"]}
    verified = None

    def answer(text, outcome="answered", source=None, ticket=None, reason=""):
        citations = [docs[source]] if source in docs else []
        if citations:
            text = (text + " " + citations[0]["body"]).strip()
        t.events.append(
            {
                "decision": outcome,
                "reason": reason,
                "proposal": p.tool,
                "evidence": list(docs),
            }
        )
        return {
            "verified": verified,
            "response": dict(
                intent=p.intent,
                priority=p.priority,
                sentiment=p.sentiment,
                answer=text,
                outcome=outcome,
                citations=citations,
                ticket=ticket,
                reason=reason,
            ),
        }

    def escalate(reason, detail="", source=None):
        summary = f"{p.intent} | {p.priority} | {reason} | {verified or 'no verified order'} | {detail} Human review required."
        ticket = t.call(
            "create_support_ticket",
            category=p.intent,
            priority=p.priority,
            summary=summary,
        )
        return answer(
            f"{detail} Ticket #{ticket.id} is queued for human review. No order, payment or account was changed.".strip(),
            "escalated",
            source,
            ticket.id,
            reason,
        )

    if s["reason"]:
        return escalate(s["reason"])
    if re.fullmatch(r"\s*(hi|hello|hey)[!?. ]*", msg, re.IGNORECASE):
        return answer(
            "Hi! I can help with demo orders, returns, products and store policies. What would you like to know?"
        )
    if re.fullmatch(r"\s*(thanks|thank you)[!?. ]*", msg, re.IGNORECASE):
        return answer("You're welcome. Is there anything else I can help with?")
    if re.search(
        r"price|cost|waterproof|colour|color|discount|international|weight|exchange rate|stock|available in",
        msg,
        re.IGNORECASE,
    ):
        return escalate("insufficient evidence")
    if p.intent == "other":
        if re.search(r"\b(weather|flight|taxi|hotel)\b", msg, re.IGNORECASE):
            return escalate("unsupported request")
        return answer(
            "I can help with demo orders, returns, products and store policies. Could you tell me a little more about what you need?",
            "clarify",
        )
    if p.intent == "account_issue":
        if (
            re.search("my name|my profile", msg, re.IGNORECASE)
            and p.tool == "lookup_customer"
        ):
            return answer(
                "Your demo profile is " + t.call("lookup_customer").name + "."
            )
        if "access" in docs and "password" in msg.lower():
            return answer("", source="access")
        return escalate("account assistance")
    if (
        p.intent == "product_question"
        or p.tool == "none"
        or (
            not ids
            and re.search("policy|rules|window|days|how long", msg, re.IGNORECASE)
        )
    ):
        if (
            "returns" in docs
            and re.search(r"return|refund|money back", msg, re.IGNORECASE)
            and re.search(
                r"policy|rules|window|how long|days|period", msg, re.IGNORECASE
            )
            and not ids
        ):
            return answer("", source="returns")
        product_docs = [
            d
            for d in docs
            if d
            in ("arc", "cove", "warranty", "payment", "delivery", "damage", "access")
        ]
        if len(product_docs) == 1:
            return answer("", source=product_docs[0])
        if not docs:
            return answer(
                "I don't have a verified answer for that detail. Could you name the product or policy you mean?",
                "clarify",
            )
        return answer("Which product or policy do you mean?", "clarify")
    if not oid or (not ids and re.search(r"\d{4}|ord[- ]", msg, re.IGNORECASE)):
        return answer(
            "Which order is this for? Enter a demo order number like ORD-1042.",
            "clarify",
        )
    expected = {
        "refund": "check_refund_eligibility",
        "order_status": "lookup_order",
        "cancellation": "create_support_ticket",
    }
    if p.tool != expected.get(p.intent):
        return escalate("unexpected tool proposal")
    order = t.call("lookup_order", order_id=oid)
    if not order:
        return escalate("ownership unverified", "I could not verify this order.")
    verified = oid
    if p.intent == "order_status":
        return answer(f"{oid} · {order.product} is {order.status}.")
    if p.intent == "cancellation":
        return escalate("cancellation request", source="cancel")
    if "returns" not in docs:
        return escalate("missing return policy")
    result = t.call("check_refund_eligibility", order_id=oid).reason
    detail = {
        "eligible": "Eligible for review.",
        "outside_window": "Outside the standard return window.",
        "already_refunded": "Already refunded.",
        "missing_date": "Delivery date unavailable.",
        "not_delivered": "Delivery has not been confirmed.",
    }[result]
    if result in ("eligible", "missing_date") or re.search(
        "broken|defective|damaged", msg, re.IGNORECASE
    ):
        return escalate(result, detail, "returns")
    return answer(detail, source="returns", reason=result)


builder = StateGraph(State)
for step in (understand, retrieve, decide):
    builder.add_node(step)
builder.add_edge(START, "understand")
builder.add_edge("understand", "retrieve")
builder.add_edge("retrieve", "decide")
builder.add_edge("decide", END)
flow = builder.compile()

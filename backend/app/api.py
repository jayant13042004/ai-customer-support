import hashlib
import json
import re
import secrets
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import Field, SecretStr

from .db import cfg, engine, one, rows, run
from .tools import Strict, Tools
from .workflow import flow

api = APIRouter(prefix="/api/v1")


def admin(authorization: str = Header("")):
    secret = cfg.admin_token.get_secret_value()
    if len(secret) < 16 or not secrets.compare_digest(
        authorization.encode(), ("Bearer " + secret).encode()
    ):
        raise HTTPException(403, "Admin access required")


ops = APIRouter(prefix="/api/v1/admin", dependencies=[Depends(admin)])


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def session(authorization: str = Header("")):
    with engine.connect() as c:
        value = one(
            c,
            "select id,customer from sessions where token_hash=:h and expires>now()",
            h=digest(authorization.removeprefix("Bearer ")),
        )
        if not value:
            raise HTTPException(401, "Start a new demo session")
        return value


limits = defaultdict(deque)
lock = Lock()


def throttle(request: Request):
    now = time.monotonic()
    with lock:
        bucket = limits[request.client.host]
        while bucket and bucket[0] < now - 60:
            bucket.popleft()
        if len(bucket) >= 30:
            raise HTTPException(429, "Please wait a minute before retrying")
        bucket.append(now)


@api.post("/sessions/demo", dependencies=[Depends(throttle)])
def new_session():
    token = secrets.token_urlsafe(32)
    with engine.begin() as c:
        run(
            c,
            "insert into sessions(id,token_hash,customer) values(:i,:h,1)",
            i=uuid4(),
            h=digest(token),
        )
    return {"token": token, "customer": "Sam Demo", "provider": cfg.provider}


class Chat(Strict):
    message: str = Field(min_length=1, max_length=1200)
    conversation: UUID
    request_id: UUID
    provider: Literal["fake", "gemini", "groq"] | None = None
    api_key: SecretStr | None = Field(
        default=None, repr=False, min_length=15, max_length=200
    )


def owned(c, s, cid, locked=False):
    row = one(
        c,
        "select * from conversations where id=:cid and session_id=:sid"
        + (" for update" if locked else ""),
        cid=cid,
        sid=s["id"],
    )
    if not row:
        raise HTTPException(404, "Conversation unavailable")
    return row


@api.post("/conversations")
def create(s=Depends(session)):
    cid = uuid4()
    with engine.begin() as c:
        run(
            c,
            "insert into conversations(id,session_id) values(:cid,:sid)",
            cid=cid,
            sid=s["id"],
        )
    return {"id": cid}


@api.post("/chat", dependencies=[Depends(throttle)])
def chat(body: Chat, s=Depends(session)):
    msg = body.message
    if (
        body.provider in ("gemini", "groq")
        and body.api_key is None
        and cfg.provider == "fake"
    ):
        raise HTTPException(422, "Enter an API key for the selected provider")
    if re.search(
        r"[\x00]|@|(?:\d[ -]?){10}|(?:password|api.key|token|otp)\s*(?:is|:|=)\s*\S",
        msg,
        re.IGNORECASE,
    ):
        raise HTTPException(
            422, "Remove private information and use fictional data only"
        )
    cid = body.conversation
    args = dict(cid=cid, rid=body.request_id)
    start = time.monotonic()
    with engine.begin() as c:
        conv = owned(c, s, cid, True)
        prior = one(
            c,
            "select body,response from messages where conversation=:cid and request=:rid",
            **args,
        )
        if prior:
            if prior["body"] != msg:
                raise HTTPException(409, "Request ID already used")
            return prior["response"]
        events = []
        result = flow.invoke(
            dict(
                message=msg,
                last_order=conv["last_order"],
                previous=conv["summary"].split(" | ")[0],
                provider=body.provider or cfg.provider,
                api_key=body.api_key.get_secret_value() if body.api_key else None,
                tools=Tools(c, s["customer"], cid, events),
            ),
            {"recursion_limit": 6},
        )
        answer = result["response"]
        answer["elapsed_ms"] = round((time.monotonic() - start) * 1000)
        summary = " | ".join(
            [answer["intent"], answer["priority"], answer["outcome"], answer["reason"]]
        )
        run(
            c,
            "update conversations set summary=:summary,outcome=:o,last_order=:oid where id=:cid",
            cid=cid,
            summary=summary,
            o=answer["outcome"],
            oid=result["verified"]
            or (conv["last_order"] if answer["outcome"] == "answered" else None),
        )
        run(
            c,
            "insert into messages(conversation,request,body,response) values(:cid,:rid,:m,cast(:a as jsonb))",
            **args,
            m=msg,
            a=json.dumps(answer),
        )
        for event in events:
            run(
                c,
                "insert into audit_events(conversation,request,event) values(:cid,:rid,cast(:e as jsonb))",
                **args,
                e=json.dumps(event),
            )
        for u in result["usage"]:
            run(
                c,
                "insert into llm_usage(conversation,request,provider,model,elapsed_ms,tokens) values(:cid,:rid,:provider,:model,:elapsed_ms,cast(:tokens as jsonb))",
                **args,
                **{**u, "tokens": json.dumps(u["tokens"])},
            )
        return answer


@api.get("/conversations")
def history(s=Depends(session)):
    with engine.connect() as c:
        return rows(
            c,
            "select id,summary,created from conversations where session_id=:sid order by created desc limit 50",
            sid=s["id"],
        )


@api.get("/conversations/{cid}")
def messages(cid: UUID, s=Depends(session)):
    with engine.connect() as c:
        owned(c, s, cid)
        return rows(
            c,
            "select body,response from messages where conversation=:cid order by id",
            cid=cid,
        )


@api.get("/tickets/{tid}")
def ticket(tid: int, s=Depends(session)):
    with engine.connect() as c:
        result = one(
            c,
            "select t.* from tickets t join conversations c on c.id=t.conversation where t.id=:tid and c.session_id=:sid",
            tid=tid,
            sid=s["id"],
        )
        if not result:
            raise HTTPException(404, "Ticket unavailable")
        return result


@ops.get("/tickets")
def queue():
    with engine.connect() as c:
        return rows(c, "select * from tickets order by id desc limit 100")


class Update(Strict):
    status: Literal["open", "reviewing", "closed"]


@ops.patch("/tickets/{tid}")
def update(tid: int, body: Update):
    with engine.begin() as c:
        r = one(
            c,
            "update tickets set status=:s where id=:i returning *",
            s=body.status,
            i=tid,
        )
        if not r:
            raise HTTPException(404, "Ticket unavailable")
        run(
            c,
            "insert into audit_events(conversation,event) values(:cid,cast(:e as jsonb))",
            cid=r["conversation"],
            e=json.dumps({"ticket": tid, "status": body.status}),
        )
        return r


@ops.get("/audit")
def audit():
    with engine.connect() as c:
        return rows(c, "select * from audit_events order by id desc limit 100")


@ops.get("/analytics")
def analytics():
    with engine.connect() as c:
        return dict(
            intents=rows(
                c,
                "select response->>'intent' intent,count(*) n from messages group by 1 order by 2 desc",
            ),
            totals=one(
                c,
                """select count(*) messages,count(*) filter(where response->>'outcome'='escalated') escalations,
        round(avg((response->>'elapsed_ms')::int)) latency from messages""",
            ),
            usage=rows(
                c,
                "select provider,model,count(*) calls,sum((tokens->>'total_tokens')::int) tokens from llm_usage group by 1,2",
            ),
        )

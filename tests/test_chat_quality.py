from uuid import uuid4

from app.db import engine, run
from app.retrieval import ingest
from app.tools import Tools
from app.workflow import flow
from app.llm import Plan


def test_conversation_routes():
    ingest()
    with engine.connect() as conn:
        conversation = uuid4()
        run(conn, "insert into conversations(id) values(:i)", i=conversation)
        previous = ""
        last_order = None

        def ask(message):
            nonlocal previous, last_order
            state = flow.invoke({
                "message": message,
                "provider": "fake",
                "previous": previous,
                "last_order": last_order,
                "tools": Tools(conn, 1, conversation, []),
            })
            result = state["response"]
            previous = result["intent"]
            last_order = state["verified"] or last_order
            return result

        assert ask("Hi")["outcome"] == "answered"
        assert ask("Where is my order?")["outcome"] == "clarify"
        assert "shipped" in ask("ORD-1043")["answer"]
        policy = ask("What are your return rules?")
        assert policy["outcome"] == "answered"
        assert "Delivery has not been confirmed" not in policy["answer"]
        assert policy["citations"][0]["id"] == "returns"
        assert ask("Thanks")["outcome"] == "answered"
        assert ask("Can you help?")["outcome"] == "clarify"


def test_policy_grounding_survives_model_intent_error(monkeypatch):
    ingest()
    monkeypatch.setattr("app.workflow.classify", lambda *_: Plan(
        intent="product_question", priority="low", sentiment="neutral",
        order_id=None, tool="none",
    ))
    with engine.connect() as conn:
        conversation = uuid4()
        run(conn, "insert into conversations(id) values(:i)", i=conversation)
        state = flow.invoke({
            "message": "What are your return rules?",
            "provider": "fake",
            "previous": "refund",
            "last_order": "ORD-1043",
            "tools": Tools(conn, 1, conversation, []),
        })
        assert state["response"]["outcome"] == "answered"
        assert state["response"]["citations"][0]["id"] == "returns"

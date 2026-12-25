from uuid import uuid4

from app.db import engine, run
from app.retrieval import ingest
from app.tools import Tools
from app.workflow import flow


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

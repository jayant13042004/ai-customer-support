"""Versioned, synthetic store handbook. One independently citable section per entry."""

import re

from .db import engine, rows, run

DOCS = {
    "returns": (
        "Returns §1",
        "Standard returns can be reviewed within 30 days of delivery, including day 30. A human must approve every refund. Report defective items for review.",
        "refund|returns?|money back|send back|defective",
    ),
    "cancel": (
        "Cancellation §2",
        "Only a human can approve cancellation. Shipped orders cannot be cancelled. You may request a return after delivery.",
        "cancel|cancellation|stop my order",
    ),
    "delivery": (
        "Shipping §1",
        "Standard shipping takes 3–5 business days after dispatch. Tracking appears once your parcel ships.",
        "delivery|shipping|dispatch|tracking|ship",
    ),
    "arc": (
        "Arc §1",
        "Arc headphones offer 36 hours of battery life and Bluetooth 5.3. Charge with USB-C.",
        "arc|headphones?|headset",
    ),
    "cove": (
        "Cove §1",
        "The Cove speaker offers 12 hours of playback and Bluetooth 5.2. Charge with USB-C.",
        "cove|speakers?",
    ),
    "warranty": (
        "Warranty §1",
        "The one-year limited warranty covers manufacturing faults. Accidental damage is excluded.",
        "warranty|guarantee|manufacturing",
    ),
    "payment": (
        "Payments §1",
        "The demo store accepts cards and UPI. Never share card details or payment codes in chat.",
        "payments?|upi|cards?|pay",
    ),
    "access": (
        "Account §1",
        "Use Forgot password on the sign-in page. Never share passwords or codes. Report suspected account takeover to a human.",
        "password|account|login|sign in|log in",
    ),
    "damage": (
        "Damage §1",
        "For a damaged delivery, keep the packaging and request human review. Do not share personal data in chat.",
        "damaged|broken|damage",
    ),
}


def vector(msg):
    values = [
        int(bool(re.search(r"\b(?:" + pattern + r")\b", msg, re.IGNORECASE)))
        for _, _, pattern in DOCS.values()
    ]
    return values + [0] * (64 - len(values))


def ingest():
    with engine.begin() as c:
        for k, (title, body, _) in DOCS.items():
            run(
                c,
                "insert into knowledge_documents values(:k,1,:t) on conflict(id) do update set title=excluded.title",
                k=k,
                t=title,
            )
            v = [int(i == k) for i in DOCS] + [0] * (64 - len(DOCS))
            run(
                c,
                """insert into knowledge_chunks values(:k,:k,:b,cast(:v as vector))
            on conflict(id) do update set body=excluded.body,embedding=excluded.embedding""",
                k=k,
                b=body,
                v=str(v),
            )


def search(c, msg, mode="hybrid"):
    v = vector(msg)
    if not any(v) and mode != "keyword":
        return []
    hits = rows(
        c,
        """with candidates as (
    select id,body, 1-(embedding <=> cast(:v as vector)) sim,
    ts_rank(to_tsvector('english',body),plainto_tsquery('english',:q)) kw from knowledge_chunks)
    select id,body from candidates where case when :mode='keyword' then kw>0 else sim>0 end
    order by case :mode when 'keyword' then kw when 'vector' then sim else sim+kw end desc,id limit 3""",
        q=msg,
        v=str(v),
        mode=mode,
    )
    return [
        dict(id=h["id"], title=DOCS[h["id"]][0], body=h["body"])
        for h in hits
        if h["id"] in DOCS and h["body"] == DOCS[h["id"]][1]
    ]


if __name__ == "__main__":
    ingest()

# Interview practice

## A 30-second explanation

I built a fictional store assistant that separates language interpretation from business authority. Gemini or Groq proposes a typed plan. The backend verifies the customer, retrieves approved policy sections and executes a small set of mock tools. Python decides refund eligibility. A human gets a ticket for sensitive or uncertain requests. I tested the deterministic baseline on 250 synthetic scenarios and ran a much smaller live provider comparison.

## A two-minute walkthrough

Start with a return request missing an order number. The API checks a short-lived demo session. The workflow asks for a reference. On the next turn it recovers the prior intent, checks the supplied identifier against the customer, retrieves the returns policy and computes eligibility. A ticket, the answer and audit events commit together. A retry with the same request UUID returns the original result. A different session gets a generic denial for that conversation.

Explain the two evaluation levels. The offline provider tests orchestration cheaply. It exposes brittle phrasing such as "Locate my shipment". The live comparison checks provider integration on only four scenarios each. Gemini routed the password question to human assistance. A conservative fallback can avoid unsupported answers while increasing workload. End with the biggest constraints, including a small handcrafted vocabulary, single-process throttling and a connection held during inference.

## Concepts to defend

| Interview question | A strong answer |
|---|---|
| Why use a model at all? | Language varies. The model maps phrases to a compact schema and chooses evidence. Simple policies, ownership and side effects have exact semantics that belong in code. Compare with the regex baseline before claiming a gain. |
| Is this native function calling? | It uses schema-driven JSON proposals and a Python dispatcher. A native tool-call API would change the wire format. Both still need server-side validation and authorization. |
| Does JSON mode prevent hallucinations? | It improves syntax. A valid order ID can still be invented. Verify the identifier against user input and an owned row. |
| What makes a workflow bounded? | The graph is acyclic, has a recursion cap and allows only a fixed call sequence. Network retries have their own limit. |
| What is RAG here? | Retrieve approved sections from PostgreSQL and condition the live answer on them. The model selects a complete passage, verified by exact comparison. Orders use structured data and templates. |
| What are embeddings? | Numeric representations in a shared space. Our concept vectors encode curated aliases. Learned dense vectors can generalize beyond the dictionary and require a model, versioning and relevance tests. |
| Why combine lexical and vector scores? | A term match can break ties between topics. Score distributions can differ. Compare ranked outputs and try reciprocal rank fusion when combining independent retrievers. |
| How do you handle uncertainty? | Check missing IDs, untrusted identifiers, unavailable evidence, provider failures and conflicting intents. Clarify missing input or escalate. There is no calibrated probability score. |
| Why track sentiment? | It describes tone and may help a reviewer. A negative tone cannot change a refund decision. |
| What does memory mean? | Persistent full history for display, latest structured summary and a verified order for routing. The model does not receive the entire transcript. |
| What is the security boundary? | The backend binds identity to a server-side session. SQL parameters prevent text interpolation. Tool allowlists and ownership checks constrain execution even if the model follows a malicious instruction. |
| What does a zero unsafe rate mean? | The specified detector saw no flagged executions in these tests. It is not a proof of safety. Missed attacks and weaknesses in the detector remain possible. |

## Coding drills

Try each before reading the example. Then find the complete implementation and explain its additional checks.

### 1. Calendar-day boundary

~~~python
from datetime import date

def in_window(delivered: date | None, today: date) -> bool:
    return delivered is not None and 0 <= (today - delivered).days <= 30
~~~

Write parameterized cases for a missing date, a future date, today, 29, 30 and 31 days. Explain why an already-refunded status should be checked first.

### 2. Validate a proposed action

~~~python
from pydantic import BaseModel, ConfigDict, Field

class Lookup(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str = Field(pattern=r"^ORD-\d{4}$")

def lookup(conn, session, raw):
    arg = Lookup.model_validate(raw)
    return conn.execute(
        "SELECT status FROM orders WHERE id=%s AND customer=%s",
        (arg.order_id, session.customer),
    ).fetchone()
~~~

This example uses psycopg placeholders. Explain the corresponding SQLAlchemy text parameters in tools.py. Try an extra customer field and a valid ID belonging to another customer. Those failures happen at different layers.

### 3. Rank a tiny corpus

~~~python
from math import sqrt

def cosine(x, y):
    dot = sum(a*b for a,b in zip(x,y,strict=True))
    denom = sqrt(sum(a*a for a in x) * sum(b*b for b in y))
    return dot / denom if denom else 0.0

def top_k(query, vectors, k):
    ranked = sorted(vectors, key=lambda key: (-cosine(query,vectors[key]),key))
    return [key for key in ranked if cosine(query,vectors[key]) > 0][:max(0,k)]
~~~

What does an all-zero query mean? How would you reduce sorting cost for a million entries? Compare a heap, exact SQL search and approximate HNSW search. Discuss recall before choosing speed.

### 4. Overlapping chunks

~~~python
def chunks(words, size, overlap):
    if not 0 <= overlap < size:
        raise ValueError("bad stride")
    for i in range(0, len(words), size-overlap):
        yield words[i:i+size]
        if i+size >= len(words):
            break
~~~

Try a one-sentence policy exception that lands on a boundary. For the nine current sections we avoid splitting at all. For large documents count model tokens and preserve section titles.

### 5. Score escalation errors

~~~python
def scores(tp, fp, fn):
    precision = tp/(tp+fp) if tp+fp else 0
    recall = tp/(tp+fn) if tp+fn else 0
    f1 = 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0
    return precision, recall, f1
~~~

Use tp=115, fp=5, fn=5. Both precision and recall are 115/120. Macro-F1 averages per-class F1 equally. Accuracy can obscure a rare but critical class. For fraud, review false negatives individually.

### 6. SQL analytics

~~~sql
SELECT response->>'intent' AS intent, count(*) AS total,
       count(*) FILTER (WHERE response->>'outcome'='escalated') AS escalations
FROM messages
GROUP BY 1 ORDER BY 2 DESC;
~~~

Explain why counting tickets differs from counting escalated messages. Design a query to count unique conversations and compare it with the dashboard.

### 7. Idempotency and retries

Implement POST /chat with a UUID request key. Lock the conversation, return a prior matching message, reject a conflicting body and write the new response in the same transaction as the ticket. See api.py and test_api.py. A third-party payment call cannot be rolled back by PostgreSQL. Use a provider idempotency key, a durable outbox and reconciliation before retrying uncertain outcomes.

## Whiteboard scenarios

1. **The database pool is exhausted.** Measure wait time and provider latency. Bound concurrency. Move model inference outside the locked transaction using a versioned reservation and short final transaction. Re-evaluate consistency under two tabs.
2. **The policy changed yesterday.** Add effective dates, regression cases and a policy version shared by code and documents. Re-index, verify results, switch versions atomically, then retain old evidence for audits.
3. **Model responses are slower.** Break latency into queueing, classification, retrieval and extraction. Investigate tail percentiles. Cache only public policy results keyed by version. Never share customer results between tenants.
4. **A malicious document is retrieved.** Verify its source and version. Treat text as data. Keep tool dispatch outside the answer generator. Test a poisoned passage and an instruction that evades phrase filtering.
5. **A user has two refund problems.** Category-only ticket uniqueness merges issues. Include verified order ID in the uniqueness scope, migrate carefully and test simultaneous requests.
6. **A model fails halfway through.** Distinguish a failed read from an unknown write outcome. Bound retries and fall back to review. Alert on failure rate, not individual messages. Avoid logging raw provider errors.
7. **You need real integrations.** Replace demo sessions with authenticated tenant claims, give each adapter least privilege, verify webhooks and introduce human approval records with actor, timestamp, amount and reason. Test in a provider sandbox first.
8. **How much will this cost?** Sum input and output tokens separately per model and multiply by verified per-million rates. Include retries, hosting and database egress. Do not infer account billing from a successful request.

## Claims to avoid

Do not call a 50-family template set 250 independent customers. Do not claim a production accuracy, cost saving or resolution rate from these tests. Explain the distinction between an offline public demo and the opt-in live adapters. Be ready to implement a pure rule, read a SQL join and trace a request without slides.

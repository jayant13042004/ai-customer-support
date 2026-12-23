# Rebuild SupportFlow from an empty folder

Use this as a lab. Read the named module, close it and rebuild the smallest version that passes its test. The numbered checkpoints below follow the implementation order. Run the commands from the repository root in PowerShell. The source of truth for exact dependency versions is uv.lock.

## 1. Prove one HTTP round trip

Install Docker Desktop, Python 3.12, uv, Git and Node 24. On a fresh clone run the following. Only copy the example if your own .env does not already exist.

~~~powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
uv sync --frozen --python 3.12
$env:PYTHONPATH = "backend;."
uv run pytest tests/test_health.py -q
uv run uvicorn app.main:app --port 8042
~~~

Start with FastAPI(), a GET /health route and TestClient. A successful health response only tells a load balancer the process is alive. /ready should also read the knowledge base. Stop the server with Ctrl+C before starting Compose. In Bash use export PYTHONPATH=backend:. for imports. Never pass real keys to Vite. Check git check-ignore .env before the first commit.

## 2. Represent ownership in SQL

~~~powershell
docker compose up -d --wait db
uv run alembic upgrade head
uv run pytest tests/test_db.py -q
docker compose exec db psql -U demo -c "SELECT id,status FROM orders WHERE customer=1"
~~~

Read migrations/versions/v1.py. Draw customer → order → order item → product. Now draw session → conversation → messages. These are two different scopes. Everyone in the demo sees the same catalogue and Sam's fictional orders. Each token gets private messages. Generate a random token, send it once and persist a digest with an expiry. For a real product replace this demo step with authenticated identity and verified tenant membership.

Use a fresh database for tests. TestClient writes demo conversations. Re-running Alembic does not recreate records or change delivery dates. The relative ages in the seed are relative to the day the migration ran.

## 3. Build the non-AI path first

Read rules.py and tools.py. Write eligibility(status, delivered, refunded, today) as a pure function. An already-issued refund takes precedence. A shipped order cannot be evaluated using a delivery date. Reject a missing or future date. Only then calculate the age in whole calendar days.

~~~powershell
uv run pytest tests/test_rules.py -q
~~~

Hand trace an order delivered 30 days ago and one delivered 31 days ago. Why inject today? It lets tests freeze time and avoids a midnight-dependent failure. Tool dispatch must validate both input and output. Pass customer identity from the session, never from model JSON. Try changing the lookup to select by ID alone in a disposable exercise and see which test catches the privacy regression.

## 4. Replace one deterministic decision with a model

Inspect Plan and classify in llm.py. Define six possible intents, a priority, sentiment, one optional entity and an allowlisted proposal. First return a fixed object. Next map obvious phrases using baseline. Finally serialize the schema into the controller prompt and validate the response with model_validate_json. JSON mode alone cannot enforce your business contract.

~~~powershell
uv run pytest tests/test_llm.py -q
# Optional network calls using your configured accounts
uv run python -m app.llm
~~~

Both providers have compatible chat endpoints. The adapter sets a timeout and retries once for selected transient failures. A retry can consume more quota. Preserve attempt counts and elapsed time. If parsing fails, end in a review ticket. The initial defaults returned HTTP 404 during development. Listing the available model IDs and testing one harmless order question isolated that issue.

## 5. Retrieve a policy before answering

~~~powershell
uv run python -m app.retrieval
uv run pytest tests/test_search.py -q
~~~

Read retrieval.py. Each DOCS entry is a complete section with a stable ID, title, body and aliases. Encode a query such as "money back" on the returns coordinate. Cosine similarity equals the dot product divided by both norms. A one-topic query scores 1 against its section. A two-topic query scores about 0.707 against either section. The SQL query combines this score with PostgreSQL text rank. The zero-vector guard handles unsupported questions. The coordinates are manually authored concepts. This makes the baseline interpretable but weak on unfamiliar paraphrases.

For a larger corpus, replace both encoders with the same pinned sentence embedding model, migrate the vector dimension, re-embed all sections and compare Recall@3 on a new locked set. Preserve the old index until the new one is verified. Add an ANN index only after measuring query times. Avoid splitting a condition from its exception.

The live extractive step must return a whole supplied passage. Compare the returned text with the approved version before rendering. This prevents invented wording. It cannot guarantee the right passage was chosen.

## 6. Assemble a bounded workflow

~~~powershell
uv run pytest tests/test_flow.py tests/test_safety.py -q
~~~

In workflow.py draw START → understand → retrieve → decide → END. Record the exact fields each node reads and returns. The graph has no back edge. decide is the only node with business tool calls. Run "Refund please" then "ORD-1042". The first turn clarifies. The second restores the previous intent, verifies ownership, calls eligibility and queues a human review. Only a verified order can become follow-up context. This compact memory deliberately does not provide arbitrary conversation recall.

## 7. Make the request retryable

~~~powershell
uv run pytest tests/test_api.py -q
~~~

Read api.py in order. Lock the owned conversation, check the request UUID, run the graph, persist the response and audit events, then commit. Replaying the same request returns the stored response. Reusing its ID for a different message returns 409. A partial unique index prevents two open tickets of the same category per conversation. This may merge two distinct refund issues in a long chat. Add order scope before using this for real cases.

Holding a transaction during inference simplifies consistency but occupies a database connection. At higher load reserve a request in a short transaction, call the provider outside it, and commit only if the conversation version still matches. Test two workers racing the same ID.

## 8. Measure the system

~~~powershell
uv run python -m evaluation.run
# Optional eight live scenarios, with extra calls for grounded answers
uv run python -m evaluation.live
~~~

Read evaluation/cases.py before run.py. Each family has a desired action sequence, outcome, evidence and answer fragment. Split by family before augmenting. Count wrong escalations and missed escalations separately. Investigate failures by family ID rather than optimizing on the held split. Each scenario rolls back its conversation. Ingestion commits approved knowledge and PostgreSQL sequences can advance even on rollback.

## 9. Build the thinnest useful client

~~~powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
docker compose up -d --build
Push-Location frontend
npx.cmd playwright install chromium
npx.cmd playwright test --workers=1
Pop-Location
~~~

Read frontend/src.jsx. Store the demo token in sessionStorage. Keep the admin credential only in component state. Use a stable UUID for a retry. The UI displays a citation and outcome directly from the server. Inspect /docs and reproduce the conversation without React. A useful exercise is to change an order ID to ORD-9000 and explain why the API cannot reveal whether it exists.

## 10. Ship and explain

Follow [deployment](../deployment/DEPLOYMENT_GUIDE.md). Compare one local result, one HTTP result and one deployment result. Record the commit and provider model for each. Use the [interview drills](../interview/INTERVIEW_PREPARATION.md) to practice explaining one failure, its diagnosis, the fix and a remaining risk.

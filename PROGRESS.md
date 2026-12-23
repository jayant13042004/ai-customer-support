# Development record

## Phase 0

Read customer_support.md completely. Found only the brief and .env. No files changed before approval. User approved continuous phased implementation and selected Neon.

## Phases 1–3

Initialized Git with .env ignored. Used Python 3.12, uv.lock, FastAPI, Alembic and PostgreSQL 16 with pgvector in Docker. Added synthetic customers, orders, products, sessions, conversations, tickets and audits. Four Pydantic tools enforce ownership and deterministic eligibility. Health, schema, ownership and day 29/30/31 boundary tests passed. Suite grew from 1 to 10 tests.

Commands included uv sync --python 3.12, docker compose up -d --wait db, alembic upgrade head and pytest -q. Windows imports were slow. Later suite checks used a Linux test container with mounted source. Existing secrets were never printed or committed.

## Phases 4–7

Initial model defaults returned HTTP 404. Queried available model IDs and verified gemini-flash-lite-latest and openai/gpt-oss-20b using existing keys. Both correctly classified the order-status smoke test.

Added nine versioned sections, concept vectors and text ranking. Poisoned passage tests reject changed source bodies. Suite reached 11 tests. Added acyclic LangGraph routing, clarification, ownership and handoff, reaching 12 tests. Added token sessions, API, idempotency, admin and analytics, reaching 13 tests. Added failure and safety cases, reaching 20 passed in 21.61 seconds.

Implemented exact extractive passage validation. Learned embeddings, free-form synthesis and broad conversation memory were reduced in scope during implementation. These deviations are recorded in DECISIONS.md.

## Phase 8

Authored 50 labelled families with five wording variants. Split whole families before running python -m evaluation.run. Development intent macro-F1 was 0.9482 on 200 cases. Held-out score was 1.0000 on 50 cases. Zero actions were flagged by the detector. Family 6 failed on "Locate my shipment" and family 21 failed on "Stop my order". Kept the original results without tuning on held-out examples.

python -m evaluation.live ran four scenarios per provider. Groq matched four. Gemini matched three and unnecessarily escalated password assistance. Reports store actual tokens and latency. Full live benchmarking and independent human grading remain future work.

## Phases 9–10

React/Vite production build passed. Playwright required browser installation. Browser tests exposed a React effect returning a scroll promise. Fixed the effect. Local tests passed at widths 390 and 1300 in 6.1 seconds.

Port 8000 was occupied. Selected 8042 without affecting that service. Created ignored .env.admin.local with a local admin token. Browser and Windows automation failed with a kernel asset path error. Connected service tools provided an alternative.

Created public GitHub repository ai-customer-support with user authorization. CI passed for commit 6a63de4. Created free Neon supportflow-ai in Singapore, free Render supportflow-jayant-api in the user-confirmed workspace, and Vercel supportflow-jayant in team JJ. Initial Render creation was rejected by automatic review. Following user clarification, creation succeeded. Only the Neon connection and generated admin token were sent to Render. Public provider is fake. Inference keys remain local.

Render reported live for deployment dep-dcl7i6m1egvs73crrlig, commit 6a63de4. Public browser tests passed in 11.5 seconds, covering API connectivity and persisted history after reload at mobile and desktop widths.

## Phase 11

Added reconstruction handbook, system design, interview theory and coding drills, deployment guide and evaluation guide. README distinguishes implemented behavior from future improvements. Final tests and documentation changes are committed separately. No real account or payment integration exists.

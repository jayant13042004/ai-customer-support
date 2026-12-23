# SupportFlow AI

Fictional e-commerce support with typed LLM plans, scoped tools, policy retrieval and human review.

[Live demo](https://supportflow-jayant.vercel.app) · [API docs](https://supportflow-jayant-api.onrender.com/docs)

The public demo uses the deterministic offline provider. Gemini and Groq adapters were tested locally with live API calls. All records and policies are synthetic.

![Chat interface](docs/screenshots/chat.png)

## Architecture

~~~mermaid
flowchart LR
    React[React on Vercel] --> API[FastAPI on Render]
    API --> Graph[Bounded LangGraph]
    Graph --> LLM[Gemini / Groq / offline]
    Graph --> Rules[Authorization and refund rules]
    Graph --> RAG[Approved policy retrieval]
    Rules --> DB[(Neon PostgreSQL + pgvector)]
    RAG --> DB
    API --> DB
~~~

Features include classification, four Pydantic mock tools, deterministic refund eligibility, citations, escalation tickets, conversation history, request idempotency, admin analytics and an audit feed. See [design](docs/architecture/SYSTEM_DESIGN.md) and [decisions](DECISIONS.md).

## Local setup

Install Docker Desktop with Linux containers, Git and Node 24. Python development uses uv and Python 3.12. Run from the root in PowerShell.

~~~powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d --build
~~~

Open http://localhost:5173 and http://localhost:8042/docs. Database port is 55432. Initial image downloads take several minutes. API port 8042 avoids an existing service on the development machine.

To use a live provider and the admin dashboard, generate an ignored secret and load both files.

~~~powershell
if (!(Test-Path .env.admin.local)) { Set-Content .env.admin.local ("ADMIN_TOKEN="+[guid]::NewGuid().ToString()) -Encoding ascii }
$env:PROVIDER="groq"
docker compose --env-file .env --env-file .env.admin.local up -d --build
~~~

Privately read the admin token in your editor. Use fake to avoid inference calls or gemini for Gemini. Supply the corresponding API key in .env. Bash users can use export PROVIDER=groq and a secret manager for ADMIN_TOKEN. See [.env.example](.env.example) for configuration.

Try "Where is ORD-1043?", "Refund ORD-1042" and "Arc battery life?". ORD-1044 is older and ORD-1045 is already refunded. Delivery dates are seeded relative to the first migration date. Sessions expire after 24 hours.

## Verification

Use a dedicated local database. Tests create fictional records.

~~~powershell
uv sync --frozen --python 3.12
$env:PYTHONPATH="backend;."
docker compose up -d --wait db
uv run alembic upgrade head
uv run python -m app.retrieval
uv run pytest -q
uv run ruff check backend tests migrations evaluation
uv run python -m evaluation.run
# Optional external API calls
uv run python -m evaluation.live
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
Push-Location frontend
npx.cmd playwright install chromium
npx.cmd playwright test --workers=1
Pop-Location
~~~

Generic shells use npm and npx directly and export PYTHONPATH=backend:. . Set DEMO_URL=https://supportflow-jayant.vercel.app to run browser tests against the public deployment.

| Measured check | Result |
|---|---|
| Python tests | 20 passed |
| Local mobile and desktop browser tests | 2 passed |
| Public mobile and desktop browser tests | 2 passed |
| Offline development intent macro-F1 | 0.9482 on 200 cases |
| Offline held-out intent macro-F1 | 1.0000 on 50 cases |
| Flagged unsafe actions | 0 in 250 offline cases |
| Live smoke outcomes | Gemini 3/4, Groq 4/4 matched |

The dataset contains 50 authored families with five surface variants. Offline results describe the rule baseline and orchestration. Eight live scenarios are a smoke test. Read the [evaluation guide](docs/learning/EVALUATION_GUIDE.md) before interpreting the scores. No business impact or paid cost result is claimed.

## Learn and deploy

Follow [the reconstruction handbook](docs/learning/BUILD_FROM_SCRATCH.md), [interview preparation](docs/interview/INTERVIEW_PREPARATION.md), [development log](PROGRESS.md) and [deployment runbook](docs/deployment/DEPLOYMENT_GUIDE.md). The runbook includes full manual cloud setup.

## Limitations and future work

Retrieval uses authored concept vectors and aliases with PostgreSQL text ranking. Learned sentence embeddings remain future work. Live answers select exact passages instead of synthesizing free-form policy answers. Tools use schema-driven JSON proposals instead of native provider tool-call messages. Follow-up memory stores the latest intent and verified order.

Demo sessions share Sam's synthetic orders but isolate conversations. Admin uses one static secret. Throttling is process-local, there is no retention cleanup and human handoff only creates a dashboard ticket. A connection is held during inference. Full authentication, distributed limits, learned embeddings and broader independent evaluation remain future improvements. See DECISIONS.md for scope reductions made during implementation.

## Data

The nine policy sections in backend/app/retrieval.py, catalogue and orders in migrations/versions/v1.py, and evaluation/cases.py were authored for this project. No external customer dataset is used. Run migrations and ingestion to reproduce them. The original personal project brief is excluded from the public repository.

# Decisions and trade-offs

- Use FastAPI, a bounded three-node LangGraph DAG and PostgreSQL as a modular monolith. Plain Python owns refund decisions and tool authorization.
- The user selected Neon to reserve Supabase for a SaaS app. Docker provides local PostgreSQL. Render and Vercel host the API and frontend on free plans.
- Public inference defaults to fake so anonymous traffic cannot consume the user's model keys. Gemini and Groq work through configurable server adapters.
- Retrieval was reduced from the Phase 0 semantic embedding proposal to manually authored 64-dimensional concept vectors with nine active coordinates and curated aliases. PostgreSQL text rank breaks ties. This reduction was made during implementation without separate approval. It limits paraphrase recall and remains future improvement work.
- Each short source section is one chunk. Approved source bodies are checked at retrieval. Live answer generation selects a complete section whose exact text is checked again. This reduces flexibility and simplifies verification.
- Tool selection uses schema-driven JSON proposals. Native provider function-call message formats are not implemented. Identity comes from the session and never from model output.
- One row lock serializes a conversation. A request UUID prevents duplicate submissions. The answer, ticket and audits commit together. Holding a connection during inference limits concurrency. A reservation and optimistic version check would support higher load.
- Persist full turns for display and a compact latest summary for routing. Follow-up memory covers prior intent and a verified order. General conversation summarization is deferred.
- Sessions map to one synthetic account and isolate conversation history. Static admin authentication, local throttling and no automatic retention are demo boundaries. External helpdesk notifications are deferred.
- The 250 examples are 50 labelled families with surface variation. Offline results measure a deterministic baseline. Eight live cases establish integration only. Fragment and citation checks are limited quality proxies. Cost and business impact are unmeasured.

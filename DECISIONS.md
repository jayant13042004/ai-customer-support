# Decisions

Use one FastAPI process and one PostgreSQL database with pgvector. Local Compose mirrors the intended Neon schema. Keep model calls replaceable and business rules independent.

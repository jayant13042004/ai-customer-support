# Deployment runbook

## Local machine

Docker Desktop must be running. Run docker compose up -d --build from the repository root. Visit http://localhost:5173, http://localhost:8042/docs and http://localhost:8042/ready. PostgreSQL binds only to loopback on 55432. The API uses db:5432 inside Compose. Run docker compose logs --tail 40 api for migration or startup failures. Do not share logs containing secrets. Stop with docker compose down, which preserves the named database volume.

Use ADMIN_TOKEN with at least 16 random characters in a local ignored file. On the original development machine the generated value is stored in .env.admin.local. To create one on a fresh Windows machine and load the local provider settings, use these commands.

~~~powershell
if (!(Test-Path .env.admin.local)) { Set-Content .env.admin.local ("ADMIN_TOKEN="+[guid]::NewGuid().ToString()) -Encoding ascii }
$env:PROVIDER="groq"
docker compose --env-file .env --env-file .env.admin.local up -d --build
~~~

Read the local token privately in an editor to use the admin view. Choose fake to avoid API calls. Set PROVIDER=gemini and supply GEMINI_API_KEY to change provider. Never paste credentials into tickets, screenshots or source control.

## Cloud sequence

1. Create an isolated free Neon project. Use a dedicated database and SSL connection string. Use the direct endpoint initially for migrations. Verify CREATE EXTENSION vector is permitted. Never point this demo at a database containing real accounts.
2. Import the GitHub repository into Render using render.yaml. Confirm free compute. Configure DATABASE_URL as a secret and UI_ORIGIN as the exact frontend origin with no trailing slash. Use the generated admin secret. The root Dockerfile runs migrations and idempotent ingestion before Uvicorn. Set a temporary exact localhost origin while preparing Vercel.
3. Verify /health and /ready on the HTTPS API. Keep PROVIDER=fake on public endpoints unless quotas, abuse controls and provider permissions have been reviewed. For live inference add the matching secret on the server and set PROVIDER. Every live chat sends fictional message text to that provider.
4. Import the repository into Vercel with root frontend, framework Vite and output dist. Set VITE_API_URL to the HTTPS API origin with no path or trailing slash. Rebuild after changing this variable. Set Render UI_ORIGIN to the resulting production origin. Never put database or inference keys in frontend variables.
5. Run the chat, reload history, create a ticket and verify it in admin. Test the same conversation ID from a second session. A 404 is expected. Confirm calls appear in the audit feed and inspect the provider dashboard for quota use. Cold starts and sleeping services can delay the first request.
6. Roll back by redeploying the last tested commit and checking readiness. Migration 001 is forward-only. Back up before schema changes and use a corrective migration. Reverting application code does not reverse database writes.

## Before exposing a real service

Add authenticated customer identities, operator roles, request limits at the edge, tenant isolation, retention and erasure policies, redaction, monitoring and verified webhook delivery. The current handoff exists in a local ticket queue. No support staff are notified. No refund or cancellation endpoint exists.

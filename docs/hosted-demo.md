# BlackBox cloud demo — Vercel + Render + Neon

This is an authenticated sandbox demonstration, not a production security certification. The deployed Vara registry is read-only. No wallet credentials are needed or permitted in this deployment.

## 1. Prepare the repository

Run the deployment batch and confirm backend tests, frontend tests, lint and optimized build pass. Review staged changes and run a redacted secret scan before publishing the production-release branch. Keep `backend/.env.blackbox-auth`, `web/.env.local`, wallet data and all local database files ignored.

## 2. Groq inference

Create an API key at https://console.groq.com/keys. Check the free-plan limits for `qwen/qwen3.8-27b` in your account; access and limits vary. Instructions containing synthetic data are sent to Groq for tool selection. BlackBox's backend still enforces all tool permissions and only runs its sandbox tool.

## 3. Render backend with Neon PostgreSQL

Create a free Neon project and use the direct (non-pooled) PostgreSQL
connection string. Keep it secret. The application uses psycopg 3,
verified TLS, and transaction-level serialization of event writes.
The original local SQLite mode remains available.

Before deploying, run the existing SQLite suite and the selected tests
against Neon using temporary, randomly named test schemas. Use a fresh
cloud database; do not upload local execution records.

On Render create a Web Service from this GitHub repository, branch
production-release, root directory backend, Docker runtime, Free
instance type, health check /health. No persistent disk is needed.
Render may spin down at idle; the first request can take about a minute.

| Variable | Value |
|---|---|
| BLACKBOX_ENV | production |
| BLACKBOX_LEGACY_LOCAL | 0 |
| BLACKBOX_ALLOW_REGISTRATION | 0 |
| BLACKBOX_DATABASE_URL | Direct Neon PostgreSQL connection string |
| BLACKBOX_MODEL_PROVIDER | groq |
| BLACKBOX_GROQ_MODEL | qwen/qwen3.8-27b |
| BLACKBOX_API_TOKEN | Fresh random service credential, same as Vercel |
| GROQ_API_KEY | Your provider key |
| BLACKBOX_BOOTSTRAP_EMAIL | Your new cloud demo administrator email |
| BLACKBOX_BOOTSTRAP_PASSWORD | Unique strong password, 12–128 characters |

Generate a random API service token locally with
`python3 -c 'import secrets; print(secrets.token_urlsafe(48))'`.
Never share secrets in chat or commit them. After first successful
startup, remove both bootstrap variables and redeploy. The existing
administrator persists. Registration remains disabled. Do not share
admin credentials with reviewers.

Verify the public HTTPS /health response and confirm unauthorized access
to /api/v1/executions returns 401.

## 4. Vercel frontend

Import the same GitHub repository and select `web` as the Root Directory, framework Next.js. Set production branch to production-release before deploying the latest code. Set server-only variables:

- `BLACKBOX_API_URL`: Render HTTPS domain (without /api/v1).
- `BLACKBOX_API_TOKEN`: the same fresh random server credential.
- `BLACKBOX_ALLOW_REGISTRATION`: 0.

Never prefix secrets with NEXT_PUBLIC_. Vercel's server sends authenticated requests to the Render API. The deployed browser should not receive the service credential. Vara reads run in Node.js, and the IDL/WASM assets are explicitly traced into server deployments.

## 5. Cloud smoke test

- Visit /login and sign in using the new admin account.
- Run the authorized sandbox test and cross-account test; confirm Success / Blocked.
- Verify consistent evidence, all protected, no issues.
- Check the Vara registry; no commitment is expected until an authorized signer publishes it.
- Sign out and confirm protected pages redirect to login.
- Confirm local data is absent from the cloud workspace.
- Redeploy Render and confirm the workspace persists.

## Limitations

Render, Neon and Groq free-tier limits may interrupt availability; monitor each dashboard and avoid paid upgrades without approval. Vercel function deployment and hosted inference must be verified live. Hosted PostgreSQL uses one API worker, serial event writes and in-process rate limits. External identity recovery, reviewer provisioning, external audits, distributed rate limiting, secure on-chain publishing, and production operations are not complete. Do not call the system production-grade or claim any on-chain evidence publication.

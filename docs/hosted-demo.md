# BlackBox cloud demo — Vercel + Railway

This is an authenticated sandbox demonstration, not a production security certification. The deployed Vara registry is read-only. No wallet credentials are needed or permitted in this deployment.

## 1. Prepare the repository

Run the deployment batch and confirm backend tests, frontend tests, lint and optimized build pass. Review staged changes and run a redacted secret scan before publishing the production-release branch. Keep `backend/.env.blackbox-auth`, `web/.env.local`, wallet data and all local database files ignored.

## 2. Groq inference

Create an API key at https://console.groq.com/keys. Check the free-plan limits for `qwen/qwen3.8-27b` in your account; access and limits vary. Instructions containing synthetic data are sent to Groq for tool selection. BlackBox's backend still enforces all tool permissions and only runs its sandbox tool.

## 3. Railway backend

Import the GitHub repository, select the production-release branch, and set the service root directory to `backend`. Railway will use the Dockerfile. Attach a persistent volume mounted at `/data` before deployment. Use one replica, not multiple writers. Set healthcheck path to `/health` and generate an HTTPS public domain for Vercel to reach. Without the volume the service refuses to start. Use a fresh cloud database; do not upload the local database.

Set these variables in Railway (never paste secret values into chat or commit them).

| Variable | Value |
|---|---|
| BLACKBOX_ENV | production |
| BLACKBOX_LEGACY_LOCAL | 0 |
| BLACKBOX_ALLOW_REGISTRATION | 0 |
| BLACKBOX_DATABASE_URL | sqlite+aiosqlite:////data/blackbox.db |
| BLACKBOX_MODEL_PROVIDER | groq |
| BLACKBOX_GROQ_MODEL | qwen/qwen3.8-27b |
| BLACKBOX_API_TOKEN | Fresh random service secret, same value as Vercel below |
| GROQ_API_KEY | Your provider key |
| BLACKBOX_BOOTSTRAP_EMAIL | Your new cloud demo admin email |
| BLACKBOX_BOOTSTRAP_PASSWORD | Unique strong password, 12–128 characters |

Generate a new service token locally using `python3 -c 'import secrets; print(secrets.token_urlsafe(48))'`. Only enter it into the platforms' secret variable settings. Don't post the token or password in chat.

On first successful startup the entrypoint creates one admin and an empty demo workspace. When the logs show the admin was created, delete BOTH bootstrap variables and redeploy. Subsequent startups preserve the existing account and database. Public registration stays disabled. Do not grant the administrator credentials to reviewers: create individual scoped accounts via a controlled provisioning process, or use a screen-recorded demo until reviewer access is configured.

Check the public HTTPS `/health` response, and verify an unauthenticated request to `/api/v1/executions` returns 401.

## 4. Vercel frontend

Import the same GitHub repository and select `web` as the Root Directory, framework Next.js. Set production branch to production-release before deploying the latest code. Set server-only variables:

- `BLACKBOX_API_URL`: Railway HTTPS domain (without /api/v1).
- `BLACKBOX_API_TOKEN`: the same fresh random server credential.
- `BLACKBOX_ALLOW_REGISTRATION`: 0.

Never prefix secrets with NEXT_PUBLIC_. Vercel's server sends authenticated requests to the Railway API. The deployed browser should not receive the service credential. Vara reads run in Node.js, and the IDL/WASM assets are explicitly traced into server deployments.

## 5. Cloud smoke test

- Visit /login and sign in using the new admin account.
- Run the authorized sandbox test and cross-account test; confirm Success / Blocked.
- Verify consistent evidence, all protected, no issues.
- Check the Vara registry; no commitment is expected until an authorized signer publishes it.
- Sign out and confirm protected pages redirect to login.
- Confirm local data is absent from the cloud workspace.
- Redeploy Railway and confirm the workspace persists.

## Limitations

Railway free compute/storage and Groq free inference availability may be insufficient; review usage caps in both dashboards and avoid paid upgrades without approval. Vercel function deployment and hosted inference must be verified live. SQLite uses a single replica; rate limits remain in-process. External identity recovery, reviewer provisioning, external audits, distributed rate limiting, secure on-chain publishing, and production operations are not complete. Do not call the system production-grade or claim any on-chain evidence publication.

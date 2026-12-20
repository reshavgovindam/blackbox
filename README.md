# BLACKBOX — The Specimen

### Every action leaves a trace.

BlackBox is an AI execution accountability and evidence platform. It connects live model-driven tool execution, agent-specific authorization, forensic inspection, tamper-evident recording and independently verifiable evidence commitments on Vara Network.

**[Live demo](https://blackbox-kappa-ten.vercel.app) · [Create a workspace](https://blackbox-kappa-ten.vercel.app/login?mode=register) · [Source code](https://github.com/reshavgovindam/blackbox/tree/production-release)**

![Status](https://img.shields.io/badge/hosted_demo-live-798b60)
![Python tests](https://img.shields.io/badge/Python-196_tests_passed-798b60)
![Vara](https://img.shields.io/badge/Vara-mainnet_commitment_verified-798b60)

## Why BlackBox?

An AI agent's final answer rarely tells the whole story. What did the model request? Which tools were authorized? What was blocked, and can the execution record be checked afterwards?

BlackBox makes these decisions inspectable. The backend enforces permissions independently of the model, records execution events, and derives cryptographic evidence that can be compared with a public blockchain commitment.

## Try it

1. Open the [registration page](https://blackbox-kappa-ten.vercel.app/login?mode=register) and create an account with a unique password and workspace name.
2. Open your workspace and navigate to **Laboratory**.
3. Select **Authorized test**, then **Initiate execution**. Atlas should retrieve its own synthetic account balance of USD 250.00.
4. Select **Cross-account test** and initiate execution. Atlas should be blocked from accessing ECHO-003.
5. Open **Archive** or **Anatomy** to examine the recorded events, then **Evidence** to verify their integrity.

Every registered user starts with an independent workspace. Workspace admins can grant existing accounts viewer or operator access to collaborate within that workspace. A new user cannot access another workspace's private execution records by default.

> [!NOTE]
> This is a hosted sandbox demo. No real bank accounts or funds are accessed. Use synthetic instructions only; instructions may be sent to the hosted model provider. The free backend may need time to wake up. If necessary, open the [backend health endpoint](https://blackbox-backend-2jh5.onrender.com/health) and retry after it responds.

## Application interfaces

| Interface | Purpose |
| --- | --- |
| Anatomy | Visualize an execution, its ordered events and technical metadata. |
| Archive | Search and inspect historical workspace executions. |
| Laboratory | Run model-driven sandbox experiments and observe allowed or blocked tool requests. |
| Evidence | Verify local cryptographic integrity, prepare an unsigned commitment and compare it with Vara. |
| Policies | Inspect agent-specific permissions. |
| Vara | Inspect the deployed evidence registry and its state. |
| Workspace | Register, sign in, switch workspaces and manage member access. |

## Architecture

```mermaid
flowchart TD
    U["User / browser"] --> W["Next.js application · Vercel"]
    W -->|"Server-side service credential + user session"| A["FastAPI · Render"]
    A --> I["Authentication and workspace authorization"]
    I --> C["Agent execution controller"]
    C --> M["Groq / Ollama model"]
    M --> C
    C --> P["Policy engine"]
    P -->|"Allowed"| T["Sandbox tool"]
    P -->|"Denied"| R["Evidence recorder"]
    T --> R
    C --> R
    R --> D[("Neon PostgreSQL / local SQLite")]
    D --> V["Integrity verifier"]
    A --> W
    W -->|"Read-only RPC"| B["Vara evidence registry"]
    W -.->|"Unsigned commitment"| S["Authorized external wallet"]
    S -->|"Signed transaction"| B
```

**Execution flow:** Authenticate → resolve workspace → request model tool selection → enforce access policy → execute or block → record events and compute evidence → inspect and verify.

The blockchain stores commitment metadata, not the complete execution trace. The application prepares publication payloads and reads the registry; transaction signing and broadcasting take place separately through an authorized wallet.

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| API and execution controller | Python, FastAPI, Pydantic, SQLAlchemy |
| Identity | Argon2 password hashing, server-side sessions, workspace role checks |
| Database | Neon PostgreSQL (hosted), SQLite (local development) |
| Model inference | Groq (hosted), Ollama (local) |
| Evidence | SHA-256, event hash chains, Merkle roots |
| Blockchain | Rust, Sails, Gear, Vara Network; Gear.js and Sails JS |
| Hosting | Vercel frontend, Render backend |

## Evidence and Vara mainnet

BlackBox records execution events and checks their integrity through cryptographic hashing. A consistent local record is not, by itself, proof of independent publication.

To anchor an execution, an authorized publisher submits its execution identifier, Merkle root, chain head, event count and protocol version to the registry. A later read verifies those fields against the finalized registry state.

### Deployed evidence registry

| Field | Value |
| --- | --- |
| Network | Vara Network (mainnet) |
| Program ID | `0x26fba303e6ca71a5467330ed1c94fa19137757e61036cb11393c3071fea60354` |
| First verified commitment | `1` |
| Execution ID | `0xe1e050d2c713490d9e3baf2ebc7a93b7` |
| Publisher | `0x7e03058726aa37c41d6b06f89c2a1aa66125cacda969179c74942439b714ed2c` |
| Recorded Gear block height | `38673433` |
| Event count | `6` |
| Protocol version | `1` |
| Verification result (20 Dec 2026) | **Match — no mismatches** |

The first commitment was checked against finalized mainnet state. Reproduce the read-only verification from the repository:

```bash
cd web
npm ci
node scripts/vara-state.mjs
node scripts/vara-verify.mjs \
'{"execution_id":"0xe1e050d2c713490d9e3baf2ebc7a93b7","merkle_root":"0xc807397d1e8b53eff37459e6c10b7fce5ef419aa49c319134d2308dc7b2ac0d0","chain_head":"0x01df5000f0d1e311078c0851d4a705060c00cc856ecf1dd72229785361b271c1","event_count":6,"protocol_version":1}'
```

Expected: `BLACKBOX_ANCHOR` reports `status: "match"`, commitment ID `1` and an empty `mismatches` array.

This is a public registry lookup and requires neither wallet credentials nor a transaction fee. The original trace belongs to its creator's private workspace, so new users will not see it in their own archives. Their executions remain locally verifiable until separately anchored.

**Proof boundary:** A matching commitment proves that the supplied evidence values agree with the publisher's registered values; it does not establish that the underlying activity was truthful or that the publisher was trustworthy.

## Repository structure

```text
blackbox/
├── backend/           FastAPI, identity, agent policies, evidence, tests
├── web/               Next.js UI, server-side API client, Vara verification
├── contracts/         Rust / Sails registry, client and contract tests
├── deployment/vara/  Registry WASM and IDL artifacts
├── sdk/               Python SDK
└── docs/              Technical and deployment documentation
```

The deployed source is tracked on the `production-release` branch.

## Run locally

Requirements: Python 3.12, Node.js 22, npm and Ollama with the configured model (or a Groq API key for hosted inference). Use WSL or a Linux/macOS shell for the commands below.

```bash
git clone --branch production-release https://github.com/reshavgovindam/blackbox.git
cd blackbox
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

# Create a local server credential; keep it out of Git.
export BLACKBOX_API_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export BLACKBOX_ALLOW_REGISTRATION=1
export BLACKBOX_MODEL_PROVIDER=ollama

# Start Ollama separately and pull the model if needed: ollama pull qwen3:4b
# The frontend will read the same token from its ignored local configuration.
(
  umask 077
  printf 'BLACKBOX_API_URL=http://127.0.0.1:8000\nBLACKBOX_API_TOKEN=%s\nBLACKBOX_ALLOW_REGISTRATION=1\n' "$BLACKBOX_API_TOKEN" > ../web/.env.local
)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another terminal, from the repository:

```bash
cd web
npm ci
npm run dev -- --hostname 127.0.0.1 --port 3001
```

Visit `http://localhost:3001/login?mode=register`. Local SQLite is the default. The above setup is for a fresh clone, not an existing deployment; do not overwrite your existing environment files or reuse public-demo credentials.

## Hosted deployment

- **Vercel:** project root `web`, production branch `production-release`. Server-only API URL, API token and registration flag.
- **Render:** project root `backend`, Docker entrypoint, single worker, HTTPS and `/health` health check.
- **Neon:** persistent PostgreSQL using a TLS-enabled database connection.
- **Groq:** hosted inference configured through private backend environment variables.

Public registration is controlled by `BLACKBOX_ALLOW_REGISTRATION` on both backend and frontend. Set it to `1` to allow registration, or `0` to close registration without deleting existing accounts. Keep API tokens, database connection strings and provider keys in platform secret settings. Never place service credentials in browser-exposed environment variables.

## Testing and validation

| Check | Recorded result |
| --- | --- |
| Python backend suite | 196 passing tests |
| Selected concurrency, atomicity and workspace tests against Neon | 13 passing checks (subset of backend tests) |
| Rust registry tests | 53 passing tests from earlier contract baseline |
| JavaScript commitment comparison | 8 passing tests |
| TypeScript, ESLint, Next.js production build | Passed |
| Hosted registration, independent workspace and authorized/blocked executions | Manually verified |
| Finalized Vara commitment #1 | Match; no mismatches |

To run the checks locally:

```bash
# Backend (with the virtual environment activated)
cd backend
python -m ruff check app tests
python -m pytest -q

# Frontend (from repository root)
cd ../web
npm ci
node --test scripts/commitment-compare.test.mjs
npx tsc --noEmit
npm run lint
npm run build

# Smart contract
cd ../contracts
cargo test --release
```

## Security and current scope

- Backend policy checks determine whether a tool runs; model instructions do not override permissions.
- Workspace membership and role checks restrict access to executions and evidence. API credentials remain server-side.
- Event hashing and blockchain commitments provide tamper-evident verification, not confidentiality or a guarantee of factual correctness.
- Only commitment metadata is published on-chain, and publication is permanent. Review the payload before signing. Private keys and recovery phrases must never be sent to the app.
- This is a demonstration, not a production-grade security certification or financial service. Payment and account tools are synthetic.
- Public registration has been tested with a separate account; ten concurrent users have not been load-tested. In-process rate limits and shared free-tier resources constrain throughput.
- Automated wallet signing, broad abuse protection, account recovery, email verification, distributed rate limiting and an external security audit are outside the current MVP scope.

## Project links

- [Live BlackBox demo](https://blackbox-kappa-ten.vercel.app)
- [Backend health](https://blackbox-backend-2jh5.onrender.com/health)
- [Production source](https://github.com/reshavgovindam/blackbox/tree/production-release)
- [Vara Network](https://vara.network)

Built by **Reshav Govindam** — exploring accountable AI execution and independently verifiable evidence.

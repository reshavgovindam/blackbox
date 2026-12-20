# BlackBox workspace mode (Batch 02)

This is a local integration checkpoint, not public release approval.

## Default access
All /api/v1 routes require the internal BLACKBOX_API_TOKEN unless explicitly in
local compatibility mode. The identity API also requires the service token.
Workspace routes additionally require X-BlackBox-Session (the opaque session)
and X-BlackBox-Workspace (the selected workspace ID). The backend validates
membership on every request. The browser gets HttpOnly session and workspace
cookies, SameSite=Lax; Next production builds use Secure cookies. The server
forwards credentials only to its configured backend origin.

Operators and admins can initiate sandbox model executions. Viewers can inspect
their own workspace. Only admins can grant operator/viewer membership to existing
accounts. Direct event ingestion is disabled in workspace mode. New controller
events and their ownership are written atomically with chain entries. Historical
unowned records are not automatically assigned to any user or workspace; they
stay private in the original database. The optional legacy mode refuses to
read or append to owned executions. Do not set BLACKBOX_LEGACY_LOCAL=1 on a
public service; BLACKBOX_ENV=production ignores the switch.

## Local startup after tests pass
Keep the original ignored environment files. Start the backend in its existing
virtual environment:

    cd ~/projects/blackbox/backend
    source .venv/bin/activate
    set -a
    source .env.blackbox-auth
    set +a
    BLACKBOX_ALLOW_REGISTRATION=1 python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

Then, in a separate WSL terminal:

    cd ~/projects/blackbox/web
    BLACKBOX_ALLOW_REGISTRATION=1 npm run dev -- --hostname 127.0.0.1 --port 3001

Open http://localhost:3001/login. Register an account with a new workspace and
a unique password. Create a sandbox run in Laboratory, inspect Anatomy and
Evidence, then sign out. Create a second account/workspace locally to verify its
archive does not display the first account's evidence. To grant access, sign
into the first account, choose its workspace, and grant viewer/operator to the
second account using its existing account email. Switch workspaces as the second
account and confirm viewer cannot execute. Registration defaults off; restart
both services without the registration flag when finished creating accounts.
Do not use your actual email password. Never expose the service token.

## Limits to address before public hosting
Authentication rate limiting is a bounded, per-process fixed-window limit on
the backend peer (12 login/registration attempts per 60 seconds). Agent runs
are limited to four per authenticated user per 60 seconds. A reverse proxy may
share an address across many users; production needs trusted ingress policy,
distributed rate/resource limiting and request-body limits. Registration is
disabled by default, and no email-verification, password recovery, membership
revocation, password rotation or global admin role are implemented. Session
logout deletes the server record; an already-started request is not cancelled.
No raw SDK ingestion credentials have been added. No on-chain publication is
enabled. Use HTTPS, secret storage, restricted database access, backup/restore,
dependency checks, an external security review and browser-level tests before
public launch. Do not migrate legacy records without an explicit authorized
ownership mapping.

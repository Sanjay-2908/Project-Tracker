# Project Tracker

A portal for project teams: projects, activities with version history, invite-only
membership, shared links and private personal work.

**Stage 1 is built.** Meetings, availability, project story, mail and the Copilot
assistant are not yet.

## Run it
Needs Python 3.11+, Node 20.9+ and PostgreSQL (database encoding UTF8).
Without `DATABASE_URL` the backend uses a local SQLite file, for development.

Backend (keep it on 127.0.0.1; only the web server should reach it):

    cd backend
    python -m venv .venv
    .venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
    pip install -r requirements.txt
    set DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/tracker
    alembic upgrade head
    python -m app.cli create-admin you@company.com "Your Name"
    uvicorn app.main:app --port 8000

Web app:

    cd frontend
    npm ci
    npm run build
    npm start                       # http://localhost:3000

Use `set` on Windows, `export` elsewhere. Open the app by host name, not `127.0.0.1`.

## Settings
| Variable | Where | Meaning |
|---|---|---|
| `DATABASE_URL` | backend | Database connection |
| `COOKIE_SECURE=1` | backend | Set when served over HTTPS (do this for real use) |
| `APP_TIMEZONE` | backend | Default `Asia/Kolkata` |
| `BACKEND_URL` | web, at build time | Default `http://127.0.0.1:8000` |

## Company sign-in (off until all of these are set)
| Variable | Where | Meaning |
|---|---|---|
| `SSO_SHARED_SECRET` | backend and web | Same random value, 32+ characters |
| `OIDC_ISSUER`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET` | web | From IT |
| `AUTH_SECRET` | web | Random value, 32+ characters |
| `AUTH_URL` | web | `https://your-host/sso` |
| `AUTH_TRUST_HOST=true` | web | Required when self-hosting |

Redirect URI to register: `https://your-host/sso/callback/pingid`.
With sign-in on, anyone the identity provider lets through gets a basic engineer
account on first visit. They see no project until a manager invites them.

## What to ask IT for
1. **Single sign-on:** an OIDC client with PKCE (usually PingFederate or PingOne) and the values above.
2. **Server:** a host for the web app, backend and PostgreSQL, with an HTTPS name.
3. **Project mail:** an Entra app registration with admin consent for `Mail.Read`, limited
   to the project mailbox. Graph webhooks also need an HTTPS address reachable from the
   internet; if that is refused, poll the mailbox or use Azure Event Hubs.
4. **Assistant:** a Copilot Studio environment, Microsoft 365 Copilot licences (or approved
   pay-as-you-go) for the Retrieval API, and approval for a Copilot connector.

## Tests
    cd backend && pip install -r requirements-dev.txt && pytest
    python e2e/smoke.py http://localhost:3000     # needs a fresh database; see the file

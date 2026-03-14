# FinAgentX v3.0.0 – OAuth2 / Keycloak Security

> **Date:** 2026-03-14  
> **Branch merged:** `release/v3.0.0` → `main`  
> **Tag:** `v3.0.0`

---

## Overview

**FinAgentX v3.0.0** adds a full OAuth2 security layer to the API. All `/api/v1/*` endpoints are now protected with Bearer token authentication. The stack introduces three new services:

- **Keycloak 26.0** — identity provider and token issuer.
- **Traefik v3.2** — reverse proxy with forward-auth middleware.
- **OAuth2 Proxy v7.7.1** — validates Bearer tokens against Keycloak OIDC.

FastAPI also validates JWT claims (issuer, expiry) as defense-in-depth inside the application itself.

This is a **major version bump** because:

- Every API call now requires a valid OAuth2 Bearer token.
- The Docker Compose topology has changed — three new services (`keycloak`, `traefik`, `oauth2-proxy`) are required.
- New secrets and environment variables must be configured before the stack will start.

---

## What's New

### Keycloak Identity Provider (`keycloak/`, `docker-compose.yml`)

| Detail | Value |
|---|---|
| **Image** | `quay.io/keycloak/keycloak:26.0.0` |
| **Realm** | Auto-imported from `keycloak/finagentx-realm.json` |
| **Client** | `finagentx-api` (client-credentials / M2M grant) |
| **Role** | `api-access` realm role mapped to the service account |

- Health check on the `/health/ready` endpoint with a 30 s start period.
- Admin password read from Docker secret (`kc_admin_password`).

### Traefik Reverse Proxy (`traefik/`, `docker-compose.yml`)

- Traefik v3.2 as the public entrypoint on port **80** (configurable via `TRAEFIK_HTTP_PORT`).
- Docker provider auto-discovers services via container labels.
- Dashboard exposed on port **8081** (configurable via `TRAEFIK_DASH_PORT`, dev only).

### OAuth2 Proxy (`docker-compose.yml`)

- `oauth2-proxy` v7.7.1 configured as a Keycloak OIDC forward-auth validator.
- `--skip-jwt-bearer-tokens` enables M2M / API-only token validation (no browser login flow needed).
- `--extra-jwt-issuers` accepts tokens issued by both the internal Docker hostname and the external Keycloak URL.

### ForwardAuth Middleware (Traefik labels on `api` service)

- `oauth-forward-auth` middleware delegates every request to OAuth2 Proxy for token validation.
- `/health` endpoint is excluded from auth via a higher-priority Traefik router (priority 200).

### FastAPI JWT Validation (`src/api/auth.py`)

- `require_oauth2_token` dependency validates Bearer JWT claims (`iss`, `exp`) inside FastAPI.
- JWKS endpoint fetched from Keycloak for future cryptographic verification.
- Bypass mode when `OAUTH2_ENABLED=false` — allows local development without Keycloak running.

### Configuration (`src/config.py`, `.env.example`)

New settings:

| Variable | Description |
|---|---|
| `KEYCLOAK_URL` | Internal Keycloak base URL |
| `KEYCLOAK_REALM` | Keycloak realm name |
| `OAUTH2_ENABLED` | `true` / `false` — toggles JWT validation |

New environment variables / secrets:

| Variable / Secret | Description |
|---|---|
| `KC_ADMIN_USER` | Keycloak admin username |
| `kc_admin_password` | Keycloak admin password (Docker secret) |
| `OAUTH2_CLIENT_ID` | Client ID for the `finagentx-api` client |
| `oauth2_client_secret` | Client secret (Docker secret) |
| `oauth2_cookie_secret` | OAuth2 Proxy cookie secret (Docker secret) |

### Makefile

- `make token` — fetch an access token from Keycloak using the client-credentials grant. Useful for testing authenticated endpoints.

---

## What Changed

- All `/api/v1/*` routes now require a valid OAuth2 Bearer token.
- The `api` service in `docker-compose.yml` now depends on `keycloak` (healthy) and carries Traefik routing labels.
- `httpx` added to `pyproject.toml` dependencies.
- FastAPI app version bumped to `3.0.0`.

---

## Quick Start

```bash
# 1. Clone the repo
git clone git@github.com:yasir-ysq/finagentx.git
cd finagentx

# 2. Create environment and secrets
make env             # creates .env from .env.example
make init-secrets    # creates secrets/ from secrets.example/
# Edit the secret files:
#   secrets/pg_password.txt
#   secrets/openai_api_key.txt
#   secrets/kc_admin_password.txt
#   secrets/oauth2_client_secret.txt
#   secrets/oauth2_cookie_secret.txt

# 3. Start the full stack
make up

# 4. Obtain a token and call the API
make token
curl -H "Authorization: Bearer <TOKEN>" http://localhost/api/v1/documents
```

| Service | URL |
|---|---|
| **API (via Traefik)** | http://localhost |
| **API (direct)** | http://localhost:8000 |
| **Swagger UI** | http://localhost:8000/docs |
| **Keycloak Admin** | http://localhost:8080 |
| **Traefik Dashboard** | http://localhost:8081 |
| **Flower** | http://localhost:5555 (if started) |

---

## Breaking Changes

- **Authentication required** — all `/api/v1/*` endpoints now reject requests without a valid Bearer token. Clients must obtain a token via the Keycloak client-credentials grant (see `make token`).
- **New secrets required** — `kc_admin_password.txt`, `oauth2_client_secret.txt`, and `oauth2_cookie_secret.txt` must exist in `./secrets/` before starting the stack. Run `make init-secrets` and edit the files.
- **New services** — `keycloak`, `traefik`, and `oauth2-proxy` are now part of the Compose stack. Startup time will increase due to Keycloak's health check start period (~30 s).
- **Port 80 in use** — Traefik now binds to port 80 as the public entrypoint. Adjust `TRAEFIK_HTTP_PORT` if that conflicts with your environment.

---

## Known Limitations

- Agent modules (`BillReminder`, `BudgetAnalyzer`, etc.) remain stubs.
- No CI/CD pipeline yet for automated Docker image builds.
- JWKS-based cryptographic token verification is prepared but not fully enforced — current validation checks `iss` and `exp` claims only.
- Jupyter notebook targets have been removed; run notebooks on the host with `uv run jupyter notebook`.

---

## What's Coming Next

- Connector framework (Google Drive, Calendar sync)
- Agent orchestration (autonomous budget & bill tracking)
- Frontend / chat UI
- CI/CD pipeline with automated Docker image publishing

---

## Full Changelog

See [CHANGELOG.md](../../CHANGELOG.md) for the complete list of changes.

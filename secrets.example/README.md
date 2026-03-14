# Secrets directory

This directory contains **placeholder** secret files. To set up your local
development secrets:

```bash
make init-secrets
```

This copies `secrets.example/` → `secrets/` (gitignored). Then edit the files
in `secrets/` with real values.

## Files

| File                     | Used by                                   | Description                        |
|--------------------------|-------------------------------------------|------------------------------------|
| pg_password.txt          | Postgres container, app, scripts          | PostgreSQL password                |
| openai_api_key.txt       | App (when EMBEDDING/LLM_PROVIDER=openai)  | OpenAI API key                     |
| kc_admin_password.txt    | Keycloak container                        | Keycloak admin console password    |
| oauth2_client_secret.txt | OAuth2-Proxy container                    | OIDC client secret                 |
| oauth2_cookie_secret.txt | OAuth2-Proxy container                    | Cookie encryption key (base64, 32B)|

## How it works

- **Docker Compose** mounts these as [Docker secrets](https://docs.docker.com/compose/how-tos/use-secrets/)
  at `/run/secrets/<name>` inside containers.
- **Application code** reads `*_FILE` environment variables (e.g.
  `APP_DB_PASSWORD_FILE=/run/secrets/pg_password`) and loads the secret from
  the file at that path.
- **Cloud environments** (AWS ECS, GCP Cloud Run, Azure Container Apps) mount
  secrets from their native secret managers at the same `/run/secrets/` paths.

## Adding a new secret

1. Add a placeholder file in `secrets.example/` (committed).
2. Add a matching entry to `docker-compose.yml` under `secrets:`.
3. Mount it in the relevant services.
4. In Python, use the `read_secret()` helper from `src/config.py`.

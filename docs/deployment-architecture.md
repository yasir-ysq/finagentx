# FinAgentX - Deployment Architecture

> **Status**: Draft
> **Version**: 0.1
> **Last Updated**: March 2026

## Overview

This document describes how FinAgentX is deployed, including infrastructure, environments, CI/CD, and operations. For system design, see [system-architecture.md](./system-architecture.md). For data design, see [data-architecture.md](./data-architecture.md).

---

## Service Topology

### Current Stack

```mermaid
flowchart TB
    subgraph EXTERNAL["External"]
        USER["👤 User"]
        BROWSER["🌐 Browser"]
    end

    subgraph EDGE["Edge Layer"]
        TRAEFIK["Traefik<br/><i>Reverse Proxy</i><br/>:80, :8081"]
    end

    subgraph AUTH["Auth Layer"]
        OAUTH2_PROXY["OAuth2 Proxy<br/><i>Token Validation</i>"]
        KEYCLOAK["Keycloak<br/><i>Identity Provider</i><br/>:8080"]
    end

    subgraph APP["Application Layer"]
        API["FastAPI<br/><i>API Server</i><br/>:8000"]
        WORKERS["Background Workers<br/><i>Document Processing</i>"]
    end

    subgraph DATA["Data Layer"]
        POSTGRES["PostgreSQL<br/><i>Primary Database</i><br/>:5432"]
        REDIS["Redis<br/><i>Cache + Queue</i><br/>:6379"]
        STORAGE["Object Storage<br/><i>Documents</i>"]
    end

    USER --> BROWSER
    BROWSER --> TRAEFIK
    TRAEFIK -->|"/api/*"| OAUTH2_PROXY
    OAUTH2_PROXY --> API
    TRAEFIK -->|"/auth/*"| KEYCLOAK
    API --> POSTGRES
    API --> REDIS
    API --> STORAGE
    WORKERS --> POSTGRES
    WORKERS --> REDIS
    WORKERS --> STORAGE
```

### Container Architecture

```mermaid
flowchart LR
    subgraph COMPOSE["docker-compose.yml"]
        direction TB
        T["traefik"]
        K["keycloak"]
        O["oauth2-proxy"]
        A["api"]
        W["worker"]
        P["postgres"]
        R["redis"]
    end

    subgraph NETWORKS["Networks"]
        PUB["public<br/><i>external traffic</i>"]
        INT["internal<br/><i>service-to-service</i>"]
    end

    T --- PUB
    T --- INT
    K --- INT
    O --- INT
    A --- INT
    W --- INT
    P --- INT
    R --- INT
```

---

## Environments

### Environment Matrix

| Environment | Purpose | Infrastructure | Data |
|-------------|---------|----------------|------|
| **Local** | Development | docker-compose | Containerized Postgres |
| **CI** | Testing | GitHub Actions | Ephemeral Postgres |
| **Staging** | Pre-production | Same as prod (smaller) | Anonymized prod data |
| **Production** | Live | Full infrastructure | Real data |

### Local Development

All local development happens inside Docker containers. No local Python installation required.

```bash
# Start all services
make up

# View logs
make logs

# Run commands inside containers
make shell  # Open shell in API container
```

```yaml
# docker-compose.override.yml (optional local overrides)
services:
  api:
    environment:
      - OAUTH2_ENABLED=false  # Disable auth for local dev
      - LOG_LEVEL=DEBUG
```

### Environment Variables

| Variable | Local | Staging | Production |
|----------|-------|---------|------------|
| `OAUTH2_ENABLED` | `false` | `true` | `true` |
| `DEBUG` | `true` | `false` | `false` |
| `DATABASE_URL` | `localhost` | `staging-db` | `prod-db` |
| `LOG_LEVEL` | `DEBUG` | `INFO` | `INFO` |
| `KEYCLOAK_URL` | `localhost:8080` | `auth.staging` | `auth.prod` |

---

## CI/CD Pipeline

### Pipeline Overview

```mermaid
flowchart LR
    subgraph TRIGGER["Trigger"]
        PUSH["Push to main"]
        PR["Pull Request"]
        TAG["Version Tag"]
    end

    subgraph BUILD["Build"]
        LINT["Lint & Format"]
        TEST["Unit Tests"]
        DOCKER["Build Image"]
    end

    subgraph VERIFY["Verify"]
        INT_TEST["Integration Tests"]
        SEC_SCAN["Security Scan"]
    end

    subgraph DEPLOY["Deploy"]
        STAGING["Deploy Staging"]
        E2E["E2E Tests"]
        PROD["Deploy Production"]
    end

    PUSH --> LINT
    PR --> LINT
    TAG --> LINT
    LINT --> TEST
    TEST --> DOCKER
    DOCKER --> INT_TEST
    INT_TEST --> SEC_SCAN
    SEC_SCAN --> STAGING
    STAGING --> E2E
    E2E -->|"Tag only"| PROD
```

### GitHub Actions Workflow

```yaml
# .github/workflows/ci.yml
name: CI/CD

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  release:
    types: [published]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run ruff
        run: make lint

  test:
    needs: lint
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_PASSWORD: test
    steps:
      - uses: actions/checkout@v4
      - name: Run tests
        run: make test

  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Build Docker image
        run: docker build -t finagentx:${{ github.sha }} .
      - name: Push to registry
        run: docker push finagentx:${{ github.sha }}

  deploy-staging:
    needs: build
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to staging
        run: ./scripts/deploy.sh staging

  deploy-production:
    needs: deploy-staging
    if: github.event_name == 'release'
    runs-on: ubuntu-latest
    environment: production
    steps:
      - name: Deploy to production
        run: ./scripts/deploy.sh production
```

### Deployment Strategy

| Strategy | When | Rollback |
|----------|------|----------|
| **Rolling** | Default | Automatic on health check failure |
| **Blue-Green** | Major releases | Instant switch back |
| **Canary** | Risky changes | Gradual rollout, quick rollback |

---

## Infrastructure

### Docker Images

| Image | Base | Size Target |
|-------|------|-------------|
| `finagentx-api` | `python:3.12-slim` | < 500MB |
| `finagentx-worker` | `python:3.12-slim` | < 500MB |

### Resource Allocation

| Service | CPU | Memory | Replicas |
|---------|-----|--------|----------|
| API | 0.5 - 2 | 512MB - 2GB | 2-4 |
| Worker | 1 - 4 | 1GB - 4GB | 1-2 |
| PostgreSQL | 1 - 4 | 2GB - 8GB | 1 (+ replica) |
| Redis | 0.25 | 256MB - 1GB | 1 |
| Keycloak | 0.5 - 1 | 512MB - 1GB | 1 |
| Traefik | 0.25 | 128MB | 1 |

### Networking

```mermaid
flowchart TB
    subgraph INTERNET["Internet"]
        USERS["Users"]
    end

    subgraph EDGE["Edge"]
        LB["Load Balancer<br/>:443"]
        WAF["WAF"]
    end

    subgraph VPC["VPC 10.0.0.0/16"]
        subgraph PUBLIC["Public Subnet"]
            TRAEFIK["Traefik"]
        end

        subgraph PRIVATE["Private Subnet"]
            APP["API + Workers"]
            AUTH["Keycloak"]
        end

        subgraph DATA_SUB["Data Subnet"]
            DB["PostgreSQL"]
            CACHE["Redis"]
        end
    end

    USERS --> LB
    LB --> WAF
    WAF --> TRAEFIK
    TRAEFIK --> APP
    TRAEFIK --> AUTH
    APP --> DB
    APP --> CACHE
```

---

## Observability

### Logging

```mermaid
flowchart LR
    subgraph APPS["Applications"]
        API["API"]
        WORKER["Worker"]
    end

    subgraph COLLECT["Collection"]
        FLUENTD["Fluentd"]
    end

    subgraph STORE["Storage"]
        ES["Elasticsearch"]
    end

    subgraph VIEW["Visualization"]
        KIBANA["Kibana"]
    end

    API -->|"JSON logs"| FLUENTD
    WORKER -->|"JSON logs"| FLUENTD
    FLUENTD --> ES
    ES --> KIBANA
```

### Log Format

```json
{
  "timestamp": "2026-03-22T21:20:00Z",
  "level": "INFO",
  "service": "api",
  "trace_id": "abc123",
  "user_id": "user-456",
  "message": "Document processed",
  "document_id": "doc-789",
  "duration_ms": 1234
}
```

### Metrics

| Metric | Type | Alert Threshold |
|--------|------|-----------------|
| `http_requests_total` | Counter | N/A |
| `http_request_duration_seconds` | Histogram | p99 > 2s |
| `documents_processed_total` | Counter | N/A |
| `document_processing_duration_seconds` | Histogram | p99 > 60s |
| `db_connections_active` | Gauge | > 80% pool |
| `queue_depth` | Gauge | > 1000 |

### Dashboards

```mermaid
flowchart LR
    subgraph METRICS["Metrics"]
        PROM["Prometheus"]
    end

    subgraph VIZ["Visualization"]
        GRAFANA["Grafana"]
    end

    subgraph ALERT["Alerting"]
        AM["Alertmanager"]
        SLACK["Slack"]
        PD["PagerDuty"]
    end

    PROM --> GRAFANA
    PROM --> AM
    AM --> SLACK
    AM --> PD
```

### Health Checks

```yaml
# Kubernetes-style health probes
healthcheck:
  # Liveness: Is the process alive?
  liveness:
    path: /health/live
    interval: 10s
    timeout: 5s

  # Readiness: Can it accept traffic?
  readiness:
    path: /health/ready
    interval: 5s
    timeout: 3s

  # Startup: Has it finished starting?
  startup:
    path: /health/startup
    interval: 5s
    failureThreshold: 30
```

---

## Security

### Secrets Management

| Secret | Storage | Rotation |
|--------|---------|----------|
| Database credentials | Docker secrets / Vault | 90 days |
| Keycloak admin | Docker secrets | Manual |
| OAuth2 client secret | Docker secrets / Vault | 90 days |
| API keys (Plaid, etc.) | Vault | Per provider |

### Network Security

```mermaid
flowchart TB
    subgraph EXTERNAL["External (Untrusted)"]
        USER["User"]
    end

    subgraph DMZ["DMZ"]
        LB["Load Balancer<br/>TLS Termination"]
    end

    subgraph INTERNAL["Internal (Trusted)"]
        APP["Application"]
        DB["Database"]
    end

    USER -->|"HTTPS :443"| LB
    LB -->|"HTTP :8000"| APP
    APP -->|"PostgreSQL :5432"| DB
```

### Security Checklist

- [ ] TLS 1.3 for all external connections
- [ ] mTLS for service-to-service (optional)
- [ ] Database connections encrypted
- [ ] Secrets never in environment variables (use files/Vault)
- [ ] Container images scanned for vulnerabilities
- [ ] Non-root container users
- [ ] Read-only file systems where possible
- [ ] Network policies restricting traffic

---

## Scaling & Reliability

### Horizontal Scaling

| Service | Scaling Trigger | Min | Max |
|---------|-----------------|-----|-----|
| API | CPU > 70% or RPS > 100/instance | 2 | 10 |
| Worker | Queue depth > 100 | 1 | 5 |

### High Availability

```mermaid
flowchart TB
    subgraph AZ1["Availability Zone 1"]
        API1["API"]
        WORKER1["Worker"]
        DB_PRIMARY["PostgreSQL Primary"]
    end

    subgraph AZ2["Availability Zone 2"]
        API2["API"]
        WORKER2["Worker"]
        DB_REPLICA["PostgreSQL Replica"]
    end

    LB["Load Balancer"]

    LB --> API1
    LB --> API2
    DB_PRIMARY -->|"Streaming Replication"| DB_REPLICA
```

### Disaster Recovery

| Component | RPO | RTO | Strategy |
|-----------|-----|-----|----------|
| Database | 1 hour | 4 hours | Automated backups + PITR |
| Documents | 24 hours | 8 hours | S3 cross-region replication |
| Config | 0 | 1 hour | Git + Infrastructure as Code |

### SLOs

| SLO | Target | Measurement |
|-----|--------|-------------|
| Availability | 99.9% | Uptime of /health endpoint |
| Latency (p99) | < 500ms | API response time |
| Error rate | < 0.1% | 5xx responses / total |
| Document processing | < 5 min | Upload to processed |

---

## Runbooks

### Common Operations

#### Deploy New Version

```bash
# 1. Build and push image
make docker-build docker-push VERSION=1.2.3

# 2. Deploy to staging
make deploy-staging VERSION=1.2.3

# 3. Run smoke tests
make smoke-test ENV=staging

# 4. Deploy to production
make deploy-prod VERSION=1.2.3
```

#### Rollback

```bash
# Immediate rollback to previous version
make rollback ENV=production

# Rollback to specific version
make deploy-prod VERSION=1.2.2
```

#### Database Migration

```bash
# 1. Backup database
make db-backup ENV=production

# 2. Run migration
make db-migrate ENV=production

# 3. Verify
make db-verify ENV=production
```

### Incident Response

```mermaid
flowchart TD
    ALERT["Alert Triggered"]
    ACK["Acknowledge"]
    ASSESS["Assess Impact"]

    ASSESS -->|"High"| INCIDENT["Declare Incident"]
    ASSESS -->|"Low"| FIX["Fix & Monitor"]

    INCIDENT --> MITIGATE["Mitigate"]
    MITIGATE --> COMMUNICATE["Communicate"]
    COMMUNICATE --> RESOLVE["Resolve"]
    RESOLVE --> POSTMORTEM["Post-mortem"]

    ALERT --> ACK
    ACK --> ASSESS
```

---

## Open Questions

1. **Cloud provider**: AWS, GCP, or self-hosted?
2. **Kubernetes**: When to migrate from docker-compose?
3. **CDN**: CloudFlare or cloud-native CDN?
4. **Managed services**: RDS vs self-managed PostgreSQL?

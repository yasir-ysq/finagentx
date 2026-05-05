# FinAgentX - Data Architecture

> **Status**: Draft
> **Version**: 0.1
> **Last Updated**: March 2026

## Overview

This document describes how data flows through FinAgentX, how it's stored, and how it's governed. For the high-level system architecture, see [system-architecture.md](./system-architecture.md).

---

## Data Flow

### End-to-End Pipeline

```mermaid
flowchart LR
    subgraph INGEST["Ingestion"]
        UPLOAD["File Upload"]
        EMAIL["Email Import"]
        PLAID["Plaid API"]
    end

    subgraph PROCESS["Processing"]
        QUEUE["Job Queue"]
        OCR["OCR"]
        EXTRACT["Extraction"]
    end

    subgraph STORE["Storage"]
        RAW["Raw Documents<br/>(S3/Local)"]
        PG["PostgreSQL<br/>(Structured)"]
        VEC["Vector Store<br/>(Embeddings)"]
    end

    subgraph SERVE["Serving"]
        API["API Layer"]
        AGENTS["Agents"]
    end

    INGEST --> QUEUE
    QUEUE --> OCR
    OCR --> EXTRACT
    EXTRACT --> RAW
    EXTRACT --> PG
    EXTRACT --> VEC
    PG --> API
    VEC --> AGENTS
    PG --> AGENTS
```

### Data Lineage

| Data Element | Source | Transformations | Destination |
|--------------|--------|-----------------|-------------|
| Raw document | File upload, Email | None | Object storage |
| Document text | Raw document | OCR, PDF extraction | Vector store |
| Transactions | Bank statement | Parsing, categorization | PostgreSQL |
| Bills | Invoice, Email | Due date extraction | PostgreSQL |
| Embeddings | Document text | Embedding model | Vector store |

---

## Storage Design

### PostgreSQL Schema

```mermaid
erDiagram
    users ||--o{ accounts : owns
    users ||--o{ documents : uploads
    accounts ||--o{ transactions : contains
    accounts ||--o{ investments : holds
    documents ||--o{ transactions : extracted_from
    documents ||--o{ bills : extracted_from

    users {
        uuid id PK
        string email UK
        string keycloak_id UK
        timestamp created_at
        timestamp updated_at
    }

    accounts {
        uuid id PK
        uuid user_id FK
        string name
        enum type "checking, savings, credit, investment"
        string institution
        decimal balance
        string currency "default: USD"
        timestamp last_synced_at
    }

    documents {
        uuid id PK
        uuid user_id FK
        string filename
        string storage_path
        enum type "bank_statement, invoice, receipt, tax_form, other"
        enum status "pending, processing, completed, failed"
        jsonb metadata
        timestamp uploaded_at
        timestamp processed_at
    }

    transactions {
        uuid id PK
        uuid account_id FK
        uuid document_id FK "nullable"
        date transaction_date
        decimal amount "precision: 12,2"
        string merchant
        string description
        string category
        jsonb raw_data
        timestamp created_at
    }

    bills {
        uuid id PK
        uuid user_id FK
        uuid document_id FK "nullable"
        string payee
        decimal amount
        date due_date
        boolean is_recurring
        string recurrence_pattern "nullable"
        enum status "pending, paid, overdue"
        timestamp created_at
        timestamp updated_at
    }

    investments {
        uuid id PK
        uuid account_id FK
        string symbol
        string name
        decimal shares "precision: 12,6"
        decimal cost_basis "precision: 12,2"
        decimal current_price "precision: 12,2"
        timestamp price_updated_at
    }
```

### Indexes

```sql
-- Performance-critical indexes
CREATE INDEX idx_transactions_account_date ON transactions(account_id, transaction_date DESC);
CREATE INDEX idx_transactions_category ON transactions(category);
CREATE INDEX idx_bills_user_due_date ON bills(user_id, due_date);
CREATE INDEX idx_bills_status ON bills(status) WHERE status != 'paid';
CREATE INDEX idx_documents_user_status ON documents(user_id, status);
```

### Partitioning Strategy

| Table | Partition Key | Retention |
|-------|---------------|-----------|
| `transactions` | `transaction_date` (monthly) | 7 years |
| `documents` | `uploaded_at` (monthly) | Indefinite |

---

## Vector Store

### Embedding Strategy

| Content Type | Chunking | Embedding Model | Dimensions |
|--------------|----------|-----------------|------------|
| Document text | 512 tokens, 50 overlap | `text-embedding-3-small` | 1536 |
| Transaction descriptions | Per transaction | Same | 1536 |

### Vector Schema (pgvector)

```sql
CREATE TABLE document_embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding vector(1536) NOT NULL,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_embeddings_vector ON document_embeddings
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
```

### Similarity Search

```sql
-- Find similar documents for RAG context
SELECT d.filename, de.content, de.embedding <=> $1 AS distance
FROM document_embeddings de
JOIN documents d ON d.id = de.document_id
WHERE d.user_id = $2
ORDER BY de.embedding <=> $1
LIMIT 5;
```

---

## Data Quality

### Validation Rules

| Field | Rule | Action on Failure |
|-------|------|-------------------|
| `transaction.amount` | Non-zero, reasonable range (-1M to 1M) | Flag for review |
| `transaction.date` | Not in future, within 10 years | Reject |
| `bill.due_date` | Not more than 1 year in future | Warn |
| `document.type` | Must be classifiable | Default to "other" |

### Deduplication

```mermaid
flowchart TD
    NEW["New Transaction"]
    HASH["Compute Hash<br/>(date + amount + merchant)"]
    CHECK{"Exists in<br/>last 30 days?"}
    SKIP["Skip / Mark Duplicate"]
    INSERT["Insert"]

    NEW --> HASH
    HASH --> CHECK
    CHECK -->|Yes| SKIP
    CHECK -->|No| INSERT
```

### Audit Trail

```sql
CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    entity_type VARCHAR(50) NOT NULL,
    entity_id UUID NOT NULL,
    action VARCHAR(20) NOT NULL, -- 'create', 'update', 'delete'
    old_values JSONB,
    new_values JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);
```

---

## Data Access Patterns

### Common Queries

| Query | Frequency | Optimization |
|-------|-----------|--------------|
| Get transactions by account + date range | Very High | Composite index, partition pruning |
| Get upcoming bills | High | Partial index on status |
| Search transactions by merchant | Medium | Full-text search / trigram |
| RAG context retrieval | High | IVFFlat vector index |

### Caching Strategy

| Data | Cache | TTL | Invalidation |
|------|-------|-----|--------------|
| Account balances | Redis | 5 min | On transaction insert |
| Bill summaries | Redis | 1 hour | On bill update |
| User preferences | Redis | 24 hours | On update |
| Embeddings | None | N/A | Immutable |

---

## Security & Compliance

### Data Classification

| Classification | Examples | Handling |
|----------------|----------|----------|
| **PII** | Email, name | Encrypted at rest, masked in logs |
| **Financial** | Transactions, balances | Encrypted, access logged |
| **Sensitive** | Account numbers | Encrypted, never logged |
| **Public** | Categories, merchants | Standard handling |

### Encryption

- **At rest**: PostgreSQL with `pgcrypto`, S3 server-side encryption
- **In transit**: TLS 1.3 for all connections
- **Application-level**: Sensitive fields encrypted before storage

### Retention Policy

| Data Type | Retention | Reason |
|-----------|-----------|--------|
| Transactions | 7 years | Tax compliance |
| Raw documents | User-controlled | User data ownership |
| Audit logs | 3 years | Security compliance |
| Embeddings | Tied to document | Deleted with document |

---

## Performance & Scaling

### Connection Pooling

```yaml
# PgBouncer configuration
pool_mode: transaction
max_client_conn: 1000
default_pool_size: 20
```

### Read Replicas

```mermaid
flowchart LR
    APP["Application"]
    PRIMARY["Primary DB<br/>(Writes)"]
    REPLICA1["Replica 1<br/>(Reads)"]
    REPLICA2["Replica 2<br/>(Analytics)"]

    APP -->|"INSERT, UPDATE"| PRIMARY
    APP -->|"SELECT"| REPLICA1
    PRIMARY -->|"Streaming Replication"| REPLICA1
    PRIMARY -->|"Streaming Replication"| REPLICA2
```

### Monitoring

| Metric | Alert Threshold |
|--------|-----------------|
| Query latency (p99) | > 500ms |
| Connection pool usage | > 80% |
| Storage growth rate | > 10GB/day |
| Replication lag | > 10 seconds |

---

## Migration Strategy

### Alembic Conventions

- One migration per logical change
- Always include `downgrade()` function
- Test migrations on staging before production
- Naming: `YYYYMMDD_HHMM_description.py`

### Zero-Downtime Migrations

1. Add new columns as nullable
2. Deploy code that writes to both old and new
3. Backfill data
4. Deploy code that reads from new
5. Drop old columns (separate migration)

---

## Open Questions

1. **Vector store choice**: pgvector vs dedicated (Qdrant, Pinecone)?
2. **Time-series optimization**: TimescaleDB for transactions?
3. **Multi-tenancy**: Schema-per-user vs row-level security?
4. **Backup frequency**: Hourly vs daily for financial data?

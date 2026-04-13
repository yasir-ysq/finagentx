# FinAgentX - Proposed Architecture

> **Status**: Proposed
> **Version**: 0.1
> **Last Updated**: March 2026

## Vision

FinAgentX is an **agentic AI application for personal finance**. It ingests financial documents, extracts structured data, and provides intelligent agents that help users manage bills, analyze budgets, and track investments.

---

## Architecture Overview

### High-Level Flow

```mermaid
flowchart TB
    subgraph INGESTION["📥 INGESTION LAYER"]
        direction LR
        UPLOAD["📄 File Upload<br/><i>PDFs, images</i>"]
        EMAIL["📧 Email Import<br/><i>IMAP/Gmail</i>"]
        BANK["🏦 Bank APIs<br/><i>Plaid</i>"]
        FUTURE["🔮 Future<br/><i>Brokerage, Crypto</i>"]
    end

    subgraph PROCESSOR["⚙️ FINANCE DOCUMENT PROCESSOR"]
        direction TB
        subgraph COMPONENTS["Processing Components"]
            direction LR
            CLASSIFIER["🏷️ Document<br/>Classifier"]
            OCR["👁️ OCR<br/>Engine"]
            PARSER["📊 Statement<br/>Parser"]
        end
        EXTRACTION["🔍 EXTRACTION PIPELINE<br/><i>Transactions • Bills • Investments • Tax Items</i>"]
        COMPONENTS --> EXTRACTION
    end

    subgraph STORAGE["💾 STORAGE LAYER"]
        direction LR
        POSTGRES["🐘 PostgreSQL<br/><i>Structured Data</i><br/>transactions, bills,<br/>accounts, investments"]
        VECTOR["🧠 Vector Store<br/><i>RAG</i><br/>embeddings,<br/>semantic search"]
    end

    subgraph AGENTS["🤖 AGENTIC LAYER"]
        direction LR
        BILL["💸 Bill<br/>Reminder"]
        BUDGET["📈 Budget<br/>Analyzer"]
        INVEST["📊 Investment<br/>Tracker"]
        FUTURE_AGENTS["🔮 Future<br/>Agents"]
    end

    subgraph API["🌐 API LAYER (FastAPI + OAuth2)"]
        direction LR
        ENDPOINTS["/api/v1/documents<br/>/api/v1/transactions<br/>/api/v1/bills<br/>/api/v1/budget<br/>/api/v1/investments<br/>/api/v1/chat"]
    end

    INGESTION --> PROCESSOR
    PROCESSOR --> STORAGE
    STORAGE --> AGENTS
    AGENTS --> API
```

### Document Processing Flow

```mermaid
flowchart LR
    subgraph INPUT["Input"]
        PDF["📄 PDF"]
        IMG["🖼️ Image"]
        TXT["📝 Text"]
    end

    subgraph CLASSIFY["Classify"]
        C{"Document<br/>Type?"}
    end

    subgraph PROCESS["Process"]
        BANK_STMT["🏦 Bank Statement<br/>Parser"]
        INVOICE["🧾 Invoice<br/>Parser"]
        RECEIPT["🧾 Receipt<br/>Parser"]
        TAX["📋 Tax Form<br/>Parser"]
    end

    subgraph EXTRACT["Extract"]
        TXN["💳 Transactions"]
        BILLS["📅 Bills"]
        INV["📈 Investments"]
    end

    subgraph STORE["Store"]
        DB[(PostgreSQL)]
        VEC[(Vector DB)]
    end

    INPUT --> C
    C -->|"Bank Statement"| BANK_STMT
    C -->|"Invoice"| INVOICE
    C -->|"Receipt"| RECEIPT
    C -->|"Tax Form"| TAX

    BANK_STMT --> TXN
    INVOICE --> BILLS
    RECEIPT --> TXN
    TAX --> INV

    TXN --> DB
    BILLS --> DB
    INV --> DB
    TXN --> VEC
```

### Agent Interaction Flow

```mermaid
flowchart TB
    USER["👤 User"]

    subgraph CHAT["Chat Interface"]
        API_CHAT["/api/v1/chat"]
    end

    subgraph ROUTING["Agent Router"]
        ROUTER{"Intent<br/>Detection"}
    end

    subgraph AGENTS["Agents"]
        BILL["💸 Bill Reminder<br/><i>Due dates, payments</i>"]
        BUDGET["📈 Budget Analyzer<br/><i>Spending, trends</i>"]
        INVEST["📊 Investment Tracker<br/><i>Portfolio, performance</i>"]
    end

    subgraph DATA["Data Sources"]
        DB[(Structured Data)]
        VEC[(Vector Store)]
    end

    USER <-->|"Natural Language"| API_CHAT
    API_CHAT --> ROUTER
    ROUTER -->|"Bill question"| BILL
    ROUTER -->|"Budget question"| BUDGET
    ROUTER -->|"Investment question"| INVEST

    BILL <--> DB
    BUDGET <--> DB
    INVEST <--> DB
    BILL <--> VEC
    BUDGET <--> VEC
    INVEST <--> VEC
```

### Data Model

```mermaid
erDiagram
    DOCUMENT ||--o{ TRANSACTION : contains
    DOCUMENT ||--o{ BILL : contains
    ACCOUNT ||--o{ TRANSACTION : has
    ACCOUNT ||--o{ INVESTMENT : holds

    DOCUMENT {
        uuid id PK
        string filename
        string type
        timestamp uploaded_at
        timestamp processed_at
        string status
    }

    TRANSACTION {
        uuid id PK
        date date
        decimal amount
        string merchant
        string category
        uuid account_id FK
        uuid document_id FK
    }

    BILL {
        uuid id PK
        string payee
        decimal amount
        date due_date
        boolean recurring
        string status
        uuid document_id FK
    }

    ACCOUNT {
        uuid id PK
        string name
        string type
        string institution
        decimal balance
    }

    INVESTMENT {
        uuid id PK
        string symbol
        decimal shares
        decimal cost_basis
        uuid account_id FK
    }
```

---

## Layer Details

### 1. Ingestion Layer

The entry points for financial data into the system.

| Source | Priority | Description |
|--------|----------|-------------|
| **File Upload** | P0 (MVP) | Direct upload of PDFs, images (bank statements, receipts, invoices) |
| **Email Import** | P1 | Parse emails for bills, receipts, statements (IMAP or Gmail API) |
| **Plaid Integration** | P1 | Real-time bank transaction data via Plaid API |
| **Brokerage APIs** | P2 | Portfolio data from brokerages (Alpaca, Schwab, etc.) |

### 2. Finance Document Processor

The intelligence layer that understands financial documents.

#### Document Classifier
Identifies document type to route to appropriate parser:
- Bank statements
- Credit card statements
- Invoices/bills
- Receipts
- Tax forms (W-2, 1099, etc.)
- Brokerage statements

#### OCR Engine
Handles non-text documents:
- Scanned PDFs
- Photos of receipts
- Screenshots

#### Statement Parser
Format-specific parsers for structured extraction:
- Major bank statement formats
- Credit card statement formats
- Brokerage statement formats

#### Extraction Pipeline
Extracts structured financial data:
- **Transactions**: date, amount, merchant, category, account
- **Bills**: payee, amount, due date, recurring flag
- **Investments**: symbol, shares, price, value, gain/loss

### 3. Storage Layer

#### Structured Data (PostgreSQL)
Relational storage for extracted financial data:

```sql
-- Core tables
transactions (id, date, amount, merchant, category, account_id, document_id)
bills (id, payee, amount, due_date, recurring, status, document_id)
accounts (id, name, type, institution, balance)
investments (id, symbol, shares, cost_basis, account_id)
documents (id, filename, type, uploaded_at, processed_at, status)
```

#### Vector Store
Embeddings for semantic search and RAG:
- Document text embeddings
- Transaction descriptions for similarity search
- Agent context retrieval

### 4. Agentic Layer

AI agents that provide financial intelligence.

| Agent | Purpose | Key Features |
|-------|---------|--------------|
| **Bill Reminder** | Never miss a payment | Due date alerts, payment tracking, recurring detection |
| **Budget Analyzer** | Understand spending | Category breakdown, trends, budget vs actual |
| **Investment Tracker** | Monitor portfolio | Holdings view, performance, rebalancing suggestions |
| **Tax Assistant** (future) | Simplify taxes | Deduction tracking, document organization |
| **Savings Coach** (future) | Build wealth | Goal tracking, savings recommendations |

### 5. API Layer

RESTful API secured with OAuth2 (Keycloak).

#### OAuth 2.0 Flows

FinAgentX implements two distinct OAuth 2.0 flows for different purposes:

##### #1 Keycloak OAuth 2.0 (Machine-to-Machine)
- **Grant Type**: Client-Credentials Grant
- **Purpose**: Secures FinAgentX API endpoints
- **Flow**: Service-to-service authentication
- **Implementation**:
  - `src/api/auth.py` - validates JWT tokens via `require_oauth2_token` dependency
  - Traefik + OAuth2 Proxy validate at edge (defense-in-depth)
  - Keycloak 26.0 as identity provider
- **Use Case**: External services/clients calling `/api/v1/*` endpoints
- **Config**: `KEYCLOAK_URL`, `KEYCLOAK_REALM`, `OAUTH2_ENABLED`
- **Token**: Access token (JWT) for API authorization

##### #2 Google OAuth 2.0 (User Consent)
- **Grant Type**: Authorization Code Flow
- **Purpose**: Authorizes access to user's Google Drive/Calendar data
- **Flow**: User grants consent via browser, app receives access/refresh tokens
- **Implementation**:
  - `connectors/google_drive/drive.py` - Google Drive OAuth
  - `connectors/google_calendar/calendar.py` - Google Calendar OAuth
  - Tokens stored in `OAuthToken` database table (per `user_email`)
- **Use Case**: End users granting permission to access their Google account data
- **Config**: `CONNECTOR_GOOGLE_OAUTH_CLIENT_ID`, `CONNECTOR_GOOGLE_OAUTH_CLIENT_SECRET`, `CONNECTOR_GOOGLE_AUTH_MODE`
- **Token**: Access/refresh tokens for Google API calls

Both are OAuth 2.0 flows with different grant types for different purposes.

---

## Implementation Phases

### Phase 1: Foundation (MVP)
- [ ] File upload endpoint for financial documents
- [ ] Basic document classifier (bank statement vs invoice vs receipt)
- [ ] PDF text extraction
- [ ] Simple transaction extraction (date, amount, description)
- [ ] PostgreSQL schema for transactions, documents
- [ ] Basic bill reminder agent (manual bill entry)

### Phase 2: Intelligence
- [ ] OCR for scanned documents
- [ ] Statement parser for major banks
- [ ] Transaction categorization (ML-based)
- [ ] Vector store integration for RAG
- [ ] Budget analyzer agent with spending insights

### Phase 3: Connectivity
- [ ] Plaid integration for real-time transactions
- [ ] Email import for bills/receipts
- [ ] Investment tracker with brokerage data
- [ ] Multi-account support

### Phase 4: Advanced
- [ ] Tax document processing
- [ ] Tax assistant agent
- [ ] Savings coach agent
- [ ] Mobile app / notifications

---

## Technology Stack

| Component | Technology | Notes |
|-----------|------------|-------|
| **API** | FastAPI | Already in place |
| **Auth** | Keycloak + OAuth2 | Already in place |
| **Database** | PostgreSQL | Already in place |
| **Vector Store** | pgvector or Qdrant | TBD |
| **OCR** | Tesseract or AWS Textract | TBD |
| **PDF Parsing** | PyMuPDF, pdfplumber | TBD |
| **ML/Categorization** | scikit-learn, transformers | TBD |
| **Bank API** | Plaid | Future |
| **LLM** | OpenAI / local models | For agents |

---

## What We're NOT Building (Scope)

- ❌ Generic document management (Google Drive clone)
- ❌ Calendar/scheduling features
- ❌ General-purpose file sync
- ❌ Social features
- ❌ Accounting software (QuickBooks replacement)

---

## Success Metrics

1. **Document Processing**: 90%+ accuracy on transaction extraction from bank statements
2. **Bill Detection**: Correctly identify due dates and amounts from uploaded bills
3. **User Value**: Users can answer "Where did my money go this month?" via the app
4. **Agent Utility**: Bill reminder prevents at least one missed payment per user

---

## Open Questions

1. **OCR Provider**: Self-hosted Tesseract vs cloud (AWS Textract, Google Vision)?
2. **Bank Statement Formats**: Start with top 5 banks or build generic parser?
3. **Plaid Costs**: When to introduce Plaid given per-user costs?
4. **LLM Choice**: OpenAI API vs self-hosted models for agents?

---

## References

- [Plaid API Documentation](https://plaid.com/docs/)
- [pdfplumber for PDF extraction](https://github.com/jsvine/pdfplumber)
- [pgvector for embeddings](https://github.com/pgvector/pgvector)

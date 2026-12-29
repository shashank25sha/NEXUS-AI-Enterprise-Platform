# NEXUS Architecture and Flowcharts

This document complements the existing `docs/ARCHITECTURE.md`. It adds visual architecture and workflow diagrams without replacing the original technical design document.

## 1. High-Level Platform Architecture

```mermaid
flowchart TB
    subgraph Client["Client Layer"]
      Browser["Web Browser"]
      UI["React + TypeScript + Vite"]
    end

    subgraph App["Application Layer"]
      API["FastAPI API"]
      Auth["Authentication / Tenant Controls"]
      Docs["Document Intelligence"]
      Knowledge["Knowledge / Retrieval"]
      Structured["Structured Data APIs"]
      Assistant["AI Assistant Services"]
      Agents["Agents / Workflows"]
      Admin["Enterprise Control Plane"]
    end

    subgraph Persistence["Persistence and Runtime"]
      DB[("PostgreSQL 16 + pgvector")]
      Cache[("Redis 7")]
      Migrations["Alembic Migrations"]
    end

    subgraph Integrations["External Services"]
      Providers["AI Model Providers / External APIs"]
    end

    Browser --> UI --> API
    API --> Auth
    API --> Docs
    API --> Knowledge
    API --> Structured
    API --> Assistant
    API --> Agents
    API --> Admin
    Auth --> DB
    Docs --> DB
    Knowledge --> DB
    Structured --> DB
    Assistant --> DB
    Agents --> DB
    API --> Cache
    Assistant --> Providers
    DB --- Migrations
```

## 2. Document and Knowledge Workflow

```mermaid
flowchart LR
    Upload["Document Upload"] --> Validate["Validate Request / File"]
    Validate --> Extract["Extract Text / Metadata"]
    Extract --> Store["Persist Document Metadata"]
    Store --> Index["Knowledge Processing / Indexing"]
    Index --> Search["Retrieval on User Query"]
    Query["User Question"] --> Search
    Search --> Context["Relevant Context"]
    Context --> Generate["AI Response Generation"]
    Generate --> Answer["Answer / Result to User"]
```

This is a conceptual workflow; individual processing stages and supported file types depend on the implementation and configuration.

## 3. Tenant-Aware Request Path

```mermaid
sequenceDiagram
    actor User
    participant UI as React Frontend
    participant API as FastAPI
    participant Auth as Auth / Tenant Context
    participant DB as PostgreSQL

    User->>UI: Submit request
    UI->>API: API request + auth context
    API->>Auth: Authenticate and resolve tenant
    Auth-->>API: User identity / tenant scope
    API->>DB: Query using authorized scope
    DB-->>API: Scoped result
    API-->>UI: Response
    UI-->>User: Render result
```

Every data-access path must enforce authorization and tenant scope server-side. Frontend filtering alone is not a security boundary.

## 4. AI Assistant / Workflow Approval Concept

```mermaid
flowchart TD
    Request["User Request"] --> Route["Classify / Route Task"]
    Route --> Simple["Low-Risk Assistant Task"]
    Route --> Agent["Agent or Multi-Step Workflow"]
    Simple --> Execute["Execute within granted scope"]
    Agent --> Plan["Build Action Plan"]
    Plan --> Risk{"Sensitive, external, financial,\nor destructive action?"}
    Risk -->|No| Execute
    Risk -->|Yes| Preview["Show Action Preview"]
    Preview --> Approval{"Human Approval"}
    Approval -->|Approved| Execute
    Approval -->|Rejected| Stop["Cancel / Return Safely"]
    Execute --> Verify["Verify / Log Result"]
    Verify --> Response["Report Outcome"]
```

This diagram expresses a control principle and should not be interpreted as proof that every action currently uses this exact approval path.

## 5. Local Docker Development

```mermaid
flowchart LR
    Dev["Developer Workstation"] --> Compose["Docker Compose"]
    Compose --> Frontend["Frontend Container"]
    Compose --> Backend["FastAPI Container"]
    Compose --> Postgres[("PostgreSQL + pgvector")]
    Compose --> Redis[("Redis")]
    Frontend --> Backend
    Backend --> Postgres
    Backend --> Redis
```

## Related Documents

- [`../ARCHITECTURE.md`](../ARCHITECTURE.md)
- [`../DEPLOYMENT.md`](../DEPLOYMENT.md)
- [`../TENANT_SECURITY.md`](../TENANT_SECURITY.md)
- [`../DESIGN_SYSTEM.md`](../DESIGN_SYSTEM.md)
- [`../NATIVE_CONVERSATIONAL_ENGINE.md`](../NATIVE_CONVERSATIONAL_ENGINE.md)

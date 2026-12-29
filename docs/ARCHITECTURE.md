# NEXUS Architecture — v0.1.0

## Product goal
A single enterprise knowledge platform that can serve multiple organisations and
industries without embedding industry-specific business logic in the core platform.

## Architectural layers

1. **Experience layer** — React + TypeScript workspace UI.
2. **API layer** — FastAPI endpoints, request validation and service orchestration.
3. **Core platform** — organisation/workspace management, identity, document lifecycle,
   audit events and configuration.
4. **Intelligence layer**
   - Knowledge retrieval: ingestion, parsing, chunking, embeddings, vector/hybrid search,
     reranking and grounded answer generation.
   - Structured analytics: governed SQL/query planning, schema metadata, safe execution
     and result explanation.
   - Agent workflows: stateful multi-step workflows, approvals and tool routing.
5. **Data layer** — PostgreSQL/pgvector, Redis and object storage.

## Multi-tenant design principles
- Every tenant-owned record must carry an organisation/tenant identifier.
- Tenant context must be derived from authenticated identity, never trusted from a
  client-supplied arbitrary tenant ID.
- Enforce tenant scoping in service and database access layers.
- Use PostgreSQL row-level security as a defence-in-depth control when the schema is
  introduced.
- Object storage paths and vector retrieval must be tenant-scoped.
- Add automated cross-tenant access tests before production readiness.

## Retrieval and analytics routing
- Policy, contract, handbook and narrative questions generally use RAG.
- Exact totals, counts, trends and aggregations generally use structured query execution.
- Questions combining both should invoke both paths and cite each source type.
- The LLM must not be given unrestricted database credentials or arbitrary SQL execution.

## Initial infrastructure
- PostgreSQL 16 with pgvector extension
- Redis 7
- FastAPI backend
- React + TypeScript frontend
- Docker Compose local orchestration

## Planned services (not implemented in v0.1.0)
- Authentication and identity provider integration
- Tenant and membership management
- Document ingestion workers
- Object storage integration
- Embedding generation
- Vector and hybrid retrieval
- SQL analytics engine
- LangGraph agent orchestration
- Evaluation and observability

## Five reference industries
1. Banking — NexusBank
2. Technology — TechNova Solutions
3. Logistics — SwiftMove Logistics
4. E-commerce — ShopSphere
5. Healthcare operations — MediCore Healthcare

These are demo tenants for synthetic data only. No real personal, financial or patient
records should be used.

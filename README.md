# NEXUS — Enterprise AI Platform

> **Innovate. Connect. Transcend.**  
> An AI-powered, multi-industry enterprise platform for knowledge management, document intelligence, structured data, analytics, and intelligent workflows.

<p align="center">
  <img src="frontend/public/brand/wordmark-dark.png" alt="NEXUS" width="360" />
</p>

<p align="center">
  <strong>Unified enterprise intelligence • Secure multi-tenancy • AI-assisted workflows</strong>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-FastAPI-3776AB?logo=python&logoColor=white" />
  <img alt="React" src="https://img.shields.io/badge/Frontend-React%20%2B%20TypeScript-61DAFB?logo=react&logoColor=black" />
  <img alt="Vite" src="https://img.shields.io/badge/Build-Vite-646CFF?logo=vite&logoColor=white" />
  <img alt="PostgreSQL" src="https://img.shields.io/badge/Database-PostgreSQL%2016-4169E1?logo=postgresql&logoColor=white" />
  <img alt="pgvector" src="https://img.shields.io/badge/Vector%20Search-pgvector-0A7B83" />
  <img alt="Redis" src="https://img.shields.io/badge/Cache-Redis-DC382D?logo=redis&logoColor=white" />
  <img alt="Docker" src="https://img.shields.io/badge/Container-Docker-2496ED?logo=docker&logoColor=white" />
</p>

---

## Overview

NEXUS is a modular enterprise AI platform designed to bring organizational knowledge, documents, structured business data, AI assistance, and workflow automation into one workspace. Its multi-industry foundation is intended to support company-specific data and workflows while maintaining tenant boundaries.

The repository includes a React + TypeScript frontend, FastAPI backend, PostgreSQL with pgvector, Redis, database migrations, Docker Compose configuration, technical documentation, and synthetic industry datasets.

## Core Capabilities

- **Enterprise platform foundation:** authentication, tenant-aware data structures, platform administration, and core application services.
- **Document intelligence:** document management, extraction, and document-oriented API workflows.
- **Knowledge and RAG foundations:** knowledge collections and retrieval-oriented services for grounded AI assistance.
- **Structured data:** APIs and interfaces for working with business data.
- **AI assistant:** conversational assistant services and model/provider integration foundations.
- **Agents and workflows:** agent definitions, workflow capabilities, and approval-oriented control concepts.
- **Industry dataset foundation:** fictional, interconnected company data for cross-industry testing.
- **Security and control plane:** tenant controls, platform configuration, and security-oriented documentation.

> **Project status:** This repository is an evolving development project. Feature presence in the codebase does not by itself imply production readiness, compliance certification, or complete end-to-end implementation. Validate capabilities and deployment configuration before using real business or personal data.

## Industry Demonstration Companies

The platform's synthetic-data foundation covers five fictional organizations:

| Company | Industry |
|---|---|
| NexusBank | Banking and financial services |
| TechNova Solutions | IT and technology services |
| SwiftMove Logistics | Logistics and transportation |
| ShopSphere | E-commerce and retail |
| MediCore Healthcare | Healthcare |

All sample/demo data should be treated as fictional. Do not use the demo dataset as real customer, patient, employee, or financial data.

## Architecture

```mermaid
flowchart TB
    U[User / Organization Workspace]
    FE[React + TypeScript + Vite Frontend]
    API[FastAPI Backend / REST APIs]
    AUTH[Authentication & Tenant Controls]
    DOC[Document Intelligence]
    KNOW[Knowledge & Retrieval Services]
    DATA[Structured & Industry Data]
    AI[Assistant / AI Services]
    AG[Agents & Workflow Services]
    PG[(PostgreSQL 16 + pgvector)]
    R[(Redis)]
    EXT[External AI Providers / Integrations]

    U --> FE
    FE --> API
    API --> AUTH
    API --> DOC
    API --> KNOW
    API --> DATA
    API --> AI
    API --> AG
    AUTH --> PG
    DOC --> PG
    KNOW --> PG
    DATA --> PG
    AI --> PG
    AG --> PG
    API --> R
    AI --> EXT
```

For expanded diagrams and design notes, see [`docs/diagrams/NEXUS_ARCHITECTURE.md`](docs/diagrams/NEXUS_ARCHITECTURE.md) and the existing [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| UI styling | CSS / Tailwind configuration |
| Backend | Python, FastAPI, Uvicorn |
| Data access | SQLAlchemy |
| Database | PostgreSQL 16 |
| Vector extension | pgvector |
| Migrations | Alembic |
| Cache / supporting service | Redis 7 |
| Authentication | JWT-based authentication, Argon2 password hashing (as configured in project) |
| Local development | Docker Compose |
| API exploration | FastAPI Swagger / OpenAPI |

## Repository Structure

```text
NEXUS/
├── backend/
│   ├── app/
│   │   ├── api/              # API routes and endpoints
│   │   ├── core/             # Application configuration
│   │   ├── data/              # Demo conversation/data resources
│   │   ├── db/                # Database setup and SQL initialization
│   │   ├── models/             # SQLAlchemy models
│   │   ├── schemas/             # Request/response schemas
│   │   └── services/            # Platform and domain services
│   ├── alembic/                # Database migration history
│   ├── tests/                  # Backend tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── public/                 # Branding and company logo assets
│   ├── src/
│   │   ├── components/          # UI and feature components
│   │   └── App.tsx               # Application shell
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.ts
├── docs/                        # Architecture, deployment, security, design docs
├── .env.example                 # Environment variable template
├── docker-compose.yml            # Local development stack
├── docker-compose.prod.yml       # Production-oriented Compose configuration
└── README.md
```

## Quick Start — Local Docker

### Prerequisites

- Git
- Docker Desktop with Docker Compose
- A copy of this repository

### Run

```bash
git clone https://github.com/shashank25sha/NEXUS-AI-Enterprise-Platform.git
cd NEXUS-AI-Enterprise-Platform
```

Create your local environment file:

**PowerShell**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux**
```bash
cp .env.example .env
```

Review `.env` and set secure local values and any provider keys needed for the features you plan to test. Never commit `.env` or real credentials.

Start the stack:

```bash
docker compose up --build -d
docker compose ps
```

Typical local endpoints in the current Compose setup:

- Frontend: `http://localhost:5174`
- Backend API: `http://localhost:8001`
- Swagger / OpenAPI: `http://localhost:8001/docs`
- PostgreSQL host port: `5433`
- Redis host port: `6380`

Ports may differ if your Compose or environment configuration changes. Check `docker compose ps` and the Compose file for the authoritative local mapping.

Stop the stack:

```bash
docker compose down
```

To remove persistent Compose volumes as well, use `docker compose down -v` only when you intentionally want to delete the local database/cache data.

## Development and Testing

Backend tests:

```bash
docker compose exec api pytest
```

If running the backend outside Docker, install dependencies from `backend/requirements.txt` and run pytest from the backend environment.

Frontend scripts are defined in `frontend/package.json`; from the frontend directory, use the relevant npm script, for example:

```bash
npm install
npm run build
```

Consult the existing [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for environment and deployment guidance.

## Documentation

- [Architecture and system design](docs/ARCHITECTURE.md)
- [Architecture flowcharts](docs/diagrams/NEXUS_ARCHITECTURE.md)
- [Deployment guide](docs/DEPLOYMENT.md)
- [Tenant security](docs/TENANT_SECURITY.md)
- [Design system](docs/DESIGN_SYSTEM.md)
- [Native conversational engine](docs/NATIVE_CONVERSATIONAL_ENGINE.md)
- [Contribution guide](CONTRIBUTING.md)

## Security and Responsible Use

- Keep credentials in environment variables or an approved secrets manager.
- Do not commit `.env`, API keys, access tokens, database dumps, or user data.
- Use synthetic data for demos and testing.
- Review tenant isolation, access control, logging, and data-retention behavior before production use.
- Obtain appropriate legal, privacy, security, and compliance review before processing regulated data.
- Report security issues privately to the project maintainer rather than publishing exploit details.

## Roadmap

The project is being developed toward a broader enterprise platform experience, including deeper knowledge retrieval, AI orchestration, agent workflows, industry-specific data operations, security controls, deployment hardening, and automated validation. Check repository issues and commit history for current implementation status.

## License

The repository currently includes a **proprietary / all-rights-reserved notice** in [`LICENSE`](LICENSE). No open-source reuse, redistribution, or modification rights are granted unless the owner publishes a separate license.

## Acknowledgments

NEXUS builds on the wider Python, FastAPI, React, TypeScript, PostgreSQL, pgvector, Redis, Docker, and open-source software ecosystems. Refer to package metadata and upstream project licenses for third-party components.

---

<p align="center"><strong>NEXUS — Innovate. Connect. Transcend.</strong></p>

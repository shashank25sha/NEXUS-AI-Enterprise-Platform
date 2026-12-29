# NEXUS: multi-business data workspace

NEXUS is a multi-tenant workspace for managing business documents and structured data across five industry environments (banking, technology, logistics, e-commerce, healthcare). It has a FastAPI backend, a PostgreSQL + pgvector database, and a React frontend.

- **Developed by Shashank.**
- All demo data is synthetic. The assistant ("Nex") runs on built-in conversation sets and your workspace data; no external AI model is needed.

## What it does

- Sign-in with JWT, Argon2 password hashing, organizations, roles and audit logs. Every request is scoped to the active organization.
- **Documents:** upload PDF, DOCX, XLSX, PPTX, CSV, TXT and images (up to 50 MB), extract text, index for search.
- **Knowledge base:** search indexed documents with sources.
- **Data intelligence:** synthetic records and relationships for the five demo companies, a record explorer and CSV dataset import.
- **Analytics:** live statistics, guided analysis and CSV report exports from your records.
- **Agents and workflows:** controlled agent records and runs with approvals.
- **Settings:** assistant, integrations, notifications, appearance (highlight colour, layout density) and service health.
- **Nex, the copilot:** a floating 3D assistant on every page plus a full assistant page. It opens sections, explains screens, guides tasks and answers from live data. Small talk and general questions are handled by the trained backend engine.

## Project structure

```
NEXUS/
├── README.md                  This file
├── .env.example               Copy to .env and edit (secrets, database, optional AI keys)
├── docker-compose.yml         Local development: database, Redis, API, Vite dev server
├── docker-compose.prod.yml    Deployment: database, Redis, API and an nginx web container
├── backend/                   FastAPI service
│   ├── Dockerfile             Applies migrations, then starts the API
│   ├── requirements.txt
│   ├── alembic/               Database migrations (versions/0001 ... 0008)
│   ├── app/
│   │   ├── main.py            Application entry, CORS, startup seeding
│   │   ├── api/               HTTP routes: auth/organizations, documents, knowledge,
│   │   │                      industry_data, structured, agents, assistant, control_plane
│   │   ├── core/config.py     Settings read from environment variables
│   │   ├── models/            SQLAlchemy models
│   │   ├── schemas/           Pydantic request/response models
│   │   ├── services/          Document extraction, search, seeding, security,
│   │   │                      native_chat.py (the assistant engine)
│   │   ├── data/              conversation_sets.json: what the assistant is trained on
│   │   └── db/init.sql        Enables the pgvector extension
│   └── tests/                 pytest suite
├── frontend/                  React + TypeScript + Vite
│   ├── Dockerfile             Dev server image
│   ├── Dockerfile.prod        Production build served by nginx
│   ├── nginx.conf             Static files, SPA fallback, /api proxy
│   ├── public/                Logo, company logos, favicon
│   └── src/
│       ├── main.tsx           Entry, loads the stylesheets
│       ├── App.tsx            App shell, navigation and the remaining pages
│       ├── theme.css          Design system: colours, cards, sidebar, buttons, forms
│       ├── brand.css          Intro, login, assistant orb, chat styles
│       ├── legacy.css         Styles for the older pages, using the theme colours
│       └── components/
│           ├── Intro.tsx, sound.ts       Cinematic intro and its synthesised sound
│           ├── Login.tsx                 Sign-in / create account
│           ├── Dashboards.tsx            Overview and Analytics pages
│           ├── AssistantPage.tsx         Full-screen assistant
│           ├── NexusBuddy.tsx, Boy3D.tsx Nex, the floating 3D copilot
│           ├── AiCore.tsx                The assistant's round animation
│           ├── copilot.ts, CopilotUI.tsx Shared chat brain and message views
│           └── Brand.tsx                 Logo parts
└── docs/                      Architecture, tenant security, assistant engine, design system, deployment
```

## Run locally (development)

Requirements: Docker Desktop (or Docker Engine with Compose).

```bash
cp .env.example .env          # then set SECRET_KEY to a long random value
docker compose up --build
```

| Service | URL |
| --- | --- |
| App | http://localhost:5174 |
| API health | http://localhost:8001/api/health |
| API docs | http://localhost:8001/docs |

Demo sign-in: `demo@nexus.ai` / `NexusDemo@2026` (change `DEMO_EMAIL` and `DEMO_PASSWORD` in `.env` for anything shared). Every visit starts with a Start NEXUS button, then the intro with music, then the login (or the dashboard if this browser session is already signed in). The login always asks for a name; NEXUS uses it to greet the user and does not store it between visits. Demo companies and records are seeded on first API start.

Backend tests (need the database): `cd backend && python -m pytest`.
Frontend checks: `cd frontend && npm install && npx tsc -b && npm run build`.

## Deploy

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). In short: `docker compose -f docker-compose.prod.yml up -d --build` serves everything from one port behind nginx. Put HTTPS in front of it (a reverse proxy or your host's load balancer).

## Training the assistant

The assistant's small talk and general answers live in `backend/app/data/conversation_sets.json`. See [docs/NATIVE_CONVERSATIONAL_ENGINE.md](docs/NATIVE_CONVERSATIONAL_ENGINE.md). Navigation, guides and live-data answers are in `frontend/src/components/copilot.ts`.

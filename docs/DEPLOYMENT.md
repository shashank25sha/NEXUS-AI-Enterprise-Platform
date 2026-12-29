# Deploying NEXUS

## What you need
- A Linux server (or any host that runs Docker) with Docker Engine and the Compose plugin.
- A domain name and HTTPS in front of the app (see "HTTPS").
- About 2 GB of RAM for the database, API and web containers.

## Steps
1. Copy the project to the server.
2. Create the settings file and edit it:
   ```bash
   cp .env.example .env
   ```
   Set at least:
   - `SECRET_KEY`: a long random value (`openssl rand -hex 32`).
   - `POSTGRES_PASSWORD`, and the same password inside `DATABASE_URL`.
   - `DEMO_EMAIL` / `DEMO_PASSWORD`: change the demo account's password.
   - `CORS_ALLOWED_ORIGINS`: your public address, for example `https://nexus.example.com`.
   - Optional: `OPENAI_API_KEY` and other provider keys (server-side only).
3. Start everything:
   ```bash
   docker compose -f docker-compose.prod.yml up -d --build
   ```
   The app is served on port 80 (`WEB_PORT` in `.env` changes it). The API runs database migrations on every start and seeds the demo companies once.
4. Check it: open the site, sign in, and visit `/api/health` (it reports `healthy`).

## HTTPS
The web container serves plain HTTP. Put HTTPS in front of it with a reverse proxy (Caddy, Traefik, nginx) or your cloud load balancer, and forward everything to the web container's port. Do not expose the database or Redis ports; the production file does not publish them.

## Updating
```bash
git pull   # or copy the new files
docker compose -f docker-compose.prod.yml up -d --build
```
Data lives in the Docker volumes `postgres_data` (database) and `documents_data` (uploaded files). Never run `docker compose down -v` on a live server: `-v` deletes them.

## Backups
```bash
docker compose -f docker-compose.prod.yml exec db pg_dump -U nexus nexus > nexus-backup.sql
```
Back up the `documents_data` volume as well.

## Before real customer data
The demo data is synthetic. For production, also add email verification, password reset, MFA, rate limiting, and a managed database with backups; the code does not include these yet.

# NEXUS v0.3.0 — Tenant Security & Workspace Administration

## Tenant boundary
Every workspace-scoped endpoint requires a bearer token and `X-Organization-ID`. The API resolves the authenticated user and verifies an active membership in that exact organization before returning workspace data. A client-supplied organization ID is a selector, not proof of access.

## Workspace administration
- `PATCH /api/v1/workspace` — update workspace name and industry (`organization:update`).
- `GET /api/v1/workspace/members` — list active members (`members:read`).
- `POST /api/v1/workspace/members` — add an already-registered user by email (`members:manage`). This is an in-app membership action; it does not send email.
- `PATCH /api/v1/workspace/members/{user_id}/role` — change a member role (`members:manage`).
- `DELETE /api/v1/workspace/members/{user_id}` — deactivate membership without deleting the user (`members:manage`).
- `GET /api/v1/workspace/security/summary` — current role, permission list, active member count and audit count.
- `GET /api/v1/workspace/audit?limit=50&offset=0&action=membership.created` — paginated, tenant-filtered audit events.

## Role safeguards
- The Owner role cannot be assigned through member-management APIs, demoted, or removed.
- Admins cannot manage another Admin or grant the Admin role.
- Membership removal is a soft deactivation; historical audit records and user accounts remain.
- Organization and membership changes generate organization-scoped audit events.

## Important scope note
This release hardens the application-layer tenant boundary and adds negative-path tests. It does not yet claim PostgreSQL Row-Level Security (RLS) enforcement. RLS will be considered when tenant-owned business tables (documents, records, collections) are introduced, with policies and tests for each classified table. See the OWASP Multi-Tenant Security Cheat Sheet for the threat model and PostgreSQL documentation for RLS semantics.

## API verification
Use Swagger at `/docs`. First register two separate accounts, then use the first account's token and organization ID to add the second registered account to that workspace. Test that an unrelated organization ID returns 404.

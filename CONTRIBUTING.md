# Contributing to NEXUS

Thank you for your interest in NEXUS. This guide outlines a careful contribution process for the evolving platform.

## Before You Start

- Read the project overview in `README.md`.
- Review relevant architecture and security documents in `docs/`.
- For substantial changes, open an issue or discuss the proposal with the maintainer before implementation.
- Do not assume a feature is production-ready just because related code exists.

## Development Principles

- Keep changes modular and consistent with the existing FastAPI and React/TypeScript structure.
- Preserve tenant boundaries and least-privilege access patterns.
- Avoid adding secrets, private data, or real customer/patient/financial records.
- Prefer synthetic data for tests, demos, and fixtures.
- Include migrations when changing persistent database schema.
- Add or update tests for behavior changes.
- Document new environment variables, API behavior, and deployment requirements.
- Avoid breaking existing API contracts unless the change is explicitly planned.

## Suggested Workflow

1. Fork or create a feature branch from `main`.
2. Make a focused change.
3. Run relevant backend tests and frontend checks/build.
4. Test the affected feature locally using Docker Compose where appropriate.
5. Update documentation.
6. Open a pull request describing the purpose, implementation, test evidence, and any migration or configuration impact.

## Pull Request Checklist

- [ ] Scope and motivation are clear.
- [ ] No credentials or sensitive data are included.
- [ ] Tenant access and authorization behavior have been considered.
- [ ] Database migrations are included when needed.
- [ ] Tests are added or updated.
- [ ] Documentation and `.env.example` are updated when applicable.
- [ ] Docker/local startup remains valid, or required changes are documented.
- [ ] Known limitations are disclosed.

## Security Issues

Do not report exploitable security issues in public issues or pull requests. Contact the repository maintainer privately to coordinate responsible disclosure.

## License and Contributions

The repository currently carries an all-rights-reserved notice. Contributions, reuse, and redistribution are subject to the project owner's authorization unless a separate license or contributor agreement is published.

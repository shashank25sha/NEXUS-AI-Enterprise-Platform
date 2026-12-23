# Contributing to NEXUS

Thank you for your interest in improving NEXUS.

## Before You Start

- Check existing issues and discussions to avoid duplicating work.
- For substantial changes, open an issue first to discuss the proposed design.
- Keep changes focused and avoid unrelated refactoring.
- Never commit secrets, private records, generated database dumps, or real personal data.

## Development Guidelines

- Preserve the modular, multi-industry nature of the platform.
- Keep tenant boundaries and permission checks in mind when changing data or API behavior.
- Prefer clear, maintainable code and meaningful names.
- Update documentation when configuration, behavior, or setup steps change.
- Include tests or reproducible validation steps when practical.
- Avoid breaking existing Docker Compose workflows without documenting the change.

## Pull Request Process

1. Fork the repository and create a branch for your change.
2. Make your changes and run relevant tests or checks.
3. Update documentation where needed.
4. Describe the problem, solution, and validation performed in your pull request.
5. Link any related issue and clearly note configuration or migration impacts.

## Reporting Issues

Use the GitHub issue templates where available. Include reproduction steps, expected behavior, actual behavior, and relevant sanitized logs. Remove credentials, tokens, personal information, and private data before sharing logs.

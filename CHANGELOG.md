# Changelog

## [0.2.0] - 2026-12-27

### Added
- PEP 621 `pyproject.toml`, committed `uv.lock`, Ruff/Mypy checks, enforced `pytest-cov` (`>=85%`), and `pip-audit` CI job.
- `GET /ready` database readiness probe and structured logging in `app/main.py`.
- `docker-compose.yml` wiring FastAPI + PostgreSQL 16 with healthchecks, `.github/dependabot.yml`, `CONTRIBUTING.md`, and `SECURITY.md`.

# FastAPI Production Starter

A batteries-included, production-minded starter for building APIs with **FastAPI**. It
gives you the pieces every real project needs — JWT auth, a database, typed schemas,
tests, Docker, and CI — so you can start on business logic instead of wiring boilerplate.

Built for the [FastAPI](https://github.com/tiangolo/fastapi) community: a clean, correct
starting point you can copy and adapt without undoing a tutorial's mistakes.

## What's inside

- **JWT authentication** — register, log in, and protect routes with OAuth2 bearer tokens.
  Passwords hashed with bcrypt (input over bcrypt's 72-byte limit is rejected,
 not truncated); tokens signed with PyJWT.
- **SQLAlchemy 2.0** — typed ORM models and a scoped session dependency. Defaults to
  SQLite so it runs anywhere; set `DATABASE_URL=postgresql+psycopg://...` for
  PostgreSQL (the psycopg driver is included). Heroku/Render/Railway style
  `postgres://` and plain `postgresql://` URLs are mapped to that driver automatically.
- **Pydantic v2** — request/response schemas with validation (e.g. email format, password
  length) and `from_attributes` serialization.
- **Dependency injection** — `get_db` and `get_current_user` you can reuse on any route.
- **Tests** — end-to-end pytest suite covering the full auth flow and its edge cases.
- **Docker** + **GitHub Actions CI** — run it in a container; pushes to `main` and pull
  requests are tested.

## Quickstart

```bash
git clone https://github.com/Thush099/fastapi-production-starter
cd fastapi-production-starter
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

cp .env.example .env         # replace SECRET_KEY with `openssl rand -hex 32`
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> for interactive Swagger docs (the **Authorize** button
works with the login endpoint), or hit `/health` to check it's up.

## API

| Method | Path             | Auth   | Description                        |
| ------ | ---------------- | ------ | ---------------------------------- |
| GET    | `/health`        | public | Liveness check                     |
| POST   | `/auth/register` | public | Create an account (email + password) |
| POST   | `/auth/login`    | public | Exchange credentials for a JWT     |
| GET    | `/users/me`      | bearer | Return the current user            |

Validation errors return `422` with field locations and messages; submitted values
(including passwords) are not echoed back.

### Example

```bash
curl -X POST localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email": "dev@example.com", "password": "strongpass1"}'

curl -X POST localhost:8000/auth/login \
  -d 'username=dev@example.com&password=strongpass1'
# -> {"access_token": "...", "token_type": "bearer"}

curl localhost:8000/users/me -H "Authorization: Bearer <token>"
```

Emails are canonicalized before storage and login — lowercased, with internationalized
domains normalized — so `Dev@Example.com`, `dev@example.com`, and their punycode and
Unicode domain forms are the same account (and cannot be registered twice).

## Run the tests

```bash
pytest -q
```

The API tests use an in-memory SQLite database, so they need no external services.

## Run with Docker

```bash
docker build -t fastapi-starter .
docker run -p 8000:8000 -e SECRET_KEY=$(openssl rand -hex 32) fastapi-starter
```

The `.dockerignore` keeps a local `.env` (and `.git`, `.venv`, dev databases) out of
the image — pass secrets with `-e` or a secrets manager, never in layers.

## Project structure

```
app/
  main.py        # FastAPI app and /health
  config.py      # Settings (pydantic-settings, reads .env)
  db.py          # Engine, session factory, get_db dependency
  models.py      # SQLAlchemy ORM models (User)
  schemas.py     # Pydantic request/response schemas
  security.py    # bcrypt hashing + JWT encode/decode
  deps.py        # get_current_user + OAuth2 scheme
  routers/
    auth.py      # /auth/register, /auth/login
    users.py     # /users/me
tests/           # pytest suite (in-memory DB)
Dockerfile       # container image
.dockerignore    # keeps .env, .venv, .git and DBs out of the image
.github/workflows/ci.yml  # test on every push/PR
```

## Configuration

Settings come from environment variables (or a `.env` file — see `.env.example`):

| Variable                     | Default                  | Notes                                  |
| ---------------------------- | ------------------------ | -------------------------------------- |
| `DATABASE_URL`               | `sqlite:///./app.db`     | Any SQLAlchemy URL. PostgreSQL URLs (`postgres://`, `postgresql://`, `postgresql+psycopg://`) all use the installed psycopg driver |
| `SECRET_KEY`                 | **(required)**           | At least 32 chars; missing, default, or placeholder values fail startup. |
| `ACCESS_TOKEN_EXPIRE_MINUTES`| `30`                     | JWT lifetime; must be a positive integer |

## Going to production

This starter keeps things simple, but a real deployment should also:

- **Set `SECRET_KEY`** from a secrets manager; startup rejects missing, default, or short values.
- **Use Alembic** for database migrations instead of `Base.metadata.create_all`.
- **Serve over HTTPS** and add rate limiting to the auth endpoints.
- **Use PostgreSQL** (set `DATABASE_URL=postgresql+psycopg://...`) rather than SQLite
  for concurrent workloads.

## License

[MIT](LICENSE) — use it, change it, ship it. Attribution appreciated but not required.

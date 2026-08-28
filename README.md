# Docker Three-Tier Board

A CRUD board application that separates Nginx, Flask/Gunicorn, and PostgreSQL with Docker Compose, then applies network isolation, health-based dependencies, Docker secrets, least-privilege controls, read-only filesystems, and resource limits.

## Overview

The project is intentionally small at the application layer so the container architecture remains visible. It provides a browser UI and REST API for creating, reading, updating, and deleting posts while keeping the database private to the Compose network.

## Architecture

```text
Browser
  │  :8080
  ▼
board-web — Nginx
  │  /api/
  ▼
board-was — Flask / Gunicorn
  │
  ▼
board-db — PostgreSQL
```

## Tech Stack

- Nginx 1.31.4 Alpine
- Flask 3.1.2 and Gunicorn 23
- PostgreSQL 17.11 Alpine
- Docker and Docker Compose
- Python, HTML, and browser JavaScript

## Container Design

| Service | Responsibility | Host exposure | Networks |
| --- | --- | --- | --- |
| `board-web` | Static UI, reverse proxy, web health endpoint | `8080` only | `frontend`, `application` |
| `board-was` | REST API, validation, transaction handling | None | `application`, `database` |
| `board-db` | PostgreSQL persistence | None | `database` |
| `board-test` | Isolated validation tests | None | No network; optional `test` profile |

The WAS image uses `builder → test → runtime` stages. The web image separates static content preparation from the Nginx runtime, and the database image uses a sanitized runtime stage. The WAS build also uses a BuildKit pip cache mount. Base image tags are pinned at patch level; no image uses the `latest` tag.

## Security & Least Privilege

| Control | Applied configuration |
| --- | --- |
| Non-root execution | All runtime and test services run as explicit non-root users |
| Read-only filesystem | `read_only: true` on every service |
| Writable runtime paths | Named DB volume and narrowly scoped `tmpfs` mounts |
| Linux capabilities | `cap_drop: [ALL]` |
| Privilege escalation | `no-new-privileges:true` |
| DB password | Docker Compose secret mounted at `/run/secrets/db_password` |
| Resource controls | CPU, memory, and PID limits |

The API requires `DB_PASSWORD_FILE` and reads the secret file directly. It does not provide a database-password default in source code.

## Health & Dependency Management

- PostgreSQL: `pg_isready`
- WAS: `GET /api/health`
- Web: `GET /health`

`board-was` waits for a healthy database. `board-web` waits for a healthy WAS service. These dependencies are separate from the health endpoints themselves.

## Network Isolation

```text
frontend:    board-web
application: board-web ↔ board-was  (internal)
database:    board-was ↔ board-db   (internal)
```

The web service does not join the database network, the database does not publish a host port, and the WAS service is the only bridge between application and database networks.

## Resource Limits

Compose applies CPU, memory, and PID limits to the runtime services. Values are configurable through non-secret environment variables in `.env`; default limits are intentionally conservative for local use.

## Application Features

- `GET /api/health`
- `GET /api/posts`
- `GET /api/posts/<id>`
- `POST /api/posts`
- `PUT /api/posts/<id>`
- `DELETE /api/posts/<id>`
- Input normalization and length validation
- Transaction context management with commit, rollback, and connection close

## Project Structure

```text
.
├── compose.yml
├── compose.override.yml
├── db/
├── was/
│   ├── app.py
│   ├── start.py
│   ├── requirements.txt
│   └── tests/
├── web/
│   ├── nginx.conf
│   └── index.html
└── secrets/
    └── README.md
```

## Quick Start

1. Create local configuration and a local-only database secret.

   ```bash
   cp .env.example .env
   mkdir -p secrets
   printf '%s' 'your-local-password' > secrets/db_password.txt
   chmod 600 secrets/db_password.txt
   ```

2. Validate the merged Compose configuration and start the stack.

   ```bash
   docker compose config --quiet
   docker compose up -d --build
   ```

3. Open `http://localhost:8080` and verify the service.

   ```bash
   curl --fail http://localhost:8080/health
   curl --fail http://localhost:8080/api/health
   docker compose ps
   ```

4. Stop the stack when finished.

   ```bash
   docker compose down
   ```

The local `.env` and `secrets/db_password.txt` files are ignored by Git. Do not commit a real password.

## Validation

Run validation tests in the Docker test profile rather than relying on host Python packages.

```bash
docker compose --profile test build board-test
docker compose --profile test run --rm --no-deps board-test
```

The test container is non-root, read-only, and has no network access. Current revalidation results are recorded in [DOCKER_VALIDATION.md](DOCKER_VALIDATION.md).

| Validation | Current local result (2026-08-28) |
| --- | --- |
| Docker test profile | PASS — 4 validation tests |
| Compose build and startup | PASS — DB, WAS, Web healthy |
| HTTP health checks | PASS — web and API returned 200 |
| CRUD smoke test | PASS — create, read, update, delete, missing read |
| Runtime isolation | VERIFIED — networks, non-root, read-only FS, capabilities, limits, secret mount |
| Docker Scout | Findings remain open; see the validation document |

## Security Scan

Docker Scout results depend on the image and scan date. The validation document distinguishes historical findings from current revalidation; it does not claim that the images are vulnerability-free.

## Multi-Architecture Build

The project can validate runtime builds for `linux/amd64` and `linux/arm64` without pushing an image:

```bash
docker buildx build --platform linux/amd64,linux/arm64 --target runtime --output=type=cacheonly ./db
docker buildx build --platform linux/amd64,linux/arm64 --target runtime --output=type=cacheonly ./was
docker buildx build --platform linux/amd64,linux/arm64 --target runtime --output=type=cacheonly ./web
```

On Apple Silicon, local runtime checks verify arm64 containers; an amd64 build check alone does not prove amd64 runtime behavior.

## Limitations

- This is a small board application, not a high-availability or production deployment.
- The current automated tests focus on request validation; API and Compose integration coverage is limited.
- Runtime image vulnerability status must be rechecked as base images change.
- A Docker host is required for the full Compose validation flow.

## Key Takeaways

- Separate service responsibilities and networks before exposing a port.
- Treat startup readiness, secret delivery, filesystem writes, privileges, and resource limits as part of container design.
- Use application behavior and runtime verification together; Compose configuration alone is not proof of a working stack.

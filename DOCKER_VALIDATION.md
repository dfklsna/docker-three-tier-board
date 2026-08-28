# Docker Validation

## Current Revalidation — 2026-08-28

This document records the latest local revalidation separately from historical notes. Results apply to the image tags and local Docker environment used on that date; they are not a claim of permanent security or production readiness.

| Validation | Result | Evidence |
| --- | --- | --- |
| Compose configuration | PASS | `docker compose config --quiet` |
| WAS test profile | PASS | 4 validation tests passed in `board-test` |
| Runtime image build | PASS | `board-web`, `board-was`, `board-db` built locally |
| Runtime health | PASS | DB, WAS, Web all reported healthy |
| Web/API health | PASS | `GET /health` and `GET /api/health` returned 200 |
| CRUD smoke test | PASS | list, create (201), read (200), update (200), delete (204), missing read (404) |
| Network isolation | VERIFIED | Web has no database network; DB has no host port; WAS bridges internal networks |
| Non-root / read-only | VERIFIED | Runtime UIDs are non-root and root filesystem write attempts were blocked |
| Capability / privilege controls | VERIFIED | `CapEff` was zero; `cap_drop: ALL` and `no-new-privileges:true` active |
| Resource limits | VERIFIED | CPU, memory, and PID limits present in runtime inspect data |
| Docker secret | VERIFIED | DB/WAS have a readable non-empty `/run/secrets/db_password`; secret value was not inspected |
| Multi-architecture build | PASS | `linux/amd64` and `linux/arm64` cache-only runtime builds passed for DB, WAS, Web |

The runtime stack used a separate Compose project name and local host port `18080` because port `8080` was already occupied by an unrelated local service. This does not change the tracked default Compose configuration, which retains `8080` as the default.

## Current Docker Scout Results

Docker Scout was run against locally built images on 2026-08-28. Current results are base-image findings and must not be described as zero vulnerabilities.

| Image | Critical | High | Medium | Low | Unspecified |
| --- | ---: | ---: | ---: | ---: | ---: |
| `board-web:1.1.0` | 0 | 7 | 1 | 3 | 3 |
| `board-was:1.1.0` | 2 | 5 | 11 | 32 | 5 |
| `board-db:1.1.0` | 0 | 7 | 1 | 3 | 2 |

`docker scout recommendations` reported that the scanned Web/WAS base-image versions were up to date and did not offer an alternative tag recommendation. The findings remain open and should be rechecked whenever base images are rebuilt. No forced major upgrade or package removal was performed in this project.

## Historical Validation Notes

Earlier validation notes reported an older Docker Scout snapshot and local resource observations. They are retained here only as historical context and are superseded by the current revalidation table for portfolio claims.

- WAS `builder → test → runtime` build structure and BuildKit pip cache mount were already present.
- Runtime services already declared non-root users, read-only filesystems, Docker secret mounts, healthchecks, internal networks, and resource limits.
- Multi-architecture validation had previously been documented; it was re-run successfully in the current validation.

## Re-run Commands

```bash
docker compose config --quiet
docker compose --profile test build board-test
docker compose --profile test run --rm --no-deps board-test
docker compose up -d --build
docker compose ps

docker scout cves board-web:1.1.0 --format markdown
docker scout cves board-was:1.1.0 --format markdown
docker scout cves board-db:1.1.0 --format markdown

docker buildx build --platform linux/amd64,linux/arm64 --target runtime --output=type=cacheonly ./db
docker buildx build --platform linux/amd64,linux/arm64 --target runtime --output=type=cacheonly ./was
docker buildx build --platform linux/amd64,linux/arm64 --target runtime --output=type=cacheonly ./web
```

On Apple Silicon, local runtime behavior was verified for arm64. The amd64 results above are build validation, not an amd64 runtime test.

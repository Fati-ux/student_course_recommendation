# Course Compass

Design and Implementation of a Student Course Recommendation and Prerequisite Exploration System Using Neo4j.

An academic prototype using a **synthetic** 28-course Computer Science curriculum and eight demonstration students. The selector is not authentication. Neo4j is the only application database. No APOC, GDS, paid services or cloud account is required.

## Quick start — Docker Compose

Install Docker Desktop with its Linux engine running and Python 3.10+ (for the small password generator). Before starting, check for existing Neo4j listeners on 7474/7687. Never replace an existing database or guess its credentials. Use the existing-installation path below if supplied credentials are available.

PowerShell:

```powershell
Get-NetTCPConnection -State Listen | Where-Object LocalPort -in 7474,7687
python scripts/init-env.py
docker compose up -d --build
docker compose exec backend python -m app.seed
docker compose logs --tail 50 backend neo4j
```

Bash:

```bash
ss -ltn | grep -E ':(7474|7687) ' || true
python3 scripts/init-env.py
docker compose up -d --build
docker compose exec backend python -m app.seed
docker compose logs --tail 50 backend neo4j
```

Open dashboard http://localhost:8080, API docs http://localhost:18000/docs, and Neo4j Browser http://localhost:7474. These are configured addresses; see `docs/testing.md` for what was actually executed. Seeding is explicit and idempotent; API startup never seeds. Seeding again restores missing synthetic seed relationships, so do not use it as an everyday start command after editing demo data.

`.env` contains a generated password and is ignored by Git. Never paste it into browser code or logs. Initial `NEO4J_AUTH` only initializes a new volume: changing `.env` does **not** reset a stored database password. Use Neo4j's supported password change procedure for an existing volume. Do not run `docker compose down -v`.

If 7474/7687 are occupied, use the existing instance or select free `NEO4J_HTTP_PORT` and `NEO4J_BOLT_PORT` values in `.env`; host `NEO4J_URI` must use the chosen Bolt port. Compose backend always uses `bolt://neo4j:7687`. Ports 18000 and 8080 must also be free; change Compose mappings and the browser origin configuration if needed.

## Host development / existing Neo4j Desktop

In Neo4j Desktop create a **Community** local DBMS, set a password and start it, or use an existing local instance with credentials supplied by its owner. Do not create a second instance if one is already usable. Configure `.env` with `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, and `NEO4J_DATABASE` (normally `neo4j`). No database is deleted or created by the application.

PowerShell, from the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock.txt
.\.venv\Scripts\python.exe scripts/init-env.py
# Edit .env for supplied Desktop credentials, or start just the new Compose database:
docker compose up -d neo4j
Set-Location backend
..\.venv\Scripts\python.exe -m app.seed
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 18000
# In another terminal, project root:
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Bash:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.lock.txt
.venv/bin/python scripts/init-env.py
# Configure .env, then start the database if using the new Compose instance.
docker compose up -d neo4j
(cd backend && ../.venv/bin/python -m app.seed)
(cd backend && ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 18000)
# Separate terminal:
cd frontend && npm ci && npm run dev
```

Host dashboard: http://localhost:5173. Vite proxies `/api` to the backend. CORS accepts only the configured local origins. Secrets are used only on the server. All demo editing endpoints are unauthenticated and intended for a trusted local machine; do not expose these services publicly.

## Validation and benchmark

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe benchmark.py
Set-Location ../frontend
npm.cmd run typecheck
npm.cmd run build
```

Use `RUN_INTEGRATION=1` only against a dedicated test instance configured through the four Neo4j environment variables. The integration fixture uses UUID-prefixed records and removes only its own nodes. See [testing](docs/testing.md) for the complete procedure and measured results.

## Operations

`docker compose ps` shows service status; `docker compose logs -f backend neo4j frontend` follows logs. `docker compose stop` stops services and retains data; `docker compose start` starts them again. `docker compose down` removes containers and the network while retaining named volumes. Host development servers stop with Ctrl+C.

If Docker reports a missing pipe, open Docker Desktop and wait for its Linux engine. If WSL access is denied, start Docker Desktop from your normal Windows session and check virtualization/WSL setup. If readiness returns 503, verify database health, host versus service URI, database name, and credentials. Do not reset volumes to resolve authentication errors. Empty lists usually mean the explicit seed command has not run. Network/package failures require access to PyPI, npm and Docker Hub.

Documentation: [graph model](docs/graph-model.md), [access patterns](docs/access-patterns.md), [Cypher examples](docs/cypher-examples.md), [demo](docs/demo-script.md), [limitations](docs/limitations.md).

## Certificate trust in managed Windows environments

If npm reports `UNABLE_TO_VERIFY_LEAF_SIGNATURE`, set `$env:NODE_USE_SYSTEM_CA='1'` in PowerShell before `npm.cmd ci`. This uses existing Windows trust; TLS verification remains enabled. For container builds behind a trusted organization proxy, optionally export the public Windows trust store and pass it as a temporary BuildKit secret:

```powershell
.\.venv\Scripts\python.exe scripts/export-build-ca.py
docker compose -f compose.yaml -f compose.build-ca.yaml build backend frontend
docker compose up -d
```

The certificate bundle stays in ignored `artifacts/`, contains no private keys, and is never copied into the final images. The normal build remains suitable for standard public certificate chains.

Version rationale: Neo4j 5.26 is an LTS line; this project pins Community 5.26.35 and official Python driver 5.28.8. See [driver releases](https://github.com/neo4j/neo4j-python-driver/releases) and [official Docker images](https://hub.docker.com/_/neo4j). Direct Python requirements are in `backend/requirements.txt`; the complete resolved set is in `backend/requirements.lock.txt`. Frontend direct dependencies and their resolved tree are in `frontend/package.json` and `frontend/package-lock.json`.

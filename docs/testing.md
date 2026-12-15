# Verification and reproducible fixtures

Executed on 15 December 2026 in the provided Windows workspace using Python 3.13, Node 22.23.4, npm 10.9.9, Docker 28.0.4 and Neo4j Community 5.26.35.

## Backend tests

Final executed command, from `backend`:

```powershell
$env:RUN_INTEGRATION='1'
$env:NEO4J_URI='bolt://127.0.0.1:17687'
..\.venv\Scripts\python.exe -m pytest -q
```

Result: **8 passed**, one upstream Starlette/AnyIO deprecation warning. No test was skipped in the full run. Unit tests alone also executed successfully. Expanded integration tests caught a profile aggregation query error and a mistaken test expectation about interest ranking; both were corrected and the suite rerun. One subsequent run reached the restarted test database before Bolt was ready; it was rerun after startup completed, and a test-service health check plus `--wait` instructions were added.

Start the separate disposable test service from the project root:

```powershell
docker compose -f compose.test.yaml up -d --wait
# Wait until the test Neo4j logs say Started, then execute the test command above.
docker compose -f compose.test.yaml logs --tail 20 neo4j-test
```

Bash equivalent:

```bash
docker compose -f compose.test.yaml up -d --wait
cd backend
RUN_INTEGRATION=1 NEO4J_URI=bolt://127.0.0.1:17687 ../.venv/bin/python -m pytest -q
```

The test service uses tmpfs for its database and a distinct Bolt port. The UUID fixture cleans up only its own nodes. The full API fixture seeds only this dedicated test instance and restores its changed demonstration history/interests. It never clears the application database. Stop it with `docker compose -f compose.test.yaml stop neo4j-test`. After the PowerShell test command, use `Remove-Item Env:RUN_INTEGRATION,Env:NEO4J_URI` to return subsequent host commands to the application settings in `.env`. To run pure tests without Neo4j, omit `RUN_INTEGRATION`; integration tests are explicitly skipped.

## Small fixture with explicit expectations

`test_logic.py` models `a→b`, `a→c`, `b→d`, `c→d`, `d→e`.

| Passed | Eligible | Missing for d | Learning plan to e |
|---|---|---|---|
| none | a | a, b, c | a, b, c, d, e |
| a | b, c | b, c | b, c, d, e |
| a, b | c | c | c, d, e |
| b, c (deliberately invalid fixture) | a | a | a, d, e |

The invalid completion fixture exists only to verify that indirect requirements are checked independently. API writes do not permit such histories. Shared a appears once; every requirement precedes its dependent. Cycles and self-edges raise errors. With no interests b/c retain eligibility and tie by code. A completed target returns no plan steps.

## Neo4j and live API

The application seed was executed twice without errors. API integration tests confirmed 28 courses and 8 students after two seed runs. The dedicated UUID fixture confirmed four nodes and four prerequisite relationships after two MERGE runs.

`backend/smoke.py` was executed against the live API at `http://127.0.0.1:18000`: **passed**. It verifies readiness, seed counts, a complete missing closure, learning plan uniqueness, cycle/self-edge rejection, a locked completion rejection, graph truncation and the recommendation change after completing CS001. It restores that completion in a `finally` block.

For pristine Abebe, NoSQL has seven missing prerequisites: CS001, CS002, CS003, CS007, CS008, CS010, CS013. Completing CS001 unlocks CS006 while CS007 still requires CS002. All API reads use Neo4j; no fallback/mock database exists.

## Frontend

Executed `npm.cmd run typecheck` and `npm.cmd run build`: **passed**. Final build separates the Cytoscape bundle; application JS is approximately 199 kB and graph JS 439 kB before gzip. A sandbox filesystem restriction required running the build with approved process access.

## Browser smoke test

Executed through the available in-app browser at `http://127.0.0.1:5173`: connected dashboard, Abebe selection, ranked recommendation cards, locked NoSQL target, seven missing prerequisites, unique ordered learning plan, CS001 completion, and newly eligible CS006 verified visibly. The temporary completion was removed afterward. The dashboard's desktop layout was visually inspected. Graph panning/zoom gestures and mobile layout were not separately automated.

## Benchmark

Run `python benchmark.py` from `backend` with the project database settings. Exact measured results are in [benchmark-results.json](benchmark-results.json). Dataset: 71 synthetic application nodes (28 courses, 8 students, 1 department, 6 topics, 28 skills), 174 relationships. Each of three queries has 3 warm-up runs followed by 30 timed runs. Timing includes driver round-trip and result consumption, not just server execution.

| Workload | Mean ms | Median ms |
|---|---:|---:|
| Catalogue | 13.78 | 11.73 |
| Capstone prerequisite closure | 9.25 | 9.16 |
| Sara completion history | 9.21 | 9.05 |

These are small local measurements under a shared Windows/Docker environment. They do not establish throughput or graph-versus-SQL superiority. The code records workload text and fixed target IDs; inspect it before comparison runs.

## Complete Compose verification

Built backend and frontend images and started all three application services. The host environment's proxy CA required the optional `compose.build-ca.yaml` build path; TLS verification stayed enabled. Executed `backend/smoke.py` against the containerized API: **passed**. Verified dashboard HTML and `/api/ready` through Nginx at `http://127.0.0.1:8080`: **passed**. Opened the packaged dashboard in the browser, confirmed database connection, visually inspected directed prerequisite arrows and colors, and left the dashboard open. Neo4j health check reported healthy. The dedicated test container was stopped after testing.

The packaged dashboard is http://127.0.0.1:8080; API documentation is http://127.0.0.1:18000/docs; Neo4j Browser is http://127.0.0.1:7474. Ports 8000/8001 belonged to another process, so this project uses 18000. No existing databases or volumes were removed.

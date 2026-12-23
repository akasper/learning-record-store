---
name: lrs-backend-dev
description: Use when changing or running the Learning Record Store Python backend, Docker Compose stack, integration tests, or authoritative specs in docs/specs/. Typical requests mention make up, make seed, gateway, Neo4j seeding, smoke tests, or src/lrs/. Not for MkDocs site authoring or MicroSim xAPI wiring (use add-xapi-events-to-microsim).
license: CC BY-NC-SA 4.0
---

# LRS backend development

## What exists today

| Area | Status |
|------|--------|
| `gateway` | Implemented (`uv run lrs gateway`, compose service `gateway`) |
| `bootstrap` | Partial — Kafka topic creation works; `--apply-ddl` / `--apply-constraints` exit 2 (apply DDL by hand) |
| `seed` | Implemented — writes **summary vertices directly** to Neo4j (`seeded: true`), not via the designed pipeline |
| `processor` | **Not implemented** (compose may reference it; CLI has no working role yet) |
| `summarizer` | **Not implemented** |
| `identity` | **Not implemented** |
| `loadgen` | **Not implemented** |
| `replay` | **Not implemented** (`make rebuild` will not do real replay until built) |

Specs in `docs/specs/` are authoritative: `lrs-spec-v1.md` (graph model §4), `lrs-design-v1.md` (DDL §6.3, compose §8), `xapi-producer-contract-v1.md`.

## Environment

- Python **3.12+**, dependencies via **`uv`** (`pyproject.toml`).
- Copy `.env.example` → `.env` at the **repo root**. Compose is always invoked from the root with an explicit env file (see `Makefile` `COMPOSE`).

```bash
make help          # targets
make stores        # redpanda, clickhouse, neo4j, vault-db, redis only
make up            # full core stack (gateway + 3× processor placeholders)
make down          # stop, keep volumes
make clean         # stop and destroy volumes
make seed          # docker compose run bootstrap seed --demo
make test          # uv run pytest tests/ -v
make lint          # ruff + strict mypy on src/
make test-sims     # Playwright MicroSim xAPI tests (optional for backend-only work)
```

Neo4j DDL: `docker exec -i … cypher-shell < src/lrs/ddl/neo4j.cypher` (see `docs/demo/graph-queries.md`).
Seeding from the host: `uv run lrs seed --demo` or `--showcase` (uses `NEO4J_*` from `.env`).

## Docker layout

- Compose file: `deploy/docker-compose.yml` (project name `lrs`, build context is repo root).
- Do **not** add `--project-directory` to compose invocations — it breaks `context: ..`.
- Do **not** start or kill **`mkdocs serve`** — Dan runs the doc site separately (`TODO.md`).

## Changing code

- Package: `src/lrs/` (gateway, bootstrap, seed, catalog, config).
- Keep backend behavior unchanged unless the task explicitly requires it.
- Run `make lint` and `make test` before finishing nontrivial Python changes.
- Integration tests may use testcontainers; they do not require you to run `make up` for every edit.

## Learning graph data

This book's committed graph is `docs/learning-graph/` (`learning-graph.csv`, `learning-graph.json`). The seeder imports graphs from sibling textbook repos via `LRS_TEXTBOOK_ROOT` (default `..`). See `AGENTS.md` for catalog quirks.

## Honest limitations

- `make smoke*` tiers expect pipeline pieces that are not built; many smoke paths stay red until processor/summarizer exist.
- Seeded graph data is synthetic learners on **real** concept graphs — say so in demos (`docs/demo/graph-queries.md`).
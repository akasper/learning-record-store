---
name: lrs-learning-graph-mcp
description: Use when answering questions about this book's concept graph, prerequisites, learning paths, or seeded Neo4j analytics. Requires the lrs-learning-graph MCP server from this repo's Grok Bot plugin.
license: CC BY-NC-SA 4.0
---

# Learning graph MCP tools

## When to use

- Curriculum structure, prerequisites, or "what depends on what" → **file tools** (no Docker).
- Class struggle, root-cause prerequisite, or seeded demo analytics → **Neo4j tools** (needs `make stores` or Neo4j up, DDL applied, `uv run lrs seed`).

## File-based tools (always available)

| Tool | Purpose |
|------|---------|
| `learning_graph_metadata` | Title and counts from `docs/learning-graph/` |
| `search_committed_concepts` | Substring search on concept labels |
| `get_committed_concept` | One concept plus direct prerequisites and dependents |
| `trace_committed_prerequisite_path` | Topological path from foundations to a target |

Refs accept namespaced ids (`learning-record-store-7`), numeric ids, or exact labels.

## Neo4j tools (read-only)

Connection uses existing env: `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD` (from `.env`).

| Tool | Purpose |
|------|---------|
| `neo4j_graph_summary` | Label counts (graph-queries §1) |
| `neo4j_class_mastery_struggles` | Low class averages (§3); default `inst-0001` |
| `neo4j_list_textbooks` | Seeded `textbook_id` values (use before scoped analytics) |
| `neo4j_root_cause_prerequisites` | Prerequisite frontier (§4); omit `textbook_id` for demo seed (`tb-biology` / `tb-xapi-course`) |

If Neo4j is down, these return a JSON `error` string. File tools still work.

## References

- Committed graph: `docs/learning-graph/learning-graph.csv`
- Live demo queries: `docs/demo/graph-queries.md`
- DDL: `src/lrs/ddl/neo4j.cypher`

Never write to Neo4j through these tools.
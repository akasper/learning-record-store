"""Stdio MCP server: committed learning graph + optional read-only Neo4j."""

from __future__ import annotations

import json

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

import lrs.config as lrs_config
from lrs.graph_mcp import file_graph, neo4j_read
from lrs.graph_mcp.paths import repo_dotenv_path

mcp = FastMCP(
    "lrs-learning-graph",
    instructions=(
        "Read-only learning graph tools. File-based queries use docs/learning-graph/ and "
        "work with no backend. Neo4j tools need a seeded graph and NEO4J_* env vars."
    ),
)

_cached_graph: file_graph.FileLearningGraph | None = None


def _get_graph() -> file_graph.FileLearningGraph:
    global _cached_graph
    if _cached_graph is None:
        _cached_graph = file_graph.FileLearningGraph(file_graph.default_graph_dir())
    return _cached_graph


def _concept_payload(c: file_graph.Concept) -> dict[str, object]:
    return {
        "concept_id": c.concept_id,
        "namespaced_id": c.namespaced_id,
        "label": c.label,
        "taxonomy_id": c.taxonomy_id,
    }


@mcp.tool()
def learning_graph_metadata() -> str:
    """Summary of the committed graph in docs/learning-graph/ (no Neo4j required)."""
    return json.dumps(_get_graph().metadata_summary(), indent=2)


@mcp.tool()
def search_committed_concepts(query: str, limit: int = 15) -> str:
    """Search concept labels in docs/learning-graph/learning-graph.csv."""
    hits = [_concept_payload(c) for c in _get_graph().search(query, limit=limit)]
    return json.dumps({"query": query, "matches": hits}, indent=2)


@mcp.tool()
def get_committed_concept(ref: str) -> str:
    """Look up a concept by namespaced id (book-42), numeric id, or exact label."""
    c = _get_graph().resolve_concept_ref(ref)
    if c is None:
        return json.dumps({"error": f"no concept matched {ref!r}"})
    g = _get_graph()
    return json.dumps(
        {
            "concept": _concept_payload(c),
            "prerequisites": [_concept_payload(p) for p in g.prerequisites(c.concept_id)],
            "dependents": [_concept_payload(d) for d in g.dependents(c.concept_id)],
        },
        indent=2,
    )


@mcp.tool()
def trace_committed_prerequisite_path(target_ref: str) -> str:
    """Ordered learning path from foundational prerequisites to the target concept (CSV graph)."""
    c = _get_graph().resolve_concept_ref(target_ref)
    if c is None:
        return json.dumps({"error": f"no concept matched {target_ref!r}"})
    path = [_concept_payload(x) for x in _get_graph().prerequisite_path(c.concept_id)]
    return json.dumps({"target": _concept_payload(c), "path": path}, indent=2)


@mcp.tool()
def neo4j_graph_summary() -> str:
    """Read-only: node label counts in the seeded LRS Neo4j graph (requires Neo4j + seed)."""
    try:
        rows = neo4j_read.graph_label_counts()
    except neo4j_read.Neo4jUnavailableError as exc:
        return json.dumps({"error": str(exc)})
    return json.dumps({"labels": rows}, indent=2)


@mcp.tool()
def neo4j_class_mastery_struggles(instructor_key: str = "inst-0001", limit: int = 8) -> str:
    """Read-only: lowest class-average concepts for an instructor (graph-queries §3)."""
    try:
        rows = neo4j_read.class_struggling_concepts(instructor_key, limit=limit)
    except neo4j_read.Neo4jUnavailableError as exc:
        return json.dumps({"error": str(exc)})
    return json.dumps({"instructor_key": instructor_key, "struggles": rows}, indent=2)


@mcp.tool()
def neo4j_list_textbooks() -> str:
    """Read-only: textbook_id and title for each seeded Textbook node (requires Neo4j + seed)."""
    try:
        rows = neo4j_read.list_textbooks()
    except neo4j_read.Neo4jUnavailableError as exc:
        return json.dumps({"error": str(exc)})
    return json.dumps({"textbooks": rows}, indent=2)


@mcp.tool()
def neo4j_root_cause_prerequisites(
    textbook_id: str = "",
    mastery_threshold: float = 0.35,
    limit: int = 8,
) -> str:
    """Read-only: prerequisite frontier / root-cause concepts (graph-queries.md §4).

    Omit textbook_id to use the first demo-seed book present (tb-biology or tb-xapi-course).
    """
    try:
        tid = neo4j_read.resolve_textbook_id(textbook_id or None)
        rows = neo4j_read.root_cause_frontier(
            tid,
            mastery_threshold=mastery_threshold,
            limit=limit,
        )
    except neo4j_read.Neo4jUnavailableError as exc:
        return json.dumps({"error": str(exc)})
    return json.dumps(
        {"textbook_id": tid, "threshold": mastery_threshold, "root_causes": rows},
        indent=2,
    )


def _load_repository_dotenv() -> None:
    env_file = repo_dotenv_path()
    if env_file.is_file():
        load_dotenv(env_file, override=False)
        lrs_config._settings = None  # noqa: SLF001 — refresh Settings with repo .env


def main() -> None:
    _load_repository_dotenv()
    mcp.run()


if __name__ == "__main__":
    main()
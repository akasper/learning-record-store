"""Read-only Neo4j queries for seeded LRS graphs (optional; requires a running database)."""

from __future__ import annotations

from typing import Any

from lrs.config import settings


class Neo4jUnavailableError(RuntimeError):
    pass


def _driver():
    from neo4j import GraphDatabase

    cfg = settings()
    try:
        driver = GraphDatabase.driver(cfg.neo4j_uri, auth=(cfg.neo4j_user, cfg.neo4j_password))
        driver.verify_connectivity()
    except Exception as exc:  # noqa: BLE001 — surface to MCP caller
        raise Neo4jUnavailableError(
            f"Neo4j is not reachable at {cfg.neo4j_uri} ({exc}). "
            "File-based tools under docs/learning-graph/ still work without Docker."
        ) from exc
    return driver


def _read(query: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    driver = _driver()
    try:
        with driver.session(default_access_mode="READ") as session:
            result = session.run(query, params or {})
            return [dict(record) for record in result]
    finally:
        driver.close()


def graph_label_counts() -> list[dict[str, Any]]:
    return _read(
        """
        MATCH (n) UNWIND labels(n) AS label
        RETURN label, count(*) AS count ORDER BY count DESC LIMIT 25
        """
    )


def class_struggling_concepts(
    instructor_key: str = "inst-0001",
    *,
    limit: int = 8,
) -> list[dict[str, Any]]:
    return _read(
        """
        MATCH (i:Instructor {instructor_key: $instructor_key})-[:TEACHES]->(:Section)
              <-[:ENROLLED_IN]-(s:Student)
        MATCH (s)-[:HAS_MASTERY]->(m:ConceptMastery)-[:OF_CONCEPT]->(c:Concept)
        RETURN c.label AS concept, round(avg(m.mastery_score), 2) AS class_mean,
               count(s) AS learners
        ORDER BY class_mean ASC LIMIT $limit
        """,
        {"instructor_key": instructor_key, "limit": limit},
    )


def list_textbooks() -> list[dict[str, Any]]:
    return _read(
        """
        MATCH (t:Textbook)
        RETURN t.textbook_id AS textbook_id, t.title AS title
        ORDER BY t.textbook_id
        """
    )


def resolve_textbook_id(textbook_id: str | None) -> str:
    """Pick a textbook for demo queries when the caller omits one."""
    if textbook_id and textbook_id.strip():
        return textbook_id.strip()
    try:
        present = {row["textbook_id"] for row in list_textbooks()}
    except Neo4jUnavailableError:
        raise
    for tid in ("tb-biology", "tb-xapi-course"):
        if tid in present:
            return tid
    if present:
        return sorted(present)[0]
    raise Neo4jUnavailableError(
        "No Textbook nodes in Neo4j. Run `uv run lrs seed --demo` after applying neo4j.cypher."
    )


def root_cause_frontier(
    textbook_id: str,
    *,
    mastery_threshold: float = 0.35,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Concepts learners fail without a failed prerequisite — see docs/demo/graph-queries.md §4."""
    return _read(
        """
        MATCH (:Textbook {textbook_id: $textbook_id})-[:CONTAINS]->(:Chapter)
              -[:CONTAINS]->(:Page)-[:COVERS]->(root:Concept)
        MATCH (s:Student)-[:HAS_MASTERY]->(m:ConceptMastery)-[:OF_CONCEPT]->(root)
        WHERE m.mastery_score < $threshold
          AND NOT EXISTS {
            MATCH (root)-[:DEPENDS_ON]->(pre:Concept)<-[:OF_CONCEPT]-(pm:ConceptMastery)
                  <-[:HAS_MASTERY]-(s)
            WHERE pm.mastery_score < $threshold
          }
        RETURN root.label AS root_cause, count(DISTINCT s) AS learners_blocked
        ORDER BY learners_blocked DESC LIMIT $limit
        """,
        {"textbook_id": textbook_id, "threshold": mastery_threshold, "limit": limit},
    )
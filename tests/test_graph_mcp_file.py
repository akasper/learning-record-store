"""MCP file-graph helpers — no Docker or Neo4j required."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lrs.graph_mcp import file_graph, neo4j_read

GRAPH_DIR = Path(__file__).resolve().parents[1] / "docs" / "learning-graph"


@pytest.fixture()
def graph() -> file_graph.FileLearningGraph:
    return file_graph.FileLearningGraph(GRAPH_DIR, concept_prefix="learning-record-store")


def test_search_finds_learning_record_store(graph: file_graph.FileLearningGraph) -> None:
    hits = graph.search("Learning Record Store", limit=5)
    assert any("Learning Record Store" in c.label for c in hits)


def test_prerequisite_path_includes_dependencies(graph: file_graph.FileLearningGraph) -> None:
    lrs = graph.concept_by_label("Learning Record Store")
    assert lrs is not None
    xapi = graph.concept_by_label("Experience API")
    assert xapi is not None
    path = graph.prerequisite_path(lrs.concept_id)
    ids = [c.concept_id for c in path]
    assert xapi.concept_id in ids
    assert lrs.concept_id == ids[-1]


def test_resolve_namespaced_id(graph: file_graph.FileLearningGraph) -> None:
    c = graph.resolve_concept_ref("learning-record-store-7")
    assert c is not None
    assert c.label == "Learning Record Store"


def test_neo4j_tools_fail_clearly_when_unreachable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NEO4J_URI", "bolt://127.0.0.1:1")
    with pytest.raises(neo4j_read.Neo4jUnavailableError) as exc:
        neo4j_read.graph_label_counts()
    assert "Neo4j is not reachable" in str(exc.value)
    assert "File-based" in str(exc.value)


def test_metadata_summary(graph: file_graph.FileLearningGraph) -> None:
    meta = graph.metadata_summary()
    assert meta["concept_count"] == graph.concept_count
    assert "title" in meta


def test_committed_tools_return_json_shape() -> None:
    from lrs.graph_mcp import server

    out = server.search_committed_concepts("xAPI", limit=3)
    data = json.loads(out)
    assert "matches" in data
    assert isinstance(data["matches"], list)
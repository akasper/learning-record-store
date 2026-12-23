"""MCP file-graph helpers — no Docker or Neo4j required."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from lrs.graph_mcp import file_graph, neo4j_read, paths, server

GRAPH_DIR = Path(__file__).resolve().parents[1] / "docs" / "learning-graph"
REPO_ROOT = Path(__file__).resolve().parents[1]
LAUNCH_SCRIPT = REPO_ROOT / "scripts" / "run-lrs-graph-mcp.sh"


@pytest.fixture()
def graph() -> file_graph.FileLearningGraph:
    return file_graph.FileLearningGraph(GRAPH_DIR)


@pytest.fixture(autouse=True)
def _reset_graph_cache() -> None:
    server._cached_graph = None
    yield
    server._cached_graph = None


def test_search_finds_learning_record_store(graph: file_graph.FileLearningGraph) -> None:
    hits = graph.search("Learning Record Store", limit=5)
    assert any("Learning Record Store" in c.label for c in hits)


def test_stable_concept_prefix_ignores_checkout_dir_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    g = file_graph.FileLearningGraph(GRAPH_DIR)
    c = g.resolve_concept_ref("learning-record-store-7")
    assert c is not None
    assert c.namespaced_id == "learning-record-store-7"


def test_repo_root_from_module_when_cwd_is_tmp(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir("/tmp")
    root = paths.repo_root()
    assert (root / "docs" / "learning-graph" / "learning-graph.csv").is_file()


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
    monkeypatch.chdir("/tmp")
    server._load_repository_dotenv()
    monkeypatch.setenv("NEO4J_URI", "bolt://127.0.0.1:1")
    import lrs.config as lrs_config

    lrs_config._settings = None  # noqa: SLF001
    with pytest.raises(neo4j_read.Neo4jUnavailableError) as exc:
        neo4j_read.graph_label_counts()
    assert "Neo4j is not reachable" in str(exc.value)
    assert "File-based" in str(exc.value)


def test_metadata_summary(graph: file_graph.FileLearningGraph) -> None:
    meta = graph.metadata_summary()
    assert meta["concept_count"] == graph.concept_count
    assert "title" in meta


def test_committed_tools_from_unrelated_cwd(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir("/tmp")
    out = server.search_committed_concepts("xAPI", limit=3)
    data = json.loads(out)
    assert data["matches"]
    assert data["matches"][0]["namespaced_id"].startswith("learning-record-store-")


def test_load_repository_dotenv(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir("/tmp")
    sentinel = "bolt://dotenv-marker.example:7687"
    fake_env = tmp_path / ".env"
    fake_env.write_text(f"NEO4J_URI={sentinel}\n", encoding="utf-8")
    monkeypatch.setattr(server, "repo_dotenv_path", lambda: fake_env)
    monkeypatch.delenv("NEO4J_URI", raising=False)
    import lrs.config as lrs_config

    lrs_config._settings = None  # noqa: SLF001
    server._load_repository_dotenv()
    assert lrs_config.settings().neo4j_uri == sentinel


def test_resolve_textbook_id_prefers_demo_books(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        neo4j_read,
        "list_textbooks",
        lambda: [
            {"textbook_id": "tb-xapi-course", "title": "X"},
            {"textbook_id": "tb-biology", "title": "Bio"},
        ],
    )
    assert neo4j_read.resolve_textbook_id("") == "tb-biology"


def test_graph_mcp_launch_script_survives_unrelated_cwd() -> None:
    """MCP process should start (not exit immediately) when launched from /tmp."""
    env = {**os.environ, "CURSOR_PLUGIN_ROOT": str(REPO_ROOT)}
    try:
        proc = subprocess.run(
            ["bash", str(LAUNCH_SCRIPT)],
            cwd="/tmp",
            env=env,
            capture_output=True,
            timeout=4,
        )
    except subprocess.TimeoutExpired:
        return
    assert proc.returncode == 0, proc.stderr.decode()


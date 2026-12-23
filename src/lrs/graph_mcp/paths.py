"""Locate the learning-record-store repository root regardless of process cwd."""

from __future__ import annotations

import os
from pathlib import Path

# Namespaced concept ids for this book's committed learning graph (not checkout dir name).
BOOK_CONCEPT_PREFIX = "learning-record-store"


def repo_root_from_env() -> Path | None:
    for key in ("LRS_REPO_ROOT", "CURSOR_PLUGIN_ROOT"):
        raw = os.environ.get(key)
        if raw:
            root = Path(raw).expanduser().resolve()
            if _looks_like_repo(root):
                return root
    return None


def _looks_like_repo(path: Path) -> bool:
    return (path / "mkdocs.yml").is_file() and (path / "docs" / "learning-graph").is_dir()


def repo_root_from_module() -> Path:
    here = Path(__file__).resolve()
    for ancestor in here.parents:
        if _looks_like_repo(ancestor):
            return ancestor
    raise FileNotFoundError(
        "learning-record-store root (mkdocs.yml + docs/learning-graph) not found "
        "from the installed package. Set LRS_REPO_ROOT or CURSOR_PLUGIN_ROOT."
    )


def repo_root() -> Path:
    """Repository root: env override, then walk up from this package."""
    return repo_root_from_env() or repo_root_from_module()


def learning_graph_dir() -> Path:
    return repo_root() / "docs" / "learning-graph"


def repo_dotenv_path() -> Path:
    return repo_root() / ".env"
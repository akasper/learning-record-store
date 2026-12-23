"""Load and query the committed learning graph under docs/learning-graph/."""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Concept:
    concept_id: int
    label: str
    taxonomy_id: str
    namespaced_id: str


def repo_root_from(start: Path | None = None) -> Path:
    d = (start or Path.cwd()).resolve()
    while d != d.parent:
        if (d / "mkdocs.yml").is_file() and (d / "docs" / "learning-graph").is_dir():
            return d
        d = d.parent
    raise FileNotFoundError(
        "learning-record-store root (mkdocs.yml + docs/learning-graph) not found"
    )


def default_graph_dir() -> Path:
    return repo_root_from() / "docs" / "learning-graph"


def _concept_prefix(repo: Path) -> str:
    slug = re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", repo.name.lower())).strip("-")
    return slug or "book"


class FileLearningGraph:
    def __init__(self, graph_dir: Path, *, concept_prefix: str | None = None) -> None:
        self.graph_dir = graph_dir.resolve()
        prefix = concept_prefix or _concept_prefix(repo_root_from(graph_dir))
        self.prefix = prefix
        self._concepts: dict[int, Concept] = {}
        self._deps: dict[int, list[int]] = defaultdict(list)
        self._dependents: dict[int, list[int]] = defaultdict(list)
        self._load_csv()

    def _load_csv(self) -> None:
        csv_path = self.graph_dir / "learning-graph.csv"
        if not csv_path.is_file():
            raise FileNotFoundError(f"missing {csv_path}")
        with csv_path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cid = int(row["ConceptID"])
                label = row["ConceptLabel"]
                tax = row.get("TaxonomyID") or ""
                ns = f"{self.prefix}-{cid}"
                self._concepts[cid] = Concept(cid, label, tax, ns)
                deps: list[int] = []
                if row.get("Dependencies"):
                    deps = [int(d) for d in row["Dependencies"].split("|") if d]
                self._deps[cid] = deps
        for cid, prereqs in self._deps.items():
            for p in prereqs:
                self._dependents[p].append(cid)

    @property
    def concept_count(self) -> int:
        return len(self._concepts)

    def concept_by_id(self, concept_id: int) -> Concept | None:
        return self._concepts.get(concept_id)

    def concept_by_label(self, label: str) -> Concept | None:
        key = label.strip().casefold()
        for c in self._concepts.values():
            if c.label.casefold() == key:
                return c
        return None

    def resolve_concept_ref(self, ref: str) -> Concept | None:
        ref = ref.strip()
        m = re.fullmatch(r"(?P<prefix>[\w-]+)-(?P<id>\d+)", ref)
        if m:
            if m.group("prefix") == self.prefix:
                return self.concept_by_id(int(m.group("id")))
            return None
        if ref.isdigit():
            return self.concept_by_id(int(ref))
        return self.concept_by_label(ref)

    def search(self, query: str, *, limit: int = 15) -> list[Concept]:
        q = query.strip().casefold()
        if not q:
            return []
        hits: list[tuple[int, Concept]] = []
        for c in self._concepts.values():
            label = c.label.casefold()
            if q in label:
                score = 0 if label.startswith(q) else 1
                hits.append((score, c))
        hits.sort(key=lambda t: (t[0], len(t[1].label), t[1].concept_id))
        return [c for _, c in hits[:limit]]

    def prerequisites(self, concept_id: int) -> list[Concept]:
        return [self._concepts[p] for p in self._deps.get(concept_id, []) if p in self._concepts]

    def dependents(self, concept_id: int) -> list[Concept]:
        deps = self._dependents.get(concept_id, [])
        return [self._concepts[d] for d in deps if d in self._concepts]

    def transitive_prerequisites(self, concept_id: int) -> set[int]:
        seen: set[int] = set()
        queue: deque[int] = deque(self._deps.get(concept_id, []))
        while queue:
            n = queue.popleft()
            if n in seen:
                continue
            seen.add(n)
            queue.extend(self._deps.get(n, []))
        return seen

    def prerequisite_path(self, concept_id: int) -> list[Concept]:
        """Topological order of all prerequisites plus the target concept."""
        needed = self.transitive_prerequisites(concept_id) | {concept_id}
        indeg = {n: 0 for n in needed}
        adj: dict[int, list[int]] = defaultdict(list)
        for n in needed:
            for p in self._deps.get(n, []):
                if p in needed:
                    adj[p].append(n)
                    indeg[n] += 1
        q: deque[int] = deque(sorted(n for n in needed if indeg[n] == 0))
        order: list[int] = []
        while q:
            n = q.popleft()
            order.append(n)
            for m in sorted(adj.get(n, [])):
                indeg[m] -= 1
                if indeg[m] == 0:
                    q.append(m)
        if len(order) != len(needed):
            order = sorted(needed)
        return [self._concepts[i] for i in order if i in self._concepts]

    def metadata_summary(self) -> dict[str, object]:
        meta_path = self.graph_dir / "learning-graph.json"
        if meta_path.is_file():
            data = json.loads(meta_path.read_text(encoding="utf-8"))
            meta = data.get("metadata", {})
            return {
                "title": meta.get("title"),
                "concept_count": self.concept_count,
                "edge_count": len(data.get("edges", [])),
                "format": meta.get("format"),
            }
        return {"concept_count": self.concept_count}
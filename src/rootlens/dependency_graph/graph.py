from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

import networkx as nx


class DependencyGraph:
    """Directed graph where each edge means upstream -> downstream."""

    def __init__(self, edges: Iterable[tuple[str, str]] = ()) -> None:
        self.graph = nx.DiGraph()
        self.graph.add_edges_from(edges)

    @classmethod
    def from_file(cls, path: str | Path) -> DependencyGraph:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        edges = [(edge["from"], edge["to"]) for edge in data.get("edges", [])]
        graph = cls(edges)
        for node in data.get("services", []):
            graph.graph.add_node(node)
        return graph

    def proximity(self, candidate: str, affected_services: Iterable[str]) -> float:
        affected = set(affected_services)
        if candidate in affected:
            return 1.0
        best = 0
        for affected_service in affected:
            try:
                distance = nx.shortest_path_length(self.graph, candidate, affected_service)
                best = max(best, 1 if distance <= 2 else 0)
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                pass
        return float(best)

    def relationships(self) -> list[dict]:
        return [{"from": source, "to": target} for source, target in self.graph.edges()]

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

import networkx as nx


class DependencyGraph:
    """Directed graph where `service -> dependency` means the service calls that dependency."""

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
        affected = set(affected_services) - {candidate}
        if not affected:
            return 0.0
        support = 0.0
        for affected_service in affected:
            try:
                distance = nx.shortest_path_length(self.graph, affected_service, candidate)
                if 1 <= distance <= 2:
                    support += 1 / distance
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                pass
        return min(1.0, support / len(affected))

    def relationships(self) -> list[dict]:
        return [{"from": source, "to": target} for source, target in self.graph.edges()]

from __future__ import annotations

import networkx as nx


class EvidenceGraph:
    """Directed traceability graph connecting requirements, artifacts and evidence."""

    def __init__(self) -> None:
        self.graph = nx.DiGraph()

    def add_node(self, node_id: str, node_type: str, **attributes: str) -> None:
        self.graph.add_node(node_id, node_type=node_type, **attributes)

    def link(self, source: str, target: str, relation: str = "traces_to") -> None:
        if source not in self.graph or target not in self.graph:
            raise KeyError("Both traceability nodes must exist before linking")
        self.graph.add_edge(source, target, relation=relation)

    def missing_requirement_evidence(self) -> list[str]:
        missing = []
        for node, data in self.graph.nodes(data=True):
            if data.get("node_type") == "requirement":
                descendants = nx.descendants(self.graph, node)
                if not any(self.graph.nodes[item].get("node_type") == "evidence" for item in descendants):
                    missing.append(node)
        return missing

    def export(self) -> dict[str, list[dict[str, str]]]:
        return {
            "nodes": [{"id": str(n), **d} for n, d in self.graph.nodes(data=True)],
            "edges": [{"source": str(a), "target": str(b), **d} for a, b, d in self.graph.edges(data=True)],
        }

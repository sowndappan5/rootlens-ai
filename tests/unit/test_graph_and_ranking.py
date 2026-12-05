from rootlens.dependency_graph.graph import DependencyGraph


def test_graph_supports_cycles_and_disconnected_services():
    graph = DependencyGraph([
        ("api-gateway", "order"),
        ("order", "payment"),
        ("payment", "order"),
    ])
    graph.graph.add_node("isolated")
    assert set(graph.graph.successors("order")) == {"payment"}
    assert graph.proximity("isolated", ["payment"]) == 0

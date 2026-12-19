from rootlens.dependency_graph.graph import DependencyGraph
from rootlens.ranking.ranker import infer_cause


def test_graph_supports_cycles_and_disconnected_services():
    graph = DependencyGraph([
        ("api-gateway", "order"),
        ("order", "payment"),
        ("payment", "order"),
    ])
    graph.graph.add_node("isolated")
    assert set(graph.graph.successors("order")) == {"payment"}
    assert graph.proximity("isolated", ["payment"]) == 0


def test_dependency_score_tracks_affected_callers_and_excludes_self():
    graph = DependencyGraph([
        ("api-gateway", "order"),
        ("order", "payment"),
        ("payment", "database"),
    ])
    assert graph.proximity("database", ["database"]) == 0
    assert graph.proximity("database", ["payment", "order", "database"]) == 0.75
    assert graph.proximity("payment", ["order"]) == 1
    assert graph.proximity("api-gateway", ["database"]) == 0


def test_cause_classifier_requires_specific_evidence_and_abstains_on_near_matches():
    assert infer_cause("database", "database connection pool exhausted") == "Database connection pool exhaustion"
    assert infer_cause("database", "database query returned no rows") == "Unclassified abnormal pattern in database"
    assert infer_cause("order", "generic timeout after 5000ms") == "Unclassified abnormal pattern in order"
    assert infer_cause("payment", "database acquisition timed out after 5000ms") == "Unclassified abnormal pattern in payment"
    assert infer_cause("payment", "payment request timeout after 5000ms") == "Payment service timeout"

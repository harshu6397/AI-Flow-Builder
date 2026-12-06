import pytest

from app.engine.graph import ResolvedNode, WorkflowInvalid, build_plan, topological_order


def node(node_id, type_="text_transform", params=None):
    return ResolvedNode(id=node_id, type=type_, params=params if params is not None else {"operation": "trim"})


def test_chain_runs_in_dependency_order():
    assert topological_order(["c", "b", "a"], [("a", "b"), ("b", "c")]) == ["a", "b", "c"]


def test_independent_nodes_keep_listed_order():
    assert topological_order(["x", "y", "z"], []) == ["x", "y", "z"]


def test_diamond_runs_join_last():
    order = topological_order(["start", "left", "right", "join"],
                              [("start", "left"), ("start", "right"), ("left", "join"), ("right", "join")])
    assert order == ["start", "left", "right", "join"]


def test_cycle_is_rejected():
    with pytest.raises(WorkflowInvalid) as exc:
        topological_order(["a", "b", "c"], [("a", "b"), ("b", "c"), ("c", "b")])
    assert "cycle" in exc.value.problems[0]
    assert "b" in exc.value.problems[0] and "c" in exc.value.problems[0]


def test_all_problems_reported_together():
    with pytest.raises(WorkflowInvalid) as exc:
        build_plan(
            [node("a"), node("a"), node("b", type_="does_not_exist"), node("c", params={"operation": "explode"})],
            [("a", "ghost"), ("c", "c")],
        )
    text = " | ".join(exc.value.problems)
    assert "Duplicate node ids: a" in text
    assert "unknown node(s): ghost" in text
    assert "cannot connect to itself" in text
    assert "unknown type 'does_not_exist'" in text
    assert "Node c (text_transform): operation" in text


def test_cycle_reported_with_other_problems():
    with pytest.raises(WorkflowInvalid) as exc:
        build_plan([node("a"), node("b", type_="typo")], [("a", "b"), ("b", "a"), ("a", "ghost")])
    text = " | ".join(exc.value.problems)
    assert "cycle" in text and "unknown type 'typo'" in text and "ghost" in text


def test_limits_are_enforced():
    with pytest.raises(WorkflowInvalid) as exc:
        build_plan([node(f"n{i}") for i in range(4)], [], max_nodes=3)
    assert "Too many nodes" in exc.value.problems[0]


def test_valid_plan_has_parents_and_params():
    plan = build_plan([node("a"), node("b")], [("a", "b")])
    assert plan.order == ["a", "b"]
    assert plan.parents == {"a": [], "b": ["a"]}
    assert plan.params["b"].operation == "trim"

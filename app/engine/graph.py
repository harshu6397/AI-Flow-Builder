"""Workflow graph checks and run order.

A workflow is a directed acyclic graph (DAG): nodes are steps, edges say
"this step's outputs feed that step". Before saving or running, we check the
graph and work out an order where every node runs after all of its parents.
"""
import heapq
from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence, Tuple

from pydantic import ValidationError

from app.nodes.base import NodeParams
from app.nodes.registry import NODE_TYPES


@dataclass
class ResolvedNode:
    """A node with its final type and params (after merging any saved component)."""

    id: str
    type: str
    params: Dict[str, Any]
    label: str = ""


@dataclass
class Plan:
    order: List[str]
    parents: Dict[str, List[str]]
    params: Dict[str, NodeParams] = field(default_factory=dict)
    types: Dict[str, str] = field(default_factory=dict)


class WorkflowInvalid(Exception):
    def __init__(self, problems: List[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


def topological_order(node_ids: Sequence[str], edges: Sequence[Tuple[str, str]]) -> List[str]:
    """Kahn's algorithm. Ties are broken by the order nodes were listed, so the
    result is stable and easy to predict. Raises WorkflowInvalid on a cycle."""
    position = {node_id: i for i, node_id in enumerate(node_ids)}
    children: Dict[str, List[str]] = {node_id: [] for node_id in node_ids}
    in_degree = {node_id: 0 for node_id in node_ids}
    for source, target in edges:
        children[source].append(target)
        in_degree[target] += 1

    ready = [(position[n], n) for n in node_ids if in_degree[n] == 0]
    heapq.heapify(ready)
    order: List[str] = []
    while ready:
        _, node_id = heapq.heappop(ready)
        order.append(node_id)
        for child in children[node_id]:
            in_degree[child] -= 1
            if in_degree[child] == 0:
                heapq.heappush(ready, (position[child], child))

    if len(order) != len(node_ids):
        stuck = [n for n in node_ids if in_degree[n] > 0]
        raise WorkflowInvalid([f"Workflow has a cycle involving: {', '.join(stuck)}"])
    return order


def build_plan(
    nodes: Sequence[ResolvedNode],
    edges: Sequence[Tuple[str, str]],
    max_nodes: int = 50,
    max_edges: int = 100,
) -> Plan:
    """Check everything that can be checked before running, and collect every
    problem at once so the user can fix them in one go."""
    problems: List[str] = []

    if not nodes:
        problems.append("Workflow needs at least one node")
    if len(nodes) > max_nodes:
        problems.append(f"Too many nodes ({len(nodes)}); the limit is {max_nodes}")
    if len(edges) > max_edges:
        problems.append(f"Too many edges ({len(edges)}); the limit is {max_edges}")

    ids = [n.id for n in nodes]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        problems.append(f"Duplicate node ids: {', '.join(duplicates)}")

    known = set(ids)
    seen_edges = set()
    for source, target in edges:
        if source not in known or target not in known:
            missing = [x for x in (source, target) if x not in known]
            problems.append(f"Edge {source} -> {target} points to unknown node(s): {', '.join(missing)}")
        elif source == target:
            problems.append(f"Node {source} cannot connect to itself")
        elif (source, target) in seen_edges:
            problems.append(f"Edge {source} -> {target} is listed twice")
        seen_edges.add((source, target))

    validated: Dict[str, NodeParams] = {}
    for node in nodes:
        node_type = NODE_TYPES.get(node.type)
        if node_type is None:
            problems.append(
                f"Node {node.id}: unknown type '{node.type}'. Available: {', '.join(NODE_TYPES)}"
            )
            continue
        try:
            validated[node.id] = node_type.Params.model_validate(node.params)
        except ValidationError as exc:
            for err in exc.errors():
                where = ".".join(str(p) for p in err["loc"]) or "params"
                problems.append(f"Node {node.id} ({node.type}): {where}: {err['msg']}")

    # Check for loops too, using only the edges that make sense, so a cycle is
    # reported together with every other problem.
    order: List[str] = []
    if not duplicates:
        usable = [(s, t) for s, t in dict.fromkeys(edges) if s in known and t in known and s != t]
        try:
            order = topological_order(ids, usable)
        except WorkflowInvalid as exc:
            problems.extend(exc.problems)

    if problems:
        raise WorkflowInvalid(problems)

    parents: Dict[str, List[str]] = {node_id: [] for node_id in ids}
    for source, target in edges:
        parents[target].append(source)

    return Plan(order=order, parents=parents, params=validated, types={n.id: n.type for n in nodes})

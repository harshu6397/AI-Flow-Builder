from typing import Dict, List

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.database import COMPONENTS, EXECUTIONS, WORKFLOWS
from app.core.errors import NotFoundError, ValidationFailed
from app.engine.executor import run_plan
from app.engine.graph import Plan, ResolvedNode, WorkflowInvalid, build_plan
from app.schemas.workflow import ExecutionOut, Node, WorkflowCreate, WorkflowOut, WorkflowUpdate
from app.services.common import now, owned, to_out


async def _resolve_nodes(db: AsyncIOMotorDatabase, user_id: str, nodes: List[Node]) -> List[ResolvedNode]:
    """Merge saved components into nodes. Only the user's own components can be used."""
    wanted = {n.component_id for n in nodes if n.component_id}
    components: Dict[str, dict] = {}
    if wanted:
        ids = [ObjectId(cid) for cid in wanted if ObjectId.is_valid(cid)]  # bad ids -> "not found" below
        async for doc in db[COMPONENTS].find({"_id": {"$in": ids}, "user_id": user_id}):
            components[str(doc["_id"])] = doc

    resolved, problems = [], []
    for node in nodes:
        node_type, params = node.type, dict(node.params)
        if node.component_id:
            component = components.get(node.component_id)
            if not component:
                problems.append(f"Node {node.id}: component {node.component_id} not found")
                continue
            node_type = node.type or component["type"]
            if node_type != component["type"]:
                problems.append(f"Node {node.id}: type '{node.type}' does not match its component")
                continue
            params = {**component["params"], **node.params}
        if not node_type:
            problems.append(f"Node {node.id}: needs a 'type' or a 'component_id'")
            continue
        resolved.append(ResolvedNode(id=node.id, type=node_type, params=params, label=node.label or ""))
    if problems:
        raise ValidationFailed("Workflow is not valid", problems)
    return resolved


async def _plan(db: AsyncIOMotorDatabase, user_id: str, nodes: List[Node], edges) -> Plan:
    resolved = await _resolve_nodes(db, user_id, nodes)
    try:
        return build_plan(
            resolved,
            [(e.source, e.target) for e in edges],
            max_nodes=settings.MAX_NODES_PER_WORKFLOW,
            max_edges=settings.MAX_EDGES_PER_WORKFLOW,
        )
    except WorkflowInvalid as exc:
        raise ValidationFailed("Workflow is not valid", exc.problems)


async def create(db: AsyncIOMotorDatabase, user_id: str, data: WorkflowCreate) -> WorkflowOut:
    await _plan(db, user_id, data.nodes, data.edges)  # reject broken graphs before saving
    doc = {**data.model_dump(), "user_id": user_id, "created_at": now(), "updated_at": now()}
    result = await db[WORKFLOWS].insert_one(doc)
    doc["_id"] = result.inserted_id
    return WorkflowOut(**to_out(doc))


async def list_for_user(db: AsyncIOMotorDatabase, user_id: str) -> List[WorkflowOut]:
    cursor = db[WORKFLOWS].find({"user_id": user_id}).sort("updated_at", -1)
    return [WorkflowOut(**to_out(doc)) async for doc in cursor]


async def get(db: AsyncIOMotorDatabase, user_id: str, workflow_id: str) -> WorkflowOut:
    doc = await db[WORKFLOWS].find_one(owned(workflow_id, user_id, "Workflow"))
    if not doc:
        raise NotFoundError("Workflow not found")
    return WorkflowOut(**to_out(doc))


async def update(db: AsyncIOMotorDatabase, user_id: str, workflow_id: str, data: WorkflowUpdate) -> WorkflowOut:
    current = await get(db, user_id, workflow_id)
    changes = data.model_dump(exclude_unset=True)
    nodes = data.nodes if data.nodes is not None else current.nodes
    edges = data.edges if data.edges is not None else current.edges
    await _plan(db, user_id, nodes, edges)
    changes["updated_at"] = now()
    await db[WORKFLOWS].update_one(owned(workflow_id, user_id, "Workflow"), {"$set": changes})
    return await get(db, user_id, workflow_id)


async def delete(db: AsyncIOMotorDatabase, user_id: str, workflow_id: str) -> None:
    result = await db[WORKFLOWS].delete_one(owned(workflow_id, user_id, "Workflow"))
    if result.deleted_count == 0:
        raise NotFoundError("Workflow not found")
    await db[EXECUTIONS].delete_many({"workflow_id": workflow_id, "user_id": user_id})


async def validate(db: AsyncIOMotorDatabase, user_id: str, data: WorkflowCreate) -> List[str]:
    """Dry run of the checks; returns the run order."""
    plan = await _plan(db, user_id, data.nodes, data.edges)
    return plan.order


async def execute(db: AsyncIOMotorDatabase, user_id: str, workflow_id: str, workflow_input: dict) -> ExecutionOut:
    workflow = await get(db, user_id, workflow_id)
    plan = await _plan(db, user_id, workflow.nodes, workflow.edges)
    started_at = now()
    result = await run_plan(plan, workflow_input, settings.NODE_TIMEOUT_SECONDS)

    doc = {
        "workflow_id": workflow_id,
        "user_id": user_id,
        "status": result.status,
        "input": workflow_input,
        "output": result.output,
        "steps": [s.model_dump() for s in result.steps],
        "error": result.error,
        "started_at": started_at,
        "duration_ms": result.duration_ms,
    }
    inserted = await db[EXECUTIONS].insert_one(doc)
    doc["_id"] = inserted.inserted_id
    return ExecutionOut(**to_out(doc))


async def list_executions(db: AsyncIOMotorDatabase, user_id: str, workflow_id: str, limit: int = 20) -> List[ExecutionOut]:
    await get(db, user_id, workflow_id)  # 404 unless the workflow is the user's
    cursor = (
        db[EXECUTIONS].find({"workflow_id": workflow_id, "user_id": user_id}).sort("started_at", -1).limit(limit)
    )
    return [ExecutionOut(**to_out(doc)) async for doc in cursor]

from typing import List

from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import ValidationError

from app.core.database import COMPONENTS
from app.core.errors import NotFoundError, ValidationFailed
from app.nodes.registry import NODE_TYPES
from app.schemas.component import ComponentCreate, ComponentOut, ComponentUpdate
from app.services.common import now, owned, to_out


def _check_params(node_type: str, params: dict) -> None:
    if node_type not in NODE_TYPES:
        raise ValidationFailed(f"Unknown node type '{node_type}'", list(NODE_TYPES))
    try:
        NODE_TYPES[node_type].Params.model_validate(params)
    except ValidationError as exc:
        problems = [f"{'.'.join(map(str, e['loc'])) or 'params'}: {e['msg']}" for e in exc.errors()]
        raise ValidationFailed("Invalid component params", problems)


async def create(db: AsyncIOMotorDatabase, user_id: str, data: ComponentCreate) -> ComponentOut:
    _check_params(data.type, data.params)
    doc = {**data.model_dump(), "user_id": user_id, "created_at": now(), "updated_at": now()}
    result = await db[COMPONENTS].insert_one(doc)
    doc["_id"] = result.inserted_id
    return ComponentOut(**to_out(doc))


async def list_for_user(db: AsyncIOMotorDatabase, user_id: str) -> List[ComponentOut]:
    cursor = db[COMPONENTS].find({"user_id": user_id}).sort("created_at", -1)
    return [ComponentOut(**to_out(doc)) async for doc in cursor]


async def get(db: AsyncIOMotorDatabase, user_id: str, component_id: str) -> ComponentOut:
    doc = await db[COMPONENTS].find_one(owned(component_id, user_id, "Component"))
    if not doc:
        raise NotFoundError("Component not found")
    return ComponentOut(**to_out(doc))


async def update(db: AsyncIOMotorDatabase, user_id: str, component_id: str, data: ComponentUpdate) -> ComponentOut:
    existing = await get(db, user_id, component_id)
    changes = data.model_dump(exclude_unset=True)
    if "params" in changes:
        _check_params(existing.type, changes["params"])
    changes["updated_at"] = now()
    await db[COMPONENTS].update_one(owned(component_id, user_id, "Component"), {"$set": changes})
    return await get(db, user_id, component_id)


async def delete(db: AsyncIOMotorDatabase, user_id: str, component_id: str) -> None:
    result = await db[COMPONENTS].delete_one(owned(component_id, user_id, "Component"))
    if result.deleted_count == 0:
        raise NotFoundError("Component not found")

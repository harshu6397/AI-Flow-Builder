from fastapi import APIRouter, Depends, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_db
from app.core.errors import envelope
from app.schemas.component import ComponentCreate, ComponentUpdate
from app.schemas.user import UserOut
from app.services import component_service
from app.services.auth_service import current_user

router = APIRouter(prefix="/components", tags=["Components"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_component(data: ComponentCreate, user: UserOut = Depends(current_user),
                           db: AsyncIOMotorDatabase = Depends(get_db)):
    component = await component_service.create(db, user.id, data)
    return envelope(True, "Component created", component.model_dump(mode="json"))


@router.get("")
async def list_components(user: UserOut = Depends(current_user), db: AsyncIOMotorDatabase = Depends(get_db)):
    items = await component_service.list_for_user(db, user.id)
    return envelope(True, "Components", [c.model_dump(mode="json") for c in items])


@router.get("/{component_id}")
async def get_component(component_id: str, user: UserOut = Depends(current_user),
                        db: AsyncIOMotorDatabase = Depends(get_db)):
    component = await component_service.get(db, user.id, component_id)
    return envelope(True, "Component", component.model_dump(mode="json"))


@router.patch("/{component_id}")
async def update_component(component_id: str, data: ComponentUpdate, user: UserOut = Depends(current_user),
                           db: AsyncIOMotorDatabase = Depends(get_db)):
    component = await component_service.update(db, user.id, component_id, data)
    return envelope(True, "Component updated", component.model_dump(mode="json"))


@router.delete("/{component_id}")
async def delete_component(component_id: str, user: UserOut = Depends(current_user),
                           db: AsyncIOMotorDatabase = Depends(get_db)):
    await component_service.delete(db, user.id, component_id)
    return envelope(True, "Component deleted")

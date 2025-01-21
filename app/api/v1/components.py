from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional, Dict, Any
from app.schemas.component import ComponentCreate, ComponentUpdate, ComponentExecutionResult
from app.services.auth_service import AuthService
from app.services.component_service import ComponentService
from app.handlers.auth_handlers import AuthHandlers
from app.models.user import UserModel
from app.handlers.response_handler import success, error
from app.constants import (
    COMPONENT_CREATED,
    COMPONENT_UPDATED,
    COMPONENT_DELETED,
    COMPONENT_RETRIEVED,
    COMPONENT_LIST_RETRIEVED,
    COMPONENT_EXECUTED,
    COMPONENT_NOT_FOUND,
    COMPONENT_EXECUTION_ERROR
)

router = APIRouter()
component_service = ComponentService()
auth_handlers = AuthHandlers(AuthService())

@router.post("/components", response_model=Dict[str, Any])
async def create_component(
    component_data: ComponentCreate,
    current_user: UserModel = Depends(auth_handlers.get_current_user)
):
    """Create new component."""
    try:
        component = await component_service.create_component(component_data)
        return success(
            message=COMPONENT_CREATED,
            data=component.dict()
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

@router.get("/components", response_model=Dict[str, Any])
async def get_components(
    category: Optional[str] = None,
    current_user: UserModel = Depends(auth_handlers.get_current_user)
):
    """Get all components, optionally filtered by category."""
    try:
        components = await component_service.get_components(category)
        return success(
            message=COMPONENT_LIST_RETRIEVED,
            data=[c.dict() for c in components]
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

@router.get("/components/{component_id}", response_model=Dict[str, Any])
async def get_component(
    component_id: str,
    current_user: UserModel = Depends(auth_handlers.get_current_user)
):
    """Get component by ID."""
    try:
        component = await component_service.get_component(component_id)
        if not component:
            return error(
                message=COMPONENT_NOT_FOUND,
                status_code=status.HTTP_404_NOT_FOUND
            )
        return success(
            message=COMPONENT_RETRIEVED,
            data=component.dict()
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

@router.put("/components/{component_id}", response_model=Dict[str, Any])
async def update_component(
    component_id: str,
    component_data: ComponentUpdate,
    current_user: UserModel = Depends(auth_handlers.get_current_user)
):
    """Update component."""
    try:
        component = await component_service.update_component(component_id, component_data)
        if not component:
            return error(
                message=COMPONENT_NOT_FOUND,
                status_code=status.HTTP_404_NOT_FOUND
            )
        return success(
            message=COMPONENT_UPDATED,
            data=component.dict()
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

@router.delete("/components/{component_id}", response_model=Dict[str, Any])
async def delete_component(
    component_id: str,
    current_user: UserModel = Depends(auth_handlers.get_current_user)
):
    """Delete component."""
    try:
        deleted = await component_service.delete_component(component_id)
        if not deleted:
            return error(
                message=COMPONENT_NOT_FOUND,
                status_code=status.HTTP_404_NOT_FOUND
            )
        return success(
            message=COMPONENT_DELETED
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

@router.post("/components/{component_id}/execute", response_model=Dict[str, Any])
async def execute_component(
    component_id: str,
    input_data: Dict[str, Any],
    current_user: UserModel = Depends(auth_handlers.get_current_user)
):
    """Execute component."""
    try:
        result = await component_service.execute_component(component_id, input_data)
        if result.error:
            return error(
                message=f"{COMPONENT_EXECUTION_ERROR}: {result.error}",
                data={
                    "component_id": result.component_id,
                    "execution_time": result.execution_time,
                    "inputs": result.inputs
                },
                status_code=status.HTTP_400_BAD_REQUEST
            )
        return success(
            message=COMPONENT_EXECUTED,
            data={
                "component_id": result.component_id,
                "outputs": result.outputs,
                "execution_time": result.execution_time
            }
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

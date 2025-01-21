from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any
from app.schemas.workflow import WorkflowCreate, WorkflowUpdate, WorkflowExecutionResult
from app.services.auth_service import AuthService
from app.services.workflow_service import WorkflowService
from app.handlers.auth_handlers import AuthHandlers
from app.models.user import UserModel
from app.handlers.response_handler import success, error
from app.constants import (
    WORKFLOW_CREATED,
    WORKFLOW_UPDATED,
    WORKFLOW_DELETED,
    WORKFLOW_RETRIEVED,
    WORKFLOW_LIST_RETRIEVED,
    WORKFLOW_EXECUTED,
    WORKFLOW_NOT_FOUND,
    WORKFLOW_EXECUTION_ERROR
)

router = APIRouter()
workflow_service = WorkflowService()
auth_handlers = AuthHandlers(AuthService())

@router.post("/workflows", response_model=Dict[str, Any])
async def create_workflow(
    workflow_data: WorkflowCreate,
    current_user: UserModel = Depends(auth_handlers.get_current_user)
):
    """Create new workflow."""
    try:
        workflow = await workflow_service.create_workflow(current_user.id, workflow_data)
        return success(
            message=WORKFLOW_CREATED,
            data=workflow.dict()
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

@router.get("/workflows", response_model=Dict[str, Any])
async def get_workflows(current_user: UserModel = Depends(auth_handlers.get_current_user)):
    """Get all workflows for current user."""
    try:
        workflows = await workflow_service.get_user_workflows(current_user.id)
        return success(
            message=WORKFLOW_LIST_RETRIEVED,
            data=[w.dict() for w in workflows]
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

@router.get("/workflows/{workflow_id}", response_model=Dict[str, Any])
async def get_workflow(
    workflow_id: str,
    current_user: UserModel = Depends(auth_handlers.get_current_user)
):
    """Get workflow by ID."""
    try:
        workflow = await workflow_service.get_workflow(workflow_id)
        if not workflow:
            return error(
                message=WORKFLOW_NOT_FOUND,
                status_code=status.HTTP_404_NOT_FOUND
            )
        return success(
            message=WORKFLOW_RETRIEVED,
            data=workflow.dict()
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

@router.put("/workflows/{workflow_id}", response_model=Dict[str, Any])
async def update_workflow(
    workflow_id: str,
    workflow_data: WorkflowUpdate,
    current_user: UserModel = Depends(auth_handlers.get_current_user)
):
    """Update workflow."""
    try:
        workflow = await workflow_service.update_workflow(workflow_id, workflow_data)
        if not workflow:
            return error(
                message=WORKFLOW_NOT_FOUND,
                status_code=status.HTTP_404_NOT_FOUND
            )
        return success(
            message=WORKFLOW_UPDATED,
            data=workflow.dict()
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

@router.delete("/workflows/{workflow_id}", response_model=Dict[str, Any])
async def delete_workflow(
    workflow_id: str,
    current_user: UserModel = Depends(auth_handlers.get_current_user)
):
    """Delete workflow."""
    try:
        deleted = await workflow_service.delete_workflow(workflow_id)
        if not deleted:
            return error(
                message=WORKFLOW_NOT_FOUND,
                status_code=status.HTTP_404_NOT_FOUND
            )
        return success(
            message=WORKFLOW_DELETED
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

@router.post("/workflows/{workflow_id}/execute", response_model=Dict[str, Any])
async def execute_workflow(
    workflow_id: str,
    input_data: Dict[str, Any],
    current_user: UserModel = Depends(auth_handlers.get_current_user)
):
    """Execute workflow."""
    try:
        result = await workflow_service.execute_workflow(workflow_id, input_data)
        if result.error:
            return error(
                message=f"{WORKFLOW_EXECUTION_ERROR}: {result.error}",
                data={
                    "workflow_id": result.workflow_id,
                    "execution_time": result.execution_time,
                    "inputs": result.inputs
                },
                status_code=status.HTTP_400_BAD_REQUEST
            )
        return success(
            message=WORKFLOW_EXECUTED,
            data={
                "workflow_id": result.workflow_id,
                "status": result.status,
                "result": result.result,
                "execution_time": result.execution_time
            }
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

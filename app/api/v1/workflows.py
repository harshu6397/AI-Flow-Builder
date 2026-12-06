from fastapi import APIRouter, Depends, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_db
from app.core.errors import envelope
from app.schemas.user import UserOut
from app.schemas.workflow import RunRequest, WorkflowCreate, WorkflowUpdate
from app.services import workflow_service
from app.services.auth_service import current_user

router = APIRouter(prefix="/workflows", tags=["Workflows"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_workflow(data: WorkflowCreate, user: UserOut = Depends(current_user),
                          db: AsyncIOMotorDatabase = Depends(get_db)):
    workflow = await workflow_service.create(db, user.id, data)
    return envelope(True, "Workflow created", workflow.model_dump(mode="json"))


@router.post("/validate")
async def validate_workflow(data: WorkflowCreate, user: UserOut = Depends(current_user),
                            db: AsyncIOMotorDatabase = Depends(get_db)):
    """Check a workflow without saving it. Returns the order the nodes would run in."""
    order = await workflow_service.validate(db, user.id, data)
    return envelope(True, "Workflow is valid", {"run_order": order})


@router.get("")
async def list_workflows(user: UserOut = Depends(current_user), db: AsyncIOMotorDatabase = Depends(get_db)):
    items = await workflow_service.list_for_user(db, user.id)
    return envelope(True, "Workflows", [w.model_dump(mode="json") for w in items])


@router.get("/{workflow_id}")
async def get_workflow(workflow_id: str, user: UserOut = Depends(current_user),
                       db: AsyncIOMotorDatabase = Depends(get_db)):
    workflow = await workflow_service.get(db, user.id, workflow_id)
    return envelope(True, "Workflow", workflow.model_dump(mode="json"))


@router.patch("/{workflow_id}")
async def update_workflow(workflow_id: str, data: WorkflowUpdate, user: UserOut = Depends(current_user),
                          db: AsyncIOMotorDatabase = Depends(get_db)):
    workflow = await workflow_service.update(db, user.id, workflow_id, data)
    return envelope(True, "Workflow updated", workflow.model_dump(mode="json"))


@router.delete("/{workflow_id}")
async def delete_workflow(workflow_id: str, user: UserOut = Depends(current_user),
                          db: AsyncIOMotorDatabase = Depends(get_db)):
    await workflow_service.delete(db, user.id, workflow_id)
    return envelope(True, "Workflow deleted")


@router.post("/{workflow_id}/run")
async def run_workflow(workflow_id: str, body: RunRequest, user: UserOut = Depends(current_user),
                       db: AsyncIOMotorDatabase = Depends(get_db)):
    """Run the workflow. A failed node still returns 200 with status "failed" and the full trace."""
    execution = await workflow_service.execute(db, user.id, workflow_id, body.input)
    message = "Workflow ran successfully" if execution.status == "success" else "Workflow failed"
    return envelope(execution.status == "success", message, execution.model_dump(mode="json"))


@router.get("/{workflow_id}/executions")
async def list_executions(workflow_id: str, limit: int = Query(20, ge=1, le=100),
                          user: UserOut = Depends(current_user), db: AsyncIOMotorDatabase = Depends(get_db)):
    items = await workflow_service.list_executions(db, user.id, workflow_id, limit)
    return envelope(True, "Executions", [e.model_dump(mode="json") for e in items])

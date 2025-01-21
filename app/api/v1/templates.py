"""API endpoints for template-based component creation."""
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.handlers.auth_handlers import AuthHandlers
from app.services.auth_service import AuthService
from app.services.template_service import TemplateService
from app.services.component_service import ComponentService
from app.models.user import UserModel


router = APIRouter()
auth_handler = AuthHandlers(AuthService())

def get_template_service():
    component_service = ComponentService()
    return TemplateService(component_service)

class TemplateComponentCreate(BaseModel):
    provider: str
    name: str
    description: Optional[str] = None
    model_params: Optional[Dict[str, Any]] = None

@router.post("/templates/components", response_model=Dict[str, Any])
async def create_component_from_template(
    data: TemplateComponentCreate,
    template_service: TemplateService = Depends(get_template_service),
    current_user: UserModel = Depends(auth_handler.get_current_user),
):
    """Create a new component from a model template."""
    try:
        component = await template_service.create_component_from_template(
            provider=data.provider,
            name=data.name,
            description=data.description,
            model_params=data.model_params
        )
        return component
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating component: {str(e)}"
        ) 
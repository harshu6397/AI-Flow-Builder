"""Service for handling model templates and component creation."""
from typing import Dict, Any

from app.templates.model_templates import get_model_template
from app.services.component_service import ComponentService
from app.schemas.component import ComponentCreate

class TemplateService:
    def __init__(self, component_service: ComponentService):
        self.component_service = component_service

    async def create_component_from_template(
        self,
        provider: str,
        name: str,
        description: str = None,
        model_params: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Create a new component from a model template."""
        # Get the base template
        template = get_model_template(provider)
        
        # Update template with provided parameters
        template["name"] = name
        if description:
            template["description"] = description
            
        # Update model parameters if provided
        if model_params:
            for input_param in template["inputs"]:
                if input_param["name"] in model_params:
                    input_param["default"] = model_params[input_param["name"]]

        # Create component using the template
        component_data = ComponentCreate(
            name=template["name"],
            type=template["type"],
            category=template["category"],
            description=template["description"],
            inputs=template["inputs"],
            outputs=template["outputs"],
            code=template["code"]
        )

        # Create component
        try:
            component = await self.component_service.create_component(component_data)
            
            # Since component is already a dictionary, we can return it directly
            return component
            
        except Exception as e:
            raise ValueError(f"Error creating component: {str(e)}") 
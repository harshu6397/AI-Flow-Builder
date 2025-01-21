from typing import List, Optional, Dict, Any
from datetime import datetime
import openai
import groq
from app.core.database import get_database
from app.models.component import ComponentModel
from app.schemas.component import ComponentCreate, ComponentUpdate, ComponentExecutionResult
from bson import ObjectId
import json
import requests
from app.utils.logger import logger
from app.core.config import settings

class ComponentService:
    def __init__(self):
        self.collection_name = ComponentModel.collection_name
    
    async def create_component(self, component_data: ComponentCreate) -> ComponentModel:
        """Create new component."""
        db = await get_database()
        
        component = ComponentModel(
            name=component_data.name,
            type=component_data.type,
            category=component_data.category,
            inputs=component_data.inputs,
            outputs=component_data.outputs,
            code=component_data.code,
            description=component_data.description,
            icon=component_data.icon
        )
        
        await db[self.collection_name].insert_one(component.to_db())
        return component.to_dict()
    
    async def get_component(self, component_id: str) -> Optional[ComponentModel]:
        """Get component by ID."""
        db = await get_database()
        component_data = await db[self.collection_name].find_one({"_id": ObjectId(component_id)})
        if component_data:
            return ComponentModel.from_db(component_data)
        return None
    
    async def get_components(self, category: Optional[str] = None) -> List[ComponentModel]:
        """Get all components, optionally filtered by category."""
        db = await get_database()
        query = {"is_active": True}
        if category:
            query["category"] = category
            
        cursor = db[self.collection_name].find(query)
        components = []
        async for component_data in cursor:
            components.append(ComponentModel.from_db(component_data))
        return components
    
    async def update_component(self, component_id: str, component_data: ComponentUpdate) -> Optional[ComponentModel]:
        """Update component."""
        db = await get_database()
        update_data = component_data.dict(exclude_unset=True)
        update_data["updated_at"] = datetime.utcnow()
        
        result = await db[self.collection_name].find_one_and_update(
            {"_id": ObjectId(component_id)},
            {"$set": update_data},
            return_document=True
        )
        
        if result:
            return ComponentModel.from_db(result)
        return None
    
    async def delete_component(self, component_id: str) -> bool:
        """Delete component."""
        db = await get_database()
        result = await db[self.collection_name].delete_one({"_id": ObjectId(component_id)})
        return result.deleted_count > 0
    
    def _validate_input_data(self, component: ComponentModel, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate input data against component input schema."""
        validated_data = {}
        
        # Check for required inputs
        for input_schema in component.inputs:
            logger.info(f"Input schema: {input_schema}")
            if input_schema.required and input_schema.name not in input_data:
                raise ValueError(f"Required input '{input_schema.name}' is missing")
            
            if input_schema.name in input_data:
                value = input_data[input_schema.name]
                # Basic type validation
                if input_schema.type == "string" and not isinstance(value, str):
                    raise ValueError(f"Input '{input_schema.name}' must be a string")
                elif input_schema.type == "number" and not isinstance(value, (int, float)):
                    raise ValueError(f"Input '{input_schema.name}' must be a number")
                elif input_schema.type == "boolean" and not isinstance(value, bool):
                    raise ValueError(f"Input '{input_schema.name}' must be a boolean")
                elif input_schema.type == "object" and not isinstance(value, dict):
                    raise ValueError(f"Input '{input_schema.name}' must be an object")
                elif input_schema.type == "array" and not isinstance(value, list):
                    raise ValueError(f"Input '{input_schema.name}' must be an array")
                
                validated_data[input_schema.name] = value
            elif input_schema.default is not None:
                validated_data[input_schema.name] = input_schema.default
        
        return validated_data
    
    def _validate_output_data(self, component: ComponentModel, output_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate output data against component output schema."""
        validated_data = {}
        
        for output_schema in component.outputs:
            if output_schema.name not in output_data:
                raise ValueError(f"Output '{output_schema.name}' is missing from component result")
            
            value = output_data[output_schema.name]
            # Basic type validation
            if output_schema.type == "string" and not isinstance(value, str):
                raise ValueError(f"Output '{output_schema.name}' must be a string")
            elif output_schema.type == "number" and not isinstance(value, (int, float)):
                raise ValueError(f"Output '{output_schema.name}' must be a number")
            elif output_schema.type == "boolean" and not isinstance(value, bool):
                raise ValueError(f"Output '{output_schema.name}' must be a boolean")
            elif output_schema.type == "object" and not isinstance(value, dict):
                raise ValueError(f"Output '{output_schema.name}' must be an object")
            elif output_schema.type == "array" and not isinstance(value, list):
                raise ValueError(f"Output '{output_schema.name}' must be an array")
            
            validated_data[output_schema.name] = value
        
        return validated_data
    
    async def _execute_component_code(self, component: ComponentModel, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute component code in a safe environment."""
        # Create a safe globals dictionary with limited built-ins
        safe_globals = {
            'json': json,
            'dict': dict,
            'list': list,
            'str': str,
            'int': int,
            'float': float,
            'bool': bool,
            'len': len,
            'print': print,
            'Exception': Exception,
            'ValueError': ValueError,
            'requests': requests,
            'openai': openai,
            'settings': settings,
            'groq': groq,
        }
        
        # Create local namespace for execution
        local_namespace = {'input_data': input_data}
        
        try:
            # Print component code for debugging
            logger.info(f"Executing component code:\n{component.code}")
            
            # Execute the component code
            exec(component.code, safe_globals, local_namespace)
            
            # Get the process function
            if 'process' not in local_namespace:
                raise ValueError("Component code must define a 'process' function")
            
            process_func = local_namespace['process']
            result = process_func(input_data)
            
            if not isinstance(result, dict):
                raise ValueError("Component process function must return a dictionary")
            
            return result
        except SyntaxError as e:
            raise ValueError(f"Syntax error in component code: {str(e)}")
        except Exception as e:
            raise ValueError(f"Error executing component code: {str(e)}")
    
    async def execute_component(self, component_id: str, input_data: Dict[str, Any]) -> ComponentExecutionResult:
        """Execute component with given input data."""
        component = await self.get_component(component_id)
        if not component:
            raise ValueError("Component not found")

        logger.info(f"Inside execute_component: {component.name} (ID: {component.id})")
        logger.info(f"Input data: {input_data}")
        start_time = datetime.utcnow()
        outputs = {}
        error = None
        
        try:
            # 1. Validate input data
            validated_input = self._validate_input_data(component, input_data)
            
            # 2. Execute component code
            result = await self._execute_component_code(component, validated_input)
            
            # 3. Validate outputs
            outputs = self._validate_output_data(component, result)
            
        except Exception as e:
            error = str(e)
        
        execution_time = (datetime.utcnow() - start_time).total_seconds()
        
        return ComponentExecutionResult(
            component_id=component_id,
            inputs=input_data,
            outputs=outputs,
            error=error,
            execution_time=execution_time
        )

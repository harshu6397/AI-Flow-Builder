from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, List, Optional, Any
from datetime import datetime

class ComponentInput(BaseModel):
    name: str
    type: str
    description: Optional[str] = None
    required: bool = True
    default: Optional[Any] = None
    
    model_config = ConfigDict(from_attributes=True)

class ComponentOutput(BaseModel):
    name: str
    type: str
    description: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

class ComponentBase(BaseModel):
    name: str
    description: Optional[str] = None
    type: str
    category: str
    inputs: List[ComponentInput]
    outputs: List[ComponentOutput]
    icon: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

class ComponentCreate(ComponentBase):
    code: str

class ComponentUpdate(ComponentBase):
    code: Optional[str] = None

class ComponentInDB(ComponentBase):
    id: str
    code: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True
    
    model_config = ConfigDict(from_attributes=True)

class Component(ComponentInDB):
    pass

class ComponentExecutionResult(BaseModel):
    component_id: str
    inputs: Dict[str, Any]
    outputs: Dict[str, Any]
    error: Optional[str] = None
    execution_time: float
    
    model_config = ConfigDict(from_attributes=True)

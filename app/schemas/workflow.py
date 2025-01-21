from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, List, Optional, Any
from datetime import datetime

class NodeBase(BaseModel):
    id: str
    type: str
    position: Dict[str, int]
    data: Dict[str, Any]
    
    model_config = ConfigDict(from_attributes=True)

class EdgeBase(BaseModel):
    id: str
    source: str
    target: str
    type: str = "default"
    
    model_config = ConfigDict(from_attributes=True)

class WorkflowBase(BaseModel):
    name: str
    description: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

class WorkflowCreate(WorkflowBase):
    nodes: List[NodeBase]
    edges: List[EdgeBase]

class WorkflowUpdate(WorkflowBase):
    nodes: Optional[List[NodeBase]] = None
    edges: Optional[List[EdgeBase]] = None

class WorkflowInDB(WorkflowBase):
    id: str
    user_id: str
    nodes: List[NodeBase]
    edges: List[EdgeBase]
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True
    
    model_config = ConfigDict(from_attributes=True)

class Workflow(WorkflowInDB):
    pass

class WorkflowExecutionResult(BaseModel):
    workflow_id: str
    status: str
    result: Dict[str, Any]
    error: Optional[str] = None
    execution_time: float
    
    model_config = ConfigDict(from_attributes=True)

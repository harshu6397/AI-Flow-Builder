from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

ID_PATTERN = r"^[A-Za-z0-9_-]{1,64}$"


class Node(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=ID_PATTERN)
    type: Optional[str] = Field(None, description="Node type, e.g. 'llm'. Optional when component_id is set")
    component_id: Optional[str] = Field(None, description="Use a saved component's type and params")
    params: Dict[str, Any] = Field(default_factory=dict, description="Overrides the component's params")
    label: Optional[str] = Field(None, max_length=80)
    position: Optional[Dict[str, float]] = None


class Edge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str = Field(..., pattern=ID_PATTERN)
    target: str = Field(..., pattern=ID_PATTERN)


class WorkflowCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    nodes: List[Node]
    edges: List[Edge] = Field(default_factory=list)


class WorkflowUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    nodes: Optional[List[Node]] = None
    edges: Optional[List[Edge]] = None


class WorkflowOut(WorkflowCreate):
    id: str
    created_at: datetime
    updated_at: datetime


class RunRequest(BaseModel):
    input: Dict[str, Any] = Field(default_factory=dict, description="Values the first nodes can use")


class StepTrace(BaseModel):
    node_id: str
    type: str
    status: str  # "success" | "error" | "skipped"
    inputs: Dict[str, Any] = Field(default_factory=dict)
    outputs: Dict[str, Any] = Field(default_factory=dict)
    meta: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None
    duration_ms: float = 0


class ExecutionOut(BaseModel):
    id: str
    workflow_id: str
    status: str  # "success" | "failed"
    input: Dict[str, Any]
    output: Dict[str, Any]
    steps: List[StepTrace]
    error: Optional[str] = None
    started_at: datetime
    duration_ms: float

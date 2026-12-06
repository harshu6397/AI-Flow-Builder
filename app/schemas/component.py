from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class ComponentCreate(BaseModel):
    """A saved, reusable node configuration, e.g. 'Groq llama, temperature 0.2'."""

    name: str = Field(..., min_length=1, max_length=100)
    type: str = Field(..., description="One of the node types from GET /api/v1/nodes")
    params: Dict[str, Any] = Field(default_factory=dict)
    description: Optional[str] = Field(None, max_length=500)


class ComponentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    params: Optional[Dict[str, Any]] = None
    description: Optional[str] = Field(None, max_length=500)


class ComponentOut(ComponentCreate):
    id: str
    created_at: datetime
    updated_at: datetime

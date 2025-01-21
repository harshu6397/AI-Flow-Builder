from typing import Optional, List, Dict, Any
from datetime import datetime
from bson import ObjectId
from app.schemas.workflow import NodeBase, EdgeBase

class WorkflowModel:
    collection_name = "workflows"
    
    def __init__(
        self,
        name: str,
        user_id: str,
        nodes: List[NodeBase],
        edges: List[EdgeBase],
        description: Optional[str] = None,
        is_active: bool = True,
        created_at: datetime = None,
        updated_at: datetime = None,
        id: Optional[str] = None
    ):
        self.name = name
        self.user_id = user_id
        self.nodes = nodes
        self.edges = edges
        self.description = description
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
        self.id = id or str(ObjectId())
    
    @classmethod
    def from_db(cls, data: dict) -> "WorkflowModel":
        """Create WorkflowModel from database data."""
        nodes = [NodeBase(**node) for node in data["nodes"]]
        edges = [EdgeBase(**edge) for edge in data["edges"]]
        
        return cls(
            name=data["name"],
            user_id=data["user_id"],
            nodes=nodes,
            edges=edges,
            description=data.get("description"),
            is_active=data.get("is_active", True),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
            id=str(data["_id"])
        )
    
    def to_db(self) -> dict:
        """Convert model to database format."""
        return {
            "_id": ObjectId(self.id),
            "name": self.name,
            "user_id": self.user_id,
            "nodes": [node.model_dump() for node in self.nodes],
            "edges": [edge.model_dump() for edge in self.edges],
            "description": self.description,
            "is_active": self.is_active,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }
    
    def to_dict(self) -> dict:
        """Convert model to dictionary format."""
        return {
            "id": self.id,
            "name": self.name,
            "user_id": self.user_id,
            "nodes": [node.model_dump() for node in self.nodes],
            "edges": [edge.model_dump() for edge in self.edges],
            "description": self.description,
            "is_active": self.is_active,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

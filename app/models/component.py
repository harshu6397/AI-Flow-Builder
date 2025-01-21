from typing import Optional, List, Dict, Any
from datetime import datetime
from bson import ObjectId
from app.schemas.component import ComponentInput, ComponentOutput

class ComponentModel:
    collection_name = "components"
    
    def __init__(
        self,
        name: str,
        type: str,
        category: str,
        inputs: List[ComponentInput],
        outputs: List[ComponentOutput],
        code: str,
        description: Optional[str] = None,
        icon: Optional[str] = None,
        is_active: bool = True,
        created_at: datetime = None,
        updated_at: datetime = None,
        id: Optional[str] = None
    ):
        self.name = name
        self.type = type
        self.category = category
        self.inputs = inputs
        self.outputs = outputs
        self.code = code
        self.description = description
        self.icon = icon
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
        self.id = id or str(ObjectId())
    
    @classmethod
    def from_db(cls, data: dict) -> "ComponentModel":
        """Create ComponentModel from database data."""
        inputs = [ComponentInput(**input_data) for input_data in data["inputs"]]
        outputs = [ComponentOutput(**output_data) for output_data in data["outputs"]]
        
        return cls(
            name=data["name"],
            type=data["type"],
            category=data["category"],
            inputs=inputs,
            outputs=outputs,
            code=data["code"],
            description=data.get("description"),
            icon=data.get("icon"),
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
            "type": self.type,
            "category": self.category,
            "inputs": [input.model_dump() for input in self.inputs],
            "outputs": [output.model_dump() for output in self.outputs],
            "code": self.code,
            "description": self.description,
            "icon": self.icon,
            "is_active": self.is_active,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }
    
    def to_dict(self) -> dict:
        """Convert model to dictionary format."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "category": self.category,
            "inputs": [input.model_dump() for input in self.inputs],
            "outputs": [output.model_dump() for output in self.outputs],
            "description": self.description,
            "icon": self.icon,
            "is_active": self.is_active,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

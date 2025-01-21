from typing import Optional
from datetime import datetime
from bson import ObjectId

class UserModel:
    collection_name = "users"
    
    def __init__(
        self,
        email: str,
        username: str,
        hashed_password: str,
        is_active: bool = True,
        created_at: datetime = None,
        id: Optional[str] = None
    ):
        self.email = email
        self.username = username
        self.hashed_password = hashed_password
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.id = id or str(ObjectId())
    
    @classmethod
    def from_db(cls, data: dict) -> "UserModel":
        """Create UserModel from database data."""
        return cls(
            email=data["email"],
            username=data["username"],
            hashed_password=data["hashed_password"],
            is_active=data.get("is_active", True),
            created_at=data.get("created_at"),
            id=str(data["_id"])
        )
    
    def to_db(self) -> dict:
        """Convert model to database format."""
        return {
            "_id": ObjectId(self.id),
            "email": self.email,
            "username": self.username,
            "hashed_password": self.hashed_password,
            "is_active": self.is_active,
            "created_at": self.created_at
        }
    
    def to_dict(self) -> dict:
        """Convert model to dictionary format."""
        return {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "is_active": self.is_active,
            "created_at": self.created_at
        }

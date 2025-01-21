from typing import Optional
from datetime import timedelta
from app.core.security import verify_password, get_password_hash, create_access_token
from app.core.database import get_database
from app.models.user import UserModel
from app.schemas.user import UserCreate, UserUpdate, User
from bson import ObjectId

class AuthService:
    def __init__(self):
        self.collection_name = UserModel.collection_name
    
    def _to_user_schema(self, user_model: UserModel) -> User:
        """Convert UserModel to User schema."""
        return User(
            id=user_model.id,
            email=user_model.email,
            username=user_model.username,
            is_active=user_model.is_active
        )
    
    async def get_user_by_id(self, user_id: str) -> Optional[UserModel]:
        """Get user by ID."""
        try:
            db = await get_database()
            user_data = await db[self.collection_name].find_one({"_id": ObjectId(user_id)})
            if user_data:
                return UserModel.from_db(user_data)
        except Exception:
            pass
        return None
    
    async def get_user_by_email(self, email: str) -> Optional[UserModel]:
        """Get user by email."""
        db = await get_database()
        user_data = await db[self.collection_name].find_one({"email": email})
        if user_data:
            return UserModel.from_db(user_data)
        return None
    
    async def authenticate_user(self, email: str, password: str) -> Optional[UserModel]:
        """Authenticate user."""
        user = await self.get_user_by_email(email)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user
    
    async def create_user(self, user_data: UserCreate) -> UserModel:
        """Create new user."""
        db = await get_database()
        
        # Check if user exists
        if await self.get_user_by_email(user_data.email):
            raise ValueError("Email already registered")
        
        # Create user model
        user = UserModel(
            email=user_data.email,
            username=user_data.username,
            hashed_password=user_data.password
        )
        
        # Insert into database
        await db[self.collection_name].insert_one(user.to_db())
        return user
    
    async def update_user(self, user_id: str, user_data: UserUpdate) -> Optional[UserModel]:
        """Update user data."""
        try:
            db = await get_database()
            update_data = {}
            
            if user_data.email:
                update_data["email"] = user_data.email
            if user_data.username:
                update_data["username"] = user_data.username
            if user_data.password:
                update_data["hashed_password"] = get_password_hash(user_data.password)
            
            if update_data:
                result = await db[self.collection_name].find_one_and_update(
                    {"_id": ObjectId(user_id)},
                    {"$set": update_data},
                    return_document=True
                )
                if result:
                    return UserModel.from_db(result)
        except Exception:
            pass
        return None
    
    def create_user_token(self, user: UserModel) -> str:
        """Create access token for user."""
        access_token_expires = timedelta(minutes=60 * 24 * 7)  # 7 days
        return create_access_token(
            data={"user_id": user.id},
            expires_delta=access_token_expires
        )

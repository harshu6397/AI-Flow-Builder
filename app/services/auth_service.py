from typing import Optional
from datetime import timedelta
from app.core.security import verify_password, get_password_hash, create_access_token, verify_token
from app.core.database import get_database
from app.models.user import UserModel
from app.schemas.user import UserCreate, UserUpdate, User
from bson import ObjectId
from app.constants import (
    AUTH_EMAIL_EXISTS,
    DB_CONNECTION_ERROR,
    AUTH_USER_NOT_FOUND,
    AUTH_INVALID_TOKEN
)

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
        except Exception as e:
            raise ValueError(DB_CONNECTION_ERROR)
        return None
    
    async def get_user_by_email(self, email: str) -> Optional[UserModel]:
        """Get user by email."""
        try:
            db = await get_database()
            user_data = await db[self.collection_name].find_one({"email": email})
            if user_data:
                return UserModel.from_db(user_data)
        except Exception as e:
            raise ValueError(DB_CONNECTION_ERROR)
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
        try:
            db = await get_database()
            
            # Check if user exists
            if await self.get_user_by_email(user_data.email):
                raise ValueError(AUTH_EMAIL_EXISTS)
            
            # Create user model
            user = UserModel(
                email=user_data.email,
                username=user_data.username,
                hashed_password=user_data.password
            )
            
            # Insert into database
            await db[self.collection_name].insert_one(user.to_db())
            return user
        except Exception as e:
            if str(e) == AUTH_EMAIL_EXISTS:
                raise ValueError(AUTH_EMAIL_EXISTS)
            raise ValueError(DB_CONNECTION_ERROR)
    
    async def update_user(self, user_id: str, user_data: UserUpdate) -> Optional[UserModel]:
        """Update user data."""
        try:
            db = await get_database()
            update_data = {}
            
            if user_data.email:
                # Check if email is already taken
                existing_user = await self.get_user_by_email(user_data.email)
                if existing_user and str(existing_user.id) != user_id:
                    raise ValueError(AUTH_EMAIL_EXISTS)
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
        except Exception as e:
            if str(e) == AUTH_EMAIL_EXISTS:
                raise ValueError(AUTH_EMAIL_EXISTS)
            raise ValueError(DB_CONNECTION_ERROR)
        return None
    
    def create_user_token(self, user: UserModel) -> str:
        """Create access token for user."""
        access_token_expires = timedelta(minutes=60 * 24 * 7)  # 7 days
        return create_access_token(
            data={"user_id": user.id},
            expires_delta=access_token_expires
        )
    
    async def get_user_from_token(self, token: str) -> Optional[UserModel]:
        """Get user from token."""
        try:
            payload = verify_token(token)
            if not payload:
                raise ValueError(AUTH_INVALID_TOKEN)
            
            user_id = payload.get("user_id")
            if not user_id:
                raise ValueError(AUTH_INVALID_TOKEN)
            
            user = await self.get_user_by_id(user_id)
            if not user:
                raise ValueError(AUTH_USER_NOT_FOUND)
            
            return user
        except Exception as e:
            raise ValueError(AUTH_INVALID_TOKEN)

from datetime import timedelta
from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from typing import Dict, Any
from app.schemas.user import UserCreate
from app.services.auth_service import (
    AuthService,
    create_access_token,
    get_password_hash,
)
from app.models.user import UserModel
from app.core.config import settings
from app.handlers.response_handler import success, error
from app.handlers.auth_handlers import AuthHandlers
from app.constants import (
    AUTH_LOGIN_SUCCESS,
    AUTH_REGISTER_SUCCESS,
    AUTH_INVALID_CREDENTIALS,
    AUTH_EMAIL_EXISTS,
    TOKEN_TYPE,
    USER_PROFILE_RETRIEVED
)

router = APIRouter()
auth_service = AuthService()    
auth_handlers = AuthHandlers(auth_service)

@router.post("/register", response_model=Dict[str, Any])
async def register(user_data: UserCreate):
    """Register a new user."""
    try:
        # Check if user already exists
        existing_user = await auth_service.get_user_by_email(user_data.email)
        if existing_user:
            return error(
                message=AUTH_EMAIL_EXISTS,
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        # Hash password
        hashed_password = get_password_hash(user_data.password)
        user_data.password = hashed_password
        
        # Create user
        user = await auth_service.create_user(user_data)
        
        # Create access token
        access_token = create_access_token(
            data={"user_id": user.id},
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        return success(
            message=AUTH_REGISTER_SUCCESS,
            data={
                "user": user.to_dict(),
                "access_token": access_token,
                "token_type": TOKEN_TYPE
            }
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

@router.post("/login", response_model=Dict[str, Any])
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Login user and return access token."""
    try:
        user = await auth_service.authenticate_user(form_data.username, form_data.password)
        if not user:
            return error(
                message=AUTH_INVALID_CREDENTIALS,
                status_code=status.HTTP_401_UNAUTHORIZED
            )
        
        access_token = create_access_token(
            data={"user_id": user.id},
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        return success(
            message=AUTH_LOGIN_SUCCESS,
            data={
                "user": user.to_dict(),
                "access_token": access_token,
                "token_type": TOKEN_TYPE
            }
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )

@router.get("/me", response_model=Dict[str, Any])
async def read_users_me(current_user: UserModel = Depends(auth_handlers.get_current_user)):
    """Get current user profile."""
    try:
        return success(
            message=USER_PROFILE_RETRIEVED,
            data=current_user.to_dict()
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=status.HTTP_400_BAD_REQUEST
        )
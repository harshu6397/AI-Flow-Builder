from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException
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
                message="User with this email already exists",
                status_code=400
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
            message="User registered successfully",
            data={
                "user": user.to_dict(),
                "access_token": access_token,
                "token_type": "bearer"
            }
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=400
        )

@router.post("/login", response_model=Dict[str, Any])
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Login user and return access token."""
    try:
        user = await auth_service.authenticate_user(form_data.username, form_data.password)
        if not user:
            return error(
                message="Incorrect email or password",
                status_code=401
            )
        
        access_token = create_access_token(
            data={"user_id": user.id},
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        return success(
            message="Login successful",
            data={
                "user": user.to_dict(),
                "access_token": access_token,
                "token_type": "bearer"
            }
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=400
        )

@router.get("/me", response_model=Dict[str, Any])
async def read_users_me(current_user: UserModel = Depends(auth_handlers.get_current_user)):
    """Get current user profile."""
    try:
        return success(
            message="User profile retrieved successfully",
            data=current_user
        )
    except Exception as e:
        return error(
            message=str(e),
            status_code=400
        )
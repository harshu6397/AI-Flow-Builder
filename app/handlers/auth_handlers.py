from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from app.services.auth_service import AuthService
from app.models.user import UserModel
from app.constants import (
    AUTH_TOKEN_REQUIRED,
    AUTH_INVALID_TOKEN,
    AUTH_USER_NOT_FOUND,
    AUTH_USER_INACTIVE
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

class AuthHandlers:
    def __init__(self, auth_service: AuthService):
        self.auth_service = auth_service

    async def get_current_user(self, token: str = Depends(oauth2_scheme)) -> UserModel:
        """Get current user from token."""
        if not token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=AUTH_TOKEN_REQUIRED,
                headers={"WWW-Authenticate": "Bearer"},
            )
        try:
            user = await self.auth_service.get_user_from_token(token)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=AUTH_USER_NOT_FOUND
                )
            if not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=AUTH_USER_INACTIVE
                )
            return user
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=AUTH_INVALID_TOKEN,
                headers={"WWW-Authenticate": "Bearer"},
            )
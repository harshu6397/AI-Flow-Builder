from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from app.core.security import verify_token
from app.services.auth_service import AuthService
from app.schemas.user import User
from app.utils.logger import logger
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class AuthHandlers:
    def __init__(self, auth_service: AuthService):
        self.auth_service = auth_service

    async def get_current_user(self, token: str = Depends(oauth2_scheme)) -> User:
        """Get current authenticated user."""
        payload = verify_token(token)
        logger.info(f"Payload: {payload}")
        if not payload:
            logger.error("Could not validate credentials")
            raise HTTPException(
                status_code=401,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        user = await self.auth_service.get_user_by_id(payload.get("user_id"))
        if not user:
            logger.error("User not found")
            raise HTTPException(status_code=404, detail="User not found")
        return self.auth_service._to_user_schema(user)
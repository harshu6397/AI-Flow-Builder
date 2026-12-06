from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_db
from app.core.errors import envelope
from app.schemas.user import UserCreate, UserOut
from app.services import auth_service

router = APIRouter(tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, db: AsyncIOMotorDatabase = Depends(get_db)):
    token = await auth_service.register(db, data)
    return envelope(True, "Account created", token.model_dump(mode="json"))


@router.post("/login")
async def login(form: OAuth2PasswordRequestForm = Depends(), db: AsyncIOMotorDatabase = Depends(get_db)):
    """OAuth2 password form: put your email in the `username` field."""
    token = await auth_service.login(db, form.username, form.password)
    # access_token/token_type at top level too, so Swagger's "Authorize" button works
    return {**envelope(True, "Logged in", token.model_dump(mode="json")),
            "access_token": token.access_token, "token_type": token.token_type}


@router.get("/me")
async def me(user: UserOut = Depends(auth_service.current_user)):
    return envelope(True, "Current user", user.model_dump(mode="json"))

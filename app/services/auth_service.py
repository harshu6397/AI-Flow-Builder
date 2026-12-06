from typing import Optional

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError

from app.core.config import settings
from app.core.database import USERS, get_db
from app.core.errors import ConflictError, UnauthorizedError
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.schemas.user import TokenOut, UserCreate, UserOut
from app.services.common import now, parse_id, to_out

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/login", auto_error=False)


def _user_out(doc: dict) -> UserOut:
    return UserOut(**{k: v for k, v in to_out(doc).items() if k != "hashed_password"})


async def register(db: AsyncIOMotorDatabase, data: UserCreate) -> TokenOut:
    doc = {
        "email": data.email.lower(),
        "username": data.username,
        "hashed_password": hash_password(data.password),
        "created_at": now(),
    }
    try:
        result = await db[USERS].insert_one(doc)
    except DuplicateKeyError:
        raise ConflictError("An account with this email already exists")
    doc["_id"] = result.inserted_id
    return TokenOut(access_token=create_access_token(str(doc["_id"])), user=_user_out(doc))


async def login(db: AsyncIOMotorDatabase, email: str, password: str) -> TokenOut:
    doc = await db[USERS].find_one({"email": email.lower()})
    # Same message whether the email or the password is wrong, so emails can't be probed.
    if not doc or not verify_password(password, doc["hashed_password"]):
        raise UnauthorizedError("Incorrect email or password")
    return TokenOut(access_token=create_access_token(str(doc["_id"])), user=_user_out(doc))


async def current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> UserOut:
    """FastAPI dependency: the logged-in user, or 401."""
    user_id = decode_access_token(token) if token else None
    if not user_id:
        raise UnauthorizedError("Not authenticated")
    doc = await db[USERS].find_one({"_id": parse_id(user_id, "User")})
    if not doc:
        raise UnauthorizedError("Not authenticated")
    return _user_out(doc)

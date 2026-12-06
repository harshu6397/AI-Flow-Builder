"""MongoDB connection (async, via Motor)."""
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import settings

USERS = "users"
COMPONENTS = "components"
WORKFLOWS = "workflows"
EXECUTIONS = "executions"


class Database:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None


async def connect_to_mongo(client: Optional[AsyncIOMotorClient] = None) -> None:
    """Open the client (tests pass in a mock client) and make sure indexes exist."""
    Database.client = client or AsyncIOMotorClient(settings.MONGODB_URL)
    Database.db = Database.client[settings.DATABASE_NAME]
    await Database.db[USERS].create_index("email", unique=True)
    await Database.db[COMPONENTS].create_index("user_id")
    await Database.db[WORKFLOWS].create_index("user_id")
    await Database.db[EXECUTIONS].create_index([("workflow_id", 1), ("started_at", -1)])


async def close_mongo_connection() -> None:
    if Database.client:
        Database.client.close()
    Database.client = None
    Database.db = None


def get_db() -> AsyncIOMotorDatabase:
    """FastAPI dependency that returns the active database."""
    if Database.db is None:
        raise RuntimeError("Database is not connected")
    return Database.db

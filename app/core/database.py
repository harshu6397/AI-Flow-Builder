from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings

class Database:
    client: AsyncIOMotorClient = None
    
async def get_database() -> AsyncIOMotorClient:
    """
    Get database connection.
    """
    return Database.client[settings.DATABASE_NAME]

async def connect_to_mongo():
    """
    Connect to MongoDB.
    """
    Database.client = AsyncIOMotorClient(settings.MONGODB_URL)
    
async def close_mongo_connection():
    """
    Close MongoDB connection.
    """
    if Database.client:
        Database.client.close()

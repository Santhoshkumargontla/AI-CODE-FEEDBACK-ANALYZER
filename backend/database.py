from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from config import get_settings

_client: AsyncIOMotorClient | None = None


def get_client() -> AsyncIOMotorClient:
    global _client
    if _client is None:
        settings = get_settings()
        _client = AsyncIOMotorClient(settings.mongo_uri)
    return _client


def get_database() -> AsyncIOMotorDatabase:
    return get_client()["hackathon_evaluator"]


def get_users_collection() -> AsyncIOMotorCollection:
    return get_database()["users"]


def get_projects_collection() -> AsyncIOMotorCollection:
    return get_database()["projects"]


async def close_client() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None

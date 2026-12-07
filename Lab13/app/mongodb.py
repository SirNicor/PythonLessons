import os

from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app.errors import StorageError


def create_client(url=None):
    url = url or os.getenv("MONGO_URL", "mongodb://localhost:27017")
    client = MongoClient(url, serverSelectionTimeoutMS=3000)
    try:
        client.admin.command("ping")
    except PyMongoError as exc:
        raise StorageError(f"MongoDB недоступна по адресу {url}") from exc
    return client


def get_database(client, name=None):
    return client[name or os.getenv("MONGO_DB", "cinema")]
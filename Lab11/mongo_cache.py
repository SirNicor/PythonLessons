import json
from datetime import datetime, timedelta
from typing import List, Optional
from pymongo import MongoClient, ASCENDING
from bson import json_util
from models import Movie


class MongoCache:
    def __init__(self, uri: str = 'mongodb://localhost:27017', db_name: str = 'cinema_nosql'):
        self.client = MongoClient(uri)
        self.db = self.client[db_name]
        self.cache_col = self.db['cache']
        self.recommendations_col = self.db['recommendations']
        self._ensure_indexes()

    def _ensure_indexes(self):
        self.cache_col.create_index('expires_at', expireAfterSeconds=0)
        self.recommendations_col.create_index('user_id', unique=True)

    def get_top_movies(self) -> Optional[List[dict]]:
        doc = self.cache_col.find_one({'key': 'top_movies'})
        if doc and doc.get('data'):
            return doc['data']
        return None

    def set_top_movies(self, movies: List[Movie], ttl_seconds: int = 60) -> None:
        expires_at = datetime.utcnow() + timedelta(seconds=ttl_seconds)
        data = [m.to_dict() for m in movies]
        self.cache_col.update_one(
            {'key': 'top_movies'},
            {'$set': {'data': data, 'expires_at': expires_at}},
            upsert=True
        )

    def invalidate_top_movies(self) -> None:
        self.cache_col.delete_one({'key': 'top_movies'})

    def get_recommendations(self, user_id: str) -> Optional[List[dict]]:
        doc = self.recommendations_col.find_one({'user_id': user_id})
        if doc:
            doc.pop('_id', None)
            doc.pop('user_id', None)
            return doc.get('movies', [])
        return None

    def set_recommendations(self, user_id: str, movies: List[Movie]) -> None:
        data = [m.to_dict() for m in movies]
        self.recommendations_col.update_one(
            {'user_id': user_id},
            {'$set': {'movies': data, 'updated_at': datetime.utcnow()}},
            upsert=True
        )

    def delete_recommendations(self, user_id: str) -> bool:
        result = self.recommendations_col.delete_one({'user_id': user_id})
        return result.deleted_count > 0

    def close(self):
        self.client.close()
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import PyMongoError

from app.errors import StorageError, ValidationError
from app.models import STATUSES, Movie, parse_float, parse_int, parse_object_id, validate_changes

INDEX_SPECS = (
    ([("status", ASCENDING), ("rating", DESCENDING)], {}),
    ([("genres", ASCENDING)], {}),
    ([("sessions.start", ASCENDING)], {}),
)


def mongo_guard(method):
    def wrapper(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except PyMongoError as exc:
            raise StorageError(f"Ошибка MongoDB: {exc}") from exc
    return wrapper


class MongoRepository:
    def __init__(self, database):
        self.collection = database["movies"]

    @mongo_guard
    def create(self, movie):
        result = self.collection.insert_one(movie.to_document())
        movie.id = str(result.inserted_id)
        return movie

    @mongo_guard
    def get_by_id(self, movie_id):
        oid = parse_object_id(movie_id)
        doc = self.collection.find_one({"_id": oid})
        return Movie.from_document(doc) if doc else None

    @mongo_guard
    def list_movies(self, limit=50):
        docs = self.collection.find().sort("title", ASCENDING).limit(limit)
        return [Movie.from_document(doc) for doc in docs]

    @mongo_guard
    def count(self):
        return self.collection.count_documents({})

    @mongo_guard
    def clear(self):
        return self.collection.delete_many({}).deleted_count

    @mongo_guard
    def update(self, movie_id, changes):
        oid = parse_object_id(movie_id)
        payload = validate_changes(changes)
        result = self.collection.update_one({"_id": oid}, {"$set": payload})
        if result.matched_count == 0:
            return None
        return self.get_by_id(movie_id)

    @mongo_guard
    def delete(self, movie_id):
        oid = parse_object_id(movie_id)
        return self.collection.delete_one({"_id": oid}).deleted_count > 0

    def _find(self, query, sort=None, limit=0):
        cursor = self.collection.find(query)
        if sort:
            cursor = cursor.sort(sort)
        if limit:
            cursor = cursor.limit(limit)
        return [Movie.from_document(doc) for doc in cursor]

    @mongo_guard
    def find_by_genre(self, genre):
        if not str(genre).strip():
            raise ValidationError("Жанр не может быть пустым")
        return self._find({"genres": str(genre).strip()}, sort=[("rating", DESCENDING)])

    @mongo_guard
    def find_by_status(self, status):
        if status not in STATUSES:
            raise ValidationError(f"Статус должен быть одним из: {', '.join(STATUSES)}")
        return self._find({"status": status}, sort=[("rating", DESCENDING)])

    @mongo_guard
    def find_by_min_rating(self, min_rating):
        threshold = parse_float(min_rating, "rating", 0.0, 10.0)
        return self._find({"rating": {"$gte": threshold}}, sort=[("rating", DESCENDING)])

    @mongo_guard
    def find_by_director(self, director):
        if not str(director).strip():
            raise ValidationError("Режиссёр не может быть пустым")
        return self._find({"director": str(director).strip()})

    @mongo_guard
    def find_by_studio_country(self, country):
        if not str(country).strip():
            raise ValidationError("Страна не может быть пустой")
        return self._find({"studio.country": str(country).strip()}, sort=[("title", ASCENDING)])

    @mongo_guard
    def find_by_hall(self, hall):
        if not str(hall).strip():
            raise ValidationError("Зал не может быть пустым")
        return self._find({"sessions.hall": str(hall).strip()}, sort=[("rating", DESCENDING)])

    @mongo_guard
    def top_rated(self, limit=5):
        limit = parse_int(limit, "limit", 1, 100)
        return self._find({"status": "released"}, sort=[("rating", DESCENDING)], limit=limit)

    @mongo_guard
    def longest_movies(self, limit=5):
        limit = parse_int(limit, "limit", 1, 100)
        return self._find({}, sort=[("duration_min", DESCENDING)], limit=limit)

    @mongo_guard
    def upcoming_sessions(self, start, end, limit=50):
        pipeline = [
            {"$unwind": "$sessions"},
            {"$match": {"sessions.start": {"$gte": start, "$lte": end}}},
            {"$sort": {"sessions.start": ASCENDING}},
            {"$limit": limit},
            {"$project": {
                "_id": 0,
                "movie_id": {"$toString": "$_id"},
                "title": 1,
                "hall": "$sessions.hall",
                "start": "$sessions.start",
                "price": "$sessions.price",
                "seats": "$sessions.seats",
            }},
        ]
        return list(self.collection.aggregate(pipeline))

    @mongo_guard
    def stats_by_genre(self):
        pipeline = [
            {"$unwind": "$genres"},
            {"$group": {
                "_id": "$genres",
                "count": {"$sum": 1},
                "avg_rating": {"$avg": "$rating"},
                "avg_duration": {"$avg": "$duration_min"},
            }},
            {"$sort": {"count": DESCENDING, "_id": ASCENDING}},
            {"$project": {
                "_id": 0,
                "genre": "$_id",
                "count": 1,
                "avg_rating": {"$round": ["$avg_rating", 2]},
                "avg_duration": {"$round": ["$avg_duration", 0]},
            }},
        ]
        return list(self.collection.aggregate(pipeline))

    @mongo_guard
    def stats_by_status(self):
        pipeline = [
            {"$group": {"_id": "$status", "count": {"$sum": 1}, "avg_rating": {"$avg": "$rating"}}},
            {"$sort": {"count": DESCENDING}},
            {"$project": {
                "_id": 0,
                "status": "$_id",
                "count": 1,
                "avg_rating": {"$round": ["$avg_rating", 2]},
            }},
        ]
        return list(self.collection.aggregate(pipeline))

    @mongo_guard
    def top_by_session_count(self, limit=10):
        pipeline = [
            {"$project": {
                "_id": 0,
                "movie_id": {"$toString": "$_id"},
                "title": 1,
                "rating": 1,
                "sessions_count": {"$size": "$sessions"},
            }},
            {"$sort": {"sessions_count": DESCENDING, "rating": DESCENDING}},
            {"$limit": limit},
        ]
        return list(self.collection.aggregate(pipeline))

    @mongo_guard
    def hall_load(self):
        pipeline = [
            {"$unwind": "$sessions"},
            {"$group": {
                "_id": "$sessions.hall",
                "sessions_count": {"$sum": 1},
                "total_seats": {"$sum": "$sessions.seats"},
                "avg_price": {"$avg": "$sessions.price"},
            }},
            {"$sort": {"sessions_count": DESCENDING}},
            {"$project": {
                "_id": 0,
                "hall": "$_id",
                "sessions_count": 1,
                "total_seats": 1,
                "avg_price": {"$round": ["$avg_price", 2]},
            }},
        ]
        return list(self.collection.aggregate(pipeline))

    @mongo_guard
    def ensure_indexes(self):
        return [self.collection.create_index(keys, **options) for keys, options in INDEX_SPECS]

    @mongo_guard
    def index_names(self):
        return sorted(self.collection.index_information().keys())

    @mongo_guard
    def drop_index(self, name):
        self.collection.drop_index(name)

    @mongo_guard
    def explain(self, query):
        plan = self.collection.database.command({
            "explain": {"find": self.collection.name, "filter": query},
            "verbosity": "executionStats",
        })
        execution = plan.get("executionStats", {})
        winning = plan.get("queryPlanner", {}).get("winningPlan", {})
        winning = winning.get("queryPlan", winning)
        stages = []
        node = winning
        while isinstance(node, dict):
            if node.get("stage"):
                stages.append(node["stage"])
            child = node.get("inputStage")
            if child is None:
                children = node.get("inputStages") or []
                child = children[0] if children else None
            node = child
        return {
            "stage": " -> ".join(stages) or "UNKNOWN",
            "docs_examined": execution.get("totalDocsExamined", 0),
            "keys_examined": execution.get("totalKeysExamined", 0),
            "time_ms": execution.get("executionTimeMillis", 0),
            "returned": execution.get("nReturned", 0),
        }
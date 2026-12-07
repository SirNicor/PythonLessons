import json
import time

from redis import RedisError

from app.errors import ValidationError
from app.models import Movie


class RedisCache:
    def __init__(self, client, ttl=120, schedule_ttl=60, namespace="cinema"):
        self.client = client
        self.ttl = ttl
        self.schedule_ttl = schedule_ttl
        self.namespace = namespace

    def movie_key(self, movie_id):
        return f"{self.namespace}:movie:{movie_id}"

    def schedule_key(self, hours):
        return f"{self.namespace}:schedule:{hours}"

    @property
    def popular_key(self):
        return f"{self.namespace}:movies:popular"

    @property
    def titles_key(self):
        return f"{self.namespace}:movies:titles"

    @property
    def history_key(self):
        return f"{self.namespace}:history:recent"

    @property
    def counters_key(self):
        return f"{self.namespace}:counters"

    @property
    def events_channel(self):
        return f"{self.namespace}:events"

    def available(self):
        try:
            return bool(self.client.ping())
        except RedisError:
            return False

    def get_movie(self, movie_id):
        try:
            raw = self.client.get(self.movie_key(movie_id))
        except RedisError:
            return None
        if raw is None:
            return None
        try:
            return Movie.from_json_dict(json.loads(raw))
        except (ValueError, TypeError, KeyError, ValidationError):
            self.delete_movie(movie_id)
            return None

    def set_movie(self, movie, ttl=None):
        try:
            self.client.set(
                self.movie_key(movie.id),
                json.dumps(movie.to_json_dict(), ensure_ascii=False),
                ex=ttl or self.ttl,
            )
            return True
        except (RedisError, TypeError, ValueError):
            return False

    def delete_movie(self, movie_id):
        try:
            self.client.delete(self.movie_key(movie_id))
        except RedisError:
            pass

    def movie_ttl(self, movie_id):
        try:
            return self.client.ttl(self.movie_key(movie_id))
        except RedisError:
            return None

    def register_view(self, movie_id, title):
        try:
            pipeline = self.client.pipeline()
            pipeline.zincrby(self.popular_key, 1, movie_id)
            pipeline.hset(self.titles_key, movie_id, title)
            pipeline.lpush(self.history_key, f"{time.strftime('%Y-%m-%d %H:%M:%S')} | view | {movie_id} | {title}")
            pipeline.ltrim(self.history_key, 0, 19)
            pipeline.execute()
        except RedisError:
            pass

    def top_popular(self, limit=10):
        try:
            rows = self.client.zrevrange(self.popular_key, 0, limit - 1, withscores=True)
            if not rows:
                return []
            ids = [member for member, _ in rows]
            titles = self.client.hmget(self.titles_key, ids)
            return [
                {"movie_id": member, "title": title or member, "views": int(score)}
                for (member, score), title in zip(rows, titles)
            ]
        except RedisError:
            return []

    def update_title(self, movie_id, title):
        try:
            self.client.hset(self.titles_key, movie_id, title)
        except RedisError:
            pass

    def remove_from_popular(self, movie_id):
        try:
            pipeline = self.client.pipeline()
            pipeline.zrem(self.popular_key, movie_id)
            pipeline.hdel(self.titles_key, movie_id)
            pipeline.execute()
        except RedisError:
            pass

    def incr_counter(self, name, amount=1):
        try:
            self.client.hincrby(self.counters_key, name, amount)
        except RedisError:
            pass

    def counters(self):
        try:
            return {key: int(value) for key, value in self.client.hgetall(self.counters_key).items()}
        except (RedisError, ValueError):
            return {}

    def recent_history(self, limit=10):
        try:
            return self.client.lrange(self.history_key, 0, limit - 1)
        except RedisError:
            return []

    def get_schedule(self, hours):
        try:
            items = self.client.lrange(self.schedule_key(hours), 0, -1)
        except RedisError:
            return None
        if not items:
            return None
        try:
            return [json.loads(item) for item in items]
        except ValueError:
            self.clear_schedule()
            return None

    def set_schedule(self, rows, hours):
        try:
            key = self.schedule_key(hours)
            pipeline = self.client.pipeline()
            pipeline.delete(key)
            for row in rows:
                pipeline.rpush(key, json.dumps(row, ensure_ascii=False))
            pipeline.expire(key, self.schedule_ttl)
            pipeline.execute()
        except (RedisError, TypeError, ValueError):
            pass

    def clear_schedule(self):
        try:
            keys = list(self.client.scan_iter(match=f"{self.namespace}:schedule:*", count=100))
            if keys:
                self.client.delete(*keys)
        except RedisError:
            pass

    def acquire_lock(self, name, ttl=5):
        try:
            return bool(self.client.set(f"{self.namespace}:lock:{name}", "1", nx=True, ex=ttl))
        except RedisError:
            return True

    def release_lock(self, name):
        try:
            self.client.delete(f"{self.namespace}:lock:{name}")
        except RedisError:
            pass

    def clear_movie_cache(self):
        try:
            keys = list(self.client.scan_iter(match=f"{self.namespace}:movie:*", count=500))
            removed = self.client.delete(*keys) if keys else 0
            self.clear_schedule()
            return removed
        except RedisError:
            return 0

    def publish_event(self, event, payload):
        try:
            self.client.publish(self.events_channel, json.dumps({"event": event, **payload}, ensure_ascii=False))
        except (RedisError, TypeError, ValueError):
            pass

    def status(self):
        if not self.available():
            return {"available": False}
        try:
            cached_keys = list(self.client.scan_iter(match=f"{self.namespace}:movie:*", count=500))
            counters = self.counters()
            hits = counters.get("hits", 0)
            misses = counters.get("misses", 0)
            total = hits + misses
            return {
                "available": True,
                "cached_movies": len(cached_keys),
                "keys": [{"key": key, "ttl_seconds": self.client.ttl(key)} for key in cached_keys[:10]],
                "schedule_24h_ttl": self.client.ttl(self.schedule_key(24)),
                "counters": counters,
                "hit_ratio": round(hits / total, 3) if total else None,
                "popular_size": self.client.zcard(self.popular_key),
                "recent_history": self.recent_history(5),
            }
        except RedisError:
            return {"available": False}
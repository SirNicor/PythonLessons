import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.cache import get_cache
from app.database import Base, get_db
from app.main import app


class FakeCache:
    def __init__(self):
        self.store = {}
        self.hits = 0
        self.misses = 0

    async def get(self, key):
        if key in self.store:
            self.hits += 1
            return self.store[key]
        self.misses += 1
        return None

    async def setex(self, key, ttl, value):
        self.store[key] = value

    async def delete(self, key):
        self.store.pop(key, None)


@pytest.fixture
def cache():
    return FakeCache()


@pytest.fixture
async def client(cache):
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_cache] = lambda: cache
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.fixture
def movie_data():
    return {"title": "Inception", "director": "Christopher Nolan", "genre": "Sci-Fi",
            "year": 2010, "duration": 148, "rating": 8.8, "age_rating": "12+"}


@pytest.fixture
def second_movie_data():
    return {"title": "Interstellar", "director": "Christopher Nolan", "genre": "Sci-Fi",
            "year": 2014, "duration": 169, "rating": 8.6, "age_rating": "12+"}


@pytest.fixture
def third_movie_data():
    return {"title": "The Grand Budapest Hotel", "director": "Wes Anderson", "genre": "Comedy",
            "year": 2014, "duration": 99, "rating": 8.1, "age_rating": "16+"}
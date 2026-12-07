import os
import pytest
import psycopg2
from service import MovieService
from models import Movie, Ticket
from db import close_pool

DB_DSN = os.environ.get(
    'TEST_DATABASE_URL',
    'postgresql://postgres:postgres@localhost:5432/cinema_test'
)


@pytest.fixture(scope='session', autouse=True)
def setup_test_db():
    admin_conn = psycopg2.connect(
        dbname='postgres', user='postgres', password='postgres',
        host='localhost', port=5432
    )
    admin_conn.autocommit = True
    cur = admin_conn.cursor()
    cur.execute('DROP DATABASE IF EXISTS cinema_test')
    cur.execute('CREATE DATABASE cinema_test')
    cur.close()
    admin_conn.close()

    conn = psycopg2.connect(DB_DSN)
    with open('schema.sql', 'r', encoding='utf-8') as f:
        conn.cursor().execute(f.read())
    conn.commit()
    conn.close()

    os.environ['DATABASE_URL'] = DB_DSN
    yield
    close_pool()

    admin_conn = psycopg2.connect(
        dbname='postgres', user='postgres', password='postgres',
        host='localhost', port=5432
    )
    admin_conn.autocommit = True
    cur = admin_conn.cursor()
    cur.execute('DROP DATABASE IF EXISTS cinema_test')
    cur.close()
    admin_conn.close()


@pytest.fixture
def svc():
    s = MovieService()
    s.mongo.db.drop_collection('cache')
    s.mongo.db.drop_collection('recommendations')
    return s


@pytest.fixture(autouse=True)
def clean_pg():
    conn = psycopg2.connect(DB_DSN)
    cur = conn.cursor()
    cur.execute('''
        TRUNCATE tickets, screenings, movie_genres, movies, genres, halls
        RESTART IDENTITY CASCADE
    ''')
    conn.commit()
    cur.close()
    conn.close()
    yield


def test_create_movie(svc):
    m = Movie(None, 'Test', 2026, 120, 8.0, 'Desc', None)
    mid = svc.create_movie(m)
    assert mid > 0


def test_get_movie(svc):
    m = Movie(None, 'Test', 2026, 120, 8.0, 'Desc', None)
    mid = svc.create_movie(m)
    got = svc.get_movie(mid)
    assert got.title == 'Test'


def test_update_movie_full(svc):
    m = Movie(None, 'Old', 2026, 120, 8.0, 'Desc', None)
    mid = svc.create_movie(m)
    m.id = mid
    m.title = 'New'
    assert svc.update_movie_full(m)
    assert svc.get_movie(mid).title == 'New'


def test_update_movie_partial(svc):
    m = Movie(None, 'Old', 2026, 120, 8.0, 'Desc', None)
    mid = svc.create_movie(m)
    assert svc.update_movie_partial(mid, {'title': 'Patched', 'rating': 9.5})
    got = svc.get_movie(mid)
    assert got.title == 'Patched'
    assert got.rating == 9.5


def test_delete_movie(svc):
    m = Movie(None, 'Test', 2026, 120, 8.0, 'Desc', None)
    mid = svc.create_movie(m)
    assert svc.delete_movie(mid)
    assert svc.get_movie(mid) is None


def test_validation_empty_title(svc):
    with pytest.raises(ValueError):
        svc.create_movie(Movie(None, '', 2026, 120, 8.0, 'x', None))


def test_validation_bad_duration(svc):
    with pytest.raises(ValueError):
        svc.create_movie(Movie(None, 'X', 2026, -1, 8.0, 'x', None))


def test_get_nonexistent(svc):
    assert svc.get_movie(99999) is None


def test_book_ticket_transaction(svc):
    conn = psycopg2.connect(DB_DSN)
    cur = conn.cursor()
    cur.execute("INSERT INTO movies (title, year, duration, rating) VALUES (%s,%s,%s,%s) RETURNING id",
                ('M', 2026, 120, 8.0))
    movie_id = cur.fetchone()[0]
    cur.execute("INSERT INTO halls (name, capacity) VALUES (%s,%s) RETURNING id", ('H1', 100))
    hall_id = cur.fetchone()[0]
    cur.execute("INSERT INTO screenings (movie_id, hall_id, start_time, price) VALUES (%s,%s,%s,%s)",
                (movie_id, hall_id, '2026-12-01 14:00:00', 350))
    conn.commit()
    cur.close()
    conn.close()

    t1 = Ticket(None, 1, 'A1', 'u1@x.com', 'booked', None)
    tid1 = svc.book_ticket(t1)
    assert tid1 > 0

    t2 = Ticket(None, 1, 'A1', 'u2@x.com', 'booked', None)
    with pytest.raises(ValueError):
        svc.book_ticket(t2)


def test_cancel_ticket(svc):
    conn = psycopg2.connect(DB_DSN)
    cur = conn.cursor()
    cur.execute("INSERT INTO movies (title, year, duration, rating) VALUES (%s,%s,%s,%s) RETURNING id",
                ('M', 2026, 120, 8.0))
    movie_id = cur.fetchone()[0]
    cur.execute("INSERT INTO halls (name, capacity) VALUES (%s,%s) RETURNING id", ('H1', 100))
    hall_id = cur.fetchone()[0]
    cur.execute("INSERT INTO screenings (movie_id, hall_id, start_time, price) VALUES (%s,%s,%s,%s)",
                (movie_id, hall_id, '2026-12-01 14:00:00', 350))
    conn.commit()
    cur.close()
    conn.close()

    t = Ticket(None, 1, 'A1', 'u@x.com', 'booked', None)
    tid = svc.book_ticket(t)
    assert svc.cancel_ticket(tid)

def test_mongo_cache_aside(svc):
    m = Movie(None, 'Cached', 2026, 120, 9.0, 'D', None)
    svc.create_movie(m)

    first = svc.get_top_movies_cached()
    assert len(first) == 1
    assert first[0]['title'] == 'Cached'

    cached = svc.mongo.get_top_movies()
    assert cached is not None
    assert cached[0]['title'] == 'Cached'


def test_mongo_recommendations_crud(svc):
    m1 = Movie(None, 'Rec1', 2026, 120, 8.0, 'D', None)
    m2 = Movie(None, 'Rec2', 2026, 130, 7.5, 'D', None)
    id1 = svc.create_movie(m1)
    id2 = svc.create_movie(m2)

    movies = [svc.get_movie(id1), svc.get_movie(id2)]
    svc.save_recommendations('user42', movies)

    recs = svc.get_recommendations('user42')
    assert recs is not None
    assert len(recs) == 2
    assert recs[0]['title'] == 'Rec1'

    ok = svc.delete_recommendations('user42')
    assert ok
    assert svc.get_recommendations('user42') is None


def test_mongo_cache_invalidation(svc):
    m = Movie(None, 'Inv', 2026, 120, 8.0, 'D', None)
    svc.create_movie(m)
    svc.get_top_movies_cached()
    assert svc.mongo.get_top_movies() is not None

    svc.invalidate_cache()
    assert svc.mongo.get_top_movies() is None
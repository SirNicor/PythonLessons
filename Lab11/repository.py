from typing import List, Optional
from models import Movie, Screening, Ticket
from db import get_connection, release_connection


class MovieRepository:
    def get_all(self) -> List[Movie]:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                'SELECT id, title, year, duration, rating, description, poster_url FROM movies'
            )
            rows = cur.fetchall()
            return [Movie(*r) for r in rows]
        finally:
            release_connection(conn)

    def get_by_id(self, movie_id: int) -> Optional[Movie]:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                'SELECT id, title, year, duration, rating, description, poster_url '
                'FROM movies WHERE id = %s',
                (movie_id,)
            )
            row = cur.fetchone()
            return Movie(*row) if row else None
        finally:
            release_connection(conn)

    def create(self, movie: Movie) -> int:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                'INSERT INTO movies (title, year, duration, rating, description, poster_url) '
                'VALUES (%s, %s, %s, %s, %s, %s) RETURNING id',
                (movie.title, movie.year, movie.duration,
                 movie.rating, movie.description, movie.poster_url)
            )
            mid = cur.fetchone()[0]
            conn.commit()
            return mid
        except Exception:
            conn.rollback()
            raise
        finally:
            release_connection(conn)

    def update_full(self, movie: Movie) -> bool:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                'UPDATE movies SET title=%s, year=%s, duration=%s, rating=%s, '
                'description=%s, poster_url=%s WHERE id=%s',
                (movie.title, movie.year, movie.duration,
                 movie.rating, movie.description, movie.poster_url, movie.id)
            )
            ok = cur.rowcount > 0
            conn.commit()
            return ok
        except Exception:
            conn.rollback()
            raise
        finally:
            release_connection(conn)

    def update_partial(self, movie_id: int, fields: dict) -> bool:
        allowed = {'title', 'year', 'duration', 'rating', 'description', 'poster_url'}
        to_update = {k: v for k, v in fields.items() if k in allowed}
        if not to_update:
            return False
        set_clause = ', '.join(f'{k} = %s' for k in to_update)
        values = list(to_update.values()) + [movie_id]
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(f'UPDATE movies SET {set_clause} WHERE id = %s', tuple(values))
            ok = cur.rowcount > 0
            conn.commit()
            return ok
        except Exception:
            conn.rollback()
            raise
        finally:
            release_connection(conn)

    def delete(self, movie_id: int) -> bool:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute('DELETE FROM movies WHERE id = %s', (movie_id,))
            ok = cur.rowcount > 0
            conn.commit()
            return ok
        except Exception:
            conn.rollback()
            raise
        finally:
            release_connection(conn)

    def get_top_rated(self, limit: int = 10) -> List[Movie]:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                'SELECT id, title, year, duration, rating, description, poster_url '
                'FROM movies ORDER BY rating DESC LIMIT %s',
                (limit,)
            )
            rows = cur.fetchall()
            return [Movie(*r) for r in rows]
        finally:
            release_connection(conn)

    def get_by_genre(self, genre_name: str) -> List[Movie]:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                'SELECT m.id, m.title, m.year, m.duration, m.rating, m.description, m.poster_url '
                'FROM movies m '
                'JOIN movie_genres mg ON m.id = mg.movie_id '
                'JOIN genres g ON mg.genre_id = g.id '
                'WHERE g.name = %s',
                (genre_name,)
            )
            rows = cur.fetchall()
            return [Movie(*r) for r in rows]
        finally:
            release_connection(conn)


class ScreeningRepository:
    def get_by_movie(self, movie_id: int) -> List[Screening]:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                'SELECT id, movie_id, hall_id, start_time, price '
                'FROM screenings WHERE movie_id = %s',
                (movie_id,)
            )
            rows = cur.fetchall()
            return [Screening(*r) for r in rows]
        finally:
            release_connection(conn)


class TicketRepository:
    def create_with_transaction(self, ticket: Ticket) -> int:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                'SELECT COUNT(*) FROM tickets '
                'WHERE screening_id = %s AND seat_number = %s AND status != %s',
                (ticket.screening_id, ticket.seat_number, 'cancelled')
            )
            if cur.fetchone()[0] > 0:
                raise ValueError('Seat already booked')
            cur.execute(
                'INSERT INTO tickets (screening_id, seat_number, customer_email, status) '
                'VALUES (%s, %s, %s, %s) RETURNING id',
                (ticket.screening_id, ticket.seat_number,
                 ticket.customer_email, ticket.status)
            )
            tid = cur.fetchone()[0]
            conn.commit()
            return tid
        except Exception:
            conn.rollback()
            raise
        finally:
            release_connection(conn)

    def cancel(self, ticket_id: int) -> bool:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                'UPDATE tickets SET status = %s WHERE id = %s',
                ('cancelled', ticket_id)
            )
            ok = cur.rowcount > 0
            conn.commit()
            return ok
        except Exception:
            conn.rollback()
            raise
        finally:
            release_connection(conn)
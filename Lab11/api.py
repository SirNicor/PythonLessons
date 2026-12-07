from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from service import MovieService
from models import Movie, Ticket
from db import close_pool

service = MovieService()


class CinemaHandler(BaseHTTPRequestHandler):
    def _set_headers(self, status: int = 200):
        self.send_response(status)
        self.send_header('Content-type', 'application/json')
        self.end_headers()

    def _read_json(self) -> dict:
        length = int(self.headers['Content-Length'])
        raw = self.rfile.read(length)
        return json.loads(raw.decode('utf-8'))

    def _write(self, obj):
        self.wfile.write(json.dumps(obj, default=str).encode('utf-8'))

    def _parse_id(self) -> int:
        return int(self.path.rstrip('/').split('/')[-1])

    def do_GET(self):
        if self.path == '/movies':
            movies = service.get_all_movies()
            self._set_headers(200)
            self._write([m.to_dict() for m in movies])

        elif self.path == '/top-movies':
            data = service.get_top_movies_cached()
            self._set_headers(200)
            self._write(data)

        elif self.path.startswith('/recommendations/'):
            user_id = self.path.rstrip('/').split('/')[-1]
            recs = service.get_recommendations(user_id)
            if recs is not None:
                self._set_headers(200)
                self._write(recs)
            else:
                self._set_headers(404)
                self._write({'error': 'No recommendations for this user'})

        elif self.path.startswith('/movies/'):
            mid = self._parse_id()
            movie = service.get_movie(mid)
            if not movie:
                self._set_headers(404)
                self._write({'error': 'Movie not found'})
                return
            self._set_headers(200)
            self._write(movie.to_dict())

        else:
            self._set_headers(404)

    def do_POST(self):
        if self.path == '/movies':
            d = self._read_json()
            movie = Movie(None, d['title'], d['year'], d['duration'],
                          d.get('rating'), d.get('description'), d.get('poster_url'))
            try:
                mid = service.create_movie(movie)
                service.invalidate_cache()
                self._set_headers(201)
                self._write({'id': mid})
            except ValueError as e:
                self._set_headers(400)
                self._write({'error': str(e)})

        elif self.path.startswith('/recommendations/'):
            user_id = self.path.rstrip('/').split('/')[-1]
            d = self._read_json()
            movie_ids = d.get('movie_ids', [])
            movies = []
            for mid in movie_ids:
                m = service.get_movie(mid)
                if m:
                    movies.append(m)
            service.save_recommendations(user_id, movies)
            self._set_headers(201)
            self._write({'user_id': user_id, 'count': len(movies)})

        elif self.path == '/tickets':
            d = self._read_json()
            ticket = Ticket(None, d['screening_id'], d['seat_number'],
                            d['customer_email'], d.get('status', 'booked'), None)
            try:
                tid = service.book_ticket(ticket)
                self._set_headers(201)
                self._write({'id': tid})
            except ValueError as e:
                self._set_headers(400)
                self._write({'error': str(e)})

        else:
            self._set_headers(404)

    def do_PUT(self):
        if self.path.startswith('/movies/'):
            mid = self._parse_id()
            d = self._read_json()
            movie = Movie(mid, d['title'], d['year'], d['duration'],
                          d.get('rating'), d.get('description'), d.get('poster_url'))
            try:
                ok = service.update_movie_full(movie)
                if ok:
                    service.invalidate_cache()
                    self._set_headers(200)
                    self._write({'success': True})
                else:
                    self._set_headers(404)
                    self._write({'error': 'Movie not found'})
            except ValueError as e:
                self._set_headers(400)
                self._write({'error': str(e)})
        else:
            self._set_headers(404)

    def do_PATCH(self):
        if self.path.startswith('/movies/'):
            mid = self._parse_id()
            d = self._read_json()
            try:
                ok = service.update_movie_partial(mid, d)
                if ok:
                    service.invalidate_cache()
                    self._set_headers(200)
                    self._write({'success': True, 'id': mid})
                else:
                    self._set_headers(404)
                    self._write({'error': 'Movie not found or no valid fields'})
            except ValueError as e:
                self._set_headers(400)
                self._write({'error': str(e)})
        else:
            self._set_headers(404)

    def do_DELETE(self):
        if self.path.startswith('/movies/'):
            mid = self._parse_id()
            ok = service.delete_movie(mid)
            if ok:
                service.invalidate_cache()
                self._set_headers(200)
                self._write({'success': True})
            else:
                self._set_headers(404)
                self._write({'error': 'Movie not found'})

        elif self.path.startswith('/recommendations/'):
            user_id = self.path.rstrip('/').split('/')[-1]
            ok = service.delete_recommendations(user_id)
            if ok:
                self._set_headers(200)
                self._write({'success': True})
            else:
                self._set_headers(404)
                self._write({'error': 'Recommendations not found'})

        elif self.path.startswith('/tickets/'):
            tid = self._parse_id()
            ok = service.cancel_ticket(tid)
            if ok:
                self._set_headers(200)
                self._write({'success': True})
            else:
                self._set_headers(404)
                self._write({'error': 'Ticket not found'})
        else:
            self._set_headers(404)


if __name__ == '__main__':
    server = HTTPServer(('localhost', 8000), CinemaHandler)
    print('Server running on http://localhost:8000')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        close_pool()
        service.mongo.close()
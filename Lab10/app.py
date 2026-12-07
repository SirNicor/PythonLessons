from flask import Flask

from repository import MovieRepository
from routes import create_blueprint, register_error_handlers
from service import MovieService

SEED_MOVIES = [
    {"title": "Inception", "genre": "sci-fi", "director": "Christopher Nolan", "year": 2010, "duration": 148, "rating": 8.8},
    {"title": "Interstellar", "genre": "sci-fi", "director": "Christopher Nolan", "year": 2014, "duration": 169, "rating": 8.6},
    {"title": "The Dark Knight", "genre": "action", "director": "Christopher Nolan", "year": 2008, "duration": 152, "rating": 9.0},
    {"title": "Pulp Fiction", "genre": "crime", "director": "Quentin Tarantino", "year": 1994, "duration": 154, "rating": 8.9},
    {"title": "The Grand Budapest Hotel", "genre": "comedy", "director": "Wes Anderson", "year": 2014, "duration": 99, "rating": 8.1},
    {"title": "Spirited Away", "genre": "animation", "director": "Hayao Miyazaki", "year": 2001, "duration": 125, "rating": 8.6},
]


def create_app(repository: MovieRepository | None = None) -> Flask:
    app = Flask(__name__)
    app.json.ensure_ascii = False
    repo = repository if repository is not None else MovieRepository()
    service = MovieService(repo)
    app.register_blueprint(create_blueprint(service))
    register_error_handlers(app)
    app.extensions["movie_service"] = service
    return app


if __name__ == "__main__":
    application = create_app()
    for item in SEED_MOVIES:
        application.extensions["movie_service"].create_movie(item)
    application.run(host="127.0.0.1", port=5000, debug=True)
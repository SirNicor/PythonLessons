from flask import Blueprint, Flask, jsonify, request

from exceptions import ApiError
from schemas import parse_id, parse_query
from service import MovieService


def create_blueprint(service: MovieService) -> Blueprint:
    bp = Blueprint("movies", __name__)

    @bp.get("/movies")
    def list_movies():
        params = parse_query(request.args)
        movies = service.get_movies(params)
        return jsonify([m.to_dict() for m in movies]), 200

    @bp.get("/movies/by-genre")
    def movies_by_genre():
        movies = service.get_by_genre(request.args.get("genre"))
        return jsonify([m.to_dict() for m in movies]), 200

    @bp.get("/movies/<movie_id>")
    def get_movie(movie_id: str):
        movie = service.get_movie(parse_id(movie_id))
        return jsonify(movie.to_dict()), 200

    @bp.post("/movies")
    def create_movie():
        movie = service.create_movie(request.get_json(silent=True))
        response = jsonify(movie.to_dict())
        response.status_code = 201
        response.headers["Location"] = f"/movies/{movie.id}"
        return response

    @bp.put("/movies/<movie_id>")
    def replace_movie(movie_id: str):
        movie = service.replace_movie(parse_id(movie_id), request.get_json(silent=True))
        return jsonify(movie.to_dict()), 200

    @bp.patch("/movies/<movie_id>")
    def patch_movie(movie_id: str):
        movie = service.patch_movie(parse_id(movie_id), request.get_json(silent=True))
        return jsonify(movie.to_dict()), 200

    @bp.delete("/movies/<movie_id>")
    def delete_movie(movie_id: str):
        service.delete_movie(parse_id(movie_id))
        return "", 204

    return bp


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        return jsonify(error.to_dict()), error.status_code

    @app.errorhandler(400)
    def handle_400(error):
        return jsonify({"error": "Bad request", "code": "BAD_REQUEST"}), 400

    @app.errorhandler(404)
    def handle_404(error):
        return jsonify({"error": "Resource not found", "code": "NOT_FOUND"}), 404

    @app.errorhandler(405)
    def handle_405(error):
        return jsonify({"error": "Method not allowed", "code": "METHOD_NOT_ALLOWED"}), 405

    @app.errorhandler(500)
    def handle_500(error):
        return jsonify({"error": "Internal server error", "code": "INTERNAL_ERROR"}), 500
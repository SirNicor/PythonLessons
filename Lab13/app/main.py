import json
import os
import sys
from datetime import datetime, timedelta

from app.cache import RedisCache
from app.errors import NotFoundError, StorageError, ValidationError
from app.mongodb import create_client as create_mongo_client, get_database
from app.redis_client import create_client as create_redis_client, ping
from app.repository import MongoRepository
from app.seed import seed_database
from app.service import MovieService

MENU = """
===== CINEMA MENU =====
1. Добавить фильм
2. Найти фильм по id
3. Список фильмов
4. Поиск по условию
5. Изменить фильм
6. Удалить фильм
7. Статистика
8. Состояние кэша
9. Очистить кэш
10. Бенчмарк MongoDB vs Redis
11. Демо Cache-Aside
12. Ближайшие сеансы
13. Популярные фильмы
14. Эффект индекса
0. Выход
"""


def ask(prompt, default=None):
    suffix = f" [{default}]" if default is not None else ""
    value = input(f"{prompt}{suffix}: ").strip()
    return value if value else ("" if default is None else str(default))


def print_movie(movie):
    print(f"  id: {movie.id}")
    print(f"  Название: {movie.title}")
    print(f"  Режиссёр: {movie.director}")
    print(f"  Жанры: {', '.join(movie.genres)}")
    print(f"  Актёры: {', '.join(movie.actors)}")
    print(f"  Длительность: {movie.duration_min} мин")
    print(f"  Рейтинг: {movie.rating}")
    print(f"  Статус: {movie.status}")
    print(f"  Студия: {movie.studio.name} ({movie.studio.country})")
    print(f"  Сеансы ({len(movie.sessions)}):")
    for session in movie.sessions:
        print(f"    {session.start.strftime('%Y-%m-%d %H:%M')} | {session.hall} | {session.price:.0f} руб | мест: {session.seats}")


def print_movies(movies):
    if not movies:
        print("Ничего не найдено")
        return
    for movie in movies:
        print(f"  {movie.id} | {movie.title} | {movie.director} | рейтинг {movie.rating} | {movie.status} | {', '.join(movie.genres)}")
    print(f"Найдено: {len(movies)}")


def add_flow(service):
    data = {
        "title": ask("Название"),
        "director": ask("Режиссёр"),
        "genres": ask("Жанры через запятую"),
        "actors": ask("Актёры через запятую"),
        "duration_min": ask("Длительность, мин", "120"),
        "rating": ask("Рейтинг 0..10", "7.0"),
        "status": ask("Статус released/upcoming/archived", "released"),
        "studio": {"name": ask("Студия", "Unknown"), "country": ask("Страна", "США")},
        "sessions": [{
            "hall": ask("Зал", "Зал 1"),
            "start": (datetime.now() + timedelta(hours=float(ask("Первый сеанс через, часов", "24")))).isoformat(),
            "price": ask("Цена билета", "350"),
            "seats": ask("Количество мест", "80"),
        }],
    }
    movie = service.add_movie(data)
    print("Фильм добавлен:")
    print_movie(movie)


def find_flow(service):
    movie_id = ask("id фильма")
    result = service.get_movie(movie_id)
    print(f"Источник: {result['source'].upper()} | TTL кэша: {service.cache.movie_ttl(movie_id)} c")
    print_movie(result["movie"])


def list_flow(service):
    print_movies(service.list_movies(int(ask("Сколько показать", "50"))))


def search_flow(service):
    print("1. По жанру (элемент массива)")
    print("2. По статусу")
    print("3. Рейтинг не ниже")
    print("4. По режиссёру")
    print("5. По стране студии (вложенное поле)")
    print("6. По залу сеансов (вложенный массив)")
    print("7. Топ по рейтингу (сортировка + limit)")
    print("8. Самые длинные (сортировка)")
    choice = ask("Критерий")
    if choice == "1":
        movies = service.search("genre", ask("Жанр", "фантастика"))
    elif choice == "2":
        movies = service.search("status", ask("Статус", "released"))
    elif choice == "3":
        movies = service.search("min_rating", ask("Минимальный рейтинг", "8.5"))
    elif choice == "4":
        movies = service.search("director", ask("Режиссёр", "Кристофер Нолан"))
    elif choice == "5":
        movies = service.search("country", ask("Страна", "Россия"))
    elif choice == "6":
        movies = service.search("hall", ask("Зал", "IMAX"))
    elif choice == "7":
        movies = service.top_rated(int(ask("Сколько", "5")))
    elif choice == "8":
        movies = service.longest_movies(int(ask("Сколько", "5")))
    else:
        raise ValidationError("Неизвестный критерий поиска")
    print_movies(movies)


def update_flow(service):
    movie_id = ask("id фильма")
    print("Поля: title, director, genres, actors, duration_min, rating, status, studio")
    field = ask("Поле")
    value = ask("Новое значение")
    if field in ("genres", "actors"):
        value = [item.strip() for item in value.split(",")]
    elif field == "studio":
        parts = [part.strip() for part in value.split(",")]
        if len(parts) != 2:
            raise ValidationError("Формат studio: название,страна")
        value = {"name": parts[0], "country": parts[1]}
    movie = service.update_movie(movie_id, {field: value})
    print("Обновлено, кэш инвалидирован:")
    print_movie(movie)


def delete_flow(service):
    movie_id = ask("id фильма")
    service.delete_movie(movie_id)
    print("Фильм удалён, кэш и популярность очищены")


def statistics_flow(service):
    stats = service.statistics()
    print(f"Всего фильмов: {stats['total']}")
    print("По жанрам (aggregation: $unwind + $group):")
    for row in stats["by_genre"]:
        print(f"  {row['genre']}: {row['count']} фильмов | средний рейтинг {row['avg_rating']} | средняя длительность {row['avg_duration']} мин")
    print("По статусам (aggregation: $group):")
    for row in stats["by_status"]:
        print(f"  {row['status']}: {row['count']} | средний рейтинг {row['avg_rating']}")
    print("Топ по числу сеансов (aggregation: $size):")
    for row in stats["top_session_counts"]:
        print(f"  {row['title']}: {row['sessions_count']} сеансов")
    print("Загрузка залов (aggregation: $unwind + $group):")
    for row in stats["hall_load"]:
        print(f"  {row['hall']}: {row['sessions_count']} сеансов | мест всего {row['total_seats']} | средняя цена {row['avg_price']} руб")
    print("Популярные по просмотрам (Redis Sorted Set):")
    for row in stats["popular"]:
        print(f"  {row['title']}: {row['views']} просмотров")


def cache_status_flow(service):
    print(json.dumps(service.cache_status(), ensure_ascii=False, indent=2, default=str))


def clear_cache_flow(service):
    print(f"Удалено ключей кэша: {service.clear_cache()}")


def benchmark_flow(service):
    raw = ask("Размеры серий через запятую", "100,1000,10000")
    sizes = tuple(int(item) for item in raw.split(","))
    print("Выполняется бенчмарк, подождите...")
    report = service.benchmark(sizes)
    print(f"Фильм: {report['title']} ({report['movie_id']})")
    print(f"{'Запросов':>10} | {'Mongo, с':>10} | {'Mongo avg, мс':>14} | {'Redis, с':>10} | {'Redis avg, мс':>14} | {'Ускорение':>10}")
    for row in report["results"]:
        print(f"{row['requests']:>10} | {row['mongo_total']:>10.4f} | {row['mongo_avg_ms']:>14.4f} | {row['redis_total']:>10.4f} | {row['redis_avg_ms']:>14.4f} | {str(row['speedup']) + 'x':>10}")


def demo_flow(service):
    movie_id = ask("id фильма (Enter — первый из списка)")
    if not movie_id:
        movies = service.list_movies(1)
        if not movies:
            raise ValidationError("База пуста")
        movie_id = movies[0].id
    report = service.cache_demo(movie_id)
    print(f"Рейтинг изменён: {report['old_rating']} -> {report['new_rating']}")
    for label, source, ttl in report["steps"]:
        print(f"{label}: источник={source.upper()}, TTL={ttl}")


def schedule_flow(service):
    result = service.upcoming_schedule(int(ask("Горизонт, часов", "24")))
    print(f"Источник: {result['source'].upper()} | сеансов: {len(result['sessions'])}")
    for row in result["sessions"]:
        print(f"  {row['start'].replace('T', ' ')} | {row['title']} | {row['hall']} | {row['price']:.0f} руб | мест {row['seats']}")


def popular_flow(service):
    rows = service.cache.top_popular(int(ask("Сколько", "10")))
    if not rows:
        print("Пока нет просмотров, откройте пару фильмов через пункт 2")
        return
    for position, row in enumerate(rows, 1):
        print(f"  {position}. {row['title']}: {row['views']} просмотров")


def index_flow(service):
    report = service.index_demo(ask("Жанр", "фантастика"))
    print(f"Запрос: {{'genres': '{report['genre']}'}}")
    for label, key in (("Без индекса", "without_index"), ("С индексом", "with_index")):
        info = report[key]
        print(f"{label}: план={info['stage']} | документов просмотрено={info['docs_examined']} | ключей={info['keys_examined']} | время={info['time_ms']} мс | найдено={info['returned']}")


def main():
    try:
        mongo_client = create_mongo_client()
    except StorageError as exc:
        print(exc)
        print("Запустите сервисы: docker compose up -d mongodb redis")
        return 1
    print("MongoDB: подключение успешно")
    repository = MongoRepository(get_database(mongo_client))
    redis_client = create_redis_client()
    if ping(redis_client):
        print("Redis: подключение успешно")
    else:
        print("Redis: недоступен, приложение работает без кэша")
    cache = RedisCache(redis_client, ttl=int(os.getenv("CACHE_TTL", "120")))
    service = MovieService(repository, cache)
    try:
        if repository.count() == 0:
            print("Коллекция пуста, загружаю тестовые данные...")
            print(f"Загружено фильмов: {seed_database(repository)}")
        print(f"Индексы: {', '.join(repository.ensure_indexes())}")
    except StorageError as exc:
        print(exc)
        return 1
    actions = {
        "1": add_flow,
        "2": find_flow,
        "3": list_flow,
        "4": search_flow,
        "5": update_flow,
        "6": delete_flow,
        "7": statistics_flow,
        "8": cache_status_flow,
        "9": clear_cache_flow,
        "10": benchmark_flow,
        "11": demo_flow,
        "12": schedule_flow,
        "13": popular_flow,
        "14": index_flow,
    }
    while True:
        print(MENU)
        choice = input("Выберите пункт: ").strip()
        if choice == "0":
            break
        action = actions.get(choice)
        if action is None:
            print("Неизвестный пункт меню")
            continue
        try:
            action(service)
        except NotFoundError as exc:
            print(f"Не найдено: {exc}")
        except ValidationError as exc:
            print(f"Ошибка данных: {exc}")
        except StorageError as exc:
            print(f"Ошибка хранилища: {exc}")
        except (ValueError, TypeError) as exc:
            print(f"Некорректный ввод: {exc}")
    mongo_client.close()
    print("Выход")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print()
        sys.exit(0)
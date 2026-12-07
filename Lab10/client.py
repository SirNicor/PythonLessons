import json

import requests

BASE_URL = "http://127.0.0.1:5000"
TIMEOUT = 5

MENU = """
=========================
       REST CLIENT
=========================
1. Получить список
2. Получить объект
3. Создать
4. Изменить (PUT)
5. Частично изменить (PATCH)
6. Удалить
7. Фильтрация
8. Сортировка
9. Фильмы по жанру
0. Выход
"""


def show(response: requests.Response) -> None:
    print(f"\nHTTP {response.status_code} {response.reason}")
    if response.status_code == 204 or not response.content:
        print("(пустое тело)")
        return
    try:
        print(json.dumps(response.json(), ensure_ascii=False, indent=2))
    except ValueError:
        print(response.text)


def ask_id() -> str:
    return input("ID фильма: ").strip()


def ask_movie() -> dict:
    return {
        "title": input("Название: ").strip(),
        "genre": input("Жанр: ").strip(),
        "director": input("Режиссёр: ").strip(),
        "year": int(input("Год: ")),
        "duration": int(input("Длительность, мин: ")),
        "rating": float(input("Рейтинг 0-10: ")),
    }


def list_movies() -> None:
    show(requests.get(f"{BASE_URL}/movies", timeout=TIMEOUT))


def get_movie() -> None:
    show(requests.get(f"{BASE_URL}/movies/{ask_id()}", timeout=TIMEOUT))


def create_movie() -> None:
    show(requests.post(f"{BASE_URL}/movies", json=ask_movie(), timeout=TIMEOUT))


def replace_movie() -> None:
    movie_id = ask_id()
    show(requests.put(f"{BASE_URL}/movies/{movie_id}", json=ask_movie(), timeout=TIMEOUT))


def patch_movie() -> None:
    movie_id = ask_id()
    data: dict = {}
    while True:
        field = input("Поле (пустая строка — отправить): ").strip()
        if not field:
            break
        value = input("Значение: ").strip()
        if field in ("year", "duration"):
            data[field] = int(value)
        elif field == "rating":
            data[field] = float(value)
        else:
            data[field] = value
    if not data:
        print("Нет полей для изменения")
        return
    show(requests.patch(f"{BASE_URL}/movies/{movie_id}", json=data, timeout=TIMEOUT))


def delete_movie() -> None:
    show(requests.delete(f"{BASE_URL}/movies/{ask_id()}", timeout=TIMEOUT))


def filter_movies() -> None:
    params: dict = {}
    genre = input("Жанр (Enter — пропустить): ").strip()
    if genre:
        params["genre"] = genre
    year = input("Год (Enter — пропустить): ").strip()
    if year:
        params["year"] = int(year)
    min_rating = input("Минимальный рейтинг (Enter — пропустить): ").strip()
    if min_rating:
        params["min_rating"] = float(min_rating)
    show(requests.get(f"{BASE_URL}/movies", params=params, timeout=TIMEOUT))


def sort_movies() -> None:
    sort = input("Поле сортировки (title/genre/year/duration/rating): ").strip()
    order = input("Порядок (asc/desc, Enter — asc): ").strip() or "asc"
    show(requests.get(f"{BASE_URL}/movies", params={"sort": sort, "order": order}, timeout=TIMEOUT))


def movies_by_genre() -> None:
    genre = input("Жанр: ").strip()
    show(requests.get(f"{BASE_URL}/movies/by-genre", params={"genre": genre}, timeout=TIMEOUT))


ACTIONS = {
    "1": list_movies,
    "2": get_movie,
    "3": create_movie,
    "4": replace_movie,
    "5": patch_movie,
    "6": delete_movie,
    "7": filter_movies,
    "8": sort_movies,
    "9": movies_by_genre,
}


def main() -> None:
    while True:
        print(MENU)
        choice = input("Выберите действие: ").strip()
        if choice == "0":
            print("Выход")
            return
        action = ACTIONS.get(choice)
        if action is None:
            print("Неизвестный пункт меню")
            continue
        try:
            action()
        except ValueError:
            print("Некорректный ввод: ожидалось число")
        except requests.RequestException as exc:
            print(f"Ошибка сети: {exc}")


if __name__ == "__main__":
    main()
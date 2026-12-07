import json
import socket
import time
from typing import Any

from exceptions import ProtocolError
from protocol import MessageBuffer, decode_message, encode_message

HOST = "127.0.0.1"
TCP_PORT = 5000
UDP_PORT = 5001
TIMEOUT = 5.0
RECV_SIZE = 4096

MENU = """
=== UNIVERSITY CLIENT ===
1. Получить список студентов
2. Получить студента по id
3. Создать студента
4. Изменить студента
5. Удалить студента
6. Средний балл студента
7. Ping
8. Статус сервера (UDP)
0. Выход
"""


class UniversityClient:
    def __init__(self, host: str = HOST, port: int = TCP_PORT, timeout: float = TIMEOUT) -> None:
        self._host = host
        self._port = port
        self._timeout = timeout
        self._socket: socket.socket | None = None
        self._buffer = MessageBuffer()

    def connect(self) -> None:
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.settimeout(self._timeout)
        self._socket.connect((self._host, self._port))

    def close(self) -> None:
        if self._socket is not None:
            self._socket.close()
            self._socket = None

    def request(self, command: str, data: dict[str, Any]) -> dict[str, Any]:
        if self._socket is None:
            raise ConnectionError("Not connected to server")
        self._socket.sendall(encode_message({"command": command, "data": data}))
        return self._receive()

    def ping(self) -> tuple[dict[str, Any], float]:
        start = time.perf_counter()
        response = self.request("ping", {})
        elapsed_ms = (time.perf_counter() - start) * 1000
        return response, elapsed_ms

    def udp_status(self) -> dict[str, Any]:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp_socket:
            udp_socket.settimeout(self._timeout)
            udp_socket.sendto(encode_message({"command": "status", "data": {}}), (self._host, UDP_PORT))
            datagram, _ = udp_socket.recvfrom(RECV_SIZE)
            return decode_message(datagram)

    def _receive(self) -> dict[str, Any]:
        while True:
            chunk = self._socket.recv(RECV_SIZE)
            if not chunk:
                raise ConnectionError("Server closed the connection")
            messages = self._buffer.feed(chunk)
            if messages:
                return decode_message(messages[0])


def read_int(prompt: str) -> int:
    while True:
        raw = input(prompt).strip()
        try:
            return int(raw)
        except ValueError:
            print("Введите целое число")


def read_grades() -> list[int]:
    while True:
        raw = input("Оценки через пробел (пусто — без оценок): ").strip()
        if not raw:
            return []
        try:
            return [int(part) for part in raw.replace(",", " ").split()]
        except ValueError:
            print("Оценки должны быть целыми числами")


def print_response(response: dict[str, Any]) -> None:
    if response.get("status") == "ok":
        print("OK:")
        print(json.dumps(response.get("data"), ensure_ascii=False, indent=2))
    else:
        print("ERROR:", response.get("error"))


def main() -> None:
    client = UniversityClient()
    try:
        client.connect()
    except OSError as exc:
        print(f"Не удалось подключиться к серверу: {exc}")
        return
    print(f"Подключено к {HOST}:{TCP_PORT}")
    try:
        while True:
            print(MENU)
            choice = input("Введите команду: ").strip()
            try:
                if choice == "0":
                    break
                elif choice == "1":
                    print_response(client.request("list", {}))
                elif choice == "2":
                    print_response(client.request("get", {"id": read_int("id: ")}))
                elif choice == "3":
                    name = input("Имя: ").strip()
                    group = input("Группа: ").strip()
                    grades = read_grades()
                    print_response(client.request("create", {"name": name, "group": group, "grades": grades}))
                elif choice == "4":
                    student_id = read_int("id: ")
                    name = input("Новое имя: ").strip()
                    group = input("Новая группа: ").strip()
                    grades = read_grades()
                    print_response(client.request("update", {"id": student_id, "name": name, "group": group, "grades": grades}))
                elif choice == "5":
                    print_response(client.request("delete", {"id": read_int("id: ")}))
                elif choice == "6":
                    print_response(client.request("average_grade", {"id": read_int("id: ")}))
                elif choice == "7":
                    response, elapsed_ms = client.ping()
                    print_response(response)
                    print(f"RTT: {elapsed_ms:.2f} ms")
                elif choice == "8":
                    print_response(client.udp_status())
                else:
                    print("Неизвестный пункт меню")
            except socket.timeout:
                print("Тайм-аут ожидания ответа сервера")
            except ProtocolError as exc:
                print(f"Ошибка протокола: {exc}")
            except OSError as exc:
                print(f"Соединение потеряно: {exc}")
                break
    finally:
        client.close()
        print("Соединение закрыто")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
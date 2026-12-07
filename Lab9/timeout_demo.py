import socket
import threading
import time

from client import UniversityClient


def silent_server(host: str, port: int, ready: threading.Event) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen()
        ready.set()
        connection, _ = server.accept()
        with connection:
            connection.recv(4096)
            time.sleep(10)


def main() -> None:
    ready = threading.Event()
    threading.Thread(target=silent_server, args=("127.0.0.1", 5050, ready), daemon=True).start()
    ready.wait()
    client = UniversityClient(port=5050, timeout=2.0)
    client.connect()
    try:
        client.request("ping", {})
    except socket.timeout:
        print("Операция завершена по тайм-ауту: сервер не ответил за 2 секунды")
    finally:
        client.close()


if __name__ == "__main__":
    main()
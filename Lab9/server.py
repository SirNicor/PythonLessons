import logging
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from exceptions import ProtocolError, UniversityError
from protocol import MessageBuffer, decode_message, encode_message, error_response, ok_response, validate_request
from repository import StudentRepository
from service import UniversityService

HOST = "127.0.0.1"
TCP_PORT = 5000
UDP_PORT = 5001
CLIENT_TIMEOUT = 30.0
ACCEPT_TIMEOUT = 1.0
MAX_WORKERS = 10
RECV_SIZE = 4096

logger = logging.getLogger("server")


class TcpServer:
    def __init__(self, service: UniversityService, host: str = HOST, port: int = TCP_PORT) -> None:
        self._service = service
        self._host = host
        self._port = port
        self._started = threading.Event()
        self._handlers: dict[str, Callable[[dict[str, Any]], Any]] = {
            "list": lambda data: self._service.list_students(),
            "get": self._service.get_student,
            "create": self._service.create_student,
            "update": self._service.update_student,
            "delete": self._service.delete_student,
            "average_grade": self._service.average_grade,
            "ping": lambda data: {"message": "pong"},
        }

    @property
    def port(self) -> int:
        return self._port

    def wait_started(self, timeout: float) -> bool:
        return self._started.wait(timeout)

    def process_message(self, raw: bytes) -> dict[str, Any]:
        try:
            payload = decode_message(raw)
            command, data = validate_request(payload)
            handler = self._handlers.get(command)
            if handler is None:
                raise ProtocolError(f"Unknown command: {command}")
            logger.info("Command received: %s", command)
            result = handler(data)
            logger.info("Command completed: %s", command)
            return ok_response(result)
        except (ProtocolError, UniversityError) as exc:
            logger.warning("Request failed: %s", exc)
            return error_response(str(exc))
        except Exception:
            logger.exception("Unexpected error while processing request")
            return error_response("Internal server error")

    def _handle_client(self, connection: socket.socket, address: tuple[str, int]) -> None:
        logger.info("Client connected: %s:%s", address[0], address[1])
        connection.settimeout(CLIENT_TIMEOUT)
        buffer = MessageBuffer()
        try:
            with connection:
                while True:
                    try:
                        chunk = connection.recv(RECV_SIZE)
                    except socket.timeout:
                        logger.warning("Client idle timeout: %s:%s", address[0], address[1])
                        return
                    if not chunk:
                        return
                    try:
                        messages = buffer.feed(chunk)
                    except ProtocolError as exc:
                        logger.warning("Framing error from %s:%s: %s", address[0], address[1], exc)
                        connection.sendall(encode_message(error_response(str(exc))))
                        return
                    for message in messages:
                        connection.sendall(encode_message(self.process_message(message)))
        except OSError as exc:
            logger.warning("Connection error with %s:%s: %s", address[0], address[1], exc)
        finally:
            logger.info("Client disconnected: %s:%s", address[0], address[1])

    def run(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind((self._host, self._port))
            server_socket.listen()
            server_socket.settimeout(ACCEPT_TIMEOUT)
            self._port = server_socket.getsockname()[1]
            logger.info("TCP server started on %s:%s", self._host, self._port)
            self._started.set()
            executor = ThreadPoolExecutor(max_workers=MAX_WORKERS, thread_name_prefix="worker")
            try:
                while True:
                    try:
                        connection, address = server_socket.accept()
                    except socket.timeout:
                        continue
                    executor.submit(self._handle_client, connection, address)
            except KeyboardInterrupt:
                logger.info("TCP server shutting down")
            finally:
                executor.shutdown(wait=False, cancel_futures=True)


class UdpStatusServer:
    def __init__(self, service: UniversityService, host: str = HOST, port: int = UDP_PORT) -> None:
        self._service = service
        self._host = host
        self._port = port

    def run(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp_socket:
            udp_socket.bind((self._host, self._port))
            udp_socket.settimeout(ACCEPT_TIMEOUT)
            logger.info("UDP status server started on %s:%s", self._host, self._port)
            while True:
                try:
                    datagram, address = udp_socket.recvfrom(RECV_SIZE)
                except socket.timeout:
                    continue
                logger.info("UDP request from %s:%s", address[0], address[1])
                udp_socket.sendto(encode_message(self._process(datagram)), address)

    def _process(self, datagram: bytes) -> dict[str, Any]:
        try:
            payload = decode_message(datagram)
            command, data = validate_request(payload)
            if command != "status":
                raise ProtocolError(f"Unknown UDP command: {command}")
            return ok_response(self._service.status())
        except (ProtocolError, UniversityError) as exc:
            logger.warning("UDP request failed: %s", exc)
            return error_response(str(exc))


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(threadName)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler("server.log", encoding="utf-8")],
    )
    service = UniversityService(StudentRepository())
    tcp_server = TcpServer(service)
    udp_server = UdpStatusServer(service)
    threading.Thread(target=udp_server.run, name="udp-status", daemon=True).start()
    tcp_server.run()


if __name__ == "__main__":
    main()
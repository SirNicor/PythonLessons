import json
from typing import Any

from exceptions import ProtocolError

DELIMITER = b"\n"
MAX_MESSAGE_SIZE = 65536


def encode_message(payload: dict[str, Any]) -> bytes:
    try:
        return (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ProtocolError(f"Cannot encode message: {exc}") from exc


def decode_message(raw: bytes | str) -> dict[str, Any]:
    try:
        text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
        payload = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProtocolError(f"Invalid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ProtocolError("Message must be a JSON object")
    return payload


def validate_request(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if "command" not in payload:
        raise ProtocolError("Missing required field: command")
    if "data" not in payload:
        raise ProtocolError("Missing required field: data")
    command = payload["command"]
    data = payload["data"]
    if not isinstance(command, str) or not command.strip():
        raise ProtocolError("Field 'command' must be a non-empty string")
    if not isinstance(data, dict):
        raise ProtocolError("Field 'data' must be a JSON object")
    return command, data


def ok_response(data: Any) -> dict[str, Any]:
    return {"status": "ok", "data": data}


def error_response(error: str) -> dict[str, Any]:
    return {"status": "error", "error": error}


class MessageBuffer:
    def __init__(self, max_size: int = MAX_MESSAGE_SIZE) -> None:
        self._buffer = bytearray()
        self._max_size = max_size

    def feed(self, chunk: bytes) -> list[bytes]:
        self._buffer.extend(chunk)
        messages: list[bytes] = []
        while True:
            index = self._buffer.find(DELIMITER)
            if index == -1:
                break
            if index > self._max_size:
                raise ProtocolError("Message exceeds maximum size")
            messages.append(bytes(self._buffer[:index]))
            del self._buffer[: index + 1]
        if len(self._buffer) > self._max_size:
            raise ProtocolError("Message exceeds maximum size")
        return messages
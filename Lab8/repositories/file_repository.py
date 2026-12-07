# repositories/file_repository.py
import json
from dataclasses import replace
from pathlib import Path
from typing import Callable, Generic

from errors import ConflictError, NotFoundError
from interfaces.repository import T


class FileRepository(Generic[T]):
    def __init__(self, path, encode, decode):
        self._path = Path(path)
        self._encode = encode
        self._decode = decode
        self._items: dict[str, T] = {}
        self._load()

    def _load(self):
        if not self._path.exists():
            return
        text = self._path.read_text(encoding="utf-8").strip()
        if not text:
            return
        for raw in json.loads(text):
            entity = self._decode(raw)
            self._items[entity.id] = entity

    def _flush(self):
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = [self._encode(item) for item in self._items.values()]
        tmp = self._path.with_name(self._path.name + ".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self._path)

    def add(self, entity: T) -> None:
        if entity.id in self._items:
            raise ConflictError(f"Объект {entity.id} уже существует")
        self._items[entity.id] = replace(entity)
        self._flush()

    def get(self, entity_id: str) -> T | None:
        item = self._items.get(entity_id)
        return replace(item) if item is not None else None

    def get_all(self) -> list[T]:
        return [replace(item) for item in self._items.values()]

    def update(self, entity: T) -> None:
        if entity.id not in self._items:
            raise NotFoundError(f"Объект {entity.id} не найден")
        self._items[entity.id] = replace(entity)
        self._flush()

    def delete(self, entity_id: str) -> None:
        if entity_id not in self._items:
            raise NotFoundError(f"Объект {entity_id} не найден")
        del self._items[entity_id]
        self._flush()
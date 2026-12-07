# repositories/memory_repository.py
from dataclasses import replace
from typing import Generic

from errors import ConflictError, NotFoundError
from interfaces.repository import T


class InMemoryRepository(Generic[T]):
    def __init__(self):
        self._items: dict[str, T] = {}

    def add(self, entity: T) -> None:
        if entity.id in self._items:
            raise ConflictError(f"Объект {entity.id} уже существует")
        self._items[entity.id] = replace(entity)

    def get(self, entity_id: str) -> T | None:
        item = self._items.get(entity_id)
        return replace(item) if item is not None else None

    def get_all(self) -> list[T]:
        return [replace(item) for item in self._items.values()]

    def update(self, entity: T) -> None:
        if entity.id not in self._items:
            raise NotFoundError(f"Объект {entity.id} не найден")
        self._items[entity.id] = replace(entity)

    def delete(self, entity_id: str) -> None:
        if entity_id not in self._items:
            raise NotFoundError(f"Объект {entity_id} не найден")
        del self._items[entity_id]
# interfaces/repository.py
from typing import Protocol, TypeVar


class Identifiable(Protocol):
    id: str


T = TypeVar("T", bound=Identifiable)


class Repository(Protocol[T]):
    def add(self, entity: T) -> None: ...
    def get(self, entity_id: str) -> T | None: ...
    def get_all(self) -> list[T]: ...
    def update(self, entity: T) -> None: ...
    def delete(self, entity_id: str) -> None: ...
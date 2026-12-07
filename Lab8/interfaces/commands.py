# interfaces/commands.py
from typing import Protocol


class Command(Protocol):
    name: str

    def execute(self) -> None: ...
    def undo(self) -> None: ...
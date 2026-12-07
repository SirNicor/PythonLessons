# commands/invoker.py
from errors import ConflictError
from interfaces.commands import Command


class CommandInvoker:
    def __init__(self):
        self._history: list[Command] = []

    def execute(self, command):
        command.execute()
        self._history.append(command)

    def undo(self):
        if not self._history:
            raise ConflictError("История операций пуста")
        command = self._history.pop()
        try:
            command.undo()
        except Exception:
            self._history.append(command)
            raise
        return command.name

    def history(self):
        return [command.name for command in self._history]
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Student:
    id: int
    name: str
    group: str
    grades: list[int] = field(default_factory=list)

    def average_grade(self) -> float | None:
        if not self.grades:
            return None
        return sum(self.grades) / len(self.grades)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def copy(self) -> "Student":
        return Student(self.id, self.name, self.group, list(self.grades))
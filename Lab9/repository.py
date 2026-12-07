from threading import Lock

from exceptions import StudentNotFoundError
from models import Student


class StudentRepository:
    def __init__(self) -> None:
        self._students: dict[int, Student] = {}
        self._next_id = 1
        self._lock = Lock()

    def add(self, name: str, group: str, grades: list[int]) -> Student:
        with self._lock:
            student = Student(self._next_id, name, group, list(grades))
            self._students[student.id] = student
            self._next_id += 1
            return student.copy()

    def get(self, student_id: int) -> Student:
        with self._lock:
            return self._require(student_id).copy()

    def get_all(self) -> list[Student]:
        with self._lock:
            return [student.copy() for student in self._students.values()]

    def update(self, student_id: int, name: str, group: str, grades: list[int]) -> Student:
        with self._lock:
            student = self._require(student_id)
            student.name = name
            student.group = group
            student.grades = list(grades)
            return student.copy()

    def delete(self, student_id: int) -> Student:
        with self._lock:
            student = self._require(student_id)
            del self._students[student_id]
            return student

    def count(self) -> int:
        with self._lock:
            return len(self._students)

    def _require(self, student_id: int) -> Student:
        student = self._students.get(student_id)
        if student is None:
            raise StudentNotFoundError(f"Student with id={student_id} not found")
        return student
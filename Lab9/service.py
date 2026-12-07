from typing import Any

from exceptions import ValidationError
from repository import StudentRepository


class UniversityService:
    MIN_GRADE = 2
    MAX_GRADE = 5

    def __init__(self, repository: StudentRepository) -> None:
        self._repository = repository

    def list_students(self) -> list[dict[str, Any]]:
        return [student.to_dict() for student in self._repository.get_all()]

    def get_student(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._repository.get(self._require_id(data)).to_dict()

    def create_student(self, data: dict[str, Any]) -> dict[str, Any]:
        name = self._require_text(data, "name")
        group = self._require_text(data, "group")
        grades = self._validate_grades(data.get("grades", []))
        return self._repository.add(name, group, grades).to_dict()

    def update_student(self, data: dict[str, Any]) -> dict[str, Any]:
        student_id = self._require_id(data)
        name = self._require_text(data, "name")
        group = self._require_text(data, "group")
        grades = self._validate_grades(data.get("grades", []))
        return self._repository.update(student_id, name, group, grades).to_dict()

    def delete_student(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._repository.delete(self._require_id(data)).to_dict()

    def average_grade(self, data: dict[str, Any]) -> dict[str, Any]:
        student = self._repository.get(self._require_id(data))
        average = student.average_grade()
        if average is None:
            raise ValidationError(f"Student with id={student.id} has no grades")
        return {
            "id": student.id,
            "name": student.name,
            "group": student.group,
            "grades": student.grades,
            "average_grade": round(average, 2),
        }

    def status(self) -> dict[str, Any]:
        students = self._repository.get_all()
        averages = [student.average_grade() for student in students if student.grades]
        return {
            "students_count": len(students),
            "groups_count": len({student.group for student in students}),
            "overall_average": round(sum(averages) / len(averages), 2) if averages else None,
        }

    def _require_id(self, data: dict[str, Any]) -> int:
        if "id" not in data:
            raise ValidationError("Missing required field: id")
        value = data["id"]
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValidationError("Field 'id' must be an integer")
        if value <= 0:
            raise ValidationError("Field 'id' must be positive")
        return value

    def _require_text(self, data: dict[str, Any], key: str) -> str:
        if key not in data:
            raise ValidationError(f"Missing required field: {key}")
        value = data[key]
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"Field '{key}' must be a non-empty string")
        return value.strip()

    def _validate_grades(self, grades: Any) -> list[int]:
        if not isinstance(grades, list):
            raise ValidationError("Field 'grades' must be a list of integers")
        for grade in grades:
            if isinstance(grade, bool) or not isinstance(grade, int):
                raise ValidationError("Each grade must be an integer")
            if not self.MIN_GRADE <= grade <= self.MAX_GRADE:
                raise ValidationError(f"Grade must be between {self.MIN_GRADE} and {self.MAX_GRADE}")
        return list(grades)
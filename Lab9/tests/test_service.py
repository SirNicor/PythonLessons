import unittest

from exceptions import StudentNotFoundError, ValidationError
from repository import StudentRepository
from service import UniversityService


class UniversityServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = UniversityService(StudentRepository())

    def test_create_and_list(self) -> None:
        created = self.service.create_student({"name": "Иван Петров", "group": "ПИ-31", "grades": [5, 4]})
        self.assertEqual(created["id"], 1)
        self.assertEqual(len(self.service.list_students()), 1)

    def test_average_grade(self) -> None:
        created = self.service.create_student({"name": "Иван Петров", "group": "ПИ-31", "grades": [5, 4, 3]})
        result = self.service.average_grade({"id": created["id"]})
        self.assertEqual(result["average_grade"], 4.0)

    def test_average_grade_without_grades_raises(self) -> None:
        created = self.service.create_student({"name": "Иван Петров", "group": "ПИ-31", "grades": []})
        with self.assertRaises(ValidationError):
            self.service.average_grade({"id": created["id"]})

    def test_create_invalid_grade_raises(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.create_student({"name": "Иван", "group": "ПИ-31", "grades": [6]})

    def test_create_missing_name_raises(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.create_student({"group": "ПИ-31", "grades": []})

    def test_get_missing_raises(self) -> None:
        with self.assertRaises(StudentNotFoundError):
            self.service.get_student({"id": 42})

    def test_update_invalid_id_type_raises(self) -> None:
        with self.assertRaises(ValidationError):
            self.service.update_student({"id": "abc", "name": "Иван", "group": "ПИ-31", "grades": []})


if __name__ == "__main__":
    unittest.main()
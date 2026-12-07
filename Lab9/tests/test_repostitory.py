import unittest

from exceptions import StudentNotFoundError
from repository import StudentRepository


class StudentRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repository = StudentRepository()

    def test_add_assigns_sequential_ids(self) -> None:
        first = self.repository.add("Иван Петров", "ПИ-31", [5, 4])
        second = self.repository.add("Анна Смирнова", "ПИ-31", [3])
        self.assertEqual(first.id, 1)
        self.assertEqual(second.id, 2)
        self.assertEqual(self.repository.count(), 2)

    def test_get_returns_stored_student(self) -> None:
        created = self.repository.add("Иван Петров", "ПИ-31", [5, 4, 5])
        found = self.repository.get(created.id)
        self.assertEqual(found.name, "Иван Петров")
        self.assertEqual(found.grades, [5, 4, 5])

    def test_get_missing_raises(self) -> None:
        with self.assertRaises(StudentNotFoundError):
            self.repository.get(999)

    def test_update_changes_fields(self) -> None:
        created = self.repository.add("Иван Петров", "ПИ-31", [3])
        updated = self.repository.update(created.id, "Иван Петров", "ПИ-32", [5, 5])
        self.assertEqual(updated.group, "ПИ-32")
        self.assertEqual(updated.grades, [5, 5])
        self.assertEqual(self.repository.get(created.id).group, "ПИ-32")

    def test_delete_removes_student(self) -> None:
        created = self.repository.add("Иван Петров", "ПИ-31", [])
        self.repository.delete(created.id)
        self.assertEqual(self.repository.count(), 0)
        with self.assertRaises(StudentNotFoundError):
            self.repository.get(created.id)


if __name__ == "__main__":
    unittest.main()
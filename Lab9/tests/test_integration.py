import threading
import unittest

from client import UniversityClient
from repository import StudentRepository
from server import TcpServer
from service import UniversityService


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = TcpServer(UniversityService(StudentRepository()), port=0)
        threading.Thread(target=cls.server.run, daemon=True).start()
        if not cls.server.wait_started(5):
            raise RuntimeError("Server did not start")

    def test_full_cycle(self) -> None:
        client = UniversityClient(port=self.server.port, timeout=5)
        client.connect()
        try:
            created = client.request("create", {"name": "Иван Петров", "group": "ПИ-31", "grades": [5, 4, 4]})
            self.assertEqual(created["status"], "ok")
            student_id = created["data"]["id"]
            average = client.request("average_grade", {"id": student_id})
            self.assertEqual(average["data"]["average_grade"], 4.33)
            listed = client.request("list", {})
            self.assertEqual(len(listed["data"]), 1)
            missing = client.request("get", {"id": 999})
            self.assertEqual(missing["status"], "error")
            deleted = client.request("delete", {"id": student_id})
            self.assertEqual(deleted["status"], "ok")
        finally:
            client.close()


if __name__ == "__main__":
    unittest.main()
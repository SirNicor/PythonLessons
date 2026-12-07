import unittest

from exceptions import ProtocolError
from protocol import MessageBuffer, decode_message, encode_message, validate_request


class ProtocolTests(unittest.TestCase):
    def test_encode_decode_roundtrip(self) -> None:
        payload = {"command": "create", "data": {"name": "Иван", "group": "ПИ-31", "grades": [5]}}
        raw = encode_message(payload)
        self.assertTrue(raw.endswith(b"\n"))
        self.assertEqual(decode_message(raw), payload)

    def test_decode_invalid_json_raises(self) -> None:
        with self.assertRaises(ProtocolError):
            decode_message(b"{not json}")

    def test_decode_non_object_raises(self) -> None:
        with self.assertRaises(ProtocolError):
            decode_message(b"[1, 2, 3]")

    def test_validate_request_missing_fields(self) -> None:
        with self.assertRaises(ProtocolError):
            validate_request({"command": "list"})
        with self.assertRaises(ProtocolError):
            validate_request({"data": {}})

    def test_buffer_splits_merged_messages(self) -> None:
        buffer = MessageBuffer()
        messages = buffer.feed(b'{"a":1}\n{"b":2}\n')
        self.assertEqual(messages, [b'{"a":1}', b'{"b":2}'])

    def test_buffer_joins_fragmented_message(self) -> None:
        buffer = MessageBuffer()
        self.assertEqual(buffer.feed(b'{"a":'), [])
        self.assertEqual(buffer.feed(b"1}\n"), [b'{"a":1}'])

    def test_buffer_oversize_raises(self) -> None:
        buffer = MessageBuffer(max_size=8)
        with self.assertRaises(ProtocolError):
            buffer.feed(b"x" * 16)


if __name__ == "__main__":
    unittest.main()
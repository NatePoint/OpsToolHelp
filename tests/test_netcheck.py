"""Тесты сетевого модуля."""
import socket
import unittest

from opspulse import netcheck


class TestParsePorts(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(netcheck.parse_ports(["22", "80", "443"]), [22, 80, 443])

    def test_comma(self):
        self.assertEqual(netcheck.parse_ports(["80,443,8080"]), [80, 443, 8080])

    def test_range(self):
        self.assertEqual(netcheck.parse_ports(["8000-8002"]), [8000, 8001, 8002])

    def test_mixed_sorted_dedup(self):
        self.assertEqual(
            netcheck.parse_ports(["443", "22,80", "22-24"]),
            [22, 23, 24, 80, 443],
        )

    def test_reversed_range(self):
        self.assertEqual(netcheck.parse_ports(["10-8"]), [8, 9, 10])


class TestCheckPort(unittest.TestCase):
    def test_open_port(self):
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        port = server.getsockname()[1]
        try:
            self.assertTrue(netcheck.check_port("127.0.0.1", port, timeout=1.0))
        finally:
            server.close()

    def test_closed_port(self):
        self.assertFalse(netcheck.check_port("127.0.0.1", 1, timeout=0.5))


if __name__ == "__main__":
    unittest.main()

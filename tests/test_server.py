import socket
import threading
import unittest
import urllib.request

from surge_probe.server import Config, create_server


class ProbeServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(Config(host="127.0.0.1", port=0))
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def raw(self, request: bytes) -> bytes:
        with socket.create_connection(("127.0.0.1", self.port), timeout=2) as sock:
            sock.sendall(request)
            chunks = []
            while chunk := sock.recv(4096):
                chunks.append(chunk)
        return b"".join(chunks)

    def test_head_has_no_data_after_headers(self):
        response = self.raw(b"HEAD / HTTP/1.1\r\nHost: probe\r\n\r\n")
        self.assertTrue(response.startswith(b"HTTP/1.1 204 "))
        self.assertTrue(response.endswith(b"\r\n\r\n"))

    def test_get_any_path_returns_empty_204(self):
        url = f"http://127.0.0.1:{self.port}/any/path?x=1"
        with urllib.request.urlopen(url, timeout=2) as resp:
            self.assertEqual(resp.status, 204)
            self.assertEqual(resp.read(), b"")
            self.assertEqual(resp.headers["Cache-Control"], "no-store")


class ConfigTest(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(Config.from_env({}), Config())

    def test_env_overrides(self):
        config = Config.from_env(
            {"PROBE_HOST": "127.0.0.1", "PROBE_PORT": "9000", "PROBE_ACCESS_LOG": "true"}
        )
        self.assertEqual(config, Config("127.0.0.1", 9000, True))

    def test_invalid_port(self):
        with self.assertRaises(ValueError):
            Config.from_env({"PROBE_PORT": "70000"})


if __name__ == "__main__":
    unittest.main()

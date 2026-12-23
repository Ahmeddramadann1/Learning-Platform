"""Exercise the actual hosted process with isolated, persistent SQLite storage."""
import http.client
from contextlib import closing
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.parse import urlencode


class HostedServerTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parent
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.data = Path(self.folder.name)
        self.env = dict(os.environ, APP_DEPLOYMENT="1",
                        APP_DATA_DIR=str(self.data), APP_SEED_DEMO="1")
        self.env.pop("RAILWAY_ENVIRONMENT", None)
        self.env.pop("RAILWAY_VOLUME_MOUNT_PATH", None)
        self.process = None
        self.addCleanup(self.stop)

    def request(self, method, path, body=None, headers=None):
        with closing(http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)) as client:
            client.request(method, path, body, headers or {})
            response = client.getresponse()
            return response.status, dict(response.getheaders()), response.read()

    def start(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            self.port = listener.getsockname()[1]
        self.process = subprocess.Popen(
            [sys.executable, "server.py", "--no-browser"], cwd=self.root,
            env=dict(self.env, PORT=str(self.port)),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            if self.process.poll() is not None:
                self.fail("Hosted process exited before becoming healthy.")
            try:
                if self.request("GET", "/health")[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(0.05)
        self.fail("Hosted health check timed out.")

    def stop(self):
        if self.process is not None:
            if self.process.poll() is None:
                self.process.terminate()
                self.process.wait(timeout=5)
            self.process = None

    def form(self, path, data, cookie=None):
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        if cookie:
            headers["Cookie"] = cookie
        return self.request("POST", path, urlencode(data), headers)

    def login(self):
        code, headers, _ = self.form("/login", {
            "email": "student@example.test", "password": "DemoPass123!"
        })
        self.assertEqual(code, 303)
        self.assertIn("Secure", headers["Set-Cookie"])
        return headers["Set-Cookie"].split(";")[0]

    def test_hosted_data_survives_restart(self):
        self.start()
        self.assertTrue((self.data / "learning.db").is_file())
        self.assertEqual(self.form("/register", {
            "name": "Test Student", "email": "student@example.test",
            "password": "DemoPass123!"
        })[0], 303)
        cookie = self.login()
        courses = json.loads(self.request("GET", "/api/courses",
                             headers={"Cookie": cookie})[2])
        self.assertGreaterEqual(len(courses), 3)
        course = courses[0]
        lesson = course["chapters"][0]["lessons"][0]
        self.assertEqual(self.request("POST", "/api/enrollments",
            json.dumps({"course_id": course["id"]}),
            {"Cookie": cookie, "Content-Type": "application/json"})[0], 201)
        self.assertEqual(self.form("/api/progress/complete",
                                   {"lesson_id": lesson["id"]}, cookie)[0], 200)
        self.assertEqual(self.form("/api/favorites/add",
                                   {"course_id": course["id"]}, cookie)[0], 200)
        self.stop()
        self.start()
        self.assertEqual(self.request("GET", "/api/courses",
                                      headers={"Cookie": cookie})[0], 401)
        cookie = self.login()
        after = json.loads(self.request("GET", "/api/courses",
                           headers={"Cookie": cookie})[2])
        saved = next(c for c in after if c["id"] == course["id"])
        self.assertTrue(saved["enrolled"])
        self.assertTrue(saved["is_favorite"])
        self.assertEqual(saved["completed_lessons"], 1)
        self.assertEqual(len(after), len(courses))

    def test_private_database_and_source_not_served(self):
        self.start()
        for url in ("/database/learning.db", "/backend/auth.py",
                    "/server.py", "/.git/config"):
            self.assertEqual(self.request("GET", url)[0], 404)

    def test_hosted_rejects_cross_origin_writes(self):
        self.start()
        code, _, _ = self.request("POST", "/register", "name=Test",
                                  {"Origin": "https://other.example",
                                   "Content-Type": "application/x-www-form-urlencoded"})
        self.assertEqual(code, 403)

    def test_hosted_refuses_missing_persistent_directory(self):
        env = dict(self.env)
        env.pop("APP_DATA_DIR")
        p = subprocess.run([sys.executable, "-c", "import backend.auth"],
                           cwd=self.root, env=env, capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("persistent storage", p.stderr)


if __name__ == "__main__":
    unittest.main()

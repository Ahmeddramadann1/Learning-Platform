"""Run from the project root with py -m unittest -v test_progress."""
import http.client
import json
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing, contextmanager
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

import server


class TestProgress(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.db"
        with closing(self.connect()) as db, db:
            db.executescript(Path("database/schema.sql").read_text(encoding="utf-8-sig"))
            for student in ("Ali", "Mona"):
                db.execute("INSERT INTO students(name,email,password_hash) VALUES(?,?,?)",
                           (student, student + "@example.test", "unused"))
            ids = db.execute("SELECT id FROM students ORDER BY id DESC LIMIT 2").fetchall()
            sessions = {"a": {"id": ids[1][0], "name": "Ali"},
                        "b": {"id": ids[0][0], "name": "Mona"}}
            self.course = db.execute("INSERT INTO courses(title) VALUES('Test course')").lastrowid
            self.empty = db.execute("INSERT INTO courses(title) VALUES('Empty course')").lastrowid
            self.lessons = []
            for title in ("Chapter A", "Chapter B"):
                chapter = db.execute("INSERT INTO chapters(course_id,title) VALUES(?,?)",
                                     (self.course, title)).lastrowid
                for i in range(5):
                    lesson = db.execute("INSERT INTO lessons(chapter_id,title,video_url) VALUES(?,?,?)",
                                        (chapter, str(i), "/test.mp4")).lastrowid
                    self.lessons.append(lesson)

        for key, value in [("get_connection", self.server_connection), ("SESSIONS", sessions)]:
            mock = patch.object(server, key, value)
            mock.start()
            self.addCleanup(mock.stop)
        self.http = server.ThreadingHTTPServer(("127.0.0.1", 0), server.LearningPlatformHandler)
        self.addCleanup(self.http.server_close)
        threading.Thread(target=self.http.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(self.http.shutdown)

    def connect(self):
        db = sqlite3.connect(self.path)
        db.execute("PRAGMA foreign_keys = ON")
        return db

    @contextmanager
    def server_connection(self):
        # Commit or roll back, then release the file before Windows cleanup.
        with closing(self.connect()) as db, db:
            yield db

    def request(self, path, session="a", form=None, expected=200):
        with closing(http.client.HTTPConnection(*self.http.server_address, timeout=5)) as client:
            headers = {"Cookie": "session_id=" + session} if session else {}
            if form is None:
                client.request("GET", path, headers=headers)
            else:
                headers["Content-Type"] = "application/x-www-form-urlencoded"
                client.request("POST", path, urlencode(form), headers)
            response = client.getresponse()
            body = response.read().decode()
            self.assertEqual(response.status, expected, body[:200])
            return body

    def complete(self, lesson, session="a", expected=200):
        return self.request("/api/progress/complete", session, {"lesson_id": lesson}, expected)

    def course_data(self, session="a", course_id=None):
        courses = json.loads(self.request("/api/courses", session))
        return next(c for c in courses if c["id"] == (course_id or self.course))

    def test_initial_progress(self):
        self.assertEqual(self.course_data()["progress_percent"], 0)

    def test_empty_course(self):
        course = self.course_data(course_id=self.empty)
        self.assertEqual((course["total_lessons"], course["progress_percent"]), (0, 0))

    def test_completion_saved(self):
        self.complete(self.lessons[0])
        with closing(self.connect()) as db:
            row = db.execute("SELECT student_id,completed_at FROM progress WHERE lesson_id=?",
                             (self.lessons[0],)).fetchone()
            self.assertEqual(row[0], server.SESSIONS["a"]["id"])
            self.assertIsNotNone(row[1])

    def test_repeat_completion(self):
        self.complete(self.lessons[0])
        self.complete(self.lessons[0])
        self.assertEqual(self.course_data()["completed_lessons"], 1)

    def test_across_chapters(self):
        for lesson in self.lessons[3:7]:
            self.complete(lesson)
        self.assertEqual(self.course_data()["progress_percent"], 40)

    def test_students_have_separate_progress(self):
        self.complete(self.lessons[0])
        self.assertEqual(self.course_data("a")["progress_percent"], 10)
        self.assertEqual(self.course_data("b")["progress_percent"], 0)

    def test_login_required(self):
        self.complete(self.lessons[0], "", 401)
        self.request("/api/courses", "", expected=401)
        self.assertEqual(self.course_data()["completed_lessons"], 0)

    def test_invalid_lesson_id(self):
        for value in ("", "abc", 0, -1):
            with self.subTest(value=value):
                self.complete(value, expected=400)

    def test_unknown_lesson(self):
        self.complete(max(self.lessons) + 1, expected=404)

    def test_dashboard(self):
        for lesson in self.lessons:
            self.complete(lesson)
        page = self.request("/dashboard.html")
        self.assertIn("10 of 10 lessons completed", page)
        self.assertIn("100% Completed", page)
        self.assertNotIn("100% Completed", self.request("/dashboard.html", "b"))


if __name__ == "__main__":
    unittest.main()

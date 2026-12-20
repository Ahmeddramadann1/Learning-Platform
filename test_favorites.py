
import unittest
import json
import sys
from contextlib import closing
import test_progress
import server


class TestFavorites(unittest.TestCase):

    def setUp(self):
        self.helper = test_progress.TestProgress()
        self.addCleanup(self.helper.doCleanups)
        self.helper.setUp()
        self.course = self.helper.course

    def add(self, session="a", expected=200):
        return self.helper.request(
            "/api/favorites/add",
            session,
            {"course_id": self.course},
            expected
        )

    def remove(self, session="a", expected=200):
        return self.helper.request(
            "/api/favorites/remove",
            session,
            {"course_id": self.course},
            expected
        )

    def favorites(self, session="a"):
        return json.loads(
            self.helper.request("/api/favorites", session)
        )

    def test_initial_favorites(self):
        self.assertEqual(self.favorites(), [])

    def test_add_favorite(self):
        self.add()
        self.assertEqual(self.favorites()[0]["id"], self.course)

    def test_remove_favorite(self):
        self.add()
        self.remove()
        self.assertEqual(self.favorites(), [])

    def test_duplicate_favorite(self):
        self.add()
        self.add()
        self.assertEqual(len(self.favorites()), 1)

    def test_separate_students(self):
        self.add("a")
        self.assertEqual(len(self.favorites("a")), 1)
        self.assertEqual(self.favorites("b"), [])

    def test_login_required(self):
        self.add("", 401)
        self.remove("", 401)
        self.helper.request("/api/favorites", "", expected=401)

    def test_invalid_course_id(self):
        for value in ("", "abc", 0, -1):
            self.helper.request(
                "/api/favorites/add",
                "a",
                {"course_id": value},
                400
            )

    def test_unknown_course(self):
        self.helper.request(
            "/api/favorites/add",
            "a",
            {"course_id": 999999},
            404
        )

    def test_favorite_saved(self):
        self.add()

        with closing(self.helper.connect()) as db:
            row = db.execute(
                "SELECT course_id FROM favorites WHERE student_id=?",
                (server.SESSIONS["a"]["id"],)
            ).fetchone()

        self.assertEqual(row[0], self.course)

    def test_course_favorite_status(self):
        self.assertFalse(self.helper.course_data()["is_favorite"])
        self.add()
        self.assertTrue(self.helper.course_data()["is_favorite"])
        self.remove()
        self.assertFalse(self.helper.course_data()["is_favorite"])


if __name__ == "__main__":
    unittest.main()

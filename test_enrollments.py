"""Integration tests using the team's real handler and progress test fixture."""
import http.client
import json
import unittest
from contextlib import closing

import server
import test_progress


class TestEnrollments(unittest.TestCase):
    def setUp(self):
        self.helper = test_progress.TestProgress()
        self.addCleanup(self.helper.doCleanups)
        self.helper.setUp()
        self.course = self.helper.course

    def json_request(self, path, body=None, session="a", expected=200, origin=None):
        with closing(http.client.HTTPConnection(*self.helper.http.server_address, timeout=5)) as client:
            headers = {"Cookie": "session_id=" + session} if session else {}
            if origin:
                headers["Origin"] = origin
            if body is None:
                client.request("GET", path, headers=headers)
            else:
                headers["Content-Type"] = "application/json"
                client.request("POST", path, json.dumps(body), headers)
            response = client.getresponse()
            data = json.loads(response.read())
            self.assertEqual(response.status, expected, data)
            return data

    def test_enrollment_is_per_student_and_persistent(self):
        self.assertEqual(self.json_request("/api/my-courses"), [])
        self.json_request("/api/enrollments", {"course_id": self.course}, expected=201)
        self.assertTrue(self.helper.course_data()["enrolled"])
        self.assertFalse(self.helper.course_data("b")["enrolled"])
        self.assertEqual([c["id"] for c in self.json_request("/api/my-courses")], [self.course])
        self.assertEqual(self.json_request("/api/my-courses", session="b"), [])
        self.json_request("/api/enrollments", {"course_id": self.course}, expected=409)
        with closing(self.helper.connect()) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0], 1)

    def test_cancel_preserves_other_student_and_progress(self):
        for session in ("a", "b"):
            self.json_request("/api/enrollments", {"course_id":self.course}, session, 201)
        self.helper.complete(self.helper.lessons[0])
        self.helper.request("/api/favorites/add", "a", {"course_id":self.course})
        self.json_request("/api/unenrollments", {"course_id":self.course})
        self.json_request("/api/unenrollments", {"course_id":self.course})
        self.assertFalse(self.helper.course_data()["enrolled"])
        self.assertTrue(self.helper.course_data("b")["enrolled"])
        self.assertEqual(self.helper.course_data()["completed_lessons"],1)
        self.assertTrue(self.helper.course_data()["is_favorite"])
        self.json_request("/api/enrollments", {"course_id":self.course}, expected=201)

    def test_auth_validation_and_cross_origin(self):
        self.json_request("/api/enrollments", {"course_id": self.course}, "", 401)
        self.json_request("/api/my-courses", session="", expected=401)
        for value in (True, "1", 0, -1, 2**80):
            self.json_request("/api/enrollments", {"course_id": value}, expected=400)
        self.json_request("/api/enrollments", {"course_id": 99999}, expected=404)
        self.json_request("/api/enrollments", {"course_id": self.course, "student_id": 2}, expected=400)
        self.json_request("/api/enrollments", {"course_id": self.course}, expected=403, origin="https://other.example")


if __name__ == "__main__":
    unittest.main()

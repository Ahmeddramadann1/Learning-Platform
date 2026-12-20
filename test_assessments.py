"""Exercise authenticated assessments against the team's real HTTP handler."""
import os
import unittest
from contextlib import closing
from unittest.mock import patch
import server
import test_enrollments


class TestAssessments(unittest.TestCase):
    def setUp(self):
        self.fixture = test_enrollments.TestEnrollments()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.request = self.fixture.json_request
        self.helper = self.fixture.helper
        self.course = self.fixture.course
        with closing(self.helper.connect()) as db:
            self.chapter = db.execute("SELECT id FROM chapters WHERE course_id=? ORDER BY id",
                                      (self.course,)).fetchone()[0]
        env = patch.dict(os.environ, {"LEARNING_QUIZ_AUTHOR_IDS":str(server.SESSIONS["a"]["id"])})
        env.start()
        self.addCleanup(env.stop)
        self.quiz = {"chapter_id":self.chapter,"title":"Assessment",
                     "questions":[{"text":"Q1","options":["A","B"],"correct_index":0,"points":3},
                                  {"text":"Q2","options":["C","D"],"correct_index":1,"points":7}]}

    def publish(self):
        return self.request("/api/quizzes", self.quiz, expected=201)["id"]

    def test_authorization_and_duplicate(self):
        self.assertTrue(self.request("/api/learning-state")["can_create_quiz"])
        self.assertFalse(self.request("/api/learning-state", session="b")["can_create_quiz"])
        self.request("/api/quizzes", self.quiz, session="", expected=401)
        self.request("/api/quizzes", self.quiz, session="b", expected=403)
        with patch.dict(os.environ, {"LEARNING_QUIZ_AUTHOR_IDS":""}):
            self.request("/api/quizzes", self.quiz, expected=403)
        self.publish()
        self.request("/api/quizzes", self.quiz, expected=409)

    def test_creation_validates_data_and_hides_answer_keys(self):
        self.request("/api/quizzes", {**self.quiz,"questions":[]}, expected=400)
        self.request("/api/quizzes", {**self.quiz,"chapter_id":999999}, expected=404)
        bad = {**self.quiz,"questions":[{**self.quiz["questions"][0],"points":0}]}
        self.request("/api/quizzes", bad, expected=400)
        quiz_id = self.publish()
        rows = self.request("/api/learning-state", session="b")["quizzes"]
        self.assertEqual((rows[0]["id"],rows[0]["max_score"]),(quiz_id,10))
        self.assertNotIn("correct_index", str(rows))


if __name__ == "__main__":
    unittest.main()

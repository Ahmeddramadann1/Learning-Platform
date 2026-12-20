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

    def unlock(self, session="a"):
        self.request("/api/enrollments", {"course_id":self.course}, session, 201)
        for lesson in self.helper.lessons[:5]:
            self.helper.complete(lesson, session)

    def test_authorization_and_duplicate(self):
        self.assertTrue(self.request("/api/learning-state")["can_create_quiz"])
        self.assertFalse(self.request("/api/learning-state", session="b")["can_create_quiz"])
        self.request("/api/quizzes", self.quiz, session="", expected=401)
        self.request("/api/quizzes", self.quiz, session="b", expected=403)
        with patch.dict(os.environ, {"LEARNING_QUIZ_AUTHOR_IDS":""}):
            self.request("/api/quizzes", self.quiz, expected=403)
        self.publish()
        self.request("/api/quizzes", self.quiz, expected=409)

    def test_access_score_privacy_and_unenrollment(self):
        quiz_id = self.publish()
        path = f"/api/quiz?id={quiz_id}"
        self.request(path, session="", expected=401)
        self.request(path, expected=403)
        self.request("/api/enrollments", {"course_id":self.course}, expected=201)
        self.request(path, expected=403)
        for lesson in self.helper.lessons[:5]:
            self.helper.complete(lesson)
        questions = self.request(path)["questions"]
        self.assertNotIn("correct_index", str(questions))
        answers = {str(questions[0]["id"]):0, str(questions[1]["id"]):0}
        result = self.request("/api/quiz-attempts", {"quiz_id":quiz_id,"answers":answers}, expected=201)
        self.assertEqual((result["score"],result["max_score"],result["correct_count"]), (3,10,1))
        answers[str(questions[1]["id"])] = 1
        result = self.request("/api/quiz-attempts", {"quiz_id":quiz_id,"answers":answers}, expected=201)
        self.assertEqual(result["score"],10)
        self.assertEqual(len(self.request("/api/learning-state")["recent_attempts"]),2)
        self.assertEqual(self.request("/api/learning-state", session="b")["recent_attempts"],[])
        self.request("/api/quiz-attempts", {"quiz_id":quiz_id,"answers":answers}, "b", 403)
        self.request("/api/unenrollments", {"course_id":self.course})
        self.request(path, expected=403)
        self.assertEqual(self.request("/api/learning-state")["quizzes"][0]["best_score"],10)
        self.request("/api/enrollments", {"course_id":self.course}, expected=201)
        self.request(path)

    def test_invalid_payloads(self):
        self.request("/api/quizzes", {**self.quiz,"questions":[]}, expected=400)
        self.request("/api/quizzes", {**self.quiz,"chapter_id":999999}, expected=404)
        quiz_id = self.publish()
        self.unlock()
        questions = self.request(f"/api/quiz?id={quiz_id}")["questions"]
        for answers in ({}, {str(q["id"]):99 for q in questions},
                        {str(q["id"]):True for q in questions}):
            self.request("/api/quiz-attempts", {"quiz_id":quiz_id,"answers":answers}, expected=400)
        self.assertEqual(self.request("/api/learning-state")["recent_attempts"],[])
        self.request("/api/quiz?id=abc", expected=400)


if __name__ == "__main__":
    unittest.main()

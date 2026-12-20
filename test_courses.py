import http.client
import json
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from backend.courses import enroll_student, unenroll_student, handle_courses_request, read_courses
from database.migrate_courses import migrate
from demo_fixture import seed_demo


class CoursesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / 'test.db'
        seed_demo(self.db)

    def test_metadata_and_lessons(self):
        courses = read_courses(self.db, 1)
        self.assertEqual(len(courses), 3)
        self.assertEqual(courses[0]['category'], 'programming')
        self.assertEqual(courses[2]['level'], 'intermediate')
        self.assertEqual(courses[0]['chapters'][0]['lessons'][0]['id'], 1)

    def test_enroll_and_duplicate_and_isolation(self):
        self.assertEqual(enroll_student(1, 1, self.db), 'enrolled')
        self.assertEqual(enroll_student(1, 1, self.db), 'already_enrolled')
        self.assertEqual([c['id'] for c in read_courses(self.db, 1, True)], [1])
        self.assertEqual(read_courses(self.db, 2, True), [])
        self.assertEqual(enroll_student(2, 1, self.db), 'enrolled')
        self.assertEqual([c['id'] for c in read_courses(self.db, 2, True)], [1])
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM enrollments').fetchone()[0], 2)

    def test_unenroll_only_own_enrollment_and_reenroll(self):
        enroll_student(1, 1, self.db)
        enroll_student(2, 1, self.db)
        enroll_student(1, 2, self.db)
        self.assertEqual(unenroll_student(1, 1, self.db), 'unenrolled')
        self.assertEqual([c['id'] for c in read_courses(self.db, 1, True)], [2])
        self.assertEqual([c['id'] for c in read_courses(self.db, 2, True)], [1])
        self.assertEqual(unenroll_student(1, 1, self.db), 'unenrolled')
        self.assertEqual(unenroll_student(1, 999, self.db), 'not_found')
        self.assertEqual(unenroll_student(1, True, self.db), 'invalid_course')
        self.assertEqual(unenroll_student(None, 1, self.db), 'unauthorized')
        self.assertEqual(enroll_student(1, 1, self.db), 'enrolled')
        self.assertEqual([c['id'] for c in read_courses(self.db, 1, True)], [1, 2])

    def test_invalid_course_and_student(self):
        for value in (None, True, '1', -1, 2**90):
            self.assertEqual(enroll_student(1, value, self.db), 'invalid_course')
        self.assertEqual(enroll_student(1, 999, self.db), 'not_found')
        self.assertEqual(enroll_student(999, 1, self.db), 'unauthorized')
        self.assertEqual(enroll_student(None, 1, self.db), 'unauthorized')

    def test_migration_safe_to_repeat(self):
        enroll_student(1, 1, self.db)
        migrate(self.db)
        migrate(self.db)
        self.assertEqual(read_courses(self.db, 1, True)[0]['category'], 'programming')
        self.assertEqual(len(read_courses(self.db, 1, True)), 1)

    def test_migration_preserves_original_records_and_missing_database(self):
        database = Path(self.temp.name) / 'old.db'
        with closing(sqlite3.connect(database)) as db:
            db.executescript("""
                CREATE TABLE students(id INTEGER PRIMARY KEY, name TEXT, email TEXT, password_hash TEXT);
                CREATE TABLE courses(id INTEGER PRIMARY KEY, title TEXT);
                CREATE TABLE chapters(id INTEGER PRIMARY KEY, course_id INTEGER, title TEXT);
                CREATE TABLE lessons(id INTEGER PRIMARY KEY, chapter_id INTEGER, title TEXT, video_url TEXT);
                INSERT INTO students VALUES (11,'Old','old@example.invalid','existing');
                INSERT INTO courses VALUES (42,'Old course');
                INSERT INTO chapters VALUES (83,42,'Old chapter');
                INSERT INTO lessons VALUES (102,83,'Old lesson','existing.mp4');
            """)
        migrate(database)
        with closing(sqlite3.connect(database)) as db:
            self.assertEqual(db.execute('SELECT title, category, level FROM courses').fetchone(),
                             ('Old course', 'uncategorized', 'unspecified'))
            self.assertEqual(db.execute('SELECT video_url FROM lessons WHERE id=102').fetchone()[0], 'existing.mp4')
            self.assertEqual(db.execute('SELECT password_hash FROM students WHERE id=11').fetchone()[0], 'existing')
        missing = Path(self.temp.name) / 'missing.db'
        with self.assertRaises(sqlite3.Error):
            migrate(missing)
        self.assertFalse(missing.exists())

    def test_http_routes_and_statuses(self):
        database = self.db
        # Controlled test identity, not a production auth implementation.
        class Handler(BaseHTTPRequestHandler):
            def handle_api(self):
                if not handle_courses_request(self, database, student_id=self.server.student_id):
                    self.send_error(404)
            do_GET = do_POST = handle_api
            def log_message(self, *_):
                pass

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        server.student_id = 1
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        def stop():
            server.shutdown()
            server.server_close()
            thread.join()
        self.addCleanup(stop)

        def request(method, path, body=None, headers=None):
            connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
            try:
                if body is not None:
                    body = json.dumps(body)
                    headers = {'Content-Type': 'application/json', **(headers or {})}
                connection.request(method, path, body=body, headers=headers or {})
                response = connection.getresponse()
                return response.status, json.loads(response.read())
            finally:
                connection.close()
        self.assertEqual(request('GET', '/api/courses')[0], 200)
        self.assertEqual(request('GET', '/api/my-courses')[1], [])
        self.assertEqual(request('POST', '/api/enrollments', {'course_id':1})[0], 201)
        self.assertEqual(request('POST', '/api/enrollments', {'course_id':1})[0], 409)
        self.assertEqual(request('POST', '/api/enrollments', {'course_id':999})[0], 404)
        self.assertEqual(request('POST', '/api/enrollments', {'course_id':True})[0], 400)
        self.assertEqual(request('POST', '/api/enrollments', {'course_id':1,'student_id':2})[0], 400)
        self.assertEqual(request('POST', '/api/enrollments', {'course_id':2}, {'Origin':'https://other.example'})[0], 403)
        self.assertEqual(request('GET', '/api/enrollments')[0], 405)
        self.assertEqual([c['id'] for c in request('GET', '/api/my-courses')[1]], [1])
        self.assertEqual(request('POST', '/api/unenrollments', {'course_id':1})[0], 200)
        self.assertEqual(request('GET', '/api/my-courses')[1], [])
        self.assertEqual(request('POST', '/api/unenrollments', {'course_id':1})[0], 200)
        self.assertEqual(request('POST', '/api/unenrollments', {'course_id':1,'student_id':2})[0], 400)
        self.assertEqual(request('POST', '/api/enrollments', {'course_id':1})[0], 201)
        server.student_id = 2
        self.assertEqual(request('GET', '/api/my-courses')[1], [])
        server.student_id = None
        self.assertEqual(request('GET', '/api/courses')[0], 401)
        self.assertEqual(request('POST', '/api/enrollments', {'course_id':2})[0], 401)
        self.assertEqual(request('POST', '/api/unenrollments', {'course_id':1})[0], 401)

if __name__ == '__main__':
    unittest.main()

"""Phase 2 courses and enrollments API, using only the Python standard library."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

DB_PATH = Path(__file__).resolve().parents[1] / 'database' / 'learning.db'


def connect(db_path, mode='ro'):
    # URI mode prevents accidentally creating a new shared database.
    db = sqlite3.connect(Path(db_path).resolve().as_uri() + '?mode=' + mode, uri=True)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    return db


def read_courses(db_path=DB_PATH, student_id=None, mine_only=False):
    with closing(connect(db_path)) as db:
        rows = db.execute('''
            SELECT c.id AS course_id, c.title AS course_title,
                   c.category, c.level, c.description,
                   EXISTS (SELECT 1 FROM enrollments e
                           WHERE e.student_id = ? AND e.course_id = c.id) AS enrolled,
                   ch.id AS chapter_id, ch.title AS chapter_title,
                   l.id AS lesson_id, l.title AS lesson_title
            FROM courses AS c
            LEFT JOIN chapters AS ch ON ch.course_id = c.id
            LEFT JOIN lessons AS l ON l.chapter_id = ch.id
            ORDER BY c.id, ch.id, l.id
        ''', (student_id,)).fetchall()

    courses, chapters = {}, {}
    for row in rows:
        if mine_only and not row['enrolled']:
            continue
        course_id = row['course_id']
        if course_id not in courses:
            courses[course_id] = {
                'id': course_id, 'title': row['course_title'],
                'description': row['description'] or '',
                'category': row['category'] or 'uncategorized',
                'level': row['level'] or 'unspecified',
                'enrolled': bool(row['enrolled']), 'chapters': []
            }
        chapter_id = row['chapter_id']
        if chapter_id is None:
            continue
        if chapter_id not in chapters:
            chapters[chapter_id] = {
                'id': chapter_id, 'title': row['chapter_title'], 'lessons': []
            }
            courses[course_id]['chapters'].append(chapters[chapter_id])
        if row['lesson_id'] is not None:
            chapters[chapter_id]['lessons'].append({
                'id': row['lesson_id'], 'title': row['lesson_title']
            })
    return list(courses.values())


def student_exists(student_id, db_path=DB_PATH):
    if type(student_id) is not int or not 0 < student_id <= 2**63 - 1:
        return False
    with closing(connect(db_path)) as db:
        return db.execute('SELECT 1 FROM students WHERE id = ?', (student_id,)).fetchone() is not None


def enroll_student(student_id, course_id, db_path=DB_PATH):
    if not student_exists(student_id, db_path):
        return 'unauthorized'
    if type(course_id) is not int or not 0 < course_id <= 2**63 - 1:
        return 'invalid_course'
    with closing(connect(db_path, 'rw')) as db:
        with db:
            db.execute('BEGIN IMMEDIATE')
            if not db.execute('SELECT 1 FROM courses WHERE id = ?', (course_id,)).fetchone():
                return 'not_found'
            cursor = db.execute('''
                INSERT INTO enrollments(student_id, course_id) VALUES (?, ?)
                ON CONFLICT(student_id, course_id) DO NOTHING
            ''', (student_id, course_id))
            return 'enrolled' if cursor.rowcount == 1 else 'already_enrolled'



def unenroll_student(student_id, course_id, db_path=DB_PATH):
    if not student_exists(student_id, db_path):
        return 'unauthorized'
    if type(course_id) is not int or not 0 < course_id <= 2**63 - 1:
        return 'invalid_course'
    with closing(connect(db_path, 'rw')) as db:
        with db:
            db.execute('BEGIN IMMEDIATE')
            if not db.execute('SELECT 1 FROM courses WHERE id = ?', (course_id,)).fetchone():
                return 'not_found'
            db.execute(
                'DELETE FROM enrollments WHERE student_id = ? AND course_id = ?',
                (student_id, course_id)
            )
            # Repeated cancellation is safe and still leaves the course unenrolled.
            return 'unenrolled'


def send_json(handler, status, data):
    body = json.dumps(data, ensure_ascii=False).encode('utf-8')
    handler.send_response(status)
    handler.send_header('Content-Type', 'application/json; charset=utf-8')
    handler.send_header('Cache-Control', 'no-store')
    handler.send_header('Content-Length', str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def handle_courses_request(handler, db_path=DB_PATH, *, student_id=None):
    """Call from shared do_GET/do_POST with authenticated server-side student_id.

    The student_id must come from the validated session, never client input.
    Returns False for unrelated routes so teammates' handlers can continue.
    """
    path = urlsplit(handler.path).path
    method = handler.command
    routes = {'/api/courses': 'GET', '/api/my-courses': 'GET', '/api/enrollments': 'POST', '/api/unenrollments': 'POST'}
    if path not in routes:
        return False
    try:
        if method != routes[path]:
            send_json(handler, 405, {'error': 'طريقة الطلب غير مدعومة'})
        elif not student_exists(student_id, db_path):
            send_json(handler, 401, {'error': 'سجّل الدخول أولاً'})
        elif method == 'GET':
            send_json(handler, 200, read_courses(db_path, student_id, path == '/api/my-courses'))
        else:
            handle_enrollment(handler, student_id, db_path, remove=(path == '/api/unenrollments'))
    except sqlite3.Error:
        send_json(handler, 500, {'error': 'تعذر الاتصال بقاعدة البيانات'})
    return True


def handle_enrollment(handler, student_id, db_path, remove=False):
    # JSON-only endpoint; the shared server must not enable cross-origin credentialed requests.
    content_type = handler.headers.get('Content-Type', '').split(';')[0].strip().lower()
    if content_type != 'application/json':
        send_json(handler, 415, {'error': 'الطلب يجب أن يكون JSON'})
        return
    # Reject cross-origin requests when a browser supplies Origin. The shared
    # auth/session owner is responsible for the site's CSRF and cookie policy.
    origin = handler.headers.get('Origin')
    if origin:
        parsed = urlsplit(origin)
        if parsed.scheme not in ('http', 'https') or parsed.netloc != handler.headers.get('Host'):
            send_json(handler, 403, {'error': 'مصدر الطلب غير مسموح'})
            return
    try:
        length = int(handler.headers.get('Content-Length', '0'))
        if not 0 < length <= 4096:
            raise ValueError('Invalid body length')
        body = json.loads(handler.rfile.read(length))
        if not isinstance(body, dict):
            raise ValueError('Invalid body')
        course_id = body.get('course_id')
        # Do not accept a client-supplied identity.
        if set(body) != {'course_id'}:
            raise ValueError('Unexpected fields')
    except (ValueError, UnicodeError):
        send_json(handler, 400, {'error': 'بيانات الطلب غير صحيحة'})
        return

    result = (unenroll_student if remove else enroll_student)(student_id, course_id, db_path)
    if result == 'unenrolled':
        send_json(handler, 200, {'course_id': course_id, 'enrolled': False})
    elif result == 'enrolled':
        send_json(handler, 201, {'course_id': course_id, 'enrolled': True})
    elif result == 'already_enrolled':
        send_json(handler, 409, {'code': result, 'error': 'أنت مسجل في هذا الكورس بالفعل'})
    elif result == 'not_found':
        send_json(handler, 404, {'error': 'الكورس غير موجود'})
    elif result == 'unauthorized':
        send_json(handler, 401, {'error': 'سجّل الدخول أولاً'})
    else:
        send_json(handler, 400, {'error': 'رقم الكورس غير صحيح'})

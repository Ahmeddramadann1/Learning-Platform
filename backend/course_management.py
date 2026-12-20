"""Course enrollment routes. Use the team's validated session and database connection."""
import json
import sqlite3
from urllib.parse import urlsplit


def reply(handler, status, data):
    handler.reply(json.dumps(data, ensure_ascii=False), "application/json", status)


def read_json_body(handler, limit=128000):
    content_type = handler.headers.get("Content-Type", "").split(";")[0].strip().lower()
    if content_type != "application/json":
        raise RequestError(415, "الطلب يجب أن يكون JSON.")
    origin = handler.headers.get("Origin")
    if origin:
        parsed = urlsplit(origin)
        if parsed.scheme not in ("http", "https") or parsed.netloc != handler.headers.get("Host"):
            raise RequestError(403, "مصدر الطلب غير مسموح.")
    try:
        length = int(handler.headers.get("Content-Length", "0"))
        if not 0 < length <= limit:
            raise ValueError
        body = json.loads(handler.rfile.read(length))
        if not isinstance(body, dict):
            raise ValueError
        return body
    except (ValueError, UnicodeError):
        raise RequestError(400, "بيانات الطلب غير صحيحة.")


class RequestError(Exception):
    def __init__(self, status, message):
        self.status = status
        self.message = message


def positive_id(value):
    if type(value) is not int or not 0 < value < 2**63:
        raise RequestError(400, "رقم غير صحيح.")
    return value


def handle_enrollment_request(handler, connect):
    path = urlsplit(handler.path).path
    if path not in {"/api/enrollments", "/api/unenrollments"}:
        return False
    try:
        if handler.command != "POST":
            raise RequestError(405, "طريقة الطلب غير مدعومة.")
        student = handler.get_current_student()
        if not student:
            raise RequestError(401, "سجّل الدخول أولًا.")
        body = read_json_body(handler, limit=4096)
        if set(body) != {"course_id"}:
            raise RequestError(400, "بيانات الكورس غير صحيحة.")
        course_id = positive_id(body["course_id"])
        with connect() as db:
            db.execute("PRAGMA foreign_keys = ON")
            if not db.execute("SELECT 1 FROM students WHERE id=?", (student["id"],)).fetchone():
                raise RequestError(401, "سجّل الدخول أولًا.")
            if not db.execute("SELECT 1 FROM courses WHERE id=?", (course_id,)).fetchone():
                raise RequestError(404, "الكورس غير موجود.")
            if path == "/api/unenrollments":
                db.execute("DELETE FROM enrollments WHERE student_id=? AND course_id=?",
                           (student["id"], course_id))
            else:
                cursor = db.execute("""
                    INSERT INTO enrollments(student_id,course_id) VALUES (?,?)
                    ON CONFLICT(student_id,course_id) DO NOTHING
                """, (student["id"], course_id))
                if cursor.rowcount == 0:
                    raise RequestError(409, "أنت مسجل في هذا الكورس بالفعل.")
        if path == "/api/unenrollments":
            reply(handler, 200, {"course_id": course_id, "enrolled": False})
        else:
            reply(handler, 201, {"course_id": course_id, "enrolled": True})
    except RequestError as err:
        reply(handler, err.status, {"error": err.message,
                                  "code": "already_enrolled" if err.status == 409 else "request_error"})
    except sqlite3.Error:
        reply(handler, 500, {"error": "تعذر الاتصال بقاعدة البيانات."})
    return True


def ensure_course_metadata(db):
    """Extend the existing courses table idempotently, without dropping records."""
    columns = {row[1] for row in db.execute("PRAGMA table_info(courses)")}
    for name, definition in (
        ("description", "TEXT NOT NULL DEFAULT ''"),
        ("category", "TEXT NOT NULL DEFAULT 'uncategorized'"),
        ("level", "TEXT NOT NULL DEFAULT 'unspecified'"),
    ):
        if name not in columns:
            db.execute(f"ALTER TABLE courses ADD COLUMN {name} {definition}")
    # Only fill missing fields for the team's known seed course, preserve existing custom metadata.
    db.execute("""
        UPDATE courses SET
            description=CASE WHEN description='' OR description IS NULL THEN ? ELSE description END,
            category=CASE WHEN category='uncategorized' OR category IS NULL THEN 'programming' ELSE category END,
            level=CASE WHEN level='unspecified' OR level IS NULL THEN 'beginner' ELSE level END
        WHERE title='Introduction to Programming'
    """, ("تعلم أساسيات البرمجة والمتغيرات باستخدام Python.",))

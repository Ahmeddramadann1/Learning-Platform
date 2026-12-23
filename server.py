import json
import os
import time
import secrets
import threading
from html import escape
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

from backend.auth import (
    DB_PATH,
    get_connection,
    register_user,
    login_user,
    change_password,
)


from backend.course_management import handle_enrollment_request, ensure_course_metadata
from backend.assessments import handle_assessment_request


# Session storage
SESSIONS = {}
SESSIONS_LOCK = threading.Lock()
HOSTED = os.environ.get("APP_DEPLOYMENT") == "1" or bool(os.environ.get("RAILWAY_ENVIRONMENT"))
SESSION_SECONDS = 86400
MAX_BODY_BYTES = 128000


# Files that visitors can open without logging in
PUBLIC_FILES = {
    "/login.html",
    "/register.html",
    "/style.css",
    "/courses.css",
    "/lesson.css",
    "/dashboard.css",
    "/profile.css",
    "/profile.js",
    "/lesson-progress.js",
    "/js/course-utils.js",
    "/js/course-store.js",
    "/js/quiz-ui.js",
    "/videos/python-variables-preview.png",
}


def get_favorites(db, student_id):
    rows = db.execute(
        "SELECT c.id, c.title FROM favorites f "
        "JOIN courses c ON c.id = f.course_id "
        "WHERE f.student_id = ? ORDER BY f.added_at DESC, c.id",
        (student_id,)
    )
    return [{"id": cid, "title": title} for cid, title in rows]


class LearningPlatformHandler(SimpleHTTPRequestHandler):
    timeout = 15

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "same-origin")
        if HOSTED:
            self.send_header("Strict-Transport-Security", "max-age=31536000")
        super().end_headers()

    def valid_write_request(self):
        origin = self.headers.get("Origin")
        if origin:
            parsed = urlsplit(origin)
            if parsed.scheme not in ("http", "https") or parsed.netloc != self.headers.get("Host"):
                self.send_error(403, "Cross-origin request not permitted")
                return False
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= MAX_BODY_BYTES:
                raise ValueError
        except ValueError:
            self.send_error(413, "Request body too large or invalid")
            return False
        return True


    def get_current_student(self):
        """Check whether the visitor has a valid login session."""

        cookie = SimpleCookie()
        cookie.load(self.headers.get("Cookie", ""))

        session_cookie = cookie.get("session_id")

        if session_cookie is None:
            return None

        session_id = session_cookie.value

        with SESSIONS_LOCK:
            student = SESSIONS.get(session_id)
            if student and student.get("_expires_at", float("inf")) <= time.time():
                SESSIONS.pop(session_id, None)
                student = None

        return student

    def create_session(self, student):
        """Create a new session for a logged-in student."""

        session_id = secrets.token_urlsafe(32)

        with SESSIONS_LOCK:
            now = time.time()
            for key in list(SESSIONS):
                if SESSIONS[key].get("_expires_at", float("inf")) <= now:
                    del SESSIONS[key]
            SESSIONS[session_id] = dict(student, _expires_at=now + SESSION_SECONDS)

        return (
            "session_id=" + session_id
            + "; HttpOnly; Path=/; SameSite=Lax; Max-Age=86400"
            + ("; Secure" if HOSTED else "")
        )

    def end_session(self):
        """Delete the current session and clear its cookie."""

        cookie = SimpleCookie()
        cookie.load(self.headers.get("Cookie", ""))

        session_cookie = cookie.get("session_id")

        if session_cookie is not None:
            session_id = session_cookie.value

            with SESSIONS_LOCK:
                SESSIONS.pop(session_id, None)

        self.send_response(303)
        self.send_header("Location", "/login.html")
        self.send_header(
            "Set-Cookie",
            "session_id=; HttpOnly; Path=/; SameSite=Lax; Max-Age=0"
            + ("; Secure" if HOSTED else "")
        )
        self.end_headers()

    def redirect_to_login(self):
        self.send_response(303)
        self.send_header("Location", "/login.html")
        self.end_headers()

    def reply(self, content, content_type, status=200):
        body = content.encode("utf-8")

        self.send_response(status)
        self.send_header(
            "Content-Type",
            content_type + "; charset=utf-8"
        )
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def show_dashboard(self, student, courses):
        page = Path("dashboard.html").read_text(encoding="utf-8-sig")
        cards = []
        finished = 0
        lessons = 0

        for course in courses:
            title = escape(course["title"])
            total = course["total_lessons"]
            done = course["completed_lessons"]
            percent = f'{course["progress_percent"]:g}'
            lessons += done
            if total > 0 and done == total:
                finished += 1

            summary = f"{done} of {total} lessons completed" if total else "No lessons yet"
            cards.append(f"""
            <div class="course-card">
                <h3>{title}</h3>
                <p>{summary}</p>
                <div class="progress-bar" role="progressbar"
                     aria-label="{title}" aria-valuenow="{percent}">
                    <div class="progress" style="width: {percent}%;"></div>
                </div>
                <p>{percent}% Completed</p>
                <a href="courses.html">View Courses</a>
            </div>""")

        name = student.get("name") or ""
        page = page.replace("{{TOTAL}}", str(len(courses)))
        page = page.replace("{{FINISHED}}", str(finished))
        page = page.replace("{{LESSONS}}", str(lessons))
        page = page.replace("{{STUDENT}}", ", " + escape(name) if name else "")
        page = page.replace("{{CARDS}}", "".join(cards) or "<p>No courses available.</p>")
        self.reply(page, "text/html")

    @staticmethod
    def note_lesson_id(data):
        value = str(data.get("lesson_id", ""))
        if not (value.isascii() and value.isdigit() and 0 < int(value) < 2**63):
            raise ValueError
        return int(value)

    def read_json(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8")

        try:
            data = json.loads(body)
            return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, ValueError):
            return {}

    def do_GET(self):
        url = urlsplit(self.path)
        path = url.path

        if path == "/health":
            try:
                with get_connection() as db:
                    db.execute("SELECT 1 FROM students LIMIT 1").fetchone()
                self.reply('{"status":"ok"}', "application/json")
            except Exception:
                self.reply('{"status":"unavailable"}', "application/json", 503)
            return

        if handle_assessment_request(self, get_connection):
            return

        if handle_enrollment_request(self, get_connection):
            return

        # Home page
        if path == "/":
            if self.get_current_student():
                self.send_response(303)
                self.send_header("Location", "/courses.html")
                self.end_headers()
            else:
                self.redirect_to_login()
            return

        # Logout
        if path == "/logout":
            self.end_session()
            return

        # Protect pages and data that require login
        if path in {
            "/dashboard.html", "/courses.html", "/lesson.html", "/api/courses",
            "/api/favorites", "/api/my-courses", "/api/lesson-notes", "/materials.html", "/profile.html"
        }:
            student = self.get_current_student()

            if student is None:
                if path.startswith("/api/"):
                    self.reply(
                        json.dumps({"error": "Login required"}),
                        "application/json",
                        401
                    )
                else:
                    self.redirect_to_login()
                return

        if path == "/api/favorites":
            with get_connection() as db:
                favorites = get_favorites(db, student["id"])
            self.reply(json.dumps(favorites), "application/json")
            return

        if path == "/api/lesson-notes":
            lesson_id = parse_qs(url.query).get("lesson_id", [""])[0]

            try:
                lesson_id = self.note_lesson_id({"lesson_id": lesson_id})
            except (ValueError, TypeError):
                self.reply(
                    json.dumps({
                        "success": False,
                        "message": "Invalid lesson ID"
                    }),
                    "application/json",
                    400
                )
                return

            with get_connection() as db:
                row = db.execute(
                    """
                    SELECT note_text
                    FROM lesson_notes
                    WHERE student_id = ? AND lesson_id = ?
                    """,
                    (student["id"], lesson_id)
                ).fetchone()

            note = None

            if row is not None:
                note = {"note_text": row[0]}

            self.reply(
                json.dumps({
                    "success": True,
                    "note": note
                }),
                "application/json"
            )
            return

        # Get courses from the database
        # Use the same progress data for the dashboard and course list.
        if path in {"/api/courses", "/api/my-courses", "/dashboard.html"}:
            with get_connection() as db:
                courses = []
                favorite_ids = {item["id"] for item in get_favorites(db, student["id"])}
                enrolled_ids = {row[0] for row in db.execute(
                    "SELECT course_id FROM enrollments WHERE student_id=?", (student["id"],)
                )}
                completed_ids = {
                    row[0] for row in db.execute(
                        "SELECT lesson_id FROM progress WHERE student_id = ?",
                        (student["id"],)
                    )
                }

                for cid, title, description, category, level in db.execute(
                    "SELECT id, title, description, category, level FROM courses ORDER BY id"
                ):
                    if path == "/api/my-courses" and cid not in enrolled_ids:
                        continue
                    chapters = []

                    for chid, chapter in db.execute(
                        "SELECT id, title FROM chapters "
                        "WHERE course_id=? ORDER BY id",
                        (cid,)
                    ):
                        rows = db.execute(
                            "SELECT id, title FROM lessons "
                            "WHERE chapter_id=? ORDER BY id",
                            (chid,)
                        )

                        chapters.append({
                            "id": chid,
                            "title": chapter,
                            "lessons": [
                                {"id": i, "title": t, "completed": i in completed_ids}
                                for i, t in rows
                            ]
                        })

                    total = 0
                    completed = 0
                    for section in chapters:
                        for lesson in section["lessons"]:
                            total += 1
                            if lesson["id"] in completed_ids:
                                completed += 1

                    percentage = round(100 * completed / total, 2) if total else 0
                    courses.append({
                        "enrolled": cid in enrolled_ids,
                        "is_favorite": cid in favorite_ids,
                        "total_lessons": total,
                        "completed_lessons": completed,
                        "progress_percent": percentage,
                        "id": cid,
                        "title": title,
                        "description": description or "",
                        "category": category or "uncategorized",
                        "level": level or "unspecified",
                        "chapters": chapters
                    })

            if path == "/dashboard.html":
                self.show_dashboard(student, courses)
            else:
                self.reply(json.dumps(courses), "application/json")
            return

        # Open a lesson
        if path == "/lesson.html":
            lesson_id = parse_qs(url.query).get("id", [""])[0]

            with get_connection() as db:
                row = db.execute(
                    "SELECT title, video_url FROM lessons WHERE id=?",
                    (lesson_id,)
                ).fetchone()

                completed = db.execute(
                    "SELECT 1 FROM progress WHERE student_id = ? AND lesson_id = ?",
                    (student["id"], lesson_id)
                ).fetchone() is not None

            if row is None:
                self.send_error(404)
                return

            page = Path("lesson-template.html").read_text(
                encoding="utf-8"
            )

            content = {
                "/videos/python-variables.mp4":
                    '<img src="/videos/python-variables-preview.png" '
                    'style="max-width:100%;height:auto" '
                    'alt="Python variables">',

                "/videos/html.mp4":
                    '<p dir="rtl">اكتب '
                    '<code dir="ltr">&lt;h1&gt;Hello!&lt;/h1&gt;</code> '
                    'في ملف باسم index.html وافتحه في المتصفح لعرض العنوان.</p>',

                "/videos/types.mp4":
                    '<p dir="rtl">العدد 24 عدد صحيح، و1.72 عدد عشري، '
                    'و"Cairo" نص.</p>',
            }.get(row[1], "")

            if row[1] == "/videos/python-variables.mp4" and not Path(
                "videos/python-variables-preview.png"
            ).is_file():
                content = "<p>Lesson preview unavailable.</p>"

            page = page.replace(
                "{{LESSON_TITLE}}", escape(row[0])
            ).replace(
                "{{CONTENT}}", content
            )

            progress_script = (
                '<script src="/lesson-progress.js" '
                f'data-completed="{int(completed)}"></script>'
            )
            page = page.replace("</body>", progress_script + "</body>")
            self.reply(page, "text/html")
            return

        # Open the protected courses page
        if path in {"/courses.html", "/profile.html", "/materials.html"}:
            super().do_GET()
            return

        # Open public files
        if path in PUBLIC_FILES or path == "/courses.js":
            super().do_GET()
            return

        self.send_error(404)

    def do_HEAD(self):
        path = urlsplit(self.path).path

        if path in {"/courses.html", "/dashboard.html", "/materials.html", "/profile.html"}:
            if self.get_current_student() is None:
                self.send_response(401)
                self.end_headers()
                return

            super().do_HEAD()
            return

        if path in PUBLIC_FILES or path == "/courses.js":
            super().do_HEAD()
            return

        self.send_error(404)

    def do_POST(self):
        if HOSTED and not self.valid_write_request():
            return
        path = urlsplit(self.path).path

        if handle_assessment_request(self, get_connection):
            return

        if handle_enrollment_request(self, get_connection):
            return

        # Save or update lesson notes
        if path == "/api/lesson-notes":
            student = self.get_current_student()

            if student is None:
                self.reply(
                    json.dumps({
                        "success": False,
                        "message": "Login required"
                    }),
                    "application/json",
                    401
                )
                return

            data = self.read_json()

            try:
                lesson_id = self.note_lesson_id(data)
                note_text = data.get("note_text", "")

                if not isinstance(note_text, str):
                    raise ValueError

            except (ValueError, TypeError):
                self.reply(
                    json.dumps({
                        "success": False,
                        "message": "Invalid lesson data"
                    }),
                    "application/json",
                    400
                )
                return

            with get_connection() as db:
                lesson = db.execute(
                    "SELECT id FROM lessons WHERE id = ?",
                    (lesson_id,)
                ).fetchone()

                if lesson is None:
                    self.reply(
                        json.dumps({
                            "success": False,
                            "message": "Lesson not found"
                        }),
                        "application/json",
                        404
                    )
                    return

                db.execute(
                    """
                    INSERT INTO lesson_notes
                        (student_id, lesson_id, note_text)
                    VALUES (?, ?, ?)
                    ON CONFLICT(student_id, lesson_id)
                    DO UPDATE SET
                        note_text = excluded.note_text,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (student["id"], lesson_id, note_text)
                )

            self.reply(
                json.dumps({
                    "success": True,
                    "message": "Note saved successfully"
                }),
                "application/json"
            )
            return

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8")
        data = parse_qs(body)

        # Register a new student
        if path == "/register":
            name = data.get("name", [""])[0]
            email = data.get("email", [""])[0]
            password = data.get("password", [""])[0]

            success, message = register_user(
                name, email, password
            )

            if success:
                self.send_response(303)
                self.send_header("Location", "/login.html")
                self.end_headers()
            else:
                self.send_error(400, str(message))

            return

        # Login
        if path == "/login":
            email = data.get("email", [""])[0]
            password = data.get("password", [""])[0]

            success, result = login_user(email, password)

            if success:
                cookie = self.create_session(result)

                self.send_response(303)
                self.send_header("Location", "/courses.html")
                self.send_header("Set-Cookie", cookie)
                self.end_headers()
            else:
                self.send_error(401, str(result))

            return

        # Update only the signed-in student's favorites.
        if path in {"/api/favorites/add", "/api/favorites/remove"}:
            student = self.get_current_student()
            if student is None:
                self.reply(json.dumps({"error": "Login required"}), "application/json", 401)
                return

            course_id = data.get("course_id", [""])[0]
            if not (1 <= len(course_id) <= 19 and course_id.isascii()
                    and course_id.isdigit() and 0 < int(course_id) < 2**63):
                self.reply(json.dumps({"error": "Invalid course ID"}), "application/json", 400)
                return

            course_id = int(course_id)
            with get_connection() as db:
                db.execute("PRAGMA foreign_keys = ON")
                course = db.execute(
                    "SELECT id FROM courses WHERE id = ?", (course_id,)
                ).fetchone()
                if course is None:
                    self.reply(json.dumps({"error": "Course not found"}), "application/json", 404)
                    return

                if path == "/api/favorites/remove":
                    db.execute(
                        "DELETE FROM favorites WHERE student_id = ? AND course_id = ?",
                        (student["id"], course_id)
                    )
                else:
                    db.execute(
                        "INSERT INTO favorites (student_id, course_id) VALUES (?, ?) "
                        "ON CONFLICT(student_id, course_id) DO NOTHING",
                        (student["id"], course_id)
                    )

            self.reply(json.dumps({"success": True, "course_id": course_id}), "application/json")
            return

        # Mark one lesson as complete for the signed-in student.
        if path == "/api/progress/complete":
            student = self.get_current_student()
            if student is None:
                self.reply(json.dumps({"error": "Login required"}), "application/json", 401)
                return

            lesson_id = data.get("lesson_id", [""])[0]
            if not (1 <= len(lesson_id) <= 19 and lesson_id.isascii()
                    and lesson_id.isdigit() and 0 < int(lesson_id) < 2**63):
                self.reply(json.dumps({"error": "Invalid lesson ID"}), "application/json", 400)
                return

            lesson_id = int(lesson_id)
            with get_connection() as db:
                db.execute("PRAGMA foreign_keys = ON")
                lesson = db.execute(
                    "SELECT id FROM lessons WHERE id = ?", (lesson_id,)
                ).fetchone()
                if lesson is None:
                    self.reply(json.dumps({"error": "Lesson not found"}), "application/json", 404)
                    return

                db.execute(
                    "INSERT INTO progress (student_id, lesson_id) VALUES (?, ?) "
                    "ON CONFLICT(student_id, lesson_id) DO NOTHING",
                    (student["id"], lesson_id)
                )

            self.reply(json.dumps({"success": True, "lesson_id": lesson_id}), "application/json")
            return

        # Change password
        if path == "/change-password":
            student = self.get_current_student()

            if student is None:
                self.reply(
                    json.dumps({"success": False, "message": "Login required"}),
                    "application/json",
                    401
                )
                return

            old_password = data.get("old_password", [""])[0]
            new_password = data.get("new_password", [""])[0]
            confirm_password = data.get("confirm_password", [""])[0]

            success, message = change_password(
                student["id"], old_password, new_password, confirm_password
            )

            status = 200 if success else 400
            self.reply(
                json.dumps({"success": success, "message": message}),
                "application/json",
                status
            )
            return


        # Logout
        if path == "/logout":
            self.end_session()
            return

        self.send_error(404, "Page not found")


    def do_DELETE(self):
        if HOSTED and not self.valid_write_request():
            return
        path = urlsplit(self.path).path

        if path != "/api/lesson-notes":
            self.send_error(404, "Page not found")
            return

        student = self.get_current_student()

        if student is None:
            self.reply(
                json.dumps({
                    "success": False,
                    "message": "Login required"
                }),
                "application/json",
                401
            )
            return

        data = self.read_json()

        try:
            lesson_id = self.note_lesson_id(data)
        except (ValueError, TypeError):
            self.reply(
                json.dumps({
                    "success": False,
                    "message": "Invalid lesson ID"
                }),
                "application/json",
                400
            )
            return

        with get_connection() as db:
            db.execute(
                """
                DELETE FROM lesson_notes
                WHERE student_id = ? AND lesson_id = ?
                """,
                (student["id"], lesson_id)
            )

        self.reply(
            json.dumps({
                "success": True,
                "message": "Note deleted successfully"
            }),
            "application/json"
        )


if __name__ == "__main__":
    import os
    import sys
    import webbrowser

    os.chdir(Path(__file__).resolve().parent)
    first_start = not DB_PATH.exists()

    with get_connection() as db:
        db.executescript(
            Path("database/schema.sql").read_text(
                encoding="utf-8-sig"
            )
        )
        ensure_course_metadata(db)

    if first_start and os.environ.get("APP_SEED_DEMO") == "1":
        from database.seed_member4_courses import seed as seed_courses
        from database.seed_member4_quizzes import seed as seed_quiz
        seed_courses()
        seed_quiz()

    if HOSTED:
        # Railway injects PORT and terminates public TLS at its proxy.
        server = ThreadingHTTPServer(("0.0.0.0", int(os.environ["PORT"])), LearningPlatformHandler)
    else:
        try:
            server = ThreadingHTTPServer(("127.0.0.1", 8010), LearningPlatformHandler)
        except OSError:
            server = ThreadingHTTPServer(("127.0.0.1", 0), LearningPlatformHandler)

    address = f"http://{server.server_address[0]}:{server.server_port}/"

    print(address, flush=True)
    print("Keep this window open. Press Ctrl+C to stop.")

    with server:
        if not HOSTED and "--no-browser" not in sys.argv:
            webbrowser.open(address)

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

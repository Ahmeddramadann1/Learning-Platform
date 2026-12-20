
import json
import secrets
import threading
from html import escape
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

from backend.auth import (
    get_connection,
    register_user,
    login_user,
    change_password,
)


# Session storage
SESSIONS = {}
SESSIONS_LOCK = threading.Lock()


# Files that visitors can open without logging in
PUBLIC_FILES = {
    "/login.html",
    "/register.html",
    "/style.css",
    "/courses.css",
    "/lesson.css",
    "/videos/python-variables-preview.png",
}


class LearningPlatformHandler(SimpleHTTPRequestHandler):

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

        return student

    def create_session(self, student):
        """Create a new session for a logged-in student."""

        session_id = secrets.token_urlsafe(32)

        with SESSIONS_LOCK:
            SESSIONS[session_id] = student

        return (
            "session_id=" + session_id
            + "; HttpOnly; Path=/; SameSite=Lax; Max-Age=86400"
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
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path)
        path = url.path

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
        if path in {"/courses.html", "/lesson.html", "/api/courses"}:
            student = self.get_current_student()

            if student is None:
                if path == "/api/courses":
                    self.reply(
                        json.dumps({"error": "Login required"}),
                        "application/json",
                        401
                    )
                else:
                    self.redirect_to_login()
                return

        # Get courses from the database
        if path == "/api/courses":
            with get_connection() as db:
                courses = []

                for cid, title in db.execute(
                    "SELECT id, title FROM courses ORDER BY id"
                ):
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
                                {"id": i, "title": t}
                                for i, t in rows
                            ]
                        })

                    courses.append({
                        "id": cid,
                        "title": title,
                        "chapters": chapters
                    })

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

            page = page.replace(
                "{{LESSON_TITLE}}", escape(row[0])
            ).replace(
                "{{CONTENT}}", content
            )

            self.reply(page, "text/html")
            return

        # Open the protected courses page
        if path == "/courses.html":
            super().do_GET()
            return

        # Open public files
        if path in PUBLIC_FILES or path == "/courses.js":
            super().do_GET()
            return

        self.send_error(404)

    def do_HEAD(self):
        path = urlsplit(self.path).path

        if path == "/courses.html":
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
        path = urlsplit(self.path).path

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

        # Logout
        if path == "/logout":
            self.end_session()
            return

        # Protect pages and data that require login
        if path in {"/courses.html", "/lesson.html", "/api/courses"}:
            student = self.get_current_student()

            if student is None:
                if path == "/api/courses":
                    self.reply(
                        json.dumps({"error": "Login required"}),
                        "application/json",
                        401
                    )
                else:
                    self.redirect_to_login()
                return

        # Get courses from the database
        if path == "/api/courses":
            with get_connection() as db:
                courses = []

                for cid, title in db.execute(
                    "SELECT id, title FROM courses ORDER BY id"
                ):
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
                                {"id": i, "title": t}
                                for i, t in rows
                            ]
                        })

                    courses.append({
                        "id": cid,
                        "title": title,
                        "chapters": chapters
                    })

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

            page = page.replace(
                "{{LESSON_TITLE}}", escape(row[0])
            ).replace(
                "{{CONTENT}}", content
            )

            self.reply(page, "text/html")
            return

        # Open the protected courses page
        if path == "/courses.html":
            super().do_GET()
            return

        # Open public files
        if path in PUBLIC_FILES or path == "/courses.js":
            super().do_GET()
            return

        self.send_error(404)

    def do_HEAD(self):
        path = urlsplit(self.path).path

        if path == "/courses.html":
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
        path = urlsplit(self.path).path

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


if __name__ == "__main__":
    import os
    import sys
    import webbrowser

    os.chdir(Path(__file__).resolve().parent)

    with get_connection() as db:
        db.executescript(
            Path("database/schema.sql").read_text(
                encoding="utf-8-sig"
            )
        )

    try:
        server = ThreadingHTTPServer(
            ("127.0.0.1", 8010),
            LearningPlatformHandler
        )
    except OSError:
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            LearningPlatformHandler
        )

    address = f"http://127.0.0.1:{server.server_port}/"

    print(address, flush=True)
    print("Keep this window open. Press Ctrl+C to stop.")

    with server:
        if "--no-browser" not in sys.argv:
            webbrowser.open(address)

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            passnotepad .
import json
import secrets
import threading
from html import escape
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

from backend.auth import (
    get_connection,
    register_user,
    login_user,
    change_password
)


# Session storage
SESSIONS = {}
SESSIONS_LOCK = threading.Lock()


# Files that visitors can open without logging in
PUBLIC_FILES = {
    "/login.html",
    "/register.html",
    "/style.css",
    "/courses.css",
    "/lesson.css",
    "/videos/python-variables-preview.png",
}


class LearningPlatformHandler(SimpleHTTPRequestHandler):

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

        return student

    def create_session(self, student):
        """Create a new session for a logged-in student."""

        session_id = secrets.token_urlsafe(32)

        with SESSIONS_LOCK:
            SESSIONS[session_id] = student

        return (
            "session_id=" + session_id
            + "; HttpOnly; Path=/; SameSite=Lax; Max-Age=86400"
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
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8")

        try:
            return json.loads(body)
        except (json.JSONDecodeError, ValueError):
            return {}

    def do_GET(self):
        url = urlsplit(self.path)
        path = url.path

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
            "/courses.html",
            "/lesson.html",
            "/api/courses",
            "/api/lesson-notes"
        }:
            student = self.get_current_student()

            if student is None:
                if path.startswith("/api/"):
                    self.reply(
                        json.dumps({
                            "success": False,
                            "message": "Login required"
                        }),
                        "application/json",
                        401
                    )
                else:
                    self.redirect_to_login()
                return

        # Get lesson notes
        if path == "/api/lesson-notes":
            lesson_id = parse_qs(url.query).get("lesson_id", [""])[0]

            try:
                lesson_id = int(lesson_id)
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
        if path == "/api/courses":
            with get_connection() as db:
                courses = []

                for cid, title in db.execute(
                    "SELECT id, title FROM courses ORDER BY id"
                ):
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
                                {"id": i, "title": t}
                                for i, t in rows
                            ]
                        })

                    courses.append({
                        "id": cid,
                        "title": title,
                        "chapters": chapters
                    })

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

            page = page.replace(
                "{{LESSON_TITLE}}", escape(row[0])
            ).replace(
                "{{CONTENT}}", content
            )

            self.reply(page, "text/html")
            return

        # Open the protected courses page
        if path == "/courses.html":
            super().do_GET()
            return

        # Open public files
        if path in PUBLIC_FILES or path == "/courses.js":
            super().do_GET()
            return

        self.send_error(404)

    def do_POST(self):
        path = urlsplit(self.path).path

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
                lesson_id = int(data.get("lesson_id"))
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

        # Change password
        if path == "/change-password":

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

            old_password = data.get("old_password", [""])[0]
            new_password = data.get("new_password", [""])[0]
            confirm_password = data.get("confirm_password", [""])[0]

            success, message = change_password(
                student["id"],
                old_password,
                new_password,
                confirm_password
            )

            status = 200 if success else 400

            self.reply(
                json.dumps({
                    "success": success,
                    "message": message
                }),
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
            lesson_id = int(data.get("lesson_id"))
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

    with get_connection() as db:
        db.executescript(
            Path("database/schema.sql").read_text(
                encoding="utf-8-sig"
            )
        )

    try:
        server = ThreadingHTTPServer(
            ("127.0.0.1", 8010),
            LearningPlatformHandler
        )
    except OSError:
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            LearningPlatformHandler
        )

    address = f"http://127.0.0.1:{server.server_port}/"

    print(address, flush=True)
    print("Keep this window open. Press Ctrl+C to stop.")

    with server:
        if "--no-browser" not in sys.argv:
            webbrowser.open(address)

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


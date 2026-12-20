"""Independent local demo (mock roles/identity). Do not deploy this server."""
import argparse
import json
import sqlite3
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from backend.courses import handle_courses_request, connect
from backend.assessments import handle_assessment_request, create_quiz, ApiError
from database.migrate_assessments import migrate

ROOT = Path(__file__).resolve().parent
DEMO_DB = ROOT / 'demo' / 'preview-plus.db'

def seed_demo(db_path):
    with closing(sqlite3.connect(db_path)) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, password_hash TEXT);
            CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, title TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS chapters (id INTEGER PRIMARY KEY, course_id INTEGER REFERENCES courses(id), title TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS lessons (id INTEGER PRIMARY KEY, chapter_id INTEGER REFERENCES chapters(id), title TEXT NOT NULL, video_url TEXT);
        """)
        db.executemany('INSERT OR IGNORE INTO students VALUES (?, ?, ?, ?)', [
            (1, 'Demo Student One', 'one@example.invalid', '!disabled-demo-login'),
            (2, 'Demo Student Two', 'two@example.invalid', '!disabled-demo-login')])
        db.commit()
    migrate(db_path)
    catalog = json.loads((ROOT/'demo/catalog.json').read_text(encoding='utf-8'))
    with closing(connect(db_path,'rw')) as db:
        with db:
            # Demo-only progress table, never part of the shared migration.
            db.execute('''CREATE TABLE IF NOT EXISTS demo_lesson_completion(
                student_id INTEGER NOT NULL REFERENCES students(id),
                lesson_id INTEGER NOT NULL REFERENCES lessons(id),
                PRIMARY KEY(student_id,lesson_id)
            )''')
            for c in catalog['courses']:
                db.execute('INSERT OR IGNORE INTO courses(id,title,description,category,level) VALUES (?,?,?,?,?)',
                           (c['id'],c['title'],c['description'],c['category'],c['level']))
                for ch in c['chapters']:
                    db.execute('INSERT OR IGNORE INTO chapters(id,course_id,title) VALUES (?,?,?)',
                               (ch['id'],c['id'],ch['title']))
                    for l in ch['lessons']:
                        db.execute('INSERT OR IGNORE INTO lessons(id,chapter_id,title,video_url) VALUES (?,?,?,NULL)',
                                   (l['id'],ch['id'],l['title']))
    for quiz in catalog['quizzes']:
        try:
            create_quiz(db_path,quiz)
        except ApiError as err:
            if err.status != 409:
                raise

def demo_progress(db_path):
    def reader(student_id):
        with closing(connect(db_path)) as db:
            return [r[0] for r in db.execute('SELECT lesson_id FROM demo_lesson_completion WHERE student_id=?',(student_id,))]
    def writer(student_id,lesson_id):
        with closing(connect(db_path,'rw')) as db:
            with db:
                db.execute('BEGIN IMMEDIATE')
                # Check enrollment again inside the transaction.
                if not db.execute('''SELECT 1 FROM lessons l JOIN chapters ch ON ch.id=l.chapter_id
                    JOIN enrollments e ON e.course_id=ch.course_id WHERE l.id=? AND e.student_id=?''',
                    (lesson_id,student_id)).fetchone():
                    raise ApiError(403,'سجّل في الكورس أولًا.')
                db.execute('INSERT OR IGNORE INTO demo_lesson_completion VALUES (?,?)',(student_id,lesson_id))
    return reader,writer

def run(db_path,port,student_id,admin):
    reader,writer=demo_progress(db_path)
    class PreviewHandler(BaseHTTPRequestHandler):
        def api(self):
            return (handle_courses_request(self,db_path,student_id=student_id)
                    or handle_assessment_request(self,db_path,student_id=student_id,is_quiz_admin=admin,
                                                 progress_reader=reader,progress_writer=writer))
        def do_GET(self):
            if self.api(): return
            path=urlsplit(self.path).path
            files={
                '/':('courses.html','text/html'),'/courses.html':('courses.html','text/html'),
                '/style.css':('style.css','text/css'),'/courses.js':('courses.js','text/javascript'),
                '/js/course-utils.js':('js/course-utils.js','text/javascript'),
                '/js/course-store.js':('js/course-store.js','text/javascript'),
                '/js/quiz-ui.js':('js/quiz-ui.js','text/javascript'),
                '/lesson.html':('demo/lesson.html','text/html'),
                '/demo/lesson.html':('demo/lesson.html','text/html'),
                '/demo/lesson.js':('demo/lesson.js','text/javascript'),
                '/lesson.js':('demo/lesson.js','text/javascript')
            }
            if path not in files:
                self.send_error(404);return
            filename,ctype=files[path]
            body=(ROOT/filename).read_bytes()
            if filename=='courses.html':
                body=body.replace(b'<body class="courses-page">',b'<body class="courses-page" data-preview="true">')
            self.send_response(200)
            self.send_header('Content-Type',ctype+'; charset=utf-8')
            self.send_header('Content-Length',str(len(body)))
            self.end_headers();self.wfile.write(body)
        def do_POST(self):
            if not self.api(): self.send_error(404)
    with ThreadingHTTPServer(('127.0.0.1',port),PreviewHandler) as server:
        print(f'DEMO ONLY | Student {student_id} | quiz author={admin} | http://127.0.0.1:{port}/courses.html',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8000)
    parser.add_argument('--student',type=int,choices=[1,2],default=1)
    parser.add_argument('--student-only',action='store_true',help='Hide authoring and reject create requests')
    args=parser.parse_args()
    seed_demo(DEMO_DB)
    run(DEMO_DB,args.port,args.student,not args.student_only)

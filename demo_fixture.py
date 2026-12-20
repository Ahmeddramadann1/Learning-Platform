"""Demo data fixture for tests and the independent preview only."""
import sqlite3
from contextlib import closing
from database.migrate_courses import migrate

def seed_demo(db_path):
    with closing(sqlite3.connect(db_path)) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, password_hash TEXT);
            CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, title TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS chapters (id INTEGER PRIMARY KEY, course_id INTEGER REFERENCES courses(id), title TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS lessons (id INTEGER PRIMARY KEY, chapter_id INTEGER REFERENCES chapters(id), title TEXT NOT NULL, video_url TEXT);
        """)
        # These are mock accounts, NOT real login credentials.
        db.executemany('INSERT OR IGNORE INTO students VALUES (?, ?, ?, ?)', [
            (1, 'Demo Student One', 'one@example.invalid', '!disabled-demo-login'),
            (2, 'Demo Student Two', 'two@example.invalid', '!disabled-demo-login')])
        db.executemany('INSERT OR IGNORE INTO courses VALUES (?, ?)', [
            (1, 'مقدمة في البرمجة'), (2, 'تصميم المواقع HTML و CSS'), (3, 'تحليل البيانات')])
        db.executemany('INSERT OR IGNORE INTO chapters VALUES (?, ?, ?)', [
            (1, 1, 'أساسيات بايثون'), (2, 2, 'أساسيات HTML'), (3, 3, 'مقدمة في تحليل البيانات')])
        db.executemany('INSERT OR IGNORE INTO lessons VALUES (?, ?, ?, ?)', [
            (1, 1, 'المتغيرات في بايثون', None),
            (2, 2, 'إنشاء أول صفحة ويب', None), (3, 3, 'أنواع البيانات', None)])
        db.commit()
    migrate(db_path)
    with closing(sqlite3.connect(db_path)) as db:
        db.executemany('UPDATE courses SET category=?, level=? WHERE id=?', [
            ('programming', 'beginner', 1), ('web', 'beginner', 2), ('data', 'intermediate', 3)])
        db.commit()


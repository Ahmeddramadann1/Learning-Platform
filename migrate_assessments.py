"""Add quizzes, questions and attempts without changing the team's progress table."""
import argparse
from contextlib import closing
from backend.courses import connect
from database.migrate_courses import migrate as migrate_courses

def migrate(db_path):
    migrate_courses(db_path)
    with closing(connect(db_path, 'rw')) as db:
        with db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('''
                CREATE TABLE IF NOT EXISTS quizzes (
                    id INTEGER PRIMARY KEY,
                    chapter_id INTEGER NOT NULL UNIQUE REFERENCES chapters(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            db.execute('''
                CREATE TABLE IF NOT EXISTS quiz_questions (
                    id INTEGER PRIMARY KEY,
                    quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
                    position INTEGER NOT NULL,
                    question_text TEXT NOT NULL,
                    options_json TEXT NOT NULL,
                    correct_index INTEGER NOT NULL CHECK(correct_index >= 0),
                    points INTEGER NOT NULL CHECK(points BETWEEN 1 AND 100),
                    UNIQUE(quiz_id, position)
                )
            ''')
            db.execute('''
                CREATE TABLE IF NOT EXISTS quiz_attempts (
                    id INTEGER PRIMARY KEY,
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
                    score INTEGER NOT NULL CHECK(score >= 0),
                    max_score INTEGER NOT NULL CHECK(max_score > 0 AND score <= max_score),
                    correct_count INTEGER NOT NULL CHECK(correct_count >= 0),
                    question_count INTEGER NOT NULL CHECK(question_count > 0 AND correct_count <= question_count),
                    answers_json TEXT NOT NULL,
                    submitted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            db.execute('CREATE INDEX IF NOT EXISTS idx_quiz_attempts_student ON quiz_attempts(student_id, quiz_id)')
            # Detect incompatible pre-existing tables rather than silently using them.
            required = {
                'quizzes': {'id','chapter_id','title','created_at'},
                'quiz_questions': {'id','quiz_id','position','question_text','options_json','correct_index','points'},
                'quiz_attempts': {'id','student_id','quiz_id','score','max_score','correct_count','question_count','answers_json','submitted_at'},
            }
            for name, expected in required.items():
                fields = {r[1] for r in db.execute(f'PRAGMA table_info({name})')}
                if not expected.issubset(fields):
                    raise RuntimeError(f'Existing {name} schema is incompatible. Coordinate with database owner.')
            # SQLite uses the unique index on chapter_id to prevent duplicate quizzes.
            unique_chapter = False
            for idx in db.execute('PRAGMA index_list(quizzes)'):
                if idx[2] and not idx[4]:
                    cols = [r[2] for r in db.execute('SELECT * FROM pragma_index_info(?)', (idx[1],))]
                    unique_chapter = unique_chapter or cols == ['chapter_id']
            if not unique_chapter:
                raise RuntimeError('quizzes.chapter_id needs a UNIQUE constraint')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database')
    args = parser.parse_args()
    migrate(args.database)
    print('Course and assessment migrations completed.')

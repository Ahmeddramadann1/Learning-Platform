"""Add Phase 2 course metadata and enrollment without replacing Phase 1 data."""
import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

def migrate(db_path):
    uri = Path(db_path).resolve().as_uri() + '?mode=rw'
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute('PRAGMA foreign_keys = ON')
        try:
            db.execute('BEGIN IMMEDIATE')
            for table in ('students', 'courses', 'chapters', 'lessons'):
                if not db.execute(
                    'SELECT 1 FROM sqlite_master WHERE type=? AND name=?',
                    ('table', table)
                ).fetchone():
                    raise RuntimeError(f'Missing Phase 1 table: {table}')
            columns = {row[1] for row in db.execute('PRAGMA table_info(courses)')}
            if 'description' not in columns:
                db.execute("ALTER TABLE courses ADD COLUMN description TEXT NOT NULL DEFAULT ''")
            if 'category' not in columns:
                db.execute("ALTER TABLE courses ADD COLUMN category TEXT NOT NULL DEFAULT 'uncategorized'")
            if 'level' not in columns:
                db.execute("ALTER TABLE courses ADD COLUMN level TEXT NOT NULL DEFAULT 'unspecified'")
            db.execute('''
                CREATE TABLE IF NOT EXISTS enrollments (
                    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
                    enrolled_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (student_id, course_id)
                )
            ''')
            # Check the enrollment ID pair is actually protected by a unique constraint.
            fields = db.execute('PRAGMA table_info(enrollments)').fetchall()
            pk = [row[1] for row in sorted((r for r in fields if r[5]), key=lambda r: r[5])]
            if pk != ['student_id', 'course_id'] or 'enrolled_at' not in {r[1] for r in fields}:
                raise RuntimeError('Existing enrollments table differs from the agreed schema; coordinate with the DB owner.')
            db.commit()
        except Exception:
            db.rollback()
            raise

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database', help='Existing Phase 1 SQLite database path')
    args = parser.parse_args()
    migrate(args.database)
    print('Courses migration completed successfully.')

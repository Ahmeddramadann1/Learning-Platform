"""Optional local demo data. Do not run against the team's production database."""
import argparse
from pathlib import Path
from backend.auth import get_connection
from backend.course_management import ensure_course_metadata


def seed():
    samples = [
        ("Web Design - HTML and CSS", "تعلم أساسيات هيكل صفحات الويب.", "web", "beginner",
         "HTML Basics", "Your first HTML page", "/videos/html.mp4"),
        ("Data Analysis Basics", "تعرف على أنواع البيانات المختلفة.", "data", "intermediate",
         "Data Types", "Introduction to data types", "/videos/types.mp4"),
    ]
    with get_connection() as db:
        db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8-sig"))
        ensure_course_metadata(db)
        for title, desc, cat, level, chapter, lesson, video in samples:
            row = db.execute("SELECT id FROM courses WHERE title=?", (title,)).fetchone()
            cid = row[0] if row else db.execute(
                "INSERT INTO courses(title,description,category,level) VALUES(?,?,?,?)",
                (title, desc, cat, level)).lastrowid
            row = db.execute("SELECT id FROM chapters WHERE course_id=? AND title=?", (cid, chapter)).fetchone()
            chid = row[0] if row else db.execute(
                "INSERT INTO chapters(course_id,title) VALUES(?,?)", (cid, chapter)).lastrowid
            if not db.execute("SELECT 1 FROM lessons WHERE chapter_id=? AND title=?", (chid, lesson)).fetchone():
                db.execute("INSERT INTO lessons(chapter_id,title,video_url) VALUES(?,?,?)", (chid, lesson, video))
    print("Optional demo course metadata and lessons ready.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", required=True, help="Confirm this is a local demo DB")
    parser.parse_args()
    seed()

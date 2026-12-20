"""Optionally add a quiz to the team's existing Python Basics chapter."""
import argparse
from pathlib import Path

from backend.auth import get_connection
from backend.assessments import create_quiz


def seed():
    with get_connection() as db:
        db.executescript(Path("database/schema.sql").read_text(encoding="utf-8-sig"))
        db.execute("BEGIN IMMEDIATE")
        chapter = db.execute("""
            SELECT ch.id FROM chapters ch JOIN courses c ON c.id=ch.course_id
            WHERE c.title='Introduction to Programming' AND ch.title='Python Basics'
        """).fetchone()
        if not chapter:
            raise RuntimeError("Python Basics chapter is missing.")
        if db.execute("SELECT 1 FROM quizzes WHERE chapter_id=?", (chapter[0],)).fetchone():
            print("Existing quiz preserved.")
            return
        create_quiz(db, {"chapter_id":chapter[0], "title":"Python Variables Assessment",
                        "questions":[
            {"text":"أي اسم متغير صحيح في Python؟","options":["2name","student_name","student-name"],"correct_index":1,"points":5},
            {"text":"ما ناتج print(x) بعد x = 10؟","options":["10","x","0"],"correct_index":0,"points":5}
        ]})
        print("Sample assessment created.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", required=True)
    parser.parse_args()
    seed()

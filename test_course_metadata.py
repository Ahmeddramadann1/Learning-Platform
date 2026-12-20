import sqlite3
import unittest
from contextlib import closing
from backend.course_management import ensure_course_metadata
import test_progress


class MetadataTests(unittest.TestCase):
    def test_migrate_existing_course_without_destroying_content(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE courses(id INTEGER PRIMARY KEY,title TEXT NOT NULL)")
            db.execute("INSERT INTO courses VALUES(42,'Existing course')")
            ensure_course_metadata(db)
            ensure_course_metadata(db)
            self.assertEqual(db.execute("SELECT * FROM courses WHERE id=42").fetchone(),
                             (42, "Existing course", "", "uncategorized", "unspecified"))
            db.execute("UPDATE courses SET description='Keep me',category='web',level='advanced' WHERE id=42")
            ensure_course_metadata(db)
            self.assertEqual(db.execute("SELECT description,category,level FROM courses WHERE id=42").fetchone(),
                             ("Keep me", "web", "advanced"))

    def test_api_returns_metadata_and_preserves_existing_properties(self):
        helper = test_progress.TestProgress()
        self.addCleanup(helper.doCleanups)
        helper.setUp()
        with closing(helper.connect()) as db, db:
            db.execute("UPDATE courses SET description=?,category=?,level=? WHERE id=?",
                       ("Web description","web","beginner",helper.course))
        course=helper.course_data()
        self.assertEqual((course["description"],course["category"],course["level"]),("Web description","web","beginner"))
        self.assertIn("is_favorite", course)
        self.assertIn("progress_percent", course)
        self.assertIn("enrolled", course)

if __name__ == "__main__":
    unittest.main()

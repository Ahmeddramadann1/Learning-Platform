PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT 'uncategorized',
    level TEXT NOT NULL DEFAULT 'unspecified'
);

CREATE TABLE IF NOT EXISTS chapters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    FOREIGN KEY (course_id) REFERENCES courses(id)
);

CREATE TABLE IF NOT EXISTS lessons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chapter_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    video_url TEXT ,
    FOREIGN KEY (chapter_id) REFERENCES chapters(id)
);

CREATE TABLE IF NOT EXISTS progress (
    student_id INTEGER NOT NULL,
    lesson_id INTEGER NOT NULL,
    completed_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (student_id, lesson_id),

    FOREIGN KEY (student_id) REFERENCES students(id)
        ON DELETE CASCADE,

    FOREIGN KEY (lesson_id) REFERENCES lessons(id)
        ON DELETE CASCADE );
CREATE TABLE IF NOT EXISTS lesson_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    lesson_id INTEGER NOT NULL,
    note_text TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (student_id, lesson_id),
    FOREIGN KEY (student_id)
        REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (lesson_id)
        REFERENCES lessons(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS favorites (
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    added_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (student_id, course_id),

    FOREIGN KEY (student_id) REFERENCES students(id)
        ON DELETE CASCADE,

    FOREIGN KEY (course_id) REFERENCES courses(id)
        ON DELETE CASCADE
);


CREATE TABLE IF NOT EXISTS enrollments (
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    enrolled_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(student_id, course_id)
);


CREATE TABLE IF NOT EXISTS quizzes (
    id INTEGER PRIMARY KEY,
    chapter_id INTEGER NOT NULL UNIQUE REFERENCES chapters(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS quiz_questions (
    id INTEGER PRIMARY KEY,
    quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    question_text TEXT NOT NULL,
    options_json TEXT NOT NULL,
    correct_index INTEGER NOT NULL CHECK(correct_index >= 0),
    points INTEGER NOT NULL CHECK(points BETWEEN 1 AND 100),
    UNIQUE(quiz_id, position)
);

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
);
CREATE INDEX IF NOT EXISTS idx_quiz_attempts_student ON quiz_attempts(student_id, quiz_id);

BEGIN;

INSERT INTO courses (title)
SELECT 'Introduction to Programming'
WHERE NOT EXISTS (
    SELECT 1 FROM courses WHERE title = 'Introduction to Programming'
);

INSERT INTO chapters (course_id, title)
SELECT courses.id, 'Python Basics'
FROM courses
WHERE courses.title = 'Introduction to Programming'
  AND NOT EXISTS (
      SELECT 1 FROM chapters
      WHERE course_id = courses.id AND title = 'Python Basics'
  );

INSERT INTO lessons (chapter_id, title, video_url)
SELECT chapters.id, 'Variables in Python', '/videos/python-variables.mp4'
FROM chapters
JOIN courses ON courses.id = chapters.course_id
WHERE courses.title = 'Introduction to Programming'
  AND chapters.title = 'Python Basics'
  AND NOT EXISTS (
      SELECT 1 FROM lessons
      WHERE chapter_id = chapters.id AND title = 'Variables in Python'
  );

UPDATE lessons
SET video_url = '/videos/python-variables.mp4'
WHERE title = 'Variables in Python'
  AND (video_url IS NULL OR video_url = '')
  AND chapter_id IN (
      SELECT chapters.id
      FROM chapters
      JOIN courses ON courses.id = chapters.course_id
      WHERE courses.title = 'Introduction to Programming'
        AND chapters.title = 'Python Basics'
  );

COMMIT;

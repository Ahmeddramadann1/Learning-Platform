# Class Diagram

```mermaid
classDiagram
    class Student {
        int id
        string name
        string email
        string password_hash
    }

    class Course {
        int id
        string title
        string description
        string category
        string level
    }

    class Chapter {
        int id
        int course_id
        string title
    }

    class Lesson {
        int id
        int chapter_id
        string title
        string video_url
    }

    class Progress {
        int student_id
        int lesson_id
        datetime completed_at
    }

    class Favorite {
        int student_id
        int course_id
        datetime added_at
    }

    class LessonNote {
        int id
        int student_id
        int lesson_id
        string note_text
        datetime created_at
        datetime updated_at
    }

    class Enrollment {
        int student_id
        int course_id
        datetime enrolled_at
    }

    class Quiz {
        int id
        int chapter_id
        string title
        datetime created_at
    }

    class QuizQuestion {
        int id
        int quiz_id
        int position
        string question_text
        string options_json
        int correct_index
        int points
    }

    class QuizAttempt {
        int id
        int student_id
        int quiz_id
        int score
        int max_score
        int correct_count
        int question_count
        string answers_json
        datetime submitted_at
    }

    Course "1" -- "0..*" Chapter
    Chapter "1" -- "0..*" Lesson
    Student "1" -- "0..*" Progress
    Lesson "1" -- "0..*" Progress
    Student "1" -- "0..*" Favorite
    Course "1" -- "0..*" Favorite
    Student "1" -- "0..*" LessonNote
    Lesson "1" -- "0..*" LessonNote
    Student "1" -- "0..*" Enrollment
    Course "1" -- "0..*" Enrollment
    Chapter "1" -- "0..1" Quiz
    Quiz "1" -- "1..20" QuizQuestion
    Student "1" -- "0..*" QuizAttempt
    Quiz "1" -- "0..*" QuizAttempt
```

## Member 4 — Phase 2

This conceptual domain/class diagram maps to the SQLite tables, not Python ORM classes. The implementation uses standard-library Python functions.

- `Enrollment` uses the composite key `(student_id, course_id)` to prevent duplicate registrations.
- `Quiz.chapter_id` is unique; a quiz contains 1–20 questions under the API validation rules.
- Each answer has a weighted point value. `QuizAttempt` stores a student's submitted choices, earned score and maximum score.
- The quiz author permission belongs to server configuration rather than a database role.
- Removing an enrollment does not delete the student's progress, favorites, or assessment history.

Code mapping: `backend/course_management.py`, `backend/assessments.py`, `database/schema.sql`, `js/course-store.js`, `js/quiz-ui.js`.

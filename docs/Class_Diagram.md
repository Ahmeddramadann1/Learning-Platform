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

    Course "1" -- "0..*" Chapter
    Chapter "1" -- "0..*" Lesson
    Student "1" -- "0..*" Progress
    Lesson "1" -- "0..*" Progress
    Student "1" -- "0..*" Favorite
    Course "1" -- "0..*" Favorite
    Student "1" -- "0..*" LessonNote
    Lesson "1" -- "0..*" LessonNote
```

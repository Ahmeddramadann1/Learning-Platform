# Member 4 — Courses Management and Assessments (Phase 2)
Owner: Ramadan Ashraf. Parent issue: #21.

## Scope
Implemented course enrollment and duplicate prevention, My Courses, cancellation, category/level filtering, combined search, name sorting, responsive course UI, chapter quiz authoring, access checks, weighted grading and student results. The implementation uses the existing authentication session, SQLite connection, progress, favorites and actual lesson links. It does not replace the other members' pages.

## Run the integrated team project (Windows / VS Code)
From the repository root:

```powershell
python server.py --no-browser
```

Open the address printed in the terminal (normally http://127.0.0.1:8010/). Register/login with a student account and open Courses. The server creates missing Member 4 tables and adds missing course metadata without dropping existing data. The team database is `database/learning.db` and must not be committed. Back up shared data before schema updates.

Optional **local demo database only**: stop the server and run:
```powershell
python -m database.seed_member4_courses --demo
python -m database.seed_member4_quizzes --demo
python server.py --no-browser
```
The first command adds sample courses; the second creates one sample Python Basics quiz if that chapter has no quiz. Existing records and quizzes are preserved. Some lesson videos may still depend on Member 5's media files.

### Authoring permission
The team has no admin-role table yet. An authenticated student ID may be explicitly authorized on the **server** by the operator. Do not give every student this capability. To find the ID of your own local registered demo account, inspect the local students table (no password hashes are needed):

```powershell
python -c "import sqlite3; c=sqlite3.connect('database/learning.db'); print(c.execute('SELECT id,name,email FROM students').fetchall()); c.close()"
```

Stop the server, set the actual ID (replace 1 if necessary), and restart it in the same terminal:
```powershell
$env:LEARNING_QUIZ_AUTHOR_IDS="1"
python server.py --no-browser
```

Sign in with that account. The Create Quiz tab appears. Multiple allowed IDs may be comma-separated. Remove the variable to deny authoring by default:
```powershell
Remove-Item Env:LEARNING_QUIZ_AUTHOR_IDS
```
Restart the server after changing permission. Coordinate the role model with the authentication owner before real deployment.

### Offline preview
Open `courses.html` directly in the browser to exercise sample courses, enrollments, demo quiz authoring and grading. Local storage and fixture answer keys are for demonstration only. Use the integrated server for real accounts and server-side scores. The server does not serve the offline fixture.

## Acceptance demo
1. Register/sign in and enroll in a course; re-load and check My Courses.
2. Try a duplicate enrollment (button disabled; API returns 409).
3. Combine a search term, category and level; change sort order and clear filters.
4. Enroll in a chapter with a published quiz. Before completing all lessons the quiz is locked; complete each lesson to unlock it.
5. Answer the MCQ quiz, submit, inspect score and retry. Check My Results, best score and recent attempts.
6. Cancel enrollment; progress, favorites and quiz attempts stay saved; re-enroll.
7. Use another student account; enrollment, progress and attempts remain independent. A non-author cannot create a quiz.

Design decisions for team review: one published quiz per chapter, 1–20 questions, 1–100 points per question, 60% pass threshold, repeat attempts allowed, no editing/deleting published assessments in this phase. These choices can be revised with team agreement.

## Technical handoff
| Method | Path | Input or purpose |
|---|---|---|
| GET | /api/courses | Catalog with metadata, enrolled, progress, favorites and actual lesson IDs |
| POST | /api/enrollments | JSON `course_id`; duplicate 409 |
| GET | /api/my-courses | Enrolled courses for current session |
| POST | /api/unenrollments | JSON `course_id`; removes only the student's enrollment |
| GET | /api/learning-state | Completed lessons, quiz summaries, attempts, author permission |
| POST | /api/quizzes | JSON `chapter_id`, `title`, `questions` (`text`, `options`, `correct_index`, `points`) |
| GET | /api/quiz?id=... | Student questions without correct-answer keys |
| POST | /api/quiz-attempts | JSON `quiz_id`, `answers` object keyed by question ID |
| POST | /api/progress/complete | Existing team route; form `lesson_id` |
| POST | /api/favorites/add or remove | Existing team route; form `course_id` |

The actual lesson link is `lesson.html?id=<lesson_id>`. Main Member 4 files: `courses.html`, `courses.js`, `style.css`, `js/course-store.js`, `js/course-utils.js`, `js/quiz-ui.js`, `backend/course_management.py`, `backend/assessments.py` and `database/schema.sql`. The shared `server.py` dispatches the routes.

## Tests
```powershell
python -m unittest discover -v
node test_course_ui.js
node tests/test_courses.js
node tests/test_ui.js
```
Main snapshot `6c28dcd` verified on 23 December 2026: 37 Python tests and three canonical JS scripts passed; two legacy root scripts failed due to relative paths. With separate locally prepared Member 4 closeout fixes (tracked by [#41](https://github.com/Ahmeddramadann1/Learning-Platform/issues/41), not included in this docs branch): 42 Python tests (37 existing + 5 real authenticated server integration tests) and three canonical JavaScript test scripts passed. The two root-compatible JS entry points also passed. These checks include account isolation, enroll/cancel, quiz author restrictions, chapter gating, invalid submissions, weighted scores, persistence and answer privacy. The JavaScript UI test uses a simulated DOM; visual layout, real browser interactions and deployment remain to be reviewed by the team. Node is necessary only for JS tests, not the application.

See [Product Backlog](Product-Backlog.md), [Milestones](Milestones.md), [Project Board](GitHub-Project-Board.md), [Scrum Notes](Scrum-Meeting-Notes.md), [Use Case Diagram](../Use_Case_Diagram.md) and [Class Diagram](../Class_Diagram.md).

Additional documents: [Requirements & Traceability](Requirements.md), [Sequence and Activity Models](Sequence-and-Activity.md), [Acceptance Checklist](Acceptance-Checklist.md), [PR & Board Evidence](GitHub-Project-Board.md).

# Integration contract — Member 4 Plus
This package is based on Member 4's previous version. Quiz authoring/grades were requested as extra functionality; agree on scope and roles with the team before merging. It is not a replacement for the full team repository.

## Database owner (Member 3)
Back up the actual existing SQLite database, then from project root run:
```
python -m database.migrate_assessments database/learning.db
```
This runs the idempotent course migration (category, level, description, enrollments) and creates quizzes, quiz_questions, quiz_attempts. No existing course descriptions are overwritten; old courses get an empty description by default and should be populated by the DB owner. Existing enrollments remain. The preview's demo_lesson_completion table is created only inside the separately seeded demo DB, never by the shared migration. Do not create a second shared progress table. Review compatibility if the team already created one of the quiz tables; back up before migration.

Tables:
- courses(id, title, description, category, level)
- enrollments(student_id, course_id, enrolled_at), composite PK
- quizzes(id, chapter_id UNIQUE, title, created_at)
- quiz_questions(id, quiz_id, position, question_text, options_json, correct_index, points), unique per quiz+position
- quiz_attempts(id, student_id, quiz_id, score, max_score, correct_count, question_count, answers_json, submitted_at)

Title/description/category/level metadata belong to real course data. Use actual IDs for metadata assignment, not demo IDs. Parameterized example:
```python
connection.execute(
    "UPDATE courses SET description=?, category=?, level=? WHERE id=?",
    (description, category, level, real_course_id)
)
```

## Server integration: Member 2 (authentication) + Member 3 (progress)
The main server still uses the Python standard library, SQLite and same-origin requests. In BOTH existing do_GET and do_POST, after validation of the user's authenticated session, dispatch:
```python
from backend.courses import handle_courses_request
from backend.assessments import handle_assessment_request

# Obtain values from YOUR real validated session, not from client query or JSON.
# student_id: existing ID in students table; None for unauthenticated user.
# is_quiz_admin: True only for an authenticated user authorized to publish quizzes.
# get_completed_lessons(student_id) -> iterable of actual integer lesson IDs
# mark_lesson_complete(student_id, lesson_id) -> idempotent update of shared progress
# The writer is optional if lessons are completed only in Member 3/5's lesson page.

if handle_courses_request(self, student_id=student_id):
    return
if handle_assessment_request(
    self,
    student_id=student_id,
    is_quiz_admin=is_quiz_admin,
    progress_reader=get_completed_lessons,
    progress_writer=mark_lesson_complete,  # or None if managed in lesson page
):
    return
```
The adapter names are placeholders for the team's actual session/progress functions and **not invented existing APIs**. Both callbacks must authenticate/authorize access and scope progress to that student and real lesson IDs. The reader returns completed lessons only, not all visited lessons. If no reader is supplied, the service fails closed and chapter quizzes remain locked. If no writer is supplied, no completion button is displayed in Member 4 UI; completion stays on Member 3/5's lesson page. The assessment handler checks enrollment and chapter completion again server-side before retrieving a quiz or grading. The student principal must exist in the shared students table (including any quiz author principal for this implementation); agree on a trusted real staff-role model if different. The current demo permits authoring only to ease testing; do NOT hard-code this authorization in the deployed app.

Serve only the approved root courses.html, style.css, courses.js, js/course-utils.js, js/course-store.js, js/quiz-ui.js and real lesson page/assets. Do not serve demo/ or js/demo-data.js, preview_courses.py, database, tests or backend source. Keep existing logout and page protection. JSON-only POST endpoints use the same-origin session, no credentialed cross-origin CORS; use the team's CSRF/session protection policy and canonical host handling. Never send correct_index or grades from the student as trusted input.

## API contracts
All routes require authenticated student IDs from the session. Creation also requires the trusted author permission.
| Method | Route | JSON input | Output |
|---|---|---|---|
| GET | /api/courses | — | Nested courses including description/category/level/enrolled, chapters and lessons |
| GET | /api/my-courses | — | Same structure, enrolled courses only |
| POST | /api/enrollments | {"course_id":42} | 201 enrollment; duplicate 409 |
| POST | /api/unenrollments | {"course_id":42} | 200 enrolled:false; no quiz attempts deleted |
| GET | /api/learning-state | — | completed_lesson_ids, recent_attempts (last 50 for authenticated student only), quizzes metadata with question_count/max_score/attempts/best_score, progress_available, can_mark_complete, can_create_quiz |
| POST | /api/lesson-completions | {"lesson_id":10} | 200 completed:true if progress writer is provided |
| GET | /api/quiz?id=12 | — | quiz ID, title, max_score and question IDs/text/options/points (no correct answers) |
| POST | /api/quiz-attempts | {"quiz_id":12,"answers":{"101":0,"102":1}} | 201 attempt_id, score, max_score, correct_count, question_count |
| POST | /api/quizzes | see example | 201 quiz id, chapter_id, title, max_score; 409 for duplicate chapter |

Create quiz example:
```json
{"chapter_id":21,"title":"Chapter 1 Quiz","questions":[{"text":"What is HTML?","options":["Markup language","Database"],"correct_index":0,"points":5}]}
```
Question IDs, quiz IDs, and chapter IDs must be actual database values. Choice index is zero-based. The server validates exact input keys, types, ranges, question/answer counts and permissions. The quiz author can publish one assessment per chapter, 1–20 questions, 2–6 options per question (UI author form uses four), points 1–100. A grade is the sum of points for correct selected choices; retakes store separate attempts and the best score is displayed. UI pass threshold = 60%, no grade is deleted by cancellation of enrollment. No published quiz editing/deleting or time limit is implemented. Quizzes not published for a real chapter show an explicit empty state. The demo intentionally includes one unpublished chapter to exercise authoring.

## Frontend owners
- Member 1: merge the scoped .courses-page rules, replace only older Member 4 rules; do not replace common stylesheet. Dashboard link: courses.html?view=my. Current UI stats do not replace her Dashboard or Member 3's favorites.
- Member 3: use the existing shared progress service through the adapters; do not create duplicate progress data.
- Member 5: keep lesson.html?id=<real lesson_id>. The demo/lesson.html is an independent illustrative page and is not a replacement for lessons/videos. Completion on real lesson page updates Member 3's progress.

## English team handoff
I updated the Courses Management module with better RTL UI, course metadata, course enroll/cancel, search/filter/sort, chapter lesson completion and weighted chapter assessments with authoring. Quiz attempts are graded and persisted by the backend; the user sees their best score and attempts. The preview is independent and supports both demo student/author flows. The shared integration needs a validated session/quiz-author role and the existing progress adapters; assessments remain locked without a progress reader. Please review the new migrations with the DB owner and do not deploy the demo files.

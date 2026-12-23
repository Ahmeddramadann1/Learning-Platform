# Member 4 — Software Requirements and Traceability

## Scope and actors

This specification defines the intended Member 4 behavior. Original feature PRs are merged; the integration regression corrections and five extra real-server tests are locally prepared under [#41](https://github.com/Ahmeddramadann1/Learning-Platform/issues/41), not part of this documentation branch. References to those tests describe that candidate, not existing main. Browser and deployment acceptance remain pending.

The Arabic course catalog supports authenticated students using the team's existing Python HTTP server and SQLite database. A quiz author is an authenticated account ID explicitly authorized by the server operator in `LEARNING_QUIZ_AUTHOR_IDS`. It is not a new role table. Offline file mode is an isolated demo; it must never be used as a real assessment record.

- **Student:** browses, searches, filters, sorts, enrolls, cancels, opens lessons, takes quizzes, and views results.
- **Authorized quiz author:** publishes a quiz for a valid chapter.
- **Team dependencies:** Member 2 session lifecycle, Member 3 database/progress/favorites, Member 5 lesson and learning material routes; Member 1 shared UI.

## Functional requirements

| ID | Requirement | Acceptance / relevant evidence |
|---|---|---|
| M4-FR01 | Present catalog with course, chapter and lesson IDs from SQLite; include category, level and progress data. | GET /api/courses; real IDs; metadata migration tests |
| M4-FR02 | Search by course, chapter or lesson title. | Combine keyword with category and level; JS utility tests |
| M4-FR03 | Filter category and level; sort by course name ascending/descending; reset controls. | JS utility, store and simulated UI checks |
| M4-FR04 | An authenticated student can enroll once per available free course. | POST /api/enrollments; duplicate returns 409 |
| M4-FR05 | My Courses lists only the current student's enrollments. | GET /api/my-courses; persistence after new login and isolation |
| M4-FR06 | Cancel a student's own enrollment; allow later re-enrollment. | POST /api/unenrollments; preserve progress, favorites and attempts |
| M4-FR07 | Show a course's chapters and lesson links. | `lesson.html?id=<actual lesson ID>`; content owner supplies lesson page |
| M4-FR08 | Integrate favorite and progress controls with existing services. | Existing favorites/progress API; confirmed state in actual catalog and JS UI |
| M4-FR09 | Allow authorized author to publish one quiz per chapter. | POST /api/quizzes; 401/403 unauthorized, 409 duplicate |
| M4-FR10 | Support 1–20 MCQs per quiz; 2–6 distinct options each; 1–100 points per question. | Invalid title, question, option, index or points rejected |
| M4-FR11 | Gate quiz access by enrollment and all chapter lessons completed. | GET /api/quiz; 403 before completion or after cancellation |
| M4-FR12 | Grade submissions on the server; validate exactly one valid answer per question. | POST /api/quiz-attempts; weighted score, max score and correct count saved |
| M4-FR13 | Display best score and recent attempts per student; allow retakes. | GET /api/learning-state; most recent 50 attempts; previous results retained |
| M4-FR14 | Prevent correct answer keys and other students' data from reaching ordinary learners. | GET /api/quiz excludes correct_index; account isolation checks |
| M4-FR15 | Provide clear Arabic error, empty, loading and status messages plus navigation to team pages. | Simulated UI test; real browser review pending |

The course UI considers an assessment passed at 60% or above. This is an implementation rule for the current demo, not a claim that the university or team formally approved a threshold. Published quiz editing/deletion and payment/quizzes with other question types are outside this phase.

## Non-functional requirements

| ID | Requirement | Verification |
|---|---|---|
| M4-NFR01 Security | Use authenticated sessions and server-side checks; parameterized SQLite queries; reject cross-origin enrollment/assessment mutations. | API validation and authorization tests |
| M4-NFR02 Privacy | No student may see or mutate another student's enrollment/attempts; ordinary quiz response excludes answer keys. | A/B real-auth integration tests |
| M4-NFR03 Data integrity | Enrollment uniqueness; one quiz per chapter; transaction-protected publication and scoring; invalid input stores no attempts. | SQL constraints, integration and invalid-submission tests |
| M4-NFR04 Accessibility/usability | Arabic RTL, keyboard-accessible controls, labels and text alternatives; mobile-friendly layout. | CSS and simulated DOM reviewed; visual/keyboard browser acceptance required |
| M4-NFR05 Maintainability | Separate catalog controller, shared store/utils, assessment backend and canonical tests; meaningful commits, PRs. | File mapping and static review |
| M4-NFR06 Deployability | Serve HTML/API together; preserve accounts/grades across restarts through a persistent database. | Deployment owner must prove persistence and working URL; not yet verified |

## API contract (shared session cookie)

| Method | Path | Parameters |
|---|---|---|
| GET | /api/courses | No body |
| GET | /api/my-courses | No body |
| POST | /api/enrollments | JSON `course_id` |
| POST | /api/unenrollments | JSON `course_id` |
| POST | /api/favorites/add or remove | Form `course_id` |
| POST | /api/progress/complete | Form `lesson_id` |
| GET | /api/learning-state | No body |
| POST | /api/quizzes | JSON `chapter_id`, `title`, `questions` (text, options, correct_index, points) |
| GET | /api/quiz?id=N | Actual quiz ID |
| POST | /api/quiz-attempts | JSON `quiz_id`, `answers` (question ID → option index) |

Expected failures: 400 invalid input, 401 missing current session, 403 permission/gate/cross-origin failure, 404 missing record, 409 duplicate enrollment/publication, 415 wrong JSON media type. Exact route conditions appear in the backend.

## Traceability

| Requirement group | Implementation files | Tests |
|---|---|---|
| FR01–FR07 | courses.html, courses.js, js/course-utils.js, js/course-store.js, backend/course_management.py, server.py, database/schema.sql | test_course_metadata.py, test_enrollments.py, test_member4_integration.py, test_course_ui.js, tests/test_courses.js |
| FR08 | courses.js, js/course-store.js; existing favorites/progress routes | test_favorites.py, test_progress.py, tests/test_ui.js, test_member4_integration.py |
| FR09–FR14 | js/quiz-ui.js, js/course-store.js, backend/assessments.py, database/schema.sql | test_member4_integration.py, test_assessments.py (legacy prototype regression), tests/test_courses.js, tests/test_ui.js |
| FR15 / NFR04 | courses.html, courses.js, existing style.css | tests/test_ui.js plus manual visual test pending |
| NFR06 | shared server.py and deployment configuration | team deployment and persistence smoke test pending |

Models: [Use Case](../Use_Case_Diagram.md), [Class](../Class_Diagram.md), [Sequence and Activity](Sequence-and-Activity.md).

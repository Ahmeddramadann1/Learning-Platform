# Software Requirements Specification (SRS)

## Introduction
Learning Platform is a web application that helps students access educational courses and track their learning progress.

## Functional Requirements
- FR01: Students can create an account.
- FR02: Students can log in and log out.
- FR03: Students can browse available courses.
- FR04: Students can access chapters and lessons.
- FR05: Students can mark lessons as completed.
- FR06: The system calculates course completion percentages.
- FR07: Students can add courses to their favorites.
- FR08: Students can remove courses from their favorites.
- FR09: Students can view their learning dashboard.
- FR10: Students can retrieve their favorite courses.

## Non-Functional Requirements
- Security: Protected features require authentication.
- Privacy: Each student has separate progress and favorites.
- Usability: The interface should be simple and easy to use.
- Reliability: Student data should be stored correctly.
- Performance: The system should respond within a reasonable time.
- Maintainability: Code should be organized and easy to update.

## Technologies
- HTML
- CSS
- JavaScript
- Python
- SQLite
- Git and GitHub

## Phase 2 — Courses Management and Assessments
See [Member 4 detailed functional/non-functional requirements and traceability](member4/Requirements.md). These extend the original student/course requirements; Student Account, Authentication, Progress/Favorites and Lesson/Materials owners should complete their respective specification sections.


## Phase 2 — team requirements and release status

These requirements supplement FR01–FR10. Planned behavior is not a claim of completed acceptance.

| ID | Requirement | Owner | Evidence / status on 23 December 2026 |
|---|---|---|---|
| FR11 | See and edit own name/email; persist valid changes server-side | Member 1 | [#43](https://github.com/Ahmeddramadann1/Learning-Platform/issues/43): Profile currently uses local storage; server persistence pending |
| FR12 | Dashboard shows personal favorites and course progress with navigation | Member 1 / 3 | Dashboard, progress and favorite implementations present; browser integration review pending |
| FR13 | Change own password after verifying old password and confirming new password | Member 2 | Server handler present; form and acceptance checks under [#44](https://github.com/Ahmeddramadann1/Learning-Platform/issues/44) |
| FR14 | Maintain authenticated session; prevent unauthorized access; logout invalidates session | Member 2 | Shared server sessions and tests exist; release security checks under #44 |
| FR15 | Mark lessons complete and calculate each student's course percentage | Member 3 | Progress API and tests present |
| FR16 | Add/remove favorites independently for each student | Member 3 | Favorites API and tests present |
| FR17 | Enroll once, list My Courses, cancel and re-enroll without losing results/progress | Member 4 | M4-FR04–06; feature PRs merged; regression candidate [#41](https://github.com/Ahmeddramadann1/Learning-Platform/issues/41) |
| FR18 | Search, filter by category/level and sort by name; show chapter lessons | Member 4 | M4-FR01–03, 07; original PRs merged; browser acceptance pending |
| FR19 | Restricted author publishes chapter quizzes; enrolled learner unlocks after all lessons, submits and sees weighted results | Member 4 | M4-FR09–14; feature PRs merged; integration verification pending |
| FR20 | Create, edit and remove private notes for a lesson | Member 5 | Notes routes present; browser acceptance pending |
| FR21 | Display and download actual PDF materials associated with a lesson; play available lesson video | Member 5 | [#45](https://github.com/Ahmeddramadann1/Learning-Platform/issues/45): content verification and lesson association pending |

## Phase 2 non-functional acceptance

- Security and privacy: verify authentication, parameterized database mutation, hashed passwords, record ownership, quiz key privacy and restricted authoring. Never treat the offline demo as a real assessment account.
- Reliability: protect existing records during migration; use unique enrollment constraints and preserve progress/results when canceling. Verify durable data across host restart.
- Usability/accessibility: Arabic RTL, visible labels, responsive screens, keyboard navigation, useful error and empty states. Complete a real mobile/desktop browser walkthrough.
- Maintainability: shared server/database contracts, clear feature branches, PR review, reproducible tests and traceable requirements.
- Deployability: automated CI and CD, HTTPS live service with persistent data, working README URL. Acceptance remains open in [#46](https://github.com/Ahmeddramadann1/Learning-Platform/issues/46).
- Performance: validate representative user journeys and reasonable responsiveness; no formal numerical threshold or load-test result has been agreed.

Team-wide SRS completeness and owner review remain tracked in [#42](https://github.com/Ahmeddramadann1/Learning-Platform/issues/42). See [Member 4 detailed requirements](member4/Requirements.md), [test evidence](Testing.md), and [acceptance checklist](member4/Acceptance-Checklist.md).

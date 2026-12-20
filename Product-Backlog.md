# Product Backlog — Phase 2 / Courses Management
Owner: Ramadan Ashraf (Member 4). Estimates are proposed story points, not actual team commitments.
Status as delivered: implementation draft ready for local review; integration and PR are not yet done.

| ID | User story | Priority | SP | Dependencies | Acceptance criteria | Proposed status |
|---|---|---|---:|---|---|---|
| M4-01 | As a student, I want to enroll in a course. | High | 5 | Session management; DB migration | Valid student and course create one record; duplicate returns 409; another student can enroll independently. | Ready for review |
| M4-02 | As a student, I want to see my enrolled courses. | High | 3 | M4-01 | My Courses shows only the student's enrollments; after refresh data remains; no enrollment shows an empty state. | Ready for review |
| M4-03 | As a student, I want to categorize and filter courses. | High | 3 | DB metadata | Category and level filters combine with each other and search; no results has a clear state. | Ready for review |
| M4-04 | As a student, I want to sort courses by title. | Medium | 2 | M4-03 | Ascending and descending Arabic title order work; reset clears all filters. | Ready for review |
| M4-05 | As a team member, I want coherent system models. | Medium | 2 | Phase 1 brief | Use case and class diagram match implemented scope and shared entities. | Ready for review |
| M4-06 | As a team member, I want visible issue progress. | Medium | 2 | GitHub access | Issues are linked to Phase 2 milestones; board and status fields are updated. | To do in GitHub |
| M4-07 | As a team member, I want recorded Scrum decisions. | Medium | 1 | Actual Scrum meeting | Real attendees, date, decisions, blockers and actions are recorded after meeting. | To do |
| M4-08 | As a developer, I want integrated course/session testing. | High | 3 | M2 authentication; M3 schema; M5 lesson page | Test real logged-in student A/B, logout, real IDs, enrollment and search; PR accepted. | To do |

| M4-09 | As a student, I want to cancel my enrollment from My Courses. | Medium | 2 | M4-01, M4-02 | Confirm removal; only my enrollment disappears, remains removed after refresh, and can be re-created. | Ready for review |

Definition of Done: acceptance criteria pass, code reviewed, integrated tests on shared server, no teammate files overwritten, issue linked to merged PR, board updated.

## Requested additional enhancement (proposed)
| ID | User story | Priority | SP | Dependencies | Acceptance criteria | Proposed status |
|---|---|---|---:|---|---|---|
| M4-10 | As a student, I want useful course descriptions and counts. | Medium | 3 | Course metadata | Responsive cards, counts, search results, combined filters. | Ready for review |
| M4-11 | As a student, I want chapter assessments after completing all lessons. | High | 5 | Existing progress adapter | Enrollment and lesson completion verified; quiz locks until ready; server grades and saves attempts. | Ready for review |
| M4-12 | As an authorized author, I want to define MCQ quizzes with weighted points. | High | 5 | Auth role, assessment migration | Author-only creation, one quiz per chapter, correct options, total points, published quiz visible. | Ready for review |
| M4-13 | As a student, I want to track quiz outcomes and retry. | Medium | 3 | M4-11 | Score, max, correct count, best and attempts; 60% threshold; user isolation. | Ready for review |

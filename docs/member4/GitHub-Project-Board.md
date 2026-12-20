# Project Board and PR plan
This document is a plan, not a claim that a live Project or milestone has been modified.

1. Use the team's existing GitHub Project. Add parent issue #21 and existing relevant issues; avoid duplicates.
2. Assign the Member 4 work to Ramadan Ashraf; use the real existing labels and milestones.
3. Suggested columns: Backlog, To Do, In Progress, In Review, Done. Set Priority and Story Points when the team uses them.
4. Add or link child issues only if the team requests them. After a successful push and a review request, move the corresponding issue to In Review. Set Done after review and merge.
5. Link the approved final PR with `Closes #21` only when all assigned scope is finished. Intermediate PRs should use `Refs #21`.
6. Keep the actual meeting notes and deadlines accurate.

## Branches and dependency order
These branches have been planned as sequential, stacked feature branches, not isolated copies of unrelated files.

| Order | Branch | Commit scope |
|---:|---|---|
| 1 | phase2-course-enrollment | Enrollment |
| 2 | phase2-my-courses | Filter to enrolled courses |
| 3 | phase2-course-unenrollment | Cancel enrollment |
| 4 | phase2-course-filtering | Category and level filtering |
| 5 | phase2-course-sorting | Name sorting |
| 6 | phase2-courses-ui | UI and code structure |
| 7 | phase2-quiz-creation | Authoring backend |
| 8 | phase2-quiz-grading | Access and server grading |
| 9 | phase2-quiz-results | Quiz UI, author form and results |
| 10 | phase2-course-uml-diagrams | Use case and class diagrams |
| 11 | phase2-course-documentation | Backlog, milestones, handoff |

For separate reviews, set the first PR base to the parent issue branch `21-phase-2---courses-management-and-assessments` and each following PR initially to the preceding branch. Review the differential changes. After the preceding branch lands in the parent, retarget the next approved PR to the parent (a normal merge preserves ancestry). Do not merge all eleven directly into main as overlapping PRs. Alternatively, ask the team to approve a single final PR from the last branch into the parent/main to review all feature commits together. Only the team approves merging to main.

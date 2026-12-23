# Member 4 — GitHub Project Board and PR evidence

Audit date: 23 December 2026. The owner verified and updated the existing private [Learning Platform - Phase 1 Project](https://github.com/users/Ahmeddramadann1/projects/1/views/1). See [actual board snapshot and real issues](../../GitHub-Project-Board.md). Four Todo, three In Progress and eight Done cards were observed. Existing cards were preserved.

## Verified merged Member 4 PRs

| PR | Scope | Board status |
|---|---|---|
| [#35](https://github.com/Ahmeddramadann1/Learning-Platform/pull/35) | Course enrollment | Done — merged |
| [#34](https://github.com/Ahmeddramadann1/Learning-Platform/pull/34) | My Courses | Done — merged |
| [#33](https://github.com/Ahmeddramadann1/Learning-Platform/pull/33) | Unenrollment | Done — merged |
| [#32](https://github.com/Ahmeddramadann1/Learning-Platform/pull/32) | Filtering & search | Done — merged |
| [#31](https://github.com/Ahmeddramadann1/Learning-Platform/pull/31) | Sorting | Done — merged |
| [#30](https://github.com/Ahmeddramadann1/Learning-Platform/pull/30) | Courses UI | Done — merged |
| [#29](https://github.com/Ahmeddramadann1/Learning-Platform/pull/29) | Quiz creation | Done — merged |
| [#28](https://github.com/Ahmeddramadann1/Learning-Platform/pull/28) | Quiz grading | Done — merged |
| [#27](https://github.com/Ahmeddramadann1/Learning-Platform/pull/27) | Quiz results | Done — merged |
| [#37](https://github.com/Ahmeddramadann1/Learning-Platform/pull/37) | UML diagrams | Done — merged |
| [#36](https://github.com/Ahmeddramadann1/Learning-Platform/pull/36) | Course documentation | Done — merged |
| [#38](https://github.com/Ahmeddramadann1/Learning-Platform/pull/38) | Update style.css | In Review — open at audit; review before merging |
| [Issue #41](https://github.com/Ahmeddramadann1/Learning-Platform/issues/41) | Restore course UI integration, real-server tests | In Progress — local changes prepared |
| [#47](https://github.com/Ahmeddramadann1/Learning-Platform/pull/47) | Confirmed Scrum meeting record and follow-up | Open — review pending; relates to #40 |
| Documentation review | Final Member 4 documents and traceability | In Progress — this proposed docs branch relates to #40 and #42 |

The original #35 PR was opened/merged by ROMA2500 but its commit is attributed to Jisibdb. Verify correct Git identity for subsequent individual commits; do not rewrite shared history to alter attribution. The team should explain actual contributions truthfully.

## New branch strategy
- `fix/member4-course-integration`: code and regression tests; PR into main.
- `docs/member4-scrum-notes`: confirmed meeting notes and follow-up; separate PR into main.
- `docs/member4-final-review`: remaining closeout documentation; separate PR into main.
- Use specific commit messages and link the real follow-up issue (#40 or #41). If issue #21 is already closed, reference it with `Refs #21` rather than attempting to close it again.
- Team owns review and merging. Deployment/CD are Member 5 and Member 2 responsibilities; track them on the team board under #46 without claiming they are complete.

## Ongoing board maintenance
- Reuse the existing Todo, In Progress and Done columns. Move items based on real implementation and review; do not mark work Done just because a patch exists.
- Keep the parent #21 closed; track regressions in #41. Review #47 and the documentation branch separately. Do not close #40, #41 or #46 until their acceptance checks pass.
- Preserve original individual commit history; verify personal Git identity for future work.

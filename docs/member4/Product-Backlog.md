# Member 4 — Phase 2 Product Backlog

Owner: Ramadan Ashraf (ROMA2500). Parent work item: [#21](https://github.com/Ahmeddramadann1/Learning-Platform/issues/21). Status baseline: public GitHub main commit `6c28dcd`, checked 23 December 2026. All PR numbers below are pull requests, not new issue numbers. Estimates remain planning estimates, not measured effort.

| ID | User story / task | Priority | SP | Acceptance criteria | Evidence / status |
|---|---|---|---:|---|---|
| M4-01 | Enroll in a free course | High | 5 | Authenticated student; one enrollment per course; duplicate 409 | [#35](https://github.com/Ahmeddramadann1/Learning-Platform/pull/35) — merged |
| M4-02 | View My Courses | High | 3 | Only own enrolled courses; persistent after relogin; empty state | [#34](https://github.com/Ahmeddramadann1/Learning-Platform/pull/34) — merged |
| M4-03 | Search and filter courses | High | 3 | Combined keyword, category and level filters; reset, no results | [#32](https://github.com/Ahmeddramadann1/Learning-Platform/pull/32) — merged |
| M4-04 | Sort by course title | Medium | 2 | Ascending/descending; works with filters | [#31](https://github.com/Ahmeddramadann1/Learning-Platform/pull/31) — merged |
| M4-05 | Model course and assessment behavior | Medium | 2 | Use Case and Class models match current schema | [#37](https://github.com/Ahmeddramadann1/Learning-Platform/pull/37) — merged |
| M4-06 | Maintain GitHub Project | High | 2 | Link team project, existing issue and PRs; record status/priority; link milestone | [#40](https://github.com/Ahmeddramadann1/Learning-Platform/issues/40) — In Progress; live board updated, repository reconciliation/review pending |
| M4-07 | Record Scrum decisions and follow-up | Medium | 1 | Actual meeting attendance, confirmed decisions and current blockers | [#36](https://github.com/Ahmeddramadann1/Learning-Platform/pull/36) — merged; [updated notes PR #47](https://github.com/Ahmeddramadann1/Learning-Platform/pull/47) open, #40 In Progress |
| M4-08 | Verify integrated course/session flow | High | 3 | Real register/login, separate users, enroll/cancel, locked quiz, grades persist | [#41](https://github.com/Ahmeddramadann1/Learning-Platform/issues/41) — five additional real-server tests passed with local fixes; push/review pending |
| M4-09 | Cancel own enrollment | High | 2 | Only own enrollment removed; preserve progress, favorites and attempts; re-enroll | [#33](https://github.com/Ahmeddramadann1/Learning-Platform/pull/33) — merged |
| M4-10 | Improve course cards and UI | Medium | 3 | Category, level, counts, responsive CSS, clear actions, account navigation | [#30](https://github.com/Ahmeddramadann1/Learning-Platform/pull/30) — merged; browser retest pending |
| M4-11 | Unlock and grade chapter assessment | High | 5 | Enrollment and all chapter lessons complete; server-side weighted scoring; answer key private | [#28](https://github.com/Ahmeddramadann1/Learning-Platform/pull/28) — merged |
| M4-12 | Publish a weighted MCQ quiz | High | 5 | Authorized author only; valid question data; one quiz per chapter | [#29](https://github.com/Ahmeddramadann1/Learning-Platform/pull/29) — merged |
| M4-13 | Show results and retakes | Medium | 3 | Score/max, best score, history and separate student attempts | [#27](https://github.com/Ahmeddramadann1/Learning-Platform/pull/27) — merged |
| M4-14 | Repair course integration regressions | High | 3 | Favorite toggle, visible retained progress, account links, canonical JS tests, page-restore refresh | [#41](https://github.com/Ahmeddramadann1/Learning-Platform/issues/41) — implemented/tested locally; separate bug-fix PR pending |
| M4-15 | Complete Member 4 specifications and models | Medium | 2 | FR/NFR, sequences, activity model, traceability and reproducible acceptance steps | [#40](https://github.com/Ahmeddramadann1/Learning-Platform/issues/40) / [#42](https://github.com/Ahmeddramadann1/Learning-Platform/issues/42) — Member 4 specification prepared for review; team-wide documentation Todo |
| M4-16 | Final review and release handoff | High | 2 | New PRs reviewed, browser demo and live host verified by team; board accurate | [#46](https://github.com/Ahmeddramadann1/Learning-Platform/issues/46) — In Progress; review and live deployment pending |

## Definition of Done
A feature is implemented and tested, reviewed through a PR and merged; linked work items are updated. Browser acceptance, live deployment and actual Project Board review remain separate gates. No unverified task is marked finished. Do not reopen the closed parent issue solely to create evidence if its original scope is accepted; create a targeted follow-up issue for genuine remaining work.

Legacy Member 4 documents used different M4 identifiers. This table follows the original root CSV (M4-01–13). New work uses M4-14–16. Keep this file as the canonical source.

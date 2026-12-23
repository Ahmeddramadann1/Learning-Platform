# Learning Platform — Phase 2 Product Backlog

The [Member 4 backlog](docs/member4/Product-Backlog.md) is the canonical course work list. Original feature branches/PRs remain recorded, with new work tracked as release follow-up. Story points are planning estimates, not actual recorded effort.

## Current team release backlog (23 December 2026)

All seven follow-up issues belong to [Milestone #2 — Integration and Release](https://github.com/Ahmeddramadann1/Learning-Platform/milestone/2).

| Issue | Work | Assignee | Actual board status | Acceptance / next step |
|---|---|---|---|---|
| [#40](https://github.com/Ahmeddramadann1/Learning-Platform/issues/40) | Review Phase 2 Scrum notes and release backlog | ROMA2500 | In Progress | Review PR #47, reconcile repository tracking documents with the actual board, review Scrum evidence. |
| [#41](https://github.com/Ahmeddramadann1/Learning-Platform/issues/41) | Fix course integration and add regression tests | ROMA2500 | In Progress | Review and push the integration fix; real HTTP and browser regression tests; preserve progress, favorites and assessments. |
| [#42](https://github.com/Ahmeddramadann1/Learning-Platform/issues/42) | Complete Phase 2 SRS and project documentation | mennatamer55 | Todo | Complete team-wide requirements, diagrams, setup documentation and review Member 4 specification. |
| [#43](https://github.com/Ahmeddramadann1/Learning-Platform/issues/43) | Persist student profile updates in the database | mennatamer55 | Todo | Save authenticated profile edits server-side; reload and relogin demonstrate persistence. |
| [#44](https://github.com/Ahmeddramadann1/Learning-Platform/issues/44) | Complete change-password UI and session checks | zeinab-ahmed727 | Todo | Wire form to backend; validate existing password and confirmation; test protected routes and logout. |
| [#45](https://github.com/Ahmeddramadann1/Learning-Platform/issues/45) | Complete per-lesson PDF materials and video checks | NourNassar88 | Todo | Associate actual materials and videos with lessons; verify downloads and playback. |
| [#46](https://github.com/Ahmeddramadann1/Learning-Platform/issues/46) | Configure CI/CD and verify live deployment | NourNassar88; zeinab-ahmed727 | In Progress | Deploy integrated service with persistent data; verify automated deployment, smoke tests and README live URL. |

[Actual Project Board](https://github.com/users/Ahmeddramadann1/projects/1/views/1) · [Board snapshot](GitHub-Project-Board.md) · [Milestones](Milestones.md)

## Release gates
- Review [Scrum PR #47](https://github.com/Ahmeddramadann1/Learning-Platform/pull/47) and this documentation change; preserve individual commits.
- Publish and review the separate integration fix for #41; run automated tests and real browser acceptance.
- Complete the outstanding account and learning-content work with the assigned owners.
- DevOps owners verify automated testing and deployment on a host compatible with the Python server and persistent database.
- Add a working, verified live URL to README; exercise register, login, course enrollment, lesson, progress and assessments on that deployment.
- Update the actual board after review; close only issues whose acceptance criteria are satisfied.

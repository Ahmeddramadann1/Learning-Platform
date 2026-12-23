# Scrum Meeting Notes — Phase 2 / Member 4

## Actual meeting

- Date: Friday, 18 December 2026.
- Attendees: Menna Tamer, Zeinab Ahmed, Ahmed Ramadan, Ramadan Ashraf, Nour.
- Objective: discuss Phase 2 distribution and integration of team features.
- Confirmed decision: responsibilities were distributed among the five team members. Ramadan Ashraf is responsible for course enrollment/My Courses, course filtering/sorting and related project-management documentation.
- Source for meeting occurrence, attendance and distribution: Ramadan Ashraf's confirmation on 23 December 2026. No exact meeting time or additional agreement was supplied.

## Review and implementation follow-up — 23 December 2026 (not a separate meeting)

### Completed since the meeting
- Eleven Member 4 feature/documentation PRs #27–35 and #36–37 are merged.
- Course enrollment, My Courses, cancellation, search/filter/sort, assessments and results are implemented.
- Existing Use Case and Class diagrams preserved; added Member 4 sequence/activity models and requirements traceability.
- Course-page regression fixes and actual authenticated server tests prepared locally.
- 42 Python tests passed; all three canonical JavaScript scripts passed. The two root JS compatibility entry points also passed.

### Challenges and solutions

| Problem | Resolution / next action | Status |
|---|---|---|
| Duplicate enrollment | Composite SQLite key plus 409 API validation | Merged |
| Assessments unlocked incorrectly in a client-only approach | Validate session, enrollment and all chapter lessons on server; grade on server | Merged; new real-server tests pass |
| Course favorite control and account links lost during integration | Restore only the courses page controls and links; preserve teammate pages | Fixed locally, PR pending |
| Duplicate JS test entry points use wrong relative paths | Make legacy root entries invoke canonical tests in tests/ | Fixed locally |
| Public GitHub Projects has no linked Project | Confirm existing private project and permission; owner links or creates actual board | Pending |
| Commit identity differs from PR author | Confirm Git author settings before next commits; preserve shared history | Action for Ramadan |
| Video assets and live deployment | Coordinate with Member 5; Member 2 assists CD. Do not claim live release before URL works | Pending team handoff |

### Action items

| Action | Owner | Status |
|---|---|---|
| Review, push and open PRs for local fixes and documentation | Ramadan Ashraf | In Progress |
| Link/update real GitHub Project and milestone with existing work | Ramadan Ashraf + repository owner | Pending permission |
| Verify integrated browser demonstration | Ramadan Ashraf + team | Pending |
| Complete shared profile/account/materials integration where applicable | Relevant feature owners | Pending review |
| Deploy live, verify automatic deployment, and record actual URL | Nour + Zeinab Ahmed | Pending |
| Review PR #38 and remaining PRs without conflicts | Team | Pending |

No action-item due dates were confirmed beyond the already-existing milestone due date recorded in Milestones.md. Record actual decisions and deadlines at the next real meeting.

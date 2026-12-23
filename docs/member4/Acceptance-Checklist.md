# Member 4 — Phase 2 Acceptance Checklist

Reviewed 23 December 2026 against main `6c28dcd` and separately against locally prepared Member 4 fixes. No personal or shared student data was used. The checklist below describes the **local fix candidate** (#41), not merged code. On unchanged main, 37 Python tests and three canonical JS tests passed; two legacy root JS scripts failed due to relative paths.

## Verified automatically
- [x] 37 existing Python tests and five new tests in test_member4_integration.py pass (42 total).
- [x] Three canonical JS scripts pass: test_course_ui.js, tests/test_courses.js, tests/test_ui.js.
- [x] Legacy root test_courses.js and test_ui.js forward to the canonical tests and pass.
- [x] Actual HTTP registration/login for two different students; logout invalidates the session.
- [x] Catalog IDs, metadata, enrollment persistence and account isolation; duplicate enrollment blocked.
- [x] Unauthorized publishing, duplicate chapter quiz and invalid quiz data rejected.
- [x] Quiz locked before enrollment/all lessons; answer keys absent from learner response.
- [x] Weighted grading, best score after new login and isolated attempts.
- [x] Cancellation preserves own attempts, favorites and progress and does not remove another student's enrollment.
- [x] Incorrect submissions store no attempt.
- [x] Simulated UI test verifies favorites, retained progress, enrollment/cancel, quiz result and author form wiring.

## Repeat the tests
From the repository root, run:
```powershell
py -m unittest discover -v
node test_course_ui.js
node tests/test_courses.js
node tests/test_ui.js
```

The CI workflow already discovers the new Python tests and invokes the canonical JavaScript scripts. A live Actions run must succeed after the new PR is pushed.

## Actual browser demonstration (pending)
1. Run the real server with the optional demo seed commands in [Member 4 README](README.md).
2. Create a new student; log in. In Courses, search for a known course, choose category and level, sort, then reset.
3. Enroll, open My Courses, refresh, favorite the course, check the Dashboard link, then relogin and confirm enrollment remains.
4. Open the Python Basics chapter and assessment before completing the lesson: button locked. Open the lesson and mark it complete, then return to Courses.
5. Open the sample assessment. Submit correct and deliberately wrong answers in separate attempts. Verify the highest score and recent attempts.
6. Cancel enrollment in My Courses; confirm grades/progress/favorites stay and assessment is locked; re-enroll to unlock.
7. Register a second user. Ensure own courses and grades are independent; unauthorised users cannot publish.
8. On an explicitly authorized author account, publish a quiz for an unused chapter (never grant all students author rights).
9. Check keyboard navigation, mobile widths, dropdowns, dialog, footer and shared-page links in a real browser.
10. Repeat the key flow on the team's live URL and verify data remains after server restart.

## Git/GitHub release checklist
- [x] Original feature branches and merged PRs verified on 23 December.
- [x] Parent issue/milestone and real meeting record documented.
- [ ] Review and publish the separate code fixes, request review. Verify personal Git identity for future commits.
- [x] Actual existing Project board updated: 8 Done, 3 In Progress, 4 Todo; issues #40–46 assigned and linked to milestone #2.
- [x] Scrum notes branch pushed and [PR #47](https://github.com/Ahmeddramadann1/Learning-Platform/pull/47) opened; review/merge still pending.
- [ ] Review documentation changes and keep the actual board in sync.
- [ ] Resolve or close PR #38 with team agreement.
- [ ] Team: finish external deployment/CD and verified link in main README.
- [ ] Team: verify ownership of commits and prepare discussion.

Known limitations: the uploaded main contains only a lesson preview PNG, not actual videos; Profile saves values in localStorage instead of SQLite; a change-password page/form and actual PDF assets need review by their respective feature owners. Member 4 changes do not claim to repair or deploy these teammate features.

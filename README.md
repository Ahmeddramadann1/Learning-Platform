# Learning Platform

## Overview
A web-based learning platform that allows students to access courses, study lessons, track progress, and manage favorite courses.

## Features
- Student registration and login
- Course browsing
- Chapters and lessons
- Student dashboard
- Progress tracking
- Favorite courses
- Course enrollment, My Courses, cancellation, filtering and sorting
- Chapter assessments, restricted quiz authoring, weighted scores and attempt history
- Lesson notes and learning materials interface (actual content verification pending)

## Technologies
HTML, CSS, JavaScript, Python and SQLite.

## Run Locally

Requirements: Python 3.12 (CI version), a browser, and Git. No Flask or third-party Python packages are required. Node.js 24 is used for the JavaScript tests only.

```powershell
git clone https://github.com/Ahmeddramadann1/Learning-Platform.git
cd Learning-Platform
py server.py --no-browser
```

Open the URL printed by the server (normally http://127.0.0.1:8010/; an available port is selected if occupied). Register and log in. The schema is initialized automatically; do not commit `database/learning.db` or student data. See [optional local demo seeding and quiz authorization](docs/member4/README.md).

## Automated Testing

```powershell
py -m unittest discover -v
node test_course_ui.js
node tests/test_courses.js
node tests/test_ui.js
```

[GitHub Actions CI](https://github.com/Ahmeddramadann1/Learning-Platform/actions) runs Python and the canonical JavaScript tests. The two older root-level duplicate JavaScript scripts have path errors on the reviewed main snapshot; use the canonical commands above. The proposed fixes and extra HTTP regression tests remain separate under [#41](https://github.com/Ahmeddramadann1/Learning-Platform/issues/41).

## Documentation
- [Software Requirements Specification](docs/SRS.md)
- [Project Overview](docs/Project_Overview.md)
- [User Guide](docs/User_Guide.md)
- [Testing Report](docs/Testing.md)

## Live Deployment
Deployment URL to be added after verification.

## UML Diagrams
- [Use Case Diagram](docs/Use_Case_Diagram.md)
- [Class Diagram](docs/Class_Diagram.md)
- [Sequence Diagrams](docs/Sequence_Diagram.md)
- [Activity Diagram](Activity-Diagram.md)

## Member 4 — Courses Management and Assessments
- Course enrollment, My Courses, cancellation, search, filters and sorting.
- Authorized quiz authoring, chapter-completion gating, weighted grades and attempts.
- [Member 4 setup, author permission and technical handoff](docs/member4/README.md)
- [Detailed Phase 2 requirements](docs/member4/Requirements.md)
- [Course sequence and activity models](docs/member4/Sequence-and-Activity.md)
- [Final acceptance checklist](docs/member4/Acceptance-Checklist.md)
- [Project Backlog](docs/member4/Product-Backlog.md) · [Milestones](docs/member4/Milestones.md) · [Scrum notes](docs/member4/Scrum-Meeting-Notes.md)

The additional Member 4 HTTP integration suite is prepared locally for issue #41; run `py -m unittest -v test_member4_integration` only after the separate code changes are available.
[Project board evidence](GitHub-Project-Board.md) · [Team backlog](Product-Backlog.md) · [Release milestones](Milestones.md) · [Scrum notes PR #47](https://github.com/Ahmeddramadann1/Learning-Platform/pull/47).

The live URL and automated deployment remain pending [#46](https://github.com/Ahmeddramadann1/Learning-Platform/issues/46); no production URL has been verified.

# Member 4 — Course and Assessment Models

Design models for intended Member 4 behavior; original feature PRs are merged, but the local #41 integration fix and final browser/deployment verification remain pending. Existing shared diagrams remain unchanged.

These supplement the shared [Use Case](../Use_Case_Diagram.md), [Class](../Class_Diagram.md), and [team sequence diagrams](../Sequence_Diagram.md). The Student ID is taken from the server's session, not from the client JSON.

## Sequence — Enrollment and cancellation

```mermaid
sequenceDiagram
    actor Student
    participant UI as Courses UI
    participant API as Shared HTTP server
    participant DB as SQLite
    Student->>UI: Click Enroll
    UI->>API: POST /api/enrollments (course_id)
    API->>API: Validate session and JSON
    API->>DB: Check student and course
    alt Valid and not previously enrolled
        API->>DB: Insert unique enrollment
        DB-->>API: Commit
        API-->>UI: 201 enrolled
        UI->>API: GET /api/courses
        API-->>UI: Updated catalog
        UI-->>Student: Show My Courses state
    else Already enrolled
        API-->>UI: 409 conflict
        UI-->>Student: Already enrolled message
    else Invalid or unauthenticated
        API-->>UI: 400 / 401 / 404
    end
    Student->>UI: Confirm cancellation
    UI->>API: POST /api/unenrollments (course_id)
    API->>DB: Delete only current student's enrollment
    Note over DB: Progress, favorites and attempts retained
    API-->>UI: 200 unenrolled
    UI->>API: GET /api/courses
    API-->>UI: Refreshed catalog and retained progress
```

## Sequence — Search/filter/sort

```mermaid
sequenceDiagram
    actor Student
    participant UI as Catalog controller
    participant Store as CourseStore
    participant API as Shared server
    UI->>Store: refresh()
    Store->>API: GET /api/courses
    Store->>API: GET /api/learning-state
    API-->>Store: Course and learning state
    Store-->>UI: snapshot()
    Student->>UI: Enter query and select filters
    UI->>UI: Apply combined filters and title sorting
    alt Matches
        UI-->>Student: Display matching cards
    else No matches
        UI-->>Student: Empty results and reset option
    end
    Student->>UI: Reset filters
    UI-->>Student: Restore unfiltered catalog
```

## Sequence — Author publishes quiz

```mermaid
sequenceDiagram
    actor Author as Authorized student
    participant UI as Quiz author form
    participant API as assessments handler
    participant DB as SQLite
    Author->>UI: Add MCQs, correct options and points
    UI->>API: POST /api/quizzes
    API->>API: Validate authenticated author ID
    alt Not authorized
        API-->>UI: 401 or 403
    else Allowed
        API->>DB: Check chapter and existing quiz
        alt Quiz already exists
            API-->>UI: 409 duplicate
        else Valid question data
            API->>DB: Insert quiz and questions in transaction
            DB-->>API: Commit
            API-->>UI: 201 quiz ID and max score
        else Invalid input
            API-->>UI: 400 or 404
        end
    end
```

## Sequence — Student takes and submits quiz

```mermaid
sequenceDiagram
    actor Student
    participant UI as Course and quiz UI
    participant API as assessments handler
    participant DB as SQLite
    Student->>UI: Open chapter assessment
    UI->>API: GET /api/quiz?id=N
    API->>DB: Verify session, enrollment, chapter progress
    alt Not enrolled or incomplete
        API-->>UI: 403 locked
    else Eligible
        API-->>UI: Questions, options and points (no answer keys)
        Student->>UI: Select answers and submit
        UI->>API: POST /api/quiz-attempts
        API->>DB: Recheck gate and read answer keys
        alt Valid answers
            API->>API: Sum points for correct answers
            API->>DB: Save attempt for current student
            API-->>UI: 201 score, max score and correct count
            UI->>API: GET /api/learning-state
            API-->>UI: Own best scores and recent attempts
            UI-->>Student: Display result and retry option
        else Invalid submission
            API-->>UI: 400 or 403, no attempt written
        end
    end
```

## Activity — Student learning and assessment journey

```mermaid
flowchart TD
    A([Start]) --> B[Log in]
    B --> C{Valid session?}
    C -- No --> B
    C -- Yes --> D[Browse and filter courses]
    D --> E{Enrolled in selected course?}
    E -- No --> F[Enroll]
    F --> G[Open chapter and lesson]
    E -- Yes --> G
    G --> H[Mark lesson complete]
    H --> I{All chapter lessons complete?}
    I -- No --> G
    I -- Yes --> J{Published quiz exists?}
    J -- No --> K[Continue learning]
    J -- Yes --> L[Open quiz and answer]
    L --> M{Server validates answers and access?}
    M -- No --> L
    M -- Yes --> N[Calculate and save score]
    N --> O[View best grade and history]
    O --> P{Next action}
    P -- Retake --> L
    P -- Continue --> K
    P -- Cancel enrollment --> Q[Remove only enrollment]
    Q --> R[Keep progress favorites and attempts]
    K --> S([End])
    R --> S
```

## Component / deployment boundaries

```mermaid
flowchart LR
    B[Student browser: HTML CSS JavaScript] --> U[CourseStore and QuizUI]
    U -->|Same-origin HTTP and session cookie| H[Python shared HTTP handler]
    H --> A[Authentication service]
    H --> E[Course enrollment service]
    H --> Q[Assessments service]
    H --> P[Progress favorites and notes]
    A --> D[(Persistent SQLite)]
    E --> D
    Q --> D
    P --> D
```

The deployment owner must host the server and database persistently. The model represents the current local architecture, not an already-running live deployment.

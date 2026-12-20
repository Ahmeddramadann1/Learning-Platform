# Sequence Diagrams

## Student Progress Tracking

```mermaid
sequenceDiagram
    actor Student
    participant UI as Web Interface
    participant Server
    participant DB as SQLite Database

    Student->>UI: Mark lesson as completed
    UI->>Server: POST /api/progress/complete
    Server->>Server: Validate session and lesson ID
    Server->>DB: Save lesson completion
    DB-->>Server: Success
    Server-->>UI: Success response
    UI->>Server: GET /api/courses
    Server->>DB: Retrieve progress
    DB-->>Server: Progress data
    Server-->>UI: Updated course data
    UI-->>Student: Display updated progress
```

## Favorite Courses

```mermaid
sequenceDiagram
    actor Student
    participant UI as Web Interface
    participant Server
    participant DB as SQLite Database

    Student->>UI: Click favorite button
    UI->>Server: POST /api/favorites/add
    Server->>Server: Validate session and course ID
    Server->>DB: Insert favorite
    DB-->>Server: Success
    Server-->>UI: Success response
    UI-->>Student: Update favorite button

    Student->>UI: Remove favorite
    UI->>Server: POST /api/favorites/remove
    Server->>DB: Delete favorite
    DB-->>Server: Success
    Server-->>UI: Success response
    UI-->>Student: Update favorite button
```

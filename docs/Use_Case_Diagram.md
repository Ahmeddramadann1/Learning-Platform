# Use Case Diagram

```mermaid
flowchart LR
    S((Student))
    Q((Authorized quiz author))

    subgraph Learning Platform
        A([Register])
        B([Login])
        C([Browse Courses])
        D([Access Lessons])
        E([Mark Lesson Complete])
        F([Track Progress])
        G([Add Favorite Course])
        H([Remove Favorite Course])
        I([View Dashboard])
        J([Save Lesson Notes])
        K([Download Materials])
        L([Logout])
        M([Enroll in Course])
        N([View My Courses])
        O([Cancel Enrollment])
        P([Search Courses])
        R([Filter by Category and Level])
        T([Sort Courses by Name])
        U([Take Chapter Quiz])
        V([Submit Answers])
        W([View Results and Attempts])
        X([Create and Publish Quiz])
        Y([Validate Enrollment and Completed Lessons])
        Z([Calculate and Save Grade])
    end

    S --- A
    S --- B
    S --- C
    S --- D
    S --- E
    S --- F
    S --- G
    S --- H
    S --- I
    S --- J
    S --- K
    S --- L
    S --- M
    S --- N
    S --- O
    S --- P
    S --- R
    S --- T
    S --- U
    S --- V
    S --- W
    Q --- X
    P -. "extend" .-> C
    R -. "extend" .-> C
    T -. "extend" .-> C
    U -. "include" .-> Y
    V -. "include" .-> Z
```

## Member 4 — Phase 2

- Course enrollment and cancellation require an authenticated student. Duplicate enrollment is prevented; cancellation preserves prior progress, favorites and quiz attempts.
- Search, category/level filtering and name sorting extend the catalog use case.
- A chapter quiz is accessible only when the student is enrolled and all lessons of the chapter are marked complete. Submission is graded on the server.
- A quiz author is an authenticated student whose ID has been configured on the server in `LEARNING_QUIZ_AUTHOR_IDS`. It is a restricted capability, not a new account type.
- Each chapter supports at most one published quiz. Students may retry and see their best score and recent attempts.

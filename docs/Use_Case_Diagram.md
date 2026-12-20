# Use Case Diagram

```mermaid
flowchart LR
    S((Student))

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
```

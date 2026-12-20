
```mermaid
flowchart TD
    A([Start]) --> B[Open Learning Platform]
    B --> C[Login]
    C --> D{Login Successful?}
    D -->|No| C
    D -->|Yes| E[View Courses]
    E --> F[Select Course]
    F --> G[Select Lesson]
    G --> H[Watch Lesson]
    H --> I{Choose Action}
    I -->|Save Note| J[Write and Save Note]
    I -->|Download| K[Download Material]
    I -->|Finish| L([End])
    J --> I
    K --> I
```


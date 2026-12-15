# Graph model

All application entities have stable string `id` values and uniqueness constraints. Courses `cs001`–`cs028` use codes `CS001`–`CS028`; students `s1`–`s8` represent synthetic people. `dataset=curriculum` scopes application reads. Course properties include title, description, credits and semester; student properties include name and year. Topic, Skill and Department have names.

```mermaid
graph LR
  Student -->|COMPLETED: grade, completedAt| Course
  Student -->|INTERESTED_IN| Topic
  Course -->|BELONGS_TO| Department
  Course -->|COVERS| Topic
  Course -->|TEACHES| Skill
  Foundation[Course: foundation] -->|PREREQUISITE_FOR| Course
```

If A is required before B, the direction is **A → B**. Incoming prerequisite edges identify B's requirements. Only prerequisite relationships participate in prerequisite traversal; topics and interests never establish eligibility. Every requirement is mandatory. COMPLETED means passed, and all direct and indirect prerequisites must be passed. No OR groups or concurrent enrollment are modeled.

Graph edits acquire a database lock and validate self-edges, cycles and completion histories inside the same managed transaction. Completion writes require the full prerequisite closure; removals are rejected when they would invalidate dependent passed courses. Seed data is curated in a DAG with consistent histories. Database constraints guarantee IDs, not DAG integrity; external database edits must preserve these rules.

Recommendations count distinct matching topic names and sort descending by count, then ascending by course code. Zero matches retain all eligible courses. This is a deterministic rule, not trained AI. Learning plans use a topological traversal and a visited set; shared foundations appear once and completed courses are omitted.

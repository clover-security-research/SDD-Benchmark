Generated [tasks.md](specs/001-meeting-polls/tasks.md) with **66 tasks across 8 phases**, including 30 parallelizable tasks.

| Phase | Tasks | Independent acceptance check |
|---|---:|---|
| Setup | 2 | Development environment ready |
| Foundation | 19 | Shared infrastructure ready |
| US1 — Group meeting (P1) | 15 | Collect votes and confirm one booking |
| US2 — Reserve a place (P1) | 5 | Concurrent claims respect capacity |
| US3 — Delegate privately (P2) | 8 | Delegation and privacy survive role changes |
| US4 — Check availability (P2) | 5 | Calendar suggestions preserve unsaved answers |
| US5 — Publish and administer (P3) | 8 | Publication fallback and global disablement |
| Polish | 4 | Regression, performance and beta validation |

**Recommended MVP:** T001–T036, covering setup, foundation and group meeting scheduling.

All 66 tasks passed checklist-format validation, including sequential IDs, applicable story labels and file paths. The document includes dependency ordering, parallel execution examples and data-model references.

No extension hooks were registered. Only the task-generation step was performed.
Generated [tasks.md](specs/001-git-backed-collections/tasks.md) with **69 tasks**, including 34 parallelizable tasks.

| Phase | Tasks | Independent verification |
|---|---:|---|
| Setup and foundations | 12 | Shared infrastructure and persistence |
| US1 — Repository import | 18 | Connection, authorization and scoped import |
| US2 — Inbound synchronization | 10 | Live updates, identity and attribution |
| US3 — Outbound synchronization | 12 | Publishing, conflict protection and read-only enforcement |
| US4 — Management and visibility | 13 | Public status, takeover, pause and unlink |
| Polish and validation | 4 | Metrics and four-provider acceptance |
| **Total** | **69** | |

**Recommended MVP:** US1, limited to isolated initial imports until conflict protection is complete.

All tasks passed checklist-format validation. The document includes dependencies, parallel execution examples and data-model references. Prose-only model fields use documented camelCase names.

Only the requested task-generation step was performed.
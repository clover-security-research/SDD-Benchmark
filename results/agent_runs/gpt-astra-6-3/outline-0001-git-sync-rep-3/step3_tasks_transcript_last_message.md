Generated [tasks.md](specs/001-git-backed-collections/tasks.md) with **68 dependency-ordered tasks**, including 22 parallelizable tasks.

| Phase | Tasks | Independent validation |
|---|---:|---|
| Setup and foundation | 14 | Persistence, authorization and scheduling |
| US1 — Connect a collection | 18 | Scoped initial import and credential checks |
| US2 — Publish through Git | 10 | Live updates, identity preservation and replay safety |
| US3 — Send Outline edits safely | 13 | Batching, conflict preservation and read-only enforcement |
| US4 — Status and ownership recovery | 9 | Access-controlled status, takeover and unlink |
| Polish | 4 | Performance, usability and rollout validation |

**Suggested MVP** — US1, following setup and foundation.

All 68 tasks follow the required checklist format, with sequential IDs, applicable story labels and file paths. The document includes dependency ordering, parallel execution examples and data-model citations.

The outbound timing conflict identified in the research is explicitly recorded for validation. No implementation or other Spec Kit steps were performed.
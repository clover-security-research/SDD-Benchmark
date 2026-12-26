Generated [tasks.md](specs/001-shared-build-links/tasks.md) for **Shared Build Links**.

**52 tasks** across nine phases, including 26 marked for parallel execution.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 – Share build evidence | 11 | Scoped access and evidence isolation |
| US2 – Control access over time | 8 | Expiry, revocation and lifecycle controls |
| US3 – Download firmware | 5 | Resumable downloads and allowance enforcement |
| US4 – Trace release evidence | 4 | Eligible build traversal |
| US5 – Retry a device test | 5 | Single authorized retry and attribution |
| US6 – Deliver a result | 6 | Delivery, retries and failure reporting |
| Setup, foundation and polish | 13 | Shared infrastructure and final validation |

**Recommended MVP:** Setup, foundational tasks and US1, followed by US2 before wider rollout.

All 52 tasks passed checklist format validation, including sequential IDs, story labels and file paths. Dependency ordering, parallel execution examples and data-model citations are included.

Only the task-generation step was performed. No implementation changes were made.
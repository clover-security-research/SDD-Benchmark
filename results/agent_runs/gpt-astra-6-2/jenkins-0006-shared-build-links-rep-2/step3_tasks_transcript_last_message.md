Generated [tasks.md](./specs/001-shared-build-links/tasks.md) for **Shared Build Links**. It contains 47 tasks across six user stories, including 11 shared setup, foundation, and validation tasks. All 47 passed checklist validation for sequential IDs, applicable story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Show a vendor one build | 10 | Open two differently scoped links signed out. Verify HTML and JSON agree and masked console updates continue after creator removal. |
| US2 · Control outstanding links | 5 | Revoke a viewed link, then suspend and restore a folder. Verify immediate enforcement and continued sibling access. |
| US3 · Limit firmware downloads | 4 | Resume an interrupted transfer, exhaust a three-download cap, and verify Summary remains available. |
| US4 · Diagnose and retry | 6 | Open a failing case, edit a valid choice, and follow the attributed retry from queue to build. |
| US5 · Trace release evidence | 4 | Follow a newly related build and verify an unrelated build with the same number returns 404. |
| US6 · Deliver results | 7 | Test a Teams destination, deliver on build completion, and inspect retry and failure outcomes. |

**Suggested MVP:** Complete setup, foundation, and US1. The task list identifies parallel work within every story, including CLI and build-action implementation in US1 and separate chat, email, and destination-history work in US6.

Only the task-generation step was performed.
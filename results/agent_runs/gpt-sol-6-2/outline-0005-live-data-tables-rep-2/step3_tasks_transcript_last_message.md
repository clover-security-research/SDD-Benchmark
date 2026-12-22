Generated and validated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0005-live-data-tables-speckit-20261209-064126-c91404/specs/001-live-data-tables/tasks.md). It contains 41 dependency-ordered tasks. All tasks have sequential IDs, the required labels, and concrete file paths. The checklist cites the constrained fields in the data model.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Workspace connection | 15 | Publish the same authenticated source in two documents, verify result reuse, and confirm the table still loads after a collection move. |
| US2 · Public file link | 6 | Open a custom-domain CSV share signed out and verify projected rows, update time, and local sorting and filtering with zero upstream requests. |
| US3 · Private Google Sheets range | 7 | Verify readers can see the range, edits retain the designated grant, and owner suspension stops credential use while permitting consented reassignment. |
| US4 · Diagnose and repair | 4 | Inspect a sanitized failure, verify stale rows retain their original timestamp, then correct the configuration and refresh. |

The other nine tasks cover setup, shared foundations, and cross-cutting validation. The checklist identifies parallel work in each story, including independent contract tests and settings and editor work where dependencies allow.

**Suggested MVP** — Complete setup, foundations, and US1 to deliver workspace connection publishing and shared result reuse.
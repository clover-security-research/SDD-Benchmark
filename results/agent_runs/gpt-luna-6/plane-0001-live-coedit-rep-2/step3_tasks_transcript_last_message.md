Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0001-live-coedit-speckit-20261222-165305-d5e866/specs/001-live-coedit/tasks.md).

It contains **34 tasks**: 2 setup, 2 foundational, 28 across the seven user stories, and 2 polish tasks.

| Story | Tasks | Independent test criterion |
|---|---:|---|
| US1 — Collaborative editing | 5 | Concurrent edits persist; viewers are read-only; unauthorized users receive no page data. |
| US2 — Presence | 4 | Eligible participants see permitted presence; guest details are filtered; departed participants expire. |
| US3 — Offline sync | 4 | Authorized offline edits merge; revoked edits stay local and show blocked status. |
| US4 — Embeds | 4 | Authorized sources render current content; denied, missing, cyclic, and deep sources show safe placeholders. |
| US5 — Version restore | 4 | Editors can restore a version as a new entry; concurrent changes remain; viewers cannot restore. |
| US6 — PDF export | 4 | Authorized content and approved layouts render; protected sources are excluded; placeholders are safe. |
| US7 — Catch-up | 3 | Clients receive an authorized delta or snapshot without losing local pending edits. |

**Parallel work:** Setup and foundational tasks can each run in parallel. US4 and US5 can proceed independently; US3 can proceed alongside US2 after US1. US6 depends on the US4 resolver, and US7 depends on US3.

**Suggested MVP:** US1. The P1 collaboration release then adds US2 presence and US3 offline sync.

**Format audit:** All tasks use checkboxes, sequential IDs, appropriate story labels, and file paths. No extension hooks were configured; no tests were run.
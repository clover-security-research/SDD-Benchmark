Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261208-165736-9c09c2/specs/001-git-backed-collections/tasks.md) for Git-backed collections. It contains **36 tasks**, with **22 marked parallelizable**. I validated sequential IDs, story labels, file paths, checklist format, and data-model citations.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Link a collection and receive Git changes | 12 | Link a repository, follow the initial import, and verify an external contributor’s push updates an open editor and preserves document identity on rename. |
| US2 · Publish Outline edits back to Git | 7 | Publish, edit, and move a page. Verify Git attribution, preservation of both versions during a conflict, and inbound-only write enforcement. |
| US3 · Inspect and manage a link | 8 | Compare manager, reader, and public status views. Verify takeover after owner suspension and queued-write blocking after disable or unlink. |

The remaining 9 tasks cover setup, shared foundations, and final verification. Parallel work includes provider fixtures, inbound planning and image handling, and lifecycle commands and status projections. New module paths are proposed implementation choices.

**Suggested MVP:** US1, supported by the setup and foundational tasks.
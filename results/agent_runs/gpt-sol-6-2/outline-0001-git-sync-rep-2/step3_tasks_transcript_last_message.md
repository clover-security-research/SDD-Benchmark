Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261208-165737-4d1ae1/specs/001-git-backed-collections/tasks.md) with **35 dependency-ordered tasks**. All tasks passed checklist format validation for checkboxes, sequential IDs, story labels, and file paths.

| Scope | Tasks | Independent check |
|---|---:|---|
| Setup, foundation, and final validation | 11 | |
| US1 — Publish repository documentation | 10 | Import nested docs, then verify that a push applies changes and preserves document identity. Invalid signatures and wrong-branch events leave the cursor unchanged. |
| US2 — Send Outline edits to Git | 7 | Verify batched edits and moves reach Git with editor attribution, and simultaneous edits preserve both versions. |
| US3 — Inspect and manage a link | 7 | Compare manager, reader, and public views, then verify takeover, disable, and unlink with work pending. |

Each story identifies parallel test work in separate files. The proposed MVP is setup, foundation, and US1, validated end to end with an import-only link. New source filenames in the task list are proposed implementation paths.
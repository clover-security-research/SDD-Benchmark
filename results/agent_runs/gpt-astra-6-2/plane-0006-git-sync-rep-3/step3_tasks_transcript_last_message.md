Generated [tasks.md](specs/001-git-sync/tasks.md) for **Git Sync for GitHub and GitLab**. It contains **60 tasks**: 39 across six user stories and 21 for setup, shared infrastructure, validation and release. All 60 passed checklist-format validation for sequential IDs, labels and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Connect a code host | 8 | An admin verifies a private provider using its internal CA, and a project lead browses a personally authorized repository. |
| US2 · Find development work | 9 | An eligible guest sees one cross-project PR and the newest 20 commits. Unlinking freezes only the affected project’s history. |
| US3 · Automate state changes | 6 | A fork PR merge credits the correct actor. Replaying the merge produces no duplicate transition or notification. |
| US6 · Migrate and diagnose | 6 | Concurrent and interrupted migrations reconcile every source row. Replay recovers pending effects, and project logs stay scoped. |
| US4 · Publish review context | 5 | Reference and state changes update the original summary comment. Disabling comments stops writes. |
| US5 · Start code changes | 5 | An editor without a personal grant creates a branch and draft PR through the selected link. |

**Suggested MVP:** setup, foundation and US1, ending with a verified connection and working repository picker. The plan places P1 story US6 ahead of the P2 stories and identifies parallel test work within every story. Only the task-generation step was performed.
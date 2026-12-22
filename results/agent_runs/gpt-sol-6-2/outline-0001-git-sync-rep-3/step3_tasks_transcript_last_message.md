Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261211-172903-c2cbce/specs/001-git-backed-collections/tasks.md) for Git-Backed Collections. All 35 tasks passed checklist format validation, including sequential IDs, phase-appropriate story labels, and repository-relative file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Link and import | 8 | Link a private repository, verify manager-only setup, and import nested Markdown and images with visible progress. |
| US2 · Publish from Git | 5 | Apply successive pushes, preserve identity through a move, archive a tracked removal, and verify live updates and replay safety. |
| US3 · Publish from Outline | 6 | Verify batching and attribution, preserve both versions during a conflict, and enforce From Git only in an open editor. |
| US4 · Status and ownership | 6 | Verify public, reader, and manager visibility, then exercise revocation, takeover, retry, and unlink retention. |

The remaining 10 tasks cover setup, shared prerequisites, and cross-cutting verification. The checklist identifies parallel work in each story, including provider and RPC tests, webhook and inbound worker tests, and lifecycle and share tests.

**Suggested MVP** is setup, foundation, and US1 through the first successful private-repository import.
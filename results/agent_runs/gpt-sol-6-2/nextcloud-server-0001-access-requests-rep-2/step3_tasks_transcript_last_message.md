Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-160808-43a5ad/specs/001-file-access-requests/tasks.md) with 42 dependency-ordered tasks. Verified that every task has a checkbox, sequential ID, applicable story label, and file path.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Request access from a link | 14 | Request Edit, approve View from a notification, reopen the item, then withdraw a separate request through its private status link. |
| US2 · Request higher permissions | 5 | Approve an Edit upgrade from the sidebar and verify the share ID and share count stay the same. |
| US3 · Request access from outside the instance | 6 | Submit email and federated requests while signed out, confirm each decision from email, and verify the resulting share types. |
| US4 · Automatically grant View | 5 | Exercise matching and nonmatching rules, verify mailbox ownership and same-tab delivery, then confirm a removed rule no longer applies. |

The remaining 12 tasks cover setup, foundation, and cross-cutting work. The task list identifies parallel test work for every story and parallel implementation where files and dependencies permit.

**Suggested MVP:** Setup, foundation, and US1. Only `tasks.md` was added.
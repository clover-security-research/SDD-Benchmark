Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0005-audit-streaming-speckit-20261127-211615-8060d4/specs/001-audit-compliance-streaming/tasks.md) with 30 tasks. All entries passed checklist format validation for sequential IDs, story labels, and file paths.

| User story | Tasks | Independent test |
|---|---:|---|
| US1 · Investigate privileged activity | 7 | Compare filtered queries and exports across site and org roles. Verify scope isolation, redaction, and fail-closed capture. |
| US2 · Deliver audit records to a SIEM | 6 | Interrupt a receiver and restart Gitea. Verify scoped backlog recovery, stable event IDs, and destination policy enforcement. |
| US3 · Preserve evidence and verify integrity | 9 | Run cleanup with overlapping holds and pending deliveries. Confirm verification recognizes authorized purges and detects seeded changes. |

Eight tasks cover shared setup, foundations, and release validation. The dependency section identifies work that can run in parallel, including receiver contract tests and transport implementation, and preservation tests and witness client implementation.

US1 is the suggested investigation MVP. Its pilot with default verification also requires the witness and integrity tasks.
Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0005-audit-streaming-speckit-20261127-103203-92154a/specs/001-audit-compliance-streaming/tasks.md) with **36 tasks**. All tasks passed checklist format validation for sequential IDs, story labels, and file paths. Only the task-generation step was performed.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Investigate privileged activity | 11 | Verify durable capture, scoped pagination, secret masking, and export termination after access is revoked. |
| US2 — Stream evidence to a SIEM | 7 | Interrupt one receiver and restart Gitea. Verify independent delivery, stable replay IDs, destination replacement, and TLS and egress enforcement. |
| US3 — Preserve evidence and verify integrity | 8 | Exercise overlapping holds and authorized purges, then verify detection of tampering, including tail deletion. |

The remaining 10 tasks cover setup, shared foundations, and final validation. Each story has parallel test-writing opportunities. In US2, transport implementation can also run alongside outbox storage work.

**Suggested MVP** is setup, foundation, and US1. The checklist schedules the protected journal in the foundation because verification is enabled by default. The on-demand verification interface is scheduled in US3.
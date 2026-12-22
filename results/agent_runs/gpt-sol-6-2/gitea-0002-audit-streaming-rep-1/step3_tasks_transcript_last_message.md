Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0005-audit-streaming-speckit-20261129-211004-828033/specs/001-audit-compliance-streaming/tasks.md) with **33 tasks**. All entries passed checklist validation for sequential IDs, story labels, and file paths.

| User story | Tasks | Independent test |
|---|---:|---|
| US1 — Investigate privileged activity | 10 | Query and export events across two organizations and the instance. Verify attribution, scope, pagination, revocation, and redaction. |
| US2 — Retain and verify audit evidence | 7 | Apply and lift overlapping holds, run cleanup, and verify that authorized purges pass while tampering and rollback are detected. |
| US3 — Forward evidence to a SIEM | 7 | Exercise both transports, interrupt a receiver, restart Gitea, and verify scoped routing, stable IDs, recovery, and egress enforcement. |

Each story identifies contract and regression tests that can be written in parallel. US3 also identifies parallel work on transport and destination lifecycle after the outbox is in place.

The suggested MVP is setup, shared prerequisites, and US1. Only the Spec Kit tasks step was performed.
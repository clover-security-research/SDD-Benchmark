Generated [Support Center tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0009-support-center-speckit-20261209-030413-5aeada/specs/001-support-center/tasks.md) with **37 tasks**. All tasks passed checklist validation for sequential IDs, story labels, and file paths.

| User story | Tasks | Independent test |
|---|---:|---|
| US1 — Collect diagnostics | 12 | Create, inspect, and download an org bundle. Verify cross-org access is denied and legacy instance downloads work. |
| US2 — Share a bundle | 6 | Open and download a bundle while signed out. Verify the three-link limit and denial after revocation, expiry, or deletion. |
| US3 — Apply a signed recipe | 10 | Preview and apply a trusted recipe, verify logging is restored within one minute, and confirm a single scheduled bundle and its requested share result. |

The remaining nine tasks cover setup, shared prerequisites, and release validation. The suggested MVP is **US1 after setup and foundation**. The task list identifies parallel work for each story and proposes paths for new files using Grafana’s existing layout. Only the Spec Kit tasks step was performed.
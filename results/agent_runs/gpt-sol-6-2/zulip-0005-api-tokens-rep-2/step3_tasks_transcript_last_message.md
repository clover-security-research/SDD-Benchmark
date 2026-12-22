Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0010-api-tokens-speckit-20261209-043259-c51fe4/specs/001-api-tokens-connected-apps/tasks.md) with 46 tasks. Verified that every task has a checkbox, sequential ID, applicable story label, and file path. No extension hooks were configured.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 · Issue a scoped credential | 12 | Exercise permitted reads, events and bot posts, and verify that forbidden operations and channels are blocked. |
| US2 · Connect and expand an app | 7 | Claim once, reject a stale review, and verify that expansion preserves the credential. |
| US3 · Rotate without interruption | 7 | Verify signed test delivery, overlap, cutoff and retry exhaustion. |
| US4 · Review and revoke credentials | 5 | Verify immediate revocation, queue invalidation and retained offboarding visibility. |

The other 15 tasks cover setup, foundation and cross-cutting work. The checklist identifies parallel work in every story and recommends **US1 plus its prerequisites** as the MVP.

The checklist follows the specification’s 24-hour manual rotation overlap and assigns reconciliation of the conflicting data-model wording to the first setup task. Only `tasks.md` was created.
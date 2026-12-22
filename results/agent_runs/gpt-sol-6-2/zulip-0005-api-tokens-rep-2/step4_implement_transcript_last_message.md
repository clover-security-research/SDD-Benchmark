Implemented scoped API tokens, connected-app consent and claims, signed rotation, and administrative revocation and activity views. The changes are uncommitted in the working tree.

Passed 656 backend tests, followed by focused compatibility and quota checks. The Node suite, type checks, and lint passed. Chromium verified one-time reveal, scoped event delivery, DM exclusion, and queue invalidation after a grant edit. A local HTTPS receiver verified signed rotation delivery.

[44 of 46 Spec Kit tasks are complete](/data/tmp/ec2-user/agent_worktrees/zulip-0010-api-tokens-speckit-20261209-043259-c51fe4/specs/001-api-tokens-connected-apps/tasks.md). T044 and T046 remain open for the separate Python and JavaScript binding releases and production rollout verification.
Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0011-apps-speckit-20261208-132535-e56320/specs/001-gitea-apps/tasks.md) for Gitea Apps. It contains **50 tasks**, including 10 shared setup, foundation, and release-validation tasks.

| Story | Tasks | Independent validation |
|---|---:|---|
| US1 · Install and run | 12 | Publish a release as the bot on a selected repository. Verify out-of-scope and read-only writes are denied. |
| US2 · Control and stop | 7 | Verify account-local and site-wide cutoff, fresh credentials after restoration, and owner approval for grant expansion. |
| US3 · Events and repository rules | 8 | Verify signed deliveries and retry eligibility, then enforce a required app check on a protected branch. |
| US4 · Manifest registration | 6 | Confirm once, redeem credentials once, and verify expired codes and invalid logos are handled correctly. |
| US5 · Delegated access | 7 | Verify scoped writes and user attribution, then confirm revocation blocks access and refresh. |

The checklist identifies parallel work for each story. US4 can begin after US1 registration and key management, and US5 can begin after US2 provides live authorization and cutoff.

**Suggested MVP** is setup, foundation, and US1. Complete US2 before opening the design-partner beta. I verified all 50 checklist entries for sequential IDs, story labels, and file paths.
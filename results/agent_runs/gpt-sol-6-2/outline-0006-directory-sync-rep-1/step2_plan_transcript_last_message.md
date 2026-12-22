Completed the Spec Kit implementation plan for Directory Sync (SCIM 2.0) through Phase 1. The feature identifier is `001-directory-sync`. The checkout is at detached HEAD `a172a1775`.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/outline-0006-directory-sync-speckit-20261209-064555-c3f9b6/specs/001-directory-sync/plan.md)
- [Research and design decisions](/data/tmp/ec2-user/agent_worktrees/outline-0006-directory-sync-speckit-20261209-064555-c3f9b6/specs/001-directory-sync/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/outline-0006-directory-sync-speckit-20261209-064555-c3f9b6/specs/001-directory-sync/data-model.md)
- [SCIM provider contract](/data/tmp/ec2-user/agent_worktrees/outline-0006-directory-sync-speckit-20261209-064555-c3f9b6/specs/001-directory-sync/contracts/scim.md) and [workspace management contract](/data/tmp/ec2-user/agent_worktrees/outline-0006-directory-sync-speckit-20261209-064555-c3f9b6/specs/001-directory-sync/contracts/management.md)
- [Validation guide](/data/tmp/ec2-user/agent_worktrees/outline-0006-directory-sync-speckit-20261209-064555-c3f9b6/specs/001-directory-sync/quickstart.md)

The plan selects PostgreSQL as the source of truth for provisioning and credential state, with Redis for rate limiting and cross-node notifications. It also flags a cloud rollout dependency: this checkout’s static plan value cannot determine workspace eligibility.

I verified all six artifacts and their local links. Provider and runtime validation are scheduled for implementation.
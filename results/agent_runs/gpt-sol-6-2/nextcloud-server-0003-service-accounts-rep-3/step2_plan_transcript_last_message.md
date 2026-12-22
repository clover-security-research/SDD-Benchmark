Completed the Service Accounts implementation plan through Spec Kit Phase 1. Spec Kit resolved the feature branch label as `001-service-accounts`. The Git checkout is detached.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261209-003430-8ed4bf/specs/001-service-accounts/plan.md)
- [Research decisions](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261209-003430-8ed4bf/specs/001-service-accounts/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261209-003430-8ed4bf/specs/001-service-accounts/data-model.md)
- [Interface contract](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261209-003430-8ed4bf/specs/001-service-accounts/contracts/service-accounts.md)
- [Validation quickstart](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261209-003430-8ed4bf/specs/001-service-accounts/quickstart.md)

The design reuses Nextcloud’s app-password flow, preserves user IDs during conversion, and uses browser confirmation for Scan to me. Conversion of accounts with password-bound encryption remains subject to live verification that file access survives. Runtime validation belongs to the implementation phase.
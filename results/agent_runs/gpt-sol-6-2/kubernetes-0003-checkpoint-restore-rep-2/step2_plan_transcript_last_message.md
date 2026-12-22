Completed Phase 1 planning for `001-checkpoint-restore-api`. The Git checkout is detached.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261209-013904-d5961c/specs/001-checkpoint-restore-api/plan.md)
- [Research and design decisions](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261209-013904-d5961c/specs/001-checkpoint-restore-api/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261209-013904-d5961c/specs/001-checkpoint-restore-api/data-model.md)
- [API, CLI, and runtime contracts](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261209-013904-d5961c/specs/001-checkpoint-restore-api/contracts/interfaces.md)
- [Validation quickstart](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261209-013904-d5961c/specs/001-checkpoint-restore-api/quickstart.md)

The plan selects UID-bound restore grants and an additive per-container CRI operation. Compatible destination runtime support is a prerequisite for end-to-end restore validation. The artifact links were verified, and no extension hooks were configured.
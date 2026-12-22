Completed the Spec Kit planning step for `001-audit-compliance-streaming`. The checkout is detached at `23836eb610`.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/gitea-0005-audit-streaming-speckit-20261127-103203-92154a/specs/001-audit-compliance-streaming/plan.md)
- [Research and design decisions](/data/tmp/ec2-user/agent_worktrees/gitea-0005-audit-streaming-speckit-20261127-103203-92154a/specs/001-audit-compliance-streaming/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/gitea-0005-audit-streaming-speckit-20261127-103203-92154a/specs/001-audit-compliance-streaming/data-model.md)
- [Interface contracts](/data/tmp/ec2-user/agent_worktrees/gitea-0005-audit-streaming-speckit-20261127-103203-92154a/specs/001-audit-compliance-streaming/contracts/interfaces.md)
- [Validation quickstart](/data/tmp/ec2-user/agent_worktrees/gitea-0005-audit-streaming-speckit-20261127-103203-92154a/specs/001-audit-compliance-streaming/quickstart.md)

The plan builds on Gitea’s existing audit service and specifies dedicated compliance tables, durable per-destination delivery, and an independently administered integrity journal. The repository constitution is an unfilled template, so the plan uses the repository’s development guides as its design gates. Implementation and runtime validation remain for later steps.
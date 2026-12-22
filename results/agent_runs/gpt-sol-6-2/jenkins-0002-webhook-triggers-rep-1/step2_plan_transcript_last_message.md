Completed the Spec Kit implementation plan for inbound webhook triggers, using the Jenkins core structure and conventions. Spec Kit identified the feature branch as `001-inbound-webhook-triggers`. The checkout is at detached HEAD.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/jenkins-0002-webhook-triggers-speckit-20261208-175300-1cfb05/specs/001-inbound-webhook-triggers/plan.md)
- [Research decisions](/data/tmp/ec2-user/agent_worktrees/jenkins-0002-webhook-triggers-speckit-20261208-175300-1cfb05/specs/001-inbound-webhook-triggers/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/jenkins-0002-webhook-triggers-speckit-20261208-175300-1cfb05/specs/001-inbound-webhook-triggers/data-model.md)
- [Ingress and callback contract](/data/tmp/ec2-user/agent_worktrees/jenkins-0002-webhook-triggers-speckit-20261208-175300-1cfb05/specs/001-inbound-webhook-triggers/contracts/ingress-and-callback.md) and [management contract](/data/tmp/ec2-user/agent_worktrees/jenkins-0002-webhook-triggers-speckit-20261208-175300-1cfb05/specs/001-inbound-webhook-triggers/contracts/management.md)
- [Validation quickstart](/data/tmp/ec2-user/agent_worktrees/jenkins-0002-webhook-triggers-speckit-20261208-175300-1cfb05/specs/001-inbound-webhook-triggers/quickstart.md)

The plan records the chosen query-signature format, callback retry policy, and restart recovery behavior. An admitted target whose queue item and run cannot be recovered is recorded as aborted to prevent duplicate builds.

Verified all six documents and their relative file links. Runtime validation remains for the implementation step.
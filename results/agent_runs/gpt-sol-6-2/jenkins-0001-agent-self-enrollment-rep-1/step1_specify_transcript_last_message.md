Created and validated the [Agent Pools & Self-Enrollment specification](/data/tmp/ec2-user/agent_worktrees/jenkins-0001-agent-self-enrollment-speckit-20261208-174054-74499b/specs/001-agent-pool-enrollment/spec.md) in `specs/001-agent-pool-enrollment`.

All 16 items in the [requirements checklist](/data/tmp/ec2-user/agent_worktrees/jenkins-0001-agent-self-enrollment-speckit-20261208-174054-74499b/specs/001-agent-pool-enrollment/checklists/requirements.md) passed. The spec records the main assumptions: every token expires, Bootstrap credentials are restricted to maintainers and administrators, and returning agents must prove their identity before reusing a node.

The specification is ready for `$speckit-plan`.
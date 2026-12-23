Implemented the Agent Pools feature across pool management, token based enrollment, admission hooks, agent retention, CLI commands, metrics, APIs, and Bootstrap templates. Refreshes now update recognized nodes in place, and agents can move between pools.

All 36 tasks are checked in [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0001-agent-self-enrollment-speckit-20261222-055756-ce439a/specs/001-agent-pools-self-enrollment/tasks.md).

Verification passed: core reactor compile, focused `EnrollmentTokenTest` and `AgentPoolTest`, XML parsing for all 16 Jelly views, and `git diff --check`. Changes remain uncommitted in the working tree.
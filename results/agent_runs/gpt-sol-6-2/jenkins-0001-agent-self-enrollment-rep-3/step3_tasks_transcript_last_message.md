Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0001-agent-self-enrollment-speckit-20261208-175121-fd8399/specs/001-agent-pool-enrollment/tasks.md) with **40 dependency-ordered tasks**.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Launch and enroll | 10 | Boot from a template and start a matching build within 60 seconds. Verify unlabelled jobs stay off pooled agents. |
| US2 · Delegate pool operations | 6 | Verify scoped delegation, credential-free read views, and revocation that blocks new enrollment while existing agents stay connected. |
| US3 · Admit, rebuild, and transfer | 7 | Verify inventory decisions, identity-preserving rebuilds, and transfers that preserve source membership on failure. |
| US4 · Operate and observe | 7 | Verify CLI credential management, offline retirement with Keep, sanitized diagnostics, and pool deletion. |

The remaining 10 tasks cover setup, foundation, and cross-cutting validation. The checklist identifies parallel work in the foundation and each story, including separate harness tests, admission and move-approval services, and CLI, housekeeping, and telemetry work.

**Suggested MVP** — Complete setup, foundation, and US1 for the launch-to-build demonstration. Add US2 to complete both P1 stories.

Verified that all 40 entries have unchecked boxes, sequential IDs, applicable labels, and explicit file paths. The task list uses proposed filenames within the plan’s packages and cites model fields by their documented names. No implementation was performed.
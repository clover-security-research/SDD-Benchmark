Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0001-agent-self-enrollment-speckit-20261208-175019-e0fad8/specs/001-agent-pool-enrollment/tasks.md) for Agent Pools & Self-Enrollment. All 27 tasks passed checklist-format validation for checkboxes, sequential IDs, story labels, and file paths. Only the task-generation step was run.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Delegate pool ownership | 6 | Verify scoped maintainer edits, administrator-only controls, and deletion cleanup. |
| US2 — Bootstrap and rebuild agents | 6 | Start a matching build within 60 seconds, then rebuild and move the agent while preserving its record and workspace. |
| US3 — Control and audit admission | 5 | Race a one-use token, exercise hook outcomes, and verify revocation, rotation overlap, and credential redaction. |
| US4 — Discover capacity and operate a fleet | 4 | Compare UI and JSON/XML views, verify labeled scheduling, and confirm retention preserves kept agents. |

The remaining 6 tasks cover setup, shared foundations, documentation, and cross-cutting validation. The task list identifies parallel work within each story, including bootstrap templates alongside identity modeling and the admission client alongside manual token operations. New class and view paths were selected within the plan’s module layout.

**Suggested MVP** — Complete setup, foundations, and US1 to deliver delegated pool management. US2 adds the first self-enrollment increment.
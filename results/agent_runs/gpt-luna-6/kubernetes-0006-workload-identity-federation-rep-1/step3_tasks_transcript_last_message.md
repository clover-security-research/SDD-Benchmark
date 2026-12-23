Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0006-workload-identity-federation-speckit-20261222-140308-e89269/specs/001-workload-identity-federation/tasks.md).

- **32 tasks:** 7 for US1, 3 for US2, 4 for US3, and 8 for US4; the remaining 10 cover setup, foundation, and polish.
- **15 tasks** are marked parallelizable.
- **Independent checks:** US1 verifies matching and rejected tokens; US2 verifies cross-namespace identity, permissions, and revocation; US3 verifies subject rules and claim mappings; US4 verifies readiness, recent-use status, kubectl output, identity review, audit, and metrics.
- **Suggested MVP:** Setup and foundational work, then US1.
- **Format:** Checklist structure, sequential IDs, story labels, and file paths validated.

No extension hooks were registered. I did not run implementation tests; this step generated and structurally validated the task list.
Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261222-072131-05bb00/specs/001-image-verification-policy/tasks.md:1).

- **37 tasks** total: US1 14, US2 2, US3 6, US4 5; the remaining 10 cover setup, foundation, and polish.
- **Parallel work:** 17 tasks are marked parallelizable. After US1, US2, US3, and US4 can proceed independently.
- **Independent criteria:** US1 verifies enforcement, digest resolution, scope, and unchanged Pods; US2 verifies warning/audit behavior and promotion to enforcement; US3 verifies delegated trust, rotation, and policy boundaries; US4 verifies keyless identities and both outage behaviors.
- **Suggested MVP:** US1, after setup and foundational tasks.
- **Format check:** All 37 tasks have sequential IDs, checklist format, and file paths; modeled constrained fields are cited. No `after_tasks` hooks are registered.

Only the task-generation step was performed.
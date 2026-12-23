Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0003-workload-identity-speckit-20261222-041506-181693/specs/001-workload-identity/tasks.md).

- **Total:** 46 tasks — 3 foundational, 13 for US1, 10 for US2, 3 for US3, 13 for US4, and 4 polish tasks.
- **Independent checks:** US1 exchanges a valid identity and uses its credential; US2 configures and checks a policy with authorized access; US3 returns actionable details for a failed claim; US4 exposes authorized history and confirms disabled settings block exchanges.
- **Parallel work:** Separate OIDC, policy, and authn tests; separate SQL, API, and frontend tests; US1 and US2 after the foundation; US3 and US4 after US1.
- **Suggested MVP:** Foundation plus US1, validated with a seeded trust policy. US2 adds manager-facing policy setup.
- **Format:** All tasks have sequential IDs and follow the checklist format, with story labels and file paths where required.
- **Hooks:** No `.specify/extensions.yml` was present, so no hooks were registered or run.
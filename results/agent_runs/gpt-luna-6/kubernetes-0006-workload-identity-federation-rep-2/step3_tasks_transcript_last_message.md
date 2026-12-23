Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0006-workload-identity-federation-speckit-20261222-140308-db2498/specs/001-workload-identity-federation/tasks.md:1).

- **27 tasks**: 8 foundational, 5 for US1, 4 for US2, 3 for US3, 2 for US4, 4 for US5, and 1 polish task.
- **Independent criteria**: US1 accepts valid issuer tokens as the ServiceAccount and rejects invalid tokens; US2 requires exact cross-namespace consent and enforces the namespace cap; US3 supports internal issuers and reports fetch failures; US4 validates claims and applies mappings; US5 exposes readiness, subject history, and federation identity in inspection and audit surfaces.
- **Parallel work**: T001/T002, US1’s create command and verifier, US2’s consent parsing and namespace limit, US4’s validation and mappings, and US5’s status, describe, and metrics tasks can be split across files. US3’s tasks are sequential.
- **Suggested MVP**: Foundational tasks plus US1.
- **Format check**: All 27 tasks use checkboxes, sequential IDs, required story labels, and file paths. No extension file was present, so hooks were skipped.
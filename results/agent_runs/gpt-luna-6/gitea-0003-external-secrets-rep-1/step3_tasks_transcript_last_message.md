Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-013735-5683ab/specs/001-external-secret-backends/tasks.md).

- **Tasks:** 36 total — US1: 8, US2: 6, US3: 8, US4: 4; 10 shared setup, foundational, and polish tasks.
- **Parallel work:** 18 tasks are marked parallelizable. US1 and US2 can proceed together after foundational work; separate model, provider, and test files provide additional parallel opportunities.
- **Independent criteria:** Each story has its own test criteria covering connection and grant management, job resolution, freshness and lease lifecycle, or passthrough access.
- **MVP:** US1 delivers connection and policy management; US1 plus US2 is needed for end-to-end workflow secret resolution.
- **Format:** All tasks have sequential IDs, checklist syntax, applicable story labels, and file paths. No extension hooks were registered. Tests were not run.
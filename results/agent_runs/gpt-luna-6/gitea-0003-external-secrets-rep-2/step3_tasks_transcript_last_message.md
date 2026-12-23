Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-014310-802b17/specs/001-actions-external-secrets/tasks.md).

- **19 tasks total:** 2 setup, 2 foundational, 4 for US1, 4 for US2, 4 for US3, 2 for US4, and 1 polish task.
- **Parallel work:** Setup tasks T001–T002; foundational tasks T003–T004; US1 tasks T006–T008 after T005; and US3 tasks T013–T014. US2 and US4 are ordered by dependencies.
- **Independent criteria:** US1 verifies owner management and policy denial; US2 verifies masked delivery and fail-closed denial; US3 verifies rotation, cache expiry, and lease cleanup; US4 verifies scoped passthrough and denial cases.
- **Suggested MVP:** US1 plus US2, covering connection setup through job secret delivery.
- **Validation:** Confirmed sequential IDs, checklist format, story labels, data-model citations, and independent criteria. No extension hooks were registered. Test tasks were omitted because the specification does not explicitly request them.
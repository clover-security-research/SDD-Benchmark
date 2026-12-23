Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013317-fb8db6/specs/001-audit-log-streaming/tasks.md).

It contains **38 tasks**: 6 foundational, 9 for US1, 9 for US2, 6 for US3, 5 for US4, and 3 polish tasks.

- **US1:** Verify scoped web/API search, matching results, complete paging, and export.
- **US2:** Verify secure delivery, correct destination routing, retries, stable IDs, and health recovery.
- **US3:** Verify held records survive cleanup and integrity checks detect changes.
- **US4:** Verify nested redaction, service-account policy, settings permissions, and inactive-state reporting.

Parallel work includes independent story tests, separate destination and outbox models, and story work after the shared foundation. **Suggested MVP:** the foundation plus US1.

Checklist format, sequential IDs, story labels, paths, and data-model citations validated. No extension hooks were registered.
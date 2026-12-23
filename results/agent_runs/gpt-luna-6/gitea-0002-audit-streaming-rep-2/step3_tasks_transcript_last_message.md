Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013405-e72f0b/specs/001-audit-streaming/tasks.md).

- **27 tasks:** US1: 4, US2: 7, US3: 5, US4: 5; the other 6 cover prerequisites and polish.
- **Independent checks:** US1 verifies durable event recording, authorized queries, and NDJSON export; US2 verifies secure delivery, retries, and health; US3 verifies retention, holds, and integrity findings; US4 verifies redaction across representations and service-account policy.
- **Parallel work:** Separate API and web surfaces, distinct model areas, and independent story work after prerequisites are complete, subject to the listed dependencies.
- **Suggested MVP:** Complete the foundation and US1.
- **Format:** Checklist syntax, sequential IDs, story labels, and file paths validated.
- **Hooks:** Skipped; `.specify/extensions.yml` is absent. No test tasks were added because the spec does not explicitly request them.
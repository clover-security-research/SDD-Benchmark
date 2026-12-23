Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0006-support-center-speckit-20261222-055730-46fb44/specs/001-support-center/tasks.md) with **38 tasks**.

- **By story:** US1: 8, US2: 5, US3: 7, US4: 5, US5: 4. The other 9 cover setup, shared foundations, and polish.
- **Independent checks:** US1 creates, inspects, and downloads an org bundle; US2 verifies signed-out sharing and denial after revocation; US3 verifies recipe review, bounded execution, scheduled bundle creation, and override recovery; US4 verifies publisher trust is isolated by scope and removal blocks future trust; US5 verifies instance bundle creation and legacy request compatibility while org users remain isolated.
- **Parallel work:** Setup tasks can run concurrently; US1 and US4 can start after foundations; test files and independent connectivity implementations can be split across contributors.
- **Suggested MVP:** US1 after setup and foundational tasks.
- **Format:** All 38 tasks passed checklist-format and sequential-ID validation, with story labels and file paths.

No extension hooks were registered. I did not run tests; this step generated the task plan only.
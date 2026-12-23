Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0004-scheduled-backups-speckit-20261222-162021-a23aa5/specs/001-scheduled-backups/tasks.md).

- **49 tasks total**: US1: 14, US2: 9, US3: 11; the rest cover setup, foundations, and polish.
- **Parallel work** is identified for independent model, archive, verification, UI, notification, and cleanup tasks. The three stories can proceed after the foundational phase, with coordination needed on shared files.
- **Independent criteria**: US1 produces a signed archive and successful run record; US2 restores valid archives while preserving identity and rejects tampering before workspace changes; US3 lets eligible managers maintain schedules while other collection readers see backup time only.
- **Suggested MVP**: User Story 1.
- **Format check**: All tasks have checkboxes, sequential IDs, applicable labels, and file paths.
- No extension hooks were registered. Separate test tasks were omitted because the feature spec does not explicitly request test-first work.
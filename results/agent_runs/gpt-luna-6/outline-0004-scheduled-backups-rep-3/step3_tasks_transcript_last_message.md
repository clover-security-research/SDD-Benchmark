Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0004-scheduled-backups-speckit-20261222-200352-5cb235/specs/001-scheduled-backups/tasks.md).

- **Total:** 50 tasks — US1: 17, US3: 10, US2: 11; setup, foundation, and polish: 12.
- **Independent checks:** US1 verifies a signed archive and schedule-specific retention; US3 verifies identity-preserving restore and no writes on integrity failure; US2 verifies shared manager access, viewer-only status, and failure notifications.
- **Parallel work:** Identified across setup, storage, scheduling, archive/restore, notifications, cleanup, and collection status.
- **Suggested MVP:** US1, connecting storage and producing signed, retained scheduled archives.
- **Format:** Confirmed sequential task IDs, checklist format, story labels in story phases, and file paths on all task rows.
- **Hooks:** No `.specify/extensions.yml` was present. No tests were run; this step generated the task list only.
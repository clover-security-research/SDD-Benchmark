Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0002-folder-feeds-speckit-20261222-111743-da2dd2/specs/001-folder-feeds/tasks.md).

It contains **45 tasks**, with sequential IDs and valid checklist formatting:

- US1: 8 tasks; independently verify imports, permissions, errors, progress, and filename collisions.
- US2: 9 tasks; verify scheduled runs, changed and unchanged content, version history, and failure pausing.
- US3: 6 tasks; verify shared feed management, credential privacy, and file deletion behavior.
- US5: 5 tasks; verify admin settings, their effects, and audit redaction.
- US4: 3 tasks; verify triggers, signatures, overrides, paused feeds, and rate limits.
- US6: 2 tasks; verify responsibility pauses, handoff, notifications, and takeover.

Parallel opportunities are identified for separate PHP and UI tests and independent service work. The suggested MVP is shared persistence and foundational services plus US1. The task notes also preserve the research recommendation to discuss the cross app design in a project ticket before implementation.

No extension hooks were configured. Tests were not run; this step generated the task document only.
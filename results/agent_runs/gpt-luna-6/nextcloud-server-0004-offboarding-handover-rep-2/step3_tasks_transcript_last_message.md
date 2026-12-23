Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0004-offboarding-handover-speckit-20261222-140308-2c839d/specs/001-offboarding-handover/tasks.md).

It contains **72 tasks**: US1 10, US2 12, US3 17, US4 12, and US5 9; the remaining 12 cover setup, foundation, and polish. All tasks have sequential IDs and passed checklist-format validation. Every field in `data-model.md` is explicitly cited in an implementing task.

**Parallel opportunities:** app setup tasks, independent story test files, Files Trashbin and Versions adapters, and separate cutoff integrations such as account access, reporting, and DAV.

**Independent test criteria:** US1 verifies plan permissions, notices, edits, cancellation, and cutoff timing; US2 verifies preview access, personal-folder privacy, downloads, and notes; US3 verifies ordered cutoff, transfer, reporting, and retry; US4 verifies signed HR events, idempotence, polling, and callbacks; US5 verifies audit visibility, user activity, and opt-in aggregate telemetry.

**Suggested MVP:** US1, after the setup and foundational tasks, including maintainer alignment on the integration seams. No extension hooks were configured. I validated task structure and data-model citations; I did not run implementation tests.
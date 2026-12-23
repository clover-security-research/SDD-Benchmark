Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013510-305f0c/specs/001-audit-compliance-streaming/tasks.md).

- **24 tasks total**: setup 3, foundational 2, polish 1.
- **By story**: US1 5, US2 3, US3 5, US4 5.
- **Parallel opportunities**: US1 action-domain instrumentation; US3 destination validation and outbox work; US4 retention and integrity work.
- **Independent criteria**: US1 verifies event attribution, safe redaction, and service-account rules; US2 verifies scoped search and matching NDJSON export; US3 verifies delivery formats, retries, health, and egress policy; US4 verifies hold-aware cleanup and integrity detection.
- **Suggested MVP**: US1, after setup and foundational tasks.
- **Format**: All 24 tasks passed checklist, sequential ID, label, and file-path validation. No test tasks were added because the spec does not request them.
- **Hooks**: No `.specify/extensions.yml` exists, so no post-task hooks were registered.
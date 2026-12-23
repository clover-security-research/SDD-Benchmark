Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261222-081121-f696d9/specs/001-container-checkpoint-restore/tasks.md).

It contains **37 tasks**: US1 11, US2 5, US3 2, US4 5, US5 4, US6 2; the remaining 8 are setup, foundational, and polish tasks. Each story has an independent verification criterion. Parallel work is identified for setup, CLI and controller work, kubelet runtime and Pod-sync work, store storage and probes, archive download and streaming, and import CLI and reconciliation.

**Suggested MVP:** complete setup and foundational work, then US1 for capture and storage.

All 37 tasks passed checklist-format, unique-ID, and sequential-ID checks. No extension hooks are configured. Test-writing tasks were omitted because the feature specification does not request them.
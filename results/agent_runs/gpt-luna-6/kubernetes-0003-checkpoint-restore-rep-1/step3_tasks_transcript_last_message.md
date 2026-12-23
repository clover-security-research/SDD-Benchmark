Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261222-080442-9cd410/specs/001-container-checkpoint-restore/tasks.md).

- **38 tasks total**: US1 7, US2 6, US3 5, US4 3, US5 3; the other 14 cover setup, foundation, and polish.
- **Parallel work**: API types and feature gate can start alongside archive client work after dependency setup. The two store implementations can run in parallel; P1 stories can proceed concurrently after the foundation, with integration depending on their shared interfaces.
- **Independent criteria**: US1 capture and restore without cold-start fallback; US2 usable and failing store diagnostics; US3 forensic download, retention, and `Never` policy enforcement; US4 compatible archive import and restore; US5 source stops only after verified upload.
- **MVP**: US1, after setup and foundational tasks.
- **Format**: All tasks have checkboxes, sequential IDs, required story labels, and file paths. Whitespace check passed. No extension hooks were registered.
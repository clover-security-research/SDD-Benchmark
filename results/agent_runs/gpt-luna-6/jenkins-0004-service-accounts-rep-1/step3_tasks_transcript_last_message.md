Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261222-064803-4a1757/specs/001-service-accounts/tasks.md).

It contains **34 tasks**: 1 setup, 5 foundational, 5 for US1, 3 for US2, 10 for US3, 5 for US4, 3 for US5, and 2 polish tasks.

**Independent acceptance checks** cover scoped account access (US1), token creation and revocation (US2), trusted identity exchange and rejection cases (US3), exchange diagnostics and build attribution (US4), and immediate credential invalidation after lifecycle or policy changes (US5).

The suggested MVP is **US1 + US2**, so a created account can be exercised with a static token. Parallel work is identified for claim normalization and provider refresh, and for build attribution and metrics. Format validation confirmed sequential IDs, checkboxes, paths on all tasks, and story labels on story tasks. No extension hooks were registered.
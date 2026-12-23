Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0005-namespaced-admission-webhooks-speckit-20261222-140308-17fba9/specs/001-namespaced-admission-webhooks/tasks.md).

- **42 tasks total:** US1 8, US2 6, US3 4, US4 6, US5 8; the rest cover setup, foundations, and polish.
- **Parallel work:** Story test tasks use separate files where possible. After US1, US2, US3, and US4 can proceed independently; US5’s coverage-count work depends on US2.
- **Independent criteria:** US1 checks namespace-admin management, human and service-account decisions, and limits. US2 checks current-label coverage, new namespaces, and exclusions. US3 checks platform/team ordering and preserved platform rejection. US4 checks endpoints, TLS, redirects, and secret redaction. US5 checks errors, pause/resume, status, events, and audit.
- **Suggested MVP:** US1.
- **Format check:** All 42 tasks passed checklist and sequential-ID validation, include file paths, and use story labels where required. No extension hooks were registered.
Implemented the Support Center feature across the backend, frontend, persistence, and configuration. All tasks in [tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0006-support-center-speckit-20261222-054611-6fdb93/specs/001-support-center/tasks.md) are checked off.

This includes scoped bundles, bounded connectivity checks, share lifecycle, signed recipes, audit and usage reporting, and cross-replica logger notifications with SQL reconciliation fallback. Changes are in the working tree and uncommitted.

**Validation passed:** targeted Go feature and API tests, server and generated Wire package compilation, six frontend suites (11 tests), TypeScript checking, `make gen-go`, and `git diff --check`.

The full API suite has an unrelated existing failure in `TestIntegrationCallResource` involving a plugin `node_modules` symlink; targeted Support Center API regressions passed.
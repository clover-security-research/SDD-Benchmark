Implemented all T001–T029 and marked them complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0001-deployment-environments-speckit-20261222-011245-056c1d/specs/001-deployment-environments/tasks.md).

This adds repository environments, scoped secrets and variables, approval and ref protections, wait timers, reviewer notifications, safe retries, deployment history, and tamper-evident audit events. Swagger and OpenAPI specs were regenerated.

Validation passed: `make lint-go`, `make lint-templates`, `make generate-swagger`, and uncached tests for the affected model, migration, service, API, runner, and settings packages. `git diff --check` is clean. Changes remain uncommitted.
Implemented the External Secrets for Actions feature and marked all 30 tasks complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-014335-ec8bfe/specs/001-external-secrets-actions/tasks.md).

The changes add Vault and AWS Secrets Manager connections, organization policies and management UI/API, job-scoped secret resolution and passthrough, encrypted lease handling, metadata-only audit records and job summaries, and a disabled-by-default feature setting.

Validation passed: `make build`, `make lint-go`, `make lint-templates`, `make lint-json`, Swagger generation and validation, and focused parser, provider/cache/lease, and migration tests. Changes remain uncommitted and unpushed.
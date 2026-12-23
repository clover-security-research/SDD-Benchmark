Implemented the Rulesets and Push Protection feature across settings, persistence and migrations, receive and merge enforcement, bypass requests, external checks, Rule Insights, metrics, audits, and UI. All 63 tasks are checked in [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0006-rulesets-speckit-20261222-024841-36751d/specs/001-ruleset-push-protection/tasks.md).

Validation passed: `make build`, Go, JavaScript, and template lint, focused model/service tests, and integration checks for push protection, bypass review, Insights, PR approval gating, and Actions bypass. `git diff --check` is clean.

The browser-based Vitest tests could not run because the environment is missing `libnspr4.so`. No commit or push was made.
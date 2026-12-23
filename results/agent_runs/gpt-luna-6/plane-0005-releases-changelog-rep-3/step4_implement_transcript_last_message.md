Implemented the Releases and Public Changelog feature across the API, Web, Space, and shared services. All 56 tasks are marked complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0005-releases-changelog-speckit-20261222-200352-6850b8/specs/001-releases-public-changelog/tasks.md).

Validation passed: frontend type checks and builds, Django system and migration checks, Ruff, `git diff --check`, and the focused API tests (7 passed). The migrations were generated, but not applied because PostgreSQL is unavailable locally.

The automatic command review rejected removing the 891 MB `.pnpm-store` cache because `rm -rf` was not permitted; I left it untouched. No commit or push was made.
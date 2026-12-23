Implemented Git Sync across the API, provider integrations, workspace and project settings, Development panels, diagnostics, and legacy migration. All 45 tasks are checked in [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0006-git-sync-speckit-20261222-200352-fecdb9/specs/001-git-sync/tasks.md).

Validation passed: web production build and typecheck, Django system and migration checks, Ruff, Oxlint, formatting, and 11 focused security tests. The web commands warned that the environment has Node 22.20.0 while the repository requires 22.22.0 or newer; the build and typecheck still completed. Migration checks also warned that local PostgreSQL was unavailable for checking migration history; Django reported no model changes.

Changes are left in the working tree, uncommitted.
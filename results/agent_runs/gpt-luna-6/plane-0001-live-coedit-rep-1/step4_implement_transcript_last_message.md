Completed all 21 tasks and marked them complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0001-live-coedit-speckit-20261222-164414-41e093/specs/001-live-coedit/tasks.md).

Implemented collaboration access and awareness, offline sync and recovery, live embeds, version restore, and PDF export layouts. Added the export-layout API and migration.

**Verification:** Web type checking and builds for web, live, and editor passed. The focused API tests passed (2 tests); Ruff and Python compilation passed. The migration check reported no changes, though it couldn’t connect to the local PostgreSQL server. Builds succeeded despite the environment’s Node 22.20.0 being below React Router’s stated 22.22.0 requirement.
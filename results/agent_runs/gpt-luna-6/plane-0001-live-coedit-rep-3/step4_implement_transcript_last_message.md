Implemented the feature across the API, live service, editor, web, admin, and Space, and checked off all 28 tasks in [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0001-live-coedit-speckit-20261222-165725-dcf3b2/specs/001-live-co-edit/tasks.md). This includes offline catch-up and recovery, collaboration awareness and access rechecks, embed resolution, version restore with conflict handling, and PDF templates and export.

**Validation:** builds and type checks passed for Live, Editor, Web, Admin, and Space. The focused live tests passed (3); API template tests passed (7); API lint and `git diff --check` passed. The broader live suite has an integration test that requires `API_BASE_URL` and `LIVE_SERVER_SECRET_KEY`, which weren’t configured here. The available Node version is 22.20; the repository requests 22.22, though builds and type checks completed.

**Scope note:** Space currently publishes issue boards and has no published-page renderer or page-archive caller in the API exporter. I added a Space PDF handoff through the live export endpoint; the existing issue export formats remain unchanged.

Changes remain in the working tree; nothing was committed or pushed.
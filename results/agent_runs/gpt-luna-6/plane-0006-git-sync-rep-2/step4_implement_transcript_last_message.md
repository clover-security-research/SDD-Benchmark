Implemented the Git Sync feature across the API, provider integrations, persistence, and web settings. All 50 tasks are checked in [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0006-git-sync-speckit-20261222-200352-1b11ac/specs/001-git-sync/tasks.md).

**Verification:** The backend suite passed 1,732 tests; the final focused Git Sync run passed 35 tests. Web type checking and production build passed, Git Sync Python lint passed, and Django reported no migration changes.

OpenAPI generation ran, but `--validate` reported an unrelated existing attachment-schema error. Live calls to GitHub or GitLab were not run because provider credentials weren’t available; provider behavior is covered by tests.

Changes remain in the working tree; nothing was committed or pushed.
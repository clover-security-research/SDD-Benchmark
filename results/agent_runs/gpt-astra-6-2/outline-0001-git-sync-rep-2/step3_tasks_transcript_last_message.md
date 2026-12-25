Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261223-220014-639c28/specs/001-git-backed-collections/tasks.md) for Git-Backed Collections. All **44 tasks** have sequential IDs, checkboxes, file paths, and the appropriate story labels. Eleven tasks cover shared setup, foundations, and final validation.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Publish from Git | 14 | Import a private GitLab folder, then verify a rename preserves identity, an edit appears live, a removal archives the page, and replay adds no revision. |
| US2 · Send edits to Git | 10 | Verify the fixed export window, commit attribution, file moves, recoverable conflicts, and read-only enforcement. |
| US3 · Inspect sync status | 4 | Compare manager, reader, and public-share views after success and failure. Verify diagnostics respect each viewer’s access. |
| US4 · Govern a link | 5 | Exercise offboarding, takeover, pause, resume, and unlink while writes are pending. |

**Suggested MVP:** setup, foundations, and US1 through T023. After that checkpoint, US2 and US3 can proceed in parallel. The task list also identifies parallel work within each story.

The plan preserves the fixed 60-second export window and calls for measuring the additional time until Git acknowledges the write. No extension hooks were configured. Only the task-generation step was performed.
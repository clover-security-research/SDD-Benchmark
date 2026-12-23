Implemented the Git-backed collections feature and marked all 48 tasks complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261222-153505-35af69/specs/001-git-backed-collections/tasks.md).

The changes add Git link persistence and APIs, bounded repository access, webhook reconciliation, inbound and outbound sync, image imports, conflict handling, Git-only protections, status UI, and workspace lifecycle controls. Changes remain uncommitted.

**Validation:** `yarn tsc --noEmit` and `yarn build` passed. Focused Vitest tests passed (9 tests across four files); the diagnostic test passed again after a final redaction change. Oxlint passed with warnings in existing files. No live Git-host integration or database migration was run.
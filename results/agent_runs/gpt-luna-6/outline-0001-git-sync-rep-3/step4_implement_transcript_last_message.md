Implemented the Git-backed collections feature: provider adapters, inbound and outbound sync, conflict handling, lifecycle APIs, reader-safe status, UI controls, metrics, and persistence. The changes remain in the working tree.

Validation passed: production build, TypeScript, formatting, focused Git URL and OKF tests (6 tests), and the migration against isolated PostgreSQL. Oxlint reported warnings in existing editor hooks and ref reads.

T001–T046 are checked in [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0001-git-sync-speckit-20261222-153545-7595ad/specs/001-git-backed-collections/tasks.md:129). T047 remains open: the interactive quickstart scenarios need a disposable Git provider and credentials, which weren’t available here.
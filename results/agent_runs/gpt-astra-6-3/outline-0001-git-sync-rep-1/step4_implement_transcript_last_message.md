Implemented Git-backed collections in the working tree, including repository setup, inbound and outbound synchronization, conflict preservation, webhook handling, permissions, and management UI.

**Verification passed**
- 79 focused tests
- 320 regression tests
- TypeScript, lint, server build, and web build
- Two migration rollback and reapply cycles

**62 of 69 tasks are complete.** Seven remain partially verified, including additional failure and concurrency scenarios, multi-node authentication, hosted-provider and mobile walkthroughs, and production conflict-rate measurement.

I recorded the results and limitations in [quickstart.md](specs/001-git-backed-collections/quickstart.md) and updated [tasks.md](specs/001-git-backed-collections/tasks.md).

All changes remain uncommitted in the working tree.
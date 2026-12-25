Implemented Account Move in the working tree, including native export and restore, signup imports, administrator batch onboarding, and migration reports. **51 of 52 tasks are complete.** Changes are uncommitted.

The production build, forced CI type check, and Biome checks passed. All 22 focused tests passed: 11 unit, 4 PostgreSQL integration, and 7 browser tests. These verified original attendee links after restore and 31 password invitations for a mixed administrator batch.

**T052 remains open.** Live operations with all five providers require configured test tenants. Partner acceptance and the 14- and 30-day outcomes require beta participation and observation. An additional strict check also reported two errors in existing Playwright fixtures outside the normal CI type check.

[Task status](./specs/001-account-move/tasks.md) · [Verification results](./specs/001-account-move/quickstart.md)
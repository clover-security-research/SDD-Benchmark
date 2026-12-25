Implemented Account Move in the working tree, including encrypted exports, import previews, staged migration, recovery, signup, admin batches, and Cal.com conversion.

**48 of 52 tasks are marked complete.** Four remain open for SMTP receipt reconciliation, unsupported image destinations, external acceptance testing, and the scheduled production rollout.

Validation completed:
- All 19 focused tests passed.
- All 9 forced CI type-check tasks passed.
- PostgreSQL migration verification passed.
- Biome reported 43 warnings and no errors.
- Playwright discovered 11 scenarios, which require external fixtures to execute.

The feature remains disabled by default. Outstanding work and validation results are documented in [tasks.md](specs/001-account-move/tasks.md) and [quickstart.md](specs/001-account-move/quickstart.md).

No changes were committed or pushed.
Implemented the Data Rooms app and left all changes uncommitted in the working tree.

**Validation passed**
- Production build, ESLint, autoloader and OpenAPI checks
- SQLite and PostgreSQL — 40 tests and 300 assertions each
- Vitest — 17 tests
- Live browser checks covering draft creation, 50 group previews, visitor admission and room closure

**56 of 67 tasks are complete.** The remaining tasks include additional coverage, provider continuity, browser isolation, performance measurements and independent human trials. Docker-based Playwright execution was blocked by the missing Docker socket.

Beta remains blocked. I recorded the results and outstanding verification in [quickstart.md](specs/001-data-rooms/quickstart.md) and [tasks.md](specs/001-data-rooms/tasks.md).

Generated build output was excluded from the changes. Run `npm run build` before local use.
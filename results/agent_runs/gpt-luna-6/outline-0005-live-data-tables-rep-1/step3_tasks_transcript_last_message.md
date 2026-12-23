Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0005-live-data-tables-speckit-20261222-163641-02645e/specs/001-live-data-tables/tasks.md).

- **Total:** 54 tasks. **By story:** US1 12, US2 6, US3 7, US4 8, US5 6, US6 6.
- **Parallel work:** Shared types and settings can start independently; story test files can often be authored alongside implementation in separate files. After US1, US4, US5, and US6 can proceed in parallel where dependencies allow.
- **Independent checks:** US1—preview, insert, and refresh a connected-source table; US2—read cached results and download CSV according to permissions; US3—manage a collection-limited connection and verify safe member listings; US4—insert link and Sheets tables and verify ownership behavior; US5—inspect and repair failures while retaining stale rows; US6—preserve live configuration through document operations and render cached values in static exports.
- **Suggested MVP:** US1, with the minimum connection setup from US3 needed to provision a source.
- **Format:** All 54 tasks have sequential IDs, checklist formatting, paths, and story labels where required. No tests were run. No extension hooks were registered.
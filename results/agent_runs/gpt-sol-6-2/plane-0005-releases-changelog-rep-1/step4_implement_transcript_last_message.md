Implemented Releases & Public Changelog across Web, Space, Admin, and the API. All 54 tasks are checked off in [tasks.md](specs/001-releases-changelog/tasks.md). Changes remain in the working tree.

Verified with 32 targeted Docker tests, a fresh PostgreSQL migration run, `pnpm check`, production builds, and Chromium smoke tests. Browser coverage included release assembly, signed-in preview, the cross-origin widget, RSS, and HTTP 404 after archival.

[Validation notes](specs/001-releases-changelog/quickstart.md) record the remaining delivery-edge benchmarks and representative-user studies. Some new locale strings use English fallbacks.
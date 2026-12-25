Implemented the history import feature in the working tree, including the settings UI, API, approval workflow, background workers, import adapters, chronological message retrieval, and documentation.

**40 of 58 tasks are complete.** The remaining tasks are tracked in [tasks.md](specs/001-history-import/tasks.md).

Verification passed for 43 focused backend and OpenAPI tests, TypeScript, mypy, and lint excluding gitlint because `upstream/main` is unavailable.

Remaining work includes native linked-archive previews, source profile and custom emoji handling, live conversation refresh, and additional integration coverage. Large-archive performance trials and unaided participant testing could not be completed with the available resources.

All changes remain uncommitted and unpushed.
Implemented the history-import workflow in the working tree. **27 of 41 tasks are complete.** The remaining 14 are tracked in [tasks.md](./specs/001-history-import/tasks.md). All changes are uncommitted.

The implementation covers permission-controlled intake, source verification, owner review, resumable workers, native message and attachment imports, chronological retrieval, progress reporting, and the settings UI.

Verification passed for 22 focused backend tests, 142 existing importer regressions, the API and Node suites, local help validation, and browser intake at desktop and mobile widths. A generated 410,000-file ZIP64 directory took a median **2.68 seconds** to preview across three runs. [Trial details](./specs/001-history-import/quickstart.md)

Production writers remain disabled by default. Open work includes approval and dispatch race coverage, bounded conversion, object-storage recovery, and chronological window reconciliation. The live-provider, million-message, and representative 118 GB trials also remain unverified.
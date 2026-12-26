Generated [tasks.md](specs/001-shared-build-links/tasks.md) for **Shared Build Links**. It contains **46 tasks**: 33 across six user stories and 13 for setup, shared prerequisites, and final validation.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Show a vendor one build | 7 | Open a private build signed out and verify two links retain distinct scopes in HTML and JSON. |
| US2 · Control continued access | 6 | Remove the creator, revoke as owner, and suspend and restore one folder while checking sibling access. |
| US3 · Retrieve a signed image | 4 | Resume a file, verify its bytes and filename, and exhaust three downloads while Summary stays available. |
| US4 · Diagnose and retry | 6 | Inspect a failed case, edit an allowed parameter, queue once, and verify attribution and progress. |
| US5 · Trace release evidence | 4 | Follow a later deployment and verify unrelated builds and original-only operations remain inaccessible. |
| US6 · Deliver results | 6 | Verify a Teams test response, deferred delivery, and immediate email to two recipients. |

**Suggested MVP:** setup, shared prerequisites, and US1. The task list identifies parallel work for every story, including the UI and CLI adapters for US1 and the webhook and Mailer adapters for US6.

Validated all 46 checklist entries for sequential IDs, file paths, and phase-appropriate labels. No extension hooks were configured.
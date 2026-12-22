# Contract: Background Tasks, Emails and Observability Events

## Tasker

The tasker lives in `packages/features/account-move/lib/tasker/` and follows the `CalendarsTasker` pattern (`patterns-trigger-dev`). It has an `AccountMoveTasker` that extends `Tasker<IAccountMoveTasker>`, plus `AccountMoveTriggerTasker` (calls `.trigger()`), `AccountMoveSyncTasker` (runs inline when `ENABLE_ASYNC_TASKER` or the Trigger env is missing) and `AccountMoveTaskService` (the shared logic, resolved through DI).

**Payloads contain IDs only.** `Tasker.dispatch` logs its args and Trigger.dev keeps payload history, so secrets must never be passed (R6).

| Task id | Schema (`trigger/schema.ts`) | Purpose | Idempotency |
|---------|------------------------------|---------|-------------|
| `account-move.build-export` | `z.object({ exportId: z.number().int() })` | Streams the owner's data into a bundle and stores the chunks. On success sets `READY` and sends `AccountExportReadyEmail`. On failure sets `FAILED` and sends `AccountExportFailedEmail`. | Exits if the status is no longer `BUILDING`. Partial files are deleted on failure. |
| `account-move.analyze-import` | `z.object({ importId: z.number().int() })` | Pulls the bundle (LINK), runs `BundleReader` validation and computes `ImportPreviewDto`. Sets `PREVIEW_READY` or `ANALYSIS_FAILED` (+ diagnostics). | Re-runnable: it reuses an existing complete file. |
| `account-move.run-import` | `z.object({ importId: z.number().int() })` | `ImportRunner`: runs steps in order from the first non-`SUCCEEDED` step. Finishes with `COMPLETED`, `COMPLETED_WITH_WARNINGS` or `FAILED` and sends `AccountImportFinishedEmail` to the starter (and the set-password email for ADMIN imports). | The step transactions and the id-map guarantee idempotency (R8). Status guard: runs only when `QUEUED`. |
| `account-move.cleanup` (scheduled, `0 3 * * *` UTC) | — | `AccountMoveRetentionService.purgeExpired()` (R16). | Naturally idempotent. |

`trigger/config.ts`:
- Queue `account-move` with `concurrencyLimit: 5`. Imports are heavy, and admin batches of 31+ are processed 5 at a time.
- `machine: "small-2x"` with `retry: { maxAttempts: 3, factor: 2, minTimeoutInMs: 60000, maxTimeoutInMs: 300000, randomize: true, outOfMemory: { machine: "medium-1x" } }`.
- A trigger-level retry of `run-import` is safe because of resume semantics.

Each task's `run` uses `await import("@calcom/features/account-move/di/AccountMoveTaskService.container")`.

## Emails (`packages/emails`)

| Template | Recipient | Variables | Notes |
|----------|-----------|-----------|-------|
| `AccountExportReadyEmail` | The export owner | name, export page URL, expiry date | **Does not include** the bundle link or the move code (FR-005). It links to the signed-in export page. |
| `AccountExportFailedEmail` | The export owner | name, export page URL | |
| `AccountImportFinishedEmail` | The starter (or the target for sign-up) | status, counts summary, report URL | Not sent for ADMIN imports (the admin sees the batch page). |
| Existing `ForgotPasswordEmail` (via `sendPasswordResetEmail`) | Each admin-imported user | reset link (6 h expiry, existing) | Reused unchanged (US5-4). |
| Existing email verification (`sendEmailVerification`) | Each sign-up-imported user | existing | Reused unchanged (D2). |

None of these emails are sent to attendees or webhook subscribers (FR-016).

## Observability events (FR-040)

Events are emitted with `logger.getSubLogger({ prefix: ["account-move"] }).info(event, fields)`. Every field passes through `redactAccountMove()`.

| Event | Fields |
|-------|--------|
| `account_move.export.created` | exportUid, userId |
| `account_move.export.ready` / `.failed` | exportUid, sizeBytes, durationMs, failureCode |
| `account_move.export.downloaded` | exportUid, via (`LINK`/`OWNER`) |
| `account_move.import.started` | importUid, wayIn, sourceType |
| `account_move.import.step_finished` | importUid, step, status, durationMs, created, updated, skipped |
| `account_move.import.finished` | importUid, wayIn, status, totalDurationMs, rerunCount |
| `account_move.import.rerun` | importUid, wayIn, by (`STARTER`/`ADMIN`) |
| `account_move.fetch.blocked` | context (`settings`/`anonymous`/`admin`/`image`/`calcom`), reason (`metadata`, `private_not_trusted`, `dns_failure`, `redirect_blocked`, `scheme`), host (hostname only) |

**Never logged**: move codes, bundle tokens or full bundle URLs, Cal.com API keys, `Authorization` headers, credential keys, webhook secrets, or response bodies.

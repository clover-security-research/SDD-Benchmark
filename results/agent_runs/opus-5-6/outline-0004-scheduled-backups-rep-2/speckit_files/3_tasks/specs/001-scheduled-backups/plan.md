# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

## Summary

Workspaces connect S3-compatible storage they own, back up collections to it on a schedule, and restore pages with their original ids and addresses.

- **Backups**: A one-minute tick in the worker claims due schedules in PostgreSQL and queues runs on a separate queue. A run writes the existing JSON export format plus a signed manifest to a temporary file, re-checks that it may proceed, and uploads it. Retention deletes only archives recorded in a ledger.
- **Restores**: One local copy is verified in full, then restored from that same copy, in batches that each leave the collection tree valid.
- **Storage access**: A dedicated client applies the product's existing private-address filter to every connection and never uses the server's credentials unless the operator has approved the bucket.

Reasons and alternatives are in [research.md](./research.md), cited below as R1 to R41.

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22, 24 or 26, as in `package.json`

**Primary Dependencies**: Koa, Sequelize 6 with sequelize-typescript, Bull 4, zod 4, `@aws-sdk/client-s3` and `@aws-sdk/lib-storage`, yazl and yauzl; React 19, MobX 6, styled-components. No new dependencies.

**Storage**: PostgreSQL (seven new tables), Redis (queue, locks, short-lived listing cache), the instance's file storage for attachments and uploaded archives, and customer S3-compatible buckets

**Testing**: Vitest with collocated `.test.ts` files; an in-process S3 stub over HTTP; MinIO and the `verify-outline` skill for end-to-end checks

**Target Platform**: Linux server, self-hosted and Outline cloud; modern browsers, including mobile layouts

**Project Type**: Web application in one repository (`app/`, `server/`, `shared/`)

**Performance Goals**: Median run under 3 minutes for workspaces under 5 GB; 95% of runs start within 10 minutes of their due time

**Constraints**: Attachments streamed, never fully in memory; 20 GiB default archive limit; temporary disk up to the archive limit per concurrent run; collection locks held only for one batch of 25 pages

**Scale/Scope**: Up to 365 archives per schedule; restores of thousands of pages; 63 functional requirements; one settings page, one restore dialog and one Overview indicator

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it sets no gates. The repository's `AGENTS.md` applies instead:

| Gate from AGENTS.md | Before research | After design | How the design meets it |
|---|---|---|---|
| Thin routes; logic in models or commands | Pass | Pass | Logic in `server/commands/backups/` |
| Policies for authorization, checked before data access | Pass | Pass | `server/policies/backup.ts` with preloaded access (R20) |
| Transactions, indexes, `NO_KEY_UPDATE` locks with `lock.of` | Pass | Pass | [data-model.md](./data-model.md), R11, R29 |
| Queue work from `afterCommit`, non-fatal | Pass | Pass | R11, with the tick as recovery |
| Limits enforced while reading archives and responses | Pass | Pass | R5, R28 |
| Stream attachments through `AttachmentHelper.addToArchive` | Pass | Pass | R24 |
| Secrets encrypted, absent from logs | Pass | Pass | R8, R9, R40 |
| `withTrailingNode` and `applyToState` under a row lock | Pass | Pass | R30 |
| Subscription re-checked in email `beforeSend` | Pass | Pass | R39 |
| `Redis.ephemeralClient` for caches and locks | Pass | Pass | R8, R37 |
| No new Markdown files, no manual translations, no `any` | Pass | Pass | Spec Kit documents are exempt by instruction |

No violations to justify.

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── archive-format.md
│   ├── configuration.md
│   └── ui.md
├── checklists/requirements.md
└── tasks.md                    # Created by /speckit-tasks
```

### Source Code (repository root)

New files; tests sit beside each one.

```text
shared/
├── types/backups.ts                       # Enums and shared shapes
├── validations.ts                         # + BackupValidation limits
└── utils/
    ├── backupSchedule.ts                  # Next-slot calculation (R14)
    └── backupProviders.ts                 # Provider endpoint and path-style defaults

server/
├── migrations/<ts>-create-backup-tables.js
├── models/
│   ├── BackupSettings.ts  BackupDestination.ts  BackupSchedule.ts
│   ├── BackupScheduleCollection.ts  BackupRun.ts
│   └── BackupArchive.ts  BackupRestore.ts
├── policies/backup.ts
├── presenters/backup{Settings,Destination,Schedule,Run,Archive,Restore}.ts
├── utils/backups/
│   ├── BackupAccess.ts                    # Role, settings, plan, managed ids (R20, R23)
│   ├── BackupLocation.ts                  # Normalising, overlap, own-storage check (R7, R19)
│   ├── BackupStorageClient.ts             # S3 client (R4 to R6)
│   ├── SafeRequestHandler.ts              # Redirects, body caps, timeouts (R5)
│   ├── presentStorageError.ts             # R9
│   ├── BackupManifest.ts                  # Build, sign, verify
│   ├── JSONArchiveWriter.ts               # Extracted from ExportJSONTask (R24)
│   ├── ArchiveReader.ts                   # Strict two-pass reading (R28)
│   └── mergeDocumentStructure.ts          # Pure tree merge for in-place restores
├── commands/backups/
│   ├── backupDestinationSaver.ts  backupDestinationChecker.ts
│   ├── backupScheduleSaver.ts  backupRunCreator.ts
│   ├── backupRunner.ts                    # Build, re-check, upload, record
│   ├── backupRetention.ts  backupHoldEvaluator.ts
│   ├── backupArchiveLister.ts
│   ├── backupRestorePreparer.ts
│   └── backupRestorer.ts                  # Both modes (R26, R29 to R34)
├── queues/
│   ├── tasks/BackupTickTask.ts  BackupRunTask.ts
│   ├── tasks/BackupRestorePrepareTask.ts  BackupRestoreTask.ts
│   ├── tasks/CleanupBackupHistoryTask.ts
│   └── processors/BackupHoldProcessor.ts
├── emails/templates/BackupFailedEmail.tsx  BackupHeldEmail.tsx
└── routes/api/
    ├── backupSettings/  backupDestinations/  backupSchedules/
    └── backupRuns/  backupArchives/  backupRestores/

app/
├── models/Backup{Settings,Destination,Schedule,Run,Restore}.ts
├── stores/Backup{Settings,Destinations,Schedules,Runs,Restores}Store.ts
├── scenes/Settings/Backups.tsx
├── scenes/Settings/components/Backups/    # Lists, forms, history, options
├── components/RestoreBackupDialog/
└── scenes/Collection/components/LastBackup.tsx
```

Existing files that change:

| File | Change |
|---|---|
| `server/env.ts`, `.env.sample` | Four variables ([configuration.md](./contracts/configuration.md)) |
| `server/utils/fetch.ts` | Export the filtered agent factory with timeout options |
| `server/utils/ZipHelper.ts` | `strict` option and `readStream` |
| `server/queues/index.ts`, `tasks/base/BaseTask.ts`, `services/worker.ts` | `backups` queue and tick (R10, R13) |
| `server/queues/tasks/ExportJSONTask.ts` | Use the shared writer; no change for users except de-duplicated attachments |
| `server/queues/tasks/JSONAPIImportTask.ts` | Move `rewriteAttachmentReferences` to a shared helper |
| `server/policies/collection.ts`, `attachment.ts` | `backup` ability; uploader-only restore files |
| `server/routes/api/attachments/`, `plugins/storage/server/api/files.ts` | New preset; refuse reads under `restores/` |
| `server/routes/api/collections/`, `processors/WebsocketsProcessor.ts` | `collections.backup_status` |
| `processors/SearchIndexProcessor.ts`, backlinks and notification processors | Restore events (R31) |
| `server/commands/teamPermanentDeleter.ts` | Remove the new tables |
| `server/logging/Metrics.ts`, `server/utils/updates.ts` | Histogram; schedule count |
| `shared/types/{plans,notifications}.ts`, `shared/utils/{PlanHelper,EventHelper}.ts` | Plan features, notification types, audit events |
| `plugins/webhooks/server/tasks/DeliverWebhookTask.ts` | Ignore backup events |
| `app/hooks/useSettingsConfig.ts`, `useCollectionMenuAction.tsx`, `actions/definitions/collections.tsx`, `components/WebsocketProvider.tsx`, `models/Notification.ts`, `scenes/Settings/Notifications.tsx` | UI entry points |

**Structure Decision**: Extend the existing web application in core rather than as a plugin (R1).

## Key Flows

### Backup run

1. **Tick**: lock due schedules, insert runs, advance `nextRunAt`, queue after commit. Also re-queue lost runs, fail stale ones, expire prepared restores, and pause schedules the plan no longer covers.
2. **Claim**: change `queued` to `running`, or stop. Start the heartbeat.
3. **Check**: feature and settings, schedule, plan, destination hold, address, and, on the first run after a location change, the own-storage probe (R7). A held destination ends the run as `skipped`.
4. **Select**: active, non-personal collections in scope. Note those left out. None left means `no_collections`.
5. **Build**: write the archive to a temporary file with checksums, then manifest and signature.
6. **Re-check** step 3 with fresh rows, the location hash, and `state = 'running'`.
7. **Upload**, then `head` to confirm size and record the ETag.
8. **Finish** in one transaction: ledger row, run complete, failures reset. If the run is no longer `running`, delete the uploaded object by its exact key and stop.
9. **Afterwards**: retention, collection status messages, metrics. The temporary file is removed in `finally`.

### In-place restore

1. Claim the restore, reload the person, and re-check every permission.
2. Obtain one local copy, verify it ([archive-format.md](./contracts/archive-format.md)), and validate all content. Nothing is written before this ends.
3. Classify each archived page: unchanged, update, bring back, create, create with new id, or skip (FR-045 to FR-047).
4. Check public exposure (R32).
5. Reuse or upload attachments, then rewrite references for changed ids.
6. Write batches, parents first (R29). Under the lock, repeat the classification and permission check for each page.
7. Apply final order, write the summary, delete any upload and the local copy.

**Tree merge**: Archived pages take their archived parent and order. If a parent was skipped, the closest archived ancestor that is present in the target is used, otherwise the top level. Pages created since the archive keep their parent and follow the archived siblings. Descendants of a page moved in from another collection move with it unless the archive places them. Cycles cannot arise, because the ancestors of an archived page are always archived pages, but the merge function asserts this.

### New-collection restore

Same verification. All pages get new ids and addresses with internal links rewritten. The collection is created with `permission: null` and a Manage membership for the person restoring, and is deleted if the restore fails. If the worker dies, the tick deletes it when it marks the restore Failed, using `targetCollectionId`, which is saved in the same transaction that creates the collection.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001, FR-002, FR-011 | `backupDestinationSaver`, `backupProviders`, destination form |
| FR-003, FR-006, FR-007 | `SafeRequestHandler`, `BackupStorageClient`, `BackupLocation` |
| FR-004, FR-005 | `backupDestinationChecker`, `presentStorageError` |
| FR-008 to FR-010, FR-013 | `BackupDestination`, its presenter, `backupDestinationSaver`, `teamPermanentDeleter` |
| FR-012, FR-016 to FR-022, FR-057 to FR-059 | `BackupAccess`, `policies/backup.ts`, `backupScheduleSaver`, presenters |
| FR-014, FR-015, FR-023 | `backupSchedule.ts`, `BackupSettings`, `BackupLocation` |
| FR-024, FR-029, FR-033 to FR-037 | `backupRunner`, `JSONArchiveWriter`, `BackupManifest` |
| FR-025, FR-031 | `BackupTickTask`, `backupRunCreator`, unique index |
| FR-026, FR-027 | `backupRetention`, `BackupRun`, `CleanupBackupHistoryTask` |
| FR-028 | `backupRunner`, `BackupFailedEmail` |
| FR-030, FR-061 | `BackupAccess`, `PlanHelper`, `BackupTickTask` |
| FR-032 | `backupHoldEvaluator`, `BackupHoldProcessor`, `BackupHeldEmail` |
| FR-038 to FR-041 | `backupArchiveLister`, `backupRestores` routes, attachment preset |
| FR-042 to FR-056 | `ArchiveReader`, `backupRestorePreparer`, `backupRestorer`, `mergeDocumentStructure`, restore dialog |
| FR-060 | `collections.backup_status`, `LastBackup` |
| FR-062, FR-063 | Model events, `EventHelper`, `Metrics` |

## Test Strategy

- **Pure functions**: next slot across daylight-saving changes, path overlap, tree merge, manifest signing and error redaction, with table-driven tests.
- **Address rules**: against a real local HTTP server, covering forbidden addresses, a host that changes address between calls, redirects and oversized responses.
- **Permissions**: one table of role by action for every endpoint (SC-007), including viewers holding Manage, other workspaces and lost access before a background start.
- **Tampering**: one test for each alteration in quickstart scenario 4, asserting unchanged row counts (SC-006).
- **Secrets**: a sentinel secret passed through every endpoint and failure, then searched for in responses, events, logs, notifications and archives (SC-008).
- **Concurrency**: separate transactions for simultaneous ticks, Run now with a tick, deletion of a destination while a schedule starts using it, and an editor's first save during a restore.
- **Regression**: existing export and import tests pass unchanged, and a scheduled archive imports through Settings → Import.

## Delivery Order

Each step can be merged separately. `SCHEDULED_BACKUPS_ENABLED` defaults to `false` until step 4 is merged, and to `true`, as in [configuration.md](./contracts/configuration.md), from then on.

1. **Foundations**: enums, migration, models, access and policies, settings API, shared refactors (fetch agents, zip reading, JSON writer, queue).
2. **Destinations** (Story 1).
3. **Schedules and runs** (Story 2), including holds and notifications, as these protect content leaving the server.
4. **Restore in place** (Story 3). First point at which the feature can be released.
5. **Delegation** (Story 4): UI for collection managers and the full permission tests. The server rules exist from step 1.
6. **New collection and uploads** (Story 5).
7. **Last backed up** (Story 6), metrics and telemetry.

## Risks

| Risk | Response |
|---|---|
| S3-compatible services differ in checksums, listing and errors | Use a small set of operations (R4); test with MinIO in development and each named provider before release |
| Restores interact with live editing | Lock, `applyToState` and generation change (R30); a two-browser test |
| Large collections are held in memory as JSON | Same as today's export; capped with a clear error (R24) |
| Disk fills during concurrent runs | Separate queue with low concurrency; documented requirement |
| Losing `SECRET_KEY` makes archives unverifiable | Documented; content can still be imported through Settings → Import |

## Complexity Tracking

No violations.

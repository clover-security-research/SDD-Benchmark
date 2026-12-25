# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` (directory name; the working checkout is detached) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

## Summary

Add scheduled, off-site backups of workspace content to customer-owned S3-compatible storage, plus restore from those archives (or from a file upload) either as a new collection or in place. The backup archive reuses the existing JSON export pipeline (`ExportJSONTask`) at export version 2 and adds a signed manifest of SHA-256 digests. Restore verifies the manifest before writing anything, then either reuses the existing JSON import pipeline (as new collection) or runs a new in-place restore task that keeps original document and attachment identifiers.

Technical approach, from `research.md`:

- **Persistence**: three Sequelize models (`BackupDestination`, `BackupSchedule`, `BackupRun`) with a join table for schedule collections. Destination credentials are encrypted at rest.
- **Scheduling**: a per-minute cron task claims due schedules with `FOR UPDATE SKIP LOCKED`, records skipped occurrences for paused schedules, and enqueues one run per occurrence. A partial unique index enforces one active backup run per schedule.
- **Storage**: a per-destination S3 client built from `@aws-sdk/client-s3`, with `@aws-sdk/lib-storage` multipart upload for archives. Credentials fall back to the SDK default provider chain when no access key is stored.
- **Integrity**: the manifest is signed with HMAC-SHA256 using a key derived (HKDF) from the server `SECRET_KEY` and the workspace id.
- **Permissions**: cancan policies for destinations, schedules and runs; workspace-level toggles stored as team preferences; plan gating through `PlanFeature`.
- **UI**: a new Backups settings page (admins and collection managers), restore dialog, and a "Last backed up" line on the collection Overview.

## Technical Context

**Language/Version**: TypeScript in strict mode (repository-wide), Node.js as pinned by the repository's `package.json`

**Primary Dependencies**: Koa 3 with the repository's route/validation middleware and zod schemas; Sequelize 6 with Sequelize CLI migrations; the existing Bull-based task queue (`BaseTask`, `CronTask`); `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` (already installed); `yazl` and `yauzl` through `ZipHelper`; React with MobX and styled-components on the client

**Storage**: PostgreSQL (three new tables, one join table); Redis (`MutexLock` and `Redis.ephemeralClient` for restore and run locks); customer-owned S3-compatible buckets as external archive storage

**Testing**: Vitest. Colocated `*.test.ts` files; `yarn test <path>` for single files. Server tests that use `vi.mock` start with `// @vitest-isolate true`. Shared mocks go under `__mocks__` or `server/test`.

**Target Platform**: Linux server (API process and worker process); modern browsers and the responsive web client

**Project Type**: Web application in a monorepo (`server/` Koa API and workers, `app/` React client, `shared/` types and utilities, `plugins/` for optional integrations)

**Performance Goals**: The median scheduled run for a workspace under 5 GB completes in under 3 minutes (SC-004). The per-minute scheduler tick handles due schedules in one indexed query. Connection check finishes within 4 × 20 seconds (FR-003).

**Constraints**: Archive size cap 20 GB by default, configurable by the operator, enforced before upload (FR-020). Archives are streamed to and from temporary files, never buffered in memory. Restore verifies every digest and the signature before any write (FR-024). Secrets never leave the server in read responses, logs or events (FR-008). Plain `http` endpoints are accepted with a warning (FR-002). Link-local and cloud-metadata addresses are refused as endpoints; private network addresses are allowed for admins (see R-006). Hourly schedules are Enterprise-only on the cloud service; self-hosted instances have no plan gating.

**Scale/Scope**: Tens of destinations and schedules per workspace, each covering up to a few hundred collections. Archives up to 20 GB. Run history and restore records kept 90 days.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has no ratified principles and no gates. No constitution gate can be evaluated, so this check uses the repository's `AGENTS.md` as the governing standard. Recorded in `research.md` (R-000).

| Rule (from AGENTS.md) | Status | How the plan meets it |
|---|---|---|
| Models in `server/models/`, migrations via Sequelize CLI | PASS | Three models and one join table, created with `yarn sequelize migration:create` |
| Multi-table writes use transactions; background work scheduled from `afterCommit` with non-fatal scheduling | PASS | Schedule claim and run creation happen in one transaction; enqueue is in `afterCommit` (R-003) |
| Secrets not stored in plain text | PASS | Access key id and secret are one AES-256-GCM ciphertext (R-002) |
| Import task completion/failure reloads the import under a row lock; parallel requests use `Promise.allSettled` | PASS | In-place restore is sequential and not retried; the as-new path reuses the existing import task unchanged (R-007, R-008) |
| Archive exports stream attachments through `AttachmentHelper.addToArchive`, recheck cancellation, destroy abandoned streams | PASS | Archive builder extends `ExportJSONTask` and uses the same helper (R-001) |
| Limits enforced while reading untrusted archives; `ZipHelper` entry-count and aggregate byte limits | PASS | Restore uses `ZipHelper.walk` with entry, per-entry and aggregate limits (R-008) |
| Subscription-controlled emails check subscription in `beforeSend` | PASS | Failure email template rechecks recipient notification settings in `beforeSend` (R-010) |
| Sensitive endpoints use the `rateLimiter` middleware | PASS | Connection check and restore endpoints are rate-limited |
| Validation via zod schemas and presenters; thin routes; business logic in models or commands | PASS | `schema.ts` per route group; `presenters/backup*.ts`; logic in `server/commands/backup*` and `server/models/helpers/` |
| Policies in `server/policies/` with cancan checks; verify permissions before data access | PASS | `backupDestination.ts`, `backupSchedule.ts`, `backupRun.ts` policies (R-005) |
| Use `Redis.ephemeralClient` for locks, including extension and release | PASS | Restore-per-collection and run locks (R-007) |
| MobX stores in `app/stores/`, no `useLocation` in layout components, `CoalescedFetch` for fetch dedup | PASS | Stores follow the existing pattern; the Overview "Last backed up" uses a websocket-driven refresh |
| No new `.md` files in the repository | PASS | Spec Kit documents under `specs/` are the only Markdown added, as the user requested |
| JSDoc on all exports; curly braces; no `any`; prefer interfaces | PASS (to enforce in review) | Applies to all new exports |
| Use `sanitizeUrl()` in `toDOM` when rendering user-controlled URLs | N/A | No ProseMirror `toDOM` change in this feature |

**Result**: No violations. No entries are needed in Complexity Tracking.

**Post-design re-check (after Phase 1)**: PASS. `data-model.md` and `contracts/` follow the same rules: secrets are excluded from every presenter and contract response, restore verification precedes writes, and the data model has no plain-text secret columns.

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── spec.md                              # Feature specification (input)
├── plan.md                              # This file (/speckit-plan output)
├── research.md                          # Phase 0 output: decisions R-000 to R-012
├── data-model.md                        # Phase 1 output: entities, fields, indexes, state machines
├── quickstart.md                        # Phase 1 output: end-to-end validation guide
├── contracts/
│   ├── backups-api.yaml                 # Phase 1 output: HTTP API (OpenAPI 3.0)
│   └── archive-manifest.schema.json     # Phase 1 output: archive manifest and file layout
├── checklists/
│   └── requirements.md                  # Existing, from /speckit-specify
└── tasks.md                             # NOT created by /speckit-plan (created by /speckit-tasks)
```

### Source Code (repository root)

```text
server/
├── models/
│   ├── BackupDestination.ts             # New model (encrypted credentials, last check result)
│   ├── BackupSchedule.ts                # New model (paranoid; frequency, next run, failure streak)
│   ├── BackupScheduleCollection.ts      # New join model (schedule ↔ collection)
│   ├── BackupRun.ts                     # New model (backup and restore runs, collection snapshot)
│   └── helpers/
│       └── BackupCrypto.ts              # Credential encryption and manifest signing key derivation
├── commands/
│   ├── backupDestinationCreator.ts      # Create/update with secret-preserving semantics (FR-006)
│   ├── backupDestinationTester.ts       # Four-step connection check (FR-003)
│   ├── backupScheduleClaimer.ts         # Claims due occurrences in a transaction (FR-016)
│   ├── backupArchiveWriter.ts           # Builds the zip and signed manifest, enforces size cap (FR-020, FR-023)
│   ├── backupArchiveUploader.ts         # Multipart upload, abort on failure, retention (FR-017)
│   ├── backupArchiveVerifier.ts         # Signature and digest verification, duplicate-id check (FR-024, FR-036)
│   └── backupInPlaceRestorer.ts         # In-place restore logic (FR-028 to FR-032)
├── storage/
│   └── backupS3Client.ts                # Per-destination S3 client factory, timeouts, endpoint guard (R-006)
├── queues/
│   ├── tasks/
│   │   ├── ScheduledBackupsTask.ts      # CronTask, per-minute; claims due schedules
│   │   ├── BackupRunTask.ts             # Runs one backup occurrence
│   │   ├── BackupRestoreTask.ts         # In-place restore; non-retryable; progress in BackupRun
│   │   ├── BackupFailureNotificationsTask.ts # Three-consecutive-failure notices (FR-019)
│   │   └── CleanupOldBackupRunsTask.ts  # 90-day run history retention (FR-018)
│   └── processors/
│       └── BackupsProcessor.ts          # Reacts to schedule deletes and collection deletes (remove from schedule)
├── policies/
│   ├── backupDestination.ts             # New cancan policy
│   ├── backupSchedule.ts                # New cancan policy (creator must be admin or manage all collections)
│   └── backupRun.ts                     # New cancan policy
├── routes/api/
│   ├── backupDestinations/              # index.ts, backupDestinations.ts, schema.ts, *.test.ts
│   ├── backupSchedules/                 # index.ts, backupSchedules.ts, schema.ts, *.test.ts
│   ├── backupRuns/                      # index.ts, backupRuns.ts (list runs, archives, restores), schema.ts, *.test.ts
│   └── backupRestores/                  # index.ts, backupRestores.ts (create as-new, create in-place, info), schema.ts, *.test.ts
├── presenters/
│   ├── backupDestination.ts             # Never includes secrets; returns accessKeyIdSuffix and hasSecret
│   ├── backupSchedule.ts
│   └── backupRun.ts
├── emails/templates/
│   └── BackupFailureEmail.tsx           # Failure email with provider error (FR-019)
├── migrations/
│   ├── <timestamp>-create-backup-destinations.js
│   ├── <timestamp>-create-backup-schedules.js
│   ├── <timestamp>-create-backup-runs.js
│   └── <timestamp>-add-team-timezone-and-backup-preferences.js
└── env.ts                               # SCHEDULED_BACKUPS_ENABLED, BACKUP_ARCHIVE_MAX_SIZE

# Modified, existing:
server/queues/tasks/ExportJSONTask.ts    # Optional manifest + export version 2 mode (R-001)
server/queues/tasks/JSONAPIImportTask.ts # Accepts export version 1 and 2 archives (no behaviour change for v1)
server/services/cron.ts                  # Adds a per-minute interval
server/queues/tasks/base/CronTask.ts     # TaskInterval gains Minute
server/routes/api/cron/cron.ts           # Accepts the new period value
server/types.ts                          # New Event names (backupDestinations.*, backupSchedules.*, backupRuns.*)
server/utils/PluginManager.ts            # Not changed; backup code is core, not a plugin (R-011)

shared/types/backups.ts                  # Shared enums: provider, frequency, run type, run state, integrity
shared/types/team.ts                     # New TeamPreference values
shared/types/plans.ts                    # New PlanFeature values (ScheduledBackups, HourlyBackups)
shared/types/notifications.ts            # New NotificationEventType (backupsFailing)
shared/utils/backupSchedule.ts           # Pure next-occurrence math in a time zone, DST-safe (tested)
shared/utils/backupProviders.ts          # Provider presets (endpoint and path-style defaults)

app/models/BackupDestination.ts          # MobX models
app/models/BackupSchedule.ts
app/models/BackupRun.ts
app/stores/BackupDestinationsStore.ts    # Stores (CoalescedFetch for dedup)
app/stores/BackupSchedulesStore.ts
app/stores/BackupRunsStore.ts
app/scenes/Settings/Backups.tsx          # New settings page (route + nav item visible per policy)
app/scenes/Settings/components/backups/  # Destination form, connection check panel, schedule form, run history table
app/components/backups/RestoreDialog.tsx # Archive browser, upload, restore mode, progress and summary
app/scenes/Collection/                   # "Last backed up" line on Overview (existing Overview scene)
```

**Structure Decision**: Backups are core Outline features, not a plugin. They touch the export and import pipelines, team settings, policies and the collection Overview, and Business/Enterprise plan gating and the operator switch both live in core. Backend code is split by the existing layers: models, commands, queue tasks and processors, policies, routes and presenters. The client follows the settings-scene and MobX-store layout used by the other settings pages.

## Complexity Tracking

No constitution violations to justify. The per-run temporary file, the second verification pass during restore, and the staging copy for restore as new collection are accepted costs with the mitigations recorded in `research.md` (R-001, R-008). They are not violations of a gate.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | | |

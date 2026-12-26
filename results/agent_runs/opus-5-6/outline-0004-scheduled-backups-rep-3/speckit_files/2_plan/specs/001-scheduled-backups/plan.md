# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

## Summary

Workspaces connect S3-compatible storage they own, back up collections on a schedule, and restore them with original ids and URLs.

- **Scheduling**: workers check Postgres each minute, claim due schedules and run them on a dedicated queue. No cron service is needed.
- **Archives**: today's JSON export, made independent of any user, plus a signed manifest.
- **Storage**: one client class makes every connection to customer storage and enforces address, credential and error rules.
- **Restore**: a new resumable pipeline that verifies a local copy, plans every page, then writes page by page. The import pipeline is unsuitable ([research R11](./research.md#r11-restore-pipeline)).

Reasons and alternatives for each decision are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 7, Node.js 22, 24 or 26 (`package.json` engines)

**Primary Dependencies**: Koa, Sequelize, Bull, React 19, MobX, styled-components, Zod, `@aws-sdk/client-s3`, `@aws-sdk/lib-storage`, `yazl`, `yauzl`. New direct dependencies: `@smithy/node-http-handler` and `@date-fns/tz`, both already in `yarn.lock` transitively

**Storage**: PostgreSQL (seven new tables), Redis (queue, and check and inspection results for 10 minutes), customer S3-compatible storage. Backup content is not written to Outline's file storage; restored attachments and temporary restore uploads are

**Testing**: Vitest with collocated `.test.ts` files; `msw` for HTTP; MinIO by hand through [quickstart.md](./quickstart.md)

**Target Platform**: Linux server, self-hosted and Outline cloud; responsive web client

**Project Type**: Web application (Koa API with workers, and React client) in one repository

**Performance Goals**: Runs start within 10 minutes of schedule. Median run under 3 minutes below 5 GB. API calls stay within the 10 s request timeout

**Constraints**: Worker memory does not grow with archive size, except that one collection's JSON is held in memory, as in today's export. Workers need free disk for the largest archive. No connection to a disallowed address, and no secret in any output

**Scale/Scope**: Archives of 20 GB by default, higher if configured; up to 1,000,000 entries; collections with thousands of pages; 68 functional requirements

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so it defines no gates. The project's binding rules are in `AGENTS.md`, and these gates come from it.

| Gate | Before research | After design |
|---|---|---|
| No new Markdown files outside `specs/` | Pass | Pass: operator notes go in `.env.sample` and `docs/SERVICES.md` |
| Strict types; no `any`; JSDoc on exports | Pass | Pass |
| Thin routes; logic in models or commands; Zod validation; presenters | Pass | Pass |
| Permissions in `server/policies`, checked before access | Pass | Pass: R10 |
| Transactions for multi-table writes; `afterCommit` scheduling; `NO_KEY_UPDATE` locks | Pass | Pass: R1, R12 |
| Content replaced through `withTrailingNode` and `applyToState` under a row lock | Pass | Pass: R12 |
| Limits enforced while reading untrusted data | Pass | Pass: R7, R9 |
| Secrets encrypted, never logged or returned | Pass | Pass: R5, R7 |
| Email subscription rechecked in `beforeSend` | Pass | Pass: R20 |
| `Redis.ephemeralClient` for request-path caches | Pass | Pass: R6 |
| Existing patterns reused before adding new ones | Pass | Pass, with the exceptions below |

No unjustified violations.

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
│   └── ui.md
├── checklists/requirements.md
└── tasks.md                    # created by /speckit-tasks
```

### Source Code (repository root)

New files, with tests beside them:

```text
shared/
├── types/backups.ts                      # enums and shared shapes
└── utils/BackupProviders.ts              # provider defaults for the form

server/
├── migrations/
│   ├── *-create-backups.js               # seven tables and indexes
│   └── *-add-last-backed-up-at-to-collections.js
├── models/
│   ├── BackupDestination.ts  BackupSchedule.ts  BackupScheduleCollection.ts
│   ├── BackupRun.ts  BackupArchive.ts  BackupArchiveCollection.ts
│   ├── BackupRestoreItem.ts
│   └── helpers/
│       ├── JSONExportHelper.ts           # extracted from ExportJSONTask
│       ├── BackupScheduleHelper.ts       # next run, folders
│       └── BackupAccessHelper.ts         # availability, eligibility, holds
├── storage/backups/
│   ├── BackupStorageClient.ts            # the only code that connects to customer storage
│   ├── BackupRequestHandler.ts           # filtering agents, pinned proxy, body limits
│   └── BackupStorageError.ts
├── utils/BackupSignature.ts              # key derivation, sign, verify
├── commands/backups/
│   ├── backupCreator.ts                  # build, sign, upload, record
│   ├── backupRetention.ts
│   ├── backupVerifier.ts
│   ├── backupRestorePlanner.ts
│   └── backupPageRestorer.ts
├── policies/  backupDestination.ts  backupSchedule.ts  backupRun.ts
├── presenters/  backupDestination.ts  backupSchedule.ts  backupRun.ts  backupArchive.ts
├── queues/
│   ├── processors/  BackupAccessProcessor.ts  BackupTeamDeletedProcessor.ts
│   └── tasks/
│       ├── EnqueueDueBackupsTask.ts      # due schedules and interrupted runs
│       ├── BackupTask.ts  BackupRestoreTask.ts
│       ├── BackupCheckTask.ts  BackupInspectTask.ts
│       └── CleanupOldBackupRunsTask.ts
├── emails/templates/  BackupFailedEmail.tsx  BackupAttentionEmail.tsx
└── routes/api/
    ├── backupDestinations/  backupChecks/  backupSchedules/
    └── backupRuns/  backupArchives/  backupInspections/

app/
├── models/  BackupDestination.ts  BackupSchedule.ts  BackupRun.ts
├── stores/  BackupDestinationsStore.ts  BackupSchedulesStore.ts  BackupRunsStore.ts
├── menus/  BackupDestinationMenu.tsx  BackupScheduleMenu.tsx
└── scenes/Settings/
    ├── Backups.tsx
    └── components/Backups/               # forms, connection check, history, restore dialog
```

Main changes to existing files:

| File | Change |
|---|---|
| `server/env.ts`, `.env.sample`, `docs/SERVICES.md` | New variables, `SECRET_KEY` retention, disk space and proxy notes |
| `server/queues/index.ts`, `queues/tasks/base/BaseTask.ts`, `services/worker.ts` | `backups` queue and minute timer |
| `server/utils/requestFilteringAgent/index.ts` | Never-allow option, checked first |
| `server/utils/ZipHelper.ts` | `maxSize`, `signal`, strict walk, streaming entry read |
| `server/queues/tasks/ExportJSONTask.ts` | Uses `JSONExportHelper` |
| `server/queues/tasks/JSONAPIImportTask.ts` | Skips `manifest.json` |
| `server/queues/processors/` `SearchIndexProcessor`, `EmailsProcessor`, `WebsocketsProcessor` | `documents.restore`, new emails, run progress |
| `server/policies/collection.ts`, `policies/team.ts`, `presenters/collection.ts` | `manageBackups`, `createBackup`, `lastBackedUpAt` |
| `server/commands/teamUpdater.ts`, `teamPermanentDeleter.ts`, `utils/updates.ts`, `logging/Metrics.ts` | Time zone change, cleanup, telemetry, histogram |
| `server/routes/api/attachments/attachments.ts` | `backupRestore` preset |
| `plugins/webhooks/server/tasks/DeliverWebhookTask.ts` | Ignore the new events |
| `shared/types/*`, `shared/constants.ts`, `shared/utils/PlanHelper.ts`, `shared/utils/EventHelper.ts` | Preferences, plan features, notifications, audit events |
| `app/hooks/useSettingsConfig.ts`, `scenes/Settings/Notifications.tsx`, `scenes/Collection/components/CollectionMeta.tsx` | Navigation, preference, last backed up |

**Structure Decision**: Core code in `server/`, `app/` and `shared/`, not a plugin. The feature changes core models, policies, the export and page restore, and `plugins/` has no hooks for these.

## Requirement Coverage

| Requirements | Design |
|---|---|
| FR-001 to FR-013 | R4 to R7, R19; [api.md](./contracts/api.md#destinations) |
| FR-014 to FR-017 | R10; permissions table in [data-model.md](./data-model.md#who-may-do-what) |
| FR-018 to FR-026 | R1, R2, R10, R15; BackupSchedule |
| FR-027 to FR-035 | R8, R19, R20; BackupRun, lifecycle rules |
| FR-036 to FR-039 | R8, R9; [archive-format.md](./contracts/archive-format.md) |
| FR-040 to FR-045 | R10, R11, R17; [api.md](./contracts/api.md#archives-and-restore) |
| FR-046 to FR-050 | R12 to R14 |
| FR-051 to FR-055 | R9, R11 |
| FR-056 to FR-058 | R2, R11, R12 |
| FR-059 to FR-065 | R10, R16; [api.md](./contracts/api.md) |
| FR-066 to FR-068 | R18, R20; lifecycle rules |

## Delivery Order

The PRD milestones allow each stage to ship behind the workspace setting, which is off by default.

1. **Foundation**: types, migrations, models, policies, settings, `backups` queue, storage client.
2. **Destinations** (User Story 1), due 11 January 2027.
3. **Scheduled backups** (User Story 2), with the delegation and hold rules of User Story 5 enforced on the server, and User Story 7. Beta 1 February. Signing ships here, so that every archive ever written can be verified.
4. **Restore**: verification (User Story 4), in place (User Story 3), as new (User Story 6), due 1 March.
5. **Hardening**: provider matrix, scale test, security review, before the 26 March freeze.

User Story 4 must be finished before in-place restore is enabled, although its priority is lower: without it, anyone with bucket access could plant content.

## Risks and Open Points

| Risk | Handling |
|---|---|
| S3-compatible services differ in checksums, listing and errors | Settings in R4 are untested against real providers; the matrix in quickstart runs before beta |
| Large archives fill worker disk | Free space check, cap, cleanup, operator notes |
| Egress proxies that filter by hostname reject the pinned IP | Documented; FR-004 does not allow the alternative |
| Uploads above 5 GB fail on S3 single-request uploads | Restore from the destination instead; stated in the dialog |
| A replaced `SECRET_KEY` makes archives unverifiable, and saved keys unreadable | Documented, as the spec requires |
| Refactoring `ExportJSONTask` changes manual exports | Existing export tests must pass unchanged first |
| Halden may be a cloud customer | Unresolved in the spec. The product team should confirm before beta; this plan assumes self-hosted |

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Separate restore pipeline | Original ids, page-level permissions, resumability, no copy in Outline's storage | The import pipeline is admin-only, one per workspace, size-limited and always creates new ids |
| Dedicated queue | Long runs must not block email and notification tasks | Priority on the shared queue does not free occupied slots |
| Minute timer in the worker | Start within 10 minutes on every install | The cron service is hourly at best and off by default |
| `backup_restore_items` table | Retries without duplicates, and links to pages not yet created | A JSON column would be rewritten for every page |
| Asynchronous checks and inspections | Up to 80 s of steps against a 10 s request timeout | A synchronous call would time out |

# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Workspaces get automatic, off-site backups of chosen collections (or the whole workspace) into S3-compatible buckets they own, on hourly/daily/weekly schedules in the workspace time zone with "keep the last N" retention, plus a restore that brings pages back **with their original ids** (in place) or as a new collection.

Technical approach (details in [research.md](./research.md)):

- **Three new Sequelize models** — `BackupDestination` (encrypted, write-only secret), `BackupSchedule`, `BackupRun` — plus `collections.lastBackedUpAt` and three team preferences (`scheduledBackups`, `managersCanSetUpBackups`, `timezone`) ([data-model.md](./data-model.md)).
- **RPC endpoints** `backupDestinations.*`, `backupSchedules.*`, `backupRuns.*` with cancan policies implementing the shared-schedule permission matrix (FR-014) and restore authorization (FR-031) ([contracts/api.md](./contracts/api.md)).
- **Storage access** through a per-destination `S3Client` (`@aws-sdk/client-s3`, already a dependency) whose HTTP handler uses the vendored `RequestFilteringAgent` with the existing `ALLOWED_PRIVATE_IP_ADDRESSES` allow-list, so private-network refusal is enforced on the address actually connected to at save, check, run and restore.
- **Scheduler**: a 5-minute self-rescheduling `BackupSchedulerTask` (re-seeded by the hourly cron) dispatches due schedules; `BackupScheduleRunTask` locks the schedule row, advances `nextRunAt` (single catch-up), builds a JSON export v2 zip via a writer extracted from `ExportJSONTask`, hashes entries into a signed manifest (HMAC with an HKDF key from `SECRET_KEY` + workspace id), enforces the max archive size before upload, uploads via multipart, then applies delimiter-scoped retention.
- **Restore**: verify signature + hashes and authorize **before any write**; "as new collection" reuses the existing JSON import pipeline unchanged; "in place" is a new `backupInPlaceRestorer` command that upserts pages by id within the current workspace only, using existing document commands so notifications, search and collaboration behave like normal edits/restores ([contracts/archive-format.md](./contracts/archive-format.md)).
- **UI**: Settings → Backups (General, Destinations, Schedules + run history), Restore from backup dialog (collection menu and settings), "Last backed up" on the collection Overview with live websocket updates.

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22/24/26 (per `package.json` `engines`); React 19 frontend.

**Primary Dependencies**: Koa 3 + `@koa/router` (RPC API), Sequelize 6 / sequelize-typescript, Bull 4 (tasks), ioredis, zod 4 (validation), `@aws-sdk/client-s3` + `@aws-sdk/lib-storage` (existing), `yazl`/`yauzl` via `ZipHelper` (existing), vendored `requestFilteringAgent` + `ipaddr.js` (existing), MobX 6 + styled-components (frontend). New direct dependencies (already in `yarn.lock` transitively): `@smithy/node-http-handler`, `@date-fns/tz`.

**Storage**: PostgreSQL (3 new tables, 1 new column, team preferences JSONB); Redis (Bull queues, `MutexLock`); customer-owned S3-compatible buckets (archives); Outline file storage only for uploaded restore archives (existing `WorkspaceImport` attachment preset) and restored attachments.

**Testing**: Vitest (`yarn test <file>`), collocated `*.test.ts`; server tests with factories in `server/test/factories.ts`; S3 interactions mocked via `vi.mock` of the backup storage client (files starting with `// @vitest-isolate true`); MinIO for manual end-to-end ([quickstart.md](./quickstart.md)).

**Target Platform**: Linux server (web + worker services), Outline cloud and self-hosted; modern browsers (responsive web client).

**Project Type**: Web application (monorepo: `app/`, `server/`, `shared/`).

**Performance Goals**: Due runs start within 10 minutes (FR-016); median run < 3 min for workspaces < 5 GB (SC-002); Check connection ≤ 4 × 20 s worst case; collection presenter adds no extra queries (`lastBackedUpAt` is a column).

**Constraints**: Archive ≤ `BACKUP_MAX_ARCHIVE_SIZE` (20 GB default) with no partial objects; temp disk on workers must hold one archive per concurrent run; secrets encrypted at rest and never returned/logged; restore writes nothing before verification and authorization; import size/entry limits enforced while reading; one run in progress per schedule; run history 90 days.

**Scale/Scope**: Per workspace typically < 50 destinations, < 200 schedules, ≤ 365 archives per schedule; collections up to tens of thousands of pages (in-place restore processes page by page in batches); 6 user stories, 40 functional requirements, ~25 new server files, ~15 new frontend files.

All former unknowns (scheduler clock, workspace time zone, SSRF enforcement point, archive versioning, signing key, gating, restore reuse) are resolved in [research.md](./research.md); no NEEDS CLARIFICATION remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so the gates below are derived from the repository's binding `AGENTS.md` (research R1).

| # | Gate (from AGENTS.md) | Pre-research | Post-design | How the design satisfies it |
|---|---|---|---|---|
| G1 | TypeScript strict, no `any`, avoid `unknown`/assertions, interfaces for shapes, JSDoc on all exports | PASS | PASS | Shared enums/interfaces in `shared/types/backups.ts`; zod schemas infer request types; every exported helper/command documented |
| G2 | Business logic in models/commands; thin routes; presenters for responses; validation middleware | PASS | PASS | Commands `backupDestinationCreator/Updater`, `backupScheduleCreator/Updater`, `backupInPlaceRestorer`; presenters for all three models |
| G3 | Authorization via policies (`server/policies/`) before data access | PASS | PASS | `backup.ts`/`backupDestination.ts`/`backupSchedule.ts`/`backupRun.ts`; restore authorized in handler and again in task |
| G4 | Transactions for multi-table ops; background work from `afterCommit` with non-fatal scheduling; `NO_KEY_UPDATE` locks where applicable | PASS | PASS | Schedule run creation + `nextRunAt` advance in one transaction with row lock; notification/run tasks scheduled `afterCommit` via `scheduleOptional` |
| G5 | Replace (not mutate) array/JSON attributes; `Op.and` for combined filters | PASS | PASS | `collectionIds` always reassigned; list filters combined with `Op.and` |
| G6 | Security: secrets encrypted, never exposed; SSRF filtering; enforce limits while reading archives/responses; sanitize output | PASS | PASS | `@Encrypted` secret + write-only presenter; `RequestFilteringAgent` on S3 client; `ZipHelper.walk` limits; provider messages truncated to 2,000 chars and rendered as text |
| G7 | Server content replacement uses `withTrailingNode` + `DocumentHelper.applyToState` under row lock | PASS | PASS | In-place update path in `backupInPlaceRestorer` (research R11) |
| G8 | Per-item events for bulk operations driving websockets/notifications | PASS | PASS | Each restored page saved with request context in its own transaction |
| G9 | Testing: Vitest collocated, no new test dirs, `@vitest-isolate` for mocks; mocks in `__mocks__` | PASS | PASS | Test files listed in quickstart sit beside sources |
| G10 | Frontend: functional components, MobX stores in `app/stores/`, stable props, no manual translation strings, a11y | PASS | PASS | Stores/models per entity; dialogs use existing components with ARIA labels; `t()` only |
| G11 | No new Markdown files in the codebase | PASS | PASS | Only Spec Kit documents under `specs/` (explicitly allowed by the user) |
| G12 | Migrations via Sequelize CLI; indexes for query paths | PASS | PASS | Indexes listed per table in data-model.md |

**Result**: No violations; Complexity Tracking not required.

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md           # RPC endpoints, websocket messages, audit events, env vars
│   └── archive-format.md# Archive layout, manifest, signature, verification
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/backups.ts                       # NEW enums & interfaces (provider, frequency, run state, check result)
├── types/team.ts                          # + TeamPreference.ScheduledBackups, ManagersCanSetUpBackups, Timezone
├── types/plans.ts                         # + PlanFeature.ScheduledBackups, HourlyBackups
├── types/notifications.ts                 # + NotificationEventType.BackupFailed, NotificationData.backupScheduleId
├── utils/PlanHelper.ts                    # Business excludes HourlyBackups
├── utils/BackupProviders.ts               # NEW provider presets (endpoint template, path style)
└── validations.ts                         # + BackupValidation limits (retention 1–365, name lengths)

server/
├── env.ts                                 # + SCHEDULED_BACKUPS_ENABLED, SCHEDULED_BACKUPS_BETA,
│                                          #   BACKUP_SERVER_CREDENTIALS_ENABLED, BACKUP_MAX_ARCHIVE_SIZE, BACKUP_RUN_TIMEOUT
├── migrations/<ts>-create-backup-destinations.js
├── migrations/<ts>-create-backup-schedules.js
├── migrations/<ts>-create-backup-runs.js
├── migrations/<ts>-add-last-backed-up-at-to-collections.js
├── models/BackupDestination.ts(+test)     # NEW
├── models/BackupSchedule.ts(+test)        # NEW (nextRunAt computation hooks)
├── models/BackupRun.ts                    # NEW
├── models/Collection.ts                   # + lastBackedUpAt
├── models/Team.ts                         # + TeamFlag.ScheduledBackups
├── models/index.ts                        # export new models
├── policies/backup.ts                     # NEW team-level abilities (+test)
├── policies/backupDestination.ts          # NEW
├── policies/backupSchedule.ts(+test)      # NEW FR-014 matrix
├── policies/backupRun.ts                  # NEW
├── policies/index.ts                      # register
├── presenters/backupDestination.ts        # NEW (no secret)
├── presenters/backupSchedule.ts           # NEW (hidden collection count)
├── presenters/backupRun.ts                # NEW
├── presenters/collection.ts               # + lastBackedUpAt
├── presenters/team.ts / policy            # + preferences, abilities
├── commands/backupDestinationCreator.ts / backupDestinationUpdater.ts (+tests)
├── commands/backupScheduleCreator.ts / backupScheduleUpdater.ts (+tests)
├── commands/backupInPlaceRestorer.ts(+test)
├── utils/backups/BackupHelper.ts          # isAvailable(team), managersAllowed, signing key derivation
├── utils/backups/BackupStorageClient.ts   # S3Client factory with filtering agents; put/list/get/delete/upload
├── utils/backups/BackupEndpointValidator.ts(+test)
├── utils/backups/BackupConnectionChecker.ts(+test)
├── utils/backups/BackupErrorHelper.ts     # normalize/truncate provider errors
├── utils/backups/BackupPathHelper.ts(+test)
├── utils/backups/BackupScheduleHelper.ts(+test)  # next run in TZ, DST, catch-up
├── utils/backups/BackupManifest.ts(+test) # hash collection, sign, verify
├── utils/backups/BackupArchiveWriter.ts   # JSON export v2 writer + manifest, size limit
├── utils/backups/BackupArchiveReader.ts   # verify + authorize inputs (collection headers)
├── utils/ZipHelper.ts                     # + toTmpFile maxSize option
├── queues/tasks/ExportJSONTask.ts         # refactor to shared JSON export writer (behaviour unchanged, v1)
├── queues/tasks/JSONAPIImportTask.ts      # accept exportVersion 2, ignore outline-backup/
├── queues/tasks/BackupSchedulerTask.ts(+test)       # CronTask hourly + 5-min self-reschedule
├── queues/tasks/BackupScheduleRunTask.ts(+test)     # build, upload, retention, failure counting
├── queues/tasks/BackupRestoreTask.ts(+test)         # download/verify/authorize, dispatch mode
├── queues/tasks/BackupFailedNotificationsTask.ts(+test)
├── queues/tasks/ErrorTimedOutBackupRunsTask.ts
├── queues/tasks/CleanupOldBackupRunsTask.ts
├── queues/processors/WebsocketsProcessor.ts         # + collections.backed_up, backupRuns.update
├── queues/processors/TeamUpdatedProcessor.ts        # recompute nextRunAt on timezone change
├── emails/templates/BackupFailedEmail.tsx           # NEW (beforeSend reloads recipient/settings)
├── routes/api/backupDestinations/{index,backupDestinations,schema}.ts (+test)
├── routes/api/backupSchedules/{index,backupSchedules,schema}.ts (+test)
├── routes/api/backupRuns/{index,backupRuns,schema}.ts (+test)
├── routes/api/index.ts                    # mount routers
├── routes/api/teams/schema.ts             # + preferences validation
├── types.ts                               # + event types, JSONExportMetadata nullable createdById
└── test/factories.ts                      # + buildBackupDestination/Schedule/Run

app/
├── models/BackupDestination.ts, BackupSchedule.ts, BackupRun.ts   # NEW
├── models/Collection.ts                   # + lastBackedUpAt
├── stores/BackupDestinationsStore.ts, BackupSchedulesStore.ts, BackupRunsStore.ts  # NEW
├── stores/RootStore.ts                    # register stores
├── scenes/Settings/Backups.tsx            # NEW settings page (General / Destinations / Schedules)
├── scenes/Settings/components/BackupDestinationDialog.tsx   # add/edit + Check connection results
├── scenes/Settings/components/BackupCheckResults.tsx
├── scenes/Settings/components/BackupScheduleDialog.tsx      # collections picker (managed only), frequency, retention
├── scenes/Settings/components/BackupRunHistory.tsx
├── components/RestoreFromBackupDialog.tsx                   # source, archive list, mode, progress, summary
├── hooks/useSettingsConfig.ts             # + Backups entry (policy-gated)
├── menus/CollectionMenu.tsx               # + "Restore from backup" (policy-gated)
├── actions/definitions/backups.tsx        # NEW actions (restore, run now)
├── scenes/Collection/components/Overview.tsx  # "Last backed up …"
└── components/WebsocketProvider.tsx       # handle collections.backed_up, backupRuns.update
```

**Structure Decision**: Use the existing monorepo layout — server code in `server/` (models, policies, presenters, commands, queues, routes), shared enums/types in `shared/`, React/MobX UI in `app/`. Backup-specific utilities are grouped under a new `server/utils/backups/` folder (source, not a test directory) to keep the storage/manifest/scheduling helpers together. No new top-level packages or plugins: backups are core functionality gated by env, preferences, team flag and plan.

## Implementation Phasing (milestones aligned with spec priorities)

1. **M1 – Destinations (US1, P1)**: shared types, env vars, `BackupDestination` model/migration, endpoint validator, storage client, connection checker, destination commands/routes/policies, Settings → Backups Destinations UI.
2. **M2 – Schedules & runs (US2, P1)**: team timezone preference, schedule/run models, schedule helper, scheduler + run tasks, archive writer/manifest, retention, failure notifications, run history UI, `lastBackedUpAt`.
3. **M3 – Restore in place (US3, P1)**: archive reader/verifier, restore authorizer, `backupInPlaceRestorer`, restore task, dialog with progress and summary.
4. **M4 – Restore as new / upload (US4, P2)**: JSON importer v2 compatibility, upload source, "Created outside Scheduled Backups" label.
5. **M5 – Shared schedules (US5, P2)**: full FR-014 policy matrix and partial-visibility presentation.
6. **M6 – Admin controls (US6, P3)**: preferences UI, whole-workspace schedules, plan/flag gating, hourly Enterprise gate, audit/metrics completeness.

## Key Risks & Mitigations

| Risk | Mitigation |
|---|---|
| SSRF through user-supplied endpoints | Filtering agents on every S3 request (connect-time IP check), DNS pre-flight at save, operator allow-list, errors truncated and text-only |
| Cross-team data exposure via shared destinations or archives | Archive listing limited to manageable schedule folders; restore requires current read access to every archived collection; id matching limited to current workspace |
| Retention deleting the wrong files | Delimiter-scoped listing + strict filename regex + unique non-nested folder keys; only after success |
| Duplicate or missed runs across workers | Row lock + `nextRunAt` advance in one transaction; partial unique index on in-progress runs; 5-min chain re-seeded by cron |
| Large archives exhausting disk/time | Size cap checked during writing before upload; run timeout task; temp files removed in `finally` |
| In-place restore conflicting with live editing | Collaborative state updated via `DocumentHelper.applyToState` under row lock; per-page transactions; per-collection mutex |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations — not applicable.

# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Workspaces connect their own S3-compatible buckets (**destinations**). They then define **schedules** that write automatic hourly, daily or weekly zip archives of selected collections, or of the whole workspace, with keep-last-N retention. Archives can be **restored** as a new collection, or in place with their original page ids and URLs.

Technical approach, following the repository's conventions:

- **Data**: three new Sequelize models with migrations: `BackupDestination`, `BackupSchedule` and `BackupRun`. The destination secret is encrypted with the existing `@Encrypted` decorator and is never presented.
- **Plugin**: a new `plugins/backups` plugin, modeled on `plugins/webhooks`, provides:
  - the RPC routes;
  - a minute-level scheduler (a Bull repeatable job, plus an hourly `CronTask` as a safety net);
  - `BackupRunTask` and `BackupRestoreTask`;
  - the Settings UI.
- **Storage access**: a per-destination `S3Client` whose HTTP handler uses the existing vendored `requestFilteringAgent`. This blocks internal addresses and keeps Outline's own storage and credentials out of the path (G4, G5).
- **Archive writing**: archives reuse the JSON export writer (export version 2), streamed directly into a multipart upload with a byte limit. Each archive carries an `outline-backup/manifest.json` with SHA-256 for every file, and an HMAC-SHA256 signature keyed by HKDF(`SECRET_KEY`, workspace id).
- **Restore as new collection**: reuses the existing JSON import pipeline.
- **Restore in place**: a new `backupInPlaceRestorer` command. It reuses `Document.restoreTo`, `documentMover`, `DocumentHelper.applyToState` and `*WithCtx` saves, so revisions, websockets and search behave like normal edits.
- **Permissions**: enforced in `server/policies/backups.ts` and in field-level checks in the update command, implementing the spec's G3 decisions.

Full rationale: [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript (strict, `typescript` ^7), Node.js per `package.json` engines (22/24/26 LTS lines), React 19 on the client.

**Primary Dependencies**:

- **Server**: Koa 3, Sequelize 6 (PostgreSQL), Bull 4 (Redis), zod 4.
- **Storage and archives**: `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` (existing); `@smithy/node-http-handler` (new direct dependency, already transitive); `yazl`/`yauzl` through `ZipHelper`; Node `crypto`.
- **Client**: MobX 6, styled-components.

**Storage**:

- PostgreSQL: the new tables `backup_destinations`, `backup_schedules` and `backup_runs`, plus new keys in `teams.preferences`.
- Redis: the Bull task queue and rate limits.
- Archives live **only** in customer buckets. Uploaded archives for restore use the existing import attachment storage, as today's JSON import does.

**Testing**: Vitest (`yarn test <file>`). Server tests use `@server/test/factories` and `getTestServer()`. Tests that mock modules start with `// @vitest-isolate true`. The S3 client is mocked in `__mocks__`.

**Target Platform**: Linux server (Docker, self-hosted or Outline cloud), modern browsers (responsive web app).

**Project Type**: Web application (monorepo: `server/`, `app/`, `shared/`, `plugins/`).

**Performance Goals**:

- Due runs start within 5 min (FR-020).
- Median run under 3 min for workspaces under 5 GB (SC-002).
- Check connection steps take at most 20 s each.
- Archive writing streams with constant memory: attachments are read lazily with `AttachmentHelper.addToArchive`, and no temp file is used when writing.

**Constraints**:

- Maximum archive size defaults to 20 GiB and is enforced while streaming.
- Secrets never leave the server.
- No use of Outline's own storage or credentials for destinations (G4).
- SSRF filtering on every request.
- Restore writes nothing before verification.
- One run per schedule, and one restore per target collection.
- Run records are kept for 90 days.

**Scale/Scope**:

- Workspaces with up to tens of thousands of pages and multi-GB attachments.
- Up to 250,000 zip entries, matching `ImportValidation.maxZipEntries`.
- Each scheduler pass handles up to 100 due schedules (`FOR UPDATE SKIP LOCKED`).
- About 25 new server source files, about 15 client files, and 3 migrations.

There are no `NEEDS CLARIFICATION` items. Every unknown was resolved in research.md (R1–R22).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and defines no principles. The gates below are therefore taken from the repository's binding engineering rules in `AGENTS.md`, which act as the project constitution.

| # | Gate (from AGENTS.md) | Pre-research | Post-design | How the design complies |
|---|---|---|---|---|
| G-1 | Use the existing stack and layout (models in `server/models`, policies in `server/policies`, presenters, validation schemas, thin routes, commands for multi-model logic) | ✅ | ✅ | Models, policies and presenters stay in core. Routes are thin and delegate to `backupDestinationUpdater`, `backupScheduleUpdater` and `backupInPlaceRestorer`. The plugin layout copies `plugins/webhooks` (R1). |
| G-2 | Strict TypeScript: no `any`, minimal `unknown` or assertions, interfaces for object shapes, JSDoc on exports | ✅ | ✅ | Shared enums and interfaces go in `shared/types/backups.ts`. Request types are inferred from the zod schemas. |
| G-3 | Migrations through the Sequelize CLI, transactions for multi-table operations, indexes for queries | ✅ | ✅ | There are 3 transactional migrations. Partial unique indexes enforce run and restore exclusivity, and GIN indexes support the collection lookups (data-model.md). |
| G-4 | Array and JSON attributes are replaced, not mutated; reload in tests | ✅ | ✅ | `collectionIds`, `progress` and `summary` are always assigned new values. |
| G-5 | Row locks use `LOCK.NO_KEY_UPDATE` with `lock.of`; optional background work is scheduled from `afterCommit` with non-fatal scheduling | ✅ | ✅ | Run and task enqueueing uses `afterCommit` and `scheduleOptional`. Terminal-state handlers reload under a lock (data-model § BackupRun). |
| G-6 | Never store secrets in plain text, never expose them in errors or logs; use environment variables for server secrets | ✅ | ✅ | `@Encrypted` BLOB storage, presenter allow-list, `redactSecret`, and the BLOB changeset exclusion (R6). |
| G-7 | Sanitize input; use rate limits on sensitive endpoints; follow OWASP (SSRF) | ✅ | ✅ | zod validation, `rateLimiter` on check, run, list and restore (R20), and the request-filtering agent with DNS-time checks (R3). |
| G-8 | Untrusted archives: enforce limits while reading; set entry-count, aggregate and per-entry limits | ✅ | ✅ | `ZipHelper.walk` limits, the new `rejectUnsafePaths` option, and the byte-limited download (R13). |
| G-9 | Server-side content replacement uses `withTrailingNode` and `DocumentHelper.applyToState` under a row lock held through the save | ✅ | ✅ | R15, step 3. |
| G-10 | Persisted task input stays compatible with queued inputs | ✅ | ✅ | `Import.scratch` readers accept both `storageKey` and the new destination source (R14). |
| G-11 | Archive exports stream attachments with `AttachmentHelper.addToArchive` and honor cancellation | ✅ | ✅ | `JSONExportWriter` keeps using `addToArchive`, with an `AbortSignal` tied to the run, size-limit failure and the `MutexLock` signal. |
| G-12 | Subscription-controlled emails check the subscription in `beforeSend` | ✅ | ✅ | `BackupFailedEmail` and `BackupNeedsReviewEmail` (contracts/events-and-configuration.md). |
| G-13 | React and MobX: functional components, `observer`, stable props, `useComputed`, keyed `observable.map`, `KeyedCoalescedFetch`; no `useLocation` in persistent layout | ✅ | ✅ | The collection status uses a keyed `ObservableMap` and `KeyedCoalescedFetch` (data-model § 7). |
| G-14 | Tests are colocated `.test.ts` files; no new test directories; mocks go in `__mocks__` | ✅ | ✅ | quickstart.md lists only colocated test files. |
| G-15 | Do not create new Markdown files in the repository | ✅ | ✅ | Only the Spec Kit documents under `specs/` are created, and those are explicitly exempt. No `docs/*.md` is added; operator configuration is documented in `.env.sample` comments during implementation. |
| G-16 | Translation strings are not added by hand; UI strings use US English and full sentences | ✅ | ✅ | Strings use `t()` and are extracted automatically. |

**Result**: PASS. There are no violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── backup-destinations.md
│   ├── backup-schedules.md
│   ├── backup-restore.md
│   ├── archive-format.md
│   └── events-and-configuration.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/backups.ts                      # NEW enums + BackupManifest, BackupCheckStep
├── types/plans.ts                        # + PlanFeature.ScheduledBackups, HourlyBackups
├── types/team.ts, constants.ts           # + TeamPreference.ScheduledBackups, BackupsManagersCanSetUp
├── types/notifications.ts                # + BackupFailed, BackupNeedsReview
├── utils/PlanHelper.ts                   # plan → feature mapping
├── utils/EventHelper.ts                  # + AUDIT_EVENTS names
└── utils/BackupScheduleHelper.ts (+test) # NEW nextRunAt, folder join/overlap, archive name pattern

server/
├── env.ts                                # + SCHEDULED_BACKUPS_ENABLED, BACKUP_ALLOW_SERVER_CREDENTIALS,
│                                         #   BACKUP_ALLOW_PRIVATE_ENDPOINTS, BACKUP_MAX_ARCHIVE_SIZE
├── migrations/2026121…-create-backup-destinations.js
├── migrations/2026121…-create-backup-schedules.js
├── migrations/2026121…-create-backup-runs.js
├── models/BackupDestination.ts (+test)   # NEW
├── models/BackupSchedule.ts (+test)      # NEW
├── models/BackupRun.ts                   # NEW
├── models/index.ts                       # register models
├── models/Team.ts                        # + TeamFlag.ScheduledBackupsBeta
├── policies/backups.ts (+test)           # NEW abilities (R16); imported in policies/index.ts
├── presenters/backupDestination.ts, backupSchedule.ts, backupRun.ts   # NEW
├── commands/backupDestinationUpdater.ts (+test)  # create/update incl. secret rules
├── commands/backupScheduleUpdater.ts (+test)     # field-level permission diff, folder isolation
├── commands/backupInPlaceRestorer.ts (+test)     # R15
├── utils/crypto.ts (+test)               # + deriveBackupSigningKey, hmacSha256
├── utils/ZipHelper.ts (+test)            # + rejectUnsafePaths option
├── utils/JSONExportWriter.ts (+test)     # NEW, extracted from ExportJSONTask; entry hashing hook
├── utils/fetch.ts                        # export filtering proxy agent builder for reuse
├── queues/tasks/ExportJSONTask.ts        # uses JSONExportWriter (behaviour unchanged, v1)
├── queues/tasks/JSONAPIImportTask.ts     # accept exportVersion 2; ImportArchiveSource for scratch
├── queues/processors/UserSuspendedProcessor.ts, UserDeletedProcessor.ts, UserDemotedProcessor.ts
│                                         # + flag schedules for review
├── emails/templates/BackupFailedEmail.tsx, BackupNeedsReviewEmail.tsx  # NEW
├── services/worker.ts                    # register BackupSchedulerTask repeatable job
├── test/factories.ts                     # + buildBackupDestination/Schedule/Run
└── types.ts                              # + event types, JSONExportMetadata.exportVersion 1|2

plugins/backups/
├── plugin.json
├── server/index.ts                       # PluginManager.add: API, Tasks, Processors
├── server/api/schema.ts
├── server/api/backupDestinations.ts (+test)
├── server/api/backupSchedules.ts (+test) # incl. backupRuns.list, backups.collectionStatus
├── server/api/backupRestores.ts (+test)  # backupArchives.list/inspect, backupRestores.create
├── server/lib/BackupStorageClient.ts (+test, __mocks__/)  # S3 client, SSRF handler, own-bucket check, redaction
├── server/lib/BackupFeatureHelper.ts     # availability, hourly entitlement
├── server/lib/ArchiveWriter.ts           # manifest + signature + byte limit around JSONExportWriter
├── server/lib/ArchiveVerifier.ts (+test)
├── server/lib/ImportArchiveSource.ts     # storageKey | destination archive → local file handle
├── server/tasks/BackupSchedulerTask.ts (+test)
├── server/tasks/BackupRunTask.ts (+test)
├── server/tasks/BackupRestoreTask.ts (+test)
├── server/tasks/BackupFailureNotificationsTask.ts
├── server/tasks/CleanupOldBackupRunsTask.ts
├── server/tasks/ErrorTimedOutBackupRunsTask.ts
├── server/processors/BackupsWebsocketProcessor.ts
├── server/processors/BackupImportsProcessor.ts   # sync Import terminal state → BackupRun
├── client/index.tsx                      # Hook.Settings "Backups" (group Workspace)
├── client/Settings.tsx                   # tabs: Destinations, Schedules, Restores; workspace toggles
└── client/components/
    ├── DestinationForm.tsx, DestinationCheckResult.tsx, DestinationsTable.tsx
    ├── ScheduleForm.tsx, SchedulesTable.tsx, RunHistory.tsx
    └── RestoreDialog.tsx, ArchivePicker.tsx, RestoreProgress.tsx

app/
├── models/BackupDestination.ts, BackupSchedule.ts, BackupRun.ts   # NEW
├── stores/BackupDestinationsStore.ts, BackupSchedulesStore.ts, BackupRunsStore.ts  # NEW; RootStore
├── actions/definitions/collections.tsx   # + restoreFromBackup action (visible via policies)
├── hooks/useCollectionMenuAction.tsx     # menu placement next to Export
├── scenes/Collection/components/LastBackedUp.tsx  # NEW indicator on Overview
├── scenes/Collection/components/Overview.tsx      # render indicator
└── components/WebsocketProvider.tsx      # + useBackupHandlers
```

**Structure Decision**: Use the existing monorepo layout. Core persistence, policies, presenters and commands stay in `server/` and `shared/` so they are registered like every other model. The optional feature surface (routes, tasks, processors, Settings page) is a self-contained plugin, `plugins/backups`, following `plugins/webhooks`. The collection integrations (the restore action and the "Last backed up" indicator) go in `app/`, because collection screens are core.

## Phase summary

- **Phase 0 (Research)**: complete. See [research.md](./research.md), decisions R1–R22.
- **Phase 1 (Design and contracts)**: complete:
  - [data-model.md](./data-model.md)
  - [contracts/backup-destinations.md](./contracts/backup-destinations.md)
  - [contracts/backup-schedules.md](./contracts/backup-schedules.md)
  - [contracts/backup-restore.md](./contracts/backup-restore.md)
  - [contracts/archive-format.md](./contracts/archive-format.md)
  - [contracts/events-and-configuration.md](./contracts/events-and-configuration.md)
  - [quickstart.md](./quickstart.md)
- **Suggested delivery order** for `/speckit-tasks`. This mirrors the spec priorities and the beta milestones.
  1. Shared types, env, migrations and models; `BackupStorageClient` with SSRF and own-bucket checks; destinations API and Check connection (US1, P1).
  2. The archive writer with manifest and signature; the scheduler, run task, retention and run history; Run now; failure notifications (US2, P1).
  3. The archive verifier; restore in place; the restore UI and progress (US3, US4).
  4. Shared maintenance rules and the review flag (US5); archive browsing and restore as a new collection (US6).
  5. The "Last backed up" indicator (US7); admin toggles, plan and flag gating, audit names, cleanup tasks (US8).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Two choices are worth noting even though they are not violations:

- The **Bull repeatable job** for the scheduler, instead of a new `TaskInterval.Minute`, avoids changing every deployment's external cron configuration (R7).
- The **new direct dependency `@smithy/node-http-handler`** is already installed transitively through `@aws-sdk/client-s3`. Declaring it is required to inject the SSRF-filtering agents (R2).

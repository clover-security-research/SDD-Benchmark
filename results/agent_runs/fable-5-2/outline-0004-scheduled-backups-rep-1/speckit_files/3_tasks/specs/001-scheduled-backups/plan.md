# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Workspaces connect an S3-compatible bucket they own, schedule hourly, daily or weekly backups of chosen collections or the whole workspace with "keep the last N" retention, and restore an archive either as a new collection or in place so pages keep their ids and URLs. Archives are the existing JSON export plus a signed manifest, so changes made after writing are detected.

Technical approach, from [research.md](./research.md):

- Built in core (`server/`, `app/`, `shared/`) with four new tables: destinations, schedules, schedule collections, runs.
- One storage client per destination on the existing AWS SDK, with explicit credentials and the repository's existing private-address filtering agent on every connection.
- Archive building is extracted from `ExportJSONTask` into a helper and streamed directly to the bucket as a multipart upload, hashing as it goes; the manifest is signed with an HMAC key derived from `SECRET_KEY` per workspace.
- Runs start from delayed Bull jobs keyed on each schedule's `nextRunAt`, claimed with a single conditional `UPDATE`, with an hourly and worker-start sweep as a safety net. This needs no new service.
- Restore as new reuses the JSON import pipeline. Restore in place is a new task and command that never does more than the person restoring could do by hand.
- Permissions are a matrix ([contracts/permissions.md](./contracts/permissions.md)) implemented as policies and enforced in every route and task.

No clarification was available. Decisions taken on the reviewer's behalf are in [research.md](./research.md#decisions-needing-confirmation); the spec's own deviations D1 – D11 are implemented as specified.

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22, 24 or 26, for server, client and shared code.

**Primary Dependencies**: Koa 3 with `@koa/router`; Sequelize 6 with `sequelize-typescript`; Bull 4 on Redis (ioredis); zod 4; `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` 3; `yazl` and `yauzl` for zip; React 19, MobX 6, styled-components 6. **No new dependencies.** Time zone arithmetic uses the built-in `Intl` API.

**Storage**: PostgreSQL (four new tables, one new column on `collections`); Redis for queues, locks and rate limits (`Redis.ephemeralClient`); customer-owned S3-compatible buckets for archives. Outline's own file storage holds only uploaded archives and a temporary copy during restore as new.

**Testing**: Vitest via `yarn test <file>`; collocated `.test.ts` files; server tests that use `vi.mock` start with `// @vitest-isolate true`; S3 calls are tested against an in-process local HTTP server standing in for the storage service, so the real SDK, agent and error handling are exercised; no mocking library is added. Type check `yarn tsc`, lint `yarn lint`, format `yarn format`.

**Target Platform**: Linux server (web, worker, optional cron services); responsive web client. Cloud and self-hosted.

**Project Type**: Web application, existing monorepo (`server/`, `app/`, `shared/`, `plugins/`).

**Performance Goals**: A due schedule starts within 5 minutes in 99% of cases (SC-005). Median run under 3 minutes for workspaces under 5 GB (SC-004). 95% of runs succeed (SC-003). Check connection answers within 80 seconds worst case, typically under 2.

**Constraints**:

- Archives up to 20 GB by default (`BACKUPS_MAX_ARCHIVE_SIZE`), written with memory proportional to one entry and no full-size temporary file.
- No request to a private or internal address the operator has not allowed (SC-012); `http` only to allowlisted addresses.
- The secret access key appears in no response, log, event, notification or export (SC-011).
- Storage error text is plain, at most 8 KB, read with a bound while consuming.
- Restore verifies completely before the first write (SC-009).
- No permission is granted by hiding UI; all checks are server-side and repeated per operation (FR-053).
- Existing JSON export and import behavior is unchanged for current callers.

**Scale/Scope**: 56 functional requirements across 7 user stories. About 4 models, 4 policies, 6 route groups (about 22 endpoints), 6 queue tasks, 1 command, 2 email templates, 3 client models and stores, 1 settings scene with about 10 components, 2 dialogs. Per workspace: tens of destinations, hundreds of schedules, 90 days of run history (up to about 2 200 rows per hourly schedule).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Finding**: `.specify/memory/constitution.md` is the unfilled template; no principles have been ratified. There are therefore no constitutional gates to fail. So that the gate is not empty, this plan adopts the repository's checked-in rules in `AGENTS.md`, which the project states override default behavior, as the gates. Running `/speckit-constitution` is recommended but does not block this step.

| # | Gate (source: `AGENTS.md`) | Before research | After design | How the design meets it |
|---|---|---|---|---|
| G1 | Use the repository's languages, frameworks and structure; yarn; no new test directories | PASS | PASS | Core placement (R1); no new dependencies; tests collocated; fixtures go in the existing `server/test/fixtures/`. |
| G2 | Type safety: strict, no `any`, avoid `unknown` and assertions, interfaces for object shapes | PASS | PASS | Shared enums and interfaces in `shared/types/backups.ts`; zod schemas at every boundary, including manifest parsing. |
| G3 | Thin routes; logic in models or commands; presenters for responses; validation middleware | PASS | PASS | Routes call policies, model methods, `backupDocumentRestorer` and tasks; three presenters; zod `schema.ts` per route group. |
| G4 | Authorization through policies, verified before data access; authenticated middleware | PASS | PASS | Permission matrix as policies; `BackupAccess` loads managed collections once per request; tasks re-check. |
| G5 | Database: generated migrations, transactions for multi-table writes, indexes, `Op.and` for combined filters, replace JSON values, `afterCommit` non-fatal scheduling, `NO_KEY_UPDATE` locks | PASS | PASS | See data model; partial unique indexes enforce single-run rules; job scheduling uses `scheduleOptional` from `afterCommit`; `progress` and `summary` are replaced, not mutated. |
| G6 | Security: sanitize input, rate limit sensitive endpoints, secrets encrypted and from env, bounded reads of untrusted bodies and archives, zip entry and aggregate limits | PASS | PASS | `@Encrypted` secret with `@SkipChangeset`; filtering agent on all storage traffic; bounded error-body middleware; `ZipHelper` limits; rate limits on check and restore. |
| G7 | Server-side content replacement uses `withTrailingNode`, `DocumentHelper.applyToState`, row lock through save | PASS | PASS | Restore in place follows this exactly (R14). |
| G8 | Subscription-controlled emails check the subscription in the template's `beforeSend` | PASS | PASS | Both new templates do (R17). |
| G9 | Archive exports stream attachments with `AttachmentHelper.addToArchive` and an abort signal | PASS | PASS | Reused unchanged (R10). |
| G10 | Persisted task inputs stay compatible | PASS | PASS | `imports.scratch.trustAuthors` defaults to true when absent. |
| G11 | Client: functional components, MobX stores in `app/stores/`, named exports, stable props, `CoalescedFetch` for fetch de-duplication, a11y | PASS | PASS | See project structure; stores extend the existing base `Store`. |
| G12 | JSDoc on every exported function and class; exported members at top; class member order | PASS | PASS | A task-level requirement carried into `/speckit-tasks`. |
| G13 | "Do not create new markdown files" | PASS | PASS | Applies to the codebase. Spec Kit documents under `specs/` are exempt by the instruction for this step. No other markdown is created; operator documentation goes in `.env.sample` comments and JSDoc on `server/env.ts`. |
| G14 | No manual translation strings; US English with full grammar | PASS | PASS | UI strings are written with `t()` in code only. |

**Result**: No violations. Complexity Tracking is empty.

**Clarifications**: Technical Context has no `NEEDS CLARIFICATION` items. Unknowns found while reading the code (no workspace time zone, cron service optional, `exportVersion` is 1, top-level manifest breaks import) are resolved in research R3, R8 and R9.

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md
│   ├── permissions.md
│   └── archive-format.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; changed files are marked `~`. Every new server file has a collocated `.test.ts` unless noted.

```text
shared/
├── types/
│   ├── backups.ts                         + enums and interfaces (data-model.md)
│   ├── index.ts                           ~ re-export
│   ├── team.ts                            ~ TeamPreference: BackupsEnabled, CollectionManagersCanBackup, Timezone
│   ├── plans.ts                           ~ PlanFeature: ScheduledBackups, HourlyBackups
│   ├── notifications.ts                   ~ three event types; NotificationData fields
│   └── attachments.ts                     ~ AttachmentPreset.BackupRestore
├── utils/
│   ├── BackupScheduleHelper.ts            + next run time, time zone and DST rules, folder slug
│   ├── BackupProviderHelper.ts            + provider presets (endpoint template, addressing style)
│   ├── PlanHelper.ts                      ~ Business list excludes HourlyBackups
│   └── EventHelper.ts                     ~ AUDIT_EVENTS additions
├── constants.ts                           ~ TeamPreferenceDefaults
└── validations.ts                         ~ BackupValidation

server/
├── env.ts                                 ~ BACKUPS_ENABLED, BACKUPS_ALLOW_SERVER_CREDENTIALS, BACKUPS_MAX_ARCHIVE_SIZE
├── migrations/                            + five migrations (data-model.md, Migrations)
├── models/
│   ├── BackupDestination.ts               +
│   ├── BackupSchedule.ts                  +
│   ├── BackupScheduleCollection.ts        +
│   ├── BackupRun.ts                       +
│   ├── Collection.ts                      ~ lastBackedUpAt
│   ├── Team.ts                            ~ TeamFlag.ScheduledBackupsBeta
│   ├── index.ts                           ~
│   └── helpers/
│       ├── JSONExportHelper.ts            + archive building extracted from ExportJSONTask
│       └── BackupHelper.ts                + availability, hourly availability, failure streak
├── policies/
│   ├── backupDestination.ts               +
│   ├── backupSchedule.ts                  +
│   ├── backupRun.ts                       +
│   ├── collection.ts                      ~ "backup", "restoreBackup"
│   ├── team.ts                            ~ backup settings abilities
│   └── index.ts                           ~
├── presenters/
│   ├── backupDestination.ts               + redacts secret and access key id
│   ├── backupSchedule.ts                  + redacts collections the viewer cannot read
│   ├── backupRun.ts                       +
│   ├── collection.ts                      ~ lastBackedUpAt
│   └── index.ts                           ~
├── routes/api/
│   ├── backups/                           + backups.info
│   ├── backupDestinations/                + list, info, create, update, delete, check
│   ├── backupSchedules/                   + list, info, create, update, add_collection, remove_collection, pause, resume, run, delete
│   ├── backupRuns/                        + list, info
│   ├── backupArchives/                    + list, inspect
│   ├── backupRestores/                    + create
│   ├── attachments/attachments.ts         ~ BackupRestore preset
│   └── index.ts                           ~ mount routers
├── storage/backups/
│   ├── BackupStorageClient.ts             + the only S3 client for destinations (R6)
│   └── S3RandomAccessReader.ts            + ranged reads for inspect (R12)
├── utils/
│   ├── BackupArchiveHelper.ts             + manifest build, sign, verify, classify
│   ├── BackupAccess.ts                    + managed collections and "can set up backups"
│   ├── ZipHelper.ts                       ~ streaming digest on entries; duplicate-name detection
│   └── fetch.ts                           ~ export buildAgent
├── commands/
│   └── backupDocumentRestorer.ts          + per-page restore in place (R14)
├── queues/
│   ├── tasks/
│   │   ├── BackupScheduleRunTask.ts       + claim, build, upload, record, retention
│   │   ├── BackupSchedulesSweepTask.ts    + hourly CronTask and worker-start re-arm
│   │   ├── BackupRestoreTask.ts           + download, verify, classify, then dispatch by mode
│   │   ├── BackupRestoreInPlaceTask.ts    + applies a verified archive to the target
│   │   ├── ErrorTimedOutBackupRunsTask.ts + hourly CronTask
│   │   ├── CleanupOldBackupRunsTask.ts    + daily CronTask, 90 days
│   │   ├── BackupDestinationReviewTask.ts + FR-014 notification
│   │   ├── ExportJSONTask.ts              ~ delegates to JSONExportHelper
│   │   └── JSONAPIImportTask.ts           ~ honors scratch.trustAuthors
│   └── processors/
│       ├── WebsocketsProcessor.ts         ~ backupRuns.update, backupSchedules.update, collections.backup
│       ├── EmailsProcessor.ts             ~ three notification types
│       ├── ImportsProcessor.ts            ~ private collection and progress mirror for restores
│       ├── UserSuspendedProcessor.ts      ~ schedule BackupDestinationReviewTask
│       ├── UserDeletedProcessor.ts        ~ same
│       └── UserDemotedProcessor.ts        ~ same
├── services/worker.ts                     ~ one sweep at start
└── emails/templates/
    ├── BackupFailedEmail.tsx              +
    └── BackupNeedsReviewEmail.tsx         + schedule_empty and destination_review

app/
├── models/
│   ├── BackupDestination.ts               +
│   ├── BackupSchedule.ts                  +
│   ├── BackupRun.ts                       +
│   └── Collection.ts                      ~ lastBackedUpAt
├── stores/
│   ├── BackupDestinationsStore.ts         +
│   ├── BackupSchedulesStore.ts            +
│   ├── BackupRunsStore.ts                 +
│   └── RootStore.ts                       ~
├── scenes/Settings/
│   ├── Backups.tsx                        + schedules, destinations, workspace settings
│   └── components/
│       ├── BackupDestinationForm.tsx      +
│       ├── BackupDestinationListItem.tsx  +
│       ├── BackupCheckResult.tsx          + four steps, plain-text errors
│       ├── BackupScheduleForm.tsx         +
│       ├── BackupScheduleListItem.tsx     +
│       ├── BackupRunHistory.tsx           +
│       └── BackupSettings.tsx             + two toggles and the time zone
├── scenes/Collection/components/
│   └── CollectionMeta.tsx (or Overview)   ~ "Last backed up"
├── components/
│   ├── BackupRestoreDialog.tsx            + destination, archive browser, upload, mode, progress, summary
│   └── CollectionBackupsDialog.tsx        + schedules including this collection (FR-024)
├── actions/definitions/collections.tsx    ~ "Restore from backup", "Backups"
├── menus/CollectionMenu.tsx               ~
├── hooks/useSettingsConfig.ts             ~ Backups entry
└── components/WebsocketProvider.tsx       ~ three events
```

**Structure Decision**: Existing monorepo layout, core placement. Server code follows the `fileOperations` and `imports` precedents (model, policy, presenter, route group with `schema.ts`, tasks). The storage client gets its own directory, `server/storage/backups/`, beside `server/storage/files/`, to make plain that it is a different trust domain from Outline's own storage. Client code follows the `Export` and `Import` settings scenes.

## Design Overview

Details live in the Phase 0 and Phase 1 documents. This section records how the parts fit and in what order they can be built.

### Flows

```text
Backup
  schedule saved ─▶ delayed job at nextRunAt ─▶ BackupScheduleRunTask
     claim (conditional UPDATE) ─▶ insert run (partial unique index)
     ─▶ feature off? stop │ paused? skipped │ no collections? skipped + notify
     ─▶ JSONExportHelper ─▶ zip ─▶ hash + size cap ─▶ multipart upload ─▶ BackupStorageClient
     ─▶ complete: run row, collections.lastBackedUpAt, websocket ─▶ retention
     ─▶ failed: abort upload, error text, streak + notification ─▶ re-arm next job

Restore
  backupRestores.create (sync checks) ─▶ BackupRestoreTask
     download with cap ─▶ ZipHelper walk with limits ─▶ classify
     ─▶ tampered: fail, nothing written
     ─▶ entitlement from verified manifest or run record
     ─▶ new_collection: store verified copy ─▶ Import (JSON pipeline, trustAuthors)
     ─▶ in_place: BackupRestoreInPlaceTask ─▶ backupDocumentRestorer per page ─▶ summary
```

### Build order

Each stage is shippable behind `BACKUPS_ENABLED` and maps to the spec's priorities.

| Stage | Delivers | Stories | Depends on |
|---|---|---|---|
| 1. Foundation | Shared types, env, migrations, models, `BackupHelper`, `BackupAccess`, collection abilities, `backups.info` | all | – |
| 2. Destinations | `BackupStorageClient`, check connection, destination routes, policy, presenter, settings UI | 1 (P1) | 1 |
| 3. Schedules and runs | `JSONExportHelper`, `BackupArchiveHelper` (write side), run task, scheduling, retention, run history, notifications, "Last backed up", schedule UI | 2 (P1) | 2 |
| 4. Restore in place | `ZipHelper` digest, verification, `BackupRestoreTask`, `backupDocumentRestorer`, restore dialog | 3 (P1) | 3 |
| 5. Browse and restore as new | Archive list and inspect, upload preset, import pipeline changes | 4 (P2) | 4 |
| 6. Shared schedules | Split update rights, per-viewer redaction, collection backups dialog | 5 (P2) | 3 |
| 7. Whole workspace | Scope handling end to end, admin-only rules | 6 (P2) | 3 |
| 8. Governance | Preferences UI, plan features, beta flag, metrics, cleanup tasks | 7 (P3) | 1 |

The permission rules of stages 6 and 7 are small in code but are specified in stage 1's policies so that no intermediate stage ships with the PRD's original, weaker rules.

### Requirement coverage

| Requirements | Where |
|---|---|
| FR-001 – FR-014 Destinations | data-model `backup_destinations`; research R6, R7; api Destinations |
| FR-015 – FR-032 Schedules | data-model `backup_schedules`, `backup_runs`; research R8 – R11, R17, R18; api Schedules, Runs |
| FR-033 – FR-037 Archive integrity | contracts/archive-format; research R3 – R5 |
| FR-038 – FR-049 Restore | research R12 – R14, R19; api Archives and restore |
| FR-050 – FR-056 Access, configuration, audit | contracts/permissions; research R15 – R17 |
| SC-009 – SC-012 | quickstart scenarios 6, 7 and "Evidence to collect"; permissions "Required tests" |

### Risks

| Risk | Mitigation |
|---|---|
| The storage client reaches an internal address through an SDK path that bypasses the agent | One class creates clients; tests cover direct IP, DNS name resolving to a private address, redirect response, and proxy mode. |
| Restore in place is used to take over or read pages | Minimal-column lookup, per-page policy checks, generic skip reason; hostile-archive tests (permissions cases 6, 7). |
| Refactoring the JSON export or import changes current behavior | Existing tests must pass unchanged; `trustAuthors` defaults to current behavior. |
| Large archives exhaust disk or memory on restore | Download cap; streaming digests; restore of archives above the workspace import limit is refused with a clear message before writing (edge case "Archive larger than the restore limits"). |
| Delayed jobs lost after a Redis flush | Hourly sweep and worker-start sweep re-arm from `nextRunAt`. |
| Orphaned multipart parts when an abort fails | Not visible as objects; lifecycle rule recommended in the destination form's help text. |

## Phase Status

- [x] Phase 0: [research.md](./research.md), no unresolved clarifications.
- [x] Phase 1: [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).
- [x] Constitution Check re-evaluated after design: no violations.
- [ ] Phase 2: `tasks.md`, created by `/speckit-tasks`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to justify.

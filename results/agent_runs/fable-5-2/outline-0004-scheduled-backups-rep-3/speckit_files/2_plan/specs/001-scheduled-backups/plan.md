# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Workspaces connect their own S3-compatible buckets (destinations), define hourly, daily or weekly schedules that write signed JSON-export archives there with keep-last-N retention, and restore an archive either as a new collection or in place with original page ids and URLs.

Technical approach, in one paragraph: three new core models (`BackupDestination`, `BackupSchedule`, `BackupRun`) plus an archive index (`BackupArchive`) and a schedule–collection join; a dedicated `BackupStorage` S3 client that always uses explicit credentials and routes every connection through the existing outbound-address filter (extended to refuse cloud-metadata addresses); the JSON export's archive writer extracted so backups and manual exports share one format, with a per-workspace HKDF-derived HMAC over a checksummed manifest; an hourly cron task that enqueues each occurrence as a delayed job; restore as new collection through the existing JSON import pipeline; and a new in-place restore command that classifies archive page ids against the target collection only, applies one page per transaction and never touches pages or attachments outside the target. Details and the reasoning for each choice are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js 22/24/26 per `package.json` `engines`; React 19 on the client.

**Primary Dependencies**: Koa 3 RPC API with zod validation; Sequelize 6 with `sequelize-typescript`; Bull task queue on Redis; `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` (already present); `yazl`/`yauzl` through `ZipHelper`; MobX and styled-components on the client. **New direct dependencies**: `@date-fns/tz` (time-zone occurrence math) and `@smithy/node-http-handler` (already in `yarn.lock` transitively; needed directly to give the S3 client the filtering agents).

**Storage**: PostgreSQL (four new tables, one new column on `collections`, new team preference keys); Redis (queue, rate limits via `Redis.ephemeralClient`); customer-owned S3-compatible buckets for archives; worker temp disk for building and verifying archives. The instance's own file storage is used only for uploaded or staged restore inputs, never as a backup location.

**Testing**: Vitest, collocated `*.test.ts`; `yarn test <file>`. Server tests using `vi.mock` start with `// @vitest-isolate true`. S3 calls are mocked at the SDK client boundary. No new test directories.

**Target Platform**: Linux server processes (`web`, `worker`, `cron`, `websockets` services), self-hosted and cloud; responsive web client.

**Project Type**: Web application in a monorepo: `server/`, `app/`, `shared/`.

**Performance Goals**: Due schedules start within 10 minutes of their time (SC-009; the design enqueues at the exact time). Median run under 3 minutes for workspaces under 5 GB (SC-002). Check connection finishes within 4 × 20 seconds worst case. Archive listing and run history are paginated.

**Constraints**: One archive at most `BACKUPS_MAX_ARCHIVE_SIZE` (default 20 GB), with no partial object left behind; outbound connections only to permitted addresses on every connection; secrets write-only; verification completes before any write; limits enforced while reading zips and downloads; at most one run per schedule and one restore per target collection; every permission re-evaluated per request and again when a restore executes.

**Scale/Scope**: Tens of schedules and destinations per workspace; up to 365 retained archives per schedule; archives up to 250,000 entries (`ImportValidation.maxZipEntries`); 54 functional requirements across 8 user stories; roughly 20 new API methods, 5 tasks, 3 processors, 1 settings scene with dialogs.

No item is left as NEEDS CLARIFICATION. Points the spec left open were decided in [research.md](./research.md) and are listed there under "Decisions to confirm".

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes no gates. The binding rules for this repository are in `AGENTS.md`; the gates below are taken from it.

| Gate (from `AGENTS.md`) | How the plan meets it | Status |
|-------------------------|-----------------------|--------|
| Existing structure: models in `server/models/`, policies in `server/policies/`, thin routes, presenters, commands for multi-model logic | New models, `server/policies/backup*.ts`, presenters, `backupInPlaceRestorer` command; routes only validate, authorise and delegate | Pass |
| Validate with middleware and schemas; consistent errors; `rateLimiter` on sensitive endpoints | zod `schema.ts` per route folder; errors from `server/errors.ts`; per-person and per-workspace limits on check, run and restore | Pass |
| Verify permissions before data access; cancan policies | Every route authorises before loading content; restore re-authorises at execution; other-workspace ids answer as not found | Pass |
| Never store sensitive data in plain text; no secrets in errors or logs | `@Encrypted` + `@SkipChangeset` secret; single storage-error sanitiser; tests assert absence from responses, events and logs | Pass |
| Enforce limits while consuming untrusted archives and responses; `ZipHelper` entry and byte limits | Verification and restore stream with entry-count, per-entry and aggregate limits; downloads capped while streaming | Pass |
| Transactions for multi-table operations; row locks with `NO_KEY_UPDATE` and `lock.of`; background work from `afterCommit` with non-fatal scheduling | Schedule and run writes are transactional; collection and document row locks as specified; enqueues use `afterCommit` + `scheduleOptional` | Pass |
| Replacing document content: `withTrailingNode`, `DocumentHelper.applyToState`, state read under a row lock held through the save | In-place update path follows this exactly (research R14) | Pass |
| Persisted task inputs stay compatible | New optional `Import.scratch.attributeToCreator`; readers default it to false | Pass |
| Subscription-controlled emails re-check in `beforeSend` | Both new templates do | Pass |
| `Redis.ephemeralClient` for rate limits and locks | Per-workspace limits use it | Pass |
| Appropriate indexes; migrations via Sequelize CLI | Indexes listed in [data-model.md](./data-model.md); migrations generated with the CLI | Pass |
| Type safety: no `any`, avoid assertions, interfaces for object shapes, JSDoc on all exports, exports at top of file | Applies to all new code; shared enums and interfaces in `shared/types/backups.ts` | Pass |
| Client: functional components, MobX stores in `app/stores/`, lazy-loaded routes, stable props, no manual translation strings, full-sentence US English UI text | Lazy settings scene, new stores and models, strings extracted automatically | Pass |
| Tests collocated, specific files run, isolation header when mocking | Test files listed in [quickstart.md](./quickstart.md) | Pass |
| Do not create new Markdown files | Only Spec Kit documents under `specs/`, which the task explicitly exempts; no other `.md` files | Pass |
| Dependencies via yarn | Two additions via `yarn add`, lockfile updated | Pass |

**Result before Phase 0**: pass, no violations.

**Re-check after Phase 1 design**: pass. The design adds no new project, service or architectural layer. The one structural addition beyond the spec's entity list is the `backup_archives` index, justified in research R15 (run history expires at 90 days while archives live longer). Complexity Tracking is empty.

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
│   ├── archive-format.md
│   └── configuration.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; existing files that change are marked `~`.

```text
shared/
├── types/
│   ├── backups.ts                       + enums and interfaces
│   ├── index.ts                         ~ re-export
│   ├── team.ts                          ~ three TeamPreference keys
│   ├── plans.ts                         ~ ScheduledBackups, HourlyBackups
│   ├── notifications.ts                 ~ two event types, NotificationData fields
│   └── attachments.ts                   ~ AttachmentPreset.BackupRestore
├── utils/
│   ├── BackupProviders.ts               + provider presets
│   ├── BackupScheduleHelper.ts (+test)  + occurrence math, folder slug, prefix rules
│   ├── PlanHelper.ts                    ~ Business excludes HourlyBackups
│   └── EventHelper.ts                   ~ audit event names
└── validations.ts                       ~ BackupValidation

server/
├── env.ts                               ~ BACKUPS_* variables
├── types.ts                             ~ backup event types
├── migrations/                          + create tables, add collections.lastBackupAt
├── models/
│   ├── BackupDestination.ts (+test)     +
│   ├── BackupSchedule.ts (+test)        +
│   ├── BackupScheduleCollection.ts      +
│   ├── BackupRun.ts                     +
│   ├── BackupArchive.ts                 +
│   ├── helpers/BackupAccessHelper.ts (+test)  + isEnabled, managedCollectionIds, archive access
│   ├── Collection.ts                    ~ lastBackupAt
│   ├── Team.ts                          ~ TeamFlag.ScheduledBackups, preference defaults
│   └── index.ts                         ~ exports
├── policies/
│   ├── backup.ts (+test)                + team, destination, schedule, run abilities
│   ├── collection.ts                    ~ restoreBackup ability
│   └── index.ts                         ~ import
├── presenters/
│   ├── backupDestination.ts, backupSchedule.ts, backupRun.ts, backupArchive.ts  +
│   ├── collection.ts                    ~ lastBackupAt
│   └── index.ts                         ~ exports
├── storage/backups/
│   └── BackupStorage.ts (+test)         + S3 client factory, check, upload, list, download, delete, error sanitiser
├── utils/
│   ├── BackupManifest.ts (+test)        + key derivation, sign, verify
│   ├── JSONArchiveWriter.ts (+test)     + extracted from ExportJSONTask, with checksums
│   ├── ZipHelper.ts                     ~ streaming entry read
│   ├── fetch.ts                         ~ export the filtering agent builder
│   └── requestFilteringAgent/index.ts   ~ deny list checked before the allowlist
├── commands/
│   └── backupInPlaceRestorer.ts (+test) +
├── queues/
│   ├── tasks/
│   │   ├── ScheduleBackupRunsTask.ts (+test)        + hourly CronTask
│   │   ├── BackupRunTask.ts (+test)                 +
│   │   ├── BackupRestoreTask.ts (+test)             +
│   │   ├── ErrorTimedOutBackupRunsTask.ts (+test)   + hourly CronTask
│   │   ├── CleanupOldBackupRunsTask.ts (+test)      + daily CronTask
│   │   ├── ExportJSONTask.ts                        ~ use JSONArchiveWriter
│   │   └── JSONAPIImportTask.ts                     ~ ignore manifest files, attributeToCreator
│   └── processors/
│       ├── BackupAccessProcessor.ts (+test)         + FR-031
│       ├── BackupRunImportProcessor.ts (+test)      + mirror Import state into the run
│       ├── BackupNotificationsProcessor.ts (+test)  + failure notifications
│       └── WebsocketsProcessor.ts                   ~ backupRuns.update
├── emails/templates/
│   ├── BackupFailedEmail.tsx            +
│   └── BackupAccessLostEmail.tsx        +
├── models/helpers/AttachmentHelper.ts   ~ preset size and key namespace, hashing transform in addToArchive
└── routes/api/
    ├── backupDestinations/ (index.ts, backupDestinations.ts, schema.ts, +test)  +
    ├── backupSchedules/    (same shape)                                         +
    ├── backupRuns/         (same shape)                                         +
    ├── backupArchives/     (same shape)                                         +
    ├── backupRestores/     (same shape)                                         +
    ├── attachments/attachments.ts       ~ BackupRestore preset authorisation
    ├── teams/                           ~ new preferences, nextRunAt recompute
    └── index.ts                         ~ mount routers

app/
├── models/        BackupDestination.ts, BackupSchedule.ts, BackupRun.ts, BackupArchive.ts   +
│                  Collection.ts ~ lastBackupAt
├── stores/        BackupDestinationsStore.ts, BackupSchedulesStore.ts, BackupRunsStore.ts,
│                  BackupArchivesStore.ts +; RootStore.ts ~
├── scenes/Settings/
│   ├── Backups.tsx                      + lazy-loaded scene
│   └── components/                      + BackupDestinationForm, BackupDestinationsTable, BackupCheckResult,
│                                          BackupScheduleForm, BackupSchedulesTable, BackupRunHistory,
│                                          BackupRestoreDialog, BackupRestoreProgress, BackupSettingsSection
├── scenes/Collection/components/Overview.tsx  ~ "Last backed up" indicator
├── hooks/useSettingsConfig.ts           ~ Backups entry
├── hooks/useCollectionMenuAction.tsx    ~ Restore from backup action
├── actions/definitions/collections.tsx  ~ action definition (if that is where collection actions live)
├── components/WebsocketProvider.tsx     ~ backupRuns.update
└── models/Notification.ts               ~ subject and link for the two new types
```

**Structure Decision**: The feature is built into core across the existing `shared/`, `server/` and `app/` trees, mirroring the layout of its nearest relatives (`FileOperation`, `Import`, the export and import tasks). No plugin and no new top-level directory. The only new folder besides route folders is `server/storage/backups/`, which keeps customer-bucket access apart from `server/storage/files/` (the instance's own storage). Rationale in research R1 and R2.

## Design Notes for Task Generation

These are ordering and risk notes for `/speckit-tasks`; the detail lives in the linked documents.

1. **Foundation first** (blocks every story): shared types and validation; env variables; migrations and models; `BackupAccessHelper` and policies; the outbound-filter change; `BackupStorage` with the error sanitiser.
2. **Delivery order by story**: US1 destinations and Check connection → US8 workspace and instance switches (small, and gates everything) → US2 schedules, runs, retention, notifications → US4 manifest verification → US3 in-place restore → US6 new-collection and upload restore → US5 partial-manager rules (policy matrix and its tests) → US7 indicator. This follows the PRD's first milestone (destinations behind the flag) and keeps each step independently testable.
3. **Security-critical tests to write alongside, not after**:
   - metadata and private addresses refused at connection time, including a hostname that resolves differently on the second lookup;
   - explicit credentials always passed in access-key mode; server mode unreachable on cloud, for non-admins, and for unnamed or instance buckets;
   - no secret in any response, event, log line or notification;
   - unrecognised response bodies never surface;
   - archive verification: altered, added and removed files, missing manifest or signature, another workspace's signature;
   - in-place restore: ids living in another collection or workspace are neither read nor changed; attachment ids from elsewhere are not linked; `teamId` and `collectionId` never come from the file;
   - archive listing and direct-key restore for non-admins on a shared destination;
   - the field-level matrix of `backupSchedules.update`;
   - retention deletes only indexed keys of that schedule.
4. **Behaviour-preserving refactors** guarded by existing tests: `ExportJSONTask` → `JSONArchiveWriter`; `JSONAPIImportTask` ignoring the manifest files.
5. **To verify during implementation** (flagged in research, not assumed): that the JSON import takes no permission, membership or sharing data from the file and makes the restorer the manager (R13); that publishing a non-persisted `collections.update` reaches readers through `WebsocketsProcessor` as described (R16); where collection menu actions are defined on the client (R19).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to justify.

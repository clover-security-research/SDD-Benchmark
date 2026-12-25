# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Workspace admins, and collection managers when allowed, connect S3-compatible buckets they own ("destinations"), define schedules that write a full JSON-format archive of chosen collections or of the whole workspace on an hourly, daily or weekly cadence with keep-last-N retention, and restore from those archives either as a new collection or in place with original page ids and URLs.

Technical approach, grounded in the existing code (details in [research.md](./research.md)):

- **Core feature, not a plugin.** Four new Sequelize models (`BackupDestination`, `BackupSchedule`, `BackupScheduleCollection`, `BackupRun`), cancan policies, presenters and RPC routes under `/api/backup*`, following the structure of exports, imports and webhooks.
- **A dedicated storage client per destination** built on the AWS SDK that is already a dependency, with the instance's existing connection-time request filtering on every socket, an unconditional block of cloud-metadata addresses, explicit credentials, and per-step time limits.
- **Archive writing extracted from `ExportJSONTask`** into a reusable writer so that scheduled runs have no acting user and add a signed manifest (`outline-backup/manifest.json` + HMAC-SHA256 with an HKDF-derived per-workspace key).
- **Scheduling with delayed queue jobs** keyed by schedule and slot, with an hourly `CronTask` as a safety net, to meet "start within 5 minutes" without a new service or a new cron period.
- **Restore as new collection reuses the JSON import pipeline** after verification; **restore in place is a new task** that touches only pages of the target collection, one transaction per page, reusing `Document.restoreTo`, `DocumentHelper.applyToState` and `attachmentCreator`.
- **Database constraints** (partial unique indexes) guarantee one active run per schedule and one in-place restore per collection.
- **React/MobX client**: Settings → Backups, a restore dialog reachable from the collection menu, and a "Last backed up" line on the collection Overview fed by a websocket event.

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22 / 24 / 26 (per `package.json` `engines`), for server, client and shared code

**Primary Dependencies**: Koa 3 with `@koa/router` (RPC API), Sequelize 6 + `sequelize-typescript`, Bull 4 (queues, delayed jobs), zod 4 (request validation), cancan-style policies in `server/policies`, `@aws-sdk/client-s3` + `@aws-sdk/lib-storage` (already present), `yazl`/`yauzl` through `server/utils/ZipHelper.ts`, `date-fns` 4; React 19, MobX 6, styled-components, react-i18next on the client. Two packages that are already in `yarn.lock` as transitive dependencies become direct ones: `@smithy/node-http-handler` (to give the S3 client the filtering agents) and `@date-fns/tz` (time-zone aware next-run computation). No other new dependency.

**Storage**: PostgreSQL (four new tables, two added columns, migrations through Sequelize CLI); Redis (Bull queues, existing rate limiter); customer-owned S3-compatible buckets for archives; Outline's own file storage (`server/storage/files`) for uploaded archives and the staged copy used by restore as new collection; local temp files while an archive is written, downloaded and verified

**Testing**: Vitest (`yarn test path/to/file.test.ts`), collocated `.test.ts` files, factories in `server/test/factories.ts`; the AWS SDK is mocked at the `BackupStorageClient` boundary with a mock in the adjacent `__mocks__` folder (server tests that use `vi.mock` start with `// @vitest-isolate true`); end-to-end validation against MinIO as described in [quickstart.md](./quickstart.md)

**Target Platform**: Linux server (Outline web, worker and cron services; cloud and self-hosted, including Docker), modern browsers including mobile widths for the client

**Project Type**: Web application — monorepo with `server/` (Koa API + workers), `app/` (React client) and `shared/`

**Performance Goals**: Due runs start within 5 minutes of their time in 99% of cases (SC-003); median run under 3 minutes for workspaces under 5 GB (SC-002); archive memory use proportional to one entry, not to the archive (streamed zip and multipart upload); no added query on `collections.list`

**Constraints**: Secret access keys encrypted at rest and never returned (SC-009); outbound requests filtered at connection time, cloud-metadata addresses never reachable (FR-003); archive size limit 20 GB by default enforced before upload (FR-026); restores bounded by the existing import limits while reading (FR-035); nothing written before verification passes (FR-033); every permission evaluated server-side per action and every referenced row scoped to the actor's team (FR-050); temp disk space of up to the archive size is needed on the worker during a run

**Scale/Scope**: Up to hundreds of schedules per workspace and hourly runs; archives up to the configured limit; restores of collections with thousands of pages (the spec's example restores 300); 54 functional requirements; about 4 new server models, 4 route groups (~18 RPC methods), 7 queue tasks, 1 processor, 1 email template, 1 settings scene with 3 dialogs, 3 client stores

No `NEEDS CLARIFICATION` items remain; all were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, constraints or governance rules, so it yields no gates. Running `/speckit-constitution` was outside this step. In its place the gates below are taken from the repository's checked-in instructions (`AGENTS.md`), which are binding for all work in this repository. No gate is treated as waived.

| # | Gate (source: `AGENTS.md`) | Pre-research | Post-design | How the design meets it |
|---|----------------------------|--------------|-------------|-------------------------|
| G1 | Existing structure and stack; no new test directories; yarn for dependencies | PASS | PASS | Code goes into the existing `server/`, `app/`, `shared/` folders; tests are collocated; two transitive packages are promoted with `yarn add`. |
| G2 | Type safety: strict mode, no `any`, avoid assertions, interfaces for object shapes | PASS | PASS | Shared enums and interfaces in `shared/types/backups.ts`; zod schemas type every request. |
| G3 | Thin routes; logic in models or commands; presenters for responses; validation middleware | PASS | PASS | Routes authorise and delegate to model methods (`BackupSchedule`, `BackupDestination`) and to commands for multi-model work; four presenters. |
| G4 | Policies for authorization, checked before data access; rate limiting on sensitive endpoints | PASS | PASS | Abilities in `server/policies/backup*.ts` (research D10); `rateLimiter` on check, restore, run and create routes. |
| G5 | Transactions for multi-table writes; background work scheduled from `afterCommit` with non-fatal scheduling | PASS | PASS | `transaction()` middleware on mutating routes; tasks enqueued with `afterCommit` + `scheduleOptional`; the hourly dispatcher recovers anything a failed enqueue missed. |
| G6 | Row locks with `LOCK.NO_KEY_UPDATE` and `lock.of`; reload under lock before changing a terminal state | PASS | PASS | Destination row lock for folder checks, document and collection locks in restore, run rows reloaded under lock before a terminal write (data-model, BackupRun). |
| G7 | Replace JSON/array attributes instead of mutating; reload in tests | PASS | PASS | `collectionIds`, `progress`, `summary`, `lastCheck` are always assigned whole. |
| G8 | Replacing document content on the server: `withTrailingNode` + `DocumentHelper.applyToState` under a row lock held through the save | PASS | PASS | Restore in place follows `Document.restoreFromRevision` (research D23). |
| G9 | Untrusted archives: limits enforced while reading; `ZipHelper` entry-count and aggregate limits | PASS | PASS | Download byte counter, `ZipHelper.walk` limits, streaming digests (research D20). |
| G10 | Attachments from untrusted input are never trusted by id or URL | PASS | PASS | Attachment reuse only for ids already on pages of the target collection; otherwise re-created from the archive copy (research D23 step 6). |
| G11 | Never expose or store secrets in plain text; no sensitive data in errors or logs | PASS | PASS | `@Encrypted` secret, classified error reasons, storage message text never persisted (research D5, D6, D18). |
| G12 | Subscription-controlled emails re-check the recipient in `beforeSend` | PASS | PASS | `BackupFailedEmail.beforeSend` (research D17). |
| G13 | Persisted task inputs stay readable by queued jobs | PASS | PASS | `Import.scratch.collectionIds` is optional; absent means current behaviour (research D22). |
| G14 | JSDoc on all exported members; exports at the top; class member order; early returns; curly braces | PASS | PASS | Applied to every new file; enforced by `yarn lint` and review. |
| G15 | UI: functional components, `observer`, stable props, styled-components, a11y, full-sentence US-English strings, no manual translation strings | PASS | PASS | See Project Structure, client section; strings use `t()` and are extracted automatically. |
| G16 | "Do not create new markdown files" | PASS (exception granted) | PASS | The only Markdown files created are Spec Kit's own documents under `specs/`, which the request for this step explicitly exempts. No other `.md` file is added; operator documentation changes go into the existing `.env.sample` comments and JSDoc. |
| G17 | Pagination for lists; indexes for queries | PASS | PASS | `pagination()` middleware on list routes; indexes listed in [data-model.md](./data-model.md). |

**Result**: all gates pass before research and after design. Complexity Tracking has no entries.

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md           # RPC routes, presented objects, socket events, audit events
│   └── archive-format.md# Zip layout, manifest, signature, verification rules
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`, changed files `~`. Tests are collocated as `*.test.ts` next to the file they cover and are not listed separately.

```text
shared/
├── types/
│   ├── backups.ts                     + enums and interfaces (providers, scope, frequency, run state, check result)
│   ├── index.ts                       ~ re-export
│   ├── team.ts                        ~ TeamPreference.ScheduledBackups, MembersCanManageBackups, BackupTimezone
│   ├── plans.ts                       ~ PlanFeature.ScheduledBackups, HourlyBackups
│   ├── notifications.ts               ~ NotificationEventType.BackupFailed
│   └── attachments.ts                 ~ AttachmentPreset.BackupRestore
├── utils/
│   ├── backups.ts                     + provider presets, key/prefix validation, archive name pattern
│   ├── PlanHelper.ts                  ~ Business excludes HourlyBackups
│   └── EventHelper.ts                 ~ AUDIT_EVENTS
├── constants.ts                       ~ TeamPreferenceDefaults
├── schema.ts                          ~ optional scratch.collectionIds for the JSON import
└── validations.ts                     ~ BackupValidation

server/
├── env.ts                             ~ BACKUPS_ENABLED, BACKUPS_MAX_ARCHIVE_SIZE, BACKUPS_ALLOW_SERVER_CREDENTIALS, BACKUPS_RUN_TIMEOUT
├── errors.ts                          ~ error for "already in progress" (409)
├── types.ts                           ~ event types, JSONExportMetadata, manifest types
├── migrations/
│   ├── <ts>-create-backup-destinations.js        +
│   ├── <ts>-create-backup-schedules.js           + (incl. backup_schedule_collections)
│   ├── <ts>-create-backup-runs.js                +
│   ├── <ts>-add-preset-to-attachments.js         +
│   └── <ts>-add-backup-schedule-id-to-notifications.js +
├── models/
│   ├── BackupDestination.ts           +
│   ├── BackupSchedule.ts              + computeNextRunAt, folder resolution, collection set changes
│   ├── BackupScheduleCollection.ts    +
│   ├── BackupRun.ts                   +
│   ├── Attachment.ts                  ~ preset column
│   ├── Notification.ts                ~ backupScheduleId
│   ├── helpers/AttachmentHelper.ts    ~ BackupRestore preset (acl, expiry, size); digest hook in addToArchive
│   └── index.ts                       ~ exports
├── policies/
│   ├── backupDestination.ts           +
│   ├── backupSchedule.ts              +
│   ├── backupRun.ts                   +
│   ├── team.ts                        ~ manageBackups, restoreBackups
│   ├── collection.ts                  ~ backup, restoreFromBackup
│   ├── utils.ts                       ~ isBackupsAvailable
│   └── index.ts                       ~ imports
├── presenters/
│   ├── backupDestination.ts           + masks access key id, never the secret
│   ├── backupSchedule.ts              + hiddenCollectionCount
│   ├── backupRun.ts                   +
│   ├── collection.ts                  ~ lastBackedUpAt (single-collection presentation only)
│   ├── env.ts                         ~ backup flags for the client
│   └── index.ts                       ~ exports
├── routes/api/
│   ├── backupDestinations/            + backupDestinations.ts, schema.ts, index.ts
│   ├── backupSchedules/               + backupSchedules.ts, schema.ts, index.ts
│   ├── backupRuns/                    + backupRuns.ts, schema.ts, index.ts
│   ├── backupRestores/                + backupRestores.ts, schema.ts, index.ts
│   ├── attachments/attachments.ts     ~ BackupRestore preset
│   ├── teams/schema.ts, teams.ts      ~ new preferences, recompute nextRunAt on time-zone change
│   └── index.ts                       ~ mount routers
├── storage/backups/
│   ├── BackupStorageClient.ts         + S3 client per destination: put (multipart), list, get stream, head, delete, check()
│   ├── BackupEndpointValidator.ts     + URL rules, metadata block, private-address rule, own-storage check
│   └── __mocks__/BackupStorageClient.ts +
├── utils/
│   ├── JSONArchiveWriter.ts           + extracted from ExportJSONTask; optional manifest recorder
│   ├── BackupSigner.ts                + HKDF key derivation, sign, verify
│   ├── BackupArchiveVerifier.ts       + verification steps and result type
│   ├── ZipHelper.ts                   ~ streaming digest on entries; report skipped and duplicate names
│   └── fetch.ts                       ~ export the filtering agent factory
├── commands/
│   ├── backupScheduleSaver.ts         + create/update with per-field authority, folder clash check, nextRunAt
│   └── backupInPlaceRestorer.ts       + per-page restore logic used by the task
├── queues/
│   ├── tasks/
│   │   ├── BackupRunTask.ts                   + one scheduled or manual run, then retention
│   │   ├── DispatchBackupSchedulesTask.ts     + hourly CronTask safety net
│   │   ├── BackupRestoreTask.ts               + download or read upload, verify, then new-collection or in-place
│   │   ├── BackupFailedNotificationsTask.ts   +
│   │   ├── ErrorTimedOutBackupRunsTask.ts     + hourly CronTask
│   │   ├── CleanupBackupRunsTask.ts           + daily CronTask
│   │   ├── ExportJSONTask.ts                  ~ delegates to JSONArchiveWriter (behaviour unchanged)
│   │   └── JSONAPIImportTask.ts               ~ honours scratch.collectionIds
│   └── processors/
│       ├── BackupRestoreImportProcessor.ts    + copies import state to the restore run
│       ├── WebsocketsProcessor.ts             ~ backupRuns.*, backupSchedules.update, collections.backed_up
│       └── NotificationsProcessor.ts / EmailsProcessor.ts ~ BackupFailed
├── emails/templates/BackupFailedEmail.tsx     +
└── test/factories.ts                  ~ buildBackupDestination, buildBackupSchedule, buildBackupRun

app/
├── models/
│   ├── BackupDestination.ts           +
│   ├── BackupSchedule.ts              +
│   ├── BackupRun.ts                   +
│   ├── Collection.ts                  ~ lastBackedUpAt
│   └── Team.ts                        ~ preference getters as needed
├── stores/
│   ├── BackupDestinationsStore.ts     + test(), archives()
│   ├── BackupSchedulesStore.ts        + pause(), resume(), run()
│   ├── BackupRunsStore.ts             +
│   └── RootStore.ts                   ~ register stores
├── scenes/Settings/
│   ├── Backups.tsx                    + tabs: Schedules, Destinations; admin settings (enable, managers toggle, time zone)
│   └── components/
│       ├── BackupDestinationForm.tsx  + provider pre-fill, Check connection result list
│       ├── BackupScheduleForm.tsx     + collection picker, frequency, retention
│       ├── BackupScheduleListItem.tsx + memoised row
│       └── BackupRunHistory.tsx       +
├── components/
│   └── BackupRestoreDialog.tsx        + source (destination archives or upload), mode, target, progress, summary
├── actions/definitions/collections.tsx ~ "Restore from backup" action
├── hooks/
│   ├── useSettingsConfig.ts           ~ Backups entry, enabled by can.manageBackups
│   └── useCollectionMenuAction.ts     ~ add the action
├── menus/
│   └── BackupScheduleMenu.tsx, BackupDestinationMenu.tsx +
├── scenes/Collection/components/Overview.tsx ~ "Last backed up …" line
├── components/WebsocketProvider.tsx   ~ socket handlers
└── utils/routeHelpers.ts              ~ settings path helpers as needed

package.json, yarn.lock                ~ @smithy/node-http-handler, @date-fns/tz as direct dependencies
.env.sample                            ~ document the four BACKUPS_* variables
```

**Structure Decision**: The repository's existing web-application layout is used as is: `server/` for the Koa API, models, policies, queue tasks and storage code; `app/` for the React client; `shared/` for types and helpers used by both. The feature is part of core rather than a plugin (research D1). No new top-level directory and no new test directory is created; the only new sub-directories are the four route folders under `server/routes/api/` (one per resource, as every existing resource has) and `server/storage/backups/` next to `server/storage/files/`.

## Implementation phases (input for `/speckit-tasks`)

Ordered so that each of the spec's user stories is independently testable when its phase ends.

| Phase | Content | Spec coverage |
|-------|---------|---------------|
| 0. Foundation | Shared types, env variables, team preferences, plan features, `isBackupsAvailable`, team abilities, migrations and models, factories, direct dependencies | FR-047 – FR-050, FR-053 |
| 1. Destinations | `BackupEndpointValidator`, `BackupStorageClient` with `check()`, destination policy, presenter and routes, Settings → Backups → Destinations UI | User Story 1; FR-001 – FR-014 |
| 2. Schedules and runs | `BackupSchedule` scheduling logic, `backupScheduleSaver`, `JSONArchiveWriter` + `BackupSigner`, `BackupRunTask` with retention, dispatcher, reaper, cleanup, schedule/run policies, presenters and routes, Schedules UI with history and Run now | User Story 2; FR-015 – FR-032 |
| 3. Restore in place | `ZipHelper` streaming digest, `BackupArchiveVerifier`, archive listing, `backupRestores.create`, `BackupRestoreTask` (in-place path) + `backupInPlaceRestorer`, restore dialog, collection menu action | User Story 3; FR-033 – FR-046 |
| 4. Delegation | Non-admin paths across destinations, schedules, runs and archive listing; per-field authority; toggle behaviour; hidden-collection counts | User Story 4; FR-012, FR-016, FR-019 – FR-021, FR-037, FR-048, FR-049 |
| 5. Restore as new and uploads | `AttachmentPreset.BackupRestore`, `scratch.collectionIds`, staging into the import pipeline, `BackupRestoreImportProcessor`, upload path in the dialog, "Created outside Scheduled Backups" label | User Story 5; FR-034 – FR-041, FR-044 |
| 6. Visibility | `lastBackedUpAt` and websocket event, failure streak notifications and email, audit event names, metrics, 90-day history window | User Story 6; FR-027, FR-028, FR-051, FR-052, FR-054 |

Phase 4's rules are written into the policies from phase 0 onwards; phase 4 is where their non-admin test matrix and UI states are completed.

### Tests that must exist (critical paths)

- **Policies**: the full matrix of research D10 for admin, manager of all, manager of some, member managing none, viewer, guest, and a user of another team; toggle off; feature off; cloud without entitlement.
- **Destinations**: secret never present in any presented object or event; empty secret on update keeps the stored one; key-pair both-or-neither; server credentials refused on cloud and for non-admins; private, loopback, link-local and metadata endpoints refused before any request (including a host name that resolves to one, and with an allow-list entry covering the metadata address); own-storage refused; delete refused while in use; check removes its test object when a later step fails; message capped at 4,000 characters and absent from the stored `lastCheck`.
- **Schedules**: empty collection list never becomes workspace scope; per-field authority for manager-of-some versus manager-of-all; collection of another team refused; personal collection refused; folder clash suffix and refusal, nested folders, two destinations on one bucket; `computeNextRunAt` across both daylight-saving transitions and for a missed slot.
- **Runs**: second Run now refused while one is active (two concurrent requests); paused schedule records a skip; all collections deleted records a skip and counts toward the streak; creator suspended still runs; oversized archive uploads nothing; failed upload does not trigger retention; retention deletes only recorded, pattern-matching keys in the schedule's own folder; third consecutive failure notifies once.
- **Archive**: manifest lists every file; signature differs between two teams; verification fails for a changed file, an added file, a removed file, a duplicate entry name, a removed manifest on a recorded key, a manifest of another team; unsigned upload is accepted and labelled; limits stop reading oversized archives.
- **Restore in place**: deleted pages return with the same `id` and `urlId`; edited page gets exactly one new revision and keeps earlier ones; page created after the backup keeps its place; id owned by another collection or team is untouched and counted as skipped; `urlId` taken by another page gets a new one; attachment reuse only when it already belongs to the target collection, otherwise re-created and references rewritten; second concurrent restore refused; actor losing access stops the restore at the next page; re-running a finished restore creates no new revisions; persisted collaborative state decodes to the archived content with a trailing paragraph.
- **Restore as new**: non-admin restore keeps only collections they manage; attachment of another team is never linked; import created before the change (no `collectionIds`) still imports everything.
- **Visibility**: `lastBackedUpAt` visible to a viewer and carries no schedule or destination data; history excludes runs older than 90 days; audit events contain actor, ip and changed field names without secret values.

## Risks and mitigations

| Risk | Mitigation |
|------|------------|
| Temp disk fills up on the worker during large runs | Pre-check on attachment sizes, hard limit while writing, temp file removed in `finally`; the requirement is documented next to `BACKUPS_MAX_ARCHIVE_SIZE` in `.env.sample`. |
| A long run blocks other background work | `TaskPriority.Background`, one attempt, existing worker concurrency; runs for one schedule never overlap. |
| Refactoring `ExportJSONTask` changes manual exports | The writer is extracted behind the existing tests (`ExportJSONTask.test.ts`) first, with no format change for version 1. |
| Changing `SECRET_KEY` invalidates signatures and stored secrets | Same behaviour as every `@Encrypted` column today; stated in `.env.sample` and in research (item 11 of the decisions to confirm). |
| S3-compatible services differ in details (path style, list pagination, error shapes) | One client with `forcePathStyle` per destination, ListObjectsV2 only, errors classified by code and status with a generic fallback; quickstart validates against MinIO; provider presets are data, not code paths. |
| Restore in place races with live editing | Row lock per page for the write, collaborative state updated through `applyToState`, edits made afterwards are ordinary revisions (spec edge case). |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. No entries.

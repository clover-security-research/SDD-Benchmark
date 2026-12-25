# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

## Summary

Automatic, integrity-checked backups of collections (or the whole workspace) to customer-owned S3-compatible storage, with run history, collection-manager self-service, and restore either in place (matching by page id, preserving ids and URLs) or as a new collection. Technical approach: a first-party server plugin `plugins/backups` with new Sequelize models (destinations, schedules, runs), an hourly `CronTask` that claims due schedules and enqueues per-schedule run tasks, a user-independent refactor of the existing JSON export to build archives (format v2 plus HMAC-signed `manifest.json`), a streaming S3 client protected by the instance's SSRF filtering agent, a restore task that reuses document/attachment commands so revisions and events fire as for manual edits, and a Settings → Backups UI plus a collection "Restore from backup" dialog. Details in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repo

**Primary Dependencies**: Koa, Sequelize, BullMQ task queue, `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` (existing), `yazl`/`yauzl` via `ZipHelper`, `date-fns-tz`, React, MobX, styled-components, zod

**Storage**: PostgreSQL (3 new tables, migrations), Redis (queues), customer S3-compatible bucket (archives), temp files for archive build

**Testing**: Vitest (`yarn test <file>`); server tests colocated; tests using `vi.mock` start with `// @vitest-isolate true`

**Target Platform**: Linux server (self-hosted and Outline cloud) plus responsive web client

**Project Type**: Web application monorepo (`app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: Runs start within 5 minutes of due time; 300-page in-place restore under 10 minutes; median run under 3 minutes for workspaces under 5 GB

**Constraints**: Streaming only (40 GB archives, no in-memory archive); max archive size default 20 GB; 20 s per connection-check step; no secrets in responses, logs or events; SSRF protections on cloud; run independent of any user's access but confined to team and listed collections

**Scale/Scope**: 3 models, ~7 API resources, 5 background tasks, 1 processor, 1 email, ~8 UI screens/dialogs

No NEEDS CLARIFICATION items remain; see research.md for the decisions.

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template (no ratified principles), so there are no project-specific gates. The repository's `AGENTS.md` serves as the de facto standard; the design is checked against it:

| Rule | Status |
|---|---|
| Thin routes, logic in models/commands | Pass: access rules in `BackupScheduleAccess`, restore in commands/tasks |
| Policies in `server/policies`, permissions verified before data access | Pass: new policies + field-level checks |
| Validation middleware + zod schemas, presenters | Pass |
| Migrations via Sequelize CLI, indexes, transactions, row locks (`NO_KEY_UPDATE`) | Pass (see data-model) |
| Background work scheduled in `afterCommit`, non-fatal | Pass (R4) |
| ZIP limits, stream attachments with `AttachmentHelper.addToArchive` + abort signal | Pass (R6, R13) |
| Rate limiting on sensitive endpoints; encrypted secrets; no secrets in logs | Pass (R9, R10, R17) |
| Retryable tasks drain parallel work with `Promise.allSettled`; terminal states preserved | Pass (R12, data-model transitions) |
| Redis ephemeral client for request-path locks | Pass (check endpoint limits) |
| JSDoc, named exports, no new non-spec markdown | Pass |

**Gate result**: PASS before research. **Post-design re-check**: PASS; no violations, Complexity Tracking not needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── api.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/backups/
├── plugin.json
├── server/
│   ├── index.ts                         # PluginManager registrations (API, Tasks, Processor, enabled hook)
│   ├── api/{backupDestinations,backupSchedules,backupRuns,backups}.ts (+ schema.ts, tests)
│   ├── tasks/{ScheduleBackupsTask,RunBackupTask,RestoreBackupTask,CleanupOldBackupRunsTask}.ts
│   ├── processors/BackupsProcessor.ts   # failure-streak notifications, websocket events
│   ├── presenters/
│   ├── lib/{S3Client,connectionCheck,manifest,signing,schedule,prefix,retention,restore}.ts (+ tests)
│   └── test/                            # in-process S3 stub
└── client/
    ├── Settings.tsx, components/{Destinations,Schedules,History,DestinationDialog,ScheduleDialog}.tsx
    └── RestoreFromBackupDialog.tsx

server/models/{BackupDestination,BackupSchedule,BackupRun}.ts (+ tests, index.ts export)
server/models/helpers/{BackupScheduleAccess,JSONExportHelper}.ts
server/policies/{backupDestination,backupSchedule,backupRun}.ts (+ index.ts, team.ts entitlement)
server/migrations/<timestamp>-create-backups.js
server/emails/templates/BackupFailedEmail.tsx
server/queues/tasks/ExportJSONTask.ts      # refactor to share helper; keep behavior
server/queues/tasks/JSONAPIImportTask.ts   # accept exportVersion 1 and 2
server/presenters/collection.ts            # lastBackedUpAt
server/env.ts                              # BACKUPS_ENABLED, BACKUP_MAX_ARCHIVE_SIZE, BACKUP_ALLOW_DEFAULT_CREDENTIALS
server/types.ts                            # event names, archive/manifest types
shared/types/{team.ts,plans.ts,notifications.ts}  # preferences, PlanFeature, NotificationEventType
shared/i18n                                 # extracted automatically
app/models/{BackupDestination,BackupSchedule,BackupRun}.ts
app/stores/{BackupDestinations,BackupSchedules,BackupRuns}Store.ts
app/scenes/Collection/…                    # Overview "Last backed up", ⋯ menu entry
```

**Structure Decision**: Existing monorepo web-application layout. Feature code in a new `plugins/backups` (modelled on `plugins/webhooks`), with models, policies, migrations, shared enums and presenter changes in their conventional central locations because those registries are not plugin-extensible.

## Phasing Guidance (input to /speckit-tasks)

1. Foundations: migration, models, env, enums, policies, `BackupScheduleAccess`, prefix/schedule-time libs (P1 prerequisites).
2. US1 destinations + Check connection (S3 client with SSRF agent).
3. US2 schedules, cron claim, run task, retention, history, notifications.
4. US5 signing/verification (needed before restore) and US3 in-place restore.
5. US4 new-collection/upload restore; US6 manager access and "Last backed up"; US7 flags, plans, metrics, audit, cleanup.
6. UI per story; permission test matrix for every action (SC-006); secret-leak tests (SC-007).

## Complexity Tracking

No constitution violations; nothing to justify.

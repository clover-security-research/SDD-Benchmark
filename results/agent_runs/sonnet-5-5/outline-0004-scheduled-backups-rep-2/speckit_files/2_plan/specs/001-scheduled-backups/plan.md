# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

## Summary

Add scheduled, off-site backups of collections to customer-owned S3-compatible buckets, plus a restore that preserves page ids and URLs. It is built as a new first-party plugin, `plugins/backups`, following the layout of `plugins/webhooks` (server API, tasks, presenters, policies; client settings UI). It reuses the existing JSON export format (`ExportJSONTask`), the JSON import pipeline (`JSONImportsProcessor` / `JSONAPIImportTask`) for restore as new collection, the hourly `CronTask` infrastructure for scheduling, and the hardened `fetch` and `ZipHelper` utilities for outbound and archive-safety rules. Archives gain a signed manifest (HMAC-SHA256, per-workspace key derived from `SECRET_KEY`). In-place restore is a new background task that matches pages by id within the workspace, writes new revisions, and records events so collaboration, search and history update normally. See [research.md](./research.md) for decisions.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repo; React 18 frontend

**Primary Dependencies**: Koa and `@koa/router`, Sequelize, Bull queues (existing `queues/`), `@aws-sdk/client-s3` (already used by `S3Storage`, lazy-loaded), yazl/yauzl via `ZipHelper`, MobX, styled-components

**Storage**: PostgreSQL (3 new tables, see [data-model.md](./data-model.md)); destination secrets encrypted with the existing `vaults` encrypted-column pattern; archives in the customer bucket

**Testing**: Vitest (`yarn test <file>`), collocated `*.test.ts`; server tests use existing factories in `server/test/factories.ts`; S3 is exercised against a mocked client, plus an optional MinIO check in [quickstart.md](./quickstart.md)

**Target Platform**: Linux server (self-hosted and cloud) and the responsive web client

**Project Type**: Web application, monorepo (`app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: Median run under 3 minutes for workspaces under 5 GB; 300-page in-place restore completes with live progress

**Constraints**: Streaming upload and download (no whole-archive buffering); archive cap (default 20 GB, env-configurable); restore limits on entries, expanded size and read bytes; 20 s per Check connection step; at most one run per schedule in flight

**Scale/Scope**: Dozens of schedules per workspace; hourly dispatch granularity; run history kept 90 days

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no enforceable principles. The repository's `AGENTS.md` is treated as the governing standard instead. Gates derived from it:

| Gate | Status |
|------|--------|
| Thin routes, logic in models/commands/helpers, presenters for responses | Pass (see structure) |
| Authorization via `server/policies`, `authorize()` before data access | Pass (new `backupSchedule`, `backupDestination` policies) |
| Validation via zod schemas and `validate` middleware | Pass |
| Rate limiting on sensitive endpoints (check connection, run now, restore) | Pass |
| Outbound requests obey `ALLOWED_PRIVATE_IP_ADDRESSES`; untrusted archive limits via `ZipHelper` | Pass (R3, R9) |
| Secrets never in responses, logs or events | Pass (R4) |
| Transactions, `afterCommit` non-fatal scheduling, row locks | Pass (R6, R8) |
| `Redis.ephemeralClient` for locks | Pass (R6) |
| Streaming archive handling, cancellation | Pass (R5) |
| Tests collocated, `// @vitest-isolate true` where mocking modules | Planned |
| No new markdown outside `specs/` | Pass |

Post-design re-check: no violations. No Complexity Tracking entries are required.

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
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/backups/
├── plugin.json
├── shared/
│   └── types.ts                      # providers, frequency, run state enums
├── server/
│   ├── index.ts                      # registers router, tasks, processors
│   ├── api/
│   │   ├── backupDestinations.ts     # create/update/delete/list/info/check
│   │   ├── backupSchedules.ts        # CRUD, pause/resume, run
│   │   ├── backupRuns.ts             # history, archives list, restore
│   │   └── schema.ts
│   ├── models/                       # BackupDestination, BackupSchedule, BackupRun
│   ├── policies/                     # destination and schedule abilities
│   ├── presenters/
│   ├── storage/
│   │   └── BackupStorageClient.ts    # S3 client per destination (put/list/get/delete)
│   ├── helpers/
│   │   ├── ArchiveManifest.ts        # build, sign, verify
│   │   ├── ScheduleHelper.ts         # next-run, time zone and DST logic, folder slugs
│   │   └── EndpointValidator.ts
│   ├── tasks/
│   │   ├── DispatchBackupsTask.ts    # hourly CronTask
│   │   ├── RunBackupTask.ts
│   │   ├── RestoreInPlaceTask.ts
│   │   ├── RestoreNewCollectionTask.ts
│   │   ├── CleanupBackupRunsTask.ts  # 90-day cleanup
│   │   └── BackupFailureNotifyTask.ts
│   ├── processors/                   # websocket events for run progress
│   └── emails/                       # BackupFailedEmail
├── client/
│   ├── index.tsx                     # settings route
│   ├── Settings.tsx, DestinationForm, ScheduleForm, RunHistory, RestoreDialog
│   └── stores/                       # BackupDestinationsStore etc. (app/stores registration)
server/migrations/                     # one migration for 3 tables + team preferences
server/models/Team.ts                  # preferences for enable/managers toggles (existing JSON column)
server/env.ts                          # BACKUPS_ENABLED, BACKUPS_MAX_ARCHIVE_SIZE, BACKUPS_ALLOW_DEFAULT_CREDENTIALS
app/scenes/Collection/Overview         # "Last backed up" line; collection menu entry
shared/types.ts-equivalent             # team preference keys, event names
```

**Structure Decision**: A self-contained plugin under `plugins/backups` (matching the existing plugin system), with minimal touch points in core: env settings, team preference keys, one migration, the collection Overview and menu, and the export task's archive hook so the JSON archive builder is reused rather than copied.

## Complexity Tracking

No constitution violations. Not applicable.

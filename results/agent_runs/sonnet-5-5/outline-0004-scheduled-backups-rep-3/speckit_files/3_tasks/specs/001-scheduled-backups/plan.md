# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

## Summary

Add workspace-owned backup destinations (S3-compatible buckets), recurring schedules, run history, and restore (new collection or in place). Backups reuse the existing JSON export (version 2) and add a signed manifest. Restore verifies the manifest before any write, then either reuses the JSON import path (new collection) or a new in-place restore task that matches pages by id within the workspace and target collection only. The design follows the spec's Security decisions: write-only secrets, SSRF-filtered outbound S3 traffic, split schedule permissions, access-filtered archive browsing. Everything lives in the existing Koa/Sequelize/BullMQ/React/MobX stack. See [research.md](./research.md) for decisions.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned in the repo; React 18 and MobX on the client.

**Primary Dependencies**: Koa + `@koa/router`, Sequelize (sequelize-typescript), BullMQ queues, `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` (already installed), `yazl`/`yauzl` via `ZipHelper`, vendored `requestFilteringAgent`, `date-fns`, styled-components. No new dependencies are planned.

**Storage**: PostgreSQL (3 new tables, migrations), Redis (locks, rate limits via `Redis.ephemeralClient`), customer S3 buckets (archives), existing file storage (temporary upload staging).

**Testing**: Vitest (`yarn test <file>`), collocated `*.test.ts`; server tests using `vi.mock` start with `// @vitest-isolate true`. S3 is mocked at the `S3Client` boundary; an optional MinIO check is in the quickstart.

**Target Platform**: Linux server (Outline cloud and self-hosted), responsive web client.

**Project Type**: Web application (monorepo: `server/`, `app/`, `shared/`).

**Performance Goals**: Median run under 3 minutes for workspaces under 5 GB (SC-002). 300-page in-place restore completes with visible progress (SC-008).

**Constraints**: Streaming upload only (multipart via `lib-storage`, temp file from `ZipHelper.toTmpFile`, never in memory). Archive size cap `BACKUP_MAX_ARCHIVE_SIZE` (default 20 GB). Existing ZIP entry-count and aggregate-size limits apply on restore. One in-progress run per schedule. Scheduler granularity of 5 minutes.

**Scale/Scope**: Tens of schedules per workspace, archives up to tens of GB, restores of thousands of pages.

**Resolved clarifications** (details in research.md): the workspace has no time zone field, so each schedule stores an IANA `timezone` (default: creator's `User.timezone`, else UTC). The existing cron service only offers hourly and daily ticks, so a 5-minute tick is added (R2).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template. It defines no principles, so no gate can fail on it. As the de facto constitution this plan uses the repository's `AGENTS.md`, and the gates below come from it.

| Gate (AGENTS.md) | Status | How the plan satisfies it |
|---|---|---|
| Strict TypeScript, no `any`, named exports, JSDoc on exports | Pass | Applied to all new files. |
| Thin API routes, presenters, validation schemas | Pass | `server/routes/api/backups*` with `schema.ts`, presenters, commands for multi-model logic. |
| Policies for authorization, check before data access | Pass | New `server/policies/backup*.ts`. See the permission matrix in data-model.md. |
| Transactions, afterCommit for background work, row locks | Pass | Run claim and restore use row locks. Jobs are scheduled in `afterCommit`, non-fatal. |
| Slug input: use loaded model id | Pass | Collection ids are canonicalized after load. |
| Rate limiting on sensitive endpoints | Pass | `checkConnection`, `restore`, `archives.list`. |
| Secrets: env, never plaintext, sanitized logs | Pass | `@Encrypted` column. Secret never serialized (FR-008). Redaction of provider bodies. |
| Untrusted archives: bounded reads, ZipHelper limits | Pass | Restore uses `ZipHelper.walk` with entry-count and aggregate-byte limits. |
| Archive export streaming and cancellation | Pass | Reuses `AttachmentHelper.addToArchive` with abort signal. |
| Redis ephemeral client for locks | Pass | Per-schedule run lock uses `Redis.ephemeralClient`. |
| Migrations via sequelize CLI, indexes | Pass | One migration per table, indexes listed in data-model.md. |
| Tests for critical paths | Pass | Permission, tamper, SSRF, idempotency suites planned. |
| Per-item events for bulk operations | Pass | Restore writes through `documentCreator`/`documentUpdater` with request context. |

**Post-design re-check**: Pass. No violations, so Complexity Tracking is empty.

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
├── checklists/
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
shared/
├── types/backups.ts                      # enums: BackupProvider, BackupFrequency, BackupRunType/State, step results
└── types/team.ts                         # + TeamPreference.BackupsEnabled, .CollectionManagersCanBackup

server/
├── migrations/                           # backup_destinations, backup_schedules, backup_runs, team prefs (none: JSONB)
├── models/                               # BackupDestination.ts, BackupSchedule.ts, BackupRun.ts
├── policies/                             # backupDestination.ts, backupSchedule.ts, backupRun.ts, team.ts (+backup abilities)
├── presenters/                           # backupDestination.ts, backupSchedule.ts, backupRun.ts
├── commands/                             # backupScheduleCreator.ts, backupScheduleUpdater.ts, backupRestorer.ts
├── routes/api/backups/                   # destinations, schedules, runs, archives, restore (index.ts, schema.ts, *.test.ts)
├── queues/tasks/                         # BackupDispatchTask (Cron, 5 min), BackupRunTask, BackupRestoreTask,
│                                         # BackupRetentionTask (inline in run), CleanupOldBackupRunsTask (daily),
│                                         # BackupFailureNotificationTask
├── queues/processors/                    # BackupEventsProcessor (websocket fan-out, failure counting)
├── utils/backups/                        # BackupS3Client.ts, BackupManifest.ts, BackupPaths.ts, BackupSchedule.ts (next-run calc)
├── emails/templates/                     # BackupFailedEmail.tsx
├── env.ts                                # BACKUP_ENABLED, BACKUP_MAX_ARCHIVE_SIZE
└── services/cron.ts                      # + 5-minute tick

app/
├── stores/                               # BackupDestinationsStore, BackupSchedulesStore, BackupRunsStore
├── models/                               # BackupDestination, BackupSchedule, BackupRun
├── scenes/Settings/Backups.tsx           # tabs: Schedules, Destinations, History, Restore
├── scenes/Settings/components/           # Backup dialogs (destination form, schedule form, restore dialog)
├── scenes/Collection/                    # "Last backed up …" line on Overview
└── hooks/useSettingsConfig.ts            # settings route + visibility
```

**Structure Decision**: Core server feature (not a plugin) because it adds models, policies, migrations and team preferences that plugins cannot own. It follows the web-application layout already used by `server/`, `app/` and `shared/`.

## Complexity Tracking

No constitution violations to justify.

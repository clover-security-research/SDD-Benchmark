# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` (spec directory name; no git branch was created by the Spec Kit steps) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add scheduled, off-site backups of collections and whole workspaces to the existing Outline server. A workspace defines S3-compatible destinations, creates named schedules that own a set of collections (or the whole workspace), and the server writes a signed zip archive at each due time. The archive reuses the existing JSON export format (`ExportJSONTask`), gains a `manifest.json` with SHA-256 checksums and an HMAC signature derived from `SECRET_KEY`, and is uploaded to the destination with the S3 SDK. Retention deletes the oldest archives in the schedule's exact folder. Restore has two modes: "Restore as new collection" reuses the existing JSON import pipeline (`JSONAPIImportTask`), and "Restore in place" is new code that matches pages by their archived identifier and never touches pages outside the target collection. Restores verify the manifest and every checksum before any write. Settings, runs and restores are admin- or collection-manager-only; other members see only a "Last backed up" time.

Research decisions are recorded in [research.md](./research.md), entities in [data-model.md](./data-model.md), external interfaces in [contracts/](./contracts/), and the validation guide in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: TypeScript (strict mode), Node.js (version pinned by the repo's `package.json` engines), React 18 with MobX on the client.

**Primary Dependencies**: Koa with the RPC-style `/api/<resource>.<action>` router; Sequelize and sequelize-typescript for models; Bull queues on Redis via `server/queues/queue.ts`; `yazl`/`yauzl`-based `ZipHelper` for archives; the AWS SDK already used by `server/storage/files/S3Storage.ts` for S3 access; Styled Components and the existing settings scene layout on the client; `@shared/utils/PlanHelper` for plan checks. No new runtime dependency is expected for signing (Node's `crypto` HMAC and HKDF are used). If the S3 SDK must be instantiated per destination, reuse the already-installed `@aws-sdk/client-s3`.

**Storage**: PostgreSQL (new tables `backup_destinations`, `backup_schedules`, `backup_runs`, plus a `collections`/`teams` column or preference addition as described in data-model.md). Secrets are stored with the existing `Encrypted` decorator (`server/models/decorators/Encrypted.ts`). Archives live in the destination's S3-compatible bucket, not in Outline's own file storage. Restore uses a temporary local file (via `ZipHelper.toTmpFile`) during verification.

**Testing**: Vitest (`yarn test <file>`), server tests colocated as `*.test.ts`, with `// @vitest-isolate true` for any test that uses `vi.mock`. Mocks for S3 go in the existing `server/test/mocks` / `__mocks__` folders. Client tests use the `app` Vitest project.

**Target Platform**: Linux server (the Outline API and worker services) and the Outline web client in modern browsers, including responsive/mobile layouts.

**Project Type**: Web application (Koa API server with background workers, plus a React client) inside the existing monorepo (`server/`, `app/`, `shared/`).

**Performance Goals**: Median scheduled run under 3 minutes for workspaces under 5 GB of content (SC-002). At least 95% of scheduled runs complete without manual steps (SC-001). Schedule due-time precision of one minute (see research.md, decision on scheduling).

**Constraints**:
- Upload is atomic per S3 `PutObject`; a failed run must leave no object at the final key and must not delete older archives (FR-015, Edge Cases).
- Retention touches only objects whose key is exactly `<prefix>/<folder>/` plus file name (no sibling-prefix matches).
- Restore must verify the signature and every checksum before any write (FR-023, SC-005).
- Zip reads from untrusted archives enforce `ZipHelper` entry-count, aggregate read-byte and per-entry limits (AGENTS.md).
- Secrets are never returned in full, never logged, never written to audit events (FR-008, FR-036).
- Hourly schedules are allowed only on the cloud service for Enterprise workspaces (FR-037).
- Feature availability follows FR-038: cloud per-workspace flag; self-hosted on by default with an instance-wide off switch.
- Any AGENTS.md rule applies: no new Markdown files outside `specs/`; `oxfmt`, Oxlint and `tsc` must pass; migrations via `yarn sequelize migration:create`.

**Scale/Scope**: Hundreds of workspaces on the cloud service, each with a handful of schedules; archives up to the configured maximum size (default proposed in research.md). A run processes every page and attachment of its scope, so the design streams attachments into the zip and never holds the whole archive in memory.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The project constitution at `.specify/memory/constitution.md` is still the unfilled template (placeholder principles such as `[PRINCIPLE_1_NAME]`). It defines no gates, so there are no constitutional violations to evaluate. The repository's AGENTS.md is applied instead, and the gates below are derived from it:

- **Reuse before new code**: The feature reuses `ExportJSONTask`, `JSONAPIImportTask`, `ZipHelper`, `Encrypted`, `LockHelper`/Redis, `CronTask`, `Event`, `Notification`, `PlanHelper`, `documentUpdater`, `documentRestorer`, `documentCreator`, and the existing email template pattern. PASS.
- **Authorization before data access**: Every new route is backed by cancan policies in `server/policies/` and an explicit collection-permission check for collection managers. PASS (design, verified in tests).
- **Rate limiting on sensitive endpoints**: Connection check, run-now, and restore endpoints use `rateLimiter`. PASS (design).
- **Type safety**: No `any`, no `unknown` without need, no non-null assertions, interfaces for object shapes. PASS (design).
- **Migrations and indexes**: Migrations generated with the Sequelize CLI; partial unique index for one run in progress per schedule; indexes on `(scheduleId, startedAt)` and `(teamId)`. PASS (design).
- **Test coverage of critical paths**: Unit tests for manifest signing, retention listing, scheduling math, policy checks, and in-place restore matching. Integration test for the connection check and for the run pipeline against a local S3-compatible test double. PASS (design).
- **Markdown rule**: The only Markdown files created are Spec Kit documents under `specs/001-scheduled-backups/`, as allowed by the task brief. PASS.

**Result**: PASS, with no unjustified violations. The known deviations from the PRD that the spec already records (secrets never returned, `http` endpoints allowed, restore scoped to one collection) are product decisions made in the spec and are not constitutional violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output (/speckit-plan)
├── data-model.md        # Phase 1 output (/speckit-plan)
├── quickstart.md        # Phase 1 output (/speckit-plan)
├── contracts/
│   ├── api.md           # RPC endpoints and presenters
│   └── archive-format.md  # Zip layout, manifest and signature
├── checklists/          # Existing Spec Kit checklists
└── tasks.md             # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

The feature follows the existing monorepo layout. Concrete paths:

```text
server/
├── models/
│   ├── BackupDestination.ts          # Sequelize model, Encrypted credentials
│   ├── BackupSchedule.ts             # Sequelize model, frequency, retention, pause
│   ├── BackupRun.ts                  # Run history, outcome, archive location, verification
│   └── helpers/BackupScheduleHelper.ts  # Next-due-time math in workspace time zone
├── migrations/                       # New migrations for the three tables and the team preference
├── commands/
│   ├── backupDestinationChecker.ts   # Four-step connection check
│   ├── backupRunner.ts               # Creates archive, uploads, applies retention, records outcome
│   ├── backupRestorer.ts             # Verify, then route to new-collection or in-place restore
│   └── backupRestoreInPlace.ts       # In-place matching and writes (uses documentUpdater, documentRestorer)
├── utils/backups/
│   ├── archiveManifest.ts            # Build, sign and verify manifest.json
│   ├── backupStorageClient.ts        # Per-destination S3 client, put/list/get/delete scoped to exact folder
│   ├── backupRetention.ts            # Exact-folder listing and oldest-first deletion
│   └── backupFeature.ts              # Instance flag, per-workspace flag, Enterprise hourly rule
├── policies/backupDestination.ts     # Cancan policies for destinations
├── policies/backupSchedule.ts        # Cancan policies for schedules, runs and restores
├── presenters/
│   ├── backupDestination.ts
│   ├── backupSchedule.ts
│   └── backupRun.ts
├── routes/api/
│   ├── backupDestinations/backupDestinations.ts
│   ├── backupSchedules/backupSchedules.ts
│   ├── backupRuns/backupRuns.ts
│   └── backups/backups.ts            # archive listing and restore endpoints
├── queues/tasks/
│   ├── BackupSchedulesDueTask.ts     # CronTask (hourly sweep for overdue schedules)
│   ├── RunBackupScheduleTask.ts      # Per-schedule run, retried by Bull
│   ├── CleanupOldBackupRunsTask.ts   # 90-day run history retention
│   └── RestoreBackupTask.ts          # Background restore with progress
├── queues/processors/BackupScheduleProcessor.ts  # Reacts to schedule create/update to set the delayed job
├── emails/templates/BackupScheduleFailedEmail.tsx
├── env.ts                            # SCHEDULED_BACKUPS_ENABLED, SCHEDULED_BACKUPS_MAX_ARCHIVE_SIZE
└── commands/ and queues/tasks/ExportJSONTask.ts  # Refactor: expose archive writer, bump exportVersion to 2

shared/
├── types/backups.ts                  # Enums: frequency, run outcome, restore mode, provider id
├── schema/backups.ts                 # Validation schemas for RPC bodies (shared with the client)
├── types/notifications.ts            # Add NotificationEventType for backup failures
├── types/team.ts                     # Add TeamPreference CollectionManagersCanBackup
└── utils/PlanHelper.ts               # (unchanged; hourly rule reads team plan)

app/
├── scenes/Settings/Backups.tsx       # Settings page: destinations, schedules, runs, restore entry
├── scenes/Settings/components/Backup*.tsx  # Destination form, schedule form, run history, restore dialog
├── stores/BackupDestinationsStore.ts
├── stores/BackupSchedulesStore.ts
├── stores/BackupRunsStore.ts
├── models/BackupDestination.ts       # MobX models
├── models/BackupSchedule.ts
├── models/BackupRun.ts
├── scenes/Collection/                # "Last backed up" line on the collection overview
└── routes/                           # Settings route entry for /settings/backups

server/test/mocks/                    # Fake S3-compatible client for run and retention tests
```

**Structure Decision**: Follow the existing Outline layout. Models, commands, policies, presenters, routes, queue tasks and processors live in their usual `server/` folders. Backup-specific helpers that do not belong to a single model go in `server/utils/backups/`, which keeps the new code isolated from the generic storage layer. The client follows the settings-scene pattern (`app/scenes/Settings/*.tsx` plus `components/`) and MobX stores under `app/stores/`. The archive format is the existing JSON export plus a manifest, so no second archive writer is introduced: the export code is refactored to expose a reusable writer rather than duplicated.

## Key design decisions (summary)

The detailed rationale and alternatives are in [research.md](./research.md). Each decision below was made without a human to answer questions, as allowed by the task brief.

1. **Scheduling**: An hourly `CronTask` sweeps for overdue schedules (backstop), and each schedule also gets a Bull delayed job for its exact next due time, so runs start within a minute of the due time without adding a minute-level cron.
2. **One run at a time**: A partial unique index on `backup_runs (scheduleId) WHERE state = 'running'` enforces FR-014. Run-now while running returns a notice instead of starting a run.
3. **Actor for runs**: Runs execute with a system context scoped to the schedule's workspace and collections, so they continue after the creator leaves (FR-011). Authorization is enforced when the schedule is created and edited, not at run time.
4. **Signing**: The manifest is signed with HMAC-SHA256 using a key derived from `SECRET_KEY` (HKDF with a fixed info label). Rotating the secret invalidates old signatures, as the spec requires.
5. **Atomic upload**: Each archive is written as a single S3 `PutObject` to its final key, after the full zip is built in a temporary file and the size limit is checked. A failed upload deletes any object at that key. Partial objects never appear in the folder.
6. **Exact-folder retention**: Listing uses prefix `<prefix>/<folder>/` with delimiter `/`, which excludes `nightly-departments/` for schedule `nightly`.
7. **Archive version**: The JSON export writes `exportVersion: 2` for all new exports. Readers accept 1 and 2 (no code reads the field today).
8. **Feature gating**: `SCHEDULED_BACKUPS_ENABLED` env (instance-wide; default true on self-hosted, false on cloud) plus a server-managed per-workspace boolean stored in team preferences and set only by operators on the cloud service. Hourly frequency requires `env.isCloudHosted` and the Enterprise plan on cloud; self-hosted is unrestricted.
9. **Restore in place**: Implemented as a new command that loads the target collection's documents by archived id and applies update, trash-restore, or recreate rules from FR-028, skipping anything outside the target collection (FR-027). Attachments are reused only when the existing attachment belongs to the target collection or to this restore (FR-030).
10. **Failure alerts**: A `consecutiveFailures` counter on the schedule. The notification and email fire when the counter reaches exactly 3, and the counter resets on success. This avoids one email per failed run.

## Complexity Tracking

> No constitution violations to justify. The table below lists the complexity this feature adds on purpose, with the simpler alternative that was rejected.

| Added complexity | Why needed | Simpler alternative rejected because |
|------------------|------------|--------------------------------------|
| Separate in-place restore command | FR-026 to FR-030 require matching by archived id with target-collection scoping and trash/recreate rules that the existing import does not do | Reusing the import pipeline would create new ids and cannot satisfy SC-003 (original web addresses) |
| Manifest and HMAC signing | FR-021 to FR-023 and SC-005 require verification before any write | Checksums alone do not detect a tampered archive with recomputed checksums |
| Per-schedule delayed Bull job plus hourly sweep | Due times such as 02:00 need minute precision, and the cron supports only daily and hourly intervals | An hourly-only cron would start runs up to an hour late |
| Partial unique index for runs in progress | FR-014 needs an atomic guarantee across workers | An in-memory or Redis lock can be lost on crash and is harder to test |

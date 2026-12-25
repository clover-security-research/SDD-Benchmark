# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Phase 0 is in [research.md](./research.md). Phase 1 is in [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Scheduled Backups adds three things to the Outline workspace:

1. **Destinations**: S3-compatible storage the workspace owns, with a connection check that writes, lists, reads and deletes a test object (FR-001 to FR-007).
2. **Schedules and runs**: named plans that write a zip archive of selected collections (or the whole workspace) to a destination on an hourly, daily or weekly frequency, with retention, a run history and failure alerts (FR-008 to FR-017, FR-021, FR-041).
3. **Restore**: list and upload archives, verify them, then restore as a new collection (through the existing JSON import) or in place, where pages keep their identifiers and addresses (FR-022 to FR-031).

The technical approach, from [research.md](./research.md):
- Archives reuse the existing workspace JSON export layout, plus a manifest with per-file SHA-256 checksums and an HMAC signature keyed from the server secret and the workspace (R3, R4).
- A 5-minute dispatcher in the cron service claims due schedules in the database. Runs and restores are background Bull tasks (R1).
- Destination credentials are encrypted with AES-256-GCM. No credentials means the AWS SDK default provider chain, which is validated for Amazon S3 only (R2, R5).
- In-place restore matches pages by their archived identifier and writes through the existing document commands, so notifications, search and collaboration behave as for an ordinary edit (R6).
- One-run-at-a-time rules are partial unique indexes in the database (R9).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js, as used by the repository's `server/` and `shared/` packages

**Primary Dependencies**: Koa with the repository's route and validation middleware, Sequelize with sequelize-typescript, Bull for queues, Zod for route schemas, `@aws-sdk/client-s3`, `@aws-sdk/lib-storage`, `yazl` and `yauzl` through `ZipHelper`, React and MobX for the settings UI in `app/`, styled-components for styling

**Storage**: PostgreSQL (three new tables and one new column, see [data-model.md](./data-model.md)); S3-compatible object storage for archives (customer-owned destinations); Redis through `Redis.ephemeralClient` only for short request-path rate limits

**Testing**: Vitest. Colocated `*.test.ts` for server commands, queue tasks, utilities, policies and routes; `// @vitest-isolate true` on any server test that uses `vi.mock` or `vi.resetModules`. Shared mocks go in `server/__mocks__` or `server/test`. Browser checks through the `verify-outline` workflow

**Target Platform**: Linux server (self-hosted and Outline cloud), Node processes `web`, `worker` and `cron`, browsers for the settings UI

**Project Type**: Web application (monorepo: `app/` frontend, `server/` backend, `shared/` types and utilities)

**Performance Goals**: A median run of a workspace under 5 GB completes in under 3 minutes (SC-003). The connection check completes within 30 seconds per step. Dispatcher ticks take under 1 second when no schedule is due. Restore of 300 deleted pages completes without per-page full-table scans (SC-004)

**Constraints**:
- Archives may be up to 20 GB by default (FR-040). They are built to a temporary file, so the worker needs that much free disk. Upload is multipart streaming, not buffered in memory
- Zip reads enforce entry-count, total-size and per-entry limits while reading (FR-031)
- Secrets never appear in responses, logs or audit events (FR-006, FR-042)
- Restore writes nothing before signature and checksum verification passes (FR-027)
- Cloud deployments refuse loopback, link-local and unspecified endpoints by default (R13)
- Scheduled runs have no user session (FR-041)

**Scale/Scope**: Tens of schedules per workspace, a few hundred archives per schedule under retention (up to 365), run history of 90 days. Restore up to 300 pages in one operation in the acceptance scenarios; larger restores run in batches

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, with placeholder principles. There are no ratified principles to check against. The gates below therefore come from the repository's `AGENTS.md`, which is the operative standard for this codebase.

| Gate (source) | Status before research | Status after design |
|---------------|------------------------|---------------------|
| Monorepo layout: server code in `server/`, shared types in `shared/`, UI in `app/` | Pass | Pass. New files follow the existing directories (see Project Structure) |
| No new Markdown files outside Spec Kit documents (AGENTS.md) | Pass | Pass. Only the Spec Kit documents under `specs/` are created |
| Sequelize models in `server/models/`, migrations via Sequelize CLI (AGENTS.md) | Pass | Pass. Three models and one migration |
| Business logic in commands and models, thin routes, presenters for output (AGENTS.md) | Pass | Pass. Routes call `server/commands/backup*` |
| Policies in `server/policies/` with cancan (AGENTS.md) | Pass | Pass. `server/policies/backup.ts` |
| Transactions for multi-table operations; afterCommit for queue work (AGENTS.md) | Pass | Pass. Run creation and enqueue are split this way (R1, data-model) |
| Background work that depends on a transaction is scheduled non-fatally (AGENTS.md) | Pass | Pass. `scheduleOptional` where the run is already committed |
| Redis `ephemeralClient` for request-path caches and locks (AGENTS.md) | Pass | Pass. Database constraints are the primary guard (R9); Redis only for rate limits |
| Import and restore task rules: reload under lock, never mark a completed task errored (AGENTS.md) | Applies | Planned. Restore state transitions reload the run under a row lock (data-model state machine) |
| Collaborative content replacement uses `withTrailingNode`, `DocumentHelper.applyToState`, row lock (AGENTS.md) | Applies | Planned in R6. Tests reload and decode persisted state |
| Archive export streams attachments and honours cancellation (AGENTS.md) | Applies | Planned in R3 through `AttachmentHelper.addToArchive` |
| Zip import limits while reading, aggregate and entry-count limits (AGENTS.md) | Applies | Planned in R16 and archive-format.md |
| Email subscription check in `beforeSend` (AGENTS.md) | Applies | Planned in R14 |
| API import attachments require an absolute URL or base64 before download (AGENTS.md) | Not directly applicable | Restore reads attachments from the archive, not from URLs. Noted in R8 |
| Editor repair plugins and `isLocalDocChange` (AGENTS.md) | Not applicable | No editor plugin is added |
| Log sanitization covers error-report extras (AGENTS.md) | Applies | Planned in R5 and R15. Credentials are never logged |
| Passkey, OAuth and account-linking rules (AGENTS.md) | Not applicable | No authentication change |
| Use yarn; `resolutions` only when a security advisory requires it (AGENTS.md) | Pass | No new dependency is planned. The AWS SDK packages are already present |
| Tests colocated; no new test directories (AGENTS.md) | Pass | Pass. Test files sit beside code. Mocks in existing mock folders |

**Violations requiring justification**: None.

**Decisions taken without a ratified constitution** (recorded here so review can confirm them):
- HMAC signature keyed from `SECRET_KEY` rather than a dedicated signing key (R4).
- No-credential mode validated for Amazon S3 only (R2).
- Hourly availability gated through `PlanFeature`, with the cloud plan data source to confirm in tasks (R11).

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── spec.md                     # Feature specification (input)
├── plan.md                     # This file (/speckit-plan output)
├── research.md                 # Phase 0 output
├── data-model.md               # Phase 1 output
├── quickstart.md               # Phase 1 output
├── contracts/
│   ├── backups-api.md          # REST contract for destinations, schedules, runs, archives, restores
│   └── archive-format.md       # Archive layout, manifest, signature, verification order
├── checklists/
│   └── requirements.md         # Spec quality checklist (existing)
└── tasks.md                    # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

The feature uses the existing monorepo layout. New files are listed; existing files that change are marked with `(changed)`.

```text
server/
├── models/
│   ├── BackupDestination.ts          # new: destination with encrypted credentials
│   ├── BackupSchedule.ts             # new: schedule, folder uniqueness, due time
│   ├── BackupRun.ts                  # new: run and restore history, state
│   ├── Collection.ts                 # changed: lastBackedUpAt
│   └── helpers/BackupCredentialsHelper.ts   # new: AES-256-GCM encrypt and decrypt
├── migrations/
│   └── <timestamp>-add-scheduled-backups.js # new: three tables, one column, indexes
├── commands/
│   ├── backupDestinationCreator.ts   # new
│   ├── backupDestinationUpdater.ts   # new
│   ├── backupDestinationDeleter.ts   # new
│   ├── backupConnectionChecker.ts    # new: write, list, read, delete steps
│   ├── backupScheduleCreator.ts      # new: folder uniqueness, due time
│   ├── backupScheduleUpdater.ts      # new
│   ├── backupRunStarter.ts           # new: one-run rule, afterCommit enqueue
│   ├── backupArchiveWriter.ts        # new: builds the zip from collections, size limit
│   ├── backupRetentionApplier.ts     # new: deletes only within the schedule folder
│   ├── backupRestorer.ts             # new: in-place and new-collection orchestration
│   └── teamUpdater.ts                # changed: validates the two new preferences
├── utils/
│   ├── backupManifest.ts             # new: manifest build, HMAC sign and verify (R4)
│   ├── backupTime.ts                 # new: next due time in the workspace time zone (R12)
│   └── backupEndpoint.ts             # new: endpoint validation and cloud restrictions (R13)
├── storage/backups/
│   ├── BackupStorageClient.ts        # new: per-destination S3 client, default credential chain
│   └── BackupStorageClient.test.ts   # new
├── queues/
│   ├── tasks/
│   │   ├── BackupScheduleRunTask.ts        # new: performs a scheduled or manual run
│   │   ├── BackupRestoreTask.ts            # new: performs a restore in the background
│   │   ├── BackupScheduleDispatchTask.ts   # new: dispatcher used by the cron service
│   │   ├── ErrorTimedOutBackupRunsTask.ts  # new: marks stale running rows failed
│   │   ├── CleanupOldBackupRunsTask.ts     # new: 90-day history pruning
│   │   └── index.ts                        # changed: registers tasks
│   └── processors/
│       └── BackupNotificationsProcessor.ts # new: consecutive-failure alerts (R14)
├── services/
│   └── cron.ts                       # changed: 5-minute dispatcher tick (R1)
├── policies/
│   ├── backup.ts                     # new: destination, schedule, run and archive rules
│   └── index.ts                      # changed: registers the policy file
├── presenters/
│   ├── backupDestination.ts          # new
│   ├── backupSchedule.ts             # new
│   ├── backupRun.ts                  # new
│   ├── collection.ts                 # changed: lastBackedUpAt
│   └── index.ts                      # changed
├── routes/api/
│   ├── backupDestinations/           # new: index.ts, schema.ts, backupDestinations.ts, tests
│   ├── backupSchedules/              # new
│   ├── backupRuns/                   # new
│   ├── backupArchives/               # new
│   ├── backupRestores/               # new
│   └── index.ts                      # changed: mounts the five routers
├── emails/templates/
│   └── BackupScheduleFailedEmail.tsx # new
├── types.ts                          # changed: audit event names, JSON export metadata union
└── env.ts                            # changed: BACKUP_ENABLED, BACKUP_MAX_ARCHIVE_SIZE,
                                      #          BACKUP_RESTORE_MAX_ENTRIES, BACKUP_ALLOWED_ENDPOINT_HOSTS

shared/
├── types/
│   ├── team.ts                       # changed: CollectionManagersCanManageBackups, Timezone
│   ├── plans.ts                      # changed: HourlyBackups, ScheduledBackups
│   └── notifications.ts              # changed: BackupScheduleFailed
└── utils/
    └── backupFolder.ts               # new: folder slug and path normalization, shared by client and server

app/
├── stores/
│   ├── BackupDestinationsStore.ts    # new: MobX store, CoalescedFetch
│   ├── BackupSchedulesStore.ts       # new
│   └── BackupRunsStore.ts            # new
├── models/
│   ├── BackupDestination.ts          # new
│   ├── BackupSchedule.ts             # new
│   └── BackupRun.ts                  # new
├── scenes/Settings/
│   ├── Backups.tsx                   # new: settings page, lists and forms
│   ├── BackupDestinationDialog.tsx   # new: create and edit, connection check results
│   ├── BackupScheduleDialog.tsx      # new: schedule form, collection picker
│   └── BackupRunHistory.tsx          # new: run table
├── components/
│   └── BackupRestoreDialog.tsx       # new: archive list, upload, verify, mode choice, progress
└── scenes/Collection/components/Overview.tsx  # changed: "Last backed up" line
```

Routes in `app/routes` and the settings navigation are changed to add the Backups page, and the collection Overview shows "Last backed up" for members who can view the collection.

### Tests

```text
server/commands/backup*.test.ts
server/queues/tasks/Backup*.test.ts
server/utils/backup*.test.ts
server/storage/backups/BackupStorageClient.test.ts
server/policies/backup.test.ts
server/routes/api/backup*/*.test.ts
server/models/helpers/BackupCredentialsHelper.test.ts
shared/utils/backupFolder.test.ts
app/stores/BackupSchedulesStore.test.ts
```

Each test file is colocated with its code. Mocks for the S3 client go in the existing `__mocks__` folders. No new test directories are created.

**Structure Decision**: Web application layout of the existing monorepo. Server behaviour goes in `server/commands` (multi-model logic, per AGENTS.md), `server/queues/tasks` (background work), `server/utils` (pure helpers), and `server/storage/backups` (the destination storage client, which is separate from the application's file storage). The UI goes in `app/scenes/Settings` and `app/components`. Shared types and the folder path rule live in `shared/`, so the client and server agree on the schedule folder.

## Phase breakdown (for `/speckit-tasks`)

These are planning phases, not tasks. They order the work so each phase can be verified on its own. `tasks.md` will split them.

1. **Foundations**: migration, models, `BackupCredentialsHelper`, `backupManifest`, `backupTime`, `backupEndpoint`, environment settings, team preferences, plan features, policies. Unit tests for each helper. No user-visible change.
2. **Destinations**: storage client, connection checker, destination commands and routes, Backups settings page for destinations. Covers User Story 1 and FR-001 to FR-007.
3. **Archive writer and scheduled runs**: archive writer with size limit, manifest, run starter, run task, dispatcher, schedules commands and routes, retention, run history. Covers User Story 2 and FR-008 to FR-014, FR-016, FR-017, FR-019 to FR-021, FR-041. This phase ends with a usable MVP: scheduled archives exist and retention works.
4. **Restore, archive listing and verification**: archive list, verify, upload, new-collection restore through the JSON import, in-place restore with the page matching and collaboration rules, attachments reuse. Covers User Stories 3 and 5, FR-022 to FR-031.
5. **Permissions and workspace controls**: collection-manager rules, workspace toggle, creator-leaves behaviour, schedule editing by managers. Covers User Story 4 and FR-032 to FR-038.
6. **Visibility and alerts**: run history UI, "Last backed up" on Overview, consecutive-failure notification and email, audit events, metrics. Covers User Story 6, FR-015, FR-042, FR-043.
7. **Rollout**: plan entitlements, beta allowlist, self-hosted default, operator documentation for `SECRET_KEY` rotation and disk space, and the Nordlicht archive-size note. Covers FR-039 and FR-040.

Each phase is independently testable with the scenarios in [quickstart.md](./quickstart.md).

## Risks and mitigations

| Risk | Mitigation |
|------|-----------|
| No-credential mode fails for non-AWS providers (R2) | Connection check reports the provider message and a credentials-required hint. Confirm scope with the design partner before phase 2 |
| Private-network endpoints used to reach cloud internal services (R13) | Cloud refusal of loopback, link-local and unspecified addresses; allowlist environment variable; security review before cloud rollout |
| Large archives exhaust worker disk (R3) | Size limit before upload; disk requirement documented; streaming upload from the temporary file |
| Restore of 300 pages is slow or interleaves with edits | Batched transactions; one in-place restore per collection enforced by database index; progress recorded in the run |
| Restore writes content from a tampered archive | Verification completes before any write; tests assert nothing changes on failure (SC-006) |
| Concurrent collaborative edits during in-place restore | Content replacement uses the collaboration rules (row lock, `applyToState`); restored pages get revisions so edits can be recovered |
| `SECRET_KEY` rotation makes credentials and signatures unreadable | Documented; distinct "cannot be decrypted" error; checksums stay checkable |
| Schedules fire late if the cron service is down | Dispatcher advances `nextRunAt` only when it claims a due schedule; missed runs are not replayed beyond the next due time, which is consistent with the spec's single-run model |
| Spec deviation: secrets masked in API (spec Assumptions, PRD §10) | Needs design-partner and security sign-off, recorded in the spec's Assumptions |
| Nordlicht 40 GB archives exceed the 20 GB default (spec Assumptions) | Operator raises `BACKUP_MAX_ARCHIVE_SIZE` before its schedules run; documented |

## Complexity Tracking

No constitution violations need justification. The following added complexity is intentional and is each justified by a spec requirement:

| Addition | Why needed | Simpler alternative rejected because |
|----------|-----------|--------------------------------------|
| Three new tables, not one | Destinations, schedules and runs have different owners, lifetimes and indexes; run history must outlive a schedule's deletion | A single table would mix configuration with append-only history and make the one-run-per-schedule index awkward |
| Separate S3 client for destinations | Destinations are customer-owned buckets with their own credentials and endpoints | Reusing the application's file storage would couple backups to Outline's own bucket and settings |
| Manifest plus separate signature file | Verification must use the exact signed bytes; canonical JSON is a known source of verification bugs | A signature inside the manifest JSON would need canonicalization rules for every consumer |
| In-process 5-minute dispatcher | Daily schedules at a chosen time need finer resolution than the existing hourly and daily cron | Hourly cron would run schedules up to an hour late; external cron would add setup for every operator |
| Denormalized `collections.lastBackedUpAt` | The Overview must show the time to every viewer without querying run history on each load | Querying runs per Overview view would couple a read-heavy page to backup history |

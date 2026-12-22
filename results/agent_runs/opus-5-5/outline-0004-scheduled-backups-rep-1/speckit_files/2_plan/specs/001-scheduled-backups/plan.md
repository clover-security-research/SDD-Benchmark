# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Workspaces get automatic, signed, off-site backups of selected collections or the whole workspace. Backups go into S3-compatible storage the workspace owns, on hourly, daily or weekly schedules with keep-last-N retention. Any archive can be restored as a new collection, or in place with the original page ids, so links, mentions, stars and pins keep working.

Technical approach (details in [research.md](./research.md)):

- **Packaging**: a new `plugins/backups` plugin (server API, tasks, processors and Settings UI), with models, migrations and policies in core, following the webhooks plugin (R1).
- **Storage access**: a per-destination `S3Client` routed through the vendored request-filtering agent, so connections to private and metadata addresses are refused (R6). Secrets are stored with `@Encrypted` and are write-only in the API (R8).
- **Scheduling**: a Bull repeatable job, `BackupSchedulerTask`, runs every minute. It claims due schedules (`nextRunAt`, computed with `Intl` time zone math) and schedules `BackupRunTask`. Partial unique indexes guarantee one run per schedule at a time (R2, R3, R13).
- **Archives**: built by reusing the JSON export serializer, refactored into a helper that needs no user, so archives keep the existing JSON export format. A hashed manifest is written to `.outline-backup/` and signed with an HKDF-derived per-workspace key. Uploads are multipart, so a failed or oversized run leaves no partial object (R4, R5, R11). Retention lists only the schedule's own folder (R12).
- **Restore as new collection**: reuses the existing JSON import pipeline (R14).
- **Restore in place**: a new `documentsInPlaceRestorer` command. It verifies the archive before writing anything. Pages are matched by id within the workspace and the caller's permissions. Existing pages get a new revision, deleted pages are brought back with their original id and urlId, and attachments the caller can read are reused (R15).
- **Visibility and alerts**: `collections.lastBackedUpAt` is pushed over WebSocket for the Overview line (R16). Notifications fire once per streak of three failures (R17). Audit events and metrics cover every action (R18).

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js ≥ 22.23 (per `package.json` engines); React 19 frontend

**Primary Dependencies**: Koa 3 + `@koa/router` (RPC API), Sequelize 6 (PostgreSQL), Bull 4 (Redis task queue, repeatable jobs), `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` ^3.1178 (already present), `yazl` and `yauzl` (zip write and read, already used by `ZipHelper`), Node `crypto` (`hkdfSync`, `createHmac`, `createHash`), vendored `server/utils/requestFilteringAgent`, zod 4 (validation), MobX 6 and react-hook-form (client). **No new npm dependencies.**

**Storage**:

- PostgreSQL: new tables `backup_destinations`, `backup_schedules`, `backup_schedule_collections` and `backup_runs`; new column `collections.lastBackedUpAt`; new team preference and flag keys.
- Redis: Bull queues.
- Customer-owned S3-compatible buckets hold the archives.
- Local temp files (`os.tmpdir()`) stage archives.

**Testing**: Vitest (`yarn test <file>`), using the existing server test factories (`server/test/factories`). Tests that use `vi.mock` start with `// @vitest-isolate true`. The S3 client is replaced by an in-memory fake of `BackupStorageClient`.

**Target Platform**: Linux server (the `web` and `worker` services). Outline cloud and self-hosted, with behavior split on `env.isCloudHosted`. Modern browsers for the web app, which is responsive.

**Project Type**: Web application in a monorepo (`app/`, `server/`, `shared/`, `plugins/`).

**Performance Goals**:

- A scheduled run starts within 5 min of its due time (FR-016).
- The median run for workspaces under 5 GB finishes in under 3 min (SC-002).
- Each Check connection step finishes or times out within 20 s (FR-003).
- Progress updates are pushed at most every 2 s.

**Constraints**:

- Archives are at most `BACKUPS_MAX_ARCHIVE_SIZE` (default 20 GB) and are staged on local disk.
- Restore reads under the existing import entry and byte limits.
- No secret appears in any response, event, log or notification.
- Runs never depend on a particular user.
- Nothing is written when restore verification fails.
- At most one run per schedule and one restore per target collection at a time.

**Scale/Scope**:

- Up to hundreds of schedules per workspace. The dispatcher claims up to 100 due schedules per minute per tick, using `SKIP LOCKED`.
- Up to 250,000 zip entries (`ImportValidation.maxZipEntries`).
- Run history is kept for 90 days. Hourly schedules produce about 2,160 rows per schedule in that window.
- About 4 tables, about 16 RPC endpoints, 1 Settings page with 4 tabs, 1 dialog and 1 Overview line.

No NEEDS CLARIFICATION items remain. Every unknown was resolved in [research.md](./research.md) (see its summary table).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; it contains no ratified principles. The binding engineering rules for this repository are in `AGENTS.md`, so these gates are derived from it.

| # | Gate (from AGENTS.md) | Status | How the design complies |
|---|-----------------------|--------|-------------------------|
| G1 | Use existing structure: models in `server/models`, policies in `server/policies`, stores in `app/stores`, migrations via Sequelize CLI, no new test directories | PASS | R1. The plugin holds only API, tasks, processors, helpers and client UI, as webhooks does. Tests are collocated `*.test.ts`. |
| G2 | Policies and cancan-style checks; verify permissions before data access | PASS | R9. Synchronous cancan policies in `server/policies/backup.ts`, plus one async `BackupAccess` gate for the membership-dependent team-level check. Every route authorizes before loading data. |
| G3 | Thin routes; business logic in models and commands; transactions for multi-table work | PASS | Routes validate and authorize. Logic lives in plugin helpers and `documentsInPlaceRestorer`. Schedule and collection writes use one transaction. |
| G4 | Background work after commit via `afterCommit` with non-fatal scheduling | PASS | R2 and R17. Task scheduling and notifications run in `afterCommit` with `scheduleOptional`. |
| G5 | Row locks: `LOCK.NO_KEY_UPDATE` with `lock.of` | PASS | R15. In-place restore locks each document with `NO_KEY_UPDATE` and `of: Document`. |
| G6 | Server content replacement uses `withTrailingNode` and `DocumentHelper.applyToState` under a row lock | PASS | R15. |
| G7 | Archive exports stream attachments with `AttachmentHelper.addToArchive` and a cancellation signal | PASS | R4 and R11. An abort signal destroys streams when the size limit is hit. |
| G8 | Untrusted archives and response bodies: enforce limits while reading; set `ZipHelper` entry-count and aggregate-byte limits | PASS | R5, R8 and R14. Downloads are capped while streaming, verification and import use `ZipHelper.walk` limits, and provider error bodies are capped at 4 KB while reading. |
| G9 | Security: no plain-text secrets, env vars for secrets, sanitize input, rate-limit sensitive endpoints, OWASP (SSRF) | PASS | R6, R8 and the rate limits in contracts/api.md. Secrets use `@Encrypted` and are write-only. The request-filtering agent applies to every S3 connection. |
| G10 | Bulk deletions that drive WebSocket and authorization processing go per item with context | PASS | Retention deletes storage objects only; no models are affected. Collection removal from schedules is per-row in a transaction. |
| G11 | Subscription-controlled emails check subscriptions in the template's `beforeSend` | PASS | R17. `BackupFailingEmail.beforeSend` reloads the recipient and checks the subscription. |
| G12 | JSON/array attributes replaced, not mutated (`collectionIds`, `progress`, `summary`) | PASS | Data model notes. Tests reload models to verify. |
| G13 | Slug-accepting params: use the loaded model's `id` afterwards | PASS | `targetCollectionId` and `collectionIds` accept UUID or slug through `zodIdType()`. Handlers use `collection.id` for every write and for responses. |
| G14 | Client: MobX stores, `CoalescedFetch` for fetch deduplication, `useComputed` for narrow derivations, no `useLocation` in persistent components, a11y | PASS | R19. The `backups.access` fetch uses `CoalescedFetch`. The Overview reads only `collection.lastBackedUpAt`. Dialogs use the existing accessible components. |
| G15 | Do not create new `.md` files in the codebase; UI strings US English; JSDoc on exported members | PASS | Only Spec Kit documents are Markdown, which the user explicitly exempted. Strings are extracted automatically. |
| G16 | No new dependencies unless necessary; yarn-managed | PASS | None are added; time zones use `Intl` (R3). |

**Result**: all gates pass, and no violations need justification.

**Post-design re-check (after Phase 1)**: re-evaluated against data-model.md, contracts/ and quickstart.md, and still all PASS.

- The design adds four tables, each with the indexes it needs (G1).
- Every endpoint in contracts/api.md lists its authorization and audit event (G2, FR-042).
- The archive verification contract happens before any write (G8).

There are no new violations, so Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md           #   RPC endpoints, WebSocket events, notifications
│   └── archive-format.md#   archive key, zip layout, manifest, signature, verification
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/backups.ts                      # BackupProvider, BackupScope, BackupFrequency, run enums
├── types/team.ts                         # + TeamPreference.BackupsEnabled, CollectionManagersCanSetUpBackups
├── types/plans.ts                        # + PlanFeature.ScheduledBackups
├── types/notifications.ts                # + NotificationEventType.BackupFailing (+ defaults)
├── constants.ts                          # + TeamPreferenceDefaults entries
└── utils/
    ├── BackupScheduleHelper.ts (+ .test.ts)  # nextRunAt with Intl tz/DST (R3)
    └── BackupProviders.ts                     # provider presets (R7)

server/
├── migrations/
│   ├── <ts>-create-backup-destinations.js
│   ├── <ts>-create-backup-schedules.js         # + backup_schedule_collections
│   ├── <ts>-create-backup-runs.js              # partial unique indexes (R13)
│   └── <ts>-add-last-backed-up-at-to-collections.js
├── models/
│   ├── BackupDestination.ts (+ .test.ts)       # @Encrypted secretAccessKey
│   ├── BackupSchedule.ts (+ .test.ts)
│   ├── BackupScheduleCollection.ts
│   ├── BackupRun.ts
│   ├── Collection.ts                           # + lastBackedUpAt
│   ├── Team.ts                                 # + TeamFlag.BackupsBeta
│   └── index.ts                                # exports
├── policies/
│   ├── backup.ts (+ .test.ts)                  # destination/schedule/run abilities (R9)
│   └── index.ts
├── presenters/collection.ts                    # + lastBackedUpAt
├── commands/
│   └── documentsInPlaceRestorer.ts (+ .test.ts) # R15
├── utils/
│   └── JSONExportHelper.ts                     # extracted from ExportJSONTask (R4)
├── queues/tasks/ExportJSONTask.ts              # uses JSONExportHelper (behavior unchanged)
├── queues/processors/WebsocketsProcessor.ts    # + backupRuns.*, collections.backed_up
├── queues/tasks/base/BaseTask.ts               # + optional `repeatEvery` (ms) for repeatable tasks
├── services/worker.ts                          # registers tasks with `repeatEvery` as Bull repeatable jobs (R2)
├── emails/templates/BackupFailingEmail.tsx     # R17 (or registered via Hook.EmailTemplate)
├── types.ts                                    # + backup event types, JSONExportMetadata nullable creator
└── utils/fetch.ts                              # export filtering proxy agents for reuse (R6)

plugins/backups/
├── plugin.json
├── server/
│   ├── index.ts                                # PluginManager.add: API, Tasks, Processors, EmailTemplate
│   ├── env.ts                                  # BACKUPS_ENABLED, BACKUPS_MAX_ARCHIVE_SIZE
│   ├── api/
│   │   ├── schema.ts
│   │   ├── backupDestinations.ts (+ .test.ts)
│   │   ├── backupSchedules.ts (+ .test.ts)
│   │   ├── backupRuns.ts
│   │   └── backups.ts (+ .test.ts)             # access, archives, inspect, restore
│   ├── presenters/
│   │   ├── backupDestination.ts
│   │   ├── backupSchedule.ts
│   │   └── backupRun.ts
│   ├── helpers/
│   │   ├── BackupAccess.ts (+ .test.ts)        # availability, canSetUpBackups, browsableFolders
│   │   ├── BackupStorageClient.ts              # S3 client factory + filtered agent (R6)
│   │   ├── __mocks__/BackupStorageClient.ts    # in-memory fake for tests
│   │   ├── BackupConnectionChecker.ts          # four-step check (FR-003)
│   │   ├── BackupErrorHelper.ts (+ .test.ts)   # sanitize/truncate/redact (R8)
│   │   ├── BackupFolderHelper.ts (+ .test.ts)  # folder/prefix normalization & overlap (R12)
│   │   ├── BackupSigningHelper.ts (+ .test.ts) # HKDF key, HMAC (R5)
│   │   ├── BackupArchiveBuilder.ts             # zip + hashing + manifest + size limit (R4, R5, R11)
│   │   ├── BackupArchiveVerifier.ts (+ .test.ts)
│   │   ├── BackupRetentionHelper.ts            # R12
│   │   └── BackupStatusHelper.ts               # lastBackedUpAt refresh (R16)
│   ├── tasks/
│   │   ├── BackupSchedulerTask.ts (+ .test.ts) # minute dispatcher (R2)
│   │   ├── BackupSchedulerFallbackTask.ts      # hourly CronTask safety net
│   │   ├── BackupRunTask.ts (+ .test.ts)
│   │   ├── BackupRestoreTask.ts (+ .test.ts)
│   │   └── CleanupBackupRunsTask.ts            # 90-day retention, stuck-run timeout
│   └── processors/
│       ├── BackupCollectionsProcessor.ts       # collections.delete → drop from schedules
│       ├── BackupImportsProcessor.ts           # imports.update → restore-as-new summary
│       └── BackupNotificationsProcessor.ts     # failure streak notifications (R17)
└── client/
    ├── index.tsx                               # Hook.Settings (group Workspace)
    ├── Icon.tsx
    ├── Settings.tsx                            # tabs: Destinations, Schedules, History, Settings
    └── components/
        ├── DestinationForm.tsx
        ├── CheckConnectionPanel.tsx
        ├── DestinationsTable.tsx
        ├── ScheduleForm.tsx
        ├── SchedulesTable.tsx
        ├── RunHistory.tsx
        ├── BackupSettingsToggles.tsx
        └── RestoreFromBackupDialog.tsx

app/
├── models/
│   ├── BackupDestination.ts
│   ├── BackupSchedule.ts
│   ├── BackupRun.ts
│   ├── Collection.ts                           # + lastBackedUpAt field
│   └── Notification.ts                         # + BackupFailing case
├── stores/
│   ├── BackupDestinationsStore.ts
│   ├── BackupSchedulesStore.ts
│   ├── BackupRunsStore.ts                      # + access (CoalescedFetch)
│   └── RootStore.ts                            # register stores
├── actions/definitions/collections.tsx         # + restoreFromBackup action
├── hooks/useCollectionMenuAction.tsx           # place action next to export
├── components/WebsocketProvider.tsx            # + backupRuns.*, collections.backed_up handlers
├── components/NotificationListItem.tsx         # + BackupFailing rendering
└── scenes/Collection/components/Overview.tsx   # "Last backed up <relative time>"
```

**Structure Decision**: This is Outline's existing monorepo web-application layout. Feature-specific server and client code lives in a new plugin, `plugins/backups/`, as `plugins/webhooks/` does. Persistent models, migrations, policies, client models and stores, and shared enums live in their core directories (`server/models`, `server/migrations`, `server/policies`, `app/models`, `app/stores`, `shared/types`), because the loaders only look there. Two existing pipelines are touched in a backward-compatible way:

- the JSON export serializer is extracted into `server/utils/JSONExportHelper.ts`;
- the JSON import is reused unchanged for restore-as-new.

## Delivery order (input for /speckit-tasks)

1. **Foundation**: shared enums; migrations and models; `BackupAccess`; policies; env; the `JSONExportHelper` refactor with an export regression test.
2. **US1 Destinations (P1)**: `BackupStorageClient`, error helper, checker, destination API and UI.
3. **US2 Schedules (P1)**: schedule helper, folder helper, schedule API, scheduler, run task, archive builder and signing, retention, history UI, notifications, Overview line.
4. **US3 Restore in place (P1)**: archive verifier, `backups.archives`, `inspect` and `restore`, `documentsInPlaceRestorer`, restore dialog.
5. **US4 Restore as new (P2)**: the import bridge and its processor.
6. **US5 Manager co-maintenance (P2)**: the update rules matrix and the toggles UI. The policies already exist from the foundation step; this step finishes and tests them.
7. **US6 API (P3)**: round-trip tests and documentation of write-only secrets in the API schema descriptions.
8. **Cross-cutting**: audit events, metrics, cleanup task, cloud-mode gating tests.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The table is intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| — | — | — |

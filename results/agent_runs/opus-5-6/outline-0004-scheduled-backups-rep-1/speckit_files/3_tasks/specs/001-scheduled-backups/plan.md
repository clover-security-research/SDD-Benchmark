# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

## Summary

Workspaces back up collections to S3-compatible storage they own, on a schedule, and restore pages from those archives with their original ids and URLs.

- **Backup**: a one-minute timer in the worker starts due schedules. A dedicated queue builds the archive in a private temporary file, using the existing JSON export format with a signed manifest, uploads it in parts and removes archives beyond the retention count.
- **Restore**: a prepare step checks the archive and counts the changes. After confirmation, the archive is downloaded once, fully verified and applied in small transactions that check permissions each time.
- **Safety**: every connection to customer storage goes through one class that blocks private addresses and sanitizes errors. Every permission is checked on the server against current access.

The design reuses the JSON export format, filtered networking, encryption, notifications, events and policies. It does not reuse the export task or the import pipeline, for the reasons in [research.md](./research.md) sections 2 and 16.

## Technical Context

**Language/Version**: TypeScript in strict mode, on the Node.js versions in `package.json` (22, 24 or 26)

**Primary Dependencies**: Koa, Sequelize, Bull, zod, `@aws-sdk/client-s3`, yazl, yauzl, Y.js; React, MobX, styled-components. New direct dependencies: `@smithy/node-http-handler` and `@date-fns/tz`, both already in `yarn.lock`

**Storage**: PostgreSQL (five new tables, two new columns); Redis for the queue, listing cache and rate limits; customers' S3-compatible buckets for archives; the worker's temporary disk

**Testing**: Vitest, with collocated tests and an in-process S3 server; `verify-outline` for browser checks

**Target Platform**: Linux server, self-hosted or Outline cloud; current browsers, including mobile

**Project Type**: Web application in one repository (`app/`, `server/`, `shared/`)

**Performance Goals**: 99% of due runs start within 10 minutes; median run under 3 minutes for workspaces under 5 GB; archive lists with thousands of entries

**Constraints**: 20 GB default archive cap; memory does not grow with archive size, except for one collection's JSON at a time (at most 400 MB); 40 GB archives restorable when the cap allows; nothing written before verification; no secret ever returned

**Scale/Scope**: Collections with thousands of pages, up to 500,000 files per archive, many schedules due at the same minute on cloud. 70 functional requirements, 20 API actions, one settings page and one dialog

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The rules in `AGENTS.md` are used instead.

| Gate (from `AGENTS.md`) | Before research | After design |
| ----------------------- | --------------- | ------------ |
| Existing structure, thin routes, logic in models and commands | Pass | Pass |
| Permissions through policies before any data access | Pass | Pass: new abilities, checked again in tasks |
| Transactions for several tables, `NO_KEY_UPDATE` locks, `afterCommit` for queueing | Pass | Pass: see data-model.md and research 8 and 17 |
| Content replaced with `withTrailingNode` and `applyToState` under a row lock | Pass | Pass: research 17 |
| Untrusted archives limited while reading: entries, each entry and total | Pass | Pass: archive-format.md, limits shared with the writer |
| Secrets encrypted and not exposed in errors or logs | Pass | Pass: research 4–6 and 21 |
| `Redis.ephemeralClient` for caches and rate limits | Pass | Pass: research 22 and 23 |
| Subscription emails check the recipient in `beforeSend` | Pass | Pass: research 20 |
| Collocated tests, no new test directories, JSDoc, named exports | Pass | Pass. Queue tasks and models keep the default exports their loaders require |
| No new Markdown files | Pass | Pass: only Spec Kit documents. Operator notes go in `.env.sample` |

**Result**: No violations before or after design.

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── archive-format.md
│   ├── configuration.md
│   └── ui.md
├── checklists/requirements.md
└── tasks.md              # Created by /speckit-tasks
```

### Source Code (repository root)

New files, each with a collocated test where it has logic:

```text
shared/
├── types/backups.ts                         # Enums and shared types
└── utils/backupSchedule.ts                  # Next run calculation

server/
├── migrations/                              # Six migrations, see data-model.md
├── models/
│   ├── BackupDestination.ts  BackupSchedule.ts  BackupScheduleCollection.ts
│   ├── BackupRun.ts  BackupArchive.ts
│   └── helpers/
│       ├── BackupHelper.ts                  # Availability, managed collections
│       ├── BackupManifest.ts                # Key, signature, schema
│       ├── BackupArchiveWriter.ts  BackupArchiveReader.ts
│       ├── JSONExportHelper.ts              # Extracted from ExportJSONTask
│       └── DocumentStructureHelper.ts       # Pure structure merge for restores
├── storage/backups/
│   ├── BackupStorage.ts                     # The only client for destinations
│   └── errors.ts                            # S3 error extraction
├── commands/
│   ├── backupDestinationChecker.ts
│   ├── backupRunner.ts                      # Build, upload, retention
│   ├── backupRestorePreparer.ts
│   ├── backupRestorer.ts                    # In place
│   └── backupCollectionCreator.ts           # Restore as new collection
├── queues/tasks/
│   ├── BackupScheduleDispatchTask.ts  BackupRunTask.ts
│   ├── BackupPrepareRestoreTask.ts  BackupRestoreTask.ts
│   └── BackupScheduleReviewTask.ts  CleanupOldBackupRunsTask.ts
├── policies/                                # backupDestination.ts, backupSchedule.ts, backupRun.ts
├── presenters/                              # backupDestination.ts, backupSchedule.ts, backupRun.ts, backupArchive.ts
├── routes/api/
│   └── backupDestinations/  backupSchedules/  backups/
├── middlewares/teamRateLimiter.ts
├── emails/templates/                        # BackupFailedEmail.tsx, BackupReviewEmail.tsx
└── test/s3Server.ts                         # In-process S3 for tests

app/
├── models/                                  # BackupDestination.ts, BackupSchedule.ts, BackupRun.ts
├── stores/                                  # BackupDestinationsStore.ts, BackupSchedulesStore.ts, BackupRunsStore.ts
├── scenes/Settings/Backups.tsx              # Tabs, with parts in scenes/Settings/components/
├── scenes/Collection/components/LastBackedUp.tsx
├── components/BackupRestore/                # Restore dialog
└── menus/                                   # BackupDestinationMenu.tsx, BackupScheduleMenu.tsx
```

Existing files that change behavior:

| File | Change |
| ---- | ------ |
| `server/env.ts`, `.env.sample` | Four new settings |
| `server/queues/index.ts`, `tasks/base/BaseTask.ts`, `services/worker.ts`, `services/admin.ts` | `backups` queue without a health monitor; dispatch timer |
| `server/queues/tasks/ExportJSONTask.ts` | Uses the extracted helper. Output must not change |
| `server/queues/tasks/JSONAPIImportTask.ts` | Ignores a backup manifest |
| `server/utils/ZipHelper.ts`, `server/utils/fetch.ts` | Strict and streaming reads; exported filtering agent |
| `server/storage/files/*` | Existence check that reports errors |
| `server/queues/processors/` (`Notifications`, `DocumentMoved`, `Emails`, `Websockets`) and `plugins/slack` | Handle `source: "backup"` and the new types |
| `server/policies/collection.ts`, `server/policies/team.ts` | `backup`, `manageBackups` and `restoreBackup` abilities |
| `server/routes/api/attachments/` | `backup` preset; `redirect` checks temporary uploads |
| `server/routes/api/teams/schema.ts`, `shared/types/team.ts`, `shared/constants.ts` | Two preferences |
| `shared/utils/PlanHelper.ts`, `shared/types/plans.ts` | Two plan features; Business no longer means "all" |
| `shared/utils/EventHelper.ts`, `shared/helpers/AuthenticationHelper.ts`, `server/types.ts`, `plugins/webhooks` | New events and read methods |
| `server/models/` (`Collection`, `Notification`, `Revision`, `Team`), `presenters/collection.ts` | See data-model.md |
| `server/commands/teamPermanentDeleter.ts`, `server/utils/updates.ts`, `server/logging/Metrics.ts` | Deletion, usage count, timing metric |
| `app/` (`useSettingsConfig.ts`, `WebsocketProvider.tsx`, `RootStore.ts`, `Overview.tsx`, `Notifications.tsx`, `models/Notification.ts`, `models/Collection.ts`) | Navigation, live updates, notification types |

**Structure Decision**: Core feature in the existing `app/`, `server/` and `shared/` layout. It needs models, policies and changes to document events that plugins cannot provide (research 1).

## Implementation Order

Each stage can be tested on its own. The dates come from the spec. Which stages belong in the beta is this plan's reading: everything except restore in place, the Overview time and telemetry.

| Stage | Contents | Stories | Milestone |
| ----- | -------- | ------- | --------- |
| 1. Foundation | Settings, plan features, preferences, models, migrations, policies, `BackupStorage`, test S3 server | — | Beta, 1 February 2027 |
| 2. Destinations | API, check, settings page | 1 | Beta |
| 3. Backups | Queue, dispatcher, writer, manifest, retention, history, failure notifications | 2 | Beta |
| 4. Reader and new collection | Verification, listing, prepare, upload, restore as new | 5, 6 | Beta |
| 5. Restore in place | Matching, structure, revisions, attachments, live updates | 3 | 1 March 2027 |
| 6. Managers | Shared schedules, hidden collections, review notices | 4 | Beta |
| 7. Overview, automation | Last backed up, telemetry, check of the API for use as code | 7, 8 | Feature freeze, 26 March 2027 |
| 8. Release | Provider matrix, load tests, switch from flag to plan | — | 20 April 2027 |

Permission rules for managers are built and tested with each API in stages 2–4, not added in stage 6. Until stage 5 is done, the dialog offers only a new collection.

## Main Risks

| Risk | Mitigation |
| ---- | ---------- |
| The server can be made to reach internal systems | One client, filtering at connection time, no response bodies shown. Security review before the beta |
| A restore exposes or overwrites another team's or workspace's content | Matching table in research 17, with tests using hostile archives |
| Large restores hold locks or write the page structure too often | Batches of 25; structure rebuilt once per batch. A title change also rewrites it through an existing hook, so test with 5,000 changed titles |
| Edits not yet saved by the collaboration server are merged with the restored text | Same behavior as restoring a revision today. Cover with a test that keeps an editor open |
| Workers run out of temporary disk | Low default concurrency, free-space check, operator note |
| Many schedules at 02:00 on cloud | Separate queue, delay metric, load test in stage 8 |

## Decisions to Confirm

None block implementation. Details are in the research section given.

1. `BACKUPS_ALLOW_SERVER_CREDENTIALS` as the name and form of the operator's opt-in (5).
2. A deployment or crash fails a running backup, without a retry (10).
3. Self-hosted availability does not depend on plan features (12).
4. A restore does not change the collection's own name, icon or overview (17).
5. Pages restored under an individually shared parent do not inherit that sharing (18).
6. The anonymous usage report gains a count of schedules (21).
7. Members without backup access start an upload restore from the sidebar, because the spec allows it but names no entry point ([ui.md](./contracts/ui.md)).
8. The spec's own list of [14 differences from the PRD](./spec.md#changes-from-the-prd-that-need-product-review) still needs product review.

Found during research and outside this feature: the existing JSON import takes attachments away from original pages when they still exist in the workspace (16).

## Complexity Tracking

No violations to justify.

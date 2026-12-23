# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

## Summary

Add workspace-owned S3-compatible destinations, schedules, and durable backup/restore history to Outline. A minute-level dispatcher claims due schedules into Bull jobs; workers export the current collection scope as the existing JSON ZIP, attach a signed integrity manifest, upload it to the destination, and apply per-schedule retention after successful uploads. Restore validates all manifest hashes and signature before mutation, then either uses the existing JSON import flow to create a new collection or runs a separate identity-preserving in-place reconciliation. New Koa RPC route groups, Sequelize models and migrations, policies, presenters, notifications, settings screens, and collection overview status expose the feature.

## Technical Context

**Language/Version**: TypeScript 7.x; Node.js 22.23.5+, 24.22.3+, or 26.13.1+ per `package.json`.

**Primary Dependencies**: Koa and `@koa/router`; Sequelize 6 with sequelize-typescript; Bull 4 and Redis; AWS SDK v3 (`@aws-sdk/client-s3`, `@aws-sdk/lib-storage`); Zod; React 19, MobX, and styled-components. No new runtime dependency is planned.

**Storage**: PostgreSQL for destinations, schedules, collection membership, runs, and audit-linked records; Redis/Bull for queued work; customer-controlled S3-compatible storage for archive objects. Use encrypted Sequelize fields for credentials and temporary local files/streams for ZIP generation and validation.

**Testing**: Vitest. Add collocated model, command, policy, route, task, and UI tests following existing `*.test.ts(x)` patterns. Run focused server/app tests and `yarn tsc` during implementation.

**Target Platform**: Outline cloud and self-hosted Koa/React installations. Cloud eligibility follows workspace plan/rollout policy; self-hosted availability is on by default and can be disabled by instance configuration.

**Project Type**: Full-stack web application in the existing monorepo.

**Performance Goals**: Meet spec target of median completion under 3 minutes for workspaces with under 5 GB of content; reject runs above configurable maximum size (20 GB default). Stream attachment and object-store bodies and avoid buffering full archives in memory.

**Constraints**: S3-compatible destinations use customer endpoint, region, bucket, prefix, path-style option, and optional credentials. Destination checks must support permitted private-network HTTP endpoints. Credentials must be encrypted at rest, omitted from logs and audit change values, and masked to their last four characters in interactive responses. No overlapping active backup run per schedule. Retain run history for 90 days and enforce successful-run archive retention per schedule. Restore integrity checks finish before any restored database content is written.

**Scale/Scope**: Workspace-scoped backups and restore operations across any selected collections, including private collections for admins, excluding personal collections. Support hourly/daily/weekly schedules, retention counts 1–365, attachment inclusion by default, archives up to 20 GB by default, and page/attachment progress reporting.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` contains only template placeholders and no ratified principles or gates. No constitution-derived violation can be evaluated. This plan follows the repository instructions supplied for this task: TypeScript strictness, Sequelize models/migrations, thin validated Koa routes, policy checks before access, Bull jobs, encryption and secret-safe auditing, React/MobX conventions, and Vitest coverage for critical behavior.

**Pre-research gate**: PASS. No ratified constitution gates are present; no project convention conflict is identified.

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
└── tasks.md                 # Phase 2; not created in this step
```

### Source Code (repository root)

```text
app/
├── routes/settings.tsx
├── scenes/Settings/         # workspace backup settings and destination/schedule/history flows
├── scenes/Collection/components/Overview.tsx # last-successful-backup status
└── stores/                  # feature API/store state if needed by existing store conventions

server/
├── commands/                # destination, schedule, run, restore, and in-place reconciliation commands
├── models/                  # BackupDestination, BackupSchedule, BackupScheduleCollection, BackupRun
├── migrations/              # timestamped Sequelize schema migration
├── policies/                # destination, schedule, and run/restore authorization
├── presenters/              # masked destination, schedule, and run presenters
├── routes/api/              # scheduledBackupDestinations, scheduledBackupSchedules, scheduledBackupRuns
├── queues/tasks/            # dispatch, archive, restore, notification, and cleanup jobs
├── storage/                 # per-destination S3 client and object operations
└── emails/templates/        # consecutive-failure notification email

shared/
├── types/                   # schedule, destination, run, and setting enums/types
├── schema/                  # shared request/response types where appropriate
└── constants.ts             # defaults for the manager-configuration preference
```

**Structure Decision**: Keep feature logic in the established full-stack monorepo layers. Follow the grouped RPC-style Koa routes in `server/routes/api`, Sequelize model/migration and command patterns, Bull tasks, and existing React settings/collection overview scenes. Do not add a separate service or project.

## Design Decisions and Boundaries

- Workspace destinations are accessed through a feature-specific S3 client built from the AWS SDK v3. `server/storage/files/S3Storage.ts` is tied to Outline’s configured upload bucket and is not reused for customer destinations.
- Destination connection checks run write, list, read, and delete against one uniquely named temporary object, report each step, and attempt cleanup in a `finally` path. Provider status/body is preserved in the authorized check response; errors written to logs are sanitized.
- The schedule stores its recurrence, IANA timezone, and `nextRunAt`. Add a workspace timezone preference (default UTC) and copy it into each schedule at creation so later preference changes do not silently move existing schedules. Hourly schedules are dispatched at the next local hour; daily/weekly schedules use their configured local time and weekly day.
- Add workspace preferences for enabling backups and allowing collection-manager configuration; both default on, while cloud entitlement/rollout and the self-hosted instance switch determine actual availability. Add `ENABLE_SCHEDULED_BACKUPS` (default true) and `MAXIMUM_BACKUP_SIZE` (default 20 GB) instance configuration.
- Extend cron dispatch to one-minute resolution and select due, enabled schedules. Claim the run and advance `nextRunAt` atomically in PostgreSQL, backed by a partial unique index on active backup runs. Enqueue work through Bull using the run UUID as an idempotency key; the dispatcher recovers durable queued rows after process or Redis interruption. A duplicate “run now” returns an ignored result and the active run.
- Archive content remains compatible with the current JSON export format. Refactor the exporter to accept a service-controlled collection scope so runs do not depend on the creator’s continued access or account status. Enumerate current content when a run begins; exclude personal collections from workspace-wide scope.
- Add `manifest.json` containing archive file paths, sizes, SHA-256 hashes, format/version, workspace and run identifiers. Sign canonical manifest bytes with HMAC-SHA-256 using a domain-separated key derived from Outline’s existing stable `SECRET_KEY` and workspace ID. Legacy archives without a manifest remain restorable and are labeled unsigned.
- Use an encrypted credential field and SDK default credential provider when keys are omitted. Mask secrets in presenters and exclude credential values from model changesets and explicit Event records.
- Use a single durable `BackupRun` record type for backup and restore work. Preserve 90-day history with a cleanup task; delete old database history independently from archive objects, which are controlled only by schedule retention.
- Restore-as-new delegates to the current JSON import pipeline, with IDs remapped as that flow does today. In-place restore is a separate reconciliation command: validate the entire archive first, match documents by original ID, create new revisions for changed active documents, restore archived/deleted identities, reuse or recreate attachments, update the collection tree, and do not delete documents absent from the archive.
- After a successful backup upload and manifest write, list only the schedule’s own archive folder and delete the oldest excess complete archives. Failed or partial runs never trigger retention deletion.
- Store archives beneath `<destination-prefix>/<schedule-prefix>/<schedule-id>/` with a UTC timestamp and run UUID in the object name. Retention lists and removes objects only within that schedule-specific folder.
- Record user, IP, authentication type, and changed field names through `Event.createFromContext`/model context events. Never place secret values in event `changes` or metadata. Run/restore events include run IDs and outcome.

**Post-design gate**: PASS. The design follows established PostgreSQL/Sequelize, Bull/Redis, API validation/policy, storage, audit, and React patterns. The dedicated customer-storage client, durable schedule/run tables, signed manifest, and reconciliation path are necessary to meet explicit feature requirements. No additional constitution violation is identified.

## Complexity Tracking

No constitution violations require justification.

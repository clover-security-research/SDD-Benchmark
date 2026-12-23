# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

## Summary

Add workspace-owned S3-compatible destinations and durable schedules that create full JSON export archives independently of the schedule creator. A Bull-backed dispatcher will calculate due runs from persisted UTC timestamps, while an S3 client configured per destination will upload versioned archives with signed manifests and per-entry SHA-256 checksums. Dedicated restore operations will validate the full archive before mutation, support import-style new collections and identity-preserving in-place recovery, and persist page and attachment progress. Koa RPC endpoints, Sequelize models, policies, audit events, notifications, and React/MobX settings and progress surfaces will integrate the feature with Outline’s existing architecture.

## Technical Context

**Language/Version**: TypeScript on the repository’s Node.js runtime; React and TypeScript frontend.

**Primary Dependencies**: Koa RPC routes and Zod validation; Sequelize 6/PostgreSQL; Bull queues; AWS SDK v3 S3 client and multipart helpers; React, MobX, and styled-components; existing ZIP/export/import helpers.

**Storage**: PostgreSQL for destination, schedule, run, and restore state; customer-configured S3-compatible object storage for archive objects; Redis/Bull for background task dispatch and locks; Outline’s configured file storage for uploaded restore inputs where needed.

**Testing**: Vitest with collocated server, shared, and app tests; Sequelize migration and route integration tests using existing server test support. This plan does not run tests.

**Target Platform**: Outline cloud and self-hosted server deployments, plus responsive web client.

**Project Type**: Full-stack monorepo web application.

**Performance Goals**: For workspaces below 5 GB, target median scheduled backup duration under 3 minutes. Enforce a configurable maximum archive size of 20 GB by default. Bound connection-check operations to 20 seconds each and avoid loading archive bodies into memory.

**Constraints**: Schedule execution must survive creator departure or permission changes; only admins may configure whole-workspace scope; personal collections are excluded. S3 credentials must be encrypted and excluded from events, logs, and presenters. A run-now request must not overlap an active run. Restore validation must finish before writing restored content. Access to schedule metadata and archive content must not expand collection permissions. Cloud beta/GA and self-hosted feature defaults and hourly Enterprise entitlement follow the feature specification.

**Scale/Scope**: Full snapshot archives of one or more collections, optional attachments, a maximum archive size setting, retention counts 1–365 per schedule, and 90-day run history. Schedule volume and worker concurrency are not specified; dispatch must be database-backed and bounded by worker capacity rather than one recurring queue job per schedule.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders, so no ratified project principles or gates are present. This plan therefore applies the repository’s `AGENTS.md` requirements: typed Sequelize models and migrations, validated Koa RPC routes, policy checks before content access, transaction-safe background scheduling, secret-safe audit/logging, and focused Vitest coverage during implementation.

| Gate | Result | Evidence |
|---|---|---|
| Constitution principles | PASS (no ratified principles) | Constitution file contains placeholder names and descriptions only. |
| Existing stack and structure | PASS | Uses `server/models`, `server/commands`, `server/routes/api`, `server/queues`, `server/policies`, `app/stores`, and `app/components` patterns. |
| Authorization and secret handling | PASS | All user operations use existing policy checks; worker execution uses persisted scope; encrypted credentials are omitted from activity and logs. |
| Data consistency and background jobs | PASS | Transactions, after-commit queue scheduling, active-run uniqueness/locking, and durable run records are part of the design. |
| Archive validation and restore safety | PASS | Archive size, ZIP limits, manifest signature, checksums, and JSON schema are checked before restore mutation. |

**Post-design re-check**: The selected models, API contracts, worker flows, and client surfaces remain within the existing monorepo architecture and the applicable repository instructions. No constitution violations or unresolved clarifications remain.

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── backups-api.md
└── tasks.md              # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
server/
├── commands/                         # Destination, schedule, run, and restore business logic
├── models/                           # BackupDestination, BackupSchedule, BackupRun, RestoreOperation
├── migrations/                       # Tables, foreign keys, indexes, and active-run constraint
├── policies/                         # Destination, schedule, archive, and restore authorization
├── presenters/                       # Secret-free destination and operation responses
├── routes/api/backups/               # Validated RPC endpoint schemas and handlers
├── queues/tasks/                     # Schedule dispatcher, backup, restore, retention, and cleanup tasks
├── models/helpers/                   # JSON archive, S3-compatible destination, and manifest helpers
└── emails/templates/                 # Consecutive-failure email

shared/
├── types/                            # Backup states, event types, and plan feature types
└── validations.ts                    # Shared limits and validation constants as appropriate

app/
├── models/ and stores/               # Backup destination, schedule, run, and restore client state
├── components/                       # Backup settings, history, browser, restore progress, overview badge
└── scenes/                           # Workspace and collection backup screens
```

**Structure Decision**: This is a cross-cutting feature in the existing Outline monorepo. Backend business logic belongs in commands and models, API boundaries in a dedicated `server/routes/api/backups/` router, execution in Bull tasks, and interactive state in the established React/MobX client. No separate service or package is needed.

## Design Overview

1. Add plan and workspace gates for enablement, collection-manager setup, and hourly schedules. Cloud beta uses a workspace-level rollout flag; GA uses Business/Enterprise eligibility. Self-hosted defaults on and can be disabled by operator configuration.
2. Persist encrypted workspace destinations, workspace schedules, collection-scope join rows, scheduled backup runs, and user restore operations. Retain creator IDs for audit/notification when available without making them execution principals.
3. Add a destination-specific AWS SDK v3 adapter with per-destination endpoint, region, bucket, prefix, path-style setting, and optional credentials. Use the configured default AWS credential provider when keys are omitted. Validate endpoint protocol and URL components, prevent cloud requests to loopback/link-local/private network targets, disable redirects, and revalidate resolved addresses to reduce SSRF and DNS-rebinding risk; allow private endpoints for self-hosted deployments where operators explicitly support them. Implement bounded write/list/read/delete probes and required object operations independently of Outline’s own attachment bucket.
4. Refactor or extract the JSON ZIP serialization used by `ExportJSONTask` so it can export a persisted scope without a live creator or `FileOperation`. Preserve existing JSON export compatibility and attachment streaming. Add a versioned manifest containing workspace, schedule, run timestamp, and SHA-256/size for each other archive entry; HMAC-sign canonical manifest bytes with a dedicated configured signing key and key identifier. Support configured prior verification keys during key rotation.
5. Dispatch due schedules through a database-backed recurring dispatcher that computes each schedule’s `nextRunAt` from its local frequency/time and timezone. Claim a schedule/run atomically, use an active-run uniqueness constraint plus worker lock, and enqueue backup work after commit. Persist skipped outcomes for paused schedules when due. Use UTC timestamps for execution and archive paths.
6. Apply retention only after successful upload and only within the owning schedule prefix. Browse object listings newest first and join matching durable run metadata where available. Prune run history older than 90 days while preserving metadata needed for retained archives.
7. Implement restore preflight to enforce compressed and expanded limits, verify archive completeness, manifest signature, every listed entry checksum, and JSON shape before any collection/document/attachment mutation. Unsigned standard JSON exports remain eligible for supported restore modes and receive an external-origin label.
8. Keep new-collection restoration on the existing import pipeline. Implement in-place restoration as a dedicated command that matches document IDs, creates recoverable revisions for existing pages, restores deleted pages with archived IDs and URL IDs, leaves post-archive pages untouched, and reuses existing attachments before restoring missing attachment bytes. Use durable restore operations and progress counters; make task steps idempotent for retries.
9. Add policy checks and filtered presenters so schedule collaboration, archive listing, restoration, and collection overview timestamps never reveal inaccessible collection content. Whole-workspace schedule creation is admin-only. Apply workspace flag/entitlement gates on the server as well as in the client.
10. Record destination, schedule, run, and restore events through `Event.createFromContext`, never including credentials. On the third consecutive failure, notify the creator if still active and workspace administrators by email and in-app notification. Show last successful backup on collection overview to members, viewers, and guests without settings access.

## Complexity Tracking

No constitution violations are identified. The dedicated destination adapter, schedule/run persistence, and restore operation are required by the feature’s security, durability, and identity-preservation requirements; they fit existing Outline extension points and do not create a new deployable project.

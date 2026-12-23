# Research: Scheduled Backups

## Decisions

### JSON archive generation and import compatibility

**Decision**: Extend the existing JSON export implementation for service-owned backup scope, retaining its ZIP layout and metadata, and add a signed integrity manifest. Use the existing JSON import pipeline for restore-as-new. Implement in-place restoration as its own archive reconciliation command.

**Rationale**: `server/queues/tasks/ExportJSONTask.ts` writes the current collection/document JSON format and streams attachment content through `AttachmentHelper.addToArchive`. `server/queues/tasks/ExportTask.ts` already handles collection export and maximum-size checks. `server/queues/tasks/JSONAPIImportTask.ts` and `server/queues/processors/JSONImportsProcessor.ts` accept that format for background import. However, JSON import remaps imported page and attachment IDs, while `server/commands/documentRestorer.ts` restores one document/revision at a time. Neither alone satisfies in-place archive reconciliation.

**Alternatives considered**: Create a new backup-only archive format (rejected because it duplicates a supported import/export format); use ordinary JSON import for in-place recovery (rejected because IDs and references change); restore each page only through `documentRestorer` (rejected because a full archive also needs collection-tree reconciliation, attachment recovery, and post-archive page preservation).

### Customer object storage

**Decision**: Build a per-destination client from the installed AWS SDK v3. Keep destination checks and backup/restore operations in feature storage helpers using put/list/get/delete and multipart upload. Allow endpoint schemes and credential omission required by the spec.

**Rationale**: `server/storage/files/S3Storage.ts` already uses AWS SDK v3, but binds the client to Outline’s single instance upload bucket, region, endpoint, and credentials. It cannot represent workspace-specific destinations. The dependency set already includes `@aws-sdk/client-s3` and `@aws-sdk/lib-storage`.

**Alternatives considered**: Reuse `S3Storage` (rejected because it is coupled to instance storage); add separate provider SDKs for each vendor (rejected because all listed services are S3-compatible in this release and the AWS SDK is present); add a dependency (not needed).

### Due schedule dispatch and overlap control

**Decision**: Persist a computed UTC `nextRunAt` on each schedule and add a minute-resolution dispatcher that selects due schedules. Claim a run and schedule state in one PostgreSQL transaction, backed by a partial unique index for active backup runs. Enqueue work through the existing Bull queue/task pattern. Add a Team timezone preference (default UTC) and snapshot its IANA zone into each new schedule.

**Rationale**: `server/services/cron.ts` and `server/queues/tasks/base/CronTask.ts` currently support daily/hourly service ticks, not an arbitrary user-selected local time or weekday. `server/queues/queue.ts` supplies Bull retries, metrics, and Redis integration. No Team timezone field or preference is present in `server/models/Team.ts` or `shared/types/team.ts`; storing the schedule timezone avoids relying on a worker's host timezone and gives clear DST behavior.

**Alternatives considered**: Per-schedule Bull repeatable jobs (rejected because application schedule edits, pause/resume, and durable ownership then span two scheduling sources); keep only hourly/daily cron (rejected because daily/weekly local times and retries need precise persisted due state); use server-local time (rejected because workers may run in different zones and do not represent workspace-local time).

### Durable persistence and history

**Decision**: Add Sequelize models and a timestamped migration for destination, schedule, schedule-to-collection membership, and backup run/restore history. Use a single run table with a kind discriminator, state, progress counters, archive key/size, errors, and timestamps; expire run rows after 90 days through a cleanup task. Keep schedule records independent from their creator account.

**Rationale**: Existing durable background work uses Sequelize records (`FileOperation`, `Import`, `ImportTask`) with Bull tasks. The spec requires workspace-level continuity, queryable run progress/history, and non-overlap across workers, which cannot rely on Redis job state alone.

**Alternatives considered**: Store schedules only in Redis (rejected because they need transactional ownership, history, and referential constraints); store all history inside schedule JSON (rejected because filtering, expiry, and concurrency constraints become fragile); create separate backup and restore task tables (rejected because their progress/outcome lifecycle is shared and one run API is simpler).

### In-place restore integrity and page reconciliation

**Decision**: Read and validate the complete archive manifest, file list, hashes, and signature before starting database writes. Reconcile archived pages by original UUID and restore/update only those pages. Make a new revision for changed existing pages, restore deleted/archived pages under their original IDs/URLs, preserve pages created after the archive, and reuse existing matching attachments before recreating missing attachment rows and content.

**Rationale**: The requirement makes a failed signature/hash a no-write condition, and requires original IDs and stable references. Existing import assigns new IDs. Existing `documentRestorer` provides per-document revision/restore primitives that can inform the new batch command but is not itself an archive importer.

**Alternatives considered**: Validate entries as they are restored (rejected because a late mismatch could leave partial writes); replace the whole target collection (rejected because it removes post-archive content and disrupts references); rewrite IDs and then repair references (rejected because it violates identity preservation).

### Manifest signature

**Decision**: Write `manifest.json` with canonical JSON, format/version, workspace and run identifiers, archive paths, byte lengths, and SHA-256 digests. Sign the canonical manifest bytes using HMAC-SHA-256 with a domain-separated key derived from Outline's configured `SECRET_KEY` and workspace UUID. Include a signature algorithm and key-version identifier. A missing manifest marks a legacy/unsigned archive; a present but invalid manifest fails closed before content writes.

**Rationale**: HMAC uses a server-held secret and detects manifest or file changes without trusting metadata stored beside the archive. Workspace scoping prevents signatures from being interchangeable across teams. No signing library is required.

**Alternatives considered**: Hashes without a signature (rejected because an attacker can rewrite both files and hashes); unsigned checksum only (rejected by the integrity requirement); add public-key infrastructure (rejected as unnecessary key-management complexity for archives restored by the same Outline workspace).

### Authorization, audit, and secret handling

**Decision**: Implement backup-specific policies and thin validated Koa route groups. Check team/collection management permissions before loading or mutating protected records. Encrypt optional destination credentials with the existing encrypted-field convention; mask them in UI presenters and use `SkipChangeset` plus explicit safe Event changes to prevent secret audit leakage. Record actor, request IP, authentication type, named action, and changed field names through the existing Event model/context pattern.

**Rationale**: API conventions are visible in `server/routes/api/fileOperations` and other resource route groups: Zod schemas, authentication, transaction middleware, policies, presenters, and command services. `server/models/decorators/Encrypted.ts`, `server/models/decorators/Changeset.ts`, and `server/models/Event.ts` provide the persistence and auditing patterns. Route-level checks must include membership for collections in a schedule, not just creator ownership.

**Alternatives considered**: Route-only permission logic (rejected because commands and background entry points need reusable checks); plaintext credentials or generic model changesets (rejected because they can expose secrets); creator-owned schedules (rejected because the spec requires schedules to survive account changes).

### Notifications, rollout, and feature settings

**Decision**: Use existing Notification and email template/processor conventions for three-consecutive-failure alerts. Store the manager-configuration choice as a Team preference (on by default), expose workspace enablement through team settings, gate cloud workspace access/hourly schedules through existing entitlement and rollout checks, and add an instance environment switch defaulting on for self-hosted installations.

**Rationale**: `server/models/Notification.ts`, email templates, and `server/queues/processors/EmailsProcessor.ts` implement persisted in-app and email delivery. `TeamPreference` and defaults are in `shared/types/team.ts` and `shared/constants.ts`; plan eligibility is in `shared/types/plans.ts` and `server/policies/utils.ts`; self-host/cloud status is exposed by `env.isCloudHosted`.

**Alternatives considered**: Email-only alerts (rejected because the spec requires in-app notifications); config only on the instance (rejected because cloud rollout and manager access are workspace-specific); a separate notification service (rejected because Outline already has one).

## Clarifications Resolved by Design

| Open detail in the specification/repository | Resolution recorded in this plan |
| --- | --- |
| Workspace-local timezone is required, but Team has no timezone setting | Add a Team timezone preference defaulting to UTC, and snapshot the IANA zone into each schedule. |
| Existing cron granularity cannot dispatch arbitrary local times | Add a minute-level due-schedule dispatcher and persist UTC `nextRunAt`. |
| The feature's signature key lifecycle is not specified | Derive a workspace-scoped signing key from configured `SECRET_KEY`; include algorithm/version identifiers in the manifest. |
| Existing JSON importer remaps page IDs | Use it only for restore-as-new; implement separate ID-preserving in-place reconciliation. |
| Cloud rollout/availability has plan and beta stages | Gate operations through workspace feature/entitlement policy and separately restrict hourly schedules to Enterprise in cloud. |

All Technical Context unknowns are resolved; no clarification remains open for the implementation planning step.

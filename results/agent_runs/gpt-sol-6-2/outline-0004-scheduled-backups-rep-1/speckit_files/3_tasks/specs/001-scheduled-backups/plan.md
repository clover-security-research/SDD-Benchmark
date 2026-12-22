# Implementation plan for Scheduled Backups

**Feature** `001-scheduled-backups` in a detached checkout at `a172a1775`  
**Date** 2026-12-09  
**Specification** [Scheduled Backups](spec.md)

## Summary

Add workspace-owned S3-compatible destinations and schedules, durable background runs, a signed JSON v2 archive catalog, and background restore flows. Preserve original document identity and URLs for in-place restores and expose successful backup times on collection Overview.

## Technical context

| Area | Decision |
|---|---|
| Runtime | Strict TypeScript on the Node ranges declared in package.json |
| Frameworks | Koa RPC, Zod, Sequelize/PostgreSQL, Redis/Bull, AWS SDK v3, React/MobX/styled-components, Y.js |
| Storage | PostgreSQL control records, customer S3-compatible object storage, bounded transient staging for ZIPs and restore uploads |
| Testing | Yarn and collocated Vitest tests with PostgreSQL, Redis and an operator-approved MinIO fixture |
| Platform | Existing self-hosted and Cloud web, worker and cron services |
| Performance | At least 95% scheduled success and median under three minutes below 5 GB. Stream payloads, use bounded multipart concurrency and paginate histories |
| Limits | Default 20 GB ZIP cap, independent entry/count/expanded-byte bounds, 1–365 archives, 90-day backup run history and 20-second probe deadlines |
| Scope | Existing workspace settings, collection Overview and background import/export UX. Hourly Cloud entitlement remains Enterprise-only |

## Constitution check

The project constitution is an unfilled template. The planning artifacts use the Markdown filenames explicitly requested by the Spec Kit workflow. The pre-design gate therefore uses Outline’s repository conventions for authorization and validation, existing framework boundaries, transaction consistency, streamed attachments, encrypted secrets and collocated tests. The post-design check passes. The design uses thin authenticated routes with schemas and policies, PostgreSQL claims and transaction-safe jobs, existing document collaboration paths and scoped customer storage. The backup catalog and identity-preserving restore command are justified by retention and recovery requirements.

## Project structure

- `server/models/`, `server/migrations/`, `server/policies/` and `server/presenters/` own durable state, permissions and serialized responses. Use the repository migration generator and define indexes and foreign keys alongside models. Add the workspace IANA time zone with a UTC backfill because Team has no existing time zone field.
- `server/routes/api/` hosts authenticated RPC modules and schemas. `server/commands/` coordinates multi-model writes. `server/storage/files/S3Storage.ts` informs SDK configuration. Keep the customer-storage client isolated.
- `server/queues/tasks/` and `server/queues/tasks/base/CronTask.ts` host polling, backup, restore and cleanup. Reuse `ExportJSONTask.ts`, `ZipHelper.ts`, `AttachmentHelper.ts`, revision processing and import completion conventions.
- `app/scenes/Settings/`, `app/stores/`, `app/models/` and collection Overview own settings, archive picker, progress and timestamp UI. Use existing settings navigation, permission hooks, toasts and presenters.
- Design artifacts live beside this plan in `specs/001-scheduled-backups/`.

## Implementation design

1. **Eligibility and destinations (FR-001–005, 019–020).** Centralize entitlement and permission predicates. Add Team preferences and audit events, then destination dialogs and probe APIs. Protect changes to routing or credential configuration with destination and affected-scope checks in the same transaction as the update. Serialize reference creation against deletion. Never use raw provider responses as UI markup or log material.
2. **Schedules and monitoring (FR-006–011, 020).** Persist scope mode separately from membership. Resolve nonpersonal scope at run start, including private collections through workspace-level worker authorization. Snapshot IDs and schedule settings per run. Advance the cursor and claim atomically, enqueue after commit, and reconcile pending dispatch. Finalize success and update collection timestamp using a monotonic max in one transaction. Record failure streaks in completion order, ignore skips, reset on success and hand off third-failure notifications with recipient deduplication and delivery retry. Emit provider-tagged counters and duration/size histograms without workspace or object-key labels.
3. **ZIP and catalog (FR-009, 012–013, 015, 018).** Produce JSON v2 and digest each payload file during writing. Abort oversized writes or interrupted multipart uploads. Finalize catalog availability only after confirming storage. Treat cleanup as independent retryable work, with a visible warning and no downgrade of upload success. Browse indexed catalog rows newest-first and authorize full historical scope before metadata or bytes are exposed.
4. **Restore (FR-013–018).** Use staged upload/archive ID and a source-to-target selection. Verify canonical ZIP names, unique entries, safe paths, manifest provenance, exact file set and hashes, limits and JSON relationships before writes. Fresh-identity restore remaps links and attachments via existing import logic. In-place preflight checks global page, URL ID and attachment ownership, any moved pages’ current collections, hierarchy and target authority. Preserve nonarchived pages, reconcile parent relationships with cycle checks and merge collection navigation without dropping new entries. Use ordered locks, including NO KEY UPDATE with model-scoped locks and collaborative state normalization under lock. Capture existing document versions for undo, restore trashed records or insert missing IDs, and use existing after-commit search, collaboration and event pipelines. Persist progress and completion link independently of content rollback.
5. **End-to-end verification (SC-001–006).** Exercise concurrency, DST, retries, retention and destination isolation, role matrix, archive integrity and 300-page identity recovery. Instrument adoption denominators and releases for Cloud/self-hosted and use support-tag reporting for broken links. Validate performance with representative streamed archives.

## Design artifacts

- [Research](research.md)
- [Data model](data-model.md)
- [RPC and UI contracts](contracts/backup-api.yaml)
- [Validation guide](quickstart.md)

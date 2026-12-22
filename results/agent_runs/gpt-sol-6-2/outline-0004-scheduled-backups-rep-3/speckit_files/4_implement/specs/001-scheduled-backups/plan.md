# Implementation Plan for Scheduled Backups

**Feature** `001-scheduled-backups` | **Checkout** detached HEAD at `a172a1775` | **Date** 2026-12-09 | [Specification](spec.md)

## Summary

Add shared S3-compatible destinations, recurring workspace backups, and two restore modes to Outline. Use PostgreSQL to record schedules, occurrences, authorization scope, and archive provenance. Use existing Redis-backed workers to build signed Outline JSON v2 exports and restore verified archives. Preserve page identifiers and existing references during in-place recovery.

## Technical Context

| Area | Design |
|---|---|
| Language and runtime | TypeScript on the Node.js versions in `package.json`. React, MobX, styled-components, Koa, Sequelize and existing AWS SDK v3 packages. |
| Storage | PostgreSQL for state and coordination, Redis for background jobs, Outline file storage for upload staging and restored attachments, and customer S3-compatible storage for completed backups. |
| Platform | Outline web application and workers in hosted and self-hosted installations. |
| Testing | Collocated Vitest tests, including PostgreSQL transaction and concurrency tests, plus an end-to-end MinIO deployment check. |
| Performance | Target ≥95% automated run success and median completion below three minutes for workspaces under 5 GB. Stream archive work with bounded concurrency, bytes and disk usage. |
| Constraints | Default 20 GB archive limit, 20 seconds per connection-check operation, 90-day run history and retention of 1–365 archives per schedule. Hosted private connectivity and runtime identities require operator configuration. |
| Scope | Destination and schedule settings, archive browser, background recovery, collection Overview timestamp, RPC automation, audit and operational metrics. |

## Constitution Check

The repository constitution contains template placeholders. The pre-design gate therefore uses the supplied repository instructions. Keep the design in existing layers, use policies and validation for all entry points, persist cross-entity mutations transactionally, dispatch dependent work after commit, stream archive I/O, and verify concurrency, isolation and editor behavior using collocated tests. This planning step creates the explicitly requested Spec Kit Markdown deliverables.

## Project Structure

```text
specs/001-scheduled-backups/
  plan.md
  research.md
  data-model.md
  quickstart.md
  contracts/backup-rpc.md
server/
  env.ts, migrations/, models/, policies/, presenters/
  routes/api/, commands/, queues/tasks/, services/
  storage/, utils/, emails/templates/
shared/types/
app/
  models/, stores/, scenes/Settings/, scenes/Collection/
```

Add feature models and policies beside existing FileOperation and Import models. Put transactional orchestration in commands and deliver it through Koa routes using the repository’s validation and presenter pattern. Put customer S3 access behind a dedicated storage adapter, and reuse export/import primitives from existing tasks and helpers. Wire settings into the existing Settings navigation, and expose the timestamp through the collection presenter and Overview.

## Phase 0 — Research

[Research decisions](research.md) cover time zones and dispatch, credentials and transport, retention and signing, restore mechanics, entitlement and telemetry. All design choices have a default for implementation.

## Phase 1 — Design

1. **Configuration and delegated access (FR-001–008, FR-020, FR-022–023).** Introduce destination, schedule and workspace settings models and RPCs. Centralize operation-level permission checks and perform them against locked current records on writes. Apply entitlement, administrator and Manage checks in the API and queued work. Add settings forms with restricted pickers, credential masking, storage checks and audit events. Coordinate destination edits with every schedule they redirect.
2. **Schedule and export (FR-006–013, FR-021, FR-023).** Add minute dispatch to the existing cron and worker paths. Materialize occurrences in indexed batches and reconcile undispatched work from durable state. Use a per-schedule execution slot and stable job and object identities across retries. Resolve the collection scope at execution, stream v2 payloads, sign the manifest, publish to the reserved folder, then transactionally record success and update included collection timestamps monotonically. Run ownership-checked cleanup after success. Surface skipped occurrences, provider diagnostics, retention errors and failure streak alerts in history.
3. **Archive browsing and restore (FR-014–019, FR-021–023).** Browse authorized archives by durable provenance and support staged ZIP uploads. Bind verification to the bytes used for extraction and reauthorize the actor on execution. Use the existing JSON import pipeline for new collections. For in-place recovery, preflight every identifier and destination, stage attachments, then merge under database locks while preserving revisions, document IDs, URL IDs and unrelated pages. Publish the normal search, websocket and collaborative updates. Expose progress and report missing attachments in the completion summary.
4. **Operational validation (SC-001–005).** Measure run and restore outcomes and durations, archive size and connection failures by provider. Measure schedule adoption using aggregate entitlement and installation cohorts with existing telemetry controls. Use the [validation guide](quickstart.md) for acceptance and performance scenarios. The [data model](data-model.md) and [RPC and UI contract](contracts/backup-rpc.md) define persistence and behavior.

## Post-design Constitution Check

Pass. The design uses existing application, queue, migration and test conventions. It assigns durable state to PostgreSQL, bounds customer storage and archive I/O, enforces workspace and collection access at the RPC and worker boundaries, and accounts for retries and collaboration. No complexity exception is required.

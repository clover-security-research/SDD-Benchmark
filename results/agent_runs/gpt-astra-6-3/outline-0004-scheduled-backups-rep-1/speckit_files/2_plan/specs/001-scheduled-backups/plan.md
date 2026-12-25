# Implementation Plan: Scheduled Backups

**Branch** `001-scheduled-backups` (Spec Kit identifier, detached checkout) · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Add workspace-owned scheduled JSON snapshots to customer S3-compatible storage and background recovery from verified copies or ordinary uploads. Keep authority checks in Outline, run jobs through existing workers and preserve page identities only after complete verification.

## Technical Context

| Area | Design |
| --- | --- |
| Language and platform | Strict TypeScript 7, Node.js per package.json engines, responsive React 19 web client, self-hosted and cloud |
| Dependencies | Koa RPC, Zod, Sequelize 6, Bull 4, AWS SDK v3, ZipHelper, Node crypto, Intl, MobX, styled-components and Y.js |
| Storage | PostgreSQL for claims and history, Redis for queues, private temporary staging, customer buckets for archives |
| Testing | Collocated Vitest suites, PostgreSQL and Redis integration, disposable S3-compatible bucket and browser validation |
| Performance | Start within five minutes, ≥95% scheduled success, median below three minutes under 5 GB. Bound worker concurrency by available disk and throughput. |
| Constraints and scale | Full snapshots, default 20 GB configurable limit, 1–365 copies, 90 days of history, 20 seconds per connection step, 300-page recovery exercise |

## Constitution Check

Before research — pass. .specify/memory/constitution.md contains unfilled placeholders and no ratified gates. Apply AGENTS.md and the feature specification. Planning documents are explicitly permitted.

After design — pass. Existing application and worker boundaries, permission checks, bounded streams, transactional writes and collocated tests meet repository guidance. No new service or exception required.

## Project Structure

### Documentation

Under specs/001-scheduled-backups/ this plan links [research](research.md), [data model](data-model.md), [RPC and UI](contracts/backups.md), [ZIP format](contracts/archive.md) and [validation](quickstart.md).

### Source code

| Location | Responsibility |
| --- | --- |
| shared/types.ts and shared/utils/ | Typed DTOs, provider presets and occurrence calculations |
| server/env.ts, server/migrations/, server/models/ | Operator settings, Sequelize schema, encrypted credentials and durable transitions |
| server/routes/api/backups/, server/policies/, server/presenters/ | Authenticated validated RPC, capabilities and filtered responses |
| server/services/cron.ts, server/routes/api/cron/, server/queues/tasks/ | Minute dispatch, registry, snapshot, recovery and daily expiry |
| server/storage/files/, server/utils/, server/commands/ | Isolated storage client, ZIP verification and transactional document mutations |
| server/queues/processors/, server/emails/ | Audit, notification fan-out and completion events |
| app/routes/, app/scenes/Settings/, app/models/, app/stores/ | Lazy settings route, forms, history and observable progress |
| app/menus/CollectionMenu.tsx, app/scenes/Collection/components/Overview.tsx | Recovery entry and reader age |

## Design sequence

1. **Availability and destinations (FR-001–007).** Land additive migrations and shared capability evaluation first. Persist approved settings separately from deployment credentials. Use the RPC contract for checks and edit rights. Apply the same policy to proposals using stored secrets. Keep admin switches accessible through the settings shell.
2. **Scheduling (FR-008–011).** Claim indexed due rows in bounded batches with skip-locked transactions. Use the data model's durable dispatch and overlap rules. Recheck eligibility at worker start. Resolve all live non-personal collections for workspace scope or intersect selected IDs with live team collections. Warn on missing selections and fail if none remain. Snapshot the entire current tree under a consistent database read, then release before network transfer.
3. **Storage and evidence (FR-012–016).** Stream attachments through AttachmentHelper.addToArchive with cancellation and error propagation. Enforce limits during creation and ingestion. Confirm object identity before success. Apply guarded retention only to recorded successful objects. Surface excess paths when cleanup fails. Invalidate reader coverage on completion. Emit safe Event records for destination and schedule mutations, runs and restores with actor, IP and changed field names excluding secrets. On the third failure deliver email and in-app alerts to distinct active admins and active creator. Recheck recipients and subscriptions at delivery.
4. **Recovery (FR-017–022).** Verify staged bytes before exposing a filtered preview. Revalidate actor, selection, current and deleted records, target, UUID and urlId conflicts across the entire selection before any writes. Reject foreign or unauthorized conflicts generically. For copies adapt JSONAPIImportTask to allocate fresh IDs and urlIds, rewrite internal references and import only selected data. Never resolve unsigned IDs against live records.
5. **In-place application.** Process parent-first in bounded transactions, rechecking permissions and conflicts under ordered row locks. Use LOCK.NO_KEY_UPDATE scoped to the target model for non-key updates. Reuse documentRestorer, documentMover and documentUpdater behavior with explicit merging of affected collection trees. Preserve unselected descendants at their existing location when moving selected parents, reparenting to the nearest remaining ancestor. Use an existing authorized parent in target or fall back to root. Revive tombstones and recreate missing identities. Save an undoable prior revision, normalize via withTrailingNode and apply DocumentHelper.applyToState to locked collaborative state. Follow documentCollaborativeUpdater generation handling and publish ordinary events after commit for live editors, search and history. Reuse only authorized matching attachment IDs, otherwise stage verified missing bytes under server-controlled keys and remap references. Report intentionally absent files. Stop on permission loss and retain committed progress.

## Rollout and measurement

Deploy readers and schema before enabling dispatch. Validate cloud plan resolution, key recovery, bucket conditional writes and minute cron delivery before rollout. Disable dispatch and new operations through the operator gate for rollback while retaining records and keys. Record outcome counters and duration, dispatch lag and size histograms, plus check failures by provider and step without tenant labels. Compare scheduled successes to attempts excluding skips. At GA +60 days measure paid teams with active schedules (20% target), at +90 days reporting self-hosted installations with schedules (30% target, opt-in only). Review broken-link tickets for two quarters after GA with a zero target.

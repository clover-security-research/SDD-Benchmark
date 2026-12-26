# Implementation Plan: Scheduled Backups

**Branch** `001-scheduled-backups` (detached HEAD) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add Settings → Backups, customer-owned S3-compatible full copies and verified background recovery to Outline. Separate schedule maintenance from content authority. Persist execution and ownership evidence independently so recovery and cleanup survive personnel changes and history expiry.

## Technical Context

- **Language and platform** — strict TypeScript 7, Node.js 22.23.5+ on the supported 22 line or repository-supported 24/26 releases, responsive web client, hosted and self-hosted installations.
- **Dependencies** — Koa RPC, Zod, Sequelize 6, Bull 4, AWS SDK v3, Node crypto, React 19, MobX, styled-components and existing ZIP and collaborative editing helpers.
- **Storage** — PostgreSQL, Redis queues, bounded private temporary files and customer buckets. No additional scheduling service.
- **Testing** — collocated Vitest tests, real transaction races, isolated MinIO and browser recovery exercises. Use Yarn, oxfmt, Oxlint and TypeScript.
- **Performance and scale** — evaluate every five minutes or faster, paginate and drain partitions within cadence. Stream with bounded concurrency and backpressure. Default limit 20 GB, configurable above 40 GB. Target ≥95% scheduled success and median under three minutes below 5 GB. Support 365 retained copies and 300-page recovery.
- **Constraints** — full copies only, no personal collections, raw credential disclosure, automatic infrastructure identity fallback or destructive synchronization. Bucket encryption remains customer controlled.

## Constitution Check

Before research, pass. The constitution in .specify/memory/constitution.md contains template placeholders only. No ratified gates apply. Repository rules govern implementation, with the explicit Spec Kit document exception.

After design, pass. Existing services cover execution, policy checks precede data access, scoped transactions protect writes, and [validation](quickstart.md) covers compatibility, confidentiality and failure paths. No exceptions required beyond the supplied document instruction.

## Project Structure

### Documentation (this feature)

Within specs/001-scheduled-backups/ this plan links [research](research.md), [data model](data-model.md), [RPC and UI](contracts/api.md), [archive format](contracts/archive.md) and [quickstart](quickstart.md).

### Source Code (repository root)

| Location | Responsibility |
| --- | --- |
| shared/types, shared/utils | DTOs, enums, export schemas and validation |
| server/models, server/migrations, server/policies | Team settings, durable records, constraints and abilities |
| server/routes/api, server/presenters, server/commands | Validated backups RPCs, filtered projections and transactional operations |
| server/storage, server/utils | Dedicated customer client, ZIP streaming, signatures and time calculations |
| server/services/cron.ts, server/queues/tasks, server/queues/processors | Sweep, backup, recovery, reconciliation and event delivery |
| server/emails, server/models/Notification.ts | Failure delivery through existing email and in-app infrastructure (use existing notification model and processors) |
| app/routes, app/scenes/Settings, app/models, app/stores | Lazy settings route, accessible forms, history and restore progress |
| app/scenes/Collection/components/Overview.tsx | Read-only freshness from the collection response |

Keep business logic in commands and models, narrow observable subscriptions in components and tests beside their subjects.

## Delivery design

1. **Authority and storage (FR-01–09).** Add additive Sequelize CLI migrations and deploy compatible readers before enabling writes. Centralize platform, membership and per-action checks across RPC and worker boundaries. Gate cloud beta by team from 2027-02-01 UTC, switch to Business/Enterprise on 2027-04-20 UTC, require Enterprise for cloud hourly. Self-host defaults enabled with operator kill switch. Recheck at dispatch and execution. Preserve schedules on downgrade, suspend ineligible starts and recompute future slots on reactivation. Keep re-enablement available to eligible admins.
2. **Scheduling and evidence (FR-10–19).** Implement claims and lifecycle per data model. Resolve explicit IDs or current nonpersonal workspace scope using team-bound system reads. Snapshot hierarchy and document versions consistently in a repeatable-read transaction, spool payloads, then release before network upload. Validate attachment ownership against included documents, never follow linked resources. Publish and reconcile per archive contract. Update freshness only on confirmed publication and invalidate affected collection views via authorized events.
3. **Recovery (FR-20–25).** Stage and verify the entire source before exposing filtered preview or applying selections. Recheck actor and locked ownership on execution. Prepare files before a single atomic content merge. Reuse normal context events for indexing and collaboration. Expose counts and authorized result links through polling.
4. **Operations (FR-17, FR-26).** Emit contextual audit events for CRUD, pause/resume, execution and restore with actor/system, request IP and allowlisted field names. Instrument low-cardinality provider check failures, outcomes, duration and bytes. Deduplicate third-failure alerts by recipient and channel and recheck activity and subscriptions before delivery. Disable dispatch first on rollback, drain running jobs and preserve keys, catalog and archives.

## Outcome checks

Track active enabled unpaused adoption among Business/Enterprise workspaces at GA +60 days (20%) and schedule presence among consenting self-hosted installations at +90 days (30%). During the first 60 days compute success over terminal automatic attempts excluding skips and manual starts, and median by source size. Review restore-tagged broken-link tickets for two quarters (target zero). Require SC-05 and SC-06 in acceptance before rollout.

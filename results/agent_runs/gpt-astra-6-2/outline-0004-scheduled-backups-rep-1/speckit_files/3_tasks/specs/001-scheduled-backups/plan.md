# Implementation Plan: Scheduled Backups

**Feature** `001-scheduled-backups` · **Checkout** detached at `a172a1775` · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Deliver full, scheduled collection backups to customer-controlled S3-compatible storage and recover a single archived collection either as a copy or in place. PostgreSQL owns schedules and run state. The existing cron service dispatches Bull work, and both the settings UI and automation use the same policy-checked Koa commands.

## Technical context

| Area | Design baseline |
| --- | --- |
| Runtime | Repository-supported Node 22/24/26 engines, TypeScript 7, Yarn 4.18, React 19, MobX, React Router and styled-components |
| Server | Koa RPC, Sequelize 6/PostgreSQL, Redis/Bull 4, existing worker and cron services |
| Archive and storage | AWS SDK v3, Node crypto and streams, yazl/yauzl via ZipHelper, private bounded worker scratch space |
| Platforms | Responsive web client, workspace-gated cloud and self-hosted deployments |
| Scale | Pick up due schedules within five minutes while available. Target at least 95% successful scheduled attempts and median duration below three minutes for workspaces under 5 GB. Default archive cap 20 GB, configurable for larger restores. |
| Validation | Collocated Vitest tests, PostgreSQL concurrency tests, provider integration with a disposable bucket and browser acceptance exercises |

## Constitution check

Before research, `.specify/memory/constitution.md` contained an unratified template with no project-specific gates. The repository instructions govern model ownership, policies, transactions, archive streaming, TypeScript and targeted testing. After design, all proposed components fit the existing application and worker services. Schema changes use Sequelize migrations, queue handoff follows commit, and restore validation precedes mutation. No exception is required.

## Project structure

| Location | Planned responsibility |
| --- | --- |
| `shared/types/`, `shared/schema/` | Cadence, provider, archive and run shapes, shared validation |
| `server/models/`, `server/migrations/`, `server/policies/` | Workspace settings, durable ownership, run transitions, per-scope permissions |
| `server/routes/api/`, `server/presenters/`, `server/commands/` | Authenticated RPCs, explicit safe response fields, transactional mutation and recovery |
| `server/services/cron.ts`, `server/queues/tasks/`, `server/queues/processors/` | Due scanning, job recovery, backup, restore, retention and notifications |
| `server/storage/files/`, `server/utils/ZipHelper.ts` | Isolated destination adapter, conditional object operations, bounded archive streaming |
| `app/scenes/Settings/`, `app/menus/CollectionMenu.tsx`, `app/scenes/Collection/components/Overview.tsx`, `app/stores/` | Settings, restore dialog, observable progress and reader-visible last success |

## Delivery sequence

1. **Establish ownership and capabilities (FR-001–011, 026, 028, 030).** Ship additive schema, policy and RPC primitives first. Grant beta access to allowlisted cloud teams from 2027-02-01 UTC and GA to Business and Enterprise from 2027-04-20 UTC. Cloud hourly requires Enterprise. Self-hosting defaults on unless BACKUPS_ENABLED=false. Admins control workspace enablement and delegation (default on). Re-evaluate capability when a job starts. On disable, suppress due work and reject pending starts, checks and recovery. Keep the control to re-enable accessible to admins.
2. **Deliver nightly copies (FR-010–018).** Resolve each run’s live scope under team ownership, including new descendants. Read a consistent collection tree and page state from a repeatable-read snapshot into bounded scratch storage, then release database resources before object transfer. Stream authorized attachment binaries with cancellation and backpressure, fail on required file loss. Count ZIP bytes as produced and downloaded. Abort incomplete multipart transfers and remove scratch data on failure. Publish with conditional create and reconcile interrupted completion against the signed run identity before recording success. Perform retention only after publication.
3. **Deliver recovery (FR-019–025, 027).** Stage and inspect once, select source and target, verify the complete archive, recheck permissions and global identity conflicts under locks, then execute the requested mode. Commit counters and terminal status together with content or reconcile via idempotent operation IDs. Notify clients through existing events and show progress by polling a run presenter.
4. **Expose management and operations (FR-003, 005–015, 019–020, 025–030).** Add Backups settings with destination presets, connection steps, scope picker, retention, local time and history. Use policy summaries for controls. Preserve hidden selections across partial-manager edits and display neutral coverage counts. Add restore to the collection menu and the last successful timestamp to Overview. Escape diagnostics as text. Use accessible labeled controls, keyboard-operable dialogs and mobile layouts.
5. **Measure release outcomes.** Emit low-cardinality counters by outcome/provider, duration and size histograms, restore duration and check failures. Audit user actions via request context, including actor, IP, entity ID and sanitized changed field names. Measure SC-001 active eligible teams at GA+60 days and SC-004 consenting self-hosted installations at GA+90 days. Track restore-related broken-link tickets for two quarters and validate SC-005 with the 300-page fixture.

## Design artifacts

[Research decisions](research.md) · [Data model and concurrency](data-model.md) · [RPC and UI](contracts/api.md) · [Archive format and recovery](contracts/archive.md) · [Validation guide](quickstart.md)

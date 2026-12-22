# Implementation Plan for Scheduled Backups

**Feature branch** — `001-scheduled-backups` (Spec Kit identifier, detached checkout)  
**Date** — 2026-12-09  
**Specification** — [Scheduled Backups](spec.md)

## Summary

Add workspace-owned schedules and customer-owned S3 destinations, signed full JSON archives, and asynchronous restore as new or in place. Use PostgreSQL for run admission, recovery and history, Redis-backed workers for execution, and existing Outline policies and document mutation paths for access and collaboration.

## Technical context

| Area | Design |
| --- | --- |
| Language and runtime | TypeScript and the Node.js versions declared in `package.json` |
| Dependencies | Koa RPC, Sequelize, Redis queues, React, MobX, styled-components, Node crypto, existing ZIP libraries and AWS SDK v3 |
| Storage | PostgreSQL settings, ownership and history; customer S3-compatible storage; bounded worker staging |
| Testing | Collocated Vitest tests, PostgreSQL/Redis integration, S3-compatible test bucket and browser acceptance |
| Platform | Outline web client, hosted services and self-hosted Node deployment |
| Performance | Measure ≥95% successful attempted runs and median under three minutes for workspaces under 5 GB. Track archive and restore duration, archive bytes and provider failures |
| Constraints | 20 GB configurable archive cap, bounded reads and staging, 20 seconds per probe operation, one active run per schedule, 90-day history |
| Scope | Full workspace or selected collection backups, archive discovery and page/collection restore |

## Constitution check

**Before research** — The constitution contains template placeholders and supplies no ratified gates. Apply the active repository instructions for stack, paths, authorization, transaction semantics, TypeScript, UI and verification. The requested Spec Kit step explicitly calls for its planning Markdown artifacts.

**After design** — The design uses the existing application, policy, queue, database, archive and UI conventions. It calls for migration compatibility, bounded I/O, workspace-scoped credentials, collocated regression coverage and normal document events. No constitution exception is needed.

## Project structure

- `server/models/`, `server/migrations/` and `server/presenters/` for backup settings, destinations, schedules, archive inventory, run records and serialized views.
- `server/routes/api/`, `server/policies/` and `server/commands/` for validated RPC, policy enforcement, restore planning and transactional mutations.
- `server/services/`, `server/queues/tasks/` and `server/storage/` for due dispatch, reconciliation, archive operations and S3 transport. Extend `server/utils/ZipHelper.ts` and reuse `server/models/helpers/AttachmentHelper.ts`.
- `server/emails/templates/` and `server/queues/processors/` for notifications and existing event delivery. Use repository logging and metrics integrations.
- `app/scenes/Settings/`, `app/menus/CollectionMenu.tsx`, `app/scenes/Collection/components/Overview.tsx`, `app/models/` and `app/stores/` for settings, archive selection, restore and progress. Use existing API client, pagination and coalesced fetching.
- `shared/` for request and response types, state enums and cadence validation used on both sides.

## Phase 0 research

[Research decisions](research.md) resolve archive version compatibility, scheduling, storage isolation, verification and eligibility.

## Phase 1 design

### Destinations and permissions (FR-001–007, FR-018–020)

Validate provider, URL scheme, hostname, region, bucket, normalized prefixes and the credential pair. For ambient identity require an authorized customer identity configuration. Store protected credentials separately from presentation and audit. Probe a unique disposable object using put, list, get and delete with independent deadlines and best-effort cleanup. Report blocked dependent operations explicitly and redact provider text before persisting it.

Keep schedule scope explicit and immutable across implicit collection removal. Validate collection changes against the actor's Manage set and redact inaccessible collection details and archive locators. Require all-scope Manage or admin for redirection, including destination connection edits that effectively redirect a referenced folder. Serialize destination deletion and schedule references. Preserve guarded historical folder reservations so configuration changes cannot claim another schedule's objects.

### Dispatch, publication and retention (FR-005–011)

Claim due schedules and advance the cursor in the same transaction as inserting an occurrence. Record skips for paused, overlapping or empty scopes as applicable. Queue admitted runs after commit with stable IDs and recover queued runs after dispatch failures. Snapshot effective scope and destination locator for each admitted run. Recheck availability at execution and resolve current eligible collection scope as a workspace service operation. Maintain attempt ownership and heartbeat, including across retries and recovery, so a stale worker cannot publish or finalize a superseded run.

Write ZIP and manifest with bounded I/O, a stable UTC object key and multipart cleanup. Publish a completed upload before committing success. Reconcile ambiguous upload outcomes using object identity bound to the run, then update inventory and collection backup timestamps in the success transaction. Use inventory and confirmed object ownership for oldest-first retention, limited to the run's schedule and current folder. Report deletion failures separately from backup success and retry safely. Persist streak transitions and deduplicate notification delivery at the third failure. Preserve archive inventory across 90-day run pruning.

### Discovery and restoration (FR-012–017)

Filter archive results against current read access to every recorded source collection. Resolve destination archives by inventory ID and uploaded archives by actor-bound staging ID. Validate path uniqueness, ZIP structure, expansion and entry limits, manifest/hash coverage, source and target authorization, ID and URL ID conflicts, hierarchy and attachment references before content mutation. Recheck authorization and conflicting state in the write transaction. Store provenance and progress in run history and present a collection link after commit.

As-new uses the normal JSON import flow with new identities and internal reference remapping. In-place matches by page UUID, preserves URL IDs and surviving reference records, revives soft deletes, and recreates missing records. Lock affected documents, use canonical IDs, retain prior content in revisions and apply persisted collaborative state changes via `DocumentHelper.applyToState` with trailing-node normalization. Stage newly imported attachments before transactional linking and clean them up on failure. Reconcile hierarchy without dropping newer pages. Publish normal events after commit for collaboration and indexing.

### Verification and rollout (FR-018–020, SC-001–005)

Cover policy matrices, due cursor and DST, active run races, retries, attachment streaming and caps, signed and legacy fixtures, restore identity, collaboration, destination targeting and retention isolation. Use [quickstart](quickstart.md) for local integration validation. Measure activation in eligible hosted and opt-in self-hosted workspaces, scheduled success and duration, and broken reference reports from tagged support tickets. Follow spec rollout dates as release assumptions and gate cloud availability through entitlement state.

## Design artifacts

- [Research](research.md)
- [Data model](data-model.md)
- [RPC, UI and archive contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)

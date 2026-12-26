# Implementation Plan: Live Co-edit

**Feature** `001-live-coedit` · **Checkout** detached HEAD · **Date** 2026-12-26 · [Specification](spec.md)

## Summary

Keep the existing editor and make a committed page update the common unit of live delivery, offline acknowledgement, restore and mobile catch-up. Django owns access and the durable page sequence. Live validates and materializes Yjs changes. Clients retain local changes until the server identifies their commit.

## Technical Context

| Area | Design |
|---|---|
| Runtime | Node 22.22, pnpm 11, strict TypeScript, React, MobX, Tiptap, Yjs, Hocuspocus, Express and React PDF. Django/DRF and Celery on Python 3.12. |
| Storage | PostgreSQL for content, receipts and revisions. Redis/Valkey for notifications and expiring presence. IndexedDB on web and transactional device storage behind the same mobile contract. |
| Platforms and scale | Plane web, Space, multiple Live instances sharing one API, intermittent mobile and trusted archive consumers. Partition ordering and room work by page. |
| Reliability | Fewer than 0.1% divergent or manually repaired multi-writer sessions. More than 99.5% exactly-once completed eligible offline resyncs. No maximum offline age. |
| Access and rendering | p99 Grants decision below 10 ms. Five levels of recipient-scoped references. Two seconds for template evaluation. Validate PDF fidelity and selection visibility against SC-004/005. |
| Tests | Django pytest in Docker, Live/editor Vitest, multi-instance integration and browser acceptance fixtures. Include negative access tests at each boundary. |

## Constitution Check

**Before research — pass.** The constitution is an unratified template with no operative principles. Apply AGENTS.md to implementation, including unit tests, copyright headers, uv and generated migration lockfile, shared package conventions and synchronized translations.

**After design — pass.** The design extends the current editor, Live, Django and publishing surfaces. Changes use additive migrations and an independent rollout flag. Each stage has a testable exit condition. The external mobile and Vault integrations have explicit client contracts and require validation by their consuming applications before rollout.

## Project Structure

| Repository path | Responsibility |
|---|---|
| apps/api/plane/db/models/page.py, apps/api/plane/app/views/page/, apps/api/plane/app/urls/page.py | Page head, changes, receipts, grants, revision and catch-up operations |
| apps/api/plane/bgtasks/, apps/api/plane/tests/ | Scheduled/idle capture and API contract tests |
| apps/live/src/{lib,controllers,extensions,services}/, apps/live/tests/ | Gated room protocol, auth, ordered delivery, snapshot materialization and PDF rendering |
| packages/editor/src/{hooks,extensions}/, packages/types/, packages/services/ | Account-scoped outbox, shared types, reference nodes and client requests |
| apps/web/components/pages/editor/, apps/web/store/pages/, apps/web/services/page/ | Editing, pending indicators, presence, reference views, history and downloads |
| apps/space/, apps/api/plane/space/ | Publication-scoped reader, presence and downloads |
| specs/001-live-coedit/ | [Research](research.md), [data model](data-model.md), [interface contracts](contracts/coedit.md) and [validation guide](quickstart.md) |

## Delivery and rollback

1. **Multi-writer (FR-001–003, 011).** Add disabled-by-default server configuration FEATURE_COEDIT and advertise negotiated stage capabilities to clients. Bind each active page to one writer protocol. Drain legacy rooms and fence direct description/title writes before atomically seeding a head from existing binary or converting HTML, title and supported formatting once under lock. Abort activation if round-trip validation fails. On a gated connection, validate bounded binary input on a disposable clone at a known head. Submit update and derived formats with an expected sequence. On conflict, reload the missing tail, revalidate and retry. Commit before fanout or acknowledgement. Replay from snapshot plus tail after eviction, disconnect or missed Redis notifications. Keep title-sync side effects on the same commit path.
2. **Presence (FR-005).** Bind ephemeral positions to server identities. Filter every current and recent entry by recipient, including public readers. Feed positions to the editor as relative Yjs anchors. Replace expired sessions and clear on logout, lost access and page change.
3. **Offline (FR-004).** Atomically save the pending Yjs update and local baseline before reporting the edit saved locally. Open the authenticated account partition offline, replay in dependency order with stable IDs after a fresh grant and preserve denied work. Migrate legacy caches only with verified ownership. Recover old pending changes against a fresh baseline preserving Yjs identities.
4. **Embeds (FR-006).** Extend the issue node and add a page node. Store reference handles only. Use the resolver for live, public, historical and PDF projections. Subscribe visible blocks to authorized source updates and permission changes. Invalidate materialized views and replace only the affected node.
5. **History (FR-007).** Capture immutable versions at the specified intervals. For restore, pin the head seen by the writer and compute a schema-aware Yjs edit against that base to reproduce the selected host, including reference nodes. Apply that edit to current state using normal merge rules. Preserve later inserts by targeting base item identities. Capture the actual pre-commit state and restore version atomically, retrying the commit while retaining the original edit intent.
6. **PDF (FR-008–009).** Pin the revision and source versions for the render, resolve audience and metadata on the server, render to a buffer and revalidate access before release. Reuse the PDF node renderers for hierarchy, pagination and image sizing, adding diagrams and references. Apply enterprise entitlement before evaluating layouts.
7. **Mobile catch-up (FR-010).** Expose bounded, high-water-mark reads of the same log, including a baseline recovery response. Validate an independent mobile-compatible HTTP client without a socket, then run native device restart and account-switch acceptance in the consuming client.

Deploy schema first, then compatible API, Live and clients. Advance stages in the stated order per cohort beneath the master flag. On rollback stop new admissions, finish or reject in-flight commits, materialize the final head into the existing page fields and disconnect gated sessions before enabling legacy saves. Preserve logs, revisions and device queues. On re-enable reconcile any legacy edits into the existing Yjs lineage before replay. Test flag transitions with a pending offline writer. Release dates in the spec are targets, subject to the validation gates.

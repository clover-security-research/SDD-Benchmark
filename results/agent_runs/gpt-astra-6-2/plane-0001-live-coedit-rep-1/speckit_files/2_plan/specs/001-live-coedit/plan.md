# Implementation Plan: Live Co-edit

**Feature** `001-live-coedit` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Make an acknowledged edit durable before anyone sees it as synced. Django owns the scoped change journal and access decisions. Live validates and applies Yjs updates and distributes committed changes across rooms. The editor persists unsent edits locally. Page history, embeds, PDF export and short mobile reads use the same page identity and durable revision.

## Technical Context

| Area | Implementation boundary |
| --- | --- |
| Runtime | Plane pnpm/Turbo monorepo, Node ≥22.22, strict TypeScript, React, MobX, Tiptap/Yjs, Hocuspocus, Express. Python 3.12, Django 5.2, DRF and Celery in apps/api. |
| State | PostgreSQL for content, versions, receipts and ordered changes. Redis for notifications, ephemeral presence and revocation. IndexedDB for the web queue. Existing asset storage for permitted media and completed PDFs. |
| Platform | Cloud and self-managed Plane, web, mobile browser and Space's read-only public surface. Provide a versioned client contract for separately shipped mobile clients. |
| Performance and scale | Partition by page and serialize commits only within that page. Exercise at least two independent Live instances. Measure access decision p99 below 10 ms including cache misses at the decision service. Dimension batch and update limits with representative rich-text fixtures before enabling the flag. |
| Quality gates | Vitest in Live, editor/client unit coverage, Django pytest in the isolated Docker stack, multi-client restart and permission integration fixtures, PDF visual review on every page. Apply strict typing, oxfmt/OxLint, copyright headers, catalog/workspace dependency conventions and synchronized locale keys. |

## Constitution Check

**Before research:** Pass. The constitution is an unratified placeholder with no operative gates. Apply the repository's AGENTS.md requirements, including unit tests for each surface and Django-generated migrations and lockfile.

**After design:** Pass. Changes fit the existing API, Live, editor, web and Space packages. External Grants, publication, native mobile and Vault boundaries have explicit contracts and acceptance gates. Production integration and measured success criteria are release prerequisites.

## Project Structure

| Repository path | Planned responsibility |
| --- | --- |
| `apps/api/plane/db/models/page.py`, `plane/app/views/page/`, `plane/app/urls/page.py`, `plane/bgtasks/` (under apps/api) | Page-scoped commits, authorization, revisions, versions, idle/periodic scheduling and catch-up. Generate migrations with the pinned uv and commit the generated lockfile. |
| `apps/live/src/extensions/`, `lib/auth.ts`, `controllers/`, `services/page/` (under apps/live/src for relative entries) | Admit connections, validate a candidate update, commit via internal API, replay durable gaps, distribute filtered content and presence. |
| `packages/editor/src/`, `packages/types`, `packages/services` | Reference nodes, provider adapter, typed wire contracts and queue interface. |
| `apps/web/store/pages/`, `apps/web/components/editor/`, `apps/space/` | Page-scoped sync state, offline reopen, history and published reader. |
| `apps/live/src/services/pdf-export/`, `apps/live/src/lib/pdf/` | Resolve authorized content and media, evaluate layouts and produce complete downloads. |
| `apps/live/tests/`, `apps/api/plane/tests/` | Protocol, recovery, policy, snapshot and renderer fixtures. |

Design artifacts are [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

## Integration and rollout

1. **Multiplayer (FR-001–002).** Add additive nullable revision fields and journal tables. Fence the legacy description writer when a page enters co-edit. Under a page lock reuse valid binary, otherwise convert the existing document once, and initialize empty pages through the same path. Reject unsupported conversions without modifying the stored page. Use a dedicated negotiated provider mode so a standard Hocuspocus sync frame cannot mutate the room before validation and commit. Recheck the durable head after Redis reconnect, sequence gaps and periodically while connected.
2. **Presence (FR-003).** Bind awareness to the authenticated connection. Send a filtered initial snapshot, five-minute history and incremental updates. Remove disconnected participants and invalidate stale projections on access changes.
3. **Offline merge (FR-004).** Persist the local edit and queue record atomically before showing pending. Cache the app shell and page bootstrap for cold starts. Scope reads, queues and background retries by authenticated account. Acknowledge each submission separately. Keep blocked edits recoverable by their original owner.
4. **Embeds (FR-005).** Render reference-only nodes through a recipient-scoped resolver. Subscribe to authorized source changes and permission/publication invalidations. Refresh on reconnect. Apply path-local cycle detection, a five-hop cap and placeholders per block to live, preview and export views.
5. **History (FR-006).** Write one immutable snapshot per changed head within five minutes and on idle. Restore from a fixed observed base as a new CRDT transaction, with ordinary persistence and broadcast. Apply configured history retention independently from retry receipts.
6. **Export (FR-007–008).** Extend the existing Live PDF pipeline and media permission checks. Gate published and Vault entry points on verified audience integrations. Validate layout evaluation, output completeness and source access before delivery.
7. **Catch-up (FR-009).** Serve authorized, contiguous bounded batches and a matching bootstrap position. Require a full authorized refresh when retained history cannot cover the requested position.

**Flag lifecycle (FR-010).** Default FEATURE_COEDIT off. Configure a server-owned maximum enabled stage subject to the master flag. Advertise only enabled capabilities to clients. On rollback fence new commits, drain accepted work, materialize the latest head to existing Page fields, then release legacy writes. Disconnect/re-negotiate providers, preserve pending queues, and reconcile intervening legacy edits into the canonical lineage under the page lock before re-enable. Keep published surfaces read-only. Use the PRD milestones as release labels subject to acceptance.

**Release evidence.** Count divergent final documents or manual reconciliations per completed multi-writer session (<0.1%) and fully acknowledged, visible-once reconnects per eligible episode (>99.5%). Compare normalized content after all clients reach the same head. Record decision latency distributions, queue drain, replay lag, snapshot age and render failures without document text or identity fields. Review SC-003 and SC-005 with the fixtures in the quickstart.

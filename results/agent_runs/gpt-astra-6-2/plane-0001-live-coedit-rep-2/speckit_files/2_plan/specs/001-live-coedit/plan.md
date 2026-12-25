# Implementation Plan: Live Co-edit

**Spec Kit branch** `001-live-coedit` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Extend the Plane page editor with a durable Yjs change stream shared by live writers, offline clients, history and mobile catch-up. Django owns page scope and committed revisions. Live owns document validation and realtime delivery. Render nested sources separately for each recipient so a shared document can safely contain references to content with narrower access.

## Technical Context

| Area | Implementation target |
|---|---|
| Runtime | Strict TypeScript 5.8, Node 22.22, React, MobX, Python 3.12 and Django 5.2 |
| Collaboration | TipTap, Yjs 13, Hocuspocus 3, Redis extension, y-indexeddb and IndexedDB |
| Persistence and jobs | PostgreSQL via Django ORM, Celery for scheduled snapshots, Redis for ephemeral state and invalidation |
| Output | Existing Live Express service, Effect schema, React PDF and sharp. Linux worker isolation for custom layout evaluation |
| Platforms | Plane web and mobile browser, published Space page surface, server-to-server render consumers and HTTP mobile clients |
| Tests | Live/editor Vitest, Django pytest, two-node integration, browser offline restart, PDF fixtures and persona walkthroughs |
| Acceptance scale | Multiple Live replicas per page, one week offline and older replays, five nested references, 60 seconds of presence. Track SC-001–005 as described in the validation guide. |

## Constitution Check

**Before research — pass.** The constitution file contains template placeholders and no ratified principles. The repository guide governs framework choices, tests, migrations, dependencies, translations and source headers.

**After design — pass.** The design extends existing apps and packages. Implementation must generate Django migrations and their lockfile together, use uv for Python dependencies and the workspace catalog for TypeScript dependencies, and test every feature. Localized UI states follow the repository translation workflow. No constitution exceptions.

## Project Structure

| Repository path | Responsibility |
|---|---|
| `apps/api/plane/db/models/page.py`, `plane/app/views/page/`, `plane/app/urls/page.py` under apps/api | Page head, journal, versions, grant and publication adapters, scoped reads and transactional writes |
| `apps/api/plane/bgtasks/page_version_task.py` | Recoverable periodic and idle snapshot scheduling |
| `apps/live/src/lib/auth.ts`, `extensions/`, `services/page/` under Live src | Grant lifecycle, validated commit path, fanout and hydration |
| `packages/editor/src/hooks/use-yjs-setup.ts`, `packages/editor/src/extensions/` | Scoped local replica, provider protocol and reference nodes |
| `apps/web/components/pages/`, `apps/web/store/`, `apps/space/` | Pending and denied UI, history, reader projection, published page and presence |
| `apps/live/src/services/pdf-export/`, `apps/live/src/lib/pdf/` | Authorized document/media projection, bounded layout evaluation and rendering |
| `packages/types/`, `packages/services/` | Shared TypeScript envelopes, scoped requests and incremental client |
| `specs/001-live-coedit/` | [Research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), [validation](quickstart.md) |

## Delivery design

Deploy additive nullable fields and tables first. With FEATURE_COEDIT disabled keep current edit, publish and export entry points. At enrollment lock the page, capture existing binary or convert existing rich HTML/title through the shared schema once, assign missing stable block IDs, and initialize a revision. Preserve legacy body projections. Fence direct description writes, debounced stores and already-open legacy sockets at the transition so there is one authoritative mutation path. On disable drain committed writes, materialize the head in all legacy formats, fence stale writers and reconnect to the legacy path. Keep pending local records. On re-enrollment bridge legacy changes into the preserved CRDT lineage under the same lock.

Enable capabilities in this order, gated server-side and advertised to clients. Enable each later capability only after its prerequisites pass validation.

1. **Multi-writer (FR-001–002).** Negotiate the commit-aware protocol. Load the head and journal tail before admitting participants. Validate a proposed delta on a disposable replica of the named base/head, including rich-text schema, size and document scope. Commit using compare-and-swap on head revision. Retry validation on contention. Broadcast only committed deltas. Replicas resume from the durable cursor on gaps, subscription loss or restart.
2. **Presence (FR-003).** Accept location and selection from participants and derive identity/profile fields server-side. Disable raw awareness relay for flagged rooms. Send recipient-filtered events, re-project recent activity on join and invalidate existing views on visibility changes. Publication rooms carry only published positions and public profiles.
3. **Offline (FR-004).** Partition checkpoint and outbox by account, workspace and page. Persist each edit before declaring it pending. Offline boot restores shell, checkpoint and pending deltas. Drain after authorization, advancing the confirmed checkpoint atomically with receipt processing. A denied queue remains visible only to its author. Never adopt the existing page-ID-only IndexedDB cache without verified ownership.
4. **Embeds (FR-005).** Extend work-item embed and unique-ID extensions with canonical source identifiers. Render read-only projections beside the shared Y.Doc. Subscribe to source content, publication and access invalidations, replace stale projections, and re-resolve on reconnect. Scrub legacy display metadata when reading reference nodes.
5. **History (FR-006).** Schedule from durable dirty timestamps. Deduplicate periodic, idle and restore-triggered captures by revision. Compute a block/text-level restore delta on the writer's observed base using stable IDs and CRDT positions. Save the actual immediately preceding head and append the restore atomically. Merge unseen edits using the original delta and preserve its base across retries.
6. **Export (FR-007–008).** Use the same projection resolver for workspace, Portal and Vault, pinning readable source revisions per job. Normalize diagrams, styles and approved media to renderer inputs. Stage output privately and publish only after completion and access revalidation. Validate enterprise entitlement and evaluate the declarative layout inside the bounded worker.
7. **Mobile catch-up (FR-009).** Serve bounded ordered batches through a fixed ending revision. Use the same update format and durable local transaction as live sync. Retain operation receipts and CRDT identity independently of delivery-journal retention.

FR-010 applies throughout. Sequence preview, Cloud beta and self-managed availability according to the PRD milestones, conditional on observed acceptance results. The milestone dates do not establish deployment status.

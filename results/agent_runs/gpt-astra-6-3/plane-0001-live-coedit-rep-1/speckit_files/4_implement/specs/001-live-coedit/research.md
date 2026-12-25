# Phase 0 decisions

## Admission and durability

**Decision** Use the existing Plane identity and page access views behind a Grants adapter. Require authoritative revision checks for cached decisions. Use a dedicated versioned WebSocket path in Live for enabled rooms, sharing the editor schema and Yjs with Hocuspocus.

**Rationale** `apps/live/src/lib/auth.ts` already verifies identity and requires an explicit read_only answer. The ten-second debounce in `apps/live/src/hocuspocus.ts` leaves a recovery gap. A separate ingress lets us validate and commit before fanout and project output separately for each reader.

**Alternatives considered** Ordinary provider sync can upload unconfirmed state. Redis pub/sub alone loses missed messages. Use PostgreSQL as the ordered record and Redis for wakeups.

## Recovery and replacement

**Decision** Keep Yjs identities and deleted structures with GC disabled. Build a restore against the editor's observed frontier, applying a schema-aware diff to that branch and merging its delta into the current head. Preserve matching containers and map concurrent insertions from removed containers to surviving anchors.

**Rationale** A fresh document invalidates offline anchors. Retaining ancestry supports late changes and lost receipts. Test deleted-parent cases before rollout and measure storage growth.

**Alternatives considered** Full binary replacement loses concurrent work. The legacy ten-minute author coalescing and twenty-version cleanup in `apps/api/plane/bgtasks/page_version_task.py` cannot preserve the required timeline.

## Device and audience boundaries

**Decision** Replace document-only IndexedDB keys in `packages/editor/src/hooks/use-yjs-setup.ts` with scoped caches and atomic outboxes. Use the mobile browser client and a portable HTTP contract for external native consumers. Treat Grants, Portal publication and Vault audience rules as integration ports with fixture implementations for tests.

**Rationale** This checkout has web and Space clients and no native app. Workspace access alone cannot establish publication or archive rights.

**Alternatives considered** A global device queue risks cross-account replay. Embedding resolved source text in the shared document makes revocation ineffective.

## Rendering

**Decision** Reuse Live's React PDF and Sharp services with a declarative layout grammar, separate resource-limited evaluator and audience-specific render tree shared with previews.

**Rationale** The existing renderer handles PDF production independently of layout validation. Bound layout work separately from media and rendering.

**Alternatives considered** Browser printing cannot enforce central delivery checks. Executable templates introduce unnecessary data access.

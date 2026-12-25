# Phase 0 decisions

## Commit boundary

**Decision** Use a versioned WebSocket provider on the existing Live service for enabled pages. Reuse Yjs, Tiptap and the server editor schema. Keep Hocuspocus for legacy rooms. Django serializes durable writes. Redis carries revision notifications.

**Rationale** The debounced store in apps/live/src/hocuspocus.ts cannot confirm individual changes. A separate provider lets Live validate before any shared mutation, including initial sync, and filter every outbound frame. Compare a candidate's base position at commit and rebuild on contention.

**Alternatives considered** Post-change validation already exposes invalid state. Redis alone cannot reconstruct missed messages. Replacing documents with HTML loses shared Yjs identities.

## Access and references

**Decision** Bind authoritative Grants decisions to session and page with a revocation barrier. Store opaque reference tokens. Render resolved content separately per recipient.

**Rationale** apps/api/plane/app/views/page/live.py provides an integration point. Grants, Portal and Vault require adapter contracts and test doubles. Require an ordered before-change invalidation handshake from authorities before enabling production. A missing integration denies its dependent operation.

**Alternatives considered** Per-edit Grants calls undermine latency. TTL alone leaves a stale window. Filtering rendered HTML alone leaks source identifiers in binary updates.

## Offline and recovery

**Decision** Extend packages/editor/src/hooks/use-yjs-setup.ts with a durable local outbox and portable storage interface. Use mobile web with cached application shell in this checkout and expose the same protocol for external native clients. Preserve Yjs lineage across snapshots and legacy transitions.

**Rationale** y-indexeddb caches state but cannot prove receipt or separate author-only recovery text. No native app is present. Use the existing PageVersion representations and one snapshot scheduler.

**Alternatives considered** Age cutoffs lose work. Whole-document restore overwrites simultaneous inserts. Use an edit computed against the administrator's observed base instead.

## Delivery

**Decision** Extend Live's React PDF renderer and Sharp image pipeline. Use a declarative style schema evaluated in a resource-limited subprocess. Use proposed initial limits of 1 MiB per update and 100 changes per catch-up response, measured against fixtures before rollout.

**Rationale** Existing PDF components preserve selectable text. Process isolation bounds layout work independently of document rendering. Bounded batches allow short mobile connections.

**Alternatives considered** Browser screenshots flatten text. Executable customer templates and arbitrary renderer URL fetching bypass resource and access controls.

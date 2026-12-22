# Research for Live Co-edit

## Collaboration and storage

**Decision** — Reuse Hocuspocus/Yjs and the project-page service. Add a transactional page update path with per-page ordering, idempotent receipts and post-commit Redis distribution. Bootstrap legacy HTML once under the page lock and keep binary, JSON and HTML projections consistent with the committed head.

**Rationale** — The current Live database extension loads binary or converts HTML and saves through a debounced hook. Provider sync and debounced persistence cannot serve as a durable receipt. Redis fan-out can be repaired by replaying PostgreSQL changes.

**Alternatives considered** — Debounced snapshots alone leave a crash window. Redis-only persistence makes cache availability part of page durability.

## Authorization and presence

**Decision** — Extend Django’s project-page Live access decision with Grants read/write and a revocation fence. Enforce equivalent checks across member and publication surfaces using their contextual principals. Use a revocation signal for immediate session updates and a current permission check at sensitive read, write and delivery boundaries. Fail closed on access lookup failure.

**Rationale** — Existing page access and permission modules establish project scoping. Per-document force-close exists, but a permission change can affect a single principal and leave them with read access. Redis TTLs support awareness across replicas. Only the server supplies identity and counts.

**Alternatives considered** — Join-only authorization leaves active access stale. Forwarding raw client awareness exposes untrusted identity fields to other participants.

## Client persistence and mobile

**Decision** — Extend the existing editor hook with account/workspace/page storage keys and separate confirmed state from pending local updates. Use stable update IDs with durable receipts and Yjs merge semantics. Keep sequence tokens exclusive and page-bound. Expired catch-up retention applies to reads of the log, independently of acceptance of older writes.

**Rationale** — The current IndexedDB hookup keys by document ID and reports provider sync as synced. Both boundaries need strengthening. A protocol and storage adapter support browser-based mobile and give supported native hosts a seam without adding an app to this repository.

**Alternatives considered** — A single persisted Y.Doc gives no explicit pending receipt boundary. Wall-clock cursors can miss edits and collide.

## References and restoration

**Decision** — Use a typed Tiptap reference node with source IDs and stable block IDs. Reuse permission-checked Django lookups for graph projection with path-local cycle detection and reverse source invalidation. Store raw reference nodes in page history. Restore via a server-authored, block- and range-scoped Yjs transaction computed from the locked current head and a selected version.

**Rationale** — Identifiers let source content change independently and support permission rechecks during every render. A body diff preserves shared CRDT identities and lets edits to unaffected portions survive. The existing page version API and task are natural integration points.

**Alternatives considered** — Inlining source content leaks stale projections. Restoring by swapping binary documents discards CRDT ancestry and makes pending updates unsafe.

## PDF and rollout

**Decision** — Extend Live’s existing React PDF renderer and Zod schema. Share the contextual source resolver and use bounded, declarative layout options for entitled workspaces. Resolve approved media in the same rendering context, with bounded requests and redirect checks. Add cumulative rollout flags using the existing application configuration boundary.

**Rationale** — The existing Live PDF controller, effect-based export service and node renderers cover the rendering pipeline. A constrained schema makes a one-second template evaluation budget enforceable and gives invalid layouts a fallback. Cumulative gating permits independent verification while preserving prior phase dependencies.

**Alternatives considered** — Headless browser rendering adds a parallel pipeline. Executable workspace templates require isolation beyond the needs of the specified layout options. Independent feature switches permit unsupported phase combinations.

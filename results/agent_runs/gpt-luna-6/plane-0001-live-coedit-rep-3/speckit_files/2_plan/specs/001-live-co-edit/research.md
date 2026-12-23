# Research: Live Collaborative Editing and Offline Sync

## Repository Findings

- `apps/live` already runs Hocuspocus and Yjs. Its database extension loads a page's binary document, migrates legacy HTML on first load, and writes binary/HTML/JSON through the authenticated Django page-description API (`apps/live/src/extensions/database.ts`, `apps/live/src/services/page/*`). Redis is already part of the live service for multi-instance coordination.
- Each WebSocket connection checks access through Django's primary-database `PageLiveAccessEndpoint`, and Hocuspocus marks guest connections read-only (`apps/live/src/lib/auth.ts`, `apps/api/plane/app/views/page/live.py`). Authorization currently happens at connection time only. A loaded document is shared across clients, so each socket must continue to be checked independently.
- `packages/editor/src/hooks/use-yjs-setup.ts` already attaches `y-indexeddb` to the provider's Y.Doc and reconnects on browser online/focus. The client currently has no explicit recovery workflow for revoked edit access or a persisted local-copy affordance. Tiptap collaborative editing is enabled on `default` and `title` fields; editor history is disabled in favor of Yjs.
- `apps/api/plane/db/models/page.py` contains `Page` and `PageVersion`. Versions store binary, HTML, JSON, author and timestamp. `page_version_task.py` currently coalesces same-author saves over a ten-minute window and caps history at 20 versions. Live persistence must call into a common version-capture policy rather than assuming every edit passes through the standard REST editor flow.
- `PageVersionEndpoint` supports list/detail reads but no restore mutation. It is scoped to active project links and uses `ProjectPagePermission`. Restore must add an edit check, protect against concurrent head changes, and publish the canonical restored document to connected clients.
- The editor has an atomic issue embed (`packages/editor/src/extensions/work-item-embed`) but no page embed. Existing client parsing and PDF output do not fully preserve embed content.
- `apps/live` has an authenticated server PDF endpoint, asset resolution and TipTap-to-PDF rendering. `apps/web/components/pages/modals/export-page-modal.tsx` also builds PDFs client-side from the current editor, which cannot by itself enforce per-source access for embeds or serve Portal/Vault downloads. The server PDF renderer is the appropriate single permission-aware path.
- The checked-out product has `apps/web` and `apps/space`, but no separately named Portal or Vault app directories or obvious Vault archive renderer. Treat published guest rendering as the `apps/space` integration and route any existing/added archive-download caller through the canonical export service; do not assume a new app is needed.
- `.specify/memory/constitution.md` is an untouched template with no active principles or gates. Repository conventions come from the supplied `AGENTS.md` and the existing app/package structure.

## Decisions

### 1. Keep Yjs/Hocuspocus as the collaborative document system

**Decision**: Extend the current Hocuspocus/Yjs document lifecycle and Tiptap integration. Keep page binary as the canonical persisted CRDT representation and existing HTML/JSON fields as derived representations. Continue to use browser IndexedDB for local offline document state.

**Rationale**: This is already the live collaboration protocol in production and Yjs provides idempotent update application and merge semantics for independently edited content. It avoids introducing a second document format or client migration.

**Alternatives considered**: Replace Yjs with a custom operation API or a new CRDT. Rejected because it duplicates the existing system and increases data migration and client compatibility risk.

### 2. Make Django the permission authority and revalidate active sockets

**Decision**: Keep page/view/edit decisions in the existing Django permission layer. Recheck each connected session against the primary database on a bounded interval shorter than 60 seconds (target 30 seconds), downgrade edit to read-only when appropriate, and close a session promptly when page read access is revoked. Publish revocation hints through existing Redis coordination when available, with timed revalidation as the backstop. Remove that connection's awareness state on disconnect.

**Rationale**: Current live auth already calls Django per connection, and existing page permissions include private pages, active project links, members and guest read-only behavior. Timed revalidation satisfies the stated bound even if a permission change does not produce a Redis notification.

**Alternatives considered**: Trust the access result for the full socket lifetime; rejected because it cannot meet FR-006. Use Redis notification only; rejected as the sole mechanism because missed messages could leave a socket authorized beyond the 60-second limit.

### 3. Use ephemeral presence and IndexedDB-backed offline state

**Decision**: Represent live cursor/selection and participant identity in Hocuspocus awareness. Retain only the minimum five-minute late-join activity history in Redis with TTL; do not add a permanent presence table. Persist offline document edits in the current per-page IndexedDB Y.Doc. Show queued, syncing, synced, and access-rejected states in the editor, with a local recovery/copy path when a reconnection cannot write.

**Rationale**: Presence is transient and should expire by design; the browser already persists the CRDT state across restarts. Yjs updates can be applied repeatedly without duplicating committed content, while IndexedDB retains unauthorized queued work locally.

**Alternatives considered**: Store cursor history in PostgreSQL; rejected due to retention, privacy and write-volume concerns. Store unsent operations only in memory; rejected because it fails restart recovery.

### 4. Use opaque Yjs state vectors for mobile catch-up

**Decision**: Treat a Yjs state vector as the opaque catch-up position. An authorized catch-up request sends a base64 state vector; the service loads the latest canonical page document and returns a Yjs update relative to that vector, a fresh state vector, and the page's current version timestamp/identifier. Return a clear full-refresh result when the vector is invalid or required history is unavailable.

**Rationale**: The persisted Yjs document is the current source of truth; Yjs can encode a delta relative to a known state without a second bespoke change-log model. The result can be merged into the mobile Y.Doc.

**Alternatives considered**: Add a new per-keystroke SQL change log or return full page binaries on every request; rejected because they duplicate CRDT history or waste bandwidth. A full refresh remains the explicit fallback when delta calculation cannot be guaranteed.

### 5. Extend existing version snapshots and restore through the live document

**Decision**: Continue using `PageVersion` snapshots and the current list/detail routes. Make periodic/inactivity snapshot capture run at the common live persistence boundary, preserving author and timestamp semantics. Add a restore command that requires current edit access and an expected current-head state vector. If the head changed, return a conflict with current version metadata for review; if it matches, apply the chosen snapshot as a Yjs document replacement/update through the live document and record the displaced current head before applying it.

**Rationale**: It reuses existing history storage and preserves connected clients' view of one shared Hocuspocus document. The head check makes concurrent edits visible instead of silently overwriting work.

**Alternatives considered**: Replace the database binary directly from the API; rejected because connected clients would continue using stale in-memory documents. Restore without a head check; rejected because concurrent edits could be lost without explanation.

### 6. Resolve embeds with the requesting user's access at render time

**Decision**: Store only a typed source reference in the page document. Resolve page and issue source content on demand using the requester's cookie and the existing API authorization. Detect cycles and enforce a maximum depth of five. Convert denied, deleted, cyclic, over-depth and unavailable references to safe placeholders. Use the same resolver for live/read-only view and export render models.

**Rationale**: Source permissions may change after an embed is created. Rechecking at rendering prevents cached or embedded content from leaking when access is removed.

**Alternatives considered**: Copy source content into the containing page; rejected because the copy becomes stale and can disclose protected data after permission changes. Resolve only in the browser; rejected because server exports and guest downloads need the same guarantees.

### 7. Use the server PDF endpoint and allowlisted template data

**Decision**: Extend `apps/live`'s authenticated PDF endpoint and renderer as the canonical PDF generation path. Route web export and Portal/Vault downloads through it. Add a validated template configuration with supported layout and metadata fields only; use a schema/allowlist and never evaluate template code. Return safe placeholders for unavailable media or embeds and continue rendering the rest of the page.

**Rationale**: The live service already fetches page content and images under the requester's cookie and renders PDFs server-side. A single path avoids differences between client UI, guest access and server downloads.

**Alternatives considered**: Keep client-generated PDFs as the canonical path or accept HTML/JS templates; rejected due to weaker requester authorization consistency, missing embedded source resolution, and arbitrary-code risk.

## Resolved Unknowns

All technical unknowns identified from the spec and repository review have a selected direction above. The detailed contracts in `contracts/live-co-edit.md` define payloads and error behavior for new interfaces.

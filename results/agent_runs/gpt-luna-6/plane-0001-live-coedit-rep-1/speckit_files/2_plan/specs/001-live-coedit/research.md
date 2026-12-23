# Research: Live Collaborative Editing & Offline Sync

## Existing repository foundation

- `packages/editor/src/hooks/use-yjs-setup.ts` creates a `HocuspocusProvider`, persists its Y.Doc with `y-indexeddb`, restores cached content before server sync completes, and reconnects on browser online/focus events. `@plane/editor` already depends on `y-indexeddb` and Yjs.
- `apps/live/src/hocuspocus.ts` configures Hocuspocus with Redis and database extensions. The database extension translates the Y.Doc to Plane's binary/HTML/JSON page formats and persists through the page API.
- `apps/live/src/lib/auth.ts` calls the API on every socket connection, including when Hocuspocus already has the document loaded. The API checks access against the primary database and returns a read-only capability for guests. This is the authorization boundary to preserve.
- `apps/live/src/extensions/redis.ts` supplies cross-instance pub/sub and document broadcast; presence should use its transient Redis facilities rather than become durable document content.
- `PageVersion` already stores page binary/HTML/JSON, author and timestamp. Existing background tracking coalesces a same-author edit for up to ten minutes and prunes history to 20 rows. The web service already exposes version list/detail/restore calls, though the API route currently only provides list/detail.
- The live service's PDF path fetches page content through the authenticated API, resolves authorized page assets, and renders with React-PDF in `apps/live/src/services/pdf-export` and `apps/live/src/lib/pdf`. Extend this renderer rather than add another PDF stack.
- Existing API page and issue endpoints enforce per-request permissions. Reuse them for embed sources and export resolution; do not introduce an internal unscoped read path.

## Decisions

### 1. Use Yjs updates as the offline reconciliation unit

**Decision**: Extend the existing Y.Doc + `y-indexeddb` lifecycle. Expose local-pending, server-synced, and access-revoked states in the collaboration context. Reconnect through Hocuspocus so its Yjs sync handshake exchanges missing state. Preserve IndexedDB data when server authorization rejects a reconnect, and offer a local recovery/copy path. Keep no age cutoff while access remains valid.

**Rationale**: The product already has local Yjs persistence and CRDT reconciliation. A second queue or custom merge would duplicate state and risk diverging from editor semantics. Server access is already checked at each socket authentication.

**Alternatives considered**: A bespoke operation queue would need another ordering, persistence, and conflict model. A client-side snapshot merge would lose Yjs's established update semantics.

### 2. Enforce access per connection and per referenced item

**Decision**: Keep Django's live-access endpoint authoritative for each collaboration socket. Grant read-only/editor capability from that result, and verify current permissions again when submitting offline updates or restoring versions. Resolve each embedded page/issue using the viewer's own API access. Return a non-disclosing unavailable state for forbidden, deleted, cyclic, or over-depth sources.

**Rationale**: Hocuspocus serves later clients from an already-loaded document, so document load authorization is not sufficient. Existing source comments and implementation explicitly require per-connection checks. Source item authorization cannot be inherited from the containing page.

**Alternatives considered**: Trusting the first document loader can leak content to later unauthorized participants. Resolving embeds with service credentials would bypass viewer permissions.

### 3. Keep presence transient and privacy-filtered

**Decision**: Use Hocuspocus/Yjs awareness for live participant state and Redis TTL-backed events for the at-most-60-second recent-activity summary. Presence payloads contain only a participant identifier, display name, avatar where allowed, and current section/cursor/selection. Guest projections omit email and other non-public details.

**Rationale**: Presence is ephemeral and should not become part of page snapshots or version history. Redis already coordinates live instances; TTL naturally enforces expiry.

**Alternatives considered**: Persisting awareness in the page document would create stale participant state and pollute versions. An in-process-only list would be inconsistent across live service replicas.

### 4. Reuse PageVersion; adjust collaborative snapshot and retention behavior

**Decision**: Extend existing version creation so snapshots are based on committed collaborative document state and include restore events. Retain versions for the specified 90-day default using timestamp-based cleanup, replacing the current 20-row cap. Restore through the active Y.Doc lifecycle as a new collaborative update and record the restored result as a new version. Serialize restore against document persistence and preserve edits that arrive concurrently; if semantic reconciliation cannot preserve an edit, surface it as recoverable content rather than silently drop it.

**Rationale**: Existing `PageVersion` and UI service already model recoverable page snapshots. Versioning every keystroke would be costly; existing debounced tracking provides a natural snapshot trigger to adapt. Updating the live document through its normal persistence path prevents stale SQL content from racing the in-memory Y.Doc.

**Alternatives considered**: A separate history store would duplicate page version APIs and data. Directly replacing the database binary during restore can race the live document and erase connected edits.

### 5. Extend the existing PDF renderer with constrained layout data

**Decision**: Extend `apps/live`'s existing React-PDF pipeline. Store organization layouts as validated declarative data with an allowlist of supported cover/header/footer/section styles and title/date/author fields. Invalid or missing layouts fall back to the default. Resolve embeds and media with the export requester's permissions; render placeholders for unavailable content.

**Rationale**: The existing renderer already converts Plane's editor representation and handles image failures without failing the entire PDF. A declarative allowlist avoids executing organization-supplied markup or code.

**Alternatives considered**: A second renderer would diverge from existing document output. Arbitrary HTML/CSS templates would expand the security and compatibility surface unnecessarily.

### 6. Treat catch-up as a deliberate full Yjs synchronization

**Decision**: Offer a user-visible “sync now” action that re-establishes the existing authenticated Hocuspocus connection and runs the Yjs state-vector handshake. This works for intermittent connections without creating a timestamp-based update log or imposing an age limit. Persist pending local state until acknowledgement.

**Rationale**: Yjs state-vector exchange already determines which updates are missing on either side. Timestamp cursors are not a safe substitute for CRDT state and can skip updates when devices have clock skew.

**Alternatives considered**: A separate change-feed API would require a durable update log and cursor retention policy not present in the current service.

### 7. Use the named rollout flag as a server-enforced feature gate

**Decision**: Gate collaboration entry points and server access with `FEATURE_COEDIT`; client visibility mirrors the server-provided gate. Ship functionality in the spec's sequence: live editing/awareness, offline sync, embeds, history, export, then mobile catch-up integration.

**Rationale**: The spec explicitly names this flag and rollout order. Repository search found no existing `FEATURE_COEDIT` implementation, so the flag must be consistently wired through API, live service, and web bootstrap rather than assumed to exist.

**Alternatives considered**: Client-only gating can be bypassed and is insufficient for access control. Introducing a separate flag per surface would make rollout state inconsistent.

## Assumptions resolved for planning

- “Extended offline” means no time-based replay expiry; access is re-evaluated when reconnecting and replaying.
- The 90-day history retention is timestamp-based and is not overridden by the current row-count cap.
- “Published-page guest” export/presence uses an authenticated guest session allowed by Plane's existing project/page visibility rules. Anonymous public access must continue to use the existing public-page mechanism and must not receive a collaboration socket unless that mechanism can securely establish a bounded read-only identity.
- The initial engineering latency target is p95 below one second for same-region live propagation; rollout measurements will confirm or revise this target. The spec's success criteria remain the release acceptance criteria.
- No `apps/mobile` project exists in this checkout. Mobile catch-up is a later client integration against the same Yjs contract, not a new mobile project in this plan.

## Repository paths reviewed

`packages/editor/src/hooks/use-yjs-setup.ts`, `packages/editor/src/contexts/collaboration-context.tsx`, `packages/editor/src/hooks/use-collaborative-editor.ts`, `apps/live/src/hocuspocus.ts`, `apps/live/src/lib/auth.ts`, `apps/live/src/extensions/database.ts`, `apps/live/src/extensions/redis.ts`, `apps/live/src/services/page/core.service.ts`, `apps/live/src/services/pdf-export/pdf-export.service.ts`, `apps/api/plane/app/views/page/live.py`, `apps/api/plane/app/views/page/version.py`, `apps/api/plane/app/urls/page.py`, `apps/api/plane/db/models/page.py`, `apps/api/plane/bgtasks/page_version_task.py`, and `apps/web/services/page/project-page-version.service.ts`.

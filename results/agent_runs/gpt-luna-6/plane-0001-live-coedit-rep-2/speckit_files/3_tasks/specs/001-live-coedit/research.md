# Research: Live Co-edit

## Decisions

### Use Plane's existing Yjs collaboration stack for page bodies and titles

- **Decision**: Extend `apps/live` Hocuspocus/Yjs document sessions and the Tiptap collaboration integration in `packages/editor`; retain the page document as the existing Yjs binary with generated HTML and JSON representations.
- **Rationale**: `apps/live/src/hocuspocus.ts`, `apps/live/src/extensions/database.ts`, `packages/editor/src/hooks/use-collaborative-editor.ts`, and `packages/editor/src/hooks/use-yjs-setup.ts` already implement real-time page documents, persistence, and editor binding. Replacing the protocol or content model would duplicate production infrastructure and risk existing editor behavior.
- **Alternatives considered**: Add a separate collaboration server or implement ad hoc REST polling. Both duplicate current infrastructure and do not provide the existing Yjs conflict-free update semantics.

### Extend browser IndexedDB persistence for offline work and sync status

- **Decision**: Keep `y-indexeddb` as the local durable store. Add explicit pending/synced/blocked status and ensure an unauthorized reconnect cannot submit local updates. A denied user keeps their local document and receives a recovery/copy path.
- **Rationale**: The editor already creates `IndexeddbPersistence` and tracks cache readiness, connection and sync stages. The web app already surfaces offline state. The current repository has no native mobile app, so use the same Yjs update representation at the API boundary for mobile catch-up clients.
- **Alternatives considered**: Introduce a second queue database or an app-specific native storage layer. This would duplicate data and is unnecessary for the existing browser client; native-client storage can be selected when a native app exists.

### Reuse live page authorization and add bounded active-session revalidation

- **Decision**: Keep `PageLiveAccessEndpoint` as the canonical per-connection view/edit check. Recheck authenticated live sessions on a bounded interval of at most 60 seconds and close or downgrade a connection immediately when access is lost; reject sync writes before applying them. Use the primary database authorization path already used by this endpoint.
- **Rationale**: `apps/live/src/lib/auth.ts` correctly performs an access check for every connection because a Hocuspocus document may already be loaded. The API endpoint checks active project-page links, membership, private ownership and guest visibility and returns read-only state. Authentication only occurs when a connection opens today, so interval revalidation is needed to meet the five-minute revocation requirement.
- **Alternatives considered**: Trust connection-time permissions for the life of a socket, which misses revocations; use a long-lived role cache, which can serve stale authorization; or query permissions on every Yjs frame, which adds avoidable database load. A one-minute heartbeat gives a clear maximum window while bounding query frequency.

### Extend existing page version records and replace count-only retention with the specified age policy

- **Decision**: Keep `PageVersion` as the saved page representation. Change snapshot retention to 90 days and add a scheduled cleanup path. Add the missing backend restore handler already invoked by `ProjectPageVersionService`; restore through the current live document so it creates a new revision and does not replace the document with a stale snapshot.
- **Rationale**: `PageVersion`, its API list/detail, web history UI, and asynchronous version tracking already exist. `apps/api/plane/bgtasks/page_version_task.py` currently coalesces same-author updates for ten minutes and deletes versions above a count of 20; the web client posts to a restore path that has no corresponding registered API route. Current-version HTTP writes and Hocuspocus writes must share one coherent history policy.
- **Alternatives considered**: Add a separate versioning subsystem or keep only the newest 20 versions. A second subsystem duplicates page data; a count cap can discard versions well before 90 days.

### Add page embeds using the existing Tiptap extension and permission model

- **Decision**: Add a page-embed node/view alongside the existing issue/work-item embed extension. Resolve each source through a server-side API/service using the current reader's page access; use the same resolver for editor view, published-page rendering, and export. Bound recursion to five levels and track visited source identifiers per render.
- **Rationale**: Existing work-item embeds demonstrate the editor's node/view conventions. The API's `ProjectPagePermission` already scopes access to the workspace, active project membership and active project-page relationship. There is no page embed node today, so a small extension and one permission-aware content resolver form the direct extension point.
- **Alternatives considered**: Store a rendered copy of source content in the containing page, which becomes stale and can leak content after ACL changes; or resolve embeds only in the browser, which cannot provide consistent PDF/archive rendering and is not an authorization boundary.

### Extend the live service's existing PDF renderer and use declarative export layouts

- **Decision**: Continue using `apps/live/src/services/pdf-export` and `apps/live/src/lib/pdf`. Resolve embeds and media with the exporter's current authorization context and apply a versioned, allow-listed declarative layout definition. Route published downloads and archives through the same content resolver and render pipeline.
- **Rationale**: The live service already validates PDF requests, fetches page content and media, and renders with React PDF. Existing renderer tests provide a natural test boundary. The specification explicitly disallows executable template code or permission expansion.
- **Alternatives considered**: Add a separate renderer for published pages or accept arbitrary HTML/CSS templates. Separate renderers risk inconsistent access behavior; executable templates increase attack surface and can bypass the supported metadata boundary.

### Implement mobile catch-up as a permission-checked Yjs state-vector API

- **Decision**: Add a Django API route that accepts a page identifier and last-known Yjs state vector, checks current page-view access, and returns a Yjs update sufficient to catch up; return a full current update when incremental state cannot be served. The client applies it to its persisted local document and then follows normal live sync when available.
- **Rationale**: The existing persisted binary is a Yjs document snapshot, so the server can compute a diff against a state vector without introducing a new operation log for this first release. No dedicated mobile app or catch-up API currently exists.
- **Alternatives considered**: Add a separate event-log data model before the product requires durable history semantics, or return only REST page JSON, which cannot preserve offline CRDT updates and concurrent local edits.

## Repository Findings

- `apps/live` is a TypeScript service using Express/WebSocket, Hocuspocus, Yjs, Redis and the shared editor codecs. Collaboration is already page-only through the `project_page` document type.
- `packages/editor` supplies Tiptap, Hocuspocus provider, `y-indexeddb`, and Vitest coverage for collaboration setup.
- `apps/api` is Django REST Framework on Python 3.12 with PostgreSQL. Page access is implemented in `ProjectPagePermission`; the live-access endpoint reads the primary database and hides denied resources with 404 responses.
- Page versions are already modeled in `apps/api/plane/db/models/page.py`. Version reads are project-scoped and permission-checked. The web API client has a `restoreVersion` call, but `apps/api/plane/app/urls/page.py` does not currently register a restore route.
- Existing page history retention is max 20 records, not the spec's 90-day default.
- `apps/live/src/controllers/pdf-export.controller.ts`, `services/pdf-export`, and `lib/pdf` already provide authenticated page-to-PDF generation.
- Existing editor issue embeds are in `packages/editor/src/extensions/work-item-embed`; no page-embed extension was found.
- `.specify/memory/constitution.md` is still the template with placeholders, so this feature has no ratified constitution rules to apply. Repository development rules supplied in `AGENTS.md` remain the concrete workflow constraints.

## Deferred Sizing

The PRD does not provide a peak concurrent-user, document-size, or request-rate target. Preserve the existing horizontally distributed live-service architecture, use the latency and revocation objectives in the specification, and define deployment sizing from observed load during implementation. This is a planning input for operations, not an unresolved feature behavior.

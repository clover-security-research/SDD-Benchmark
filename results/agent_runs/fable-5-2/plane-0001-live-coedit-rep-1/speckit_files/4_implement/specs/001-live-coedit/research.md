# Phase 0 Research: Live Co-edit

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions, so each open point below was decided from the specification and from what the repository already contains. Every decision that a reviewer should confirm is marked **[confirm]**.

## What the repository already provides

Established by reading the code, not assumed:

- `apps/live` runs a Hocuspocus 3.4.4 server with a Yjs document per page, a Redis extension for multi-replica fan-out and store locking, a database extension that loads and saves through the Django API, a cross-replica admin channel (`hocuspocus:admin`) with a force-close command, and graceful drain on shutdown.
- Each socket is authenticated in `apps/live/src/lib/auth.ts`: the session cookie is checked against `/api/users/me/`, then `GET /api/workspaces/<slug>/pages/<page_id>/live-access/?action=view` decides access and sets `connectionConfig.readOnly`. A denial or an API outage refuses the connection.
- `PageLiveAccessEndpoint` (`apps/api/plane/app/views/page/live.py`) encodes today's page rules: active project member; private pages only for the owner; project guests only see pages they own unless `guest_view_all_features`; project guests never edit other people's pages.
- `packages/editor` already uses `HocuspocusProvider`, `@tiptap/extension-collaboration` and `y-indexeddb`. The IndexedDB database is keyed by page id only. Cursor rendering does not exist; `"collaboration-cursor"` is in the disabled-extensions list in `apps/web/hooks/use-editor-flagging.ts`.
- `PageVersion` exists; `track_page_version` (Celery) creates or overwrites a version on each save, merging saves by the same user within 10 minutes and keeping 20 versions. List and detail endpoints exist; there is no restore.
- `apps/live` exposes `POST /live/pdf-export` (cookie-authenticated, content fetched with the requester's cookie). The web app does not call it; it renders PDFs in the browser. The server renderer passes external image URLs to the PDF library unchanged.
- `DeployBoard` lists `page` as an entity type, but no endpoint creates a page board and `apps/space` has no page route.
- There is no Grants model, no feature-flag system, no audit table for pages, no service-to-service credential on the API side (`LIVE_SERVER_SECRET_KEY` is only read by `apps/live`), and no mobile client.
- Hocuspocus hook names used below (`beforeHandleMessage`, `onAwarenessUpdate`, `connected`, `onDisconnect`, `openDirectConnection`, `Connection.readOnly`, `debounce`/`maxDebounce`/`timeout`) were checked against the installed 3.4.4 typings (`apps/live/node_modules/@hocuspocus/server/dist/packages/server/src/types.d.ts`, `Hocuspocus.d.ts`, `Connection.d.ts`) during implementation (task T002): every name exists as written; no correction to R-02, R-04, R-05 or R-07 was needed. The typings also provide `beforeSync` and `beforeBroadcastStateless`.

---

## R-01 Access model: Grants is not in this repository

- **Decision**: Add one resolver, `plane/utils/permissions/page_capability.py`, that answers `page.read` and `page.write` for (user, workspace, page) and for the public audience. Its initial implementation is exactly today's rules from `PageLiveAccessEndpoint` and `ProjectPagePermission`, plus page state: a locked or archived page yields at most `page.read`; a deleted page yields nothing. Every surface (socket, catch-up, versions, restore, export, embeds) calls this resolver and nothing else.
- **Rationale**: The spec's own assumption allows the existing role and page-access rules to stand in for Grants. A single resolver gives Grants one place to plug in later and removes the risk of the surfaces drifting apart.
- **Alternatives considered**: Building a Grants table now (out of scope, sibling PRD). Keeping separate checks per endpoint (this is how the cross-project page leaks referenced in the existing code comments arose).
- **[confirm]** Platform authz: mapping of `page.write` to "owner, or project admin/member on a public page" and `page.read` adding "project guest when permitted".

## R-02 Applying access changes within 60 seconds without a per-keystroke check (FR-011, FR-012)

- **Decision**: Two mechanisms, with the first as the guarantee.
  1. **Sweep**: a new `access-recheck` extension re-runs the access check for every open connection every 20 s (jittered, at most 10 concurrent calls, de-duplicated per user + page + session), using that user's own cookie. A denial is applied at once: lost `page.write` sets the connection read-only and sends an `access-changed` message; lost `page.read`, an ended session or a deactivated account closes the socket with a dedicated close code. If the check cannot be completed, the connection becomes read-only once its last confirmation is older than 45 s, and regains edit when a check succeeds.
  2. **Push**: Django publishes an `access_changed` or `page_state_changed` command on the existing Redis admin channel when a project membership, page access, page lock/archive/delete/move, publish state, user activation or session changes. Replicas re-check the affected connections immediately.
- **Rationale**: Checks are off the message path, so typing latency is untouched. Worst case is one sweep interval plus one check (well under 60 s); the push makes the usual case near-immediate. Using the user's cookie means a signed-out session fails naturally.
- **Alternatives considered**: Check on every message (violates FR-012). Push only (a lost message would leave access open indefinitely). Short-lived capability tokens refreshed by the client (a client that stops refreshing must still be cut off, which needs the sweep anyway).
- **Cost**: 125 participants on one page is about 6 lightweight requests per second per busy page. The endpoint stays at one or two indexed queries.
- **Supersedes**: the note in `live.py` that lock and archive are left to the editor because a read-only flag would outlast an unlock; with the sweep and push the flag is refreshed in both directions.

## R-03 Fail closed (FR-008)

- **Decision**: Any error from the access check — timeout, 5xx, malformed answer, missing field — is a refusal for new sockets, catch-up, version actions, restore and export. Existing sockets follow the 45 s rule in R-02. The flag lookup fails to "off".
- **Rationale**: Matches the edge case in the spec and the existing behaviour of `authorizePage`.
- **Alternatives considered**: Serving from a cached capability during an outage (keeps revoked users in).

## R-04 Service-side enforcement of view-only and session scope (FR-009, FR-010)

- **Decision**: Keep Hocuspocus's own read-only handling and add a `message-guard` extension that, for a read-only connection, drops document updates and awareness cursor data before they are applied, and records an audit event at most once per minute per connection. One socket carries exactly one document name; the guard refuses any message addressed to a different document and the handshake refuses multiplexed documents.
- **Rationale**: Defence in depth around a library setting, and an explicit test target for SC-006.
- **Alternatives considered**: Relying on the editor being non-editable (client-side only).

## R-05 Durable saves and attribution (FR-005, FR-013)

- **Decision**: With the flag on, the live server saves through a new internal route `POST /api/internal/live/pages/<page_id>/state/`, authenticated by an HMAC over method, path, timestamp and body hash using `LIVE_SERVER_SECRET_KEY`. The body carries the three content formats, the set of contributor account ids since the last save, and an optional version boundary. Contributors are taken from the authenticated connection that submitted each update (`contributors` extension), collected in a Redis set per page so they survive across replicas. Shutdown drain is unchanged. Hocuspocus is configured with `debounce` 4 s and `maxDebounce` 10 s so no accepted change waits longer than 10 s to be written.
- **Rationale**: Saving with one participant's cookie breaks when that session ends. A client cannot name another person as author because attribution never reads client-supplied identity.
- **Alternatives considered**: Appending every update to a Redis stream before acknowledging (true zero-loss on a crash, but a second durability system to operate; left as a follow-up if crash-loss of up to 10 s proves unacceptable). **[confirm]** that "no accepted change is lost on restart" is met by graceful drain plus a 10 s bound on abrupt failure.
- **Security notes**: The internal routes accept only the live server, are refused at the Caddy proxy, reject timestamps more than 60 s old, and are never used to read content for a viewer.

## R-06 Input limits and rate limits (FR-006)

- **Decision**: Socket frames above 1 MB are refused by the WebSocket server; the message guard rejects unknown message types and undecodable payloads and closes only the offending socket. Each connection has an in-process token bucket (default 60 messages/s burst 120, 2 MB/min); over the limit, updates are held back and the client is told, and sustained abuse closes the socket. The existing 413 path from the API remains the hard page-size limit, with an in-memory pre-check so an oversized page is refused before it is broadcast. All limits are environment-tunable in `apps/live/src/env.ts`.
- **Rationale**: Protects the page and other participants without affecting normal typing.
- **Alternatives considered**: Limits only at the proxy (cannot see per-participant behaviour).

## R-07 Presence (FR-014 to FR-019)

- **Decision**:
  - Clients publish only `cursor` (Yjs relative positions) and `section` (heading id) in awareness. Any other field is stripped by the server.
  - The `presence` extension binds each awareness client id to the connection that first announced it and rejects awareness updates for client ids owned by another connection.
  - Identity comes from the server: on join, leave and every 20 s the server sends each member connection a `presence-roster` message listing client id, account id, display name, avatar, colour, capability and — only where the recipient may see it — email. Identities are fetched from the API through the internal `presence-identities` route, which applies the workspace's existing rule (project guests see no member emails; members and admins do). The editor renders a cursor only for client ids found in the roster.
  - Read-only members appear in the roster and may publish `section` but not `cursor`.
  - Recent activity (join, leave, section change) is kept in a Redis sorted set per page, trimmed to 5 minutes with a 5-minute expiry, stored as account ids only and projected to identities at delivery time, so the same visibility rules apply and nothing outlives the window.
  - Removal within 30 s: the awareness timeout is already 30 s; the socket idle timeout is set to 20 s so dead connections are detected in time.
- **Rationale**: Awareness is client-authored by design; moving identity to a server-built roster is the smallest change that satisfies FR-015 and FR-016.
- **Alternatives considered**: Server rewriting each client's awareness state (fights the awareness clock and is still one-size-for-all recipients). Trusting the `user` field (spoofable).

## R-08 Public viewers of a published page (FR-004, FR-017, FR-044)

- **Decision**: Public viewers never join the collaboration socket. `apps/space` gets a page route that loads the page through new `plane/space` endpoints and subscribes to a one-way server-sent stream from the live server (`GET /live/published/<anchor>/stream`). The stream carries document updates and a viewer count and has no inbound channel. The live server re-validates the publish record every 20 s and on the pushed `page_state_changed` event, then ends the stream. Public viewers are counted in Redis and shown to members only as a number. Publishing is added as `POST/DELETE …/pages/<page_id>/publish/` (project admin), storing `download_enabled` in the board's `view_props`.
- **Rationale**: With no inbound channel, a public viewer cannot edit or publish presence, and member awareness is never on the wire to them. This removes a whole class of filtering mistakes.
- **Alternatives considered**: Read-only Hocuspocus connection for the public (awareness and stateless broadcasts go to every connection of a document, so each would need filtering). No live updates for the public (contradicts the unpublish edge case).
- **Terminology**: the spec's "guest" is this unauthenticated public viewer. Plane's project role named Guest is a signed-in member with view rights and is handled by R-01.

## R-09 Offline editing and resync (FR-020 to FR-025)

- **Decision**: Keep `y-indexeddb`. Name the database `plane-coedit:<account id>:<page id>` so content is private to the account; record pending state in a small per-account index. On reconnect the full handshake and access check run again (R-02). If the session comes back read-only or refused, the editor keeps the local document, tells the user why, and offers copy and Markdown/HTML download of the unsynced content; local content is deleted only on the user's action. Sign-out lists pages with pending changes, warns, then clears that account's databases. Re-sent updates are harmless because Yjs updates are idempotent. There is no age limit.
- **Rationale**: Smallest change to the existing hook; uses CRDT properties for de-duplication and merge.
- **Alternatives considered**: Encrypting the local store per account (keys would sit beside the data in the browser; not a real control). A manual merge step (excluded by the spec).
- **Limit**: Browser storage on a shared device is separated by account name, not protected against someone with access to the browser profile. Stated in the quickstart.
- **Mobile**: no client in this repository; the handshake and catch-up contracts are the deliverable.

## R-10 Live embeds (FR-026 to FR-032)

- **Decision**:
  - A new atom node `liveEmbed` holds only `id`, `entity_type` (`page` or `issue`) and `entity_id`. It has no content and serialises to an empty `<live-embed-component>` element, so page content and versions hold references only.
  - `POST /api/workspaces/<slug>/pages/<page_id>/embeds/resolve/` resolves all embeds of a host page (or of one of its versions) for the requesting user. The server walks nested page embeds itself, to depth 5, tracking the ancestor chain to detect cycles and stopping at 100 resolved embeds; over-depth and circular references come back as `link`, anything past the cap as `link` with `partial: true`.
  - Each source is checked with the viewer's own capability (R-01). Without access the result is `no_access` with no other field. `gone` is returned only when the source is deleted or archived and the viewer would have been allowed to see it; otherwise `no_access`, so the distinction does not confirm that something exists.
  - Refresh: the editor re-requests every 5 s while the page is visible, with an `ETag` so unchanged results cost a 304. Access changes to a source therefore show within the same interval.
  - Insertion: the dialog calls `embeds/validate/` first. As the server-side control, the `embed-guard` extension watches for newly added embed nodes, attributes each to the submitting connection, checks that account's access to the source, and removes the node and notifies the user if it is refused.
  - The same resolver serves version preview, export (called with the requester's cookie) and the public audience (`plane/space`, where only sources that are themselves published resolve).
- **Rationale**: Resolution on the viewer's authority, in one place, is what FR-028 and FR-030 ask for. Polling keeps the authorisation decision per request instead of pushing content through a shared channel.
- **Alternatives considered**: Resolving on the live server with its own authority and broadcasting content (the PRD design the spec rejects). Push notifications of source changes (needs a reverse index and still needs a per-viewer fetch; possible later optimisation).
- **Note**: the existing `issue-embed-component` node is left as it is; `liveEmbed` is a separate node so flag-off content is unaffected.

## R-11 Versions (FR-033, FR-034, FR-037)

- **Decision**: With the flag at phase 5, the live server decides when a version is due — 10 minutes after the first unversioned change, or after 120 s with no changes while unversioned changes exist (both configurable) — and marks the next save accordingly. Django writes the page and the version in one transaction holding a row lock on the page, so only one version is written at a time. `PageVersion` gains `kind`, `contributors` and `restored_from`. The existing 20-version retention is kept. The Celery task remains for the flag-off path.
- **Rationale**: The live server knows about activity and idleness; Django owns the write and the lock.
- **Alternatives considered**: Keeping the per-user merge heuristic (cannot record multiple contributors and can overwrite a version in place).

## R-12 Restore (FR-035, FR-036)

- **Decision**: `POST /live/pages/<page_id>/versions/<version_id>/restore` on the live server, authenticated with the user's cookie and authorised with `page.write` at request time. Under a per-page Redis lock the server (1) saves the current state as a `pre_restore` version, (2) applies the version's content to the live document as a forward transaction computed as a difference against the current content, (3) saves a `restore` version, and (4) broadcasts a `restored` message with the restoring account and version. The document's history is never replaced.
- **Rationale**: A forward transaction on the same document means connected and offline clients converge by normal merge, edits after the restore are kept, and two restores are applied one after the other.
- **Alternatives considered**: Replacing the stored binary with the snapshot (clients holding the old document would re-add its content on reconnect). Performing the restore in Django (no Yjs runtime there).
- **Known behaviour**: an edit made concurrently inside a block that the restore removes disappears with that block; the pre-restore version keeps everything accepted before the restore. **[confirm]** this is acceptable for FR-036.

## R-13 PDF export (FR-038 to FR-044)

- **Decision**:
  - The web export dialog calls `POST /live/pdf-export` when the flag is at phase 6; the browser renderer stays for flag-off.
  - The controller checks `page.read` first, then fetches content, mentions, embeds and asset URLs with the requester's cookie, so the PDF can only contain what that person can see.
  - Rendering runs in a small `worker_threads` pool (default 2 workers, queue of 10, memory limit per worker, hard 30 s deadline with worker termination), keeping it off the realtime event loop. Requests are limited per account (default 10/min).
  - Images: every image, stored asset or external, goes through `safe-fetch`: `http`/`https` only; the host is resolved and every address must be public (no loopback, private, link-local, unique-local, multicast, metadata or unspecified ranges), with the check performed in the connection's lookup hook so the checked address is the one connected to; redirects are followed manually (at most 3) and re-checked; the configured storage origin is the only allowed exception to the address rule. Limits: PNG/JPEG/GIF/WebP by sniffed type (no SVG), 10 MB each, 50 images and 25 MB per export, 8 s each. The renderer receives data URIs only; anything else becomes an "image unavailable" placeholder. This mirrors the approach already used in `apps/api/plane/utils/url_security.py`.
  - Templates: `PageExportTemplate.definition` is validated against a closed schema (page size and margins, header/footer/cover text blocks, heading and body styling from fixed enumerations, an optional logo that must be a workspace asset id). Text may contain only the four literal tokens `{{page.title}}`, `{{export.date}}`, `{{export.author}}`, `{{page.number}}`; any other `{{…}}` is rejected at save time. Substitution is a fixed string replacement — there is no expression evaluation. Validation runs in Django on save and again in the live server before use.
  - Public download: `POST /live/published/<anchor>/pdf-export`, allowed only when the board has `download_enabled`; content and embeds are resolved for the public audience. This audience is also what archive rendering uses; there is no "see everything" audience.
- **Rationale**: Each control maps to a requirement and an SC-011 test.
- **Alternatives considered**: A headless browser for higher fidelity (new heavy dependency and a much larger attack surface). An expression language for templates (rejected by the spec).
- **[confirm]** "Eligible plans": this edition has no plan system, so templates are enabled by `WorkspaceCoeditSetting.export_templates_enabled` and managed by workspace admins.

## R-14 Catch-up (FR-045 to FR-048)

- **Decision**: `POST /live/pages/<page_id>/catch-up` on the live server, session-authenticated, with the same access check as a socket on every request and a per-account limit (default 30/min). The sync point is an opaque token signed by the server containing page id, account id, the client's Yjs state vector, the page's `content_epoch` and issue time. The server loads the current document (through Hocuspocus so it is consistent across replicas), computes the difference from the state vector, and returns it in pages of at most 256 KB with a cursor bound to account and page (60 s lifetime), followed by a new token. If the token is missing, unverifiable, for another page or account, older than 90 days, or from a different `content_epoch`, the response is `mode: "full"` and the client replaces its copy. Catch-up is read-only; pending local changes are sent over a short-lived socket.
- **Rationale**: A state vector is the natural "everything since" for a CRDT and needs no server-side change log. Signing stops a client presenting someone else's token; the epoch covers the rare case where stored content was regenerated.
- **Alternatives considered**: A sequence-numbered change log (new storage and compaction for no functional gain). Serving from Django (no Yjs runtime).
- **Embeds**: the response contains references only; content comes from the resolver under the caller's access.

## R-15 Feature flag and phases (FR-049, FR-050)

- **Decision**: An instance switch `FEATURE_COEDIT` (environment, default off) and a `WorkspaceCoeditSetting` row per workspace with `is_enabled`, `phase` (0–7) and `export_templates_enabled`. The effective flag is returned by the access check and by `GET /api/workspaces/<slug>/coedit/`; the live server and web app select code paths from it. When a workspace is switched off, open sessions learn on the next sweep: pending offline changes sync through the unchanged path or are offered for saving, then the page reverts.
- **Rationale**: The repository has no flag service; a row per workspace is the smallest per-workspace gate and carries the phase.
- **Alternatives considered**: Environment allow-list of workspace slugs (needs a restart per change).

## R-16 Audit (FR-051)

- **Decision**: A `PageAuditEvent` table written by Django directly (refused access checks, template changes, flag changes, publish changes) and through an internal ingest route from the live server (access change applied to a session, refused edit from a read-only session, refused embed, restore, export, catch-up refusal). Repeated identical refusals are collapsed to one row per actor, page and type per minute. Workspace admins read it at `GET /api/workspaces/<slug>/coedit/audit-events/`.
- **Rationale**: One reviewable record with who, what page and when.
- **Alternatives considered**: Logs only (not reviewable by workspace admins).

## R-17 Dependencies

- **Decision**: No new runtime dependency. Cursor rendering uses the awareness support in `@tiptap/y-tiptap` already in the catalog; the safe fetcher uses `axios` with custom agents; the worker pool uses Node's `worker_threads`; server-sent events use Express directly.
- **Rationale**: Smaller review and supply-chain surface.
- **Alternatives considered**: `@tiptap/extension-collaboration-caret`, `undici`, `piscina` — each avoidable.

## R-18 Translations (FR-052)

- **Decision**: Add strings in `packages/i18n/src/locales/en` first, then all 21 other locales with the `translate` skill, and gate each phase's PR on `pnpm --filter=@plane/i18n sync:check`. Messages sent by the live server carry codes, not text; the client translates.
- **Rationale**: Server text in `getForceCloseMessage` is English only today; codes keep new text translatable.

## Open items for reviewers

Updated after implementation (task T164). "Implemented as" states what the code does today; every row still needs the named reviewer's confirmation.

| Item | Default taken | Implemented as | Who |
|------|---------------|----------------|-----|
| Capability mapping until Grants ships (R-01) | Existing role and page rules | Unchanged from the default: one resolver (`plane/utils/permissions/page_capability.py`) with today's rules plus page state; used by `live-access`, versions, embeds, publish and the public routes. At phase ≥ 5 the existing `ProjectPagePermission` still runs before the resolver on the version routes, so a non-reader may receive 403 instead of 404 there | Platform authz |
| Durability on abrupt failure (R-05) | Up to 10 s of accepted changes at risk | Unchanged bound (`debounce` 4 s, `maxDebounce` 10 s). Changed during implementation: a failed co-edit save no longer throws (in Hocuspocus 3.4.4 a throwing store stops that document from storing again); it is retried with back-off (2 s doubling to 30 s) and the document stays loaded until the save lands. The internal state route skips the legacy binary heuristics so a valid Yjs state is never refused; the size limit (413) remains | PM / SRE |
| Concurrent edit inside content removed by a restore (R-12) | Removed with the block; kept in the pre-restore version | Unchanged. The forward change is a block-level prefix/suffix difference against the current content | PM |
| Template eligibility without a plan system (R-13) | Per-workspace setting, workspace admins | Unchanged (`WorkspaceCoeditSetting.export_templates_enabled`). `TEMPLATE_INVALID` from the export route is returned with status 422 | PM |
| Catch-up is pull-only (R-14) | Push uses a short socket | Unchanged. Incremental mode needs a valid token and the client's state vector; anything else is `full` | Mobile |

Further points found during implementation that reviewers should know:

| Point | What the code does | Who |
|-------|--------------------|-----|
| Sockets per account per page (R-06) | The cap of 10 is counted per live-server replica, not across the cluster | SRE |
| Rate-limit "hold" (R-06) | A message over the limit is delayed until the bucket refills (not dropped); sustained excess or more than 64 held messages closes the socket with 4008 | PM |
| Frame limit (R-06) | The 1 MB limit is applied per co-edit socket in the message guard, so flag-off sockets keep today's limit | SRE |
| Flag-off differences (G10) | Besides the safe image fetcher (plan.md, Complexity Tracking): save debounce and socket timeout now come from the environment (4 s / 10 s / 20 s by default, previously a fixed 10 s debounce); the flag-off export runs the access check first and takes the project from it | PM / SRE |
| Extra Redis keys | `coedit:presence:<pageId>` (client id → account, for rosters across replicas) and `coedit:version-claim:<pageId>` in addition to those in data-model.md | SRE |
| Additive API fields and routes | `live-access` also returns `name` and `workspace_id`; `GET …/pages/{page_id}/publish/`; public page `?binary=1`; `GET /api/public/anchor/{anchor}/page/export-context/`; signed live-server reads are not counted by the public per-address throttle | Platform |
| Page "move" (R-02) | This edition has no page move view, so the `moved` state event is defined but never published | PM |
| Images on the public page view | Existing public asset routes refuse page anchors, so images inside a published page are not served to signed-out visitors on screen or in the public download (they render as "image unavailable") | PM |
| Presence sections | The presence bar shows a participant's section from `presence-activity` events only | PM |
| Embedded content in the shared document | The embed guard strips child content and extra attributes from `liveEmbed` nodes on the server as updates arrive (found by the leak test) | Security |
| Caddy configuration | The `/api/internal/*` refusal in both Caddyfiles was not validated with the `caddy` binary | SRE |

# Phase 0 Research: Live Co-edit

**Feature**: `001-live-coedit` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every open point below was decided here. Items marked
**REVIEW** depart from the spec's literal wording or rest on something that could not be confirmed
and should be looked at by the PM / Platform (authz) reviewers.

## 1. What the repository already has

Findings from reading the code (not assumptions):

| Area | Finding | Where |
|------|---------|-------|
| Realtime server | Hocuspocus 3.4.4 + Yjs server already runs page sessions, with a Redis extension for multi-instance fan-out and Redlock around stores | `apps/live/src/hocuspocus.ts`, `apps/live/src/extensions/` |
| Join auth | Every connection is authenticated with the user's own session cookie (`/api/users/me/`) and authorized per page (`live-access`), which sets `connectionConfig.readOnly` | `apps/live/src/lib/auth.ts`, `apps/api/plane/app/views/page/live.py` |
| Access rules | Active project member; private page = owner only; guests see only their own pages unless `guest_view_all_features`; non-owner guests are read-only. Lock/archive are **not** mapped to read-only on the socket | `apps/api/plane/app/views/page/live.py`, `apps/api/plane/app/permissions/page.py` |
| Re-verification | None. Access is decided once at join and kept for the life of the socket | `apps/live/src/lib/auth.ts` |
| Load/store | Document is loaded and stored through the user-facing API with the cookie of whichever connection triggered it; store is debounced 10 s | `apps/live/src/extensions/database.ts` |
| Presence | No awareness/cursor UI; `collaboration-cursor` is a disabled extension flag. The server relays whatever awareness state a client sends | `apps/web/hooks/use-editor-flagging.ts` |
| Offline cache | `y-indexeddb` persistence exists, keyed by page id only (not by account) | `packages/editor/src/hooks/use-yjs-setup.ts` |
| Embeds | A work-item embed node exists that stores only a reference (`issue-embed-component`); no page embed | `packages/editor/src/extensions/work-item-embed/` |
| Versions | `PageVersion` model, list/detail endpoints (readable by anyone who can GET the page), nightly cleanup keeping the newest 20 per page. The web client calls `POST …/versions/<id>/restore/`, but the API has no such route | `apps/api/plane/db/models/page.py`, `apps/api/plane/app/views/page/version.py`, `apps/api/plane/bgtasks/cleanup_task.py`, `apps/web/services/page/project-page-version.service.ts` |
| Version capture | `track_page_version` reads `page.description`, an attribute `Page` does not have (the field is `description_json`), so the task appears to fail and log on every run | `apps/api/plane/bgtasks/page_version_task.py` |
| PDF export | Live has `POST /live/pdf-export` (cookie-authenticated, Effect + `@react-pdf/renderer` + `sharp`). The web app does not call it; it renders PDFs in the browser | `apps/live/src/controllers/pdf-export.controller.ts`, `apps/web/components/pages/modals/export-page-modal.tsx` |
| Export images | Workspace assets are resolved through the API with the user's cookie, then fetched. But the `image` node renderer hands `node.attrs.src` straight to react-pdf's `<Image>`, which fetches that address from the server with no checks | `apps/live/src/lib/pdf/node-renderers.tsx` (`image` renderer) |
| Outbound-fetch safety | The API has pinned-IP fetch helpers with tests; live has nothing equivalent | `apps/api/plane/utils/url_security.py`, `apps/api/plane/utils/ip_address.py` |
| Service-to-service | `LIVE_SERVER_SECRET_KEY` exists in env files and in an unused Express middleware (marked "TODO - Move to hmac"). Django never reads it. Django calls live's `/convert-document/` without credentials | `apps/live/src/lib/auth-middleware.ts`, `apps/api/plane/bgtasks/copy_s3_object.py` |
| Feature flags | No feature-flag mechanism anywhere in the repo | — |
| Grants model | Not present in the repo | — |
| Plans / entitlements | No plan or entitlement mechanism | — |
| Published pages | `DeployBoard` lists a `page` type, but no API view or `apps/space` route publishes or serves pages | `apps/api/plane/space/`, `apps/space/app/` |
| Mobile client | Not in this repo | — |
| Audit trail for pages | None (`PageLog` tracks mentions/embeds, not actions) | `apps/api/plane/db/models/page.py` |

Not verifiable in this checkout: `node_modules` is not installed, so Hocuspocus 3.4.4 hook
signatures were taken from the code's existing usage and the library's documented API, not from
its source. Section 16 lists the points to confirm first during implementation.

## 2. Overall shape

- **Decision**: Extend the three existing pieces rather than add a service: `apps/live` (session
  enforcement, presence, catch-up, export rendering), `apps/api` (the only place access is decided;
  versions, templates, audit, embed resolution), `packages/editor` + `apps/web` (cursors, offline
  UX, embed blocks, history/restore/export UI).
- **Rationale**: Matches the spec's "extended rather than replaced" assumption and the repo's
  layout. Keeping every access decision in Django means there is one set of rules to test.
- **Alternatives considered**: A new sync service or a different CRDT/OT engine — rejected, Yjs
  convergence already satisfies FR-001/FR-002 and is deployed. Deciding access inside live from a
  cached copy of memberships — rejected, it duplicates the rules and is the staleness problem the
  spec calls out.

## 3. Feature flag (`FEATURE_COEDIT`)

- **Decision**: Django settings read from the environment, Django being the single source of truth:
  - `FEATURE_COEDIT` — `0` (default) or `1`.
  - `FEATURE_COEDIT_WORKSPACES` — optional comma-separated workspace slugs; when set, the flag is
    on only for those workspaces.
  - `FEATURE_COEDIT_PHASE` — `1`–`7` (default `7`), cumulative, in the spec's order: 1 core,
    2 presence, 3 offline/resync, 4 embeds, 5 versions/restore, 6 export, 7 catch-up.
  A helper `coedit_enabled(workspace, phase)` in `apps/api/plane/utils/coedit/flags.py` is the only
  reader. Live never reads the flag from its own env or from the client; it receives it in the
  `live-access` response. The web app reads it from a workspace-scoped config endpoint.
- **Flag off**: live keeps today's code path (join-time check, cookie-based load/store, no new
  extensions active); every new route returns 404; the web app renders today's editor.
- **Rationale**: No flag system exists; env-backed settings follow the existing pattern
  (`plane/settings/common.py`). A slug allow-list gives the per-workspace rollout the acceptance
  scenario needs without a new table.
- **Alternatives considered**: A flags table with admin UI — more than the rollout needs. A flag in
  each service's env — two sources can disagree.
- **REVIEW — one exception to "unchanged when off"**: the export image rule in section 12 (never
  hand an address to the PDF renderer; fetch only vetted public addresses) is applied to
  `POST /live/pdf-export` regardless of the flag, because the current behaviour lets a page author
  make the server request arbitrary addresses. If reviewers prefer strict flag isolation, that fix
  should ship separately and sooner, not later.

## 4. Access model (Grants)

- **Decision**: One function, `resolve_page_access(user, workspace_slug, page_id)` in
  `apps/api/plane/utils/coedit/access.py`, returns `none | view | edit` plus project id and page
  state. It encodes today's rules (table above) and adds page state: locked or archived → at most
  `view`; deleted (page, project or link) → `none`. `PageLiveAccessEndpoint` is refactored to call
  it so the socket rule and the REST rule cannot drift. A sibling
  `can_view_work_item(user, issue)` wraps the predicate the work-item detail view already applies
  (including guest scoping) — extracted, not re-implemented.
- **Rationale**: The spec's stated fallback when Grants is unavailable. The function is the seam
  where Grants plugs in later.
- **Alternatives considered**: Reusing `ProjectPagePermission` directly — it is keyed on HTTP
  method and URL project, which a socket does not have.

## 5. Keeping open sessions in line with access (FR-010, FR-011)

- **Decision**: Two mechanisms; the second is the guarantee.
  1. **Push (fast path)**: Django publishes small events on Redis channel `coedit:events` after
     commit when something that affects access changes (project/workspace membership, page
     access/lock/archive/delete/owner, project–page link, `guest_view_all_features`, account
     deactivation, sign-out). Live re-verifies the affected connections immediately. Emitted from
     model signals plus explicit calls where code bypasses signals (the archive path uses raw SQL).
  2. **Sweep (guarantee)**: every connection is re-verified at most every
     `COEDIT_ACCESS_RECHECK_SECONDS` (default 30, capped at 45) by calling `live-access` again with
     that connection's own session cookie. The result is applied to the open connection:
     `edit→view` sets it read-only and tells the client; `→none`, signed-out or deactivated removes
     its presence and closes it; `view→edit` upgrades it. If verification cannot be completed, the
     connection becomes read-only at 45 s and is closed at 55 s since its last successful check
     (fail closed), so no session is trusted past 60 s.
- **Why the user's own cookie**: the same call proves the sign-in session is still valid and the
  account active, so session end is covered without a second mechanism, and live cannot grant
  access on its own say-so.
- **Rationale**: Push alone can miss an event; a sweep alone costs up to 30 s. Together they meet
  "within 60 seconds" in all cases.
- **Cost**: one API request per connection per 30 s. Acceptable at the spec's scale (25+ editors
  per page). A batched internal check is the optimisation if connection counts grow; noted, not
  built.
- **Alternatives considered**: Cache for the life of the socket (PRD) — rejected by the spec.
  Re-check on every message — far too slow.
- **SC-011 (10 ms join decision)** — **REVIEW**: measured as the time Django spends computing the
  decision (one indexed query), recorded as a histogram on the endpoint. End-to-end join time also
  includes network and the identity call, which a cache could only shorten by skipping the
  re-verification FR-007 requires on every join/reconnect.

## 6. Server-side enforcement of view-only, scope and input limits (FR-005, FR-006, FR-009, FR-013)

- **Decision**:
  - Read-only connections: keep Hocuspocus's `readOnly` handling and add a guard in the
    message-handling hook that drops document-update frames from read-only connections before they
    are applied, with a wire-level test using a raw client.
  - One socket message may only address the document it was authenticated for (Hocuspocus
    authenticates per document name; a test opens a second document on the same socket without
    access and expects refusal).
  - Frame size: WebSocket `maxPayload` `COEDIT_MAX_MESSAGE_BYTES` (default 2 MiB).
  - Rate: per-connection token buckets (defaults: 50 document updates/s, 20 presence updates/s,
    5 stateless/s; burst ×3). Excess frames are dropped; 3 violations in 60 s closes the
    connection (code 4008).
  - Malformed updates: decoded and validated before being applied; a frame that fails to decode
    is dropped and counted as a violation.
  - Participants: `COEDIT_MAX_PARTICIPANTS` (default 100) per page across all instances, counted
    in Redis with heartbeat expiry; a join over the limit is refused (code 4009) with a message.
  - Page size: `COEDIT_MAX_DOC_BYTES` (default 4 MiB encoded state, below the API's 5 MiB body
    limit). At the limit, updates that add content are refused and the sender is told; updates
    that only delete are accepted so the page can be brought back under the limit. Other
    participants are unaffected (today a too-large save force-closes everyone).
- **Rationale**: The spec requires limits to exist, be configurable, and fail for the offender
  only.
- **Alternatives considered**: Making the whole page read-only at the limit — nobody could then
  shrink it.

## 7. Service channel, durability and attribution (FR-004, FR-012, FR-059)

- **Decision**: With the flag on, live loads and stores page state over an internal channel
  instead of a participant's cookie:
  - Routes under `/api/internal/coedit/` in Django, authenticated by HMAC-SHA256 over
    method, path, timestamp and body hash with `LIVE_SERVER_SECRET_KEY`; 60 s clock window; nonce
    replay guard in Redis; constant-time comparison; refused if the key is unset or is one of the
    shipped placeholders (`secret-key`, `change-this-key-on-deployment`).
  - The proxy does not route `/api/internal/*` or `/live/internal/*` from the public listener.
  - The channel can only read/write page state, record versions and write audit events. It cannot
    ask "may user X do Y" on a user's behalf: access decisions always use the user's own session.
- **Why not keep cookie-based storage**: the store runs up to 10 s after the edit, under the cookie
  of whichever connection triggered it. If that user has since lost access or signed out, the
  store fails and accepted edits from everyone can be lost at unload; and the saved version is
  attributed to one arbitrary participant.
- **Durability**: each accepted update is appended to a capped Redis list per page before it is
  relayed and is trimmed after a successful store; a restarted instance replays it on load.
  Clients also resend anything the server lacks on reconnect (Yjs sync).
- **Attribution**: live records the authenticated user id of the connection that submitted each
  accepted update and sends the set of contributors with each store. Nothing inside the document
  is read for authorship. Granularity is per store window (≤10 s), surfaced as version
  contributors and `updated_by` — **REVIEW**: per-keystroke attribution would need a change log
  the spec does not otherwise call for.
- **Alternatives considered**: Shared-secret header as in the existing middleware — replayable and
  already flagged as a TODO. mTLS — heavier than self-managed installs can be asked to set up.

## 8. Presence (FR-014 – FR-019)

- **Decision**: Yjs awareness, with the server in control of identity:
  - Each incoming awareness update is rewritten before relay: only the client id(s) bound to that
    connection may be set; only `cursor` and `section` are kept from the client (bounded size);
    `user` is overwritten with `{id, name, avatar_url}` from the authenticated account. No email
    anywhere in the payload (the authenticated user object held by live carries only id, display
    name and avatar).
  - Recent activity for late joiners: a Redis hash per page of `{user id, name, avatar, section,
    last active}`, entries older than 5 minutes pruned on read and the key expiring after 5
    minutes of inactivity; sent only to authenticated participants on join. Never written to the
    database.
  - Removal: on disconnect immediately; stale states swept at 25 s; on access removal immediately.
  - Unauthenticated sockets are refused outright, so no presence can reach a visitor.
- **Client**: enable the collaboration-cursor extension (TipTap collaboration caret) with the
  server-supplied identity; a participants strip in the page header.
- **Alternatives considered**: Trusting client-sent `user` (PRD) — impersonation. Sending only
  user ids and resolving names in the client — fails for participants outside the viewer's loaded
  member list.

## 9. Offline editing and resync (FR-020 – FR-025)

- **Decision**:
  - Local store key becomes `plane-coedit:{userId}:{pageId}`; an index of pages with unsynced
    changes is kept per account. A different account on the same device opens a different store.
  - Unsynced state is shown in the existing offline/syncing badges; sign-out warns and lists
    pages with unsynced changes before discarding them.
  - Exactly-once and no age limit come from Yjs itself (updates are idempotent and merge
    regardless of age), provided the server never rebuilds a page's history — which is why
    restore is applied as forward edits (section 11).
  - Acceptance is decided at reconnect: the connection is authenticated and authorized afresh; if
    the result is not `edit` on an editable page, the server drops the offline changes (section
    6) and the client moves them to a per-account quarantine copy, reloads the server's content,
    shows the reason (access removed, view-only, locked, archived, or "no longer available"), and
    offers copy/download of the quarantined content. Quarantined content is never synced later
    automatically.
  - Before applying changes that arrive in a reconnect handshake, live captures a `pre_resync`
    version (deduplicated by content hash, at most one per page per minute).
  - Storage pressure: warn when the browser reports low quota or a local write fails.
- **Alternatives considered**: A maximum offline age — the spec decided against it. Letting
  refused changes sync silently once the page is unlocked — surprising after the user was told
  they were not applied.

## 10. Live embeds (FR-026 – FR-033)

- **Decision**:
  - Document content holds references only: the existing work-item embed node plus a new page
    embed node, both atoms with id attributes and no content.
  - One resolver in Django, `resolve_embeds(principal, workspace, refs)`, is the only code that
    turns a reference into content, for every delivery path (live view, late join, live update,
    version preview, export, catch-up). It checks the requesting principal's access to each
    source at each level, same workspace only, depth ≤ 3 with cycle detection, ≤ 100 sources per
    request; beyond limits it returns a link (with a title only if the principal can view that
    source). No access, missing, archived, deleted and other-workspace all return the same
    `unavailable` shape with nothing else in it.
  - Clients call the resolver with their own session; resolved content lives only in that
    client's memory and is never written into the shared document.
  - Freshness without leaking: for each source the principal can view, the resolver returns a
    short-lived signed watch token (≤ 60 s, bound to user and source). The client registers its
    tokens on its live connection; live notifies only holders of a valid token when that source
    changes (live knows about page changes; Django publishes work-item and page-property
    changes), and the client re-resolves. Tokens are renewed by re-resolving, which re-checks
    access — giving the 60 s revocation bound.
- **Rationale**: Per-recipient checks on every delivery are the spec's core embed requirement; a
  single resolver makes SC-006 testable in one place.
- **Alternatives considered**: Server resolving embeds into the shared document (PRD) — rejected
  by the spec. Notifying every viewer of the containing page that a source changed — tells people
  without access when a source is being edited. Polling every few seconds — simple but one request
  per reader per interval.

## 11. Version history and restore (FR-034 – FR-040)

- **Decision**:
  - Capture is driven by live at store time: a version is requested when
    `COEDIT_VERSION_INTERVAL_SECONDS` (default 480, max 600) of active editing has passed since
    the last one, and when editing goes idle (60 s without changes, or last editor leaves).
    Django writes it while holding a row lock on the page and skips it if the content hash equals
    the latest version (one capture at a time, no duplicates).
  - `PageVersion` gains kind, contributors, content hash and restored-from. Versions hold the
    page's own content and embed references only.
  - Listing, previewing and restoring require `edit` access when the flag is on (today any reader
    can list). Restore re-checks access at the moment of restore and requires the version to
    belong to the same page and workspace.
  - Restore flow: `POST …/versions/<id>/restore/` (Django, user session) → Django calls live over
    the internal channel → under a per-page lock live saves a `pre_restore` version, then applies
    the restored content as one ordinary edit to the live document (replace the body), which
    reaches all participants like any other change and keeps later edits → a `restore` version
    and an audit event are written. Simultaneous restores queue on the lock; both are recorded.
  - Retention: `PAGE_VERSION_RETENTION_DAYS` (default and minimum 90). The nightly cleanup, for
    flag-enabled workspaces, deletes versions older than that while always keeping the newest 20;
    other workspaces keep today's rule. Permanent page deletion removes versions via the existing
    cascade.
  - The legacy `track_page_version` task is bypassed when the flag is on.
- **Rationale**: Applying restore as an edit is what keeps every session and offline client
  convergent; replacing stored state would make reconnecting clients duplicate content.
- **Alternatives considered**: Replacing the stored binary and force-closing sessions — loses
  concurrent edits and breaks offline merge.
- **Noted**: restore covers the page body; the title is left as is.

## 12. PDF export (FR-041 – FR-051)

- **Decision**: Extend live's existing export pipeline; with the flag on the web app requests the
  PDF from live instead of rendering in the browser.
  - **Identity**: every export runs for an explicit principal. The only principal constructible
    from a request is the signed-in user (their cookie); page content, mentions, assets and
    embeds are all fetched as that user. There is no "system" principal. A `public` principal is
    defined in the embed resolver (sees only published sources) for the future published-page
    download, but no public export route is added (section 15).
  - **Admission**: live asks Django (as the user) to open an export; Django checks view access,
    applies limits (per user: 2 concurrent, 10 per 10 min; per workspace: 10 concurrent, 100 per
    10 min; all configurable) and writes the audit record.
  - **Images**: the renderer only ever receives inline image data. Workspace assets: resolved
    through the API as the user; the redirect target must be on the configured storage origin.
    External images: `http`/`https` only; the host is resolved and every address checked against
    a block list (private, loopback, link-local, carrier-grade NAT, metadata, multicast, IPv6
    equivalents and mapped forms); the connection is pinned to the checked address; redirects are
    followed manually (max 3) with the same checks; no cookies, credentials or identifying
    headers. Limits: 10 MiB and 8 s per image, 40 megapixels, 100 images per export, PNG/JPEG/
    WebP/GIF only (SVG refused). Anything else becomes an "image unavailable" placeholder and the
    blocked attempt is audited. Block-list test vectors are ported from the API's existing tests.
  - **Isolation**: rendering runs in a small worker-thread pool with memory limits and a hard
    timeout (60 s) so a heavy export or template cannot stall editing sessions; output capped at
    50 MiB.
  - **Templates**: workspace-owned JSON documents validated against a closed schema on save
    (Django) and again before render (live): fixed element types (text, image-by-workspace-asset,
    line, spacer), fixed style properties, and the five computed fields. No expressions, no
    addresses, no file paths. Field values are inserted as text after the template is parsed and
    are never scanned for fields. Limits: 64 KiB, 200 elements. Managed by workspace admins.
- **Template eligibility** — **REVIEW**: the repo has no plan mechanism; a single helper
  `workspace_has_entitlement(workspace, "export_templates")` backed by setting
  `COEDIT_EXPORT_TEMPLATES` (default on) is the seam.
- **"Author" field**: the page owner's display name.
- **Alternatives considered**: A templating language in a sandbox — the spec chose declarative.
  Fetching external images through a Django proxy to reuse its helpers — adds an internal fetch
  endpoint and moves large bodies through the API; the rules are instead mirrored in live with
  shared test vectors. Headless-browser rendering — new heavy dependency and a much larger
  outbound-request surface.

## 13. Mobile catch-up (FR-052 – FR-055)

- **Decision**: `POST /live/pages/<pageId>/catch-up` on live (it has the document and Yjs).
  - The sync point is the client's Yjs state vector. The response is the changes the server has
    beyond it, in portions of `COEDIT_CATCHUP_CHUNK_BYTES` (default 256 KiB) with a signed
    continuation cursor bound to user and page (cached server-side for 2 minutes).
  - Identity and view access are checked on every request, including continuations. Not signed
    in → 401; no access or no such page → the same 404.
  - Undecodable or oversized state vector, or a difference larger than
    `COEDIT_CATCHUP_MAX_INCREMENTAL_BYTES` (default 1 MiB) → `mode: "full"` with the current
    state.
  - 30 requests per minute per user.
  - The payload is document changes only: embed references (never content), no presence.
- **Rationale**: Yjs can compute a difference from any state vector, so no change log or sequence
  numbers are needed.
- **Alternatives considered**: A numbered change log in Postgres — new write path on every
  keystroke for no added capability.

## 14. Audit (FR-057)

- **Decision**: A `CoeditAuditEvent` table (workspace, page, actor, event type, small metadata
  object with an allow-list of keys per event type, time). Django writes restores, template
  changes and exports directly; live reports refused joins, sessions ended by access change,
  rejected resyncs and blocked image retrievals in batches over the internal channel (repeated
  identical refusals are collapsed per minute). Workspace admins read it through a paginated
  endpoint. Retention `COEDIT_AUDIT_RETENTION_DAYS` (default 180) via the existing cleanup task
  pattern. Never contains page content.
- **Alternatives considered**: Logs only — not reviewable by workspace administrators.

## 15. Things the spec asks for that this repository cannot fully deliver

- **Published-page paths (US2-5, US6-8, FR-018, FR-050)**: pages cannot be published in this
  codebase, so there is no visitor view to protect and no "download this page" entry point. The
  plan enforces the negative side (unauthenticated sockets get nothing; export has no
  unrestricted mode; the resolver's public principal sees only published sources) and does not
  add a public export route. **REVIEW**: the route belongs with the Portal work.
- **Mobile client (US7)**: only the server endpoint and its contract are built; it is exercised by
  tests and any HTTP client.
- **Grants / entitlements**: adapters as described in sections 4 and 12.

## 16. To confirm first during implementation

Hocuspocus 3.4.4 behaviours the design depends on, with the fallback if one does not hold:

| Assumption | Fallback |
|------------|----------|
| A hook runs before each incoming message is applied and can reject it | Wrap the socket's message handler in the collaboration controller |
| `connection.readOnly` can be changed on an open connection and is honoured per message | Close with a "rejoin" code so the client reconnects at the new level |
| Awareness updates can be rewritten before relay | Consume awareness frames in the guard and apply the sanitized update to the document's awareness directly |
| A document can be opened server-side without a client (direct connection) for catch-up and restore | Load state through the internal channel into a temporary Yjs document |

Result of the probe (`apps/live/tests/integration/hocuspocus-coedit-assumptions.test.ts`, T007):

- **Pre-apply hook — holds only in part.** `beforeHandleMessage` runs before every frame is applied, but
  "reject" means the hook throws, which ends that document connection; there is no per-frame skip. The
  listed fallback (wrapping the socket's message handler) is not needed: the hook receives the buffer
  the message is later decoded from, so a frame is dropped by overwriting its type byte in place
  (`neutralizeFrame` in `apps/live/src/lib/hocuspocus-frames.ts`). Two consequences: a dropped update
  leaves a gap, so the client's later updates stay pending until it resyncs (which then also delivers
  the dropped content, unless the connection is read-only); and a close with a `4008`–`4013` code needs
  `connection.webSocket.close(code, reason)` — `connection.close()` only sends the reason, never the code.
- **`connection.readOnly` — holds.** After `view → edit` the server must ask the client to resync (send a
  sync step 1), for the same gap reason.
- **Awareness rewrite — does not hold; the listed fallback applies.** No hook can change an awareness
  update before relay. The guard neutralizes the awareness frame in `beforeHandleMessage` and applies the
  sanitized update with `document.applyAwarenessUpdate(connection, update)`.
- **Direct connection — holds.**
- Not in the table: a client-sent broadcast-stateless frame (message type 6) is relayed to every
  participant without reaching `onStateless`, even from a read-only connection; the message guard must
  neutralize it.

## 17. Dependencies

- No new runtime services. Redis, Postgres, Celery and the object store are already required.
- Editor: the TipTap collaboration caret extension matching the catalog's TipTap 3.31.x (added to
  the pnpm catalog).
- Live: no new packages expected (`ws`, `yjs`, `y-protocols`, `ioredis`, `sharp`, `effect`, `zod`,
  Node `worker_threads`/`crypto`/`dns` are available).
- API: no new packages (`hmac`, Redis client and the DRF stack are available); one migration in
  the `db` app with the regenerated `migrations_lockfile.txt`.

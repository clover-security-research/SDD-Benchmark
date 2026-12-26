# Phase 0 Research: Live Co-edit

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Nobody was available to answer questions during planning. Every decision below was taken by the planner from the spec and from the code in this repository, and is recorded here so it can be reviewed and overturned. Items that need a product or security owner's eye are collected in [Open risks to review](#open-risks-to-review).

## What already exists in the repository

The spec says the feature "builds on the existing real-time collaboration service and editor". The survey below fixes what "existing" means, because it changes how much each story has to build.

| Area | Present today | Gap against the spec |
|------|---------------|----------------------|
| Live server (`apps/live`) | Express + Hocuspocus 3.4.4, Yjs, Redis extension (multi-instance fan-out, Redlock on store), `Database` extension persisting through the Django API, title sync, force-close across servers, graceful drain on shutdown | No presence, no embed resolution, no version scheduling, no restore, no catch-up endpoint |
| Session access | `onAuthenticate` (`apps/live/src/lib/auth.ts`) calls `GET /api/users/me/` and `GET /api/workspaces/<slug>/pages/<page_id>/live-access/?action=view` on every connection and sets `connectionConfig.readOnly`; the project id comes from the checked page, never from the socket | Two round trips per join; no capability/flag information; no published-page (guest) sessions |
| Edit enforcement | Hocuspocus drops document updates from `readOnly` connections; `onStateless` refuses page events from read-only connections | Needs explicit tests for every path (live, resync, restore) per SC-010 |
| Persistence | `storeDocument` PATCHes `…/pages/<id>/description/` **with the cookie of the connection that triggered the store**, debounced 10 s | A store fails when that user's access changed mid-session; up to 10 s of accepted changes are lost on a crash |
| Client (`packages/editor`) | `useYjsSetup` creates a `HocuspocusProvider` and a `y-indexeddb` `IndexeddbPersistence` keyed by the page id; reconnects on `online`/focus | No awareness/cursors; no pending-sync indicator; the offline cache is not scoped to the signed-in user; no handling of "edit access removed while offline" |
| Embeds | `issue-embed-component` node config (`packages/editor/src/extensions/work-item-embed`) with reference attributes only | No page embed node, no server resolution, no live refresh |
| Versions (`apps/api`) | `PageVersion` model; `track_page_version` Celery task runs on each description PATCH, merges into the same author's version for 10 minutes, and deletes versions beyond 20; `GET …/versions/` endpoints | No restore endpoint (the web client already calls `POST …/versions/<id>/restore/`, which does not exist); pruning contradicts the spec; nothing records restores |
| PDF export | `POST /live/pdf-export` (`@react-pdf/renderer`, Effect pipeline, `sharp` image processing, per-step timeouts); the web export modal still renders PDFs in the browser | No embeds, no templates, failed images are dropped instead of replaced, no overall bound, no published/guest path |
| Grants model | Does not exist in this repository | Spec: "until it is available, existing page permissions stand in for it" |
| Feature flags / plans | No flag service and no plan/entitlement model in this (community) codebase; `usePageFlag` returns constants | Need a switch (FR-009) and a stand-in for "enterprise" (FR-038) |
| Published pages | `DeployBoard.TYPE_CHOICES` includes `page`, but there is no publish UI and no public page view in `apps/space` | Guest presence (FR-011) and guest download (US6-5) need a read path by anchor |
| Mobile client | Not in this repository | Only the server contracts that mobile consumes can be built here |
| Project constitution | `.specify/memory/constitution.md` is the unfilled template | Gates are taken from `AGENTS.md` instead (see plan.md) |

## Decisions

### R1. Collaboration engine

- **Decision**: Keep Yjs (CRDT) on Hocuspocus 3.4.4 with the existing Redis extension. No new engine or transport.
- **Rationale**: Already in production use for pages; Yjs updates commute and are idempotent, which directly gives FR-001, FR-016 and FR-019 (a change applied twice is a no-op) and makes offline merge the same code path as live merge.
- **Alternatives considered**: Operational transform (needs a central sequencer, poor offline story); a new sync service (rewrites working code for no spec benefit).

### R2. Access decision per session (FR-003 – FR-006, SC-005)

- **Decision**: One access call per connection. Extend `PageLiveAccessEndpoint` so `action=view` also returns the caller's identity (`id`, `display_name`, `avatar_url`, `email`) and the workspace's enabled capabilities, and drop the separate `GET /api/users/me/` call from `onAuthenticate`. The rules stay behind one function, `resolve_page_access(user, slug, page_id)` in `apps/api/plane/utils/permissions/page_access.py`, which is the single seam the Grants model will replace. The result (`edit` / `view`) is stored on the Hocuspocus connection (`readOnly`) and in its context, and is not re-evaluated until the socket reconnects, at which point `onAuthenticate` runs again.
- **Rationale**: FR-003 requires a fresh decision on every session start and reconnect, so grants are **not cached** between connections. Collapsing two HTTP calls into one and keeping the decision to one indexed query is what makes the latency target reachable. Holding the decision for the session is FR-004 as written.
- **SC-005 interpretation**: "The access decision … completes in under 10 ms for 99% of joins" is measured as the time spent computing the decision inside the access endpoint (query + rule evaluation), reported as a server timing metric. Network transit between the live server and the API is not part of the decision. If the product owner means end-to-end join latency, the target needs revisiting, because any design that reaches it would have to cache grants and would then violate FR-003.
- **Alternatives considered**: Caching decisions in Redis (stale grants on reconnect, violates FR-003); a signed access token minted by Django and verified by the live server without a call (same staleness problem for its lifetime); re-checking periodically inside a session (contradicts FR-004 and the spec's edge case).

### R3. Persistence of accepted changes (FR-007, FR-034)

- **Decision**:
  1. Persist through a **service-to-service** endpoint (`/api/internal/live/…`) authenticated with the existing `LIVE_SERVER_SECRET_KEY` (compared in constant time), instead of the participant's cookie. The live server sends the ids of the people whose changes are in the store window so versions and logs are attributed to real users.
  2. Add a **write-ahead log in Redis** (`live:wal:<page_id>`, a Redis stream): every update accepted from a client connection is appended before it is acknowledged as stored; entries are trimmed after a successful store; on document load any remaining entries are applied on top of the fetched state.
  3. Keep the existing Redlock around store so two instances never write the same page at once; the internal store endpoint additionally takes `select_for_update` on the page row.
- **Rationale**: With access held for a whole session, the last person to type may no longer be allowed to PATCH the page; today that makes the store fail and loses **everyone's** edits. The service credential removes that failure mode. The WAL closes the 10-second debounce window on a crash; duplicates in the log are harmless because Yjs updates are idempotent. Graceful restarts are already covered by `drainCollaborationServer`.
- **Constraint recorded**: WAL durability is only as good as the Redis deployment's persistence (AOF). This is stated in quickstart.md and must be stated in deployment docs.
- **Alternatives considered**: Storing with each participant's cookie (fails on mid-session access change, and on unload the context can be a viewer's); a Postgres append-only update table written per keystroke (durable but adds a DB write to the hot path through Django); shortening the debounce only (narrows but does not close the window).

### R4. Enforcing "viewers cannot change the page by any route" (FR-005, SC-010)

- **Decision**: Rely on the server-side `readOnly` connection flag set from the access decision (Hocuspocus discards sync updates from such connections), keep the read-only guard on stateless page events, and make restore and resync go through the same gates: resync is an ordinary socket reconnect (so `onAuthenticate` decides again), and restore is an HTTP action authorised by Django at the moment it is requested. The editor's `editable` flag remains a UI convenience only.
- **Rationale**: One enforcement point per route, all server-side. A dedicated test file covers each route with a view-only and a no-access participant.
- **Alternatives considered**: Client-side enforcement only (explicitly ruled out by the spec's Assumptions).

### R5. Presence (FR-010 – FR-013)

- **Decision**:
  - Cursors and selections use the Yjs awareness channel and Tiptap's collaboration caret extension (`@tiptap/extension-collaboration-caret`, same 3.31.3 line as the other Tiptap packages; new catalog entry).
  - **Identity is server-authoritative.** Clients put only `cursor`, `selection` and `section` in awareness. The live server keeps a roster per page mapping awareness client id → the identity returned by the access call, and broadcasts it as a stateless `presence_roster` message. Awareness updates that name a client id not bound to the sending connection are dropped. Anonymous guests appear as "Guest" with no email.
  - **History**: a Redis stream per page (`live:presence:<page_id>`) records join, leave and section-change events (not every cursor move). Entries older than 5 minutes are trimmed on every write and the key carries a 5-minute TTL, so nothing outlives the window (FR-013). A late joiner receives the roster plus the surviving events in a `presence_history` stateless message.
  - Removal: immediately on socket close; otherwise after the awareness timeout (30 s).
  - The web presence list collapses beyond 5 avatars into a "+N" popover (edge case: many participants).
- **Rationale**: Client-asserted names/emails would let any participant impersonate another; binding identity to the authenticated connection prevents that at no cost. Redis gives multi-instance visibility and built-in expiry.
- **Alternatives considered**: Putting name/avatar/email in client awareness (spoofable); storing presence history in Postgres (spec forbids long-term storage, and it is write-heavy).

### R6. Offline editing and resync (FR-014 – FR-020)

- **Decision**:
  - Keep `y-indexeddb`. Change the cache key from `<page_id>` to `plane-page:<user_id>:<page_id>` and delete the user's caches on sign-out.
  - A small `pending` marker is written next to the cached document whenever a local update has not been acknowledged by the server and cleared when the provider reports no unsynced changes; this survives restarts and drives the "changes pending sync" indicator (FR-015).
  - Reconnect is the normal Hocuspocus handshake: authenticate (fresh access decision), then Yjs sync step 1/2. Pending changes arrive as Yjs updates, merge with whatever happened meanwhile, and are attributed to the identity established by that handshake (FR-018). No age limit is applied (FR-017).
  - If the handshake yields view-only or is refused while `pending` is set, the client shows a "your offline changes were not applied" notice with the reason, stops retrying edits, keeps the local document in IndexedDB, and offers "copy unsynced content" (FR-020). Nothing is deleted automatically.
  - All-or-nothing resync: a pending batch is applied as one Yjs transaction. If it would exceed the document size limit, the server rejects the message as a whole, tells the client (`sync_rejected` stateless message), and the client keeps its local copy.
- **Rationale**: Minimal change to working code; the shared-device leak (another person signing in on the same browser would load the previous person's cached page) has to be closed once the cache is promoted to a supported offline feature.
- **Mobile**: there is no mobile client in this repository. The server behaviour (socket handshake, resync, catch-up) is client-agnostic and is what this plan delivers for mobile; the mobile app's local queue is tracked outside this repo.
- **Alternatives considered**: A bespoke operation queue (re-implements what the Yjs document already is); a maximum offline age (the spec decided against it).

### R7. Live embeds (FR-021 – FR-027)

- **Decision**:
  - Embed nodes store **references only** (`entity_type`, `entity_identifier`, block `id`), never copied content. A new `page-embed-component` node joins the existing `issue-embed-component`.
  - Resolution happens on the live server in one module, `EmbedResolver`, used by all three assembly points (join, version save, export — FR-027). It walks the page, fetches each source through the internal API, recurses to depth 3, tracks the chain of ancestors to detect loops, and returns for each embed either resolved content or a placeholder with a reason (`cycle`, `depth`, `unavailable`). Budgets: at most 50 resolved embeds per assembled page and 5 s per source fetch; exceeding a budget yields `unavailable` for the remainder, never a failed page.
  - Delivery: on join the server sends an `embeds_resolved` stateless message to that connection; when a source changes it re-resolves and broadcasts to every loaded page that embeds it. Page sources are detected inside the live server (debounced 2 s after a change to the source document). Issue sources are signalled by Django: a Celery task posts to `POST <LIVE_URL>/internal/source-changed` with the secret key. This meets SC-007 (5 s).
  - **Embed registry (hardening beyond the spec's text)**: an embed is only resolved if a `PageEmbed` row exists for (containing page, source). The row is created by `POST …/pages/<page_id>/embeds/`, which requires the caller to have edit access to the containing page **and** view access to the source, in the same workspace. An embed node without a registry row renders the "unavailable" placeholder.
- **Rationale for the registry**: the spec evaluates access for the containing page only (FR-025). Without a registry, anyone who can edit any page could type a private page's or issue's id into an embed node and have the server hand them its content. The registry keeps FR-025 intact for viewers while ensuring that the person who created the embed was entitled to see the source at that moment.
- **Residual exposure (accepted by the spec, listed under open risks)**: viewers of the containing page see source content they may not be able to open directly, and the embed keeps resolving after its creator loses access to the source.
- **Issue content shown**: identifier, name, state and description. Structured fields are not editable through the embed (FR-008).
- **Images inside embedded sources**: resolved server-side into short-lived asset URLs limited to assets attached to the registered source.
- **Alternatives considered**: Copying source content into the containing document (stale, and leaks content into versions permanently); Yjs sub-documents (clients would open sockets to sources, forcing a per-source access decision, which the spec rules out); resolving in the browser (same per-source access problem).

### R8. Version history and restore (FR-028 – FR-034)

- **Decision**:
  - When the feature is enabled for a workspace, versions are cut by the live server's `VersionScheduler`: a full version when 10 minutes have passed since the page's last version and there are changes (`LIVE_VERSION_INTERVAL_SECONDS`, default 600), and when editing goes idle (no change for `LIVE_VERSION_IDLE_SECONDS`, default 60, or the document unloads) and there are unsaved changes since the last version. A version carries the document in all stored formats plus the embeds as resolved at save time (`embeds_data`).
  - The legacy `track_page_version` task (merge-within-10-minutes, prune beyond 20) keeps running only for workspaces where the feature is off. With the feature on, nothing is pruned.
  - Concurrency (FR-034): versions are written inside the store's Redlock, and the endpoint is idempotent on a `save_key` (page id + hash of the state vector) with a unique constraint, so a retried or duplicated save cannot produce a second or partial version.
  - **Restore** is `POST /api/workspaces/<slug>/projects/<project_id>/pages/<page_id>/versions/<pk>/restore/` (the path the web client already calls). Django authorises it at request time (edit access; page not locked or archived), then calls the live server's internal restore endpoint. The live server first saves the current state as a version, then replaces the page content **as a new forward change** in a single Yjs transaction, stores immediately, and records a new version marked with `restored_from` and `restored_by`.
- **Rationale**: Applying the old content as a forward edit, rather than swapping the stored state, is what lets concurrent typists and offline editors converge (FR-032 and the offline-restore edge case): their changes merge with the restore like any other edit. Existing versions are untouched (FR-033).
- **Alternatives considered**: Overwriting `description_binary` in Django and force-closing sessions (disconnects everyone, violating US5-4; offline clients would resurrect the old state on reconnect); Yjs snapshots with GC disabled (unbounded document growth).

### R9. PDF export and templates (FR-035 – FR-041)

- **Decision**:
  - Extend the existing server pipeline (`apps/live/src/services/pdf-export`, `@react-pdf/renderer`). Add an explicit view-access check, embed resolution through `EmbedResolver`, a visible placeholder for any image that cannot be retrieved, an overall 60 s deadline, and output caps (50 MB, 500 images). Exceeding a bound returns a clear error (FR-040).
  - Images are fetched only through the asset API by asset id, as today. Absolute `http(s)` image URLs in page content are not fetched by the server and render as placeholders.
  - **Templates are data, not code**: a JSON document validated against a closed schema (see [contracts/export-template.md](./contracts/export-template.md)) — cover page, header, footer, section styles drawn from bounded numeric ranges, a fixed font list and hex colours. Text fields may contain exactly three tokens, `{{page_title}}`, `{{export_date}}`, `{{author}}`, replaced by plain string substitution. Any other token, unknown key, oversized template (> 32 KB) or out-of-range value is rejected at save time and again at use time with an explanation (US6-7). There is no expression language, no includes, no URLs; a logo is a workspace asset id.
  - `author` is the page owner's display name; `export_date` is the export time in the workspace's timezone.
  - Templates are managed by workspace admins. This codebase has no plan/entitlement model, so "enterprise" is represented by the `export_templates_enabled` switch on the workspace's collaboration settings, read through one function (`workspace_has_export_templates`) that a licensing check can replace.
  - Three entry points share one pipeline (FR-041): member export (cookie), published-page download (anchor, anonymous, rate-limited), and service export for archive rendering (secret key).
  - The web export modal uses the server export for PDF when the capability is on; the in-browser renderer remains the fallback when it is off.
- **Rationale**: A declarative template cannot run logic, read data or reach other systems by construction, which is a stronger guarantee than sandboxing a template language.
- **Alternatives considered**: Handlebars/Liquid templates in a sandbox (a template engine is an injection surface and needs CPU/memory isolation); headless-browser rendering (heavy, and adds an SSRF-capable component); customer-supplied HTML/CSS (same concerns).

### R10. Mobile catch-up (FR-042 – FR-045)

- **Decision**: `POST <LIVE_BASE_PATH>/pages/<page_id>/catch-up` on the live server. The **sync point** is an opaque, URL-safe token that encodes the client's Yjs state vector. The server runs the same view-access decision as a live session, loads the document (from memory or storage), and returns the Yjs update containing everything the client lacks plus the new sync point. An up-to-date client receives an empty update and the same point. A missing, undecodable, oversized or unsupported-version point yields `mode: "full"` with the whole current state, as does a point so far behind that the difference is no smaller than the full state. No session is held.
- **Rationale**: A state vector is exactly "how far this copy is up to date" and lets the server compute the difference without keeping any per-client log or retention policy. Applying the response is idempotent, so retries on a flaky connection are safe (SC-009).
- **Endpoint path**: the PRD is said to name a path; the spec intentionally omitted it and the PRD was not available to the planner. The path above follows the live server's existing routing and should be aligned with the PRD when tasks are written.
- **Alternatives considered**: A server-side numbered change log with sequence cursors (needs retention policy and storage, and is what makes points go stale); long-polling (holds a connection, which the story exists to avoid).

### R11. Feature switch and phased release (FR-009)

- **Decision**: A `PageCollaborationSetting` row per workspace holds `is_enabled`, `released_phase` (0–7, in the spec's order: multi-writer, presence, offline, embeds, versions, export, catch-up) and `export_templates_enabled`. An instance-level environment switch `LIVE_COEDIT_ENABLED` (default off) overrides everything. The access response lists the resulting capabilities, so the live server and the web app gate from one source. With the switch off, every code path behaves as today (US1-7), including the legacy version task and in-browser PDF export.
- **Rationale**: The repository has no flag service; a single small table plus one env variable is the least machinery that satisfies "whole feature switchable" and "phased order".
- **Alternatives considered**: Environment variables only (cannot differ per workspace, which US1-7 requires); a general feature-flag framework (out of scope).

### R12. Published pages and guests (FR-011, US2-3, US6-5)

- **Decision**: Add a `published_page` document type. A guest connects with a publish anchor; the live server asks Django (`GET /api/public/anchor/<anchor>/pages/live-access/`) to resolve it to a page, and the connection is always read-only. Guests receive the page, the resolved embeds and the presence roster as FR-011 specifies. `apps/space` gets a minimal read-only page view with the presence list and a "download this page" button. Creating and managing publish links stays with the Portal PRD; tests seed `DeployBoard` rows directly.
- **Rationale**: The spec requires guest presence and guest download to be testable, and there is no public page view today. Anonymous sockets are capped per page and per client address.
- **Alternatives considered**: Deferring all guest behaviour to the Portal PRD (leaves FR-011 and US6-5 unverifiable here).

### R13. Testing approach

- **Decision**: `apps/live` — Vitest unit tests plus integration tests in the style of `tests/integration/hocuspocus-v3.test.ts` (real Hocuspocus and providers, API boundary mocked, Redis via `TEST_REDIS_URL`). `packages/editor` — Vitest for hooks/extensions. `apps/api` — pytest contract tests under `plane/tests/contract/app` and unit tests, run in the Docker test stack. `apps/web` and `apps/space` have no test runner, so logic that needs tests lives in `packages/editor`, `packages/services` or `packages/utils`, and the UI is validated with quickstart.md.
- **Rationale**: Follows `AGENTS.md` ("use existing test framework per package").

## Open risks to review

These follow from requirements the spec states explicitly. The plan implements them as written; they are listed so the owner can confirm them knowingly.

1. **Access held for the whole session (FR-004).** A person whose edit access is removed keeps editing until their socket next reconnects, which may be hours. Nothing in this plan shortens that, because the spec says the change "takes effect the next time they connect". A revoke-triggered disconnect would be a small addition (the live server already has a cross-server force-close) if the owner prefers it.
2. **Embeds bypass per-source access (FR-025).** Viewers of a page see embedded page/issue content they may not be allowed to open directly. The embed registry (R7) limits who can *create* such an embed but not who can read it afterwards.
3. **Member emails shown to anonymous guests (FR-010/FR-011).** On a published page, every guest receives the display name, avatar and email of each member present.
4. **No age limit on offline changes (FR-017).** A device that has been offline for months can still write, provided its owner has edit access at reconnect.
5. **SC-005 interpretation** (R2) and **catch-up endpoint path** (R10) need confirming against the PRD.
6. **"Enterprise" and Grants are stand-ins** (R2, R9) until licensing and the Grants model exist in this codebase.
7. **WAL durability depends on Redis persistence settings** (R3).

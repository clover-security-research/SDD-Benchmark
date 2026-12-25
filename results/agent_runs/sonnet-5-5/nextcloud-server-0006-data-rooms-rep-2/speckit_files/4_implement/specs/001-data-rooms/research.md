# Research: Data Rooms

All Technical Context unknowns are resolved below. The one item that needs checking in an environment with vendored dependencies is R9.

## R1. How visitors reach folder content (replaces PRD link-share backing)
- **Decision**: No `IShare`/link share. The room keeps `folder_file_id` and `owner_uid`. A `RoomFileAccess` service mounts the owner's file view via `IRootFolder::getUserFolder($ownerUid)` (system context, never the visitor's), resolves the node by id, and verifies it is within the room folder subtree and covered by a grant for the session's group, before any read.
- **Rationale**: Public share tokens expose `/s/`, public WebDAV and preview routes which know nothing about group grants; the spec (Assumptions, FR-003/009/015) forbids this. App-owned routes are the only entry point, so grants are enforced in one place.
- **Alternatives**: link share per group (rejected: per-folder grants impossible, token leaks bypass); share-per-grant with password (rejected: no email-code/NDA, revoke latency); virtual mount for a system user (rejected: more complex, still needs the same grant check).
- **Owner leaving (FR-003, edge case)**: if the owner is disabled/deleted, `owner_uid` must stay usable. On user deletion/transfer events the room's backing user is reassigned to the new room owner (room admin with access to the folder), otherwise the room is set to Closed and admins are notified. Disabled accounts: file access goes through the filesystem, not login, so rooms keep working.
- **Creator rights (FR-003)**: creation requires the node to be readable and `PERMISSION_SHARE` for the creator; checked before the room row is written.

## R2. Visitor sessions
- **Decision**: App-specific opaque session token (32 random bytes, stored as SHA-256 hash in `dataroom_sessions`), delivered in an HttpOnly, Secure, SameSite=Strict cookie scoped to the app path. Not the Nextcloud PHP session. Each request loads the session, then the room, participant and group live: expiry (12 h), removal, room state and group are re-checked per request, so revocation is immediate (FR-015, SC-008).
- **Rationale**: No account; avoids interaction with Nextcloud login/CSRF/2FA flows; DB-backed revocation.
- **Alternatives**: signed stateless JWT (rejected: no immediate revoke); PHP session (rejected: cross-room bleed risk).
- Visitor routes are `#[PublicPage]` + `#[NoCSRFRequired]` where needed; state-changing visitor routes use a per-session CSRF token header.

## R3. Email code sign-in and uninvited addresses
- **Decision**: 6-digit code from `ISecureRandom` (digits), stored as HMAC/`IHasher` hash with expiry (10 min), attempt counter and used flag. Wrong code: `IThrottler` per IP plus per-address counter; 5 wrong attempts lock that address+room for 15 min (stored in DB). Request endpoint has `#[AnonRateLimit]` and `#[BruteForceProtection]`.
- **Uninvited**: identical response; to avoid timing difference, the mail is queued via a `QueuedJob` for invited addresses (request path performs the same DB/hash work for both paths, with a dummy hash computation for uninvited). Response bodies/headers are byte-identical.
- **Rationale**: Closest to FR-012/013 using existing throttling and background jobs; mail send time never affects the response.
- **Alternatives**: send mail inline (rejected: timing oracle); magic links (rejected: spec requires codes).
- Email normalisation: trim + lowercase + `IEmailValidator`; plus-addressing is kept as distinct local part (no stripping).

## R4. Grants and non-disclosure
- **Decision**: `GrantResolver` computes, per request, the effective grant for a node (nearest ancestor with a grant within the room subtree; subfolder grant overrides). Ungranted or non-existent nodes both return 404 with the same body. Visitor-facing identifiers are opaque per-room item ids (HMAC of file id with a per-room secret) rather than raw file ids; group identifiers are never sent to visitors.
- **Rationale**: FR-009/011 and SC-002; non-enumerable ids reduce probing; effective grant still checked on every request.
- **Alternatives**: raw file ids (rejected: enumerable); precomputed ACL table (rejected: stale after moves; resolve at request time via the file cache path).
- A moved/deleted granted folder: grants are keyed by file id, so a folder moved outside the room subtree simply stops resolving (404). Listener cleans orphan grants.

## R5. Rendering, caching and watermarks
- **Decision**: Pages rendered with `OCP\IPreview` (PDF via existing PDF/Imaginary provider, Office via existing Office providers, images natively) into **unwatermarked** page images cached in `IAppData` keyed by `fileId + etag/mtime + page + size`. Each viewer request composites the watermark per viewer (GD/Imagick) after cache retrieval and returns with `Cache-Control: private, no-store`. The cache path is never routable.
- **Rationale**: FR-022, SC-003/004: sharing the heavy conversion between viewers while never sharing a watermarked page; etag in key prevents stale pages after a new version (FR-025).
- **Alternatives**: cache watermarked pages per visitor (rejected: storage blowup); client-side watermark overlay (rejected: removable, not a control).
- Watermark text template `{email}{group}{datetime}{room}`, escaped; diagonal, tiled, drawn into the pixels. Text selection/printing disabled in viewer via images + CSS (deterrent only, FR-024).
- Page count and per-page first render: conversion to PDF is done once per file version (queued pre-warm for large docs), then pages rasterised lazily.

## R6. Downloads
- **Decision**: Download grant on PDF/Office: server generates a watermarked PDF from the page images (or by stamping the converted PDF if a stamping library is available, R9), streamed with `StreamResponse`, never stored. Other types stream the original. View grant: no endpoint returns original or unwatermarked bytes (the render endpoint returns watermarked images only).
- Every download writes an activity event before streaming starts.

## R7. Activity, audit and webhook
- **Activity (deal team)**: own table `dataroom_events` (visitors have no uid, so the Activity app cannot attribute them), exposed via the room Activity tab and CSV export. CSV cells starting with `= + - @ \t \r` are prefixed with `'` (FR-028). Page views record page and dwell via heartbeat posts from the viewer; rapid page scraping shows as many `document.viewed` page entries.
- **Audit (FR-035)**: dispatch typed events handled by a listener in `admin_audit` (new `Actions/DataRoom`), following how `Sharing`/`Files` actions are logged; admin-setting changes logged the same way.
- **Webhook**: JSON body, `X-DataRoom-Signature: sha256=<HMAC>` when a secret is set, queued delivery via `QueuedJob`/`TimedJob` with 3 retries at ~1, 10 and 30 minutes (state in `dataroom_webhook_deliveries`). Secret stored encrypted via `ICrypto`, never returned by API.

## R8. Webhook SSRF protection (FR-031/032)
- **Decision**: `UrlGuard` accepts only http/https, resolves DNS, rejects loopback, private, link-local, cloud-metadata ranges unless the host/CIDR is on the instance-admin allow-list app config (`webhook_allowed_hosts`, empty default). Delivery uses `IClientService` (whose `DnsPinMiddleware`/local address check already guards redirects and DNS rebinding), with `allow_local_address` enabled only when the resolved target matches the allow-list; redirects limited (max 3), each hop re-validated; timeout 10 s; response body read capped at 1 KB.
- **Rationale**: reuses the core client's existing protections instead of re-implementing; guard on save, test and every delivery.
- **Alternatives**: global `allow_local_remote_servers` (rejected: broader than needed); no http (rejected: breaks on-prem).

## R9. Libraries for PDF/XLSX (OPEN, verify before implementation)
- `3rdparty` is an empty submodule in this checkout, so available PDF/XLSX libraries could not be confirmed. **Decision**: prefer already-vendored libraries (check `3rdparty/composer.json`); the index PDF and watermarked PDF can be built from rendered images with GD/Imagick plus a minimal PDF writer if nothing is vendored; XLSX can be written as a minimal OOXML zip with `ZipArchive`. Do not add a new dependency without verifying it on Packagist and discussing it in the ticket (AGENTS.md).
- Task: first implementation task is a dependency check; fallback above keeps the plan unblocked.

## R10. Room index numbering
- **Decision**: `dataroom_index_entries` stores per-room ordering (`parent_file_id`, `position`); hierarchical number is derived (1-based position chain), never stored, so it cannot go stale. New files appear at the end of their folder until editors reorder. Index PDF/XLSX is generated on demand from the viewer's filtered tree, cached per (room, index version, scope=group or team); numbering is computed over the full tree but gaps for ungranted items are avoided by numbering **within the filtered tree** for visitors, so numbers never reveal hidden siblings (FR-027, spec Story 6).
- A "regeneration" is a version counter bump invalidating the cache.

## R11. Lifecycle and background jobs
- `CloseExpiredRooms` TimedJob every 1 minute (jobs run at cron granularity; documented requirement of cron ≤5 min) closes rooms past deadline and `OpenScheduledRooms` opens on date. Per-request room-state check means access ends even if the job lags (spec assumption). Deadline stored UTC with owner's timezone name; displayed with zone.
- Deadline earlier than open date rejected on validation.

## R12. Permissions and scope
- Deal-team roles in `dataroom_team_members`; `PermissionService` maps role → capability matrix (admin: settings/groups/grants/webhook/lifecycle; editor: documents/index; viewer: activity read). Controllers call it as the first statement.
- Instance settings via `OCP\Settings\IDelegatedSettings` (delegable *Data rooms* admin section) stored with `IAppConfig`; app shipped disabled (`core/shipped.json` listed under neither `alwaysEnabled` nor default-enabled).
- **Suggested delivery split** (large feature): (1) schema + room/groups/grants + permissions, (2) visitor auth + NDA + sessions, (3) viewer/render/watermark/downloads, (4) teams, (5) index, (6) activity/audit/webhook, (7) lifecycle/settings/UI polish.

## R13. Frontend
- Vue 3 + `@nextcloud/vue`, built with the repo's existing Vite/webpack setup per app (follow `files_reminders` `src/`). Deal-team UI: Files action *Turn into data room* + room admin pages. Visitor UI: standalone public page (`PublicPage`), no Nextcloud chrome; strict CSP inherited from the framework.

## Implementation notes

### R9 Decision (T001)
- `3rdparty` is an empty submodule and no PDF or spreadsheet library is vendored in this checkout, so no new dependency was added and none was verified on Packagist.
- Decision: the GD/Imagick + minimal PDF writer + `ZipArchive` OOXML fallback. `MinimalPdfWriter` produces watermarked download PDFs from JPEG pages and the text-only index PDF; `XlsxIndexWriter` writes inline-string worksheets. If a PDF library is vendored later, only these two classes need to change.
- Page rasterisation uses Imagick for PDFs and `OCP\IPreview` (first page only) for other previewable types. Where neither is available a document is shown as a file card.

### Other decisions made during implementation
- Audit events (FR-035) reuse core's `CriticalActionPerformedEvent`, which `admin_audit` already handles, instead of a new `admin_audit` action class. Operation names are `dataroom.<entity>.<action>`.
- An empty *creator groups* setting means every user may create rooms.
- The visitor session cookie is HttpOnly, SameSite=Strict and Secure on https. The framework sets its path to the web root, so it is not narrowed to the app path; the cookie name is per room instead.
- Sign-in codes are never stored in plaintext: the database holds a hash, and the queued email job receives the code encrypted with `ICrypto`.
- Uninvited addresses get the same database work as invited ones (a code is hashed and stored, already marked used), but nothing is queued.
- Deal-team activity is attributed through `dataroom_events`; page views record one event per page request plus heartbeat events that carry the seconds.

### Delivery split (T101)
The change adds a new app with roughly 100 PHP classes, a Vue frontend and integration tests, which AGENTS.md treats as large and multi-subsystem. Open a discussion ticket before the first PR. Suggested PRs, in order, as in R12:
1. Schema, app skeleton, rooms, groups, grants, permissions (T001-T035 without the visitor parts).
2. Visitor sign-in, NDA, sessions, invitations (T036-T048).
3. Viewer, rendering, watermarks, downloads (T049-T059).
4. Bidder-lead team management (T060-T066).
5. Room index (T077-T083).
6. Activity, audit, webhook (T067-T076, T088).
7. Lifecycle, admin settings, polish (T084-T100).


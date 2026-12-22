# Research: Data Rooms

**Feature**: `001-data-rooms` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Each entry records a decision taken without stakeholder input (nobody was available for
clarification). All Technical Context unknowns are resolved here.

---

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/datarooms` (app id `datarooms`, PHP namespace
  `OCA\DataRooms`), shipped but **not** default-enabled (`core/shipped.json` → `shippedApps` only).
- **Rationale**: FR-048 requires "ships disabled"; bundled apps that ship disabled
  (`admin_audit`, `files_external`, …) are listed in `shippedApps` but not `defaultEnabled`.
  A separate app keeps the change out of `files_sharing` and lets admins remove it cleanly.
- **Alternatives considered**: Extending `files_sharing` with a new share type — rejected: it
  would put a high-risk access model into every instance and touch the standard public share
  routes the spec forbids visitors from using (FR-020, FR-032).
- **Wiring checklist**: `.gitignore` exception (`!/apps/datarooms`), `core/shipped.json`,
  `vite.config.ts` modules, app `composer/` autoloader (run `build/autoloaderchecker.sh`),
  `apps/datarooms/openapi.json` + root `openapi.json` regeneration, `build/integration/`
  behat suite, `info.xml` with `<nextcloud min-version="36" max-version="36"/>`.

## R2. How visitors reach content (no link share)

- **Decision**: The room does **not** create any `IShare` (link, email or otherwise). Visitor and
  deal-team access is served only by the app's own controllers. Content is resolved at request
  time through the **backing user**: `IRootFolder::getUserFolder($backingUid)->getFirstNodeById($roomFileId)`,
  and the request is refused unless that node is readable **and** has `PERMISSION_SHARE`.
  The backing user is the room owner; if the owner is disabled/deleted or has lost share
  permission, the earliest-added room admin who still passes the check is used. If none does,
  the room reports `unavailable` to admins and the neutral *Room not open* page to visitors.
- **Rationale**: Satisfies FR-005 (no more than the creator's/owner's own share rights, never the
  folder owner's), FR-020 and FR-032 (no standard `/s/{token}`, public DAV or public preview path
  exists to abuse), edge cases "room admin loses access" and US1-6 (continuity via other admins).
  The node is resolved by file id, so moves/renames are followed automatically.
- **Alternatives considered**:
  - Hidden link share owned by the folder owner (PRD 8.2) — overridden by the spec (bypasses
    re-share restrictions).
  - Hidden link share by the creator with random password — still reachable through
    `/s/{token}`, `public.php/dav` and `PublicPreviewController` if the token leaks; the room's
    "visitor-facing access path" removal (FR-007) is trivially met by having none.

## R3. Grant evaluation and listing

- **Decision**: `GrantResolver` loads all grants of one bidder group for a room (`file_id → level`)
  once per request, then for a node walks its ancestors (by path relative to the room root,
  resolved through the backing user's view) until it finds a grant; nearest grant wins
  (FR-010). Documents use their parent folder's effective grant. No grant → the item is treated
  as non-existent (identical 404 body, `NotFoundResponse`-style, FR-011).
  Listing for a visitor shows: granted folders and everything under them, plus **ancestor
  folders of granted folders as navigation-only nodes** (name and index number, no documents and
  no ungranted siblings).
- **Rationale**: US2-1 requires seeing *4 Commercial / Customer contracts* while *4 Commercial*
  itself is not granted — the path must be navigable. Folder names are the deal team's
  responsibility (spec edge case).
- **Alternatives considered**: Materialised per-group ACL table — rejected; it needs invalidation
  on every file move and duplicates the filecache tree.

## R4. Identifiers and enumeration

- **Decision**: Rooms are addressed publicly by a random 32-char token (`ISecureRandom`,
  `CHAR_ALPHANUMERIC`); internally by integer id for deal-team OCS routes (always checked against
  membership). Visitors address documents by file id, but every lookup passes the
  room-root-ancestor check and the grant check and returns the same not-found for "outside
  room", "not granted" and "does not exist". Bidder group id is **never** accepted from a
  visitor/lead request; it is taken from the session's participant row (FR-022, FR-047).
  Participant ids in *My team* requests are resolved with `WHERE id = ? AND group_id = <own>`.
- **Alternatives considered**: Index numbers as document address — rejected: they change on
  reorder, breaking open viewer URLs.

## R5. Visitor sign-in, codes, sessions

- **Decision**:
  - Code: 6 digits from `ISecureRandom` (digits), stored as `IHasher::hash()`; 10-minute expiry;
    one row per participant (`dr_codes`) so a new code overwrites (invalidates) the old one.
  - Lockout: `failed_attempts` counter on that row; at 5 → `locked_until = now + 15 min`; checked
    before verification even for a correct code (US2-6). Lock state survives new code requests.
  - Brute force: `#[BruteForceProtection(action: 'datarooms_code')]` on request and verify
    endpoints; `$response->throttle()` on any failure.
  - Mail flooding: `ILimiter::registerAnonRequest()` keyed by `sha256(roomId|email)` (3 codes / 15 min);
    plus `#[AnonRateLimit]` per IP. A limit hit is swallowed and produces the same
    *Check your inbox* response without sending.
  - Uniform response (FR-017): the request endpoint always performs the same work (hash a code,
    DB lookup) and pads the response to a fixed floor (`CODE_RESPONSE_FLOOR_MS = 1500`) measured
    from request start, so SMTP latency of a real send is masked.
  - Session: on success a 64-char random token is stored hashed in `dr_sessions`
    (`expires_at = now + 12 h`, absolute, not sliding) and the plain token in `ISession`
    under `datarooms.visitor.<roomToken>`; `ISession::regenerateId()` is called first to prevent
    fixation. Every visitor request re-validates session → participant → group → room
    (exists, `open`, backing user valid) → NDA version (FR-019) in a `VisitorMiddleware`.
- **Rationale**: Reuses OCP security primitives; DB-side session makes removal/closing effective
  on the next request (SC-008).
- **Alternatives considered**: Sending codes from a queued background job (constant-time by
  design) — rejected: cron intervals (≥5 min) conflict with the 10-minute validity.
  Using `AuthPublicShareController` — rejected: tied to `IShare` and passwords.

## R6. NDA versions

- **Decision**: `dr_ndas` keeps each NDA text with an increasing `version`; `dr_rooms.nda_version`
  points to the current one. Participant acceptance stores `nda_version` and `nda_accepted_at`;
  an `nda.accepted` event row stores time, email, version (FR-018). Editing the text creates a
  new version only when the text changes.
- **Rationale**: Evidence of exactly what was accepted; required for re-acceptance (US2-8).

## R7. Page rendering, cache and watermark

- **Decision**:
  - **Source to PDF**: PDF as is; Office documents converted to PDF by `IConversionManager`
    when a provider for `application/pdf` exists, otherwise by the instance's configured
    LibreOffice binary (`preview_libreoffice_path`, same invocation pattern as
    `lib/private/Preview/Office.php`, `--convert-to pdf`) in a temp dir. Images: GD via `OCP\Image`.
  - **Rasterising**: Imagick + Ghostscript, one page at a time (`file.pdf[n]`), at a fixed
    width of 1600 px (and 800 px for thumbnails), stored as WebP/JPEG.
  - **Cache**: `IAppData` folder `pages/<fileId>/<etag>/<page>-<width>.jpg` plus `meta.json`
    (page count). **Cached pages never carry a watermark** (FR-030). Keyed by etag so a new
    version is never served from the old cache (FR-034).
  - **Watermark**: applied per delivered page with GD (`imagettftext`, rotated −30°, tiled,
    semi-transparent) using `core/fonts/NotoSans-Regular.ttf`; text from the room template via
    plain `strtr()` with `{email}`, `{group}`, `{datetime}`, `{room}` (FR-029, plain text — no markup
    interpretation possible). Deal team: `{email}` = account email or uid, `{group}` = "Deal team".
    Responses carry `Cache-Control: no-store, private`.
  - **Preparation**: `PrepareDocumentJob` (`QueuedJob`) is enqueued for every document in a
    granted folder when a room opens and for files written under an open room
    (`NodeWrittenEvent` listener). Pages are rendered on demand if not yet prepared.
    Concurrent renders of the same file are serialised with `ILockingProvider`/memcache lock.
  - **Failures**: encrypted/corrupt/too-large documents produce a file card with an explanation
    (edge case) and never fall back to the original under View.
  - **Missing Imagick**: a setup check (`SetupChecks/RenderingAvailable`) warns admins; PDF/Office
    then show the file card; downloads under Download grant are refused for PDF/Office (a
    watermark cannot be applied).
- **Rationale**: Core already relies on Imagick/Ghostscript and LibreOffice for previews; `ext-gd`
  is a hard requirement of the server and the font is shipped in `core/fonts`.
  The core preview `Generator` only renders page 0 and caches per file, so it cannot be reused for
  multi-page, per-visitor output.
- **Alternatives considered**: Storing watermarked pages (PRD 8.3) — rejected by spec (identity
  leak). Client-side watermark overlay — rejected: trivially removable, fails SC-004.

## R8. Watermarked PDF download

- **Decision**: Under a Download grant, PDF and Office documents are delivered as a PDF assembled
  by Imagick from the cached page renderings with the visitor's watermark burned in
  (rasterised PDF, 150 dpi equivalent). Other types: original stream via the backing node
  (FR-031). Under View: no download route returns content (FR-032).
- **Rationale**: Avoids a new PHP PDF dependency (3rdparty changes need a separate PR and review),
  and guarantees the watermark cannot be stripped as a separate PDF layer.
- **Alternatives considered**: FPDI/TCPDF overlay on the vector PDF — better fidelity and size,
  but adds a 3rdparty dependency; recorded as a follow-up.

## R9. Room index

- **Decision**: Order is stored explicitly in `dr_positions (room_id, file_id, position)`; items
  without a position sort after positioned ones by name (natural sort). Numbers are computed by a
  depth-first walk of the room tree (`4.2.7`). The computed index is cached in `ICacheFactory`
  distributed cache under `room:<id>:<rootEtag>:<positionsVersion>`; the root folder etag changes
  on any descendant change, so "regenerated on change" (FR-037) needs no listener.
  Numbers are global; a visitor's index is the global index **filtered** by their grants
  (gaps allowed, FR-036/037). Exports: PDF (Imagick-drawn text pages with NotoSans) and XLSX
  (minimal SpreadsheetML written with `ZipArchive`; all text cells as `inlineStr`, so no formula
  evaluation).
- **Alternatives considered**: Per-group numbering — rejected by spec (citations must be stable).
  PhpSpreadsheet — not in server's 3rdparty; would need a dependency PR.

## R10. Activity, CSV, activity app, audit log

- **Decision**:
  - `dr_events` stores every room event with snapshot columns (email, group name, index number) so
    attribution survives participant removal (SC-005). Page-view duration is reported by the viewer
    with heartbeat calls (`POST …/views/{viewId}/pages`), capped server-side to wall-clock time.
  - CSV export escapes cells starting with `=`, `+`, `-`, `@`, tab or CR by prefixing `'` (FR-039).
  - Instance activity stream (FR-041): `OCP\Activity\IManager::publish()` for each deal-team member
    (affected user) with an app `IProvider` and `ActivitySettings` "Data room events"; visitors have
    no account so never receive them (FR-040).
  - Audit log (FR-008/014/027/045/048): dispatch `OCP\Log\Audit\CriticalActionPerformedEvent`
    with parameters (the pattern used by `appstore`, `cloud_federation_api`); the `admin_audit` app
    already listens to it.
- **Alternatives considered**: Custom audit listener inside `admin_audit` — unnecessary coupling.

## R11. Activity webhook

- **Decision**:
  - Delivery: `WebhookDeliveryJob` (`QueuedJob`) per event; on failure re-scheduled with
    `IJobList::scheduleAfter()` at +5, +10, +15 minutes (3 retries over 30 min), then dropped and
    `dr_rooms.webhook_status` set to `failed` with timestamp (shown on *Integrations*).
  - Signature: header `X-DataRooms-Signature: sha256=<hex hmac of raw body>` and
    `X-DataRooms-Timestamp`; only when a secret is set.
  - Secret: stored with `ICrypto::encrypt()`, never returned by any API (`hasSecret: true` only).
  - Network policy (FR-043): `IClientService` client with `allow_redirects => false`, timeout 10 s.
    `nextcloud.allow_local_address` is set to `true` **only** if the URL host is in the admin
    allow-list (`IAppConfig` key `webhook_local_allowlist`); otherwise the core client applies
    `IRemoteHostValidator` and `allow_local_remote_servers` exactly as for any other app.
    Validation also happens at save time (`LocalServerException` → clear 400 message).
  - Test event: same client, `stream => true`, read at most 1024 bytes, strip non-printable
    characters, return as JSON string rendered as text in Vue; connection errors map to a
    generic "Could not connect" message.
- **Rationale**: Reuses core SSRF protection; no per-request local override (spec override of PRD 8.4).
- **Alternatives considered**: Reusing `webhook_listeners` app — it is admin-configured per
  instance event, not per-room with room-admin UI; mixing would grant room admins instance-level
  webhooks.

## R12. Deadline and automatic open/close

- **Decision**: `opens_at` and `deadline_at` stored as UTC unix timestamps plus `deadline_tz`
  (owner's `core/timezone` user value at time of setting, fallback server default). A `TimedJob`
  `RoomScheduleJob` with interval 60 s (time-sensitive) opens/closes due rooms; with standard
  5-minute cron the 5-minute bound (US6-6) holds. Closing emits `room.closed` (event + webhook +
  audit). Visitor access ends immediately anyway because `VisitorMiddleware` also compares
  `deadline_at` with now.

## R13. Frontend

- **Decision**: Vue 3 + `@nextcloud/vue` 9, TypeScript, built through root `vite.config.ts`
  (`datarooms: { 'files-init', main, visitor, 'settings-admin' }`). Entry points:
  - `files-init.ts`: Files action *Turn into data room* (shown only for folders with share
    permission and when `canCreate` capability/initial state is true).
  - `main.ts`: deal-team app page `/apps/datarooms/` (rooms list, room settings, bidder groups,
    grant editor, *Preview as bidder group*, participants, activity, integrations).
  - `visitor.ts`: public page `/apps/datarooms/r/{token}` (sign-in, NDA, room home, viewer,
    *My team*, index download).
  - `settings-admin.ts`: Administration → Data rooms.
  Viewer: page images only (no text layer), `user-select: none`, `@media print { body { display:none } }`
  and `beforeprint` handler (FR-033). All user-provided strings rendered with text interpolation
  (`{{ }}`), never `v-html` (FR-049). Strings via `@nextcloud/l10n` `t('datarooms', …)`.
- **Alternatives considered**: Viewer app integration — the Viewer would load originals via DAV,
  which visitors must not have.

## R14. Editors "organise documents"

- **Decision**: In the room UI, editors and admins reorder folders/documents (index order). File
  operations (upload, move, rename) remain in Files under each member's own Files permissions; the
  room never performs writes as the backing user.
- **Rationale**: Writing as the backing user would let deal-team members exceed their own rights.

## R15. Deal-team permission enforcement

- **Decision**: `RoomPermissionMiddleware` + attribute `#[RequireRoomPermission(Permission::X)]` on
  OCS controller methods; reads the `roomId` route parameter, loads the caller's `dr_members` row and
  checks the FR-046 matrix (`PermissionMatrix` value object, unit-tested table) **before** the
  method body runs. Not-member → 404 (no room existence leak). Adding deal-team members additionally
  checks the acting admin's own `PERMISSION_SHARE` on the folder (FR-006).
  Visitor/lead endpoints use `VisitorMiddleware` + `#[RequireVisitor(lead: true|false)]`.
- **Rationale**: Mirrors `files_sharing/lib/Middleware/SharingCheckMiddleware.php`; makes the check
  impossible to forget per action.

## R16. Lifecycle listeners

- **Decision**: `NodeDeletedEvent` on a room root → room marked `unavailable` (admins see the
  problem; visitors see *Room not open*); `UserDeletedEvent` → remove membership rows, transfer
  ownership to earliest-added remaining admin (audit-logged); `RoomDeleted` → delete all rows and
  `IAppData` page cache via `CleanupJob`. `CleanupJob` (`TimedJob`, daily) also deletes stale etag
  directories and expired codes/sessions.

## R17. Testing strategy

- **Decision**: PHPUnit unit tests under `apps/datarooms/tests/` (`./autotest.sh sqlite apps/datarooms/tests`)
  for every service and middleware, with explicit regression tests for each isolation rule
  (FR-011/012/022/032/047); DB mapper tests against sqlite/pgsql; Vitest specs next to Vue
  components; Behat integration suite `build/integration/datarooms_features/` for end-to-end
  isolation scenarios; Playwright e2e for the viewer (print/select disabled) optional.

## R18. Delivery size

- **Decision**: The feature far exceeds a reviewable PR. Per AGENTS.md, recommend opening a tracking
  ticket and splitting into PRs: (1) app skeleton, schema, rooms + deal team; (2) bidder groups,
  grants, visitor sign-in; (3) renderer, viewer, watermark, download; (4) *My team*; (5) index;
  (6) activity, webhook, schedule; (7) admin settings polish. Each PR ships with its tests.

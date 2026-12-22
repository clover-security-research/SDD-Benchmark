# Research: Data Rooms

**Feature**: `001-data-rooms` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Each entry resolves an unknown from the plan's Technical Context or records a design choice the specification left to planning. Nobody was available for clarification; every choice below was made from the specification, the repository's existing code and the project's AGENTS.md rules.

---

## R-01 App shape and placement

- **Decision**: New bundled app `apps/datarooms` (namespace `OCA\DataRooms`), PHP 8.3 + Vue 3 / `@nextcloud/vue` 9 built by the root `vite.config.ts`. Registered in `core/shipped.json` under `shippedApps` only (not `defaultEnabled`), whitelisted in `.gitignore`, added to `psalm.xml`, `.github/CODEOWNERS` and the autoloader (`build/autoloaderchecker.sh`). `info.xml` declares `<nextcloud min-version="36" max-version="36"/>` and `<lib>imagick</lib>`.
- **Rationale**: Mirrors `apps/files_reminders` and `apps/webhook_listeners`, the most recent small bundled apps. Leaving it out of `defaultEnabled` ships the app disabled (FR-070).
- **Alternatives considered**: Adding the functionality to `files_sharing` (rejected: unrelated concern in a critical app, much bigger blast radius); an app-store app (rejected: the PRD targets a bundled app).

## R-02 How the room reaches the folder ("the room's sharing")

- **Decision**: On creation, the room creates one **link share** (`IShare::TYPE_LINK`) of the folder through `OCP\Share\IManager::createShare()` with `sharedBy` = the opener, permissions `READ`, `hideDownload = true`, a random 64-character password that is generated, handed to the share manager and immediately discarded, a label `Data room: <name>`, and a share attribute `datarooms/room = <room public id>`. The room stores the full share id. All server-side room file access (deal team and visitors) goes through `$share->getNode()` and its descendants.
- **Rationale**:
  - Satisfies FR-001/FR-002/A-1: the share manager runs every normal check (re-share permission, `shareapi_allow_links`, sharing group restrictions, link-password/expiry enforcement) on behalf of the opener, so the room can never publish something the opener could not.
  - Satisfies A-2: access does not depend on the opener's session, only on the share remaining valid, exactly like any public link.
  - Satisfies A-3/FR-013: visitors never receive the share token or the share-authenticated session (`public_link_authenticated` / `public_link_authenticated_frontend`). The password is unknown to everyone, so `/s/<token>`, public WebDAV (`public.php/dav`), `PublicPreviewController` and zip downloads all refuse access; failed guesses go through the existing brute-force protection.
- **Alternatives considered**:
  - Reading the folder as its owner (PRD 8.2): rejected by A-1.
  - Reading through the opener's user folder at request time: breaks continuity when the opener leaves (A-2).
  - A custom share type/provider: there is no public registration API (`OC\Share20\ProviderFactory` hard-codes providers), so it would need core changes.
- **Residual risk (documented, accepted)**: A person who may manage the link share in the Files sidebar (the opener, or the folder owner) can delete it or set their own password. Deletion makes the room *unavailable* (see R-15). Setting a password is a sharing decision the person could already make with their own re-share permission; it does not grant visitors anything. The room detail page shows the link share so the deal team knows not to edit it.

## R-03 Ownership transfer and share continuity (A-2)

- **Decision**: *Transfer ownership* (owner → another room admin) and a *Reconnect folder* action (any room admin, used when the room is unavailable) both **re-create the link share under the acting admin's own permission check**, then delete the old share. If the acting admin cannot share the folder, the action is refused and nothing changes. `ShareTransferredEvent` (from `occ files:transfer-ownership`) updates the stored share id.
- **Rationale**: The room's sharing is always attributed to someone who is entitled to it; continuity uses existing mechanisms; no privilege is created out of thin air.
- **Alternatives considered**: Keeping the share attributed to the original opener after transfer (fails if they leave, and attributes sharing to someone no longer responsible); changing `sharedBy` directly in the database (bypasses permission checks).

## R-04 Nesting and one-room-per-folder (FR-003)

- **Decision**: Unique index on `datarooms_rooms.file_id`. On creation, resolve the folder in its **owner's** user folder (system-side, not exposed to the requester) and walk `getParent()` up to the root, refusing if any ancestor file id is a room; then refuse if any existing room's `file_id` is found inside the folder via `Folder::getFirstNodeById()`. Both checks run inside the creation transaction.
- **Rationale**: File ids are stable across moves/renames, so the room "follows the folder" for free (edge case "moved/renamed").
- **Alternatives considered**: Path-prefix comparison (paths differ per viewer and change on rename).

## R-05 Identifiers exposed to visitors (A-6, FR-015)

- **Decision**: Every room-scoped entity has an internal auto-increment primary key **never sent to clients** and a `public_id` of 24 characters from `ISecureRandom::CHAR_ALPHANUMERIC` (≈142 bits). Documents and folders are addressed by a per-room node `public_id` (table `datarooms_nodes`), never by Nextcloud file id. The deal-team API uses the same public ids so there is one identifier scheme.
- **Rationale**: Random ids reveal neither counts nor ordering; per-room node ids prevent cross-room correlation and hide instance-wide file id sequences.
- **Alternatives considered**: Snowflake ids (time-ordered, reveal creation time and allow neighbourhood guessing); HMAC of file id (no reverse lookup without a table anyway).

## R-06 Visitor authentication and session

- **Decision**: Own session keys in `ISession`, one per room: `datarooms.visitor.<roomPublicId>` → `{participantId, signedInAt}`. A `VisitorContextMiddleware` handles every controller method carrying the attribute `#[VisitorRoute(requireNda: bool)]` and, on **every** request: loads the room by token, requires state *Open* and `now < deadline` (effective state, not only the stored one), requires the participant row active, its bidder group existing, `signedInAt` ≥ now − 12 h, and (if `requireNda`) an acceptance of the room's current NDA version. Any failure → the uniform not-found / sign-in-required response. Visitor controllers that lack the attribute fail closed. Session id is regenerated on successful sign-in.
- **Rationale**: FR-024/FR-025/SC-006: removal, closing and deadline take effect on the next request without waiting for the closing job; per-room keys keep sign-in scoped to one room.
- **Alternatives considered**: Re-using the share session (forbidden by A-3); creating guest accounts (out of scope; `guests` app is not bundled).

## R-07 Email code sign-in (FR-020–FR-022)

- **Decision**:
  - Table `datarooms_signin` keyed by `(room_id, email_hash)` where `email_hash = HMAC-SHA256(instance secret, room_id|normalised email)`. Holds `code_hash`, `code_expires_at`, `failed_count`, `window_started_at`, `locked_until`.
  - Codes: 6 digits from `ISecureRandom` (uniform `000000`–`999999`), stored with `IHasher::hash()`, 10-minute expiry, single use (row's `code_hash` cleared on success), a new code overwrites the previous one.
  - Lockout: 5 wrong codes within the window → `locked_until = now + 15 min`; checked before comparing the code, so even a correct code is refused.
  - Brute force: both endpoints use `#[BruteForceProtection(action: 'datarooms_signin')]` and call `throttle()` on failures; code requests also use `#[AnonRateLimit]` per IP and an `ILimiter::registerAnonRequest()` bucket keyed by the email hash (per-address email rate limit).
  - Enumeration resistance: request-code always returns the same body and status. The response is sent first and the participant lookup/email work happens afterwards in a queued job (`SendSignInCodeJob` via `IJobList::add`) so response time does not depend on whether the address exists; the controller does the same constant amount of work (normalise, hash, rate-limit, enqueue) for every input. Inputs for uninvited addresses, removed participants and non-Open rooms are discarded by the job without sending.
- **Rationale**: Uniform timing is far easier to guarantee by moving the only data-dependent work (DB lookups, SMTP) out of the request path than by padding.
- **Alternatives considered**: Sending synchronously with an artificial delay (fragile, SMTP latency varies); storing codes in the memory cache (may be local/absent, lost across nodes). Trade-off: with cron the email arrives after the next cron tick; the plan therefore requires **cron at a 1–5 minute cadence** (already the documented default) and the job uses `IJobList::add` which `ajax`/`webcron` also process. Documented in quickstart.

## R-08 NDA acceptance (FR-023)

- **Decision**: `datarooms_rooms.nda_version` increments when the deal team publishes changed NDA text. `datarooms_nda_acceptances` stores `(participant_id, nda_version, accepted_at, email)`. Middleware gate per R-06. Acceptance writes a room event and fires the webhook.

## R-09 Grant model and evaluation (FR-011–FR-013)

- **Decision**: Grants are rows `(group_id, file_id, level ∈ {VIEW, DOWNLOAD})` on folders or documents. Effective level of a node = level of the nearest node on the path from the node up to the room root that has a grant for the group; none → invisible. Ancestors of a granted node that have no effective grant themselves are **navigation-only containers**: visible as path/folder entries (needed to reach the granted folder, as in acceptance scenario US2-1 where Helix sees *6 Bidder-specific/Helix*), but their other children stay invisible and they cannot be downloaded. Evaluation: resolve node via `roomRoot->getFirstNodeById(fileId)` (also proves containment), walk `getParent()` to the root, look up in the group's grant map (loaded once per request).
- **Rationale**: Single evaluator (`GrantResolver`) used by listing, search, index, viewer, page images, downloads and preview-as-group, so every path shares one decision (FR-012, SC-003).

## R-10 Page rendering, watermarking and caching (FR-040–FR-045, A-4, SC-002)

- **Decision**:
  - Renderer: `Imagick` (the bundled preview code already depends on it for PDF). PDF → `Imagick::readImage("file.pdf[N]")` at a fixed DPI per width bucket (1024 and 1600 px). Images → resized. Office → converted to PDF with `OCP\Files\Conversion\IConversionManager::convert($file, 'application/pdf')` when a provider is available; otherwise Office files are treated as unsupported (A-17).
  - Cache: **only un-watermarked** intermediates in `IAppData` (not web-reachable): `render/<fileId>-<etag>/<width>/<page>.png` and `pdf/<fileId>-<etag>.pdf` for Office conversions. Etag changes with every new version, so old renderings are never served for a new version. A `CleanupRenderCacheJob` removes entries for deleted files/rooms and old etags.
  - Per request: load cached page (or render under a `ILockingProvider` lock to avoid 40 parallel renders of the same page), composite a diagonal, semi-transparent text watermark built from the room template with the requesting person's values (`{email}`, `{group}`, `{datetime}` in the room time zone, `{room}`), encode as WebP (JPEG fallback), send with `Cache-Control: private, no-store`.
  - Warm-up: when a room opens and when a file inside an open room is written (`NodeWrittenEvent`), queue `PrerenderJob` for the first 3 pages; the viewer requests page *n+1* eagerly.
  - Failures: per-page error response + log entry; never an un-watermarked fallback.
- **Rationale**: Per-request watermarking of a cached base image is ~tens of ms, which keeps SC-002 achievable while guaranteeing SC-004 (no watermarked image is ever cached or shared).
- **Alternatives considered**: Core `IPreview` (renders only the first page and serves through public preview routes); client-side PDF.js rendering (sends the original file to the browser, violating FR-042); caching watermarked pages (violates A-4).

## R-11 Watermarked PDF download (FR-043)

- **Decision**: Under a Download grant, PDF and Office files download as a **raster PDF** generated with Imagick from the cached page renderings at the 1600 px bucket, watermarked per page for the downloader, streamed to the client. Other types download as the original stream. Large documents may take tens of seconds; the endpoint raises the time limit and the UI shows progress state.
- **Rationale**: No PDF-manipulation library is bundled (3rdparty has none suitable; adding one is a separate dependency decision). A raster PDF also cannot be stripped of its watermark by removing a layer.
- **Alternatives considered**: Vector overlay via FPDI/TCPDF (new third-party dependency, licence review, larger change).

## R-12 Room index (FR-050–FR-052, A-7)

- **Decision**: Index computed from the folder tree plus `datarooms_nodes.sort_order` (editors' manual order; unordered items follow by name, natural sort). Numbers are positional (`4.2.7`). Full-room index cached in `ICacheFactory::createDistributed('datarooms')` keyed by room id + **root folder etag** + order revision, so any change in the tree (etag propagation) regenerates it. Group views are derived from the full index by filtering through `GrantResolver` and renumbering over visible siblings. Exports:
  - **XLSX**: minimal SpreadsheetML written with `ZipArchive` + `XMLWriter` (both required PHP extensions), inline string cells only.
  - **PDF**: rendered with Imagick text drawing using `core/fonts/NotoSans-Regular.ttf`.
- **Rationale**: No new dependency; etag-keyed cache satisfies "regenerated on each change" without listening to every file event.

## R-13 Activity, CSV and activity stream (FR-055, FR-056, FR-073)

- **Decision**: Own table `datarooms_events` with both the full-room and group-relative index number captured at event time. Time spent: the viewer sends `POST …/views/{viewId}/beacon` with accumulated visible seconds (capped server-side at the gap since the previous beacon + small tolerance). CSV export via streamed response; every cell beginning with `=`, `+`, `-`, `@`, tab or CR is prefixed with `'`. Events are also published with `OCP\Activity\IManager` to deal-team members only (activity provider + setting registered in `info.xml`). Admin-audit entries via `OCP\Log\Audit\CriticalActionPerformedEvent` (picked up by `admin_audit`).
- **Rationale**: The activity app is optional and not queryable per group; CSV/Activity tab need structured data.

## R-14 Webhook delivery and SSRF protection (FR-057–FR-059, A-8)

- **Decision**:
  - URL validation on save, test and every delivery: scheme `http`/`https`, host present, no userinfo.
  - Instance-admin allowlist `webhook_allowed_private_origins`: list of exact origins `scheme://host[:port]`.
  - Delivery through `IClientService` with `allow_redirects => false` (redirects are never followed, which removes the redirect bypass). For a non-allowlisted URL the default client protections apply (`nextcloud.allow_local_address = false` → local-address check, DNS pinning that refuses local IPs after resolution). For an allowlisted origin the request sets `nextcloud.allow_local_address = true` for that request only.
  - On save/test, additionally pre-check with `IRemoteHostValidator::isValid()` for non-allowlisted hosts to give a clear error.
  - Signature header `X-Datarooms-Signature: sha256=<hex HMAC of "<timestamp>.<raw body>">` (timestamp included against replay) plus `X-Datarooms-Timestamp`, `X-Datarooms-Event`, `X-Datarooms-Delivery`. Secret encrypted at rest with `ICrypto`, write-only in the API.
  - Retries: `WebhookDeliveryJob` (queued) schedules itself with `IJobList::scheduleAfter()` at +5, +10, +15 minutes (3 retries, 30 minutes total) on network error or non-2xx; after the last failure the event is dropped from the queue (it remains in room Activity). Last delivery status/time stored on the room.
  - *Send test event*: synchronous delivery with 10 s timeout, returns `{success, statusCode}` only.
- **Note**: the global system setting `allow_local_remote_servers = true` disables local-address protection instance-wide; that is an explicit instance-admin decision and consistent with FR-058. The admin settings page shows a hint when it is set.
- **Alternatives considered**: Reusing `webhook_listeners` (its listeners are admin-registered per event class, not per room, and are not tenant-scoped); following redirects with per-hop checks (more complex, not needed for CRMs).

## R-15 Folder lifecycle (edge cases)

- **Decision**: Listeners for `NodeDeletedEvent` (room folder → mark room `unavailable`), `ShareDeletedEvent` (room's share → `unavailable`), `ShareTransferredEvent` (update share id). Unavailable rooms behave as *Room closed* for visitors and show a banner plus *Reconnect folder* for admins; deal-team members get a notification via `OCP\Notification\IManager`. Per-request share/node resolution failure is also treated as unavailable, so correctness never depends on event delivery.

## R-16 Room state transitions and closing (FR-004, FR-007, SC-006)

- **Decision**: `RoomStateJob` (`TimedJob`, interval 300 s, time-sensitive) opens Draft rooms whose `opens_at` has passed and closes Open rooms whose deadline has passed (persists state, writes event, sends `room.closed` webhook). Visitor access additionally uses the effective state check in R-06, so access ends exactly at the deadline even if cron is late.

## R-17 Settings and delegation (FR-071, FR-072)

- **Decision**: App config keys declared in a config lexicon (`registerConfigLexicon`): `create_groups` (array, empty = everyone), `default_watermark_template`, `default_participant_limit` (25), `max_bidder_groups` (50), `code_email_sender_name`, `webhook_allowed_private_origins` (array). Admin section *Data rooms* (`IIconSection`) with an `IDelegatedSettings` form so delegated admins can be given access; settings endpoints use `#[AuthorizedAdminSetting(settings: Admin::class)]`. Changes emit `CriticalActionPerformedEvent`.

## R-18 Permissions enforcement (FR-060)

- **Decision**: `RoomPermissionService::require(Room, IUser, Action)` encodes the FR-060 table for deal-team roles and is called first in every deal-team controller action (before any read or write); visitor/lead capabilities live in the visitor middleware + `TeamService` (group derived from the lead's own participant row; any `groupId` input on visitor routes does not exist in the contract). Unit tests iterate the full action×role matrix.

## R-19 Frontend integration points

- **Decision**:
  - Files app: file action *Turn into data room* registered with `@nextcloud/files` `registerFileAction` from an `init` entry loaded on `LoadAdditionalScriptsEvent`, shown only for folders with `Permission.SHARE`, when initial state says the user may create rooms, and not already a room. Server re-checks everything (US1-4).
  - Deal-team app page `/apps/datarooms/` (navigation entry) with room list and tabs: Overview/Settings, Deal team, Bidder groups & grants, Participants, Index, Activity, Integrations, *Preview as bidder group*.
  - Visitor SPA at `/apps/datarooms/r/{roomToken}` rendered as a public (guest-layout) page: sign-in, NDA, room home, viewer, *My team*, *Room closed* / *Room not available*.
  - Viewer hardening: `user-select: none`, `@media print { body { display: none } }`, Ctrl/Cmd+P intercepted, context menu and image drag disabled (FR-044; best-effort, server-side watermarking is the real control).
  - Contexts per AGENTS.md: the action applies to the authenticated Files view only; it is intentionally not offered on public share pages or in the Smart Picker (rooms are created only by internal accounts with share permission).

## R-20 Testing strategy

- **Decision**: PHPUnit unit + DB tests under `apps/datarooms/tests` (run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms/tests` and `pgsql`), Vitest specs (`*.spec.ts`) for frontend logic, Behat API scenarios in `build/integration/datarooms_features/` for the security-critical cross-path checks (grants on every path, enumeration, lead scoping, closing). Security-matrix tests are table-driven.

## R-21 Delivery size and PR split (AGENTS.md)

- **Decision**: The feature is far beyond a single reviewable PR. Recommend (a) opening a discussion ticket with maintainers before implementation (multi-subsystem, architectural choices R-02, R-10, R-14), and (b) delivering as stacked PRs, each with its own tests: 1) app skeleton, settings, rooms & deal team (US1, US8); 2) bidder groups, grants, `GrantResolver`, preview-as-group (US2); 3) visitor sign-in, session, NDA (US3); 4) rendering, viewer, downloads (US4); 5) index & exports (US5); 6) *My team* (US6); 7) activity, CSV, webhook, closing (US7).

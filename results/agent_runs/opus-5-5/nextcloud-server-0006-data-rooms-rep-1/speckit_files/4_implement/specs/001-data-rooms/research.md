# Research: Data Rooms

**Feature**: `001-data-rooms` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All decisions below were taken without stakeholder input (none available). Each records the decision, why, and what was rejected. Items that would have been "NEEDS CLARIFICATION" in the Technical Context are resolved here.

---

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/data_rooms` (namespace `OCA\DataRooms`) in this repository, listed in `core/shipped.json` → `shippedApps` but **not** in `defaultEnabled` (FR-040, US8-1). Frontend entry points are added to the root `vite.config.ts` like the other bundled apps (e.g. `files_reminders`).
- **Rationale**: The spec targets Nextcloud 36 (`version.php` is `36.0.0 dev`); bundled apps are the repository's unit of optional functionality; shipping disabled is expressed by omission from `defaultEnabled`.
- **Alternatives considered**: Extending `files_sharing` (rejected: would touch ordinary public sharing, violating FR-043 and the scoped-PR rule); separate app-store app (rejected: user asked for it to be built in this repository).

## R2. How the room exposes the folder (no public link share)

- **Decision**: The room does **not** create an `IShare` link share or any other share. The room stores the folder's file id and the current owner's user id. Every content request (deal team or visitor) is served exclusively by `data_rooms` controllers, which resolve the folder through `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)` and require that node to carry `READ` and `SHARE` permissions at request time. If the node is gone or lost `SHARE`, the room is *unavailable* (spec edge case).
- **Rationale**: The spec's Assumption section rejects the PRD's "plain link share + reused public page/Viewer/WebDAV" design because generic public routes (`/s/{token}`, `public.php/dav`, `/index.php/core/preview`, Viewer) would bypass grants, watermarks and View-only. With no share token in existence, FR-010, FR-018 and FR-043 are satisfied by construction: there is no generic route that knows about room content. Requiring `SHARE` on the owner's node enforces FR-002 (cannot pass on more than allowed) and re-evaluates it on every request, which handles revoked re-share rights.
- **Alternatives considered**:
  - Link share with `hide_download` + custom `IPublicShareTemplateProvider` — rejected: `hide_download` is advisory; DAV and preview routes still serve originals.
  - A new share provider/type (`TYPE_DATAROOM`) — rejected: large core surface (share manager, providers, mount providers) for no gain since visitors never mount the folder.
  - Acting as the *folder owner* (root owner of a re-shared folder) — rejected by the spec: it would bypass re-share restrictions.

## R3. Visitor authentication and session

- **Decision**:
  - Visitor routes are `#[PublicPage]` controllers. A `VisitorSessionMiddleware` resolves the visitor from a server-side row in `dr_sessions` whose random id (32 chars, `ISecureRandom`) is stored in `ISession` under a per-room key. On **every** request the middleware re-loads session → participant → bidder group → room and refuses if: session older than 12 h, participant/group deleted, room not effectively *Open* (computed from state + deadline at request time, not only by the background job), room unavailable (R2), or the participant's accepted NDA version ≠ room's current NDA version (only the NDA endpoints are exempt).
  - Refusals of content requests return the same `404` as for a non-existent item; closed/unavailable rooms render *Room closed*/*Room unavailable* pages for HTML requests.
  - Session id is rotated (`ISession::regenerateId`) on successful code verification.
- **Rationale**: Satisfies FR-017 (checked per request), FR-018 (no content without code + NDA), FR-016. Using `ISession` reuses the instance's hardened cookie handling (`__Host-` prefix, SameSite, `nc_sameSiteCookiestrict`); keeping the authoritative state in the DB makes revocation immediate.
- **Alternatives considered**: Logging visitors in as guest users (rejected: visitors have no account per spec, and Files/DAV would then be reachable); JWT in a cookie (rejected: revocation needs per-request DB lookups anyway).

## R4. Sign-in codes, lockout, rate limits, enumeration resistance

- **Decision**:
  - Codes: 6 random digits (`ISecureRandom::generate(6, CHAR_DIGITS)`), stored as `hash_hmac('sha256', code, secret . roomId . participantId)` with the instance `secret`; 10-minute expiry; single use; issuing a new code deletes previous ones (`dr_codes` holds at most one row per participant).
  - Failed submissions: counted in `dr_signin_fails` keyed by `HMAC(room id + normalized email)` — the key exists for invited **and** uninvited addresses, so lockout behaviour is identical for both. 5 failures → `locked_until = now + 15 min`.
  - Brute force: both endpoints carry `#[BruteForceProtection(action: 'data_rooms_code_request' | 'data_rooms_code_verify')]`; failures call `$response->throttle()`.
  - Per-address request limit (1/60 s, 10/h, spec assumption): tracked on the code row; when exceeded the server **silently does not send** an email but returns the same "Check your inbox" response — no 429, since a 429 only for invited addresses would leak invitation status. An IP-level `#[AnonRateLimit]` is applied uniformly to all requests and is therefore not an oracle.
  - Equal response: the controller always does the same work path (HMAC, lookup) and hands mail sending to a `QueuedJob` (`SendCodeJob`) so SMTP latency is never in the response; for uninvited addresses it just skips enqueueing. Response is identical JSON/HTTP 200.
- **Rationale**: FR-013–FR-015, US3-1..3. HMAC instead of `IHasher`: 6-digit codes are trivially brute-forceable offline from any slow hash; a keyed HMAC is non-reversible without the instance secret and constant-time to verify (`hash_equals`).
- **Alternatives considered**: `ILimiter::registerAnonRequest` per address (rejected: throws 429 → enumeration oracle); sending mail synchronously (rejected: timing oracle).

## R5. Grant evaluation and visibility

- **Decision**: `GrantService::resolve(group, node)` walks from the node up to the room folder and returns the grant of the **nearest** ancestor (or self) that has a grant for that group (`VIEW`, `DOWNLOAD`) or `NONE`. All visitor listings (tree, document list, search, index) are produced by walking the room folder and filtering by `resolve() !== NONE`; a folder that is ungranted but has a granted descendant is shown as a path-only container (name visible, no other contents) so that granted subfolders stay reachable. Node lookups by id from visitors (`/files/{fileId}`) first verify that the node is inside the room folder (`$roomFolder->getRelativePath($node->getPath()) !== null`) and then `resolve()`; any failure → 404. Grants are evaluated at request time (edge case: moved files).
- **Rationale**: FR-009, FR-010, US2-3 (nested override), US2-4.
- **Alternatives considered**: Pre-computed ACL table per file (rejected: stale on moves; spec requires request-time evaluation).
- **Note on file ids**: Nextcloud file ids are sequential. They are acceptable as document identifiers for visitors because access is checked per id and refusals are indistinguishable from non-existence; group and participant identifiers exposed to visitors are random tokens (FR-011).

## R6. Page rendering, watermarking and caching

- **Decision**:
  - Rendering uses the PHP `imagick` extension (already used by `lib/private/Preview/*`). PDFs are read with an explicit format prefix (`pdf:<tmpfile>[n]`) at 150 dpi; images with their detected format prefix; Office documents are first converted to PDF through `OCP\Files\Conversion\IConversionManager::convert($file, 'application/pdf')` (available when a conversion provider such as Nextcloud Office is installed).
  - **Intermediate cache**: un-watermarked page rasters (WebP) and the converted PDF are stored in `IAppData` under `pages/<fileId>/<etag>/<n>.webp`. These are **never** served; the only code path that reads them is `WatermarkService`, which always composites the visitor-specific watermark before output (FR-026).
  - Watermark: diagonal text drawn with `ImagickDraw` from the room template with `{email}`, `{group}`, `{datetime}` (owner's time zone), `{room}` substituted at request time; response carries `Cache-Control: private, no-store`.
  - Version change: cache path contains the file etag; a `NodeWrittenEvent`/`NodeDeletedEvent` listener and a daily `CleanupPageCacheJob` delete stale etag folders (FR-029).
  - Warm-up: when a document is first opened, page 1 is rendered synchronously and a `QueuedJob` pre-renders remaining pages, giving SC-002 (<2 s for later openings: cache hit + watermark composite ≈ 100–300 ms).
  - Downloads (Download grant): PDFs/Office documents are produced as an image-only PDF assembled from watermarked page rasters (`Imagick::writeImages(..., true)`), streamed to the client; other types stream the original (FR-027). The deal team downloads originals.
  - If `imagick` or its PDF delegate (ghostscript) is missing, or no conversion provider exists, a `SetupCheck` warns the instance admin and room settings show the "Office watermarking unavailable" warning; affected documents show the file card (spec edge case).
- **Rationale**: Server-side page images (FR-024) with per-visitor compositing (FR-025/026); no new dependency.
- **Alternatives considered**: Re-using `IPreview` (rejected: first page only and its cache is shared/served by `/core/preview`); PDF.js with overlay (rejected: ships the original document to the browser); stamping vector watermarks into the original PDF (rejected: needs a PDF manipulation library not present in `3rdparty`, and text remains extractable).
- **Hardening**: temp files via `ITempManager`; Imagick resource limits (memory/time) set per call; only allow-listed formats are passed to Imagick.

## R7. Room index (numbers, PDF, XLSX)

- **Decision**: `dr_index_order` stores an explicit `position` per (room, parent folder, child file id); children without a row sort alphabetically after ordered ones (default = alphabetical, spec assumption). Index numbers are computed over **all** children of a folder (so they are identical for everyone; visitors may see gaps — FR-032). The index is computed on demand from the tree (cheap for typical rooms) and filtered by grants for visitors; "regenerated after each change" is satisfied because it is never stored stale.
  - XLSX: minimal SpreadsheetML package written with `ZipArchive` (`[Content_Types].xml`, `xl/workbook.xml`, `xl/worksheets/sheet1.xml`, inline strings).
  - PDF: small internal text-PDF writer (PDF 1.4, standard Helvetica, tabular lines, page breaks).
  - Neither export contains totals or summaries for visitors.
- **Rationale**: No spreadsheet or PDF library exists in `3rdparty`; adding one would require a `3rdparty` repository change. Both formats needed here are small and well specified.
- **Alternatives considered**: PhpSpreadsheet / TCPDF (rejected: new third-party dependencies outside this repo); CSV instead of XLSX (rejected: spec mandates XLSX).

## R8. Activity recording

- **Decision**: Room activity lives in the app's own table `dr_events` (type, room, group, participant, file id, page, duration, time, metadata). Viewer pings `POST .../views/{viewId}/heartbeat` every 15 s to accumulate duration; page changes are recorded per page. Deal-team endpoints read and export CSV (streamed). The Nextcloud Activity stream is not used for visitor events.
- **Rationale**: FR-033/034. Visitors are not users so the activity app's per-user streams do not fit, and the deal team needs per-group/per-visitor filtering.
- **Alternatives considered**: `OCP\Activity\IManager` (rejected: user-centric, no per-room filtering, could surface in deal team members' general stream outside the room).
- **Retention**: events are kept for the room's lifetime and deleted with the room.

## R9. Webhook delivery and SSRF protection

- **Decision**:
  - Delivery rows in `dr_deliveries` (payload JSON, attempt, next_attempt_at). A `TimedJob` (`WebhookDeliveryJob`, interval 60 s) sends due rows via `IClientService::newClient()->post()` with `timeout` 10 s, `allow_redirects` limited to 3 (the client's built-in redirect host check applies), and `nextcloud.allow_local_address` set to the app setting `webhooks_allow_internal` only. The core client also honours `allow_local_remote_servers` and pins DNS (`DnsPinMiddleware`), so rebinding is covered.
  - Retry schedule: initial attempt + 3 retries at +5, +10, +15 minutes (30 minutes total).
  - Signature: header `X-DataRooms-Signature: sha256=<hex HMAC-SHA256(secret, timestamp + "." + raw body)>` plus `X-DataRooms-Timestamp` (replay protection); no signature header if no secret.
  - URL validation on save and on test: scheme http/https, host resolvable, `IRemoteHostValidator::isValid($host)` unless internal targets are allowed — refused with "The instance administrator must allow internal targets" (FR-036, US7-4).
  - Test event: synchronous, same client and policy; response status + first 1024 bytes of body, rendered as plain text (spec assumption).
  - Secret: encrypted at rest with `ICrypto`, write-only in the API (`hasSecret: bool`), never logged (log messages contain room id only) (FR-038).
- **Rationale**: Reuses the core outbound HTTP policy (FR-036); room admins cannot override it because the `allow_local_address` flag comes from app config only.
- **Alternatives considered**: Registering listeners in `webhook_listeners` (rejected: admin-only, not per room, and its event payloads would leak beyond room scope).

## R10. Scheduling (open/close)

- **Decision**: `RoomStateJob` (`TimedJob`, interval 300 s, time-sensitive) opens rooms whose `opens_at` passed and closes rooms whose `deadline_at` passed, emitting audit entries and `room.closed` webhook events. Independently, `RoomAccessService::effectiveState()` treats a room as closed if `deadline_at <= now` even before the job runs, so visitors are cut off at the deadline exactly. Dates are stored as UTC timestamps; the room owner's time zone (`core/timezone` user config) is stored with the room at save time for display (FR-039).
- **Rationale**: "Within 5 minutes" with system cron (recommended); request-time evaluation removes dependence on cron for access control.

## R11. Administration, delegation and audit

- **Decision**:
  - Admin settings page `OCA\DataRooms\Settings\Admin` implementing `IDelegatedSettings` with its own `AdminSection`, so groups can be delegated the *Data rooms* section. Settings endpoints use `#[AuthorizedAdminSetting(settings: Admin::class)]`.
  - Settings stored in `IAppConfig` (typed, lazy=false): `allowed_groups` (array, empty = everyone), `watermark_template`, `participants_per_group` (25), `max_groups_per_room` (50), `mail_sender_name`, `webhooks_allow_internal` (false).
  - Audit: the app dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` for every action in FR-041 and every settings change (US8-2); `admin_audit` writes them.
- **Rationale**: Existing delegation and audit mechanisms (FR-040, FR-041).

## R12. Deal-team scope in the Files app vs. the room

- **Decision**: Deal-team roles grant abilities **inside the room UI/API only** (read all, download originals, reorder index, see activity). Being added to the deal team does not create a Files share. File uploads/moves are done in Files by people who already have write access to the folder. Editors "organise documents" in the room by reordering the index.
- **Rationale**: Keeps the room from silently widening Files access beyond what the creator shared (FR-002) and keeps the PR scoped.
- **Alternatives considered**: Auto-sharing the folder to deal-team members (rejected: would be a re-share with permission side effects and audit implications outside the spec).

## R13. Entry in the Files app and room UI

- **Decision**: A Files action *Turn into data room* (`@nextcloud/files` `registerFileAction`, loaded via `LoadAdditionalScriptsEvent`) shown for folders when the capability-like initial state says the user may create rooms and the node has `PERMISSION_SHARE`. Room management (deal team) is a Vue 3 + `@nextcloud/vue` SPA at `/apps/data_rooms/`; the visitor UI is a separate public Vue entry at `/apps/data_rooms/r/{roomToken}` with its own `PublicTemplateResponse`. Viewer disables selection (`user-select: none`), context menu, and print (`@media print { body { display:none } }` + `beforeprint` handler) — FR-028, deterrence only.
- **Embedded contexts**: Smart Picker / reference widgets are not wired for rooms in this release; room content must not be resolvable by generic reference providers (FR-010), so no `IReferenceProvider` is registered.

## R14. Testing approach

- **Decision**: PHPUnit unit tests in `apps/data_rooms/tests/` (services, middleware, controllers with mocks, migrations not unit tested); DB-backed tests with `@group DB` for mappers and grant resolution; Behat integration suite `build/integration/data_rooms_features/` for the end-to-end isolation matrix (SC-003) and sign-in; Vitest for frontend stores/components; Playwright optional for viewer print/selection. Run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests` and pgsql.
- **Rationale**: AGENTS.md test rules; security-critical paths need behaviour tests that fail when checks are removed.

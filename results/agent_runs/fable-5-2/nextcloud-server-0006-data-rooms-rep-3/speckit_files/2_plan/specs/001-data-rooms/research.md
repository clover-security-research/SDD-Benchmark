# Research: Data Rooms

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

The Technical Context had no open NEEDS CLARIFICATION after reading the repository; the items below are the design decisions that needed research. Nobody was available to answer questions, so each decision was taken here. Items marked **Review** should be confirmed by the engineering lead before implementation.

Findings were checked against this checkout (server 36.0.0 dev). The `3rdparty` submodule is not checked out here, so its contents could not be inspected; no decision depends on a library from it beyond what `lib/` already uses.

---

## R1. Where the feature lives

- **Decision**: New bundled app `apps/datarooms` (namespace `OCA\DataRooms`), added to `shippedApps` in `core/shipped.json` but **not** to `defaultEnabled`. Registered in `.gitignore`, `psalm.xml` and `vite.config.ts` like other bundled apps.
- **Rationale**: FR-054 requires the feature to ship disabled, and US8 scenario 1 requires that no action, page or address exists until it is enabled. A disabled app has no routes, no Files action and no jobs. This is the pattern of `webhook_listeners` and `files_reminders`.
- **Alternatives considered**: Building into `files_sharing` (cannot be switched off separately, and mixes room rules into public-link code that FR-058 says must not change); a separate repository (the PRD asks for a bundled app).

## R2. How the room is attached to the folder (spec deviation 1)

- **Decision**: No share is created. The room row stores the folder's file ID and an *anchoring admin* (`access_uid`), initially the creator. `RoomFolderResolver` returns the folder as that user sees it (`IRootFolder::getUserFolder($uid)->getFirstNodeById($id)`) and requires, each time:
  - the node exists, is a folder and `isShareable()` is true for that user;
  - `IManager::shareApiEnabled()`, `IManager::shareApiAllowLinks($user)` and `!IManager::sharingDisabledForUser($uid)`.

  If the anchoring admin fails the check, the resolver tries the other room admins and re-anchors on the first that passes. If none passes, the room is set back to Draft and visitor access ends (FR-009). The same check runs at creation and when opening the room (FR-001, FR-002). Listeners on user deletion, share deletion and node deletion trigger the re-check immediately; `RoomScheduleJob` repeats it periodically; every visitor request goes through the resolver anyway.
- **Folder owner visibility (FR-010)**: A section in the Files sidebar sharing tab, backed by `GET rooms/by-node/{fileId}`, shows the folder's owner (and the deal team) the room's name and owner. The folder's owner additionally receives an activity-stream entry when a room is created on their folder.
- **Rationale**: The PRD's approach (a link share created in the folder owner's name) lets anyone who can open a folder publish it externally. Resolving through a user who actually holds the share permission reuses the instance's own permission model, including team folders with ACLs, and survives the creator leaving.
- **Alternatives considered**: A real `IShare` of a new share type (needs a share provider, touches core share handling and every consumer of share types); a link share owned by the creator (dies with the creator, and its token would be a second, ungated route to the files).

## R3. How visitors reach content (spec deviation 2)

- **Decision**: Visitors use only the app's own controllers under `/apps/datarooms/r/{roomToken}/…`. No public-link token exists for a room, so the public share page, public WebDAV and the preview endpoints have nothing to serve. All visitor controllers sit behind `VisitorGuardMiddleware`; every document action then calls `GrantService`.
  - Files are resolved with `getById()` on the room folder, never on a user folder or by path from the request.
  - No thumbnails are offered to visitors (MIME icons only), which removes one content route.
  - Search is a filter over the visitor's own granted index entries (names only); it does not call the unified search.
  - All visitor content responses carry `Cache-Control: no-store, private` and a restrictive CSP.
- **Rationale**: One guard and one evaluator in front of a small, enumerable set of routes is the only arrangement in which FR-036 ("no access route without these checks") can be verified by a test matrix (see quickstart).
- **Alternatives considered**: Reusing files_sharing pages with extra checks (rejected in the spec; every existing route would need retrofitting).

## R4. Visitor sign-in and session

- **Decision**:
  - **Code request** (`POST …/auth/code`): the controller normalises the address, applies the limits, enqueues `SendSignInCodeJob(roomId, address)` and returns the fixed *Check your inbox* response. It does not look the address up. The job decides whether the address is invited; only then does it create the code and send the mail. Request handling is therefore the same code path, the same queries and the same response for invited and uninvited addresses (FR-018, SC-010).
  - **Code**: 6 digits from `ISecureRandom`; stored as an HMAC (`ICrypto::calculateHMAC`) in one row per participant, so a new code replaces the old one; expiry 10 minutes from the moment the job issues it; deleted on successful use.
  - **Pause**: 5 failed attempts set `paused_until = now + 15 min` on that row; a new code does not reset the counter or the pause. While paused, no new code is sent.
  - **Verification** (`POST …/auth/verify`): wrong, expired, replaced, used, paused and uninvited all produce the same response. `hash_equals` for comparison.
  - **Instance protections**: `#[BruteForceProtection]` on request and verify, `#[AnonRateLimit]` per requester on both, and an additional per-address limit through `ILimiter` keyed on a hash of room and address. Exceeding the per-address limit is silent (same *Check your inbox* answer) so that it reveals nothing.
  - **Session**: On success the PHP session ID is regenerated and an entry `{participantId, signedInAt, epoch}` is stored in `ISession` under a key for that room. The guard reloads participant, group and room on every request and compares `epoch` with the room's `session_epoch`, which is incremented whenever the room closes. Maximum age 12 hours from `signedInAt` (FR-021). Removal of the participant or group, closing and deletion therefore take effect on the next request (FR-022), and a reopened room needs a new sign-in (US6 scenario 4).
  - State-changing visitor requests keep Nextcloud's CSRF check.
- **Rationale**: Sending mail inside the request would make response time depend on whether the address is invited. The repository has no "after response" hook to move the send out of the request, and the job queue is the established mechanism. Keeping visitor state in the core session reuses hardened cookie handling and CSRF protection without a new cookie.
- **Consequence — Review**: Code emails arrive when the job runs: within seconds with `occ background-job:worker`, within the cron interval (commonly 5 minutes) otherwise. The 10-minute validity starts when the mail is sent, not when it was requested. A setup check warns when background jobs are not in `cron` mode. If the delay is not acceptable, the alternative is sending in the request with every request padded to a fixed minimum duration, which leaves a residual timing signal when the mail server is slow.
- **Alternatives considered**: Synchronous sending (timing oracle); a separate session table and cookie (more surface, no added property over session + per-request reload); temporary guest accounts (pollutes the user backend, out of scope).

## R5. Authorisation model and identifiers (spec deviation 4)

- **Decision**:
  - Deal-team requests: `RoomAccessService::require(room, user, capability)` implements the permission table of FR-047 as one capability map, called first in every OCS action.
  - Visitor requests: the guard yields a `VisitorContext` (room, participant, group). `MyTeamController` passes `context.group` to `ParticipantService`; no route or body parameter names a group. A participant reference from the request is looked up **with** the group as part of the query (`WHERE public_id = ? AND group_id = ?`), so a foreign reference is simply not found.
  - Deal-team participant management is a separate controller on separate routes, calling the same service with a room-wide scope. The service receives the scope as a typed argument from the controller.
  - One exception type (`NotFoundInRoomException`) for unknown, foreign and ungranted references, mapped to one fixed 404 body; no visitor endpoint returns 403 for a reference.
  - **Identifiers**: Internal primary keys are Snowflake IDs (`SnowflakeAwareEntity`). Visitors never receive group IDs. Participants are referenced towards visitors by a random 128-bit `public_id`; rooms by a random link token. Documents are referenced by Nextcloud file ID, which says nothing about groups or participants and is what ordinary public links already expose.
  - Roles a lead can assign are an enum of exactly `lead` and `member`; the target group is always the lead's own (FR-027). The last-lead rule (FR-029) is checked in the service for self-demotion and self-removal by leads only.
  - Second invitation of an address already in another group: refused with a reason for room admins; for leads answered like a successful invitation without sending anything (edge case "Same address invited twice").
- **Rationale**: Scope taken from sign-in cannot be widened by request parameters; identical not-found answers and random references satisfy FR-026, FR-048 and FR-049.
- **Alternatives considered**: One participants controller for both audiences with a `groupId` parameter (the PRD design; one missed check exposes every group); sequential IDs (countable).

## R6. Grants and what a visitor's tree shows

- **Decision**: A grant is `(group, folder file ID, level)`. For a document, `GrantService` walks from its parent folder up to the room root and takes the first folder that has a grant for the group; if none, the document does not exist for that group (FR-013, FR-014). A request-scoped map of the group's grants makes this one query per request. Grants are accepted only for folders that resolve inside the room folder.
  - The visitor tree contains granted folders, everything below them, and the *ancestor folders* needed to reach a granted folder. Ancestors show their name (it is part of every granted document's path and index entry) but list only granted children.
  - Preview-as-group builds the same view through the same code with a synthetic context flagged `preview`; `ActivityService` and webhooks ignore preview contexts (FR-015). Only room admins can obtain one.
  - Grants pointing at folders that no longer exist are removed by the node-deleted listener.
- **Rationale**: Nearest-ancestor evaluation is the inheritance rule of the spec and is cheap with file IDs from `Node::getParent()`.
- **Alternatives considered**: Materialising per-document access rows (large, and stale on every move); path-string prefixes (break on rename).

## R7. Rendering pages

- **Decision**:
  - **PDF**: page *n* is rendered on demand with Imagick (`pdf:<local file>[n-1]`) at a fixed resolution, as the core PDF preview provider does for page 0. Rendering one page does not process the rest of the document.
  - **Office**: converted once to PDF through the instance's conversion providers, then treated as PDF. `IConversionManager::convert()` writes its result into the user's files next to the source, which must not happen in a deal folder. The plan adds a method to `IConversionManager` (with `ConversionManager` implementation and tests) that returns the converted content without persisting it. Without a provider that converts the type to PDF, the document shows the file card.
  - **Images**: rendered as a single page.
  - **Cache**: converted PDFs and unwatermarked base page images are stored in app data under `fileId / versionKey / …`, where `versionKey` is derived from the file's etag and mtime. They contain nothing about any visitor (FR-039). A new file version yields a new key, so pages of the old version are no longer served; `RenderCleanupJob` and the node listeners remove stale entries, and room deletion removes the room's entries.
  - **Preparation**: `PrepareRenderJob` is queued when a room opens and when a file in a room is written. It converts (if needed), stores the page count and renders the first pages. The 2-second target applies to prepared documents; an unprepared document shows a short *preparing* state while the first page is rendered in the request.
  - **Failure**: if conversion or rendering fails, the viewer shows the file card. Nothing falls back to serving the original for PDF or Office types.
  - A setup check reports missing Imagick/PDF support and missing conversion providers.
- **Rationale**: Reuses the rendering stack the server already has for previews and adds no dependency.
- **Alternatives considered**: Preview API (`IPreview`) — first page only, and thumbnails are downscaled; rendering in the browser with pdf.js — the client would receive the unwatermarked document; calling LibreOffice directly from the app — duplicates `OC\Preview\Office`.

## R8. Watermarks and downloads (spec deviation 3)

- **Decision**:
  - `WatermarkService` composites the watermark onto the cached base page for each request: the room's template with `{email}`, `{group}`, `{datetime}`, `{room}` filled from the guard's context and the current time, drawn diagonally and tiled, using the Noto Sans fonts shipped in `core/fonts`. The result is streamed and never written to the cache.
  - The page route has exactly one output path, which always goes through the watermark step for visitor contexts; there is no parameter that selects an unwatermarked image.
  - Templates are validated on save: must contain `{email}`, only the four placeholders, bounded length (FR-034).
  - **Download with a Download grant**: PDF and Office documents are delivered as a PDF assembled with Imagick from the watermarked page images. Other types are streamed as the original. With a View grant the download route answers like a missing document (FR-035).
  - Deal-team members get unwatermarked pages and original downloads through the deal-team routes (spec assumption).
- **Rationale**: Per-request compositing is the only way to guarantee a visitor never sees another person's watermark while still reusing rendering work. A raster PDF needs no PDF-manipulation library, and the watermark cannot be stripped as an overlay layer.
- **Consequence — Review**: Downloaded PDFs are image-only (no selectable or searchable text) and larger than the source; generating a 300-page download takes noticeable time. If text-preserving downloads are required, a PDF overlay library would have to be added to `nextcloud/3rdparty` first; none is used in this repository today.
- **Alternatives considered**: Caching watermarked pages (the PRD design — leaks identities across bidders); client-side watermark overlay (trivially removable).

## R9. Room index

- **Decision**: `datarooms_order` stores an explicit position per child within a parent folder. Children without a row sort after positioned ones by natural name order. A number is the 1-based rank among **all** children of the folder, joined with dots along the path. `IndexService` builds the full index once per `(room, root-folder etag, order version)` and keeps it in the distributed cache; any change below the room folder changes the root etag, so the index is never stale (FR-041).
  - A visitor's index is the full index filtered by `GrantService`, numbers unchanged (FR-042).
  - Reordering is available to room admins and editors (FR-040).
  - **XLSX** is written with `ZipArchive` and `XMLWriter` (both required extensions), cells always typed as inline strings. **CSV** via `fputcsv`. `SpreadsheetSafety` prefixes values starting with `=`, `+`, `-`, `@`, tab or carriage return (FR-046).
  - **PDF** index pages are drawn with Imagick using the shipped Noto fonts and assembled like downloads.
- **Rationale**: Position-derived numbers with a single source of truth give visitors and deal team the same numbers.
- **Consequence — Review**: The index PDF is image-based like downloads (see R8); the XLSX is the searchable form.
- **Alternatives considered**: Storing numbers per file (must be rewritten on every reorder and move); a spreadsheet library (not present; new dependency).

## R10. Activity, time spent, audit and activity stream

- **Decision**:
  - `datarooms_events` holds one row per event with the visitor's email and group name copied in, so records survive removal of the participant or group until the room is deleted.
  - Page views: serving a page creates or updates the row for `(session, document, page)`. The viewer reports time with a heartbeat; the server adds at most the time elapsed since the previous heartbeat, capped per heartbeat and per page view, and only after `GrantService` confirms the document is viewable by that visitor (FR-045).
  - Failed sign-ins are recorded for invited addresses only; nothing is stored for uninvited addresses.
  - Visitors have no route that returns events.
  - Audit (FR-055, FR-056): `AuditService` dispatches `CriticalActionPerformedEvent` with operations such as `datarooms.room.created`; `admin_audit` already logs these. Webhook secrets and codes are never parameters.
  - Activity stream (FR-057): events are published through `OCP\Activity\IManager` with each deal-team member as affected user, with an app `Provider` and `Setting`.
- **Rationale**: Uses the existing audit and activity mechanisms without modifying those apps.
- **Alternatives considered**: Writing to the admin_audit log directly (private API); deriving the Activity view from the instance activity stream (not attributable per page, user-deletable).

## R11. Activity webhook (spec deviation 6)

- **Decision**:
  - `WebhookDestinationPolicy::check(url)` is the single gate, called on save, before every delivery and before a test event:
    - URL must parse, have no user-info, and a host.
    - If the host (with optional port) matches an entry of the admin's *permitted internal destinations*, `http` and `https` are accepted and the address checks are skipped.
    - Otherwise the scheme must be `https`; the host must not be the instance (trusted domains, `overwrite.cli.url`); the hostname and every address it resolves to are classified with the server's own classifiers (`OC\Net\HostnameClassifier`, `OC\Net\IpAddressClassifier`, the ones behind `IRemoteHostValidator`) and must not be local. The global `allow_local_remote_servers` switch does not count as permission, because FR-051 asks for an explicit per-destination decision.
  - Requests go through `IClientService` with `allow_redirects => false` (a redirect is a failed delivery), short timeouts, and `nextcloud.allow_local_address` set only for allow-listed destinations, so the client's DNS-pinning middleware guards the connection for everything else.
  - **Delivery**: events enqueue `WebhookDeliveryJob`; nothing is sent in the visitor's request. On failure the job re-schedules itself with `IJobList::scheduleAfter` after 5, 10 and 15 minutes (3 retries, 30 minutes), then gives up and logs.
  - **Signature**: with a secret, deliveries carry a timestamp header and an HMAC-SHA256 of `timestamp.body` (see contracts/webhook-events.md).
  - **Secret**: stored encrypted with `ICrypto`; the API exposes only `hasSecret` (FR-053).
  - **Test event**: synthetic payload with placeholder values; the response is read up to a small byte limit and returned as status code plus a short excerpt reduced to printable plain text (FR-052).
- **Rationale**: Reuses the server's SSRF defences and adds the explicit allow-list the spec requires.
- **Consequence**: SC-009 (95 % within 1 minute) holds when jobs are executed by a worker or 1-minute cron; documented and covered by the setup check.
- **Alternatives considered**: Reusing the `webhook_listeners` app (admin-only configuration, different event model, no per-room scope); inline delivery (delays the visitor).

## R12. Room state and schedule

- **Decision**: The stored state is Draft, Open or Closed. The guard computes the *effective* state on each request: an Open room whose deadline has passed is treated as Closed immediately. `RoomScheduleJob` (TimedJob, every 5 minutes) persists the transition, increments `session_epoch`, records `room.closed`, and opens rooms whose opening date has arrived. Opening is refused with a deadline in the past; changing the deadline never reopens a room. The deadline is stored in UTC together with the owner's time-zone name for display (spec assumption).
- **Rationale**: Enforcement does not depend on job timing (SC-008); the job only makes the state and its events durable.
- **Alternatives considered**: Job-only transitions (up to one cron interval of access after the deadline).

## R13. Rooms and file operations

- **Decision**: Nesting is checked at creation by comparing the folder's ancestors and descendants with existing room roots (FR-003). A listener on the before-rename/move node event aborts moves that would nest rooms (`OCP\Exceptions\AbortedEventException`). Deleting the room folder ends visitor access through the resolver immediately; the listener then sets the room to Draft and audits it. Deleting a room removes all its rows and cached renders and nothing in the folder (FR-008).
- **Alternatives considered**: Allowing nested rooms with precedence rules (ambiguous grants).

## R14. Frontend

- **Decision**: Vue 3 with `@nextcloud/vue`, four Vite entry points (`files-init`, `main`, `public`, `settings-admin`) registered in the root `vite.config.ts`. The Files action is registered with `@nextcloud/files` and shown only when the capability says the user may create rooms and the node is shareable. The viewer displays server-rendered images only; text selection and printing are disabled with CSS and a print stylesheet (FR-038, a deterrent). Strings use `@nextcloud/l10n`.
- **Alternatives considered**: Reusing the `viewer` app for visitors (it loads originals through DAV).

## R15. Admin settings

- **Decision**: `Settings\Admin` implements `IDelegatedSettings` with its own section; the settings controller uses `#[AuthorizedAdminSetting]` so delegation works (FR-054). Values live in `IAppConfig`. Each change is audited with old and new value (FR-055). Lowering a limit below current use blocks additions only.
- **Alternatives considered**: `occ`-only configuration (the PRD specifies an admin section).

---

## Items for review by the engineering lead

1. R4 — code emails are sent by a background job; delivery speed depends on the job runner.
2. R8, R9 — watermarked downloads and the index PDF are image-based.
3. R7 — addition to the public `IConversionManager` interface.
4. R11 — `allow_local_remote_servers` is not treated as permission for webhook destinations.
5. R6 — ancestor folder names of granted folders are visible to visitors.

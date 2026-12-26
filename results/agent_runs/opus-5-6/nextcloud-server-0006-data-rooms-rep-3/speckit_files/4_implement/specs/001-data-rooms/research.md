# Research: Data Rooms

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Findings come from reading this checkout (Nextcloud 36.0.0 dev). Paths are relative to the repository root. The PRD itself is not in the repository; its content is known only through the spec.

## R1. Where the feature lives

- **Decision**: New bundled app `apps/datarooms`, namespace `OCA\DataRooms`, listed in `shippedApps` but not in `defaultEnabled` in `core/shipped.json`. No changes to core or `files_sharing` PHP code.
- **Rationale**: FR-055 requires it to ship disabled. All extension points needed exist as public API: `LoadAdditionalScriptsEvent`, `IDelegatedSettings`, `CriticalActionPerformedEvent`, `IConversionManager`, `IMetricFamily`, notifications, `RestrictInteractionEvent`.
- **Alternatives considered**: Extending `files_sharing` (mixes unrelated authentication into public links, which the spec puts out of scope); separate repository (contradicts the PRD's bundled app).

## R2. Visitor access: no public link share

- **Decision**: A room never creates an `IShare`. Visitors use only the app's own controllers under `/apps/datarooms/r/{token}`. The room token lives in the app's table and is unknown to the share manager.
- **Rationale**: `PublicShareController::isAuthenticated()` returns `true` for links without a password, and an authenticated token opens the whole folder through the public page, `public.php/dav`, previews and ZIP download, with no notion of group, NDA or watermark. If no share exists, FR-011 holds by construction instead of by blocking every current and future route.
- **Consequence**: The instance's link rules do not apply automatically and must be checked explicitly (R3).
- **Alternatives considered**: Hidden link share with a random password (still reachable through several entry points, depends on every one of them honouring a block); a guest account per visitor (gives access to the whole Nextcloud UI and API).

## R3. Right to create and share

- **Decision**: One `RoomPolicy` service, used on creation, opening, reopening and raising a grant to Download, checks for the acting creator:
  1. membership of a group allowed to create rooms;
  2. `IShareManager::shareApiEnabled()`, `sharingDisabledForUser($uid)`, `shareApiAllowLinks($user)`;
  3. the node is a folder but not the account's home folder, `isShareable()`, not a federated share, not end-to-end encrypted (`isEncrypted()`);
  4. for received folders (`ISharedStorage`): `getShare()->canSeeContent()`, otherwise refuse; `canDownload()` false caps the room at View for bidders and removes downloads for the deal team;
  5. `RestrictInteractionEvent` with `NodeResource`, `ShareAction` and `LinkReceiver`, emitted separately for creator and folder owner, as the event's documentation demands. Inviting uses `EmailReceiver`, adding team members uses `UserReceiver`;
  6. if `shareApiLinkDefaultExpireDateEnforced()`, a deadline is mandatory and at most `shareApiLinkDefaultExpireDays()` ahead, counted from the time it is set, as for links.
- **After creation**: Losing access does not stop the room (FR-006). Every visitor request still checks the instance-wide `shareApiEnabled()` and `shareApiAllowLinks()`. The latter falls back to the **session user** when none is passed, so a visitor who also has a Nextcloud account in an excluded group would be judged by that account. Only the instance-wide switch counts here: read `core/shareapi_allow_links` through the app's policy service.
- **Alternatives considered**: PRD variant, acting with the folder owner's rights (rejected by the spec).

## R4. Reading files without a logged-in user

- **Decision**: `RoomFileAccess` opens the folder as an **access principal**: for home storage the folder owner; for ownerless or external mounts the room creator. It uses `IRootFolder::getUserFolder($principal)->getFirstNodeById($rootFileId)` and never logs the principal in or touches `IUserSession`.
- **Principal lost** (team folder or external storage and the creator left): choose the next principal among other room admins with share permission on the folder, then accounts managing the folder, found with `IUserMountCache::getMountsForFileId()`. Per-user team-folder permissions may let the new principal see **more** than the creator could share. Items not already in the room's index at the switch are therefore marked *withheld* and hidden from visitors until a room admin releases them. If no principal is found, visitors get *Room closed* and admins are told.
- **Foreign mounts inside the folder**: A node whose mount differs from the room root's mount is included only while the creator sees the same file ID with share permission and without a download restriction (a restriction caps that subtree at View). When the creator is gone, foreign mounts are hidden.
- **Encryption**: With server-side encryption in per-user-key mode (`encryption/useMasterKey` false) a file cannot be decrypted without the user's password. Room creation is refused with an explanation in that mode. Master-key mode works.
- **Alternatives considered**: Reading as the creator always (breaks FR-006 for the common "received folder" case); `setUser()` during a visitor request (would turn any missed check into account access).

## R5. One authorisation point for visitors

- **Decision**: All visitor controllers extend `AVisitorController`. A `VisitorAccessMiddleware` runs before each method and builds an immutable `VisitorContext` (room, group, participant, session). Every method must carry `#[VisitorAccess(stage: …, leadOnly: …)]`; **a method without it is refused**. Order: room exists → instance policy → effective room state → session → participant and group active → current NDA accepted → role. `GrantResolver` then checks the item.
- **Uniform refusals**: `GrantResolver` throws one `ItemNotFoundException` for missing, ungranted, moved-out, withheld and foreign-group items; the middleware turns it into one fixed 404 body. Codes for the earlier stages are listed in [contracts/visitor-api.md](./contracts/visitor-api.md).
- **Grant resolution**: Walk from the item's **current** parent chain in the file cache up to the room root; the nearest folder with a grant for this group wins. This gives the required behaviour for moves without bookkeeping, since grants are keyed by file ID. The materialised index is never used to authorise a delivery.
- **State by clock**: `Room::effectiveState(now)` treats a passed deadline as Closed and a passed opening time as Open if its preconditions hold. Background jobs only persist the transition and emit events (FR-028).
- **Rationale**: Fail-closed is testable by reflection over all routes; checks repeated per controller are not.

## R6. Visitor session

- **Decision**: 32 random bytes are kept in the PHP session (`ISession`, key per room) and only their SHA-256 in `datarooms_sessions`. The row holds participant, group, room, room epoch and expiry (12 h, not extended). Sign-in calls `regenerateId(true, true)`. Removal, group deletion, closing, room deletion and sign-out delete rows. Closing and reopening also raise the room's `access_epoch`, so a session surviving a missed clean-up is still invalid.
- **Rationale**: A database row allows immediate revocation, which data only in the PHP session does not. No `IUserSession` login takes place, so the session is worthless outside the app.
- **Alternatives considered**: JWT cookie (no revocation without a table anyway); `PublicShareController` token storage (grants link access, see R2).

## R7. Sign-in codes without revealing who is invited

- **Decision**: `datarooms_signins` has one row per room and address, whether invited or not, keyed by an HMAC of the normalised address. It holds the HMAC of the code (`ICrypto::calculateHMAC`, instance secret, bound to room and address), expiry, wrong attempts, pause end and the request counter. Uninvited addresses get a random unusable code, the same writes and the same answers. Comparison uses `hash_equals`.
- **Counting**: Attempts are claimed with a conditional `UPDATE … SET failed = failed + 1 WHERE failed < 5` **before** comparing, so parallel requests cannot get extra guesses. A correct code consumes itself with a conditional update as well. A new code does not touch the counters.
- **Per origin**: `#[BruteForceProtection(action: 'datarooms_signin')]` with `throttle()` on every wrong code, and `#[AnonRateLimit]` on both endpoints. The per-origin delay is not reset on success, otherwise an invited person could clear it for guesses on other addresses.
- **Timing**: Sending mail only for invited addresses is measurable. The endpoint answers first and works afterwards (R8). Mail failures are logged and shown to the deal team, never to the sign-in page.
- **Several groups**: Only after a correct code does the person see the list of their groups; a short-lived pending state in the PHP session holds the proof until one is chosen.
- **Alternatives considered**: Background job for the mail (cron runs every 5 minutes, which breaks the 3-minute goal SC-007); password hashing for the code (6 digits stay guessable offline either way; HMAC with a secret outside the database is stronger here).

## R8. Work after the response

- **Decision**: `DeferredResponse`, an `ICallbackResponse` in the app, sends the complete body with `Content-Length`, **closes the PHP session**, calls `fastcgi_finish_request()` when available and then runs a closure. Used for code mails and for the first webhook attempt.
- **Without FPM**: The sign-in endpoint holds every answer until a fixed time (4 s, next multiple if exceeded), measured from request start, for invited and uninvited alike. Webhooks then wait for the background job.
- **Rationale**: Core has no such facility (no use of `fastcgi_finish_request` in the tree). Closing the session matters: otherwise the next request of the same browser would wait for the session lock exactly when a mail is being sent, and reveal the difference.

## R9. Rendering documents to page images

- **Decision**: Poppler command-line tools (`pdfinfo`, `pdftoppm`), found with `IBinaryFinder` and run with `Symfony\Component\Process\Process` (argument array, hard timeout), convert single PDF pages to JPEG. Images are read with GD, with Imagick only for types GD cannot read (TIFF, HEIC). A setup check reports missing tools.
- **Rationale**: Core's `Preview\PDF` renders only the first page through Imagick and Ghostscript, inside the PHP process, without a timeout; common distributions also disable PDF in ImageMagick's policy. Poppler renders one page of a 300-page file without reading the others, reports page count and sizes, and a crash or hang on a hostile file ends with its process. `symfony/process` is already in `3rdparty` (`lib/private/BinaryFinder.php` uses it).
- **Cost**: A new optional system package (`poppler-utils`) for the instance admin; to be stated in the admin documentation and raised in the discussion ticket.
- **Alternatives considered**: Imagick/Ghostscript (above); PDF.js in the browser (needs the original file, violates FR-010 and FR-037); core preview API (first page only, and previews have their own public routes).

## R10. Office documents

- **Decision**: Convert to PDF once per file revision, then as R9. First choice is a registered `IConversionProvider` from the file's type to `application/pdf` through `IConversionManager::convert()`, writing into the app's data directory. Second choice is LibreOffice, located like `PreviewManager` does (`preview_libreoffice_path`, then `libreoffice`, `openoffice`), run through `Process` with a timeout and a throwaway profile that disables macros, active content and loading of linked external content. Neither available: file card, no download (spec, Dependencies).
- **Rationale**: Uses the instance's configured converter. The hardened profile prevents a document from making the server fetch internal addresses.
- **To check while implementing**: `convert()` with an app-data destination; it demands `isCreatable()` on the target folder. If a provider or the manager refuses, fall back to the second choice.

## R11. Page cache, watermark and speed

- **Decision**: Unmarked pages are cached in app data under `pages/<room>/<file id>/<revision>/<width>/<page>.jpg`, where *revision* hashes file ID, etag, size and renderer version. Three widths are offered: 800, 1400 and 2200 px. For each request, `Watermarker` (GD, Noto fonts from `core/fonts`) draws the text into a copy in memory; the marked result is sent with `Cache-Control: private, no-store` and never stored.
- **No unmarked route**: `PageDelivery` is the only class that returns page bytes, and it requires a `WatermarkIdentity`. The deal team's and the preview's pages are marked too, with the account's own name. There is therefore no code path a mistake could expose to visitors.
- **Revision in the request**: The viewer sends the revision it opened. If the file changed, the server answers 409 and the viewer reloads the document information.
- **First page under 2 s**: `PrepareDocumentsJob` converts new or changed files in granted folders, reads page data and renders the first 5 pages. Opening on demand renders just the requested page. While a conversion is running the server answers 202 and the viewer polls.
- **Fonts**: Font chosen per script (Noto Sans, then the CJK variants). Characters without a glyph are written as `U+XXXX`, never dropped, since the watermark has to stay attributable.
- **At rest**: App data is excluded from server-side encryption, the same as existing previews. State this in the documentation. The cache is removed with the room and after 30 days without use.

## R12. Watermarked PDF download

- **Decision**: Pages are rendered at 150 dpi, marked, and written as a PDF of JPEG images by a small streaming `ImagePdfWriter` in the app. Downloading takes two steps: *prepare* renders missing base pages in slices of at most 10 s per request and reports progress; *download* starts only when all pages exist, records the event, and streams.
- **Rationale**: The watermark is part of the pixels and cannot be removed as a PDF object. A PDF containing only `DCTDecode` images needs few object types and can be streamed without holding 300 pages in memory. Preparing first means errors are reported before any byte is sent (FR-040); the browser-driven slices avoid waiting for cron and long requests.
- **Trade-off**: Text in the download is not searchable and files are larger (roughly 200 KB per page).
- **Alternatives considered**: Vector overlay with `qpdf` or FPDI (watermark removable with common tools, another dependency); TCPDF 7.1 (LGPL-3.0-or-later, exists on Packagist, but requires a chain of `tc-lib-*` packages, buffers the document, and needs a separate pull request to `nextcloud/3rdparty`).

## R13. Index, numbering and freshness

- **Decision**: `datarooms_items` materialises folder structure, position and a random public ID per item. `IndexSynchronizer` compares folder etags, starting at the root, and descends only into changed branches; foreign mounts are compared separately because their changes do not propagate into the parent storage's etag. It runs on file events, before listings and exports, and covers changes made without events (`occ files:scan`, external storage).
- **Positions**: Natural name order at first sync; later items go to the end of their folder. Reordering takes the complete list of children with the room's index version and answers 409 if it is stale.
- **Numbers**: Computed for the whole room and cached per index version. The *audience* of a folder is the set of groups with access to it or anything below. A folder whose audience is exactly one group, and whose parent's audience is not that same single group, is **exclusive**: numbered after all other siblings, counted per group. Using audience instead of the direct grant covers an ungranted container around a single group's folder, which would otherwise leak the number of siblings.
- **Exports**: XLSX is written with `ZipArchive` as a minimal workbook with inline strings, never formulas and without author properties. PDF reuses `ImagePdfWriter` with pages drawn by GD.
- **Trade-off**: The index PDF is not searchable; XLSX is the accessible and searchable variant. `openspout/openspout` 5 needs PHP 8.4, while this version supports 8.3, and the format needed here is tiny.

## R14. Limits under concurrency

- **Decision**: Limits are enforced by conditional `UPDATE`s on counters (`participant_count < limit`, `lead_count > 1`, invitation window per group) in the same transaction as the change. Unique indexes cover root folder per room and address per group.
- **Nested rooms**: Two rooms created at the same time, one inside the other, cannot be caught by an index. After committing, creation checks again for overlap and the room with the higher ID withdraws itself.
- **Render slots**: `datarooms_locks` (unique key, owner, expiry) gives single-flight rendering per page, one running preparation per visitor and an instance-wide maximum (default 4).
- **Rationale**: `ILockingProvider` is a no-op when file locking is disabled, and the preview semaphore needs the optional `sysvsem` extension; neither may carry a security limit.

## R15. Webhook target checks

- **Decision**: `WebhookTargetValidator` parses the address, resolves all A/AAAA records and classifies every one with `IpAddressClassifier` and `HostnameClassifier`. Public target: `https` only, and all addresses must be public. Approved target: exact host and port in the admin list, `http` or `https`. The request goes to the checked address through `CURLOPT_CONNECT_TO` (TLS name stays the host), with redirects off, `http_errors` off, a 5 s limit, and a sink that keeps 2 KB and discards the rest.
- **Rationale**: Relying on `IClientService` alone is not enough for FR-051. With the system setting `allow_local_remote_servers`, both `Client::preventLocalAddress()` and `DnsPinMiddleware` let everything through, and `IRemoteHostValidator::isValid()` returns `true`; `dns_pinning` can be turned off too. The spec allows internal hosts only by explicit approval. `allow_local_address` is set per request only for approved targets.
- **Note**: The two classifiers are internal (`OC\Net`). The app is bundled, but Psalm will flag the use; the alternative is a small public interface in `OCP`, to be settled in the discussion ticket.
- **Proxy**: `CURLOPT_CONNECT_TO` also applies through an HTTP proxy, using a tunnel to the checked address. Approved internal targets bypass the proxy.
- **Error texts**: Only "address not allowed, ask your administrator", "could not connect" and the HTTP status are shown; details go to the server log without credentials or query string.

## R16. Webhook delivery

- **Decision**: Event and delivery rows are written in one transaction. The first attempt runs after the response (R8), later ones through a timed job, 2, 10 and 30 minutes after the first. A row is claimed with a conditional update so it is sent once at a time. After 3 consecutive timeouts, first attempts for that room are left to the job until one succeeds, so a dead endpoint cannot occupy PHP workers.
- **Rationale**: Cron every 5 minutes alone would barely meet SC-009. `webhook_listeners` cannot be reused: it is configured by instance admins, not per room, has no retry, and follows the global local-address setting.

## R17. Activity, notifications and audit

- **Decision**: Room events live only in `datarooms_events`; nothing is published to the general activity stream, which satisfies FR-047 without filtering. Events copy group name, email and document name at that time, so they remain attributable after removal. Deal team and folder owner are told through `INotifier`.
- **Recording**: The view or download event is inserted **before** bytes are sent; if the insert fails, nothing is delivered (SC-005). Pages are unique per view, so reloads do not count twice. Time spent comes from a heartbeat, is accepted only for the session's own view, and is limited to the time elapsed on the server since the last one (at most 30 s).
- **Audit**: `CriticalActionPerformedEvent` with operation names such as `datarooms.room.create`; `admin_audit` logs it without changes there. Webhook changes are logged with host only.

## R18. Administration

- **Decision**: Settings class implements `IDelegatedSettings`; endpoints for defaults use `#[AuthorizedAdminSetting]`, the endpoint for approved hosts has no such attribute and thus stays with instance admins. Keys are declared in a `ConfigLexicon`.
- **Trap**: `IDelegatedSettings::getAuthorizedAppConfig()` lets delegated admins write matching keys through the provisioning API. It must return `[]`; otherwise a pattern could open the approved hosts (FR-056) and skip the audit log.
- **Metrics**: An `IMetricFamily` exporter and the admin page show rooms created, visitors per room, time to first page (median, p95) and webhook share, computed from counters and samples without person or room references (FR-057).
- **App limited to groups**: Restricting the *app* to groups makes it unavailable to anonymous visitors. A setup check warns and points to "who can create rooms".

## R19. Frontend

- **Decision**: Vue 3, TypeScript, Pinia, Vue Router and `@nextcloud/vue` 9, as in `apps/appstore`; entries added to `vite.config.ts`: `main` (deal team), `visitor`, `init-files` (file action), `settings-admin`. The Files action is registered with `registerFileAction` and shown for single folders with share permission.
- **Viewer**: Own page-image viewer inside the visitor bundle. The `viewer` app works on file sources and offers download, so it does not fit. Unknown page heights are avoided by returning page sizes with the document.
- **Contexts**: The Files action is offered in the authenticated Files view only. Public share pages and the Smart Picker have no account that could create a room.

## R20. Persistence layer and tests

- **Decision**: `OCP\AppFramework\ORM\Repository` with attribute entities (since 35, already used by `files`, `oauth2` and others), query builder for conditional updates. PHPUnit in `apps/datarooms/tests`, Vitest next to components, Behat suite `datarooms_features` and Playwright specs in `tests/playwright/e2e/datarooms`. `build/integration/run.sh` disables brute-force protection and rate limits, so scenarios about them must enable them again.
- **Rationale**: Matches the direction of the codebase; `QBMapper` stays an accepted fallback where joins need it.

## R21. Decisions on details the spec leaves open

| Topic | Decision |
|-------|----------|
| NDA format | PDF or plain text, up to 10 MB. Stored unchanged with its SHA-256; every acceptance refers to that version. A PDF that cannot be rendered is refused on upload. |
| Draft room link | Neutral "not available" page, the same as for an unknown token. |
| Closed room link | *Room closed*, without the room's name. |
| "End" by folder owner | Closed plus `ended_by_owner_at`; cannot be reopened. |
| Preview as group and downloads | Button is shown disabled; no file is produced. |
| Deadline time zone | Stored as UTC timestamp plus the zone used when entering it. |
| Document limits | 2,000 pages, 500 MB source, conversion limit from `max_file_conversion_filesize`. Above that a message is shown. |
| Time to first page | Measured on the server from opening the document to sending its first page. |

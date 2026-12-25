# Research: Data Rooms

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Findings come from this checkout (36.0.0 dev). File references are relative to the repository root. No open clarifications remain; decisions taken without stakeholder input are marked **(confirm)**.

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/data_rooms` (namespace `OCA\DataRooms`), listed in `shippedApps` but not in `defaultEnabled` of `core/shipped.json`.
- **Rationale**: "Ships disabled, enabled by an instance admin" (FR-054) is exactly what an app that is shipped but not default-enabled does. `webhook_listeners`, `files_reminders` and `sharing` are precedents for structure and registration.
- **Alternatives**: Extending `files_sharing` puts a separate access model into code that serves ordinary links, which the spec puts out of scope. The new `sharing` app models recipients and permissions, but has no per-subfolder levels, sign-in or NDA.

## R2. The room link is not a share

- **Decision**: A room has its own random token and URL (`/apps/data_rooms/r/{token}`). No `oc_share` row is created.
- **Rationale**: `IManager::getShareByToken()` feeds the public page, public DAV, public previews and the OCS share API. None of them know bidder groups or watermarks. Without a share row they all answer "not found", which meets FR-015 and FR-016 without a change to any of them.
- **Consequence**: Checks that share creation would have performed must be made explicitly (R3).
- **Alternatives**: A password-protected link share, as in the PRD, needs a block on every current and future consumer of share tokens; a single miss exposes the unmarked folder. A new share type has the same consumers.

## R3. Who may create a room, and what it may give away

- **Decision**: `RoomCreationPolicy` runs before anything is written and requires all of:
  1. the account is in an allowed creator group, if any are configured;
  2. `IManager::shareApiEnabled()`, `shareApiAllowLinks($user)` and not `sharingDisabledForUser($uid)`;
  3. the node, resolved in the *requesting user's* folder, is a folder with `isShareable()`;
  4. the folder is on a home storage (directly or through a received share) or in a team folder, and is not end-to-end encrypted;
  5. server-side encryption, if it is on, does not use per-user keys;
  6. there is no overlap with another room (R5).
- **Download ceiling**: `allow_download` is stored on the room at creation. It is false if the creator's received share has the `permissions/download` attribute set to false, using the logic of `apps/files_sharing/lib/ViewOnly.php`. Download grants are then refused, and effective levels are capped to View.
- **Enforced expiry**: If `shareApiLinkDefaultExpireDateEnforced()`, a deadline is mandatory and may be at most `shareApiLinkDefaultExpireDays()` days ahead, also when it is changed or the room reopened.
- **After creation**: Every visitor request rechecks that link sharing is still on globally, as `getShareByToken()` does. The creator's own rights are not rechecked, because the room must outlive the creator (FR-003).
- **Enforced link passwords**: Met by the emailed code, which is stronger than a shared password.
- **Rationale**: External storage can depend on the session credentials of the person who mounted it, and per-user encryption keys need the user's password. Neither is available in an anonymous request, so both are refused with an explanation instead of failing later.

## R4. Reading files without the creator

- **Decision**: `RoomFolderResolver` finds the folder by file id on every request:
  - **Home storage**: find the account whose home contains the file through `IUserMountCache::getMountsForFileId()`, then `IRootFolder::getUserFolder($uid)->getFirstNodeById($id)`. Nothing depends on the creator, and ownership transfers are followed.
  - **Team folder**: use the view of the first *room admin* (room owner first, then by seniority) who can open the folder with share permission in Files.
- **Team folder safeguard**: Team folder ACLs differ per account. Falling back to an arbitrary member could show more than any responsible person may share, so only room admins are used. An action that would leave no qualifying admin (removal, downgrade, handover) is refused with an explanation. If it happens anyway, for example through account deletion, the folder counts as unavailable. **(confirm)**
- **Owner's account disabled**: Follows `files_sharing/hide_disabled_user_shares` (default yes), as ordinary links do, so the room becomes unavailable. This applies FR-002. **(confirm)**
- **Unavailable folder**: Visitors get *Room closed*; room admins are notified once.
- **Trash**: A deleted folder keeps its file id under `files_trashbin/`. Resolving through the user folder, which covers only `files/`, excludes it.

## R5. One room per folder, no nesting

- **Decision**: A unique index on `folder_id`, plus an ancestor and descendant check in the same storage, under one exclusive `ILockingProvider` lock for all creations.
- **Moves in Files**: A move that would place one room folder inside another is aborted from `BeforeNodeRenamedEvent` with `AbortedEventException` (handled in `lib/private/Files/Node/HookConnector.php`). The message names the other room only to its deal team. As a second line of defence, the tree reader skips any subfolder that is itself a room folder.
- **Alternatives**: A check at creation alone lets nesting appear later.

## R6. Folder tree and content boundary

- **Decision**: `RoomTreeService` reads the file cache of the room folder's own storage through `ICache::getFolderContentsById()`, one query per folder. It never crosses mount points.
- **Rationale**: Received shares, external storage and team folders mounted inside the folder live on other storages, so they are left out by construction, as the spec requires.
- **Caching**: The unfiltered tree is kept in the distributed cache under room, root etag and index revision. Any change below the folder changes the root etag. Grants are applied after reading the cache and are never cached.
- **Single document requests** do not trust the tree. They resolve the file id, check storage and path below the room folder, and evaluate grants on the live ancestor chain.

## R7. One enforcement point for all actors

- **Decision**: Controllers never touch `Node`, `IRootFolder` or page storage. They build an immutable `RoomActor` (deal-team member, visitor, or group preview) and call `RoomContentService`, which returns only what the actor may see.
- **Default deny**: Two app middlewares read controller attributes: `#[RequireRoomRole(...)]` and `#[RequireVisitor(...)]`. A controller method without one is refused. A unit test reflects over all controllers and fails on a missing attribute.
- **Visitor gate order**: room exists → sharing still allowed → room is effectively open → session valid → participant and group exist → current NDA accepted. All are read from the database on each request (FR-017, FR-026).
- **Not found**: Hidden, foreign, deleted and never-existing objects all raise the same exception and give the same 404 body.
- **Rationale**: FR-013 and FR-015 fail when each endpoint has its own check.

## R8. Grants

- **Decision**: One row per group and folder with level *None*, *View* or *Download*. The effective level is that of the nearest folder with a row, walking up to the room folder; without a row it is *None*. The result is capped by the room's `allow_download`.
- **Visible roots**: The top-most granted folder under an ungranted parent becomes a root of the group's tree. The response has no parent id, parent name or path (FR-014).
- **Identifiers**: Visitors see Nextcloud file ids for folders and documents. These are instance-wide and say nothing about groups. Groups, participants and rooms are exposed only through random 32-character `uid`s (FR-029).

## R9. Index numbers

- **Decision**: Numbers are derived when the tree is read, never stored. Folders and documents in a folder are numbered together, folders first and then in natural name order. Reordering a folder stores a position for each child; later additions go to the end. `index_revision` increases with each reorder.
- **Rationale**: Stored numbers would go stale with every change in Files.
- **Gap check (FR-044)**: For each group, the visible siblings on every level must be 1..n. Missing numbers, and visible roots below a hidden parent, are listed before opening or scheduling an opening, and need confirmation.
- **Activity and webhooks** store the number that was valid at the time.

## R10. Visitor sessions

- **Decision**: Own table `data_rooms_sessions`. The browser holds a random 256-bit token in a cookie named per room (`HttpOnly`, `SameSite=Lax`, `Secure` on HTTPS); the database holds its SHA-256. The lifetime is 12 hours from sign-in and is not extended.
- **Rationale**: Deleting the row ends access on the next request. The PHP session has other lifetimes and is shared with a logged-in Nextcloud account in the same browser.
- **Separation**: Visitor routes look only at the visitor cookie, deal-team routes only at the Nextcloud account. `Lax` is needed for arriving from the invitation email.
- **CSRF**: Visitor writes are OCS calls with the usual `OCS-APIRequest` or request-token check. `NoCSRFRequired` is used only for GET pages, images and downloads.

## R11. Sign-in codes that do not reveal who is invited

- **Decision**: One `data_rooms_signin` row per room and address, created for *any* syntactically valid address, invited or not. It holds the current code's HMAC (`ICrypto::calculateHMAC`), its expiry, the wrong-attempt count, the pause end and the hourly send count.
- **Behaviour**:
  - A new code overwrites the previous one. For an address that is not invited, an unguessable value is stored and nothing is sent.
  - The attempt is counted by a conditional `UPDATE` *before* the code is compared, so parallel guesses cannot exceed 5. The count survives new codes and is reset by success or the end of the pause.
  - A code is consumed by a conditional `UPDATE`; only the request that changes one row succeeds.
  - Pause, send limit and messages are computed from this row, so they are the same for everyone.
- **Response time**: Sending mail takes noticeable time. Both paths register the same shutdown step and answer first; the mail is sent after `fastcgi_finish_request()`. Where PHP does not offer it, all responses are padded to a common minimum of 2 seconds.
- **Per source**: `#[AnonRateLimit]` on requesting and entering codes, and `#[BruteForceProtection]` on wrong codes, registered in the same way for all addresses.
- **Alternatives**: `QueuedJob` waits for the next cron run, too slow for a 10-minute code. `IHasher` is needlessly slow; a keyed HMAC already makes leaked rows useless without the instance secret.

## R12. Person in several groups

- **Decision**: After a correct code, an address with several participations gets a pending session that can only list its own participations and choose one. Choosing binds the session permanently. Acting for the other group needs a new sign-in.

## R13. Page rendering

- **Finding**: Core previews cover the *first page only* (`lib/private/Preview/Bitmap.php` reads `[0]`; `Office.php` converts to a single PNG). They cannot serve a page viewer.
- **Decision**: `PageRenderer` in the app:
  1. **Office to PDF**: `IConversionManager` if a provider offers the conversion, otherwise the LibreOffice binary found as in `lib/private/PreviewManager.php` (`preview_libreoffice_path`), with `--convert-to pdf` and an own profile directory.
  2. **PDF to pages**: Imagick reads page *n* (`pdf:file[n]`) at 150 dpi after the magic-byte and MIME checks used by `Bitmap.php`, with resource limits.
  3. **Raster images** (PNG, JPEG, GIF, WebP, BMP, TIFF, HEIC): one page, downscaled. SVG and EMF are "other files" because of active content.
- **Conversion target**: `IConversionManager::convert()` writes next to the original by default, which would change the deal folder. The app always passes a destination in its app data directory.
- **Storage**: Unmarked pages are JPEGs in app data under `pages/{roomId}/{fileId}-{version}/`. `version` is a hash of file id, etag, size and renderer version. App data is not reachable through DAV, previews or shares.
- **Ahead of time**: A job prepares page count and the first 10 pages of each document when a room opens and when a document in an Open room changes, and all pages of documents with a Download grant. Other pages are rendered on request, in blocks of 10. A lock per document and block stops 40 readers rendering the same pages. Pages unused for 30 days are removed.
- **At-rest encryption**: Core excludes app data from server-side encryption (`lib/private/Encryption/Util.php`). When encryption is on, the app therefore encrypts stored pages with `ICrypto`, so they are not less protected than the originals. Temporary files are removed right after use.
- **Changed documents**: The viewer sends the `version` it opened. If the document has changed, the server answers 409 and the viewer offers to reload. Jobs compare the etag before and after rendering.
- **Server needs**: Imagick with PDF support and Ghostscript; LibreOffice or a conversion app for Office files. A setup check reports what is missing.
- **Alternatives**: PDF.js in the browser would deliver the unmarked original.
- **Measured** (SC-002): 300-page PDF, PostgreSQL, 48 PHP processes, APCu, on a shared machine under heavy load from other work. Time until the first page is there, including the document details:

  | Case | Median | 95% | Maximum |
  |---|---|---|---|
  | One reader | 0.23 to 0.27 s | | |
  | 40 readers at once, three runs | | 0.58 to 0.72 s | 0.83 s |
  | 200 openings within 10 s | 0.26 s | 0.30 s | |
  | 40 readers at once on page 155, not yet prepared | 5.69 s | | 6.31 s |

  The last case renders a block of 10 pages once, while the other readers wait for the lock. Preparing the document after the room opened took 16.4 s.

## R14. Watermark

- **Decision**: `WatermarkRenderer` draws the text diagonally and repeated on a copy of the unmarked page with GD and `core/fonts/NotoSans*.ttf`, for every delivery. The marked image is never stored.
- **Headers**: `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff`, `Cross-Origin-Resource-Policy: same-origin`; no ETag.
- **Service worker trap**: `vite.config.ts` registers a cache-first rule for `/(apps|core)(/[a-z-_]+)?/preview.*`. A route starting with `/apps/data_rooms/preview` would be kept in the browser for a week and could show one reader's page to the next. No route of the app may match it; a test asserts this.
- **Glyphs**: Latin, Greek, Cyrillic, Devanagari and CJK are covered by bundled fonts. Characters without a glyph are replaced by `?` in the group or room name. The email address is written in ASCII form (punycode domain) if needed, so attribution always works.
- **Preview as group**: The admin sees the group's content but their own watermark, with "Deal team" (FR-039).

## R15. Watermarked PDF download

- **Decision**: The app writes the PDF itself: one JPEG per page (`DCTDecode`) with a small streaming writer. If pages are missing, the download endpoint answers "preparing" while blocks are rendered; only a complete document is streamed. If rendering fails, the download is refused and the original is not offered.
- **Rationale**: The bundled libraries (`3rdparty/composer.json` at the pinned commit) include no PDF library. Overlaying text on the original would also leave a layer that can be removed and the original text and metadata.
- **Cost**: Downloaded PDFs are images: larger, and not searchable or readable by screen readers. **(confirm)**

## R16. Index and activity exports

- **Decision**: XLSX is written with `deepdiver/zipstreamer` (already bundled) and minimal sheet XML; every text is an inline string, so nothing is evaluated as a formula. The index PDF draws text pages with GD and uses the writer from R15. In CSV, values starting with `=`, `+`, `-`, `@`, tab or carriage return get a leading apostrophe.
- **Alternatives**: A spreadsheet library is a new dependency for one flat sheet.

## R17. Activity

- **Decision**: Own table `data_rooms_activity`. The row is written *before* the bytes are sent; if that fails, the page is not delivered. Email, group name, document path and index number are copied into the row, so it stays attributable after removals. The public activity stream is not used (FR-046).
- **Document view**: The first page delivered per session, document and version in 30 minutes starts a view, which triggers one webhook event. Page rows refer to the view.
- **Time spent**: The browser reports seconds per page; the server caps them at the time that has really passed.
- **Deal team**: Their reading is watermarked but not listed in Activity, which concerns participants (FR-045).

## R18. Webhook without access to the internal network

- **Finding**: Core protection (`preventLocalAddress`, `DnsPinMiddleware`) has gaps for this feature. It is off entirely with `allow_local_remote_servers`, and passing `allow_local_address` for an approved host would also switch it off for redirects.
- **Decision**: `WebhookClient` is the only code that contacts a webhook. For *each hop* it:
  1. accepts only `http` and `https` URLs without user name or password;
  2. resolves the host itself and classifies *every* address with `OC\Net\IpAddressClassifier` and the name with `OC\Net\HostnameClassifier`;
  3. refuses local results unless the host (with port, if given) is on the approved list;
  4. sends to a checked address by pinning it with `CURLOPT_CONNECT_TO`, which also holds through an HTTP proxy, where curl switches to tunnel mode;
  5. does not let the client follow redirects, but repeats these steps for up to 3 redirects and refuses `https` to `http`.
- **Independence from configuration**: The guard ignores `allow_local_remote_servers`, because approval must be per host. The integration test suite sets that option to true, so it proves this.
- **Test response**: At most 4096 bytes are read from the stream, invalid UTF-8 is replaced, and the UI shows it as text. When the guard refuses a target, no response data exists and the message only says that approval is needed, not what the name resolved to.
- **Why not `webhook_listeners`**: It is instance-wide, configured by administrators, has no retries, can attach user tokens and logs response bodies.

## R19. Webhook delivery and retries

- **Decision**: Each event is a row in `data_rooms_deliveries` plus a `QueuedJob`. After a failure the job is planned with `IJobList::scheduleAfter()` 2, 10 and 30 minutes after the first attempt; then the row is marked failed and shown to room admins. Rows are removed on success, failed ones after 30 days.
- **Timing**: With system cron every 5 minutes, delivery takes up to 5 minutes. The admin documentation recommends `occ background-job:worker` to meet SC-009 safely.
- **Secret**: Stored with `ICrypto::encrypt()`; responses contain only `hasSecret`. The signature is described in [contracts/webhook.md](./contracts/webhook.md).

## R20. Opening, closing and succession

- **Decision**: "Open" is a computed state: stored as open *and* the deadline is not reached. Each request computes it, so access ends at the deadline itself. A `TimedJob` every 5 minutes stores the closure, sends the event and opens rooms with a due opening date. An opening is delayed at most 5 minutes, never early.
- **Succession**: Listeners for `UserDeletedEvent` and `UserChangedEvent` (`enabled`) pass ownership to the longest-serving enabled admin, or close the room and notify folder owner and instance admins. A daily job catches accounts that vanish without an event, such as from LDAP.
- **Ending by the folder owner (FR-004)**: Ending closes the room and blocks reopening until the folder owner allows it again. It does not delete, since NDA evidence belongs to the deal team. A team folder has no owning account; instance admins can end its rooms with `occ data_rooms:end`. **(confirm)**

## R21. Audit log

- **Decision**: Dispatch `CriticalActionPerformedEvent` with the `operation` identifier that 36 adds. Visitor actions carry the visitor's email as a parameter. No change to `admin_audit` is needed.

## R22. Administration

- **Decision**: An own settings section with an `IDelegatedSettings` form. General settings use `#[AuthorizedAdminSetting]`. The approved-host endpoint has no such attribute and no `#[NoAdminRequired]`, so only instance admins pass.
- **Trap**: `getAuthorizedAppConfig()` returns `[]`. Listing keys there would let delegated administrators write them through the generic app config API, around validation and audit, possibly including the approved hosts.
- **Other write paths**: A `BeforeAppConfigSetEvent` listener audits changes made by instance admins through the app config API. `occ` commands are already audited.
- **Metrics (FR-058)**: `occ data_rooms:stats` and an admin endpoint return totals and percentiles only.

## R23. Frontend

- **Decision**: Vue 3, `@nextcloud/vue` 9, Vite entries in the root `vite.config.ts`: `init` (Files action), `main` (deal team), `room` (visitors), `settings-admin`. NDA Markdown is rendered with the existing `marked` and `dompurify`. No new npm dependency.
- **Visitor page**: `PublicTemplateResponse` whose initial state contains only the token and the sign-in step. Room name, folder names and NDA text come after sign-in.

- **Service worker**: The server's preview cache rule matches paths like `/apps/{app}/preview…`. No route of the app matches it, which a test checks. The worker built from `main` does not activate at all at present, because workbox looks for an `index.html` that is not in its precache list. Isolation between two visitors in one browser was therefore also checked by hand with a repaired worker. The defect is not part of this feature.

## R24. Accepted residual risks

| Risk | Handling |
|---|---|
| Index gaps can hint at hidden content | Accepted in the spec; gap check before opening |
| Someone can trigger the 15-minute pause for a known address | Accepted in the spec; running sessions unaffected |
| The proxy, not the server, opens the webhook connection | The address is pinned; covered by a test with a proxy |
| Unmarked pages exist on the server's disk | Same protection as the originals; removed with the room or after 30 days unused |
| Images and other files download unmarked | Stated in the spec; the grant screen says so |

## R25. Details settled during implementation

- **Answers while pages are rendered**: A request that waits too long for the lock of a block gets 503 `preparing`, and the viewer asks again. If the room folder is unavailable, the deal team gets 409 `folder_unavailable` for content, while visitors get the ordinary `room_closed`.
- **Rate limits**: `POST /code` 10 and `POST /session` 20 per 10 minutes and source, the latter with brute force protection; sending an invitation again 60 and testing a webhook 10 per 10 minutes and account.
- **Scheduled opening**: `data_rooms.opens_gaps_hash` keeps which index gaps were confirmed. If others appear before the opening date, the room stays closed and the admins are notified.
- **Rooms without an admin**: `close_reason` = `no_admin` also marks that folder owner and instance admins were notified, so that they are notified once.
- **Watermark of the deal team**: The group is shown as "Deal team", untranslated, since the page may be passed on to people with another language.
- **Deal team page**: Views are addressed with the URL fragment, so that one server route is enough.

# Research: Data Rooms

**Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Findings come from reading this checkout (Nextcloud `36.0.0 dev`, commit `f8338cb584e`). PHP, Composer, Ghostscript and the `3rdparty` submodule are not available in the planning environment, so nothing in R1 to R19 had been run when it was written. The results of the live checks are in [Open verification points](#open-verification-points).

## R1. Where the feature lives

**Decision**: A new bundled app `apps/dataroom` (app id `dataroom`, namespace `OCA\DataRoom`), added to `shippedApps` but **not** to `defaultEnabled` or `alwaysEnabled` in `core/shipped.json`. Enabling the app is the instance admin's act of enabling the feature.

**Rationale**: FR-062 wants the feature off until an admin enables it, and all visitor access gone when it is disabled. A disabled app has no routes, listeners or running jobs, so no second flag can get out of step with it. `encryption`, `user_ldap` and `files_external` work the same way.

**Alternatives considered**: extending `files_sharing` (already large; would tie rooms to existing link behaviour, which is out of scope); a separate `enabled` app setting (two switches with one meaning).

## R2. No link share underneath

**Decision**: Rooms create **no `IShare`** of any type. A room has its own random 32-character token, and visitors reach content only through this app's controllers.

**Rationale**:
- `PublicShareController::isAuthenticated()` returns `true` for a share without a password. With a password, the session entry (`public_link_authenticated_frontend`) covers the whole shared folder in the web page, `public.php/dav`, previews and archives. None of these routes knows about grants.
- With no share there is nothing to use as a public link or edit in the sharing sidebar. FR-015 (other routes), FR-021 and the "underlying mechanism" part of FR-062 then hold by construction instead of through hooks in every consumer.

**Consequences**: the sharing rules a link would get for free must be applied explicitly (R4), and content access needs its own identity (R3).

**Alternatives considered**: a link share with a random password plus event listeners blocking other routes (every present and future consumer would need a check; one omission leaks a deal); a new share type or the unstable `NCU\Sharing` API (exposes rooms to all generic share consumers, and the API is unstable).

## R3. Whose rights are used to read files

**Decision**: Each room stores the creator's uid and the root folder's file id. All reads go through a **principal**, chosen by `PrincipalResolver` in this order:

1. the creator, while the account exists and can read the folder;
2. the current room owner, if they can read *and share* the folder;
3. the stored folder owner;
4. for team folders, another account from `IUserMountCache::getMountsForFileId()` that can read and share the folder (at most 20 candidates tried).

If none works, the room is *unavailable*. The node is obtained with `IRootFolder::getUserFolder($uid)->getFirstNodeById($fileId)`.

Limits on what the room may pass on (FR-002):
- `downloads_allowed` is stored at creation from `ISharedStorage::getShare()->canDownload()`. While the creator still has access it is also evaluated live, and per file when a file is delivered. If false, every *Download* grant acts as *View*, also for the deal team.
- The tree is built by listing folders **as the principal**, so storage wrappers (team folder ACLs, access control) apply. While the creator is the principal, items present in the file cache but hidden from the creator are saved in `dataroom_exclusions`. A fallback principal never sees more than that.
- Before any file is opened, `isReadable()` is checked on the node as the principal, independent of the cached tree.
- Entries whose storage id differs from the root's are skipped, which excludes content mounted from elsewhere.

**Rationale**: FR-011 and the edge cases require a room to outlive its creator's involvement, but FR-002 forbids using that to widen access. Trying the creator first and remembering exclusions meets both.

**Codebase traps**:
- `Storage\Common::getOwner()` returns the *session user* when a storage has no owner of its own (external storage). In a visitor request there is none. The folder owner is therefore determined and stored at creation, never derived in visitor requests.
- `SharedStorage` and the federated `External\Storage` both implement `ISharedStorage`; they must be told apart.

**Folders refused at creation**: the home folder itself; end-to-end encrypted folders (`isEncrypted()` on the folder); federated received shares (the owner is on another server, so FR-004 cannot be met); mounts of type `external-session` (credentials exist only in the creator's login session).

**Alternatives considered**: always the folder owner (would bypass restrictions placed on the creator; the spec rejects it); always the creator (room dies with the account); reading storage directly by file cache path (bypasses ACL wrappers).

## R4. Applying the instance's sharing rules

**Decision**: `RoomEligibilityService` runs these checks before creating a room, and again when it is opened or reopened, for the acting account and the folder:

1. member of an allowed creator group (creation only);
2. `IManager::shareApiEnabled()`, `sharingDisabledForUser()`, `shareApiAllowLinks($user)`;
3. `RestrictInteractionEvent` with `NodeResource`, `ShareAction(PERMISSION_READ)` and `LinkReceiver`, emitted once for the creator and once for the folder owner, always through `isInteractionRestricted()`;
4. the refusals listed in R3;
5. no overlap with another room (R6).

Inviting an address emits the same event with `EmailReceiver`. Adding a deal-team account emits it with `UserReceiver` and respects `shareWithGroupMembersOnly()` and its excluded groups. If `shareApiLinkDefaultExpireDateEnforced()` is on, a deadline is required and may be at most `shareApiLinkDefaultExpireDays()` from the day it is set.

The visitor gate also checks the instance-wide `shareapi_enabled` and `shareapi_allow_links` values on every request, as `PublicShareMiddleware` does for links.

**Rationale**: `Share20\Manager` emits this event for both initiator and owner, and third-party restriction apps listen to it. Skipping it because no share is created would turn data rooms into a way around those rules. The `files_sharing` listener for it already checks merged re-share permission across multiple paths to the same folder.

**Alternatives considered**: only checking `isShareable()` (misses the event, disabled groups and link exclusions).

## R5. One gate for every visitor request

**Decision**: `VisitorMiddleware` protects every controller extending `AVisitorController`. It delegates to `VisitorGate`, which returns a `RoomViewer` value object. Controllers receive content only through services that require a `RoomViewer`. Order of checks:

| # | Check | Failure |
|---|---|---|
| 1 | sharing allowed on the instance, room exists for token | generic 404 |
| 2 | *effective* state is Open | `closed` or `not_open` |
| 3 | session cookie matches an unexpired session of this room and `room.epoch` | `sign_in` |
| 4 | participant and bidder group still exist, group chosen | `sign_in` or `choose_group` |
| 5 | current NDA version accepted | `nda` |
| 6 | root folder available, no overlap | `unavailable` |

Every action declares the stage it needs with `#[VisitorStage(...)]`. An action **without** the attribute is refused, and a unit test reflects over all visitor controllers to enforce it. Checks 1–5 run in one database transaction.

**Rationale**:
- A deny-by-default stage is the only practical way to make FR-015, FR-019, FR-025 and FR-028 hold for routes added later.
- `OC\DB\Connection` sends reads outside a transaction to a **replica**. Without the transaction a removed visitor could keep access for the replication delay, breaking FR-019 and SC-006.
- Effective state is computed from `state`, `opens_at`, `deadline` and the current time, so the deadline does not depend on cron.

Visitor controllers use `#[PublicPage]` and turn on incognito mode (`IUserSession::setIncognitoMode(true)`), so a logged-in account adds no rights.

**Alternatives considered**: extending `AuthPublicShareController` (password-based, `authenticate()` is final, session model is per link); checks inside each controller (easy to omit).

## R6. Nested and overlapping rooms

**Decision**: `root_file_id` is unique. Creation compares the folder's ancestors and descendants with existing room roots, inserts, then checks again and removes the new row if an overlap appeared meanwhile. At runtime:
- the gate walks up from the root's file cache entry; a room below another room's root is suspended;
- the tree builder skips any subtree that starts at another room's root.

**Rationale**: folders can be moved after creation, so a creation check alone does not satisfy FR-006. Both runtime checks read current data; no move listener can be missed. If two people race, both attempts may fail, which is safe.

## R7. Room tree, grants and index numbers

**Decision**: `TreeService` builds one immutable tree per room. `GrantResolver` derives a filtered view per bidder group. Both are cached in `ICacheFactory::createDistributed('dataroom')`, keyed by room id, `room.revision` and the root folder's current etag (plus group id for a view), for at most 5 minutes. Every change to grants, groups, order or numbering increments `room.revision` in the same transaction.

- **Grants**: the closest folder on the path with a grant row for the group decides: `view`, `download` or `none`. No row up to the root means no access.
- **Order**: items with a stored position come first, the rest follow by ascending file id. Creation stores a natural-sort order for existing items. New documents therefore go to the end of their folder and do not shift numbers already cited.
- **Numbers**: 1-based position among siblings, joined with dots.
- **Bidder-specific folders**: in the whole subtree, siblings the group cannot see are removed *before* numbering.
- **Gaps**: saving grants is refused with `409 gaps_need_decision` if a group would see some but not all children of an ordinary folder, until the admin marks it `bidder_specific` or `gaps_accepted`. This is wider than FR-048's "different groups" wording because FR-018 allows no unaccepted gap at all.
- **Undecided folders**: if a later file change creates a gap in a folder without a decision, it is numbered as bidder-specific until an admin decides, and the deal team sees a hint.

**Rationale**: the root etag changes when anything below it changes, so it invalidates the cache as soon as Files itself knows. SC-010 (10,000 documents, 50 groups) rules out rebuilding on each page image. Filtering first and answering everything from the filtered view makes "ungranted" and "missing" the same case.

**Limit**: an ACL change in a third-party app that does not change the etag can leave a *name* visible for up to 5 minutes. Content stays protected by the live check in R3.

**Alternatives considered**: storing numbers on each file event (events are missed for external storage and `occ files:scan`); alphabetical order for new files (shifts cited numbers); per-request SQL for each check (dozens of queries per page image).

## R8. Identifiers shown to visitors

**Decision**: Visitors never receive database ids or file ids. Documents and folders are addressed by `base64url(HMAC-SHA256(room.id_secret, groupId ":" fileId))`, cut to 22 characters, and resolved **only** against the group's filtered view. Participants have a random `public_id`; lookups always include the group id from the session.

**Rationale**: FR-016 and FR-018. Sequential ids reveal how many groups or participants exist, and ids shared by groups could be compared by colluding bidders. A lookup in the filtered view gives the same `404` body for ungranted and missing items.

**Alternatives considered**: file ids plus a permission check (visible gaps, comparable between groups); a mapping table (10,000 × 50 rows).

## R9. Sign-in codes

**Decision**: `dataroom_signins` holds one row per room and address (`HMAC` of the normalised address), created for **any** address entered, invited or not. The row holds the code hash, hash of the requesting browser's nonce, expiry, failed attempts, pause end and email counters.

- **Verify**: first claim an attempt with a conditional `UPDATE … SET failed = failed + 1 WHERE failed < 5 AND not paused`, then compare with `hash_equals`. The fifth failure sets a 15-minute pause. Success deletes the code and resets the counter. A new code does not reset it. After a pause ends, counting starts again.
- **Same work for everyone**: a code is generated and hashed for uninvited addresses as well, but never emailed.
- **Email limits**: one per 30 seconds and 5 per hour for each address and room. Beyond that the answer stays the same and nothing is sent.
- **Server protection**: `#[BruteForceProtection(action: 'dataroom_signin')]` and `#[AnonRateLimit]` on both endpoints; unknown room tokens and wrong codes register an attempt.

**Hiding the email delay**: SMTP time would reveal invited addresses. A `DeferredResponse` (implements `ICallbackResponse`) sends the body with `Content-Length`, flushes, calls `fastcgi_finish_request()` if available, and only then sends the email. The PHP session is already closed (no `#[UseSession]`), so a parallel request cannot measure the delay through the session lock. Because plain `mod_php` cannot always end the response early, both cases are also padded to a common minimum of 1.5 seconds.

**Rationale**: claiming before comparing makes the limit hold under parallel guesses. Sending from cron would take up to 5 minutes, which is too slow for a 10-minute code and SC-007.

**Alternatives considered**: `ILimiter` alone (keyed by IP or account, not by address); `IVerificationToken` (bound to `IUser`); padding only (a slow SMTP server exceeds any fixed delay).

## R10. Visitor sessions

**Decision**: A random 256-bit token in an own cookie `nc_dataroom_<first 12 characters of the room token>`; only its SHA-256 is stored in `dataroom_sessions`, with room, participant, `room.epoch` and a fixed expiry 12 hours after sign-in. Before sign-in the same cookie carries the browser nonce; its value is replaced on success. Set with `Response::addCookie()`: `HttpOnly`, `SameSite=Lax`, `Secure` on HTTPS.

Closing and reopening increase `room.epoch`, so all earlier sessions are void even if cron never cleaned up.

**Rationale**: `ISession` ends with the instance's `session_lifetime`, is wiped by an account logout and is shared with the account identity. The spec requires a fixed 12 hours and separate identities. `Lax` is needed so that the **Join room** link in an email works for someone already signed in.

**Codebase trap**: `Http\Output::setCookie()` ignores the path argument and always uses the webroot. Rooms are therefore separated by cookie name; the server still checks that the session belongs to the room.

**CSRF**: state-changing visitor requests rely on the framework's check (`requesttoken` or the custom `OCS-APIRequest` header). `#[NoCSRFRequired]` is allowed on `GET` only, enforced by the same reflection test as R5.

## R11. Rendering pages

**Decision**: `PageRenderer` produces **clean** page images (JPEG, widths 900 and 1600 px only), stored in app data under `pages/<roomId>/<fileId>/<version>/<width>/<page>.jpg`. `version` is a hash of the file id and etag.

| Source | Way |
|---|---|
| PDF | Ghostscript, one page per call (`-dSAFER`, `-dFirstPage`/`-dLastPage`, `-K` memory limit), run with Symfony `Process` as an argument array with a 30-second timeout |
| Office | `IConversionManager::convert()` to PDF with an explicit destination in this app's app data, then as PDF |
| Raster images | `IPreview::getPreview()` with `cacheResult: false`, one page |

Binaries are found with `IBinaryFinder`. If Ghostscript or a converter is missing, a setup check reports it and affected documents show the file card with a neutral explanation. SVG is treated as an unsupported type.

**Reaching SC-005**: `PreparePagesJob` renders the page count and first page of granted documents in time-limited slices once a room has grants, and again after file changes. On demand, only the requested page is rendered first, so length does not matter; for later pages the next three are rendered along with it.

**Protecting the server (FR-045)**: `dataroom_leases` (unique key plus expiry) limits work to 2 parallel renderings per visitor and `preview_concurrency_new` (default 4) for the instance, and ensures each page is rendered once. When busy the answer is `429` with `Retry-After`. Sources over 512 MB or 5,000 pages are refused.

**Clean-up**: a daily job removes superseded versions and pages unused for 30 days. Deleting a room removes its directory.

**Rationale**: the existing PDF preview provider only renders page 1 (`[0]`) through Imagick, which itself calls Ghostscript. Calling Ghostscript directly adds no new system requirement, gives timeouts and page ranges, and avoids the ImageMagick policy that disables PDF on Debian and Ubuntu. Leases in the database work without Redis and survive a crashed process, unlike `DBLockingProvider` locks with their long lifetime.

**Alternatives considered**: PDF.js in the browser (delivers the original, violates FR-017); Imagick for each page (no usable timeout, distribution policies); Poppler (an additional package).

## R12. Watermarks

**Decision**: `Watermarker` draws the text with GD (`imagettftext`, rotated, repeated over the page) into the clean image **in memory, for each request**. The result is never written to disk or cache. Page responses use `Cache-Control: no-store, private`. If drawing or encoding fails, the response is an error with no image.

Text comes from the room's template with `{email}`, `{group}`, `{datetime}` and `{room}`, substituted once so that a group named `{email}` is not expanded. Date and time include the time zone. Fonts are the TTF files in `core/fonts` (Noto Sans, with SC/TC/JP/KR/HK as fallback). Characters no font covers are written as `U+XXXX` so an address stays readable.

**Rationale**: FR-039, FR-040 and FR-043. GD is a hard requirement in `composer.json`; Imagick is not.

## R13. Downloads and generated files

**Decision**: No new PHP dependency.

- **Watermarked PDF**: `ImagePdfWriter` streams a PDF with one watermarked JPEG per page (`DCTDecode`). Pages are images, so the watermark cannot be removed as a separate layer.
- **Long documents**: `POST …/download` renders missing clean pages for up to 10 seconds and returns progress; the page repeats it until `ready`. Only then does `GET …/download` stream the file. Watermarks are drawn while streaming; if one fails the stream is aborted and leaves an incomplete file, never an unmarked page.
- **Index as PDF**: rows drawn with GD and written by the same `ImagePdfWriter`, streamed page by page.
- **Index as XLSX**: written with `ZipArchive` and `XMLWriter`, all text as inline strings, so nothing is evaluated.
- **CSV**: values starting with `=`, `+`, `-`, `@`, tab, carriage return or newline are prefixed with an apostrophe; semicolons and quotes are quoted by `fputcsv`.

**Rationale**: PDF, Office and index output need no text editing features. A library such as TCPDF or PhpSpreadsheet would have to be added to the separate `3rdparty` repository for a small part of its functionality.

**Trade-off**: downloaded PDFs and the index PDF are not searchable or readable by screen readers. The XLSX is the accessible form of the index. The download dialog says that downloaded PDFs contain page images.

## R14. Webhook delivery and internal addresses

**Decision**: Own outbox table and `DeliverWebhooksJob` (time-sensitive, runs at every cron run). Events are inserted in the same transaction as the activity record. Attempts: immediately at the next cron run, then after 5, 10 and 15 more minutes (3 retries over 30 minutes).

`WebhookDestinationGuard` is used by saving, testing and delivery alike:

1. scheme `http` or `https`; no user name or password in the URL;
2. resolve A and AAAA records; **every** address is classified with `OC\Net\IpAddressClassifier`;
3. all public: allowed. Any internal: allowed only if exact host and port are on the approved list. Loopback, link-local (including `169.254.169.254` and `fd00:ec2::254`), multicast and unspecified addresses are always refused and cannot be approved;
4. the request is pinned to the checked address with `CURLOPT_CONNECT_TO`, also through a configured proxy (tunnel mode);
5. redirects are not followed; a `3xx` counts as a failure.

Because the guard has decided, the request passes `nextcloud.allow_local_address => true` to `IClientService`. Response bodies are read as a stream, at most 4 KB, without decompression.

**Rationale and codebase traps**:
- `IRemoteHostValidator::isValid()` returns `true` for everything when `allow_local_remote_servers` is set. FR-057 has no such exception, so the validator cannot be used; the classifier below it can.
- `allow_local_address` also **turns off** DNS pinning and redirect checks in `OC\Http\Client`. Passing it for an approved host without own pinning would open the hole FR-057 closes.
- The setting is per request, so other features are unaffected.

All refusals and connection errors give the same message. Detail goes to the server log without the full URL.

**Alternatives considered**: `webhook_listeners` (configured by instance admins, instance-wide, one attempt, uses the standard address rules, no signature); `QueuedJob` per event (no visible status, no transaction with the event).

## R15. Activity, audit and notifications

**Decision**:
- Room activity lives in `dataroom_events` only. Nothing is published to `OCP\Activity\IManager` (FR-052).
- A page view is recorded before the image is sent. Reading time arrives later, is added only to an existing page view of the same session, and is limited to the time since that view and to 5 minutes per report.
- The webhook's *document viewed* event is sent once per session and document within 30 minutes, not once per page.
- Audit entries use `OCP\Log\Audit\CriticalActionPerformedEvent` with an operation name such as `dataroom.room.created`. They are emitted by services, so API, UI and `occ` are all covered.
- The folder owner gets an `OCP\Notification` and an email, since the `notifications` app may be disabled.

**Reused email sending**: invitations go to a small queue sent by cron, for the deal team and leads alike. In *Draft* they wait until the room opens.

## R16. Administration

**Decision**: An `IDelegatedSettings` page in its own section. Settings are defined in a config lexicon. `getAuthorizedAppConfig()` returns an **empty** list, and all changes go through this app's controller: ordinary settings with `#[AuthorizedAdminSetting]`, approved destinations with no attribute (full admin only) plus `#[PasswordConfirmationRequired]`.

**Rationale**: keys listed in `getAuthorizedAppConfig()` can be written by delegated admins through the generic `provisioning_api` endpoint. That would bypass validation (for example `{email}` in the template) and the audit log, and a broad pattern would include the destinations.

## R17. Owners, team folders and account removal

**Decision**:
- For own folders and received shares, the folder owner is the storage owner (share owner for shares).
- For team folders (mount type `group`), people with management rights take the role. `groupfolders` is not in this repository and has no `OCP` interface for this, so `TeamFolderManagerResolver` calls it optionally behind `class_exists`, as `Share20\Manager` does with Circles. If managers cannot be determined, room creation on that folder is refused, because FR-004 could not be met.
- For external storage without an individual owner, the account whose mount it is counts as owner. For admin-defined mounts, that is the creator.
- `UserDeletedEvent` removes deal-team membership and passes ownership to the longest-standing admin, else to the folder owner, who then becomes room admin.
- Disabled accounts cannot log in; the role check also tests `IUser::isEnabled()`.

## R18. User interface

**Decision**: Vue 3 with `@nextcloud/vue` 9 and `vue-router`, all already in the root `package.json`. Three entry points in `vite.config.ts`: `init` (Files action and sidebar tab), `main` (deal-team app), `room` (visitor pages), plus `settings-admin`.

The visitor page is a `PublicTemplateResponse` and is **not** built on the Files public-share view, which expects a link share. The viewer component is used by visitor, deal-team and preview-as-group pages. Room name and content are absent from the page before sign-in.

**Contexts from `AGENTS.md`**: the Files action is registered for the authenticated Files app only. Public share pages and the Smart Picker must not offer it, because room creation needs an account with sharing rights.

## R19. Tests

**Decision**:
- PHPUnit under `apps/dataroom/tests` for logic, `#[Group('DB')]` for mappers, limits and races.
- Behat feature `build/integration/dataroom_features` for the separation matrix (SC-002, SC-003): each route × each pair of groups, comparing whole responses for ungranted and invented ids.
- Vitest for front-end logic, Playwright for the main journeys.
- An architecture test for R5 and R10 (stage attribute present, no CSRF exemption on writes).

**Rationale**: this is what the repository uses. Behat runs over HTTP and also reaches `public.php`, `remote.php` and preview routes, which unit tests cannot.

## Open verification points

Checked on live instances during implementation. Unless noted, on Debian containers with Apache and `mod_php`.

1. **Ghostscript**: page count and single-page rendering with `-dSAFER` work on 9.55.0 and 10.05.1. In a room with 10,000 documents and 1,250 participants the first page of a 300-page PDF was delivered with p95 234 ms (SC-005: 2 s). The watermark takes 20 ms at 900 px and 42 ms at 1600 px. The room home answers in 65 ms (median, warm cache), and in about 430 ms for the first request after an upload.
2. **Conversion**: `IConversionManager::convert()` writes to an app data path with `richdocuments` 12.0.4 and Collabora 26.04.7. A two-page `docx` took 0.27 s.
3. **`DeferredResponse`**: the answer ends before the email is sent on `mod_php`, PHP-FPM behind nginx with gzip, and FrankenPHP. With a mail server delayed by 5 s, invited and unknown addresses were both answered in 1.52 to 1.55 s with identical answers.
4. **`CURLOPT_CONNECT_TO`**: works through `IClientService` with and without a proxy. The proxy sees `CONNECT` with the checked IP address, and the `Host` header keeps the name. HTTP/1.1 was used; HTTP/2 was not observed.
5. **`groupfolders`** (24.0.0-dev): the manager lookup works. The mount cache has no mount id for team folders, so the folder is then found by its root id. A changed file alters the root etag, a changed ACL does **not**. After an ACL change a name can therefore stay visible for up to 5 minutes (cache lifetime); the content is protected at once, because it is read through the principal.
6. **`RestrictInteractionEvent`**: `isInteractionRestricted()` writes one audit entry per invitation (`users.interaction.allowed` or `users.interaction.restricted`), which includes the receiver's address.

## Decisions made during implementation

| Point | Decision |
|---|---|
| Team folder without explicit managers | Instance admins count as its managers |
| Cancelled webhook deliveries | Stored as `failed` with `last_error = 'cancelled'` |
| Unreachable webhook host | The room's other due deliveries in the same run count the attempt without contact. Attempts run at minutes 0, 5, 15 and 30 |
| Webhook to a loopback address | Refused even if an admin approved it |
| Test events | 20 per hour and room, then `429 too_many_tests` |
| Waiting invitations of removed participants | Kept, with the attempts at the maximum, so they are never sent |
| NDA documents | At most 100 pages and 10 MB, rendered at 1600 px |
| Documents that cannot be shown | Oversize or too many pages: `unsupported`. Missing tools: `unavailable`. A failed rendering is tried again after one hour |
| Office documents | Also OneNote, Visio, WordPerfect, Lotus Word Pro and iWork files. PDF and Office documents with a wrong or missing extension are recognised by their content when a visitor downloads them, and refused |
| Address in two groups | The event is stored with the invitation; room admins are notified by a queued job, so that a lead cannot measure it |
| Progress of downloads | Only `ready` is returned. A document that others have prepared is ready sooner; this difference in time remains, because FR-040 allows the reuse of clean pages |
| Downloads | At most two at a time per person |
| Group names for viewers | Extra route `GET /rooms/{id}/group-names`, because viewers must not read the full group list |
| Partly visible folders | Any partial visibility counts as a gap (R7), which is wider than FR-048 |
| Dark mode of visitor pages | Follows the guest theme of the core, as the login page does |

Known limit: the index PDF of a room with 10,000 documents takes about 8 s and 50 MB of memory. The XLSX of the same room takes 0.1 s.

The complete PHPUnit suite was run on SQLite, PostgreSQL 16, MariaDB 11.4 and Oracle Free 23. Oracle counts the length of text columns in bytes, so columns with names have room for four bytes per character.

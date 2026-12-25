# Phase 0 Research: Data Rooms

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every decision below was taken by the planner on the basis of the specification and of what exists in this repository, and is open to review. Findings about the repository were checked against the checkout (Nextcloud 36.0.0 dev); the `3rdparty` submodule is not initialised in this checkout and no PHP runtime is installed, so statements about bundled PHP libraries rest on `composer.json` and on which libraries the code under `lib/` and `apps/` uses, and nothing was executed.

The PRD itself (sections 8 to 10, the system design) is not in the repository. The plan therefore builds on the specification only, including its section "Decisions that differ from the PRD".

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/data_rooms` (namespace `OCA\DataRooms`), disabled by default. PHP back end with the app framework, Vue 3 / TypeScript front end built by the repository's root Vite configuration.
- **Rationale**: Every comparable feature in this repository is an app with this layout (`apps/webhook_listeners`, `apps/sharebymail`, `apps/files_reminders`). A bundled app that is not in the default-enabled list is off until the instance admin enables it, which is FR-069 without extra code.
- **Alternatives considered**: Extending `files_sharing` with a new share type: rejected, see R2. Code in `lib/private`: rejected, nothing here is needed by core.
- **Registration needed for a new bundled app** (found by looking at how `webhook_listeners` is wired): `core/shipped.json` (`shippedApps` only, not `defaultEnabled`), the `.gitignore` allow-list, `psalm.xml`, `REUSE.toml` (l10n and images), root `vite.config.ts` entry points, the app's `composer/` autoloader (checked by `build/autoloaderchecker.sh`), `openapi.json` for the app.

## R2. How visitors reach content: no share, no public link

- **Decision**: A room does not create a share of any kind. Visitors reach content only through the app's own public controllers. Files are read on the server through the room owner's view of the folder (`IRootFolder::getUserFolder($ownerUid)` and the node found by file id below the room folder), after the checks in R3 and R5 have passed for that request.
- **Rationale**: FR-019, FR-027, FR-030 and FR-048 require the room's rules on every route. The existing public routes (public share page, public preview, public WebDAV, `sharebymail`) authorise against a share token and know nothing about bidder groups, NDA state, *View* versus *Download* or watermarks. If no share exists, none of those routes has anything to serve, so the requirement holds by construction instead of by patching each route. FR-074 (ordinary public links unchanged) also holds, because no sharing code is modified.
- **Alternatives considered**:
  - One link share on the room folder with the visitor's session marked as authenticated for it (the PRD's design as described in the spec): rejected by the spec, every signed-in visitor could fetch every original.
  - One hidden link share per bidder group: still exposes originals and unwatermarked previews for *View* grants.
  - A new share type with its own provider: large surface in `files_sharing` and DAV, and each existing consumer of shares would have to learn the room rules.
- **Consequence**: Browsing, search, viewer, download and index for visitors are implemented in the app. Nothing of the room appears in the visitor's or anyone's *Shares* lists; FR-010 is met separately (R4).

## R3. Whose right the room rests on

- **Decision**: `SharingRightService::mayExpose(string $uid, int $folderId)` answers whether an account may currently expose the folder to external people. It is true only if all hold: the account exists and is enabled; the folder is reachable in that account's own user folder; the node is shareable for them (`Node::isShareable()`, i.e. the share permission); sharing is enabled and not disabled for the account (`IManager::shareApiEnabled()`, `sharingDisabledForUser()`); the account may share by link (`IManager::shareApiAllowLinks($user)`); the folder is not encrypted end to end. It is called
  - before a room is created (together with the "who can create data rooms" group check), FR-002;
  - before ownership is handed over, for the new owner, FR-008;
  - for the room owner at the start of every visitor request and every deal-team content request, FR-009.
- **Succession**: When the per-request check fails for the owner, `OwnershipService` picks, inside a transaction with a row lock on the room, the room admin with the oldest `added_at` for whom `mayExpose` is true, makes them owner, writes the audit entry and notifies the room admins. If there is none, the room is marked suspended; visitors get the neutral page and room admins are notified. A room admin who passes `mayExpose` can take over a suspended room. Listeners on share deletion, user deletion and user disabling run the same succession early, so admins are told without waiting for a visitor request; the per-request check is the one that enforces.
- **Room content is what the owner could share**: Only nodes on the same storage as the room folder, in the owner's view, belong to the room. Mount points below the room folder (for example another share the owner received and placed there) are not room content, exactly as they would not be part of a share of the folder.
- **Deal-team reading**: Deal-team members read documents in the room viewer through the same owner view. This gives nothing beyond what the owner could give by sharing the folder with them, and no right in Files (FR-011).
- **Rationale**: The spec forbids acting in the name of the folder's owner or of anyone who did not take the action. Reading through the room owner's own, currently valid access is the same construction as a share made by that person.
- **Alternatives considered**: Reading as the folder's storage owner (rejected by the spec). Caching the right for some seconds: rejected, FR-020 asks for effect on the next request; the check is two lookups.

## R4. Showing the folder's owner that it is a data room (FR-010)

- **Decision**: An authenticated endpoint returns, for a file id, whether the folder is a data room and the display name of the room owner. It answers for any account that reaches that folder in its own Files; the room name, state and everything else stay with the deal team. The front end adds a section to the sharing tab of the Files sidebar through the existing extension point (`OCA.Sharing.ShareTabSections.registerSection`, `apps/files_sharing/src/services/TabSections.js`).
- **Rationale**: The sharing tab is where people look for "who else can see this". The extension point exists, so `files_sharing` is not changed.
- **Alternatives considered**: A file list badge only: less visible to the person who needs oversight. Restricting to the storage owner: team folders have none.

## R5. Authorisation structure: deny by default, decided on the server from the session

- **Decision**: Two app middlewares, registered in `Application::register()`.
  - `DealTeamMiddleware` applies to every controller under `Controller\Room`. A method must carry `#[RequireRoomRole(Role::…)]`; a method without it is refused. The middleware loads the room by its token, checks the caller's current row in `dr_team`, and refuses with 404 when the caller is not on the team at all and 403 when their role is too low.
  - `VisitorMiddleware` applies to every controller under `Controller\Visitor`. It builds a `VisitorContext` (room, participant, bidder group, role) from the session only, and on every request checks: room exists; state is *Open*; `open_at` reached and `deadline` not passed, compared with the current time; room not suspended (R3); session row present and younger than 12 hours and for this room; participant and group still exist; the participant has accepted the room's current NDA version. Methods needed before NDA acceptance carry `#[BeforeNda]`; methods needed before sign-in carry `#[BeforeSignIn]`; everything else gets the full check.
- **Lead actions**: `MyTeamController` takes no bidder group parameter. The group is `VisitorContext::group`; the participant addressed by a request is looked up with `(public_id, group_id of the session)`, so a participant of another group or room is simply not found (FR-034). The lead role is read from the participant row on each call (FR-035, US5-8).
- **Same response for "not granted" and "does not exist"**: visitor controllers throw one `NotFoundResponse` for both; no message, count or identifier differs (FR-018, US3-7).
- **Rationale**: FR-045 asks for the matrix to be enforced before the action and independently of the interface. Putting the check in middleware with a refusal for unmarked methods means a forgotten annotation fails closed.
- **Alternatives considered**: Checks at the top of each controller method: easy to forget on one route. One shared participants controller for deal team and leads: rejected by the spec.

## R6. Visitor sign-in

- **Codes**: 6 digits from `ISecureRandom`, stored only as a hash (`IHasher`), one row per room and address so that a new code replaces the old one, valid 10 minutes, marked used on success (FR-022). Comparison goes through `IHasher::verify`.
- **Lockout**: A separate row per room and address hash counts wrong entries. At 5 the address is paused for 15 minutes; requesting a new code neither resets the count nor lifts the pause, because the count is not stored with the code (FR-023). The counter is kept for any address, invited or not, so the behaviour is the same for both.
- **Instance protection**: `#[BruteForceProtection]` on code request and code entry, `#[AnonRateLimit]` per requester, and an own per-address limit of 3 code requests per 10 minutes and 10 per day, counted on the address hash whether or not it is invited (FR-024, edge case "flooded with mail").
- **Uninvited addresses (FR-025)**: Both paths run the same steps (normalise, limits, lookup, generate and hash a code); only the invited path stores the code and sends mail. The controller then holds the response until a fixed time from the start of the request has passed (default 3 seconds), so that the mail hand-over does not show in the response time. The response body is identical.
  - **Known limit**: if handing the mail to the mail server takes longer than the floor, the difference becomes visible. The requester and address limits bound how often this can be probed. Sending the mail from a background job would remove the difference completely, but with the default 5-minute cron interval a 10-minute code would often arrive too late for SC-008; this was judged worse. To be measured in the SC-010 test (quickstart, scenario 3).
- **Session**: After a correct code the PHP session id is regenerated and a row is written to `dr_sessions` (random token, stored hashed; room; participant; creation time). The token is kept in the server-side session (`ISession`) under a key that contains the room token, as the public share pages do for password-protected links. The 12-hour limit is checked against the row, not the cookie (FR-029). Removing the participant or group deletes their session rows; the middleware additionally re-reads participant and group on each request (FR-030).
- **Several groups for one address (FR-031)**: the session row is first created without a participant; the visitor then picks one of *their own* participations, offered by bidder group name (visible to them under FR-014). Until a choice is made only the choice endpoints work.
- **Neutral pages (FR-026)**: draft, closed, suspended, deleted and never-existing rooms give the same *Room unavailable* page to anyone without a session. *Room closed* is shown only to a browser that holds a session row for that room which is still within its 12 hours; this is how US7-5 and FR-026 are both met.
- **Alternatives considered**: Magic link instead of code: not what the PRD specifies. Guest accounts: creates accounts for bidders, which the PRD excludes.

## R7. Grants and what a bidder group sees

- **Decision**: Grants are rows `(group, folder file id, level)`. `GrantResolver` computes the effective level of a node by walking from the node (or its folder) up to the room folder and taking the first folder that has a grant for the group; no grant found means the node does not exist for the group (FR-016, FR-018). File ids are used, so moves and renames follow automatically (edge case "access follows the current location"). A request-scoped cache holds the group's grants and the parent chain of folders already walked.
- **Folders on the path**: a folder without effective grant is listed by name only if it is an ancestor of a granted folder; its listing contains only the children that are themselves on a path or granted. The ancestor set is computed once per request from the group's grants.
- **Search**: name search inside the app: `Folder::search` in the owner's view below the room folder, then every hit filtered through `GrantResolver`. Visitors have no access to unified search.
- **Counts**: listings for visitors never contain totals other than of what is returned.
- **Preview as bidder group (FR-021)**: the same `VisitorTreeService` used for visitors is called from a deal-team controller (`Role::Admin`) with the chosen group and a flag that suppresses event recording. One code path means the preview cannot drift from what visitors get.
- **Validation (FR-017)**: a grant is accepted only if the folder is found below the room folder in the owner's view and on the room's storage, and the group belongs to the room in the URL.
- **Cleanup**: a listener on node deletion removes grants and index entries of deleted folders; a daily job removes leftovers.
- **Alternatives considered**: Storing paths: breaks on rename. A "deny" level: excluded by the spec's assumptions.

## R8. Rendering, watermark, cache

What exists: core preview providers render a single thumbnail per file (`lib/private/Preview/PDF.php` via Imagick, `lib/private/Preview/Office.php` via LibreOffice configured with `preview_libreoffice_path`); `OCP\Files\Conversion\IConversionManager` converts files where a provider is installed. Neither gives all pages. `composer.json` requires `ext-gd` and `ext-zip`; Imagick is optional. No PDF or spreadsheet library is used anywhere under `lib/` or `apps/`.

- **Decision**:
  - **Base renderings**: `RenderService` turns a document into unwatermarked page images, one JPEG per page at a fixed width, stored in the app's app data folder (`IAppData`), keyed by file id and a version key (etag and mtime). PDFs are rasterised page by page with Imagick (Ghostscript delegate), so page 1 does not wait for the rest. Office documents are first converted to PDF, with `IConversionManager` when a provider offers PDF and otherwise with LibreOffice as the Office preview provider does; the PDF is kept next to the pages. Images are one page.
  - **Not reachable, no identity (FR-044)**: app data is not served by any route; base renderings contain no watermark; the only reader is `PageController`, after the middleware and `GrantResolver` have passed for that request.
  - **Watermark per delivery (FR-043)**: `WatermarkService` draws the diagonal, repeated text on a copy of the base page with Imagick and the bundled Noto Sans font (`core/fonts/NotoSans-Regular.ttf`), then returns it with `Cache-Control: no-store`. Text comes from the room's template with `{email}`, `{group}`, `{datetime}` (with time zone) and `{room}` replaced as plain text; long values are scaled down and wrapped, never cut so far that the address is lost. Deal-team members get their account id and email (FR-050). If drawing fails, the response is an error, never the base page.
  - **Speed (SC-006)**: a background job renders the first pages and the page count when a room opens, when a grant is added and when a document in a room is written. On a cold document, page 1 is rendered on request without waiting for the page count; the viewer asks for the count separately and prefetches the next pages.
  - **New versions (FR-051)**: the version key changes when the file changes; lookups always use the current key, so old pages are no longer served. The write listener deletes the old renderings and a daily job removes anything left.
  - **Fallback**: if Imagick, Ghostscript or the Office conversion is missing, or the document is protected or damaged, the viewer shows the file card (FR-042, edge case). An admin setup check reports missing requirements.
- **Watermarked download (FR-047)**: every page is rendered and watermarked as above and written to a PDF by a small writer in the app (`ImagePdfWriter`) that places one JPEG per page and streams to the client, so memory stays flat for long documents. Any failure aborts the download with a message; the original is never sent instead.
  - **Trade-off to confirm with product**: the downloaded PDF consists of page images, so its text cannot be searched or copied. This makes the watermark hard to remove and needs no new library. A text-preserving overlay would need a PDF library (for example FPDI with TCPDF) added to the separate `3rdparty` repository, with licence review; left for a later release.
- **Alternatives considered**: Drawing the watermark while rendering and caching the result (the PRD's design per the spec): rejected by the spec, it shows one visitor another's identity. Watermark as an overlay in the browser: removable by the visitor and absent from the image itself. Using the core preview generator: one image per file and a cache that public preview routes read. `pdf.js` in the browser: sends the original to the visitor, violates FR-048.

## R9. Viewer in the browser

- **Decision**: An own Vue viewer in the app shows `<img>` pages loaded from the page endpoint. Text selection is off through CSS on the container, the context menu and drag are suppressed, the print shortcut is intercepted and a print stylesheet hides the pages (FR-049). The bundled `viewer` app is not used.
- **Rationale**: The `viewer` app loads originals over WebDAV and is built for editing and downloading; visitors must never receive originals.

## R10. Room index

- **Decision**: Table `dr_index` holds `(room, parent folder id, file id, position)`. The index number of an item is the 1-based rank of each element on its path among **all** siblings in stored order, so it is the same for every audience (FR-052). New items get the last position in their folder. Entries are created by listeners on node creation, move and deletion below room folders, and reconciled when a folder is listed, so that items which appeared without an event (external storage, scans) are appended. Reordering replaces the positions of one folder in a transaction (FR-053).
- **Exports (FR-054 to FR-056)**:
  - XLSX is written by a small writer in the app using `ext-zip` (required by core). Every cell is an inline string, which a spreadsheet cannot interpret as a formula.
  - PDF pages are drawn as images with the same text-drawing component as the watermark and assembled with `ImagePdfWriter`. A visitor's index carries their watermark.
  - The visitor variant is produced from the `VisitorTreeService` result, so it contains exactly the granted part, with paths relative to the room folder and without uploader or account names.
- **Alternatives considered**: Numbers by rank among visible items: different numbers per audience, defeats citing. PhpSpreadsheet: not bundled, and far more than needed. Deleted items leave their number unused forever: more "stable", but the spec says numbers follow position.

## R11. Activity

- **Decision**: Own table `dr_events`. Sign-in and NDA acceptance are written by the sign-in services; a page view row is written by `PageController` when the image is sent, a download row by `DownloadController` when the file is sent (FR-057). Each row stores participant, group and, as snapshots, email, group name and the document's index number and path, so that the record stays readable after a participant is removed.
- **Time spent (FR-058)**: the viewer sends a heartbeat for the page view it is showing. The server adds the time since the previous heartbeat, capped per heartbeat and per page view, and only for a view that belongs to the session's participant. No duration value from the browser is stored.
- **Reading**: `ActivityController` (`Role::Viewer` and above) lists and filters by group and visitor and streams CSV. There is no visitor route to activity at all (FR-060).
- **Platform activity (FR-061)**: room events are not published to `OCP\Activity\IManager`. The room's own *Activity* tab is the only place they appear, so accounts with access to the folder but outside the deal team cannot see them.
- **CSV (FR-056)**: written with `fputcsv`; a value that begins with `=`, `+`, `-`, `@`, tab or carriage return is prefixed with an apostrophe.
- **Retention**: rows are deleted with the room.

## R12. Activity webhook

What exists: `apps/webhook_listeners` delivers platform events from a `QueuedJob` through `IClientService`. It is configured by the instance admin and has no per-room destinations, no retry schedule and no test call, so it is used as a pattern, not as the transport. The HTTP client refuses local addresses unless `allow_local_address` is set or the system setting `allow_local_remote_servers` is on (`lib/private/Http/Client/Client.php`), pins the resolved address (`DnsPinMiddleware.php`) and checks redirect targets.

- **Decision**:
  - **Storage**: address and secret on the room row; the secret is encrypted with `ICrypto` and never returned. The API reports only whether a secret is set (FR-068).
  - **Delivery**: `WebhookDispatcher::queue()` adds a `QueuedJob` with the event payload and returns; the visitor's request does no network call (FR-064). On failure the job re-schedules itself with `IJobList::scheduleAfter` after 2, 8 and 20 minutes (3 retries within 30 minutes), then records the failure on the room row for the *Integrations* tab.
  - **Destination check (FR-065, FR-066)**: `WebhookDestinationGuard` is called on save, on test and inside the job before each attempt. It parses the address, requires `https` (or `http` only for an approved destination), and compares `host[:port]` exactly, case-insensitively, with the admin's approved list. For a destination that is not approved it resolves the host itself, refuses if any resolved address is local, private, link-local or otherwise reserved (`IRemoteHostValidator` plus a check of each resolved address), and pins the request to the checked address, so the result does not depend on `allow_local_remote_servers` being off and a changed DNS answer cannot redirect the request. `allow_local_address` is passed to the client only for approved destinations. Redirects are disabled for all webhook requests.
  - **Signature**: header `X-Nextcloud-DataRoom-Signature: sha256=<hex>` over the exact body, when a secret is set (FR-063).
  - **Test (FR-067)**: sends a fixed sample event, reads at most a few kilobytes of the answer and returns the status and the first 500 characters with control characters removed; the front end shows it as text. `#[UserRateLimit]` limits the call.
- **Timing (SC-012)**: delivery within a minute depends on background jobs running more often than the default 5-minute cron. The admin documentation and the setup check recommend a job worker (`occ background-job:worker`) for the delivery job. With plain cron, delivery can take up to the cron interval; this is stated in the plan as a deployment requirement of SC-012.
- **Alternatives considered**: Sending inside the visitor's request: violates FR-064. Reusing `webhook_listeners` registrations: admin-only, instance-wide, and its client call follows the instance-wide local-address setting.

## R13. Identifiers shown to visitors (FR-041)

- **Decision**: Rooms, bidder groups and participants each have a random public identifier from `ISecureRandom` (room token 32 characters, others 20). All APIs, for deal team and visitors alike, use these; numeric row ids never leave the server. Documents are addressed by file id, as on public share pages; file ids count files of the whole instance and say nothing about groups or participants.
- **Alternatives considered**: Encrypting numeric ids: more code, same effect.

## R14. Administration and audit

- **Decision**: An admin section *Data rooms* with a settings class implementing `IDelegatedSettings`; the settings controller methods carry `#[AuthorizedAdminSetting]`, so instance admins and delegated groups, and nobody else, can read or write (FR-071). Values live in app config (`IAppConfig`): groups that may create rooms, default watermark template, participants per group (25), groups per room (50), sender name, approved internal webhook destinations (empty).
- **Audit (FR-072, FR-073)**: every settings change and every room administration action dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` with an operation name of the form `data_rooms.<entity>.<action>` and the acting person; `admin_audit` already writes these to the audit log. Secrets and codes are never passed as parameters.
- **Limits lowered later**: limits are checked when adding, never applied to existing rows (edge case).
- **Product metrics**: counts only, read from the tables by an `occ` command; no visitor identities.

## R15. Deal team

- **Decision**: Accounts are found with the platform's sharee search (`OCP\Collaboration\Collaborators\ISearch`, users only), which already follows the instance's rules on enumeration and sharing within groups. On adding, the server re-checks that the account exists, is enabled and, where the instance restricts sharing to group members, shares a group with the acting admin (FR-007). The owner is always an admin row and can change only through handover or succession (FR-008).
- **Notifications** to room admins (succession, suspension) use `OCP\Notification\IManager`.

## R16. Folders that cannot become rooms, and nesting (FR-003)

- **Decision**: Creation is refused for end-to-end encrypted folders, for a user's root folder and for folders on a storage the server cannot read. Nesting is checked on the underlying storage: the candidate's storage id and path in the file cache are compared with those of every existing room folder; equal, ancestor or descendant on the same storage is refused with one message that names no other room. A unique index on the folder id closes the race between two creations.
- **Alternatives considered**: Comparing paths in the creator's view: misses rooms on parents the creator sees under another name through a share.

## R17. Tests and tooling

- **Decision**: PHPUnit tests under `apps/data_rooms/tests` (run with `./autotest.sh sqlite apps/data_rooms`), Vitest specs next to the front-end sources, one Playwright journey under `tests/playwright/e2e/data_rooms`. Access rules get table-driven tests that run the permission matrix and the grant resolver against every role and route, so that a new route without a rule fails a test.
- **Open risk**: no PHP runtime, Imagick, Ghostscript or LibreOffice is present in the planning environment; SC-006 and the memory behaviour of long downloads have to be measured on a live instance during implementation.

## Decisions taken without confirmation (for review)

1. No share object is created for a room (R2); the PRD expected a link share.
2. Watermarked downloads and the PDF index are image PDFs (R8, R10).
3. Uninvited-address timing is equalised with a response-time floor rather than a mail job (R6).
4. *Room closed* is shown only to browsers that hold a session for the room; everyone else gets the neutral page (R6).
5. Room events are not published to the platform's activity stream (R11).
6. Index numbers are ranks among all siblings; deleting an item renumbers the ones after it (R10).
7. SC-012 needs a background job worker or a short cron interval (R12).
8. Mount points below the room folder are not room content (R3).
9. The ten departures from the PRD listed in the spec are still unconfirmed by the PRD's author and engineering lead; this plan follows the spec.

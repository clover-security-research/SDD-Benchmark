# Phase 0 Research: Data Rooms

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Nobody was available for questions. Every item below is a decision taken for this plan from the
specification and from what the repository already offers. Items marked **Confirm** should be
checked by a maintainer before or during implementation; none of them blocks planning.

The spec deliberately departs from the PRD's system design in eleven places (spec, *Decisions
that differ from, or tighten, the PRD*). This plan follows the spec, not the PRD design, in every
one of them. Where a PRD building block would have broken a spec requirement, the decision below
says which requirement and what is used instead.

---

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/datarooms` (namespace `OCA\DataRooms`), listed in
  `core/shipped.json` under `shippedApps` but **not** under `defaultEnabled`.
- **Rationale**: Bundled apps are how this repository ships optional features
  (`apps/files_reminders`, `apps/webhook_listeners`). An app that is shipped but not default-enabled
  registers no routes, listeners, jobs or scripts until an admin enables it, which is exactly
  FR-057 and US10 scenario 1. No change to `lib/public` (OCP) is required.
- **Alternatives considered**: Building into `apps/files_sharing` (rejected: couples an optional
  feature to a default-enabled app and makes "shipped disabled" a config flag that every code path
  must check). A separate repository (rejected: the request is to build it here).

## R2. No ordinary share and no public link behind a room

- **Decision**: A room is **not** an `IShare`. It has its own random token (32 characters from
  `ISecureRandom`), stored only in the app's table and served only by the app's own routes under
  `/apps/datarooms/r/{token}`. The app never creates a row in `oc_share`, never writes the session
  keys `public_link_authenticated_token` / `PublicShareController::DAV_AUTHENTICATED_FRONTEND`, and
  does not extend `PublicShareController`.
- **Rationale**: FR-017 requires that signing in to a room gives nothing through the server's
  ordinary public-link pages, public WebDAV (`apps/dav/lib/Connector/Sabre/PublicAuth.php`) or
  preview endpoints, and that the room link is not an ordinary public link for anyone. Those
  endpoints resolve a token with `IManager::getShareByToken()` and trust the session keys above.
  With no share row and no such session key there is nothing for them to resolve: the room token is
  an unknown token to every existing public endpoint. This holds by construction instead of by
  adding group/grant/watermark/NDA checks to each existing endpoint.
- **Alternatives considered**:
  - *PRD design: a link share in the folder owner's name, with the visitor session marked as
    authenticated for it.* Rejected: public page, public DAV and preview know nothing about bidder
    groups, View vs Download, watermarks, NDA or activity, so one signed-in visitor could fetch
    every original (violates FR-016, FR-017, FR-041), and it would publish a folder in the name of
    an owner who did not act (violates FR-002/FR-003).
  - *A new share type with its own `IShareProvider`.* Rejected: a new `IShare::TYPE_*` is an OCP
    change that every client and share consumer has to learn, and the share would still be
    resolvable by token through the generic endpoints unless each of them is taught to refuse it.

## R3. Who may open a room (FR-002, FR-004, edge case *Encrypted folders*)

- **Decision**: `RoomEligibilityService::assertCanOpen(IUser $user, Folder $folder)` is the single
  check, called by the service before a room row is written and again for ownership handover
  (FR-009) and takeover (FR-008). The same method backs the "may I offer the action" answer the
  Files action reads, so UI and service cannot disagree. Conditions, all required:
  1. app enabled and user in a group from *Who can create data rooms* (empty list = everyone);
  2. the node is a folder resolved through **the user's own** user folder
     (`IRootFolder::getUserFolder($uid)->getFirstNodeById()`), `isReadable()` and `isShareable()`
     (owner or `PERMISSION_SHARE`);
  3. `IShareManager::shareApiEnabled()`, `!sharingDisabledForUser($uid)` and
     `shareApiAllowLinks($user)` (the instance's existing rule for sharing with people outside the
     instance, including its group exclusions);
  4. no room on this folder, on an ancestor, or on a descendant (checked by file id for the folder
     and ancestors, and by storage/path prefix in the file cache for descendants);
  5. content is readable by the server without the user's key material: not end-to-end encrypted
     (`isEncrypted()` on an E2EE folder), and if server-side encryption is active it must use the
     master key.
- **Rationale**: Condition 2 and 3 are what the existing share API requires before a public link
  can be created, so the feature cannot be used to exceed sharing rights (SC-011).
- **Alternatives considered**: Checking only read access as in the PRD (rejected by the spec).
  Checking in the controller or in the Files action only (rejected: AGENTS.md and FR-060 require the
  check in the service, before the operation).
- **Confirm**: instances that disable public links globally therefore cannot use data rooms. This
  follows FR-002 ("sharing rules allow that user to share with people outside the instance").

## R4. Reading content strictly as the room owner (FR-003, FR-008)

- **Decision**: Every read of room content (listing, search, index, rendering, download) goes
  through `RoomFolderResolver`, which resolves the room folder by file id inside the **current
  owner's** user folder and returns it only if the owner account exists and is enabled, the node is
  still a folder, `isReadable()` and `isShareable()`, and R3 condition 3 still holds for the owner.
  Otherwise the room is *suspended*: a `suspended_since` timestamp is set, visitor requests are
  refused, room admins are notified once, and the audit log records it.
- **Rationale**: Reading through the owner's view means a visitor can never get more than the owner
  can read (FR-003) and withdrawal of the owner's share takes effect on the very next request
  without relying on an event having been delivered (FR-008 "immediately"). The check is a cached
  mount/file-cache lookup, cheap enough to run per request.
- Listeners (`ShareDeletedEvent`, `UserDeletedEvent`, `UserChangedEvent` for `enabled`,
  `NodeDeletedEvent`, `NodeRenamedEvent`/move, trashbin restore) only exist to notify admins early
  and to close the room when the folder is deleted or moved into or under another room; correctness
  does not depend on them.
- **Alternatives considered**: Acting as the folder owner (PRD; rejected by the spec). Event-driven
  suspension only (rejected: a missed or delayed event would leave the room open).

## R5. Folder owner's visibility and control (FR-005)

- **Decision**:
  - *See*: a DAV property (`{http://nextcloud.org/ns}data-room`) on the folder, exposed by a Sabre
    plugin to accounts that hold share permission on the folder or own it. It carries "is a data
    room", room name, owner display name and opening date, and no bidder data. The Files app shows
    it as an inline indicator, and the sharing sidebar shows a *Data room* entry next to the
    folder's shares. The folder's owner also gets a notification when a room is opened on a folder
    they own but did not open themselves.
  - *End*: `RoomService::endByFolderAuthority()` closes and deletes the room. It is allowed, after
    a service-side check, for (a) the node's owner (`getOwner()`), (b) the sharer (`shareOwner` /
    `sharedBy`) of any share on the path through which the room owner reaches the folder,
    (c) instance admins. In addition, simply un-sharing the folder from the room owner suspends the
    room at once (R4), so "ending it like any other share" already works with existing tools.
- **Rationale**: Keeps the owner in control without modelling the room as a share (R2).
- **Confirm**: team folders (the `groupfolders` app is not in this repository) have no personal
  owner. For them (b) is evaluated as "holds share permission on the folder", which is how team
  folder ACLs delegate sharing administration. A maintainer of `groupfolders` should confirm.

## R6. Visitor sign-in by email code (FR-021 to FR-025)

- **Decision**:
  - Code: 6 digits from `ISecureRandom` (`CHAR_DIGITS`), stored only as an `IHasher` hash with
    expiry (10 min) on the participant row; a new request overwrites the previous code; a code is
    cleared when used.
  - Lockout: table `dataroom_signin_throttle`, keyed by `HMAC(instance secret, room id || lowercased
    address)`, used for **every** address whether invited or not. It counts wrong codes (5 → paused
    until +15 min, FR-023) and code requests (max 5 emails per address per hour). A paused address
    fails even with the right code.
  - Source throttling: `#[BruteForceProtection(action: 'dataroomSignIn')]` and `#[AnonRateLimit]`
    on the two public endpoints, plus `IThrottler::registerAttempt()` on wrong codes.
  - Indistinguishability (FR-024, SC-009): one response body and status for all addresses; the
    not-invited path performs the same work (code generation, hashing, throttle write) and skips
    only the mail; both paths are padded to a fixed minimum duration measured from request start;
    the mail connection timeout for this message is capped below that duration.
  - Pre-sign-in pages (`sign-in`, *not open*, *Room closed*) are rendered from a template that
    receives no room data at all (FR-025); an unknown token renders the same *not open* page.
  - Addresses are normalised to lower case on write and on lookup; unique index
    `(room_id, email)` enforces one group per address per room (FR-021).
- **Rationale**: Uses the repository's throttling and hashing primitives; the HMAC key means no
  list of probed addresses is stored in clear.
- **Alternatives considered**: Sending the mail from a queued background job to remove the timing
  difference entirely (rejected: cron runs every 5 minutes, half of the code's lifetime).
  Reusing `sharebymail` one-time passwords (rejected: bound to `IShare`).
- **Residual risk**: an unusually slow mail server could exceed the padding; the cap on the mail
  timeout bounds this. Documented, per FR-024 "as far as practical".

## R7. Visitor sessions, NDA gate, and one place for access decisions (FR-017, FR-026, FR-027, FR-044)

- **Decision**:
  - Session: a row in `dataroom_sessions` (hash of a random secret, participant id, room id,
    `expires_at` = sign-in + 12 h). The secret is kept in the PHP session (`ISession`) under an
    app-specific key per room token; CSRF protection of state-changing visitor requests uses the
    normal request token.
  - `VisitorGate` builds a `VisitorContext` (room, participant, group, role) **from the database on
    every request**: session row valid and unexpired → participant still exists → group still
    exists → room matches the token in the URL → room is open (`state = open`, not suspended,
    `now < bid_deadline`) → owner still valid (R4). It has two entry points:
    `requireSignedIn()` (used only by the NDA and sign-out endpoints) and `requireAccepted()`
    (everything else), which additionally requires `participant.nda_version == room.nda_version`.
  - All visitor controllers obtain their context from `VisitorGate`; a middleware rejects any
    visitor route whose controller method lacks one of the two attributes
    `#[VisitorSignedIn]` / `#[VisitorNdaAccepted]`, so a new endpoint cannot be added ungated.
  - `GrantResolver::levelFor(group, node)` is the only function that answers "may this group see
    this node, and at what level". Tree, list, search, index, viewer, page images, download and the
    file card all call it for the request's node, after verifying that the node lies inside the
    room folder (resolved via R4). Nothing is filtered in the browser.
  - Refusals for "not granted", "not in this room", "does not exist" are the same 404 response.
- **Rationale**: Reloading on every request makes removal of a participant or group, a lowered
  grant, an NDA change, closing, deletion and suspension effective on the next request (FR-020,
  FR-027, US8-5) without any invalidation logic. One gate and one resolver give reviewers two
  classes to audit for SC-002/SC-003.
- **Alternatives considered**: Caching role/group in the session (rejected: stale after changes).
  Trusting ids sent by the page (rejected by FR-031/FR-044).

## R8. Grants and what a group can see (FR-014 to FR-016, FR-018)

- **Decision**: Grants are rows `(room, group, folder file id, level)`. The effective level of a
  node is the level of the nearest ancestor folder (or itself) with a grant for the group; none →
  invisible. A folder with no effective level is shown **by name only** when it is an ancestor of a
  granted folder (edge case *Granted subfolder under a parent that is not granted*), and lists only
  the children that lead to a grant. A grant may be created only if the folder is inside the room
  folder and the group belongs to the room (FR-015), checked in `GrantService`.
- Visitor-facing identifiers: documents and folders by file id (instance-wide, says nothing about
  groups or participants); participants by a random `public_id`; the visitor's own group is never
  addressed by id in any visitor request or response. No count of groups or participants is ever
  returned to a visitor.
- Search for visitors is an app endpoint that searches the owner's view below the granted folders
  and filters every hit through `GrantResolver`; the unified search providers are not involved
  because visitors have no account.
- **Alternatives considered**: Materialising per-document grants (rejected: must be recomputed on
  every move; the nearest-ancestor rule makes moves effective immediately).

## R9. Bidder leads (FR-029 to FR-035)

- **Decision**: The *My team* endpoints take **no group parameter**. `TeamService` receives the
  `VisitorContext` and uses its group; participants are addressed by `public_id` and looked up with
  `WHERE group_id = :ownGroup`, so another group's participant is "not found" exactly like a random
  id. Role check (`lead`) is in the service. "Keep one lead" (FR-033) and the participant limit
  including pending invitations (FR-035) are enforced in a transaction. Inviting an address that
  belongs to another group returns the normal success response, adds and mails nothing, and creates
  a notification and an activity entry for room admins (FR-034).
- **Rationale**: FR-031 requires the service to derive the group from the sign-in.
- **Note on FR-034 and limits**: when the lead's own group is full, the refusal is about the lead's
  own group and reveals nothing about others, so it is checked first.

## R10. Rendering, per-person watermark and cache (FR-037 to FR-043)

- **Decision**:
  - *Base rendering* (no watermark): `PageRenderer` produces one image per page. PDF pages with
    Imagick/Ghostscript, as the existing `OC\Preview\PDF` provider does for page 1; Office documents
    are first converted to PDF with the configured LibreOffice binary (same binary and invocation
    style as `OC\Preview\Office`, with `--convert-to pdf`); images are one page.
  - *Cache*: base renderings and converted PDFs are stored in the app's `IAppData` folder
    (not web-reachable, not in any user's files), keyed by room id, file id, the file's
    etag/mtime and page number. They are only ever read by `PageRenderer`.
  - *Delivery*: `WatermarkService` stamps the base image for **this request's person** (diagonal
    repeated text from the room template with `{email}`, `{group}`, `{datetime}` with time zone,
    `{room}`) using the bundled `core/fonts/NotoSans-Regular.ttf`, and streams the result with
    `Cache-Control: private, no-store`. Watermarked output is never stored. The code path that
    returns bytes takes a `WatermarkIdentity` as a required argument, so an unwatermarked page
    cannot be returned by omission (FR-039).
  - *Invalidation*: key includes etag/mtime, so a changed file is never served from an old
    rendering; listeners on node write/delete/move and room deletion remove stale entries; a daily
    job removes orphans.
  - *Speed* (FR-043): pages are rendered on demand, one page per request, so page 1 of a
    300-page PDF does not wait for the rest; a queued job pre-renders the first pages and performs
    Office conversion when a room opens and when a document in a room changes. Page count comes
    from an Imagick ping and is cached with the rendering.
  - *Viewer*: a Vue component that shows page images only, with `user-select: none`, a print
    stylesheet that hides the content, and blocked context menu (FR-042, deterrent only).
  - *Unsupported / unrenderable*: file card; for PDF and Office types that fail to render, no
    download of the original is offered (edge case).
- **Rationale**: The existing preview API (`IPreview`) only yields the first page and caches by
  file for every reader, which is why it is not used for delivery. Imagick, Ghostscript and
  LibreOffice are the same optional prerequisites the existing PDF/Office previews already have;
  the spec assumes that where they are missing those types behave as unsupported.
- **Alternatives considered**: Caching watermarked pages (PDF design; the second reader would get
  the first reader's watermark: violates FR-039). Rendering in the browser with pdf.js (rejected:
  the original would have to be sent to the browser, violating FR-041). A new PDF library
  dependency (rejected for now: `3rdparty` is a submodule that is not checked out in this working
  copy, so no library could be verified; AGENTS.md forbids unverified dependencies).
- **Confirm**: FR-043 for Office documents depends on the pre-rendering job having run; the first
  opening of a just-uploaded large Office file may exceed 2 s. The quickstart measures it.

## R11. Downloads (FR-041)

- **Decision**: `DownloadService` requires an effective level of *Download* from `GrantResolver`
  for the request's document. PDF and Office: all pages are stamped for the requester and assembled
  into a PDF with Imagick, generated per request and streamed, never cached. Other types: the
  original is streamed. Every download is recorded per person. With a *View* grant every download
  route answers with the common 404.
- **Trade-off**: an image-based PDF loses selectable text and is larger. This is accepted for the
  first release; it also matches the viewer (FR-037). Large documents are produced page by page to
  bound memory, and the request is limited by a maximum page count setting (system config, default
  1000 pages) above which the document behaves as "cannot be rendered".

## R12. Index numbers and room index (FR-045, FR-046)

- **Decision**: Table `dataroom_index_order (room_id, parent_file_id, file_id, position)` stores
  only explicit orderings. Children of a folder form **one** sequence: explicitly ordered items by
  `position`, then the rest with folders before documents in natural name order. The number of an
  item is its 1-based position prefixed by its parent's number; the room folder itself has no
  number. Numbers are computed from the full, unfiltered child list of the owner's view, so they
  are identical for everybody; a visitor's output is filtered **after** numbering.
- The index is generated on request from the current file cache and order table, so it is current
  with every change by construction ("regenerated" needs no job). XLSX is written with `ext-zip`
  and `XMLWriter` (both already required by `composer.json`); PDF pages are drawn with Imagick and
  the bundled Noto font. Columns: number, path, size, upload date. Deal team: all documents.
  Visitors: granted documents only, with ancestor folder names only where R8 shows them.
- **Rationale**: A single sequence avoids two siblings both being "4.2". No new dependency.
- **Alternatives considered**: Persisting a number per item (rejected: every upload or rename would
  renumber rows). Separate sequences for folders and documents (rejected: ambiguous numbers).
- **Confirm**: the spec's example "4.2.7 is the seventh document of the second subfolder" is read
  as "seventh item".

## R13. Activity (FR-047 to FR-050)

- **Decision**: Own table `dataroom_activity`; events are written by the services that perform the
  action (never by the browser, except time spent). The feature does **not** publish to the
  Activity app, the dashboard or unified search, so room events cannot appear to accounts outside
  the deal team anywhere else (FR-049). Read access is checked in `ActivityService` (deal-team role
  required); there is no visitor route for activity at all.
- Time spent: the viewer posts a heartbeat for the page in view; each heartbeat credits at most the
  heartbeat interval (15 s), at most one open page per session at a time, and a page view is capped
  at 30 minutes (FR-050).
- CSV export: values beginning with `=`, `+`, `-`, `@`, tab or carriage return are prefixed with a
  single quote, and all fields are quoted (FR-048).
- Preview as bidder group writes no activity (FR-019).

## R14. Activity webhook (FR-051 to FR-056)

- **Decision**: Implemented inside the app, not with `apps/webhook_listeners`.
  - `WebhookDestinationValidator` is used on save, on *Send test event* and **again in the
    delivery job**. It requires scheme `https`, or `http` only for an approved internal
    destination; rejects credentials in the URL; resolves the host and classifies it with
    `OCP\Security\IRemoteHostValidator`; a local/private/internal result is accepted only if the
    host (and port) matches an entry in the instance setting *Approved internal webhook
    destinations*.
  - Requests use `IClientService` with `allow_redirects => false`, a 10 s timeout, and
    `nextcloud.allow_local_address => true` **only** for approved destinations; for all others the
    client's own local-address protection stays active, which also covers a hostname that changes
    its resolution between validation and connection.
  - Body: JSON as in [contracts/webhook-events.md](./contracts/webhook-events.md). With a secret:
    header `X-Nextcloud-DataRoom-Signature: t=<unix>,v1=<hex HMAC-SHA256 of "t.body">`.
  - The secret is stored encrypted with `ICrypto` (it must be recoverable to sign) and is
    write-only in the API: responses carry `hasSecret: true|false` only.
  - Delivery: events are inserted into `dataroom_webhook_deliveries` and a `QueuedJob` is added;
    nothing is sent in the visitor's request (FR-052). On failure the job reschedules itself with
    `IJobList::scheduleAfter()` after 2, 8 and 20 minutes (3 retries within 30 minutes), then marks
    the delivery failed; failed deliveries are listed on the *Integrations* tab.
  - Test event: sent synchronously for the admin, same validator and client options; the response
    body is read up to 2 KiB, the first 512 characters are returned as plain text and rendered with
    text interpolation only.
- **Rationale**: `webhook_listeners` registrations are instance-admin objects driven by generic
  server events with user-token forwarding; per-room destinations set by non-admins, the approved
  list, retries with a visible failure state and the test call do not fit it.
- **Note on SC-010**: background jobs run with the instance's cron interval (5 minutes by default),
  so "99% within 5 minutes" is met only with system cron or more frequent runs; the admin
  documentation states this.

## R15. Opening and closing on time (FR-007, FR-012, US8)

- **Decision**: `Room::isOpenAt($now)` is `state == open && !suspended && (deadline == null || now <
  deadline)` and is what `VisitorGate` evaluates per request, so nothing is served after the
  deadline regardless of when the stored state flips (SC-008). A `TimedJob` (every 5 minutes)
  performs the visible transitions: draft → open at the opening date (sending pending invitations,
  FR-028), open → closed after the deadline (activity entry, webhook `room.closed`, notification).
- A draft room with a past opening date that the job has not processed yet stays not-open for
  visitors until the job runs; only the *closing* side is safety-relevant.

## R16. Deal team and internal access (FR-009, FR-010, FR-019, FR-060)

- **Decision**: `RoomPermissionService::require(Room, IUser, Ability)` implements the table in
  FR-060 for internal accounts and is called at the top of every management service method.
  Controllers do no permission logic. Roles: `admin`, `editor`, `viewer`; the owner is stored on
  the room and is always an admin row. Ownership handover requires the current owner (or, when
  suspended, any admin) and R3 for the new owner.
- Deal-team members read documents through the same viewer pipeline as visitors (via the owner's
  view, R4), watermarked with their own account's email address or user id; downloads follow R11
  with their identity. File modification is not offered by the app at all: it stays in Files under
  each member's own permissions (FR-010).
- *Preview as bidder group*: admin-only read endpoints that take a group id, run the visitor
  listing code with a synthetic context for that group, watermark with the admin's identity, and
  bypass activity recording.
- **Confirm**: watermarking deal-team views and downloads is a tightening chosen here because
  FR-039 speaks of "a person"; a deal-team member who has the file in Files can still open the
  original there.

## R17. Instance settings, delegation and audit (FR-058, FR-059)

- **Decision**: `Settings\Admin` implements `IDelegatedSettings` with its own section
  `Settings\AdminSection`, declared in `info.xml` as `admin-delegation` /
  `admin-delegation-section` like `webhook_listeners`; the settings controller methods carry
  `#[AuthorizedAdminSetting(settings: Admin::class)]`. Values are stored with `IAppConfig`.
  Watermark templates without `{email}` are refused on save at both instance and room level.
- Audit: the services dispatch `OCP\Log\Audit\CriticalActionPerformedEvent` for every action in
  FR-059, including settings changes, with the acting account. `admin_audit` already listens for
  this event; nothing changes in that app. Visitor email addresses appear only where FR-059 asks
  for them (participant invited/changed/removed); webhook secrets and sign-in codes are never
  passed as parameters.

## R18. Frontend

- **Decision**: Vue 3 + TypeScript with `@nextcloud/vue` 9 and Pinia, built by the root Vite
  config; entry points are added to the app map in `vite.config.ts`:
  `init` (Files action *Turn into data room*, registered through `@nextcloud/files`, plus the
  folder indicator), `main` (deal-team app: room list and room tabs), `public` (visitor pages:
  sign-in, NDA, room home, viewer, *My team*), `settings-admin`, and a sidebar section for the
  sharing tab. Strings go through `@nextcloud/l10n`.
- AGENTS.md asks that functionality is wired in every context a component is used in. The Files
  action and indicator are registered for the authenticated Files view only; on public share pages
  they are deliberately absent because a public-link visitor can never satisfy R3. No new events
  are emitted to existing components.

## R19. Deletion and lifecycle (FR-011, edge cases)

- **Decision**: `RoomService::delete()` removes, in one transaction, the room and its deal team,
  groups, grants, participants (with codes), sessions, throttle rows, index order, activity and
  webhook deliveries, then deletes the room's `IAppData` folder. The folder and files are never
  touched. A deleted token renders the neutral *not open* page. Foreign-key-like cleanup is done in
  the mappers (the repository does not use database foreign keys); a repair/cleanup job removes
  orphans.
- Folder deleted, or moved into/under another room: listener closes the room and notifies admins;
  after a trash restore the file id is unchanged, so an admin can reopen. User deletion removes the
  account from deal teams; if it was the owner, the room is suspended (R4).

## R20. Testing approach

- **Decision**: PHPUnit tests in `apps/datarooms/tests` (picked up by `tests/phpunit-autotest.xml`,
  run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms`), Vitest specs next to the Vue/TS
  sources, and Playwright end-to-end tests in `tests/playwright/e2e/datarooms`.
- The security requirements are tested as behaviour, each with a case that fails if the check is
  removed: an access matrix test (every visitor route × {no session, wrong room, NDA not accepted,
  not granted, View-only, removed participant, removed group, closed, past deadline, suspended}),
  cross-group requests by a lead, indistinguishable sign-in responses, watermark identity per
  requester on consecutive reads of the same page, webhook destination validation including
  redirect and internal-address cases, CSV formula escaping, and a test that the room token is
  refused by the ordinary public share page, public DAV and preview endpoints.
- OpenAPI: controllers are annotated and `apps/datarooms/openapi.json` is generated like for the
  other apps (`build/openapi-checker.sh`).

## R21. Dependencies

- **Decision**: No new PHP or npm dependency. Used: OCP APIs listed above, `ext-gd`, `ext-zip`,
  `ext-xmlwriter` (required by `composer.json`), and optionally Imagick, Ghostscript and
  LibreOffice (already optional prerequisites of the existing previews).
- **Confirm** at implementation time, once the `3rdparty` submodule is checked out: if it already
  ships a maintained PDF or spreadsheet writer, text-preserving watermarked PDFs (R11) and the
  index exports (R12) could use it in a follow-up.

## R22. Delivery in reviewable pieces

- **Decision**: AGENTS.md asks to warn when a change grows to several thousand lines and to
  recommend a ticket for features touching several subsystems. This feature is both. The plan is
  therefore cut into a sequence of pull requests that each leave the app working and tested
  (see plan.md, *Delivery slices*), and a tracking ticket should be opened by the contributor
  before the first one. Agents do not open that ticket themselves.

---

## Resolved unknowns

| Topic | Status |
|---|---|
| Language, framework, storage, test tooling | Resolved from the repository (plan.md, Technical Context) |
| Share/link model | Resolved (R2) |
| Rendering and watermark stack | Resolved (R10, R11); performance for Office to be measured |
| Webhook delivery and SSRF protection | Resolved (R14) |
| PDF/XLSX generation without new dependencies | Resolved (R12, R21) |
| Constitution | The project constitution file is still the unfilled template; gates are taken from `AGENTS.md` (plan.md, Constitution Check) |

No `NEEDS CLARIFICATION` items remain.

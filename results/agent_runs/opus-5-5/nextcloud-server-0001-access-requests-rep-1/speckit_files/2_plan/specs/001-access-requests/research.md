# Research: Access Requests for Files and Folders

**Feature**: `001-access-requests` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

This document resolves the open technical questions of the plan. Every entry uses the format
*Decision / Rationale / Alternatives considered*. Nobody was available to answer questions, so
where the spec left room or could not be implemented literally, the decision taken is recorded
here and flagged as **Spec follow-up** so `/speckit-analyze` and reviewers can pick it up.

---

## R1. Where the feature lives

- **Decision**: Implement inside the bundled `files_sharing` app (`apps/files_sharing`), with three
  small touch points outside it: `apps/files` (`/f/` fallback and the reference widget),
  `core` (login page link) and `apps/admin_audit` (audit listener). No new app.
- **Rationale**: The spec requires "no new app" and all collaborators (share manager, sharing
  notifier, sharing activity, sidebar Sharing tab, share-related background jobs) already live in
  `files_sharing`. Keeping it there means the feature disappears when sharing is disabled.
- **Alternatives considered**: A standalone `access_requests` app (cleaner boundary, but contradicts
  the spec and duplicates sharing plumbing); putting the domain logic into `lib/private/Share20`
  with an `OCP` API (more stable for third parties, but a much larger public API surface that
  maintainers would need to approve first).

## R2. `/f/{fileid}` fallback without making `files` depend on `files_sharing`

- **Decision**: `OCA\Files\Controller\ViewController::showFile()` keeps resolving the node as today.
  In the `NotFoundException` branch it dispatches a new typed event
  `OCA\Files\Event\FileIdNotAccessibleEvent` (file ID + current user) and, if a listener set a
  redirect URL on the event, returns that redirect; otherwise the existing redirect to
  `files.view.indexViewFileid` is kept. `files_sharing` listens and, when Access Requests are
  enabled, sets the redirect to its request page `/apps/files_sharing/request/{fileid}`. The
  existing trash-bin redirect for the user's *own* trashed files (`redirectToFileIfInTrashbin`)
  stays in place and runs first.
- **Rationale**: Event-based decoupling matches how `files` already exposes extension points
  (`LoadAdditionalScriptsEvent`, `LoadSidebar`). Unknown, trashed, unsupported and inaccessible IDs
  all take the same `NotFoundException` path, so FR-005 holds at the routing level.
- **Alternatives considered**: Frontend-only handling in `FilesList.vue` (the toast is shown after
  the whole Files app loads; slower and the card would live inside the Files list view);
  hard-coding a `files_sharing` route in `files` (cross-app coupling).

## R3. Login page link for logged-out visitors

- **Decision**: `core/Controller/LoginController::showLoginForm()` already receives
  `redirect_url`. When it matches the `/f/{digits}` route (parsed with the URL generator, not a
  regex on arbitrary strings), `files_sharing` is enabled and the Access Requests master switch and
  at least one public requester type are on, it provides initial state `loginAccessRequestUrl`
  pointing to `/apps/files_sharing/request/{fileid}`. `core/src/views/Login.vue` renders
  "Don't have an account here? Request access" when that state is set. The check is done through a
  small `OCP`-free helper: core reads the `files_sharing` app config keys via `IAppConfig`
  (read-only) and `IAppManager::isInstalled('files_sharing')`.
- **Rationale**: Minimal change in core; no file lookup happens on the login page, so it reveals
  nothing about the ID.
- **Alternatives considered**: An event fired by the login controller (heavier for a single
  boolean); always showing the link (would violate FR-004's "only for `/f/` links").

## R4. Item resolution and supported storages

- **Decision**: Resolve a file ID with `IRootFolder::getFirstNodeById()` → owner via
  `Node::getOwner()` → re-resolve inside the owner's user folder with
  `IRootFolder::getUserFolder($owner)->getFirstNodeById($id)`. The item is *supported* only if
  this succeeds and `$node->getStorage()->instanceOfStorage(IHomeStorage::class)` and the node's
  mount is the owner's home mount. Group folders, external storage, federated (incoming) shares,
  object-store-only special mounts and the trash bin all fail this test.
- **Rationale**: Matches the spec scope ("group folders and external storages out of scope for 36")
  with one predicate. A node in `files_trashbin` is not visible in the owner's user folder, so
  trashed items fail the same test (FR-005).
- **Ask the folder administrator**: For a logged-in user, if `getUserFolder($requester)` can see a
  mount point (group folder / external storage) that contains the ID's parent path, the card shows
  "Ask the folder administrator". Because the requester can already see the mount, this reveals
  nothing new. In practice this is detected by asking the requester's own mount list
  (`IMountManager` via their user folder) — no owner-side lookup is exposed.

## R5. Deciders (FR-014, FR-015)

- **Decision**: Candidate deciders = owner ∪ recipients of every user/group/team share with
  `PERMISSION_SHARE` on the item or any ancestor folder in the owner's home (queried through
  `IManager::getSharesBy(..., reshares: true)` per ancestor and per share type, group members via
  `IGroupManager`, team members via `ICirclesManager` when the circles app is enabled). Each
  candidate is then **confirmed** by resolving the file ID in the candidate's own user folder and
  checking `Node::getPermissions() & PERMISSION_SHARE`. Only confirmed candidates are deciders.
  The same function runs at creation (to notify) and at every decision (to authorise). The
  requester is always removed from the set (FR-023).
- **Decision (FR-015)**: The out-of-office check uses `IAvailabilityCoordinator`
  (`isEnabled()`, `getCurrentOutOfOfficeData()`, `isInEffect()`). Because the last modifier is
  only added *if they already are a decider* and every decider is already notified under FR-014,
  no extra routing is needed. What remains is the status-page message "The owner is away until
  {date}" when the owner is out of office and the decider set is `{owner}` only. The out-of-office
  end date is stored on the request at creation time so the public status page needs no lookup.
- **Rationale**: Per-user permission resolution is authoritative (it includes share permission
  masks of reshares, `ShareDisableChecker`, accepted state and storage wrappers), so the decider
  set cannot drift from what the user can actually do in the Files app.
- **Alternatives considered**: `IManager::getAccessList()` (lists users with access but not their
  permissions); reading `oc_share` directly (misses permission masking and group exclusions).
- **Spec follow-up**: "Last modifier" is not stored in the file cache; with the decision above it is
  never needed.

## R6. Permission levels and the decider cap (FR-006, FR-017, FR-018)

- **Decision**: One enum `AccessLevel` with `VIEW`, `EDIT`, `EDIT_SHARE` mapping to `Constants`:
  - folders: `READ` / `READ|UPDATE|CREATE|DELETE` / plus `SHARE`
  - files: `READ` / `READ|UPDATE` / plus `SHARE`

  Approval at level *L* is allowed iff `L ≤ requested` and `permissions(L) ⊆ deciderPermissions`
  where `deciderPermissions` is the decider's own resolved permissions on the item (owner: all).
  The UI receives `allowedLevels` per request from the API so it never offers a level that the
  server would refuse; the server re-checks on every call.
- **Rationale**: One place computes caps for all surfaces (notification, sidebar, email, API).

## R7. Creating and upgrading the share (FR-019, FR-020, FR-010)

- **Decision**: Build the share with `IManager::newShare()`, `setNode($ownerNode)`,
  `setShareOwner($owner)`, `setSharedBy($owner)`, `setPermissions(...)`,
  `setShareType(TYPE_USER | TYPE_EMAIL | TYPE_REMOTE)`, `setSharedWith(...)` and call
  `IManager::createShare()`. `Share20\Manager::createShare()` does not depend on the session; it
  runs the general policy checks (enabled share types, group-only sharing, enforced expiry,
  enforced password for email shares, sharing-disabled-for-user) against `sharedBy`. Any
  `GenericShareException`/`InvalidArgumentException` is surfaced as the approval failure reason and
  the request is put back to `pending`.
- **Decision (upgrade)**: An upgrade request stores the requester's direct `TYPE_USER` share ID.
  Approval loads that share, checks it still exists and is still the requester's, raises
  permissions and calls `IManager::updateShare()`. If the requester's current access comes only
  from a group/team share or a reshare chain (no direct user share), approval creates a **new**
  direct user share at the approved level instead of touching the group share.
- **Spec follow-up**: FR-010 says "raise that existing share"; doing so for group shares would
  raise access for the whole group, so the plan creates a personal share in that case. If the
  direct share was created by a resharer whose own permissions are lower, `updateShare()` refuses;
  the request then fails with the policy reason, like other policy failures (spec edge case
  "Sharing restrictions").
- **Rationale**: Re-using the share manager keeps all existing policy checks, events
  (`ShareCreatedEvent`, which already feeds admin_audit and activity), mails (share-by-mail sends
  the share link and the password mail) and federation calls.

## R8. Concurrency: first decision wins (FR-021)

- **Decision**: Claim the request with a conditional update
  `UPDATE share_access_requests SET status='approving', decided_by=?, decided_at=? WHERE id=? AND status='pending'`.
  Only the caller that gets `1` affected row proceeds. On success the status becomes `approved`
  with the resulting share ID; on policy failure it is reset to `pending` with another conditional
  update. A stale `approving` row (crash, > 10 min) is reset to `pending` by the daily job.
  Decline and withdraw are single conditional updates `pending → declined|withdrawn`.
- **Rationale**: Works the same on SQLite, MySQL/MariaDB, PostgreSQL and Oracle without explicit
  row locks; the share creation (mail, federation HTTP calls) cannot be part of a DB transaction.
- **Alternatives considered**: `IDBConnection::beginTransaction()` + `SELECT … FOR UPDATE` (not
  portable through the query builder; holding a lock across HTTP calls); distributed lock
  via `ILockingProvider` (adds a cache dependency for correctness).

## R9. Secrets and links (FR-024 – FR-028)

- **Decision**: Two kinds of secret, both generated with `ISecureRandom::generate(32, CHAR_ALPHANUMERIC)`:
  - one **requester secret** per request (status page, withdraw, email verification);
  - one **decider secret** per (request, decider) row in `share_access_req_deciders`.

  Only `hash('sha256', $secret)` is stored (indexed column), never the secret itself. The decider's
  identity is the `user_id` of the row the secret resolves to — no user parameter exists in any
  URL. Decider links work only while the request is `pending`, the row is not invalidated and the
  request has not expired; on use the decider set is recomputed (FR-027).
- **Decision (confirmation step)**: Every secret link is a `GET` that renders a page with the
  details and a button; the state change is a `POST` (CSRF-protected form with the request token
  that public pages already receive). This applies to decide links (FR-025) **and** to the email
  verification link, so a mail scanner cannot verify an address on behalf of its owner and trigger
  routing or a domain rule.
- **Bruteforce**: Every secret-consuming controller method carries
  `#[BruteForceProtection(action: 'access_request_secret')]` and registers a failed attempt on
  unknown/invalid secrets.
- **Rationale**: Hashing at rest means a DB dump does not yield working links; SHA-256 is enough
  because secrets have ~190 bits of entropy (slow hashing is for low-entropy passwords).

## R10. Requesters without an account (FR-011, FR-041)

- **Decision**: Submission stores a row with status `unverified` and enqueues the verification
  mail through a `QueuedJob` (`AccessRequestMailJob`) so the HTTP response is the same and takes the
  same time for known, unknown and ineligible file IDs (FR-005). The mail contains no item details,
  only "Confirm your email address to send your access request". Opening it shows a confirm button;
  confirming moves the request to `pending` (or `closed` with `close_reason = unavailable` if the
  item is not eligible, which the status page shows as "pending" until expiry and then "expired",
  identical to a real request that nobody answered).
- **Replacement rule**: A new submission for the same (item, email) creates a new `unverified` row;
  the older one is only withdrawn when the new one is verified (spec edge case).
- **Limit**: Before enqueuing, count rows for that normalised address created in the last 24 h; if
  `>= access_requests_max_verification_mails_per_day` (default 5) the mail is silently not sent (the
  response stays the same so the form cannot be used as an oracle).
- **Verification lifetime**: unverified rows expire after 48 h and are purged by the daily job.
- **Email normalisation**: trim, lowercase, validate with `IEmailValidator`; domain compared after
  `idn_to_ascii`.

## R11. Federated requesters (FR-012, FR-037, FR-038)

- **Decision (lookup)**: Parse with `ICloudIdManager::resolveCloudId()`. Verify the user exists by
  fetching the remote's public avatar endpoint `GET {remote}/index.php/avatar/{user}/64` (core's
  `AvatarController::getAvatar` is `#[PublicPage]` and returns 404 for unknown users when
  `guestFallback` is not set). A 200 response with an image body proves the account exists; the
  image (≤ 256 KiB, `image/png|jpeg|webp|gif`, validated with `getimagesizefromstring()`) is stored
  as the requester avatar in app data. Anything else → avatar discarded, initials used; a 404 or
  transport error → the submission is refused with "We could not verify this Federated Cloud ID".
- **Decision (display name)**: Nextcloud exposes no unauthenticated API returning a user's display
  name (`/ocs/v2.php/profile/{id}` requires login). The request stores the **name the requester
  typed** and the **verified Cloud ID**; every decider surface shows both ("Ana Silva ·
  ana@cloud.example.org"), so deciders always see the verified identity.
  **Spec follow-up**: FR-012 asks to store "the display name returned by the remote server"; this is
  not available from stock Nextcloud servers. If a public lookup endpoint is wanted, it needs its
  own (cross-server) proposal.
- **Security note**: A federated requester proves nothing about controlling the Cloud ID, but the
  resulting share is sent *to that Cloud ID*, so an impostor gains no access; the risk is limited to
  unwanted notifications, which the per-IP limit bounds.
- **Decision (SSRF)**: Use `IClientService` with:
  - `timeout` 5 s, `connect_timeout` 3 s, `stream` + read cap 256 KiB;
  - default behaviour when the host is not allow-listed: Nextcloud's client already blocks
    local/private addresses after DNS resolution (`DnsPinMiddleware`) and re-checks every redirect
    hop (`addRedirectHostCheck`); redirects capped at 3;
  - when the host matches the Access Requests allowlist (hostname suffix like
    `.kestrel-site.internal`, or a CIDR range checked with `OCP\Security\Ip\IFactory::rangeFromString()`
    against **every** resolved address), pass `nextcloud.allow_local_address = true` **and**
    `allow_redirects = false`, so the bypass cannot be bounced elsewhere;
  - the instance-wide `allow_local_remote_servers` keeps its existing meaning.
- **Status link for federated requesters**: they gave no email address, so the status link is shown
  once on the submission result page ("Save this link") and, on approval, the regular federated
  share notification reaches them on their own server. Declines are visible on the status page.
  **Spec follow-up**: FR-028 says every requester receives a confirmation *email*.
- **Alternatives considered**: OCM discovery via `IOCMDiscoveryService::discover()` (verifies the
  server, not the user); WebFinger (not implemented for users by stock Nextcloud).

## R12. Auto-approve rules (FR-031 – FR-036)

- **Decision**: Rules are rows in `share_access_req_rules` keyed by the folder's file ID and owner.
  At routing time collect the item's ancestor folder IDs inside the owner's home (path walk, max
  depth = path depth) and load rules `WHERE folder_id IN (...)` (indexed). A rule applies only if:
  feature + rules switch on; its creator is still a decider on *that folder* (R5 check on the folder
  node); for group rules the creator and the requester are members of the group
  (`IGroupManager::isInGroup`); for domain rules the requester is an **email** requester whose
  address is verified and whose domain equals the rule value exactly.
- **Application**: Rules grant `VIEW` on the requested item only. If the requested level is higher,
  the same request stays `pending` with `requested_level` unchanged and `auto_approved_share_id`
  set, so deciders see "View already granted automatically — approve Edit?"; approval then upgrades
  that share (R7).
- **Domain redirect**: After the verification POST succeeds and a domain rule created an email
  share, the response redirects to `/s/{token}` of that share. Share-by-mail sends the standard share
  mail containing the link (FR-034). If the instance enforces passwords on email shares, the user is
  taken to the password prompt and the password mail is sent as usual.
- **UI warning (FR-036)**: The rules dialog warns for every domain value; additionally a static list
  of well-known free-mail domains shipped in the frontend triggers a stronger warning.

## R13. Notifications, mail, Activity, audit (FR-022, FR-042)

- **Notifications**: Extend `OCA\Files_Sharing\Notification\Notifier` with subjects
  `access_request` (to deciders; actions Approve / Approve as View only / Decline using OCS `POST`
  links, following the existing Accept/Decline pattern) and `access_request_decided` (to local
  requesters). Object type `access_request`, object ID = request ID; dismissal via
  `INotificationManager::markProcessed()` on any state change. Actions that exceed the decider's
  cap are omitted when the notification is *prepared* (per user), so FR-017 also holds in clients.
- **Mail**: `IMailer` + `IEMailTemplate` (same as `SharesReminderJob`); every requester-supplied
  string is passed as plain text (`addBodyText`, never `addBodyHtml` with user input).
  Sending is queued (`AccessRequestMailJob`) to keep request latency low.
- **Activity**: New provider `OCA\Files_Sharing\Activity\Providers\AccessRequests` and setting
  `OCA\Files_Sharing\Activity\Settings\AccessRequests`, published for owner and deciders with
  object type `files` so entries show in the file's Activity tab.
- **Audit**: `files_sharing` dispatches typed events (`AccessRequestCreatedEvent`,
  `…VerifiedEvent`, `…ApprovedEvent` (with `automatic` + rule info), `…DeclinedEvent`,
  `…WithdrawnEvent`, `…ExpiredEvent`, `AccessRequestRuleAddedEvent`, `…RuleRemovedEvent`).
  `apps/admin_audit` gets `AccessRequestEventListener` registered for those class names, logging
  requester type + identifier, file ID + path, level, decider or rule ID + creator, share ID.
- **Plain text**: Rich-object parameters (`type: highlight` / `user`) are used for names in
  notifications and Activity so clients escape them; messages are passed as plain-text message
  bodies.

## R14. Rate limiting (FR-040)

- **Decision**: `#[AnonRateLimit(limit: 20, period: 3600)]` on the public submit; `#[AnonRateLimit(limit: 30, period: 600)]`
  on verify/decide/withdraw POSTs; `#[UserRateLimit(limit: 20, period: 3600)]` on local submit;
  `#[UserRateLimit(limit: 60, period: 600)]` on the request-card lookup.
- **Enumeration risk (logged-in users)**: FR-002 shows item name and owner to any logged-in user on
  any eligible file ID. File IDs are sequential, so a local account can list names and owners of
  all home-storage items. The card lookup rate limit above plus bruteforce attempts registered for
  every "not available" answer bound the speed, but do not remove the disclosure.
  **Spec follow-up**: Product/security should confirm this trade-off or reduce the card to the
  owner's name for items the user has no relation to.

## R15. Settings (FR-039)

- **Decision**: App config keys in `files_sharing` declared in `ConfigLexicon`:

  | Key | Type | Default |
  |---|---|---|
  | `access_requests_enabled` | bool | `true` |
  | `access_requests_allow_email` | string `''`/`yes`/`no` | `''` = follow share-by-mail availability (`IManager::shareProviderExists(IShare::TYPE_EMAIL)`) |
  | `access_requests_allow_federated` | string `''`/`yes`/`no` | `''` = follow `outgoing_server2server_share_enabled` |
  | `access_requests_rules_enabled` | bool | `true` |
  | `access_requests_expiry_days` | int 1–90 | `30` |
  | `access_requests_remote_allowlist` | array (strings) | `[]` |
  | `access_requests_max_verification_mails_per_day` | int | `5` (not in UI) |

  Even when a key says `yes`, the requester type is off if its share type cannot be created
  (provider missing / federation disabled) — otherwise approval could never succeed.
- **UI**: New admin settings form `OCA\Files_Sharing\Settings\AdminAccessRequests` in section
  `sharing` (same pattern as `apps/sharebymail/lib/Settings/Admin.php`), Vue entry
  `files_sharing/admin-access-requests`. Saving goes through an admin-only OCS endpoint that
  validates expiry range and allowlist entries (hostname suffix or valid CIDR) and requires password
  confirmation.
- **Capabilities**: `files_sharing.access_requests = { enabled, email, federated, rules }` is added
  to `Capabilities.php` so the reference widget and clients can decide whether to offer the link.

## R16. Expiry, cleanup, item deletion (FR-009, edge cases)

- **Decision**: `OCA\Files_Sharing\BackgroundJob\AccessRequestExpireJob` (`TimedJob`, interval 24 h,
  `TIME_INSENSITIVE`):
  1. `pending` older than `expiry_days` → `expired`, notify requester, dismiss notifications,
     invalidate decider rows, event;
  2. stale `approving` (> 10 min) → `pending`;
  3. `unverified` older than 48 h → deleted;
  4. final-state rows older than 90 days → deleted (status links stop working then);
  5. `pending` rows whose item no longer resolves → `closed` (`item_unavailable`), requester informed.
- **Listener**: `NodeDeletedEvent` closes pending requests for the deleted file ID immediately (an
  indexed lookup by `file_id`); the job is the safety net (e.g. deletion via `occ files:scan`).
- **Purge of related data**: avatar files in app data are deleted with the row. `UserDeletedEvent`
  withdraws the user's requests, deletes their rules and decider rows.

## R17. Telemetry (FR-043)

- **Decision**: Nextcloud server has no built-in opt-in telemetry; the opt-in channel is the
  separately maintained `survey_client` app, and operators scrape `IMetricFamily` (OpenMetrics) like
  `apps/files_sharing/lib/OpenMetrics/SharesCountMetric.php`. Add
  `OCA\Files_Sharing\OpenMetrics\AccessRequestsMetric` exposing: requests by requester type and
  status, auto-approved count, decisions by source (`notification|sidebar|email|api|rule`), median
  time to decision (computed over the last 30 days), and `/f/` opens vs. not-accessible counters.
  The two `/f/` counters are incremented in a distributed cache and flushed hourly to lazy app config
  values by the expire job's sibling `AccessRequestStatsJob`, avoiding a DB write per page view.
- **Spec follow-up**: Shipping these values through `survey_client` is a change in that repository.

## R18. Frontend

- **Decision**: Vue 3 + `@nextcloud/vue` 9 + TypeScript, built by the root `vite.config.ts`
  (new entries in the `files_sharing` block): `access-request` (request card, public form, status,
  verify and decide pages — one entry, the server-rendered template passes the page kind via
  initial state) and `admin-access-requests`. Sidebar changes go into the existing
  `files_sharing_tab` entry: a "Requests" section (pending requests + Rules) in `SharingTab.vue`,
  and a "Request more access" action on the "shared with you" entry. The reference widget in
  `apps/files/src/views/ReferenceFileWidget.vue` (Smart Picker / link previews) gets a "Request
  access" link when the capability is enabled.
- **Public share pages**: not affected — a visitor on `/s/{token}` already has access to that share.
- **Tests**: vitest specs next to components (`*.spec.ts`), as in the existing sharing code.

## R19. Delivery and PR size

- **Decision**: The feature is several thousand changed lines. Per `AGENTS.md`, open a discussion
  ticket first and deliver as a series of focused PRs:
  1. Data model + service + local request/decide (US1, US2, admin master switch, audit/activity);
  2. Email decision links + requester status page (US2 email part, US5);
  3. Public and federated requesters + login link (US3);
  4. Upgrade requests (US4);
  5. Auto-approve rules (US6);
  6. Remaining admin settings UI, telemetry (US7).
- **Rationale**: Each PR is independently testable and mirrors the spec's priority order.

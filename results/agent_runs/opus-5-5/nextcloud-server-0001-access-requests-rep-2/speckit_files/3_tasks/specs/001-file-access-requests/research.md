# Research: Access Requests for Files and Folders

**Feature**: `001-file-access-requests` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Each section resolves an open point from the Technical Context or records a design choice made
without stakeholder input. Format: Decision / Rationale / Alternatives considered.

---

## R1. Which app owns the feature

- **Decision**: Implement the feature inside the bundled `files_sharing` app
  (`apps/files_sharing`, namespace `OCA\Files_Sharing\AccessRequest\…`). Small hooks go into
  `apps/files` (the `/f/{fileid}` fallback), `core` (one optional link on the login page) and
  `apps/admin_audit` (log listener). Admin settings live in the existing sharing admin section
  (`apps/settings/lib/Settings/Admin/Sharing.php` and `apps/settings/src/sections/sharing`).
- **Rationale**: The outcome of every approval is an ordinary share created through
  `OCP\Share\IManager`. `files_sharing` already owns the share notifier, sharing Activity providers,
  the Sharing sidebar tab, public share pages and the share OpenMetrics exporter. Keeping the feature
  there reuses all of it, and disabling `files_sharing` disables the feature too.
- **Alternatives considered**: A new bundled app (`files_accessrequests`). Rejected: it would
  duplicate the sharing sidebar integration and notifier plumbing, need a new shipped-app entry, and
  the repository's scope rule favours extending existing bundled apps. A core (`lib/private`)
  service. Rejected: nothing outside sharing needs it, and there are no public OCP consumers.

## R2. Hooking into `/f/{fileid}` without leaking existence

- **Decision**: `OCA\Files\Controller\ViewController::showFile()` keeps its current behaviour when
  the user can open the item (FR-004) and when the item is in the user's own trash bin. When it
  catches `NotFoundException` and `files_sharing` is enabled for the user, it redirects to the
  `files_sharing` request page `/apps/files_sharing/access-request/{fileid}` instead of
  `files.view.indexViewFileid`. The request page controller checks the master switch. If the switch
  is off it redirects back to the old "not found" route, so `files` needs no knowledge of
  `files_sharing` configuration.
- **Rationale**: `showFile()` throws `NotFoundException` for missing IDs, IDs in someone else's
  storage, trashed items and items in out-of-scope storage alike. Branching only on that exception
  makes the redirect identical for all of them (FR-002). The request page never resolves the file ID
  while rendering. It always renders the same template with the same initial state (only the
  numeric ID echoed back), so response body and timing cannot differ.
- **Alternatives considered**: Rendering the form inside the Files Vue app when it shows its "not
  found" state. Rejected: it would have to call an API to learn whether requests are possible, and
  that API is an existence oracle. Dispatching a new typed event from `files`. Rejected as
  over-engineering for a single consumer. The route name is stable and `IAppManager::isEnabledForUser`
  is already injected.

## R3. Uniform submit handling and deferred resolution

- **Decision**: The submit endpoints (logged-in OCS and public form) validate only the user input.
  They store the request **without resolving the file ID**: status `unconfirmed` for email requesters,
  `received` for everyone else. Then they enqueue `OCA\Files_Sharing\AccessRequest\BackgroundJob\ProcessRequestJob`
  (`QueuedJob`), which resolves the item, owner, scope and deciders, applies auto-approve rules and
  sends notifications. Requests that cannot be resolved (missing, trashed, group folder, external
  storage, `owner === requester`) are moved to `undeliverable`. Nobody is notified. The status page
  shows "could not be delivered" only for confirmed/logged-in requesters, and only for the
  out-of-scope storage case (spec edge case). Missing items appear as "pending" until they expire, to
  avoid an existence oracle through the status page.
- **Exception**: For a logged-in local requester the submit endpoint first checks whether the user
  can already open the item (the same `getFirstNodeById` lookup `ViewController` does). If so, it
  returns `already_has_access` with the redirect target (spec edge case "Requester is the owner or
  already has the requested level"). This reveals nothing new because the user already has access.
- **Rationale**: Deferring resolution to a job gives identical response codes, bodies and timing for
  every ID (SC-007). Owner lookup through `IUserMountCache` can be slow on large instances, and it
  stays off the request path. Cron alone (5-minute default) would miss SC-005 ("auto-approved
  within 10 s"). So the controller also registers a `register_shutdown_function` that calls
  `fastcgi_finish_request()` when available (PHP-FPM) and then runs `RequestProcessor::process($id)`
  directly. The response has already been sent, so its timing is not observable. The queued job
  stays as the fallback (non-FPM SAPIs, crashes) and is a no-op once the request has left the
  `received` state. This post-response pattern does not exist in the repository yet, so it is
  isolated in one small helper (`AccessRequest\Service\DeferredProcessor`) and covered by a unit
  test that checks the fallback path.
- **Alternatives considered**: Resolving synchronously and padding the response time. Rejected:
  padding is fragile, and the 404/403 split in sub-calls is hard to equalise. Rejecting unknown IDs.
  Rejected: that is an enumeration oracle (FR-002, spec edge case "Enumeration").

## R4. Resolving owner and scope for an arbitrary file ID

- **Decision**: Use `OCP\Files\Config\IUserMountCache::getMountsForFileId($fileId)`. The item is in
  scope only if a mount exists whose provider is a home-storage provider
  (`OC\Files\Mount\LocalHomeMountProvider` / `ObjectHomeMountProvider`, i.e. `IHomeMountProvider`)
  and whose user owns the storage. Then
  `IRootFolder::getUserFolder($owner)->getFirstNodeById($fileId)` must return a node that is not in
  `files_trashbin`. Any mount of type `group` (groupfolders/team folders) or `external` /
  `external-session` (files_external) makes the item out of scope.
- **Rationale**: The mount cache is the existing O(1)-ish index from file ID to mounts and works
  without a user session. Restricting to home storage matches spec §"group folders and external
  storage out of scope".
- **Alternatives considered**: `IRootFolder::getFirstNodeById()` without a user. Rejected: it does
  not give a reliable owner for shared mounts and could resolve through shared mounts.

## R5. Computing and re-verifying deciders

- **Decision**:
  - *Creation-time list*: `IShareManager::getAccessList($node, true, true)` gives the users with
    current access, including inherited access from parent shares, group expansion and teams through
    the registered providers. Filter it to the owner plus every user `U` for which
    `getUserFolder(U)->getFirstNodeById($fileId)` returns a node with `isShareable()`, a non-zero
    `PERMISSION_SHARE` bit, and `U` enabled. Cap at 100 deciders. Above the cap, the owner plus the
    first 99 by share creation order are notified (logged as a warning). The sidebar still shows the
    request to every decider, because the sidebar check is the per-user verification below.
  - *Authoritative check* (`DeciderService::assertDecider(IUser, AccessRequest)`): run immediately
    before every decision on every channel, and when rendering the sidebar section. The user must be
    enabled, `getUserFolder(uid)->getFirstNodeById(fileId)` must exist, `isShareable()` must hold,
    and permissions must include `PERMISSION_SHARE` (or the user is the owner). The decider's
    grantable permissions are `$node->getPermissions()`, used for the FR-014 cap.
- **Rationale**: The per-user node lookup applies the same permission model the Sharing tab uses to
  decide whether someone can reshare. It covers group, team, inherited and federated-reshare cases
  without new SQL. Re-checking at decision time handles revoked permissions and ownership transfer
  (spec edge cases).
- **Alternatives considered**: Storing a decider list and trusting it at decision time. Rejected by
  FR-012. Raw SQL over `oc_share`. Rejected: misses teams and inherited shares and duplicates the
  share providers' logic.

## R6. Out-of-office forwarding

- **Decision**: If `IAvailabilityCoordinator::isEnabled()` and `getCurrentOutOfOfficeData($owner)`
  is in effect, find the item's last modifier from the author of its latest version
  (`OCA\Files_Versions\Versions\IVersionManager` metadata `author`, when `files_versions` is enabled).
  If it cannot be found, skip this step. Add that user to the notification list only if they pass the
  R5 decider check. The OOO replacement user (`getReplacementUserId()`) gets the same treatment: they
  are notified only if they are a decider.
- **Rationale**: FR-013 says out-of-office must never grant rights. Reusing the R5 check enforces
  that.
- **Alternatives considered**: Always notifying the OOO replacement. Rejected: it grants decision
  power to people without Share permission.

## R7. Tokens: requester status token and decider links

- **Decision**: Both use `ISecureRandom::generate(32, ISecureRandom::CHAR_ALPHANUMERIC)` (≈190 bits).
  Only `hash('sha256', $token)` is stored, in a unique-indexed column, and lookups use the hash.
  - *Requester status token*: one per request, column `status_token_hash` on the request row. The
    same token is used in the email-confirmation link (`/access-request/status/{token}/confirm`,
    POST with CSRF from the status page) and the status page. It grants view and withdraw only.
  - *Decision link*: one row per (request, decider) in `share_access_req_links`. It stores
    `token_hash`, `decider_uid`, `expires_at = request.expires_at`, `used_at`. It is generated
    independently, so it cannot be derived from or equal to the status token (FR-016). The link URL
    contains only the token. The decider is read from the row, never from a parameter.
- **Rationale**: Hashing protects against DB-read leaks. Separate tables and code paths make
  "requester uses own link to approve" structurally impossible (SC-007, US5-AS4). 32 alphanumeric
  characters match the strength of share tokens.
- **Alternatives considered**: Signed JWT-style links with `ICrypto`. Rejected: they cannot be revoked
  individually without server state anyway, and FR-016 requires invalidation on withdrawal.
  `IHasher` (bcrypt/argon). Rejected: needs lookup by token, and the tokens are high-entropy, so
  sha256 is sufficient.

## R8. Email confirm-before-act pages (FR-017)

- **Decision**: `GET /apps/files_sharing/access-request/decide/{token}?action=approve|approve_view|decline`
  is a `#[PublicPage] #[NoCSRFRequired]` `TemplateResponse` that renders a confirmation page. It
  changes no state. `POST` to the same URL is `#[PublicPage]` **with** CSRF (`requesttoken`) and
  applies the decision. Both are `#[BruteForceProtection(action: 'access_request_decide')]`, and
  `throttle()` is called on unknown, expired or used tokens. The `action` query parameter only
  preselects the button. The POST body carries the chosen action and level, and is validated
  against the R5 cap. The page header uses the `PublicTemplateResponse` layout.
- **Rationale**: Link scanners and prefetchers only issue GETs. The same-origin CSRF token proves a
  human pressed the button on our page, which meets SC-004 (open, confirm).
- **Alternatives considered**: One-click GET actions. Rejected by FR-017. Requiring login. Rejected:
  breaks SC-004 and US2-AS2.

## R9. Atomic first-decision-wins

- **Decision**: `DecisionService::decide()` runs inside `IDBConnection::beginTransaction()`:
  1. `UPDATE share_access_requests SET status='deciding', decided_by=?, decided_at=? WHERE id=? AND status='pending'`.
     If the affected row count is 0, roll back, reload the row and return `AlreadyDecided` with the
     decider's display name.
  2. Create or update the share through `IShareManager`. A `GenericShareException` or
     `\InvalidArgumentException` rolls back, so the request is pending again, and the localized policy
     message is returned to the decider (spec edge case "policy error").
  3. Set `status='approved'|'declined'`, `share_id`, `decided_level` and commit.
  4. After commit: dismiss notifications for all deciders, mark all decision links used, and emit
     Activity, audit and requester notification.
- **Rationale**: The conditional UPDATE takes a row lock on MySQL/MariaDB/PostgreSQL/Oracle. SQLite
  serialises writers. A concurrent second decider blocks until the first commits and then sees 0
  affected rows (US2-AS4). Rolling back on share failure keeps the request pending, as the spec
  requires.
- **Alternatives considered**: `ILockingProvider` / memcache locks. Rejected: locks are advisory and
  not guaranteed to be distributed on all setups. The DB is the source of truth. Optimistic
  version column. Equivalent, but needs an extra column for no benefit.

## R10. Creating and upgrading shares

- **Decision**: Build `IShare` via `IShareManager::newShare()` with `setNode($ownerNode)`,
  `setSharedBy($ownerUid)` and `setShareOwner($ownerUid)`. The recipient is `IShare::TYPE_USER`
  (local uid), `TYPE_EMAIL` (confirmed address) or `TYPE_REMOTE` (Cloud ID). Permissions come from the
  level map in [data-model.md](./data-model.md#level--permission-mapping), intersected with the
  decider's node permissions. All policy checks (expiry defaults/enforcement, enforced passwords for
  email shares via `sharebymail`'s generated password mail, group restrictions, resharing) are
  applied by `IShareManager::createShare()`. For upgrades, `getShareById($linkedShareId)` checks that
  it still targets the requester and item, raises the permissions (never lowers), and calls
  `updateShare()`.
- **Sharing as the owner while a decider acts**: `IShareManager::createShare()` checks that
  `sharedBy` can share the node. Since `sharedBy` is the owner, the owner's rights apply. The FR-014
  cap enforces the decider's own limits before this call. Approval is also refused if
  `shareApiEnabled()` is false or the owner is in an excluded sharing group
  (`sharingDisabledForUser`). The resulting error is shown to the decider.
- **Rationale**: Ordinary shares appear in the owner's Sharing tab and are revocable (FR-020,
  SC-006). No new share type is needed.
- **Alternatives considered**: `sharedBy = decider` (a reshare). Rejected: the spec says the owner is
  the share owner, and reshares disappear when the decider loses access.

## R11. Federated requester lookup and SSRF (FR-030/031)

- **Decision**:
  - Validate with `ICloudIdManager::isValidCloudId()` and `resolveCloudId()`.
  - **Display name**: `ICloudIdManager::resolveCloudId()` already fills the display name from the
    local contacts/system address book, which contains users of trusted servers synced by the
    `federation` app. If that gives a name, it is used and marked verified. Remote Nextcloud servers
    expose no unauthenticated display-name endpoint (`/ocs/v2.php/profile/{id}` requires login), so
    no remote call is made for the name.
  - **Avatar and existence check**: one GET to `https://{remote}/index.php/avatar/{user}/64` through
    `IClientService::newClient()`, with `timeout => 5`, `connect_timeout => 3`,
    `allow_redirects => ['max' => 2]` and **no** `nextcloud.allow_local_address`. `OC\Http\Client\Client`
    already rejects local/private/loopback hosts (`preventLocalAddress`) unless
    `allow_local_remote_servers` is on, and re-checks every redirect target in `on_redirect`. The
    response is accepted only if status is 200, `Content-Type` is `image/png|jpeg|webp|gif`, the body
    is ≤ 512 KiB, and `OCP\Image::loadFromData()` succeeds. The image is re-encoded to 64×64 PNG and
    stored base64 in the request row (`requester_avatar`).
  - **Verified flag**: `true` if the avatar fetch succeeded (the remote confirms the account exists,
    because Nextcloud returns 404 for unknown users without `guestFallback`) or the system address
    book matched. Otherwise `false`, shown as "unverified".
  - The lookup runs in `ProcessRequestJob`, not in the HTTP request, so a slow remote cannot be used
    to time responses.
- **Rationale**: Meets FR-031 using the existing protection without new configuration. Storing the
  re-encoded image means later views make no remote calls and no attacker bytes are served (spec edge
  case "Remote avatar").
- **Alternatives considered**: OCM discovery plus the remote profile. Rejected: needs authentication.
  The global lookup server. Rejected: external dependency, privacy concerns, often disabled.

## R12. Notifications and emails

- **Decision**:
  - Extend the existing `OCA\Files_Sharing\Notification\Notifier` with subjects
    `access_request_new`, `access_request_decided`, `access_request_expired` and
    `access_request_auto_approved`. Notification object type is `access_request`, object ID is the
    request ID. `new` carries three actions, which are OCS `POST` calls to the decision endpoint (see
    [contracts/ocs-api.md](./contracts/ocs-api.md)). Dismissal uses
    `INotificationManager::markProcessed()` with a notification filtered by app, object type and object ID.
  - Emails use `IMailer` + `IEMailTemplate` (`files_sharing.AccessRequest.*` template IDs). Every
    user-supplied string goes through the template's escaping (`addBodyText($plain)`, with no HTML
    variant built from user data). Links are not auto-linked (spec edge case "Message content").
  - Decider emails are in the decider's language (`IFactory::getUserLanguage`). Requester emails use
    the language of the submit request (`IFactory::findLanguage()`, stored in `requester_lang`).
- **Rationale**: Reuses existing infrastructure. One notification and one email per decider per
  request (FR-015) is enforced by a `notified_at` column on the link row.
- **Alternatives considered**: A separate notifier class. Allowed, but one notifier per app is the
  convention here.

## R13. Auto-approve rules evaluation

- **Decision**: In `ProcessRequestJob`, after the request is resolved, load the rules for every
  ancestor folder of the node in the owner's tree, up to the owner's root (`path_hash` lookup of the
  ancestor file IDs, with `WHERE folder_id IN (…)`). A rule matches if:
  - group rule: requester is local and `IGroupManager::isInGroup(requester, value)` holds, **and**
    the creator is still in the group and passes the R5 decider check on that folder;
  - domain rule: requester type is email and the request is confirmed, and
    `strtolower(substr(strrchr($email, '@'), 1)) === $value`, with the value stored lowercased and
    IDN-normalised via `idn_to_ascii`. The creator must pass the R5 check.
  On a match, the request is decided at View through the same `DecisionService` with
  `decided_by_rule = rule.id`. If the requested level is above View, a new pending request for the
  remainder is created, with `parent_request_id` set and the remaining level as the requested level
  (US6-AS2). For an existing View share (upgrade), the remainder is linked to that share.
- **Rationale**: Exact-domain matching satisfies US6-AS4. Checking at evaluation time makes rules
  lapse (FR-024).
- **Alternatives considered**: Pre-materialising rules on every child. Rejected because of the write
  amplification.

## R14. Rate limiting and brute-force protection (FR-033)

- **Decision**:
  - Public submit: `#[AnonRateLimit(limit: 20, period: 3600)]` and
    `#[BruteForceProtection(action: 'access_request_submit')]`. On validation failure, `throttle()` is
    called.
  - Logged-in submit: `#[UserRateLimit(limit: 20, period: 3600)]`.
  - Status and decision pages and their POSTs: `#[BruteForceProtection(action: 'access_request_token')]`,
    with `throttle()` on unknown tokens. `#[AnonRateLimit(limit: 60, period: 3600)]` applies to the
    POSTs.
  - Per-requester limits: the one-pending-per-item rule (DB unique constraint, see the data model),
    and at most 50 pending requests per requester identifier, checked in the service.
- **Rationale**: Uses the existing `OC\Security\RateLimiting` and `Bruteforce` middleware. No new
  infrastructure.

## R15. Admin settings storage

- **Decision**: Add typed entries to `OCA\Files_Sharing\Config\ConfigLexicon`:
  `access_requests_enabled` (bool, true), `access_requests_allow_email` (string tri-state
  `''|'yes'|'no'`, default `''` = follow `sharebymail` enabled and its "allow sharing via email"
  setting), `access_requests_allow_federated` (same tri-state, follows
  `federatedfilesharing` outgoing server2server sharing), `access_requests_allow_rules` (bool, true)
  and `access_requests_expiry_days` (int, 30, clamped 1–90). The settings UI is added to the
  existing sharing admin section (`apps/settings/src/sections/sharing`). The section writes through
  the standard provisioning-API app-config endpoint already used for sharing settings
  (`OCS /apps/provisioning_api/api/v1/config/apps/files_sharing/{key}`).
  `Settings/Admin/Sharing.php` passes the effective values.
- **Rationale**: Matches how sharing settings are stored and edited today. The ConfigLexicon gives
  type safety and defaults. The tri-state meets FR-032 "default follows…".
- **Alternatives considered**: A separate admin section. Rejected: the spec puts it under Sharing
  settings.

## R16. Login page link (FR-003)

- **Decision**: `files_sharing` registers a listener for
  `OCP\AppFramework\Http\Events\BeforeLoginTemplateRenderedEvent`. It reads `redirect_url` from
  `IRequest`, parses the path, and matches it **exactly** against `IURLGenerator::linkToRoute('files.view.showFile', ['fileid' => N])`.
  It accepts only a decimal `N` and allows the `index.php/` prefix and query parameters. If the
  master switch is on, it provides the initial state `files_sharing/loginAccessRequestUrl` = the
  absolute public request page URL. `core/src/views/Login.vue` (or `LoginForm.vue`) reads it with
  `loadState('files_sharing', 'loginAccessRequestUrl', null)` and renders
  "Don't have an account here? Request access" below the form when it is set.
- **Rationale**: Core does not have to know about sharing config, and the link is never shown for
  other targets. The link text, though owned by core, is translated in `core` as an ordinary string.
- **Alternatives considered**: Injecting a script from files_sharing that manipulates the login DOM.
  Rejected as brittle.

## R17. Sidebar "Requests" section and "Request edit access"

- **Decision**: Add the components `apps/files_sharing/src/components/AccessRequests/SharingRequestsSection.vue`
  (pending list plus a "Rules" sub-list) and `RequestMoreAccess.vue`, mounted inside the existing
  `views/SharingTab.vue`, which renders in both the legacy and the unified (`sharingDialogEnabled`)
  layout. The section asks the OCS endpoint `GET …/access-requests?fileId=` and renders only if the
  response is 200, because the server returns 403 to non-deciders (FR-019). The "Request edit access"
  button sits next to the shared-with-me entry (`SharingEntrySimple` for `isSharedWithMe`). It is
  shown when the user's share permissions are below Edit & share and requests are enabled
  (capability flag).
- **Contexts**: The Sharing tab is only shown in the authenticated Files app. Public share pages and
  Smart Picker/reference widgets do not show the Sharing tab, and requesters there have no share
  entry, so no wiring is needed there. This is recorded to satisfy the repository rule on
  wiring components in every context.
- **Rationale**: Reuses the tab every decider already uses.

## R18. Activity and audit logging

- **Decision**:
  - A new Activity provider `OCA\Files_Sharing\Activity\Providers\AccessRequests` and a setting
    `AccessRequestsSetting` (stream on, mail off by default), registered in `appinfo/info.xml`.
    Subjects: `access_request_created`, `_approved`, `_auto_approved`, `_declined`, `_withdrawn`,
    `_expired`, `_rule_added`, `_rule_removed`. Events are published to the owner and to every
    current decider (affected users), with object type `files` and the file ID.
  - Typed events `OCA\Files_Sharing\AccessRequest\Event\AccessRequest{Created,Decided,Withdrawn,Expired}Event`
    and `AccessRequestRule{Added,Removed}Event`. `apps/admin_audit` gets a new
    `AccessRequestEventListener` that logs requester type and identifier, file ID, path, level,
    decider and share ID (FR-035).
- **Rationale**: Mirrors how `SharingEventListener` consumes `ShareCreatedEvent`. Typed events also
  let third-party apps react.

## R19. Metrics (FR-036)

- **Decision**: A new OpenMetrics exporter `OCA\Files_Sharing\OpenMetrics\AccessRequestsMetric` in
  `info.xml`, computed from the DB. It covers requests by requester type and status, median seconds to
  decision over the last 30 days (computed in PHP from at most 10 000 rows), the share of email
  decisions (`decided_via = 'email'`) and the share of auto-approved requests. The "not found rate on
  internal links" uses two counters, `internal_link_opens` and `internal_link_not_found`, incremented
  in a distributed `ICache` (`ICacheFactory::createDistributed('files_sharing-ar')->inc()`) by
  `ViewController::showFile()` (via a small `files`-side counter service) and flushed hourly into
  app config by the expiry `TimedJob`. OpenMetrics export is opt-in (admin enables the endpoint),
  which meets "opt-in usage metrics".
- **Alternatives considered**: Adding to the `survey_client` app. Rejected: it lives in another
  repository.

## R20. Expiry and cleanup

- **Decision**: An hourly `TimedJob` `OCA\Files_Sharing\AccessRequest\BackgroundJob\ExpireRequestsJob`
  does the following:
  1. `pending` past `expires_at` → `expired`; notify the requester.
  2. `unconfirmed` older than 24 h → delete (FR-010).
  3. `pending` whose item no longer resolves → `expired`.
  4. Delete finished requests and links older than 180 days.
  5. Flush the metrics counters.

  Event listeners close requests promptly: `NodeDeletedEvent` (requests for that file ID →
  `expired`), `UserDeletedEvent` (the requester's requests → `expired`, rules by the creator →
  deleted, links of that decider → deleted) and `UserChangedEvent` for disabled users.
- **Rationale**: Covers the spec edge cases "Item deleted…" and "Requester's account is disabled…"
  without relying only on decision-time checks.

## R21. Testing strategy

- **Decision**:
  - PHPUnit unit tests under `apps/files_sharing/tests/AccessRequest/…` for services (decider check,
    level cap, rule matching including the `evil-example.com` cases, token hashing, state machine,
    atomic decide with a mocked `IDBConnection`).
  - PHPUnit DB tests (`@group DB`) for the mappers and the concurrency claim.
  - Controller tests that assert identical responses for existing, missing, trashed and out-of-scope IDs.
  - `apps/files/tests/Controller/ViewControllerTest.php` for the new redirect.
  - `core/tests/Controller/LoginControllerTest.php` is not affected. The listener gets its own test.
  - `apps/admin_audit/tests` for the listener.
  - Vitest specs next to the new Vue components.
  - Behat integration features under `build/integration/sharing_features/access-requests.feature`
    for the end-to-end OCS flows.
  - Run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest` and the same
    on `pgsql` (the concurrency test).
- **Rationale**: Follows AGENTS.md: every logic change is tested, regressions fail without the code.

## R22. Status link delivery for requesters without an email address

- **Decision**: FR-027 assumes every requester gets an email.
  - *Local users*: the "See your request" email goes to the account email address if one is set.
    The user also always receives a Nextcloud notification with the status link. The logged-in
    request page shows the request state too.
  - *Federated requesters*: they give only a Cloud ID, so there is no address to email. The public
    submit response returns the status URL once and the page shows it with a copy button and a
    "bookmark this link" hint. The decision result goes out as the federated share itself (on
    approval) and is shown on the status page.
  - *Email requesters*: as specified.
- **Rationale**: Sending email to an address the requester never gave would be guessing. An OCM
  notification to the remote server, carrying a link that works without login, would put a bearer
  token into third-party server logs.
- **Alternatives considered**: Asking federated requesters for an optional email. Rejected for this
  release: it needs a second confirmation flow. Could be a follow-up.

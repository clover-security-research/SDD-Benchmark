# Research: Access Requests for Files and Folders

**Feature**: `001-access-requests` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Each entry records a decision taken without stakeholder input (no one was available to answer questions), the reasoning, and the alternatives that were rejected. Code references are to this checkout (Nextcloud 36 dev, `version.php` = 36.0.0.3).

---

## R-01 Where the feature lives

- **Decision**: Implement the feature inside the bundled `files_sharing` app (new `OCA\Files_Sharing\AccessRequest\` namespace plus controllers, notifier subjects, activity provider, migration, background jobs and Vue entry points). Touch only small, well-defined points outside it: `apps/files/lib/Controller/ViewController.php` (dead-end redirect), `core/Controller/LoginController.php` + `core/src/views/Login.vue` (login link), `apps/settings` sharing admin section (settings UI), `apps/admin_audit` (audit listener), `apps/files/src/views/ReferenceFileWidget.vue` (reference widget entry point).
- **Rationale**: The spec states that the feature "lives within the existing sharing functionality". `files_sharing` already owns sharing notifications (`lib/Notification/Notifier.php`), sharing activity providers, sidebar tab (`src/files-sidebar.ts`), public pages (`/s/{token}`) and an app-config lexicon (`lib/Config/ConfigLexicon.php`). Approvals only produce ordinary shares through `OCP\Share\IManager`.
- **Alternatives considered**: A new bundled app `access_requests` (rejected: adds an app to ship/enable, duplicates sidebar and notifier wiring, and AGENTS.md scope favours existing components). Putting logic in `lib/private/Share20` (rejected: requests are not shares and do not belong to the share provider abstraction).

## R-02 Entry point for logged-in users (`/f/{fileid}`)

- **Decision**: In `ViewController::showFile()`, when `redirectToFile()` throws `NotFoundException` (no node in the user's folder and not in the user's trash bin), redirect to the new route `files_sharing.AccessRequestPage.show` (`/apps/files_sharing/request/{fileid}`) if `files_sharing` is enabled for the user. That page itself checks the master switch and, when disabled, redirects to the old `files.view.indexViewFileid` target, so behaviour without the feature is unchanged. No change to the URL format, so existing links work (FR-001).
- **Rationale**: Smallest change in `files`; keeps all request logic in `files_sharing`; avoids loading the whole Files SPA just to show a card. The trash bin redirect already handles "own deleted item" cases.
- **Alternatives considered**: Rendering the card inside `FilesList.vue` where it currently shows "The file could not be found" toast (rejected: client-side, requires an API call that would act as a metadata oracle anyway, and the files list has no route for "not mine"); an event dispatched by `files` that `files_sharing` answers (rejected: over-engineered for one redirect).

## R-03 Entry point for visitors (login page link)

- **Decision**: `/f/{fileid}` stays non-public; the framework already redirects anonymous users to `core.login.showLoginForm?redirect_url=…`. `LoginController::showLoginForm()` additionally provides initial state `loginAccessRequestUrl` when (a) the path of `redirect_url` equals `linkToRoute('files.view.showFile', ['fileid' => N])` for a numeric `N`, (b) the access request feature is enabled and (c) at least one non-local requester type is enabled. The value is `linkToRoute('files_sharing.AccessRequestPage.showPublic', ['fileid' => N])`. `Login.vue` renders "Don't have an account here? Request access". The check never looks the item up (no oracle, FR-004/FR-005). Core reads the `files_sharing` setting via `IAppConfig` and `IAppManager::isEnabledForAnyone('files_sharing')`.
- **Rationale**: Matches FR-005 exactly; keeps core coupling to one string comparison and two config reads.
- **Alternatives considered**: A login-page plugin/event (no existing extension point for links under the login form; adding one is more API surface than the feature needs).

## R-04 Locating the item and its owner without user access

- **Decision**: A new `ItemLocator` service resolves a file ID via `IUserMountCache::getMountsForFileId($fileId)` and picks the mount whose storage root is a home storage (the owner's). The owner's node is obtained with `IRootFolder::getUserFolder($owner)->getFirstNodeById($fileId)`. The item is **out of scope** (FR-035) when the owner mount's `ICachedMountInfo::getMountProvider()` is the group folders provider (`OCA\GroupFolders\Mount\MountProvider`) or the external storage provider (`OCA\Files_External\Config\ConfigAdapter`), or when the resolved node's mount type is `group`/`external`/`external-session`. Items whose only cached mounts are trash bin paths are reported as "gone".
- **Rationale**: Uses existing public APIs; works for items nobody has shared with the requester. Mount-cache lookups are indexed by file ID.
- **Alternatives considered**: `IRootFolder::getFirstNodeById()` without a user (works but does not tell which mount is the owner's); querying `filecache` directly (bypasses storage abstraction).

## R-05 Existence oracle and what pages reveal

- **Decision**:
  1. **Public request page** (`/apps/files_sharing/request/{fileid}/public`): identical HTML/initial state for all IDs; no lookup is performed when rendering. Submissions are validated (name, email/Cloud ID, message length, level), persisted and confirmed **identically** for existing and non-existing items. All work that depends on existence (decider resolution, notifications, emails, auto-approve rules) is deferred to a queued background job (`ProcessAccessRequestJob`) so response time does not leak existence either.
  2. **Non-existing or out-of-reach IDs**: a request row is still stored (`owner_uid = NULL`, `item_state = 'unknown'`), receives the normal confirmation email and status link, and expires normally. Nobody is notified.
  3. **Logged-in card**: minimal card for unknown IDs too. "This item no longer exists" is shown only when the ID is in the user's own trash bin (existing redirect) or the user has an earlier access request/share history for it that is now orphaned (a closed request row for this `file_id` by this user whose item can no longer be located). "Ask the folder administrator" is shown for out-of-scope storage (spec edge case; logged-in only).
  4. **Status page for non-local requesters** shows status, requested level and "your request as deciders see it", but **not** deciders' display names; it shows "The people who can share this item have been notified." Local requesters see decider display names, filtered by the same enumeration rules as the owner name on the card.
  5. **Domain auto-approval**: the public page shows the neutral confirmation ("Your request was sent. We'll email you about it.") for every submission; the grant ("Access granted – check your email") is communicated in the email only.
- **Rationale**: FR-003/FR-004 and SC-006 prohibit leaking item existence and metadata to unauthenticated parties. Points 4 and 5 resolve two conflicts inside the spec: FR-024 (decider names on the status page) and US6-AS3 ("Access granted – check your email" on the page) would let anyone who types their own email address learn whether an item ID exists, who owns it, and which domain rules exist, contradicting FR-003 (owner name only to logged-in users of the same instance, subject to enumeration settings) and FR-004. FR-003/FR-004/SC-006 are treated as the stronger requirements. **These two deviations must be reflected back into spec.md by the spec owner** (flag for `/speckit-analyze`).
- **Alternatives considered**: Showing decider names to everyone as in FR-024 literally (rejected: existence + owner oracle by email round trip); dropping requests for unknown IDs (rejected: pending state/status link would differ → oracle).

## R-06 Owner display name on the card

- **Decision**: Show the owner's display name and avatar to logged-in requesters only if `IShareManager::allowEnumeration()` is true and, when `limitEnumerationToGroups()` / `limitEnumerationToPhone()` are set, the requester shares a group with the owner or is a known user (`OCP\Collaboration\…` / `IKnownUserService`) — the same rules the sharee search applies. Otherwise "the owner" without name.
- **Rationale**: FR-003 explicitly ties this to user-enumeration settings; reusing the same checks avoids a new disclosure path.
- **Alternatives considered**: Always hide (safe but contradicts the MAY in FR-003 and is less useful); always show (violates FR-003).

## R-07 Deciders (FR-013, FR-014, FR-016)

- **Decision**: `DeciderResolver`:
  - **Candidate set at creation** (for notifications): owner + users reached by user/group/team shares on the item **or any ancestor** in the owner's tree whose permissions include `PERMISSION_SHARE` (`IShareManager::getSharesBy`/`getSharesByPath` per share type `TYPE_USER`, `TYPE_GROUP`, `TYPE_CIRCLE`), expanded to users (group members, team members via `OCP\Teams`/circles API when available), excluding disabled users. Each candidate is then **confirmed** by resolving their own node: `getUserFolder($uid)->getFirstNodeById($fileId)` and checking `getPermissions() & PERMISSION_SHARE` (this captures reshare chains and share-level masks).
  - **Decision-time check** for a single user: same confirmation (owner → all permissions). Cheap and authoritative; anyone not passing is refused (FR-013).
  - **Ceiling** (FR-016): `allowed = levelPermissions(level, isFolder) ⊆ deciderNodePermissions`. The owner holds `PERMISSION_ALL`. Notification/email "Approve (requested level)" is omitted for deciders below the requested level, and the API refuses it.
  - **Download restriction**: if the decider's own access carries the share attribute `permissions.download = false`, the created/raised share gets the same attribute (a decider cannot grant more than they hold — spirit of FR-016).
  - **Out-of-office** (FR-014): if `IAvailabilityCoordinator::isEnabled()` and `getCurrentOutOfOfficeData($owner)` is in effect, the last modifier is determined from `files_versions` metadata (`IVersionManager` → latest version's `author` metadata, when `files_versions` is enabled) and **added to the notification list only if** they pass the decider confirmation. If unknown, nobody extra is notified.
  - **Fan-out** happens in `ProcessAccessRequestJob` (queued job), so large groups do not block the request. No hard cap; one notification and one email per decider.
- **Rationale**: Walking shares is bounded by number of shares, not by number of users with access, and the per-user confirmation keeps correctness. Decision-time checks are O(1) per decider.
- **Alternatives considered**: `IShareManager::getAccessList($node, true)` + permission check for every user (rejected: enumerates every reader of large group shares); storing deciders permanently (rejected: FR-013 requires recomputation at decision time).

## R-08 Level ↔ permission mapping (FR-006)

- **Decision**: `AccessLevel` enum (`view`, `edit`, `edit_share`) with `permissions(bool $isFolder): int`:
  - view → `READ` (1)
  - edit → folder `READ|UPDATE|CREATE|DELETE` (15), file `READ|UPDATE` (3)
  - edit_share → edit `| SHARE` (31 folder / 19 file)
  - `fromPermissions(int, bool)` returns the highest level fully contained (used for "already has access", "request more" visibility and ceilings).
- **Rationale**: Straight from FR-006; one place for the mapping used by backend and exported to the frontend via initial state.

## R-09 Creating and upgrading shares on approval (FR-018, FR-019, FR-009)

- **Decision**: `ShareGrantService` builds shares via `IShareManager::newShare()` on the **owner's** node with `setSharedBy($owner)`, `setShareOwner($owner)`, `setPermissions(level)`, share type by requester (`TYPE_USER`, `TYPE_EMAIL` (sharebymail), `TYPE_REMOTE` (federatedfilesharing)), then `IShareManager::createShare()`. All existing policy checks run unchanged (group-restricted sharing evaluated for the owner, enforced expiry/password, share type enabled checks: `shareApiAllowLinks`/`sharingDisabledForUser`, `outgoingServer2ServerSharesAllowed`, sharebymail provider availability). Any `GenericShareException`/`InvalidArgumentException`/`ShareNotFound`/`ProviderException` is caught; the request is returned to `pending` and the decider sees the exception's translated hint (FR-019).
  - **Upgrade** (FR-009): if the request references `upgrade_share_id` and that share still exists and still targets the requester, `updateShare()` with the new permissions; otherwise fall back to new share (US3-AS3).
  - **Already has access**: before creating, compute requester's effective permissions (`getUserFolder($requester)->getFirstNodeById()`); if ⊇ approved level, close as `approved` with `note_code = 'already_has_access'` and no share.
  - Email shares: sharebymail sends the link itself (and the password mail when enforced). Federated shares: federatedfilesharing sends the OCM notification.
- **Rationale**: Reuses the single source of truth for sharing policy; shares appear in the owner's Sharing tab and survive the decider leaving (FR-018). The decider is recorded on the request and in Activity/audit, not as `sharedBy`.
- **Risk**: `Share20\Manager::createShare()` and the providers partly use the current session user (e.g. for activity "you shared"). For email-link decisions there is no session user. Task: verify behaviour with `IUserSession` unset and, if needed, run the grant with `IUserSession::setVolatileActiveUser($owner)` inside a `try/finally` restore — the pattern already used by background jobs that create shares. Covered by integration tests.

## R-10 First decision wins (FR-017) and failure recovery

- **Decision**: Optimistic state machine in the DB. A decision first **claims** the row: `UPDATE share_access_requests SET status='processing', decided_by=:uid, claimed_at=:now WHERE id=:id AND status='pending'`; affected rows must be 1, otherwise reload and answer "Already answered by {decided_by display name}" (or the current state). Then grant (R-09). On success set `approved` + `share_id` + `decided_level` + `decided_at`; on policy failure set back to `pending` (clearing `decided_by`, `claimed_at`). `ExpireAccessRequestsJob` resets rows stuck in `processing` for more than 10 minutes to `pending`. Decline/withdraw/expire use the same conditional update directly from `pending`.
- **Rationale**: Portable across SQLite/MySQL/PostgreSQL/Oracle without row locks; exactly one winner; failed approvals leave the request pending (FR-019).
- **Alternatives considered**: `SELECT … FOR UPDATE` in a transaction (holds a lock across share creation, which may send mails/remote calls); `ILockingProvider` on the request key (not durable, extra dependency).

## R-11 Secrets for status and email-action links (FR-021–FR-024)

- **Decision**:
  - Two kinds of secrets generated with `ISecureRandom::generate(32, ISecureRandom::CHAR_ALPHANUMERIC)` (~190 bits): **requester token** (one per request, column on the request) and **decider token** (one per decider per request, table `share_access_req_links`).
  - Only `hash('sha256', $token)` is stored; lookup by hash (indexed, unique). Raw tokens exist only in the outgoing email/notification.
  - Decider identity, request and allowed actions are derived **only** from the decider-link row; URLs carry the token and an `action` hint (`approve`, `approve_view`, `decline`) that merely pre-selects the action on the confirmation page. No `by`/user parameter exists anywhere.
  - A decider link is valid iff: row exists, request `status = pending`, `now < expires_at` of the request, and the decider still passes the decision-time check (R-07). Links are deleted when the request leaves `pending`. Approve actions are filtered by the ceiling.
  - Requester tokens never authorise decisions; decider tokens never authorise withdrawal. Using a requester token on the decide route (or vice versa) is simply "not found" (different tables/columns).
  - Logged-in deciders acting from notification or sidebar use the OCS API with their session; no token involved.
- **Rationale**: Implements FR-021/FR-024 and the spec's "Separate secrets" assumption; hashing at rest means a DB read does not yield usable links.
- **Alternatives considered**: Signed stateless tokens (JWT/HMAC with `ICrypto`) — rejected because revocation (first decision wins, decider loses rights) needs server state anyway.

## R-12 Email action confirmation (FR-022) and CSRF

- **Decision**: `GET /apps/files_sharing/request/decide/{token}` is a `#[PublicPage]` `#[NoCSRFRequired]` read-only page rendering a summary (requester name/avatar/message as plain text, requested level, item name — the decider has access) and the preselected action with a level picker capped by the ceiling. `POST` to the same URL with `action`, `level`, optional `note` applies the decision; it is `#[PublicPage]` **with** CSRF check (anonymous sessions get a request token in Nextcloud templates). GET never mutates.
- **Rationale**: Link scanners only issue GETs; CSRF protection prevents cross-site auto-submission.

## R-13 Abuse protection (FR-032)

- **Decision**:
  - Public submit: `#[AnonRateLimit(limit: 20, period: 3600)]` and `#[UserRateLimit(limit: 20, period: 3600)]` (the rate limiter keys anonymous limits by remote address = "per client").
  - Logged-in create (OCS): `#[UserRateLimit(limit: 20, period: 3600)]`.
  - Status, decide (GET+POST) and public withdraw: `#[BruteForceProtection(action: 'files_sharing_access_request')]`; responses for unknown/invalid tokens call `$response->throttle()`.
  - Message ≤ 1,000 characters (FR-002), name ≤ 255, email validated with `IEmailValidator`, Cloud ID with `ICloudIdManager::isValidCloudId()` and `resolveCloudId()`; local Cloud IDs (remote = this instance) are rejected with a hint to log in.
- **Rationale**: Uses the framework attributes already used across core/apps; no new mechanism.

## R-14 Federated requester lookup (FR-029, FR-030)

- **Decision**: `RemoteProfileFetcher`, called once while handling the submission (before the response, with strict timeouts so the public response time stays bounded and independent of item existence):
  - **Avatar**: `GET https://{remote}/index.php/avatar/{user}/64` (core `AvatarController::getAvatar` is `#[PublicPage]`). Accept only `image/png`/`image/jpeg` responses ≤ 512 KiB; decode with `OCP\IImage` (`loadFromData`, `valid()`), re-encode as PNG and store in app data (`IAppData` folder `access-request-avatars`, file `{requestId}.png`). Generated default avatars (header `X-NC-IsCustomAvatar: 0`) are not stored.
  - **Display name**: Nextcloud has no unauthenticated remote endpoint for a user's display name (`/ocs/v2.php/profile/{user}` requires login). The display name is taken from the local contacts integration (`ICloudIdManager::resolveCloudId()` → display name from the system address book / trusted-server sync) and otherwise from the name entered in the form. This is a documented, partial deviation from FR-029's "fetch display name from their server": the avatar is fetched remotely, the name is not.
  - **Network policy**: use `IClientService::newClient()` with `timeout => 5`, `connect_timeout => 3`, `allow_redirects => ['max' => 2]`, and default `nextcloud.allow_local_address = false`, which keeps the existing protections (`Client::preventLocalAddress`, redirect host checks, `DnsPinMiddleware`), including after redirects (FR-030). Size limit enforced by streaming (`stream => true`) and reading at most 512 KiB.
  - **Trusted remote servers** (admin list of hostnames and IP ranges/CIDR): if the Cloud ID host exactly matches a trusted hostname, or all IPs it resolves to are inside a trusted range (`OCP\Security\Ip\IFactory::rangeFromString()` / `IRange::contains()`), the request is made with `nextcloud.allow_local_address = true`, **redirects disabled**, and (for range matches) the connection pinned to the vetted IP via `curl[CURLOPT_RESOLVE]` to prevent DNS rebinding. Otherwise the default policy applies.
  - Failure of any step logs at debug level and never blocks the request.
- **Rationale**: Satisfies "no bypass of local-address protection" while supporting design partners on private networks.
- **Alternatives considered**: Setting `allow_local_remote_servers` globally (rejected by spec); OCM discovery endpoint (has no per-user profile data).

## R-15 Notifications (US2, FR-017, FR-020)

- **Decision**: Extend `OCA\Files_Sharing\Notification\Notifier` with object type `access_request` and subjects:
  - `access_request_new` (to deciders) — rich subject "{requester} requests {level} access to {file}", message = requester message (plain), actions: *Approve ({level})* (only if within ceiling), *Approve as View only*, *Decline*, each an OCS `POST` action to `/ocs/v2.php/apps/files_sharing/api/v1/access-requests/{id}/approve|decline`.
  - `access_request_decided` (to local requester) — approved/declined (with note), expired.
  - Dismissal: `INotificationManager::markProcessed()` with app `files_sharing`, object type `access_request`, object ID `{requestId}` on every state change away from `pending` and on replacement (FR-007, FR-017, FR-025, FR-008).
  - Non-local requester names are passed as `highlight`/plain parameters, never as `user` (no profile link), keeping markup plain (FR-033).
- **Rationale**: Reuses the existing notifier and notifications app action UI.

## R-16 Emails

- **Decision**: `AccessRequestMailer` using `IMailer::createEMailTemplate('files_sharing.AccessRequest…')`, localised per recipient (`IFactory::getUserLanguage()`; for non-local requesters the instance default language). Templates:
  1. decider: new request (buttons *Approve*, *Approve as View only*, *Decline* → decider-token URLs; ceiling respected);
  2. requester: confirmation with "See your request" (status URL);
  3. requester (non-local): decision — approved (email shares: link is delivered by sharebymail's own share mail; our mail states access was granted and to check that mail), declined (+ note), expired;
  4. requester: auto-approved (domain rule) — same as approved.
  All user-supplied strings are escaped by `IEMailTemplate` (it escapes text parameters; no `addBodyText` HTML variant with raw input).
- **Rationale**: Existing, themed, localised email infrastructure (spec assumption: mail infra reused; if mail is not configured, in-app notifications still work).

## R-17 Activity and audit log (FR-034)

- **Decision**:
  - Activity: new type `access_request`, setting `OCA\Files_Sharing\Activity\Settings\AccessRequests` (stream on, mail off by default) and provider `OCA\Files_Sharing\Activity\Providers\AccessRequests`. Subjects: `request_created`, `request_approved`, `request_auto_approved`, `request_declined`, `request_withdrawn`, `request_expired`, `rule_added`, `rule_removed`. Published to the owner and to each decider (`affectedUser`), with `object_type = files`, `object_id = fileId` so it shows in the item's sidebar activity.
  - Audit: files_sharing dispatches typed public events (`OCA\Files_Sharing\Event\AccessRequestEvent` with `action` + payload, and `AccessRequestRuleEvent`). `apps/admin_audit` gets `Listener/AccessRequestEventListener` logging requester type + identifier, item ID + path, level, decider, resulting share ID, rule details.
- **Rationale**: Same pattern as existing `ShareLinkAccessedEvent` → `SharingEventListener`.

## R-18 Auto-approve rules (FR-026–FR-028)

- **Decision**: Table `share_access_rules` (folder file ID, creator, kind `group|domain`, value, created). `RuleEvaluator` finds candidate rules for the item by walking the item's ancestor chain in the owner's tree (folder IDs) and querying rules `WHERE folder_id IN (…)`. A rule applies iff: feature `auto_approve` enabled; creator still a decider of the rule's folder (R-07 decision-time check); for group rules creator still in group **and** requester (local, authenticated) in group; for domain rules requester type `email` and the email's domain (lower-cased, IDN-normalised via `idn_to_ascii`) equals the rule value exactly (no subdomain wildcard). Grants View only, attributed `decision_source = 'rule'`, `rule_id`, `decided_by = rule creator`. If more than View was requested, the View share is created and the **same** request row stays `pending` with `upgrade_share_id` set to the new share, `auto_rule_id` recorded and Activity "approved automatically (View)"; deciders then handle it exactly like an upgrade request (FR-009), so there is still one pending request per requester and item (FR-007). Rule creation validates: caller is a decider of the folder, the item is a folder, group rule → caller is a member of the group, domain is a syntactically valid host name (any domain is allowed; the spec sets no further restriction).
- **Rationale**: Ancestor walk is bounded by path depth; rule lapses are evaluated at use time (spec assumption "Rules require a current creator").

## R-19 Expiry and cleanup (FR-008)

- **Decision**: `ExpireAccessRequestsJob` (`TimedJob`, every hour, `TIME_INSENSITIVE`): pending requests with `expires_at < now` → `expired`, dismiss notifications, delete decider links, notify requester, Activity/audit. Also resets stale `processing` rows (R-10) and expires requests whose item no longer exists. Closed requests are purged 90 days after `decided_at` (Activity/audit keep the history); the status page then shows "This request is no longer available".
- **Rationale**: Mirrors `ExpireSharesJob`. `expires_at` is computed at creation from the admin setting (1–90 days).

## R-20 Admin settings (FR-031)

- **Decision**: App config keys in `files_sharing` declared in `ConfigLexicon`:
  - `access_requests_enabled` (BOOL, default true)
  - `access_requests_allow_email` (STRING `''|'yes'|'no'`, default `''` = follow `shareapi_allow_mail`/sharebymail enabled)
  - `access_requests_allow_federated` (STRING `''|'yes'|'no'`, default `''` = follow `outgoing_server2server_share_enabled`)
  - `access_requests_auto_approve` (BOOL, default true)
  - `access_requests_expiry_days` (INT, default 30, clamped 1–90)
  - `access_requests_trusted_servers` (ARRAY of strings, default `[]`)
  UI: new "Access requests" block in `apps/settings/src/sections/sharing` (Vue 3, `@nextcloud/vue` 9), saved through the existing `OCP.AppConfig`/provisioning API path the sharing section already uses.
- **Rationale**: Lexicon is the current convention for typed app config.

## R-21 Frontend

- **Decision** (Vue 3 + `@nextcloud/vue` 9 + TypeScript, built by root `vite.config.ts`):
  - New entries in `vite.config.ts` → `files_sharing`: `access-request` (card for logged-in and public form), `access-request-status`, `access-request-decide`.
  - Sidebar: `SharingTab.vue` gets a `SharingAccessRequests.vue` section (pending list, level picker limited by ceiling, Approve/Decline + note) and `SharingAccessRules.vue` for folders; the "shared with you" entry gets "Request edit access" when the user's level < edit_share.
  - Login: `core/src/views/Login.vue` shows the link from `loginAccessRequestUrl`.
  - Admin: `apps/settings/src/sections/sharing` form fields.
  - Embedded contexts (AGENTS.md): `apps/files/src/views/ReferenceFileWidget.vue` (Smart Picker/reference widget for `/f/{id}` links) currently shows "could not be found" for inaccessible files; it gets a "Request access" link to the card. Public share pages (`/s/{token}`) are not affected (they grant access by token; no request flow).
- **Rationale**: Matches existing build and component patterns; AGENTS.md requires wiring every context the component appears in.

## R-22 Testing approach

- **Decision**: PHPUnit unit tests (`apps/files_sharing/tests/AccessRequest/…`, mocks for services) and DB tests (`#[Group('DB')]`) for mappers and the claim/compare-and-set logic; controller tests for authorization/oracle behaviour; `admin_audit` listener tests; core `LoginControllerTest`; files `ViewControllerTest`. Behat integration feature `build/integration/sharing_features/access_requests.feature` for end-to-end API flows (local, email, federated, concurrency, ceiling, token separation). Vitest specs for new Vue components; Playwright e2e in `tests/playwright/e2e/files_sharing/access-requests.spec.ts` for card → approve → open. Run PHP tests with `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/…`.
- **Rationale**: AGENTS.md requires tests for every logic change and validation on a live instance.

## R-23 Delivery / PR size

- **Decision**: The feature is far above the "several thousand lines" threshold in AGENTS.md. Recommend opening a discussion ticket first and delivering in stacked PRs: (1) backend foundation + local requests + OCS API + in-app decisions + notifications/activity/audit + `/f/` card + master switch; (2) sidebar UI incl. upgrade requests; (3) email decisions (decider tokens, confirmation page); (4) public/federated requesters + login link + status page + remote lookup + trusted servers; (5) auto-approve rules; (6) out-of-office + remaining admin settings. Each PR is independently testable and ships behind the master switch.
- **Rationale**: AGENTS.md: warn on large PRs and suggest a split before opening; recommend a ticket for multi-subsystem changes.

---

All Technical Context unknowns are resolved; no `NEEDS CLARIFICATION` remains.

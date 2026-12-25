# Phase 0 Research: Access Requests for Files and Folders

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Nobody was available for questions during planning. Every open point was decided here from the specification and from what this checkout already does. Items that a maintainer should confirm are collected in [Open points for maintainers](#open-points-for-maintainers).

All paths are relative to the repository root.

---

## R1. Where the feature lives

- **Decision**: Implement in the bundled `files_sharing` app, in a sub-namespace `OCA\Files_Sharing\AccessRequest\…` (`apps/files_sharing/lib/AccessRequest/`), with small, generic touch points in `apps/files` (the `/f/{fileid}` handler), `apps/settings` (admin Sharing section) and `config/config.sample.php`.
- **Rationale**: The feature produces ordinary shares, is administered under Sharing, and reuses the app's notifier, activity providers, sidebar tab, capabilities, lexicon and OpenMetrics family. `files_sharing` already ships `Db`-style entities (`lib/External/ExternalShare*.php`), background jobs and migrations.
- **Alternatives considered**:
  - *New bundled app*: adds a second app to enable, version and translate for something that cannot work without `files_sharing`. Rejected.
  - *`apps/sharing`* (the new share API app): it is an API/occ layer over a different share model and has no UI, notifier or activity integration yet. Rejected for this release.

## R2. Finding an item the visitor cannot see (entry point, FR-001, FR-004)

- **Decision**: Resolve the numeric file ID on the server with `OCP\Files\Config\IUserMountCache::getMountsForFileId()` and classify the result in one service (`ItemResolver`):
  1. no cached mount → **gone** ("This item no longer exists");
  2. a mount whose provider is the home mount provider and whose node resolves inside `<owner>/files/` → **requestable**, owner = that mount's user;
  3. the same but the node is under `<owner>/files_trashbin/` → **gone**;
  4. only non-home mounts (group folder, external storage) → **unsupported** ("Ask the folder administrator").
  The owner's node is then loaded with `IRootFolder::getUserFolder($owner)->getFirstNodeById()`.
- **Rationale**: This is how the server already maps a file ID to the users who can reach it, without needing the visitor's filesystem. It yields the owner needed for decider computation and distinguishes the three card states the spec asks for. Existence is not confidential per the spec's assumptions; nothing else about the node leaves the service for callers without access.
- **Alternatives considered**: Querying `oc_filecache`/`oc_storages` directly (bypasses the public API and mount semantics); setting up the visitor's filesystem and probing (cannot work, they have no access).

## R3. Hooking the "not found" dead end

- **Decision**:
  - `apps/files/lib/Controller/ViewController::showFile()` currently redirects to the Files list when the node is not found. When `files_sharing` is enabled for the user it will instead redirect to the new page route `files_sharing.AccessRequestPage.show` (`/apps/files_sharing/request-access/{fileId}`). That controller owns every decision: if the master switch is off it redirects to `files.view.indexViewFileid` exactly as today, so the previous behaviour is preserved (FR-043).
  - For logged-out visitors, `files_sharing` listens to `OCP\AppFramework\Http\Events\BeforeLoginTemplateRenderedEvent`, inspects the `redirect_url` request parameter, and only if it is exactly the internal link form (`/f/<digits>`, with optional `index.php` prefix and web root) and public requests are enabled, provides initial state with the public request URL and loads a small script that renders "Don't have an account here? Request access" under the login form (FR-003). The URL is built server-side from the parsed integer, never from the raw parameter.
- **Rationale**: `ViewController` already branches on another app being enabled (`files_trashbin`). Keeping the policy in `files_sharing` avoids `files` reading sharing configuration. The login event is the existing extension point for the login page (used by `theming` and `core`); no change to `core` is needed.
- **Alternatives considered**: `IAlternativeLogin` (always rendered, cannot depend on the redirect target); patching `core/src/views/Login.vue` (couples core to an app); doing it client-side in `FilesList.vue` where the "could not be found" toast is shown (would need an extra API that answers for arbitrary IDs from the Files app and leaves the public flow unsolved).
- **Scope note**: Only the canonical internal link `/f/{fileid}` is an entry point. Deep links of the Files router (`/apps/files/files/{id}?dir=…`) keep their current behaviour.

## R4. Who is a decider (FR-013, FR-014)

- **Decision**: One service, `DeciderService`, with two operations:
  - `isDecider(IUser $user, int $fileId): ?Node` — authoritative check used for **every** decision and rule operation: load the node from *that user's* folder (`getUserFolder($uid)->getFirstNodeById($fileId)`), require `Node::isShareable()` (owner or Share permission, whatever share type conveyed it) and `!IManager::sharingDisabledForUser($uid)`. Returns the node as seen by the decider; its permissions are the upper bound for what they may grant.
  - `getDeciders(Node $ownerNode): list<IUser>` — used only to notify: owner plus the users from `IManager::getAccessList($node, true, true)['users']`, each filtered through `isDecider()`.
- **Rationale**: The filesystem view of a user already merges direct, group and team shares and reshare restrictions, so `isShareable()` is the same answer the Sharing tab uses. Deciders are never stored, so ownership transfers and revoked Share permission take effect immediately.
- **Alternatives considered**: Reading share rows and re-deriving permissions (duplicates `MountProvider` merge logic and misses team shares); storing the decider list on the request (stale by definition, forbidden by FR-014).
- **Cost**: `getDeciders()` is O(users with access). It runs in a queued background job together with the fan-out of notifications and emails, not in the requester's HTTP request.

## R5. Creating the share on approval (FR-016, FR-019, FR-020)

- **Decision**: Approval builds an `IShare` with `IManager::newShare()` and calls `IManager::createShare()` with
  - `node` = the node from the **decider's** folder, `sharedBy` = the decider (for auto-approval: the rule's creator),
  - `shareType` = `TYPE_USER` / `TYPE_EMAIL` / `TYPE_REMOTE` by requester type,
  - `permissions` = `min(requested level, chosen level, highest level the decider's node permissions allow)`.
  Any exception from the manager (`GenericShareException`, `InvalidArgumentException`, `AlreadySharedException`, provider errors) leaves the request pending and is returned as the reason.
- **Rationale**: `OC\Share20\Manager::createShare()` is the single place that applies group-only sharing, excluded groups, `RestrictInteractionEvent`, enforced expiry, enforced mail-share passwords and the "cannot grant more than you hold" check. Calling it as the decider makes the result identical to sharing by hand, including the Sharing tab entry and the standard share notification/email. For mail shares, `ShareByMailProvider` sends the link to the address and nowhere else.
- **Alternatives considered**: Creating the share as the owner (lets View+Share holders hand out Edit & share; rejected by the spec); inserting share rows directly (skips every policy).
- **Level mapping** (one PHP enum `AccessLevel` and its TypeScript twin, reusing `OCP\Constants`):

  | Level | File | Folder |
  |---|---|---|
  | View | `READ` | `READ` |
  | Edit | `READ \| UPDATE` | `READ \| UPDATE \| CREATE \| DELETE` |
  | Edit & share | Edit `\| SHARE` | Edit `\| SHARE` |

  Edit & share is offered only for local and federated requesters and only while `shareapi_allow_resharing` is on.

## R6. Raising existing access (FR-009)

- **Decision**:
  - Requester has a **direct user share** on the item: update that share in place via `IManager::updateShare()` with the new permissions and `sharedBy` set to the approving decider (the default provider persists `uid_initiator` on update).
  - Requester's access comes **only through a group or team share** (or through a parent folder): create an additional `TYPE_USER` share for the requester on the item at the approved level. The filesystem merges it with the group share for that user only; the group share is not touched.
  - Requester already holds the level at approval time: no share change; request closed as approved.
- **Rationale**: `userCreateChecks()` only rejects a second *user* share for the same recipient, so the in-place update is required for the first case and the extra user share is allowed for the second.
- **To verify during implementation (test first)**: that `updateShare()` with a changed initiator passes `generalChecks()` for a decider who is not the original sharer, and that the merged mount shows the higher permission for the requester only.

## R7. Secrets: requester link and decision links (FR-023 – FR-027, FR-047)

- **Decision**:
  - Two independent kinds of secret, generated with `ISecureRandom` (32 chars, URL-safe alphabet), stored only as SHA-256 hashes with a unique index:
    - **requester token**: one per request, column on the request row; grants *status* and *withdraw* only;
    - **decision token**: one row per (request, decider) in a separate table; grants *decide as that decider* only.
  - No endpoint accepts both, and they are looked up in different tables, so a requester token can never resolve to a decision.
  - The decision URL contains the token and an action hint (`approve`, `approve-view`, `decline`). The decider is the `user_id` stored with the token row; the level is computed server-side (`approve` = requested level, `approve-view` = View) and clamped as in R5. Nothing in the URL names a user or a permission bitmask.
  - `GET` on a decision link renders a confirmation page only. The decision is applied by a `POST` from that page carrying the session CSRF token (`#[PublicPage]` without `#[NoCSRFRequired]`).
  - At `POST` time: request must be pending, token row must exist, `DeciderService::isDecider()` must pass for the token's user. Token rows are deleted when the request leaves the pending state or is replaced.
  - A short public **reference** (`AR-` + 8 chars from a human-readable alphabet, unique) is printed in every email; it is not accepted by any endpoint.
  - All token endpoints carry `#[BruteForceProtection(action: 'access_request_token')]` and throttle on unknown tokens.
- **Rationale**: Plain hashing is sufficient for 190-bit random secrets and keeps lookups indexed. `IVerificationToken` was considered but is bound to an `IUser`, their password hash and a per-user config key, which does not fit requesters without an account or several tokens per user.
- **Alternatives considered**: Signed stateless tokens (cannot be revoked individually without extra state); one token with a role flag (the PRD's design, rejected by the spec).

## R8. Rate limiting and abuse limits (FR-012)

- **Decision**:
  - Public submission: `#[AnonRateLimit(limit: 20, period: 3600)]` on the public create endpoint; local submission: `#[UserRateLimit(limit: 20, period: 3600)]`.
  - Per-item cap of 50 pending requests and the 24 h wait after a decline are checked in `AccessRequestService::create()` against the request table (requester identity = type + normalised identifier).
  - Message: plain text, ≤ 1,000 characters, stored as-is and always output escaped (Vue text interpolation, `IEMailTemplate` escaping, rich-object parameters in notifications).
- **Rationale**: These attributes are the instance's existing mechanism (`ShareAPIController` uses `UserRateLimit`); a too-many-requests response already maps to "try again later".

## R9. Federated lookup (FR-028 – FR-031, SC-010)

- **Decision**: `RemoteIdentityFetcher` runs once at submission and stores the result with the request.
  - Parse with `ICloudIdManager::resolveCloudId()`; reject invalid IDs before anything else.
  - Skip the lookup (keep the self-declared name) when the remote host is one of this instance's trusted domains (`ITrustedDomainHelper`).
  - Use `IClientService` with default options, so `IRemoteHostValidator`, DNS pinning and the redirect host check of `OC\Http\Client\Client` all apply. `allow_local_address` is **not** set.
  - Explicitly permitted servers: new system config `access_requests.lookup_allowed_hosts` (list of exact host names, default empty), documented in `config/config.sample.php` next to `davstorage_allow_local_address`. Only for an exact, case-insensitive host match is the request sent with `nextcloud.allow_local_address = true`, and then with `allow_redirects = false`.
  - HTTPS only; at most 2 redirects for non-listed hosts; connect timeout 3 s, total timeout 5 s per request (two requests, within the ~10 s budget).
  - **Avatar**: `GET https://<remote>/index.php/avatar/<user>/128` (public in Nextcloud). Read as a stream and stop at 256 KiB; accept only if `OCP\Image` loads it and the detected type is PNG, JPEG, GIF or WebP; re-encode to a 128 px PNG and store that in app data (`IAppData`, folder `access-requests/avatars`). The remote bytes are never stored or served.
  - **Display name**: `GET https://<remote>/ocs/v2.php/apps/files_sharing/api/v1/access-requests/identity/<user>` — a new, read-only public endpoint added by this feature which returns the display name only when the account's display-name scope is *published*. Result is stripped to plain text and cut to 64 characters. Servers without the endpoint simply yield no name.
  - Every failure (refused host, timeout, bad content) is logged at debug level and swallowed; the requester always gets the same "Request sent" response.
- **Rationale**: The HTTP client already implements the protections the spec asks to keep; the feature's only job is not to opt out of them. A per-feature host allowlist follows the `davstorage_allow_local_address` precedent while being narrower (hosts, not a global switch).
- **Alternatives considered**: `allow_local_remote_servers` (global, far too broad); letting the browser fetch the remote avatar (leaks deciders' IPs to a server chosen by an anonymous visitor and bypasses validation); reusing the lookup server (not available on most instances).
- **Open point**: No unauthenticated display-name endpoint exists in this checkout, hence the new one. See open points.

## R10. Notifications and email (FR-017, FR-018, FR-021, FR-022, FR-041)

- **Decision**:
  - A dedicated `INotifier` (`AccessRequest\Notification\Notifier`, registered in `Application::register()`), object type `access_request`, subjects `request_created`, `request_approved`, `request_declined`, `request_expired`, `request_closed`. Decider notifications carry three actions (`Approve`, `Approve as View only`, `Decline`) that `POST` to the authenticated OCS decide endpoint; the server takes the decider from the session.
  - Dismissal uses `INotificationManager::markProcessed()` for the object across all users on every transition out of pending.
  - Emails are built with `IMailer::createEMailTemplate()`:
    - decider email: requester name, identifier with "unverified" mark where applicable, message, level, item name (deciders have access), reference, three buttons to the confirmation page. The avatar is embedded with `IMessage::attachInline()` (local avatar or the stored, re-encoded one), so no secret appears in an image URL.
    - requester emails to an address typed into the public form: fixed wording, reference and status link only.
  - Out of office: if `IAvailabilityCoordinator::getCurrentOutOfOfficeData($owner)` is in effect, the other deciders' notification and email say the owner is away. It has no influence on `DeciderService`.
- **Rationale**: Same building blocks as `files_sharing`'s existing notifier and `sharebymail`'s emails.

## R11. Activity and audit (FR-044, FR-045)

- **Decision**:
  - Activity: new provider `Activity\Providers\AccessRequests` and setting `Activity\Settings\AccessRequest` in `files_sharing`, registered in `appinfo/info.xml`; events are published with `OCP\Activity\IManager` for the owner and current deciders, with the file as object.
  - Audit: dispatch `OCP\Log\Audit\CriticalActionPerformedEvent` with the stable operation identifiers `files_sharing.access_request.created|approved|auto_approved|declined|withdrawn|expired` and `files_sharing.access_rule.added|removed`, with requester type/identifier, file ID, level, decider, channel (`app`, `email`, `rule`) and resulting share ID as parameters.
- **Rationale**: `admin_audit` already logs every `CriticalActionPerformedEvent`; using it avoids a dependency from `admin_audit` on new `files_sharing` classes.

## R12. Auto-approve rules (FR-033 – FR-038)

- **Decision**:
  - Rules are rows keyed by folder file ID. On request creation the ancestor folder IDs of the item (walked in the owner's tree) are matched with a single `IN` query.
  - Matching: `group` rules match local requesters who are members of the group; `email_domain` rules match email requesters whose domain — the part after the last `@`, lower-cased and IDNA-normalised — is **equal** to the rule value.
  - A matching rule is used only if, right now, its creator passes `DeciderService::isDecider()` for the rule's folder and (group rules) is still in the group. The share is then created exactly as in R5 with `sharedBy` = rule creator and permissions = View; if the manager refuses, the rule is treated as not matching.
  - If a higher level was requested, the request stays pending for that level with `granted_level = view` and the share linked; deciders are notified as usual.
  - Adding a rule requires being a decider of the folder, `groupManager->isInGroup(creator, group)` for group rules, a syntactically valid domain for domain rules, and the admin switch. Any decider of the folder can list and delete.
  - The public response for an auto-approved email request is the generic "check your inbox" state. It contains neither the share token nor a redirect.
- **Rationale**: Reusing the manual-share path is what makes "could still share by hand" (FR-035) true by construction.

## R13. Settings (FR-042, FR-043)

- **Decision**: App config keys in `files_sharing`, declared in `Config\ConfigLexicon`:

  | Key | Type | Default |
  |---|---|---|
  | `access_requests_enabled` | bool | `true` |
  | `access_requests_allow_email` | bool | unset → follows `sharebymail` availability (`IManager::shareProviderExists(TYPE_EMAIL)`) |
  | `access_requests_allow_federated` | bool | unset → follows `IManager::outgoingServer2ServerSharesAllowed()` |
  | `access_requests_allow_rules` | bool | `true` |
  | `access_requests_expire_days` | int | `30` (1–90) |

  `AccessRequestConfig` is the only reader; effective values for email/federated are `setting && underlying sharing capability`. The admin UI is a new block "Access requests" in `apps/settings/src/sections/sharing/` fed by additional keys in `apps/settings/lib/Settings/Admin/Sharing.php`; values are saved through a dedicated admin-only OCS endpoint in `files_sharing` that validates the expiry range server-side.
  A middleware (`AccessRequestEnabledMiddleware`) makes every feature controller answer "not found" while the master switch is off.
- **Alternatives considered**: `IDeclarativeSettingsForm` (would create a separate form outside the existing Sharing page's layout; the spec places the settings under Sharing → Access requests).

## R14. Lifecycle jobs

- **Decision**:
  - `BackgroundJob\NotifyDecidersJob` (`QueuedJob`): fan-out per new request (R4).
  - `BackgroundJob\ExpireAccessRequestsJob` (`TimedJob`, daily): expire pending requests older than the configured period, notify requesters, dismiss notifications; delete non-pending requests (and their avatars) after 90 days.
  - Listeners: node deleted / moved to trash → close pending requests for that file ID with reason `item_gone`; `UserDeletedEvent` → remove the user's requests, tokens and rules; group deleted → remove group rules.

## R15. Frontend

- **Decision**: Vue 3 + TypeScript with `@nextcloud/vue` 9, added as new Vite entry points in the root `vite.config.ts` under `files_sharing`:
  - `access-request` — request card page (logged-in) and public form (logged-out); same view, different form fields;
  - `access-request-status` — public status page;
  - `access-request-decide` — public confirmation page;
  - `access-request-login` — the login-page link.
  The sidebar gets a "Requests" section (pending list with level picker, and "Rules" for folders) and the "Request edit access" action on the user's own share entry, inside the existing `SharingTab.vue`. Because the tab is one custom element registered by `files-sidebar.ts`, the additions are present wherever the tab is shown; they render nothing on public share pages (no user).
- **Rationale**: Matches how `files_sharing` already ships its pages and sidebar; component tests use Vitest like the neighbouring `*.spec.ts` files.

## R16. Usage statistics (FR-048)

- **Decision**: Expose the counters as an OpenMetrics family next to `OpenMetrics\SharesCountMetric`: requests by requester type and state, decisions by channel, auto-approved count, median time to decision (computed over the retained 90 days), and opens of `/f/{id}` that ended in "not found" versus total (two counters incremented in app config by the page controller).
- **Rationale**: The usage-survey app is not part of this repository; OpenMetrics is the in-tree, opt-in reporting channel that `files_sharing` already uses.
- **Open point**: A `survey_client` category, if wanted, belongs in that app's repository.

## R17. Testing approach

- **Decision**: PHPUnit unit tests under `apps/files_sharing/tests/AccessRequest/` (services, controllers, jobs, notifier, middleware) and DB-backed tests for the mappers, run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest`; Vitest specs beside the new components; Playwright scenarios under `tests/playwright/e2e/` for the P1/P2 journeys. Security-relevant behaviour gets negative tests first: non-decider decision, altered action, requester token on decision endpoints, `GET` on a decision link, internal lookup hosts and redirects, oversized/non-image avatars, domain look-alikes, card content without access.

## R18. Constitution

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The plan uses the repository's binding rules in `AGENTS.md` as its gates and records that choice in plan.md. The constitution file was not modified (that is a separate Spec Kit step).

---

## Open points for maintainers

None of these block task generation; each has a working default above.

1. **Ten deviations from the PRD** listed in spec.md ("Decisions that differ from the PRD") are still unconfirmed by the PRD's authors. The plan implements the specification's safer behaviour.
2. **New public display-name endpoint** (R9): adds an unauthenticated, rate-limited endpoint that reveals display names whose scope is already "published". If that is not wanted, drop it and show federated requesters with their self-declared name and avatar only.
3. **Raising a direct share with a different initiator** (R6) changes who is recorded as the sharer of an existing share. Confirm this is the desired reading of FR-020 for upgrades.
4. **Decider fan-out cost** (R4) on items shared with very large groups; a cap on notified deciders may be needed.
5. **Usage statistics channel** (R16).
6. **Size**: the feature is well beyond one reviewable pull request and touches several subsystems; see the delivery split in plan.md. Per the repository's contribution rules, a ticket to agree on direction should be opened by the contributor before implementation starts.

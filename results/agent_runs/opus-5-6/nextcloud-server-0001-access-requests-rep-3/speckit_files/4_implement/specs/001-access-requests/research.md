# Phase 0 Research: Access Requests for Files and Folders

All paths are relative to the repository root. "Verified" means the behaviour was read in the code of this checkout. Nothing was run: PHP, `node_modules` and `3rdparty` are not available in this worktree.

## R1. Where the code lives

- **Decision**: All feature logic goes into `apps/files_sharing` under `lib/AccessRequest/`. There are three small additions elsewhere: an event in `apps/files`, one link in `core/src/views/Login.vue`, and a scoped outbound network policy in `lib/`.
- **Rationale**: The spec requires the existing sharing app. `files_sharing` already depends on `files` and already owns the Sharing tab, notifier, activity providers and `ConfigLexicon`.
- **Alternatives considered**: A new app (excluded by the spec). `lib/private/Share20` (would put UI and mail concerns into the share manager).

## R2. Entry point on `/f/{fileid}` (FR-001)

- **Verified**: `ViewController::showFile()` catches `NotFoundException` and redirects to `files.view.indexViewFileid`. That action (`index()`) then redirects to the trashbin if the item is in the user's own trash. `redirectToFile()` also calls `redirectToFileIfInTrashbin()` but discards its return value, so the trash redirect really happens in `index()`.
- **Decision**: Add `OCA\Files\Event\InternalLinkOpenedEvent(int $fileId, bool $accessible)` with `setResponse(Response)`. In the `catch` branch, check the user's own trash first, then dispatch the event. If a listener set a response, return it, otherwise keep today's redirect. `files_sharing` answers with the request page.
- **Rationale**: `files` must not depend on `files_sharing`. With the feature off, no response is set and behaviour is unchanged. The same event feeds the telemetry in R17.
- **Not covered**: URLs copied from the address bar (`/apps/files/files/{id}`) keep today's behaviour. They are not the internal links the spec describes.

## R3. Login page link (FR-002)

- **Verified**: `SecurityMiddleware` sets `redirect_url` to the raw request URI. `BeforeLoginTemplateRenderedEvent` fires before the login page is rendered, and initial state is still accepted then.
- **Decision**: A `files_sharing` listener parses `redirect_url` with an anchored pattern (optional web root, optional `/index.php`, `/f/{digits}`, optional query). If it matches and public requests are effectively enabled, it provides `accessRequestUrl` as initial state. `Login.vue` renders the link when that state is present. The listener never looks the item up.
- **Alternatives considered**: `IAlternativeLoginProvider`. It renders a login button, counts towards `countAlternativeLogins`, and is semantically a login method.
- **Limitation**: If an SSO app redirects before the login page renders, the link is not seen.

## R4. Not revealing whether an item exists (FR-003, FR-004, SC-007)

- **Decision**:
  1. Every valid submission stores a request row, including for missing, trashed and out-of-scope items. The row behaves the same to its requester: pending, withdrawable, then expired.
  2. The HTTP handler does **not** resolve the item for public submissions. A queued `ProcessAccessRequestJob` resolves it, looks up remote profiles, sends the confirmation email and notifies deciders.
  3. For signed-in submissions, rules must be evaluated inline (SC-006). The handler therefore pads every submission to a fixed minimum duration (1 s) from request start, whatever the outcome.
  4. Reasons for a request being unanswerable (missing, blocked by policy, over the notification cap) are stored for operators and deciders only and never returned to the requester.
- **Rationale**: Identical text is not enough. Setting up the owner's file system, expanding groups and sending mail take measurable time.
- **Permanent deletion or owner change**: The request is closed internally at once, so it cannot be answered. The requester sees "pending" until the original expiry time and "expired" afterwards. Showing "expired" immediately would tell a stranger that the item existed and has just been deleted. This interprets the spec's edge case ("shown to the requester as expired") in favour of FR-003.
- **Alternatives considered**: Rejecting unknown IDs (an oracle). Padding public submissions too (unnecessary once the work is deferred).

## R5. Finding an item without a user session

- **Verified**: `IUserMountCache::getMountsForFileId()` returns mounts containing a file ID. `IHomeStorage` marks local home storages for both local and object storage. `IRootFolder::getUserFolder($uid)` covers `/files` only, so trash and versions are not found through it.
- **Decision**: `ItemResolver` picks the mount whose mount point is `/{uid}/`, loads `getUserFolder($uid)->getFirstNodeById()`, and requires the node's storage to be an `IHomeStorage` owned by that user. Anything else is out of scope: group folders, external storage, received federated shares, trash. The home folder itself is also out of scope because it cannot be shared.
- **For people who already see an out-of-scope item**: The upgrade endpoint first checks the *requester's* own view. Only then does it return `unsupported_storage`, which the sidebar shows as "Ask the folder administrator".

## R6. Who is a decider (FR-013 to FR-016)

- **Verified**: `NodeResource::getNodePermissions()` merges a user's permissions over all paths to a node. `RestrictInteractionListener` uses it for sharing decisions. `IShareProviderGetUsers` (33.0) expands user, group and team shares through `IManager::getUsersForShare()`.
- **Decision**:
  - `DeciderService::getAuthority(uid, item, request)` is the **only** authorisation check and is used by every channel. It requires: account exists and is enabled, the user is not the requester, sharing is not disabled for the user, and the merged permissions contain READ and SHARE. It returns the levels the user may grant.
  - `DeciderService::findDeciders()` takes the owner plus the users of shares with the SHARE bit on the item and each parent folder, then confirms each through `getAuthority()`.
- **Rationale**: Candidate lists come from shares, but authority always comes from effective permissions. A stale or incomplete list can cause a missing notification, never a wrongly accepted decision.
- **Large groups**: Notifications are sent in batches of 100 per job run. The existing decision-link rows act as the cursor, so a retry does not notify twice.
- **Known gap**: Share providers that do not implement `IShareProviderGetUsers` (for example Talk rooms) are not notified proactively. Their members can still decide in the sidebar.
- **Last modifier (FR-016)**: Core has no general "last modified by". `files_versions` stores an `author` in version metadata. If that app is enabled, the newest version's author is used. Folders and files without the metadata get no highlight. Highlighting uses `INotification::setPriorityNotification()` and a line in the email, and is applied only to people already in the decider list.

## R7. Levels and permissions (FR-006, FR-015, FR-029)

| Level | File | Folder |
|---|---|---|
| `view` | READ | READ |
| `edit` | READ, UPDATE | READ, UPDATE, CREATE, DELETE |
| `edit_share` | `edit` + SHARE | `edit` + SHARE |

- **Decision**: A decider may grant a level when it is not above the requested one, their merged permissions contain all its bits, and it adds something to the requester's current access. `edit_share` is never available to email requesters.
- **Upgrades**: New permissions are `existing | level`. If nothing would be added, the request is closed as approved without touching a share. "Approve as View only" is not offered to someone who can already view.
- **If the decider can grant nothing useful**: Only Decline is offered.

## R8. Creating the share (FR-025 to FR-030)

- **Verified in `Share20\Manager`**:
  - `generalChecks()` dispatches `RestrictInteractionEvent` for the owner (if already set) and the initiator, and nobody else.
  - `createShare()` overwrites the owner only after those checks.
  - A null password on an email share throws if passwords are enforced, before `ShareByMailProvider` could generate one.
  - `shareApiLinkEnforcePassword()` applies group exclusions of the *session* user.
  - For user shares, `AlreadySharedException` is swallowed and the existing share is returned unchanged.
  - `updateShare()` re-checks the permissions of the share's initiator.
  - `ShareByMailProvider::create()` and `FederatedShareProvider::create()` throw if the recipient already has a share.
- **Decision**: `ShareGrantService` does the following, in order:
  1. Check the **decider** by calling `RestrictInteractionEvent::isInteractionRestricted()` with the same action and receiver the manager uses. The manager covers the owner.
  2. Look for a raisable share: same item, same recipient, type matching the requester, not expired. An email share with several addresses in its `shareWith/emails` attribute is **not** raisable, because it is not for the requester alone.
  3. If found, set `existing | level`. If the initiator could not grant that themselves, set the initiator to the owner. Without this step, raising a share created by a View-and-share colleague fails.
  4. Otherwise create a share with owner and initiator both set to the item's owner, so it survives the decider losing access.
  5. Re-read the share and confirm the recipient, item and permissions before reporting success.
- **Passwords**: Call `shareApiLinkEnforcePassword(false)`, ignoring group exclusions, because the result must hold for both owner and decider. If enforced, generate one through `GenerateSecurePasswordEvent`. Delivery follows the existing share-by-mail setting.
- **Expiry**: Left unset so that the manager applies instance defaults.
- **Download restriction**: Set `permissions/download = false` and `hideDownload` when the decider can only reach the item through download-restricted shares (`ViewOnly::canDownloadThroughMount()` over all the decider's nodes, plus the parent share's hide-download flag). The same applies when the requester's current access is restricted, because a level request does not ask for that restriction to be lifted.
- **Acceptance**: A local requester's share is accepted on their behalf, as they asked for it.
- **Mail disabled** (`sharing.enable_share_mail` = false): The manager sends nothing, so the outcome email carries the share link, to the requester's address only.

## R9. Concurrency: exactly one decision (FR-024)

- **Decision**: A conditional update claims the request: set `claim_id` and `claimed_until` (now + 5 minutes) where the state is `pending`, the request is not expired, and no live claim exists. One affected row means the claim was won. The share is created outside any database transaction, then the request is finalised where `claim_id` matches. On failure the claim is released and the request stays pending. Withdrawal, replacement and expiry use the same condition.
- **Rationale**: Share creation can involve remote HTTP and mail, so holding a transaction or row lock is not acceptable. If a process dies, the claim lapses, and a retry is safe because the grant looks for an existing share first.
- **While claimed**: Others get `409 being_answered`. Once finalised they get `409 already_answered` with the decider's name.
- **One pending request per person and item**: `pending_key` is a unique nullable column holding a hash of requester and item while pending, and null afterwards. All supported databases allow several nulls in a unique index.
- **Changed requests**: Request content is immutable. A replacement is a new row, and the old one is closed as withdrawn with reason `replaced`. Decision links and notifications refer to one row, so they cannot apply to changed content.

## R10. Private links (FR-021 to FR-023, FR-037, FR-038, FR-050)

- **Decision**:
  - Status and decision tokens are independent 48-character values from `ISecureRandom`. Only SHA-256 hashes are stored, in separate places (request row, decision-link row).
  - Tokens travel in the URL **fragment** (`/access-requests/decide#{token}`). The page reads it, removes it from the address bar and sends it in POST bodies.
  - The email button's action is appended to the fragment as a *preselection*. The server takes identity, request and permitted levels from its own records.
  - Loading a page changes nothing. A decision needs a POST from the confirmation button.
- **Rationale**: Browsers never send fragments to servers. Tokens therefore stay out of web server, proxy and Nextcloud logs and out of `Referer`, and link scanners cannot trigger decisions. Path tokens would be in every access log, which FR-050 rules out.
- **Also**: Token parameters use `#[\SensitiveParameter]`. Responses send `Referrer-Policy: no-referrer`; `X-Robots-Tag: noindex, nofollow` is already the default in `Response`. Bad tokens call `throttle()` under `#[BruteForceProtection]`.
- **Own request**: If the browser is signed in as the requester, a decision link is refused even if it is valid.
- **Requester email never exposes its token elsewhere**: For email requesters the status token is created in the background job and appears only in the email. Holding it therefore proves access to the mailbox. For federated requesters it is returned once in the submission response.
- **Alternatives considered**: Tokens signed with an instance key (no revocation without state anyway). One token per request (rejected by the spec).

## R11. Email address checks and replacements (FR-009, FR-017, FR-034)

- **Decision**: The address counts as confirmed only after an explicit press on the status page ("Confirm", "Open item" or "Replace earlier request"). Merely loading the page does not count, because scanners do that. Deciders see "Email address not confirmed" until then. Typed names are always marked as provided by the requester, and Federated Cloud IDs as not verified.
- **Second request for the same address and item**: Stored as `unconfirmed` and invisible to deciders. The submitter sees the usual "Request sent". The email link offers the mailbox owner the choice to replace. Unconfirmed rows expire like others.
- **Same for the 24-hour wait after a decline**: Email requests are stored as `unconfirmed`, and the status page gives the time from which confirmation is possible. Signed-in requesters are told directly.
- **Federated IDs**: If a request is pending or the wait is running, submission is refused with one generic message: "There is already a request from this ID. Use its status link." The spec requires withdrawal first. It reveals that this ID asked before, but nothing about the item, because missing items behave the same.

## R12. Auto-approve rules (FR-031 to FR-036)

- **Decision**: Load rules on the item and its parent folders in the owner's tree. Apply the first rule whose creator passes `getAuthority()` **on the requested item** and, for groups, is a member along with the requester. Then grant through the same `ShareGrantService` with the creator as decider. Only `view` requests qualify.
- **Domain rules**: The email domain is compared after lower-casing and conversion to ASCII (`idn_to_ascii`), using exact equality on the part after the last `@`. Domain rules apply only to email requesters.
- **Timing for email requesters**: If a domain rule matches in the background job, deciders are not notified yet. The match is stored on the request, and only then does the status page offer "Open item". The status page itself never resolves the item, so its response time reveals nothing. When the mailbox owner presses "Open item", the rules are evaluated again. If it still matches, the share is created and the page navigates to it. If not, deciders are notified then. If enforced passwords are on, the share's password prompt appears; the password is delivered as usual.
- **Declined or revoked people (FR-035) versus 90-day deletion (FR-056)**: Deleting request rows would make the system forget a decline, and a rule would let the person in after 90 days. A small `share_access_standing` table keeps only a keyed hash of the requester, the item, and "declined" or "granted share X / revoked". It is removed with the item.
- **Clearing a block**: Only a later approval by a person clears it. Otherwise someone could request again, withdraw, and make "the most recent request" no longer a declined one.
- **Detecting revocation**: Listen to `ShareDeletedEvent` for the recorded share. Ignore it if the share had expired. A recipient leaving a share fires `ShareDeletedFromSelfEvent` instead and is not a revocation.

## R13. Outbound requests to other servers (FR-042 to FR-045, SC-009)

- **Verified**:
  - `Client::preventLocalAddress()` and `DnsPinMiddleware` block local addresses, also on redirects, and pin DNS results. Both switch off completely with `allow_local_remote_servers` or the per-request `allow_local_address`. DNS pinning can also be disabled.
  - `DnsPinMiddleware` rejects IP literals ("No DNS record found").
  - Delivery of a federated share runs through `Notifications`, `CloudFederationProviderManager`, `OCMDiscoveryService`, `OCMSignatoryManager` and `DiscoveryService`. Each creates its own client, and the target URL comes from the remote server's discovery document.
- **Decision**: Add an outbound policy scope, `NCU\Http\Client\IOutboundPolicyScope::run(OutboundPolicy $policy, callable $callback)`, implemented in `OC\Http\Client`. While active, `Client` and `DnsPinMiddleware`:
  - ignore `allow_local_remote_servers`, `allow_local_address` and `dns_pinning = false`,
  - resolve the host (or parse an IP literal), check **every** resolved address, and pin the connection to it,
  - allow an internal address only if the host name or address is on the policy's list,
  - always refuse loopback, unspecified, link-local and known cloud metadata addresses (including public-range ones such as `168.63.129.16`), this server's own addresses, and its configured host names,
  - repeat the check for each redirect.

  Outside the scope nothing changes. The scope is cleared in `finally` and is not re-entrant.
- **Rationale**: Delivery passes through five classes that take no options for this. A scope covers all of them, including URLs from discovery documents, without changing each signature or the instance-wide switch.
- **Proxy**: With a configured proxy, the proxy resolves names itself, so the checked address might not be the contacted one. Lookups inside the scope connect directly and never use the proxy; on networks without direct egress they fail and fall back to the typed name. Delivery to a listed host is also direct. Delivery to an unlisted host keeps the proxy after the DNS check, because it follows human approval and would otherwise fail on such networks. The remaining risk is a DNS answer changing between our check and the proxy's own.
- **What is looked up**: The picture from `/index.php/avatar/{user}/512`, a public endpoint. The display name comes from the `profileParameters` initial state of the public profile page `/u/{user}`, which respects the remote user's visibility settings. No unauthenticated JSON endpoint for names exists (`/ocs/.../profile/{user}` needs a login). If parsing fails, the typed name is used.
- **Limits**: Two redirects, 5 s per request, 10 s in total, 1 MB for the page and 512 KB for the picture, enforced while streaming, with `Accept-Encoding: identity`. The picture must be PNG, JPEG or WebP, at most 4096 px per side before decoding, and is re-encoded to a 128 px PNG through `OCP\Image`. It is stored in app data.
- **When**: In the background job, so submission time does not depend on the remote server. All failures look the same to the submitter; the reason is logged at debug level only.
- **Do not use `IAvatarManager` for federated requesters**: `RemoteAvatar` contacts the remote server whenever the picture is viewed, using the instance-wide rules.
- **This server's own Federated Cloud IDs**: Rejected in the form with "Sign in instead", without checking whether the account exists.
- **Limitation**: Later messages about the share (for example unsharing) use normal instance rules. Revocation still takes effect locally at once.

## R14. Limits (FR-046, FR-047)

- **Decision**: `#[AnonRateLimit(limit: 20, period: 3600)]` and `#[UserRateLimit(limit: 20, period: 3600)]` on the submission endpoints. The limiter counts per controller method, so there is one public and one signed-in submission method. The per-mailbox (5 per hour) and per-item (50 public requests per day) limits are counted from request rows in the job, since they span many network addresses.
- **Over the mailbox limit**: No email is sent and the response is unchanged.
- **Over the item limit**: The request stays pending and is visible in the sidebar, but nobody is notified.

## R15. Email and notifications

- **Decision**: Use `IMailer` templates with their plain-text escaping, in the recipient's language. Names, messages and remote text are escaped and never linked (`@`, dots and URLs are not auto-linked by us). Pictures are attached inline (`IMessage::attachInline`), never fetched remotely.
- **Confirmation emails** contain the instance name, the reference and the link only (FR-048). The language of a signed-out requester comes from the browser at submission.
- **Notifications** use object type `access_request` and the request ID. The current `Notifier::prepare()` rejects any object type except `share`, so it gets a branch that hands over to a new `AccessRequestNotifier` service. That service throws `AlreadyProcessedException` when the request is no longer pending or the user no longer qualifies. Buttons POST to the decision endpoint.
- **Delivery time**: With system cron every 5 minutes, jobs normally start within the SC-005 target. Instances using AJAX cron will not reliably meet it; the administrator documentation should say so.

## R16. Settings (FR-051, FR-052)

- **Decision**: Keys in `files_sharing`'s `ConfigLexicon`, exposed through an `AccessRequestConfig` service that every route, job and service must use. "Follows share via email" and "follows send shares to other servers" are implemented as *effective* values: own switch (default on) AND the instance setting. This gives the required default and also scenario 8.2 when the instance setting is turned off later.
- **Private server list**: One entry per line: host name, IP address or CIDR range. The server validates it on save. Entries covering loopback, link-local or metadata ranges are rejected, and are refused at connection time as well.
- **Admin page**: New `Settings\Admin` class in the `sharing` section, delegable through `IDelegatedSettings`. It follows the `sharebymail` pattern but saves through a validating endpoint rather than the generic app-config API.

## R17. Activity, audit and telemetry (FR-053 to FR-055)

- **Decision**: One typed `AccessRequestEvent` per state change. Listeners write activity and audit entries.
  - **Audit**: `CriticalActionPerformedEvent` with operation names such as `files_sharing.access_request.approved`. `admin_audit` already logs these, so it needs no change.
  - **Activity**: New provider and setting `access_requests`.
  - **Telemetry**: The `survey_client` app is not in this repository. This feature provides `AccessRequestStatistics` with the five aggregate figures. Reporting them needs a companion change in `survey_client`. Link opens are counted per day in a small counter table, and only while `survey_client` is enabled.
- **Out of repository**: The companion change must be scheduled separately, or SC-002 cannot be measured.

## R18. Frontend

- **Decision**: Vue 3 with `@nextcloud/vue`, no new packages. One new entry, `access-request`, serves the signed-in form, public form, status page and decision page. The sidebar section is part of `SharingTab.vue`, placed outside the branches for `sharingDialogEnabled`, so it appears with both the classic and the unified sharing UI. The admin page has its own entry.
- **Contexts checked** (AGENTS.md asks for this):
  - Public share pages: no request UI. Visitors there already have access through the link.
  - Smart Picker and reference widgets: `ReferenceFileWidget.vue` shows its own "could not be found" text. It stays unchanged; opening the link leads to the request form.

## R19. Testing

- **Decision**: PHPUnit in `apps/files_sharing/tests/AccessRequest/` (services with a real database for concurrency and shares), `tests/lib/Http/Client/` for the outbound policy, Vitest next to components, Behat in `build/integration/sharing_features` and `federation_features`, Playwright in `tests/playwright/e2e/files_sharing/`.
- **Note**: The Behat federation setup runs both servers on `localhost`, which the outbound policy always refuses. Tests of lookup and delivery need two containers with different addresses. Delivery within the existing setup can be covered only with a replaced policy.

## R20. Process

- The specification's departures from the PRD still need product sign-off.
- AGENTS.md recommends a ticket before work of this size, and focused pull requests. The proposed split is in [plan.md](./plan.md#delivery). No ticket was opened, because agents must not do that on their own initiative.

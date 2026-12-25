# Phase 0 Research: Access Requests for Files and Folders

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Findings come from reading the code in this checkout (`36.0.0 dev`). Nothing was run: PHP is not installed in the planning environment. Items marked **Verify** need a check on a live instance during implementation.

## R1. Where the code lives

- **Decision**: Build the feature in `apps/files_sharing`, namespace `OCA\Files_Sharing\AccessRequest`, with small hooks in `apps/files` (internal links) and `lib/private/Http/Client` (trusted destinations).
- **Rationale**: It extends sharing and reuses this app's sidebar, notifier, activity and `ViewOnly` code. Turning off `files_sharing` must also turn this off.
- **Alternatives considered**: A new bundled app (would duplicate wiring and depend on `files_sharing` internals). `apps/sharing` (API for the new unified model, no UI or file logic of its own).

## R2. Which sharing API creates the shares

- **Decision**: `OCP\Share\IManager`.
- **Rationale**: The unified sharing API (`NCU\Sharing`) is unstable and off unless `sharing.unified_api_enable` is set (`SharingManager.php:163`). The spec asks for the ordinary share types.
- **Consequence**: With that experimental flag on, the Sharing tab lists only unified shares, so shares created here would not appear there and FR-034 would not be met. This is a known limitation of the flag, to be raised with maintainers before it becomes a default.

## R3. Resolving a file ID without a user

- **Decision**: `ItemResolver` reads the entry with `OCP\Files\Cache\IFileAccess::getByFileId()`, requires an internal path below `files/`, and finds the owner through `IUserMountCache::getMountsForStorageId()`, accepting only a home mount. It then loads the node from the owner's folder and confirms `IHomeStorage`.
- **Rationale**: This excludes trash and versions (paths outside `files/`), group folders, external storage and received federated shares (not home storages). All of them return the same `null` as a missing ID. The filecache lookup sets up no filesystem.
- **Alternatives considered**: `getMountsForFileId()` first (returns every recipient's mount, expensive for widely shared items).

## R4. Internal link entry point

- **Decision**: `ViewController::showFile()` (`/f/{fileid}`) currently redirects to the Files list, which shows a "could not be found" toast. On `NotFoundException` it will first keep the existing own-trash redirect, then dispatch a new `OCA\Files\Event\InternalLinkNotFoundEvent` on which a listener may set a response. `files_sharing` sets a redirect to the request page. Without a listener, or with the feature off, behaviour is unchanged.
- **Rationale**: `files` must keep working without `files_sharing`. Note that `redirectToFile()` discards the trashbin redirect it computes; it only works today because `index()` checks again.
- **Not covered**: `/apps/files/files/{fileid}` URLs copied from the address bar keep today's behaviour. The spec only covers internal links.

## R5. Login page entry point

- **Decision**: Register an `IAlternativeLoginProvider` that returns one entry, "Don't have an account here? Request access", only when `redirect_url` is an internal link of this instance and an external requester type is available.
- **Rationale**: `LoginController` already renders these, so core needs no change. The provider form (since 34) can return an empty list; the older `registerAlternativeLogin` cannot.
- **Limitation**: Instances whose SSO app redirects before the login page renders never show it. Document in the admin manual.

## R6. Identical answers for missing and hidden items

- **Decision**:
  1. The page is a static shell. Item details come from a second call that returns `{"item": null}` for anything not visible.
  2. Every accepted submission inserts a row, whether or not the item exists. Resolution happens later. Rows that resolve to nothing become *shadow* requests: never delivered, but pending and expiring like any other for the requester.
  3. Slow work (resolving, looking up, notifying) runs after the response or in a job (R7). Details and submission responses also have a minimum duration (250 ms and 750 ms) to cover the remaining query differences.
- **Rationale**: Wording alone is not enough. Sending 50 emails inline, or a five-second federated lookup, would reveal existence or open ports by timing.
- **Shadow rows never become deliverable**: otherwise a request for a future file ID would reach whoever creates that file.
- **Suppressed submissions**: public submissions during the 24-hour wait or over the per-item or per-address limits also create a shadow row, so federated requesters still get a working status link. Suppressed rows count as duplicates for 24 hours only; after that a new request is possible.
- **Alternatives considered**: Not storing requests for missing items (reopening the link would show no pending request, revealing the difference).

## R7. Running work after the response

- **Decision**: One idempotent `RequestProcessor::process(int $requestId)`, started in two ways:
  - A `QueuedJob` is always added on submission, for durability.
  - Where `fastcgi_finish_request()` exists (PHP-FPM, FrankenPHP), a shutdown function closes the session, finishes the response, and processes at once.
  - The row's dispatch state is claimed with a conditional `UPDATE`, so only one runs. An hourly job retries claims older than 10 minutes. The unique `(request_id, uid)` link row makes notifying resumable.
- **Signed-in requests** evaluate rules inline, because the requester is owed immediate access (User Story 5). Gaining access legitimately reveals that the item exists.
- **SC-005 (one minute)**: met with PHP-FPM or FrankenPHP, or with `occ background-job:worker` running. With `mod_php` and five-minute cron, domain-rule emails wait for the next cron run. Document this in the admin manual.
- **Alternatives considered**: Cron only (misses SC-005 by default). Inline (timing leak, slow page).

## R8. Finding deciders and what they may grant

- **Decision**: `DeciderService` has two operations.
  - `getGrant(ResolvedItem, IUser): ?Grant` checks one account now: enabled, not the requester, sharing not disabled for it, and holding Share on the item. It returns the permission mask and whether downloads are allowed. Every authorization goes through it.
  - `findRecipients()` lists candidates in the order owner, direct user shares, then group and team members, walking `getSharesBy(owner, type, node, reshares: true)` from the item to the home root. Each is checked with `getGrant()` until 50 qualify. Groups are read in pages with `IGroup::searchUsers()`.
- **Pitfall: mount roots overstate permissions.** `SharedStorage::getPermissions('')` always adds Delete, and `View` adds Delete or Update + Delete for movable mounts. `NodeResource::getNodePermissions()` inherits this. `getGrant()` must therefore use the received shares' own masks (`SharedMount::getGroupedShares()`) at a mount root. Otherwise a View-and-share recipient could appear able to grant more than they hold.
- **Pitfall: disabled resharing.** `SharedStorage::getPermissions()` keeps the Share bit when `shareapi_allow_resharing` is off; only `isSharable()` checks it. `getGrant()` must reject everyone but the owner in that case.
- **Downloads**: `ViewOnly::canDownloadThroughMount()` per node; any allowing path is enough, as in `ShareAPIController::checkInheritedAttributes()`.
- **Alternatives considered**: `IManager::getAccessList()` (no permissions, no ordering, expands every member).

## R9. Creating or raising the share

- **Decision**: `ShareGranter` runs for a claimed request:
  1. Re-check the grant and cap the level at the decider's permissions.
  2. Dispatch `RestrictInteractionEvent` **for the decider**. `Manager::generalChecks()` does this only for the share's owner and initiator, and both are the owner here, so decider restrictions would otherwise be skipped.
  3. Look for a direct share of this exact item to the same recipient. If found, raise it: add permissions, never remove, leave attributes alone, set the initiator to the owner, `updateShare()`.
  4. Otherwise `createShare()` with `sharedBy = owner`. Set the `download = false` attribute if the decider cannot download.
  5. Check that the returned share has at least the approved permissions.
- **Pitfalls found**:
  - `createShare()` swallows `AlreadySharedException` and returns the **existing** share, possibly with lower permissions. Hence steps 3 and 5.
  - The mail and federated providers throw a plain `Exception` for an existing share, so it must be looked up first.
  - With enforced link passwords, `createShare()` rejects a mail share without a password before the provider can generate one. Generate it with `GenerateSecurePasswordEvent` whenever `shareApiLinkEnforcePassword(checkGroupMembership: false)` is true. The provider then mails it according to its own setting.
  - Mail shares need `setMailSend(true)`. If sending fails, the provider deletes the share and throws, so the request returns to pending.
  - If `sharing.enable_share_mail` is false, no access link would ever be sent. Email requests are then unavailable.
  - A raised mail share sends nothing by itself; resend through `IShareProviderWithNotification::sendMailNotification()`.
  - User shares may wait for acceptance. The requester asked for the item, so call `acceptShare()` for them.
  - A share whose owner is disabled is hidden, so refuse approval with that reason.
- **No session impersonation**: the owner is set on the share, not logged in. Activity attributes the decision to the decider explicitly.

## R10. First decision wins

- **Decision**: Claim with `UPDATE ... SET state = deciding WHERE id = ? AND state = pending`. Create the share outside any transaction, then set `approved`, or return to `pending` with the reason. Requesters see `deciding` as pending. An hourly job releases claims older than 10 minutes; R9 step 3 finds any share a crashed attempt created, so none is duplicated.
- **Rationale**: Federated and mail shares make network calls, which must not hold a database transaction.
- **One pending request per requester and item**: a nullable `active_key` with a unique index, cleared on closing. All supported databases allow several `NULL`s in it.

## R11. Secret links

- **Decision**: 64 random characters from `ISecureRandom`; only the SHA-256 is stored. Decision links are one per decider and request, status links one per request, in separate columns and tables. The secret goes in the **URL fragment** (`/access-requests/decision#<secret>`), and the page sends it in a POST body.
- **Rationale**: Fragments are not sent to the server, so secrets stay out of web server and proxy logs, the `url` field of `nextcloud.log`, and `Referer`. Opening the link never decides anything, even in scanners that run JavaScript, because a decision needs a click. `#[\SensitiveParameter]` keeps secrets out of logged stack traces.
- **Abuse**: `#[BruteForceProtection]` with `throttle()` on unknown secrets, plus `AnonRateLimit`.
- **CSRF**: The decision and status POST routes are `#[NoCSRFRequired]`, since the secret is the authorization and mail apps' browsers often lack cookies. They ignore any session. The public submission form keeps CSRF protection.
- **Alternatives considered**: Secret in the path, as share links do (logged by every web server). Signed stateless links (cannot be revoked per decider).

## R12. Reaching trusted internal servers for access requests only

This answers the dependency the spec left open: **it is possible, with a small core change**.

- **Findings**: `Client` blocks local host names and addresses unless `allow_local_address` or the instance-wide `allow_local_remote_servers` is set. `DnsPinMiddleware` resolves and pins addresses. Share delivery goes through `OCMDiscoveryService`, `CloudFederationProviderManager`, `DiscoveryService` and `Notifications`, none of which accept client options.
- **Decision**: Add `OC\Http\Client\TrustedDestinationScope`, a service with `run(TrustedDestinations $list, bool $strict, callable $fn)`, active only while the callable runs. `Client` and `DnsPinMiddleware` consult it for each request:
  - A local host or address passes only if the host **and** every resolved address match the same entry.
  - Loopback, unspecified and link-local addresses, this server's own interface addresses (`net_get_interfaces()`), and its own host names and the addresses they resolve to are always refused, including IPv4-mapped forms.
  - `strict` ignores `allow_local_remote_servers`. Lookups are strict because anonymous visitors trigger them. Delivery is not strict: a decider approved it, so the instance's normal rule applies in addition to the list.
  - Addresses are pinned even if `dns_pinning` is off. The middleware is therefore always installed and decides per request (`DiscoveryService` builds its client in the constructor, before a scope opens).
- **Discovery cache**: a failed discovery is cached for five minutes. Inside the scope, call `discover($remote, skipCache: true)` first; its in-memory result is reused by the delivery.
- **Limitation**: Later notifications to such a server, for example after the owner revokes the share, run outside the scope and are blocked. Access still ends at once, because the share is gone here, but the recipient may see a stale entry. FR-053 limits the list to lookups and delivery.
- **Alternatives considered**: `allow_local_address` on each call (would need new parameters through four public or shared interfaces). A copy of the delivery code (would drift from OCM changes).

## R13. Federated lookup

- **Decision**: `RemoteProfileFetcher` runs in the processor, never in the submission request.
  - Picture: the public `/index.php/avatar/{user}/512`. Name: the initial state on the public `/index.php/u/{user}` page. If the profile is private or in another format, use the name from the form.
  - One 5-second budget and three redirects for the whole lookup. Redirects are followed manually so each hop is checked again. Hosts given as IP addresses are refused.
  - 1 MB limit through a sink that stops the transfer, with `decode_content` off to avoid decompression bombs.
  - PNG, JPEG, GIF or WebP by content, at most 4096 px per side, re-encoded with `OCP\Image` to a 128 px PNG in app data.
- **Forward proxy**: with `proxy` configured, the proxy resolves names itself and the contacted address cannot be checked. Trusted entries then connect directly; other lookups are skipped and show the placeholder.
- **Verify**: parsing the profile page against supported Nextcloud versions. No public JSON endpoint exists (`getProfileFields` needs a login).

## R14. Emails

- **Decision**: `IMailer` with `IEMailTemplate`, passing user text as the first argument only. The template escapes it when no separate plain text is given; passing the plain-text argument would skip escaping. `InputSanitizer` first removes control and bidirectional characters, and line breaks from names. Set `setAutoSubmitted()`.
- The access email is the existing `sharebymail` message, sent only to the address on the request.
- Buttons are chosen when the email is written. The confirmation page checks again and offers only what is allowed at that moment.

## R15. Notifications

- **Decision**: A separate `AccessRequestNotifier`, object type `access_request`, object ID the request ID. `markProcessed()` on that object dismisses it for everyone. Actions are POST links to the OCS decision route.
- `prepare()` throws `AlreadyProcessedException` once the request closes or the item is no longer available. That also covers trashed items without a delete listener.

## R16. Out-of-office heads-up

- **Decision**: `IAvailabilityCoordinator` tells whether the owner is away. The last modifier comes from the `author` metadata that `files_versions` stores for the current version.
- **Limitation**: Core stores no other "last modified by". Folders, items never edited while versions were enabled, and instances without `files_versions` send no heads-up. Requests still reach all deciders.
- **Alternatives considered**: A new table written on every file change (cost on a hot path for a minor hint).

## R17. Activity, audit log and telemetry

- **Activity**: new provider and setting in `files_sharing`. The provider checks at display time that the viewer is still a decider, and otherwise shows the entry without requester details (FR-026).
- **Audit log**: `CriticalActionPerformedEvent` with operations `files_sharing.access_request.*`, so `admin_audit` needs no change.
- **Telemetry**: aggregates only, in a daily counter table filled only while `survey_client` is enabled, exposed through `StatisticsService`. Sending them needs a small change in the separate `survey_client` repository.

## R18. Admin settings

- **Decision**: An `IDelegatedSettings` form from `files_sharing` in the existing `sharing` section, keys declared in `ConfigLexicon`, saved through a validating controller with `#[AuthorizedAdminSetting]`.
- Requester-type switches are stored as on by default. The effective value also requires the matching share type to be allowed, which gives the defaults in FR-059 and enforces FR-060 together.

## R19. Interpretations of the spec

| Topic | Choice |
|---|---|
| FR-064 against the "item deleted" edge case | For a permanently deleted item, decision links are deleted and the request becomes a shadow. The requester sees it pending until it expires, then it is removed with other closed requests. |
| Trashed item | No state change. It cannot be decided while in the trash, and can be again if restored before expiry. |
| Master switch off | No submissions or decisions. Viewing a status page and withdrawing still work, since they only reduce data and access. |
| Nested visibility choices | The nearest choice wins, including an explicit **Nobody**. A choice made by a previous owner is ignored. |
| Requester regains access another way | Checked when the request is viewed or decided and in the hourly job, not on every share event. |
| Federated requesters and **Edit & share** | Not offered: they have no account here. |
| Withdrawal while a decision is being processed | Refused with "being answered"; the first state change wins. |

## R20. Testing

- **Decision**: PHPUnit for services and controllers (database tests in group `DB`), Behat in `build/integration` for the API and two-server federation, Vitest for components, Playwright for journeys. Security criteria SC-006 to SC-008 get dedicated tests.
- **Limit of the federation Behat setup**: both servers run on `localhost` with `allow_local_remote_servers` on. Lookups always refuse the server's own address, so these tests cover the placeholder and share delivery only. The trusted list and successful lookups need unit tests with a mocked handler and DNS, plus [quickstart scenario 7](./quickstart.md#7-another-nextcloud-story-6) on two hosts.

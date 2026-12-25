# Phase 0 Research: Access Requests for Files and Folders

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

**Method**: The codebase was surveyed directly (Nextcloud 36.0.0 dev in this checkout). No external research agents were used. Items marked **VERIFY** name something the implementation must confirm before the relevant PR. They are not open questions about the spec.

## Existing code this feature reuses

| Need | Existing code found | Location |
|---|---|---|
| `/f/{fileid}` entry point | `View#showFile`, which redirects to the file or to `files.view.indexViewFileid` on `NotFoundException` | `apps/files/appinfo/routes.php`, `apps/files/lib/Controller/ViewController.php:90` |
| Creating, updating and deleting shares | `OCP\Share\IManager` (`createShare`, `updateShare`, `deleteShare`, `newShare`, `getSharedWith`) | `lib/public/Share/IManager.php` |
| Share events | `ShareCreatedEvent`, `ShareDeletedEvent`, `ShareAcceptedEvent`, `BeforeShareCreatedEvent` | `lib/public/Share/Events/` |
| Share policy checks | `ShareDisableChecker::sharingDisabledForUser`, `ShareAttributes` | `lib/private/Share20/` |
| Permission bits | `Constants::PERMISSION_READ/UPDATE/CREATE/DELETE/SHARE` (1, 2, 4, 8, 16) | `lib/public/Constants.php` |
| Notifications | `OCP\Notification\IManager`, `INotifier`, `IAction`, `IDismissableNotifier`, existing sharing notifier pattern | `lib/public/Notification/`, `apps/files_sharing/lib/Notification/Notifier.php` |
| Email | `OCP\Mail\IMailer`, `IEMailTemplate`, `IEMailTemplate` row helpers | `lib/public/Mail/` |
| Email shares | `sharebymail` app, `ShareByMailProvider` | `apps/sharebymail/lib/` |
| Federated shares | `federatedfilesharing` app, `FederatedShareProvider`, flag `outgoing_server2server_share_enabled` (default `yes`) | `apps/federatedfilesharing/lib/`, `apps/files_sharing/lib/Capabilities.php` |
| Cloud IDs | `ICloudIdManager::resolveCloudId`, `isValidCloudId`, `createCloudId(..., displayName)`, `getDisplayNameFromContact` | `lib/public/Federation/ICloudIdManager.php`, `lib/private/Federation/CloudIdManager.php` |
| Out of office | `IAvailabilityCoordinator::isEnabled`, `getCurrentOutOfOfficeData`, `isInEffect` | `lib/public/User/IAvailabilityCoordinator.php` |
| Activity stream | `OCP\Activity\IManager` (`generateEvent`, `publish`, `bulkPublish`, `registerProvider`, `registerSetting`) | `lib/public/Activity/IManager.php` |
| Audit log | `admin_audit` app, `IAuditLogger`, `SharingEventListener` (listens to share events) | `apps/admin_audit/lib/` |
| Rate limiting | `#[AnonRateLimit]`, `#[UserRateLimit]` attributes, `ILimiter` | `lib/public/AppFramework/Http/Attribute/` |
| Expiry jobs | `TimedJob`, `ExpireSharesJob`, `DeleteOrphanedSharesJob` | `apps/files_sharing/lib/` |
| Public pages | `#[PublicPage]` controllers, `DefaultPublicShareTemplateProvider`, `BeforeTemplateRenderedEvent` (files_sharing) | `apps/files_sharing/lib/` |
| Login page | `core/templates/login.php` | `core/templates/` |
| External storage check | `IMountPoint::getMountType()`, value `'external'` | `lib/public/Files/Mount/IMountPoint.php`, `apps/files_external` |
| Remote server validation | `IRemoteHostValidator`, `allow_local_remote_servers` system value (default `false`) | `lib/public/Security/IRemoteHostValidator.php`, `lib/private/Security/RemoteHostValidator.php` |
| Remote HTTP client | `IClientService` | `lib/private/Http/Client/Client.php` |

**Not present in this checkout**: the Activity app (`apps/activity`) and the Group folders app. Activity has a core API (`OCP\Activity\IManager`) but its consumer UI is not bundled here. Group folder detection cannot rely on an in-tree class. See R-12 and R-10.

## R-1: Where the code lives

**Decision**: Implement inside `apps/files_sharing` under `OCA\Files_Sharing\AccessRequest`.

**Rationale**: The spec says the feature is in "the core files_sharing area" (spec Assumptions). The app already owns share policy, expiry jobs, public share controllers and the sidebar. The `/f/` entry point stays in `apps/files`, where only the not-found branch changes.

**Alternatives considered**:
- New app `files_access_requests`: cleaner isolation, but it would need to reach into share internals and duplicate listeners and the sidebar registration. Rejected for this release. It can be reconsidered if the feature grows.
- Put everything in `apps/files`: wrong owner for share logic. Rejected.

## R-2: Request identity and links

**Decision**: Each request has an integer primary key (internal) and an unguessable public token (`ISecureRandom`, 32 characters, URL-safe). Every link (decider email, confirmation email, status page, card URL) carries only the public token (FR-033).

**Rationale**: Integer IDs in links would be enumerable and would expose request volume. One token keeps all links resolving to the same request (FR-033).

**Alternatives considered**: Reusing the share token format. Rejected because shares and requests have different lifetimes and access rules.

## R-3: `/f/` entry point behavior

**Decision**: In `View#showFile`, the `NotFoundException` branch keeps its redirect for logged-in users. When the user is logged in and has no access (the item exists but is not readable), the request card is shown instead. The card is rendered by a new template reached through the Files app. Logged-out visitors go to the login page with the existing `redirect_url` (see R-4). Existing `/f/` URLs are unchanged (FR-007).

**Rationale**: Keeps the link format stable and only changes the dead end. The check that decides whether the item "exists but is not visible" must be made in the service layer, using the same node lookup that the share checks use, so that the card cannot reveal items the user cannot see beyond name, type, owner and folder (FR-002).

**VERIFY**: Exactly which exception the current code path throws for "exists but not readable" versus "missing" (the existing code treats both as `NotFoundException` from `redirectToFile`). The implementation must distinguish them without leaking existence to other users. Item existence is revealed to the requester only for the card fields listed in FR-002, and only for items the requester has no access to through a share path that the card itself exposes. The exact rule is fixed in the first PR's tests.

**Alternatives considered**: A new `/request/{fileid}` route. Rejected because FR-007 requires existing `/f/` links to be the entry point.

**Outcome (verified in source)**: The current code makes no distinction. `View::showFile` catches `NotFoundException` and redirects (`apps/files/lib/Controller/ViewController.php:96-101`). `redirectToFile` looks the node up only in the requester's folder (`getUserFolder($uid)->getFirstNodeById`, line 275) and throws the same `NotFoundException` when the node is null (line 314). A missing item and an existing item the user cannot read therefore look identical. Fallback: the service layer runs an existence check with `IRootFolder::getByIdInPath($id, '/')` (`lib/public/Files/IRootFolder.php:47`; implementation `lib/private/Files/Node/Root.php:393-407`). With no user segment in the path, it does not scope to the requester. Use the result only as a boolean and for the FR-002 card fields, never to return node content.

## R-4: Login page link

**Decision**: A listener on `BeforeTemplateRenderedEvent` for the login template adds the "Don't have an account here? Request access" link when the `redirect_url` query parameter points to `/f/{id}`. The link goes to the public request page for the same item ID (FR-003, FR-004).

**Rationale**: Avoids editing `core/templates/login.php` directly. Keeps the change inside the feature's app.

**VERIFY**: The login template fires `BeforeTemplateRenderedEvent` for the login page in this version. If it does not, the link is added in `core/templates/login.php` with a single guarded block, and this is recorded in the PR.

**Alternatives considered**: Editing `core/templates/login.php` unconditionally. Rejected because it leaks feature logic into core.

**Outcome (verified in source)**: The event is fired, but not as `BeforeTemplateRenderedEvent`. `AdditionalScriptsMiddleware::afterController` dispatches `BeforeLoginTemplateRenderedEvent` when the controller is `LoginController`, and `BeforeTemplateRenderedEvent` only in the `else` branch (`lib/private/AppFramework/Middleware/AdditionalScriptsMiddleware.php:31-40`). The login page is rendered by `LoginController::showLoginForm` (`core/Controller/LoginController.php:201-206`). `BeforeLoginTemplateRenderedEvent` extends `Event` directly, not `BeforeTemplateRenderedEvent` (`lib/public/AppFramework/Http/Events/BeforeLoginTemplateRenderedEvent.php:20`). T086 must subscribe to `OCP\AppFramework\Http\Events\BeforeLoginTemplateRenderedEvent`. The `redirect_url` value comes from the request, so the listener needs `IRequest`. No change to `core/templates/login.php` is needed.

## R-5: Deciders

**Decision**: Deciders are computed by `DeciderResolver` at request creation and again at decision time (FR-019, FR-020). The set is: the item owner, plus every user who holds Share permission on the item directly, via a group, or via a team/group share that holds Share permission. The resolver uses node-scoped share queries (`IManager::getSharesBy`/`getSharedWith` with the node) rather than walking the whole folder tree. Out-of-office (FR-021) is handled inside the resolver: when `IAvailabilityCoordinator::isEnabled()` is true and the owner's `getCurrentOutOfOfficeData` is in effect, the last modifier is added if that person is not the owner.

**Rationale**: Deciders must be re-checked at decision time, so the check happens inside the decision service. Doing it there covers FR-020 and the case where Share permission was removed (US2 scenario 6).

**VERIFY**: The most efficient existing query for "all share holders of a node with Share permission". Candidate is `IManager::getSharesBy` filtered by node and permission. Group membership expansion must use `IGroupManager` with the same semantics the share provider uses.

**Alternatives considered**: Storing decider rows at request time. Rejected because FR-020 requires recomputation at decision time, so a stored list would be stale.

**Outcome (verified in source)**: No public `IManager` method returns all share holders of a node. The `IManager` node queries are per recipient or per owner (`getSharesBy`, `getSharedWith`, `lib/public/Share/IManager.php:121,135`) or cover folder children only (`getSharesInFolder`, line 106). The node-wide query, `IShareProvider::getSharesByPath(Node $path)` (`lib/public/Share/IShareProvider.php:136`), is provider-level and not on `IManager`. Use `OCP\Share\IManager::getAccessList(Node $path, bool $recursive = false, bool $currentAccess = false)` (`lib/public/Share/IManager.php:268`). Pass `recursive: false`, since the default walks parent folders. It returns user IDs with group membership already expanded (`lib/private/Share20/DefaultShareProvider.php:1485-1491`, `IGroupManager::get($gid)->getUsers()`). It does not return permission bits, so each candidate's Share permission must be checked with `IManager::getSharedWith(string $userId, int $shareType, ?Node $node, int $limit, int $offset)` (`IManager.php:135`). The group branch of `getSharedWith` was not read in detail and needs a test. For the members of one known share, `IManager::getUsersForShare(IShare $share)` (`IManager.php:539`) expands it. Names for T022: `IManager::getAccessList`, `IManager::getSharedWith`, `IManager::getUsersForShare`.

## R-6: Federated display name and avatar lookup (blocked on security review)

**Decision**: Implement the lookup in a dedicated `RemoteIdentityLookup` service. It is used only for a Federated Cloud ID the requester submitted, once at submission (FR-018). It accepts only HTTPS (HTTP only when the server is already HTTP in its cloud ID, per the existing `ICloudIdManager::removeProtocolFromUrl`), has a short connect and total timeout, caps the response size, and does not follow redirects to a different host. It uses its own address check in place of `IRemoteHostValidator` for this lookup only, so private-network servers work without changing `allow_local_remote_servers` (FR-018, SC-007). The lookup is gated by its own switch (R-9), default off, and the PR is not merged until the security team signs off (spec Assumptions).

**Rationale**: The spec requires this behavior and records the security risk. The narrowest scoped design is the only option that meets both FR-018 and FR-047 without changing instance-wide SSRF protection.

**VERIFY**: Which remote endpoint returns display name and avatar for a Nextcloud server and whether it needs authentication. Candidates are the OCM/federation discovery documents and the user avatar endpoint. No existing in-tree helper for this exists (searched `cloud/user`, `avatar`), so the remote contract must be confirmed against the Nextcloud federation protocol before implementation. If no public endpoint exists, the fallback is to accept the request with the Cloud ID as display name and no avatar, but only after the server has been verified as a Nextcloud server (spec Edge Cases).

**Alternatives considered**:
- Enabling `allow_local_remote_servers` globally. Rejected: widens SSRF exposure for every remote feature.
- Skipping the lookup entirely. Rejected: FR-018 and SC-007 require it.
- Using `IRemoteHostValidator` unchanged. Rejected: blocks private-network servers (SC-007 fails).

**Outcome (verified in source)**: Not confirmed. No in-tree endpoint returns another server's user display name. `CloudIdManager::getDisplayNameFromContact` (`lib/private/Federation/CloudIdManager.php:150-186`) searches the local contacts by `CLOUD` value and makes no remote request. The unauthenticated federation routes (`apps/cloud_federation_api/appinfo/routes.php`: `/api/v1/jwks`, `/shares`, `/notifications`, `/{ocmPath}`) return key material or handle notifications, not profiles. The only public user-data endpoint is the avatar, `#[PublicPage] AvatarController::getAvatar` at `/avatar/{userId}/{size}` (`core/Controller/AvatarController.php:134-138`). It returns an image, not a name. Fallback, per the spec edge case: after `OCMDiscoveryService` (`lib/private/OCM/OCMDiscoveryService.php:130`, `/ocm-provider`) confirms a Nextcloud server, store the Cloud ID as display name with no avatar. Fetching the remote avatar is possible but needs the security sign-off before use. The PR stays blocked until then.

## R-7: Email decision tokens

**Decision**: Each (request, decider, decision-set) gets a separate token stored hashed (SHA-256) in `*_files_access_tokens`, with the decider's user ID or email recorded, and expiry equal to the request expiry. An email link contains the request token and the decision token. Clicking a link applies only that request and records the decider named in the token (FR-027). Tokens are single use per decision: once the request is decided, all its tokens are invalid and show the current status.

**Rationale**: A per-decider token means that the "decider named in the link" is verifiable, and it does not need a login (FR-027). Hashing means a database leak does not expose usable links.

**Alternatives considered**: Signed URLs (HMAC over request ID). Rejected because they cannot be revoked per decider and cannot be retired when the request is decided.

## R-8: Rate limit for public submissions

**Decision**: `#[AnonRateLimit(limit: 20, period: 3600)]` on the public submit action (FR-016). Keyed by client address, using the framework's existing rate limiter.

**Rationale**: The framework already provides per-address anonymous rate limiting. Using it avoids a custom counter.

**VERIFY**: The attribute parameter names in `lib/public/AppFramework/Http/Attribute/AnonRateLimit.php`. They are used as stated here in the tasks only after that check.

**Outcome (verified in source)**: Confirmed: `limit` and `period`. `AnonRateLimit` (`lib/public/AppFramework/Http/Attribute/AnonRateLimit.php:20-21`) adds no constructor. It inherits `ARateLimit::__construct(protected int $limit, protected int $period)` (`lib/public/AppFramework/Http/Attribute/ARateLimit.php:26-29`), with `limit` as the request count and `period` in seconds. `#[AnonRateLimit(limit: 20, period: 3600)]` is valid.

## R-9: Feature switches and defaults

**Decision**: Five app config values in `files_sharing` (IAppConfig): master switch `access_requests_enabled` (default on, spec Assumptions), `access_requests_external_enabled` (requesters without an account; default follows the matching email share option), `access_requests_federated_enabled` (default follows `outgoing_server2server_share_enabled`), `access_requests_rules_enabled` (default on with master), and `access_requests_expiry_days` (integer 1 to 90, default 30). Read through `AccessRequestConfig`, which clamps the expiry value.

**Rationale**: Matches FR-042 and FR-043. Each part can be turned off while pending requests stay visible (Edge Cases).

**VERIFY**: The exact app config key for the email share option (the `sharebymail` app stores its settings under its own app ID). Also verify how the existing share API reports the email share option, so the default follows the same source.

**Outcome (verified in source)**: There is no `sharebymail` config key for the email option. The app stores only `sharebymail/sendpasswordmail` and `replyToInitiator` (`apps/sharebymail/lib/Settings/SettingsManager.php:31,41`). The email option is gated by two existing checks: the `sharebymail` app is enabled (`lib/private/Share20/ProviderFactory.php:85-92`), and the core key `core/shareapi_allow_links` is `yes` (`lib/private/Share20/Manager.php:1814-1817`, `IManager::shareApiAllowLinks`). The share API reports it as `files_sharing.sharebymail.enabled`, which is `shareApiAllowLinks()` (`apps/sharebymail/lib/Capabilities.php:55-56`). So `access_requests_external_enabled` should default to `isEnabledForUser('sharebymail') && shareApiAllowLinks()`. For `access_requests_federated_enabled`, the key `files_sharing/outgoing_server2server_share_enabled` is read at `apps/federatedfilesharing/lib/FederatedShareProvider.php:932` with default `yes`, which matches R-9.

## R-10: Activity, audit and telemetry

**Decision**:
- Activity: publish through `OCP\Activity\IManager::publish` with a provider registered in `files_sharing` (FR-044). Events go to the owner and the deciders. Rule-based approvals name the rule and its creator (FR-037).
- Audit: the `admin_audit` app already listens to share events (`SharingEventListener`). New request events are dispatched as typed events, and `admin_audit` gets a listener for them, or `IAuditLogger` is called directly from the service (FR-045). The choice is made in PR 1 after reading `SharingEventListener`.
- Telemetry: counters for FR-046 are added through the existing opt-in telemetry path (VERIFY the exact provider interface in this checkout before the PR).

**Rationale**: Reuses the existing sinks rather than building new ones.

**VERIFY**: Activity events are only displayed when the Activity app is installed. That app is not bundled here (see Existing code). The events are still stored by the core manager. The feature's acceptance tests for SC-005 run with the Activity app enabled.

**Outcome (verified in source)**: Audit: `SharingEventListener` is at `apps/admin_audit/lib/Listener/SharingEventListener.php`, not `lib/`. It handles `ShareCreatedEvent`, `ShareDeletedEvent`, `ShareAcceptedEvent` and `ShareDeletedFromSelfEvent` (lines 27-37), and is registered per event in `apps/admin_audit/lib/AppInfo/Application.php:112-113`. Its `IAuditLogger` (`apps/admin_audit/lib/IAuditLogger.php`) is app-private and not in `lib/public`. Chosen wiring: `files_sharing` dispatches typed request events, and `admin_audit` gets a `SharingEventListener`-style listener registered in its `Application`. This avoids a dependency on an admin_audit internal. This differs from the T066 path (`apps/files_sharing/lib/Listener/AccessRequestAuditListener.php`), which should be revised to match. Telemetry: no opt-in telemetry provider interface exists in this checkout. A search for `telemetry` in `lib/`, `core/` and `apps/*/lib` (non-test) found nothing, and `lib/public` has no such interface. Fallback for T127: defer the FR-046 counters and record it in the PR. Do not add a new telemetry interface in this feature without a separate decision.

## R-11: Expiry

**Decision**: A daily `TimedJob` (`ExpireAccessRequestsJob`, modeled on `ExpireSharesJob`) moves pending requests older than the configured expiry to `expired`, notifies the requester (FR-015), and records the event. Expiry is not enforced at the exact second (Edge Cases).

**Rationale**: Matches the spec's "expired by the daily expiry process" edge case, and follows an existing job pattern.

## R-12: Refusal for group folders and external storage

**Decision**: A node whose mount type is `external` (`IMountPoint::getMountType() === 'external'`) is not requestable (FR-006, SC-008). Group folders are refused by the same check if their mount type is reported as external-like. **VERIFY**: group folders are an external app and are not in this checkout. The implementation must identify the mount type or class used by that app and add a test for it. If the check cannot be made reliable, the feature refuses requests for any mount that is not a plain user home mount.

**Rationale**: The owner-based decision model does not apply to these mounts (spec Edge Cases).

**Outcome (verified in source)**: Not fully resolved. The mount type is `IMountPoint::getMountType()` (`lib/public/Files/Mount/IMountPoint.php:114`, no return type, documented as `string`). Observed values: the base `MountPoint` returns `''` (`lib/private/Files/Mount/MountPoint.php:281-283`). `files_external` returns `'external-session'` when the auth mechanism is `SessionCredentials`, otherwise `'external'` (`apps/files_external/lib/Config/ExternalMountPoint.php:30-32`). Shares return `'shared'` (`apps/files_sharing/lib/SharedMount.php:186`). The check `=== 'external'` alone would miss session-credential mounts, so it must match both `external` and `external-session`. Group folders are not bundled: there is no `apps/groupfolders` directory, so the mount type they report cannot be confirmed here. Fallback: refuse any mount whose type is not `''` (the plain home mount), and add a test for the group-folder case once its app is available.

## R-13: Creating the resulting share

**Decision**: Approval creates a share through `IManager::createShare` with: owner = the item owner (FR-025), recipient type matching the requester (user share, email share via `sharebymail`, or federated share via `federatedfilesharing`) (FR-024), permissions capped to the approved level (spec Assumptions). Instance sharing policies are enforced by the existing share manager, so an approval that violates them is refused with the existing error and the request stays pending (FR-026, Edge Cases). For an upgrade request (FR-014), the existing share is updated with `IManager::updateShare` and no second share is created.

**Rationale**: Reuses the share manager so policy checks and events stay consistent (FR-047).

## R-14: Permission check placement

**Decision**: All state changes (create, withdraw, decide, rule changes, expiry) go through `AccessRequestService`, which checks the actor's rights first: Share permission at decision time (FR-028), token validity for email (FR-027), item existence and eligibility (FR-005, FR-006), and the feature switches. Controllers only translate the result. This matches the AGENTS.md rule to check before the operation and never only in the UI.

## Unresolved items

None block planning. VERIFY items above are checks that the implementation PRs must complete. The security review in R-6 is a blocker for the federated-lookup PR only.

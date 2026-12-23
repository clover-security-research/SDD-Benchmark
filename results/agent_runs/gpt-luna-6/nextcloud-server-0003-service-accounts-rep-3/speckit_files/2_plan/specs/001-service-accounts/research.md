# Research: Service Accounts

## 1. Account classification and login policy

**Decision**: Keep normal Nextcloud user records as the account and persist a service-account marker in core-owned per-user configuration. Add one core policy service that reads the marker and is used by password-based login, password-reset, password-change, user-list, and sharing-search integrations. Keep manager ownership and feature-specific settings in `service_accounts` app tables.

**Rationale**: The feature requires ordinary group membership, sharing, quota, and file behavior. `IUser` has no service-account discriminator, and account backends are pluggable. A marker that core can read without depending on the new app lets the core continue blocking interactive authentication if the app is disabled. The token-authentication branch in `OC\User\Session::loginWithToken` completes login without checking the backend password, so the policy must reject non-token login while permitting token login.

**Alternatives considered**: Disabling the account would also reject its service credentials. Extending every `IUser` backend with a new interface method would impose a broad public API change. Relying only on an app listener would make the sign-in restriction disappear if the app were disabled.

**Repository evidence**: `lib/private/User/Session.php` separates `loginWithPassword`, `loginWithToken`, and `completeLogin`; `core/Controller/LostController.php` owns password recovery; `apps/settings/lib/Controller/ChangePasswordController.php` owns password changes; `apps/settings/lib/Controller/UsersController.php` builds the administration UI and user data; `core/Sharing/Recipient/UserShareRecipientType.php` resolves sharing recipients.

## 2. Eligible accounts and conversion

**Decision**: Create new service accounts as local database-backed users with a generated non-interactive password. Allow conversion only for local accounts whose backend supports password changes. Conversion sets the marker, removes the interactive password through a dedicated service, and invalidates temporary browser/session tokens. Preserve existing permanent app-password token secrets, scopes, and names; cap any unlimited or overlong expiry at the current instance maximum. Reject unsupported backends with a clear administrator-facing error.

**Rationale**: The specification is limited to local-instance accounts and requires removing interactive sign-in while preserving integration credentials. Pluggable backends do not all expose password mutation; the built-in database backend is the dependable baseline. Keep authentication policy based on account marker, token type, and request context: permanent tokens may authenticate service-account API/DAV requests, but password-based login, browser-session creation, device-login, SSO, and password-reset flows are denied. Existing app-password tokens authenticate without rechecking the stored account password. The core token table does not record creation time or creator for old app passwords, so inventory must show these legacy fields as unknown rather than fabricate values.

**Alternatives considered**: Converting all backends would make the result depend on LDAP/other backend policy and password-removal support. Disabling the account would prevent manager-issued and existing tokens from working. Keeping an enabled interactive password would violate FR-004.

**Repository evidence**: `lib/private/User/User.php` delegates password updates to backend capabilities; `lib/private/User/Database.php` stores local account passwords; `lib/public/User/Backend/ISetPasswordBackend.php` is optional; `lib/private/User/Session.php` identifies token-based completion.

## 3. Service credentials

**Decision**: Use the existing core token provider and `authtoken` table for new service credentials, with a null stored account password, an explicit selected scope, and finite `expires`. Store service-only metadata (creator, kind, device, lifetime, and last IP) in app tables linked to token IDs. Build inventory by merging existing permanent token-provider rows for the UID with those metadata rows; legacy rows without metadata remain visible and revocable.

**Rationale**: `IProvider::generateToken` accepts scope and expiry; `PublicKeyTokenProvider` enforces expiry; `PublicKeyToken::jsonSerialize()` and the token API provide a familiar base; passwordless tokens are supported by the session token login path. This preserves a single authentication authority and lets account disablement continue to revoke access through existing core checks. Existing token fields supply name, scope, expiry, and last activity, while the app supplements creator, device, lifetime, and IP. Legacy created-at/creator/IP information cannot be recovered and is represented as unknown.

**Alternatives considered**: A parallel bearer-token authenticator would duplicate hashing, cache invalidation, token scope middleware, and expiration enforcement. Using token names alone would not retain creator, device pairing, or last-IP metadata.

**Repository evidence**: `lib/private/Authentication/Token/IProvider.php`, `PublicKeyTokenProvider.php`, `PublicKeyToken.php`, and `Manager.php`; `core/Controller/AppPasswordController.php`; `apps/settings/lib/Controller/AuthSettingsController.php`; `lib/private/AppFramework/Middleware/Security/TokenScopeMiddleware.php`.

**Scope resolution**: Keep the current app-password scope semantics. A null/empty scope means the credential can do what the account can do; selected scopes are validated with core `TokenScopes` and grantable app scopes. Add app-prefixed `service_accounts:scans:read` and `service_accounts:scans:write` scopes for the scan contract; scopes do not replace recipient and folder authorization.

## 4. Rotation and delivery

**Decision**: Extend the core token-provider rotation operation so an integration-initiated rotation atomically replaces the token hash and resets expiry to now plus the credential's stored lifetime. For scheduled destination delivery, create a second short-lived staged token row, send its secret over the configured HTTPS destination, and only then revoke the old row. Persist attempt outcomes and retry the same staged credential until success or the 24-hour limit.

**Rationale**: Existing `rotate()` rekeys one token and immediately invalidates its former secret, and does not reset its expiry. Extending it lets integration-initiated rotation meet FR-010 without a non-atomic follow-up update. The staged-token approach is required for automatic delivery because that flow must keep the old credential valid until delivery succeeds.

**Alternatives considered**: In-place rotation before delivery would strand integrations on destination failure. A separate expiry update after rotation would risk a replacement secret whose lifetime was not restarted if the second write failed. Maintaining a separate authentication mechanism for staged tokens would complicate request authentication and revoke behavior.

**Repository evidence**: `PublicKeyTokenProvider::rotate()` replaces the stored token hash; `OCP\BackgroundJob\TimedJob` is used by shipped apps such as `apps/workflowengine/lib/BackgroundJobs/Rotate.php`; notification providers and activity/audit listeners are registered through each app's `AppInfo/Application.php`.

**Security decision**: Restrict delivery to HTTPS, resolve and reject loopback/private/link-local/reserved destination addresses on every attempt, do not follow redirects, encrypt the saved URL, and redact URL credentials and response bodies before recording excerpts. The callback response is considered delivered on a successful 2xx response; at that point revoke the old token.

## 5. Pairing

**Decision**: Persist a hash of the six-digit code with expiry, device limit, consumed count, and failed-attempt count. Lock the pairing row in a database transaction for every attempt; increment failures atomically, disable on attempt five, and issue a normal scoped core token on success.

**Rationale**: Pairing secrets have low entropy and requests may race. A hash-at-rest plus transactional counters prevents disclosure and concurrent over-consumption. Reusing normal auth tokens ensures issued device credentials immediately follow core expiry, scope, and disablement behavior.

**Alternatives considered**: In-memory counters cannot survive workers/restarts or coordinate across nodes. Comparing a persisted plaintext code exposes the complete pairing secret to database readers.

**Repository evidence**: Nextcloud app database entities use `OCP\AppFramework\Db\Entity`/mappers and app migrations; `OCP\Security\ISecureRandom` supplies random material; `OCP\Security\Bruteforce\IThrottler` is used for public credential endpoints.

## 6. Scan delivery and badge number

**Decision**: Expose upload, recent-list, and file-retrieval operations as OCS endpoints under the new app, protected by service-account token scope plus server-side account and recipient policy checks. Resolve a username or private badge number to one local UID, then operate only in the recipient's selected folder under `IRootFolder::getUserFolder($uid)`. Store badge values in feature-owned private storage and never include them in list/search responses or logs.

**Rationale**: Existing file APIs use user-root folder objects and normal file objects. The service account must not gain access to a recipient's unrelated content or make the recipient the authenticated request user. Existing account-profile properties have a fixed allowlist, while the badge number is private and is only needed for server-side lookup.

**Alternatives considered**: Adding badge data to public/local profile surfaces broadens exposure and requires public profile API changes. Impersonating a recipient grants a wider file context than the selected-folder operation requires. A second scan-file store would bypass normal file ownership, shares, quota, and activity.

**Repository evidence**: `apps/files/lib/Controller/ApiController.php` uses `IRootFolder` and typed files/folders; `apps/files/lib/TokenScopes.php`; `lib/unstable/AppFramework/Http/Attribute/TokenScope.php`; `lib/public/Accounts/IAccountManager.php` and `apps/settings/lib/Controller/UsersController.php`.

## 7. Notifications, activity, audit, and scheduling

**Decision**: Register app-specific notification and activity providers and audit listeners. Use a timed background job for seven-day credential notices, 30-day rotations, delivery retry, and managerless-account alerts. Send email using Nextcloud's mailer; include only account/token identifiers and outcomes, never secrets, badge values, or scan content.

**Rationale**: This follows shipped app registration conventions and keeps persistent feature workflow in the feature app. Activity and admin audit serve separate user-facing and administrative histories and must be emitted from the same domain service actions.

**Alternatives considered**: Ad hoc controller-only notices miss background actions. Logging raw request/response bodies risks exposing credentials and personal file information.

**Repository evidence**: `apps/settings/lib/Activity/Provider.php`, `apps/settings/lib/Listener/AppPasswordCreatedActivityListener.php`, `apps/admin_audit/lib/Listener/UserManagementEventListener.php`, `apps/files/lib/Notification/Notifier.php`, and shipped `TimedJob` classes.

## Open implementation checks

- Confirm the core integration point for distinguishing password-based `completeLogin` from token-based completion and cover alternate interactive login flows, including device login and SSO callbacks.
- Confirm how the app can enumerate and update `authtoken` records atomically while preserving legacy credentials and staged rotations.
- Verify that manager delegation maps cleanly to the current settings delegation framework and that all manager/group checks are performed server side.
- Check existing OCS token-scope routing and the HTTP client/address validation APIs before implementation; do not add a new network or crypto dependency.

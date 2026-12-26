# Phase 0 Research: Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Nobody was available for clarification. Every open point below was decided from the specification and from the code in this checkout. Items marked **Verify** rest on an assumption about code that was not read in full and must be confirmed by the first task that touches them.

The Technical Context had no item left as NEEDS CLARIFICATION after this research.

---

## R1. Where the feature lives

- **Decision**: A new shipped app `apps/service_accounts` (namespace `OCA\ServiceAccounts`) holds all management, pairing, delivery and Scan to me logic. A small set of changes in `lib/` holds what must stay true when the app is disabled: the account-type marker, refusal of interactive sign-in and of passwords, and token expiry.
- **Rationale**: The spec's edge case "the `service_accounts` component is disabled or removed: service accounts still cannot sign in interactively and token expiry is still enforced" requires the marker and the refusals to be in core. Everything else follows the repository pattern of one app per concern (`webhook_listeners`, `oauth2`).
- **Alternatives considered**: Everything in core (rejected: large, cannot be switched off as a component, against the app structure). Everything in the app with core asking through events (rejected: sign-in refusal would disappear with the app).

## R2. How an account is marked as a service account

- **Decision**: User config in app `core`: `service_account` (bool) and `service_account_description` (string), read and written only through a new private class `OC\User\ServiceAccounts`. The marker is set once at creation or conversion and no code path unsets it.
- **Rationale**: Core already keeps account state in user config `core` (`enabled` in `OC\User\User::setEnabled`). The values are cached per user, removed with the account, and searchable (`IUserConfig::searchUsersByValueBool`) for listing and for the Accounts filter. The description sits beside the marker because sharing search (`OC\Collaboration\Collaborators\UserPlugin`, core) and the Accounts list (`provisioning_api`, always enabled) must show it without depending on the app.
- **Alternatives considered**: A column on `oc_users` (rejected: schema change in the user backend for a flag that core reads through `IUser`). A core table (rejected: more schema for two values). App table as the only source (rejected: R1).
- **Verify**: no route lets a user write `core` user config (`provisioning_api` `PreferencesController` gates writes through `BeforePreferenceSetEvent`; confirm `core` keys are refused).

## R3. Refusing interactive sign-in (FR-009, FR-010)

Findings in `lib/private/User/Session.php` and `lib/private/Authentication/Login/`:

- The login page accepts an app password in the password field (`loginWithCredentials` → `validateToken` → `loginWithToken`) and then creates a browser session. A service token would therefore open an interactive session unless core refuses it.
- `logClientIn` (basic auth) and `tryTokenLogin` (bearer) are the non-interactive routes and must keep working with service tokens.

**Decision**: refuse at these points, each one returning the same result as for an unknown account (no distinct message, same failed-login handling):

| Route | Change |
|---|---|
| Login page (`Chain`, `UidLoginCommand`) | `OC\User\Manager::checkPasswordNoLogging` returns `false` for service accounts (they have no password), before any backend is asked; the chain then takes the ordinary failed-login path. |
| App password typed into the login page | `Session::createSessionToken` and `Session::login` refuse service accounts, so no session token (`TEMPORARY_TOKEN`) can ever exist for one. |
| Remembered login | `Session::loginWithCookie` returns `false`. |
| Passwordless sign-in | `WebAuthnController::startAuthentication` / `WebAuthnChain` treat the account as having no registered device. |
| Password reset | `LostController::findUserByIdOrMail` treats the account as not found (same silent success as unknown accounts). |
| Client login flows v1/v2, OAuth2 | They need a browser session, which cannot exist. Defence in depth: `ClientFlowLoginController` and `LoginFlowV2Service` refuse to mint an app password for a service account. |
| Setting a password | `OC\User\User::setPassword` returns `false` and `canChangePassword` returns `false`; this is the single choke point for settings, provisioning API, `occ user:resetpassword` and password reset. |
| Stored password | New `OC\User\Database::removePassword` empties the hash; `IHasher::verify` against an empty hash fails. |

- **Alternatives considered**: A random unknowable password (rejected: "MUST have no password"). Refusal only in the app through `BeforeUserLoggedInEvent` (rejected: R1).

## R4. What a service token may not do to its own account (FR-005, FR-011, FR-012)

- **Decision**:
  - Group admins: `OC\SubAdmin::isUserAccessible` returns `false` when the target is a service account. This one method gates edit, disable, delete and password for group admins in `provisioning_api` and `settings`.
  - Self-edit: `provisioning_api` `UsersController::editUser` / `editUserMultiValue` and `settings` `UsersController::setUserSettings` refuse when the acting account is a service account. One shared helper, used by both.
  - Credentials and second factors: routes that create credentials are marked `#[PasswordConfirmationRequired]`, which a service account cannot satisfy because it has no password (`PasswordConfirmationMiddleware` verifies against the user backend). `AuthSettingsController` already refuses requests authenticated with an app password. A new core middleware `ServiceAccountMiddleware` additionally refuses every `#[PasswordConfirmationRequired]` route for service accounts, so tokens carrying `password-unconfirmable` cannot pass.
  - Management API of the app: refused for any request authenticated with an app password and for any acting account that is a service account (R9).
- **Rationale**: Guards sit at the existing choke points instead of a route deny-list that would go stale.
- **Verify**: enumerate the routes a full-access token can still reach that change identity or security settings (2FA provider apps are outside this repository) and add a test listing them.

## R5. Tokens: storage, expiry, removal

Findings: service tokens are ordinary rows of `oc_authtoken` (`PERMANENT_TOKEN`, no stored password). `PublicKeyTokenProvider::checkToken` already rejects a token past `expires`. `invalidateOldTokens` deletes expired tokens after `token_auth_expired_token_retention` (7 days).

- **Decision**:
  - Expiry stays in `oc_authtoken.expires`; every service token is created with one. Core therefore enforces it with the app disabled.
  - Metadata that `oc_authtoken` lacks (creator, lifetime, device name, pairing code, last rotation, carried-over flag, last IP, reminder state) goes into the app table `svcacct_tokens`, keyed by token id.
  - `PublicKeyTokenMapper::invalidateExpired` skips tokens of service accounts and removes those after `token_auth_expired_service_token_retention` (default 30 days), giving FR-029. The app's daily job deletes metadata rows whose token is gone.
  - Renewal of an expired token loads it through `ExpiredTokenException::getToken()`, sets the new expiry and saves; the secret is untouched (FR-024).
  - Last IP: core dispatches a new private event `OC\Authentication\Events\TokenActivityUpdatedEvent` when `updateTokenActivity` actually writes (at most once per `token_auth_activity_update`, 60 s). The app listener stores the request address.
  - Lowering the maximum lifetime: the policy endpoint shortens `expires` of all service tokens beyond now + new maximum in the same request (FR-075).
- **Alternatives considered**: Expiry in the app table (rejected: not enforced with the app disabled). A listener on every login to record the IP (rejected: a write per request).

## R6. Disabling must not destroy tokens (FR-063, FR-064, SC-007)

Findings: `Session::completeLogin` refuses a disabled user on every request, so refusal is immediate. But `Session::checkTokenCredentials` deletes the token (`invalidateToken`) when it finds its user disabled, which would break "re-enable and unexpired tokens work again".

- **Decision**: for service accounts `checkTokenCredentials` refuses without deleting. Disabling uses `IUser::setEnabled(false)`; the app records who disabled the account (`manager` or `admin`) in `svcacct_accounts.disabled_by`. A listener on `UserChangedEvent` (`enabled`) records `admin` when the change came from the Accounts list. The token cache TTL is 10 s, well inside the 1-minute criterion.

## R7. Rotation

Findings: `PublicKeyTokenProvider::rotate` needs the old secret to re-encrypt the token's private key, so the server cannot rotate on its own. The private key only protects a stored login password, which service tokens do not have.

- **Decision**:
  - Self-rotation keeps using `POST /ocs/v2.php/core/apppassword/rotate` unchanged; it never touches `expires` (FR-026, FR-027). Core dispatches a new private event `AppPasswordRotatedEvent` so the app can record activity and audit, update `last_rotated_at` and drop a pending delivery.
  - Server-side rotation uses a new provider method `replaceSecret(IToken $token, string $newSecret)`, allowed only for tokens without a stored password; it generates a fresh key pair and stores the new hash.
  - Carried-over app passwords hold the converted account's old password. Conversion calls a new provider method `clearPassword(IToken)` on each, otherwise `checkTokenCredentials` would mark them invalid five minutes after the password is removed.
- **Alternatives considered**: Storing old secrets to call `rotate` (rejected: keeps secrets at rest for no benefit).

## R8. Token scopes

Findings: scope storage and enforcement exist (`OC\Authentication\Token\TokenScopes`, `TokenScopeMiddleware`, `#[TokenScope]`, DAV `TokenScopePlugin`, picker `AuthTokenAccessPicker.vue`). No `scopes` key means full access; this is the picker's first option and maps to *Everything this account can reach*.

- **Decision**:
  - Two new scopes in `OCA\ServiceAccounts\TokenScopes`: `service_accounts:self:manage` and `service_accounts:scan:deliver`. Full-access tokens hold both by definition (`LockdownManager::hasScope`).
  - `service_accounts` is added to `GrantableApps::EXCLUDED` so it is granted through these two scopes, not as a whole app.
  - The picker is reused by import; it gains the two grants, shown only on the service account page. `GrantableApps::getAppIds` takes the service account as an optional user so validation is against the apps enabled for that account, not for the acting manager.
  - `LockdownManager` blocks all file-system setup for a scoped token without `files:files:read`. A scan-only token must still write into the recipient's files. New `LockdownManager::withFilesystemAccess(\Closure)` lifts the block for the duration of one call; only `ScanService` uses it, after its own checks. The service account's own files and every DAV route stay closed to that token.
- **Alternatives considered**: Writing to the recipient's home storage directly, bypassing mounts (rejected: skips quota and other storage wrappers). Requiring the files scope for scanning (rejected: a copier would get the service account's whole file access).

## R9. Authorization model

- **Decision**: one service `AccessService` answers every permission question; controllers call it before touching anything (FR-004).
  - *Person*: the request has a browser session (no `app_password` in the session, same test as `AuthSettingsController::checkAppToken`) and the user is not a service account.
  - *Instance admin*: person and `IGroupManager::isAdmin`.
  - *Service-account admin*: instance admin, or person whose groups are authorized for `OCA\ServiceAccounts\Settings\Admin` (`AuthorizedGroupMapper::findAllClassesForUser`).
  - *Manager of account X*: person, enabled, inside the "who can be a manager" groups if set, and assigned directly or member of an assigned group. Evaluated on every request, so leaving the groups removes the right at once (FR-007).
  - Not authorized and not found give the same `404` with the same body.
  - Credential operations carry `#[PasswordConfirmationRequired(strict: true)]`, as `AuthSettingsController::create` does (FR-006).
- **Rationale**: A single service makes the rule testable and prevents the per-controller drift that causes cross-account access.

## R10. Pairing

- **Decision**:
  - Code: 6 digits from `ISecureRandom`. Stored as an HMAC with the instance secret (`ICrypto::calculateHMAC`), never in clear.
  - Exact limits: the whole attempt runs in one transaction on the pairing row read with `IQueryBuilder::forUpdate()`: check state, expiry, tries and device count; compare in constant time; then either count the wrong try (and mark the code used up at 5) or count the device and create the token. Requests for one code are serialized, so the limits hold under any concurrency (FR-034, SC-006).
  - At most one active code: creating one marks the previous `replaced` in the same transaction.
  - Endpoint: `#[PublicPage]`, no brute-force lockout, `#[AnonRateLimit(limit: 120, period: 600)]` per source address. That allows 50 devices behind one address in a few minutes and caps guessing at 120 tries per 10 minutes (FR-037).
  - One refusal (`403`, fixed body) for every failure; the unknown-account path performs the same HMAC so timing does not differ (FR-036).
  - Device name: trimmed, control characters removed, at most 64 characters, rejected if empty afterwards (FR-038).
- **Alternatives considered**: Guarded `UPDATE … WHERE tries < 5` counters without a lock (rejected: in-flight correct attempts would be refused spuriously). `IHasher` for the code (rejected: slow inside the lock and no stronger for a 6-digit space than a keyed HMAC). `#[BruteForceProtection]` (rejected by the spec: locks out a whole site).

## R11. Delivery destinations and request safety (FR-041, FR-042, SC-009)

Findings: `OC\Http\Client\Client` blocks local addresses and pins DNS (`DnsPinMiddleware`) only while `allow_local_address` is false. With `allow_local_address` true, or with `allow_local_remote_servers` set by the admin, nothing is pinned or checked, including redirects.

- **Decision**: a dedicated `DeliveryClient` in the app that does not rely on those switches.
  - Rule per hop: scheme `https` and every resolved address public, **or** `host:port` is on the approved list (then `http` or `https`, any address). No user-info part in the URL.
  - Per request: resolve the host, classify every address (`OC\Net\IpAddressClassifier`), refuse if the rule fails, then pin the connection to the validated addresses (`CURLOPT_RESOLVE`) so the address contacted is the address checked.
  - Redirects: `allow_redirects` off; the client follows up to 3 hops itself and applies the full rule to each hop.
  - Timeout 10 s; any 2xx is success; response body read up to 4 KB plus margin.
  - The same rule runs when a URL is saved or proposed (without sending anything).
- **Limitation**: when the instance sends outgoing traffic through an HTTP proxy, the proxy resolves the name. Approved internal destinations are contacted directly, not through the proxy; public destinations through a proxy are checked on the resolved addresses before the request but cannot be pinned.
- **Alternatives considered**: `IClientService` with `allow_local_address` for approved hosts (rejected: no pinning, redirects unchecked). Relying on core protection for public hosts only (rejected: disabled by `allow_local_remote_servers`).

## R12. Automatic rotation and delivery flow (FR-044 – FR-047)

- **Decision**:
  - `RotationJob` (daily): for enabled accounts with a confirmed URL, with the feature and delivery on, every unexpired token whose last rotation is older than 30 days and that has no pending delivery gets a new secret, stored encrypted (`ICrypto::encrypt`) in `svcacct_pending`.
  - `DeliveryJob` (every 5 minutes): sends due pending deliveries. Retry schedule 1, 5, 15, 60 minutes, then hourly, until 24 hours after creation. A row is claimed with a guarded update before sending so two workers never send it twice. The same secret is re-sent on every retry, so a receiver whose answer was lost acknowledges on the next try.
  - On 2xx: if the token still exists, is unexpired, its hash is the one recorded when the pending row was created, and the account is enabled, call `replaceSecret`; delete the pending row; set `last_rotated_at`. The old secret stops working at that moment.
  - After 24 hours: delete the pending row, notify managers, record activity. The token is due again at the next daily run.
  - Pending rows are deleted on revoke, self-rotation, disable, delete, and when the URL changes or is removed.
- **Decision on a lost acknowledgement**: the undelivered secret never authenticates. Accepting it on first use would rescue a receiver that stored it and then failed to answer, but it would make an unconfirmed secret a credential and put an app lookup in core's authentication path. Idempotent retries cover the common case.
- **Decision on "rotated" in FR-076**: with the feature off, automatic rotation stops. Self-rotation through the existing core call stays available; it replaces a secret and cannot extend a token's life.

## R13. Delivery log (FR-049, FR-050)

- **Decision**: one row per attempt in `svcacct_dlv_log`: time, URL, token id, kind (`rotation`, `test`), status code or error class, duration, excerpt. The secret (and its URL-encoded and base64 forms) is masked before the body is cut to 4 KB, so a match across the cut cannot survive. Shown as plain text. Rows older than 90 days are removed by the daily job.

## R14. Scan to me

- **Decision**:
  - Upload is a raw request body read as a stream, not a multipart form, so 100 MB does not go through memory. Type is decided from the first bytes (PDF, JPEG, PNG, TIFF signatures), not from the declared type or the file name.
  - Size: refuse on `Content-Length` over the limit and stop while streaming if exceeded; quota: free space of the recipient's folder checked before writing; a failed write removes the partial file.
  - Name: base name only, reserved characters replaced (`OCP\Files\IFilenameValidator`), collision resolved with `Folder::getNonExistingName`.
  - Target: the recipient's chosen folder if it still resolves inside their home storage and they own it; otherwise it is recreated at that path, or `/Scans` is used. Shared and external mounts are refused at save time and again at delivery.
  - Recent scans and *Print again*: driven only by `svcacct_scans` rows (`token_id`, recipient, file id, time). List and download accept a record id, never a file id or path; the row must belong to the calling token, be younger than 30 minutes, and name the recipient. The file is then loaded by its id from the recipient's folder (FR-057, SC-011).
  - One generic `404` for: feature or Scan to me off, unknown, disabled or service-account recipient, recipient outside the allowed groups, unknown badge, duplicate badge.
  - Rate limits through `OCP\Security\RateLimiting\ILimiter` keyed per token and per recipient.
  - Thumbnail through `IPreview` for that file only.
- **Alternatives considered**: WebDAV upload into the recipient's tree (rejected: opens path-addressed access to another person's files). Listing the folder's newest files (rejected by the spec).

## R15. Badge number (FR-060, FR-061)

- **Decision**: a new account property `IAccountManager::PROPERTY_BADGE_NUMBER` (`badge_number`), default visibility private, shown in personal info and in the Accounts list editor. Normalised to trimmed, 1–32 characters of letters, digits, `.`, `_`, `-`, compared case-insensitively. `AccountManager::updateAccount` refuses a value another account holds. Lookup uses `IAccountManager::searchUsers` with the exact value and fails unless exactly one enabled, non-service account matches. No endpoint returns or searches badge numbers for a device. The admin-managed switch is app config `core` / `badge_number_admin_managed`, enforced where self-edits arrive (`settings` and `provisioning_api` user controllers) through one helper.
- **Residual risk**: uniqueness is check-then-write; two simultaneous saves of the same number could both succeed. Lookup then fails for that number, which is the behaviour the spec defines for duplicates.

## R16. Scans folder preference (FR-059)

- **Decision**: user config `service_accounts` / `scans_folder`, written through the app's endpoint, which validates ownership and storage type. The control is added to the Files settings dialog and shown when the app's capability is present.
- **Verify**: how `apps/files` lets another app add an entry to its settings dialog; if there is no extension point, the entry is added in `apps/files` itself, guarded by the capability.

## R17. Groups a manager may add (FR-017, FR-018)

- **Decision**: offered groups = groups of the acting manager, minus: `admin`; groups authorized for any delegated settings class (`AuthorizedGroupMapper`); groups named in this feature's policies (manager groups, delegation groups); groups excluded from sharing; all groups if group sharing is disabled. The same filter runs on the add request. Removal is allowed for any group of the account. Adding goes through `IGroup::addUser` so existing events, activity and audit apply.

## R18. Conversion (FR-067 – FR-072)

- **Decision**: instance admins only, from the Accounts list and `occ service-account:convert <uid> --manager=<uid>`. Preconditions, all checked before any change: account is in `OC\User\Database`; not admin, not delegated admin, not group admin; at least one valid individual manager. Steps in order: mark as service account; remove password; delete session tokens, remember-me tokens, WebAuthn devices and second-factor state; `clearPassword` on each remaining app password and set its expiry to now + maximum lifetime; write metadata rows with `carried_over`; write manager assignments; notify; audit. The marker is written first so a failure midway leaves an account that cannot sign in rather than one that can.
- **Verify**: the core call that removes all second-factor provider state for a user (`OC\Authentication\TwoFactorAuth\Manager` / registry).

## R19. Activity, notifications, mail, audit

- **Decision**: Activity through `OCP\Activity\IManager` with an app provider, setting and filter registered in `info.xml` (pattern: `apps/settings/lib/Activity`). Events go to the account's managers (group managers expanded) and the account. Notifications through an `INotifier`. Expiry reminder mail through `IMailer` and `IEMailTemplate`. Audit through `CriticalActionPerformedEvent`, which `admin_audit` already logs; no change in `admin_audit`. A single `EventRecorder` service builds all three from parameters that never include a secret or a code (FR-080).

## R20. Policies and feature switch (FR-073 – FR-076)

- **Decision**: app config of `service_accounts`, declared in a `ConfigLexicon`: `enabled`, `max_token_lifetime_days` (7–365, default 90), `manager_groups`, `delivery_enabled`, `delivery_allowed_hosts`, `scan_max_size_mb`, `scan_formats`; plus `core` / `badge_number_admin_managed`. Only instance admins write them. The settings class implements `IDelegatedSettings` with an empty authorized-config list, so delegates get the section and the account API but not the policies.
- The app is added to `shippedApps` and `defaultEnabled` in `core/shipped.json`.
- **Verify**: `defaultEnabled` applies to new installs. For upgrades the app is enabled once by a repair step (pattern: `lib/private/Repair/NC20/ShippedDashboardEnable.php`).

## R21. API and UI conventions

- **Decision**: OCS controllers with `#[ApiRoute]`, typed responses in `ResponseDefinitions.php`, `openapi.json` generated with `composer run openapi`. UI in Vue 3, TypeScript, Pinia and `@nextcloud/vue` 9 with entries added to `vite.config.ts`. Tests: PHPUnit (`apps/service_accounts/tests`, `tests/lib`), Vitest specs beside components, Playwright in `tests/playwright/e2e`.
- UI touch points: admin section and personal section of the app; Accounts list (`apps/settings/src/sections/account-management`: badge, filter, managers, convert, no password field); personal info (badge number); Files settings (Scans folder); sharing dialog in `apps/files_sharing` (badge and description wherever account search results are rendered).

## R22. Size of the change

- **Decision**: the feature is far beyond one reviewable pull request (AGENTS.md). It is planned as a sequence of pull requests, one per slice in [plan.md](./plan.md#delivery-slices), and a discussion ticket should be opened upstream before implementation starts because the work touches authentication, sharing, settings and files and needs architectural agreement on R2, R3, R8 and R11.

# Research: Service Accounts

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-26

Every decision below was made without a reviewer present. Those that need confirmation by a person are repeated under [To confirm](#to-confirm). Code references are to this checkout.

## Core: accounts and tokens

### R1. Where the feature lives

- **Decision**: Enforcement lives in core (`lib/private`). Management, pairing, delivery and scanning live in a new bundled app, `apps/service_accounts` (namespace `OCA\ServiceAccounts`).
- **Rationale**: FR-066 requires that disabling the app rejects all service tokens and never makes the accounts able to sign in again. An app cannot enforce anything while it is disabled, so the "may this account sign in" and "is this token valid" checks must be in core.
- **Alternatives considered**: All in the app (fails FR-066). All in core and `apps/settings` (large, hard to switch off, no separate owner). A new user backend in the app (the accounts, their shares and files would vanish when the app is disabled, and conversion would have to move a user between backends).

### R2. How an account is marked

- **Decision**: New column `account_type` (smallint, `0` personal, `1` service) on the core `users` table, read by `OC\User\Database` in the row it already loads. A private `OC\User\ServiceAccountManager` answers `isServiceAccount($uid)`. Accounts in any other backend are never service accounts.
- **Rationale**: The check runs on every login, so it must not add a query. It cannot be changed through `occ user:setting` or the preferences API, unlike a user preference. Conversion is one column update, so files, shares and groups are untouched.
- **Alternatives considered**: User preference (editable by other routes). Separate table (one more query per request). Marker group (group membership is editable and visible).

### R3. How a service token is marked

- **Decision**: New token type `OCP\Authentication\Token\IToken::SERVICE_TOKEN = 4`, always with `expires` set and without a stored password.
- **Rationale**: The type comes with the token row, so the special rules (R4 to R6) need no lookup. Existing code that lists accepted types rejects unknown ones, so a missed place fails closed in `Session::logClientIn()`. `Session::tryTokenLogin()` does *not* fail closed: it logs in without setting `app_password`. It must be extended together with the type.
- **Alternatives considered**: `PERMANENT_TOKEN` plus a flag in the `scope` JSON (every existing app-password path would accept it, including the 365-day idle cleanup). A separate token provider (duplicates hashing and lookup).

### R4. Immediate revocation

- **Decision**: Service tokens are never written to the token cache. Before honouring one, `PublicKeyTokenProvider` reads the row, and rejects it if it has no expiry, if the app is disabled, or if the feature is switched off (both read from `IAppConfig`). Revocation deletes by token ID, not by hash.
- **Rationale**: The provider caches tokens for 10 seconds in a cache local to each web server (`TOKEN_CACHE_TTL`). Invalidation only reaches the server that handled it, so on a cluster a revoked token would work for up to 10 more seconds, which breaks FR-024 and SC-006. The cost is one primary/unique-key query per request, for service tokens only. Deleting by ID matters because the hash can change between read and delete (R5).
- **Alternatives considered**: Shorter lifetime for the cache (still not "next request"). Distributed cache invalidation (not available on every instance).

### R5. Automatic rotation without the current secret, and two valid secrets

- **Decision**: A second, *pending* secret is kept in a new core table `authtoken_pending`, holding only its hash and new key pair. The token row and ID do not change.
  - Lookup: hash in `authtoken`; if missing, hash in `authtoken_pending`.
  - First use of the pending secret, or `confirmPendingSecret()`, *promotes* it in one transaction: delete the pending row (exactly one caller sees 1 affected row), then replace hash and keys in `authtoken`. The old secret stops working at that commit.
  - `discardPendingSecret()` deletes the pending row. The delete count decides a race with first use.
  - Self-rotation deletes the pending row in its own transaction. Revocation deletes both. Expiry is checked on the token row before promoting, so neither secret outlives it.
- **Rationale**: Today's `rotate()` needs the old secret only to re-encrypt the private key, and that key only protects a stored login password. Service tokens have none, so a new key pair can replace the old one. No secret in use is ever stored.
- **Alternatives considered**: A second `authtoken` row per rotation (changes the ID, duplicates the list, revocation must find both). Extra columns on `authtoken` (a new unique index on one of the largest tables). Storing current secrets encrypted (explicitly ruled out by the spec).

### R6. Blocking every other credential and every interactive login

- **Decision**: Guard the few points that every route passes through, not each route.

| Point | Rule for service accounts |
|---|---|
| `PublicKeyTokenProvider::generateToken()` | Throws. Only `generateServiceToken()` creates tokens. Covers sessions, login flows v1/v2, QR/one-time, OAuth2, `occ user:auth-tokens:add`, webhook tokens and third-party apps. |
| `Session::completeLogin()` | Requires a `SERVICE_TOKEN`. Covers password, WebAuthn, SSO and Apache logins. |
| `Session::loginWithCookie()` | Refuses. |
| `Session::validateSession()` | Ends a session of a service account that is not backed by its own service token. Covers old sessions, cached session tokens on other servers, and impersonation. |
| `Database::checkPassword()`, `setPassword()`, `setPasswordHash()`, `User::setPassword()`, `User::canChangePassword()` | Never matches, and refuses to set. The stored hash is empty. |
| `LostController` | Treated like an unknown user. The response is already always "success". |
| New `ServiceAccountMiddleware` | Any `TemplateResponse` for a service account becomes 403, as `TokenScopeMiddleware` already does for scoped tokens. |

- **Rationale**: New login methods and third-party apps are covered without knowing them. The login page sees an ordinary wrong password, so the type is not revealed.
- **Consequences**: Callers of `generateToken()` that can now meet the exception must handle it: `ClientFlowLoginController`, `LoginFlowV2Service`, `AppPasswordController`, `AuthTokens\Add`, `OauthApiController` and webhook `TokenService`, whose `owner` and `trigger` branches have no `try` and would otherwise fail the whole webhook.

### R7. Disabled accounts, feature off, and brute-force protection

- **Decision**: `checkTokenCredentials()` must not delete service tokens of a disabled user, only refuse them. "Feature off" is raised as a subclass of `ExpiredTokenException`.
- **Rationale**: Today a passwordless token used by a cookie-keeping client while the user is disabled is deleted, so re-enabling (FR-059) would leave devices without credentials. `ExpiredTokenException` is rejected quietly, whereas an invalid token counts as a failed login and would slow down the whole site's address. A *revoked* token keeps counting as a failed login, as for app passwords today.

### R8. Administration rights

- **Decision**: "Group with administration rights" means `admin` or any group in `authorized_groups`. Guards: `Group::addUser()` for such groups, `SubAdmin::createSubAdmin()` for service accounts, and `AuthorizedGroupService::create()` when the group contains a service account. The last one covers both the settings page and `occ admin-delegation:add`.
- **Rationale**: Every route to group membership (provisioning API, occ, app) goes through these methods. Checks run before the write.

### R9. Existing account administration endpoints

- **Decision**: In `provisioning_api`, actions on a service account (delete, enable/disable, edit, add to or remove from group, wipe) need an instance admin. Delegated *Users* admins and group administrators are refused.
- **Rationale**: Otherwise a group administrator of any group the account belongs to could delete it, re-enable it, or move it between groups, against FR-003, FR-015, FR-059 and User Story 1 scenario 5. Remote wipe is refused for everyone, because it would turn the service token into a wipe token.

## Token management

### R10. Token details that core does not store

- **Decision**: App table `svcacc_tokens`, keyed by token ID: origin, creator, lifetime, device name, delivery permission, last IP, rotation times and last reminder. Core dispatches a `ServiceTokenUsedEvent` whenever it writes `last_activity` (at most once a minute per token) and the app stores the address then.
- **Rationale**: No change to the shared `authtoken` table and no extra write per request. "Last IP" can lag "last used" by up to the configured activity interval.
- **Consistency**: The list is always built from core's tokens and joined with the details, so a token without details is still shown (SC-004).

### R11. Scopes

- **Decision**: Reuse `OC\Authentication\Token\TokenScopes::updateScope()` for validation and extract the existing `AuthTokenAccessPicker.vue` with a prop for its "all access" wording. `GrantableApps` gets an optional user parameter and is called for the *service account*, not the signed-in manager. `service_accounts` is added to its exclusion list.
- **Rationale**: The scope decides what the account can use, so the manager's app list would be wrong. If the app itself were grantable, a token scoped to only `service_accounts` would pass `TokenScopeMiddleware` for the scan routes without file access. Scan routes check both file scopes explicitly as well.

### R12. Expiry, renewal and reminders

- **Decision**: Each token stores its own lifetime. Renewal sets `now + min(lifetime, current maximum)`, up to 7 days after expiry. A reminder is claimed with a conditional update on `reminded_expiry`, then sent as one notification and one email per manager. The reminder job runs hourly.
- **Rationale**: The conditional update keeps "once per expiry date" true with parallel cron workers. The existing `token_auth_expired_token_retention` keeps expired rows for 7 days by default.

### R13. Identity confirmation

- **Decision**: Actions in FR-013, and token renewal, use `#[PasswordConfirmationRequired(strict: true)]` and refuse when the session was opened with an app password. This is what `AuthSettingsController::create()` does.
- **Rationale**: The attribute alone is not enough: it is skipped for users whose backend cannot confirm passwords, so their app passwords would otherwise be able to issue service tokens. API clients use Basic authentication with the login password. Actions that only reduce access (revoke, disable, cancel) do not require it, so they stay quick in an incident.

### R14. Authorisation

- **Decision**: One `AccessService` resolves the role of the caller for a given account: instance admin, service-account admin (group with delegated `OCA\ServiceAccounts\Settings\Admin`), manager, or none. Every management method first loads the object by ID *and* account, then asks `AccessService`. "None" and "does not exist" give the same 404. Admin roles count only if `IRemoteAddress::allowsAdminActions()`. A caller that is itself a service account is always refused.
- **Rationale**: Managers are ordinary users, so the framework's admin attributes cannot express this rule. The address restriction is normally applied by those attributes and would silently be lost.

### R15. Managers

- **Decision**: Manager status is computed on each request from direct assignments and current group membership, filtered by enabled, not a service account, and allowed by policy. `ManagerReconciler` handles the consequences (cancel codes, notify, mark as unmanaged). It runs on user, group and policy events and once a day.
- **Rationale**: Access ends immediately even if an event is missed. Directory groups do not send membership events, hence the daily run.
- **Interpretation**: "Unmanaged" (FR-012) means no enabled, eligible user is named *individually*. Members of a managing group keep access, but the account is still marked. This follows FR-001, which requires one individual manager.

## Pairing

### R16. Code storage and counting

- **Decision**: Store `ICrypto::calculateHMAC()` over account ID, expiry time and code, which is keyed with the instance secret. Count with conditional updates:
  - correct: `paired = paired + 1` only where the code is active, not expired, `wrong_tries < 5` and `paired < device_limit`;
  - wrong: `wrong_tries = wrong_tries + 1` only where active and `wrong_tries < 5`.
  Token creation happens in the same transaction as the first update. At most one active code per account is enforced by a unique nullable column (`active_uid`).
- **Rationale**: A plain hash of 6 digits can be reversed in seconds from a database copy. The key is in `config.php`, not in the database. The database puts parallel requests in one order, so the limits hold exactly without locks.
- **Alternatives considered**: Argon2 (still only a million candidates). `ILimiter` for the code (reads, then writes, so not exact).

### R17. Same answer and same time

- **Decision**: One error for every failure, and failures are held until a fixed minimum of 750 ms. A dummy HMAC is computed when no code exists. Notifications are queued, not sent in the request.

### R18. Limit per source address

- **Decision**: Own table `svcacc_attempts`, 20 *failed* pairings per address and hour, then 429 for pairing only. The address is normalised to its subnet as in `OC\Security\Normalizer\IpAddress`. No `BruteForceProtection` attribute is used.
- **Rationale**: `ILimiter` has no way to check without counting, so it cannot limit failures only, and it is switched off by `ratelimit.protection.enabled`. 20 leaves room for one typing error at more than a third of 50 devices. The same table limits badge lookups (10 failures per token in 15 minutes) and test deliveries (5 per account in 10 minutes).

## Delivery and rotation

### R19. Checking the address actually contacted

- **Decision**: `DeliveryClient` handles each hop itself, with Guzzle redirects off. For each hop it parses the URL, resolves all A and AAAA records (and the system resolver, for `/etc/hosts`), classifies *every* address, and connects to a checked address using `CURLOPT_CONNECT_TO`, which keeps the host name for TLS. The TLS certificate is verified against the instance bundle.

| Address | Result |
|---|---|
| The server itself (loopback, unspecified, own interfaces, addresses of the instance's own host names), link-local, multicast, metadata (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`) | Always refused |
| Other local addresses, by `OC\Net\IpAddressClassifier` | Only if host and port are approved |
| Public, `https` | Allowed |
| Any, `http` | Only if host and port are approved for unencrypted delivery |

- **Rationale**: `IClientService` pins addresses only when local addresses are forbidden. With `allow_local_address` it does no check at all, so approved internal hosts need this. `allow_local_remote_servers` is deliberately ignored, because the spec requires approval on every instance.
- **Redirects**: 301, 302, 307 and 308 repeat the POST, at most 3, within the same 10 seconds. 303 counts as a failure. Credentials in the URL are not passed to another host.
- **Proxy**: Internal destinations are contacted directly. For public ones a configured proxy is used, and `CONNECT_TO` makes it tunnel to the checked address. If a proxy refuses addresses, delivery fails rather than going out unchecked.
- **Verified during implementation**: with curl 7.74, 7.88, 8.14 and 8.24, `http` and `https` requests with `CONNECT_TO` make the proxy open a tunnel to the checked IPv4 or IPv6 address. The proxy never gets the host name.

### R20. Scheduling

- **Decision**: `DeliveryJob` runs every 5 minutes, starts due rotations and sends due retries. Rows are claimed by conditional update. Retry waits are 5, 15 and 30 minutes, 1, 2 and 4 hours, then every 4 hours up to 24 hours after the first attempt. After a failure the other tokens of the same account wait for the next run.
- **Same secret on retries**: A retry sends the same pending secret, because the receiver may have accepted it and only the answer was lost.
- **Giving up**: Discard the unused secret, notify managers, offer *Retry now*, and plan the next automatic rotation in 30 days or when the delivery URL changes.
- **Rationale**: Stopping after one failure per account prevents a dead receiver with 140 tokens from blocking the job for 20 minutes and delaying others (SC-010).

### R21. What is stored and logged

- **Decision**: The pending secret and the delivery URL (it may contain credentials) are encrypted with `ICrypto`. Logs keep scheme, host, port and path, without user info, query and fragment. Responses are cut at 4 KB, and the secret (plain and Base64) and URL credentials are replaced before saving. HTTP client exceptions are never logged as they are, because their message contains the URL.

## Scan to me

### R22. Visits

- **Decision**: The first delivery without a visit ID starts a visit and returns a random 128-bit ID. Later requests must send it. It is bound to the token and the recipient, ends 15 minutes after the last delivery, and ends when the same token starts another visit. Scans are addressed by a random ID, never by file ID.
- **Rationale**: Knowing a username or badge number gives nothing, because the visit ID is needed (User Story 6 scenario 6). A changed badge number ends the open visits of that person.
- **On each request**: The file must still be in the recipient's own storage with the delivered ETag. Otherwise it is left out, with no hint why.

### R23. Storing the scan

- **Decision**: Multipart upload over OCS. The file name goes through `IFilenameValidator` and `basename`. The file is written through the recipient's `IUserFolder` under a temporary name, then, holding an exclusive lock on the target, moved to `getNonExistingName()`. The temporary file is removed on any failure.
- **Changed during implementation**: The file is written directly under the free name. Deliveries to the same person wait for each other with a lock, and an incomplete file is removed. A move also overwrites an existing target and cannot run while its target is locked, so a temporary name would not have closed the remaining gap: a file that the person creates under the same name between the check and the write is overwritten. The Versions app keeps the old content.
- **Rationale**: Writing through the user folder applies quota, antivirus, access rules and server-side encryption. The lock closes the gap between choosing a free name and using it. Recipient, badge number and visit are sent in the body, because query strings end up in web server logs.
- **Scans folder**: Stored as folder ID in the user's preferences, so renaming keeps it. It must be a folder in the person's home storage and owned by them. If it is not usable, `/Scans` is used and the person is notified. If `/Scans` is taken by a file or a received share, a free name such as `Scans (2)` is created.

### R24. Badge number

- **Decision**: Own table `svcacc_badges` with a unique normalised number, not an `IAccountManager` property. Only instance admins and delegated *Users* admins can set it. Group administrators cannot.
- **Rationale**: Account properties are editable by the person, searchable, and copied to address books and the lookup server. Keeping it apart makes "private and not searchable" true by construction.
- **Lookup**: Exact username or badge number, optionally with a type. If they match different people, the answer is "unknown". Email and display name are not accepted.

### R25. Per-user encryption keys

- **Decision**: Detect with `IEncryptionModule::needDetailedAccessList()`, as `LostController` does. In this mode Scan to me cannot be switched on, the account page and a setup check say why, and **conversion is refused**.
- **Rationale**: Conversion removes the password that unlocks the account's private key, which would make its files unreadable for good. This is one more refusal reason than FR-064 lists.

## Conversion, interface and operations

### R26. Conversion

- **Decision**: One database transaction: lock and check the account; let apps revoke their own credentials through a `ServiceAccountConversionEvent` (OAuth2 and webhook tokens are stored as ordinary app passwords and must not be carried over); delete sessions, one-time tokens and app passwords already marked as invalid; turn the remaining app passwords into service tokens without password and with a capped expiry; delete password, stored login credentials, WebAuthn keys, second factors, remembered logins and reset tokens; set `account_type`; write app rows. Events and notifications follow after commit.
- **Rationale**: All of this data is in the same database, so "all or nothing" is a rollback. Token IDs, secrets and login names stay the same, so devices notice nothing (SC-012). Open sessions fail at once through `validateSession()` even where a cached session token remains.
- **Consequence to show before confirming**: External storages that use the saved login password stop working.

### R27. User interface

- **Decision**: One account page in the app at `/apps/service_accounts/`, used by managers and admins, linked from a personal settings section (only shown to managers), the admin section and notifications. In the Accounts list, `UserRow` shows the badge, a *Service accounts* entry filters the list, and *Convert* uses the existing `OCA.Settings.UserList.registerAction`. The Scans folder picker uses `OCA.Files.Settings.register`. Sharing search gets `accountType` and the description from `UserPlugin`.
- **Description**: Stored in user config `core/service_account_description` so that core's sharing search can read it in bulk with `getValuesByUsers()` and it still shows when the app is disabled.
- **Rationale**: Service-account admins and managers usually cannot open the Accounts page, so it cannot be the main place.

### R28. Activity, audit, metrics

- **Decision**: Activity through `OCP\Activity\IManager`, affecting the account and each manager. Audit through `CriticalActionPerformedEvent` with an operation name (`service_accounts.token.issued`), which `admin_audit` already records with user and address. Metrics as named counters without identities, shown to instance admins only. They are not added to the OpenMetrics endpoint, which would send them out of the instance.

### R29. Tests

- **Decision**: PHPUnit for core and app (`./autotest.sh sqlite <path>` and `pgsql`, because the counters depend on database behaviour), Behat in `build/integration/service_accounts_features` for authorisation and real HTTP clients, Vitest for components, Playwright for the main flows. Parallel pairing and rotation races run against PostgreSQL with separate connections.

## To confirm

| # | Question | Assumption used |
|---|---|---|
| C1 | D1 to D9 in the spec, by the PRD's author | As in the spec |
| C2 | A public constant for the token type (`IToken::SERVICE_TOKEN`) and the `users.account_type` column, by the core and `@nextcloud/idp` owners | Accepted (R2, R3) |
| C3 | "Unmanaged" although a managing group still has members (R15) | Yes, marked |
| C4 | Conversion refused with per-user encryption keys (R25) | Yes |
| C5 | Limits: 20 failed pairings per hour, 10 failed lookups per 15 minutes, 5 tests per 10 minutes (R18) | As listed. Constants, not settings |
| C6 | Group administrators cannot set badge numbers (R24) | Yes |
| C7 | After 24 hours of failed delivery, the next automatic try is in 30 days (R20) | Yes, with *Retry now* |

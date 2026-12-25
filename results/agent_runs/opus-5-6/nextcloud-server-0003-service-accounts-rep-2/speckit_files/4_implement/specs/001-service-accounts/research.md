# Phase 0 Research: Service Accounts

All findings were checked against this checkout (Nextcloud 36.0.0 dev). The PRD itself is not in the repository; only the parts quoted in [spec.md](./spec.md) were available.

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/service_accounts` holds management, tokens, pairing, delivery and scanning. Core holds only the account type, the token type and the guards.
- **Rationale**: FR-003 must hold when the app is disabled, so sign-in and password rules cannot live in the app. Everything else can be switched off with it. The app has type `authentication` in `info.xml`, so `OC::handleRequest`, `ocs/v1.php`, `remote.php` and `public.php` load it before login, and it cannot be limited to groups.
- **Alternatives considered**: *All in core*: too much surface that nobody could disable. *A separate user backend in the app*: disabling the app would make the accounts vanish and free their user ids, and conversion in place would be impossible.

## R2. How an account is marked

- **Decision**: New column `account_type` (smallint, default 0, 1 = service) on `users`, selected in `OC\User\Database::getUser()`. `OC\User\ServiceAccounts` answers `isServiceAccount(IUser|string)`.
- **Rationale**: That row is already read for every database user, so ordinary requests need no extra query. The mark is deleted with the account and cannot be changed through any preferences API.
- **Alternatives considered**: *User preference*: easy to overwrite by accident. *Separate core table*: one more query on every request.

## R3. Service tokens as a new token type

- **Decision**: Add `IToken::SERVICE_TOKEN = 4` to the existing `authtoken` table. Rows have no password and no key pair. App metadata is in `sa_tokens`, keyed by the `authtoken` id.
- **Rationale**: Code that does not know the type rejects it, for example the type list in `Session::logClientIn()`. The id survives rotation, and scopes keep working through `TokenScopes` and `LockdownManager`. Without RSA key generation, 50 parallel pairings stay cheap.
- **Required changes**: `PublicKeyTokenProvider`:
  - `generateToken()` refuses any other type for a service account, and refuses `SERVICE_TOKEN` for ordinary accounts or without an expiry. This one check covers `AppPasswordController`, login flows v1 and v2, `occ user:auth-tokens:add`, OAuth2 and `webhook_listeners` (FR-018, FR-019).
  - `rotate()` skips key handling for this type. Today it would fail to decrypt a missing key and **delete the token**.
  - `invalidateExpired()` skips the type (default retention is 7 days, FR-021 needs 30).
  - `RemoteWipe` skips the type; admins disable the account instead.
- **Alternatives considered**: *`PERMANENT_TOKEN` plus metadata*: every existing path would accept it unless patched, so mistakes would fail open.

## R4. Revocation on the next request

- **Finding**: `PublicKeyTokenProvider` caches tokens for 10 seconds in a cache **local to each web server**. A token revoked on one server keeps working on others for up to 10 seconds, which breaks FR-022, FR-057 and SC-006.
- **Decision**: Service tokens are never written to that cache. Each lookup reads the database and then dispatches the internal `AuthorizeServiceTokenEvent`, which is **denied unless a listener allows it**. The app's listener allows it only if the feature is on, the account is enabled and the token row is valid. With the app disabled nobody allows it.
- **Denied tokens** raise the existing `ExpiredTokenException`, which `logClientIn()` treats as a quiet refusal. A disabled account with 50 copiers therefore does not trigger login throttling for its whole site.
- **Second trap**: `Session::checkTokenCredentials()` deletes a passwordless token when its user is disabled. That would make re-enabling (FR-057) useless, so service tokens are excluded.
- **No caching across requests**: `OC::handleRequests()` supports FrankenPHP worker mode. Authorization results are not kept in static properties.

## R5. Blocking interactive sign-in

- **Decision**: Guards at the points every route passes through, in `OC\User\Session`:

| Route | Guard |
|---|---|
| Login page, passkey, SSO | `completeLogin()` throws `LoginException` for a service account unless the login carries a `SERVICE_TOKEN` |
| SSO via Apache/SAML | `createSessionToken()` refuses service accounts; `OC_User::loginWithApache()` calls it before `completeLogin()` |
| Remembered login | `loginWithCookie()` refuses |
| Impersonation, leftover sessions | `validateToken()` requires token type and account type to match |
| Password | `Database::checkPassword()` returns false; the stored hash is empty |

- A login page submission with a service token as password already fails, because the login chain only calls `checkPassword`. A test locks this in.
- Basic authentication with a token creates a PHP session cookie. `TokenScopeMiddleware::afterController()` already refuses page renders for scoped tokens; this is extended to all service tokens, so a token cannot open the web interface either.
- After conversion another server may still have the old token type cached. On a type mismatch the token is read again without the cache before it is refused.

## R6. Passwords and creation

- **Decision**: `User::canChangePassword()` returns false, and `setPassword()` and `setPasswordHash()` refuse for service accounts in both `User` and `Database`. `LostController` keeps its existing neutral answer for the reset request.
- Accounts are created by a new `OC\User\Manager::createServiceAccount()`, which inserts the row with an empty hash and the type in one statement. It keeps the checks in `validateUserId()` and `IAssertion::createUserIsLegit()` and the usual events. There is never a moment with a usable password.
- **Encryption**: With server-side encryption in user-key mode (`Util::isMasterKeyEnabled()` is false) files can only be decrypted with the user's password. Creation and conversion are refused in that mode with an explanation.

## R7. Roles and access checks

- **Decision**: One `AccessService` decides every action from the *current* state: instance admin, service-account admin (delegated through `IDelegatedSettings`), manager (named or through a group), and whether the manager policy still allows them. Results are never stored.
- **Rationale**: FR-009, FR-010 and FR-060 then hold without event ordering. A pairing code is valid only while its creator is still an eligible manager or instance admin.
- `PersonOnlyMiddleware` refuses management routes when the session has `app_password` or the caller is a service account (FR-007). `ServiceTokenOnlyMiddleware` protects device routes.
- Foreign or unknown ids always give the same 404.
- `PasswordConfirmationRequired(strict: true)` is used, as in `AuthSettingsController`. People who sign in through SSO are exempt from password confirmation; that is existing platform behaviour.

## R8. Groups and administrative rights

- **Decision**: Core guards, active even if the app is disabled:
  - `Group::addUser()` refuses service accounts for `admin` and any group in `AuthorizedGroupMapper`.
  - `SubAdmin::createSubAdmin()` refuses service accounts.
  - `AuthorizedGroupService::create()` refuses a group with service-account members. The controller and `occ admin-delegation:add` both use it.
- `provisioning_api` currently lets group admins and delegated user admins edit, enable, delete and re-group accounts. For service accounts every write needs an instance admin, except that group admins can still remove one from their group. Managers use the app's own API. Without this, a group admin could re-enable or delete a service account (FR-013, FR-057, FR-058).
- `IGroup::canAddUser()` and `canRemoveUser()` identify externally controlled groups (FR-015).
- **Not covered**: Teams (Circles) are not groups. Adding a service account to a team works like sharing with it directly and is unchanged.

## R9. Self-service with a token

- **Rotation**: `POST /core/apppassword/rotate` stays the endpoint and already leaves the expiry unchanged. The provider dispatches a new `AppPasswordRotatedEvent`, so the app can cancel a pending delivery, reset the secret's age and log it.
- **Deletion**: `DELETE /core/apppassword` is refused for service tokens. FR-007 allows only the listed self-service actions, and a leaked token could otherwise cut off the integration.
- **DAV direct links** (`DirectController`) are refused for service accounts. They work without the token for up to 24 hours and do not check whether the account is enabled, which breaks FR-019 and FR-022.
- **OAuth2**: refreshing an access token sets a new expiry, so OAuth grants cannot be kept for service accounts (see R15).

## R10. Two valid secrets during delivery

- **Decision**: `sa_pending_secrets` holds the encrypted new secret (`ICrypto`), its hash and the hash of the secret it replaces. Generated secrets start with `ncs_`. When a secret with that prefix is not found, the provider dispatches `ResolvePendingSecretEvent`; the app checks authorization and promotes it.
- Promotion, delivery success and self-rotation all use one conditional statement: `UPDATE authtoken SET token = :new WHERE id = :id AND token = :old`. Exactly one wins, so a cancelled delivery can never bring back an old state.
- **Alternatives considered**: *A second `authtoken` row*: changes the token id and shows a second credential. *Extra columns on `authtoken`*: alters a large, busy table for a rare case.

## R11. Delivery requests

- **Finding**: `IClient` with `allow_local_address` skips address checks **and** DNS pinning. `allow_local_remote_servers` turns both off for the whole instance. Neither supports "only this approved destination".
- **Decision**: `DestinationGuard` resolves the host itself and checks every resolved address:
  1. Always refused: loopback, unspecified, link-local, multicast, metadata addresses outside link-local (`fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`), the server's own interface addresses, and hosts from `trusted_domains` and `overwrite.cli.url`.
  2. Local by `IpAddressClassifier` or `HostnameClassifier`: only with an approval for that exact scheme, host and port.
  3. `http`: only for an approved local destination whose approval allows unencrypted delivery.
- The request then goes through `IClient` with `allow_local_address`, pinned with `CURLOPT_CONNECT_TO` to a checked address, so a second DNS answer cannot change the target. The rules apply even if `allow_local_remote_servers` is set.
- **Proxy**: `CURLOPT_RESOLVE` has no effect behind a proxy, because the proxy resolves the name. `CONNECT_TO` with an IP address keeps the pin through an HTTPS tunnel. Approved local destinations bypass the proxy. `apps/service_accounts/tests/Integration/PinnedDeliveryTest.php` proves the pin with a changed DNS answer and behind a proxy.
- **Redirects**: `allow_redirects` is off. The app follows only 307 and 308, up to 3, to the same scheme, host and port, and repeats the full check each time. Other redirects would drop the request body, so they fail.
- **Response**: streamed, no compression, at most 4 KB plus the secret's length. The secret is removed before cutting to 4 KB, so no part of it survives at the boundary. The 10-second limit covers all redirects together.
- Certificates are verified with the instance bundle, so a private CA works through `occ security:certificates:import`.

## R12. Rotation and retry schedule

- **Decision**: One `TimedJob` every 5 minutes, no parallel runs. It creates pending secrets for tokens whose secret is 30 days old and sends everything due. Retries follow after 5, 15 and 30 minutes, 1, 2, 4 and 8 hours, and finally at 24 hours. Rows are claimed with a conditional update.
- If a hub cannot be reached, the account's other tokens are postponed in the same run, so one dead hub with 50 tokens does not block everyone for 500 seconds.
- **Requirement**: Cron as the background job mode. A setup check warns if AJAX mode is used while a delivery URL is set.

## R13. Pairing limits

- **Finding**: A 6-digit code can be found from any plain or salted hash in seconds.
- **Decision**: Store `ICrypto::calculateHMAC()` over account, code id and code. The key is the instance secret from `config.php`, so a database copy alone is not enough (FR-026).
- **Exact limits** (FR-028) come from single conditional updates, which work on all supported databases without explicit locks:
  - Right code: `paired_count + 1 WHERE active AND not expired AND wrong_tries < 5 AND paired_count < max_devices`.
  - Wrong code: `wrong_tries + 1 WHERE active AND wrong_tries < 5`.
  - No row changed means refused. If creating the token then fails, the slot is given back.
- **Per address** (FR-029): failures are stored in `sa_failures` by subnet (`OC\Security\Normalizer\IpAddress`), not in `IThrottler`, so sign-in is unaffected. `ILimiter` was rejected because it counts successes too.
- Every refusal has the same status and body, and the same HMAC work is done for unknown accounts. Notifications are sent from a queued job, so they do not change the response time.

## R14. Scan to me

- **Decision**: Scope `service_accounts:scan:deliver`, checked with the existing `#[TokenScope]` attribute. *Everything* includes it. A converted token without file access and without scopes does not.
- The device states whether it sends a username or a badge number. One person's username can equal another's badge number, and guessing would deliver to the wrong person. `IUserManager::get()` can resolve e-mail addresses in some backends, so the returned uid must equal the input, ignoring case.
- `sa_visits` has one row per token. Identifying someone replaces it, which ends the previous visit. Files are only reachable through `sa_scans` rows of the current visit, so nothing else in the folder can be named (FR-048, SC-008).
- **Upload**: multipart. The full size is known before writing, so quota is checked first and no partial file remains. A lock per person (`ILockingProvider`) with `getNonExistingName()` prevents two scans from overwriting each other.
- **Residual risk**: The person could create a file with the same name in the moment between check and write. The Files API has no "create only if absent". Writing under a random name and renaming at the end shortens that moment but does not remove it. FR-047 says *never*, so the implementation reviewed the storage layer: an exclusive lock on the target path, held from the check to the rename, closes the gap for everything that writes through Nextcloud. Only programs that write directly to the storage behind Nextcloud's back remain.

## R15. Conversion

- **Decision**: One database transaction changes the type, empties the password and processes credentials:

| Credential | Result |
|---|---|
| App password (`PERMANENT_TOKEN`) | Becomes a service token; password and keys removed; expiry = earlier of existing and now + maximum |
| App password marked `password_invalid` or already expired | Deleted. It does not work today, and removing the password would bring it back to life |
| OAuth2 access tokens | Deleted, with their grants |
| Browser sessions, one-time tokens, remembered logins | Deleted |
| Passkeys, two-factor registrations | Deleted |

- App passwords must lose their stored password. Otherwise the 5-minute password check would mark them invalid.
- The account is also removed as manager of other service accounts, and its badge number is freed.
- Only accounts whose backend is exactly `OC\User\Database` can be converted.

## R16. Badge number

- **Decision**: Own table `sa_badges` with a unique index, not an `IAccountManager` property.
- **Rationale**: Account properties have no unique constraint, can be edited by their owner, have a visibility setting and are searched by `accounts_data` lookups. Each of these conflicts with FR-051. The value is shown in *Personal info* through a personal setting registered for that section.

## R17. Interface integration

- **Manager and admin pages**: new Vue 3 pages in the app, using `@nextcloud/vue`. The existing `AuthTokenAccessDialog.vue` is imported from `apps/settings/src`; apps in this repository already import each other's sources. `GrantableApps` gets an optional user parameter, because the picker must offer the apps of the service account, not of the manager.
- **Accounts list**: `provisioning_api` returns `accountType`. The badge and *Service* filter follow the existing *Disabled accounts* view. *Convert* uses the existing `registerAction` hook, so it disappears with the app.
- **Sharing search**: `UserPlugin` and `AutoCompleteController` add the type and use the description as subline. The enumeration rules in `UserPlugin` are unchanged. The description is a user preference in core, read in one batch.
- **Files settings**: registered through the existing `OCA.Files.Settings` API.

## R18. Logging, activity, metrics, documentation

- **Audit**: the existing `CriticalActionPerformedEvent` with stable operation names (`service_accounts.token.issued`). Nothing needs to change in `admin_audit`.
- **Metrics** (FR-064): totals from `occ service-accounts:stats`. Sending them needs a change in the separate `survey_client` repository.
- **Documentation** (FR-065): belongs in the separate `nextcloud/documentation` repository.

## R19. Tests

- PHPUnit through `NOCOVERAGE=0 ./autotest.sh <db> <path>` on SQLite and PostgreSQL, Vitest, Behat integration suite and Playwright.
- Parallel limits (pairing, promotion) need real parallel requests against PostgreSQL or MySQL. SQLite serializes writes and would hide a race.
- PHP is not installed in the planning environment, so nothing was executed for this plan. The implementation ran the tests in containers and proved the `CURLOPT_CONNECT_TO` behaviour (R11).

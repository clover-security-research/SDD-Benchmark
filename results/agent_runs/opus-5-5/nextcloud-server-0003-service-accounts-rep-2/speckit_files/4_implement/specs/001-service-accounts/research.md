# Research: Service Accounts

**Feature**: `001-service-accounts` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

No question could be put to a person during planning. Each item below is a decision made from the spec, the PRD constraints recorded in the spec's Assumptions, and the existing code in this repository. Items marked **(open for design review)** are the ones product or maintainers should confirm.

---

## R1. Where the feature lives: new shipped app plus a thin core layer

- **Decision**: Build a new shipped app `apps/service_accounts` (namespace `OCA\ServiceAccounts`). It holds the tables, OCS API, settings, UI, jobs, notifications, activity and commands. Core gets only the checks that every login and token path must run whether or not the app is enabled:
  - `OC\User\ServiceAccount\ServiceAccountChecker` (private), behind a small unstable interface `NCU\User\IServiceAccountChecker` in `lib/unstable/User/`;
  - enforcement calls in `OC\User\Session`, `OC\User\Manager::checkPasswordNoLogging`, `OC\User\User::setPassword`/`setPasswordHash`, `OC\Authentication\Token\PublicKeyTokenProvider::generateToken`, `core/Controller/LostController`, `ClientFlowLoginController`, `ClientFlowLoginV2Controller` and `AppPasswordController`.
- **Rationale**: Refusing interactive login has to keep working when the feature is switched off (US8 scenario 2), and when the app is disabled. So the "this is a service account" flag and the login refusal belong in core. Everything else is product logic, and an app keeps it out of core. `webhook_listeners` and `files_reminders` are recent shipped apps built the same way. `NCU\` is the repository's existing namespace for unstable public API (`NCU\AppFramework\Http\Attribute\TokenScope` lives there). It lets the app and `provisioning_api` ask the question without depending on `OC\`.
- **Alternatives considered**:
  - *Everything in core*: makes core larger and couples it to product UI.
  - *Everything in the app, with login refusal through `BeforeUserLoggedInEvent` listeners*: that event cannot veto a login, and it is not dispatched on every token path (`tryTokenLogin`, `tryBasicAuthLogin` with an app password). It also stops working when the app is disabled.
  - *A user-backend for service accounts*: the spec requires converting existing database accounts in place, and LDAP/SAML is out of scope. A second backend would split one account across two backends.

## R2. How an account is marked as a service account

- **Decision**: Store a core user config value `core` / `account_type` = `service` in `IUserConfig`. It is declared in `core/AppInfo/ConfigLexicon.php` as an indexed string. The app's own `sa_accounts` row holds the product data (description, Scan to me, delivery). `ServiceAccountChecker::isServiceAccount(string $uid)` reads only the core flag, and the answer is cached per request.
- **Rationale**: Core has to answer cheaply on every login and token use without the app's tables. An indexed `IUserConfig` key supports `searchUsersByValueString('core', 'account_type', 'service')`, which the Accounts-list filter and the sharing search need. No new column on `oc_users` is needed.
- **Alternatives considered**: a new column on `oc_users` (needs a core migration and backend changes for one flag); only the app table (core cannot see it when the app is disabled).

## R3. Refusing passwords and interactive sign-in

- **Decision**:
  - `Manager::checkPasswordNoLogging()` returns `false` for service accounts. This covers the login page, Login Flow v1/v2 credential login, `tryBasicAuthLogin` with a password, password confirmation and every other password check through one choke point. The failure path, throttling and log line are unchanged, so the response matches a wrong password.
  - `Session::completeLogin()` refuses service accounts when the login was not made with a token. This stops the login page from accepting a *service token* as a password, which would create a browser session.
  - `User::setPassword()` and `User::setPasswordHash()` return `false` for service accounts. All setters go through these two methods: settings `ChangePasswordController`, `provisioning_api` `editUser`/`setPassword`, `occ user:resetpassword` and the `LostController` reset.
  - `LostController::email()` treats service accounts like unknown accounts: same response, no email.
  - Creating and converting accounts use an internal path in the app (`IPasswordHashBackend` with an unusable random hash) and never call `setPassword`.
- **Rationale**: A small number of choke points, each with a unit test, covers every channel listed in FR-003.
- **Alternatives considered**: patching each controller separately. That is more code, and any channel that gets missed stays open.

## R4. Stopping service accounts from minting tokens outside the app

- **Decision**: `PublicKeyTokenProvider::generateToken()` throws `InvalidArgumentException` for a service account unless the call has `$expires !== null`, type `PERMANENT_TOKEN`, and `$password === null`. In addition, these endpoints refuse service-account sessions with a clear error:
  - `AppPasswordController::getAppPassword` and `getAppPasswordWithOneTimePassword`;
  - `ClientFlowLoginController` and `ClientFlowLoginV2Controller::apptokenRedirect` and `generateAppPassword`;
  - `apps/settings` `AuthSettingsController::create`;
  - the `oauth2` authorize flow, which needs a browser session that service accounts cannot get.
- **Rationale**: Without this, any service token could swap itself for a non-expiring app password through `/core/getapppassword` or Login Flow v2. That would defeat FR-011 and SC-003. The provider guard fails closed, and the controller checks give readable errors.
- **Alternatives considered**: only the controller checks (a future token-minting path would be open by default).

## R5. Token metadata and the token list

- **Decision**: Keep every service credential as a normal `oc_authtoken` row: type `PERMANENT_TOKEN`, no stored password, non-zero `expires`, and scope in the existing `scope` JSON with the `scopes` key from `OC\Authentication\Token\TokenScopes`. Product metadata goes in the app table `sa_tokens`. That table holds the logical token id, name, created by, lifetime, device name, pairing-code id, rotation enrolment, last rotation, legacy flag, last IP, and current/previous `oc_authtoken` ids. See [data-model.md](./data-model.md).
  - Core rule: for a service account, `Session::validateToken()` rejects any token whose `expires` is `0`, and any token not of type `PERMANENT_TOKEN`.
  - The token list is built from `oc_authtoken` rows of the account joined with `sa_tokens`. A row without metadata (it should not exist; possible after a restore) is shown as *Unknown credential* and can be revoked. This satisfies "every credential that can act as the account" (FR-009).
  - The existing `TokenCleanupJob` already deletes expired `oc_authtoken` rows (`PublicKeyTokenMapper::invalidateExpired`). The app's daily job deletes `sa_tokens` rows whose `oc_authtoken` rows are gone, so the list never shows a credential that can no longer authenticate.
- **Rationale**: Expiry checks (`PublicKeyTokenProvider::checkToken`), scopes (`LockdownManager`/`TokenScopeMiddleware`), revocation, caching and the rotate endpoint all keep working unchanged.
- **Alternatives considered**: new columns on `oc_authtoken` (wide core change for one app's metadata); a separate credential store (would duplicate the whole auth path).

## R6. "Everything this account can reach" and the app's scopes

- **Decision**:
  - "Everything this account can reach" is a token with no `scopes` key, which already means full access in `TokenScopes::fromBlob`.
  - The app defines two scopes in `OCA\ServiceAccounts\TokenScopes`: `service_accounts:scan` (Scan to me) and `service_accounts:integration` (the self-service integration API). Controllers declare them with `#[TokenScope(scope: ...)]`.
  - Scoped tokens use the existing picker (`AuthTokenAccessPicker.vue`). The picker gets a service-account mode in which "Everything this account can reach" is the default.
  - Self-rotation through `/core/apppassword/rotate` keeps working because that route is `#[NoTokenScopeRequired]`.
- **Rationale**: Reuses scope infrastructure that already exists (spec: "changes to how token scopes work" are out of scope).

## R7. Last used time and last IP

- **Decision**: `last used` comes from `oc_authtoken.last_activity`. For `last IP`, `Session::validateToken()` dispatches a new private event `OC\Authentication\Events\TokenUsedEvent(IToken, string $remoteAddress)`. It fires only when `updateTokenActivity()` actually wrote, which is already throttled by `token_auth_activity_update` (default 60 s), and only for service accounts. The app listens and updates `sa_tokens.last_ip`.
- **Rationale**: Adds no extra writes on the hot path for ordinary users, and keeps IP data out of `oc_authtoken`.
- **Alternatives considered**: a `last_ip` column on `oc_authtoken` (stores IPs for every user, which is a privacy change for everyone).

## R8. Disabling an account rejects every credential immediately, and re-enabling restores them

- **Decision**: For service accounts, `Session::checkTokenCredentials()` checks `isEnabled()` on every request instead of only every 5 minutes. On a disabled account it returns `false` **without** deleting the token. It also skips the stored-password re-check, because service tokens have no stored password. `PublicKeyTokenProvider` caches tokens but not the user, and `IUser::isEnabled()` reads the account config on each request, so disabling takes effect on the next request.
- **Rationale**: The current code checks only every 5 minutes and then deletes the token. That breaks "immediately" (FR-031, SC-004) and "re-enabling restores the tokens" (FR-031).

## R9. Feature switch and "keep tokens active"

- **Decision**: App config keys in the `service_accounts` app (declared in the app's `ConfigLexicon`): `feature_enabled` (bool, default true; `enabled` is reserved by the app manager) and `keep_tokens_when_disabled` (bool, default false).
  - `ServiceAccountChecker::areTokensAllowed()` returns `false` when the app is disabled, or when `enabled=false` and `keep_tokens_when_disabled=false`.
  - Core rejects service tokens whenever `areTokensAllowed()` is `false`.
  - Interactive sign-in is always refused (R3).
  - App controllers return 404 for every endpoint while `enabled=false`. A `beforeController` middleware in the app enforces this.
- **Rationale**: Fails closed when the app is gone, and implements the "Feature disabled while tokens exist" edge case.

## R10. Roles and permission checks

- **Decision**: One service, `OCA\ServiceAccounts\Service\PermissionService`, is called at the start of every service method. Each method names the action it needs. Role inputs:
  - **instance admin**: `IGroupManager::isAdmin`;
  - **delegated service-account admin**: the user belongs to a group authorised for `OCA\ServiceAccounts\Settings\Admin` through admin delegation (`OCP\Settings\IDelegatedSettings` + `AuthorizedGroupMapper`), resolved through `OCP\Settings\IManager::getAllowedAdminSettings`;
  - **manager**: a direct user assignment, or membership of a manager group.

  The action matrix (FR-005, FR-007) lives in [contracts/permissions.md](./contracts/permissions.md). Controllers carry `#[NoAdminRequired]`, because the checks happen in the service, as they do in `provisioning_api`. Policy endpoints use `#[AuthorizedAdminSetting(settings: Admin::class)]`.
- **"Has administrative privilege"** (FR-007, conversion): the account is in `admin`, OR `ISubAdmin::isSubAdmin`, OR it belongs to any group listed in `AuthorizedGroupMapper` (delegated settings). The same predicate decides which groups count as "privileged" for FR-006.
- **Rationale**: Checks run on the server before the operation (repository rule and FR-005), and the matrix has a single source of truth that is easy to unit-test.

## R11. Pairing codes: atomic, IP-independent throttling

- **Decision**:
  - Codes are 6 digits from `ISecureRandom` (`CHAR_DIGITS`). The stored value is `hash_hmac('sha256', $accountUid . ':' . $code, $systemSecret)` and is compared with `hash_equals`.
  - There is one active code per account; a partial unique index is not portable, so the service enforces this inside a transaction that sets older codes to `replaced`.
  - Counters change only through conditional single-statement `UPDATE`s:
    - success: `SET devices_paired = devices_paired + 1 WHERE id=? AND state='active' AND devices_paired < max_devices AND failed_attempts < 5 AND expires_at > ?`. Exactly one affected row means a slot was won.
    - wrong guess: `SET failed_attempts = failed_attempts + 1 WHERE id=? AND failed_attempts < 5`, then `SET state='used_up' WHERE id=? AND failed_attempts >= 5`. Only the request whose update moves the counter to 5 sends the notification.
  - Account-level throttle: `sa_accounts.pair_fail_window_start` / `pair_fail_count`, moved forward with the same conditional-update pattern (20 per hour). Over the limit, the endpoint gives the uniform failure.
  - The endpoint is `#[PublicPage]` with no `#[BruteForceProtection]` (FR-017). Every failure branch returns the same 403 body and runs the HMAC so timing stays similar.
  - The device token and its `sa_tokens` row are created only after a slot has been won. If creation fails, the slot is given back with a compensating `devices_paired - 1`.
- **Rationale**: Single-statement conditional updates are atomic on SQLite, MySQL/MariaDB, PostgreSQL and Oracle without explicit locks, which meets SC-002. An HMAC with the instance secret makes an offline brute force of a leaked hash useless, and it is fast enough under a burst of pairings.
- **Alternatives considered**: `IHasher` (bcrypt or argon2 for 20 concurrent requests costs CPU for little gain, since the codes are short-lived and throttled); a memcache counter (not durable and not atomic on every backend).

## R12. Rotation with a previous secret valid for up to 24 hours

- **Decision**: Rotation creates a **new** `oc_authtoken` row: same uid, name, scope and `expires`, and a new random 72-character secret (the same alphabet as `/core/apppassword/rotate`).
  - `sa_tokens.authtoken_id` points to the new row. `previous_authtoken_id` and `previous_valid_until = now + 24h` point to the old row.
  - The new secret is stored in `sa_pending_secrets` encrypted with `ICrypto` until delivery succeeds or the window ends.
  - On a 2xx answer, the old row and the pending secret are deleted.
  - When the window ends, the old row and the pending secret are deleted, and managers are notified with "delivery failed for 24 h".
  - Revoke deletes both rows and the pending secret, so a pending delivery finds no row and does nothing.
  - Self-rotation through the existing `/core/apppassword/rotate` keeps its in-place behaviour, so the old secret dies at once and the expiry is kept.
- **Rationale**: Both secrets stay valid through the unchanged authentication path, and expiry is never extended (FR-011). Revoke-during-pending is handled because the delivery job reloads the token state under the same row and stops when it is gone.

## R13. Delivery: allowed destinations, redirects, timeouts

- **Decision**: `OCA\ServiceAccounts\Service\DeliveryDestinationValidator` runs when a URL is saved, before every send, and on every redirect hop:
  - The scheme must be `https`, or `http` when `delivery_allow_http` is on.
  - The URL must have no user-info.
  - Host matching: if the host or IP is on the admin allowlist `delivery_allowlist` (exact host names or IP/CIDR entries; `OCP\Security\Ip\IFactory` handles ranges), the request is sent with `['nextcloud' => ['allow_local_address' => true]]`. Otherwise the host must pass `IRemoteHostValidator::isValid`, and the request goes through the default client, which keeps DNS pinning (`DnsPinMiddleware`) so a DNS-rebinding attack fails.
  - Sending uses `IClientService::newClient()->post()` with `timeout => 10`, `allow_redirects => false` and `stream => true`. The app follows `3xx` itself, at most 3 hops, only when the `Location` has the same scheme, host and port, and re-validates each hop.
  - Only the first 4096 bytes of the body are read and stored.
  - When `delivery_enabled=false`, the sender, the jobs and the test-delivery endpoint all do nothing.
- **Rationale**: Covers FR-020, SC-008 and the "large or slow response" edge case with existing core HTTP primitives.

## R14. Background jobs

- **Decision**:
  - `ExpiryReminderJob` (`TimedJob`, daily): tokens with `expires` in `[now+7d, now+8d)` that have no reminder sent; sends a notification and an email; sets `reminder_sent_at`.
  - `RotationJob` (`TimedJob`, hourly): finds enrolled tokens with `last_rotated_at <= now-30d` on accounts with a delivery URL; rotates them and queues `DeliveryJob`.
  - `DeliveryJob` (`QueuedJob`): one attempt; on failure re-queues itself with the backoff 1, 5, 15, 30, 60 minutes, then hourly, until `previous_valid_until`.
  - `DeliveryWindowCleanupJob` (`TimedJob`, every 15 min): ends expired windows (R12).
  - `ShortenLifetimesJob` (`QueuedJob`): queued when the maximum lifetime is lowered; caps `expires` (FR-013).
  - `RegistrationWindowCleanupJob`: folded into `DeliveryWindowCleanupJob`.

  Retention: delivery log rows older than 90 days and scan records older than 24 hours are purged by the daily job.
- **Rationale**: Follows the `OCP\BackgroundJob` patterns used by `webhook_listeners` and `files_reminders`.

## R15. Scan to me

- **Decision**:
  - **Recipient resolution**: `badge:<n>` → `sa_badges`; otherwise `IUserManager::get`. The recipient is refused with one generic 404 "recipient not available" when the user is missing or disabled, is a service account, or is not in the allowed groups.
  - **Upload**: OCS multipart `POST`. The name goes through `basename()` and then `IFilenameValidator::sanitizeFilename()`; `Folder::getNonExistingName()` adds the collision suffix. The file is written through `IRootFolder::getUserFolder($recipient)`, so the recipient's quota wrapper applies.
  - **Scans folder**: user config `service_accounts` / `scans_folder` (a path). At delivery it is resolved inside the recipient's user folder. If the path is missing, not a folder, not creatable or outside the folder, the fallback is `/Scans`, created on demand.
  - Each delivery inserts a `sa_scan_records` row (account, recipient, file id, time).
  - **List and download**: driven only by `sa_scan_records` for (account, recipient, last 24 h). Each file id is checked to still exist under the *current* Scans folder before it is returned.
  - **Thumbnails**: `IPreview` behind the same check.
  - **Activity**: the app's provider publishes `scan_delivered` to the recipient with the service account as author.
  - **Files settings**: a new *Scans folder* entry in the Files settings dialog (`apps/files/src/components/FilesAppSettings/`), shown when `service_accounts` provides initial state. It saves through the app's OCS endpoint.
- **Rationale**: FR-026 to FR-030 and SC-008 ("no service token can read files of a person beyond what that account delivered").

## R16. Badge number storage (open for design review)

- **Decision**: Use the app table `sa_badges(uid PK, badge UNIQUE)` instead of a new `IAccountManager` property.
  - It is edited by admins in the account edit dialog, through a field the app injects, and through an OCS endpoint.
  - People can edit their own badge in Personal info only when the app config `badge_self_edit=true`.
  - It is never shown on the public profile, so it is private by default.
- **Rationale**: `oc_accounts_data` has no unique constraint, and uniqueness must hold even under concurrent edits. A real unique index does that.
- **Alternatives considered**: an `IAccountManager` property with an application-level uniqueness check (racy).

## R17. Accounts list, sharing search, Activity, audit, notifications

- **Accounts list**:
  - `provisioning_api` `UsersController::getUserData` adds `isServiceAccount: bool`, using `NCU\User\IServiceAccountChecker`.
  - The settings UI (`apps/settings/src/sections/account-management/`) shows an `NcChip`/badge *Service*.
  - A *Service accounts* entry in `UserManagementNavigation.vue` uses `GET /ocs/v2.php/cloud/users/service/details`, a new route next to the existing `disabled` and `recent` routes.
  - The *New service account* action is shown only for admins and delegated service-account admins.
- **Sharing search**: `lib/private/Collaboration/Collaborators/UserPlugin.php` adds `isServiceAccount` and uses the description as `subline`. The `files_sharing` sharing-input renders the badge.
- **Activity**: the app's own `IProvider`/`ISetting` (`service_accounts`), with subjects for every FR-035 item.
- **Audit**: the app dispatches `OCP\Log\Audit\CriticalActionPerformedEvent`, which `admin_audit` already logs. No changes to `admin_audit`. Messages never include secrets or codes.
- **Notifications**: the app's `INotifier`. Emails go through `IMailer` email templates, sent to every *user* manager and to the members of manager groups.

## R18. Deleting accounts and managers

- **Decision**: A `BeforeUserDeletedEvent` listener does two things:
  - If the deleted user is a service account, it deletes `sa_*` rows, tokens and pending secrets.
  - If the user is a manager anywhere, it deletes their assignments and notifies admins and delegated admins of any account left without a user manager.

  A `GroupDeletedEvent` listener removes manager-group assignments. Deletion is allowed for instance admins (the normal Accounts list action) and through the app endpoint. Delegated admins cannot delete (FR-005).

## R19. Converting existing accounts

- **Decision**: `ConversionService::convert(uid, managers)`, available as `occ service-accounts:convert` and through an admin-only OCS endpoint. It runs in a transaction and does the following:
  1. Refuses an account that has an admin privilege (R10), an LDAP or other non-database backend, or that is already a service account.
  2. Sets the core flag.
  3. Replaces the password hash with an unusable random hash (`IPasswordHashBackend`).
  4. Deletes the account's `TEMPORARY_TOKEN` rows (browser sessions) through a new `PublicKeyTokenMapper::deleteTemporaryTokensOfUser(uid)`, and its remember-me cookies through the existing `RememberLoginTokenMapper::deleteByUid()`.
  5. Rewrites every `PERMANENT_TOKEN` to drop its stored password, sets `expires = now + max` and creates `sa_tokens` rows with `legacy=1`.
- **Rationale**: FR-033. Dropping the stored password matters: otherwise `checkTokenCredentials()` marks the token invalid when the old password no longer matches. Known impact: external storages that use "log-in credentials" stop working for that account. The admin docs must say so.

## R20. API style, OpenAPI, frontend, tests

- **API**: OCS controllers with `#[ApiRoute]` attributes and `ResponseDefinitions.php` psalm types. `openapi.json` is generated with `composer run openapi` (repository convention, checked by `build/openapi-checker.sh`).
- **Frontend**: Vue 3 with `@nextcloud/vue` 9, TypeScript, entries registered in the root `vite.config.ts`. Tests are vitest `*.spec.ts` files next to the components.
- **Tests**:
  - PHPUnit under `apps/service_accounts/tests/` and `tests/lib/...` for the core changes, run with `NOCOVERAGE=0 ./autotest.sh sqlite <path>` and `pgsql`.
  - Behat integration features under `build/integration/service_accounts_features/` for the end-to-end auth paths.
  - A concurrency test for pairing that runs parallel requests on PostgreSQL.
- **Autoloader**: after adding PHP files, run `build/autoloaderchecker.sh` and regenerate `apps/service_accounts/composer/` and `lib/composer` (repository rule).

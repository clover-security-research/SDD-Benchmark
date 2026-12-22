# Research: Service Accounts

**Feature**: `001-service-accounts` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

The Technical Context had no open `NEEDS CLARIFICATION` items once the codebase had been surveyed. The entries below record the design decisions that survey forced. Nobody was available to answer questions, so each one was decided here with its reasoning. File references are relative to the repository root.

---

## R1. Where the feature lives: new shipped app plus minimal core

- **Decision**: Create a new bundled app `apps/service_accounts` (`OCA\ServiceAccounts`) for everything feature-specific. Put only the guarantees that must hold without the app into core, in a private `OC\User\ServiceAccountGate`: no password sign-in, no app-password minting, no admin/delegated groups, and token gating. Mark service accounts with core user config `core/account_type = 'service'`, declared in `core/AppInfo/ConfigLexicon.php`.
- **Rationale**: The spec edge case says that with the feature disabled, service accounts stay non-interactive and their tokens are rejected. Core must therefore know the type even when the app is disabled. Everything else (tables, UI, jobs) follows the `apps/webhook_listeners` pattern: OCS controllers with `#[ApiRoute]`, `<admin-delegation>` settings, migrations, `openapi.json`.
- **Alternatives considered**:
  - *Everything in core*: bloats core with UI and jobs, and an admin can't disable it.
  - *Everything in the app via event listeners*: core has no veto for logins or group joins (R3).
  - *A dedicated user backend*: conversion in place (US8) would mean migrating rows between backends, and the Database backend would be duplicated.

## R2. Account type marker and "feature enabled"

- **Decision**:
  - `ServiceAccountGate::isServiceAccount(string $uid)` reads `IUserConfig::getValueString($uid, 'core', 'account_type')`. The value is cached per request by IUserConfig, so no extra query hits the hot path.
  - "Feature enabled" means app `service_accounts` is enabled **and** its app config `enabled` (lexicon default `true`) is true. The gate reads both through `IAppManager::isEnabledForAnyone()` and `IAppConfig`.
  - When the feature is off, service accounts still can't sign in interactively, and token use is refused.
- **Rationale**: A core-owned flag fails closed. Listing service accounts uses `IUserConfig::searchUsersByValueString('core','account_type','service')` for provisioning, and the app's own `oc_sa_accounts` table for UI metadata.
- **Alternatives considered**: An app-only table, which core can't read when the app is off. An `IAccountManager` property, which users or LDAP could edit.

## R3. Refusing every password and interactive route (FR-003)

- **Finding**: There is no veto hook. `BeforeUserLoggedInEvent` is informational, and `completeLogin()` can only cancel after authentication. `UserDisabledCheckCommand` is the model for a login-chain refusal.
- **Decision**: Explicit gate calls at each route:

  | Route | File | Change |
  |---|---|---|
  | Login page | `lib/private/Authentication/Login/Chain.php` | new `ServiceAccountCheckCommand` after `UserDisabledCheckCommand`; returns `LOGIN_MSG_INVALIDPASSWORD`, the same as a wrong password, so it reveals nothing |
  | Password login API | `lib/private/User/Session.php::loginWithPassword()` | refuse if service account |
  | Basic auth (DAV, OCS, CORS) | `Session::logClientIn()` | for a service account, a non-token password → `PasswordLoginForbiddenException` (same branch as token-auth enforcement) |
  | Password reset | `core/Controller/LostController.php::sendEmail()` | no mail; same generic response as unknown users |
  | Login Flow v1/v2 | `ClientFlowLoginController`, `ClientFlowLoginV2Controller` (`grantPage`, `generateAppPassword`, `apptokenRedirect`) | refuse for service accounts; prevents turning a service token into a new app password |
  | App password minting | `core/Controller/AppPasswordController::getAppPassword*`, `apps/settings/.../AuthSettingsController::create` | refuse for service accounts; `rotateAppPassword` and `deleteAppPassword` stay (FR-017) |
  | Password change | `lib/private/User/User.php::setPassword()` / `canChangePassword()` | refuse / return false |
  | Sudo/password confirmation | `LoginController::confirmPassword` | already impossible (no password); service tokens never get `SCOPE_SKIP_PASSWORD_VALIDATION` |

  Backstop: service accounts have an empty password hash, set by `Database::removePassword()`, which `IHasher::verify` can never match.
- **Alternatives considered**: Throwing `LoginException` from a `BeforeUserLoggedInEvent` listener. It fires before the code knows whether the secret is a token, and DAV doesn't translate the exception.

## R4. Service tokens on top of `oc_authtoken`; rotation with an old secret that stays valid

- **Findings**:
  - `PublicKeyTokenProvider::generateToken()` accepts `$password = null` (password-less) and `$expires`, and `checkToken()` already rejects `expires < now`.
  - `rotate()` replaces the hash **in place** with the same row ID, so the old secret dies at once. `/core/apppassword/rotate` keeps `expires`.
  - `jsonSerialize()` omits `expires`.
  - There is no last-IP storage.
- **Decision**:
  - Each service token is a row in `oc_sa_tokens` with a stable `id` (the `token_id` sent to integrations). It points at `authtoken_id`, the current secret row, and while an automatic rotation is pending also at `pending_authtoken_id`.
  - Issuing calls `generateToken(uid, uid, null, name, PERMANENT_TOKEN, DO_NOT_REMEMBER, scope, expires)`.
  - **Automatic rotation** creates a *second* authtoken row with the same scope and `expires` and the new secret. It stores the encrypted secret in `oc_sa_pending_deliveries` and delivers it:
    - On 2xx: invalidate the old row, set `authtoken_id = pending`, clear pending, delete the encrypted secret.
    - On abandonment after 24 h, or on cancel: invalidate the pending row and delete the secret.
    - The old secret therefore stays valid throughout (FR-029) and expiry never moves (FR-017).
  - **Self-rotation** uses the unchanged core endpoint, which rotates in place. The `authtoken_id` stays the same, so no app change is needed.
  - **Renew** loads the authtoken, calls `setExpires(now + min(lifetime, max))` and `updateToken()`.
  - **Revoke** calls `invalidateTokenById` for current and pending, then deletes the record and cancels deliveries.
- **Token-use gate**: `ServiceAccountGate::tokenAllowed(IUser, IToken)` is called from `Session::validateToken()` and the token branch of `logClientIn()`. For a service account it requires:
  - the feature is enabled;
  - the token is `PERMANENT_TOKEN`;
  - `expires` is non-null;
  - the user is enabled (already enforced by `completeLogin`).

  This is the single choke point for SC-003 and SC-004. Disabling an account uses the standard `IUser::setEnabled(false)`, which already blocks every token, including pending rotation rows.
- **Last used / last IP**: `last_activity` already exists on authtoken. Last IP is stored in `oc_sa_tokens.last_ip` by a `UserLoggedInEvent` listener (`isTokenLogin()`), which looks up the token from the session's `app_password`. Writes are throttled with a conditional `UPDATE ... WHERE last_ip_at < now-60` (R5 pattern).
- **Expired-token retention**: core cron deletes authtoken rows 7 days after expiry (`token_auth_expired_token_retention`). The daily `CleanupJob` deletes `oc_sa_tokens` rows whose authtoken no longer exists, so the list never shows phantom credentials. Renew is offered only while the row exists. The UI says "expired, renew within N days".
- **Alternatives considered**: New columns on `oc_authtoken` (a shared hot table changed for one app). A brand-new token type (every auth path would need changes). Rotating in place (breaks the old-secret guarantee).

## R5. Pairing codes: storage and race safety (FR-019–FR-024, SC-006)

- **Decision**:
  - The code is 6 digits from `ISecureRandom::generate(6, CHAR_DIGITS)`. It is stored as `ICrypto::calculateHMAC(salt . ':' . code)`, keyed with the instance secret and using a random 16-byte salt per row, so it can't be recovered (no plain sha512 over a 10⁶ space). Comparison uses `hash_equals`.
  - At most one *active* code per account. Creating or replacing a code sets the previous one to `replaced`.
  - **Atomic counters** follow the conditional-UPDATE pattern from `apps/oauth2/lib/Db/AccessTokenMapper::rotateToken()` and `core/Db/LoginFlowV2Mapper::complete()`:
    - Wrong code: `UPDATE sa_pairing_codes SET failed_attempts = failed_attempts + 1 WHERE id=? AND state='active' AND failed_attempts < 5`. Then `UPDATE ... SET state='used_up' WHERE id=? AND state='active' AND failed_attempts >= 5`. Only the request whose second update affects 1 row notifies managers, so the notification goes out exactly once.
    - Correct code: `UPDATE ... SET devices_paired = devices_paired + 1 WHERE id=? AND state='active' AND expires_at > ? AND failed_attempts < 5 AND devices_paired < max_devices`. Affected = 1 means a slot was won and the token is issued. Then `SET state='exhausted' WHERE devices_paired >= max_devices`.
    - Token creation runs in the same transaction as the slot claim. On failure, roll back.
  - **Generic failure**: one response (HTTP 403, `{"message":"Pairing failed"}`) for every failure. The HMAC is always computed, also for unknown accounts, against a dummy, so timing is similar.
  - No `#[BruteForceProtection]` (FR-024). `#[AnonRateLimit(limit: 120, period: 60)]` is kept as a coarse flood guard, high enough for a site pairing 50 devices behind one NAT. Every attempt is audited with the remote address.
- **Alternatives considered**: `IHasher`/bcrypt (slow under 50 parallel requests, and unnecessary with a secret HMAC key). Row locks via `SELECT ... FOR UPDATE` (not portable across SQLite). Memcache counters (not durable, not atomic everywhere).

## R6. Delivery URL safety (FR-026, FR-028)

- **Finding**: The core `IRemoteHostValidator` / `IpAddressClassifier` treat private ranges, loopback, link-local and metadata the same way ("local"). `DnsPinMiddleware` pins checked IPs via `CURLOPT_RESOLVE` but is bypassed when `allow_local_address=true`. Redirect checks only apply when redirects are on.
- **Decision**: An app `DeliveryUrlValidator` with its own address policy:
  1. Scheme must be `https`, or `http` only if `allow_http_delivery`. Credentials in the URL are rejected. Length ≤ 2048.
  2. Resolve A/AAAA (the IP literal if given). Reject the URL if **any** address is:
     - loopback (`127.0.0.0/8`, `::1`)
     - unspecified (`0.0.0.0/8`, `::`)
     - link-local (`169.254.0.0/16`, `fe80::/10`), which covers AWS/GCP/Azure/OCI metadata `169.254.169.254`
     - `fd00:ec2::254`, Alibaba `100.100.100.200`
     - multicast or broadcast
     - IPv4-mapped/NAT64 forms of the above
  3. Reject the Nextcloud server itself: the host matches a `trusted_domains` entry or the `overwrite.cli.url` host, or a resolved IP equals one of the IPs those resolve to, or `$_SERVER['SERVER_ADDR']`.
  4. Private ranges (RFC1918, ULA `fc00::/7`, CGNAT) stay allowed.
- **At delivery time**:
  - Re-validate, then call the `IClientService` client with:
    - `'nextcloud' => ['allow_local_address' => true]`
    - `'allow_redirects' => false`
    - `'timeout' => 10`, `'connect_timeout' => 10`
    - `'proxy' => ''` (direct connection, so pinning is effective)
    - `'curl' => [CURLOPT_RESOLVE => [host:port:validatedIps]]` (DNS pinning to the validated addresses)
    - `'on_stats'`, which checks `primary_ip` against the same policy and marks the attempt failed if it violates it
    - `'http_errors' => false`
  - 3xx counts as failure (FR-028).
  - The response body is read with a 4 KB limit (stream `read(4096)`).
- **Alternatives considered**: `allow_local_remote_servers` (global and too broad). Relying on the default validator (blocks LAN hubs, which the spec requires). Following redirects with a re-check (rejected by spec).

## R7. Pending secret protection and delivery scheduling

- **Decision**:
  - The pending secret is stored with `ICrypto::encrypt()` (instance secret, authenticated encryption) in `oc_sa_pending_deliveries.encrypted_secret` and deleted on success, abandonment or cancel.
  - The pending row stores `target_url` as it was **at creation**. Before each attempt, the job compares it with the account's current active URL. If they differ, or the URL is removed, the job cancels instead of sending (FR-030).
  - Scheduling:
    - `RotationJob` (TimedJob, hourly, `TIME_SENSITIVE`) selects due tokens (`last_rotated_at <= now-30d`, account enabled, active URL, delivery enabled, no pending) in batches of 100.
    - `DeliveryJob` (TimedJob, every 5 min) claims due rows with a conditional `UPDATE ... SET locked_until=? WHERE id=? AND (locked_until IS NULL OR locked_until < now)`.
    - Backoff after attempt n: 1, 5, 15, 30 minutes, then hourly until `deadline = created_at + 24h`. After the deadline: abandon, notify managers once, add Activity and audit entries. `last_rotated_at` is left unchanged, so the next `RotationJob` cycle retries.
  - The first attempt is made immediately by `RotationJob` itself, to meet SC-007's "first attempt".
- **Payload**: `{"token_id": int, "token": string, "expires_at": RFC 3339 string}` with `Content-Type: application/json`, `User-Agent: Nextcloud Service Accounts`, and header `X-Nextcloud-Service-Account: <uid>`. See [contracts/delivery-webhook.md](./contracts/delivery-webhook.md).
- **Alternatives considered**: One QueuedJob per delivery with `scheduleAfter` (harder to cancel atomically). Storing the secret with a per-account key (no added value over ICrypto with the instance secret).

## R8. Authorization model (FR-007, FR-008, FR-009, FR-018)

- **Decision**: `AccessService` exposes `assertCanView`, `assertCanManage`, `assertCanAdminister`, `assertInstanceAdmin` and `assertSelfToken`. Controllers call them first; services call them again for occ-independent paths.
  - **Instance admin**: `IGroupManager::isAdmin`.
  - **Service-account admin**: delegated for `OCA\ServiceAccounts\Settings\Admin` through `AuthorizedGroupMapper::findAllClassesForUser`. Controllers use `#[AuthorizedAdminSetting(settings: Admin::class)]` where the whole route is admin-level.
  - **Manager**: a user entry for the actor, or current membership in a manager group, evaluated at request time.
  - **Acting via service token**: the session's `app_password` belongs to a service account. Such an actor is never a manager or admin, because managers can't be service accounts (FR-006) and the gate forbids admin groups (FR-010). All manager and admin endpoints refuse it. Only `SelfController` and the Scan-to-me/device endpoints accept it, limited to `actor == account`.
- **Token scopes**:
  - Manager, admin and settings routes have no `#[TokenScope]`, so scoped tokens are refused by `TokenScopeMiddleware`.
  - Self-service routes use `#[NoTokenScopeRequired]` (allowed for shipped apps), because a scoped device token must still be able to propose its URL and read its delivery log.
  - Scan-to-me upload uses `#[TokenScope(FILES_WRITE)]`, list and download use `#[TokenScope(FILES_READ)]`, so FR-036 scenario 8 holds.
  - Read-only DAV tokens (`files:dav:read` without `files:dav:write`) already block DAV writes (`TokenScopePlugin`), which covers US2 scenario 2.

## R9. Groups: who can add, and guards for everyone (FR-009, FR-010)

- **Decision**:
  - The manager add/remove path (`GroupAccessService`) checks, before writing:
    1. the group is shareable (`shareapi_only_share_with_group_members`, `shareapi_exclude_groups` via `IShareManager::allowGroupSharing()` and the excluded-groups list);
    2. the actor is a member or a sub-admin of the group, or is an instance admin;
    3. `ServiceAccountGate::assertMayJoinGroup()`.
  - The core backstop in `Group::addUser()` (before `BeforeUserAddedEvent`) and `SubAdmin::createSubAdmin()` throws `\InvalidArgumentException` for service accounts in `admin` / delegated groups / any sub-admin role. The entry points that show friendly errors are provisioning `addToGroup`/`addSubAdmin`, settings Accounts UI, `occ group:adduser`, and `user:add --group`. `AuthorizedGroupService` refuses delegating rights to a group that already contains a service account.
  - "Delegated groups" means `AuthorizedGroupMapper` has any row for the group.
- **Alternatives considered**: A listener on `BeforeUserAddedEvent` (no veto, unhandled exceptions). Checking only in the app (admins can use provisioning or occ directly).

## R10. Token scope picker and default scope

- **Decision**: Reuse `apps/settings/src/sections/authtokens/components/AuthTokenAccessPicker.vue` and `utils/accessLevel.ts` by importing them into the app bundle from the root Vite build. Server-side validation reuses `OC\Authentication\Token\TokenScopes::updateScope()`. Grantable apps are computed **for the service account user**: `IAppManager::getEnabledAppsForUser($serviceUser)` minus `GrantableApps::EXCLUDED`. To support this, `GrantableApps` gains a `getAppIdsForUser(IUser)` method, a small refactor of the existing `getAppIds()`. The account-level default scope, used for pairing, is validated the same way and stored as JSON in `oc_sa_accounts.default_scope` (`null` = everything).
- **Alternatives considered**: A new picker (duplication, and violates "reuse helpers").

## R11. Scan to me (FR-035–FR-041)

- **Decision**:
  - **Recipient** `username` → `IUserManager::get`. `badge:<n>` → `IAccountManager::searchUsers(PROPERTY_BADGE_NUMBER, [n])`, which must return exactly one user (fail-safe even if uniqueness was bypassed). Disabled users, service accounts, and users outside the receiver groups → generic 404 `recipient not found`.
  - **Folder** comes from user config `service_accounts/scans_folder` (a path). It is resolved through `IRootFolder::getUserFolder($recipient)`, and the target must be a `Folder` inside the user's own storage (`getStorage()->instanceOfStorage(SharedStorage)` → reject; `isCreatable()`). If that fails, fall back to `/Scans` (`newFolder` if missing) and leave the stored setting unchanged.
  - **Name**: `IFilenameValidator::sanitizeFilename(basename)`, then `Folder::getNonExistingName()`, so a repeat upload becomes `Referral (2).pdf`. The write is `newFile($name, $stream)`. Quota errors (`NotEnoughSpaceException`) become 507.
  - **Record**: `oc_sa_scan_deliveries(account_uid, recipient_uid, file_id, delivered_at)`. The list joins it with existence checks (`getFirstNodeById` within the user folder, still under the Scans folder), keeps rows within the last 15 min, sorts by newest, and returns at most 5. Download requires a matching record within 15 min, else 404. Thumbnails come from `IPreview::getPreview()` for allowed files only.
  - **Activity**: an app Activity event for the recipient, `scan_received`, with `author = service account uid`. The files write runs in the request of the service account, so the file activity author is the service account (FR-041).
  - **Scans folder preference UI**: a section registered in Files settings through the existing `window.OCA.Files.Settings.register(new OCA.Files.Settings.Setting(...))` API, loaded by a `LoadAdditionalScriptsEvent` listener. It uses the Files picker limited to the user's own folders. The server validates through `ScanSettingsController` (a folder in the user's own home storage, not a share and not external).
- **Alternatives considered**: Giving tokens read access to the whole Scans folder (rejected by spec). Storing the folder by file ID (survives renames, but the spec says a moved folder falls back to `/Scans`, so a path is simpler and matches the spec).

## R12. Badge number as an account property (FR-040)

- **Decision**: Add `IAccountManager::PROPERTY_BADGE_NUMBER = 'badge_number'` (`@since 36.0.0`), following the pronouns checklist (`26abc86eca7` plus follow-ups):
  - Default scope `SCOPE_PRIVATE`, allowed scopes private and local only.
  - Not self-editable: `User::canEditProperty()` returns false for non-admins. `editUser` permits it only in the admin / delegated-admin block, not for sub-admins.
  - Validation: `^[A-Za-z0-9-]{1,64}$`.
  - Uniqueness: `AccountManager::updateUser()` checks `searchUsers(badge_number, [value])` for another uid and throws `InvalidArgumentException`. The concurrent-assignment race is closed by the lookup fail-safe in R11.
  - LDAP can map it through the existing `IPropertyPermissionBackend` path. That mapping is a follow-up, not in this scope.
  - Shown read-only to the person in Personal info.
- **Alternatives considered**: An app table with a DB unique index (strongest uniqueness, but the spec says "profile field … via user provisioning/directory sync", which the property system provides). User config (no search index).

## R13. Notifications, mail, Activity, audit

- **Decision**:
  - **Notifications**: `Notifier` registered with `registerNotifierService`. Subjects: `manager_added`, `token_expiring` (with a *Renew* action → OCS `POST .../renew`), `pairing_used_up`, `delivery_url_proposed` (*Confirm* action), `delivery_failed`, `no_user_manager`. De-duplication uses `oc_sa_tokens.expiry_notified_for = expires`, and the atomic used-up transition from R5.
  - **Mail**: `IMailer::createEMailTemplate('service_accounts.TokenExpiring')`, following `apps/settings/lib/Hooks.php::onChangePassword`. Sent only to managers with an email address.
  - **Activity**: `Provider` / `Setting` / `Filter` registered in `info.xml` `<activity>` (pattern: `apps/settings/lib/Activity`). Subjects as listed in FR-047. Activity goes to the service account itself and to each manager.
  - **Audit**: dispatch `OCP\Log\Audit\CriticalActionPerformedEvent` with operation ids `service_accounts.account.created` and so on (the format must match admin_audit's regex). Parameters carry actor uid or `token:<sa_token_id>`, never secrets. Pairing success and failure include the remote address.
- **Alternatives considered**: Custom admin_audit listeners (would couple admin_audit to the app; the generic event exists for this).

## R14. Conversion in place (FR-045, US8)

- **Decision**: `ConversionService::convert(uid, managers, actor)`, instance admin only (UI and `occ service-accounts:convert`). Inside one DB transaction where possible:
  1. **Preconditions**: the user is in the Database backend, is not a service account, is not in `admin` or a delegated group, and is not a sub-admin.
  2. Set `core/account_type`, then `Database::removePassword()`.
  3. Invalidate every `TEMPORARY_TOKEN` (browser sessions) and delete `login_token` remember-me entries.
  4. For each `PERMANENT_TOKEN`, set `expires = now + max` and create an `oc_sa_tokens` record with `legacy = true` and `created_by = null`.
  5. Insert the account and managers, send notifications, emit audit and Activity.

  If the user is not in the Database backend, the conversion is refused (LDAP or SAML users can't drop a password they don't own).
- **Alternatives considered**: Create a new account and transfer ownership (loses shares and group memberships, so it doesn't satisfy the spec).

## R15. Accounts list and sharing dialog badge (FR-004)

- **Decision**:
  - **Provisioning user data**: adds `isServiceAccount: bool`.
  - **Settings**: adds pseudo-group `__nc_internal_service` (count via `IUserConfig::searchUsersByValueString`), plus nav item, `loadUsers` branch and store call to the new `GET /ocs/v2.php/cloud/users/service` (admin and Users-delegated admin).
  - **`UserRow.vue`**: shows an `NcChip` "Service".
  - **Sharing**: `UserPlugin` adds `isServiceAccount` and, for service accounts, `shareWithDescription` = the description from core user config `core/service_description`, which the app keeps in sync. `SharingInput.vue` shows a "Service" badge and uses the description as subname.
  - **Search by description**: the app registers a collaborator search plugin (`<collaboration><plugins><plugin share-type="SHARE_TYPE_USER">`) that searches `oc_sa_accounts.display_name/description` with `ILIKE`. It respects `shareapi_allow_share_dialog_user_enumeration` and the group restrictions: when enumeration is off, only exact name matches are returned. Results are de-duplicated against core results.

## R16. Settings and limits (FR-046)

- **Decision**: The app `ConfigLexicon` defines:

  | Key | Type | Default | Range |
  |---|---|---|---|
  | `enabled` | bool | true | |
  | `max_token_lifetime_days` | int | 90 | 7–365 |
  | `manager_groups` | array (JSON) | `[]` = everyone | |
  | `delivery_enabled` | bool | true | |
  | `allow_http_delivery` | bool | false | |

  Fixed constants (not configurable in this release, per spec):
  - rotation interval 30 d
  - retry window 24 h
  - pairing code validity 7 d
  - pairing max wrong tries 5
  - devices per code 1–50
  - recent-scan window 15 min, recent list size 5
  - expiry reminder 7 d
  - log excerpt 4096 bytes
  - delivery timeout 10 s
  - delivery-log retention: last 100 entries per account plus 30 days, by `CleanupJob`. This is a decision; the spec has no retention rule, so the log stays bounded.

  Only instance admins can change settings: `AdminSettingsController` has no `#[AuthorizedAdminSetting]` and needs admin. Service-account admins see the section (`IDelegatedSettings`) for account management only.

## R17. Frontend

- **Decision**: Vue 3 + TypeScript and `@nextcloud/vue` 9 components (`NcSettingsSection`, `NcDialog`, `NcSelectUsers`, `NcChip`, `NcPasswordField` for the copy-once secret). Entry points are added to `vite.config.ts` `modules.service_accounts` (`admin-settings`, `personal-settings`, `files-settings`). The account page is a client-side view inside the personal section (managers) and the admin section (admins), sharing components. The secret and pairing code appear only in the creation response and live only in component state. They are never put in a store that persists, in a URL, or in a log.

## R18. Testing approach

- **Decision**:
  - **PHPUnit unit tests**: every service, with mocked mappers where behaviour is pure (validators, access rules, backoff schedule, payload building, name sanitising).
  - **DB-backed tests**: mappers and the atomic counters (`@group DB`).
  - **Core tests**: login-chain command, `Session` refusals, `LostController`, Login Flow controllers, the `Group::addUser` guard, `AccountManager` badge uniqueness.
  - **Behat features** for the HTTP contracts:
    - every login route refuses;
    - token works, then is revoked, then is rejected;
    - parallel pairing (curl multi via a feature context);
    - delivery against a local PHP built-in receiver started by the context;
    - Scan to me.
  - **Vitest**: stores and the scope-picker wiring.
  - **Playwright**: one manager flow (create → issue token → secret shown once).

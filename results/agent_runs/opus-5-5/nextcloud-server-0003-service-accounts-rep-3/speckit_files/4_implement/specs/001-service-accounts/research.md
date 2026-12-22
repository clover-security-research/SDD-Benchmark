# Research: Service Accounts

**Feature**: `001-service-accounts` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available for questions. Each decision below was taken from the spec, the PRD deviations recorded in the spec's *Assumptions*, and the code in this checkout. Code references point at the files that were inspected.

---

## R-01 Where the feature lives

- **Decision**: A new shipped app `apps/service_accounts` (namespace `OCA\ServiceAccounts`, table prefix `svcacc_`) plus small, generic core hooks (see [contracts/core-changes.md](./contracts/core-changes.md)).
- **Rationale**: The spec's Assumptions say "new bundled app plus small core changes". The app can be delegated (`<admin-delegation>` in `info.xml`, as in `apps/webhook_listeners/appinfo/info.xml`). Core hooks stay feature-agnostic, so other backends can use them too (for example LDAP technical accounts).
- **Alternatives considered**: Putting everything in core was rejected because it is too large and cannot be disabled. Putting everything in the app was rejected because the app cannot block token-as-password login on the login page or Login Flow v2 (see R-03).

## R-02 How a service account is represented: dedicated user backend

- **Decision**: `ServiceAccountsBackend extends OCP\User\Backend\ABackend` implements `ICreateUserBackend`, `IGetDisplayNameBackend`, `ISetDisplayNameBackend`, `ICountUsersBackend` and the new `INonInteractiveBackend`. The enabled state stays in core user preferences, as for the Database backend. It does **not** implement `ICheckPasswordBackend`, `ISetPasswordBackend`, `IPasswordConfirmationBackend` or `IPasswordHashBackend`. Its rows live in `svcacc_accounts` (see [data-model.md](./data-model.md)). `IUser::getBackendClassName()` returns `ServiceAccounts`.
- **Rationale**:
  - Without a password backend, `IUserManager::checkPassword()` can never succeed for the account. That holds for the login page (`UidLoginCommand`), email login (`Session::logClientIn` → `getByEmail` → `loginWithCredentials`), WebDAV basic auth with a password, and `confirmPassword`.
  - `IUser::canChangePassword()` is false, so `LostController` refuses resets with its existing generic response and `occ user:resetpassword` refuses too.
  - Home directory, quota, shares, groups and Activity all key on the uid, so nothing else changes.
  - FR-004 keeps holding when the feature is disabled (spec edge case), because the backend is still registered while the app is enabled. Disabling the app makes the users unknown, which is also non-interactive.
- **Conversion (US7)**: inside a DB transaction, insert the `svcacc_accounts` row with the same uid, display name and the description given by the admin, then delete the `oc_users` row through `OC\User\Database` (`deleteUser` would also delete data, so use a direct mapper delete on `users`). After that, clear the user-manager cache. This is only allowed for users on `OC\User\Database`. LDAP and other backends are refused with a reason.
- **Alternatives considered**: Considered a flag (`svcacc` user preference) on Database users plus guards in every password path. Rejected: there are many paths (login, email login, reset, `occ`, provisioning `editUser password`, `PasswordConfirmationRequired`) and missing one means takeover. Also considered a random, undisclosed password on a Database user. Rejected because it is still a password: admins could reset it and the spec forbids one.

## R-03 Refusing interactive sign-in: `INonInteractiveBackend`

- **Decision**: Add `OCP\User\Backend\INonInteractiveBackend` (marker, `@since 36.0.0`) and a helper `OC\User\User::isInteractive()`. It is enforced in:
  1. `OC\Authentication\Login\Chain`: a new `NonInteractiveUserCheckCommand` after `UidLoginCommand` (beside `UserDisabledCheckCommand`). It returns `LoginResult::failure(LoginController::LOGIN_MSG_INVALIDPASSWORD)`, the same message as wrong credentials.
  2. `OC\User\Session::login()`: refuses the token-as-password branch for non-interactive users, so a service token cannot be turned into a cookie session on the login page.
  3. `Session::createSessionToken()` and the remember-me cookie path: refuse.
  4. `ClientFlowLoginController` and `ClientFlowLoginV2Controller` grant steps: refuse with the generic page. They already require a session, so this is defence in depth.
  5. A new core security middleware `NonInteractiveUserMiddleware` turns any `TemplateResponse` for a non-interactive user into 403. This mirrors the `afterController` in `TokenScopeMiddleware`, so a service token can never render the web UI (FR-017 "obtain a browser session").
- **Rationale**: These points are exactly where `Session::logClientIn` and `login()` currently accept app tokens (`lib/private/User/Session.php:445` ff.). Basic and Bearer auth with an app token for OCS and WebDAV (`tryTokenLogin`, `tryBasicAuthLogin` with a token) keep working, because that is how service tokens are used.
- **Alternatives considered**: Considered a `BeforeUserLoggedInEvent` listener that throws. Rejected: the event cannot carry a refusal reliably, it also fires for token logins, and the response would differ from invalid credentials.

## R-04 Service tokens = core app passwords with metadata

- **Decision**: Issue tokens through `IProvider::generateToken($secret, $uid, $uid, null, $name, PERMANENT_TOKEN, DO_NOT_REMEMBER, $scope, $expires)`. The secret is 72 chars `[A-Za-z0-9]` (same as `AppPasswordController`), `password = null`, and scope uses the existing `TokenScopes` blob (`updateScope` with `GrantableApps`). The default scope *Everything this account can reach* is `scope = null`, which means full filesystem access. Metadata goes in `svcacc_token_meta (token_id PK)`.
- **Reused behaviour**: Expiry is checked in `PublicKeyTokenProvider::checkToken`. Revoke uses `invalidateTokenById`. Disabled users are rejected (`Session` checks `isEnabled()` on every token login). Scope enforcement uses `TokenScopeMiddleware`. Expired tokens are kept 7 days (`token_auth_expired_token_retention`, default 7 d), which matches "*Renew* offered 7 days after expiry". Renew within that window updates `expires` on the existing row. If an admin shortened the retention, renewal of rows already gone is impossible, and the UI drops them.
- **Disable/enable (FR-007)**: `IUser::setEnabled(false)`. Core rejects every token for disabled users on the next request (SC-004). However, `Session::checkTokenCredentials` (`lib/private/User/Session.php:764`) currently **deletes** a token used by a disabled user, which would break "re-enabling restores credentials". Core change: for users whose backend implements `INonInteractiveBackend`, a disabled user's token is rejected but not deleted (see [contracts/core-changes.md](./contracts/core-changes.md) C-4). Pending deliveries are cancelled and the jobs skip disabled accounts.
- **Converted accounts' app passwords**: the same method re-checks a stored login password against the backend every 5 minutes. Conversion calls the new `IProvider::clearPassword()` on every kept token, so legacy credentials keep working after the backend switch (C-5).
- **Note on `token_auth_token_retention`**: `invalidateOldTokens` deletes permanent tokens that have not been used for 365 days. Service tokens always expire within ≤ 365 days (max lifetime ≤ 365), so this cannot remove a valid token early unless the admin lowers the retention. The admin settings page warns when that system value is below the maximum token lifetime.
- **Alternatives considered**: A separate token store and authentication backend was rejected because it duplicates hardened code and would miss WebDAV, OCS and scope enforcement.

## R-05 Rotation without knowing the old secret

- **Decision**: Add `IProvider::replaceSecret(IToken $token, string $newTokenId): IToken`. It is allowed only when the token has no stored password (`password === null`). It generates a fresh key pair encrypted with the new secret, sets the new hash, invalidates the cache entry of the old hash, and keeps id, name, scope, expiry and type. Automatic rotation flow:
  1. `RotationJob` creates `svcacc_pending_delivery` with the **new secret encrypted** (`ICrypto::encrypt`).
  2. `DeliveryAttemptJob` posts it.
  3. On 2xx it calls `replaceSecret()`, sets `last_rotated_at`, and deletes the pending row.
  4. If 24 h pass without success, the pending row is deleted (FR-031/032).
- **Rationale**: The new secret only has to work *after* a successful delivery (spec US5-1), so no dual-secret window is needed. The previous secret simply stays the token's secret until success, and the existing hash lookup stays single-row.
- **Integration-initiated rotation** (`POST /ocs/v2.php/core/apppassword/rotate`) already keeps the same row (expiry, name, scope) (`core/Controller/AppPasswordController.php:166`). The app detects it through the stored `token_hash_seen` in `svcacc_token_meta`: when `RotationJob` sees a different hash it sets `last_rotated_at = now`. This needs no core event. If a pending delivery exists for that token, it is cancelled, because its secret would overwrite the integration's choice.
- **Alternatives considered**: Calling `rotate()` with the old secret is impossible, because only the hash is stored. Keeping both secrets valid with a second `oc_authtoken` row was rejected because it doubles the credentials and complicates revoke.

## R-06 Service-token restrictions (FR-017)

- **Decision**: A global AppFramework middleware `ServiceTokenRestrictionMiddleware` (registered with `registerMiddleware(…, global: true)`). When the session user is a service account (backend check) and the request is token-authenticated (`session app_password`), it allows only:
  - routes of `service_accounts` tagged with the app-internal attribute `#[AllowServiceToken]` (the self API, Scan to me);
  - `core.AppPassword.rotateAppPassword` and `deleteAppPassword`;
  - every other route **not** in a deny-list. The deny-list covers `provisioning_api` user/group editing (`UsersController::editUser`, `addToGroup`, `removeFromGroup`, `addSubAdmin`, avatar), `settings` `AuthSettings`, `ChangePassword`, `PersonalSettings`, `core.AppPassword.getAppPassword*`, `core.ClientFlowLogin*`, `core.Avatar.postAvatar`/`deleteAvatar`, and every `service_accounts` manager/admin route.
  WebDAV file access is unaffected. The manager/admin controllers also check `AccessService::requireHumanManager()` themselves (defence in depth).
- **Rationale**: Account settings, managers, groups and Scan to me options are app routes and are already blocked by role checks. Core self-service routes that change the account are the ones that need the deny-list. `AppPasswordController::getAppPassword` already refuses app-password sessions, and `AuthSettingsController::create` requires strict password confirmation, which a passwordless account can never pass. The middleware makes this explicit and testable.
- **Alternatives considered**: An allow-list of all OCS routes was rejected because it would break legitimate integrations (Talk bots, Deck, Tables) that a full-scope token is meant to reach. Narrowing through token scopes is already available to managers.

## R-07 Roles and access resolution

- **Decision**: `AccessService` resolves, per request, one of: `instanceAdmin` (`IGroupManager::isAdmin`), `saAdmin` (member of a group authorised for `OCA\ServiceAccounts\Settings\Admin` through `IDelegatedSettings` / `AuthorizedGroupMapper`), `manager` (direct row in `svcacc_managers` of type `user`, or current membership of a manager group), or `self` (a token of the account). Admin endpoints use `#[AuthorizedAdminSetting(settings: Admin::class)]`. Manager endpoints use `#[NoAdminRequired]` plus an explicit `AccessService` check *before* any read or write. A non-manager gets the same 404 as for a nonexistent account (US2-8).
- **saAdmin restrictions (FR-002)**: The app's endpoints act only on `svcacc_accounts` uids. The admin delegation grants nothing in provisioning_api, because delegation is per settings class and provisioning_api checks admin or sub-admin.
- **Manager eligibility (FR-006)**: The candidate must be a personal account (backend ≠ ServiceAccounts), enabled, and if `manager_groups` is set, a member of one of those groups. Group managers are allowed, but at least one *user* manager is required at creation and when managers are edited.

## R-08 Group access by managers (FR-008)

- **Decision**: `GroupAccessService::add($account, $gid, $actor)`:
  - refuse `admin`;
  - refuse groups that hold delegated admin settings (`AuthorizedGroupMapper::findAll()` gids);
  - refuse when the account would become a sub-admin (never offered);
  - for non-admins: require `IGroupManager::isInGroup($actor, $gid)` **and** the group must pass sharing rules (`shareapi_only_share_with_group_members_exclude_group_list`, `shareapi_exclude_groups` via `IShareManager::...`).
  A listener on `OCP\Group\Events\BeforeUserAddedEvent` / `SubAdmin` events blocks other paths too: a service account can never join `admin` or become a sub-admin, whoever asks (also provisioning_api).
- **Rationale**: Prevents privilege escalation, as recorded in the spec Assumptions.

## R-09 Pairing codes and concurrency (FR-018–024)

- **Decision**:
  - The code is 6 digits from `ISecureRandom` and is shown once, plus on the printable setup sheet rendered client-side.
  - It is stored as `hash_hmac('sha256', code, secret . ':' . account_uid . ':' . code_id)`, which needs the instance `secret` to brute-force offline (FR-024 "cannot be read back").
  - There is one row per account with `state = active`. Creating a new code sets the old one to `replaced` in the same transaction.
  - Pairing request steps:
    1. Look up the account and active code. If either is missing, run a dummy HMAC to equalise timing and return a generic failure.
    2. **Atomically reserve a guess slot**: `UPDATE svcacc_pairing_codes SET in_flight = in_flight + 1 WHERE id = ? AND state = 'active' AND expires_at > ? AND wrong_tries + in_flight < 5`. If 0 rows are affected, return a generic failure without comparing.
    3. Compare with `hash_equals`.
    4. If wrong: `UPDATE … SET wrong_tries = wrong_tries + 1, in_flight = in_flight - 1 WHERE id = ?`, then `UPDATE … SET state = 'used_up' WHERE id = ? AND state = 'active' AND wrong_tries >= 5`. Only the request whose update affected a row notifies managers.
    5. If correct: `UPDATE … SET devices_paired = devices_paired + 1, in_flight = in_flight - 1 WHERE id = ? AND state = 'active' AND devices_paired < device_count`. If 0 rows are affected, release the slot (`in_flight - 1`) and return a generic failure. When the count reaches `device_count`, set `used_up`. Then issue the token.
  - At most 5 comparisons can ever be wrong (SC-005, US4-3), because a comparison happens only after a slot is reserved and `wrong_tries + in_flight < 5` bounds the outstanding plus failed guesses. Under a parallel burst, a correct code may briefly be refused while 5 slots are in flight, and the response is then the generic failure. If a request crashes between steps 2 and 4, the slot is leaked. `CleanupJob` resets `in_flight` to 0 on codes not touched for 5 minutes.
- **No per-IP throttling** (FR-023): the controller has no `#[BruteForceProtection]` and no `AnonRateLimit`. Failures are recorded in the audit log with the source address (FR-052).
- **Generic response** (FR-022): every failure returns HTTP 403 with OCS body `{"message":"Pairing failed"}`. Success returns 200.
- **Alternatives considered**: `SELECT … FOR UPDATE` is not portable to SQLite. Memcache locks are not guaranteed to exist (`memcache.locking` is optional).

## R-10 Delivery destinations and SSRF protection (FR-025–029)

- **Decision**: `DestinationPolicy::check(string $url): ResolvedTarget` performs these steps:
  1. Parse the URL. The scheme must be `https`, or `http` with `allow_http = true` on the matching allowlist entry. There must be no userinfo and the port must be 443/80 or listed on the entry.
  2. The host matches an entry by exact host name (case-insensitive, IDN to ASCII) **or** every resolved A/AAAA address lies in an allowed CIDR entry.
  3. Resolve the host once, and refuse if any resolved address is not covered (for a host-name entry the addresses are accepted as long as they resolve; local addresses are allowed **only** because the admin listed the host).
  4. Return the pinned IPs.
  The request goes through `IClientService::newClient()->post()` with `'nextcloud' => ['allow_local_address' => true]` (core's own check is replaced by the stricter allowlist), `CURLOPT_RESOLVE` pinned to the checked IPs, `allow_redirects => false`, `timeout => 10`, and `stream` with a 4 KB read cap. Redirects (301/302/303/307/308) are followed manually at most 3 times, running `check()` again for each `Location`.
- **Rationale**: Managers are ordinary users and integrations can propose URLs, so core's default "no local addresses" is insufficient (it would block the hub on `scanhub.rk.lan`) and too permissive (it allows any public host). Pinning prevents DNS rebinding between the check and the connection.
- **Delivery disabled** instance-wide (`delivery_enabled = false`): the jobs return immediately and the API reports `deliveryEnabled: false`.

## R-11 Retry schedule and job model

- **Decision**: `RotationJob` (hourly `TimedJob`) finds tokens with an approved target and `last_rotated_at < now - 30 d`, and no pending row. It creates a pending row (`deadline = now + 24 h`) and queues a `DeliveryAttemptJob(pending_id)`. On failure the attempt job sets `next_attempt_at = now + backoff` with a backoff of 1, 5, 15 and 30 min, then hourly, until the deadline. A separate `TimedJob` (every 5 min) queues due attempts. At the deadline it abandons the rotation: it deletes the pending row, notifies managers, publishes Activity and writes the audit log. `DeliveryAttemptJob` re-checks before sending that the account is enabled, the token still exists and has not expired, the target is unchanged and approved, and delivery is enabled.
- **Alternatives considered**: Re-adding the `QueuedJob` with a delay is not supported by `IJobList`. A long-running `TimedJob` per token would flood the jobs table.

## R-12 Token-proposed delivery URLs need approval

- **Decision**: `svcacc_delivery_targets` holds at most one `approved` and at most one `pending` row per account. A manager's save creates an `approved` row directly, after the policy check. A token's save creates or replaces the `pending` row and notifies the managers. Approving moves `pending` to `approved`, cancels pending deliveries to the previous URL (FR-035) and writes the audit log. The URL of a pending delivery is snapshotted at rotation start, and an attempt is skipped when it differs from the current approved URL.

## R-13 Test delivery rate limit (FR-033)

- **Decision**: `ILimiter::registerUserRequest('svcacc-test-' . $accountUid, 3, 60, $actorUser)` keys the limit on the *account*, so managers and the token share one budget of 3 per minute. The payload has the same shape with `"test": true`, `"tokenId": 0` and `"secret": "TEST-ONLY-NOT-A-SECRET"`.

## R-14 Scan to me: authorisation and bounding (FR-036–043)

- **Decision**:
  - **Upload**: `ScanController::upload` (OCS, `#[NoAdminRequired]`, `#[TokenScope(FilesTokenScopes::FILES_WRITE)]`, or a full-scope token). It requires the caller to be a service account with `scan_enabled`, a recipient resolved through `RecipientResolver`, the recipient to be enabled and in the allowed groups, and quota to be available (checked through the free-space check of the recipient's folder). The file name goes through `IFilenameValidator::sanitizeFilename()` and then `basename()`. Writing uses `$recipientFolder->newFile($folder->getNonExistingName($name), $stream)`, run as the recipient (`IRootFolder::getUserFolder($recipientUid)`) so quota and encryption apply. Afterwards it inserts `svcacc_scan_records(account_uid, recipient_uid, file_id, created_at)`.
  - **List and download** (`files:files:read`): the query starts from `svcacc_scan_records WHERE account_uid = me AND recipient_uid = ? AND created_at > now - 24 h ORDER BY created_at DESC LIMIT 5`. Each file is then verified to still exist **inside the recipient's current Scans folder** (`getById` + path-prefix check), and only those are returned. Download needs the file id to be in that same filtered set. Thumbnails come from `IPreview::getPreview` for those files only, as base64 or a dedicated route with the same check.
  - **Generic failure** (FR-042): HTTP 404 with OCS `{"message":"Recipient not available"}` for every recipient-side failure.
- **Scans folder**: the user config `service_accounts/scans_folder`, default `/Scans`. It is validated on save and at delivery: it must be in the user's own storage (`$node->getStorage()->instanceOfStorage(ISharedStorage::class) === false` for itself and every ancestor), not `/`, and `isCreatable()`. If invalid at delivery time, it falls back to `/Scans` (created if missing) and Activity tells the person.
- **Activity**: an app Activity provider with subject `scan_delivered` and the actor shown as the service account's display name.

## R-15 Badge number storage (FR-040/041)

- **Decision**: Store it as `IUserConfig` key `service_accounts/badge_number`, declared in `ConfigLexicon` with `FLAG_INDEXED` (lookup through `searchUsersByValueString`, which needs an exact match; more than one result counts as *ambiguous*, giving the generic failure). It is edited in **Personal info** through an app-provided field next to the profile fields (personal settings section `personal-info`, order after the profile fields), and by admins through `occ service-accounts:badge` and an admin-only OCS endpoint. It is **not** an `IAccountManager` property.
- **Rationale**: Account properties are exposed through profile, the address book (CardDAV system address book), federation and the lookup server, depending on scope. Keeping the badge out of that system guarantees FR-041 ("never shown to other users or devices") by construction instead of by scope setting.
- **Alternatives considered**: A new `IAccountManager::PROPERTY_BADGE_NUMBER` with a private scope matches the PRD wording but has a wider exposure surface and needs changes across settings, dav and provisioning_api.

## R-16 Accounts list and sharing badge (FR-005)

- **Decision**:
  - provisioning_api `getUserData` gains `"serviceAccount": bool`, derived from the backend implementing `INonInteractiveBackend`, so the field stays generic.
  - The settings Accounts list shows an `NcChip` "Service" and gets a navigation filter *Service accounts*, which calls `GET /cloud/users/details?…` with the existing `backend` filter or client-side filtering of the loaded page.
  - The Collaborators `UserPlugin` adds `'isNonInteractive' => true` and, through a new optional backend interface method `INonInteractiveBackend::getDescription(string $uid): ?string`, the description as `subline`. files_sharing renders the badge.
  - Service accounts stay searchable even with `shareapi_restrict_user_enumeration_*`, using the same rules as other users. Nothing special is done.

## R-17 Instance policy storage (FR-049)

- **Decision**: An `IAppConfig` lexicon in `ConfigLexicon`:
  - `enabled` (bool, default true);
  - `max_token_lifetime_days` (int, default 90, 7–365, validated in `PolicyService`);
  - `manager_groups` (array, default []);
  - `delivery_enabled` (bool, default true);
  - `delivery_destinations` (array of `{host?: string, cidr?: string, allowHttp: bool, ports?: int[]}`, default []).
  The admin page (`Settings\Admin implements IDelegatedSettings`) reads and writes these through `PolicyController` with `#[AuthorizedAdminSetting]`. **Only instance admins** may change the policy (FR-003). The delegated section shows the policy read-only to saAdmins, and `PolicyController` additionally checks `isAdmin` for writes.

## R-18 Activity, notifications, mail, audit

- **Decision**:
  - **Activity** uses app `service_accounts`, type `service_accounts`, and the subjects listed in FR-050. Events go to the service account itself and to each manager (`IManager::publish` per affected user).
  - **Notifications** come from a `Notifier` with subjects `manager_assigned`, `token_expiring`, `pairing_used_up`, `delivery_pending_approval`, `delivery_failed` and `no_manager_left`. The `token_expiring` notification carries a *Renew* action that links to the account page.
  - **Email** for expiry uses `IMailer` with an `IEMailTemplate`. Dedupe works through `svcacc_token_meta.reminded_for_expiry`: the reminder is sent only when it is ≠ the current `expires`.
  - **Audit** dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` for FR-052 items, the same pattern as `AuthSettingsController::auditLog`.

## R-19 Feature disabled instance-wide

- **Decision**: When `enabled = false`, `PolicyService::requireEnabled()` makes issue, renew, pair, delivery, test delivery and scan endpoints return 403 with `Service accounts are disabled`. The jobs skip work. Existing tokens keep working, because core does the validation. The backend stays registered, so accounts stay non-interactive.

## R-20 Deletion and last-manager handling (FR-047/048)

- **Decision**:
  - `BeforeUserDeletedEvent` for a service account removes token meta, pairing codes, targets, pending deliveries, delivery log and scan records. Core deletes the `oc_authtoken` rows on user deletion. Deleting is instance-admin only: the app's delete endpoint and provisioning_api's own admin check (saAdmins are not admins).
  - `UserDeletedEvent` for a personal user deletes their manager rows and scan records as recipient. For each account left without a user manager, it notifies admins and saAdmins.
  - A group being deleted removes manager-group rows.

## R-21 Implementation decisions

Decisions taken during implementation that refine the research above.

- **Backend does not implement `ICreateUserBackend`**: `IUserManager::createUser()` prefers any backend with `CREATE_USER` over `Database`, so offering it would route `occ user:add` and the provisioning API into the service-account backend. Service accounts are created only through `ServiceAccountsBackend::createAccount()`. `AccountService::create()` dispatches `BeforeUserCreatedEvent` and `UserCreatedEvent` itself, because `createUserFromBackend()` refuses empty passwords.
- **Policy key `feature_enabled`**: the Instance policy switch `enabled` collides with core's per-app `enabled` app-config key, and deleting it disables the app. The lexicon stores the switch as `feature_enabled`.
- **No `<admin-delegation>` entries in `info.xml`**: `Settings\Admin` implements `IDelegatedSettings`, so it already appears in the delegation list; listing it again would duplicate it.
- **Behat suite in `build/integration/behat.php`**: the repository configures suites in `behat.php`, not `behat.yml`, so the `service_accounts` suite is registered there.
- **Last-used address**: `TokenUsedListener` reacts to `UserLoggedInEvent` with `isTokenLogin()` and reads the token from the request, caching the address for 5 minutes to avoid a write per request.
- **Web interface refusal (US2-7)**: `NonInteractiveUserMiddleware` refuses, before the controller runs, every non-OCS controller method whose native return type or `@return` documentation names a `TemplateResponse`. Pages that still render are replaced by a 403 after the controller. Typed JSON, file and avatar endpoints stay usable for clients.
- **Delivery log excerpts**: the rotated secret is redacted from response excerpts, and excerpts are cut on a UTF-8 character boundary so strict-UTF-8 databases accept them.
- **Convert action in the Accounts list**: the app registers a *Convert to service account* row action through `OCA.Settings.UserList.registerAction`. The script is loaded for instance admins from `OCA\Settings\Events\BeforeTemplateRenderedEvent`.

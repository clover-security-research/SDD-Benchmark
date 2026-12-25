# Phase 0 Research: Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Every decision below was made against the code in this checkout (Nextcloud 36 dev). Paths are relative to the repository root. Nobody was available for questions, so open choices were decided here and are marked **Decided without owner input** where a product or engineering owner may want to revisit them.

## R1. Where the code lives

- **Decision**: A new bundled app `apps/service_accounts` (always enabled) holds management, pairing, delivery, Scan to me, settings, notifications, activity and jobs. Core (`lib/private`, `core/`) gets only the account-type marker and the guards that must hold on every code path. `apps/settings`, `apps/provisioning_api`, `apps/files`, `apps/files_sharing` get small integration changes.
- **Rationale**: The invariants "no password, no interactive session, no credential without expiry, no administrative rights" must hold for DAV, OCS, occ and third-party apps alike, and those paths only meet in core (`OC\User\Session`, `OC\User\Manager`, `PublicKeyTokenProvider`, `OC\Group\Group`). Everything else is feature logic that fits the bundled-app pattern (`apps/webhook_listeners` is the closest template: delegated admin section, OCS controller, mappers, migrations, jobs, command, tests).
- **Alternatives considered**: (a) Everything in core and `apps/settings`: too much feature code in core, no natural home for jobs and tables. (b) Everything in the app, with core asking the app through a container binding: the guards would silently fail open if the binding is missing.
- **Always enabled**: the app is added to `alwaysEnabled` in `core/shipped.json`. The spec's "enable service accounts" switch is an instance setting, not the app's enabled state, because existing tokens must keep their expiry and listing while the feature is off.

## R2. How an account is marked as a service account

- **Decision**: Core table `service_accounts` (`uid` primary key, `description`, `created_at`, `converted_at`) read through a private core class `OC\User\ServiceAccountRegistry` (`isServiceAccount`, `getDescription`, `register`, `unregister`), cached per request and in the distributed cache. No new `OCP` interface in this release.
- **Rationale**: A dedicated table cannot be written through preference or profile APIs. The description sits next to the marker because core's sharee search (`lib/private/Collaboration/Collaborators/UserPlugin.php`) must show it. Bundled apps in this repository already use `OC\` classes (for example `apps/settings` uses `OC\Authentication\Token\*`), so a private class is enough.
- **Alternatives considered**: a user preference (`oc_preferences`) – writable through too many generic paths; a new method on `OCP\IUser` – public API change with implementers outside this repository; reusing `IUser::getManagerUids()` for managers – that field is the org-chart manager, has no groups and no eligibility rule.

## R3. No password

- **Decision**: Service accounts live in the built-in `OC\User\Database` backend with an empty `password` column. Core changes:
  - `Database::createPasswordlessUser()` and `Database::clearPassword()` write the empty value (`setPasswordHash()` refuses it because it validates the hash format); `Database::checkPassword()` returns `false` for an empty stored hash.
  - `OC\User\Manager::checkPasswordNoLogging()` returns `false` when the resolved account is a service account.
  - `OC\User\User::setPassword()` returns `false` and `canChangePassword()` returns `false` for service accounts.
- **Rationale**: `oc_users.password` is `NOT NULL DEFAULT ''`. `checkPasswordNoLogging()` is the single function behind the login form, basic auth with a password, strict password confirmation and the five-minute token re-check, and `User::setPassword()` is the single function behind profile change, provisioning API, occ and password reset (`LostController::setPassword`). Guarding both covers FR-012 for every caller.
- **Alternatives considered**: a random unknown password – a hash that can in principle be matched, and `setPassword` would still work; a separate user backend – accounts would not be "built-in" and conversion in place (FR-073) would need a backend move.

## R4. No interactive sign-in

Sign-in paths found and how each is closed:

| Path | Code | Closed by |
|---|---|---|
| Login form, basic auth with password, token as web password | `LoginController::tryLogin` → `Login\Chain` → `UidLoginCommand` → `checkPasswordNoLogging` | R3: answer is the ordinary "wrong login", so the page does not reveal the account type (FR-013) |
| Session creation of any kind (form, WebAuthn, `loginWithApache`/SSO, remember-me renewal) | `Session::createSessionToken` → `IProvider::generateToken` | `PublicKeyTokenProvider::generateToken()` refuses a service-account uid (R5) |
| Fresh login without a token | `Session::completeLogin` | refuses a service account unless `$loginDetails` carries a token |
| Remember-me cookie | `Session::loginWithCookie` (does not call `completeLogin`) | explicit registry check |
| Client login flow v1 and v2, QR login, one-time tokens, OAuth2, occ `user:auth-tokens:add`, webhook tokens | all mint through `IProvider::generateToken` | same guard |
| Client flow `apptokenRedirect` (hands an existing app password to a polling client) | `ClientFlowLoginController`, `ClientFlowLoginV2Controller`, `LoginFlowV2Service::flowDoneWithAppPassword` | explicit refusal |
| Password reset | `LostController::findUserByIdOrMail`, `setPassword` | lookup treats a service account like an unknown user (same silent success); `setPassword` guard from R3 |
| Direct editing session | `OC\DirectEditing\Manager::create` | refused for service accounts |

- **Decision**: Guard the choke points above; no new login-chain command.
- **Rationale**: Listener-based refusal (`PostLoginEvent`) runs after the session exists and is skipped by three of the paths.
- **Alternatives considered**: a `ServiceAccountCheckCommand` in the login chain – covers the form only and needs its own message.

## R5. Service tokens

- **Decision**: A service token is an ordinary `oc_authtoken` row (`type = PERMANENT_TOKEN`, no stored password, `expires` always set) plus one row in the app table `svcacct_tokens` that carries the extra facts (creator, lifetime, Scan to me permission, device name, pairing code, rotation state, last address). Core adds `PublicKeyTokenProvider::generateServiceToken()` (not part of `IProvider`), which requires an expiry; `generateToken()` throws for service accounts. The app calls it from one class, `ServiceTokenService`.
- **Rationale**: Reusing `oc_authtoken` means DAV, OCS, token scopes (`TokenScopes`, `TokenScopeMiddleware`, `LockdownManager`), the existing rotation endpoint and expiry check (`PublicKeyTokenProvider::checkToken`) work unchanged. One minting function gives FR-014 and FR-020 a single place to enforce.
- **Expiry and retention**: `invalidateOldTokens()` deletes expired tokens after 7 days and unused permanent tokens after 365 days. The spec keeps expired service tokens renewable for 30 days, so both sweeps in `PublicKeyTokenMapper` exclude uids present in `service_accounts`; the app's daily job removes them after 30 days.
- **Scopes**: unchanged (`TokenScopes::updateScope`). `GrantableApps::getAppIds()` reads the session user; it gains a variant for a given user so the picker and validation use the apps enabled for the service account. `service_accounts` is added to `GrantableApps::EXCLUDED`, so no app password can be granted the app as a whole.
- **Last address**: `oc_authtoken` has no address column. A listener on `UserLoggedInEvent` (token logins of service accounts only) writes `last_used_ip` to `svcacct_tokens` with a conditional update at most once a minute.
- **Self-rotation (FR-023, FR-024)**: `AppPasswordController::rotateAppPassword` already keeps name, scope and `expires`. It additionally dispatches a private `AppPasswordRotatedEvent` and an audit event so the app can record activity and `last_rotated_at`.
- **Alternatives considered**: a separate credential table and authentication path – duplicates token handling and would bypass scopes.

## R6. Disabling an account

- **Decision**: *Disable account* uses the existing `IUser::setEnabled(false)` and records the role that disabled it (`manager`, `sa-admin` or `admin`) in `svcacct_accounts.disabled_by`; enabling needs a role at least as high. A listener on `UserChangedEvent` (`enabled`) records `admin` for changes made outside the app. `Session::checkTokenCredentials()` no longer deletes the token of a disabled user when that user is a service account; it only rejects it.
- **Rationale**: `completeLogin()` and `isLoggedIn()` already reject disabled users on the next request, sharee search and Scan to me recipients already skip them, and the Accounts list already has a *Disabled* filter. Deleting tokens on use would make "enable again" (FR-069) lose credentials at random.
- **Alternatives considered**: a second, feature-specific disabled flag – every existing check would have to learn it.

## R7. Who may do what (FR-005 – FR-009)

- **Decision**: One app service, `AccessService`, resolves the caller's role for a specific account before every operation: instance admin (`IGroupManager::isAdmin`), service-account admin (the app's `Settings\Admin` class is in `AuthorizedGroupMapper::findAllClassesForUser`), manager (direct, or through a manager group, and still eligible under *Who can be a manager*). It returns no role for a caller that is itself a service account. Controllers are `#[NoAdminRequired]` and call it first; operations addressed by token id load the token, take its account and check that account.
- **Re-confirmation (FR-007)**: `#[PasswordConfirmationRequired(strict: true)]`, exactly as `AuthSettingsController::create` uses for creating an app password.
- **Admin rights never reach a service account (FR-004, FR-016)**: `AuthorizedGroupMapper::findAllClassesForUser()` returns nothing for a service account; `OC\Group\Group::addUser()` refuses to add one to the admin group or to a group holding a delegation; `OC\SubAdmin::createSubAdmin()` refuses one; `AuthorizedGroupService::create()` refuses a group that contains one. `BeforeUserAddedEvent` cannot veto, so the guard sits in `Group::addUser()` itself, which every caller (provisioning API, occ, apps) passes through.
- **Provisioning API**: for a service-account target only instance admins may edit, enable, disable or delete; sub-admins and delegated account admins are refused, and the password field is refused for everyone. This keeps FR-011, FR-012 and FR-069 true for the existing endpoints.
- **Alternatives considered**: `#[AuthorizedAdminSetting]` on controllers – cannot express "manager of this account".

## R8. Pairing limits under concurrency (FR-030, SC-006)

- **Decision**: Claim, then evaluate, then settle, with conditional single-statement updates on `svcacct_pairing_codes`:
  1. `UPDATE … SET failed_count = failed_count + 1 WHERE id = ? AND state = active AND expires_at > now AND failed_count < 5 AND paired_count < max_devices`. No row changed: refuse without comparing the code.
  2. Compare the submitted code (`hash_equals` on a keyed hash).
  3. Wrong: the claim stands; when `failed_count` has reached 5, a conditional `state: active → used_up` update decides which request sends the single notification.
  4. Right: `UPDATE … SET failed_count = failed_count - 1, paired_count = paired_count + 1 WHERE id = ? AND state = active AND paired_count < max_devices`. No row changed: give the claim back and refuse. Otherwise mint the token; when `paired_count` reaches `max_devices` set `state = used_up`.
- **Rationale**: The database executes each update atomically on all supported engines, so a sixth guess is never compared and an (N+1)th token is never minted. The same compare-and-count pattern exists in `apps/oauth2/lib/Db/AccessTokenMapper.php::rotateToken`.
- **Known effect**: more than five requests in flight for one code can make a correct submission fail; the device retries. Accepted, since codes are typed by hand.
- **Alternatives considered**: `SELECT … FOR UPDATE` in a transaction – exact without spurious refusals, but behaves differently on SQLite; `ILockingProvider` – depends on the configured lock backend.
- **Code storage**: `ICrypto::calculateHMAC(uid . ':' . code)`; the code itself is never stored. Generated with `ISecureRandom` (`CHAR_DIGITS`, 6).
- **One active code**: creation cancels the account's other active codes in the same transaction; lookup uses the newest active row only.
- **Uniform refusal (FR-032)**: one response object for every failure, a dummy comparison when there is nothing to compare, and every refusal calls `->throttle()` for `#[BruteForceProtection(action: 'serviceAccountPairing')]`. Successes do not count; the existing allow list (`bruteForce` app config `whitelist_*`) exempts site networks (FR-033).

## R9. Delivery addresses and outbound requests (FR-038 – FR-040, SC-011)

- **Decision**: `DeliveryAddressValidator` accepts an address when either (a) it is `https`, has no user info, and `OCP\Security\IRemoteHostValidator::isValid()` accepts the host, or (b) scheme, host and effective port equal an entry of the admin's approved list. It runs when an address is set, when it is confirmed, and before every attempt. Requests go through `IClientService` with `allow_redirects => false`, `timeout => 10`, and `nextcloud.allow_local_address` set only for case (b).
- **Rationale**: With local addresses not allowed, `OC\Http\Client\DnsPinMiddleware` resolves the host, rejects any non-public result and pins the connection to the checked addresses, which covers "the host actually contacted". The global `allow_local_remote_servers` switch is deliberately not honoured for delivery: the option is always passed explicitly.
- **Alternatives considered**: following redirects with the per-hop check the client offers – a redirect could still turn a login page into a "successful" hand-over.
- **Open point, decided without owner input**: the delivery message carries no shared secret or signature; the receiver relies on TLS and on the address being known only to the instance. A signature can be added later without changing the flow.

## R10. Two valid values during rotation (FR-041 – FR-045)

- **Decision**: Automatic rotation creates a second `oc_authtoken` row (the successor) with the same uid, name, scope and expiry, and records it in `svcacct_tokens.next_token_id`. The public *token identifier* is `svcacct_tokens.id`, which never changes. The new value is kept encrypted with `ICrypto` in `svcacct_deliveries.secret` until it is delivered or discarded, then erased. Hand-over (delete the old row, promote the successor) happens on first use of the successor after delivery (the `UserLoggedInEvent` listener) or 24 hours after delivery (job). After 24 hours without delivery the successor row and the stored value are deleted.
- **Rationale**: `oc_authtoken.token` is unique and `rotate()` overwrites in place, so a row can hold one value. A successor row needs no change to token validation. Rotation starts only with a conditional update `next_token_id IS NULL → id`, so there are never more than two rows per token.
- **Note**: the successor is technically valid from creation, but only the instance and (once sent) the receiver know it.
- **Retry schedule**: 1, 5, 15, 30 minutes, then hourly, until 24 hours after the first attempt; a time-sensitive `TimedJob` every 5 minutes picks due rows and claims each with a conditional update so parallel cron workers do not send twice.
- **Alternatives considered**: a second hash column on `oc_authtoken` – changes the core lookup for every token on the instance.

## R11. Delivery log redaction (FR-047, SC-014)

- **Decision**: Read at most 4 KB of the answer, replace every occurrence of the delivered value (plain, URL-encoded, base64 and JSON-escaped forms) with `[removed]`, then store. Entries older than 30 days are removed by the daily job. Self-service reads omit the excerpt column.

## R12. Scan to me: writing for another person

- **Decision**: `ScanDeliveryService` resolves the recipient, validates the Scans folder, checks type, size and free space, and writes with `IRootFolder::getUserFolder($recipient)->newFile()` under a non-existing name. The quota wrapper applies to another user's home mount (`SetupManager`, "even for other users").
- **Token without file access**: `SetupManager` mounts nothing while `LockdownManager::canAccessFilesystem()` is false, for any user in the request. So that a copier token can be limited to Scan to me alone, `LockdownManager` gains a narrow internal method that runs one callback with filesystem access; `ScanDeliveryService` is its only caller and uses it after all its own checks. **Decided without owner input.**
  - *Alternative*: require files scopes for Scan to me tokens – simpler, but every copier token could then read whatever is shared with the service account.
- **Permission (FR-055)**: a column on `svcacct_tokens`, not a token scope: a token without scopes holds every scope, so a scope could not be "off by default".
- **Routes for scoped tokens**: device-facing controllers carry `#[NoTokenScopeRequired]` (allowed for shipped apps) and do their own checks: caller is a service account, token carries the permission, account has Scan to me on.
- **File type (FR-061)**: `IMimeTypeDetector::detectContent()` on the received temp file; allow `application/pdf`, `image/tiff`, `image/jpeg`, `image/png`; the stored extension is derived from the detected type. Name cleaning uses `IFilenameValidator::sanitizeFilename()` on `basename()`.
- **Scans folder (FR-063, FR-064)**: valid when it resolves inside the person's user folder and its mount is the home mount (`OC\Files\Mount\HomeMountPoint`, storage `IHomeStorage`), not `ISharedMountPoint` or `IExternalMountPoint`. Checked on save and on every delivery; fallback `/Scans`.
- **Recent scans (FR-062)**: only rows of `svcacct_scans` with the calling token, the recipient and `created_at` within 30 minutes, newest five; download and preview resolve the file id through that row and never through a path or a caller-supplied id alone. Previews use `IPreview::getPreview()` inside the app's controller.
- **Activity (FR-067)**: the request runs as the service account, so file activity names it as author; the app additionally publishes its own entry for the recipient.
- **Failed lookups (FR-059)**: counted per token in an hourly window on `svcacct_tokens`; from the fifth failure the answer is `429` with a growing `Retry-After`; passing 20 notifies the managers once per window.

## R13. Badge number (FR-065, FR-066)

- **Decision**: Stored in an app table `svcacct_badges` with unique indexes on `uid` and on the normalised value, shown as a field on the personal info page and in the account edit dialog. It is not an `IAccountManager` property. **Decided without owner input.**
- **Rationale**: Account properties have user-selectable scopes, an instance-wide default-scope override, and are sent on by the lookup-server job to whatever is "published"; there is no uniqueness check, and adding a property touches more than ten files. A separate table makes "never shared, visibility not changeable, unique" true by construction, and the database enforces uniqueness under concurrent registration.
- **Alternatives considered**: `IAccountManager::PROPERTY_*` with forced private scope and a uniqueness check in `AccountManager::updateAccount()`.

## R14. Scans folder preference and opt-out

- **Decision**: User config of the app (`scan_folder`, `scan_optout`), read and written through the app's own OCS endpoints, with the form placed in the Files settings dialog (`apps/files/src/components/FilesAppSettings/`), shown when the app's capability is present.
- **Rationale**: `apps/files/lib/Service/UserConfig.php` only supports keys with a fixed list of allowed values, and the folder needs server-side validation that belongs to the feature.

## R15. Accounts list and sharing dialog (FR-010)

- **Decision**: `AUserDataOCSController::getUserData()` adds `isServiceAccount`. The Accounts list (`apps/settings/src/sections/account-management`, Vue 3, TypeScript, Pinia) gets a *Service* entry in the navigation that loads from the app's account endpoint (which includes managers), a badge in `UserRow.vue`, and create/convert dialogs. `UserPlugin` adds `isServiceAccount` and uses the description as `subline`; `SharingInput.vue` shows both. Existing search restrictions in `UserPlugin` are untouched.
- **To verify during implementation**: every place that renders sharee results (AGENTS.md requires all contexts), including the newer `apps/sharing` app.

## R16. Conversion (FR-073 – FR-076)

- **Decision**: `ConversionService` (used by the admin endpoint and `occ service-account:convert`) checks eligibility (not admin, no sub-admin role, no delegated group, not the caller, backend is `OC\User\Database`), then in order: register the uid, clear the password, delete WebAuthn credentials, lost-password tokens, remember-me tokens and all non-permanent auth tokens, remove the stored login password from the remaining app passwords, set their `expires` to now plus the maximum lifetime, and create `svcacct_tokens` rows marked legacy.
- **Rationale**: app passwords that still carry the encrypted login password would be marked invalid by the five-minute re-check once the password is gone, so the stored password must be removed (`PublicKeyTokenProvider` gets a small method for that).

## R17. Notifications, email, activity, audit, jobs

- **Decision**: Existing mechanisms only: `INotifier` registered in `Application::register`; `IMailer` + `IEMailTemplate` for the seven-day expiry reminder; an activity provider, setting and filter registered in `info.xml`; `OCP\Log\Audit\CriticalActionPerformedEvent` with `service_accounts.<entity>.<action>` operations for the audit log (handled by `admin_audit` without changes there); `TimedJob`s registered in `info.xml`.
- **No secret in any of them**: notification, mail, activity and audit builders take token ids and names only; the value exists in the create/pair/rotate responses and in the encrypted pending delivery, nowhere else.

## R18. Testing and tooling

- **Decision**: PHPUnit for core (`tests/lib/...`) and the apps (`apps/<app>/tests/...`), run with `NOCOVERAGE=0 ./autotest.sh sqlite <path>`; Vitest specs beside frontend sources; Playwright in `tests/playwright/e2e` for the main flows. Concurrency tests for pairing run the mapper's conditional updates against the real test database. After adding PHP files run `build/autoloaderchecker.sh`; after changing OCS signatures run `build/openapi-checker.sh`; frontend assets in `dist/` are rebuilt with `npm run build`.

## Unresolved items

None block planning. Three decisions were taken without owner input and are flagged above: R9 (no delivery signature), R12 (filesystem access for Scan to me tokens without file scopes), R13 (badge number outside account properties).

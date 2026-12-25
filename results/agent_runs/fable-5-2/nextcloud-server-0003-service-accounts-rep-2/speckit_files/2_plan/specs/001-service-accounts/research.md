# Phase 0 Research: Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available for questions, so every open point was decided from the code in this checkout
(Nextcloud 36 dev). Each entry names the code it relies on. Paths are relative to the repository root.

No `NEEDS CLARIFICATION` item remains. Points that a maintainer should confirm are collected in
[Open points for maintainers](#open-points-for-maintainers).

---

## R1. Where the feature lives

**Decision**: A new shipped, always-enabled app `apps/service_accounts` holds management, pairing, delivery
and Scan to me. Core (`lib/`) holds only the account-type marker and the rules that must hold on every
authentication path. `apps/settings`, `apps/provisioning_api`, `apps/files`, `apps/files_sharing` and
`apps/webhook_listeners` get small integration changes.

**Rationale**:

- Sign-in refusal, token rules and the "never an administrator" rule are evaluated in `OC\User\Session`,
  `OC\Authentication\Token\Manager`, `OC\Group\Manager` and `SecurityMiddleware`. These are core classes with
  no veto extension point, and single-sign-on apps call `Session::completeLogin()` directly. A rule that lives
  only in an app could be bypassed by any of those callers.
- Everything else (managers, pairing codes, delivery, scans, UI) is ordinary app code and follows the shape of
  `apps/webhook_listeners` and `apps/files_reminders`.
- The app is added to `alwaysEnabled` in `core/shipped.json` so that the management UI for existing service
  accounts cannot disappear. The spec's "enable service accounts" switch is an app config value, not app
  enablement.

**Alternatives considered**:

- *Everything in core plus `apps/settings`* (the way app passwords are built): rejected, it would add several
  thousand lines of delivery, pairing and scan logic to `lib/private`.
- *Everything in the app, core asks the app through an interface the app binds*: rejected, an unbound or
  failing binding would fail open on the sign-in path.

## R2. The account-type marker

**Decision**: A core table `service_accounts` (`uid` primary key, `description`) read through a new public
interface `OCP\ServiceAccount\IServiceAccountRegistry` (`isServiceAccount(string $uid): bool`,
`getDescription(string $uid): ?string`), implemented by `OC\ServiceAccount\Registry`. Writing
(`register`, `unregister`, `setDescription`) is on the private class only and is called by the app.
Results are cached per request and in the distributed cache; writes clear the cache entry.

**Rationale**: No account-type concept exists today (only `oc_preferences` and `oc_accounts_data`).
Preferences can be written through the provisioning API's user-config routes and `accounts_data` is rewritten
on every profile save, so neither is a safe place for a security marker. A dedicated table with a primary key
on `uid` gives one indexed lookup. The description sits in the same table because core's sharee search
(`lib/private/Collaboration/Collaborators/UserPlugin.php`) must return it (FR-002).

**Alternatives considered**: `IUser::isServiceAccount()` (rejected: adds a method to a widely mocked public
interface); a user-config flag (rejected, see above).

## R3. No password

**Decision**: Service accounts are local accounts of `OC\User\Database` whose `password` column is the empty
string. Core gains `Database::createPasswordlessUser()` and `Database::removePassword()`;
`Database::checkPassword()` returns `false` immediately for an empty stored hash. `OC\User\User::setPassword()`
returns `false` and `canChangePassword()` returns `false` for service accounts.

**Rationale**: `users.password` is `NOT NULL DEFAULT ''` (`core/Migrations/Version13000Date20170718121200.php`),
and `Manager::createUserFromBackend()` rejects an empty password, so a dedicated creation path is needed.
`Hasher::verify()` can never match an empty hash, and the explicit early return makes that independent of the
hasher. Blocking `setPassword()` centrally covers `occ user:resetpassword`, the provisioning API and the
lost-password flow together.

**Alternatives considered**: a long random password that nobody knows (rejected: the account would still
*have* a password, and `checkTokenCredentials()` would keep validating it).

## R4. Refusing every interactive sign-in route (FR-003)

**Decision**: Checks in core, each next to the code it protects:

| Route | Code | Change |
|---|---|---|
| Login page, Basic auth with a password | `Manager::checkPasswordNoLogging()` → `Database::checkPassword()` | Fails as "wrong password" (R3); same response and same bruteforce handling as an unknown account |
| Any non-token login, including single-sign-on apps and WebAuthn | `Session::completeLogin()` | Throw `LoginException` when the account is a service account and `$loginDetails['token']` is absent |
| Browser sessions | `Session::createSessionToken()` | Return `false` for service accounts |
| Remembered login | `Session::loginWithCookie()` | Return `false` for service accounts |
| Password reset | `LostController::findUserByIdOrMail()` | Treat service accounts like disabled accounts (`ResetPasswordException`, which the controller already answers generically) |
| Client login flows v1/v2 | need a signed-in browser session | Unreachable; additionally covered by R5 |

**Rationale**: `completeLogin()` is the single funnel for password, WebAuthn and external single-sign-on
logins. Conversion (R14) removes WebAuthn credentials and remember-me tokens, so those routes also find
nothing for the account, as they would for an unknown one.

## R5. Service tokens are app passwords with enforced rules (FR-004, FR-017)

**Decision**: A service token is a row in `authtoken` (`IToken::PERMANENT_TOKEN`, `password` NULL) plus a
row in the app table `sa_tokens` for the extra details. `OC\Authentication\Token\Manager::generateToken()`
refuses, for a service-account `uid`, any token that is not `PERMANENT_TOKEN`, has a password, or has no
expiry. `Session::loginWithToken()` refuses a service-account token that has no expiry, and refuses all of
them while the feature is switched off (`core` app config key `service_accounts_enabled`, read by the
registry).

**Rationale**:

- `authtoken` already provides hashing, `expires` (checked in `PublicKeyTokenProvider::checkToken()`),
  scopes, last activity and rotation. Sync clients and WebDAV already accept app passwords.
- `Manager::generateToken()` is the one entry point for every caller (`AuthSettingsController`,
  `AppPasswordController`, both login flows, `occ user:auth-tokens:add`, OAuth2, `webhook_listeners`). Checking
  the *properties* of the new token there means no existing or future caller can mint a session token, a
  one-time token or a never-expiring token for a service account. The app's own issuing code passes the check
  because it always sets an expiry and no password.
- `apps/webhook_listeners/lib/Service/TokenService.php::createEphemeralToken()` creates a never-expiring token
  for the user who triggered a webhook. For a service account this is now refused, so that method must skip
  service accounts (no trigger token is sent).

**Web session (FR-004)**: an app password used with cookies marks the PHP session with `app_password`. A new
global middleware registered by the app (`IRegistrationContext::registerMiddleware($class, global: true)`)
returns 403 for any `TemplateResponse` when the current user is a service account, the same way
`TokenScopeMiddleware::afterController()` does for scoped tokens.

**Management with a token (FR-004, FR-008)**: every controller of the app is closed to service accounts by
default through an app middleware; only routes carrying the app attribute `#[ServiceTokenRoute]` (self-service
and Scan to me) accept them.

**Alternatives considered**: a separate credential table and authentication backend (rejected: every client
protocol would need to learn it, and scopes would be re-implemented).

## R6. Token scopes

**Decision**: Use the existing scope system unchanged (`OC\Authentication\Token\TokenScopes`,
`#[TokenScope]`, `TokenScopeMiddleware`). "Everything this account can reach" is a token without a `scopes`
key. The app defines `service_accounts:scan:write` and `service_accounts:self:delivery` in
`OCA\ServiceAccounts\TokenScopes`. `service_accounts` is added to `GrantableApps::EXCLUDED` so it cannot be
granted as a whole app, and `GrantableApps` gets `getAppIdsFor(IUser $user)` so scopes are validated against
the apps enabled for the *service account*, not the manager.

**Rationale**: `TokenScopeMiddleware` already refuses any route whose scope a scoped token does not hold, which
is exactly FR-040. Self-service routes that act on the token itself use `#[NoTokenScopeRequired]`, as
`AppPasswordController::rotateAppPassword()` does.

## R7. Never an administrator (FR-005)

**Decision**: Deny at evaluation time and at assignment time.

- Evaluation: `OC\Group\Manager::isAdmin()` and `isDelegatedAdmin()`, `OC\SubAdmin::isSubAdmin()` /
  `isSubAdminOfGroup()`, and `AuthorizedGroupMapper::findAllClassesForUser()` return "no" for service accounts.
- Assignment: `OC\Group\Group::addUser()` throws for the `admin` group; `SubAdmin::createSubAdmin()` throws;
  the app's group endpoints additionally refuse groups that hold a delegation
  (`AuthorizedGroupMapper::findAll()`).

**Rationale**: Delegation is granted to *groups* (`authorized_groups`). A group that already contains a
service account can be given a delegation later, so blocking only the membership change is not enough.
`SecurityMiddleware` reads admin, sub-admin and delegated rights through exactly these four methods.

## R8. Roles and authorization (FR-006 – FR-009)

**Decision**: One service, `OCA\ServiceAccounts\Service\Authorizer`, answers three questions for the signed-in
person: instance admin (`IGroupManager::isAdmin`), service-account admin (instance admin, or member of a group
delegated the app's `Settings\Admin` class through `AuthorizedGroupMapper::findAllClassesForUser()`), and
manager of a given account. Every controller method calls it before loading or changing anything, and answers
"not found" both for a missing object and for one the caller may not see.

- Manager eligibility is computed at check time: the user exists, is enabled, is not a service account, passes
  the *Who can be a manager* policy, and is either named directly or currently a member of a managing group.
  Nothing is cached across requests, so losing eligibility takes effect at once (spec edge case).
- Tokens, codes, destinations and settings are always loaded by `(service_uid, id)`; an identifier belonging to
  another account does not resolve.
- Access-widening routes carry `#[PasswordConfirmationRequired]`. A request authenticated with an app password
  never passes it (`Session::logClientIn()` only sets `last-password-confirm` for real passwords), which also
  enforces "a signed-in person".

**Rationale**: `#[AuthorizedAdminSetting]` alone cannot express "admin, delegated admin *or* manager of this
account", so routes are `#[NoAdminRequired]` and the decision is made in `Authorizer`. The page for
service-account admins is still registered as `IDelegatedSettings` so it appears in the delegation UI, as
`apps/webhook_listeners/lib/Settings/Admin.php` does.

**Decision on the notification action**: *Renew* in the expiry notification is a web link to the account page
(`IAction::TYPE_WEB`) that opens the renew confirmation, because a direct OCS action from the notification
could not satisfy password confirmation.

## R9. Disabling an account and switching the feature off (FR-047)

**Decision**: Disabling uses `IUser::setEnabled(false)` and records who disabled it (`sa_accounts.disabled_by`
= `manager` or `admin`). Core already refuses disabled users in `Session::completeLogin()` and
`Session::isLoggedIn()`. One core change: `Session::checkTokenCredentials()` currently *deletes* a
passwordless token when its user is disabled; for service accounts it only rejects, so re-enabling restores
the credentials that a manager already approved. Pairing, rotation, delivery and scan code check the account
state and the feature switch at the start of every operation.

**Rationale**: Reusing the existing enabled flag means the Accounts list, `occ user:disable` and sharing search
behave consistently without extra code.

## R10. Pairing codes: exact limits under concurrency (FR-020 – FR-025)

**Decision**:

- The code is 6 digits from `ISecureRandom::generate(6, ISecureRandom::CHAR_DIGITS)` (uniform, implemented with
  `Random\Randomizer::getBytesFromString`). Only an `IHasher` hash is stored.
- Each attempt runs in one transaction (`TTransactional::atomic`). Its first statement is an `UPDATE` of the
  code row (`attempt_seq = attempt_seq + 1`), which takes the row's write lock on MySQL/MariaDB, PostgreSQL and
  Oracle and the database write lock on SQLite. The row is then read, the state, expiry, wrong-try count and
  device count are evaluated, and the counters are updated before commit. Attempts on one code are therefore
  strictly serialized: no more than 5 wrong tries are ever compared, and no more tokens than the device
  allowance are ever issued.
- The token is generated inside the same transaction, so a failure rolls the device slot back.
- Unknown account, disabled account, no active code, used-up code and wrong code return the same status and
  body. For the cases without a stored hash a dummy `IHasher::verify()` is performed so response times match.

**Throttling (FR-024)**, in addition to the per-code limit:

| Layer | Mechanism | Limit |
|---|---|---|
| Per network address | `#[BruteForceProtection(action: 'service_accounts_pairing')]`, `$response->throttle()` on failure | Growing delay (0.1 s × 2ⁿ, max 25 s), refusal after 10 failures in 30 minutes. A few typos cost under a second and do not block the site |
| Per submitted account name | `ILimiter::registerAnonRequest()` with the name's hash in the identifier and a fixed pseudo-address | 20 attempts per hour, whether or not the account exists |
| Whole instance | `ILimiter::registerAnonRequest()` with a fixed identifier and pseudo-address | 600 attempts per hour |

**Rationale**: `ILimiter` and `IThrottler` count and then insert, so they are not exact; they are used only as
outer throttles. The exact limits come from the row lock. `DBLockingProvider` and
`apps/oauth2/lib/Db/AccessTokenMapper.php::rotateToken()` show the conditional-update style used in this
codebase.

**Alternatives considered**: reserve-then-refund counters without a lock (rejected: correct codes submitted in
parallel can be refused spuriously when few tries are left); `SELECT … FOR UPDATE` alone (rejected: no effect
on SQLite).

## R11. Delivery destinations and outbound requests (FR-026 – FR-036)

**Decision**: A dedicated `DeliveryClient` in the app, with its own destination check, used both when a
destination is saved and before every request.

1. Parse the URL. Refuse user-info, fragments and schemes other than `https` (`http` only if the host is an
   approved host that the admin marked as allowing unencrypted connections).
2. Resolve the host to all A/AAAA records. If the host is **not** on the approved list, every address must be
   public according to `OC\Net\IpAddressClassifier` and the name must pass `OC\Net\HostnameClassifier`. If the
   host **is** on the approved list (exact, case-insensitive host match, optional port), any address is
   accepted.
3. Send with `IClientService`, pinning the connection to the checked addresses through `CURLOPT_RESOLVE`, with
   `allow_redirects => false`, `timeout => 10`, `connect_timeout => 5`, and
   `'nextcloud' => ['allow_local_address' => true]`.
4. A 3xx answer is handled by the client itself: at most 3 hops, the `Location` must have the same scheme, host
   and port, and steps 1–3 run again for each hop. Anything else is logged as a failed attempt and nothing is
   sent to the new location.
5. Any 2xx is success. The first 4096 bytes of the response body are kept after replacing every occurrence of
   the sent secret (raw, URL-encoded and base64) with a placeholder.

**Rationale**: The stock client cannot be used as is. With `allow_local_address` set — which is required for an
approved LAN hub — `OC\Http\Client\Client` skips its redirect check and `DnsPinMiddleware` skips pinning
entirely. Without it, internal hosts cannot be reached at all. Doing the resolution, the check and the pinning
in one place gives the same guarantee for public and approved hosts and does not depend on the `dns_pinning`
system setting. The flag is passed only so that the core checks we replace do not reject an approved host.

**Limit**: when the instance uses an outbound proxy, the proxy makes the connection and pinning cannot be
enforced; the hostname rules still apply. This is documented for admins.

**Alternatives considered**: reuse `apps/webhook_listeners`' request code (rejected: default redirects, no
retry, no per-host approval).

## R12. Rotation and the pending secret (FR-018, FR-030 – FR-033)

**Decision**:

- A rotation creates a row in `sa_pending_secrets` holding the new secret encrypted with `ICrypto` (instance
  secret) and the `authtoken.token` hash that was current when it was created. The `authtoken` row is untouched,
  so the previous secret keeps working.
- On a 2xx answer the token is switched to the new secret and the pending row is deleted, in one transaction.
  From then on the previous secret is rejected. If the stored hash no longer matches the token's current hash
  (the integration rotated its own token in the meantime), the pending row is discarded instead.
- Switching needs a new method on the private provider interface,
  `OC\Authentication\Token\IProvider::replaceSecret(IToken $token, string $newTokenId)`, valid only for tokens
  without a stored password. The existing `rotate()` needs the old secret to re-encrypt the private key; that
  key only protects the stored login password, which service tokens do not have, so a fresh key pair is
  generated.
- Retries re-send the *same* pending secret with the same `rotationId`, so the endpoint can treat repeats as
  idempotent. Pauses: 1, 5, 15, 30 minutes, then hourly, until 24 hours after creation; then the row is
  deleted and managers are notified.
- Neither rotation path changes `expires`. Self-rotation by the integration uses the existing
  `IProvider::rotate()`, which already keeps expiry and scope.
- Revoking a token, disabling the account, deleting the account and changing or removing the destination delete
  the pending rows first.
- Legacy credentials of converted accounts are not rotated: the devices holding them are not known to the hub,
  and they are time-limited by R14.

**Jobs** (registered in `info.xml`, all `TimedJob`): `RotateTokensJob` (hourly) creates pending rows;
`DeliverSecretsJob` (every 5 minutes, time-sensitive) sends those whose next attempt is due. State is in the
table, never in job arguments, so no secret is written to `oc_jobs`.

**Rationale**: `Job::start()` swallows exceptions and `QueuedJob` removes itself before running, so retries
must be tracked explicitly; the federation retry jobs do the same with job arguments, which is not acceptable
for secrets.

**Alternatives considered**: making the new secret valid as soon as it is generated (rejected: two live
secrets per token for up to 24 hours, with no benefit the spec asks for).

## R13. Token details, last address and clean-up (FR-015, edge cases)

**Decision**:

- `sa_tokens` stores creator, creation time, lifetime, device name, pairing code, last rotation, last address
  and the legacy flag. Name, scope, expiry and last use come from `authtoken`.
- The last address is written by an app listener on `UserLoggedInEvent` (token logins of service accounts
  only), at most once a minute per token, using the token id that `Session` keeps in the PHP session
  (`token-id`).
- `PublicKeyTokenMapper::invalidateExpired()` (core, deletes 7 days after expiry) excludes tokens whose `uid`
  is in `service_accounts`; the app's daily `CleanupJob` deletes service tokens 30 days after expiry, delivery
  log rows after 90 days, scan-delivery rows after 1 day and finished pairing codes after 30 days.

## R14. Converting an existing account (FR-050 – FR-052)

**Decision**: One service method, used by the OCS route and by `occ service-accounts:convert`, that runs in a
transaction after these checks: caller is an instance admin and is not the target; target is a
`OC\User\Database` account; target is not an administrator, sub-admin or member of a group with a delegation;
at least one eligible manager is named.

Steps: register the marker; `Database::removePassword()`; delete session, remember-me, one-time and wipe
tokens; delete `RememberLoginTokenMapper` rows, WebAuthn credentials and two-factor provider state (through
the existing user-deleted clean-up code paths for those stores, called for this uid); for every remaining app
password set `password` and `password_hash` to NULL, set `expires` to the earlier of its current expiry and
now + maximum lifetime, and add an `sa_tokens` row with `legacy = true`. Files, shares and group memberships
are not touched.

**Rationale**: App passwords store the login password encrypted; leaving it would make
`Session::checkTokenCredentials()` call `checkPassword()` and mark the token invalid once the password is
gone. Clearing both columns turns them into passwordless tokens, which that method accepts.

## R15. Group access (FR-011, FR-012)

**Decision**: A manager may add the account to a group when the manager is a member of it, the group is not
`admin`, holds no delegation, has no sub-admin relation to the account, and group sharing with it is allowed
(`IManager::allowGroupSharing()` and `shareapi_exclude_groups` via `ShareDisableChecker`). Instance admins use
the existing Accounts list; the core guards of R7 apply there. The Access panel lists incoming shares through
`OCP\Share\IManager::getSharedWith()` and memberships through `IGroupManager::getUserGroups()`.

## R16. Badge number (FR-046)

**Decision**: An app-owned table `sa_badges` (`uid` primary key, `badge` with a unique index), exposed on the
personal-info page and in the admin's account editor through the app's own OCS routes. It is **not** added to
`IAccountManager`.

**Rationale**: `oc_accounts_data` has no uniqueness, is rewritten on every profile save, is written for every
scope, and is read by the system address book, the lookup-server job, the profile page and sharee search —
nine places would need to learn to hide the field. A separate table makes "private, never published, not
searchable, unique" true by construction, and the unique index makes concurrent claims of one number safe.

**Alternatives considered**: `IAccountManager::PROPERTY_BADGE_NUMBER` with `SCOPE_PRIVATE` (rejected for the
reasons above).

## R17. Scan to me (FR-038 – FR-045)

**Decision**:

- Routes carry `#[TokenScope(TokenScopes::SCAN_WRITE)]` and `#[ServiceTokenRoute]`. The acting token id comes
  from the session (`token-id`).
- Recipient resolution accepts `username` or `badge:<number>` and returns only the display name. All refusals
  (scan off, unknown, disabled, service account, opted out, outside the allowed groups) return the same 404.
  Lookups are limited with `ILimiter::registerUserRequest()` using an identifier that contains the token id
  (30 per minute).
- Upload: the size is checked against the configured maximum (default 100 MB) from `Content-Length` and again
  while reading; the type is detected from content with `IMimeTypeDetector::detectContent()` on the uploaded
  temporary file and must be PDF, JPEG, PNG or TIFF; the name is reduced with
  `IFilenameValidator::sanitizeFilename()` after stripping any path; the target folder is the person's chosen
  folder if it still resolves by file id inside their own home storage and is creatable, otherwise `/Scans`
  (created on demand); `Folder::getFreeSpace()` is checked first and a failed write is reported as "storage
  full"; `Folder::getNonExistingName()` picks a free name and the write uses `newFile()`, retrying with the
  next name if creation collides.
- Writing goes through `IRootFolder::getUserFolder($recipientUid)`. The recipient's quota wrapper is applied
  for other users' homes by `SetupManager`. The device never receives a path or mount of the recipient.
- Every delivery is recorded in `sa_scan_deliveries` (token id, recipient, file id, time). *Recent scans* and
  *Print again* read only rows of the same token id and recipient from the last 15 minutes, newest 5, and
  re-check that the file still exists in the recipient's home. Thumbnails use `IPreview::getPreview()`.
- Activity: one event of app `service_accounts`, type `scan_to_me`, author = the service account, affected
  user = the recipient.
- The Scans-folder chooser is a section in the Files settings dialog
  (`apps/files/src/components/FilesAppSettings/`), stored through the app's own route because
  `apps/files/lib/Service/UserConfig.php` only supports enumerated values. It stores the folder's file id and
  accepts only creatable folders in the person's own home storage (not received shares, not external mounts).

## R18. Activity, notifications, mail and audit (FR-054 – FR-056)

**Decision**:

- Activity: `IProvider` + `ActivitySettings` registered in `info.xml` `<activity>`, events published once per
  affected user (the account and each current manager) with the author set explicitly, because jobs and the
  pairing route have no session user.
- Notifications: one `INotifier` registered with `registerNotifierService()`. Mail uses `IMailer` and
  `IEMailTemplate` as `apps/settings/lib/Hooks.php` does.
- Audit: `CriticalActionPerformedEvent` with operations named `service_accounts.<entity>.<action>` (the
  three-part format is validated by the event in 36). Refused management attempts are audited from the app
  middleware.
- A single `EventPublisher` service builds all three, and its parameter types accept token *ids* and code
  *ids* only, so secrets, codes and delivery bodies cannot be passed to it.

`apps/activity` and `apps/notifications` are shipped but are not part of this checkout; only their `OCP`
interfaces are used.

## R19. User interface

**Decision**: Vue 3, TypeScript, Pinia and `@nextcloud/vue` 9, built by the root Vite configuration
(`vite.config.ts` `modules`). Entries in `apps/service_accounts/src`: `settings-admin` (policies, all
accounts, create), `settings-personal` (accounts I manage, account page), `files-settings` (Scans folder),
`personal-info` (badge number, opt-out).

Changes to existing screens: a *Service* badge, a *Service accounts* filter and a *Convert* action in
`apps/settings/src/sections/account-management/`; the account type and description in the provisioning API's
user data; and a badge in `apps/files_sharing/src/components/SharingInput.vue`, fed by two new fields on the
sharee row. The sharee row is produced by one core plugin and one controller, so the authenticated Files view,
and every other place that embeds the sharing input, get the badge together. Public share pages have no sharee
search.

All user-supplied text (device name, description, token name) is rendered through Vue text interpolation,
never `v-html`, and is length-limited on the server (device and token name 128, description 500).

## R20. Tests and tooling

**Decision**: PHPUnit for PHP (`apps/service_accounts/tests`, `tests/lib/...` for core changes, run with
`./autotest.sh sqlite <path>`), Vitest for the front end (`*.spec.ts`), `composer run openapi` for the
generated specifications, `build/autoloaderchecker.sh` after adding PHP files, `composer run cs:check` and
Psalm. Concurrency guarantees of pairing are tested at the mapper level against a real database (`@group DB`).

PHP is not installed in the environment this plan was written in, so nothing here was executed; all statements
about existing behaviour come from reading the source.

---

## Open points for maintainers

1. **Size**: this feature cannot be one pull request under the repository's contribution rules. The plan
   proposes ten (see plan.md, *Delivery slices*). A tracking ticket should be opened and the core changes of
   slice 1 agreed before implementation starts.
2. **Public API**: `OCP\ServiceAccount\IServiceAccountRegistry` is new public API (`@since 36.0.0`).
3. **Ten deviations from the PRD** are listed in the spec's Assumptions and still need confirmation by the PRD
   authors; the plan implements the spec.
4. **Outbound proxy** limits address pinning for deliveries (R11).
5. **Delivery messages are not signed.** The spec does not ask for it; an HMAC header would need a shared
   secret per destination and can be added later without changing the message body.

# Research: Service Accounts

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Each entry records one decision that the plan depends on, the evidence found in this checkout, and the alternatives rejected. Paths are relative to the repository root.

## R1. Where the feature lives

- **Decision**: Put the feature in a new bundled app `apps/service_accounts/` (app id `service_accounts`, namespace `OCA\ServiceAccounts`). Keep changes to core limited to the user-layer chokepoints listed in R2 and R7, and to UI surfaces that the spec requires to show the Service marker.
- **Rationale**: The feature has its own tables, background jobs, settings section, Activity provider, notifications and CLI command. Bundled apps already own all of these (`apps/admin_audit` for audit, `apps/settings` for admin sections, `apps/files_sharing` for sharing). A new app keeps the core diff small and lets the feature be reviewed and shipped as a series of focused PRs (see plan.md, "Delivery in pull requests").
- **Evidence**: `apps/` contains 40+ bundled apps, each with `appinfo/info.xml`, and `core/shipped.json` lists the shipped apps. `apps/admin_audit/appinfo/info.xml` shows the registration pattern (background jobs and types declared in `info.xml`).
- **Alternatives considered**:
  - *Put everything in `lib/private/User` and `apps/settings`*: rejected. It couples a large, self-contained feature to core release cycles and makes the core diff unreviewable.
  - *Separate repository*: rejected. AGENTS.md limits this repository to core and bundled apps, and the feature must touch core user, sharing and account code.

## R2. Blocking password sign-in and password reset for service accounts

- **Decision**: Enforce "no password" at the user layer, not only in the UI. Two points:
  1. Service accounts are created and converted with no stored password hash. `OC\User\Manager` password checks (`checkPassword` and its no-login variant) return false for them. `OC\User\Session::loginWithPassword` (`lib/private/User/Session.php:635`) and `login()` (`:349`) therefore refuse them without any extra branch.
  2. A `BeforeUserLoggedInEvent` listener in the app (`lib/public/User/Events/BeforeUserLoggedInEvent.php`) refuses any login of a service account as a defence in depth, and `BeforePasswordUpdatedEvent` (`lib/public/User/Events/BeforePasswordUpdatedEvent.php`) refuses password changes.
- **Rationale**: The spec requires that web sign-in, the device and app login flows, and the password-reset flow all refuse service accounts (FR-002). Several paths reach the password check (`Session::login`, the login flow v2 in `core/Controller/ClientFlowLoginV2Controller.php`, and the lost-password flow in `core/Controller/LostController.php`). Blocking at the lowest common layer is more reliable than patching each controller.
- **Open point to verify during implementation**: `core/Controller/LostController.php` must be checked for whether it reaches a password-setting path that bypasses `BeforePasswordUpdatedEvent`. If it does, the fix is a `canChangePassword()` check there, which is a core change.
- **Alternatives considered**: *Random unguessable password*. Rejected: it hides the requirement in data and leaves a credential that could leak.

- **Verified** (T030):
  - `LostController::setPassword` (`core/Controller/LostController.php:185`) calls `$user->setPassword()`, and `User::setPassword` dispatches `BeforePasswordUpdatedEvent` before anything else (`lib/private/User/User.php:340`). The event is not skipped, so no `canChangePassword()` check was added. That check would not help anyway: `User::canChangePassword()` returns true for the Database backend.
  - Consequence: the lost-password flow does reach a password-setting path for a service account. The refusal therefore depends on `apps/service_accounts/lib/Listener/BeforePasswordUpdatedListener.php` throwing for service accounts. Without it, a reset would store a hash and the account could sign in. This must be confirmed on a live instance.
  - `ClientFlowLoginV2Controller` has no password check of its own. The grant step requires a web session (`userSession->getUser()`), and password sign-in goes through `Session::login`, which refuses accounts without a hash.
  - `Database::checkPassword` returns false for an empty hash. `createUserWithoutPassword` stores NULL, because `oc_users.password` is nullable (`core/Migrations/Version13000Date20170718121200.php`).

## R3. Token model: reuse app-password tokens, store the rest in the app

- **Decision**: Every service token is an ordinary authtoken row created through `OCP\Authentication\Token\IProvider::generateToken` (`lib/public/Authentication/Token/IProvider.php`), so the existing lookup, expiry, scope (`TokenScopes`) and revocation (`invalidateTokenById`) code runs unchanged. Data the core token table does not hold (creator, device name, last IP, rotation state, pending encrypted token, expiry notice state) lives in app tables keyed by the authtoken id (see data-model.md).
- **Rationale**:
  - `lib/private/Authentication/Token/PublicKeyToken.php` already carries `name`, `scope`, `expires` and `lastActivity`, which covers FR-007, FR-009 and FR-010.
  - `PublicKeyTokenProvider::invalidateTokenById` (`:277`) already writes the invalid hash to the cache, which satisfies the edge case where a disabled account's token is still in a cache (spec edge case, "refused on its next use").
  - `AppPasswordController::rotateAppPassword` (`core/Controller/AppPasswordController.php:164`) already implements the self-rotation endpoint used in FR-011, which is reused unchanged.
- **Gap**: The core token table stores no IP address. Last IP must be recorded in the app table. The plan uses a listener on token authentication (or the existing `TokenInvalidatedEvent` pattern for a new event if no authentication event carries the IP). This choice is open until the authentication hook is read during implementation.
- **Alternatives considered**:
  - *New token table in the app only*: rejected. It would duplicate authentication, expiry and scope logic, and the app-password endpoints would not see the tokens.
  - *Add columns to `oc_authtoken`*: rejected. It changes a core table for one app's needs.

- **Verified** (T089):
  - `PublicKeyTokenProvider::rotate` (`lib/private/Authentication/Token/PublicKeyTokenProvider.php:398`) changes the token hash and the encrypted private key of the loaded row, then calls `updateToken`, which runs `mapper->update`. The authtoken id does not change, so an `oc_sa_tokens` row keyed by the authtoken id follows the token through rotation. No core hook or event is needed.
  - No `tests/lib/Controller/` directory exists, so no `AppPasswordControllerTest` was added. A regression test (id unchanged after `rotate`) would belong in `tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php`.
  - `rotate` does not update the `app_password` value stored in the web session (`AppPasswordController.php:171`). After rotation, that session still holds the old token. Check on a live instance whether a second rotation from the same session fails.

## R4. Pairing codes: per-code counter and conditional updates

- **Decision**: Store a hash of the six-digit code (`IHasher`, `lib/public/Security/IHasher.php`) with the expiry, capacity, paired count, wrong-attempt count and state. Count wrong attempts and paired devices with conditional `UPDATE ... WHERE` statements inside `TTransactional` (`OCP\AppFramework\Db\TTransactional`, already used by `PublicKeyTokenProvider`). The fifth wrong attempt sets the state to used-up in the same statement.
- **Rationale**:
  - FR-017 and SC-005 (no more devices than capacity under concurrency) require the capacity check and the increment to be one atomic statement. A read-then-write sequence fails under load.
  - FR-018 forbids blocking a network address. Protection is therefore per code, and the global IP throttler (`lib/public/Security/Bruteforce/IThrottler.php`) is not used for pairing. The throttler's `registerAttempt` is only for the general login protection.
  - Six digits with five attempts per code gives a per-code success probability of 5 in 10^6. The account name is also required, which adds no secret but does not help an attacker.
- **Alternatives considered**:
  - *Use `IThrottler` per IP*: rejected by FR-018.
  - *Use `ILimiter` (`lib/public/Security/RateLimiting/ILimiter.php`)*: possible for an additional per-account ceiling, but not needed for the spec's per-code rule. It may be added later if the security review asks for it.

## R5. Automatic rotation and delivery

- **Decision**:
  - A `TimedJob` runs every 5 minutes. It handles pending deliveries, retries and due rotations. The five-minute cadence meets SC-007 (delivery within five minutes of rotation when reachable).
  - Rotation creates the new token first and stores its plaintext encrypted with `OCP\Security\ICrypto` in the app table. The old token is revoked only after a 2xx response, so it keeps working until delivery succeeds (FR-021).
  - Only one pending token per account is allowed, enforced inside a transaction that locks the account row.
  - Delivery uses `OCP\Http\Client\IClientService` with the per-request `nextcloud.allow_local_address` option set to true when the instance-wide delivery setting is on. The option is read in `lib/private/Http/Client/Client.php:51` and honoured by `DnsPinMiddleware.php:121`. Timeout is 10 seconds and redirects are limited to three.
- **Rationale**: The 30-day rotation and the 24-hour retry window (FR-020, FR-021) are scheduling rules. Storing the pending token encrypted lets retries send the same token without generating a new one each time.
- **Security note (flagged for review)**: Allowing private addresses is required by FR-024 and the spec's assumption. It makes the delivery endpoint a server-side request target. The delivery URL is therefore settable only by managers and integrations already holding a token of that account, and the instance switch (FR-036) can turn delivery off.
- **Alternatives considered**:
  - *Revoke the old token at rotation and retry the send*: rejected. It violates "the old token keeps working until the new one is delivered".
  - *Send tokens with a per-delivery signature*: not in the spec; out of scope.

## R6. Scan to me: identification, storage, listing

- **Decision**:
  - Badge number is a new account property on the existing account manager. The app adds `PROPERTY_BADGE_NUMBER` to `OCP\Accounts\IAccountManager` (`lib/public/Accounts/IAccountManager.php`) next to the other profile constants, with a private default scope. Identification uses `IAccountManager::searchUsers($property, $values)` (`:225`). Two matches are refused (FR-030).
  - Scans are written and read through `OCP\Files\IRootFolder::getUserFolder($uid)`. Listing and download resolve the person's chosen folder first, then verify the node is inside it before returning anything (FR-032).
  - The chosen folder is a per-user config value read through `OCP\IConfig` user values. It is not a new table.
- **Rationale**: The badge number is a profile field the person and administrators already edit through the account system, so it should be an account property (the profile page and visibility controls come with it). The scan folder is one small preference.
- **Alternatives considered**: *Badge number in the app's own table*: rejected. It would bypass the profile visibility and editing UI and duplicate the lookup.

## R7. Sharing search, account list and group picker

- **Decision**:
  - Service accounts are marked in sharing search results and in the account list. The marker comes from a small public read-only interface in `lib/public/` (`OCP\...` namespace, name to be chosen with the first PR) that the app implements, so core does not query app tables directly. The sharing sharee search is in `apps/files_sharing/lib/Controller/ShareesAPIController.php` (`search`, `:100`), and the sharing picker's group list is already filtered by the instance's group-sharing rules (FR-004, scenario 3 of User Story 4).
  - The account list is `apps/settings` users (`apps/settings/lib/Controller/UsersController.php`). It gets a *Service* marker and a filter, and a conversion action.
  - The manager group picker reuses the sharing dialog component (apps/files_sharing frontend) with no new picker.
- **Rationale**: The spec requires reuse of the sharing picker and the Service marker in two core UIs (FR-003, FR-004, FR-040). Each core change is small and reads from the app's table.
- **Alternatives considered**: *Build a new picker for managers*: rejected by the spec (FR-004) and by repository reuse rules.

## R8. Activity, audit and notifications

- **Decision**:
  - Activity: the app registers its provider and settings through `OCP\Activity\IManager` (`lib/public/Activity/IManager.php`: `registerProvider`, `registerSetting`, `publish`). Events go to the account and its managers (FR-039).
  - Audit: the app dispatches typed events for each FR-038 action. `apps/admin_audit/lib/Listener` subscribes and writes the audit log, which is the existing repository pattern (`apps/admin_audit/lib/Actions/Sharing.php` shows the action classes).
  - Notifications: `OCP\Notification\IManager` (`lib/public/Notification/IManager.php`) for managers, plus `OCP\Mail\IMailer` for the seven-day expiry email (spec assumption on email).
- **Rationale**: The events-then-listener pattern keeps the service accounts app free of audit-format code and matches how admin_audit already works.
- **Alternatives considered**: *Write audit rows directly from the service*: rejected. It couples the feature to one logging format.

## R9. Admin settings and delegation

- **Decision**: The admin section implements `OCP\Settings\IDelegatedSettings` (`lib/public/Settings/IDelegatedSettings.php`) so a group can be authorised for it (FR-001 "delegated service-account administrators"). The delegation uses `lib/private/Settings/AuthorizedGroup.php` and `AuthorizedGroupMapper.php`, which already back other delegated sections (e.g. `apps/federatedfilesharing/lib/Settings/Admin.php`).
- **Rationale**: Delegation is an existing core feature. Reusing it avoids a second permission model.
- **Alternatives considered**: *A new role table*: rejected. The spec requires only the delegated-admin role already in core.

## R10. Frontend and test stack

- **Decision**: Vue 3 (`package.json` pins `vue` `^3.5.46`) with `@nextcloud/vue` components, built with the repository's Vite setup. PHP 8.3 (`composer.json`: `"php": "8.3"`). Node 24 (`package.json` engines). Unit tests in `apps/service_accounts/tests/unit/` run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts`. Integration tests are Behat features in `build/integration/` (existing folders such as `dav_features`, `collaboration_features`). End-to-end UI tests use Playwright under `tests/playwright/e2e`.
- **Rationale**: These are the stack and test runners the repository already uses. AGENTS.md requires that every logic change be unit-tested and that runtime behaviour be checked on a live instance.
- **Alternatives considered**: none; the stack is fixed by the repository.

## R11. Converting an existing account in place

- **Decision**:
  - Conversion is allowed only for accounts in the Database user backend. LDAP and other external backends are refused, because the spec's "no password" rule cannot be enforced there.
  - Conversion refuses when per-user encryption keys are in use (the `encryption` app's per-user keys depend on the user's password). This is a decision the spec does not state, and it is recorded in plan.md's Complexity Tracking.
  - Existing app passwords are kept (spec US7). The account password hash is cleared.
- **Rationale**: Removing the password breaks encryption key recovery for accounts that rely on it. Refusing early prevents silent data loss, which is worse than a clear error.
- **Open point**: whether `encryption` keys are per-user in this checkout must be confirmed before implementation (the encryption app is in `apps/encryption`).

- **Verified** (T094):
  - Per-user keys are used exactly when the app config `encryption` / `useMasterKey` is false. `OCA\Encryption\Util::isMasterKeyEnabled()` (`apps/encryption/lib/Util.php:59`) reads it with default true. The `occ encryption:disable-master-key` command sets it to false.
  - The check for `ConversionService` is the generic core check that `LostController::setPassword` already uses: refuse when `OCP\Encryption\IManager::isEnabled()` is true and any module from `getEncryptionModules()` returns true from `needDetailedAccessList()`. The encryption module returns `!isMasterKeyEnabled()` from that method (`apps/encryption/lib/Crypto/Encryption.php:583`). The generic check works even when the encryption app is disabled.

## Resolved clarifications

The spec already records decisions for every PRD open question (spec.md "Assumptions", Q1 to Q4). No NEEDS CLARIFICATION markers remain in Technical Context. The points above that are marked *open* are implementation-time verifications, not questions for the user.

## Items to verify during implementation

1. Authentication event that carries the client IP (R3).
2. Whether `core/Controller/LostController.php` bypasses `BeforePasswordUpdatedEvent` (R2).
3. Whether per-user encryption keys are used by `apps/encryption` in this build (R11).
4. Exact Files personal-settings component to extend for the Scans folder choice (R6).

## Implementation decisions (recorded during /speckit-implement)

- Per-user encryption check (R11): `encryption` enabled for anyone and `encryption/useMasterKey` false. The encryption app reads the same key in `apps/encryption/lib/Util.php`.
- Last IP is recorded by `DeviceAuthenticator` on token use, not by a separate authentication listener.
- A single typed `ServiceAccountEvent` carries every audited and Activity action.
- Pending rotation data lives on the new token's row, encrypted.
- The token list reports `rotatedAt` as `createdAt`, because `sa_tokens` has no creation column.
- `PairingCode` and `ScanGroup` are mapped from `sa_pairing_codes` and `sa_scan_groups`. Unused mapper methods were removed.
- The Activity provider is registered in `Application::boot`, not in `info.xml`.

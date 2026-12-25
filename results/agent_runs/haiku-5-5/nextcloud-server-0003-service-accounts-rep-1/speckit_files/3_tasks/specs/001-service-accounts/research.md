# Research: Service Accounts

**Feature**: `001-service-accounts` | **Date**: 2026-12-24 | **Input**: [spec.md](./spec.md)

This document resolves the open technical questions for the plan. Each entry gives the decision, the reason, and the alternatives that were rejected. Clarification decisions taken in the specification (Assumptions section) are not repeated here unless they constrain the design.

Codebase facts were read from the repository at `version.php` = `36.0.0 dev`.

---

## R1. Where the feature lives: new bundled app `service_accounts`

**Decision**: Implement the feature as a new bundled app at `apps/service_accounts/` (app id `service_accounts`, namespace `OCA\ServiceAccounts`). Core receives only the minimal hooks listed in R3 to R5 and R9.

**Rationale**:
- The feature has its own tables (accounts, managers, codes, tokens metadata, deliveries, scan log), background jobs, notifications, mail, a settings section, and an API. Nextcloud keeps such features in `apps/<name>` and wires them through `IBootstrap` (for example `apps/files_reminders/lib/AppInfo/Application.php`).
- Keeping it in an app keeps the core diff small and reviewable, which matches the AGENTS.md rule to keep PRs focused.
- The app can be disabled as a whole, which is a natural fit for the instance-level "feature on/off" requirement (FR-042).

**Alternatives considered**:
- *Put the feature in `lib/private` and `core/`*: rejected. It would couple a large optional feature to core upgrades and make core reviews harder.
- *Put it in `apps/settings`*: rejected. Settings is the UI host, not a domain owner, and would take on tables and jobs it does not own.

---

## R2. Modelling a service account: own tables, not `IUser` managers config

**Decision**: Store service-account state in the app's own tables (see `data-model.md`). Do not reuse `IUser::getManagerUids()` / `setManagerUids()` for the managers of a service account.

**Rationale**:
- `IUser::getManagerUids()` (`lib/private/User/User.php` ~line 607) stores the user's *line manager* (organisational hierarchy, user config key `settings/managers`). The spec's managers are a different concept: they administer a non-personal account and may be groups (FR-001). Reusing the key would mix the two meanings and break the org-chart use of that field.
- Managers must be able to be groups, which the user config cannot express.
- Pairing codes, token metadata, delivery state and scan logs need relational storage and atomic updates (R6, R7), which user config cannot provide.

**Alternatives considered**:
- *User config keys only*: rejected for the reasons above, and because the wrong-attempt counter needs an atomic increment.
- *Flag in `oc_accounts`*: rejected. The account table belongs to the Accounts subsystem and does not hold per-service settings.

---

## R3. Disabling a service account without losing its tokens

**Decision**: A service account's disabled state lives in `service_accounts` (column `enabled`). The core user stays enabled. A new vetoable event is dispatched from the token-validation path in `OC\User\Session`, and the app refuses tokens of disabled accounts through it. Pairing is refused by the app's own controller.

**Rationale**:
- Core already handles disabled users in `OC\User\Session` (`lib/private/User/Session.php` lines ~785–800). For a disabled user, a token is **invalidated (deleted)** (`invalidateToken`, line ~799). FR-036 and User Story 4 require re-enabling to make non-expired, non-revoked tokens work again. Using `IUser::setEnabled(false)` would delete the tokens and break that requirement. This conflict is the main reason for this decision.
- The veto event keeps the core change to one dispatch point and lets the app decide the policy.

**Alternatives considered**:
- *`IUser::setEnabled(false)`*: rejected because of token deletion (above).
- *Invalidate all tokens on disable and recreate them on enable*: rejected. Tokens would have to be re-issued, and token values would be lost.
- *Changing the core deletion to a soft-disable for every user*: rejected. It changes behaviour for all users and is outside this feature.

**Core change C1** (small, needs core review): add `OCP\Authentication\Events\BeforeTokenAcceptedEvent` (`@experimental 36.0.0`), dispatched from `OC\User\Session::validateToken()` and the token branch of `tryTokenLogin()` before the session is set up. A listener may refuse the token; a refused token is rejected but **not** deleted. Verify the exact call sites and the no-deletion path while implementing (task-level detail).

**Consequence**: SC-004 (no credential accepted one minute after disable) holds because the check runs per request and the disabled flag is read from the database. The `service_accounts` read may be cached for at most a few seconds, which keeps SC-004 within its one-minute window.

---

## R4. Refusing password sign-in and password reset

**Decision**: Two independent refusals:
1. Every service account gets an unusable password hash when created or converted (a random value that is never stored in clear text or shown). Conversion removes the old password (FR-038).
2. A listener refuses password login for service accounts on `BeforeUserLoggedInEvent` (`lib/public/User/Events/BeforeUserLoggedInEvent.php`), which core dispatches in `OC\User\Session::login()` and `tryTokenLogin()`. Password reset is refused on `BeforePasswordUpdatedEvent` and in the reset controller (`core/Controller/LostController.php`, `email()` and `setPassword()`), by checking the service flag before any mail or change.

**Rationale**:
- Layer 1 guarantees that no code path can accept a password, including ones not covered by events.
- Layer 2 gives a clear, logged refusal and keeps the message generic (FR-018 applies to pairing; web sign-in uses the standard failure message).
- Legacy app passwords are **tokens**, not passwords. They are validated by `PublicKeyTokenProvider` and keep working after conversion (FR-039). The password listener must not block token logins. `BeforeUserLoggedInEvent` is also dispatched for token logins (`Session.php` line ~983), so the listener must check whether the credential is a token before refusing. Decision: the listener refuses only when the credential is a password, not a token. Confirm this split during implementation (open item O-2).

**Alternatives considered**:
- *Only the event veto*: rejected. A missed call site would leave a usable password path.
- *Only the unusable hash*: rejected. It does not stop password reset or mail.

---

## R5. Pairing codes and the 5-attempt limit under concurrency

**Decision**:
- Generate the 6-digit code with `OCP\Security\ISecureRandom` (`random(6, ISecureRandom::CHAR_DIGITS)` pattern) and store only its hash with `OCP\Security\IHasher` (the same hasher used for passwords). Codes are shown once (FR-020).
- Count wrong attempts in the `service_account_pairing_codes` row with a single conditional SQL update: `UPDATE ... SET wrong_attempts = wrong_attempts + 1 WHERE id = ? AND used_up = false AND wrong_attempts < 5`. The code is verified only after a successful increment check, so concurrent wrong attempts cannot exceed 5 (SC-007, edge case "two devices pair at the same moment").
- Device capacity is taken the same way: `UPDATE ... SET devices_paired = devices_paired + 1 WHERE id = ? AND devices_paired < devices_allowed`. This keeps the capacity atomic.
- Pairing is **not** passed through `OCP\Security\Bruteforce\IThrottler` (FR-019). The per-code counter is the protection.

**Rationale**: A 6-digit code has 10^6 values, so the per-code counter is what makes guessing infeasible. A conditional update is the only approach that stays correct under concurrency without a separate lock. The database is the single source of truth, so no in-process lock is needed.

**Alternatives considered**:
- *Read–check–write in PHP*: rejected. Race window allows more than 5 attempts.
- *`IThrottler`*: rejected by FR-019 (shared public address at a site).
- *Storing codes in clear*: rejected. Codes live in the database for 7 days; a hash limits exposure.

---

## R6. Token issuance, scope, expiry and the "service token cannot manage" rule

**Decision**:
- Service tokens are normal app passwords created through `OCP\Authentication\Token\IProvider::generateToken()`. Type `PERMANENT_TOKEN`, an expiry set from the requested lifetime (at most the instance maximum, FR-013), and a scope blob using the existing token-scope mechanism (`OC\Authentication\Token\TokenScopes`, `IToken::setScope()`). Default scope is "Everything this account can reach" (full access, no `scopes` key).
- Expiry is enforced by core (`ExpiredTokenException` in `lib/public/Authentication/Exceptions/`). The app does not reimplement it.
- Renewal, revocation and rotation use `IProvider::setExpires()` / `invalidateTokenById()` and the rotation path. Pairing-issued tokens are named after the device and carry the device name in the token name field.
- **FR-014 (service token must not manage tokens)** is enforced by an explicit check in every management endpoint, before the operation: the caller must be an authenticated **human user** who is a manager or administrator of the account, and a token of a service account is refused. This is a permission check in the controller, not a scope or UI rule (AGENTS.md: access checks before the operation, never only in the UI).
- Device and scan endpoints use `#[TokenScope]` (`lib/unstable/AppFramework/Http/Attribute/TokenScope.php`) with app-owned scopes `service_accounts:scan:deliver`, `service_accounts:scan:list`, `service_accounts:tokens:rotate`, `service_accounts:delivery:configure`. Management endpoints carry no `#[TokenScope]`, so app-password tokens limited to scopes are refused there by core.

**Rationale**: Two layers are used on purpose. The scope limits what a device token can call. The explicit identity check stops a full-access service token from managing tokens, which the scope model alone would not prevent (full-access tokens have no scope restriction).

**Alternatives considered**:
- *Rely on the scope model only*: rejected. Full-access tokens would pass.
- *New token type*: rejected. The existing token table and provider cover expiry, last-used and last-IP, which FR-009 needs.

---

## R7. Last used, last IP and device name in the token list

**Decision**: Read `getLastActivity()`/last-check and the remote address already maintained by `PublicKeyTokenProvider::updateTokenActivity()`, and the token name for device tokens. Device name is the token name assigned at pairing; the list marks a token as "paired" through the `service_account_devices` row that links a token id to a device name.

**Rationale**: The core already records last activity per token. Adding a second source of truth would drift.

**Alternatives considered**: Own last-used column: rejected (duplication). Confirm during implementation that the remote-address column is populated for app-password logins; if not, that is a core gap to flag, not to fix in this feature.

---

## R8. Automatic rotation and delivery

**Decision**:
- A `OCP\BackgroundJob\TimedJob` (hourly) finds accounts that have a delivery URL, delivery enabled on the instance, and `last_rotation_at` older than 30 days, and queues one rotation per account.
- Rotation creates the new token first, encrypts its value with `OCP\Security\ICrypto` into a `service_account_deliveries` row, and only after a successful delivery invalidates the previous rotation token. The old token stays valid until the new one is delivered or the 24-hour window closes (FR-023).
- Delivery attempts are `OCP\BackgroundJob\QueuedJob`s with increasing waits (for example 1, 5, 15, 60 min, then hourly) until the 24-hour window closes. Each attempt is written to `service_account_delivery_log`.
- HTTP uses `OCP\Http\Client\IClientService` with `timeout` 10 s and `allow_redirects` `['max' => 3]`. The response body is cut to 4 KB before it is stored. Local and private addresses are allowed for this client only (`allow_local_address => true`, as already done in `lib/public/SetupCheck/CheckServerResponseTrait.php`), because delivery targets may be on the customer's network (FR-026).
- The delivery payload is JSON with the token id, value, and new expiry, sent over HTTPS when the URL uses it. Plain HTTP is allowed for internal addresses, as the spec requires.

**Rationale**: Queued jobs survive restarts and keep the retry schedule within the instance's job model. Encrypting the pending token value is the only way to deliver it later without keeping it in clear text.

**Alternatives considered**:
- *Deliver synchronously during the request*: rejected. Ten-second timeouts block the UI and do not survive restarts.
- *Generate the token at delivery time*: rejected. The old token must keep working until delivery succeeds, so the new one must exist first.

---

## R9. Scan to me: person lookup, Scans folder, recent scans

**Decision**:
- Person identification by username (`OCP\IUserManager::get()`) or badge number. Badge number is an account property. Use a new `oc_accounts` property key `service_badge` through `OCP\Accounts\IAccountManager` with a unique index in the app's `service_account_badges` table (`uid` PK, `badge` unique) so duplicates are refused at save time (FR-030).
- Who may receive scans: `service_accounts.scan_audience` (`all` or `groups`) and `service_account_scan_groups` (group ids). The refusal message is generic and does not reveal whether the username exists (FR-035).
- Scans folder: the person's chosen folder is a personal-settings value (user config key `service_accounts/scans_folder`, default `/Scans`). The file is written through `OCP\Files\IRootFolder` as the target user. Name collisions get a numeric suffix (FR-032). If the chosen folder is gone, the scan goes to `/Scans`, created if needed, and the person is notified (edge case).
- Recent scans: the app writes one row per delivered scan to `service_account_scans` (service account uid, person uid, file id, name, delivered_at). The list and reprint read only that table, limited to 5 newest rows for the caller's service account and the identified person (FR-033). Thumbnails come from the core preview generator (`OCP\IPreview`).
- Quota: checked with `OCP\Files\Storage` free-space / user quota before write (edge case "larger than the person's remaining quota").

**Rationale**: Recording delivered scans in the app is the decision on FR-033 from the spec: it avoids exposing another person's files to a device. Reading from the app's own table is also cheaper than scanning the folder.

**Alternatives considered**: Listing the whole Scans folder (the PRD's literal design): rejected per the spec's security decision. Storing thumbnails: rejected; previews are generated by core on demand.

---

## R10. Admin section, delegation, and the "Service" badge

**Decision**:
- Admin section "Service accounts": `OCP\Settings\ISettings` + `OCP\Settings\IIconSection` in `apps/service_accounts/lib/Settings/`, delegable through `OCP\Settings\IDelegatedSettings` (FR-041). Instance on/off, delivery on/off and maximum token lifetime (7–365, default 90) are read through the config lexicon registration (`IRegistrationContext::registerConfigLexicon`), which is already in the bootstrap API.
- Badge in the account list (FR-003): the user list in `apps/settings` (`apps/settings/src/components/Users/`) shows a "Service" marker from a per-user flag served by the app's API. Decision: the flag is returned by the app's list endpoint and joined on the client, so `apps/settings` does not need a PHP change beyond exposing the data it already loads. Filter "Service accounts" is a client-side filter on that flag.
- Sharing search and Smart Picker (FR-003, FR-046): implement `OCP\Collaboration\Collaborators\ISearchPlugin` in the app (pattern used by `lib/private/Collaboration/Collaborators/*Plugin.php`), returning the display name and description with a "Service" subline. The existing sharing and Smart Picker consumers already render the collaborator search results, so the badge appears in every context the AGENTS.md rule lists.

**Rationale**: Reusing the existing collaborator plugin mechanism keeps sharing search in one code path. The settings list needs only one extra field.

**Alternatives considered**: Hard-coding the badge in the Vue component by account name prefix: rejected (not a reliable marker). A separate search endpoint for the picker: rejected (duplicate logic).

---

## R11. Group membership picker and folder access

**Decision**: Group membership is stored with the normal Nextcloud group backend (`OCP\IGroupManager::addToGroup()` / `removeFromGroup()`). The picker lists `OCP\Share\IManager`-allowed groups, the same source as the sharing dialog (FR-004). Folder access then follows from the existing share-to-group behaviour; the app adds no access logic (SC-008).

**Rationale**: Access through groups already works for users; the service account is a user. The only new logic is the permission check on who may change membership (manager or administrator, FR-004 and User Story 5).

**Alternatives considered**: A service-account-specific ACL: rejected. It would duplicate sharing and break SC-008.

---

## R12. Conversion of an existing account and legacy app passwords

**Decision**: Conversion (administrator only, FR-038) updates the `service_accounts` table for an existing uid, replaces the password with an unusable hash, and adds the named manager(s). Files, shares, group memberships and app-password tokens are not touched. Existing app-password tokens are listed as "legacy, no expiry" when their expiry is null (FR-039) and can be revoked from the account page with the existing token invalidation.

**Rationale**: Conversion in place is what keeps existing device connections working (SC-009).

**Alternatives considered**: Creating a new service account and migrating files: rejected (breaks shares and group memberships).

---

## R13. Notifications, mail, activity and audit

**Decision**:
- Notifications: `OCP\Notification\IManager` with a notifier registered in the app (`IRegistrationContext::registerNotifierService`). Used for manager added, code used up, failed delivery after 24 h, token expiring in 7 days (FR-011, FR-045).
- Mail: `OCP\Mail\IMailer` for the 7-day token expiry email (FR-011). Managers without an email address get the notification only.
- Activity (FR-034, FR-043): `OCP\Activity\IManager`. The activity app is **not** part of this repository (it is not in `apps/`). The app publishes events through the public API; without the activity app installed the call is a no-op, and this is recorded as a dependency in the plan.
- Administrator audit (FR-044): `apps/admin_audit` already subscribes to user and auth events (`apps/admin_audit/lib/Listener/AuthEventListener.php`, `UserManagementEventListener.php`). The app dispatches typed events for the audited actions, and `admin_audit` gets listeners that follow the same pattern.

**Rationale**: Each consumer stays in its own app, so no subsystem reaches into another's tables.

**Alternatives considered**: Writing audit rows directly from the service app: rejected. It bypasses the existing admin audit configuration.

---

## R14. Scheduled checks: expiry notices and token cleanup

**Decision**: A daily `OCP\BackgroundJob\TimedJob` sends the 7-day notice (FR-011, SC-005). Each notice is recorded once per token (`notified_at` in `service_account_tokens`) so managers are not spammed. Expired tokens are cleaned up by core's existing token cleanup (`lib/private/Authentication/Token/TokenCleanupJob.php`).

**Rationale**: Daily is enough for a 7-day notice window, and the once-per-token flag makes repeated runs safe.

---

## R15. Testing approach

**Decision**:
- Unit tests in `apps/service_accounts/tests/unit/` (PHPUnit), following the repository's existing app test layout (for example `apps/files_reminders/tests`). Target the behaviours that carry risk: pairing counters and the 5-attempt rule, disabled-account refusal, expiry and renewal arithmetic, scan-name collision suffixing, recent-scan filtering, redirect and body-cap handling.
- Integration tests for the database paths that need real SQL (conditional updates, unique badge) in `apps/service_accounts/tests/integration/` where the repo already runs DB-backed app tests, run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts` and `pgsql`.
- Frontend tests (Vitest, root `vitest.config.ts`) for the list filter and the one-time token dialog.
- Live validation on a Nextcloud instance is required by AGENTS.md; steps are in `quickstart.md`.

**Rationale**: Tests must fail if the behaviour breaks (AGENTS.md), so each risky rule gets a test that would catch its removal.

---

## Open items carried into the plan

| # | Item | Owner | Blocking? |
|---|------|-------|-----------|
| O-1 | Confirm the exact core call sites for C1 (`BeforeTokenAcceptedEvent`) and that a refusal does not delete the token | Implementer, during Phase 2 | Yes, for US4 |
| O-2 | Confirm that `BeforeUserLoggedInEvent` listeners can veto (throw) and distinguish password from token credentials | Implementer | Yes, for US1 AS4 |
| O-3 | Confirm the core `BeforePasswordUpdatedEvent` veto and the reset path in `LostController` | Implementer | Yes, for FR-002 |
| O-4 | Confirm that the remote address of app-password logins is stored (R7) | Implementer | No (fallback: show "unknown") |
| O-5 | Activity app is outside this repository; FR-034/FR-043 rely on it when installed | Product | No |
| O-6 | PRD open questions and the spec's Assumptions require product sign-off before the 18 December design review | Product | No (decisions taken, recorded in spec) |

# Research: Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No `NEEDS CLARIFICATION` markers were in the Technical Context. The spec's Assumptions section
already fixed the open PRD questions. The decisions below resolve the remaining implementation
choices. The PRD itself (sections 8 to 10: system design, API, data model) is not in the
repository, so the API and data model here derive from the spec and the existing code. Where the
PRD would decide differently, that is a contributor-level decision to confirm.

## 1. Where the feature lives

- **Decision**: New bundled app `apps/service_accounts` (app id `service_accounts`), enabled by default, with the rest of the logic in it.
- **Rationale**: Bundled apps are how Nextcloud ships self-contained server features (`apps/files_reminders`, `apps/webhook_listeners`, `apps/admin_audit`). FR-041 requires an instance-wide on/off switch and the feature must be removable without leaving core code behind.
- **Alternatives considered**:
  - All in `lib/private`: rejected, because it blocks the independent switch and bloats core.
  - A separate repository: rejected, because the contribution guidelines in AGENTS.md cover this repo only and the feature touches core login.

## 2. Service-account flag and login refusal (FR-002, SC-003)

- **Decision**: A user is a service account when user config `core`/`service_account` is `1` (`OCP\IConfig::getUserValue`). The login chain gets a new `ServiceAccountCheckCommand` next to `UserDisabledCheckCommand` in `lib/private/Authentication/Login/`. It refuses password login before `checkPassword`. The app-password creation paths (`AppPasswordController::getAppPassword`, `ClientFlowLoginController`, login flow v2) refuse service accounts. The password-reset flow refuses them as well.
- **Rationale**: `IConfig` user values need no schema change, and core can read them without depending on the app. The login chain already has the refusal pattern (`UserDisabledCheckCommand`).
- **Alternatives considered**:
  - An app-owned table read from core: rejected, because core would depend on an app.
  - A new `IUser` method: rejected, because it changes the public `OCP\IUser` interface for one feature. It would be a separate API decision for maintainers.
- **Verify before coding**: list every path that can create a password for a user (`AppPasswordController`, `ClientFlowLoginController`, `LoginFlowV2Service`, `ChangePasswordController`, `OC\Core\Command\User\AddAppPassword`) and confirm each one has a single guard point.

## 3. Creating an account without a password (FR-001, FR-002)

- **Decision**: Create the account through `IUserManager::createUser` with a random 64-character string, then store the user with no usable password. The hash the DB backend stores is random and unknown to everyone. Password policy (`ValidatePasswordPolicyEvent`) is bypassed for this internal value. The login refusal in decision 2 is the actual guard.
- **Rationale**: `OC\User\Database::createUser` requires a password argument and dispatches `ValidatePasswordPolicyEvent`. Passing a random value avoids a special backend. Defence in depth comes from the login refusal, not from the hash.
- **Alternatives considered**:
  - A custom user backend for service accounts: rejected, because user backends are a large surface (search, display names, sharing) and the spec says accounts behave like ordinary accounts.
  - Passing an empty string: rejected, because the password policy event and some backends reject it.
- **Verify before coding**: check what `Database::checkPassword` returns for a random value (it must never match a login), and that `ValidatePasswordPolicyEvent` listeners are not run for this path.

## 4. Tokens: issuing, scope, expiry (FR-007 to FR-011)

- **Decision**: Use `OCP\Authentication\Token\IProvider::generateToken` with `IToken::PERMANENT_TOKEN`, `TokenScopes` for scope (null scope means "everything this account can reach", the existing default), and `expires = now + lifetime`. The lifetime is capped at the instance maximum (FR-042). Metadata the core token does not hold (creator, device name, lifetime, pairing code, rotation state) goes in `oc_service_tokens` keyed by `authtoken.id`.
- **Rationale**: `PublicKeyTokenProvider::checkToken` already refuses expired tokens (`ExpiredTokenException`), so expiry and renewal need no new enforcement. Scope handling already exists in `AuthSettingsController::create` and `update`.
- **Alternatives considered**:
  - Extending `oc_authtoken` with feature columns: rejected, because every token would carry data it does not need.
  - Using `IToken::ONETIME_TOKEN`: rejected, because service tokens are used repeatedly.

## 5. Revocation and disabling (FR-010, FR-011, SC-004)

- **Decision**: Revoke calls `IProvider::invalidateTokenById`. Disabling the account sets the service-account state to disabled and sets the user to disabled (`IUser::setEnabled(false)`). Re-enabling restores only the account state. Revoked tokens stay deleted.
- **Rationale**: `invalidateTokenById` already invalidates the token cache. Disabled users are already refused in login (`UserDisabledCheckCommand`), but token authentication also has to refuse a disabled user (see verify item).
- **Verify before coding**: token-based auth (`Sabre Auth` with `Session::logClientIn`, OCS basic auth, `PublicKeyTokenProvider::getToken`) refuses a token whose user is disabled. `Session::isEnabled`/`UserDisabledCheckCommand` cover password login. If token auth does not refuse disabled users, add the check in the token auth path in core, which is an additional core change to add to the first PR.

## 6. Last IP on a token (FR-009)

- **Decision**: Add `last_remote_ip` (nullable string, 45 characters for IPv6) to `oc_authtoken` through a core migration. Set it in `PublicKeyTokenProvider::updateTokenActivity` from the request address that the caller passes or that `OCP\IRequest` provides.
- **Rationale**: The token has `last_activity` but no address, and the spec requires the last IP per token. The column is small and generic, so it is useful beyond this feature.
- **Alternatives considered**:
  - Writing the address in the app's `oc_service_tokens` on each request: rejected, because it needs a request listener on every token request and adds a write per request.
  - Logging only: rejected, because the spec requires the value in the token list.
- **Verify before coding**: the cost of one extra column update per token request is acceptable, and `updateTokenActivity` is not called on every request (it is throttled by `last_activity` granularity). If it is called per request, add the address write to the same throttled update.

## 7. Pairing codes (FR-014 to FR-020, SC-005)

- **Decision**:
  - Codes are 6 digits from `ISecureRandom::generate(6, ISecureRandom::CHAR_DIGITS)`. They are stored as `IHasher::hash($code)` (argon2id/bcrypt from core), so the value cannot be read back.
  - The device submits account name, code and device name. The server loads the active codes for that account (at most a few per account), then verifies each with `IHasher::verify`. This avoids a lookup key that would make codes guessable from the database.
  - Wrong attempts increment with a conditional update: `UPDATE ... SET wrong_attempts = wrong_attempts + 1 WHERE id = ? AND state = 'active' AND wrong_attempts < 5`. When the count reaches 5, the code is marked `used_up` and each manager is notified.
  - Device pairing increments `devices_paired` with a conditional update: `UPDATE ... SET devices_paired = devices_paired + 1 WHERE id = ? AND devices_paired < device_limit`. Only the request that changes a row issues a token. This makes SC-005 hold under concurrency without table locks.
  - The pairing endpoint does not call `IThrottler` (FR-018). Protection comes from the per-code counter.
  - Refusals for disabled, deleted or non-service accounts use the same response as a wrong code (FR-020).
- **Rationale**: The conditional updates are atomic on both PostgreSQL and SQLite, so they meet FR-019 and SC-005 without application-level locks. Hashing with `IHasher` reuses the existing password hashing.
- **Alternatives considered**:
  - HMAC with an instance secret: faster and lookup-friendly, but the instance secret becomes a second credential to protect and rotate. Rejected for this release.
  - Using `IThrottler` per code: rejected, because `IThrottler` is keyed by IP and the spec requires it not to block pairing.
  - Application-level `SELECT FOR UPDATE`: rejected, because it is not portable across the supported databases in the same way.
- **Verify before coding**: argon2id is available on the target PHP builds or bcrypt is the fallback used by `IHasher`. Check the chosen SC-005 test with the concurrent-pairing integration test in `tests/Integration`.

## 8. Delivery and rotation (FR-021 to FR-028, SC-006)

- **Decision**:
  - Rotation is driven by `RotationJob` (`TimedJob`, every hour). It selects accounts with a delivery address where `next_rotation_at <= now`.
  - For each token, the job creates a new token with the same scope, name and lifetime. It stores the pending pair in `oc_service_rotations` with the new token encrypted by `ICrypto` until delivery succeeds. The old token keeps working (FR-024).
  - Delivery uses `IClientService` with `allow_redirects.max = 3` (FR-023). Local network addresses are allowed (FR-027) by setting `nextcloud.allow_local_address`. Any 2xx counts as success (FR-023).
  - On success, the old token is invalidated and the pending row is removed. The new token is then the only valid one.
  - Failed attempts retry with increasing waits (5 min, 15 min, 1 h, then hourly) until 24 hours have passed. At that point managers are notified and the old token expires at its original expiry at the latest (FR-024).
  - Each attempt writes one `oc_service_delivery_log` row with time, address, status, duration and the first 4 KB of the body (FR-026).
  - Test delivery sends a sample payload that does not rotate anything (FR-025).
  - Disabling the account cancels pending deliveries (spec edge case).
- **Rationale**: Keeping the old token until delivery succeeds is only possible if the new token is a separate row, which the core `IProvider::rotate` cannot provide because it replaces the hash in place. An encrypted pending value is needed to retry delivery without re-issuing.
- **Alternatives considered**:
  - `IProvider::rotate` in place: rejected, because the old token stops working immediately (violates FR-024).
  - Re-issuing on every retry: rejected, because each retry would create extra tokens.
  - A Nextcloud `QueuedJob` per attempt: considered for retries. Rejected for the first version, because one hourly `TimedJob` with `next_attempt_at` covers the 24-hour window and keeps the job count low.
- **Verify before coding**: `RotationJob` completing within one hour of due time (SC-006) on a large instance. Measure with the integration test.

## 9. Expiry reminders (FR-013)

- **Decision**: `ExpiryReminderJob` (`TimedJob`, daily) finds tokens expiring within 7 days that have not been reminded (`oc_service_tokens.reminded_at IS NULL`). It sends one notification (`OCP\Notification\IManager`) and one mail (`OCP\Mail\IMailer`) to each manager, then sets `reminded_at`.
- **Rationale**: The spec sets a single reminder point. Recording `reminded_at` makes the job idempotent. Renewal clears `reminded_at`.

## 10. Scan to me (FR-029 to FR-037)

- **Decision**:
  - The device calls a token-authenticated endpoint on the service account (`device-api.md`). The service validates the token, the account's Scan to me flag, the recipient policy (everyone or groups), and the target user's Scans folder.
  - Scans folder: `IConfig` user value `service_accounts`/`scans_folder`, default `/Scans`, created on first delivery. The person sets it in Files personal settings, which the app registers as a personal section.
  - Atomic write (FR-036): write to a `.<random>.part` file in the target folder, then `rename` to the final name only after the full body is written. On failure, the part file is removed. The final name is made unique with the usual Nextcloud `IFolder::getNonExistingName` (FR-032). Existing files are never overwritten.
  - Permission check before the write (FR-037): the scan folder is checked with `IRootFolder::getUserFolder` and `isCreatable`. If the folder is not accessible to the target user, the upload is refused and nothing is written elsewhere (spec edge case).
  - Listing: the five newest files with name, size, date and preview (`IPreview`). Download is by file ID.
  - Activity: `OCP\Activity\IManager` entries for the person and for the service account (FR-035).
- **Rationale**: Writing through the target user's folder means quota, sharing and versioning apply as for any upload. The part-file rename keeps uploads atomic on all supported storages.
- **Alternatives considered**:
  - Impersonating the user with a session: rejected, because it grants the device a session of the person.
  - Writing into a folder owned by the service account and then sharing: rejected, because it would change where files live, which the spec does not allow.
- **Verify before coding**: `IFolder::newFile` followed by `move` on the target storage (local and object storage) is atomic enough for "no partial file visible" with `.part` names hidden from listing.

## 11. Badge number (FR-033, FR-034)

- **Decision**: Add a `badge` property to `IAccountManager` (`ALLOWED_PROPERTIES`) with default scope `SCOPE_PRIVATE`. Store uniqueness in `oc_service_badges (uid unique, badge unique)` and update both in one transaction. The profile form shows the property for the person and administrators.
- **Rationale**: The profile already handles visibility scopes, so the badge reuses it (FR-034). The unique index is kept in the app's table because account properties cannot express a unique constraint.
- **Alternatives considered**:
  - Profile property only: rejected, because uniqueness (FR-033) is not enforced atomically.
  - A separate table only (no profile property): rejected, because visibility and profile editing would have to be rebuilt.

## 12. Accounts list, sharing dialog and delegation (FR-003, FR-004, FR-005, FR-047)

- **Decision**:
  - Accounts list (`apps/settings`): a service marker and a "Service accounts" filter, both driven by the flag in decision 2.
  - Sharing dialog: `ShareesAPIController::search` adds `isServiceAccount` and `description` in the sharee extra data. The sharing dialog renders the marker and description. Search by display name and description uses the existing sharee search.
  - Group picker: reuse the sharing dialog's group picker and its groups allowed for sharing (`IManager` share policy), so FR-005 and User Story 2 scenario 4 hold.
  - Delegation: a new `Section` in `apps/settings/lib/Settings/Admin` registered with `IDelegatedSettings`, so admins can delegate it to groups through `AuthorizedGroupService` (FR-047).
- **Rationale**: These extend existing screens and do not add new ones, which follows AGENTS.md "wire it up in every context".
- **Alternatives considered**:
  - A separate picker: rejected, because the spec requires the same groups as sharing.

## 13. Permissions (FR-006)

- **Decision**: `ServiceAccountAccessPolicy` is the single server-side check. Allowed actors: administrators, members of the delegated service-account admin group, and managers of that account. Every service method calls it before the change. Controllers do not check the UI state.
- **Rationale**: AGENTS.md requires access checks before the operation, and never only in the UI layer.

## 14. Audit and activity (FR-028, FR-045, FR-046)

- **Decision**: Admin audit entries go through `CriticalActionPerformedEvent` (the pattern in `AuthSettingsController::auditLog`). Manager activity goes through `OCP\Activity\IManager`. Notifications go through `OCP\Notification\IManager`.
- **Rationale**: Those are the existing channels, and `admin_audit` already listens to `CriticalActionPerformedEvent`.

## 15. Background jobs and retention (SC-006, FR-038)

- **Decision**: Three `TimedJob`s: `RotationJob` (hourly), `ExpiryReminderJob` (daily), `CleanupJob` (daily: purge expired pairing codes older than 30 days, delivery logs older than 90 days). Account deletion removes tokens, codes and logs (FR-038). Files follow the normal deletion rules.
- **Rationale**: `TokenCleanupJob` in core is the existing pattern for daily cleanup.

## 16. Instance settings (FR-041, FR-042, FR-043, FR-044)

- **Decision**: Stored in `oc_appconfig` for `service_accounts`: `enabled` (default `yes`), `max_token_lifetime_days` (7 to 365, default 90), `manager_groups` (empty means everyone), `delivery_enabled` (default `yes`). Set through the admin section and through `occ`.
- **Rationale**: `IAppConfig` is the standard store for app settings. The fixed values from the spec (30-day rotation, 24-hour window) are constants, as the spec's Assumptions require.

## 17. Conversion of existing accounts (FR-040, SC-009)

- **Decision**: Conversion sets the service-account flag, requires at least one manager, removes the password hash (`IUserManager` backend `setPassword` with an unusable random value), keeps files, shares, groups and existing app passwords, and records the event in the admin audit log. The same logic is used by the web action and `occ service-account:convert`.
- **Rationale**: Existing app passwords continue to work because they are separate `authtoken` rows and the password hash is not used for them. Verify this in the integration test for SC-009.
- **Verify before coding**: removing the password hash does not invalidate app passwords (`PublicKeyTokenProvider::updatePasswords` only runs on password change). Test with an existing app password on a sample account.

## 18. Testing approach

- **Decision**: Unit tests for each service under `apps/service_accounts/tests/Unit`. Integration tests in `apps/service_accounts/tests/Integration` for the concurrency guarantees (SC-005), rotation and delivery (FR-022 to FR-024), and conversion (FR-040). Frontend tests with Vitest. Playwright scenarios for the Accounts list and token flows.
- **Rationale**: AGENTS.md requires unit tests for each change, and the concurrency and delivery behaviour can only be checked against a real database.

## Open items for the contributor

1. Open a discussion ticket before coding (AGENTS.md: multi-subsystem feature with architectural decisions).
2. Confirm the core changes in decisions 2, 5 and 6 with maintainers, because they touch login, token authentication and `oc_authtoken`.
3. Confirm the badge design in decision 11 (profile property plus unique table).

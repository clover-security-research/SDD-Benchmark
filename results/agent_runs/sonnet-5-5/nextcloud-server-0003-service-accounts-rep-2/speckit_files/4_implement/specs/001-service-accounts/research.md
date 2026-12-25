# Research: Service Accounts

No `NEEDS CLARIFICATION` markers remained in the spec or Technical Context. The items below are design decisions made without a human available to ask, each grounded in the existing code.

## R1. How a service account is represented

- **Decision**: Keep the account as an ordinary user. Mark it with a core user preference (`core` / `service_account` = `1`, read with `IConfig::getUserValue`). Store everything else (managers, Scan-to-me settings, delivery config) in app tables keyed by uid.
- **Rationale**:
  - FR-005 requires shares, quota, files and activity to work unchanged, and FR-034 requires in-place conversion with data kept. A normal user row on its existing backend is the only way to get both.
  - Core login paths must refuse the account even if the app is disabled (spec US8.4), so the flag must be readable by core without the app.
- **Alternatives**:
  - A dedicated `UserInterface` backend: breaks in-place conversion and LDAP/SAML-backed accounts.
  - A flag column on `accounts`/`users`: requires a core schema change and hits every user query.
  - App-table-only flag: login refusal would silently disappear when the app is disabled.

## R2. Removing the password and refusing interactive login

- **Decision**:
  - On create/convert, set an unusable random password on backends that can change it. Skip this where `canChangePassword()` is false; the flag check still refuses login.
  - Add `ServiceAccountCheckCommand` to the login `Chain` (before `UidLoginCommand`).
  - Add a flag guard in `LoginController` (password reset requests), `ClientFlowLoginV2Controller` (grant), and `OC\User\Session` (`login`, session-token creation, `tryTokenLogin` when the request would create a session).
  - On conversion, delete the user's temporary session tokens (`IToken::TEMPORARY_TOKEN`) and keep the permanent app passwords.
- **Rationale**: The existing chain (`lib/private/Authentication/Login/*`) is the single place for credential login. SC-004 needs 100% coverage, so we guard each entry point and add an integration test per path. Token requests (Basic/Bearer on DAV/OCS) must keep working, so the guard targets session creation and not API authentication.
- **Alternatives**: Only blanking the password. This misses WebAuthn, SSO, remember-me cookies and password-reset mail.

## R3. Token storage and metadata

- **Decision**: Reuse `authtoken` rows (permanent type, `expires` set) for all service tokens. Add a side table, `sa_token_meta`, keyed by `token_id`, holding:
  - `created_by`, `device_name`, `pairing_code_id`;
  - `lifetime_seconds`;
  - `last_confirmed_at` (the last human issue/renew/pair);
  - `pending_delivery_id` and `superseded_token_id` for rotation;
  - a legacy marker.

  Last use and last IP come from the existing `last_activity` and the existing last-IP data, falling back to a new meta column if core does not record IP for tokens. This is confirmed at implementation.
- **Rationale**:
  - `Session`/`PublicKeyTokenProvider` already authenticate these rows for DAV, OCS and basic auth, so expiry, revocation, scope enforcement (FR-012) and wipe behave exactly as for app passwords.
  - Leaving `authtoken` alone avoids a risky migration of a hot table.
- **Alternatives**: New columns on `authtoken` (cross-cutting migration, 36.x upgrade risk) or a separate token system (duplicates auth and scope code, and violates FR-012).

## R4. Disabled account and instant revocation

- **Decision**:
  - Disable sets a second user preference (`core` / `service_account_disabled` = `1`). `PublicKeyTokenProvider`/`Session::checkTokenCredentials` rejects tokens whose user has the flag set.
  - Do not use `IUser::setEnabled(false)`, because that would hide the account from sharing and change file-sharing behaviour.
  - Revoke deletes the `authtoken` row (`invalidateTokenById`). The token cache TTL in `PublicKeyTokenProvider` is bounded (about 10 s), and the revocation path also clears the cache entry to meet SC-006.
- **Rationale**: Disabled and enabled are reversible, and both reuse the existing "reject at token check" behaviour. Files and shares stay intact.
- **Alternatives**: `setEnabled(false)` conflicts with FR-005 because shares to disabled users are hidden.

## R5. Scan-to-me token scope

- **Decision**: Register an app-defined scope `scan_to_me` following the `OCA\Files\TokenScopes` pattern used by `TokenScopes`. The default scope (null, full access, "Everything this account can reach") includes it. `ScanController` methods require the `scan_to_me` scope through the existing scope attribute check. No change to scope semantics (FR-012).
- **Rationale**: This is exactly how apps define scopes today: "each check names the one scope it needs".
- **Alternatives**: A custom check in the controller. It would bypass the central enforcement and drift from the existing behaviour.

## R6. Pairing correctness under concurrency

- **Decision**: Table `sa_pairing_codes`. The code is stored as a hash from `IHasher` (a slow hash). The check works in three steps.
  1. Unknown account and no active code give a dummy `IHasher::verify` call plus the same "invalid code" response and a similar response time.
  2. A wrong code does `UPDATE … SET failed = failed + 1, state = CASE WHEN failed + 1 >= 5 THEN 'used_up' END WHERE id = ? AND state = 'active' AND failed < 5` and checks the affected-row count.
  3. A correct code does `UPDATE … SET paired = paired + 1, state = CASE WHEN paired + 1 >= devices THEN 'used_up' END WHERE id = ? AND state = 'active' AND paired < devices AND expires_at > ?`. Zero affected rows means refusal.

  The 5-try limit applies per code, not per IP, and nothing uses `#[BruteForceProtection]`. Several devices behind one NAT address therefore do not block each other, and the spec says no per-address limit applies.
- **Rationale**:
  - Conditional single-statement updates are atomic on all three supported databases without explicit locks, so FR-018 holds for any parallelism.
  - A 6-digit code has only 10^6 values, so the hash is a deliberate secret-hygiene measure (not unreadable-by-brute-force). Safety comes from the 5-try cap and the 7-day expiry.
  - Because the code is hashed, SQL cannot compare it. Every attempt therefore first reserves a try with the guarded `failed + 1` update (step 2). Only if a row was affected does it run `IHasher::verify`. A correct code then claims a device slot (step 3) and refunds the reserved try in the same transaction. A parallel flood can thus never test more than 5 guesses.
- **Alternatives**: `SELECT … FOR UPDATE` (not portable to SQLite, and slower). A cache counter (not durable, and racy across nodes).

## R7. Delivery URL safety (SSRF)

- **Decision**: `DeliveryUrlValidator` accepts `https` (and `http` only when the admin allow-list covers the host). For each request, use `IClientService` with `allow_redirects` max 3 and `timeout` 10, plus a redirect-hop callback and the DNS-pinning middleware already in `lib/private/Http/Client`. The admin-configured allow-list (hosts and CIDRs) is passed to the client as a per-request option so that internal hosts are permitted only when listed. The global `allow_local_remote_servers` is not consulted for delivery, because the spec makes the allow-list the sole authority. The stored response excerpt is truncated to 4 KB and passed through a masker that replaces any occurrence of the sent secret with `****`.
- **Rationale**: `Client::preventLocalAddress` already blocks local addresses on every hop and under DNS rebinding. We extend it with an allow-list option instead of writing a second SSRF filter.
- **Alternatives**: Writing a separate filter in the app (duplicate logic) or reusing `allow_local_remote_servers` (all-or-nothing, and an admin-only system setting).

## R8. Rotation with "old secret valid until delivery"

- **Decision**:
  - `RotationJob` (TimedJob, 1 h) selects accounts with delivery on and a URL set, whose tokens were last rotated 30 or more days ago.
  - For each token it creates a new `authtoken` row with the same name and scope (not yet visible as replaced) and encrypts the new secret with `ICrypto` into `sa_deliveries`.
  - A `DeliveryService` attempt then POSTs the payload. On any 2xx it deletes the old `authtoken`, deletes the encrypted secret, and marks the delivery `delivered`.
  - Retry intervals are 1 min, 5 min, 15 min, 1 h, 3 h, then every 6 h, until 24 h after creation. Then the delivery is `abandoned`: the secret is erased, managers are notified, activity is written, and the old token stays valid until its own expiry.
  - The new token's expiry is `min(now + lifetime, last_confirmed_at + max_lifetime)` (FR-016). A manual or integration rotation (`POST /apppassword/rotate`) is subject to the same cap.
- **Rationale**: Creating the new token first keeps both secrets valid exactly as FR-022 demands, and the single `delivered` transition does the cut-over.
- **Alternatives**: Swapping the secret in place (old secret invalid immediately, which breaks FR-022).

## R9. Existing self-rotation endpoint

- **Decision**: Keep `POST /core/apppassword/rotate` (`AppPasswordController::rotateAppPassword`). Add a hook: when the calling token belongs to a service account, route through `ServiceTokenService::rotate` (applies the FR-016 cap, updates meta, and logs activity). A listener on a new core event (`AppPasswordRotatedEvent`) is the thin core touchpoint.
- **Rationale**: FR-010 says to use the existing capability. An event avoids a core dependency on the app.

## R10. Notifications, activity, mail, audit

- **Decision**: Use `OCP\Notification\IManager` with an app `Notifier`. Use `OCP\Activity\IManager` with a provider, setting and filter. Use `OCP\Mail\IMailer` with a plain template and an HMAC-signed renew link whose token is single-use and tied to the expiry timestamp. Use `OCP\Log\Audit\CriticalActionPerformedEvent` for audit entries, which `apps/admin_audit` already consumes. Expiry reminders are sent by an hourly job and recorded in `sa_token_meta.notified_for_expiry` (the expiry timestamp already notified), so the same expiry is never repeated (FR-011).
- **Rationale**: These are the standard integration points. The `notifications` and `activity` apps are separate repositories, so only the OCP interfaces are depended on. Without them the calls are no-ops (the spec accepts missing mail).
- **Alternatives**: Custom mail sender or log table (duplicate infrastructure).

## R11. Authorisation model

- **Decision**: `AccessGuard` answers four questions: instance admin, delegated admin (via `IDelegatedSettings` and the `authorized_groups` mechanism from `apps/settings/lib/Controller/AuthorizedGroupController`), manager of an account (direct user or via a manager group), and neither. Every controller method calls the guard first.
- **Rationale**: This satisfies the "check before the operation" rule from AGENTS.md and FR-006.
- **Alternatives**: Per-controller `#[AuthorizedAdminSetting]` only. It cannot express manager rights.

## R12. Group assignment limits

- **Decision**: For managers, `GroupController` offers and accepts only groups where `IGroupManager::isInGroup(manager, gid)` is true, and never `admin`. Admins may use any group except `admin`. Changes go through `IGroup::addUser`/`removeUser`, so existing hooks and events fire.
- **Rationale**: This implements the "no access beyond one's own" security decision in the spec.

## R13. Badge number

- **Decision**: New property `badge_number` in `IAccountManager` (default scope private, editable by the person and by admins). Add a uniqueness check to `AccountManager` validation, and an indexed lookup in `BadgeLookup` through `accounts_data`. More than one match is treated as ambiguous and indistinguishable from "not found".
- **Rationale**: Follows how other properties (`pronouns`, `role`) were added. The uniqueness check must run inside the update transaction to prevent a race between two profiles.
- **Alternatives**: A separate table (diverges from the profile model).

## R14. Scan to me file placement

- **Decision**: `ScanService` resolves the person (username or badge, same refusal for all failures), reads the allowed-groups setting, reads `files` / `scans_folder` user preference (default `/Scans`) and obtains the person's user folder through `IRootFolder::getUserFolder`.
  - The folder is created only when the setting is the default.
  - The write uses `NodeManager`'s `newFile` with a collision-free name via `Folder::getNonExistingName`.
  - Names are sanitised through `OCP\Files\...` filename validation (`IFilenameValidator`), with path separators and control characters stripped.
  - Quota and size are enforced by the storage layer.
  - Delivered files are recorded in `sa_scan_deliveries` (account, person, file id, time). `recent` and `download` are restricted to those rows, which enforces the "last 5 delivered by this account" privacy rule.
  - Thumbnails use `IPreview`, scoped by the same record check.
- **Rationale**: This reuses core file APIs, so quota, hooks, versions and activity behave normally. A tracking table is the only way to separate "delivered by this account" from other files.

## R15. Frontend

- **Decision**: Vue 3 + `@nextcloud/vue` components. The admin page and the manager page share components. The sharing-dialog badge reuses the existing search-result rendering via a `subline`/`shareWithDescription` field. The group picker reuses the sharing dialog's picker component pattern. The Users list gets a *Service* badge and filter through the existing `apps/settings` users UI.
- **Alternatives**: Declarative settings. They cannot express the token table or dialogs.

## R16. Metrics (SC-012)

- **Decision**: A `MetricsService` computes counts on demand from the tables above and exposes them through the existing OpenMetrics exporter if present, otherwise through the capabilities/`occ` output. Counters that cannot be derived from stored rows (reprint use, auto-rotated share) are stored as monotonic counters in `sa_metrics`.

## R17. Settings behaviour when lowering max lifetime

- **Decision**: On saving a lower maximum, `PolicyService` runs one bulk update shortening `authtoken.expires` to `now + max` where later, notifies the affected managers, and writes activity. A new token is validated against the policy at creation.

## R18. Out of scope (confirmed from the spec)

Federation, OAuth2 client credentials, a change to scope semantics, printing, converting back, and "Send to copier".

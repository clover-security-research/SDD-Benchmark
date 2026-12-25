# Phase 0 Research: Service Accounts

All decisions were taken without stakeholder input; each is recorded with rationale.

## R1. Where the feature lives
- **Decision**: New bundled app `apps/service_accounts`, with minimal core changes (login refusal, badge property, Scans folder preference).
- **Rationale**: Matches how comparable features (`files_reminders`, `webhook_listeners`) are structured; keeps the feature switchable (FR-037) and testable.
- **Alternatives**: Everything in core (too invasive); everything in the app (cannot reliably block every interactive path or extend account properties).

## R2. Marking an account as a service account
- **Decision**: Authoritative row in `service_accounts` plus a mirrored user preference `core/service_account=1`. Core reads only the preference through `IConfig`, so refusal works even when the app is disabled or the feature switched off (US6.3).
- **Rationale**: Core must never depend on an app being loaded for a security refusal. Preferences are not user-writable through the preferences API for unlisted keys.
- **Alternatives**: New user backend (breaks conversion in place, FR-007); a column on `oc_users` (core schema change, only database backend).

## R3. Passwordless and interactive refusal (FR-002, SC-004)
- **Decision**: Account is created through the database backend with an unusable random password, which is then cleared (empty hash never verifies). Refusals are added in: login `Chain` (`ServiceAccountCheckCommand`), `Session::login/loginWithCredentials/createSessionToken/loginWithToken` paths that would open a browser session, Login Flow v1/v2 grant endpoints, lost-password controller, and basic-auth session creation. Tokens still authenticate stateless DAV/OCS calls.
- **Rationale**: Defence in depth; each route has its own entry point, so one central check in `Session` plus route-level checks give 100% coverage, verified by a test enumerating routes.
- **Conversion** (FR-007): only users whose backend is the database backend can be converted (password hash is cleared; other backends keep external credentials, which would stay usable). Conversion of other backends is rejected with a clear message. Existing app passwords stay in `authtoken` and are listed as "unmanaged".

## R4. Token model (FR-008 to FR-014)
- **Decision**: A service token is a normal `authtoken` row (type permanent) with `expires` set and scope via the existing `TokenScopes`; an app table `service_account_tokens` stores lifetime, last rotation, device name, pairing id and creator. Expiry is enforced by core (`PublicKeyTokenProvider` rejects expired tokens); no second expiry check.
- **Rationale**: "Existing token scope choices unchanged", same revocation and last-activity data, and `IProvider::rotate` for FR-011 (a listener on rotation resets expiry from stored lifetime, capped by policy).
- **Disable** (FR-014): `IUser::setEnabled(false)` already makes token authentication fail; enabling restores unexpired tokens without touching them.
- **Max lifetime**: app config `max_token_lifetime_days` (default 90, validated 7–365); applied at issue, renew and pairing; existing tokens untouched until renewed.

## R5. Pairing codes (FR-015 to FR-020)
- **Decision**: Six-digit code from `ISecureRandom`, stored with `IHasher`-independent keyed hash (HMAC-SHA256 with instance secret, salted per code) since 10^6 space makes slow hashing pointless but plain hashes brute-forceable only with the secret. Atomic claim via a single conditional `UPDATE ... SET used = used + 1 WHERE id = ? AND used < devices AND state = 'active'` and checking affected rows; wrong attempts increment `failed_attempts` with the same conditional pattern. Replace creates a new row and marks older rows `replaced` in one transaction.
- **Rate limiting**: the pairing route is `#[PublicPage]` and `#[NoCSRFRequired]` with `#[BruteForceProtection]` omitted. Per-account limit uses `ILimiter::registerAnonRequest` keyed by account name hash (not IP) at 30 attempts/10 min; exceeding it returns 429 and notifies managers (once per window). Unknown accounts consume a limiter bucket keyed by the submitted name and return the generic error, so responses and timing do not reveal existence (a dummy hash comparison is performed).
- **Alternatives**: per-IP throttling (explicitly forbidden by FR-018); longer codes (spec fixes six digits).

## R6. Rotation and delivery (FR-021 to FR-028)
- **Decision**: `RotateTokensJob` (TimedJob, hourly) finds tokens with `last_rotation + 30d <= now` on accounts with a URL and delivery enabled, creates a replacement token, stores its secret in `pending_secret` encrypted with `ICrypto`, and queues delivery. `DeliveryRetryJob` (TimedJob, every 5 minutes) delivers with exponential backoff (1, 2, 4, 8, 15 min, then hourly until 24 h). On any 2xx the old token is removed and pending secret erased; after 24 h the old token is invalidated, pending secret deleted, managers notified.
- **HTTP**: `IClientService` with `allow_local_address=true` for this call only, timeout 10, `allow_redirects` max 3 (strict, further redirects fail), body logged truncated to 4096 bytes. Only `http`/`https` schemes accepted.
- **Rationale for SC-007** (within 30 days + 1 hour): hourly job cadence.
- **Test delivery**: payload `{"test": true, ...}` with no token.

## R7. Scan to me (FR-029 to FR-031)
- **Decision**: Three OCS endpoints scoped by an app-defined token scope `service_accounts:scan` (registered as an app scope via the existing scope registry; if the registry does not accept app scopes at implementation time, the permission is checked against `TokenScopes::fromBlob`). The scan file is written with the receiving person's `IRootFolder::getUserFolder()`, name uniqueness through `NewFileName`/`Folder::getNonExistingName`, upload to a temp name then rename so no partial file remains, quota checked with `getFreeSpace`. Delivered scans are recorded in `service_account_scans` (file id, uid, account) so listing and retrieval are limited to files this account delivered (spec decision). Thumbnails via `IPreview`.
- **Identification**: `badge:<n>` resolved by `BadgeResolver` (exactly one match); every failure returns the same 403 body.
- **Scans folder preference**: user preference `files/scans_folder` (default `/Scans`, never translated), UI in Files personal settings.
- **Badge number**: new `IAccountManager` property `badge_number`, default scope private, unique (validated in `AccountManager`; uniqueness lookup through `oc_accounts_data`).

## R8. Sharing search (FR-003)
- **Decision**: Extend the sharee search through a `ISearchPlugin`-based decorator (or a new `service_accounts` plugin registered in `Application`) that adds `description` and `isServiceAccount` to user results; match on description via the app table. The Accounts list in `apps/settings` gets a Service badge/filter through the existing users API (`isServiceAccount` field added by an `IUserInfo` listener).
- **Alternatives**: separate search endpoint (would miss the Smart Picker and public contexts).

## R9. Permissions and policy (FR-037, FR-038)
- **Decision**: `PermissionService` decides admin / delegated service-account admin / manager-of-account / token-itself; every controller method calls it before acting. Delegation reuses `AuthorizedGroup` through an `IDelegatedSettings` admin section. Policy writes require `isAdmin`. Manager groups: managers table has `type` user|group; a group manager counts only through live membership.
- **Manager eligibility policy**: app config `manager_groups` (empty = everyone).

## R10. Notifications, activity, audit (FR-032 to FR-034)
- **Decision**: `OCP\Notification` notifier for manager-named, expiry, used-up code, delivery failure, no-manager; `OCP\Activity` provider and setting; audit via `admin_audit` listeners on the app's own events (`OCP\EventDispatcher`), which carry ids only. Email reminder through `IMailer` with a signed one-click renew link (HMAC token, single use, checks manager identity at click time and requires login).
- **Secret hygiene**: events and log context never contain secrets; a unit test asserts this for each event class.

## R11. Metrics
- **Decision**: Expose counts through `OCP\Support\Subscription`-free `IUsageStatistics`-style via the existing `serverinfo`/OpenMetrics `IMetricFamily` registration where available; otherwise defer. Not part of the first PRs.

## R12. Remaining policy thresholds
- Per-account pairing attempt limit: 30 per 10 minutes. Reminder sent at `expires - 7 days`; for tokens with lifetime ≤ 7 days, at creation + 1 hour (once, tracked by `reminder_sent_at`).
- Reminder when feature is off: not sent.

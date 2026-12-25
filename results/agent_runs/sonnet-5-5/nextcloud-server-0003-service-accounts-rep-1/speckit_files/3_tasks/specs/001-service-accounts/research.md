# Research: Service Accounts

No `NEEDS CLARIFICATION` items remain. Each decision below was made without stakeholder input and is based on what the repository already offers.

## R1. Where the code lives
- **Decision**: New bundled app `apps/service_accounts`, plus small additive core hooks.
- **Rationale**: Matches how `files_reminders` and `webhook_listeners` are structured (migrations, jobs, notifier, OpenAPI). The spec's assumptions already say "bundled-app model". An app keeps the feature switch (FR-033) simple.
- **Alternatives**: Put everything in core (larger blast radius, hard to disable). A separate external app (cannot hook login and token validation cleanly).

## R2. Representing the account type
- **Decision**: A service account is an ordinary `oc_users` entry (so files, shares and groups work unchanged) with a row in `service_accounts` marking it. The account has no password hash and the app registers its flag on the user for provisioning API output.
- **Rationale**: Files, shares, quota and group-share inheritance (US1) need a real user. A marker table avoids touching the core user schema and makes in-place conversion (US6) a single insert plus password removal.
- **Alternatives**: A new user backend (breaks conversion of accounts from LDAP/database backends). A user preference flag (not queryable for filters and joins).

## R3. Refusing interactive and password paths
- **Decision**: Hook in the existing login chain. Add a login command that rejects service accounts before session creation, deny them in Login Flow v2 and password reset, and refuse password-based `checkPassword`. Tokens that are *not* service tokens cannot authenticate (app passwords remain valid only as legacy tokens, R5).
- **Rationale**: `lib/private/Authentication/Login` is a command chain, so an `ALoginCommand` fits. Covers FR-002 and SC-003.
- **Alternatives**: Random unknown password (still reachable by reset flows and brute force).

## R4. Token model and scopes
- **Decision**: Service tokens are `PublicKeyToken` rows of type permanent (app password) with `scope` JSON from `OC\Authentication\Token\TokenScopes`. Service-account metadata (creator, device name, pairing id, review date, last rotation, pending secret) lives in `service_tokens`, keyed by `authtoken.id`. A new scope `service_accounts:scan` gates the scan operations. Scope semantics are not changed.
- **Rationale**: Reuses existing hashing, expiry, last-used data and scope enforcement. The spec says Nextcloud 34 scopes are used unchanged.
- **Alternatives**: A parallel token table (duplicates authentication and the cache invalidation logic).

## R5. One list of every credential (FR-011)
- **Decision**: The account page lists every `authtoken` row for the account, joined with `service_tokens` where present. Rows without metadata are shown as *legacy*. A request-time check refuses credential-creating endpoints (`getapppassword`, Login Flow v2, app-password creation) when the caller authenticated with a service token for a service account.
- **Rationale**: Closes the "unlisted credential" gap with no schema change to `authtoken`. Legacy tokens get an expiry on conversion or when the policy lowers the maximum (US6).
- **Alternatives**: Blocking at the token-provider level (too wide, would break session tokens of normal users).

## R6. Expiry, renewal and review (FR-008, FR-010)
- **Decision**: Use the token `expires` column for validity. `service_tokens.reviewed_at` is the confirmation date and the cap is `reviewed_at + max_lifetime`. Renewal sets both. Rotation changes the secret only and never touches `reviewed_at`, and the effective expiry is `min(expires, reviewed_at + max_lifetime)`. Lowering the maximum recomputes expiry from `reviewed_at`.
- **Rationale**: Directly implements the "review vs rotation" decision in the spec.
- **Alternatives**: Reset expiry on rotation (violates SC-004).

## R7. Disable, revoke and authorization checks
- **Decision**: Disabling uses the core user *enabled* state, which already rejects tokens of disabled users, so SC-002 holds without scanning tokens. Revoke deletes the token through the provider, which invalidates the cache. Scan and token services call the permission check first and the storage afterwards.
- **Rationale**: Reuses the existing mechanism that is exercised on every request.
- **Alternatives**: A custom token check (a second source of truth).

## R8. Pairing (FR-013 to FR-017)
- **Decision**: Public OCS endpoint marked `#[PublicPage]` and `#[AnonRateLimit]`-free, so no address blocking. Codes are stored as a keyed hash (`ICrypto`/`IHasher` with the account id as part of the input). Counting uses a single atomic `UPDATE ... SET used = used + 1 WHERE used < capacity AND attempts < 5 AND state = 'active'` and the affected-row count decides success; wrong attempts increment `attempts` in an atomic update. Unknown account and wrong code take the same path, with a dummy hash comparison, and return an identical response.
- **Rationale**: Atomic SQL keeps counters exact under concurrency (SC-006) on every supported database without locking tables. An equal path avoids account enumeration.
- **Alternatives**: Read-modify-write in PHP (loses counts under load). Per-address throttling (rejected by FR-016).

## R9. Delivery and rotation (FR-018 to FR-025)
- **Decision**: A daily `RotateTokensJob` finds tokens due for rotation, creates a new secret, stores it encrypted (`ICrypto`) in `service_delivery.pending_secret`, and queues `DeliverSecretJob`, a timed job that retries with exponential backoff for 24 hours. On 2xx the old secret is swapped out and the pending secret is deleted. During the grace period both old and new secrets are accepted by keeping the old hash until delivery succeeds. If it never succeeds, the old token lives until its own expiry (spec decision). Each attempt writes a `service_delivery_log` row with the response cut to 4 KB.
- **Dual-secret validity**: A new secret needs its own `authtoken` row, so the pending one is created as a second token row that is activated on success and the old row is deleted. The pending row is not usable until the activation flag is set. (If product prefers otherwise, tasks can adjust.) The `authtoken` check for pending rows is made in the same validity hook as R7.
- **HTTP**: `IClientService` with `timeout=10` and `allow_redirects.max=3`. Because the stock client blocks local addresses unless allowed, a `DestinationPolicy` service validates host and resolved IPs against the admin allow list before every request and in a redirect `on_redirect` callback. Public addresses are allowed and private ones only if listed, and DNS is resolved once and pinned for the connection to avoid rebinding.
- **Rationale**: Meets the SSRF decision in the spec while reusing the shared client's proxy and certificate settings.
- **Alternatives**: Setting the global `allow_local_remote_servers` (too broad).

## R10. Scan to me (FR-026 to FR-029)
- **Decision**: `ScanController` with upload, list and download operations. Delivered files are recorded in `service_scans` (account, user, file id, delivered at), so listing and download can only reach rows from that account and the newest 5. Folder choice is the user config `files`/`scans_folder`, with a Files settings control. Uploads go through the user's own folder via `IRootFolder` as that user, using a temp name then rename for collision suffix handling (`NewFileName` helpers) so no partial file remains and quota errors surface cleanly. Thumbnails use the preview manager.
- **Rationale**: A table of delivered files is the only reliable way to separate scans from other files in the same folder (spec edge case 7).
- **Alternatives**: Tag or path-based filtering (can be faked by the person or lost on move).

## R11. Badge number (FR-029)
- **Decision**: New profile property `badge_number` in `IAccountManager`, private by default, editable by the person and admins. A uniqueness lookup goes through a dedicated lookup in the accounts table. Lookup of a person returns the same refusal for unknown, ambiguous or not permitted.
- **Rationale**: Extends the existing accounts API and profile UI instead of a parallel store.
- **Alternatives**: A user preference (not covered by the admin edit and scopes UI).

## R12. Notifications, Activity, audit, email
- **Decision**: Activity providers and a `Notifier` in the app. Expiry reminder is a daily job that sends one notification and one email per manager at 7 days with a Renew link that requires login. Audit entries use the events consumed by `admin_audit`, adding listeners there.
- **Rationale**: Same pattern as `files_reminders` and `admin_audit`.
- **Alternatives**: Custom log lines (not visible to auditors in the usual place).

## R13. Admin settings and delegation
- **Decision**: An admin settings section implementing `IDelegatedSettings` and stored in app config: `enabled`, `max_lifetime_days` (7–365, default 90), `manager_groups`, `delivery_enabled`, `delivery_allow_list`. The feature switch is the app's enabled state plus a config flag that makes tokens fail without deleting data.
- **Alternatives**: A new settings table (app config already fits).

## R14. Conversion
- **Decision**: `service_accounts:convert <uid> --manager <uid>` and an Accounts-list action share `AccountService::convert`, which in one transaction inserts the marker, removes the password hash, ends session tokens, sets legacy expiry on app passwords, and records audit.
- **Alternatives**: Delete and recreate (loses shares and files).

## R15. Metrics
- **Decision**: Aggregate counts computed on demand through existing usage-report hooks and not stored with personal data.

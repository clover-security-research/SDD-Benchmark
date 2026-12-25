# Research: Gitea Apps

Decisions taken without a human available; each was checked against the repository where noted.

## R1. Bot identity

- **Decision**: Reuse `user_model.UserTypeBot` (exists in `models/user/user.go`, listed in `AdminListedUserTypes`). The bot row has `ProhibitLogin = true`, a random unusable password hash, `IsActive = true`, name `<slug>[bot]`, and is created/deleted with the app. Bots are excluded from regular-user counts and from `IsIndividual()` checks.
- **Rationale**: Authors, assignees, allowlists, avatars and audit all key on `user.id`. A real row means issues, comments, statuses and commits attribute to it with no changes. Brackets are rejected by existing username validation, so a bot name cannot collide with a regular user.
- **Alternatives**: A virtual user like the Actions user (negative ID) cannot be allowlisted or stored as author without special-casing everywhere.
- **Follow-up for implementation**: `OAuth2.userFromToken` rejects non-`IsIndividual` users; bot auth therefore uses its own method rather than the OAuth2 path. Audit usages of `UserTypeBot` before coding to confirm that no feature already treats bots specially.

## R2. Installation token format and storage

- **Decision**: Opaque token `gia_<random>` (prefix lets the auth method skip other tokens without a DB hit). Stored as salted SHA-256 hash plus last eight characters, the same scheme as `auth.AccessToken` (`TokenHash`, `TokenSalt`, `TokenLastEight`). Shown once.
- **Rationale**: Satisfies "cannot be recovered" (FR-017) and individual revocation. A JWT-format token was rejected because revocation and suspension would need extra state anyway and the token could not be revoked by the holder.
- **Alternatives**: Signed stateless token (rejected: instant cut-off and holder revocation).

## R3. Instant cut-off

- **Decision**: No caching of validity. On each request the auth method loads token → installation → app and rejects when the token is expired or revoked, the installation is suspended or deleted, or the app is suspended or deleted. Repository reach is resolved from the token's stored repository list intersected with the installation's live coverage (selection rows, or the account's repositories for *All repositories*).
- **Rationale**: Meets SC-002 (5 s) with zero staleness; cost is a few indexed primary-key lookups. Gitea's per-request permission cache (`RepoUserPermissionCacheKey`) is request scoped, so it does not break this.
- **Alternatives**: Cache with short TTL (rejected: complexity and risk to SC-002); bump a counter on suspend (equivalent to lookups, more moving parts).

## R4. Permission enforcement for installation tokens

- **Decision**: Two layers.
  1. Repository/unit layer: `GetDoerRepoPermission` gets a third dispatch for app doers (as for Actions and deploy keys). It returns a `Permission` with unit modes taken from the app categories: contents → code, issues → issues, pull requests → pulls, releases → releases, commit statuses → status endpoints (a code-unit-adjacent capability checked where statuses are created), packages and members at owner level. Metadata is always read. Repositories outside the token list return `PermissionNoAccess`.
  2. Route layer: each category maps to a set of existing `AccessTokenScope` values and the doer carries that scope through `NewTokenExtDoerData`-style data so the existing `tokenRequiresScopes` checks apply. Categories with no mapping (user, admin, notification, activitypub, misc, tokens, apps, repository deletion) are denied.
- **Rationale**: Reuses two enforcement points that already exist and are exercised by tests, instead of adding checks to every handler. Deny-by-default matches FR-019.
- **Alternatives**: A new per-route annotation across all API routes (rejected: large surface, high regression risk). Verified that `ExtDoerData`, `GetDoerTokenScope` and `GetDoerRepoPermission` exist in `models/user/user_extdata.go` and `models/perm/access/repo_permission.go`.
- **Open implementation check**: Some repository endpoints require the broad `repository` scope; the mapping must be tested so a `contents: read` token cannot reach release or issue routes through that shared scope. The unit layer is the backstop for this.

## R5. App JWT authentication

- **Decision**: A dedicated `AppJWT` auth method for `/api/v1/app/*` only. It parses with `golang-jwt/jwt/v5` restricted to `RS256` (`WithValidMethods`), reads `iss` (app ID) first, loads only that app's active keys, verifies against them, requires `exp − iat ≤ 600 s`, allows 60 s leeway on `iat`/`nbf`, and rejects when the app is suspended or disabled. Active keys are RSA public keys of at least 2048 bits, stored as PEM with a fingerprint.
- **Rationale**: Mirrors the spec precisely (FR-014) and prevents key confusion by selecting keys by named app.
- **Alternatives**: Accept any app's key then compare `iss` (rejected: spec requires key to belong to the named app; this ordering also avoids timing differences).

## R6. User-to-server tokens

- **Decision**: Each app owns a linked `OAuth2Application` (new `oauth2_application.app_id`, hidden from the user's own OAuth2 application list). Client ID/secret come from it, so the existing authorization, refresh, and revocation code and UI are reused. Token resolution detects the app link and yields the grant's user with an "app-user" doer. Its repository permission is computed per request as: repositories covered by an active installation of the app on the owner **and** visible to the user, with rights `min(user permission, installation permission)`. Lifetime defaults (8 h access, 30 d refresh) are set from `[apps]` for linked applications only.
- **Rationale**: Spec dependency "reuses the existing authorization-code flow"; keeps SC-009 because ordinary OAuth2 applications keep their behavior.
- **Alternatives**: A parallel OAuth server (rejected: duplicates security-sensitive code).

## R7. "via <app>" attribution

- **Decision**: Add nullable `via_app_id` to `issue`, `comment`, `review` and `release`, set by the service layer from the doer (never from request input). Activity entries derive it from their linked record. Templates show a badge when set. Git commit contents are not altered (spec assumption).
- **Rationale**: These are the records Gitea shows. Setting it in services from the authenticated doer makes forgery impossible by construction.
- **Alternatives**: A side table keyed by record type and ID (rejected: join cost on every list view).

## R8. Event fan-out and delivery

- **Decision**: Hook into `services/webhook.PrepareWebhooks`, which already receives `EventSource` (repository/owner), the event type and payload. After repository, owner and system hooks it calls `app_service.PrepareDeliveries`, which finds active installations covering the repository whose app is not suspended, subscribes to the event, has been approved for it and holds read on the event's category, adds an `installation` object, stores an `app_delivery` row and enqueues it. Delivery reuses the webhook request builder and `egress.NewWebhookPolicy`, signs with `X-Gitea-Signature` (HMAC-SHA256 hex of the body with the app's webhook secret, the existing header). Retry follows the existing webhook retry setting. Lifecycle events are created by the install/suspend/selection services directly and bypass subscription filters.
- **Rationale**: Single choke point, no change to individual notifiers. A separate table avoids the `hook_task.hook_id` coupling to a `webhook` row.
- **Alternatives**: One webhook row per installation (rejected: would appear in repository/org webhook settings and API; permission semantics differ).
- **Event to permission map**: push/create/delete/release/repository → contents or releases as defined in [contracts/events.md](contracts/events.md); issues/issue comment → issues; pull request/review → pull requests; commit status → commit statuses; member → organization members.

## R9. Manifest flow and logo fetching

- **Decision**: `POST /user/apps/new?manifest` and `/organizations/{org}/apps/new?manifest` accept the manifest form field `manifest` (JSON) from an external site; because it is cross-site, the endpoint is exempt from CSRF only for rendering the confirmation page (no state change), and the confirm button posts a normal CSRF-protected form that carries a server-stored, signed copy of the validated manifest. Confirm creates the app and key, stores private key and webhook secret encrypted (`modules/secret`, verified to exist) in `app_manifest_code`, redirects to `redirect_url?code=…`. Conversion `POST /api/v1/app-manifests/{code}/conversions` needs no auth, is single use, expires in 10 minutes, and deletes secret columns on use or expiry (also swept by a cron task).
- **Logo fetch**: server-side HTTP client with `egress.NewWebhookPolicy()` checked on the connection (and therefore every redirect hop), max 5 redirects, 10 s timeout, size limit from settings, decoded and resized to 256×256 by the existing avatar helpers, stored in avatar storage. On error the page shows status, content type and the first 2 KB as escaped plain text, except when the egress policy blocked the host (no request made, no excerpt).
- **Rationale**: Spec Assumption "Logo fetch obeys existing outbound host policy"; the webhook policy is the one with the `ALLOWED_HOST_LIST` the spec refers to (`modules/egress/policies.go` verified).
- **Alternatives**: Linking to the remote logo (rejected: spec requires local storage).

## R10. Suspension, approval and "Updated" state

- **Decision**: The app stores its *requested* permissions and events. An installation stores the *approved* ones. The effective set for token issue, user-token evaluation and event delivery is the **intersection** of approved and currently requested, so narrowing applies immediately and widening applies only after an owner approves (which copies requested into approved). "Updated" is the non-empty difference requested − approved. Suspension has two flags: `installation.suspended_unix` and `app.suspended_unix` (instance-wide).
- **Rationale**: One rule covers FR-029/030 and User Story 7 without a change log table. Notification content is computed from the diff at save time.
- **Alternatives**: Versioned permission snapshots (rejected: not required).

## R11. Install-screen race (US1 scenario 6)

- **Decision**: The install form carries a hash of the permissions/events it displayed. Confirm recomputes and rejects with a refreshed screen if different.
- **Rationale**: Cheap, deterministic, no locking.

## R12. Branch protection allowlists

- **Decision**: Allowlists store user IDs, so a bot works with no model change. The user search used by the protected-branch settings is extended to include bots of apps with an installation on the repository owner. Enforcement needs no change because the doer is the bot user and the token's own permissions still cap it (R4).
- **Verified**: allowlist fields are `[]int64` user IDs in `models/git/protected_branch.go`.

## R13. Configuration

- **Decision**: New `[apps]` section: `ENABLED`, `ALLOW_USER_REGISTRATION`, `INSTALLATION_TOKEN_LIFETIME` (clamped to 1 h with a startup warning), `USER_TOKEN_LIFETIME`, `MAX_APPS_PER_OWNER`, `LOGO_MAX_SIZE`. Documented in `custom/conf/app.example.ini`; the docs-repo companion change is a follow-up outside this repo.
- **Disabled behavior**: A router middleware and the auth methods return 404/401 when disabled; data stays.

## R14. Audit

- **Decision**: Add actions to `models/audit/action.go` via `define(...)` and record with `audit.Record`; metadata carries IDs, names, changed fields and counts only, never secrets or tokens.

## R15. Edge cases handled by existing hooks

- Account deletion, repository deletion/rename/transfer: add installation cleanup in the corresponding service delete/transfer functions (repository rename needs no change because selection stores repository IDs).
- Bot sign-in: refused by `ProhibitLogin` and the absence of a password; SSH keys cannot be added to bots (no route for it).

## R16. Items intentionally deferred

- Check runs and annotations (spec Open question 3): permission category is named "commit statuses and checks" in UI text, with only statuses implemented.
- Product metrics endpoint: exposed through Site administration counts only (spec Assumption), no new metrics pipeline.
- Docs-repo configuration cheat sheet PR: separate repository.

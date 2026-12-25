# Phase 0 Research: Gitea Apps

All findings below were checked against this checkout (commit `23836eb610`). Paths are relative to the repository root. Nobody was available for clarification; each open point was decided here and is marked **Decided without confirmation** where a human may want to revisit it.

## R1. Prior art (GitHub Apps, GitLab)

- **Decision**: Follow the GitHub Apps model and REST shapes: `GET /app`, `GET /app/installations`, `POST /app/installations/{id}/access_tokens`, `GET /installation/repositories`, `DELETE /installation/token`, `POST /app-manifests/{code}/conversions`, RS256 app JWT with `iss` = App ID and a 10-minute cap, `<slug>[bot]` accounts, an `installation` object on webhook payloads, `installation` / `installation_repositories` lifecycle events.
- **Rationale**: `docs/guidelines-backend.md` requires API v1 to use GitHub's endpoints and fields where possible. App developers already own client code for these shapes.
- **Alternatives considered**: GitLab has no installable-app concept; its nearest features (group/project access tokens, service accounts) are the "machine user" model the spec replaces. A Gitea-specific API was rejected for the compatibility rule above.
- **Deliberate departures from GitHub** (all required by the spec): permission increases need installation-owner approval per installation (GitHub does the same); issued tokens are re-checked against present state on every request (GitHub lets a token live out its hour after some changes); failed logo fetches never show response content.

## R2. How an app-authenticated request is represented

- **Finding**: This codebase already carries "what credential is this doer using" on the user object: `user_model.User.ExtDoerData` (`models/user/user_extdata.go`), with implementations for Actions tasks, deploy keys and scoped tokens. `access_model.GetDoerRepoPermission` (`models/perm/access/repo_permission.go`) dispatches on it, and every repository surface already calls it: API (`routers/api/v1/api.go` `repoAssignment`), web (`services/context/repo.go`), Git over HTTP (`routers/web/repo/githttp.go`), LFS (`services/lfs/server.go`), packages linked to repositories. The value is serialised with `EncodeToString` and re-resolved by `user_model.GetDoerPermissionUser` for the pre-receive hook (`routers/private/internal_repo.go`) and LFS bearer tokens.
- **Decision**: Add one more `ExtDoerData` implementation, the *app doer*, with two kinds:
  - `app-installation:<installation token id>`, doer = the app's bot account;
  - `app-user:<oauth2 grant id>`, doer = the authorizing user.
  The encoded form carries **only the credential's identifier**. Permissions, coverage and suspension are looked up from the database each time it is resolved.
- **Rationale**: FR-024 demands present-state checks on every request and FR-025 demands identical limits on every surface. Carrying only an ID and resolving through the one existing dispatch point gives both, including in the Git hook process and in LFS tokens minted from an app credential. `RepoUserPermissionCacheKey` already includes the encoded ext data, so cached permissions cannot leak between an app doer and the plain user.
- **Alternatives considered**: (a) translating app permissions into an `AccessTokenScope` and reusing the personal-token path: rejected, scopes are coarser than the spec's categories (FR-026) and that path is default-allow. (b) a synthetic negative-ID system user like the Actions user: rejected, FR-029 needs a real, linkable `<slug>[bot]` author row.

## R3. Enforcing permissions: two layers, default deny

- **Finding**: Repository-level checks go through `Permission` per unit (`reqRepoReader(unit.TypeX)` / `reqRepoWriter(...)`), but a signed-in doer can do many things that are not repository-unit checks: `/user/*` settings, keys and tokens, creating repositories and organizations, starring, writing issues on any public repository, notifications, admin routes guarded by `ctx.Doer.IsAdmin` (`services/context/api.go` `IsUserSiteAdmin`).
- **Decision**:
  1. **Repository permission resolver** in `models/perm/access`: for an app doer on repository *R*, *covered* means an installation of the app on `R.OwnerID` that is not suspended, whose selection includes *R* (and, for an installation token, the token's own repository narrowing includes *R*). Not covered → exactly the anonymous visitor's permission. Covered → per unit, the grant for the unit's category, never above write, never admin or owner, combined with what an anonymous visitor may read. The grant is the minimum of: the app's current permissions, the installation's approved permissions, the token's narrowed permissions and, for a user-to-server token, the user's own unit access computed as a **non-administrator**.
  2. **Route allowlist** for app doers, evaluated after routing from the matched route pattern (`chi.RouteContext(ctx).RoutePattern()`, the mechanism `routers/common/blockexpensive.go` and `qos.go` already use, hooked with `Router.AfterRouting`). One table maps `METHOD pattern` to the permission category and level it needs. A route that is not in the table is refused for app doers. Non-`GET` routes additionally require the repository (or account) to be covered. The same idea guards the other routers: on the web router an app doer is accepted only on Git smart-HTTP and LFS routes; on the package router only when the account is covered and *packages* is granted.
- **Category → enforcement mapping**:

  | Category | Levels | Enforced through |
  |---|---|---|
  | metadata | read (always) | repository visible, repository/branch/tag metadata routes |
  | contents | read, write | `unit.TypeCode` (API contents, Git HTTP, LFS, pre-receive) |
  | issues | read, write | `unit.TypeIssues` |
  | pull_requests | read, write | `unit.TypePullRequests` |
  | releases | read, write | `unit.TypeReleases` |
  | statuses | read, write | commit status routes; write no longer implies `TypeCode` write for app doers (today `POST /statuses/{sha}` uses `reqRepoWriter(unit.TypeCode)`) |
  | packages | read, write | `services/context/package.go` `determineAccessMode` |
  | organization_members | read | members list routes of the installed organization |

- **Rationale**: Layer 1 alone is default-allow outside repositories; layer 2 alone cannot express per-repository coverage. Together an unmapped or new route is closed to apps until someone lists it (FR-027), and a mapped route still cannot exceed the installation (FR-026, SC-004).
- **Alternatives considered**: sprinkling `rejectAppDoer()` on sensitive groups (like `rejectPublicOnly()`): rejected, it fails open for every route someone forgets.
- **User-to-server and site administrators**: the authentication method returns the user with `IsAdmin` cleared in memory, because dozens of handlers read `ctx.Doer.IsAdmin` directly. No route that persists the doer's own user row is on the allowlist.

## R4. App credential (JWT)

- **Decision**: RS256 only, verified with `github.com/golang-jwt/jwt/v5` (already a dependency) using `jwt.WithValidMethods([]string{"RS256"})`, `jwt.WithLeeway(60s)`, required `iat` and `exp`, `exp - iat ≤ 10 min`. Verification order: parse unverified `iss` → load that app → try **only that app's** active keys. A separate auth method `auth.AppJWT` is registered **only** on the app endpoint group; the general API auth group never parses it, and the app endpoint group accepts nothing else (FR-010).
- **Rationale**: Binding key lookup to the named app is the spec's first departure from the PRD (FR-011). Gitea's own OAuth2 access tokens and Actions tokens are also JWTs sent as `Bearer`; keeping the app JWT on its own route group avoids any cross-acceptance. RS256 with 2048-bit keys generated server-side matches GitHub and what existing app libraries produce.
- **Alternatives considered**: EdDSA (smaller, but breaks GitHub client compatibility); looking keys up by `kid`/fingerprint across the instance (the PRD's flaw).
- **Key storage**: public key PEM, SHA-256 fingerprint, created and last-used timestamps. The private key is generated in memory, returned once as a PEM download and never stored.

## R5. Installation tokens

- **Decision**: Opaque random token with a fixed prefix (`gtai_`), stored as SHA-256 hash plus last eight characters, the same scheme as deploy-key tokens (`models/deploykey/deploykey_token.go`). The prefix lets `Basic` and `OAuth2` auth skip the lookup for every other credential. Lifetime `min(configured, 1h)`. Accepted wherever personal tokens are: `Authorization: Bearer|token`, and as the password of HTTP basic auth for Git, LFS and package clients.
- **Rationale**: A database row is needed anyway for revocation, narrowing and last-use; an opaque token cannot outlive its row.
- **Alternatives considered**: a signed JWT (no lookup, but revocation and narrowing need a row regardless).

## R6. Bot account

- **Finding**: `UserTypeBot` real users already exist (admin-created). They have no password (`services/user/update.go`), cannot be admins (`ErrBotCanNotBeAdmin`), are excluded from `CountUsers` (which counts `UserTypeIndividual` only) and are valid doers (`GetValidDoerUserByID`). `validation.IsValidUsername` (`^[\da-zA-Z][-.\w]*$`) already makes `[` and `]` impossible in ordinary names, so FR-004's "no ordinary account may end in `[bot]`" holds today.
- **Decision**: The bot is a `UserTypeBot` row named `<slug>[bot]`, created by a dedicated function that bypasses only the character check and still checks uniqueness and reserved names for the bare slug. Slugs follow the username rules, so the slug is checked against existing users/organizations and reserved names (FR-003). App-bot accounts are recognised by `app.bot_user_id`; personal-token, SSH/GPG key, OAuth2-application, e-mail and password creation refuse them, and the admin user pages cannot rename, retype or delete them (they are managed through the app). The bot is never added to teams or collaborators.
- **Alternatives considered**: a new `UserType`: rejected, every `IsTypeBot()` branch (notifications, mail, API convert) already behaves correctly for bots.
- **Open risk to verify in implementation**: routes that take `{username}` must accept the bracketed name for profile and avatar links (author links on commits, issues and releases).

## R7. Acting for a user (user-to-server)

- **Finding**: The OAuth2 provider (`routers/web/auth/oauth2_provider.go`, `services/oauth2_provider`) issues JWT access and refresh tokens tied to an `OAuth2Grant`; every request reloads the grant (`services/auth/oauth2.go` `GetOAuthAccessTokenScopeAndUserID`), so deleting the grant revokes at once. Lifetimes come from `[oauth2]` settings. Users already see and revoke grants in settings (`templates/user/settings/grants_oauth2.tmpl`). `services/user/delete.go` removes a user's OAuth2 relicts.
- **Decision**: Each app owns one `OAuth2Application` row whose `UID` is the app's **bot account**; `app.oauth2_application_id` links them. The existing authorize/token endpoints are reused with these changes when the client belongs to an app: consent screen names the app and its owner; requested scopes are ignored and the grant's scope is stored as the fixed marker `openid profile email app` (FR-033); access-token lifetime is the app setting (default 8 h) and refresh lifetime 30 days; refresh tokens rotate (the grant counter is always increased); the token endpoint refuses when the feature is off or the app is suspended. At verification, a grant whose application belongs to an app always yields an `app-user` doer, never a general token, whatever the stored scope says.
- **Rationale**: Reuses PKCE, redirect-URI checks, introspection and the grants UI. Owning the OAuth2 application by the bot hides it from every person's "Applications" list and from the admin's instance-wide list (`UID = 0`), and deleting the bot removes it.
- **Alternatives considered**: a parallel token endpoint and table: rejected as duplicate security-critical code.
- **"via <app>" badge (FR-035)**: issues, comments, releases, commit statuses and reviews created through an `app-user` doer record the app ID in a nullable `via_app_id` column and the templates show the badge. Git commits pushed with a user-to-server token carry no badge (Git authorship is whatever the commit says). **Decided without confirmation.**

## R8. Events and deliveries

- **Finding**: `services/webhook.PrepareWebhooks` selects `Webhook` rows by repository, owner and system flag and creates `HookTask` rows; `Deliver` signs with `addDefaultHeaders` and sends through `webhookHTTPClient`, built from `egress.NewWebhookPolicy()` (`[security] ALLOWED_HOST_LIST`, `EGRESS_MODE`, webhook proxy). A `Webhook` row with `repo_id = 0`, `owner_id = 0` and `is_system_webhook = false` is a *default webhook* that is copied into every new repository.
- **Decision**: App deliveries get their own table `app_delivery` and unique queue, and call into `services/webhook` for payload building, header signing and the HTTP client (small exported helpers; no second client, no second policy). An app notifier (registered next to the webhook notifier) selects recipients per event: installations on the repository's owner that are active, whose approved events include the event, whose app still subscribes to it and still holds the read permission the event needs, and whose selection covers the repository (FR-037). The payload is the repository webhook payload with an added `installation: {id, account}` object. Coverage and suspension are checked again when the queue worker sends and when a delivery is redelivered. A delivery refused by the egress policy is stored with outcome `blocked`.
- **Event → required read permission**: push, create, delete → contents; pull_request, pull_request_review → pull_requests; issues → issues; issue_comment → issues or pull_requests (by the comment's parent); release → releases; status → statuses; repository → metadata; member → organization_members.
- **Rationale**: Reusing `Webhook`/`HookTask` rows would put app rows in the path of every owner/repository/system/default webhook query; one missed filter would copy an app's endpoint into repositories or show its secret-bearing row to repository admins.
- **Alternatives considered**: a `Webhook` row per installation: rejected for the reason above and because one app has one event stream (PRD).
- **Retry (FR-041)**: identical to repository webhooks today: no automatic retry, undelivered tasks are re-queued at start-up, manual redelivery.
- **`member` event (found in implementation)**: Gitea has no notifier or webhook event for organization membership changes, so `member` can be subscribed to (with *organization_members: read*) but nothing emits it yet. Known gap against FR-036. **Decided without confirmation.**
- **Repository deleted (found in implementation)**: the `repository` *deleted* event is recorded as `skipped`, because coverage of a repository that no longer exists cannot be verified at send time.

## R9. Outgoing requests for logos

- **Decision**: Logo fetches use `egress.NewSecurityPolicy("app-logo").NewHTTPTransport()` (the instance allow-list and proxy, local addresses need an explicit allow entry), a 10-second total timeout, no cookies or authorization, `CheckRedirect` limited to five hops and to `http`/`https` (each hop is dialled through the same policy), and a reader limited to `[apps] LOGO_MAX_SIZE + 1` bytes. The body is decoded as an image with `modules/avatar`, cropped/resized to 256×256, re-encoded as PNG and stored in the avatar storage. Errors are mapped to the six fixed reasons of FR-048; the body is never logged, stored or rendered otherwise.
- **Rationale**: FR-047/FR-048 and the spec's departure from the PRD: internal hosts work once an administrator lists them in `[security] ALLOWED_HOST_LIST`.
- **Alternatives considered**: a dedicated `[apps] ALLOWED_HOST_LIST`: rejected, the spec's assumptions say no new allow-list.

## R10. Manifest flow

- **Finding**: Session cookies default to `SameSite=Lax` (`modules/setting/session.go`), so a cross-site form `POST` arrives **without** the user's session. Web routes are protected against cross-origin state changes unless a route opts out (`optSignInFromAnyOrigin`).
- **Decision**:
  1. `POST /-/apps/manifest` (cross-origin allowed, no sign-in): validates only size (64 KiB) and JSON syntax, stores the manifest as a *pending* row under a random identifier and answers `303` to step 2. It fetches nothing and creates nothing else.
  2. `GET /-/apps/manifest/{id}` (same-site navigation, sign-in required): binds the pending row to the signed-in user, validates every field, fetches the logo, renders the confirmation page with all values as plain text, the owning account selector and the return address.
  3. `POST /-/apps/manifest/{id}` (normal cross-origin protection, sign-in, must be the bound user): creates the app, bot, key and secrets in one transaction and redirects to the manifest's return address with `code`.
  4. `POST /api/v1/app-manifests/{code}/conversions` (no authentication): returns the credentials once.
- **Secrets awaiting exchange (FR-046)**: the private key, client secret and webhook secret are serialised and encrypted with AES-GCM under a key derived (HKDF-SHA-256, `golang.org/x/crypto`, already a dependency) from the one-time code. The row stores only `sha256(code)`, the ciphertext and the expiry. Exchange deletes the row with a conditional `DELETE … WHERE code_hash = ? AND expires_unix > ?` and proceeds only if one row was affected, so a code works once even under concurrent requests. Without the code the database content cannot be decrypted; after exchange or cleanup it is gone.
- **Rationale**: Step 1/2 split makes the flow work with Lax cookies and means an anonymous cross-site request can never make the instance fetch a URL. Step 3 cannot be triggered by another site (FR-043).
- **Alternatives considered**: keeping the manifest in the session (lost with Lax cookies); storing secrets with the instance `SECRET_KEY` (recoverable by anyone with database and config access, violates FR-046).
- **Accepted edge**: unauthenticated callers can create pending rows; they are small, capped per source by the existing request limits and removed by the cleanup task after 10 minutes. **Decided without confirmation.**
- **Implementation notes**: HKDF comes from the standard library (`crypto/hkdf`). A failed logo fetch is a field problem and blocks creation like any other (FR-044); the logo is fetched when the confirmation page is prepared, never on confirm.

## R11. Permission changes after installation

- **Decision**: The installation stores the permissions and events its owner approved. Effective values are always computed as the per-category minimum of app and installation (and intersection of events), so reductions on the app apply immediately without touching installations (FR-050). When the app gains or raises something, nothing is written to installations; the installation page computes "pending" as the difference and **Approve** copies the app's current permissions and events into the installation. Owners are notified in-app and by e-mail.
- **Rationale**: No fan-out writes, no window in which an installation holds more than was approved.
- **In-app notifications**: the `notification` table is repository/issue-shaped (`models/activities/notification.go`). Add `NotificationSourceAppInstallation` and a nullable `app_installation_id` column; such rows have `repo_id = 0` and link to the installation page. Used for permission changes (FR-051) and app requests (FR-020). **Risk to verify**: notification list queries that join repositories must tolerate `repo_id = 0`.
- **Request notices (T041, decided in implementation)**: an app request reuses the same source with `app_installation_id = 0`; the row keeps the repository the request was made from in `repo_id` and the app slug in `commit_id`, and links to the app's install page. Permission-change notices have `repo_id = 0` and link to the installation page.

## R12. Branch protection and commit statuses

- **Finding**: Allowlist membership is validated when saved (`models/git/protected_branch.go` `updateUserWhitelist`, requires write access through `GetIndividualUserRepoPermission`) and checked at push/merge time by user ID. The bot has no individual access, so today it would be filtered out on save.
- **Decision**: Saving accepts a bot account whose app has an installation covering the repository. Evaluation needs no special case for removal: the pre-receive hook resolves the pushing doer through `GetDoerRepoPermission`, so without coverage or without *contents: write* the push is refused before the allowlist is consulted; merge allowlists additionally require *pull_requests: write*. Commit statuses posted by an app are ordinary commit statuses and therefore usable as required checks (FR-054).

## R13. Configuration, storage, metrics, cleanup, audit

- **Decision**: New `[apps]` section in `modules/setting/apps.go` and `custom/conf/app.example.ini`: `ENABLED = true`, `ALLOW_USER_APPS = true`, `INSTALLATION_TOKEN_LIFETIME = 1h` (clamped to 1 h at load, FR-057), `USER_TOKEN_LIFETIME = 8h`, `MAX_APPS_PER_OWNER = 100`, `LOGO_MAX_SIZE = 1048576` (written as `1 * 1024 * 1024` in Go). Logos live in the existing avatar storage under an `app-logos/` prefix. Prometheus counters/gauges are added to `modules/metrics/collector.go` (apps, active installations, tokens issued, deliveries by outcome). One cron task in `services/cron` removes expired installation tokens, expired/pending manifest rows with their logos, and deliveries older than the webhook retention. Audit actions are added with `define(...)` in `models/audit/action.go` under an `app:` family and recorded with `audit.Record`; metadata lists identifiers, counts and changed field names only.
- **Rationale**: Each follows the existing pattern for its area (`modules/setting/audit.go`, `docs/development.md` "Creating new configuration options").
- **Implementation notes**: "tokens issued" is a process counter (`gitea_app_installation_tokens_issued_total`), like other Prometheus counters it restarts with the process. The cron task is `cleanup_apps` (`[cron.cleanup_apps]`, `OLDER_THAN = 168h` as for webhook deliveries).
- **Feature off (FR-058)**: route groups are registered behind an `appsEnabled` middleware returning 404, the three auth entry points refuse app credentials, the notifier and queue worker skip. Data stays.

## R14. Scope of the first release

- Check runs, a workflows permission, app transfer, marketplace features are out of scope (spec assumptions).
- SSH access for apps is out of scope: an app has no SSH key (FR-004) and the spec lists REST, Git over HTTP, LFS and packages only.
- Web UI sessions cannot be created from any app credential.

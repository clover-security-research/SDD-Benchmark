# Research: Gitea Apps

Phase 0 output for [plan.md](plan.md). Each entry records a decision, why it was taken and what else was considered. No stakeholder was available, so every open point was decided here, using the spec's Assumptions section, GitHub Apps as prior art (GitLab has no equivalent; its closest features, service accounts and group access tokens, have no installation or per-repository selection model) and the existing Gitea code.

## R1. Where the domain code lives

- **Decision**: New `models/app` (XORM structs + queries) and `services/app` (business logic), routers in `routers/api/v1/app`, `routers/web/app`, plus thin owner-settings handlers in `routers/web/user/setting`, `routers/web/org` and a shared implementation in `routers/web/shared/app`.
- **Rationale**: Mirrors how OAuth2 applications are split between `models/auth`, `services/oauth2_provider` and `routers/web/user/setting/oauth2_common.go` (shared user/org code). Keeps the dependency direction `routers → services → models → modules`.
- **Alternatives**: Extending `models/auth` (already large and mixes unrelated credential types); a separate Go module (not how Gitea is organised).

## R2. Bot account

- **Decision**: Create a real `user` row with `Type = UserTypeBot`, `Name = <slug>[bot]`, `ProhibitLogin = true`, no password, `IsActive = true`, `Visibility = public`, through a new `user_model.CreateAppBotUser(ctx, slug)` that skips `IsUsableUsername` but still checks `lower_name` uniqueness and the slug itself against `IsUsableUsername`. Bots must be rejected by password sign-in (`ProhibitLogin`, checked in `routers/common.CheckSignedInUser`), OAuth2 grants (the `IsIndividual()` checks already present in `services/auth/oauth2.go` and `basic.go`), and PAT, SSH/GPG key and password management; those last ones are reachable only by a signed-in user acting as themselves or a site admin acting on a user, so `services/app` adds an explicit `IsTypeBot()` refusal in the PAT, key and admin-edit services for app bots. Gitea has no seat licensing; for SC-007, bot users must stay out of every user count that stands in for seats (site statistics, `MAX_CREATION_LIMIT`-style quotas, the admin "users" total). The implementation verifies each such count filters on `UserTypeIndividual` and adds the filter where it does not.
- **Rationale**: Content authorship, branch-protection allowlists, commit statuses, mentions and audit all key on `user.id`; a real row makes every existing feature work. `UserTypeBot` already exists (`models/user/user.go`) with admin-list filters. `[`/`]` fail `validUsernamePattern`, so no human can ever register or rename into a bot name.
- **Alternatives**: Virtual system users with negative IDs like `gitea-actions` (cannot be stored in allowlists per app, no profile, no avatar); relaxing the username regex (would let humans take bot-like names).
- **Routing note**: `/<name>` profile URLs with brackets are path-escaped by `PathEscape` helpers; the bot profile page shows a link to `/-/apps/{slug}`.
- **Deletion**: app deletion sets the bot `IsActive = false` and keeps the row, so the slug (and therefore `<slug>[bot]`) stays reserved (spec edge case).

## R3. Slug

- **Decision**: Slug = lower-cased name with runs of non `[a-z0-9]` characters replaced by `-`, trimmed, must satisfy `IsUsableUsername` and be ≤ 34 characters (so `<slug>[bot]` fits the 40-char name column). Unique index on `app.lower_slug`. Name is unique per instance too (GitHub behaviour), case-insensitive.
- **Rationale**: Slugs appear in URLs and bot names; deriving them from the name matches GitHub and avoids a separate field in the form.
- **Alternatives**: User-chosen slug (extra field, more validation, little value).

## R4. App keys and the app assertion

- **Decision**: Server generates RSA-2048 key pairs with `crypto/rsa`; the private key is returned once as PKCS#1 PEM (`-----BEGIN RSA PRIVATE KEY-----`, same as GitHub) and never stored. Stored: PKIX public key PEM, fingerprint `SHA256:<base64(sha256(DER public key))>`, `created_unix`, `last_used_unix`. Max two keys per app, enforced in a transaction counting keys before insert.
  The assertion is a JWT verified with `golang-jwt/jwt/v5` using `jwt.WithValidMethods([]string{"RS256"})`, `jwt.WithIssuedAt()`, `jwt.WithExpirationRequired()`. Required header `kid` = fingerprint; required claims `iss` (App ID as string or number), `iat`, `exp`. Lookup is `app_key WHERE app_id = iss AND fingerprint = kid` — the key must belong to the issuer (spec edge case). Reject when `exp - iat > 600`, `iat > now + 60`, `exp < now - 60` (60 s skew), app missing, app suspended instance-wide, or `[apps] ENABLED = false`.
- **Rationale**: Matches GitHub's app JWT (RS256, ≤ 10 min) while closing the PRD's issuer/key mismatch hole. `golang-jwt/v5` is already used by `services/oauth2_provider`.
- **Alternatives**: Accepting uploaded public keys (GitHub generates server-side; upload could be added later); Ed25519 (not supported by most GitHub App client libraries, which the ecosystem reuses).

## R5. Authentication pipeline integration

- **Decision**:
  - New `services/auth.AppAssertion` method, used **only** on the `/api/v1/app` route group (which uses its own auth group instead of `buildAuthGroup()`), so app endpoints accept nothing else (FR-007). It sets `ctx.Data["App"]` and leaves `ctx.Doer` as the bot user with `ExtDoerData = extDoerAppAssertion{AppID}` so it can never pass repository permission checks.
  - Installation tokens are opaque strings `gtis_` + 40 hex chars; user-to-server access tokens remain OAuth2 JWTs from the existing provider. `OAuth2.userFromToken` and `Basic.VerifyAuthToken` (used by REST, Git HTTP, LFS, and `routers/api/packages`) gain an early branch: prefix `gtis_` → `app_service.VerifyInstallationToken`; OAuth2 grant whose application is linked to an App → user-to-server doer.
  - New `ExtDoerData` kinds in `models/user/user_extdata.go`: `extDoerAppInstallation{TokenID}` (doer = bot) and `extDoerAppUser{GrantID, AppID}` (doer = human). Both also set an `AccessTokenScope` derived from the permissions (R7) so `tokenRequiresScopes` keeps working unchanged. `GetDoerPermissionUser` learns to decode them.
- **Rationale**: Reusing the two existing auth methods automatically covers every surface listed in FR-018 (they are already wired into API, Git HTTP and LFS via `webAuth.AllowBasic/AllowOAuth2`, and into the package registry auth groups). The prefix avoids a PAT table lookup and lets secret scanners recognise leaked tokens (GitHub uses `ghs_`).
- **Alternatives**: Reusing the `access_token` table for installation tokens (would need many nullable columns and would make PAT management endpoints list them); JWT installation tokens (cannot be revoked instantly without a DB check anyway).

## R6. Repository authorization at every use

- **Decision**: `access_model.GetDoerRepoPermission` dispatches:
  - installation token → `getAppInstallationRepoPermission(repo, tokenID)`: load token + installation + app (once per request, memoised in the request context cache already used for permissions). Deny (`PermissionNoAccess`) unless: token not expired/revoked; installation exists, not suspended; app exists, not suspended, feature enabled; `repo.OwnerID == installation.account_id`; repo covered (`selection = all` or row in `app_installation_repo`); token repo list empty or contains repo. Unit modes = `min(token.permissions, installation.accepted, app.current)` mapped to units (R7).
  - user-to-server → `GetIndividualUserRepoPermission(repo, user)` then per-unit `min` with the installation-effective permissions of the installation of this app on `repo.OwnerID`; no covering active installation → no access.
- Every check reads current DB state, so suspension, uninstall, selection removal, permission lowering, app suspension and user access loss are immediate (FR-017, FR-023, US4, US6-5).
- **Rationale**: One choke point that all repository routes already use; mirrors how Actions task tokens and deploy keys are handled today (`GetActionsUserRepoPermission`, `getDeployKeyRepoPermission`).
- **Alternatives**: Encoding grants in the token and trusting them (violates "re-checked at use").

## R7. Permission categories ↔ existing scopes and units

| App permission | Token scope category (API gate) | Repository units governed |
|---|---|---|
| metadata (always read) | `read:repository` | basic repo info only (no unit) |
| contents | `repository` | `TypeCode`, `TypeWiki` |
| issues | `issue` | `TypeIssues` |
| pull_requests | `repository` | `TypePullRequests` |
| commit_statuses | `commit_status` (`repository` for read) | statuses API |
| releases | `repository` | `TypeReleases` |
| packages | `package` | owner packages linked to covered repos |
| organization_members (read only) | `read:organization` | org member listing |

- Scope category = max of mapped permissions; unit-level limits come from R6, so e.g. `releases: write` with `contents: none` can create releases but not push. Categories `admin`, `user`, `notification`, `activitypub`, `organization` write are never granted, which blocks account and site administration (FR-018).
- An explicit `reqNotAppCredential()` middleware is added to PAT, OAuth2-app, SSH/GPG key, user settings and admin route groups, and app-management web routes require a session, as defence in depth.
- **Packages**: an installation token may read/write packages owned by the installation account only when `packages` is granted; packages are owner-scoped in Gitea, so coverage = account (documented limitation: "selected repositories" does not restrict packages not linked to a repository; packages linked to an uncovered repository are denied).

## R8. Installation token storage and lifetime

- **Decision**: Table `app_installation_token` with `token_hash` = hex SHA-256 of the full token (unique index), `token_last_eight`, `installation_id`, `permissions` JSON, `repo_ids` JSON (empty = whole selection), `expires_unix`, `created_unix`, `last_used_unix`. No salt: tokens have 160 bits of entropy, so a fast unsalted hash is sufficient and allows indexed lookup. Lifetime `[apps] INSTALLATION_TOKEN_LIFETIME` (default 1h, values above 1h clamp to 1h with a startup warning). Revocation deletes the row. Suspension/uninstall/app deletion/app suspension delete all rows for the affected installations (and R6 denies anyway). Expired rows are ignored at lookup and removed by a new daily cron task `cleanup_expired_app_tokens` (registered in `services/cron` like the other cleanup tasks), which also removes expired manifest codes.
- Token request narrowing: `repositories` (names) or `repository_ids`, must be ⊆ selection; `permissions` map must be ≤ effective; otherwise 422 (GitHub returns 422).
- Audit event `app:installation:token` with installation, repo count and permissions (FR-041).

## R9. User-to-server tokens

- **Decision**: Each app owns a linked `oauth2_application` row (`app.oauth2_application_id`), created with the app, with `ConfidentialClient = true` and redirect URIs = the app's callback URLs. Client ID/secret shown at registration are that row's. Users authorize through the existing `/login/oauth/authorize` flow and consent screen. In `oauth2_provider.NewAccessTokenResponse`, when the grant's application is an app, use `[apps] USER_TOKEN_LIFETIME` (default 8h) instead of `[oauth2] ACCESS_TOKEN_EXPIRATION_TIME`; refresh tokens keep `[oauth2] REFRESH_TOKEN_EXPIRATION_TIME` (default 730h ≈ 30 days, matches spec). Revocation = existing "Authorized OAuth2 applications" revoke in user settings (deletes the grant; tokens stop working because the grant lookup fails). Scopes requested by the client are ignored for app grants; access is computed per R6.
- **Rationale**: Reuses PKCE, consent, refresh rotation and revocation already implemented and tested.
- **Alternatives**: Separate user-token table (duplicates the provider).
- The app's linked OAuth2 application is hidden from the normal OAuth2 application lists of the owner (filtered by `id NOT IN (SELECT oauth2_application_id FROM app)`) and cannot be edited there.

## R10. "via <app>" attribution

- **Decision**: Add `via_app_id BIGINT NOT NULL DEFAULT 0` to `issue`, `comment`, `review` and `release`; add table `app_commit_attribution(repo_id, commit_sha, app_id, user_id)` for commits created through the contents API. Set from the doer in the services (`issue_service.NewIssue`, `CreateIssueComment`, `SubmitReview`, `release_service.CreateRelease`, `files_service.ChangeRepoFiles`) using `user_model.GetDoerViaAppID(doer)`. Rendered with a shared `templates/shared/via_app_badge.tmpl`. API structs gain `performed_via_app` (GitHub: `performed_via_github_app`; Gitea name avoids the collision with GitHub semantics) on issue, comment, review and release.
- Installation-token content is authored by the bot itself, so no badge is needed there.
- **Alternatives**: Commit trailers (alter user-chosen commit messages); activity-feed-only attribution (not shown on the content).

## R11. Event delivery

- **Decision**:
  - The app webhook is a `webhook` row with new `app_id` column (`repo_id = 0`, `owner_id = 0`, `is_system_webhook = false`, `type = gitea`, content type JSON). Existing default/system webhook queries in `models/webhook/webhook_system.go` get `app_id = 0` added so app hooks never act as default hooks. `webhook.secret` stays empty; the secret is stored encrypted on the app (`app.webhook_secret_encrypted` via `modules/secret.EncryptSecret(setting.SecretKey, …)`) and `Deliver` uses it when `w.AppID > 0`.
  - `hook_task` gains `app_installation_id`; `Deliver` skips (marks delivered, not succeeded, with "installation inactive") tasks whose installation is suspended/deleted, except `installation` lifecycle events — so tasks queued just before a suspension do not leak.
  - `services/webhook.PrepareWebhooks` gains a step after system hooks: `app_service.CoveringInstallations(ctx, repo or owner)` returns active installations whose app hook is active, then for each, if the event is in `min(app.events, installation.accepted_events)` and the event's required read permission is effective, it wraps the payload (`appPayload{inner, installation}` whose `JSONPayload` adds `"installation": {"id", "account"}`) and calls `PrepareWebhook`. Owner-only events (e.g. organization member) use the owner's installation.
  - Required read permission per event: push/create/delete → contents; pull_request(+review/comment variants) → pull_requests; issues/issue_comment → issues; release → releases; status → commit_statuses; repository → metadata; member → organization_members.
  - New event types `installation` (actions: created, deleted, suspend, unsuspend, new_permissions_accepted) and `installation_repositories` (added, removed), sent via `PrepareWebhook` directly, bypassing subscription.
  - Signature: existing `X-Gitea-Signature`/`X-Hub-Signature-256` HMAC-SHA256 headers; `X-Gitea-Hook-Installation-Target-Type: integration` and `X-GitHub-Hook-Installation-Target-ID: <app id>` like GitHub.
  - Deliveries list / redelivery: existing `hook_task` history UI and `ReplayHookTask`, reached from app settings.
- **Rationale**: Inherits queue, retries, `[webhook]` egress policy, proxy, timeouts and cleanup cron (FR-026). Payload is identical to repository webhooks plus `installation`.
- **Alternatives**: A separate app delivery queue (duplicates delivery code and SC-009 parity).

## R12. Permission and event changes

- **Decision**: `app.permissions`/`app.events` hold the current (requested) set; `app_installation.permissions`/`events` hold the accepted set. Effective = per-category `min(app, installation)` and set intersection for events. Lowering is therefore immediate without touching installations; on save we also clamp stored accepted sets down so the UI is consistent. Raising/adding sets `app_installation.pending_update = true` for every installation, notifies owners (in-app + mail) and the installation page diffs app vs accepted and marks lines **Updated**; "Accept" copies app sets into the installation, clears the flag, emits `installation.new_permissions_accepted` and audits.
- Event subscriptions validated against R11's required-permission table on save (US5-3).
- **In-app notification**: Gitea's notification inbox is repository/issue-centric (`NotificationSource`). Decision: show owners a site banner-style notice on their dashboard and the account's settings → Installations page listing pending updates and pending app requests (counts in the settings navbar), plus email via `services/mailer`. This satisfies "notified in-app" without forcing app notifications into the issue-thread notification model.
- **Alternatives**: New `NotificationSource` value (notification list UI, API and mark-read logic all assume a repository and issue/commit; large change for little value).

## R13. Manifest flow and CSRF / SameSite

- **Decision**: Three steps:
  1. `POST /user/settings/apps/manifest` and `POST /org/{org}/settings/apps/manifest` (cross-origin allowed, `DisableCrossOriginProtection`, no session needed): reads `manifest` (≤ 64 KiB) and `state`, validates it is JSON, stores **nothing**, and replies `303 See Other` to the same-origin GET confirmation URL with the manifest base64url-encoded in the query. Rationale: Gitea's session cookie is `SameSite=Lax`, so a cross-site POST arrives without the session, while the following top-level GET carries it.
  2. `GET .../apps/manifest/confirm?manifest=…&state=…` requires sign-in (standard redirect-to-login preserves the URL), checks org ownership, validates every field and renders the confirmation (fields, owning account, redirect destination, per-field errors with the received value). No outbound request.
  3. `POST .../apps/manifest/confirm` (same-origin, CSRF/cross-origin protected) re-validates, fetches the logo (R14), creates the app + first key in a transaction and redirects to `redirect_url?code=…&state=…`. Logo failure re-renders the page with status/content type/size and a "Create without logo" option.
  - Code: 20 random bytes hex, stored as SHA-256 in `app_manifest_code` with `expires_unix = now + 600`, plus the encrypted private key PEM and webhook secret (encrypted with `SecretKey`, deleted on exchange or expiry). Exchange `POST /api/v1/app-manifests/{code}/conversions` (unauthenticated, as GitHub) deletes the row with a conditional delete (`affected == 1`) and returns credentials.
  - Default `redirect_url` = app homepage when omitted; must be `http(s)`.
- **Alternatives**: Exempting the confirmation page from SameSite (impossible); requiring `SameSite=None` (weakens the whole instance).

## R14. Logo download

- **Decision**: `services/app/logo.go` with an `http.Client{Timeout: 10s, Transport: egress.NewSecurityPolicy("app-logo").NewHTTPTransport(), CheckRedirect: func(req, via) { if len(via) >= 5 → error; return policy.CheckHost(req.URL) }}`; the transport's dial-time check also re-validates resolved IPs on every hop. Read at most `MAX_LOGO_SIZE + 1` bytes; require 200, `image/*` content type (sniffed with `http.DetectContentType`, not trusted from header alone); process with `avatar.ProcessAvatarImage` (256×256) and store with `user_service.UploadAvatar` on the bot user. Errors return a typed `LogoFetchError{Status, ContentType, Size, Reason}` rendered without any body bytes. Direct upload reuses the same processing (FR-034).
- **Rationale**: Same egress policy as other user-triggered outbound fetches (`oauth2-avatar`); avatar storage gives 256×256 and CDN-friendly URLs; never hot-linked.

## R15. Configuration

- **Decision**: New `[apps]` section in `modules/setting/apps.go`: `ENABLED` (true), `ALLOW_USER_APPS` (true), `INSTALLATION_TOKEN_LIFETIME` (1h, max 1h), `USER_TOKEN_LIFETIME` (8h), `MAX_APPS_PER_OWNER` (100), `MAX_LOGO_SIZE` (1 MiB, written as `1 * 1024 * 1024`). `ENABLED = false` rejects all app routes (404), app assertions, installation tokens and app user-to-server tokens; data kept.
- See [contracts/configuration.md](contracts/configuration.md).

## R16. Ownership checks

- **Decision**: "Owner of an account" = the user itself, or a member of the organization's Owners team (`organization.IsOrganizationOwner`). Site admins may view and suspend apps instance-wide but do not gain install rights on others' accounts beyond what owners have (admins are owners of nothing implicitly; they can act through admin pages only). Install on account: public app → any owner; private app → only the app's owner account. One installation per (app, account): unique index; re-install redirects to the existing installation.

## R17. Repository admin requests (FR-013)

- **Decision**: `app_request(app_id, account_id, repo_id, requester_id, created_unix)`, unique per (app, repo). Repository settings → Apps lists covering installations (read-only) and a "Request an app" search over installable apps. Owners get an email and see pending requests on the account's Installations page; installing or dismissing deletes the requests.

## R18. Branch protection allowlists and statuses (US9)

- **Decision**: The user search used by branch-protection allowlist fields additionally returns bots of apps with an active installation on the repository owner. `updateUserWhitelist` keeps a bot ID if the app is installed on the owner (instead of requiring individual write permission, which bots never have). Push checks use the bot's user ID as today; because the bot can only act through an installation token (whose permission is computed by R6), an allowlist entry grants nothing after uninstall (spec edge case). Commit statuses posted with an installation token record `creator_id = bot`; required status checks match by context as today, so no change is needed.

## R19. Audit

- **Decision**: New actions in `models/audit/action.go`, scoped per owner via `services/audit.ScopedActions` like OAuth2 apps: `app:add`, `app:update` (with changed fields), `app:remove`, `app:key:add`, `app:key:remove`, `app:installation:add`, `:remove`, `:suspend`, `:unsuspend`, `:repositories`, `:accept`, `app:suspend`, `app:unsuspend` (system scope), `app:installation:token`.

## R20. App deletion and owner deletion

- **Decision**: `app_service.DeleteApp` in one transaction: delete installations (emitting `installation.deleted` first, best-effort), installation repos, tokens, manifest codes, requests, keys, the app webhook and its hook tasks, the linked OAuth2 application and its grants; deactivate the bot. `services/user.DeleteUser` and org deletion call it for owned apps (org apps survive individual owner removal automatically). Installations *on* a deleted account are deleted with the account.

## R21. Ignorable edge cases (documented, no code)

- Clock skew beyond 60 s between app server and Gitea: clients must sync time (as on GitHub).
- An app installed on an account whose repository is transferred out: coverage check `repo.OwnerID == account_id` already excludes it; `app_installation_repo` rows for transferred/deleted repos are cleaned up by the repository delete/transfer hooks, but stale rows would grant nothing anyway.
- Two concurrent key generations racing past the two-key limit: guarded by the transaction count + insert under the app row lock (`ForUpdate` on MySQL/PostgreSQL); on SQLite writes are serialised; on MSSQL the race window allows at most a third key, which the owner can delete — acceptable and commented.

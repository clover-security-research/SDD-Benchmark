# Phase 0 Research: Gitea Apps

All decisions below were made without a human available (see plan.md, "Decisions taken without clarification"). Each was checked against the current code in this checkout and against prior art.

## Prior art

- **GitHub Apps** are the direct model: RS256 JWT app assertion (`iss` = App ID, `iat` backdated 60 s, `exp` ≤ 10 min), `GET /app`, `GET /app/installations`, `POST /app/installations/{id}/access_tokens` (optional `repositories`/`repository_ids`/`permissions` narrowing, 1 h tokens), `GET /installation/repositories`, `DELETE /installation/token`, `<slug>[bot]` accounts, manifest flow with `POST /app-manifests/{code}/conversions`, user-to-server tokens (8 h, refresh), `installation` / `installation_repositories` webhook events, per-installation acceptance of permission increases, `installation` object in every payload.
- **GitLab** has no installable apps. Its project/group access tokens create non-interactive bot users (`project_<id>_bot_<hash>`) that cannot sign in and do not use a seat. This is prior art for the bot account restrictions, not for installation.
- **Gitea itself**: deploy-key tokens (`services/auth/deploy_token.go`) and Actions task tokens are credentials mapped to a doer whose repository permission is computed by a dedicated function dispatched from `access_model.GetDoerRepoPermission` via `ExtDoerData` (`models/user/user_extdata.go`). Installation and user-to-server tokens follow exactly this pattern.

## R1 — How installation tokens become a doer

- **Decision**: An installation token authenticates as the app's real bot user (`UserTypeBot`, positive ID) with a new `ExtDoerData` kind `extDoerAppInstallation{TokenID}` (encoded `app-installation:<tokenID>`). `GetDoerRepoPermission` dispatches it to a new `getAppInstallationTokenRepoPermission`. `GetDoerTokenScope` returns a scope derived from the token's permissions so `tokenRequiresScopes` blocks every API category the app cannot hold (admin, user, notification, activitypub, misc).
- **Rationale**: Same mechanism as deploy keys and Actions; the bot is a real account so authorship (`<slug>[bot]`), branch-protection allowlists and `GetDoerPermissionUser` in the pre-receive hook (`routers/private`, `modules/private/hook.go`) work unchanged once the decoder knows the new kind. Re-reading the token and installation per request gives FR-021 immediacy.
- **Alternatives**: Issuing a personal access token for the bot (rejected: PAT scopes are per-category, not per-repository, and cannot express selection or immediate suspension). Stateless JWT installation tokens (rejected: no immediate revocation without a DB lookup anyway).

## R2 — Permission model and mapping to units / scopes

- **Decision**: App permission categories and their effect:

  | App permission | Levels | Repo units (`unit.Type`) | Token scope category |
  |---|---|---|---|
  | metadata | read (fixed) | repository read for listing/metadata only, no unit | repository (read) |
  | contents | none/read/write | `TypeCode`, `TypeWiki` | repository |
  | issues | none/read/write | `TypeIssues` | issue |
  | pull_requests | none/read/write | `TypePullRequests` | repository |
  | commit_statuses | none/read/write | (status endpoints check code read + scope) | commitstatus |
  | releases | none/read/write | `TypeReleases` | repository |
  | packages | none/read/write | `TypePackages` (owner-level) | package |
  | organization_members | none/read | — (org endpoints) | organization (read) |

  Effective per-repo permission for an installation token = min(token permission, installation accepted permission, app current permission) on repositories that are in (token repo set) ∩ (installation current selection) ∩ (repositories owned by the installation account). `Permission.units` gets only the mapped units; `AccessMode` stays `None` so no admin/owner capability ever exists (FR-023).
- **Rationale**: FR-005 requires correspondence with existing scope categories; Gitea has no separate scope for PRs or releases, so the repository scope plus unit-level modes enforce the split. Min-of-three makes reductions immediate (FR-031) while increases wait for acceptance (FR-030).
- **Alternatives**: New scope categories (rejected: changes PAT UI and stored scopes, unnecessary since unit modes already split them).

## R3 — Packages are owner-level

- **Decision**: The packages permission applies to the installation account's packages only when the installation covers *all repositories*; a *selected repositories* installation reaches only packages linked to a covered repository and cannot create new packages. Implemented in `services/context/package.go` `determineAccessMode`, which already has a `// TODO: ActionUser permission check` slot.
- **Rationale**: Gitea packages belong to the owner, not to a repository; anything wider would let a selected-repo installation read private packages of uncovered repositories (SC-005).
- **Alternatives**: Owner-wide packages for any installation (rejected, leaks); no packages support (rejected, FR-023).

## R4 — App assertion format and verification

- **Decision**: JWT signed with **RS256** only, using RSA 3072-bit keys generated by Gitea, private key returned once as PKCS#1 PEM. Claims: `iss` = App ID (decimal string, client ID also accepted as GitHub does), `iat`, `exp`. Verification: parse with `jwt.WithValidMethods([]string{"RS256"})`, load the app by `iss`, try each active key of that app only (max 2); if a `kid` header is present it must equal one of that app's key fingerprints. Reject `exp - iat > 600 s`, `exp` past, `iat` > now + 60 s, app suspended, apps disabled. Uses `github.com/golang-jwt/jwt/v5` (already in `go.mod`), no new dependency.
- **Rationale**: Matches GitHub so existing libraries (Octokit, PyGithub) work; single algorithm kills `alg` confusion (FR-010); keys are looked up only within the named app (spec Assumption "App assertion verification").
- **Alternatives**: EdDSA (rejected: most app SDKs assume RS256); lookup by fingerprint across all apps (rejected: cross-app confusion risk).

## R5 — Installation token storage and format

- **Decision**: Random 40-hex token with prefix `gta_` (Gitea app), stored as salted SHA-256 like `models/auth/access_token.go` (`TokenHash`, `TokenSalt`, `TokenLastEight`). Table `app_installation_token` stores permissions and an optional repository ID list fixed at issue, `ExpiresUnix`. Auth methods (`Basic.VerifyAuthToken`, `OAuth2.userFromToken`, `DeployToken`-style path for Git/LFS) check the `gta_` prefix first so other token lookups are untouched. Expired rows are removed by a new cron task.
- **Rationale**: FR-024, FR-022, FR-025; prefix avoids extra DB lookups for PAT traffic and helps secret scanners.
- **Alternatives**: Reusing `access_token` table (rejected: lifetime/permission/repo set fields don't fit and PAT listing would show them).

## R6 — Bot accounts

- **Decision**: Created in the same transaction as the app: `Type=UserTypeBot`, `Name=<slug>[bot]`, `ProhibitLogin=true`, empty password, `IsActive=true`, `Visibility=public`, email `<slug>[bot]@noreply.<domain>` style placeholder (`setting.Service.NoReplyAddress`). Name validation is bypassed only for this creation path; `IsValidUsername` already rejects `[` and `]` so no real user can collide. Guards: refuse personal tokens, SSH/GPG keys, team/org membership, password set, rename and admin type change for app bots (`user_model.IsAppBot` via `app.bot_user_id` lookup). App slug: `^[a-z0-9](?:[a-z0-9-]{0,37}[a-z0-9])?$`, unique.
- **Rationale**: FR-003; Gitea already has `UserTypeBot` and the admin list already shows bots (spec Assumption "Admin listing"). Gitea has no seat/licence concept, so "no seat" is satisfied by not counting bots anywhere a limit exists (`MaxCreationLimit` does not apply as bots cannot create repos).
- **Alternatives**: A system pseudo-user with negative ID like Actions (rejected: needs a real, persistent identity for authorship, allowlists and profile page).

## R7 — User-to-server tokens

- **Decision**: Each app owns one `oauth2_application` row (client ID/secret, `RedirectURIs` = callback addresses), linked by `app.oauth2_application_id`. The existing authorize/consent/token endpoints in `routers/web/auth/oauth2_provider.go` and `services/oauth2_provider` are reused. When the grant's application belongs to an app: consent page shows app name + owner and "act on your behalf"; access token lifetime = `[apps] USER_TOKEN_EXPIRATION` (8 h), refresh = 30 days fixed. In `GetOAuthAccessTokenScopeAndUserID` the doer gets `extDoerAppUser{GrantID, AppID}`; `GetIndividualUserRepoPermission` (for the real user) is intersected with the installation permission of the repository owner's active installation; no installation → no access (FR-027). The scope is derived from the app's permissions. Revocation = existing grant revocation (`RevokeOAuth2Grant`), effective immediately because the grant is checked per request.
- **Rationale**: FR-026/028 require the existing sign-in-with-Gitea flow; reuse keeps one consent UI and grant list ("Authorized OAuth2 applications" in user settings).
- **Alternatives**: Separate app-authorization table (rejected: duplicates grant/refresh logic).

## R8 — "via App" attribution

- **Decision**: New nullable `app_id` column on `issue`, `comment`, `release`, `review`, set when the doer is `extDoerAppUser`; templates and API (`via_app` field) show the badge. Commits created through the contents API with a user-to-server token use the user as author and the bot (`<slug>[bot]`) as committer, because git objects cannot carry Gitea metadata.
- **Rationale**: FR-029 with minimal schema change; GitHub shows the same pairing.
- **Alternatives**: Deriving attribution from audit log at render time (rejected: expensive and not public).

## R9 — Event delivery reuse

- **Decision**: Each app owns one hidden `webhook` row (`Type=gitea`, `RepoID=0`, `OwnerID=0`, new column `app_id`). `services/webhook.PrepareWebhooks` gets an app step: find active installations on the repository owner whose selection covers the repository, whose app (not suspended) has the event in its *accepted* events and the permission needed (table in contracts/webhook-events.md); create one `hook_task` per installation with the normal payload plus `installation` object. Delivery, signing (`X-Gitea-Signature`/`X-Hub-Signature-256` with the app's webhook secret), retry, history and replay are the existing ones. All queries that treat `repo_id=0 AND owner_id=0` as default/system webhooks (`GetDefaultWebhooks`, `GetSystemWebhooks`, `GetSystemOrDefaultWebhooks`, admin lists, `CopyDefaultWebhooksToRepo`) add `app_id=0`.
- **Rationale**: FR-034/036 demand identical payloads, signatures and retry; the queue `webhook_sender` already exists.
- **Risk**: Forgetting `app_id=0` in a default-hook query would copy the app hook into every new repository. Covered by a unit test on `GetDefaultWebhooks`/`GetSystemWebhooks`.
- **Alternatives**: New delivery table and queue (rejected: duplicates retry/replay/UI).

## R10 — New event types

- **Decision**: Add `HookEventInstallation` (`installation`: created/deleted/suspend/unsuspend/new_permissions_accepted) and `HookEventInstallationRepositories` (`installation_repositories`: added/removed), always delivered (FR-035). Add `HookEventMember` (`member`) emitted by new notifier methods for repository collaborator added/removed (repository-scoped, needs metadata) and organization team membership added/removed (organization-scoped, delivered only to installations on that org holding `organization_members: read`). Check runs are not offered (spec Assumption).
- **Rationale**: Gitea has no member event today; FR-032 requires one. Organization-level member payloads contain the team and user only, no repository names (edge case "never delivered for uncovered repositories").

## R11 — Manifest flow and cross-site POST

- **Decision**: `POST /user/settings/apps/manifest` and `POST /org/{org}/settings/apps/manifest` accept the third-party form (`manifest` JSON field + `state`) with cross-origin protection disabled and **no session required** (session cookies are `SameSite=Lax`, so a cross-site POST carries none). The handler validates size, stores the raw manifest in `app_manifest_draft` (UUID, 1 h expiry) and 303-redirects to `GET .../apps/manifest/{uuid}`, which requires sign-in, resolves the owner (user, or org the doer owns), downloads/validates the logo, shows field-level problems and the confirmation form (normal CSRF/cross-origin protection). Confirming creates the app + first key and redirects to `redirect_url?code=...&state=...`. `POST /api/v1/app-manifests/{code}/conversions` (no auth) returns the credentials once; the code row holds the private key and client secret encrypted with `secret.EncryptSecret(setting.SecretKey, ...)` and is deleted on use or after 10 minutes.
- **Rationale**: FR-037/039 and spec Assumption "Manifest flow"; nothing permanent is created before confirmation; logo kept in the draft until confirmation.
- **Alternatives**: Keeping the manifest in the session (rejected: no session on the cross-site POST); encoding the manifest in the redirect URL (rejected: URL length).

## R12 — Logo download

- **Decision**: `services/app/logo.go` uses an HTTP client with `egress.NewSecurityPolicy("app-logo").NewHTTPTransport()` (dial-time check of `[security] ALLOWED_HOST_LIST` on every connection, hence every redirect hop), `CheckRedirect` limiting to 5 hops and re-checking each hop URL with `policy.CheckHost`, 10 s timeout, `io.LimitReader(LOGO_MAX_SIZE+1)`, image sniffing via `image.DecodeConfig`, resize to 256×256 with the existing avatar helpers (`modules/avatar`), stored in `storage.Avatars` under a hash like user avatars. Errors expose status code, content type and a reason string only.
- **Rationale**: FR-040/041; same mechanism as the OAuth2 avatar fetch in `routers/web/auth/oauth.go`.

## R13 — Permission-change acceptance and notifications

- **Decision**: No extra table: pending changes = diff between `app.permissions/events` and `app_installation.permissions/events`. Increases leave the installation untouched; reductions are applied to every installation in the same transaction as the app update. Notifications: email to account owners (new mail template `templates/mail/user/app_permissions_changed.tmpl`) and an in-app notification using a new `NotificationSourceApp` with a new `notification.app_id` column (`RepoID=0`). The same source carries "repository admin requested app" notifications (`RepoID` set).
- **Rationale**: FR-030/031/017; the inbox is the only in-app notification surface.
- **Alternatives**: Banner only (rejected: spec says "in-app and email" explicitly).

## R14 — Settings

- **Decision**: New `[apps]` section in `modules/setting/apps.go` and `custom/conf/app.example.ini`: `ENABLED=true`, `ALLOW_USER_APPS=true`, `INSTALLATION_TOKEN_EXPIRATION=1h` (clamped to ≤1h), `USER_TOKEN_EXPIRATION=8h`, `MAX_APPS_PER_OWNER=100`, `LOGO_MAX_SIZE=1MB`. Refresh lifetime fixed at 30 days. Companion docs PR for the config cheat sheet (docs/development.md rule).

## R15 — Audit and metrics

- **Decision**: New `define(...)` actions in `models/audit/action.go` under an `app:` family (see data-model.md). Scope = app owner (user/organization) for app/key events, installation account for installation events, system for instance-wide suspension. Never record secrets/keys/tokens; token issue records installation ID, repository count and permissions. Metrics: gauges `gitea_apps`, `gitea_app_installations_active` in `modules/metrics/collector.go`; counter `gitea_app_installation_tokens_issued_total`; delivery success ratio computed from `hook_task` for app hooks and shown on **Site administration → Apps**.

## R16 — Repository lifecycle

- **Decision**: Transfer (`services/repository/transfer.go`) and delete remove `app_installation_repo` rows in the same transaction; tokens re-check owner == installation account anyway, so transfer is immediate even before cleanup. Archive changes nothing (repository permission already read-only). New repositories are covered automatically for *all* installations (no rows). App deletion deletes installations, tokens, manifest codes/drafts, the OAuth2 application with grants, the webhook row with hook tasks, and the bot user through `user_service.DeleteUser` (purge=false) so past content shows the ghost user.

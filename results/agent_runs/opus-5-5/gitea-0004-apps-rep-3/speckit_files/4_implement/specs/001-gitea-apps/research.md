# Research: Gitea Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-12

Every decision below was checked against the code at `HEAD` (`23836eb610`). Nobody was available to answer questions, so each open choice was decided here and is recorded with its reasoning.

## R1. Where the token-limited permission is enforced

- **Decision**: Installation tokens and user-to-server tokens become new `ExtDoerData` kinds in `models/user/user_extdata.go`. `access_model.GetDoerRepoPermission` (`models/perm/access/repo_permission.go:405`) gets a new branch for each kind, next to the existing Actions-task and deploy-key branches.
- **Rationale**: The fork already passes credential context through `ExtDoerData`. It crosses every process boundary that matters: the API and web permission lookups, the git hooks (`GITEA_PUSHER_EXT_DOER_DATA`, `routers/private/hook_pre_receive.go:77`), the LFS JWT claims (`services/lfs/server.go:56`) and the package JWT (`routers/api/packages/auth.go:53`). `GetDoerPermissionUser` (`models/user/user_system.go:118`) rebuilds the doer from `id` plus the encoded data. The permission cache key already includes the encoded data (`RepoUserPermissionCacheKey`). With one branch in `GetDoerRepoPermission`, the REST API, Git over HTTP, LFS and the git hooks all enforce the same limits. `getDeployKeyRepoPermission` and `GetActionsUserRepoPermission` are working templates for building a `Permission` from a fixed set of unit modes.
- **Alternatives considered**:
  - Separate checks in each router: these would duplicate logic and miss paths such as the hooks and LFS.
  - Making the bot a collaborator on each repository: this would leak into the UI and the collaborator lists, and couldn't express per-token narrowing.

## R2. Bot account

- **Decision**: Each app gets a real `user` row with `Type = UserTypeBot`, `Name = <slug>[bot]` and `ProhibitLogin = true`, with no password and no login source. `App.BotUserID` points to it. A helper `(*User).IsAppBot()` is `Type == UserTypeBot && strings.HasSuffix(LowerName, "[bot]")`. The row is created directly, bypassing `IsUsableUsername`, in the same way system users already use names like `gitea:deploy-key`.
- **Rationale**:
  - `[` and `]` are rejected by `validation.IsValidUsername` (`modules/validation/helpers.go:32`), so no person or admin-created bot can collide with an app bot.
  - Bots are already blocked from password sign-in (`services/auth/source/db/authenticate.go:79`, `services/auth/signin.go:62`) and from sessions (`services/auth/session.go:53`).
  - `CountUsers` counts only `UserTypeIndividual` (`models/user/user.go:910`), so bots use no seat.
  - A real row gives authorship for commits, comments and statuses, and works with avatars, the user-type "bot" label (`templates/shared/user/user_type_label.tmpl`) and branch-protection allowlists keyed by user ID.
- **Gap to close**: Admins can create PATs for bots (`routers/web/admin/users.go:378`), and the API token endpoints accept bots. Refuse both when `IsAppBot()` (FR-003).
- **After app deletion**: The bot row is kept unchanged except `IsActive=false`. Its tokens are already gone with the installations. History stays readable (spec Assumptions).

## R3. Installation token format, storage and lookup

- **Decision**:
  - Format: opaque, `gai_` + 40 random alphanumeric characters.
  - Storage: salted PBKDF2 hash through `auth_model.HashToken` (`models/auth/twofactor.go:87`), `token_last_eight` indexed, the same scheme as `AccessToken` (`models/auth/access_token.go:47`).
  - Lookup: by last eight characters, a constant-time hash compare, and the shared `TokenCache` LRU under the key prefix `app-token:`.
  - Every request reloads the token row joined with its installation and app, and rejects it when the token has expired, the installation is suspended or deleted, or the app is suspended or deleted (FR-023).
- **Rationale**: This reuses the reviewed hashing path, stores only hashes, and shows only the last eight characters (FR-024). The prefix lets the auth chain route the token without trying every token type. The DB check on every request is what makes suspension instant (SC-003). The PBKDF2 cost is paid once per token thanks to the cache, and the state check is a single indexed join.
- **Alternatives considered**:
  - A signed JWT installation token: it couldn't be revoked instantly without a lookup anyway, and it would be longer.
  - Unsalted sha256, as `deploykey_token.go` uses: weaker, and inconsistent with access tokens.

## R4. Token repository list and effective coverage

- **Decision**:
  - A token stores `AllRepos bool` (set only when the installation is *All repositories* and the request did not narrow it) or `RepoIDs []int64` as JSON.
  - At request time the effective coverage is the token's list intersected with the current installation coverage:
    - *All*: `repo.OwnerID == installation.OwnerID`.
    - *Selected*: the repository is in `app_installation_repo`.
- **Rationale**: This satisfies the edge cases. A repository that leaves the selection, is deleted or is transferred stops being reachable immediately, and visibility changes never widen access. The JSON list avoids writing thousands of child rows on every hourly token for large organizations.
- **Narrowing limit**: A token request may name at most 500 repositories (GitHub allows 500). Larger requests are refused.
- **Repositories created later**: An `AllRepos` token issued before a repository was created reaches it once it exists. The spec only requires new coverage for tokens issued afterwards, and it doesn't forbid earlier ones. This matches GitHub.

## R5. Mapping app permissions to Gitea permissions

- **Decision**: App permission categories map to repository units. The unit mode is the authoritative check. A token scope (`auth_model.AccessTokenScope`) is derived so requests pass `tokenRequiresScopes` and reach the handlers.

| App permission | Repository unit(s) | Derived token scope |
|---|---|---|
| metadata (always read) | none; repository visible (see below) | `read:repository` |
| contents | `TypeCode` | `read`/`write:repository` |
| issues | `TypeIssues` | `read`/`write:issue` |
| pull requests | `TypePullRequests` | `read`/`write:repository`, `read`/`write:issue` (PR comments use the issue routes) |
| commit statuses | flag `CanWriteCommitStatus` | `read`/`write:commit_status` |
| releases | `TypeReleases` | `read`/`write:repository` |
| packages | owner packages (R10) | `read`/`write:package` |
| organization members (read) | org member listing (R11) | `read:organization` |

- **Metadata**: The API's `repoAssignment` returns 404 when `!HasAnyUnitAccessOrPublicAccess()` (`routers/api/v1/api.go:219`). `Permission` gets an unexported `metadataRead` flag, set only by the app branches, that makes `HasAnyUnitAccessOrPublicAccess` true. A metadata-only token therefore sees the repository but none of its units.
- **Commit statuses**: `POST /repos/{o}/{r}/statuses/{sha}` is guarded by `reqRepoWriter(unit.TypeCode)` (`routers/api/v1/api.go:1576`). That guard is replaced by `reqCommitStatusWriter()`, which accepts `CanWrite(TypeCode) || Permission.CanWriteCommitStatus()`. Behaviour for other doers is unchanged, because `CanWriteCommitStatus` is only ever true for app tokens.
- **Wiki, projects, actions**: Not covered by any category, so they stay inaccessible (`none`). This is not listed in the spec and is recorded as out of scope.
- **Alternatives considered**: Reusing token scopes alone. They are per-category, not per-repository, and they can't express `contents: none` while allowing `issues: write`.

## R6. App JWT verification

- **Decision**: Use `github.com/golang-jwt/jwt/v5` (already in `go.mod:47`) with `jwt.ParseWithClaims`, `jwt.WithValidMethods([]string{"RS256"})`, `jwt.WithLeeway(60*time.Second)`, `jwt.WithIssuedAt()` and `jwt.WithExpirationRequired()`. The key func does the following:
  1. Reads `kid` from the header and `iss` from the claims. `iss` is the numeric App ID or the client ID.
  2. Loads the key with `kid = fingerprint` **and** `app_id = <iss app>`, so a key of app A can't authenticate as app B.
  3. Rejects keys that are suspended or deleted, and apps that are suspended.
  4. Returns the parsed `*rsa.PublicKey`.

  After parsing, it rejects tokens where `exp - iat > 600s`.
- **Keys**: RSA 2048 is generated server-side. The private key is returned once as PKCS#1 PEM (`RSA PRIVATE KEY`), which is what Octokit and the GitHub App libraries expect. Only the PKIX public key PEM and its SHA-256 fingerprint are stored. There are at most two keys per app; this is enforced in the create transaction with a count under the app row lock (a conditional `UPDATE app SET key_count = key_count + 1 WHERE id = ? AND key_count < 2`).
- **`kid` compatibility**: GitHub doesn't require `kid`. The spec does (FR-016), so integrators add one header field. Most JWT libraries support this as a single option. It is a small cost against SC-008 and is documented in the quickstart.
- **Where App JWTs are accepted**: Only by the `/api/v1/app/...` middleware, `appJWTAuth()`. The normal API auth chain can't map an RS256 JWT to a user: the OAuth2 provider's `ParseToken` enforces its own algorithm and key (`services/oauth2_provider/token.go:37`), and the actions JWT is HS256. So App JWTs fail everywhere else (FR-017). `appJWTAuth()` also refuses any request where the normal chain already produced a doer, which rejects installation and user tokens on app endpoints.

## R7. User-to-server tokens via the existing OAuth2 provider

- **Decision**:
  - Each app owns one `OAuth2Application` row, `App.OAuth2ApplicationID`, created with the app. This row supplies the client ID and secret and holds the redirect URIs, which are the app's callback URLs.
  - Users authorize through the existing `/login/oauth/authorize` and `/login/oauth/grant` flow, and the result is an `OAuth2Grant`.
  - In `services/auth/oauth2.go` and `basic.go`, after `GetOAuthAccessTokenScopeAndUserID`, if the grant's application belongs to an app, the doer gets `extDoerAppUser{GrantID, AppID}` instead of `extDoerToken`.
  - `GetDoerRepoPermission` then computes the per-unit **minimum** of `GetIndividualUserRepoPermission(user)` and the installation permission for that repository. It returns no access when no active, unsuspended installation of the app covers the repository (FR-027).
- **Lifetimes**: `NewAccessTokenResponse` (`services/oauth2_provider/access_token.go:155`) uses `setting.Apps.UserTokenLifetime` (default 8h) for app grants, and 30 days for their refresh tokens.
- **Revocation**: Uses the existing "Authorized OAuth2 applications" settings page and `RevokeOAuth2Grant`. It takes effect immediately because every token lookup reloads the grant.
- **Listing**: App-owned OAuth2 applications are excluded from the user, org and admin OAuth2 application lists with `NOT IN (SELECT oauth2_application_id FROM app)`. Their grants still show in the authorized-applications list, labelled with the app name.
- **Rationale**: This matches the spec's assumption that the existing sign-in authorization flow is reused, and it gets PKCE, the consent screen, refresh-token reuse detection and revocation for free.
- **Alternative considered**: A separate user-authorization table and endpoints. That would duplicate the OAuth2 provider for no benefit.

## R8. "via <app>" attribution (FR-029)

- **Decision**:
  - Add a nullable `via_app_id BIGINT` column to `issue`, `comment`, `release` and `review`. The service layer sets it from `user_model.GetDoerViaAppID(doer)` when the doer carries `extDoerAppUser`. The creation services are `issue_service.NewIssue`, `issue_service.CreateIssueComment`, `release_service.CreateRelease` and `pull_service.SubmitReview`.
  - Templates render a small "via <app name>" label next to the author, loaded in batches with the existing `LoadAttributes` patterns.
  - **Commits created through the contents API**: the author is the user and the committer is the app bot (`<slug>[bot]`). Git can't carry a database badge, and Gitea already shows author and committer separately, so history shows the app.
- **Rationale**: This is the smallest change that keeps attribution with the content itself and survives the app being deleted. It is close to GitHub, which shows "with <app>" on issues and comments. The commit handling replaces a badge with the committer line, a minor, documented refinement of FR-029.
- **Alternative considered**: A separate attribution table keyed by object type and ID. It would need extra joins on every timeline render.

## R9. App event delivery

- **Decision**:
  - **Webhook row**: Each app gets one `webhook` row with a new column `app_id` (`RepoID=0`, `OwnerID=0`, `IsSystemWebhook=false`). `Type=gitea`, `ContentType=json`, and `Events` hold the subscribed events.
  - **Excluding the row elsewhere**: `GetDefaultWebhooks`, `GetSystemWebhooks`, `CopyDefaultWebhooksToRepo` and the admin hook lists add `app_id = 0`. Owner and repo lists already filter on non-zero IDs.
  - **Recent deliveries and redelivery**: `HookTask` gets an `installation_id` column. This reuses `Deliver`, the queue, `HookTasks` paging, `ReplayHookTask` and `CleanupHookTaskTable`.
  - **Fan-out**: `services/webhook.PrepareWebhooks` gets a fourth step. For an event on `source.Repository`, it finds active installations covering the repository whose app is active, has the event and whose effective permissions allow reading the event's content (table below). It then creates one `HookTask` per installation with the installation ID.
    - Events without a repository, such as package events and org member changes, use `source.Owner` and installations on that account.
    - Nothing is queued while an installation or app is suspended. `Deliver` re-checks this before sending, so queued tasks are dropped after a suspension.
  - **Payload**: At delivery, app tasks get `"installation": {"id": N, "account": {...}}` merged into the top-level JSON object. Requests are signed with the app's decrypted webhook secret instead of `w.Secret`, through the existing `addDefaultHeaders`. The target-type header is `integration`, which matches GitHub's `X-GitHub-Hook-Installation-Target-Type: integration`.
  - **Outbound policy**: Unchanged. `webhookHTTPClient` already uses `egress.NewWebhookPolicy()` (FR-034).
- **Event to required permission**:

| Event | Readable when the installation has |
|---|---|
| `push`, `create`, `delete` | contents ≥ read |
| `pull_request*`, `pull_request_review*` | pull requests ≥ read |
| `issues`, `issue_comment` (on issue) | issues ≥ read |
| `issue_comment` (on PR) | pull requests ≥ read |
| `release` | contents ≥ read or releases ≥ read |
| `status` | commit statuses ≥ read |
| `repository` | metadata (always) |
| `member` (collaborator) | metadata |
| `member` (organization) | organization members: read |
| `installation`, `installation_repositories` | always (FR-033) |

- **New hook event types**: `installation`, `installation_repositories` and `member` are added to `modules/webhook/type.go`, and are only offered to apps. `member` needs new notifier calls:
  - `notify.OrgMemberAdded` and `OrgMemberRemoved`, called from `services/org/team.go` `AddTeamMember` and `RemoveOrgUser`.
  - Collaborator add and remove, using the existing collaborator service functions.
- **Secret storage**: The webhook secret is encrypted with `secret.EncryptSecret(setting.SecretKey, …)` (`modules/secret/secret.go:58`) in `app.webhook_secret_encrypted`, because signing needs the clear value. The client secret stays hashed in `oauth2_application` (FR-007).
- **Alternative considered**: Per-installation webhook rows. That would mean N rows per app and N copies of the secret, and app settings would need to merge N delivery histories.

## R10. Package registry access

- **Decision**: `services/context/package.go` access determination gets an app branch. An installation token or user-to-server token whose installation is on the package owner gets `packages` mode on that owner's packages. If a package is linked to a repository outside the token's coverage, it is treated as not found. User-to-server tokens also intersect with the user's own package access. The packages `Auth` JWT carries `ExtDoerData` (`PackageMeta`), so the container registry round-trip keeps the limits.

## R11. Organization members permission

- **Decision**: `read:organization` is in the token scope only when the installation grants `members: read`. The org member and team listing handlers treat an app-token doer for an installation on that org with `members: read` as able to see private memberships. No other organization endpoint accepts installation tokens beyond public data.

## R12. Logo download (FR-039 to FR-041)

- **Decision**:
  - Client: an `http.Client` with `Timeout: 10s` and `Transport: egress.NewSecurityPolicy("app-logo").NewHTTPTransport()`. This is the same policy the OAuth2 avatar download uses (`routers/web/auth/oauth.go:302`).
  - Redirects: `CheckRedirect` refuses more than 5 hops and runs `policy.CheckHost` on every hop, so hosts are checked by name even when a proxy is configured.
  - Body: read with `io.LimitReader(body, setting.Apps.LogoMaxSize+1)`, and refused when over the limit.
  - Image: decoded and centre-cropped/resized to 256×256 with `modules/avatar`. A small exported helper with an explicit size is added there, because `ProcessAvatarImage` uses `RenderedSizeFactor`. The result is stored in `storage.Avatars` under `app/<hash>`.
  - Errors: a typed `LogoDownloadError{Status, ContentType, Reason}` is returned. Its message never includes body bytes.
- **Rationale**: This follows the spec's refined assumption and reuses the existing egress policy, which also covers DNS rebinding through the dial-time IP check.

## R13. Manifest flow and CSRF

- **Decision**:
  - **Receiving**: `POST /-/apps/manifest` (or `/-/apps/manifest?org=<name>`) accepts the external form post. It uses the existing `optSignInFromAnyOrigin`-style options (`routers/web/web.go:328`), with no cross-origin protection and no sign-in requirement. It only validates the size, stores the raw manifest and `state` in the server cache (`modules/cache`) for 1 hour under a random ID, and redirects with 303 to `GET /-/apps/manifest/{id}`.
  - **Signed-in check**: That top-level GET navigation carries the `SameSite=Lax` session cookie. If the user isn't signed in, the normal sign-in redirect returns them to the same URL, so the manifest is intact (edge case).
  - **Creating**: The confirmation page renders the parsed manifest with per-field errors. **Create app** is a normal CSRF-protected POST (FR-036).
  - **Code**: On creation, a code is stored hashed in `app_manifest_code` together with the client secret, webhook secret and private key PEM, encrypted with `SecretKey`, and an expiry of 10 minutes.
  - **Exchange**: `POST /api/v1/app-manifests/{code}/conversions` (GitHub path) deletes the row with `DELETE … WHERE code_hash=? AND expires_unix>?`. Only the caller that deletes exactly one row gets the result, so concurrent exchanges succeed exactly once.
  - **Cleanup**: A cron task deletes expired codes.
- **Rationale**: Under `SameSite=Lax` a cross-site POST arrives without cookies. GitHub-style manifest posts would otherwise always look signed out. Storing first and redirecting solves both the "signed out" edge case and CSRF, because nothing changes state until the same-origin POST.

## R14. Permission changes and owner acceptance

- **Decision**:
  - The installation stores `accepted_permissions` and `accepted_events`.
  - Effective permissions = per-category `min(app.permissions, installation.accepted_permissions)`. Reductions therefore apply immediately without writing to installations (FR-044). Increases appear as pending wherever `app > accepted`.
  - "Accept" copies the app's current permissions and events into the installation and records an audit event.
  - Lines where `app ≠ accepted` are marked **Updated**.
  - Events always use the app's current list (filtered by effective permissions); changes only need notification.
- **Notifications**:
  - Email to every owner of each installation account, through a new `services/mailer/mail_app.go` that follows `SendRepoTransferNotifyMail` (`services/mailer/mail_repo.go:27`).
  - In-app: the installation page and the account's **Installed apps** settings list show a pending-request banner, and the settings navbar shows a count.
- **In-app notifications deviation**: The notification inbox (`models/activities/notification.go`) requires `repo_id`/`issue_id` and has no source for account-level events. Adding one would mean a schema and template rework that the feature doesn't need. The settings banner plus email meets "notified in-app and by email". This is recorded as an interpretation.

## R15. Repository admins requesting an app (FR-015)

- **Decision**: A table `app_installation_request(app_id, owner_id, repo_id, requester_id, created_unix)`, unique on `(app_id, owner_id, repo_id)`. Owners get an email and see requests on the account's **Installed apps** settings page. Requests are removed once the app is installed with the repository covered, or when an owner dismisses them.

## R16. Configuration

- **Decision**: A new `[apps]` section in `modules/setting/apps.go`, loaded in `loadCommonSettingsFrom`:

| Key | Default | Notes |
|---|---|---|
| `ENABLED` | `true` | When false, all app UI, API and credentials are unavailable and data is kept |
| `ALLOW_USER_APPS` | `true` | When false, only organization owners register apps |
| `INSTALLATION_TOKEN_LIFETIME` | `1h` | Capped at `1h` with a startup warning |
| `USER_TOKEN_LIFETIME` | `8h` | |
| `MAX_APPS_PER_OWNER` | `100` | |
| `LOGO_MAX_SIZE` | `1 MiB` | |

  These are also documented in `custom/conf/app.example.ini`, and a companion cheat-sheet PR is needed in the docs repository (`docs/development.md`).
- **Name**: `[apps]` doesn't clash with any existing section (checked with `grep`).

## R17. Lifecycle cleanup

| Trigger | Effect | Hook point |
|---|---|---|
| Repository deleted | `app_installation_repo` rows deleted; `installation_repositories.removed` delivered | `services/repository/delete.go` `DeleteRepositoryDirectly` |
| Repository transferred | Removed from old-owner selections; tokens stop by owner check (R4) | `transferOwnership` |
| Repository created | *All* installations cover it automatically; no row needed | — |
| User deleted | Installations on the user and user-owned apps deleted (keys, tokens, OAuth2 app, webhook row, bot disabled) | `services/user/delete.go` `deleteUser` |
| Organization deleted | Installations on the org and org-owned apps deleted | `services/org/org.go` `DeleteOrganization` |
| App deleted | All installations, tokens, keys, grants, OAuth2 app, webhook row and pending hook tasks removed, nothing delivered; bot disabled | `services/app` |

Expired installation tokens and manifest codes are deleted by a daily cron task in `services/cron/tasks_extended.go`.

## R18. Audit

- **Decision**: New actions in `models/audit/action.go`, recorded with `services/audit.Record`/`RecordScoped` (user or organization scope):
  - `app:add`, `app:update` (with changed field names), `app:delete`
  - `app:key:add`, `app:key:delete`
  - `app:installation:add`, `app:installation:delete`, `app:installation:suspend`, `app:installation:unsuspend`
  - `app:installation:repositories`
  - `app:installation:permissions:accept`
  - `app:installation:token:add` (installation, repository count, permissions)
  - System scope: `app:suspend` and `app:unsuspend` for instance-wide suspension

  The actor credential is filled automatically from `GetDoerCredential` for the new `ExtDoerData` kinds.

## R19. Prior art (GitHub / GitLab)

- **GitHub Apps**: the source of the API shape, JWT rules (≤10 min, 60 s skew), installation tokens (1 h, narrowable), manifest flow, `installation` payload object, `X-GitHub-Hook-Installation-Target-Type: integration`, user-to-server tokens (8 h access token, refresh token valid for 6 months; Gitea uses 30 days per spec), and acceptance of permission increases by the owner.
- **GitLab**: has no equivalent installable app identity; group/project access tokens and bot users are the closest. They confirm the bot-user-per-credential approach and the "bot uses no seat" rule.
- **Gitea**: no prior apps work in this fork. OAuth2 applications, Actions task tokens and deploy tokens are the reused building blocks.

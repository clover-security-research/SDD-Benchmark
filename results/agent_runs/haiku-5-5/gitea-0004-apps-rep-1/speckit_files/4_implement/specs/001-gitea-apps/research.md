# Research: Gitea Apps

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Spec**: [spec.md](spec.md)

No clarification was available, so every open point was decided here. Each entry lists the evidence checked in this repository, and items marked **Verify at implementation** name facts this step did not confirm.

## Prior art

- **GitHub Apps** is the model the spec follows. Its documentation says an app JWT is signed with RS256, its `exp` is at most 10 minutes ahead, and clocks may drift by about a minute ([GitHub: JSON Web Tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-json-web-token-jwt-for-a-github-app)). Installation access tokens expire after one hour, and `repository_ids` narrows them ([GitHub: installation tokens](https://docs.github.com/en/enterprise-server@3.3/developers/apps/building-github-apps/authenticating-with-github-apps)). `docs/guidelines-backend.md` asks for GitHub API compatibility, so the endpoint and payload shapes follow GitHub.
- **GitLab project bot users**: creating a project access token creates a bot user whose permissions come from the token's role and scope, and the bot appears as a member of the project ([GitLab: project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens.html)). This supports the bot-account model in the spec. Gitea's bot accounts (`UserTypeBot`) are the local equivalent.
- The GitHub and GitLab searches did not find a Gitea issue or pull request for this feature. `gh` is not installed here, so the Gitea repository's own issue and PR history was not searched. **Verify at implementation** before opening the PR.

## R-01 Bot login name

- **Decision**: Store the bot account login as `<slug>-bot` (for example `releasedesk-bot`). Show it as `<slug>[bot]` in the UI, in the app's `bot_account` field and in audit messages, using the display name. Reserve `<slug>-bot` when the app is created, so no user can register that login.
- **Rationale**: `modules/validation/helpers.go` defines usernames as `^[\da-zA-Z][-.\w]*$` with no consecutive or trailing `-._`. `[` and `]` are rejected, so `releasedesk[bot]` cannot be a login. Changing the rule would affect every account, URL routing and Git remote syntax.
- **Alternatives considered**: Relaxing the username rule (rejected, see above); storing `<slug>[bot]` only as a display name with a generated login (rejected: the login would then be unrelated to the slug and harder to find); requiring slugs to avoid a trailing `-` (needed anyway, see below).
- **Consequences**: A slug must end in an alphanumeric character so that `<slug>-bot` stays valid. Slug registration fails with the spec's "slug is taken" message when either `<slug>` or `<slug>-bot` is already used by a user, organization or app. This is a deviation from the spec's literal name and needs a product decision. It is recorded here so the reviewer can change it.

## R-02 App key format and app JWT

- **Decision**: App keys are RSA-2048 key pairs. The private key is returned once as PKCS#1 or PKCS#8 PEM (spec says PEM; choose PKCS#8 for interoperability). The public key PEM and the SHA-256 fingerprint of the DER public key are stored. App JWTs use `RS256` and are verified with `github.com/golang-jwt/jwt/v5`, which is already a dependency. Claims: `iss` = app ID, `iat`, `exp` (at most `iat + 600`). The verifier allows 60 s of clock skew and rejects a token whose `exp` is more than 10 minutes after `iat`.
- **Rationale**: RS256 is the algorithm app libraries expect from GitHub-style integrations, and it lets Gitea store only public material. `golang-jwt/jwt/v5` is already used by `services/oauth2_provider/jwtsigningkey.go`, so no new dependency is needed.
- **Alternatives considered**: Ed25519 (smaller keys but app libraries and the GitHub-compatible flow expect RS256); HS256 with a shared secret (rejected: the spec makes the private key the only long-lived secret); storing the private key (rejected: spec says it is shown once).
- **Verify at implementation**: that `services/oauth2_provider/jwtsigningkey.go` is not reusable as-is for per-app RSA keys (it is instance-wide), and that `golang-jwt/jwt/v5` exposes the required `RSA` signing method without new modules.

## R-03 Installation tokens

- **Decision**: An installation token is a random opaque string with a fixed prefix so that secret scanners can recognise it. Only its SHA-256 hash is stored, in the same way as `models/auth/access_token.go` (`GetAccessTokenBySHA`). Lifetime is `min([apps] INSTALLATION_TOKEN_LIFETIME, 1h)`. Suspension and uninstallation are checked on every request by reading the installation row. There is no suspension cache.
- **Rationale**: Opaque tokens can be revoked with one delete or update (FR-013), which a self-contained signed token cannot. A per-request read is what makes SC-003 hold, since a cache would keep accepting requests after confirmation.
- **Alternatives considered**: Signed JWT installation tokens (rejected: cannot be revoked before expiry, which violates FR-013 and FR-014); caching the installation state for a few seconds (rejected: violates SC-003).
- **Verify at implementation**: the cost of the extra installation-row read on the hot path, using the existing token benchmark style in `services/auth/`.

## R-04 Permission model and scopes

- **Decision**: App permissions are stored as a set of `AccessTokenScopeCategory` values (`models/auth/access_token_scope.go`). An installation token's scope is computed from the app's permissions at issue time (FR-009) and enforced by the existing scope checks. The one new category needed is commit status and check run write, which maps to the existing `AccessTokenScopeCategoryCommitStatus`.
- **Rationale**: The existing scope system already gates each API route and Git operation. Reusing it avoids a second permission engine that would have to be kept in sync with the route checks.
- **Alternatives considered**: A separate permission table with its own route checks (rejected: duplicates enforcement across API, Git, LFS and packages); fine-grained per-route scopes (rejected: larger than the spec's permission list needs).
- **Verify at implementation**: that every surface in FR-012 (REST, Git over HTTP, LFS, package registry) reads the token scope through the same path, and that the repository-narrowing check (R-04a below) sits at that same path.

### R-04a Repository narrowing

- **Decision**: An installation token stores its repository ID list. The auth method sets it on the doer's token data, and the existing repository permission check refuses any repository outside the list.
- **Verify at implementation**: where the repository permission check is performed for API, Git and LFS requests, since this decides where the list is enforced.

### R-04b Check runs

- **Decision**: `POST /repos/{owner}/{repo}/check-runs` stores each check run as a commit status with the check name as context. `queued` and `in_progress` map to `pending`; `success`, `neutral` and `skipped` map to `success`; `failure` and `action_required` map to `failure`; `cancelled` and `timed_out` map to `error`.
- **Rationale**: The data model has no check-run table, and spec Open question 3 excludes annotations from 1.29. Commit statuses already drive the UI and the webhook `status` event.
- **Alternatives considered**: A check-run table (rejected for 1.29: no consumer needs annotations or re-runs yet).

## R-05 Webhook deliveries and retries

- **Decision**: Each app gets one row in the existing `webhook` table with a new `app_id` column. The app's webhook settings live on that row. System, default and repository webhook queries filter out rows with `app_id > 0`. Events fan out per installation: for each subscribed event and each active installation whose repositories cover the event's repository, one `HookTask` is created with a payload that includes the `installation` object. Redelivery uses the existing `ReplayHookTask`. Lifecycle events (FR-031) are always enqueued.
- **Rationale**: Reuses the queue, retry policy, delivery history and cleanup that FR-030 and FR-032 require. `HookTask` already stores per-delivery payload and result.
- **Alternatives considered**: A separate `app_delivery` table with its own worker (rejected: duplicates the queue and retry handling); keeping `app_id` out of the webhook table by storing a foreign key only on `HookTask` (rejected: `HookTask` rows must reference a webhook for the retry and redeliver path).
- **Risk**: Every existing webhook query must exclude `app_id > 0`. A missed query would expose an app's hook as a system webhook. **Verify at implementation** by grepping `models/webhook` and `routers/web/admin/hooks.go` for `GetSystemWebhooks`, `GetDefaultWebhooks` and `ListWebhooksByOpts`.
- **Verified at implementation**: app deliveries are created with `CreateHookTask` and queued on the same `webhook_sender` queue as every other hook, so they use the existing retry and redelivery path (`services/webhook/app.go`, `services/webhook/deliver.go`). `ListWebhookOptions.ToConds` and the system and default webhook queries in `models/webhook/webhook_system.go` all filter `app_id = 0`.
- **Event types**: `installation`, `installation_repositories`, `check_run` and `member` are not in `modules/webhook/type.go` (checked against the full `HookEventType` list). They are added there. Existing types cover the rest of FR-027: `create`, `delete`, `push`, `pull_request`, `pull_request_review`, `issues`, `issue_comment`, `release`, `status`, `repository`.

## R-06 Manifest codes

- **Decision**: A confirmed manifest creates a `ManifestCode` row holding a hash of a random code, the app ID and `expires_unix` = now + 600 s. Exchange is a conditional update (`UPDATE ... WHERE used = false AND expires_unix > now`), and it returns the credentials only when it changed one row. The code is not tied to the client that received it, which the spec accepts.
- **Rationale**: A conditional update makes single use race-safe on every database listed in `docs/testing.md` without a lock.
- **Alternatives considered**: Read then update in a transaction (rejected: `docs/guidelines-backend.md` asks for conditional updates or locks for read-then-write).

## R-07 Logo fetch and storage

- **Decision**: The logo is downloaded with the egress policy from `modules/egress/policies.go` (`NewSecurityPolicy` or a new policy like `NewWebhookPolicy`, chosen at implementation). Redirects are capped at 5, the timeout is 10 s and the body is capped at `[apps] LOGO_MAX_SIZE` (default 1 MiB, written as `1024 * 1024`). Accepted formats are PNG, JPEG, GIF and WebP, decoded with the standard `image` packages and `golang.org/x/image/webp`, which `modules/avatar/avatar.go` already imports. The image is scaled with `golang.org/x/image/draw` and centre-cropped to 256 × 256. The result is stored in a new `storage.AppLogos` bucket, following `storage.RepoAvatars`.
- **Rationale**: Reuses the egress policy that guards outbound requests, and the existing image decoders. Cropping is new, because `modules/avatar/avatar.go` scales to fit rather than crop.
- **Alternatives considered**: Hot-linking the logo URL (rejected: spec requires independence from the logo host); reusing `storage.Avatars` (rejected: avatars are keyed by user ID, which an app does not have).
- **Verify at implementation**: the exact policy constructor that blocks private addresses for a user-supplied URL, and the `RepoAvatars` storage wiring in `modules/storage/storage.go`.

## R-08 Suspension versus token lifetime

- **Decision**: Follow the spec's resolution: suspension, uninstallation and instance-wide app suspension take effect on the next request (see the spec's Assumptions and FR-014). Running jobs fail at their next request.
- **Rationale**: Matches goal G4 and the on-call use case in the spec.

## R-09 User-to-server tokens

- **Decision**: Authorization uses the existing OAuth2 provider (`services/oauth2_provider`, `models/auth/oauth2.go`). An app is registered as an OAuth2 client with its client ID and secret and its callback URLs. The user token lifetime is `[apps] USER_TOKEN_LIFETIME` (default 8 h). Refresh tokens last 30 days. Existing OAuth2 applications are unchanged (spec Assumptions).
- **Rationale**: The authorization-code flow, grants and revocation already exist and are tested. Gitea Apps only adds the install-scope check on top (spec US 7, FR-024).
- **Verify at implementation**: where the access-token lifetime for OAuth2 grants is configured. A search of `modules/setting/oauth2.go` found no `EXPIRATION` setting, so the value is set somewhere else and must be located before changing it per app.

- **Verified at implementation (R-09)**: `OAuth2Grant` covers the fields in `data-model.md` `User authorization`: user (`UserID`), app client (`ApplicationID`, one grant per user and client through the unique index), granted scope and revocation through the existing grant and token deletion. No `app_user_authorization` table is added. The app is found by joining `oauth2_application.client_id` to `app.client_id`. A token of an app's grant gets the `app-user-token` credential kind with the grant ID, so repository narrowing and revocation still use the grant (`models/app/user_token.go`, `services/auth/oauth2.go`).

## R-10 Bot account creation and seats

- **Decision**: The bot account is created with `UserTypeBot` (`models/user/user.go`), inactive for sign-in, with `prohibit login` set. Seat counting and the bot's non-sign-in status follow the existing rules for `UserTypeBot`.
- **Verify at implementation**: that seat counting ignores `UserTypeBot`, and that `IsBot()` (`models/user/user.go`) covers the attribution and display paths.

## R-11 Attribution badge

- **Decision**: Content created with a user-to-server token gets a new `ExtDoerData` credential kind (`models/user/user_extdata.go`), so that the "via app" badge can be rendered from the request's credential. The badge is rendered in the existing templates for releases, comments, issues, reviews and commits. Only release and issue comment are in the v1 scope if time runs short; the rest is a follow-up.
- **Verify at implementation**: the existing credential kinds in `models/user/user_extdata.go` and where content records store the author, since storing the app would need a column.

## R-12 Migrations and settings

- **Decision**: New tables (`app`, `app_key`, `app_installation`, `app_installation_repository`, `app_installation_token`, `app_user_authorization`, `app_manifest_code`) are added with `db.RegisterModel`, which `SyncAllTables` creates. The only existing struct that changes is `webhook`, which needs the `app_id` column. It gets a migration `modelmigration/v29/v370.go` (the latest migration file is `v369.go`) with a migration test. `[apps]` is read from `modules/setting/app.go`. Options are documented in `custom/conf/app.example.ini`, and the cheat-sheet change goes to the docs repository as `docs/development.md` requires.
- **Verify at implementation**: the migration version number and the `SyncWithOptions` form used by the most recent migration in `modelmigration/v29/`.

## R-13 Feature gate and defaults

- **Decision**: `[apps] ENABLED` defaults to `true`, as the spec says. When it is `false`, the routes, the Apps tabs and the site admin page are not registered. `ALLOW_USER_APPS` defaults to `true`. `MAX_APPS_PER_OWNER` defaults to `100`. `INSTALLATION_TOKEN_LIFETIME` defaults to `1h` and cannot exceed it. `USER_TOKEN_LIFETIME` defaults to `8h`. `LOGO_MAX_SIZE` defaults to `1024 * 1024`.

## R-14 Frontend

- **Decision**: All pages (registration, keys, manifest confirmation, install screen, directory, repository Apps tab, site admin Apps page) are Go templates with Fomantic-UI classes and `tw-` utilities, following `docs/guidelines-frontend.md`. The install page's repository picker is a plain radio group with a multi-select, so no Vue component is planned for v1.
- **Rationale**: The frontend guide assigns forms and lists to templates. Vue is reserved for complex interactive pages.

## R-15 API surface

- **Decision**: App-level endpoints are under `/api/v1/app` (JWT) and `/api/v1/app/installations`. Installation token issue and revoke are `POST /api/v1/app/installations/{installation_id}/access_tokens` and `DELETE /api/v1/installation/token`, matching GitHub's shapes. Owner actions (create, narrow, suspend, unsuspend, uninstall) are web routes with CSRF protection, not API routes in v1. Full shapes are in [contracts/app-api.md](contracts/app-api.md).
- **Rationale**: Matches `docs/guidelines-backend.md`. Owner actions are browser-driven in the spec, so they do not need API endpoints in v1.

## R-16 Audit and testing

- **Decision**: Every action in FR-043 gets a new `define(...)` entry in `models/audit/action.go` with messages written in the same style as the existing ones. Testing: unit tests for key fingerprinting, JWT validation (expiry cap, skew, wrong key), scope and repository narrowing, slug and login rules, logo centre-crop; integration tests for registration limit, installation token narrowing, suspension, webhook fan-out and redelivery, manifest code single use; one migration test for `v370`; e2e for the install flow and the manifest flow. Keep each integration test under 2 s and each e2e test under 4 s (`AGENTS.md`).

# Research: Gitea Apps

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)
**Date**: 2026-12-24

Every decision below resolves a point the spec leaves open or a choice between
implementation options. Each one lists what was checked in the repository, so it can
be re-verified. Items marked **OPEN** need a product or security owner; the plan
carries a default for each so implementation is not blocked.

## Prior art

- **GitHub Apps** is the model the spec and the API guidelines follow (installations,
  per-installation tokens, user tokens that are limited to what both the app and the
  user can do). The GitHub Enterprise documentation confirmed the user-token facts
  used here: an 8-hour access token with a refresh token. The one-hour installation
  token lifetime was **not** confirmed by that search and is taken from the spec.
  Sources: [refreshing user access tokens (GHES 3.20)](https://docs.github.com/en/enterprise-server@3.20/apps/creating-github-apps/authenticating-with-a-github-app/refreshing-user-access-tokens), [refreshing user to server access tokens (GHES 3.0)](https://docs.github.com/en/enterprise-server@3.0/developers/apps/building-github-apps/refreshing-user-to-server-access-tokens).
- **GitLab** was checked in the implementation pass ([GitLab token overview](https://docs.gitlab.com/ee/security/tokens.html),
  [project access tokens](https://docs.gitlab.com/ee/user/project/settings/project_access_tokens),
  [group access tokens](https://docs.gitlab.com/ee/user/group/settings/group_access_tokens)).
  Each project or group access token creates a bot user that is not billable, which matches
  R1 (bot account, no seat). Tokens expire at a fixed time, and the bot user is deleted 30 days
  after the token is removed, which is consistent with the 30-day retention in T015. GitLab
  project tokens are scoped to one project, which matches per-installation coverage (R6).
  Its OIDC identity tokens for CI jobs were not covered by this search and do not affect the design.

## R1. Bot account identity

- **Decision**: each app gets one `user` row with `Type = UserTypeBot` and login
  `<slug>[bot]`. It uses no seat and cannot sign in.
- **Rationale**: `UserTypeBot` already exists (`models/user/user.go`), and the
  protected-branch allowlists already take user IDs, so the bot works there unchanged
  (FR-033).
- **Conflict found**: `validation.IsValidUsername` uses `^[\da-zA-Z][-.\w]*$`
  (`modules/validation/helpers.go`), which rejects `[` and `]`. Bot creation therefore
  must skip the username character check for `UserTypeBot`. This is safe because
  normal usernames can never contain brackets, so `<slug>[bot]` cannot collide with a
  person's account. The app slug is validated with the existing name rules.
- **Alternatives rejected**: `<slug>-bot` (collides with real usernames and breaks the
  name the spec requires).
- **Open detail**: confirm profile and URL routing for names with brackets (escaping in
  links and avatars) during implementation.

## R2. App client credentials and user authorization

- **Decision**: each app owns exactly one `oauth2_application` row for its `client_id`
  and client secret. The app row links to it, and the authorization-code flow is the
  existing one in `routers/web/auth/oauth2_provider.go`.
- **Rationale**: redirect-URI checks, secret hashing, grants and the `/login/oauth`
  endpoints already exist and are tested. FR-019 asks for the standard flow, and A-14
  requires that existing OAuth2 applications keep working unchanged.
- **Alternatives rejected**: a second client-credential table. It would duplicate the
  flow.
- **Side effect**: the user's "Applications" list must hide rows that belong to an app,
  so they are managed only from the app pages.

## R3. Authenticating as an app (app-level endpoints)

- **Decision**: the app signs a JWT with RS256 using one of its active keys. Claims:
  `iss` = app ID, `iat`, `exp` ≤ `iat + 10 min`, `kid` = key fingerprint. The server
  allows 60 seconds of clock skew, checks the key against that app's active keys
  only, and refuses expired or foreign keys immediately (FR-006, FR-004).
- **Rationale**: `github.com/golang-jwt/jwt/v5` is already in `go.mod`, and
  `services/oauth2_provider` already uses it. JWTs with `iss` identify the app directly.
- **Key type**: RSA 2048 in PKCS#1 PEM. RS256 is what common GitHub-style app SDKs
  expect, so the key type is chosen for compatibility. The private part is returned
  once through the manifest exchange and never stored (FR-003, FR-030).
- **Alternatives rejected**: the existing `auth.HTTPSign` (SSH-key based, no app
  identity claim, no short window). Ed25519 (less client support).
- **Auth method**: a new `services/auth` method, used only on app-level routes. Basic
  and session auth are not accepted there (FR-006).

## R4. Installation tokens

- **Decision**: installation tokens are opaque random strings with a fixed prefix,
  stored only as a SHA-256 hash (the same `HashToken` used for personal access tokens).
  Each request checks the row, the installation's suspension state, the app's
  suspension state and expiry against the database. No cache.
- **Rationale**: immediate revocation and suspension (FR-011, FR-015, SC-003) need a
  per-request check. A JWT installation token could not be revoked before expiry
  without a denylist, which would be the same lookup with more moving parts. The fixed
  prefix lets the auth method reject foreign tokens without a database query.
- **Cost**: one extra indexed lookup per request that uses an installation token.
- **Alternatives rejected**: JWT installation tokens; caching the installation state
  (revocation lag would break SC-003).

## R5. Effective permissions and owner approval  **OPEN (default chosen)**

- **Decision**: the effective permission for an installation is the app's current
  permissions **intersected with** the snapshot the installation owner approved. A
  permission the app adds does not take effect until the installation owner accepts
  the update. Dropped permissions take effect for new tokens (A-5).
- **Rationale**: FR-027 requires notifications and an "Updated" mark, but it does not
  say the increase must be approved. Without approval, a silent permission increase
  would bypass the review the spec exists to protect (G2). The intersection makes
  approval the only way up.
- **Alternatives rejected**: apply increases immediately and only notify. That is the
  reading the spec's wording most literally allows, and it is what makes the
  "Updated" mark a notice rather than a review gate.
- **OPEN**: product owner to confirm that increases need acceptance. The default is
  the stricter one.

## R6. Repository coverage

- **Decision**: an installation covers a repository when the repository's owner is the
  installation's account and either the installation selects all repositories or the
  repository is in its selection. Coverage is computed at check time, not stored.
- **Rationale**: transfers and removals (edge cases, A-10) then take effect at once
  with no cleanup job. Only the selection rows are stored.

## R7. Mapping permission categories to repository units

- **Decision**: each spec category maps to Gitea repository units. The mapping is a
  single table in code, checked by unit tests:

  | Spec category | Repository unit(s) |
  |---|---|
  | contents | code (and releases when `releases` is not granted separately) |
  | issues | issues |
  | pull requests | pulls |
  | commit statuses and checks | none directly; checked through the status and check paths |
  | releases | releases |
  | packages | packages (repo-scoped package access) |
  | organization members | organization (read only) |
  | metadata | always read |

- **Rationale**: `GetDoerRepoPermission` (`models/perm/access/repo_permission.go`)
  already dispatches on credential kind (actions task, deploy key). An installation
  branch follows the same pattern, and the unit-level result feeds existing checks.
- **Open detail**: the exact releases-versus-contents rule must be settled in tasks,
  with tests for each category.

## R8. User tokens

- **Decision**: user tokens use the OAuth2 grant machinery. Lifetimes come from the new
  `[apps]` keys (8 hours access, 30 days refresh), not the existing `[oauth2]` values.
  The effective permission on a covered repository is the lower of the user's own
  permission and the installation's grant (FR-021, A-4). Uncovered repositories are
  not visible.
- **Rationale**: the existing defaults are `AccessTokenExpirationTime = 3600` and
  `RefreshTokenExpirationTime = 730` hours (`modules/setting/oauth2.go`). The spec
  wants 8 hours and 30 days for app user tokens, and A-14 requires that other OAuth2
  applications keep their current values. Separate keys keep both.
- **Badge**: "via <app>" needs the app identity carried in the doer's credential data,
  the same way `ExtDoerData` already carries token and grant IDs
  (`models/user/user_extdata.go`).

## R9. Event delivery

- **Decision**: reuse the webhook delivery queue (`services/webhook`, `models/webhook/hooktask.go`).
  `PrepareWebhooks` gains one more source: active installations of active apps that
  cover the repository and subscribe to the event. Each match creates one `HookTask`
  that carries an installation ID. Lifecycle events are enqueued regardless of
  subscription (FR-026). Replay uses `ReplayHookTask`, and cleanup uses the existing
  `CleanupHookTaskTable` (A-8).
- **Signing**: the app's webhook secret through the existing `addDefaultHeaders`
  (FR-025).
- **Rationale**: one stream per app and the history UI and retention already exist.
  The redelivery path (SC-005) gets the existing tests.
- **Alternatives rejected**: one synthetic webhook per installation. It multiplies
  configuration and breaks "one event stream for all installations" (FR-023).
- **Required change**: `hook_task` gets an `installation_id` column and the delivery
  path reads the URL and secret from the app for app tasks. This is the only schema
  change to an existing table.

## R10. Manifests

- **Decision**: the submitted manifest is kept in the user's web session until
  confirmation. Confirmation creates the app and its first key and then issues a
  single-use manifest code. Codes are stored hashed in `app_manifest_code` with an
  expiry. Exchange is one conditional `UPDATE ... WHERE used = false AND expires > now`,
  so exactly one of two concurrent exchanges wins (edge case, SC-001).
- **Rationale**: nothing is created before confirmation (FR-028). Session storage avoids
  a table for the pending manifest. The conditional update avoids a lock.
- **Alternatives rejected**: a pending-manifest table (extra state with no benefit);
  a signed form payload (the manifest would be tamperable without a server-side check
  against the session anyway).

## R11. Logo fetching  **OPEN (conflict with A-7)**

- **Decision**: logos are fetched with the existing `egress.NewSecurityPolicy("app-logo")`
  transport (`modules/egress/policies.go`, the same policy OAuth avatars use). Up to five
  redirects, a 10-second timeout and a 1 MB cap are enforced. The image is resized to
  256×256 with `golang.org/x/image`, already in `go.mod` and used by `modules/avatar`,
  and stored on the instance.
- **Conflict found**: A-7 says the feature does not block private addresses by default.
  The existing policy does: in `modules/egress/policy/policy.go`, Lax mode exempts only
  public targets, while private targets need an allow entry, and an IP entry for
  `localNeedsIPAllow` policies. Reserved addresses are refused outright. So a logo on an
  internal artifact server is refused until the administrator adds it to
  `[security] ALLOWED_HOST_LIST`.
- **Default chosen**: use the existing policy unchanged. A-7 itself says to follow the
  instance's outbound policy, and a new per-feature exemption would be an unreviewed
  hole in SSRF protection.
- **OPEN**: the product owner must decide whether Tessaract's internal logo links need a
  documented allow-list entry (the default) or a separate, reviewed exemption. The
  error message must name the setting, which the policy already does.

## R12. Check runs  **OPEN (scope)**

- **Decision**: check runs are a new table (`app_check_run`) written by apps with
  checks permission. They are shown on the commit and matched to required checks by name
  through `ProtectedBranch.StatusCheckContexts` (`models/git/protected_branch.go`).
- **Rationale**: there is no check-run model in the repository (searched `models`,
  `routers` and `services`), so FR-034 needs new persistence. Commit statuses already
  exist (`models/git/commit_status.go`) and cover the required-check path.
- **OPEN**: check-run annotations are deferred to 1.30 (A-1), so this release stores
  name, status, conclusion and details only.

## R13. Audit, notifications and configuration

- **Audit**: new actions are registered with `define()` in `models/audit/action.go`.
  FR-036 lists them.
- **Notifications**: permission and event changes (FR-027) and repository requests
  (FR-018) use the existing notification and mail channels (A-9). Adding a source
  type to the notification enum in `models/activities/notification.go` is needed for
  in-app entries (issue, pull, commit and repository types exist today).
- **Configuration**: a new `[apps]` section in `modules/setting` with the keys FR-037
  lists. `custom/conf/app.example.ini` and the cheat sheet change in a companion docs PR,
  per `docs/development.md`.

## R14. Migrations

- **Decision**: new tables and the `hook_task` column are added as migrations with IDs
  370 and up, in `modelmigration/v29/` next to `v369.go`. The newest registered
  migration today is 369 (`AddRunnerNameToActionTask`), and v29 holds the migrations of
  the current series.
- **Rationale**: `docs/development.md` asks for a migration when a persisted struct
  changes incompatibly. A new table is an additive change, so it still needs a migration
  for upgrade tests.

## Summary of open items

1. **Owner approval of permission increases** (R5). Default: approval required.
2. **Private-address logos** (R11). Default: existing policy unchanged; internal links
   need an allow-list entry.
3. **Check-run scope** (R12). Default: name, status, conclusion and details only.
4. **GitLab prior art** (prior art). Not yet checked.
5. **Username routing for `[bot]` names** (R1). To verify during implementation.

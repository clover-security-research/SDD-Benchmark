# Phase 0 Research: Gitea Apps

**Feature**: `001-gitea-apps` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

Every decision below was taken without a human reviewer (nobody was available). Facts about the code base were read from this checkout; references are `path:line`. Prior art is GitHub Apps (the repository's API guideline asks for GitHub compatibility) and, where noted, GitLab.

No `NEEDS CLARIFICATION` item remains. Items marked **Review** are judgement calls a maintainer should confirm before implementation.

## Findings in the code base that shape the design

| # | Finding | Reference |
|---|---------|-----------|
| F1 | A request's credential lives on `User.ExtDoerData`; there is no `IsApiToken` context flag. Three kinds exist: Actions task, deploy key, scoped token. | `models/user/user_extdata.go:14-71` |
| F2 | Scope gates are **no-ops when the doer has no token scope** (`tokenRequiresScopes`, `CheckTokenScopes`). A new credential that carries no scope would be treated like a browser session. | `routers/api/v1/api.go:277-300`, `services/context/permission.go:16-31` |
| F3 | Per-repository permission is computed in one dispatcher, `GetDoerRepoPermission`, with the Actions task token as a precedent for a per-unit, never-admin permission on a bot identity. | `models/perm/access/repo_permission.go:268-360,405-413` |
| F4 | Some callers skip the dispatcher (`GetIndividualUserRepoPermission`, `AccessLevel*`, `IsUserRepoAdmin`), and several checks use raw `Doer.IsAdmin`. | `models/perm/access/repo_permission.go:418,526-605`, `models/issues/issue_search.go:284`, `routers/api/v1/api.go` `reqSiteAdmin` |
| F5 | List and search SQL is restricted per credential by `DoerTokenRepoCond` / `DoerTokenAllowsRepo`, today only for public-only tokens. | `models/repo/repo_list.go:791-803,660-706` |
| F6 | Git hooks, SSH and LFS rebuild the doer from `(user id, ext data string)`; `GetDoerPermissionUser` assumes any positive id with ext data is a scoped token. The permission cache key includes the encoded ext data. | `models/user/user_system.go:118-136`, `modules/repository/env.go:29-56`, `services/lfs/server.go:603` |
| F7 | The global API auth runs before any route group; an unknown Bearer JWT gets a 401 from `apiAuth`. | `routers/api/v1/api.go:866-893`, `services/auth/oauth2.go:107-150` |
| F8 | DB-backed bot users (`UserTypeBot`) exist and are already refused for sign-in, sessions, password, 2FA, admin, mail, in-app notifications and seat counts. Personal tokens for bots can be created by site admins. | `models/user/user.go:63-64,463,910,998`, `services/auth/signin.go:62`, `routers/web/admin/users.go:357-395` |
| F9 | Usernames must match `^[\da-zA-Z][-.\w]*$`; `[` and `]` are impossible for any account today. | `modules/validation/helpers.go:32-33,106`, `models/user/user.go:686` |
| F10 | The OAuth2 provider supports authorization code + refresh only; access tokens are stateless JWTs that re-read the grant on every request, so revoking a grant is immediate. Client secrets are bcrypt hashes. Lifetimes are global settings. | `services/oauth2_provider/access_token.go:155`, `services/auth/oauth2.go:26-58`, `models/auth/oauth2.go:214-232`, `modules/setting/oauth2.go:92-112` |
| F11 | Nothing verifies a JWT against a stored third-party public key. `github.com/golang-jwt/jwt/v5` is a dependency; `util.GenerateKeyPair` and `util.CreatePublicKeyFingerprint` exist. | `go.mod`, `modules/util/keypair.go` |
| F12 | Webhook rows are scoped only by `RepoID` / `OwnerID` / `IsSystemWebhook`; a row with all three empty is an admin *default* hook that is copied into new repositories. The webhook secret is stored in clear text and rendered back into the form. | `models/webhook/webhook.go:123-145`, `models/webhook/webhook_system.go:97`, `templates/repo/settings/webhook/settings.tmpl:44` |
| F13 | Webhook delivery is at-most-once (no retries), 5 s default timeout, signed with HMAC-SHA256, through `egress.NewWebhookPolicy()`. History is the `hook_task` table, cleaned by cron, with manual replay. | `services/webhook/deliver.go:94-279`, `models/webhook/hooktask.go:180-257` |
| F14 | There is no `member` / collaborator webhook event and no notifier method for collaborator changes. | `modules/webhook/type.go:10-44`, `services/notify/notifier.go` |
| F15 | Outbound requests are governed by `modules/egress`: a policy enforced at connect time on the resolved IP for every connection (so on every redirect hop). `[security] EGRESS_MODE` defaults to `lax`: public addresses allowed, reserved always denied, private/loopback only through an IP/CIDR/builtin allow-list entry. No client sets `CheckRedirect`. With an HTTP proxy only a name-level check runs. | `modules/egress/policy/policy.go:109-242`, `modules/egress/policies.go:86-112`, `modules/setting/security.go:18-47` |
| F16 | A remote image is already fetched and stored as an avatar for OAuth2 sign-in (`oauth2UpdateAvatarIfNeed`), with the security egress policy and a size-limited reader. `avatar.ProcessAvatarImage` accepts png/jpeg/gif/webp only and keeps small originals untouched. | `routers/web/auth/oauth.go:302-344`, `modules/avatar/avatar.go:46-101` |
| F17 | There is no CSRF token. Cross-site protection is `http.NewCrossOriginProtection` inside the web auth middleware, and the session cookie is `SameSite=Lax`. | `routers/web/web.go:178-225`, `modules/setting/session.go:39` |
| F18 | In-app notifications are bound to a repository and an issue/commit (`RepoID NOT NULL`, four sources). | `models/activities/notification.go:40-73` |
| F19 | The audit log records `Record(ctx, action, scope, metadata...)` with scopes system/user/organization/repository, takes the actor credential from `GetDoerCredential`, and does **no** redaction. | `services/audit/event.go:114-132`, `models/audit/action.go:18-248`, `services/audit/scoped.go` |
| F20 | No "created via application" concept exists on issues, comments, releases or reviews. | grep of `models/`, `templates/` |
| F21 | Migrations live in `modelmigration/`; the latest is 369 in `v29`. Models register themselves with `db.RegisterModel` in their own package. | `modelmigration/migrations.go:448` |
| F22 | Branch-protection allowlists store user IDs in JSON; `updateUserWhitelist` silently drops users without code-write permission, except the Actions and deploy-key pseudo users. | `models/git/protected_branch.go:572-601` |

## Decisions

### D1. Package layout

- **Decision**: `models/app` (entities and pure permission math, importing only `models/db`, `models/perm`, `models/unit` and `modules/*`), `services/app` (business logic), handlers under the existing `routers/web/{user/setting,org,admin,explore,repo/setting}` and `routers/api/v1/app`.
- **Rationale**: follows `cmd → routers → services → models → modules`. Keeping `models/app` free of `models/repo`, `models/user` and `models/organization` lets `models/repo` (list conditions) and `models/perm/access` (permission dispatcher) import it without a cycle.
- **Alternatives considered**: putting entities in `models/auth` next to OAuth2 (rejected: `models/user` imports `models/auth`, and the feature is far larger than an auth detail).

### D2. Bot account identity and the `[bot]` name

- **Decision**: one real `user` row per app, `Type = UserTypeBot`, `Name = <slug>[bot]`, no password, `MaxRepoCreation = 0`, active, email `<slug>+bot@<NO_REPLY_ADDRESS>`. It is created only by a dedicated `user_model.CreateAppBotUser`, which validates the slug with the normal username rules and appends the literal suffix. The general validator stays unchanged, so no ordinary account can ever hold a `…[bot]` name (F9 satisfies FR-003 by construction). An app bot is recognised by `app.bot_user_id`; rename, type conversion, deletion, admin-created personal tokens (F8), SSH/GPG keys, collaborator, team and organization membership are refused for app bots.
- **Rationale**: matches GitHub (`dependabot[bot]`), keeps attribution, commit authorship, branch-protection IDs and "Bot" labels working through existing code, and bots already consume no seat (F8). `+` cannot appear in a username, so the synthesized address cannot collide with another account's no-reply address.
- **Alternatives considered**: a negative-ID pseudo user like `gitea-actions` (rejected: content needs a stable author row per app); a name without brackets such as `slug-bot` (rejected: spec requires `<slug>[bot]` and it would collide with ordinary names).
- **Review**: URLs containing the bot name must be escaped (`%5B`/`%5D`); the implementation must check profile links, avatar-by-name routes and the mention parser with such a name.

### D3. Slug

- **Decision**: derived once from the name at creation (lowercase, runs of non-alphanumerics become `-`, trimmed, 1–35 characters), unique among apps, immutable on rename. Creation fails when the slug is taken by an app or when `<slug>[bot]` exists as a user name.
- **Rationale**: spec assumption "slug does not change"; unique index gives the race-free check.

### D4. Three credentials, three `ExtDoerData` kinds

- **Decision**:

  | Credential | Doer | `ExtDoerData` encoding | Accepted on |
  |---|---|---|---|
  | App assertion (RS256 JWT) | bot user | `app:<app id>` | only `/api/v1/app/**` |
  | Installation token (opaque) | bot user | `app-installation-token:<token id>` | API, Git HTTP, LFS, packages, web download routes |
  | User-acting token (OAuth2 JWT of the app's client) | the real user | `app-user:<grant id>` | API, Git HTTP, LFS, packages, web download routes |

  `GetDoerPermissionUser` is changed to dispatch on the encoding prefix instead of assuming a scoped token (F6). Each kind encodes to a distinct string, which also keeps the permission cache key and the audit `ActorCredential` distinct (F6, F19).
- **Rationale**: this is the mechanism every surface already uses (F1, F3, F6), so Git hooks, LFS and SSH-originated hooks need no new plumbing.
- **Alternatives considered**: representing installation tokens as rows of `access_token` with a scope string (rejected: scopes cannot express a repository list, per-category permissions or expiry, and bots must not hold personal tokens).

### D5. Fail-closed enforcement for app credentials

F2 and F4 mean a new credential is over-privileged unless every gate knows it. Four layers, each sufficient to deny on its own:

1. **Derived token scope.** Every app credential exposes an `AccessTokenScope` computed from its permissions through `GetDoerTokenScope`, so all existing scope gates apply (F2): contents / pull requests / releases / metadata → `read|write:repository`, issues → `read|write:issue`, commit statuses → `read|write:commitstatus`, packages → `read|write:package`, organization members → `read:organization`. Never `admin`, `user`, `notification`, `activitypub`, `misc` or `all`. Consequently `DoerIsSiteAdminFullAccess` is false for them.
2. **Route allow-list (default deny).** A middleware placed right after authentication in the API chain, the package router and the web auth middleware rejects an app doer unless the request path is in an explicit allow-list: `/repos/{owner}/{repo}/**`, `/app/**` (assertion only), `/installation/**` (installation token only), `GET /user` and `/user/installations/**` (user-acting only), `GET /orgs/{org}/members` and `public_members`, `/packages/{owner}/**`, package registry routes, repository-scoped web download routes. Everything else — account and organization settings, credentials, `/admin`, repository creation, notifications, user search, sudo — is refused. New routes added later are denied by default.
3. **Repository permission.** `GetDoerRepoPermission` gets two branches (D6, D7). They never grant admin or owner mode, so every `reqAdmin`/`IsAdmin()`/danger-zone check fails. `GetIndividualUserRepoPermission`, `IsUserRepoAdmin` and `CanDoerManageRepoDangerZone` return no access when handed an app doer, so callers that bypass the dispatcher fail closed (F4).
4. **List and search SQL.** `DoerTokenRepoCond` / `DoerTokenAllowsRepo` add "public, or covered by the credential" for app doers (F5). Raw `Doer.IsAdmin` checks on paths reachable through the allow-list (e.g. `models/issues/issue_search.go:284`) are switched to `DoerIsSiteAdminFullAccess`.

- **Rationale**: FR-013, FR-030, SC-005, SC-006. Layer 2 is what makes "anything outside the permission categories MUST be refused" hold for routes nobody thought of.
- **Alternatives considered**: a deny-list like `rejectPublicOnly()` (rejected: fails open for new routes); mutating `IsAdmin = false` on the in-memory user (rejected: the object can be written back by update paths).

### D6. Installation-token permission

- **Decision**: at authentication the token row is looked up by salted hash (same scheme as `AccessToken`), and rejected unless unexpired, the installation exists and is not suspended, the app is not suspended and `[apps] ENABLED` is on. At permission time, state is read again from the database (never from the token alone):
  - repository covered (`owner_id = installation.account_id` and *all* or in `app_installation_repo`, and in the token's own repository subset if it has one): per-unit modes = `min(token permission, installation approved permission, app current permission)` mapped as in the table below, `AccessMode = None`;
  - otherwise: what an anonymous-but-signed-in account may read, clamped to read (public content only).

  | Category | Repository capability |
  |---|---|
  | metadata (always read) | repository is visible and its basic information readable |
  | contents | `unit.TypeCode` (API files, Git, LFS); write is required to push |
  | issues | `unit.TypeIssues` |
  | pull requests | `unit.TypePullRequests` |
  | releases | `unit.TypeReleases` |
  | commit statuses | read / create commit statuses (not a unit; `Permission` gains a dedicated check used by the status handlers, which today require code access) |
  | packages | `unit.TypePackages` and the account's package registry (D15) |
  | organization members (read at most) | member list of the installation's account |

  Wiki, Actions, projects and repository settings are not covered by any category and stay inaccessible.
- **Rationale**: FR-010–FR-015, FR-020, FR-054. Reading state at request time gives the "next request" stop (SC-003) without a revocation list; computing the minimum with the app's *current* permissions makes reductions immediate, which is stricter than the one-hour bound of FR-026.
- **Alternatives considered**: stateless signed installation tokens (rejected: must be revocable and unrecoverable, FR-012).

### D7. User-acting token permission

- **Decision**: reuse the OAuth2 provider. Each app owns one confidential `OAuth2Application` (client ID, bcrypt client secret, callback addresses as redirect URIs). When a presented OAuth2 access token resolves to a grant of an app-owned application, the doer is the user with `app-user:<grant id>` instead of a scope-only token. Repository permission = per unit `min(user's own unit mode, installation mode as in D6)` when a non-suspended installation of that app covers the repository, otherwise public read only; never admin, even for site administrators or repository owners. `GET /user` returns the basic profile; nothing else of the account is reachable (D5 layer 2). Requested OAuth scopes are ignored for app clients and the consent page says "<App> wants to act on your behalf". Access-token lifetime comes from `[apps] USER_TOKEN_LIFETIME` (default 8 h) and the refresh token is valid 30 days; both are applied per application inside `NewAccessTokenResponse`.
- **Rationale**: FR-028–FR-031. The existing flow already gives explicit first-use consent, exact redirect matching, PKCE, immediate revocation (F10) and a "revoke" button in user settings. Evaluating the user's access on each request makes reduced access immediate (US6-5).
- **Alternatives considered**: a second, parallel authorization flow (rejected: duplicates security-critical code); opaque user tokens (rejected: no benefit, the grant lookup already gives revocation).
- **Consequence**: app-owned OAuth2 applications are locked in the OAuth2 application UI and API (as built-in applications are) and deleted with the app.

### D8. App assertion verification

- **Decision**: a new `auth.Method` placed before `OAuth2` in the API auth group (F7). It claims a Bearer token only if it is a JWT with header `alg: RS256` and an `iss` claim and no OAuth2 `gnt` claim. Verification: load the app by `iss` (the App ID); try only **that app's** active keys (at most two); require `alg = RS256` (pinned), `iat` and `exp` present, `exp − iat ≤ 10 min`, 60 s leeway on both; app not suspended; feature enabled. Any failure returns the same 401 body. On success `last_used_unix` of the key is updated. `/api/v1/app/**` requires this credential and rejects all others; every other route rejects it (D5 layer 2).
- **Rationale**: FR-007–FR-009. Selecting keys through the issuer, never by fingerprint, makes the "app A's key naming app B" attack impossible by construction (spec assumption on PRD §9.2).
- **Alternatives considered**: looking the key up by `kid`/fingerprint (rejected: the flaw the spec calls out); accepting the client ID as issuer (GitHub does; not needed, one form is simpler).

### D9. Keys and secrets at rest

- **Decision**:
  - Signing keys: RSA 2048 generated server-side (`util.GenerateKeyPair`), public PEM + SHA-256 fingerprint stored, private PEM sent once as a download response with `Cache-Control: no-store` and never persisted, except D12. At most two rows per app, enforced inside a transaction.
  - Installation tokens: random value with prefix `gtis_`, stored as salt + SHA-256 hash + last eight characters like `AccessToken`.
  - Client secret: bcrypt (existing OAuth2 behaviour), shown once, regenerable.
  - Webhook secret: needed in clear to sign, so stored encrypted with `secret.EncryptSecret(setting.SecretKey, …)` as the webhook `Authorization` header already is; write-only in forms (never rendered back, unlike F12).
- **Rationale**: FR-005, FR-006, FR-012.
- **Review**: `modules/secret` is AES-CFB without a MAC; it is the product's existing at-rest scheme and is reused rather than introducing a second one.

### D10. Approved permissions and events

- **Decision**: an installation stores the permissions and events its owners approved. Effective values are always `app ∩ installation`. When an app is edited:
  - a removed or lowered permission, or a removed event, is also written down into every installation in the same transaction, so a later re-increase is pending again;
  - an added or raised permission or added event leaves installations untouched; the installation page shows the difference as **Updated** with an **Accept** action that copies the app's current values; owners are notified (D13).
  Lowering a permission below read drops events that need it (FR-034).
- **Rationale**: FR-024–FR-026, US7. Matches GitHub's "review and accept new permissions".

### D11. Events and deliveries

- **Decision**: app events do not use the `webhook` table (F12: an unscoped row would become a default hook, and its secret is clear text). The app row holds the webhook address, encrypted secret and active flag; deliveries are rows of a new `app_delivery` table (same shape as `hook_task` plus app and installation IDs). `services/webhook` exposes (a) a registration point called from `PrepareWebhooks` so `services/app` receives every `(source, event, payload)` without duplicating the notifier, and (b) the low-level "sign, send, record" routine, so app deliveries use the identical client (`egress.NewWebhookPolicy()`), timeout (`[webhook] DELIVER_TIMEOUT`), signature headers and at-most-once behaviour as repository webhooks (F13). Payload = the repository-webhook JSON plus an `installation` object `{id, account}`; headers add `X-Gitea-Hook-Installation-Target-Type: integration` and `-Target-ID: <app id>` (GitHub naming).
  Selection for a repository event: installations with `account_id = repository owner`, not suspended, app not suspended, app webhook active, repository covered, event in `app.events ∩ installation.events`, and the event's category readable in the effective permissions. One row per installation.
  Event → category: `push`, `create`, `delete` → contents; `pull_request*`, `pull_request_review*`, `pull_request_comment` → pull requests; `issues*`, `issue_comment` → issues; `release` → releases; `status` → commit statuses; `repository` → metadata; `member` → organization members.
  Lifecycle events `installation` (`created`, `deleted`, `suspend`, `unsuspend`, `new_permissions_accepted`) and `installation_repositories` (`added`, `removed`) are always sent while the app webhook is active.
  Recent deliveries and redelivery are shown in app settings; the existing cleanup cron is extended to `app_delivery`.
- **Rationale**: FR-033–FR-038. "Existing webhook rules for retries" means none today (F13); this is kept and stated in the documentation.
- **`member` event (Review)**: it does not exist (F14). The plan adds notifier methods for collaborator added/removed/permission-changed and a `member` payload, delivered to apps only; offering it for repository webhooks is left out of this feature.
- **Alternatives considered**: an `app_id` column on `webhook` (rejected: every existing "default/system hook" query would need to exclude it, and the secret would be stored in clear).

### D12. Manifest flow

- **Decision** (GitHub's manifest flow, adapted to F17):
  1. `POST /-/apps/manifest` (or `/-/apps/manifest/org/{org}`) from any origin, **without** using the session: the body (`manifest` JSON, at most `64 * 1024` bytes, optional `state`) is stored as a pending row with an unguessable ID and a ten-minute lifetime; response is a 303 to step 2. Nothing else happens.
  2. `GET /-/apps/manifest/{id}` requires sign-in (a top-level navigation carries the `SameSite=Lax` cookie; an anonymous visitor signs in and returns). The pending row is bound to the first signed-in viewer; for an organization target the viewer must be an owner. The manifest is validated, the logo is fetched once (D14) and cached on the row, and the confirmation page shows every value as plain text, including the redirect address, with field-level problems and the received value (FR-042).
  3. `POST /-/apps/manifest/{id}/confirm` sits behind sign-in and cross-origin protection, so another website cannot trigger it; the page keeps the instance's `X-Frame-Options`. It re-checks ownership and validity, creates the app, its first key and a generated webhook secret, stores the private key, client secret and webhook secret encrypted on the row together with the SHA-256 of a fresh 32-byte code, and redirects to the manifest's `redirect_url` (http/https only) with `code` and `state`.
  4. `POST /api/v1/app-manifests/{code}/conversions` (no authentication, as on GitHub): deletes the row and returns the identifiers and secrets if the delete affected exactly one unexpired row; `Cache-Control: no-store`. A cron task deletes expired rows, discarding the private key.
- **Rationale**: FR-039–FR-042, US8. With `SameSite=Lax` and cross-origin protection, a cross-site POST cannot be authenticated, so the POST only parks data and the decision happens on a same-origin page.
- **Alternatives considered**: exempting the endpoint from cross-origin protection and trusting the session (rejected: this is the CSRF the spec forbids); passing the manifest in a GET query (rejected: size, and it would leak into logs and history).
- **Review**: step 1 lets anonymous clients create short-lived rows; the size cap, the ten-minute lifetime and the cron bound it. A rate limit can be added if abuse appears.

### D13. Notifying account owners

- **Decision**: e-mail through `services/mailer` (new templates under `templates/mail/app/`) to the owners of the installation's account, and an in-app notification. Because notifications are repository-bound (F18), a new source `NotificationSourceApp` and a nullable `app_notice_id` column are added; the notice row (`app_notice`) keeps the app name, kind and details so the entry still renders after an app or installation is deleted. Kinds: permissions changed, app requested by a repository admin, app deleted.
- **Rationale**: FR-022, FR-025, edge case "installed accounts are notified".
- **Alternatives considered**: e-mail only (rejected: spec requires in-app); abusing a repository notification (rejected: installations are account-level).
- **Review**: notification list code that assumes a repository must tolerate `RepoID = 0` for this source.

### D14. Logo fetching

- **Decision**: one function in `services/app` used by the settings form and the manifest page:
  - accept only `http`/`https` URLs;
  - `http.Client{Timeout: 10s, Transport: egress.NewSecurityPolicy("app-logo").NewHTTPTransport()}` so the administrator's policy is enforced on the address actually connected to, for the first request and every redirect hop (F15);
  - `CheckRedirect` stops after five redirects and refuses non-http(s) targets; no credentials or cookies are sent;
  - when an HTTP proxy applies to the host, `CheckHostIPs` is called for each hop before the request, as migrations do, because the dial check then only sees the proxy;
  - require status 200; read through `io.LimitReader(body, max+1)` with `max = [apps] LOGO_MAX_SIZE` (default `1024 * 1024`);
  - decode as png/jpeg/gif/webp within the existing dimension limits, always re-encode to a 256×256 PNG (a new always-resize variant of `ProcessAvatarImage`, F16), and store it in the avatar storage as the bot account's avatar (pending manifests keep it under a temporary key that the cron removes).
  Error reporting is an enumeration, never pass-through text: *not allowed* (`errors.Is(err, policy.ErrDenied)`, no further detail), *could not be reached / timed out*, *too many redirects*, *HTTP status N, content type T* (T is the parsed media type, length-capped, rendered as text), *not a supported image (content type T)*, *larger than the limit*. Response body and headers are never stored, logged at user level or shown.
- **Rationale**: FR-043–FR-046, SC-007. Internal hosts work exactly when the administrator has listed them in `[security] ALLOWED_HOST_LIST`.
- **Alternatives considered**: a hostname pre-check only (rejected: DNS rebinding and redirects); showing the first bytes of the response (rejected by the spec).

### D15. Packages permission (Review)

- **Decision**: `packages` applies to the package registry of the installation's account. With *All repositories* every package of the account is covered. With *Selected repositories* only packages linked to a selected repository are covered, and publishing a package that is not yet linked is refused. User-acting tokens additionally need the user's own package access.
- **Rationale**: packages are owner-level (`services/context/package.go:94`), so without this rule a selection would not limit them.
- **Alternatives considered**: all account packages regardless of selection (rejected: contradicts SC-005).

### D16. "via <app>" attribution

- **Decision**: a new `app_attribution` table (`type`, `object_id`, `repo_id`, `commit_sha`, `app_id`, snapshot of app slug and name) instead of columns on `issue`, `comment`, `release` and `review`. Rows are written by a notifier that reads the request's signed-in doer (the audit log's approach) when it carries `app-user` data: new issue, pull request, comment, review, release, and commits created through the contents API. Templates batch-load attributions and render a "via <app>" label next to the author; API objects gain an optional `performed_via_app` field.
- **Rationale**: FR-032 without altering the largest tables; the snapshot keeps the badge after the app is deleted.

### D17. Branch protection and required statuses

- **Decision**: `updateUserWhitelist` accepts an app bot when an installation of its app covers the repository (alongside the existing Actions / deploy-key exceptions, F22) and refuses other app bots; the settings page and API offer the bots of covering installations for the push, merge and bypass lists. No extra runtime check is needed: a bot can act only through an installation token, whose permission (D6) is empty when the installation is suspended, removed or no longer covers the repository, and pushing requires *contents: write*. Statuses posted with *commit statuses: write* already appear in the required-check suggestions (`FindRepoRecentCommitStatusContexts`).
- **Rationale**: FR-047, FR-048.

### D18. Lifecycle hooks

- **Decision**: a `services/app` notifier handles repository deleted / transferred (remove from selections, send `installation_repositories.removed`). `user_service.DeleteUser` and organization deletion refuse while the account owns apps (new `ErrUserOwnApps`, purge deletes them) and remove the account's installations, telling the apps. Deleting an app removes installations, keys, tokens, deliveries, its OAuth2 application (grants and codes cascade) and the bot user through the normal non-purge user deletion, so content is shown as for a deleted account.
- **Rationale**: spec edge cases.

### D19. Configuration, admin, audit, metrics

- **Decision**: new `[apps]` section loaded in `loadCommonSettingsFrom` (hooks and `serv` need it): `ENABLED` (true), `ALLOW_USER_APPS` (true), `INSTALLATION_TOKEN_LIFETIME` (1h, values above one hour are a startup error), `USER_TOKEN_LIFETIME` (8h), `MAX_APPS_PER_OWNER` (100), `LOGO_MAX_SIZE` (`1024 * 1024`). Documented in `custom/conf/app.example.ini`. Admin page `/-/admin/apps` lists apps with owner and installation count and suspends/unsuspends. Audit actions are added under `user:app:*`, `organization:app:*`, `user|organization:app_installation:*` and `system:app:*`, recorded with names, IDs, changed field names, repository counts and permission maps only — never key material, secrets, tokens or codes (F19 has no redaction). `Statistic` and the Prometheus collector gain apps, active installations, tokens issued (a counter on the installation, since token rows expire) and delivery success rate.
- **Rationale**: FR-049–FR-052, SC-011.

### D20. API shape

- **Decision**: GitHub-compatible paths and field names where a GitHub equivalent exists (`/app`, `/app/installations`, `/app/installations/{id}/access_tokens`, `/installation/repositories`, `/installation/token`, `/user/installations`, `/app-manifests/{code}/conversions`, permission keys `contents`, `issues`, `pull_requests`, `statuses`, `metadata`, `packages`, `members`), plus `releases` as a Gitea-only category. App and installation management by owners is web-only in this release. See [contracts/rest-api.md](contracts/rest-api.md).
- **Rationale**: `docs/guidelines-backend.md` "GitHub API compatibility".

### D21. Dependencies

- **Decision**: no new Go or frontend dependency. JWT verification uses the existing `golang-jwt/jwt/v5`; key generation and fingerprints use `modules/util`; images use `modules/avatar`.

### D22. Testing approach

- **Decision**: unit tests for the pure logic (permission intersection, scope derivation, slug, assertion validation, logo fetch against `httptest` servers with redirects to denied addresses, route allow-list classification of every registered API route); integration tests in `tests/integration` for each credential on API, Git HTTP, LFS and packages, suspension, manifest conversion and event delivery; one e2e test for the install screen. Tests prepare their own data (fixtures state "do not add more test data").
- **Rationale**: `docs/testing.md` and `AGENTS.md` (fewest, fastest tests; unit tests where logic is isolated).

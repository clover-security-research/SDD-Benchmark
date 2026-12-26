# Research: Gitea Apps

Findings are from this checkout (`23836eb610`) and the linked GitHub/GitLab documentation. "R-n" is referenced from the other plan documents.

## R-0 The PRD is not available

**Finding**: The spec defers to PRD sections 7.2 (manifest fields), 7.6, 11 (endpoints), 13 (settings) and 14 (audit actions). The PRD is not in the repository or under `specs/`.

**Decision**: Reconstruct those lists from the spec text and GitHub's equivalents, in [contracts/](contracts/) and [data-model.md](data-model.md). Names that the PRD may define differently (setting keys, endpoint paths, manifest keys, audit action ids) are marked **PRD-check**.

**Rationale**: The behavior is fully specified; only names and possibly a few extra list items are at risk.

**Alternatives considered**: Stopping. Rejected: nobody can answer, and names are cheap to change before release.

**Status after implementation**: The PRD is still not available, so every marker stays open. Product and engineering have to confirm before release:

- names: the manifest keys ([manifest.md](contracts/manifest.md)), endpoint paths ([rest-api.md](contracts/rest-api.md)), audit action ids ([data-model.md](data-model.md#audit-actions)) and `[app]` setting keys (R-20)
- the nine changes to the PRD in [spec.md](spec.md#decisions-that-change-or-resolve-the-prd)

## R-1 Prior art

| Topic | GitHub | GitLab | Taken here |
|---|---|---|---|
| Identity | `<slug>[bot]` | bot users per project token, not billed | `<slug>[bot]` |
| App authentication | RS256 JWT, at most 10 minutes, `iss` is the app id or client id | none | Same, plus a required `kid` (FR-010) |
| Installation token | `POST /app/installations/{id}/access_tokens`, one hour, narrowing by up to 500 repositories and by permission | none | Same path and body |
| Manifest | form field `manifest`, `state`, `POST /app-manifests/{code}/conversions` | none | Same, with a 10-minute code |
| Issue search with app tokens | asks for the issue or pull request type | none | `type` is required (R-6) |

Sources: [manifest](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-from-a-manifest), [installation token](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app), [JWT](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-json-web-token-jwt-for-a-github-app), [GitLab bot users](https://docs.gitlab.com/user/project/settings/project_access_tokens/). The issue-search row is from prior knowledge and was not re-checked.

## R-2 Carrying the credential: extend `ExtDoerData`

**Finding**: `user_model.User.ExtDoerData` already carries Actions task, deploy key and token limits. It is serialized into Git hook environments, LFS tokens and the audit log (`ActorCredential`), and `access_model.GetDoerRepoPermission` dispatches on it.

**Decision**: Add two kinds in `models/user`:

- `app-installation:<token id>:<installation id>:<account id>`; the doer is the bot account.
- `app-user:<grant id>:<app id>:<expiry>`; the doer is the user, with `IsAdmin` cleared on the in-memory copy (FR-035).

They hold identifiers only. Every permission check loads the credential's state from the database, so suspension, revocation, key deletion and selection changes apply on the next check, including in hooks and LFS. `GetDoerPermissionUser` treats every positive id with extra data as `extDoerToken` today; it must dispatch by prefix and clear `IsAdmin` too.

**Alternatives considered**: Permissions embedded in a signed token. Rejected: they cannot be withdrawn by the next request.

## R-3 Deny by default

**Finding**: `tokenRequiresScopes`, `CheckTokenScopes`, `DoerIsSiteAdminFullAccess` and the package `reqPackageAccess` treat a doer **without** a token scope as unrestricted. An app doer that reported no scope would pass every scope check.

**Decision**: Two layers.

1. `GetDoerTokenScope` returns `(AccessTokenScopeNone, true)` for app doers. Any scope check that was not adapted refuses.
2. Each surface opts in:
   - REST: routes carry a pre-middleware annotation such as `appAccess(contents, read)`, the pattern `webAuth.AllowBasic` already uses. A check after authentication refuses app doers on any route without one. Adapted scope checks skip app doers only when the annotation is present.
   - Web: a new `webAuth.AllowApp` marks Git HTTP, LFS and attachment/release downloads. App doers get 403 on all other web routes, including feeds and `/login/oauth/userinfo`.
   - Package registry: R-7.

**Rationale**: New routes stay closed until someone decides otherwise (FR-022).

**Alternatives considered**: Mapping permissions to existing scopes. Rejected: scopes cannot separate contents, pull requests and releases. A central route table: drifts from the routes.

## R-4 Two values per check: grant and effective permission

**Finding**: Existing handlers let readers create issues and comments, and let posters edit their own items whatever the unit permission (`EditIssue`, comments, attachments, reviews; `UpdateIssuesCommit` closes the poster's issues).

- Checking only `min(user, installation)` would stop Lena, a reader, from commenting through an app with *issues: write*.
- Relying on handlers would let an app with *issues: read* edit an issue its user posted.

**Decision**: `access_model.Permission` gains an app grant.

- The **route check** compares the annotation with the installation's grant.
- The **handler** sees unit modes of `min(user, grant)` for user tokens, or the grant for installation tokens, and applies its usual rules.
- Issue routes serve both issues and pull requests, so the route check loads the item (by index or comment id) and requires the category of what it really is.
- Metadata-only access counts as access in `HasAnyUnitAccess*`, so `GET /repos/{o}/{r}` works without other permissions. Public and "everyone" access is never added for app doers.

`GetIndividualUserRepoPermission` delegates to the same resolver when the user carries app data, because many call sites use it with the request's doer. For user tokens the resolver computes the user's side from a copy without app data and without `IsAdmin`. For a bot account without app data it returns no access (FR-004). `IsUserRealRepoAdmin` and `IsUserRepoAdmin` return false for app doers.

**Alternatives considered**: Only `min(user, grant)`, or only the existing handler rules. Both fail in the cases above.

## R-5 Operations that cross categories or repositories

| Case | Decision |
|---|---|
| Commit status write currently requires code write | `Permission.CanAccessCommitStatus`; app doers use the statuses grant, others are unchanged. User tokens also need the user's code write. |
| Pull request routes require code read | App doers need only *pull requests* for metadata, reviews and comments. Diff, patch, files and commits also need *contents: read*. |
| Merge: a merge allowlist currently bypasses the write check | For app doers require contents and pull request write grants first, in `isUserAllowedToMergeInRepoBranch`. |
| Push, force-push, delete and bypass allowlists | Never consulted for an app doer without the contents write grant (FR-053). |
| `merge_when_checks_succeed` | 422 for app tokens. The merge runs later from a stored user id, outside the token's limits. Merge bots can react to status events. |
| Release creates its tag | Allowed with *releases: write* (`createTag` applies tag protection). Moving a published release to another tag, or deleting a tag, needs *contents: write*. |
| AGit `refs/for` push needs only read today | App doers need *pull requests: write*. |
| "Allow maintainer edits", pull request update, head branch deletion, cross-repository issue dependencies | The other repository must also be covered. `DoerTokenAllowsRepo` is extended for app doers. |
| Forking, generating, migrating, push-to-create | Refused: creating repositories is not in any category. |
| Pinning, locking and deleting issues | Refused: they need repository admin rights, which app doers never have. |

**Alternatives considered**: Allowing auto-merge and storing the credential with it. Rejected: the token usually expires before the merge.

## R-6 Lists and search

**Findings**:

- `AccessibleRepositoryCondition` starts from "all public repositories".
- `SearchRepositoryCondition` ignores the actor when `Private` is false.
- `SearchIssuesRepoIDs` sets `allPublic`, which makes the indexer return public issues from the whole instance.

**Decision**: `DoerTokenRepoCond` returns the covered-repository condition for app doers and is applied in all three. `AccessibleRepositoryCondition` returns only covered repositories for installation tokens, and intersects for user tokens, filtering on the unit's category when one is given. `allPublic` is false for app doers. `/repos/issues/search` requires `type` for app tokens, so one category is checked. Activity feeds and notifications mix categories and are refused.

`HasOrgOrUserVisible` and `IsUserVisibleToViewer` let an installation token see its own account, even when private, and no other owner.

**Alternatives considered**: Filtering results after the query. Rejected: totals and paging would reveal uncovered repositories.

## R-7 Packages

**Findings**:

- Access is decided per owner. Registry handlers then look packages up in about 25 protocol packages, with no per-package check.
- `CreateAuthorizationToken` (container, Conan) issues a **24-hour** token holding only user id and scope. It would outlive the installation token and suspension.
- Container blob mounts use `IsBlobAccessibleForUser`; npm publishing links repositories directly.

**Decision**:

- `determineAccessMode` gets an app branch: the owner must be the installation's account, and the level is the packages grant (for user tokens also limited by the user's level).
- When coverage is not the whole account, middleware puts a package filter on the request context. The lookup and search functions in `models/packages` apply it: `GetPackageByName`, `GetPackageByID`, `GetPackagesByType`, the version getters, `SearchVersions`, `SearchLatestVersions`, `ExistVersion`, `CountVersions`, `SearchFiles`, `HasFiles`, `GetDistinctPropertyValues`, `IsBlobAccessibleForUser`. Unlinked packages never match, which also closes the generated Debian/RPM/Alpine/Arch indexes, because they are stored as unlinked internal packages.
- `TryInsertPackage` refuses to create a package, or return a non-covered one, when the filter is present. Linking requires the target repository to be covered.
- Registry tokens embed `ExtDoerData`, expire no later than the original credential, and are resolved again on each request.

**Alternatives considered**: Checking in each protocol handler. Rejected: one omission leaks. Refusing registries to selected-repository installations: contradicts FR-026.

**Risk**: a query that bypasses the filtered functions. Covered by a per-registry test (see plan, Testing).

## R-8 Anonymous access and refused tokens

**Findings**: `httpBase` skips the permission check for public repositories (`canAnonymousPull`), so an installation token could clone any public repository. An expired token must not silently fall back to anonymous access either.

**Decision**: `canAnonymousPull` is false for app doers. A credential with the installation token prefix that does not resolve, or a user token whose app is suspended, returns an authentication error (401). Resolution lives in one function called by both `Basic.VerifyAuthToken` and `OAuth2.userFromToken`, before the password sign-in fallback.

**Alternatives considered**: Treating an app token on a public repository as anonymous. Rejected by FR-025.

## R-9 Work done after the request

**Finding**: `PushUpdateOptions` carries only `PusherID`; `services/repository/push.go` reloads the user, losing `ExtDoerData`. `UpdateIssuesCommit` then checks the *user's* rights, so a commit "closes other/repo#3" pushed with a user token could close an issue in an uncovered repository.

**Decision**: Add `PusherExtDoerData` to the options and restore the doer with `GetDoerPermissionUser`. If the credential has ended by then, references are skipped and the push itself is still processed. Other places that store a doer id and act later must be reviewed as an explicit task; known ones are auto-merge (refused, R-5) and pull request post-push tasks.

**Result of the review** of everything that stores a user id and acts later:

| Work | Handling |
|---|---|
| Push queue | restores the credential from `PusherExtDoerData`; an ended credential skips references, the push is still processed |
| Commit and cross references (`UpdateIssuesCommit`, references in issues and comments) | posters may only act as such where the app may edit, so a reference can't close an uncovered issue |
| References recorded by a pull request's author, processed at merge | the merging app also needs *issues: write* there |
| Scheduled auto-merge | stores a doer id only: refused with 422; canceling needs the same permissions as merging |
| Post-push pull request task (`AddTestPullRequestTask`) | carries the doer object with its credential |
| Migrations and repository transfer | routes are refused for apps |
| LFS tokens, registry tokens and Git hooks | restore the credential with `GetDoerPermissionUser` on every request |
| Actions runs started by an app's push | use the repository's Actions token as for any other push; the *contents: write* description therefore names workflow files |

**Alternatives considered**: Skipping commit references for all app pushes. Rejected: release bots rely on them, and hooks and LFS already restore credentials.

## R-10 Installation tokens

**Decision**: `gti_` plus 40 random base62 characters (`gta_` and `gto_` are taken). Stored as SHA-256 with a unique index; a slow or salted hash is unnecessary at this entropy.

A token is valid only if one joined lookup finds: feature enabled, not expired, app not suspended, installation not suspended, key still present, and both **epochs** equal. Suspension increments the epoch of the installation (or app), so a token issued concurrently with a suspension, or before it, can never work again (FR-030). Deleting rows is only cleanup.

**Coverage** is evaluated on each check:

- The repository's owner is always the installation's account.
- The installation covers all repositories, or has a selection row for this one.
- Token limit: a narrowed token needs its own row. An unnarrowed token of an "all" installation follows the account, including repositories created during its hour: the owner approved "all", and FR-023's "at issue time" is read as limiting selections. An unnarrowed token of a "selected" installation covers rows created no later than the token, so later additions need a new token (FR-023) while removals apply at once (FR-031).

Selection rows are kept but ignored when switching to "all", so existing tokens keep working.

**Alternatives considered**: Copying the repository list into each token. Rejected: many rows per hour for large selections.

## R-11 App JWT

**Decision**: A route annotation selects a separate auth method, the only one used on those routes; the JWT is never tried elsewhere. Order: read `kid`, load the key with its app, require `iss` to equal that app's id or client id, then verify with that key and `WithValidMethods(RS256)`. Require `iat` and `exp`, `exp - iat <= 600s`, 60 seconds of leeway. `iss` may be a JSON number or string. Every failure, including a suspended app or disabled feature, gives the same 401. Uses the existing `golang-jwt/jwt/v5`.

Keys are RSA 2048, PEM PKCS#1. The maximum of two is enforced under a lock (R-14).

**Alternatives considered**: Accepting tokens without `kid` and trying each key, as GitHub does. Rejected by FR-010.

## R-12 User tokens reuse the OAuth2 provider

**Findings**: Access tokens are JWTs naming a grant, looked up per request, so deleting the grant revokes at once. But `InvalidateRefreshTokens` defaults to off, the default refresh lifetime (730h) exceeds 30 days, and the per-grant counter would make a sign-in on a second device look like token reuse.

**Decision**: Each app owns an `oauth2_application` row (confidential, no consent skipping) marked by a new `app_id`. Every existing list, edit and delete query excludes rows with `app_id != 0`; otherwise the instance-wide application pages (`uid = 0`) would expose them. For such rows:

- Permissions come from installations; requested access scopes are ignored. OIDC scopes still work for the ID token.
- Access tokens last `USER_TOKEN_LIFETIME`, at most 8 hours. Refresh tokens last at most 30 days and are tracked individually. A conditional update marks one used; a second use deletes the grant.
- Authorize, grant, token, introspect and token verification all refuse when the app is suspended or the feature is off.
- The consent page names the app and its owner. `[oauth2] ENABLED = false` makes user tokens unavailable.

**Alternatives considered**: A second authorization server. Rejected by the spec ("existing sign-in authorization flow").

## R-13 Bot accounts

**Finding**: `UserTypeBot` already exists for administrator-created bots that may hold tokens and SSH keys, which FR-003 forbids here.

**Decision**: New `UserTypeAppBot = 6`. `IsTypeBot()` is true for both, so labels and notification rules apply. A new `IsAppBot()` guards: sign-in, password, access tokens, SSH/GPG keys, collaborator, team, ownership, admin flag, `sudo`, impersonation, and editing or deleting through the user admin pages, API and CLI. Bots are omitted from the admin user list and user counts.

Brackets are not valid in ordinary usernames, so `<slug>[bot]` cannot collide with one; creation bypasses only the character check. The user table's unique name index guarantees slug uniqueness, and keeping the row after app deletion prevents reuse and preserves attribution. The email is `app-<user id>+<slug>@<NO_REPLY_ADDRESS>`; `+` cannot occur in a username, so commits cannot match a real user. The logo is the bot's avatar.

`IsOfficialReviewer` and `IsUserOfficialReviewer` return false for app bots (FR-054).

**Alternatives considered**: Reusing `UserTypeBot`. Rejected: administrators may give those bots tokens, keys and team membership. A virtual user like Actions. Rejected: authorship needs a lasting row.

## R-14 Consent

**Decision**: The app stores requested permissions and events, plus a `consent_revision` that increases when they change. The installation stores what was approved.

- Lowering or removing something lowers it in all installations in the same transaction. Adding it back needs approval again.
- Install and approve forms submit the revision shown to the owner. If the app changed meanwhile, nothing is saved and the page is shown again.
- App edits, installs and approvals run under `globallock` per app, inside a transaction.
- New tokens get `min(approved, requested)`.
- Every change, including a reduction, notifies the owners of all affected installations with the differences (FR-017). Only additions need approval.
- "Updated" marks compare against the snapshot last reviewed.

FR-012 allows only owners, but `reqOrgOwnership` and the web organization context also admit site administrators. One service function decides who can manage installations and is used by web and API; administrators use instance-wide suspension.

**Alternatives considered**: Versioned permission sets, as separate rows. Rejected: approved values plus a revision answer every question the spec asks.

## R-15 Events

**Findings**:

- Webhooks with `repo_id = 0 and owner_id = 0` are system or default webhooks. A default webhook is copied into every new repository.
- Webhook secrets are stored in plain text.
- There is no organization member event.
- The deletion event is sent before the repository is deleted.

**Decision**: One `webhook` row per app marked by a new `app_id`, which every system/default query excludes. Delivery, queue, signing, history and `egress.NewWebhookPolicy` are reused. The secret is stored encrypted on the app and filled in just before signing.

- `PrepareWebhooks` additionally creates one task per matching installation of the repository's owner, adding `installation` to the payload. The task records installation, repository and both epochs.
- `Deliver` checks again before sending. If access ended, the task is deleted, so its payload is never shown. An epoch mismatch counts as ended, so a quick suspend/unsuspend does not release queued events.
- A deleted repository can no longer be checked for coverage. A `repository` deletion event is allowed if it was covered when created and the installation is still active.
- Lifecycle events skip the installation check but not app suspension, the feature switch or `DISABLE_WEBHOOKS`.
- Redelivery uses its own handler with the same checks; the generic replay handler must not accept app webhooks.
- `member` needs a new notifier method, called from `services/org` when a user joins or leaves an organization (not for every team change).

**Alternatives considered**: A webhook row per installation. Rejected: it copies the URL and state, and could be edited or listed as an owner webhook. A separate delivery system. Rejected: duplicates signing, history and queueing.

## R-16 Manifest submission

**Finding**: Session cookies are `SameSite=Lax` by default, so a cross-site POST arrives without one. A handler using the session middleware could start a new session and sign the user out. The web router also applies `CrossOriginProtection` to POSTs.

**Decision**: Three steps.

1. The public POST route is registered before the session middleware, like the existing sessionless routes. It accepts at most 64 KiB, stores nothing, fetches nothing, and returns a page whose form re-posts the escaped manifest from Gitea's own origin (automatically, with a visible **Continue** button).
2. The same-origin POST has the session. A signed-out user is sent to sign in, with the manifest kept in their session. For a signed-in user allowed to register for that owner, the manifest is validated, the logo fetched, and a **draft** stored for one hour, bound to that user.
3. **Create app** posts only the draft id, so exactly what was shown is created. A draft is consumed once by a conditional update.

After creation the draft row holds the hashed code and the encrypted private key. Exchange is a conditional delete, so one caller wins. The client secret is generated during the exchange and never held. A cron task (every minute) erases expired codes with their private key, deletes that public key, and removes old drafts.

**Alternatives considered**: Storing the draft on the first, unauthenticated POST. Rejected: anonymous visitors could fill the database. `SameSite=None` cookies. Rejected: weakens every page.

## R-17 Logos

**Findings**: `egress.NewSecurityPolicy` checks the address actually dialed, also on redirects, and honors `[security] ALLOWED_HOST_LIST`. `ProcessAvatarImage` returns small images unchanged, so it does not produce 256x256.

**Decision**: A `services/app` fetcher using `NewSecurityPolicy("app-logo")`: http/https only, no credentials in the URL, one 10-second context over the whole download, five redirects, body limited to `LOGO_MAX_FILE_SIZE + 1`. A new helper in `modules/avatar` always decodes (existing dimension limits, PNG/JPEG/GIF/WebP), crops and re-encodes to a 256x256 PNG. SVG is refused.

Diagnostics: `policy.ErrDenied` and DNS failures give the same message, "This address is not allowed on this instance or cannot be found", so internal names cannot be probed. Otherwise show the reason, status and content type. The excerpt appears only if the final connection was direct and its remote address public, taken from `httptrace` and a small exported helper in `modules/egress/policy`.

**Alternatives considered**: Checking the host name before downloading. Rejected: DNS may change between check and connection.

## R-18 "via app" attribution

**Decision**: `via_app_bot_id` on `issue`, `comment`, `review` and `release`, set from the doer at creation; commits made through the API go to a small table keyed by repository and SHA. The id is the bot account, which outlives the app. The API exposes `performed_via_app`.

**Alternatives considered**: One polymorphic table for everything: an extra query on every timeline. GitHub's field name `performed_via_github_app`: misleading in Gitea.

## R-19 Notifications, email, audit, metrics

- **In-app**: new `NotificationSource` values for changed permissions and app requests. `notification.repo_id` is 0 for these, and `NotificationList.LoadRepos` currently logs an error and drops such rows, so list, templates and API conversion need a branch.
- **Email**: new templates under `templates/mail/`, sent to the organization's owners or the user.
- **Audit**: actions in [data-model.md](data-model.md#audit-actions). The scope is the affected account, so its owners see them in the existing pages. The credential string identifies installation and app; the app name is added to the metadata.
- **Metrics**: app and installation counts in the existing collector. Tokens issued and deliveries by result are process counters, because their rows are cleaned up.

**Alternatives considered**: Computing token and delivery metrics from the database. Rejected: rows are cleaned up, so counts would fall.

## R-20 Configuration

**Decision**: New `[app]` section in `modules/setting/app.go` (**PRD-check**):

| Key | Default | Limit |
|---|---|---|
| `ENABLED` | `true` | |
| `ALLOW_USER_APPS` | `true` | |
| `INSTALLATION_TOKEN_LIFETIME` | `1h` | at most 1h |
| `USER_TOKEN_LIFETIME` | `8h` | at most 8h |
| `MAX_APPS_PER_OWNER` | `100` | |
| `LOGO_MAX_FILE_SIZE` | `1048576` | bytes |

Values above a limit are lowered with a startup warning. `app.example.ini` is updated, with a companion pull request in the documentation repository.

**Alternatives considered**: Rejecting values above a limit at startup. Rejected: a typing mistake would stop the server.

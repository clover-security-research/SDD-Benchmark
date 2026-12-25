# Research: Gitea Apps

Decisions behind [plan.md](plan.md). Paths refer to the current checkout. "PRD" sections are known only through [spec.md](spec.md); the PRD itself is not in the repository.

## R1. Carrying the app credential through the code

**Decision**: Add two `ExtDoerData` kinds in `models/user/user_extdata.go`:

| Kind | Doer | Encoded form |
|---|---|---|
| Installation token | the app's bot user | `app-installation:<app>:<installation>:<token>:<expiry>` |
| User-to-server token | the consenting user | `app-user:<app>:<grant>:<expiry>` |

A third, permission-less kind `app-assertion:<app>` marks requests authenticated by an app assertion. Only IDs are carried; access is loaded from the database when evaluated.

**Rationale**: This is how Actions tasks and deploy keys already work. The string already reaches Git hooks, LFS tokens, permission cache keys and `audit_event.actor_credential`. IDs without permissions mean revocation applies at the next evaluation. App and installation IDs are included because token rows are deleted after expiry and audit records must stay traceable (FR-067).

**Consequences**:

- `GetDoerPermissionUser` treats every positive user ID with ext data as a personal token. It must dispatch on the prefix, and reject unknown prefixes.
- `GetDoerTokenScope` returns `false` for these doers, which several callers read as "not a token, unrestricted". Every caller needs an explicit app branch: `tokenRequiresScopes` (`routers/api/v1/api.go`), `reqPackageAccess` (`routers/api/packages/api.go`), `CheckTokenScopes` (`services/context/permission.go`), `goget.go`, `githttp.go`, `release.go`, `oauth2_provider.go`, `applications.go`, `user/app.go`.
- For user-to-server doers `IsAdmin` is cleared on the in-memory user, both at authentication and in `GetDoerPermissionUser`. That object must never be saved with the `is_admin` column.

**Alternatives considered**: Reusing `AccessTokenScope`: too coarse, it cannot separate contents, pull requests and releases. A new request-context value: lost in Git hooks and LFS.

## R2. Repository permission

**Decision**: One evaluator in `models/perm/access`, called at the top of both `GetDoerRepoPermission` and `GetIndividualUserRepoPermission`:

- **Installation token**: `AccessMode` is `read` on covered repositories and every repository unit has an explicit mode, `none` where not granted. Not covered: no access. Anonymous and everyone modes are not applied.
- **User-to-server token**: compute the user's own permission, then take the lower mode per unit; cap `AccessMode` at `read` and drop team and collaborator information.

Units map to categories as in [contracts/permissions.md](contracts/permissions.md). Units with no category (wiki, projects, Actions, external trackers) are always `none`.

**Rationale**: `UnitAccessMode` falls back to `AccessMode` for units missing from the map and lets admin or owner override the map, so both must be controlled. Handling it in `GetIndividualUserRepoPermission` too matters because some handlers call it with the request doer (e.g. `issue_tracked_time.go`), and the public-only token check already sits there.

`DoerTokenAllowsRepo` and `DoerTokenRepoCond` (`models/repo/repo_list.go`) also get app branches. `services/pull/update.go` relies on the former because allowlists and maintainer edits skip the repository permission.

**Import direction**: `models/app` must not import `models/repo` or `models/perm/access`; coverage functions take repository and owner IDs. Then `models/repo` and `models/perm/access` can import it.

**Account visibility**: Private and limited accounts are hidden from non-members, and a bot is never a member. `HasOrgOrUserVisible` must treat an installation's own account as visible to its token, or packages and organization members of private organizations would return 404. A user-to-server token keeps the user's own visibility.

**Performance**: Token, installation, app and owner state are loaded once per request with `cache.GetWithContextCache` and a new `cachegroup` key. Nothing is cached between requests.

**Alternative considered**: Giving bots team membership or collaborator rows: standing access independent of the token, against FR-005.

## R3. Which API operations an app token may use

**Decision**: Default deny. A table in `routers/api/v1/app_policy.go` maps method and route pattern to a category and level. A middleware registered with `AfterRouting`, after authentication, refuses app doers on routes that are not listed. Repository routes are checked again in `repoAssignment` once the repository, and so the relevant installation, is known.

**Rationale**: Existing guards do not protect enough:

- Many handlers allow an issue's or comment's author to edit it without write permission, so an *issues: read* token could write.
- Guards such as `reqToken` accept any signed-in doer, exposing account endpoints.
- A route added later is refused until someone classifies it. Annotating route groups would instead admit new routes silently.

Middleware added by `AfterRouting` runs with the full chi route pattern, which `routers/common/blockexpensive.go` already relies on.

**Details**:

- `/issues/{index}` and comment routes serve issues and pull requests, so the required category is chosen from the target's type.
- `/pulls` and the commit-status routes also require read or write on *code* today. For app doers this becomes: the category's level on the installation and, for user tokens, the user's own code permission. Otherwise *statuses: write* would also need *contents: write*, violating FR-061.
- User-to-server tokens still pass the ordinary guards. A user who may comment with read access can do so through an app with *issues: write*.
- Site-wide search, notifications, wiki, projects, Actions, forks, topics and all settings are not listed.
- `HEAD` is evaluated as `GET`, matching the router.

## R4. Web routes that accept tokens

**Decision**: Default deny here as well. A new `webAuth.AllowAppToken` marker is added to: Git over HTTP, LFS, raw, media, archive, attachment and release downloads, and `/login/oauth/userinfo`. `AuthMiddleware` refuses app doers elsewhere.

**Rationale**: `AllowBasic` and `AllowOAuth2` also cover the repository home page and feeds, which map to no category. `userinfo` currently returns email and groups; FR-039 permits only basic public identity.

## R5. Git, hooks and derived credentials

| Path | Finding | Decision |
|---|---|---|
| Push | Hooks reload the doer from `EnvPusherExtDoerData` | Works once R1 is in place; suspension during a push is caught by pre-receive |
| `refs/for/*` | HTTP requires only *read*; pre-receive requires only *read* on pull requests | Require *pull requests: write* for app doers in `assertCanCreatePullRequest` |
| Push-to-create | An app acting for a user could create repositories | Refuse for app doers |
| Wiki Git | No category | Refused through the unit map |
| LFS | HTTP LFS reuses the caller's credential; LFS JWTs are issued only over SSH, out of scope | `GetDoerPermissionUser` still checks app expiry |
| Container and Conan JWT | Valid 24 hours; keeps only user ID and scope, so it would drop the app restriction | Store the ext data string; expire no later than the source token |
| Auto-merge | Stores only the doer's ID and later acts with that user's **full** permission | Refuse `merge_when_checks_succeed` for app doers in 1.29 |

Installation tokens are accepted as a bearer token and as a Basic password or username, through a verifier shared by `auth.OAuth2` and `Basic.VerifyAuthToken`, which NuGet also uses. A value with the app prefix that fails verification is refused outright, never tried as a password.

**Alternative considered for auto-merge**: store the installation on the scheduled merge and evaluate it live. Deferred: it needs a non-token credential kind and nothing in the spec requires it.

## R6. Packages and repository selection

**Decision**: `packageAssignment` puts a repository restriction into the request context for app doers. Lookups in `models/packages` (package and version by name, version and file search, container blobs, `IsBlobAccessibleForUser`, `GetRepositories`, `TryInsertPackage`) apply it. Code that rebuilds a registry's internal index opts out explicitly.

**Rationale**: Roughly 200 model calls in more than 20 registries reach packages by owner and name. Filtering in each handler would leave gaps. Only lookups needing a package are filtered; the owner-level access mode is computed in `determineAccessMode`.

**Consequences for installations with selected repositories**:

- A new package has no repository link, so creating one is refused. The first version must be published and linked by someone else, or the installation must cover all repositories.
- Alpine, Arch, Debian and RPM indexes list every package of the owner and belong to an unlinked internal package, so reading them is refused.

Both follow from FR-023 and must be documented.

## R7. Installation tokens and immediate stop

**Decision**: `gta_` prefix plus 43 random alphanumerics, stored as SHA-256 with a unique index, like deploy tokens (`models/deploykey/deploykey_token.go`). Do not use `TokenCache`. Each installation has a `token_generation`; a token records the value at issue and is valid only while they are equal. Suspending an installation or an app increments it.

**Rationale**: A generation is race-free. If a token is being issued while the owner suspends, its older generation makes it invalid, without locks. It also ensures tokens stay invalid after unsuspending (FR-033). Deleting rows alone does neither.

**Scope of a token** (FR-028):

- *All repositories*: all of the account's repositories, intersected with the current selection.
- *Selected*: installation-repository rows with an ID up to the highest at issue. Later additions, and repositories removed then added again, get higher IDs and are excluded.
- *Narrowed*: explicit repository IDs, at most 500 as on GitHub.

Rows are kept when an installation switches to *All repositories*, so older tokens keep their set.

**Alternatives considered**: JWTs: need a database check anyway for revocation. Copying repository IDs into each token: large for big selections.

## R8. App assertions

**Decision**: Read `iss` (App ID or client ID) without trusting it, load that app's active keys, and accept only if one verifies the RS256 signature. The app is the owner of the verifying key. Any failure returns the same 401.

**Rationale**: Verifying only with the named app's own keys binds key and app (D-1), and works with GitHub client libraries, which send no `kid`. `golang-jwt/jwt/v5` is already a dependency.

**Time checks**: `iat` and `exp` required; `iat` at most 60 s ahead; `exp` no more than 60 s past; `exp` at most 10 min + 60 s ahead; `exp - iat` at most 11 min. GitHub clients commonly backdate `iat` by 60 s, so an exact 10-minute span would reject them.

**Routing**: App routes use a pre-middleware marker, as `routers/web/web.go` does, so `apiAuth` runs only the assertion method there and never elsewhere. The conversion route is marked anonymous so it also works with `REQUIRE_SIGNIN_VIEW`.

## R9. Bot accounts

**Decision**: A `user` row of type `UserTypeBot` named `<slug>[bot]`, created by a dedicated function that skips the ordinary username rule but keeps uniqueness. `IsAppBot()` is type bot plus the `[bot]` suffix, which ordinary names cannot have (`modules/validation/helpers.go`).

**Rationale**: Gitea already has administrator-managed bot accounts that may hold tokens and join teams, so the type alone does not identify app bots. `CountUsers` counts only individuals, so no seat is used.

**Refused for app bots**: sign-in, password, tokens, SSH and GPG keys, email changes, rename, type change, impersonation, separate deletion, team membership, collaboration, and app ownership. Checks belong in the services (`services/user`, `services/org`, `services/repository`, `models/auth`) so web, API and CLI share them.

**After app deletion**: the bot row stays, deactivated and labelled as deleted. This keeps attribution and reserves the name. GitLab instead moves contributions to a ghost user, which would lose attribution.

## R10. Acting for a user

**Decision**: Give each app a confidential `oauth2_application` row with a new `app_id` column, reusing consent, PKCE, codes and redirect checks. Exclude rows with `app_id != 0` from all OAuth2 application listing and editing. Add `app_user_session`, with an ID carried in the JWT, holding the refresh counter.

**Rationale**: Grants are unique per user and application and hold one counter. If a user signed in from a second browser, the counter would advance and the first browser's next refresh would look like reuse, revoking everything under FR-041. One counter per session prevents that. Reuse within a session revokes the grant. The counter is advanced with a conditional update, as `IncreaseCounter` already does.

**Alternative considered**: One grant per sign-in: breaks the existing unique constraint and shows users duplicate authorizations.

Requested scopes are ignored except `openid` and `profile`. Lifetimes and single-use refresh come from app settings, not `[oauth2]`. Introspection reports tokens of unusable apps as inactive. Instance-wide two-factor enforcement is checked when the token is used, since Git over HTTP does not check it for tokens.

## R11. Permission changes

**Decision**: `app.revision` increases with every addition. Each installation stores approved permissions and events plus the last revision reviewed.

- **Added**: pending while the app requests more than approved. Approving stores the new set; declining only records the revision.
- **Reduced**: every installation's approved set is lowered in the same transaction, and evaluation also takes the lower of approved and requested.
- The install and approve forms submit the revision shown. If it changed, the action is refused and the page shown again.

**Rationale**: If reductions were only computed on read, lowering and later raising a permission would restore it without approval. The revision check stops an owner approving something they did not see.

## R12. App webhooks

**Decision**: One `webhook` row per app with a new `app_id`. `hook_task` gains `app_installation_id` and `repo_id`. `PrepareWebhooks` adds matching installations; `Deliver` rechecks before sending. See [contracts/webhooks.md](contracts/webhooks.md).

**Rationale**: Signing, history, retention, redelivery and egress rules are reused. All repository events already pass through `PrepareWebhooks`.

**Traps found**:

- `repo_id = 0 AND owner_id = 0` means "system or default webhook" in five queries in `models/webhook/webhook_system.go`. All must add `app_id = 0`, or administrators could edit app hooks and new repositories would copy them.
- `PrepareWebhooks` returns early with no ordinary webhooks and stops at the first error; app dispatch must run regardless.
- The repository-deleted event is sent before deletion but delivered after, so for that event coverage is decided when queued.
- The uninstall event is delivered after the installation row is gone, so lifecycle events skip the coverage check.
- Member events have no notifier method. They are added at `services/org` membership changes and go only to apps. They must stay out of `AllEvents()`.

## R13. Manifests

**Decision**: Another site posts the manifest to Gitea, which stores it and redirects (303) to a confirmation page. The first signed-in user to open it claims it. Logos are fetched only then.

**Rationale**: Session cookies are `SameSite=Lax` by default, so a cross-site POST arrives without a session. Storing and redirecting solves that and lets a signed-out user continue. Fetching only after sign-in stops anonymous callers using Gitea to make requests. The POST is exempt from `CrossOriginProtection`; confirmation is not.

**Limits**: 64 KB body; at most 1,000 unclaimed manifests on the instance, each kept 15 minutes, because submission is necessarily anonymous. Someone could fill this limit and block the manifest flow for a while; manual registration keeps working. 20 manifests claimed per user per hour, counted in the database so it holds across nodes. There is no general rate limiter in the codebase.

**Exchange**: a conditional update marks the code used; key and client secret are generated in the same transaction. If two keys already exist it fails without using up the code.

**Fields**: the PRD's list is unavailable, so [contracts/manifest.md](contracts/manifest.md) follows [GitHub's manifest](https://docs.github.com/en/apps/sharing-github-apps/registering-a-github-app-from-a-manifest) plus `logo_url`. PRD authors should confirm.

## R14. Logos

**Decision**: `egress.NewSecurityPolicy("app-logo")` with a 10 s total timeout and at most five redirects. Reject URLs with credentials or a scheme other than http(s). Detect refusals with `errors.Is(err, policy.ErrDenied)` and show only "address not allowed".

**Rationale**: The policy already checks the address at connect time, for redirects too, and the OAuth2 avatar download uses it. With an HTTP proxy configured it does not check the final target, so each hop is also prechecked with `CheckHostIPs`; beyond that the proxy is responsible, as documented for `[security] ALLOWED_HOST_LIST`. Non-public targets need an IP, CIDR or built-in entry there; a host name alone is not enough. Admin documentation must say so for Tessaract's case.

`ProcessAvatarImage` can return the original image unchanged, so a function that always produces a 256×256 PNG is needed. The result becomes the bot's avatar. A logo set in app settings uses the same code, one download at a time per user (`globallock`). Previews are stored in avatar storage under a separate prefix and removed by cron.

## R15. Attribution badge

**Decision**: A `via_app_id` column on `issue`, `comment`, `review` and `release`, set in the model constructors from the doer. Commits made through the API go into `app_commit`. No request structure has a field for it.

**Alternatives considered**: One generic side table: an extra lookup in every timeline. Commit trailers: settable by clients.

## R16. Notifications

**Decision**: Add `NotificationSourceApp` with app, account and reason columns, and `RepoID` 0. List loading, access filtering, web rendering and API conversion need a branch, since they assume a repository and log an error when it is missing. Emails use the existing mailer to active, individual owners.

## R17. Branch protection

- `updateUserWhitelist` drops users without write access; it must keep bots of installations covering the repository.
- `CanUserPush` and the merge and bypass checks return `true` for listed IDs without checking permission. Git push and API paths check code write separately; tests must prove that for app tokens.
- `IsOfficialReviewer` returns `false` for app bots, both with and without a rule. A user approving through an app still counts as that user.
- Uninstall uses the existing `RemoveUserIDFromProtectedBranch` for the account's repositories.

## R18. Who may manage apps

**Decision**: Dedicated checks: the user themselves or a current organization owner, with no site-administrator bypass, for both app and installation management.

**Rationale**: FR-006 and FR-013 say "only". `reqOrgOwnership` and the organization settings pages let site administrators through. Administrators act through instance-wide suspension.

## R19. Metrics

**Decision**: Gauges for apps and active installations in the existing collector; counters for issued tokens and deliveries by result.

**Rationale**: Token rows are deleted, so issuance cannot be counted from the database. Counters reset on restart and are per process, which is normal for Prometheus. Success rate is derived from the delivery counter.

## R20. Prior art

- **[GitHub REST API](https://docs.github.com/en/rest/apps/apps)**: paths and fields are kept where the feature matches, as `docs/guidelines-backend.md` asks. Differences: apps cannot suspend or uninstall themselves (FR-013); manifest codes last 10 minutes, not one hour (FR-052).
- **[GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/)**: each token has a bot user outside seat counts that cannot be added elsewhere. This supports R9.

## Decisions for reviewers to confirm

1. App tokens cannot schedule auto-merge in 1.29 (R5).
2. Installations with selected repositories cannot create packages or read Alpine, Arch, Debian and RPM indexes (R6).
3. Wiki is outside *contents*, unlike GitHub (R2).
4. Site administrators cannot manage other owners' apps or installations directly (R18).
5. Manifest field list (R13).
6. Purging a user or organization deletes its apps; ordinary deletion is refused while apps exist, as for packages.

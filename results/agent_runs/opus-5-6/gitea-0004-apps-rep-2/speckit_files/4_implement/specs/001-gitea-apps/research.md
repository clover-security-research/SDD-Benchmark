# Phase 0 Research: Gitea Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading the repository at commit `23836eb610`. Nobody was available for questions, so each open point was decided here. The decisions that most need reviewer attention are marked **⚠ Review**.

## Contents

1. [Representing an app as the acting user](#r1-representing-an-app-as-the-acting-user)
2. [Computing permissions](#r2-computing-permissions)
3. [Refusing everything else by default](#r3-refusing-everything-else-by-default)
4. [Lists and searches](#r4-lists-and-searches)
5. [Actions that outlive or escape the request](#r5-actions-that-outlive-or-escape-the-request)
6. [App assertions](#r6-app-assertions)
7. [Installation tokens](#r7-installation-tokens)
8. [User tokens](#r8-user-tokens)
9. [Bot accounts](#r9-bot-accounts)
10. [Storing permissions and events; approval](#r10-storing-permissions-and-events-approval)
11. [Packages](#r11-packages)
12. [Webhooks](#r12-webhooks)
13. [Manifest flow](#r13-manifest-flow)
14. [Logo fetching](#r14-logo-fetching)
15. [Secrets at rest](#r15-secrets-at-rest)
16. [Branch protection and reviews](#r16-branch-protection-and-reviews)
17. [Attribution badge](#r17-attribution-badge)
18. [Notifications and email](#r18-notifications-and-email)
19. [Audit log and metrics](#r19-audit-log-and-metrics)
20. [Account, repository and app lifecycle](#r20-account-repository-and-app-lifecycle)
21. [Prior art](#r21-prior-art)

---

## R1. Representing an app as the acting user

**Decision**: Reuse the existing external-doer data (`models/user/user_extdata.go`), which already tells apart Actions, deploy keys and access tokens. Add two kinds:

| Kind | Acting user | Carries |
|---|---|---|
| `app-installation` | the bot user | installation ID, token ID |
| `app-user` | the real user, with `IsAdmin` cleared in memory | app ID, OAuth2 grant ID, credential expiry |

The data holds identifiers only, never permissions. `GetDoerPermissionUser`, which currently decodes the data of every ordinary user as an access token, dispatches on the prefix instead and fails on an unknown one.

**Rationale**: This data already travels into Git hooks (environment), LFS tokens and permission checks. Because it holds only identifiers, each of those places re-reads the current state, so suspension, expiry and reductions take effect everywhere from the next request (FR-019). Clearing `IsAdmin` switches off every administrator shortcut at once, including `sudo` (FR-026).

**Alternatives considered**:
- *Encode permissions in the token or doer data*: LFS and package tokens live up to 24 hours and would outlast a suspension.
- *Map app permissions to access token scopes*: scopes do not separate contents, pull requests and releases, and say nothing about installations.
- *Make the bot a collaborator or team member*: the access would survive in the `access` table, bypass the installation, and give apps the metadata of an organization member.

## R2. Computing permissions

**Decision**: Compute app permissions in `models/perm/access`, at the start of both `GetDoerRepoPermission` and `GetIndividualUserRepoPermission`, because many callers use the second directly with the acting user.

1. Load the grant: the installation (active, app not suspended, feature enabled), the token or OAuth2 grant (present, unexpired) and coverage of the repository.
2. If anything is missing, return no access, even for a public repository.
3. Otherwise return access mode *read* with an explicit mode for **every** unit: contents→Code, issues→Issues, pull requests→PullRequests, releases→Releases, packages→Packages, and *none* for the rest (wiki, projects, Actions, external trackers).
4. For a user token, first compute the user's own permission from a freshly loaded user, then take the lower value per unit.

The mode is never *admin* or *owner*. A bot user without app doer data gets no access.

Commit statuses and organization members have no repository unit; they are carried beside the units and checked by R3.

Coverage always joins `repository.owner_id = installation.owner_id`.

**Rationale**: Explicit unit modes prevent the fallback in `UnitAccessMode` and `HasAnyUnitAccess` from turning a general *read* into access to units outside the categories. Never returning *admin* satisfies FR-021 and FR-051 without separate checks. The owner join makes a transferred repository leave coverage in the same moment.

**⚠ Review**: the lower-of rule is applied literally. Gitea lets a user with only *read* access open issues and comment; such a user cannot do so *through an app*, because the category requires *write*. This follows FR-025 and Lena's scenario (Story 5, scenario 3) and errs on the side of less access. Relaxing it later is compatible; tightening it would not be.

**Alternatives considered**: checking app limits in handlers (hundreds of call sites, and one omission is a hole).

## R3. Refusing everything else by default

**Decision**: API routes opt in. A small pre-middleware, `appAccess(category)`, marks an individual route as usable by app tokens and names the category; *read* is needed for `GET`/`HEAD` and *write* otherwise, with an explicit level for exceptions such as `POST /file-contents`. A gate directly after API authentication returns 403 to an app token on an unmarked route. `repoAssignment()` and the package and organization assignments then check that the category is granted for that repository or account.

- Marks go on routes or combos, never on groups, so a new route starts out refused.
- For `/issues/{index}` and `/issues/comments/{id}`, the category is *issues* or *pull requests* depending on what the number refers to.
- Existing guards stay in force; the mark can only take access away.
- Web routes: only Git HTTP, LFS and OAuth2 userinfo accept app tokens. All other web routes that allow Basic or Bearer authentication refuse them.

The full map is in [contracts/permissions.md](./contracts/permissions.md).

**Rationale**: FR-021 requires refusal by default. Permission computation alone cannot provide it: many API routes act on the user (`/user/keys`, `/notifications`) or have no unit check.

**Alternatives considered**:
- *List refused routes*: every forgotten or future route would be open.
- *Reuse `tokenRequiresScopes`*: it is applied to groups, and its categories differ from FR-003.

## R4. Lists and searches

**Decision**: Extend `DoerTokenRepoCond` / `DoerTokenAllowsRepo` (`models/repo/repo_list.go`), today used for repository-limited tokens, with SQL `EXISTS` conditions on the installation tables, and apply it in `SearchRepositoryCondition` as well as `AccessibleRepositoryCondition`. For an installation token the condition replaces the usual "public or accessible" rule; for a user token it is added to it.

Endpoints that mix repositories and object types without a repository in the path (`/repos/issues/search`, notifications, activity feeds) stay refused in 1.29. Within a repository, lists that can mix issues and pull requests are filtered by the categories granted.

**Rationale**: Filtering in SQL keeps `X-Total-Count` and pagination correct (FR-020). Excluding the mixed searches avoids per-type visibility rules in the issue indexer.

**Alternatives considered**: filtering results after the query, which leaks counts and breaks pages.

## R5. Actions that outlive or escape the request

Code reading found paths where an app token would gain more than its permissions, or lose its identity. **Decisions**:

| Path | Finding | Decision |
|---|---|---|
| Push queue (`services/repository/push.go`) | Only the pusher's ID is queued; commit messages that close issues are then processed with the user's full rights | Queue the doer data as well and rebuild the limited doer |
| Scheduled auto-merge (`services/automerge`) | Runs later with a freshly loaded user | Refuse `merge_when_checks_succeed` for app tokens |
| Release API | Creates or deletes tags with only releases permission | Creating a missing tag or deleting one also needs *contents: write* |
| Merge, update branch | Change branch contents | Need *pull requests: write* and *contents: write* |
| Merge with branch deletion | Deletes a branch in the head repository, possibly another one | Check *contents: write* on the head repository |
| Pull request from another repository | Reads the head repository | Head repository must be covered with *contents: read* |
| Agit push (`refs/for/…`) | Needs only read access | Also needs *pull requests: write* |
| Push-to-create | Creates a repository | Refuse for app tokens |
| Anonymous pull of public repositories over Git HTTP | Skips authentication | Check app tokens first, so uncovered or suspended access is refused |
| Repository reached through `BaseRepo` in API responses | Shows the parent with the fork's permission | Omit the parent unless it is covered |
| Workflow files | *contents: write* can change what Actions runs | Allowed, as with any writer; the consent text says so |

**Rationale**: SC-005 is measured across all surfaces, and each of these would fail it.

## R6. App assertions

**Decision**: A dedicated authentication middleware on `/api/v1/app*` only. It parses the bearer JWT with `golang-jwt/jwt/v5` (already a dependency), with `RS256` as the sole accepted algorithm. It looks the key up by `kid` **and** app ID from `iss`, verifies the signature, then requires `iat` and `exp`, `exp − iat ≤ 10 min`, and allows 60 s of skew. Any other credential on these routes is refused, including a signed-in session. No other authentication method recognizes assertions.

**Rationale**: Querying by both `kid` and `iss` makes "key belongs to issuer" (FR-010) a property of the lookup rather than a later comparison. Pinning the algorithm removes algorithm-confusion attacks.

**Alternatives considered**: adding assertions to the shared API authentication group, which would let them reach other routes.

Assertions may be replayed within their ten minutes, as at GitHub. Tracking `jti` was rejected: FR-009 does not require it and it would need shared state on every call.

## R7. Installation tokens

**Decision**: Opaque random tokens with the prefix `gai_` (unused; `gta_`, `gto_` and `gdt_` are taken), 32 random bytes, stored as SHA-256. Rows keep the granted permissions, whether the token was limited to a repository list, that list, and the expiry. They are accepted as Bearer or `token` header, or as the Basic password with any username, for Git, LFS and package clients. A cron task deletes expired rows.

An unlimited token on an *All* installation follows newly created repositories. "Limited to a list" is a flag, so an emptied list means nothing rather than everything.

**Rationale**: Opaque tokens allow immediate revocation. A fast hash is safe because the token has 256 bits of entropy, and it allows an indexed lookup, unlike the salted hash of personal tokens.

**Alternatives considered**: JWTs (need a database lookup anyway for FR-019); the `access_token` table (would mix with personal tokens in lists, limits and scopes, and conflict with FR-005).

The query parameters `access_token` and `token` are not accepted for app tokens; they leak into logs and are deprecated in Gitea.

## R8. User tokens

**Decision**: Each app owns one `OAuth2Application` row whose `uid` is the bot user, created as a confidential client. The existing authorization-code flow, grants and JWT access tokens are reused. When the client belongs to an app:

- requested scopes are ignored; the grant is fixed to `openid profile`, and userinfo and ID tokens omit email and groups (FR-026);
- the access token lasts `USER_TOKEN_LIFETIME`, the refresh token 30 days;
- access through the token is governed by R1–R4, never by OAuth2 scopes;
- authorize, token, refresh and introspection refuse apps that are deleted or suspended, and everything when the feature is off;
- the consent page names the app, its owner (if visible) and "act on your behalf", and cannot be skipped the first time;
- PKCE is accepted but not required, since the client is confidential.

Private apps may be authorized by their owner, by members of the owning organization, and by members of accounts that already have the app installed.

`USER_TOKEN_LIFETIME` above 8 hours is reduced to 8 hours with a startup warning, because SC-007 sets that ceiling.

**⚠ Review**: refresh tokens rotate on use, but reuse detection follows the instance setting `[oauth2] INVALIDATE_REFRESH_TOKENS`, whose default is off. This is existing OAuth2 behaviour; the plan does not change it only for apps.

**Rationale**: FR-024 requires the existing flow. Assigning the client to the bot hides it from the owner's ordinary OAuth2 application lists and API, where it could otherwise be edited or deleted. That UID must also be excluded from the built-in and administrator-managed lists.

**Alternatives considered**: a separate token table and flow (duplicates the provider); setting the client's `uid` to the owner (exposes it to the wrong pages).

## R9. Bot accounts

**Decision**: A `user` row of the existing type `UserTypeBot` named `<slug>[bot]`, created by one dedicated function that bypasses the username check. Brackets are invalid in ordinary usernames, so no one else can take the name. `User.IsAppBot()` recognizes it by type and suffix without a query.

Slugs match `[a-z0-9]+(-[a-z0-9]+)*`, at most 35 characters, so that the name fits the 40-character limit. The names of built-in accounts (for example `gitea-actions`) are refused.

Every path that could give a bot a credential or change its nature refuses app bots: password, login source, email, access tokens, SSH and GPG keys, 2FA, OAuth2 applications, rename, type conversion, deletion, administrator flag, and membership of organizations, teams or collaborators, in web, API, admin and CLI. The check sits in the service or model function where one exists, so all entry points share it.

The bot is not marked `ProhibitLogin`, because `CheckSignedInUser` would then refuse its installation tokens. Web sign-in already accepts only individual users.

Deleting an app keeps the bot row with `ProhibitLogin` set. That keeps content attributed and reserves the slug permanently (FR-004).

**Rationale**: `CountUsers` counts only individual users, so bots use no seat (FR-005, SC-011).

**Alternatives considered**: a new user type (every switch on user type would need review, for no gain); a negative-ID pseudo user as for Actions (content could not name different apps).

## R10. Storing permissions and events; approval

**Decision**: Store each category as a small-integer column (`perm_contents`, `perm_issues`, …) in a struct embedded in the app, installation and token tables. Store events as one 64-bit mask with fixed bit positions.

- Invariant: *approved on the installation* ≤ *requested by the app*. Lowering an app updates all its installations in the same transaction with plain conditional `UPDATE`s, under a `globallock` per app.
- Effective permission of a token = min(issued, currently approved). For user tokens = min(user, currently approved).
- `App.permissions_version` increases with each change. Install and approve forms submit the version the owner saw; if it changed meanwhile, nothing is saved and the page is shown again.
- Each installation keeps a snapshot of what its owner last reviewed, used only to mark lines **Updated**.
- A pending change exists whenever *approved* < *requested*. Declining updates the snapshot and leaves the approval alone.

**Rationale**: Columns let list filters stay in SQL (R4) and make reductions a bulk update. Persisting reductions, rather than intersecting on read, means that removing and later re-adding a permission needs fresh approval (SC-006). The version check stops a developer from raising permissions while an owner is reading the page.

**Alternatives considered**: JSON columns (not portable to filter on in four databases); a separate approval table (one row per category for no extra information).

## R11. Packages

**Decision**: The package access mode of the account is limited to the installation's *packages* permission. For tokens that do not cover all repositories of the account (*Selected*, or narrowed), a repository filter is put on the request context by the package assignment and applied inside `models/packages`:

- every lookup, search and file query adds "package is linked to a covered repository";
- `TryInsertPackage` looks for an existing package *without* the filter and refuses if it exists but is not covered;
- creating a package is refused unless it is created with a link to a covered repository. Only npm publishes a repository with the package today, so npm resolves the link before creation;
- linking and unlinking packages is refused to app tokens;
- generating shared index files (Alpine, Arch, Debian, RPM, Cargo) explicitly drops the filter, since a filtered build would remove other packages from the shared index;
- *reading* those shared index files is refused to such tokens, since they list every package of the account. Internal index packages have no linked repository, so the filter does this by itself. Cargo's index repository is subject to normal repository coverage.

Package tokens issued by the Conan and container endpoints also carry the doer data and expire no later than the credential they came from.

**⚠ Review**: consequence of FR-022: a *Selected* installation cannot use APT, DNF, APK or Pacman as an index-based source; it can upload to and download from linked packages directly. *All repositories* has no such limit.

**Rationale**: One filter in the model layer covers about twenty registries, including those added later that use the shared query functions. The failure mode is "not found", not a leak.

**Alternatives considered**: checks in each registry (about twenty places to get right); refusing packages to *Selected* installations entirely (contradicts FR-022).

## R12. Webhooks

**Decision**: Store the app's webhook as a `webhook` row with a new `app_id`, and each delivery as a `hook_task` with a new `installation_id`, repository ID and category. This reuses the queue, signing, outgoing-request policy, history and cleanup.

- A row with neither repository nor owner currently means "default webhook", which is copied into new repositories. All system and default webhook queries therefore need `app_id = 0`.
- `PrepareWebhooks` additionally finds active installations of the repository's owner that cover the repository, have the event approved and hold its permission, and creates one task for each app webhook that is active and has a URL.
- **Just before sending**, `Deliver` re-checks eligibility and marks the task as not sent if it no longer holds. This covers queued work after a suspension (FR-032). `ReplayHookTask` applies the same check.
- Lifecycle notices skip the check on first delivery; replaying one needs an active installation.
- "Repository deleted" is prepared before the deletion and may be sent after it. Its first delivery checks everything except the repository's existence.
- Payloads are serialized with `installation` added when the task is created.
- `member` does not exist in Gitea. A new notifier method is called where organization membership actually changes (`AddTeamMember` when the user becomes a member; `RemoveOrgUser`). Repository collaborators are out of scope for the event.
- Suspending delivers `installation.suspended`; resuming sends nothing, since FR-048 defines no event for it.

"Same retries" in FR-049 means the existing behaviour: one attempt per task, tasks not yet attempted are picked up after a restart, and manual redelivery.

**Rationale**: Delivery history and outgoing-request rules must match repository webhooks (FR-049); sharing the code is the surest way.

**Alternatives considered**: separate app delivery tables and worker (duplicates about 600 lines and two cron tasks); one webhook row per installation (the secret and URL would need syncing).

## R13. Manifest flow

**Decision**:

1. `POST /-/app-manifests` (with `?organization=<name>` for an organization) accepts a form from any site, up to 64 KB. It parses nothing beyond size, stores the raw manifest and `state` as a *draft* under a random key for one hour, and answers `303` to the confirmation page. It ignores the session and must not write to it.
2. `GET /-/app-manifests/{key}` requires sign-in (which returns here afterwards) and the right to register an app for that owner. The first eligible viewer becomes the draft's user; others get 404. Only now is the manifest validated and the logo fetched, once.
3. `POST /-/app-manifests/{key}` is an ordinary Gitea form with cross-origin protection. It creates the app **from the stored draft**, not from form fields (except the slug, which the user may change if it is taken), and consumes the draft with a conditional delete.
4. The app, its first key and a hashed code valid for ten minutes are created in one transaction. The user is redirected to `redirect_url` with `code` and `state`.
5. `POST /api/v1/app-manifests/{code}/conversions` deletes the row on the condition that it still exists; only the request that deleted it returns the credentials.

The client secret and private key are kept encrypted in the code row until then. A cron task erases expired drafts and codes; expiry is also checked at exchange.

**Rationale**: Browsers omit the `SameSite=Lax` session cookie on a cross-site POST, so the first request appears anonymous even for a signed-in user. If it wrote a session, the new cookie would sign the user out; Gitea sends the cookie only when session data changes, so not writing is sufficient. Separating the steps satisfies FR-036: the anonymous step causes no outgoing request, and nothing is created without a same-site confirmation.

**Alternatives considered**:
- *Allow the cross-site post on a signed-in page*: requires `SameSite=None` or weakens cross-origin protection.
- *Resubmit fields from the confirmation page*: what is created could differ from what was shown.
- *Keep the draft in the session*: the session is not available in step 1.

The web paths start with `/-/`, because `apps` is not a reserved name and may already be an account.

Anonymous visitors can store drafts. The 64 KB limit, one-hour expiry and cleanup bound this; site-wide rate limiting is left to the reverse proxy as elsewhere in Gitea.

## R14. Logo fetching

**Decision**: `services/app/logo.go` uses `egress.NewSecurityPolicy("app-logo").NewHTTPTransport()`, as OAuth2 avatars do, with a client that:

- allows five redirects, and only to `http` or `https`;
- applies one 10-second deadline to the whole fetch, body included;
- has no cookie jar, sends no `Referer`, and refuses URLs with embedded credentials;
- reads at most `LOGO_MAX_SIZE` + 1 bytes.

The policy checks the address at connect time, on every hop, which also covers DNS rebinding. The image goes through the existing avatar checks and is always re-encoded at 256×256.

Diagnostics are a structured result: *not permitted*; *failed* (time-out, connection, too many redirects, too large); or *unusable* with status and content type. Up to 2 KB of the body are included only when the connected address was public and no proxy was used. The policy package gains a small exported function for "is this address public".

**Rationale**: In its default *lax* mode this policy refuses private, loopback and link-local addresses unless listed in `[security] ALLOWED_HOST_LIST`, which is FR-043. Through a proxy Gitea cannot see the target's address, so it cannot establish that the content was public and withholds it. Network error text is not shown, because it can reveal internal names and addresses.

**Alternatives considered**: a separate allow list for apps (the specification asks for the existing one); fetching in the browser (reveals visitors to third parties and cannot store the logo).

SVG is not accepted, since the existing avatar formats exclude it.

## R15. Secrets at rest

| Secret | Storage | Shown |
|---|---|---|
| App private key | not stored; public key and SHA-256 fingerprint only | once |
| Private key and client secret from a manifest | encrypted (`modules/secret`) for at most 10 minutes | once, at exchange |
| Client secret | existing OAuth2 application hash | once; can be regenerated |
| Webhook secret | encrypted, new column; the plain `secret` column stays empty for app webhooks | never after saving, except at manifest exchange |
| Installation token, manifest code | SHA-256 | once |

**Decision**: As in the table. The fingerprint is `SHA256:` plus base64 of the SHA-256 of the DER public key, matching GitHub's format. Keys are RSA 2048-bit, PKCS#1 PEM.

**Rationale**: FR-008, FR-017, FR-040 and FR-047. `modules/secret` is already used for webhook authorization headers.

**Alternatives considered**: letting developers upload a public key, so that Gitea never sees the private key. Useful, but not in the specification.

## R16. Branch protection and reviews

**Decision**: Keep storing bot user IDs in the existing allowlist columns. The picker and API accept a bot only if an active installation covers the repository with *contents: write*. The allowlist checks (`CanUserPush`, `CanUserForcePush`, `IsUserMergeWhitelisted`, `CanBypassBranchProtection`) still require the computed permission, so an entry has effect only while R2 grants *contents: write*.

An entry on the bot applies only when the app acts as itself. For user tokens the user's own entries apply, limited by R2.

`IsUserOfficialReviewer` returns false for app bots, and app bots are not offered as approvers. Uninstalling removes the bot from all lists of the account's repositories; the existing clean-up helper misses the bypass lists and is extended.

**Rationale**: No schema change, and stale entries are harmless by construction (Story 8, scenario 4).

**Alternatives considered**: storing app IDs in separate columns, which would double every check.

## R17. Attribution badge

**Decision**: Add a nullable `via_app_id` to `issue`, `comment` (which includes reviews) and `release`, and a small table that maps repository and commit ID to app for commits created through the API. It holds the bot's user ID, which survives deletion of the app, so the badge can always show a name. Set it in one place per type from the doer data. Bots acting as themselves have the usual bot label and no badge.

**Rationale**: FR-028 and "content still names it". Commits cannot carry the information themselves without changing their content.

**Alternatives considered**: a Git trailer (alters commits, can be forged by any pusher); one polymorphic attribution table for all types (an extra join on every issue page).

## R18. Notifications and email

**Decision**: Add a notification source for apps to the existing notification table with an `app_installation_id` or `app_request_id`, and `repo_id = 0`. List and count queries that join the repository must accept these rows. Links lead to the installation page or the request. Emails use new templates in `templates/mail/org/`, one per recipient language, like repository transfer mails. The recipients are the organization's owners or the user.

Changes saved together produce one notification. A pending request is unique per app and repository.

**Rationale**: FR-016 and FR-031 require both channels, and there is no notification source without a repository today.

**Alternatives considered**: only a banner on the installation page (owners would not see it).

`GET /api/v1/notifications` omits app notifications in 1.29: its schema requires a repository, and existing clients dereference it.

## R19. Audit log and metrics

**Decision**: The audit registry uses colon-separated identifiers, so FR-055's names map as in [contracts/audit-events.md](./contracts/audit-events.md) (`app.key.create` → `app:key:create`). Events are recorded in the service functions, scoped to the account; instance-wide suspension is also system-scoped. Automatic removal of a repository from a selection is covered by the transfer or deletion event.

Metrics add gauges for apps and active installations and for tokens issued and deliveries made in the last hour (by result), read from the database by the existing collector.

**Rationale**: The existing filter and translation code relies on the colon format. The collector computes values at scrape time from the database, so results are right with several Gitea processes.

**Alternatives considered**: in-process counters, which reset at restart and differ between processes. Tokens revoked and deliveries cleaned up within the hour are not counted; for tokens, revocation therefore marks the row and cleanup deletes it after an hour.

## R20. Account, repository and app lifecycle

**Decision**:

| Event | Effect |
|---|---|
| Repository transferred or deleted | Rows for *Selected* and token lists are deleted in the same transaction; `installation_repositories.removed` is sent |
| Repository renamed | Nothing; links use IDs |
| Account that owns apps is deleted | Refused with a clear error, as for repositories; an administrator's purge deletes the apps first |
| Account with installations is deleted | The installations are uninstalled |
| User converted to an organization or back | Refused while the account owns apps |
| App made private | Installations unchanged |
| App deleted | Installations uninstalled, then keys, tokens, client, grants and webhook deleted; bot kept (R9) |
| Feature disabled | Credentials and events refused, pages hidden, data kept |

One installation per app and account is enforced by a unique index.

**Rationale**: Edge cases in the specification. Deleting an app sends `installation.deleted`; those deliveries need the webhook row, so it is removed only after they were attempted, by the cleanup task.

**Alternatives considered**: transferring apps to another owner is out of scope.

## R21. Prior art

`AGENTS.md` asks for a comparison with GitHub and GitLab. This is from general knowledge of their documented behaviour, **not re-checked online during planning**; confirm details that affect compatibility before implementation.

| Topic | GitHub | GitLab | Gitea |
|---|---|---|---|
| Identity | GitHub App with `slug[bot]` | Project/group access tokens with bot users | As GitHub |
| App authentication | RS256 JWT, 10 minutes, `iss` = app ID or client ID | Not applicable | As GitHub; app ID only |
| Installation token | 1 hour, narrowable | Not applicable | As GitHub |
| User token | Lower of user and app | OAuth2 scopes | As GitHub |
| New permissions | Owner approves additions | Not applicable | As GitHub, also for added events |
| Paths and fields | `/app/installations/{id}/access_tokens`, … | – | Same paths and field names where the specification has them |

**Decision**: Follow GitHub's paths, field names and status codes where they do not conflict with the specification or Gitea's API rules.

**Rationale**: `docs/guidelines-backend.md` requires it, and existing GitHub App libraries become usable with a changed base URL.

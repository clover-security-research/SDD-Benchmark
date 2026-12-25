# Research: Gitea Apps

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-25

Nobody was available for questions. Every choice below was made during planning and should be reviewed with the eleven spec departures at the design-partner review. Repository facts were read from the code at commit `23836eb610`; file references are given so they can be re-checked.

## 1. Prior art

### GitHub Apps

Taken from GitHub's public documentation as known at planning time; not re-fetched.

- Assertion: RS256 JWT, `iss` = App ID or client ID, `exp` at most 10 minutes ahead, `iat` recommended 60 seconds in the past. No `kid`.
- `GET /app`, `GET /app/installations`, `GET /app/installations/{id}`, `POST /app/installations/{id}/access_tokens` with `repositories`, `repository_ids`, `permissions`; the response has `token`, `expires_at`, `permissions`, `repository_selection`. Tokens last one hour.
- `GET /installation/repositories`, `DELETE /installation/token`, `GET /user/installations`, `GET /user/installations/{id}/repositories`.
- A user access token is limited to the intersection of the user's and the installation's permissions.
- Raising permissions needs acceptance by each installation's owners; lowering does not.
- Manifest: a form POST with a `manifest` field to the settings page, then a redirect with `code`, then `POST /app-manifests/{code}/conversions`.
- Events `installation` (created, deleted, suspend, unsuspend, new_permissions_accepted) and `installation_repositories` (added, removed); every delivery carries an `installation` object.
- Bot name `<slug>[bot]`.

### GitLab

No equivalent. The closest features are project/group access tokens, which create a bot user per token that does not use a licensed seat, and service accounts. Both are single-account, long-lived credentials — the model this feature replaces. Nothing is taken from them beyond "bots do not count as seats".

### This repository

| Existing piece | Where | Used for |
|---|---|---|
| `UserTypeBot`, login exclusion, not counted, not mailed | `models/user/user.go:63,446,463,556,907`, `services/auth/source/db/authenticate.go:78` | bot account |
| `ExtDoerData` on the doer, encoded into hooks, LFS and audit | `models/user/user_extdata.go`, `modules/repository/env.go:54`, `services/lfs/server.go:603`, `routers/private/internal_repo.go:47` | carrying the app credential |
| Deploy tokens: prefixed token, SHA-256 lookup, own auth method, opt-in per route | `models/deploykey/deploykey_token.go`, `services/auth/deploy_token.go`, `routers/web/web.go:119-145` | pattern for installation tokens |
| Credential-scoped repository permission | `models/perm/access/repo_permission.go:275,381,405` | pattern for app permissions |
| Public-only token seams | `models/repo/repo_list.go:791-803`, `models/user/user_extdata.go:105-124` | confining app doers in lists and owner checks |
| OAuth2 provider with grants, refresh, consent | `models/auth/oauth2.go`, `services/oauth2_provider`, `routers/web/auth/oauth2_provider.go` | acting for a user |
| Webhook fan-out, queue, signing, history, replay | `services/webhook/webhook.go:207,257`, `services/webhook/deliver.go:94,147` | events |
| Egress policy checked on the dialed address | `modules/egress/policies.go:107`, `modules/egress/policy/policy.go:200-226` | logo fetch |
| Avatar processing and storage | `modules/avatar/avatar.go`, `services/user/avatar.go:21` | logo |
| Audit actions and scoped recording | `models/audit/action.go`, `services/audit/scoped.go` | audit |
| Cron registration | `services/cron/tasks_extended.go:141` | cleanup |
| `AfterRouting` middlewares see the matched route | `modules/web/router.go:95`, `routers/common/blockexpensive.go:83` | route gate |

## 2. Decisions

### D1. Package and setting names

- **Decision**: `models/app`, `services/app`, `routers/api/v1/app`, `routers/web/app`, `routers/web/shared/app`; configuration section `[apps]` in `modules/setting/apps.go`.
- **Rationale**: singular subpackages per `docs/guidelines-backend.md`. `[apps]` avoids confusion with the top-level `APP_NAME` keys.
- **Alternatives**: `models/apps` (plural, against the guideline); putting the models into `models/auth` (already large, and installations are not authentication).

### D2. The bot is a real user row

- **Decision**: create a `user` row of `UserTypeBot` named `<slug>[bot]` with `prohibit_login = true`, `max_repo_creation = 0`, `allow_create_organization = false`, no password, no email notifications. A dedicated constructor in `models/user` validates the slug instead of the user name, because `IsUsableUsername` rejects brackets (`modules/validation/helpers.go:32`). Team membership and collaboration are refused for bots that belong to an app; the administrator's user pages refuse to edit, delete or issue tokens for them.
- **Rationale**: content needs a stable poster ID, an avatar and a profile; all of that exists for users. `UserTypeBot` is already excluded from sign-in, user counts and mail. Brackets cannot occur in ordinary names, so there is no collision.
- **Alternatives**: a negative-ID system user like Actions (one identity for all apps, no per-app attribution); a new user type (every `type IN (...)` query would need review).

### D3. Slugs

- **Decision**: the slug is derived from the name (lower case, runs of other characters become `-`), must match `^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$`, at most 40 characters. Refused when used by another app, when it is in the reserved user-name list, or when it equals or starts with a built-in account name (`ghost`, `gitea`, `gitea-actions`, `actions`, `deploy-key`). Slugs of deleted apps are free again; the new app gets a new bot row and so a new ID.
- **Rationale**: FR-005 and the "same slug after deletion" edge case.
- **Alternatives**: letting the owner type the slug (GitHub derives it; fewer fields).

### D4. Client credentials and webhook are existing rows owned by the bot

- **Decision**: the app's `oauth2_application` and `webhook` rows have the bot user as owner.
- **Rationale**: no schema change, the secret hashing, redirect-URI matching, grant handling, event selection, signing and delivery history are reused as they are. Listing is always by owner ID (`oa.ownerID()` in `routers/web/user/setting/oauth2_common.go:98`; `PrepareWebhooks` selects owner hooks by the repository owner's ID), the bot cannot sign in and owns no repositories, so the rows are reachable only through the app.
- **Alternatives**: an `app_id` column on both tables (a webhook with `repo_id = 0 AND owner_id = 0` is treated as a system or default hook in `models/webhook/webhook_system.go`, so those queries would all need a filter); separate tables (duplicates the provider and the delivery pipeline).
- **Consequence**: the webhook secret is stored the way webhook secrets are stored today (plain in the database, as HMAC signing needs the value). It is never rendered into a page or returned by the API after creation, which is what FR-008 asks for.

### D5. Keys and assertions

- **Decision**: Gitea generates an RSA 2048 key, returns the private key once as a PEM download and stores the public key and its SHA-256 fingerprint. Assertions must be RS256. `iss` is the App ID or the client ID. The key is looked up only among the keys of the app named by `iss`: by `kid` when the header has one, otherwise by trying that app's (at most two) keys. Validation: `exp` and `iat` required, `exp - iat <= 600`, `iat <= now + 60`, `exp > now - 60`. A successful use updates the key's last-use time.
- **Rationale**: FR-017 and the first spec departure (key bound to the app). Optional `kid` keeps existing GitHub App client libraries working, which do not send it.
- **Alternatives**: mandatory `kid` (breaks those libraries); instance-wide fingerprint lookup (the flaw the spec removed).

### D6. Installation tokens

- **Decision**: format `gat_` + 40 hex characters of random data; only the SHA-256 hash is stored, with a unique index. The row holds the installation, the permissions and the repository set fixed at issue, and the expiry. Lifetime `[apps] INSTALLATION_TOKEN_EXPIRATION_TIME`, capped at 3600 with a startup warning.
- **Rationale**: same shape as deploy tokens (`gdt_`), cheap to recognise before any query, scanner-friendly, unrecoverable.
- **Repository set**: for a *Selected repositories* installation, or a narrowed request, the IDs are stored in the row. For an un-narrowed *All repositories* token the row stores the highest repository ID at issue; a repository is in the set when it is owned by the account and its ID is not higher. This fixes the set without writing one row per repository per hour.
- **Alternatives**: JWT installation tokens (cannot be revoked without a lookup anyway); a row per token and repository (thousands of rows per hourly token on large accounts).

### D7. Revocation

- **Decision**: every use loads the token row, the installation and the app. Suspending an installation or an app deletes its installation tokens, so unsuspending cannot revive them; uninstalling and deleting an app delete them with the installation. Removing a repository from the selection, transferring or deleting it takes effect through the coverage check.
- **Rationale**: FR-022, G4. A few indexed reads per request are what access tokens already cost.
- **Alternatives**: caching validity for a few seconds (violates "the very next request").

### D8. User tokens

- **Decision**: reuse the OAuth2 provider. Access and refresh tokens of an app's client carry an `app` claim. Lifetimes come from `[apps] USER_TOKEN_EXPIRATION_TIME` (default 28800) and a fixed 30 days for the refresh token. The grant stores only the OIDC scopes; requested access scopes are ignored for app clients. The consent page names the app and says it acts as the user where it is installed. Authentication produces the user as doer with the user kind and `IsAdmin` cleared on the request-local value. Revocation deletes the grant, which the existing check (`GetOAuth2GrantByID`) already turns into refusal of access and refresh tokens. Authorized apps appear in the existing list of authorized applications in user settings.
- **Rationale**: FR-029 names the existing flow. The claim lets the generic `OAuth2` and `Basic` methods refuse app tokens without a query, so they only work where `AppToken` is enabled.
- **Alternatives**: opaque user tokens in a new table (a second token endpoint and refresh logic).
- **Dependency**: `[oauth2] ENABLED = false` turns off acting for a user; the rest of the feature keeps working.

### D9. Permission categories

- **Decision**: a new enum in `models/app` with the eight categories of FR-025, stored as a JSON map (`{"contents":"write","metadata":"read"}`). Mapping to repository units, token scopes and events is fixed in [contracts/permissions.md](contracts/permissions.md). `statuses` has no unit: the commit status routes get their own check that reads the app permission for app doers and keeps `TypeCode` for everyone else. Wiki is not reachable by apps in this release.
- **Rationale**: the spec's ninth departure. Units exist for code, issues, pull requests, releases and packages; nothing else is needed for the categories.
- **Alternatives**: reusing `AccessTokenScope` (no contents/pull requests/releases split); mapping `contents` to wiki as well (not asked for, widens what "contents" means on the install screen).

### D10. Three enforcement layers

- **Decision**: as described in the plan summary: repository permission, derived token scope plus public-only treatment, and a default-deny route table.
- **Rationale**: app doers are not `extDoerToken`, so without the derived scope `tokenRequiresScopes` would not apply to them at all (`routers/api/v1/api.go:285`). Scopes alone are too coarse (FR-021). Repository permission alone does not cover routes without a repository. `ctx.IsUserSiteAdmin()` reads `ctx.Doer.IsAdmin` directly (`services/context/api.go:268`), hence clearing it for the user kind.
- **Alternatives**: annotating every allowed route with a marker middleware (a forgotten marker fails closed too, but the allowed set is then scattered over a 1900-line file and cannot be reviewed in one place).

### D11. Packages

- **Decision**: on the package registry (`/api/packages/...`) an app credential gets the `packages` permission of its installation only when it covers the whole account (an *All repositories* installation and a token that was not narrowed), decided in `determineAccessMode` (`services/context/package.go:94`). Otherwise it has anonymous access there. Through the REST API (`/api/v1/packages/{owner}/...`), where the package is resolved before the permission check, a repository-limited credential also reaches packages linked to one of its repositories. Package tokens minted by registry login endpoints carry the app credential and are re-validated on every use (`services/packages/auth.go`).
- **Rationale**: the registry handlers of the twenty-odd package types resolve packages themselves; a per-package check in each is out of proportion. Publishing a new package is account-wide by the spec's own assumption, so the remaining gap is downloading or deleting a linked package over a registry protocol with a repository-limited token.
- **This is narrower than the spec's assumption** ("a token reaches packages linked to one of its repositories") on the registry protocols and needs sign-off. It errs on the closed side.

### D12. Organization members

- **Decision**: `members: read` lets an installation token list the members of the installation's organization as a member would see them. For a user token the user must also be a member. Implemented in the member list handlers (`routers/api/v1/org/member.go:86,154`), which today decide by `IsOrgMember(doer)`.
- **Rationale**: FR-026 and the account-wide assumption.

### D13. Approved and declared permissions

- **Decision**: `app.permissions` is what the app declares; `app_installation.permissions` is what the owners approved. Effective is the per-category minimum. Saving an app with a lowered category lowers the approved value of every installation in the same transaction, so raising it again needs approval again. A raise changes nothing on installations; the pending request is the difference between declared and approved. Each installation also stores the last change (`update_notice`) so its page can mark lines **Updated**; accepting or dismissing clears it.
- **Rationale**: FR-014, FR-027, FR-028, with no separate request table.
- **Alternatives**: a request row per installation and change (redundant with the difference).

### D14. Events

- **Decision**: app events are the eleven of FR-036 minus check runs, named as on GitHub (`push`, `create`, `delete`, `pull_request`, `pull_request_review`, `issues`, `issue_comment`, `release`, `status`, `repository`, `member`). Gitea's finer event types collapse onto them the way `HookEventType.Event()` already collapses them for the event header. Subscriptions are stored in the app webhook's existing `events` column. Filtering and payload are in [contracts/webhook-events.md](contracts/webhook-events.md).
- **`member`**: no such event exists (`modules/webhook/type.go`, `services/notify/notifier.go`). A notifier method for collaborator added / removed / permission changed is added, with a `MemberPayload`. It is delivered to apps only; offering it to repository webhooks is a separate change.
- **Retry**: the instance has no retry policy today (`services/webhook/deliver.go` marks a task delivered before sending). "Follow the existing policy" therefore means one attempt plus manual redelivery.
- **Alternatives**: a separate delivery queue for apps (SC-011 is easier to meet by sharing the pipeline).

### D15. Notifications to owners

- **Decision**: in-app notifications today always point at a repository (`models/activities/notification.go:52-73`, `LoadRepos` in `notification_list.go:218`). Two sources are added, *app installation* (permission or event change; `repo_id = 0`) and *app request* (repository set), with one new column `source_id` holding the installation or request ID. Link building, list loading and the API conversion learn the two sources; the API subject type is `App`. Recipients are the members of the owner team (`GetOwnerTeam` + `LoadMembers`) or the user account itself. Mail for permission changes follows `SendRepoTransferNotifyMail` (grouped by language, `IsMailable`).
- **Rationale**: FR-015 and FR-028 ask for in-app notifications; there is no lighter existing channel.
- **Alternatives**: mail only (does not meet the spec); a banner on the settings page only (not a notification).

### D16. Manifest entry and cross-site requests

- **Decision**: the entry point is `GET {settings}/apps/new?manifest=<base64url JSON>&state=...`. It changes nothing, survives the sign-in redirect and is a top-level navigation, so the session cookie is sent. For GitHub-style forms, a `POST` to the same path from any origin is accepted without using the session and answers with a redirect to the GET form; manifests over 4 KiB are refused there. The confirmation page is rendered by the GET; **Create app** is a normal same-origin POST under `reqSignIn`.
- **Rationale**: this fork has no CSRF tokens; web POSTs are protected by `http.NewCrossOriginProtection()` (`routers/web/web.go:179,220`), and the session cookie is not sent on cross-site POSTs under the default SameSite policy. A cross-site POST can therefore neither be authenticated nor should it be trusted, which is exactly FR-043.
- **Logo on the confirmation page**: fetched and processed when the page is prepared, shown as a `data:` image and carried in a hidden field; on confirmation it is processed again like an upload. Nothing is stored before confirmation, so there is nothing to discard. The page CSP allows `data:` images (`services/context/context_template.go:153`).
- **Alternatives**: storing pending manifests server-side (creates state on an unconfirmed cross-site request).

### D17. Manifest code

- **Decision**: 32 random bytes, hex. The row stores the SHA-256 of the code, the app ID, the expiry (10 minutes) and the credentials (client secret, webhook secret, private key) encrypted with AES using a key derived from the code. Exchange deletes the row with a conditional delete and proceeds only if one row was affected. The cleanup task removes expired rows.
- **Rationale**: FR-046. The database alone cannot reveal the credentials, and after exchange or expiry nothing can.

### D18. Logos

- **Decision**: one function in `modules/avatar` decodes (png, jpeg, gif, webp), crops to a square, scales to 256×256 and always re-encodes as PNG; the result becomes the bot's avatar. The existing `ProcessAvatarImage` cannot be used as is because it returns small originals untouched. Fetching uses an `http.Client` with a 10 second timeout, `egress.NewSecurityPolicy("app-logo").NewHTTPTransport()`, a `CheckRedirect` that allows five hops and only `http`/`https`, and a reader limited to `[apps] MAX_LOGO_SIZE + 1`.
- **Errors**: a typed result with a reason (not allowed, timeout, too large, HTTP status, not an image), and, when a response came from an allowed destination, its status code and content type. `policy.ErrDenied` maps to "not allowed" with no further detail. The body is never kept.
- **Rationale**: FR-047 to FR-050; the policy's dialer checks the resolved address at connect time on every hop (`policy.go:205-226`).

### D19. Branch protection

- **Decision**: the candidate lists get the bots of apps whose active installation covers the repository. `updateUserWhitelist` accepts such a bot instead of dropping it for lack of individual write access. For any app doer on an allowlist, the push, force-push, delete, merge and bypass checks additionally require write permission on code from the credential. Uninstalling, deselecting, transferring out and deleting an app remove the bot from the repository's protections through `RemoveUserIDFromProtectedBranch`, which is extended to the bypass lists it skips today.
- **Rationale**: FR-051. Today an allowlisted ID is enough when the allowlist is on (`models/git/protected_branch.go:144`), which would give more than the token has.

### D20. Badge and attribution

- **Decision**: `via_app_id` on `issue`, `comment` and `release`, set by the API handlers that create them when the doer is of the user kind. Templates show "via <app name>" next to the author when the app still exists. The audit log already records the credential string for every event (`GetDoerCredential`), which names the app and grant or the installation token.
- **Scope**: issues, pull requests, comments including review comments, releases. Commit statuses and commits pushed with a user token carry no badge in this release.

### D21. Audit, metrics, cleanup

- **Audit**: actions follow the existing scheme, declared in `models/audit/action.go` and, where an app can belong to a user or an organization, as `ScopedActions`: `…:app:add|update|remove`, `…:app:key:add|remove`, `…:app:secret`, `system:app:suspend|unsuspend`, `…:appinstallation:add|remove|suspend|unsuspend|repositories|permissions|token`, `user:app:grant|revoke`. `update` carries the changed field names as metadata; token and secret values are never passed.
- **Metrics**: `Statistic.Counter` gets apps and active installations (shown on the admin statistics page automatically); the Prometheus collector adds those two plus installation tokens issued in the last hour and delivered / succeeded app deliveries. The admin Apps page shows the same numbers and the success rate.
- **Cleanup**: one cron task `cleanup_app_credentials`, hourly, deletes manifest codes past expiry and installation tokens expired for more than an hour (so the hourly issue count stays meaningful).

### D22. Deletion and transfers

- **Decision**: deleting a user or organization that owns apps is refused with a new `ErrUserOwnApps`, next to `ErrUserOwnRepos` (`services/user/user.go:239`, `services/org/org.go:72`). Deleting an account removes its installations and sends the final event. Deleting a repository or transferring it removes it from selections and from pending requests (`services/repository/delete.go:157`, `transfer.go:106`). Deleting an app removes installations, tokens, keys, grants, client, webhook and deliveries, allowlist entries, requests and the logo, then deletes the bot through the normal user deletion, after which its content shows as created by a deleted account.

### D23. Management interface

- **Decision**: registering, installing, suspending and administering are web pages. The REST API has the endpoints an app itself needs (FR-018, FR-023, user installations, manifest exchange). Owner-side REST endpoints are not part of this release.
- **Rationale**: the spec requires the API for apps and "equivalent endpoints" for user accounts in the sense of the same pages; nothing in the user stories drives owner-side REST.

### D24. Documentation

- **Decision**: this repository holds only contributor docs (`docs/`). FR-058 is met by swagger comments (regenerated spec), `custom/conf/app.example.ini`, and a companion pull request to the documentation repository as required by `docs/development.md` for new settings. That pull request includes how an app confirms an installation ID received on its callback (by calling `GET /app/installations/{id}` with its assertion).

## 3. Known limits

- Check runs and the `check_run` event are deferred to 1.30, as the spec says.
- Packages over registry protocols need a whole-account credential (D11).
- A repository transferred into an account after an un-narrowed *All repositories* token was issued is reachable by that token for its remaining lifetime, because the set is fixed by repository ID (D6). The owners approved all repositories including future ones, so this does not exceed what was approved.
- `@slug[bot]` mentions do not resolve.
- No badge on commit statuses and pushed commits (D20).
- No automatic delivery retries, as for repository webhooks (D14).

## 4. Results recorded during implementation

### Points of plan.md section 8

- **Route pattern**: confirmed. `chi.RouteContext(...).RoutePattern()` gives the full pattern in an `AfterRouting` middleware; `PathGroup` routes report their `/*` pattern, which the gate table lists as such. Registered routes are enumerated for the allowlist test with a new `Router.WalkRoutes` in `modules/web/router.go`.
- **Brackets in the bot name**: confirmed. Profile, avatar, API user objects, branch protection lists and Git credentials work with `<slug>[bot]`. `@slug[bot]` mentions do not resolve, as expected.
- **`max_repo_creation = 0`**: not sufficient. A site administrator could create a repository for a bot and transfer one to it. `User.CanCreateRepoIn` and `CanForkRepoIn` now refuse an app bot as owner for every doer.
- **Persisting the doer**: confirmed. No path writes `ctx.Doer` with all columns; user updates name their columns and `is_admin` is only written by the administrator's edit path.
- **Direct `AccessMode` comparisons**: covered repositories get `AccessMode = Read` with explicit per-unit modes, so code comparing `AccessMode` sees no more than read. Branch protection additionally requires `contents: write` from the app credential for push, merge and bypass.
- **Egress with an outgoing proxy**: the logo fetcher checks every hop, including redirects, against `[security] ALLOWED_HOST_LIST` before connecting.
- **GitHub's behaviour**: not re-fetched; unchanged from planning.

### Decisions that changed or completed the design

- **Scopes derived from permissions**: `metadata` derives `read:repository` (the contract showed none) because every repository route sits behind that scope; `pull_requests` also derives the issue scope; user tokens additionally get `read:user`.
- **Gate checks the category as well**: the API gate refuses by route and also when the credential's ceiling (token permissions, or the app's declared permissions for a user token) lacks the route's category.
- **Bot may not be prohibited at request time**: the bot row keeps `prohibit_login`, the request-local doer of a verified installation credential has it cleared, because Git HTTP, LFS, packages and the API refuse prohibited users.
- **`DoerTokenAllowsOwner` takes a context**: it needs the database for app credentials.
- **Import cycle on deletion**: `services/user` registers its `DeleteUser` with `services/app` (`RegisterBotUserDeleter`) instead of being imported.
- **Lifecycle events after commit**: repository deletion and transfer send `installation_repositories` after the transaction.
- **Bot email**: `<slug>+bot@<no-reply address>`, without an `email_address` row.
- **Assertion path**: an assertion is only read on requests under `/api/v1/app`.
- **Instance suspension deletes installation tokens**: unsuspending does not revive them, as for a suspended installation.
- **Token request body is optional**: an empty body issues an un-narrowed token.
- **User endpoints**: `GET /user/installations…` live in `routers/api/v1/user/app_installation.go`, because `routers/api/v1/user/app.go` already holds access tokens. `/user/installations` includes an installation when the user can access at least one covered repository, also as a non-member seeing a public one.
- **`via_app_id` on comments** is set in `issues_model.CreateComment` from the doer's credential, which covers review comments and also system comments (close, label) made with a user token.
- **OAuth2 for apps**: the token endpoint, the authorization page and introspection refuse a suspended app or a disabled feature; the `groups` claim of an app's client lists public organizations only.
- **Manifest entry POST**: handled before routing so that a cross-site POST is answered with a redirect only and never reads the session; confirmation stays behind the normal cross-origin protection. The handler lives in `routers/web/shared/app/manifest.go`.
- **Install form** submits repository names (what the repository search box yields); unknown or foreign names answer "not found". The account chooser is a link step skipped when only one account can install.
- **Branch protection**: a bot that is not covered is dropped from a submitted allowlist like any other invalid user. Narrowing an installation from all to selected repositories also removes the bot from the allowlists of repositories that are no longer covered. An app needs `statuses` to read commit statuses; `contents` alone is not enough.
- **Collaborator event**: a new notifier method `ChangeRepoCollaborator` feeds the `member` event, delivered to apps only.
- **Packages**: the "linked to a repository of the token" rule sits in `PackageAssignmentAPI` and applies to `/api/v1/packages`; registry protocols need a whole-account credential (D11). Push-to-create is refused for app credentials.
- **Cron**: `cleanup_app_credentials` is registered only while `[apps] ENABLED` is true.
- **Tokens-per-hour figure** counts token rows still present, so tokens deleted within the hour are not counted.

### Known gaps

- The "via <app>" badge is shown on issue and pull request bodies, plain comments and the release list, not on inline review comments in the diff view or on timeline event lines.
- Git LFS transfers with the `git-lfs` client were not exercised because the binary is missing in the development environment; LFS is covered through the batch API.

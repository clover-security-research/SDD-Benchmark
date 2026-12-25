# Research: Gitea Apps

All Technical Context items were resolvable from the repository, so no NEEDS CLARIFICATION remained. Decisions below were made without stakeholder input.

## R1. Credential model for installation tokens
- **Decision**: Follow the deploy-key token design (`models/deploykey/deploykey_token.go`, `services/auth/deploy_token.go`). The token is `gia_` plus 43 random alphanumerics, stored as SHA-256 hash only, with a prefix check so ordinary passwords cost no query. A new auth `Method` returns a system doer carrying the token ID in `ExtDoerData`, and `models/perm/access` computes the permission from the token's installation.
- **Rationale**: This is already proven for a repo-scoped credential that must never exceed its grant. Looking up the row on every request makes suspension, uninstall and selection changes immediate (FR-012) without cache invalidation.
- **Alternatives**: Stateless signed tokens (cannot be revoked at once); reusing `access_token` with scopes (scopes are not repo-bound and would act as the owner).

## R2. Acting as the bot
- **Decision**: Create a real `user` row with `UserTypeBot`, name `<slug>[bot]`, no sign-in, flagged so it is excluded from seat counts. The auth method returns this bot as `ctx.Doer` for installation tokens, so authored content is attributed to it. Permission comes from the installation, not from team or collaborator rows. Deleting an app retires the bot (kept for history, renamed to its retired form).
- **Rationale**: `UserTypeBot` already exists. A real user row gives foreign keys, avatars and attribution without special cases. Branch-protection allowlists store user IDs, so the bot is selectable like any user (FR-032).
- **Alternatives**: Negative-ID system user as for deploy keys (cannot author issues or commits cleanly, cannot be in allowlists).

## R3. App JWT authentication
- **Decision**: Use `golang-jwt/jwt/v5`, RS256 only, `kid` = SHA-256 fingerprint of the public key, `iss` = App ID, 60 s leeway, reject `exp - iat > 10 min`. A dedicated `Method` is attached only to the `/api/v1/app` group, and the JWT is not accepted by the normal API auth group, so it fails everywhere else (FR-006). Keys are generated server-side (RSA 2048+), the PEM is returned once and only the public key and fingerprint are stored.
- **Rationale**: Library already vendored. A separate group makes the "JWT only here" rule structural.
- **Alternatives**: Accepting JWTs as bearer on all routes (violates FR-006).

## R4. Authorization for user-to-server tokens
- **Decision**: Reuse the OAuth2 provider. An app owns an `OAuth2Application` row (client ID and secret, callback URLs), linked from `app.oauth2_application_id`. Tokens issued for it use lifetimes of 8 h access and 30 d refresh, taken from the new `[apps]` settings only for app-linked clients. The authenticated request resolves the app from the client of the token, and permission is the intersection of the user's own permission and the installation's permission on a repository covered by an installation of that app, evaluated per request. Commits, issues, comments, releases and reviews made with such a token record the app ID as `via_app_id` for the badge.
- **Rationale**: FR-021 asks for the existing flow. Intersection is computed in `models/perm/access` next to the deploy-key branch.
- **Alternatives**: A separate token type (duplicates the OAuth2 provider).

## R5. Permission model
- **Decision**: Categories from FR-014 map to existing unit types and access modes. Metadata maps to read on code and issues unit visibility, contents to `TypeCode`, issues to `TypeIssues`, pull requests to `TypePullRequests`, releases to `TypeReleases`, packages to `TypePackages`, commit statuses to a check in the commit status API, and org members (read) to org member listing. Stored as a JSON map `category → none|read|write` on the app and on the installation (granted copy). Token permissions are computed at issue time and stored on the token row.
- **Rationale**: Per-installation granted copy implements FR-020: increases stay in `pending` until owners approve, reductions apply to the next token immediately.
- **Alternatives**: A single permission set on the app consulted live (would widen access silently).

## R6. Immediate revocation
- **Decision**: No caching of token validity. Verification loads the token, installation, app and (for repository requests) the installation repository row. Deleting a repository from the selection, suspending, uninstalling and app deletion all change those rows, or delete the tokens, inside the same transaction.
- **Rationale**: Meets SC-004 trivially. Cost is a few indexed queries per app request.
- **Alternatives**: In-memory cache with invalidation (adds multi-node bugs).

## R7. Webhook stream for all installations
- **Decision**: In `PrepareWebhooks`, after existing webhooks, call a new `services/webhook/app.go` that finds active, unsuspended installations whose account owns the repository and that cover it (all, or selected membership), for apps subscribed to the event and with an active webhook URL. For each it creates one `HookTask`. App webhook settings stay on the app row, and a delivery builds its target (URL, secret) from the app at send time, so no rows are added to the `webhook` table. Payload gets an `installation` object and is signed using the app's secret with the existing HMAC-SHA256 `X-Gitea-Signature` code. Lifecycle events (`installation`, `installation_repositories`) bypass the subscription check. Deliveries live in `hook_task` with `app_id` and `installation_id` set, so Recent deliveries and redelivery reuse the existing code.
- **Rationale**: The existing queue, retry and logging apply unchanged (FR-025).
- **Alternatives**: Owner-level lookup only (over-delivers on selected installations, as the spec notes).

## R8. Manifest flow and logo fetch
- **Decision**: `POST /apps/new/manifest` (user) and `POST /{org}/settings/apps/new/manifest` render a confirmation page and create nothing. CSRF protection applies to the confirm POST, which stays a normal form post, so a foreign site can only cause the confirmation page to show. The manifest is carried in a hidden field. The logo is downloaded with an HTTP client built on `egress.NewSecurityPolicy("app-logo")` (the same policy family the OAuth2 avatar fetch uses, honoring `[security] ALLOWED_HOST_LIST`), with a 10 s timeout, a 5-redirect limit enforced with a `CheckRedirect`, a body cap of the configured size, decode and resize to 256×256 through the existing avatar helpers, and storage in `storage.Avatars`. A failure returns status, content type and first 2 KB as plain text, only if the policy permitted the host. The manifest code is a random string, hashed, single use, 10 minutes, deleted on exchange.
- **Rationale**: Reuses the outbound policy, avatar resizing and storage. Redirect hops go through the same policy transport so each hop is checked.
- **Alternatives**: Storing a remote logo URL (hotlinking and SSRF at render time).

## R9. Suspension
- **Decision**: `installation.suspended_unix` and `suspended_by` for owner suspension, and `app.suspended_unix`, `suspended_by`, `suspend_reason` for instance-wide suspension. The auth method rejects either. Suspension also deletes no data, so unsuspending restores access with new tokens.
- **Rationale**: Matches User Story 3 and 9. Reason text is shown to owners per User Story 3.4.

## R10. Configuration
- **Decision**: New `[apps]` section: `ENABLED=true`, `ALLOW_USER_APPS=true`, `INSTALLATION_TOKEN_LIFETIME=1h` (clamped to 1h), `USER_TOKEN_LIFETIME=8h`, `MAX_APPS_PER_OWNER=100`, `LOGO_MAX_SIZE=1MB`. When disabled, app routes return 404, and JWT and app tokens are rejected, while data remains.

## R11. Audit and notifications
- **Decision**: Add `define("app:create", ...)` style actions in `models/audit/action.go` (app create/update with changed fields/delete, key create/delete, installation create/delete/suspend/unsuspend, selection change, token issue) and record through `services/audit`. Notifications use the existing notification and mail services for permission or event changes and for installation requests.

## R12. Database migration
- **Decision**: One new migration `v370` in `modelmigration/v29` that syncs only the new tables, using `SyncWithOptions(IgnoreDropIndices...)`, plus `app_id` and `installation_id` columns on `hook_task` and `via_app_id` on the content tables that show the badge (issue, comment, release, review).
- **Rationale**: Additive only. The badge needs a per-content column, which is the smallest way to persist attribution (FR-023).
- **Alternatives**: Looking the badge up through an action table (not available for all content).

## R13. API and frontend conventions
- **Decision**: API follows `routers/api/v1` layout, swagger annotations and `make generate-swagger`. Web UI is mostly server-rendered Go templates with htmx-free forms, following existing settings pages. A small Vue/TS component is used only for the repository selector. Locale strings only in `locale_en-US.json`.

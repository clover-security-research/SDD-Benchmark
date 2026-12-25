# Research: Gitea Apps

No NEEDS CLARIFICATION remain. Decisions below were made without human input and follow the spec's assumptions.

## R1. Prior art
- **Decision**: Follow GitHub Apps for shape (App ID, JWT assertion, installation tokens, `<slug>[bot]`, manifest flow with code conversion, `installation` payload field, user-to-server tokens). Differ where the spec says so: suspension is immediate, permission expansion needs approval, user tokens use min(user, installation).
- **Rationale**: Familiar to developers, proven model. GitLab has no equivalent installable-app concept (it uses project/group access tokens), so those are not a base.
- **Alternatives**: Per-repo bot tokens like GitLab (no installation review, no event stream); fine-grained PATs (out of scope).

## R2. Bot account representation
- **Decision**: A real `user` row with a new `UserTypeBot`, name `<slug>[bot]`, no login, not counted in seat or user limits, hidden from the admin user list. Kept (deactivated) after app deletion; slug reserved in a table of used slugs.
- **Rationale**: Authorship (issues, commits, comments) keys on `user.id`; protected-branch allowlists take user IDs. `[` `]` need an allowed-name exception only for this type.
- **Alternatives**: Negative-ID virtual user like `ActionsUser` (breaks foreign keys and authorship history, no allowlists).

## R3. Assertion verification
- **Decision**: `golang-jwt/jwt/v5` with `WithValidMethods(["RS256"])`, require `exp`/`iat`, `exp-iat ≤ 10 min`, leeway 60 s; `kid` selects the stored key by fingerprint (SHA-256 of the DER public key); reject when the key's `app_id` differs from `iss`. Same error for unknown app and unknown key. Keys: server generates RSA 2048+ keypair, returns PEM once, stores public half only.
- **Rationale**: Library already vendored; matches FR-007 and the key-theft edge case.
- **Alternatives**: Accept user-uploaded public keys (extra surface, not required).

## R4. Token format and storage
- **Decision**: Opaque random tokens with a prefix, stored as a salted SHA-256 hash plus last-eight, in `app_token` rows (kind installation or user). Validation loads token → installation → app and checks expiry, installation active, app not suspended, Apps enabled. Permissions and repository set are resolved from the installation at request time, intersected with the token's recorded narrowing.
- **Rationale**: FR-010/SC-003 need instant revocation of already-issued tokens, including on repository removal. A per-request DB check gives that with no cache. Reductions by app owner apply from next token per FR-010, so the token stores a permission snapshot taken at issue, intersected with live installation state (suspension, selection) at use.
- **Alternatives**: Stateless signed tokens (cannot revoke); in-memory revocation cache (not safe across multiple instances).

## R5. Permission evaluation
- **Decision**: New `GetAppTokenRepoPermission` in `models/perm/access`, mirroring `GetActionsUserRepoPermission`. It maps categories to units/modes: contents→code, issues→issues, pull requests→pulls, releases→releases, packages→packages (package registry checks owner scope), commit statuses→code-level status write, metadata→read. For user tokens the result is the per-unit minimum of the user's own permission and the installation permission, and the repository must be covered and visible to the user. Admin, token, app and settings routes reject app tokens via the existing token scope/route guards.
- **Rationale**: Reuses a proven integration point; central enforcement covers API, Git HTTP, LFS and packages (FR-009).

## R6. Auth Method integration
- **Decision**: Add `services/auth/app.go` implementing `Method`, registered in `services/auth/auth.go` next to `OAuth2` and `Basic`. It recognises app token prefixes in Bearer/Basic/query token positions, returns the bot or acting user and stashes app-token metadata in the data store for context loading. `/app` endpoints use a separate JWT middleware and no session.
- **Rationale**: Matches how Actions tokens are plugged in (`basic.go`, `oauth2.go`).

## R7. User tokens (act on behalf of user)
- **Decision**: Reuse the OAuth2 authorization-code flow. An App owns client ID/secret stored as an `OAuth2Application` row flagged with `app_id`, so `/login/oauth/*` works unchanged; issued grants are tagged and the access token is an `app_token` of user kind (8 h) with a 30-day refresh token. Revocation in "authorized apps" deletes the grant and tokens.
- **Rationale**: Avoids a second consent implementation; plain OAuth2 applications and PATs stay unchanged (FR-034).
- **Alternatives**: Separate flow (duplicates redirect URI and PKCE logic).

## R8. "via <app>" badge
- **Decision**: Store `app_id` on issues, comments, releases and reviews and show the badge in templates; API commits record the app in commit metadata kept in the action/push record, not in the Git object.
- **Rationale**: Keeps Git objects standard. Badge is display-only.

## R9. Events and webhooks
- **Decision**: In `services/webhook`, after repository webhooks are prepared for an event, query active installations covering the repository whose app subscribes to the event and whose approved permissions include the event's category; create one `HookTask` per installation using the app's URL and secret (HMAC signature header as for repository webhooks), with added `installation: {id, account}`. Reuse the queue, retries, egress policy and delivery history; `HookTask` gains `app_id` and `installation_id` for Recent deliveries and redelivery. Lifecycle events bypass subscription filters.
- **Rationale**: Honors FR-022 with minimal new delivery code.

## R10. Approval of expanded permissions
- **Decision**: App holds `permissions`/`events` (desired). Installation holds `approved_permissions`/`approved_events`. Diff of desired vs approved defines the **Updated** lines; owner approval copies desired to approved and records an audit event. Reductions are applied to approved immediately (intersection) on app save.
- **Rationale**: Simple, no separate pending table; expansion cannot silently apply.

## R11. Manifest and logo fetching
- **Decision**: Manifest is POSTed to `/-/apps/manifest` and `/-/orgs/{org}/apps/manifest` (CSRF-exempt for the cross-site post only, creation itself requires CSRF-protected confirm). Parsing validated server-side and shown on a confirmation page; logo fetched with `modules/egress` policy on each hop, 10 s timeout, 5 redirects, size limit setting, decoded and resized to 256×256 PNG via existing image helpers, stored with `modules/storage`. Confirm creates app, key and a `manifest_code` row (random code, hashed, private key encrypted with `setting.SecretKey` helper), expiring in 10 minutes; exchange endpoint deletes the row on use. Echoed values are escaped by templates.
- **Rationale**: Held private key must exist until exchange, so it is encrypted at rest and purged by cron on expiry (spec edge case).

## R12. Testing strategy
- **Decision**: Model unit tests for permission math, expiry and key rules; one integration test per user story using fixtures; webhook fan-out test; migration test; one e2e for install flow. Time controlled with `timeutil.MockSet`, no sleeps.
- **Rationale**: AGENTS.md asks for fewest, fastest tests.

## R13. Settings, audit, metrics
- **Decision**: New `[app]` section: `ENABLED`, `ALLOW_USER_REGISTRATION`, `INSTALLATION_TOKEN_LIFETIME` (cap 1h), `USER_TOKEN_LIFETIME`, `MAX_APPS_PER_OWNER` (100), `LOGO_MAX_SIZE` (1 MB). Audit actions added with `define(...)` in `models/audit/action.go` and recorded through `services/audit`. Metrics added to the existing Prometheus collector; "machine users deactivated" is a counter incremented when an admin deactivates a user whose name matches an installed app's bot-replacement note (manual tag set on deactivate), documented as best-effort.
- **Rationale**: Follows existing settings and audit conventions. The metric definition is the only soft area; kept minimal.

## R14. Large selections
- **Decision**: "all" installs store a flag only; "selected" uses `app_installation_repo(installation_id, repo_id)` with unique index and paginated UI and API (`/installation/repositories`).

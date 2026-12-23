# Research: Gitea Apps

## Decisions

### Add an app domain separate from OAuth2 applications

**Decision**: Create app-specific models and service logic. Reuse the existing user record for the app bot, but link it explicitly to one app and keep its bot type, prohibited interactive login, and no-seat behavior. Keep existing `OAuth2Application`, grants, and token behavior independent.

**Rationale**: Gitea already resolves bot users and attaches credential metadata through `User.ExtDoerData`. Existing OAuth applications have a different client, grant, and consent model. Reusing that table would blur their semantics and risks changing behavior the spec explicitly preserves. No seat-accounting subsystem was found in the reviewed code; the app bot must therefore follow existing bot identity behavior and be verified against any deployment-specific seat accounting during implementation.

**Alternatives considered**: Treat an app as a normal OAuth2 application (does not supply an installation identity or repository-selection grant); create a new user type (duplicates bot behavior and widens user-model changes); represent each app as an ordinary machine user (does not meet the identity and seat requirements).

**Local evidence**: User types and login restrictions are in `models/user/user.go` and `services/auth/signin.go`. Personal and OAuth token resolution is in `services/auth/basic.go` and `services/auth/oauth2.go`; token identity is carried in `models/user/user_extdata.go`. OAuth application, grant, and authorization-code persistence is in `models/auth/oauth2.go` and provider routes/services are under `services/oauth2_provider/` and `routers/web/auth/`.

### Use separate app, installation, and user authorization grants

**Decision**: Model an app registration separately from its installations and from individual user authorizations. Store each installation's approved repositories, current permission grant, suspension state, and account owner. A user authorization is valid only for the intersection of repositories covered by active installations and repositories readable by that user.

**Rationale**: GitHub Apps distinguish app identity from installation identity and user authorization; the installation token can be narrowed by repository and permission. This aligns with FR-012–020 and avoids broad OAuth scopes granting access unrelated to an installation. GitLab's OAuth application model remains useful for the standard authorization-code and refresh flow, but it does not provide the spec's installation-specific identity by itself.

**Alternatives considered**: Reuse personal access token scopes (not repository-installation aware); encode the whole grant in an untracked stateless token (cannot promptly revoke tokens or reject uninstalled installations); use one app/user grant model for both app and installation credentials (confuses independent and user-attributed actions).

**Prior art**: GitHub's app JWT and installation access token flow supports short-lived app authentication and narrowing a token to repositories and permissions already granted to an installation ([JWT guidance](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/obtaining-a-json-web-token-jwt-for-a-github-app), [installation token API](https://docs.github.com/en/rest/apps/apps?apiVersion=2026-03-10&apiVrsion=2022-11-28)). GitHub App user tokens use the intersection of user access and app installation access ([user token guidance](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app)). GitLab supports the authorization-code and refresh-token pattern for OAuth applications ([OAuth provider](https://docs.gitlab.com/integration/oauth_provider/), [OAuth API](https://docs.gitlab.com/api/oauth2/)).

### Give app user authorization its own client credentials

**Decision**: Each app has a unique OAuth `client_id` and a generated client secret used only for the existing authorization-code/refresh token exchange. Display the client secret once at app creation or manifest conversion, persist only its one-way hash, and provide owner-triggered rotation. Keep it separate from signing keys and the webhook secret.

**Rationale**: Gitea's existing OAuth provider authenticates a confidential client with a client ID and secret; FR-019 requires an existing authorization-code flow, while GitHub App prior art similarly uses client credentials for user access tokens. The app JWT/private key remains dedicated to app identity and installation credentials.

**Alternatives considered**: Reuse a signing key as an OAuth client secret (mixes protocols and key rotation); accept a client ID without secret for every app (permits client impersonation and diverges from the current confidential-client flow); route user authorization through the existing OAuth2 application record (does not retain app and installation identity).

**Prior art**: GitHub's user-token endpoint requires the app's client ID and client secret ([user-token exchange](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app)); its guidance separates private keys used for app/installation authentication from client secrets used for user tokens ([credential best practices](https://docs.github.com/en/apps/creating-github-apps/about-creating-github-apps/best-practices-for-creating-a-github-app)).

### Use signed app assertions and tracked opaque access credentials

**Decision**: Validate app JWT assertions using an active app public key, with a maximum ten-minute lifetime, and issue short-lived opaque bearer credentials for installations and user authorizations. Store only salted hashes of issued bearer tokens, plus expiry, issuance context, narrowed permissions/repositories, and revocation state. At request authentication, resolve the credential and check current global feature/app/installation state; allow an already-issued token to continue during suspension until expiry, but reject it immediately after uninstall or explicit credential revocation. Global feature disable rejects all app credential authentication.

**Rationale**: The spec requires immediate key removal, explicit revocation, immediate uninstall rejection, and a bounded grace period for suspension. A hashed record provides these controls while the signed app assertion provides app identity without a long-lived bearer secret. Token authentication can be added at the existing auth seam, with grant metadata placed in the doer context.

**Alternatives considered**: Store raw bearer tokens (unnecessary exposure if the database is read); rely only on signed installation JWTs (requires online state checks anyway and is harder to revoke individually); invalidate all credentials immediately on suspension (contradicts the stated expiry grace period).

**Local evidence**: `models/auth/access_token.go` hashes stored credentials and resolves them through a token lookup; `services/auth/basic.go` and `services/auth/oauth2.go` are the HTTP bearer/basic auth seams. `routers/private/serv.go` and `routers/private/hook_pre_receive.go` carry authentication context through Git receive hooks.

### Require approval for permission increases; apply reductions immediately

**Decision**: Treat app-requested permissions and installation-approved permissions as separate values. A permission increase becomes a pending installation update until an account owner approves it; a reduction applies immediately to new credentials. Existing credentials retain their issued permission subset until expiry, except after revocation/uninstall. Event subscription changes do not widen repository permissions and apply immediately with owner notifications.

**Rationale**: Install owners make the access decision in FR-009, and an app owner must not silently expand an existing installation grant. This is also GitHub's behavior: added permissions require each installation owner to approve, while removed permissions take effect immediately ([GitHub permission changes](https://docs.github.com/en/apps/maintaining-github-apps/modifying-a-github-app-registration)). It fits FR-025's notification and changed-item indicators.

**Alternatives considered**: Automatically grant every new permission to every installation (bypasses owner consent); freeze app-level permissions forever after install (prevents expected app evolution); invalidate all current credentials on any permission change (not required and conflicts with the explicit expiry allowance).

### Reuse shared authorization services across protocol surfaces

**Decision**: Carry an app credential kind, installation/user authorization IDs, and narrowed grant in `ExtDoerData`. Extend shared permission checks to intersect the app grant with the target repository and requested operation. Call this enforcement from API v1, Git over HTTP, LFS, and package access. Extend status/check authorship and branch protection allowlists through existing user identity mechanisms.

**Rationale**: The authentication paths differ across Gitea. Centralizing grant semantics avoids endpoints implementing separate interpretations while retaining explicit integration points for each transport. Existing token scopes and package/repository guards provide extension seams.

**Alternatives considered**: Enforce only in API middleware (would leave Git/LFS/package paths outside the grant); duplicate app permission checks per handler (drifts and risks bypasses); translate app credentials into full-access user tokens (widens access).

**Local evidence**: API token checks are registered in `routers/api/v1/api.go`; repository permission checks are in `services/context/permission.go`; LFS auth is in `services/lfs/server.go`; packages use `services/context/package.go` and package routes. Protected-branch rules live in `models/git/protected_branch.go` and `routers/web/repo/setting/protected_branch.go`. Statuses are in `models/git/commit_status.go`.

### Extend the webhook queue while retaining app delivery history

**Decision**: Add app-wide event selection and installation-aware payload mapping in `services/webhook`. Queue deliveries asynchronously using the existing webhook delivery worker. Persist app delivery status, request/response details, payload, event, and installation identity in app-scoped delivery records so app owners can inspect and retry them. Sign the exact transmitted body with HMAC-SHA256 and use `X-Hub-Signature-256`; keep Gitea's `X-Gitea-Delivery` and `X-Gitea-Event` headers.

**Rationale**: Existing `models/webhook/hooktask.go` and `services/webhook/` already implement queued requests, history, redelivery, and GitHub-compatible signature headers. App-level global subscriptions and lifecycle events need an app-owned delivery history and an installation field; they should not be disguised as repository hooks.

**Alternatives considered**: Send synchronously in repository event handling (couples event latency to remote endpoints); reuse repository webhook rows without app identity (cannot express one app subscription across installations); create an independent worker stack (duplicates retry and delivery infrastructure).

**Prior art and local evidence**: GitHub includes installation identity in app webhook events and supports owner-triggered redelivery ([GitHub webhook API](https://docs.github.com/en/rest/apps/webhooks)). Gitea already emits delivery, event, SHA-1, and SHA-256 signature headers in `services/webhook/deliver.go` and stores request/response history in `models/webhook/hooktask.go`.

### Use instance egress policies for logo retrieval and webhooks

**Decision**: Retrieve logos and deliver webhooks through the existing egress policies, not a raw default HTTP client. Enforce at most five logo redirects, ten seconds total time, one megabyte by default, image decode/resize to 256-by-256, local storage via Gitea's storage abstraction, and bounded response samples on failure. Redacted manifest validation must never echo secret values.

**Rationale**: FR-007 explicitly permits internal artifact hosts only when instance outbound protections permit them. The existing `modules/egress` policy checks resolved addresses at connect time; `modules/httplib` supplies request clients. The established webhook egress policy also protects remote deliveries.

**Alternatives considered**: Use a third-party image URL directly (hot-linking and changed content); fetch with `http.DefaultClient` (does not apply Gitea's egress policy); reject all internal hosts (breaks an explicit allowed-use case).

**Local evidence and prior art**: `modules/egress/` includes outbound policy construction and DNS-rebinding-resistant dial checks; `modules/egress.NewWebhookPolicy` configures webhook egress. GitLab similarly documents outbound-request filtering for webhook calls ([GitLab outbound request controls](https://docs.gitlab.com/security/webhooks/)).

### Make the replaced-machine-user metric explicit

**Decision**: Add an optional, site-admin-managed `replaced_bot_user_id` association to an app. The replacement metric counts distinct deactivated bot accounts linked to apps that have an active installation. Do not infer replacements by username, email, or app slug.

**Rationale**: FR-029 asks for this aggregate, but the spec defines neither a matching algorithm nor an existing machine-user marker. An explicit association gives administrators an auditable, reversible definition and avoids false matches.

**Alternatives considered**: Guess by username or email (unreliable and potentially links unrelated identities); count every deactivated bot (does not establish replacement by an app); omit the metric (does not meet FR-029).

### Keep feature controls in Gitea's configuration system

**Decision**: Add an `[apps]` setting section with Apps enabled by default, user registration enabled by default, a 100-app owner limit, installation/user/refresh credential lifetime caps of one hour/eight hours/30 days, and logo timeout/size defaults of ten seconds/one megabyte. Validate values against the spec's maximums when loaded. Use Gitea's existing dynamic system-config setting mechanism for the administrator's enable/disable control, and document configuration in `custom/conf/app.example.ini` and the external configuration cheat sheet.

**Rationale**: The feature needs both operator-configurable limits and a runtime site-admin switch. `models/system/setting.go`, `modules/setting/config`, and `routers/web/admin/config.go` already support dynamic config values and audited updates; `docs/development.md` requires the example INI plus user-facing configuration documentation.

**Alternatives considered**: Hard-code the limits (does not meet configurable requirements); add another settings persistence subsystem (duplicates existing config behavior); make app enablement a restart-only switch (less direct than the required administrator control).

### Store measurements from durable domain records

**Decision**: Provide aggregate counts in the Apps administration page from app, installation, credential issuance, delivery, and explicit replacement records. Retain token issuance timestamps and delivery success outcomes long enough to calculate the hourly and success measures, then apply bounded retention cleanup.

**Rationale**: The spec asks for instance-level aggregate measures and does not require a separate analytics system. Durable records support both the user-visible measures and security audit investigation.

**Alternatives considered**: Add a metrics database (unneeded new infrastructure); keep only in-memory counters (lost on restart and unavailable across nodes); derive hourly issuance from currently valid credentials (misses credentials that expired during the hour).

## Repository guidance reviewed

- `docs/guidelines-backend.md`: package boundaries, XORM and transaction behavior, typed API/Swagger requirements.
- `docs/guidelines-frontend.md`: Go template/Vue division, Vue 3 conventions, `tw-*` styles, safe DOM practices.
- `docs/testing.md`: unit, integration, migration, Vitest, and e2e test conventions.
- `docs/development.md`: configuration, migration, API generation, and development workflow.
- `docs/guidelines-refactoring.md`: scope and compatibility expectations.
- `make help`: available development targets, including formatting, lint, backend/frontend tests, integration tests, and e2e.

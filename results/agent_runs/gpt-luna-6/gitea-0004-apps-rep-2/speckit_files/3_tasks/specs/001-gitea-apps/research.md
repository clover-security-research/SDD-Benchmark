# Research: Gitea Apps

## Decisions

### Keep a distinct app domain and use the current Gitea stack

**Decision**: Add focused app models and services under models/app and services/app. Use Go, chi routes, XORM, the existing JWT library, the existing OAuth provider, Go templates, Vue/TypeScript, and existing storage and queue systems. Do not add a new dependency.

**Rationale**: The backend guide requires dependency flow from routers to services to models to modules. Existing app-like and token features already follow this shape. The project has Go 1.27, XORM, and github.com/golang-jwt/jwt/v5.

**Alternatives considered**: A separate service or new framework would add deployment and dependency boundaries without helping the required Gitea authorization checks.

### Give every app a persistent bot user

**Decision**: Create one persistent UserTypeBot user for each app, link it to the app, prohibit login, and preserve the identity for existing activity if an app is removed.

**Rationale**: The user model already supports UserTypeBot. Login paths reject non-individual identities, and user counting limits counts to individual users. Persistent user IDs also fit branch protection allowlists and activity attribution. Internal system actors use synthetic negative IDs and are unsuitable for app identities.

**Alternatives considered**: A synthetic system user cannot provide a distinct persisted identity or be selected in normal user-based access controls. A normal user would be login-capable and counted as a user.

**Prior art**: The Gitea bot-account discussion documents the existing bot type and its login restrictions: https://github.com/go-gitea/gitea/issues/13044. GitLab resource access tokens similarly use non-billable bot users with attributable activity: https://docs.gitlab.com/user/project/settings/project_access_tokens/. GitHub Apps identify installation activity through an app bot identity: https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/differences-between-github-apps-and-oauth-apps.

### Keep app credentials separate from personal access tokens

**Decision**: App private keys sign short-lived RS256 app JWTs. Store only public keys and fingerprints. Issue random opaque installation credentials with a prefix, store salted hashes, and persist a permission/repository grant snapshot and expiry per credential. Load app and installation state during authenticated requests; deny disabled, suspended, removed, expired, or revoked credentials.

**Rationale**: Existing personal access tokens are attached to a user and carry broad category scopes. They cannot encode an installation, a permission map, repository selection, one-hour grant snapshots, or immediate installation suspension. Looking up an opaque credential row supports individual token revocation and snapshot semantics. Checking app and installation state on use gives suspension an immediate effect.

**Alternatives considered**: Reusing personal access tokens would conflate person credentials with app identity and miss repository installation scope. A self-contained signed installation token without lookup or revocation state would not meet immediate suspension and token revocation. Storing private app keys is unnecessary because the app signs its own JWT.

**Prior art**: GitHub Apps use private-key app authentication and short-lived installation access tokens that can be narrowed to a subset of the installation's repositories and permissions: https://docs.github.com/en/rest/apps/apps. Gitea has an open request for GitHub App authentication in mirroring and migrations: https://github.com/go-gitea/gitea/issues/37604.

### Add installation policy to shared authorization boundaries

**Decision**: Attach an app credential context to the request identity, then enforce app permission categories and repository coverage in shared authorization code and the specific API, Git/LFS, package, commit-status, and check-run paths. Maintain one permission-to-operation mapping in services/app and enumerate endpoint coverage in implementation tests.

**Rationale**: Gitea API token category checks, repository permission resolution, Git/LFS access, and package access do not all share one router middleware. A single API middleware check would leave supported operations outside the app permission boundary. Existing ExtDoerData can carry credential identity, but its current PAT/OAuth representation is insufficient for app permissions and installation repository coverage.

**Alternatives considered**: Treating an app bot as a regular repository member or translating app grants into PAT scopes would not enforce the installation's repository selection or all permission categories. Replacing existing permission logic would risk changing current PAT and OAuth behavior.

### Reuse OAuth user authorization while constraining app grants

**Decision**: Reuse the existing OAuth authorization screen, authorization-code mechanics, callback validation, JWT access tokens, and refresh-token lifecycle. Associate the authorization with an app and enforce the intersection of the user's repository access, active installation coverage, and the installation permission grant. Keep the required eight-hour access and 30-day refresh limits specific to app user authorization.

**Rationale**: Gitea already implements OAuth applications, grants, exact redirect URI validation, authorization codes, token responses, and refresh. However, current grants describe a user and scopes, not an app installation. The app association and request context must supply that missing policy.

**Alternatives considered**: Creating a parallel OAuth protocol would duplicate existing consent UX and token handling. Treating the app as a regular OAuth2 application without extra constraints would grant access beyond the active installation and violate app attribution.

**Prior art**: GitHub Apps can act independently or on behalf of an authorizing user, and user access is constrained by both the user and app permissions: https://docs.github.com/en/apps/creating-github-apps/about-creating-github-apps/about-creating-github-apps. GitLab OAuth applications are user-delegated, while project access tokens are resource-scoped bot credentials: https://docs.gitlab.com/api/applications/ and https://docs.gitlab.com/security/tokens/.

### Separate app delivery records from repository and user webhooks

**Decision**: Reuse Gitea event payload generation, asynchronous queue patterns, request transport, and outbound egress policy. Add app delivery records with installation context, signed payload, response details, retry/redelivery state, and delivery-time suspension checks.

**Rationale**: Existing HookTask history is tied to repository or owner webhooks. Apps need one endpoint and secret across installations, installation-specific lifecycle events, and a delivery gate for suspended installations.

**Alternatives considered**: Converting all existing webhook records to app installations would expand the change and risk existing repository and user webhook behavior. Sending app deliveries synchronously would bypass the existing queue and retry model.

**Prior art**: GitHub Apps provide centralized webhooks and mandatory installation lifecycle events: https://docs.github.com/en/webhooks/webhook-events-and-payloads. GitLab documents delivery events, retry counts, and webhook event subscriptions: https://docs.gitlab.com/user/project/integrations/webhook_events/.

### Add Check Runs as a first-class app feature

**Decision**: Add a minimal check-run model and API with create/update/read behavior, associate each check run with the app bot, commit, and repository, and expose eligible check names to required-status selection. Retain current commit statuses as a separate supported permission.

**Rationale**: Repository research found commit-status support but no first-class Check Runs model or API. The specification explicitly requires apps to publish check runs and repository owners to require them, which cannot be satisfied by describing statuses alone.

**Alternatives considered**: Mapping check runs to commit statuses loses run lifecycle, app identity, and details needed for check selection. Omitting checks would leave FR-020 and its acceptance scenarios incomplete.

### Store grants and relationships in normalized XORM models

**Decision**: Use relational records for app keys, installations, selected repositories, access credentials, user authorizations, manifest exchanges, installation requests, deliveries, and check runs. Store app permission/event configuration as structured JSON only where the values are configuration sets. Register models through the existing database package and append migrations through the current migration sequence.

**Rationale**: Installation, token revocation, audit history, and repository selection require indexed lookups and stable ownership. The repository supports SQLite, PostgreSQL, MySQL, and MSSQL and uses XORM model registration plus append-only migrations.

**Alternatives considered**: Storing the entire feature in one JSON blob complicates owner checks, revocation, uniqueness, and repository selection. A new database or storage engine would violate existing deployment conventions.

### Use existing settings, audit, and image storage patterns

**Decision**: Add a typed Apps settings group and example configuration entries. Add scoped audit action definitions for app/key/installation/token changes without secrets. Store validated app logos using the existing avatar/object storage path associated with the app bot. Fetch remote logos with a size/time/redirect-limited client using the repository egress policy.

**Rationale**: Gitea has typed settings, scoped user/org/system audit actions, object-backed avatar storage, and egress controls. A remote logo URL is untrusted server-side input, so the same bounded fetch must also prevent access to internal destinations.

**Alternatives considered**: Keeping a remote logo URL would make rendering dependent on third-party availability and would not provide the required image validation. Writing secrets or private keys to audit events would disclose credentials. A default HTTP client would not enforce the egress policy.

### Record public API contracts in Gitea's Swagger 2.0 style

**Decision**: Define app-facing JSON routes in a Swagger 2.0 contract and implement corresponding request/response structs in modules/structs with registration in the existing Swagger generation path. Existing repository API operations remain at their current paths and gain app-aware authorization.

**Rationale**: The backend guide requires Swagger documentation for API routes and follows GitHub API compatibility where appropriate. The proposed app API mirrors the useful app/installation split without changing existing API v1 response shapes.

**Alternatives considered**: OpenAPI 3-only planning artifacts would not match the generated API contract format currently used by this repository.

## Repository Findings

- App and OAuth2 models are in models/auth; personal tokens are salted-hash records in models/auth/access_token.go.
- API authentication is assembled in routers/api/v1/api.go. OAuth credential resolution is in services/auth/oauth2.go; request credential metadata is represented through models/user/user_extdata.go.
- Repository authorization is implemented through models/perm/access. API scope checks, Git HTTP/LFS, and package authorization have separate enforcement paths and all require coverage.
- OAuth authorization, callback checks, codes, grants, and refresh behavior are implemented under models/auth/oauth2.go, services/oauth2_provider/, services/auth/oauth2.go, and routers/web/auth/.
- Webhook models and delivery history are in models/webhook. Event generation, queueing, delivery, and egress-aware transport are in services/webhook.
- Branch protection stores user IDs for actor allowlists, so a persisted bot identity can fit the existing representation. Commit statuses exist; check runs do not.
- Organization ownership can be checked using models/organization. Scoped audit actions are defined in services/audit and models/audit.
- Configuration is typed under modules/setting and documented in custom/conf/app.example.ini. Database changes are registered in modelmigration/migrations.go.
- The repository constitution is an untouched Spec Kit template. The technical gates in plan.md therefore come from the repository development guidance and user-provided AGENTS.md instructions.

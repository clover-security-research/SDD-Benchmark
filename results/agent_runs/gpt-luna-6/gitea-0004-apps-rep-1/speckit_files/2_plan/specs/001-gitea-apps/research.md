# Research: Gitea Apps

## Decisions

### App identity and authentication

**Decision**: Keep App as a separate domain entity rather than an existing OAuth2 application or personal access token. Give each app a `UserTypeBot` account for attribution. App keys hold the public key and metadata; generate an RSA key pair when requested, return the private key once, and never persist it. App-to-instance proof uses an RS256-signed JWT with the app ID as issuer, a key ID, issue time, and an expiry no more than ten minutes after issue. Installation credentials are random opaque bearer tokens stored as hashes, with their installation, permissions, repository set, expiry, and revocation recorded.

**Rationale**: The app identity, installation identity, and user-on-behalf-of identity have different authority and revocation rules. Gitea's access token model already hashes opaque bearer secrets and checks them against persistent records. Gitea's `UserTypeBot` is a distinct attribution identity, cannot represent a normal human account, and `CountUsers` counts individual users only, so bot identities do not consume user seats.

**Alternatives considered**: Reusing personal access tokens would inherit user ownership and personal-token scope semantics. Treating an app as an OAuth2 application would conflate existing OAuth clients with installation-aware app registration. Making credentials self-contained JWTs would make FR-030 immediate credential revocation and issuance audit harder without a persistent revocation lookup.

### Permission and repository enforcement

**Decision**: Attach an app credential context to the authenticated request identity and resolve effective access in the shared repository access layer. For each repository/action, intersect (1) the repository set selected by the installation and credential, (2) the app permission level and credential narrowing, and (3) Gitea's existing repository ACL and unit permission. Add route/action checks for app permission categories that do not pass through repository unit permissions, including package operations and organization-member reads. Use the same effective identity for API, Git-over-HTTP, LFS, and package-registry authentication.

**Rationale**: `models/perm/access.GetDoerRepoPermission` is the common repository permission entry point, but the codebase has distinct protocol handlers for API, Git, LFS, and packages. Existing user permission checks alone cannot enforce an installation's repository set or app permission cap. Mapping app permissions to current Gitea permissions and intersecting them preserves existing ACLs and avoids elevation.

**Alternatives considered**: Enforcing at individual routers would duplicate policy and risk missing a protocol surface. Treating app permissions as Gitea access modes alone does not represent distinct app permission categories or credential narrowing.

**Permission mapping**: Define the app permission catalog and operation-to-permission mapping once in the access layer. Map each operation to the relevant Gitea repository unit/action; compound operations must satisfy every app permission they touch. Resolve read/write as an upper bound and still require the existing Gitea ACL. This handles distinctions such as issue and pull-request APIs sharing underlying repository structures without granting unrelated issue or code permissions. Keep the bot as the actor for branch-protection account allowlists and commit status/check records so existing protection and required-check features can recognize app activity.

### User authorization

**Decision**: Extend the current OAuth2 authorization-code provider to accept app clients while retaining App as a distinct entity and keeping existing OAuth2 applications unchanged. Treat App clients as confidential clients; require the client secret and PKCE for authorization-code exchange. Store user authorizations and hashed access/refresh credentials separately from installation credentials. Use exact registered callback matching, the provider's state/session protections, and its token response conventions. Apply repository access as the intersection of repositories readable by the user and repositories covered by the app's active installations.

**Rationale**: The spec asks for the standard sign-in authorization-code flow and returns client credentials. Gitea already implements OAuth2 authorization and token endpoints, confidential client authentication, PKCE, state handling, callback validation, and user-facing consent. Extending that protocol path avoids introducing a second OAuth server while keeping the app lifecycle distinct.

**Alternatives considered**: A parallel app-specific consent and token protocol would duplicate OAuth behavior. Converting an App into an existing OAuth2Application would collapse separate ownership, app keys, permissions, and installations into the existing OAuth client model. Public OAuth clients are omitted in this release because the spec supplies client credentials and describes a server-side integration identity.

### Runtime instance policy

**Decision**: Persist Apps enablement, user registration policy, per-owner maximum, logo byte limit, installation credential lifetime, and user access lifetime through the existing `models/system` database-backed settings API. The dedicated administrator Apps page changes these values at runtime; defaults are applied when no persisted value exists. Do not add static `app.ini` options for values that administrators are required to change in that page.

**Rationale**: The specification calls for a dedicated administrator page and immediate policy changes. Gitea's `models/system` package persists instance-wide key/value settings and can serve as the runtime source of truth.

**Alternatives considered**: Static `modules/setting` values require an instance configuration edit/restart and conflict with the in-product administration requirement. A second app-specific settings table would duplicate the existing system settings mechanism.

### App registration and manifests

**Decision**: Provide registration and ongoing app management through Gitea's server-rendered owner settings pages. Manifest submission is validated server-side and presented in a preview with the original field values and field-specific errors; confirmation creates the app and yields a random, single-use conversion code. Persist only a hash of the conversion code with an expiry and consumed timestamp. For manifest registration, generate the initial client secret and first RSA key pair during the successful code exchange, storing only their verifier/public key; return app ID/client credentials, webhook secret, and private key once over HTTPS. For direct settings registration, return the initial credentials in the successful creation flow.

**Rationale**: This matches existing Gitea settings patterns and implements the confirmation and single-use requirements without storing a retrievable conversion secret or temporary private key. Validation and creation stay in `services/app` so web handlers do not own business rules.

**Alternatives considered**: Creating an app directly from a manifest without a review page would violate the required confirmation step. Persisting the conversion code in cleartext is unnecessary for matching it during exchange.

### App logos

**Decision**: Import the logo server-side using a dedicated bounded HTTP client: a ten-second total timeout, at most five redirects, a one-megabyte default body limit, response status/content-type reporting, and image decoding before normalization to a locally stored 256×256 image. Validate each redirect target through Gitea's `modules/egress.NewSecurityPolicy("app-logo")` transport so the import follows configured egress policy and cannot bypass destination checks on redirect. Do not render the source URL as an image. Use the existing webhook egress policy for delivery attempts.

**Rationale**: The user-visible requirement calls for a stored normalized copy and diagnostics. Logo retrieval is a server-side outbound request; URL syntax validation alone does not prevent access to internal network services. GitLab's webhook guidance documents this class of outbound request risk and the need for outbound filtering.

**Alternatives considered**: Hot-linking keeps third-party tracking and availability in the page path and contradicts FR-007. Downloading without redirect, timeout, byte, and target controls does not meet the stated requirements or protect the server.

### Slug and bot namespace

**Decision**: Treat the app slug as reserved across both the app directory and Gitea account-name namespace. Registration fails with a slug-specific error if the normalized slug conflicts with an existing account or another App; creating the App and its bot account reserves both names atomically.

**Rationale**: The bot account is named from the slug, while Gitea user and organization names are instance-wide unique. A collision is realistic and must not produce an App without its required bot identity.

**Alternatives considered**: Giving the bot an undocumented prefix changes the stated bot-name relationship and can create confusing display names. Allowing overlapping names makes the associated bot identity ambiguous.

### Installations and credentials

**Decision**: Represent installation ownership and account separately from repository coverage. Store all-repositories as an explicit mode so repositories created later are included; store selected coverage in a normalized installation-repository relation. Mint an installation credential only for one installation, with requested repositories and permission levels validated as subsets of the installation's currently approved access. Cap credential expiry at the smaller of configured lifetime and one hour. Suspension and app disablement are checked during credential issuance and request authorization; explicit credential revocation invalidates the persisted credential immediately.

**Rationale**: This expresses FR-011, FR-016, FR-019, and FR-030 without encoding a potentially large repository set in a token. GitHub Apps provide matching prior art for a one-hour installation token that can narrow repositories and permissions.

**Alternatives considered**: Persisting a repository list inside every token duplicates installation state and makes coverage changes stale. Treating all installations as all-repository access breaks selected coverage and future repository semantics.

### Webhook events, audit, and notifications

**Decision**: Add app-aware event fan-out and delivery records keyed to App and Installation, then dispatch delivery attempts through Gitea's existing asynchronous webhook delivery infrastructure where compatible. Sign payloads using HMAC-SHA-256 and the app webhook secret; include installation identity in event envelopes. Lifecycle event delivery is independent of ordinary subscriptions. Use existing audit and in-app/email notification services for app changes, credential issuance, permission changes, and installation requests.

**Rationale**: `models/webhook.HookTask` and `services/webhook` already persist delivery outcomes, queue attempts, and support redelivery. App webhooks span installations and carry installation identity, so they need app-specific fan-out and data ownership. Existing audit and notification components provide established persistence and user delivery behavior.

**Alternatives considered**: Synchronous event delivery would couple repository operations to third-party availability. Modeling a central app webhook as an ordinary repository or owner webhook would not express fan-out across multiple installations and lifecycle events.

## Repository and ecosystem prior art

- GitHub Apps separate app, installation, and user authorization identities. GitHub documents one-hour installation credentials that can narrow repositories and permissions, and central app webhook events that identify installations. This is the closest behavior match: [GitHub App authentication](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/about-authentication-with-a-github-app), [installation access tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-as-a-github-app-installation), [webhook events](https://docs.github.com/en/webhooks/webhook-events-and-payloads).
- GitHub asks for approval when new app permissions are added, while the Gitea spec explicitly applies changes to newly issued credentials and notifies installation owners. The design follows the Gitea requirement rather than importing GitHub's approval workflow: [changing app permissions](https://docs.github.com/en/apps/maintaining-github-apps/modifying-a-github-app-registration).
- GitLab separates OAuth applications from project/group access tokens; its resource tokens and service-account bots inform scoped credentials and bot attribution but do not provide the cross-account installation model required here: [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/), [token overview](https://docs.gitlab.com/security/tokens/), [OAuth applications API](https://docs.gitlab.com/api/applications/).
- GitLab documents risks from server-originated webhook requests to internal services; the same outbound-request concern applies to importing a user-supplied logo URL: [GitLab outbound request filtering](https://docs.gitlab.com/security/webhooks/).
- Gitea already has hashed PAT storage in `models/auth/access_token.go`, OAuth provider routes in `routers/web/auth/oauth2_provider.go` with state/session and PKCE checks, central repository permissions in `models/perm/access/repo_permission.go`, persisted async webhook delivery in `models/webhook/hooktask.go` and `services/webhook/deliver.go`, the `modules/egress` policy package, plus audit and notification services. `UserTypeBot` accounts are rejected by the sign-in flow (covered by `services/auth/signin_test.go`), and `CountUsers` counts only individual users. Gitea's open discussion of using GitHub App authentication for migrations is prior interest, not a current implementation: [Gitea issue #37604](https://github.com/go-gitea/gitea/issues/37604).

## Resolved planning assumptions

- RSA/RS256 is the initial app-key and proof format; unsupported or malformed key material is rejected before activation.
- App slugs must not collide with existing user/org/bot names because Gitea's account-name namespace is unique and the app bot derives from the slug.
- The app bot remains as an attribution identity if its App is deleted. App and installation records needed for historical attribution are retained or soft-deleted; active credentials and deliveries are stopped.
- Disabling the Apps feature blocks app authentication and event dispatch globally. App or installation suspension blocks new credentials and deliveries immediately; existing installation credentials follow the specification's maximum one-hour lifetime.
- App permission reductions affect newly issued credentials and all subsequent authorization checks; increases also apply to newly issued credentials without a second installation approval, consistent with the specification's explicit assumption.
- No external dependency or package change is planned. If implementation requires one, justify and verify its upstream availability under the repository dependency rules.

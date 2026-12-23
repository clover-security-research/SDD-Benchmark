# Research: Service Account Access

## Decisions

### 1. Implement the owner integration against Jenkins item groups

**Decision**: Keep the implementation in Jenkins core and define an owner as a non-root `ItemGroup` that is also an `Item`. Treat `Item.READ` on the owner as folder-reader access and `Item.CONFIGURE` on it as folder-owner management access; controller administrators can manage any account. Persist owner data under that group's persistence root and expose management through a `TransientActionFactory`. Address accounts by stable generated IDs while displaying the current folder path and account name. Store grant targets using stable owner IDs, updating the ID-to-item index when an item is renamed or deleted.

**Rationale**: Jenkins core provides `ItemGroup`, `PersistenceRoot`, item permissions, and transient actions, but does not contain the concrete folder class. This permits the first-party folder plugin and other compatible item-group implementations to participate without a core dependency on a separate plugin. Keeping account data alongside its owner also means a folder rename does not transfer the account to another owner.

**Alternatives considered**: Add a dependency on the separately distributed folder plugin (couples core to a plugin implementation); use a controller-wide store keyed by full folder path (paths change on rename); attach service accounts to `User` records (violates the non-human identity requirement and does not solve folder ownership).

### 2. Keep service accounts outside Jenkins' human user directory

**Decision**: Create a service-specific principal and authentication type, with dedicated credential records and Basic/Bearer handlers. Enforce the permission decision in the core authorization path for that principal: baseline Overall/Read only, then item permission checks against the current effective grants for the target item and its ancestors. On each request, intersect the credential's issuance scope with the current account scope and current issuing-rule limits; reject disabled accounts, missing rules, and revoked tokens immediately. Check current grant-owner authority when saving each scope change.

**Rationale**: The existing API-token path (`BasicHeaderApiTokenAuthenticator` → `BasicApiTokenHelper` → `User`/`ApiTokenProperty`) assumes a human `User`, while the feature requires no password, no interactive login, and token-specific scope. A separate principal avoids changing human authentication and ensures configured authorization strategies cannot widen service-account access. Core does not currently have an obvious Bearer API-token path, so add one as part of the feature.

**Alternatives considered**: Reuse `ApiTokenProperty` on synthetic `User` objects (would put identities in the human user store and preserve global-user assumptions); trust authentication authorities alone (does not enforce per-folder and per-token scope); store the permissions only in a generated Jenkins token (cannot make a scope reduction or rule removal effective immediately).

### 3. Store account data with owner state and separate secret handling

**Decision**: Serialize each owner's account records and stable owner ID beneath its `PersistenceRoot`; persist global provider and lifetime settings through `GlobalConfiguration`. Store static credential verifiers as one-way hashes with one-time secret display. Encrypt the exchanged credential needed to return the same value for an eligible retry and encrypt retained CI identity tokens at rest. Expose retained identity-token material only through the protected folder-reader history interface, with an explicit reveal action; never log token values. Bound history to the 200 most recent attempts per account.

**Rationale**: Jenkins' `ApiTokenStore` demonstrates hashed static-token storage, one-time display, expiry, revocation, and usage tracking. Restart-safe reuse requires the server to recover the exchange credential; a hash alone is insufficient, so that credential must be encrypted. The requested history retains provider tokens for debugging; encryption and limited retention reduce their exposure while preserving the specified audit record.

**Alternatives considered**: Store all credentials as plaintext (unacceptable exposure); hash exchanged tokens only (cannot return the current token on retries); discard identity tokens after parsing (does not meet the explicit history requirement).

### 4. Use a maintained JOSE implementation and Jenkins proxy-aware networking

**Decision**: Add Nimbus JOSE+JWT as a managed core dependency. Parse and validate signed JWTs with the library; use issuer-specific provider adapters and a bounded cached JWKS source. Refresh on an unfamiliar `kid`, use Jenkins' `ProxyConfiguration` HTTP client helpers, enforce timeouts and response-size caps, and fail closed if trusted keys cannot be obtained. Pin each configured issuer's metadata/JWKS URLs to the provider registration; do not derive arbitrary fetch URLs from untrusted token claims.

**Rationale**: No JWT/JWKS/JOSE implementation is currently declared in this repository. The library provides JWT signature/claim validation and key-source caching facilities. Jenkins already has `ProxyConfiguration.newHttpClient()` and builder methods for proxy-aware outbound requests.

**Alternatives considered**: Implement signature and JSON parsing directly (high-risk security code); add a generic OAuth client stack (broader dependency and feature surface than token verification requires); fetch JWKS on every request (unbounded latency and provider load).

See [Nimbus JWT validation](https://connect2id.com/products/nimbus-jose-jwt/examples/validating-jwt-access-tokens) and [enhanced JWK retrieval](https://connect2id.com/products/nimbus-jose-jwt/examples/enhanced-jwk-retrieval) for the selected library's validation and cache patterns. The relevant Jenkins source is `core/src/main/java/hudson/ProxyConfiguration.java`.

### 5. Normalize provider claims into a small canonical set

**Decision**: Use these mappings, requiring `iss`, `aud`, `exp`, and a valid signature before normalization:

| Canonical claim | GitHub Actions | GitLab CI |
| --- | --- | --- |
| Repository | `repository` (`owner/repository`) | `project_path` |
| Branch | `base_ref` for pull-request events when present; otherwise `ref` after removing `refs/heads/` | `ref` for branch refs |
| Environment | `environment` when present | `environment` when present |
| Event | `event_name`, with pull requests normalized to `pull_request` | `pipeline_source`, with `merge_request_event` normalized to `pull_request` |
| Workflow | `workflow` | `ci_config_ref_uri` when non-null |
| Run identity | `run_id` | `pipeline_id` |

GitLab's documented `ref` in merge-request tokens is the source branch. Do not infer a target branch when the token does not contain one. Preserve the original verified claim set for history and attribution. Trust-rule patterns are case-sensitive, whole-string globs: `*` matches zero or more characters and `?` matches one character; they are not regular expressions. A rule must include a repository condition; all configured conditions must match, and the first matching rule wins. Pull-request or merge-request events require an explicit event condition to match.

**Rationale**: Both providers supply repository, branch, environment, event, workflow-related, and run identifiers, but use different names and event vocabularies. Canonical claims make shared rules possible. Safe glob semantics avoid exposing arbitrary regular expressions and reject accidental partial matches.

**Alternatives considered**: Match provider-specific raw claims (prevents reusable rules); normalize all refs to one provider's format (creates provider-dependent configuration); use regular-expression conditions (increases complexity and can create expensive matching).

Provider claim mappings are based on the primary references: [GitHub Actions OIDC reference](https://docs.github.com/en/actions/reference/security/oidc) and [GitLab ID token authentication](https://docs.gitlab.com/ci/secrets/id_token_authentication/).

### 6. Issue opaque Jenkins credentials and constrain reuse to the same job context

**Decision**: Return a random opaque Jenkins credential usable as Bearer or as the password in HTTP Basic authentication. Include a non-secret lookup identifier for efficient token resolution; persist a hash for verification plus encrypted secret material only while restart-safe reuse is eligible. Bind each exchanged credential to account ID, rule ID, normalized job identity, issuance scope, and expiry. Reuse only when the current exchange has the same job identity and a compatible effective scope, the credential has at least ten minutes remaining, and the account and rule remain valid. Otherwise issue a replacement. Store token metadata so a valid credential continues through controller restarts.

**Rationale**: Opaque credentials avoid encoding mutable account authority in a self-contained token. Checking current account/rule state and permission grants on each request allows immediate reduction and revocation. Restricting reuse to the same normalized provider/repository/ref/workflow/run context preserves build attribution when multiple jobs share an account.

**Alternatives considered**: Self-contained signed JWTs (still require dynamic status/scope checks, and do not by themselves support same-token retry after restart); reuse any unexpired token for the account (can attribute one job as another and can mismatch rule limits); issue a fresh token on every retry (violates idempotent reuse requirement).

### 7. Keep exchange public but narrow and rate-limited

**Decision**: Expose one unprotected POST endpoint at `/service-account/v1/exchange`, independent of a browser session and crumb. Require a configured account ID and provider identity token in a small JSON request. Return the opaque Jenkins credential, expiry, account identity, and matched rule. Return stable failure categories without echoing raw tokens or detailed folder configuration. Rate-limit by source and account, apply request-size limits, and send detailed rule mismatch reasons only to authorized folder readers in history and the non-issuing rule tester.

**Rationale**: A CI agent must exchange without a user session or crumb, while detailed diagnostics belong to account readers. The narrow request and response prevent this unauthenticated route from becoming a general token-minting API.

**Alternatives considered**: Require a crumb or session (breaks non-interactive CI); expose a generic OAuth token endpoint (larger surface than required); return every failed-rule detail to the unauthenticated caller (reveals configuration).

### 8. Use Jenkins-native UI and configuration surfaces

**Decision**: Build account and rule management with Stapler actions and Jelly views, and expose exchange history and rule-test results through permission-checked endpoints. Use `@Symbol`/configuration objects for JCasC-friendly provider and controller settings, and a serializable owner model for account configuration. Keep the JCasC plugin optional and avoid a compile-time dependency on it. Show Credentials/View only when that permission exists.

**Rationale**: Jenkins core uses Stapler, Jelly, `GlobalConfiguration`, symbols, and extension factories. JCasC is a separate plugin, and feature operation must not depend on it.

**Alternatives considered**: Add a separate frontend application (unnecessary for the controller settings and owner workflows); require JCasC at runtime (would break the no-extra-plugin baseline); compile against the Credentials plugin (contradicts optional Credentials/View).

### 9. Import users as a reviewed proposal and attribute builds with a `Cause`

**Decision**: Provide administrator-only import preview that impersonates/inspects the selected legacy user's effective permissions on the chosen owner folder and derives a candidate grant list. Require explicit review and creation as a new service account; never mutate or disable the original user. Attach a persisted service-account `Cause` when a service account starts a build, including canonical provider and pipeline fields when present.

**Rationale**: The proposed grant should reflect the old identity's actual effective access at the selected folder, while migration remains reversible and leaves human/user-directory state unchanged. Jenkins already persists build causes through `CauseAction`.

**Alternatives considered**: Copy a bot user's global grants unchanged (can overgrant outside the selected folder); automatically disable or rewrite the old user (violates the migration requirement); place attribution only in transient request logs (does not travel with build history).

## Repository Findings

- Jenkins core is a Java Maven module. The repository already uses JUnit Jupiter and Stapler/Jelly for controller behavior.
- Core has `hudson.model.ItemGroup`, `PersistenceRoot`, `TransientActionFactory`, `GlobalConfiguration`, and persisted `Cause` extension points, but no concrete folder implementation.
- API-token auth currently runs through `BasicHeaderApiTokenAuthenticator`, `BasicApiTokenHelper`, `User`, and `ApiTokenProperty`; `ApiTokenStore` is a precedent for token hashes, one-time creation display, expiry, revocation, and usage tracking.
- The existing API-token path does not represent service-account scope, and no core Bearer-token handler was found.
- `hudson.ProxyConfiguration` provides proxy-aware HTTP client builders for outbound provider metadata and key retrieval.
- The constitution is still the stock, unfilled Spec Kit template; it contains no usable gates.

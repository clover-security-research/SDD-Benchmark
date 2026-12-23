# Research: Service Accounts & Keyless Pipeline Access

## Repository findings

- This checkout is Jenkins core: Java source lives in `core/src/main/java`, core tests in `core/src/test/java`, and the build is the root Maven reactor. CI tests JDK 21 and 25.
- Existing API token authentication is attached to `hudson.model.User`: `jenkins.security.BasicHeaderApiTokenAuthenticator`, `BasicHeaderProcessor`, `ApiTokenProperty`, and `ApiTokenStore` are the closest patterns. Service accounts must not reuse this user model because the specification prohibits realm users and interactive login.
- Jenkins exposes `BasicHeaderAuthenticator` for Basic credentials and core request/filter integration for other auth headers. The checked-in core has no native bearer-token handler, so the feature needs an explicit bearer path as well as Basic authentication.
- `Authentication` is evaluated against Jenkins `ACL` and per-item permissions. Current grants must be resolved for each request to apply disablement, grant removal, and rule changes immediately.
- `AbstractItem#getACL` delegates through the active `AuthorizationStrategy`; the service-account grant source therefore needs a narrowly scoped core ACL decorator while human authorization remains unchanged.
- Jenkins provides `GlobalConfiguration`, `ProxyConfiguration.newHttpClient()`, `SecurityListener`, `QueueItemAuthenticator`, `Cause`/`CauseAction`, `Item`/`ItemGroup`, and `TransientActionFactory` as relevant extension points.
- The repository does not contain CloudBees Folders, JCasC, or a core OIDC/JWT implementation. Folder and JCasC integration must use generic core APIs and data binding rather than importing those external plugin classes.

## Decisions

### Place the feature in Jenkins core

**Decision**: Implement the registry, auth, OIDC exchange, generic item action, provider administration, and build attribution in the `core` Maven module under `jenkins.security.serviceaccount`. Attach folder-facing behavior to eligible `Item`/`ItemGroup` instances through core action/extension APIs.

**Rationale**: The requested feature is part of Jenkins authentication and authorization and must work across core request paths. This checkout is the Jenkins core repository and does not contain a folder plugin. Generic item integration avoids a compile-time dependency on a plugin that is absent.

**Alternatives considered**: A new standalone plugin would add a separate artifact and would not own or change core authentication consistently; importing CloudBees Folders classes is not possible in this repository and would couple core to an external implementation.

### Store account configuration centrally and bind ownership to item identity

**Decision**: Use a Jenkins `GlobalConfiguration` registry persisted with Jenkins home configuration. Store a stable account id, owning item full name, local name, scope, ordered rules, token metadata, lifecycle data, and bounded history. Resolve owner permissions and descendants through current Jenkins item APIs at authorization time, and update owner paths on item rename/move events.

**Rationale**: Core has a standard persistent global-configuration mechanism, while the folder implementation is external. A central index supports credential lookup from every authentication path and cross-folder grants. A stable internal account id separates credential identity from a mutable folder path.

**Alternatives considered**: Per-folder data files require a folder storage API that is not present in core and complicate tokens scoped across multiple folders; user properties violate the non-user requirement.

### Represent service-account identity as an Authentication principal, not a User

**Decision**: Authenticate credentials into a dedicated Jenkins/Spring `Authentication` implementation whose principal is the stable service-account identity. Integrate Basic tokens through `BasicHeaderAuthenticator`; add bearer parsing to the core request authentication pipeline. Provide the principal to item ACL evaluation and reject it when its account or token is inactive.

**Rationale**: This preserves Jenkins' standard authorization checks on HTTP, build triggers, CLI, and WebSocket entry points without placing the identity in the security realm. Static and exchanged credentials share the same principal and current scope enforcement.

**Alternatives considered**: A synthetic `User` would violate FR-002 and may accidentally enable realm/profile behavior; carrying application-specific permissions outside Jenkins `Authentication`/ACL would bypass many existing permission checks.

### Apply live ACL-scoped grants during authorization

**Implementation refinement**: `AbstractItem#getACL` delegates to the configured `AuthorizationStrategy`. Add a narrow core ACL decorator at that item-ACL lookup boundary for service-account principals: resolve the target's current granted folder and permission list, apply Jenkins permission implications, and deny global permissions. Preserve the configured strategy unchanged for human principals and preserve Jenkins' existing queue/build authorization behavior. This avoids synthetic users that would need to be separately added to each pluggable authorization strategy.

**Decision**: Keep account grants as folder paths and permission ids; for an item request, require the item to be inside a granted folder and the requested Jenkins permission to be in the grant, then honor Jenkins permission implications. Also require the managing owner to hold each grant permission on that folder before saving. Do not cache an authorization snapshot in a token.

**Rationale**: Item ACLs and permission implications are the native Jenkins authorization model. Live evaluation makes disablement, folder removal, grant reduction, and rule narrowing take effect on existing credentials.

**Alternatives considered**: Token-embedded authority lists go stale when scopes change; generic global authorities cannot express item-relative scope and risk granting unrelated global access.

### Verify workload tokens with a JOSE library and proxy-aware issuer retrieval

**Decision**: Add Nimbus JOSE + JWT as a direct core dependency managed through the Jenkins BOM. Use it to validate JWS signatures and parse JWT claims; accept only an explicit asymmetric-algorithm allowlist (`RS256`, `ES256`) with matching JWK key type, and reject `none`, symmetric, and unknown algorithms. Fetch issuer metadata/JWKS through `ProxyConfiguration.newHttpClient()`, refresh on save and at least hourly, and force a refresh for an unknown `kid` before rejecting the token. If a required refresh fails, fail closed until a refresh succeeds.

**Rationale**: JWT/JWKS verification is security-critical; a maintained JOSE implementation avoids bespoke cryptographic parsing. Nimbus documents support for JWS/JWT and JWK processing and provides Java JCA-backed verification ([Nimbus JOSE + JWT](https://connect2id.com/products/nimbus-jose-jwt), [JCA algorithm support](https://connect2id.com/products/nimbus-jose-jwt/jca-algorithm-support)). Jenkins already has a proxy-aware Java HTTP client. Fail closed if required metadata or key retrieval fails.

**Alternatives considered**: Handwritten JWT parsing and JCA verification adds avoidable security-sensitive code; using a generic HTTP client would ignore configured proxy behavior. No suitable native OIDC verifier was found in this checkout.

### Normalize provider claims before ordered rule evaluation

**Decision**: Use one normalized trust-claim model (Repository, Branch, Environment, Event, Workflow) and a provider adapter for GitHub Actions and GitLab CI. Keep run identifiers as optional attribution metadata, not a trust condition. Apply the exact mappings, case-sensitive exact/glob matching, pull-request-only semantics, and first-match rule ordering from the spec. Persist the normalized values used for decisions with history and exchanged-token metadata.

**Rationale**: Provider-specific claim names differ, but the policy must be reusable across GitHub and GitLab. A single normalization boundary keeps matching and diagnostics consistent.

**Alternatives considered**: Provider-specific rule fields duplicate policy and make mirrored repositories hard to configure; regular expressions exceed the specified matching language and are harder to constrain.

### Scope an exchange request to one account

**Decision**: Require the pipeline to address the target service account in the exchange route (`/service-accounts/{accountId}/exchange`). Evaluate that account's ordered rules and return the first match.

**Rationale**: One upstream identity can legitimately match rules belonging to multiple accounts. An explicit account path removes ambiguity and ensures that the first-match rule order is unambiguous within the selected account.

**Alternatives considered**: Scanning all controller accounts and requiring a unique match fails for a valid shared repository configured for multiple services; silently choosing an account could grant unintended access.

### Use high-entropy opaque Jenkins credentials and durable token records

**Decision**: Generate random opaque static and exchanged secrets. Store a keyed digest for static token verification; reveal a static secret only once. Persist the currently reusable exchanged secret protected by Jenkins `Secret`/confidential-store facilities so an authorized repeated exchange can return the same credential after a controller restart. Resolve its token id to account state on every request and apply current account, rule, and scope policy. Serialize per-account exchange refresh so concurrent matrix jobs share one current token.

**Rationale**: Random tokens are unguessable and fit Jenkins' existing API-token usage. Exchanged-token reuse requires recovering the current credential for a subsequent pipeline exchange; protected persistence provides that while online authorization state permits immediate revocation.

**Alternatives considered**: Storing exchanged-token hashes alone prevents returning the still-current token to a later exchange; a fully self-contained signed token makes dynamic scope and trust-rule revocation more complex and duplicates controller-side policy state.

### Persist bounded diagnostics and attribute builds through Jenkins causes

**Decision**: Keep at most 200 exchange records per account, including raw and normalized claims, token received, rule results, and outcome. Gate history on read access to the owner item. Emit account and credential lifecycle events into account history and Jenkins security logging. Attach a `ServiceAccountCause` with the account and available pipeline context to builds; use `QueueItemAuthenticator` only where build execution identity selection is needed.

**Rationale**: `SecurityListener` covers authentication event conventions but is not a general durable audit store. `Cause`/`CauseAction` is Jenkins' build attribution model. The specified raw-token diagnostic view needs the same folder read ACL as the account.

**Alternatives considered**: Logging all history only to controller logs does not provide the required folder-scoped UI or bounded per-account retention; `QueueItemAuthenticator` alone does not record the trigger origin.

### Use core configuration and descriptor conventions for JCasC integration

**Decision**: Make provider and account configuration data-binding-compatible with normal Jenkins descriptors/global configuration. Keep generated credential secrets out of exported definitions and do not expose them through configuration serialization. Treat JCasC compatibility as integration with the external Configuration as Code plugin rather than adding a dependency to core.

**Rationale**: JCasC is not part of this checkout. Existing core configuration models are the supported integration boundary for that plugin.

**Alternatives considered**: A direct JCasC dependency would introduce an unwanted core-to-plugin dependency; a separate nonstandard file format would not use Jenkins' supported configuration facilities.

## Resolved specification questions

- Core persistence is a single Jenkins-home registry; folder ownership is represented by an item full name plus stable account id.
- Controller maximum exchanged-token lifetime defaults to 12 hours and is configurable from 15 minutes to 24 hours, per FR-015.
- Current account scope and current matching rule are rechecked for every exchanged-token request; no token claim grants stale permissions.
- `Overall/Read` is an implicit baseline for service accounts, never a selectable scope grant; all other global permissions remain unavailable.
- Provider metadata and keys are refreshed at save time and hourly, and on an unknown signing key id; failure is fail-closed.
- Folder-facing APIs use core item actions and ACL checks. The design does not import folder-plugin classes.
- The workload exchange route identifies one target account; matching order is applied within that account.
- JCasC support is through normal configuration objects and external-plugin integration.


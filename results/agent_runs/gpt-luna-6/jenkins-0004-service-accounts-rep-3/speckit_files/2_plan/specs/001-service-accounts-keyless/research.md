# Research: Service Accounts and Keyless Pipeline Access

## Decisions

### 1. Keep this as Jenkins core functionality and use existing extension boundaries

**Decision**: Add the security domain under `jenkins.security.serviceaccount` in core. Use Jenkins' `BasicHeaderAuthenticator` extension point for service-account credentials, Stapler actions for HTTP and UI endpoints, `GlobalConfiguration` for persisted controller state, item action/listener extensions for folder integration, and the existing test-harness module for end-to-end cases.

**Rationale**: The repository is Jenkins core, uses Java/Maven, has a built-in Basic-header authentication chain and model ACL APIs, and already persists global configuration in Jenkins home. These are the integration points needed for tokens to work through Jenkins' existing Basic-auth automation entry points. Keeping folder interactions on generic item/item-group APIs avoids a hard dependency on the separately distributed Folder plugin.

**Alternatives considered**: A separate plugin would make the feature optional and would require publishing/deploying it separately. Direct use of the CloudBees Folder class would add a core dependency on an external plugin and prevent equivalent item-group implementations from owning accounts. A new frontend application would duplicate the repository's Jelly/Stapler and static JS/SCSS patterns.

### 2. Use a dedicated service-account principal and persisted security configuration

**Decision**: Do not represent service accounts as ordinary human `User` records. Store accounts in a core security `GlobalConfiguration`, keyed internally by stable account ID and linked to the owning folder by its Jenkins full name. Derive the user-facing identifier from current folder full name plus local account name. Create a dedicated authenticated principal that cannot authenticate with a password and carries the matched effective scope.

**Rationale**: Core's standard token authenticator resolves API credentials through `User` and `ApiTokenProperty`; the feature needs a distinct identity, account-level disablement, scoped static and exchanged credentials, and no human realm/password login. A dedicated Basic-header authenticator can preserve Jenkins' existing username/token request form without granting the implicit self permissions and human group authorities of a normal user. A stable internal ID permits a folder rename to update the displayed identifier without losing credential references.

**Alternatives considered**: Marking ordinary Users with a UserProperty would inherit user-specific authorization behavior and could collide with external security-realm identities. Storing records only in folder plugin properties would make the implementation depend on a plugin absent from this core repository. Deriving internal identity solely from the mutable folder full name would make folder rename invalidate persisted references.

### 3. Enforce account scope at the authorization boundary

**Decision**: Add a centralized service-account authorization policy used by Jenkins core ACL checks. The policy recognizes the dedicated service-account authentication context, allows the required base controller read permission and item/run permissions only when explicitly in the effective scope, and never consults human user/group grants to add privileges. Evaluate item ancestry through generic item-group relationships. Filter scope-editor choices to the spec's supported permissions and omit credential-view permission if that capability is unavailable.

**Rationale**: The spec requires both a direct scoped grant and a hard ceiling that ordinary human authorization rules cannot expand. Filtering only the management UI or checking permission at exchange time would not constrain later API, CLI, build-trigger, and descendant-item operations.

**Alternatives considered**: Treating the service identity as a normal username and relying on the configured authorization strategy would allow strategy-specific global grants to expand the account. Enforcing permissions only in folder UI would not protect API calls. A static permission list copied from only core would fail to account for supported plugin-provided permission capabilities; use the explicit supported list and extension availability rather than offering all registered permissions.

### 4. Verify OIDC/JWT tokens with a maintained JOSE implementation

**Decision**: Add Nimbus JOSE + JWT as a BOM-managed dependency for parsing and verifying signed identity tokens and consuming provider JWK sets. Restrict algorithms and key types to an explicit allowlist compatible with the registered providers; reject unsigned tokens, unsupported algorithms, malformed claim values, and tokens with invalid time or audience. Do not hand-roll JWT, JWK, or signature parsing.

**Rationale**: The root and core POMs do not directly declare a JOSE/JWT dependency. The spec requires cryptographic validation, key selection by key identifier, key refresh, and precise issuer/audience/time handling; a purpose-built JOSE implementation reduces risk compared with custom cryptographic parsing. The library documents JWS/JWT and JWK-set verification support and provides a JWT processing framework. The exact maintained release should be selected and BOM-managed when the dependency is introduced.

**Alternatives considered**: Manually parsing compact JWT and JSON Web Keys with general-purpose JSON classes would create security-sensitive parsing and algorithm-confusion risk. Reusing general JDK crypto alone would still require implementing JOSE/JWK conversion and validation. Reusing a transitive dependency is not supported by the current direct BOM/core declarations and would make the feature's dependency accidental.

References: [Nimbus JOSE + JWT](https://connect2id.com/products/nimbus-jose-jwt), [Nimbus JWT validation framework](https://connect2id.com/products/nimbus-jose-jwt/examples/validating-jwt-access-tokens).

### 5. Use issuer discovery and cached JWK sets, with fail-closed refresh

**Decision**: Store the provider type, display name, and exact configured issuer. Resolve discovery metadata and JWKS from the registered provider's issuer metadata, cache the metadata/keys with expiry, and refresh on cache expiration or an unknown key identifier. Use Jenkins' configured outbound proxy, HTTPS for provider metadata/keys, finite connect/read timeouts, bounded response sizes, and no arbitrary redirects. If the provider cannot be validated, deny issuance.

**Rationale**: GitHub Actions and GitLab CI issue signed JWTs and publish key material. Cached keys are required to meet the warm-key latency goal; refresh on unknown key ID covers key rotation. Restricting discovery to administrator-registered issuers prevents an unauthenticated caller from supplying an arbitrary fetch URL.

**Alternatives considered**: Fetching metadata/JWKS for every exchange would fail the latency goal and rely on provider availability for each pipeline request. Pinning one static public key would break on rotation and self-hosted provider changes. Trusting caller-supplied JWKS or key URLs would permit untrusted key substitution and network-target abuse.

### 6. Normalize provider claims before rule matching

**Decision**: Use provider-specific adapters to map GitHub Actions and GitLab CI claims into common repository, target/source branch as defined by the feature, environment, event, workflow, and run identifier fields. Keep both raw claims and normalized values for diagnostics. Require exact registered issuer and controller-root audience before rule evaluation. Match case-sensitive exact or single-asterisk glob conditions in saved rule order; an empty optional condition is ignored, while repository is mandatory.

**Rationale**: The two CI providers expose different claim names and event encodings. Normalization gives one portable trust rule vocabulary and enables the same repository/branch rule to work across providers. Signature, time, and audience validation must complete before any rule is considered.

**Alternatives considered**: Matching provider-specific claim names directly would require duplicate rules and make accidental cross-provider policy differences likely. Matching unverified decoded claims would allow caller-controlled identities. Treating an omitted optional condition as a wildcard could unintentionally broaden a rule; the spec says empty optional conditions are ignored.

Provider references: [GitHub Actions OIDC reference](https://docs.github.com/en/actions/reference/security/oidc) describes the issuer and supported claims; [GitLab ID token authentication](https://docs.gitlab.com/ci/secrets/id_token_authentication/) documents the issuer, audience, and CI token claims; [GitLab CI OIDC cloud integration](https://docs.gitlab.com/ci/cloud_services/) describes signature verification against provider public keys.

### 7. Persist bounded diagnostics and protect retained token material

**Decision**: Persist at most the 200 most recent exchange attempts per account. Store diagnostic raw identity tokens encrypted with Jenkins' confidential-secret facility, store normalized and raw claims, and redact identity tokens and issued credentials from normal logs and error messages. Keep credential verification material hashed or encrypted as appropriate; reveal static credential plaintext only at creation. A successful retry for the same account/source-token identifier reuses the still-valid issuance record.

**Rationale**: The spec explicitly requires history with raw token and claims and repeat exchange support. The raw source token is itself a short-lived credential, so encrypted-at-rest storage and log redaction reduce exposure while preserving the required diagnostics. Bounded history prevents unbounded controller-home growth; issuance reuse avoids a new active credential for each retry.

**Alternatives considered**: Keeping only normalized claims would violate the required diagnostic record. Storing raw source tokens as plaintext would expose them in backups and configuration reads. Creating a new credential for every retry would consume storage and complicate revocation and attribution.

### 8. Keep exchange endpoint independent of Jenkins session and declarative configuration compatible

**Decision**: Provide a POST exchange endpoint that does not require a Jenkins login and that accepts only the account identifier and source identity token. The authenticated account/rule validation itself is the authorization gate. Return a no-store JSON response and never include tokens in server logs. Provide the no-credential rule tester through authenticated folder UI actions. Expose provider/controller/account records through bean-style global configuration suitable for Jenkins Configuration as Code when that plugin is installed, without making Configuration as Code a core dependency.

**Rationale**: The exchange must be callable directly from CI. A separate authenticated tester prevents diagnostics from minting credentials. Jenkins core exposes global configuration while Configuration as Code is a separately installed plugin; keeping the persisted object compatible with declarative binding satisfies the configuration requirement without coupling core to that plugin.

**Alternatives considered**: Requiring a Jenkins session for the exchange would require a preexisting secret and defeat keyless access. Putting the tester on the unauthenticated exchange route could mint credentials unintentionally. Adding a hard dependency on Configuration as Code would be inconsistent with Jenkins core's optional-plugin model.

### 9. Use the repository's test split and Java baseline

**Decision**: Put deterministic parser, matcher, scope, and storage tests in core tests. Put Jenkins HTTP authentication, UI permissions, folder lifecycle, config round-trip, restart, and build-attribution tests in the `test` module. Use the repository's Maven reactor and test harness. Target the checked-out Jenkins 2.591 Java 21 runtime baseline.

**Rationale**: The repository separates core unit tests from broader test-harness integration tests. The current Jenkins Java support policy states Java 21 or later for the 2.545+ line and this checkout is 2.591.

**Alternatives considered**: Putting the entire suite in core tests would not exercise the full Jenkins web application, persistence restart, or plugin-backed folder behavior. A separate test framework would not follow project conventions.

Reference: [Jenkins Java support policy](https://www.jenkins.io/doc/book/platform-information/support-policy-java/).

## Resolved Technical Unknowns

- **Identity representation**: Dedicated non-User service-account principal and account registry.
- **Folder integration**: Generic item/item-group APIs, with folder paths persisted and lifecycle updates for rename/delete.
- **Authentication compatibility**: Jenkins Basic-header authentication extension; service-account credentials remain usable anywhere the Basic username/token API authentication path is supported.
- **Authorization ceiling**: Core ACL policy checks the service-account's effective grant and cannot inherit human user/group permissions.
- **JWT implementation**: BOM-managed Nimbus JOSE + JWT; no handwritten token parsing or crypto.
- **Key rotation and outages**: Cached discovery/JWKS, refresh for expiry or unknown key ID, and fail closed.
- **Retry behavior**: Reuse an active exchanged credential for repeated exchange of the same source token/account.
- **Persistence and diagnostics**: Global configuration, hashed/encrypted credential state, encrypted raw identity token history, 200-record retention.
- **Declarative configuration**: Global configuration data binding for the optional Configuration as Code integration; no plugin dependency in core.
- **Tests**: Core unit tests plus Jenkins test-harness integration tests.
- **Project rules**: Constitution is an unfilled template, so it supplies no additional gate.

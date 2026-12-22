# Research

## Controller and optional integrations

**Decision** — Put the authentication, authorization, registry, exchange and general management services in Jenkins core. Define a narrow optional folder adapter and ship a companion integration for the existing CloudBees Folder and Configuration as Code (JCasC) extension APIs. Use a transient folder action, a Security-category global configuration and a management link. Use an ItemListener with lifecycle reconciliation before serving affected identities. The adapter must be packaged and covered by integration tests for the feature to be complete.

**Rationale** — The reactor's CloudBees Folder dependency is test-scoped. A folder is a concrete plugin concept, and the nested YAML property has to bind at the actual folder configuration boundary. Core can expose the provider descriptor for normal JCasC discovery while the adapter binds the per-folder property. Use dynamic permission lookup for optional permissions and reject unavailable IDs on save. Keep the core startup path functional with neither plugin installed. [Integration dependencies](../../test/pom.xml) · [Transient actions](../../core/src/main/java/jenkins/model/TransientActionFactory.java) · [Configuration category precedent](../../core/src/main/java/jenkins/security/apitoken/ApiTokenPropertyConfiguration.java)

**Alternatives considered** — Mandatory plugin dependencies from core would invert the plugin dependency relationship. Generic ItemGroup detection includes ineligible containers. A global YAML list would break the per-folder contract.

## Identity and enforcement

**Decision** — Wrap realm filters at the core HudsonFilter boundary to intercept service-account Basic and Bearer credentials and preserve ordinary Basic API token dispatch. Restore the request security context without persisting it to a session. Use a typed Spring Security principal with no human groups, backed by live authorization. Reserve a recognizable credential format and reject recognized invalid credentials before realm/password fallback. Use the existing authentication notification and API-token crumb marker only after successful authentication. Reserve the public identity in both registration directions using Jenkins user ID strategy and fail closed on any preexisting or externally introduced collision.

**Rationale** — CLI HTTP and WebSocket carry transport authentication, so the same principal can flow through existing command dispatch. Verify current validity at transport command entry and permission checks so a retained WebSocket principal cannot preserve revoked access. Resolve scope by folder ancestry, explicit permission allowlist and permitted implication closure. Check target-aware create/delete paths, ancestor routing, endpoint-specific permissions and plugin ACLs. Allow only the controlled traversal required to reach explicitly granted items, with tests for listing and direct access. Apply the service-account policy before consulting human authorization grants and deny unsupported object types by default. [Basic dispatch](../../core/src/main/java/jenkins/security/BasicHeaderProcessor.java) · [CLI transport](../../core/src/main/java/hudson/cli/CLIAction.java) · [ACL](../../core/src/main/java/hudson/security/ACL.java)

**Alternatives considered** — Realm-backed users inherit human permissions or need a separate realm. An endpoint-only check misses CLI and downstream permission checks. A cached set of authentication authorities cannot account for revocation in active connections.

## Verification and rule matching

**Decision** — Use Nimbus JOSE + JWT for token parsing and cryptographic verification as a new Maven-managed dependency. Use Jenkins proxy-aware HTTP with HTTPS, bounded sizes and deadlines, and no automatic redirects. Fetch discovery from the administrator-configured issuer, require exact metadata issuer equality, and load keys from its advertised HTTPS JWKS URI. Use configured asymmetric algorithms (RS256 initially for the supported mappings). Schedule hourly refresh and coalesce and throttle unknown-key refresh per issuer. Retain a last-known-good verified key set on transient refresh failures within a bounded one-hour grace after the normal refresh deadline. An unknown key or missing usable snapshot fails verification. Check exact audience membership against JenkinsLocationConfiguration root URL, with JWT string and array encodings supported, and validate exp and optional nbf before mapping claims. A repeat exchange always revalidates the upstream assertion. [Nimbus JOSE + JWT](https://connect2id.com/products/nimbus-jose-jwt) · [OIDC Discovery](https://openid.net/specs/openid-connect-discovery-1_0.html) · [Jenkins ProxyConfiguration](../../core/src/main/java/hudson/ProxyConfiguration.java)

**Rationale** — Installed issuer settings define the trust boundary. Application-owned fetching preserves Jenkins proxy behavior and keeps token-supplied URLs outside that boundary. Key snapshots avoid network calls on warm exchanges.

**Alternatives considered** — A custom JWT implementation increases parser and cryptography maintenance. Calling discovery from arbitrary supplied issuer strings or using per-request remote lookup gives unauthenticated callers control over outbound work.

**Decision** — Use case-sensitive exact matching or full-string globs with only `*` and `?` as metacharacters, bounded in length and evaluated without backtracking. Compare canonical provider claim values, preserving case and path separators. GitHub uses `base_ref` when present and otherwise strips `refs/heads/` from branch refs. Normalize GitHub pull-request family events (including `pull_request_target`) to `pull_request` for the explicit Event gate, retaining original event in diagnostics. GitLab uses `ref` only when `ref_type` is `branch`, and maps `merge_request_event` to `pull_request`. Strip repository and ref delimiters from provider workflow references and treat missing or unparseable values as absent. For GitLab merge requests, a Branch condition still compares the branch claim supplied by the issuer, which may represent the source branch. Attribution uses `run_id` and optionally `run_attempt` on GitHub and `pipeline_id` on GitLab. [GitHub claims](https://docs.github.com/en/actions/reference/security/oidc) · [GitLab claims](https://docs.gitlab.com/ci/secrets/id_token_authentication/)

**Rationale** — A shared matcher supports mirrored repository paths and a literal pull-request gate. Source diagnostics show provider-specific behavior. If no stable run ID is supplied, limit reuse to the same verified assertion fingerprint so distinct unidentified runs cannot share attribution.

**Alternatives considered** — Unanchored regular expressions add ambiguity and potentially unbounded evaluation. An Event wildcard alone admits pull-request identities without affirmative configuration.

## Storage, concurrency and lifecycle

**Decision** — Use versioned controller-local state under JENKINS_HOME with atomic replacement and indexed immutable runtime snapshots. Serialize issuance and relevant changes per account, then recheck account, rule, provider, audience and effective scope before committing. Use a random static secret and one-way verifier, and derive exchanged secrets from a random issuance ID with a domain-separated controller HMAC key. Keep only issuance metadata and the verifier. Group current exchanges by issuance equivalence and retain older, still-valid records until expiry. Store diagnostics and usage separately with bounded, batched flushes.

**Rationale** — Exchange reuse must return the same value after a restart, while no credential value belongs in the records. Durable issuance before response and consistent publication ensure concurrent equivalent requests converge, and restart cannot undo a successful revocation. Jenkins confidential keys and atomic file conventions support this design. [HMAC key](../../core/src/main/java/jenkins/security/HMACConfidentialKey.java) · [Atomic file writer](../../core/src/main/java/hudson/util/AtomicFileWriter.java)

**Alternatives considered** — Verifiers alone cannot reproduce a random token. Plaintext storage is unnecessary. Self-contained bearer claims alone cannot support immediate revocation and current authorization. Synchronous access-stat writes make normal API authentication I/O-bound.

**Decision** — Treat account disable, material rule change, rule priority reorder and issuer trust changes as invalidation boundaries. Display name edits and normal JWKS rotation preserve active credentials. Cap changes apply to new exchanges and affect reuse if the effective lifetime changes. Scope reductions ratchet existing exchanged ceilings. Use stable folder bindings, update displayed paths on authorized moves, and invalidate affected bindings if identity or safe scope cannot be proven across item lifecycle changes.

**Rationale** — Mutable labels or path reuse cannot restore authorization to deleted entities. Explicit revision checks and durable attenuation keep privilege bounded across restart and concurrent configuration edits.

**Alternatives considered** — Name-based restore could revive deleted identities. A sole issuance snapshot misses live reductions. Invalidating every credential on every edit makes cosmetic changes disruptive.

## Audit, UI and import

**Decision** — Use Jenkins Jelly and Messages localization, normal permission checks and POST/crumb protection for management and testing, and the existing cause and security listener APIs. Report bounded metrics through a controller metrics snapshot with an optional Metrics plugin adapter. Import creates a disabled account with proposed permissions checked against the source user's current permissions and the admin's confirmed selection. Enable it and issue new credentials explicitly.

**Rationale** — Existing UI and access checks support folder self-service. Read-only diagnostics disclose only allowlisted, length-limited matching claims, escaped for display and marked unverified when applicable. The tester may consult provider key cache but writes no account history and emits no exchange credential. Import leaves the original realm-backed user intact. Build causes describe the triggering identity while queue authentication follows existing policy.

**Alternatives considered** — A standalone UI or custom authentication event system duplicates Jenkins facilities. Copying existing API tokens or stored assertions would turn diagnostics or import into credential disclosure.

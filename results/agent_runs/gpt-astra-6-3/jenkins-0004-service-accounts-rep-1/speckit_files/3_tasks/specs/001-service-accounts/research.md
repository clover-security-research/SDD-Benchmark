# Phase 0 decisions

## Identity and authorization

**Decision.** Use a dedicated Spring Authentication carrying opaque account and credential IDs. Intercept reserved credentials in HudsonFilter before realm dispatch. Wrap resource ACLs with a target-aware policy and resolve live state for each operation.

**Rationale.** In core/src/main/java, hudson/security/SecurityRealm.java constructs a replaceable filter chain. hudson/security/AccessControlled.java forwards checks to ACL, hudson/model/Run.java inherits the job ACL and hudson/cli/CLIAction.java captures authentication for both transports. A session or connection can outlive a grant.

**Alternatives considered.** BasicHeaderAuthenticator alone misses bearer and custom chains. Matrix entries combine unrelated rights. Changing the configured AuthorizationStrategy would alter plugin configuration and human behavior.

## Folder integration and configuration

**Decision.** Recognize folder-like ItemGroup items through core interfaces, excluding jobs. Use TransientActionFactory, ItemListener, localized Jelly and a GlobalConfiguration with a symbolic data-bound list keyed by owner folder for JCasC. Resolve after items load.

**Rationale.** Only test/pom.xml brings in cloudbees-folder. A controller registry allows atomic validation across folders. Use Permission IDs for optional plugins and deny unavailable rights.

**Alternatives considered.** A FolderProperty or direct JCasC configurator needs a plugin dependency in core. Path keys alone could grant access to a replacement folder.

## Provider trust

**Decision.** Manage Nimbus JOSE + JWT in bom/pom.xml and consume in core/pom.xml after dependency convergence and license checks. Use Jenkins ProxyConfiguration HTTP builders, bounded HTTPS responses, timeouts, no redirects, exact discovery issuer and configured issuer-specific key sets. Restrict to supported asymmetric signing algorithms compatible with key type and signing use. Never follow token-supplied key URLs.

**Rationale.** Core lacks a declared JOSE verifier. A maintained verifier separates signature checks from provider-specific interpretation. Use local signed fixtures and a test HTTPS server for deterministic tests.

**Alternatives considered.** Handwritten JWT verification duplicates protocol handling. Fetching keys per request makes warm exchange latency depend on the provider.

## Durability and concurrency

**Decision.** Use random opaque secrets with indexed digests for static access. For exchanges regenerate the same bearer from an immutable random issuance ID and a domain-separated Jenkins HMACConfidentialKey. Persist issuance metadata and attempts together before responding. Use per-account serialization with short batched journal commits and periodic atomic snapshots.

**Rationale.** jenkins/security/HMACConfidentialKey.java supplies controller-local durable key material. Reconstructing a response permits concurrent reuse after restart without storing bearer strings. Mutable state supports immediate revocation.

**Alternatives considered.** Digest-only random exchange values cannot be returned again. Stateless self-contained tokens still require revocation checks. Saving User on each use violates FR-022.

## Ambiguities resolved

Use a single exact audience, including root URL trailing slash. Reject contradictory review evidence outright. Treat missing run or event as unverifiable. Require explicit repository patterns per selected mirror. Persist scope reductions against prior issuances so later expansion cannot restore removed rights. Treat the admin lifetime cap as prospective. Require explicit owner reconciliation after moves, with a fresh account ID on owner rename. Preserve old attribution by value.

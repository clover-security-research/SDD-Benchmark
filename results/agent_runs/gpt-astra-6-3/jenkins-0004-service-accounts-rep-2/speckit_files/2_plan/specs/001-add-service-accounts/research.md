# Phase 0 decisions

## Folder ownership and configuration

**Decision** Use Item containers implementing ModifiableItemGroup, a TransientActionFactory for the tab and a controller registry keyed by persistent folder UUID. Follow GlobalBuildDiscarderConfiguration for symbol-based GlobalConfiguration binding, with the Security category and folder-keyed declarations.

**Rationale** The folder plugin is a test dependency in test/pom.xml. ItemListener can track moves, copies and deletions without linking core to plugin classes. An independent registry keeps credentials out of folder exports.

**Alternatives considered** Path-only references revive deleted grants. A plugin FolderProperty introduces a reverse dependency. Resolve declarative paths after item loading and reject ambiguous or missing targets.

## Identity and permission checks

**Decision** Reserve a service namespace for Jenkins User records with an immutable marker and a separate Spring principal. Intercept reserved credentials in HudsonFilter before realm processing. Decorate resource ACLs with a service-only decision path.

**Rationale** AbstractItem obtains an ACL from the configured strategy and Run delegates to its parent. Direct ACL calls bypass checks confined to Stapler. CLIAction also retains authentication beyond the handshake. The existing CLI already accepts both header formats.

**Alternatives considered** Matrix rows inherit unrelated permissions. BasicHeaderAuthenticator alone misses Bearer and can enter normal login processing. Avoid replacing the configured strategy, which plugins may inspect by type.

## Issuer trust

**Decision** Add Nimbus JOSE + JWT as a reviewed, pinned core Maven dependency after checking parent dependency management, licensing and convergence. Use its signed JWT verifier with an explicit RS256 provider policy and compatible RSA signing keys. Use ProxyConfiguration.newHttpClientBuilder with redirects disabled, bounded HTTPS responses and timeouts. Require exact discovery issuer and trusted HTTPS JWKS location from discovery. Refresh through AsyncPeriodicWork hourly and coalesce one forced refresh per unknown key lookup. Reject unavailable, stale beyond the refresh interval after failure, ambiguous or incompatible keys.

**Rationale** No direct JOSE dependency appears in core/pom.xml. A library handles signature processing while Jenkins controls proxy settings, issuer selection and caching. Never fetch URLs from submitted tokens.

**Alternatives considered** Handwritten JOSE parsing increases maintenance. Discovery per exchange jeopardizes the warm latency target. Unsupported algorithms fail closed.

## Durable issuance and history

**Decision** Use immutable in-memory indexes backed by atomic XmlFile configuration snapshots and a separate ordered per-account runtime journal with bounded compaction. Reconstruct exchanged values from a random issuance ID and HMACConfidentialKey. Generate independent random static secrets and store only digests.

**Rationale** Identical retries must return the original value after restart. A digest alone cannot do this for exchanges. A single writer per account can batch durable appends before replying while verification proceeds concurrently.

**Alternatives considered** Saving User on authentication violates the I/O budget. A memory-only cache loses outstanding releases. Persisting bearer strings exposes reusable credentials. Background usage checkpoints may lose the last unflushed statistics on abrupt shutdown, never revocations or issuance decisions.

## Provider conventions

**Decision** Require a run identifier (run_id or pipeline_id), repository and determinate event. Include attempt/job identifiers when supplied. Parse workflow paths relative to the verified repository, removing URI authority and ref suffix. Leave unavailable optional values absent. Use bounded whole-string glob matching without regular-expression backtracking.

**Rationale** Mirror rules operate on common fields while reuse and auditing retain provider-specific context. Treat tag refs as branchless even when their names resemble branches.

**Alternatives considered** Inferring review status from a branch alone would admit target-context reviews. Retaining arbitrary JWT payloads for diagnostics would expose sensitive fields.

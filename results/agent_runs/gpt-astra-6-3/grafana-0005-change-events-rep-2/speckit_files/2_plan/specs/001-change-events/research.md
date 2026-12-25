# Phase 0 research

The checkout resolves the integration choices below. Wire formats, defaults beyond the specification and failure policies are proposed design decisions.

## Acceptance and retries

**Decision.** Use Grafana SQL transactions and leased background work registered in `pkg/registry/backgroundsvcs`. Commit a single immutable envelope and distinct destination jobs together. Separate enrichment from marker and silence processing.

**Rationale.** Local durable acceptance supports the latency goal during provider failures. Database time and conditional claims work across replicas. Measure contention at 14 destinations.

**Alternatives considered.** In-memory channels lose acknowledged work on restart. Synchronous fan-out couples availability to the slowest organization. An external broker adds deployment requirements.

## Evidence and search

**Decision.** Use `pkg/services/annotations` Repository.Save for individual organization annotations. Keep raw bytes and indexed fields separately. Verify live annotation access using the caller and organization on every read.

**Rationale.** SaveMany omits individual IDs. Repository.Find defaults to 100 results. Filtering only that page loses shared changes. The cleanup path in annotationsimpl/xorm_store.go can remove annotations independently.

**Alternatives considered.** Raw JSON in annotation text breaks ordinary rendering and risks numeric precision loss. A separate permanent event log violates retention.

## Credentials and consent

**Decision.** Encrypt recoverable secrets through pkg/services/secrets. Use an independent random address credential for Argo, a dedicated reader reveal operation for the current signing key and a separate write-only repository token. Rotation returns the replacement once in the operation response. Explicit reader reveal remains available per FR-03. Provide independent address regeneration for leaks.

**Rationale.** Source tags are public to annotation readers. Durable destination approvals survive user removal and can be revoked locally.

**Alternatives considered.** A UID-only URL exposes Argo access. Using the creator's session breaks ongoing delivery. Membership alone grants excessive authority.

## Provider access

**Decision.** Use Grafana HTTP client infrastructure with built-in public GitHub and GitLab mappings and server-configured exact origins for self-managed installations. Configure API base, allowed network and token binding separately. Require explicit HTTP opt-in. Validate resolved addresses at connection time, refuse redirects and restrict credentials to their bound origin and repository scope.

**Rationale.** Sender-controlled repository references cannot establish trust. Public lookups share anonymous scope only within the same destination. Private cache entries also require source and credential version.

**Alternatives considered.** Arbitrary URL fetching and revision-only caches can disclose private data. Synchronous lookup delays markers.

## Alerting and presentation

**Decision.** Use pkg/services/ngalert/notifier/silence_svc.go with a destination-scoped service identity constrained by approval. Keep returned IDs and reconcile uncertain outcomes. Share React timeline controls across dashboard scenes and Explore. Resolve automatic links at read time.

**Rationale.** The silence service applies limits and permissions. Alertmanager assigns IDs. Runtime links follow folder moves and preserve saved dashboards.

**Alternatives considered.** Direct silence storage bypasses service checks. Rewriting every linked dashboard creates unrelated revisions.

## Provisioning boundary

**Decision.** Share one command service across HTTP and file provisioning. Publish the HTTP mapping for the separately released Terraform provider and validate it against a test Grafana instance.

**Rationale.** Grafana owns the server contract. Provider release and Enterprise audit integration require coordinated downstream validation.

**Alternatives considered.** Embedding a Terraform provider in the server duplicates release infrastructure. File omission as deletion makes partial configurations destructive.

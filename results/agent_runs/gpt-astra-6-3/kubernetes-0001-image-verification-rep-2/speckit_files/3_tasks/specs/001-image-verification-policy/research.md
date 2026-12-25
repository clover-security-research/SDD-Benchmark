# Phase 0 research

## API identity and release

**Decision** — Give the native types a dedicated imageverification package with explicit groupName policy.k8s.io and distinct generated client names. Use the checkout's next available Alpha gate registration and keep v1.34 as historical product intent.

**Rationale** — staging/src/k8s.io/api/policy/v1/register.go serves the literal group policy. The checkout already targets Go 1.27.0. Verify discovery and generated names alongside disruption budgets.

**Alternatives considered** — Extending policy/v1 would change the requested wire identity. Backdating a gate would misrepresent availability.

## Admission and expressions

**Decision** — Use a Kubernetes-specific validating plugin, staged policy matching helpers and the repository CEL environment with cost limits. Compile at policy validation and cache programs by version. Delegate predicate values as data only.

**Rationale** — The plugin needs internal Pod types and pull credential resolution. Existing admission policy matching provides selector and equivalent resource semantics.

**Alternatives considered** — A webhook adds a deployment. CEL alone cannot perform authenticated evidence retrieval.

## Supply chain dependencies

**Decision** — Reuse distribution/reference, OCI digest and image-spec. Evaluate and pin compatible sigstore-go, go-tuf/v2 and go-containerregistry releases behind evidence, root and registry interfaces. Require fixture compatibility for legacy cosign payloads and DSSE, license and dependency review, offline operation and injectable transports before merging.

**Rationale** — These clients are absent from the checkout. Use maintained verifiers for signed payloads, certificate time at authenticated signing, inclusion proofs and signed checkpoints, and TUF freshness and rollback checks. Bootstrap public metadata from packaged trusted material and private metadata from operator pins.

**Alternatives considered** — Shelling out to cosign complicates cancellation and credential isolation. Handwritten proof verification adds maintenance risk.

## Isolation and consistency

**Decision** — Use structural CRDs for the two bundle scopes, synced local binding indexes and current named reads for parameters. Snapshot trust metadata per request. Restrict destinations through operator admission configuration. Use a bounded process-local LRU with absolute expiration.

**Rationale** — Team rotation must affect the next observed version. A cache hit still requires establishing current access and trust inputs. Use a current Namespace read for exemption removal.

**Alternatives considered** — Digest-only reuse mixes tenants. Persistent shared decisions complicate invalidation. Tag caching misses moves. No cache sharding is needed for Alpha.

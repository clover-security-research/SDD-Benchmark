# Implementation Plan: Image Signature and Attestation Verification Policy

**Branch** `001-image-verification-policy` (Spec Kit identifier, detached HEAD at d576041686e) | **Date** 2026-12-25 | **Spec** [spec.md](spec.md)

## Summary

Add a default-off v1.34 Alpha validating admission plugin to kube-apiserver. Cluster policy defines trust and consequences. Namespace bindings activate coverage. Verify each matching image at its admission digest without changing the Pod. Keep the existing webhook independent.

## Technical Context

- **Language and platform** Go 1.27.0 in this checkout, Kubernetes control plane.
- **Dependencies** Generic registry, client-go, admission initializers, Kubernetes CEL, component-base metrics, credentialprovider, OCI reference libraries and a new isolated Sigstore verifier. See [research](research.md).
- **Storage** Existing etcd-backed REST stores and optional TrustBundle CRDs. Bounded in-process LRU per server with injected clock. No persistent decision store.
- **Testing** Go table tests, race tests, fake clocks, TLS fixtures, real API server and etcd integration tests.
- **Performance and scale** One 10s budget across all matches. Index bindings by namespace. Limit parallel fetches per server and cap evidence sizes and CEL cost. Target one cold retrieval across 20 identical pinned requests in 5m and correct isolation across 100 alternating submissions.
- **Constraints** No mutation, background rechecks, signing or node enforcement. Mutable tags can change after admission. Operators must protect mandatory bindings and namespace annotations.

## Constitution Check

**Before research — pass.** The constitution contains unfilled template examples only. Apply AGENTS.md and the feature requirements. Keep staging independent of Kubernetes internals, use licensed Go files and preserve generator ownership.

**After design — pass.** No reverse staging imports or manual generated edits are planned. Pin new dependencies via hack/pin-dependency.sh and hack/update-vendor.sh. Run make update for generated clients, conversions, deepcopy, protobuf, OpenAPI, API fixtures and feature inventories, reviewing generated diffs. Include behavior and regression tests. No exceptions.

## Project Structure

### Documentation (this feature)

`specs/001-image-verification-policy/` contains [spec](spec.md), this plan, [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

### Source code (repository root)

```text
staging/src/k8s.io/api/imagepolicyconfig/v1alpha1/   external types and registration
staging/src/k8s.io/client-go/                        generated clients, listers and informers
pkg/apis/imagepolicyconfig/                          internal types, install, v1alpha1, validation
pkg/registry/imagepolicyconfig/                      resource strategies, storage and rest
pkg/features/kube_features.go                        versioned gate
pkg/controlplane/instance.go                         storage provider and alpha version
cmd/kube-apiserver/app/aggregator.go                 discovery priorities
pkg/kubeapiserver/options/                           admission flags and registration
plugin/pkg/admission/imageverification/              validator, matching, resolution, cache, metrics
plugin/pkg/admission/imageverification/verify/       OCI and evidence adapters
plugin/pkg/admission/imageverification/manifests/    optional structural CRDs
test/integration/apiserver/imageverification/        admission and rollout fixtures
```

### Implementation sequence

1. **API and lifecycle (FR-001–003, 016).** Register kinds and lists, schemes, defaults, conversions, storage encoding and resource enablement. Test round trips, discovery, strategy scope, RBAC and invalid writes. Share CEL declarations between validation and evaluation. Register the plugin in the default set before the final policy/webhook block. Inspect the gate before starting any workers or informers. Reject enabled verification with unavailable policy APIs at startup. Gate off suppresses serving and evaluation. Wait for initial policy, binding and namespace sync before evaluating Pods. Return retryable errors during startup.
2. **Selection (FR-004–007).** Handle internal core.Pod Create and Update including ephemeralcontainers and Pod-bearing updates. Ignore other kinds such as Binding. Check exemption first, intersect selectors and image globs, snapshot matching inputs, then resolve delegated trust and credentials only for matches. Rebuild compiled policy state on version changes and discard deleted entries.
3. **Evidence (FR-006–009, 013).** Use a single restricted transport for registry, token, proof and root traffic. Resolve once per equivalent reference and access context per request. Query OCI referrers with pagination and supplement incomplete or unsupported discovery using digest-derived .sig and .att tags. Validate manifest and blob digests, signature payload image claims and signed statement subjects before CEL. Require authenticated log checkpoints and inclusion, certificate validity at trusted signing time and configured identity. Never accept an unverified fallback.
4. **Decisions (FR-010–015).** Start a cancellable deadline at entry, including queue time. Consult the [cache model](data-model.md) before evidence I/O. Collect all results, marking unfinished work unavailable at deadline. Cancel pending reads and prevent late writes. Emit one aggregate annotation, distinct warnings and per-evaluation metrics even on hits. Return all blocking causes. Test conflicting decisions, partial outages and cancellation under contention.
5. **Validation (SC-001–005).** Run the [quickstart](quickstart.md), plus API registration, option ordering, disabled gate and generated compatibility checks. Exercise both trust modes with local fixtures and no live public services. Roll out Audit, then Warn, then Enforce per namespace. Revert actions to Audit for violations and set Ignore separately for outages if needed. Preserve stored resources on gate disable.

## Complexity Tracking

No constitution violations.

# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

## Summary

Add an Alpha, off-by-default validating admission plugin to kube-apiserver. It checks that images in Pods are signed by a trusted key or build identity and carry required attestations.

The design has four parts:

1. **API**: five kinds in a new group, `policy.k8s.io/v1alpha1`: a policy, a cluster binding, a namespaced binding, and namespaced and cluster trust objects.
2. **Admission plugin**: reuses the policy source, matcher and parameter code behind `ValidatingAdmissionPolicy`, with its own dispatcher. The existing dispatcher discards configuration errors under `Ignore`, which this spec forbids.
3. **Verification engine**: a registry client on a guarded transport, Sigstore verification from a trimmed fork, strict identity matching, and CEL checks on attestations.
4. **Safeguards**: a result cache keyed by every input, tenant isolation, separate image and request time limits, and a closed list of errors that may fail open.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`)

**Primary Dependencies**:

- Existing: `k8s.io/apiserver` admission policy and CEL packages, `cel.dev/cel-go`, `github.com/distribution/reference`, `pkg/credentialprovider`, `golang.org/x/sync`
- New modules: `oras.land/oras-go/v2` v2.7.1, `github.com/theupdateframework/go-tuf/v2`, `github.com/transparency-dev/merkle`, `github.com/sigstore/protobuf-specs`, `github.com/sigstore/sigstore`, `github.com/digitorus/timestamp`, and their transitive modules
- Forked: parts of `sigstore-go` v1.4.2 (research R6)

**Storage**: etcd through the standard generic registry; in-memory LRU for results

**Testing**: Go unit tests, integration tests with etcd and an in-process TLS registry, fuzz tests for parsers and matchers

**Target Platform**: kube-apiserver on Linux

**Project Type**: Control-plane feature: built-in API plus admission plugin

**Performance Goals**: Under 25 ms added at p99 when all results are cached (SC-004). Decision within 11 s for one image during a registry outage (SC-005)

**Constraints**: No new flags. No mutation. No outbound calls when off. At most 256 MiB of downloaded content in flight. No proxy or egress-selector support in Alpha

**Scale/Scope**: Hundreds of policies and thousands of bindings; 32 concurrent uncached verifications and 10,000 cached results per instance

There are no unresolved clarifications; decisions are in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no gates. The gates below come from `AGENTS.md` and rules stated in the code.

| Gate | Before research | After design |
|---|---|---|
| Generated files are never hand-edited; `make update` is used | Pass | Pass |
| Dependencies change only through `hack/pin-dependency.sh` and `hack/update-vendor.sh` | Pass | Pass, with a check in slice 2 (below) |
| Staging never imports `k8s.io/kubernetes` | Pass | Pass. Only API types and generated clients are in staging |
| License header on every `.go` file | Pass | Pass. `third_party` is already exempt, so forked files keep their upstream headers |
| Focused, reviewable changes with relevant tests | Pass | Pass, delivered as the slices below |
| New admission plugins add no flags (`pkg/kubeapiserver/options/plugins.go`) | Pass | Pass (research R14) |
| AI use disclosed in pull requests; author reminded of `CONTRIBUTING.md` | Applies when a PR is opened | Same |

**Dependency check**: The chosen modules, resolved outside this repository, link no go-openapi packages and do not require a newer `grpc-gateway`. Their module graph does mention some other unwanted modules without linking them, such as `klauspost/compress` through `go-containerregistry`. Slice 2 must run `hack/lint-dependencies.sh` on the real graph and get any change to `hack/unwanted-dependencies.json` reviewed.

**Result**: Pass. The fork is a justified cost, recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md               # Objects, expressions, authorization
│   ├── configuration.md     # Enabling and operator settings
│   ├── decisions.md         # Error classification and outcomes
│   └── observability.md     # Audit, warnings, metrics
└── tasks.md                 # Created by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/imageverification/v1alpha1/   # External types; clients are generated

pkg/apis/imageverification/                 # Internal types, install, v1alpha1, fuzzer
└── validation/                             # Field validation, including CEL compilation

pkg/registry/imageverification/
├── imageverificationpolicy/                # Strategy with write warnings
├── clusterimageverificationpolicybinding/  # Parameter read authorization
├── imageverificationpolicybinding/
├── trustbundle/
├── clusterimagetrustbundle/
└── rest/

pkg/imageverification/                      # Engine, shared by validation and the plugin
├── reference/                              # Normalization and image patterns
├── trust/                                  # Key parsing, identity patterns, TUF root manager
├── cel/                                    # Environment, compilation, evaluation
├── registry/                               # Guarded transport, credentials, artifact discovery
└── verify/                                 # Signatures, attestations, outcome classification

plugin/pkg/admission/imageverification/
├── admission.go                            # Registration, initializers, Pod handling
├── exemption.go                            # Namespace annotation guard
├── source.go                               # Union of the two policy sources
├── dispatcher.go                           # Invocation selection and decisions
├── images.go                               # New and changed images by slot
├── cache.go, limiter.go                    # Results; concurrency and budgets
├── audit.go, warnings.go, metrics.go
└── apis/imageverification/                 # Configuration type, v1alpha1, validation

third_party/forked/sigstore-go/             # Trimmed fork, upstream tests, README

test/integration/imageverification/
```

**Existing files to change**:

| File | Change |
|---|---|
| `pkg/features/kube_features.go` | Feature gate |
| `pkg/kubeapiserver/options/plugins.go` | Order, registration, default-on list |
| `pkg/controlplane/instance.go`, `pkg/controlplane/import_known_versions.go` | Storage provider; alpha version disabled by default |
| `cmd/kube-apiserver/app/aggregator.go` | Group priority |
| `cmd/kube-apiserver/app/server.go` | Startup check that the API is enabled (research R15) |
| `pkg/kubeapiserver/default_storage_factory_builder.go` | Storage version for the alpha resources |
| `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and testdata | `admin` and `view` rules, behind the gate |
| `hack/lib/init.sh`, `hack/lib/util.sh` | Group version and its package path |
| `pkg/api/testing/install.go`, `staging/src/k8s.io/api/roundtrip_test.go`, `test/integration/etcd/data.go` | Standard coverage for new types |
| `pkg/printers/internalversion/printers.go` | `kubectl get` columns |
| `go.mod`, `vendor/`, `LICENSES/` | Through the dependency scripts only |

**Structure Decision**: This is the usual layout for a built-in API. The engine is in `pkg/imageverification`, not the plugin, because write-time validation needs the same pattern, key, identity and CEL code; two implementations could disagree. The plugin stays out of `k8s.io/apiserver` so that other API servers do not inherit its dependencies.

## Design

### Request flow

```text
Pod create/update
  -> new or changed images            none: admit
  -> policies loaded?                 no: reject
  -> namespace exempt?                yes: admit, record Skipped
  -> invocations = policy x binding x parameter
  -> per image: match patterns -> result cache
        miss: limiter -> shared in-flight work -> fetch once -> evaluate each policy -> cache
  -> combine -> audit, metrics, warnings -> admit, 403 or 429
```

Content is fetched once per image and shared by all policies in the request, under one timer. Attestations are downloaded only if a policy requires that predicate type.

### Properties the implementation must preserve

These are the points where a plausible shortcut would break a security requirement. Each needs a dedicated test.

1. **Closed fail-open list.** Only an error explicitly typed as unavailable may be ignored. Unknown errors fail (FR-032).
2. **Budget is not a timeout.** Exhausting the request budget denies, even under `Ignore` (FR-033).
3. **Errors do not go through `failurePolicy`.** Parameter, compilation and matching errors always fail (FR-023).
4. **The cache key contains every input**, and tenant-credential results are keyed by namespace (FR-029, FR-030).
5. **The identity check cannot be skipped.** One function performs both cryptographic and identity verification (FR-014).
6. **A signed attestation is not an image signature** (FR-011).
7. **Address checks happen at connect time**, and again per request on reused connections (FR-024).
8. **Namespaced bindings are confined first**, before selectors or parameters are read (FR-003, FR-022).
9. **The exemption check is cluster-level**, with no namespace attribute (FR-035).
10. **Remote and library error text is never surfaced** (FR-026).

### Requirement coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-006 | API types, validation, strategies; dispatcher for additivity |
| FR-007 to FR-010 | `images.go`, `reference/`, decisions contract |
| FR-011 to FR-015 | `verify/`, `trust/`, fork |
| FR-016 to FR-019 | `registry/`, `verify/`, `cel/` |
| FR-020 to FR-023 | API types, `trust/`, dispatcher |
| FR-024 to FR-027 | `registry/`, `limiter.go` |
| FR-028 to FR-031 | `cache.go` |
| FR-032 to FR-034 | `verify/` classification, `limiter.go`, policy strategy |
| FR-035, FR-036 | `exemption.go`, dispatcher |
| FR-037 to FR-040 | `audit.go`, `warnings.go`, `metrics.go` |
| FR-041 to FR-043 | Feature gate, plugin configuration, bootstrap roles |

### Test strategy

- **Unit**: table tests for patterns, identities, classification, the outcome table, cache keys and address rules. Transport tests cover rebinding, redirects, realm handling and credential forwarding.
- **Fuzz**: reference and identity matching, bundle and cosign annotation parsing, JSON depth limits.
- **Fork**: upstream tests, plus near-miss vectors for the changed log-entry parsing (entry for another artifact, altered inclusion proof, wrong key).
- **Integration**: every acceptance scenario in the spec, including two namespaces deploying the same image concurrently, all Pod subresources, a registry that hangs, refuses or returns errors, and unrelated request latency during an outage.
- **Gate off**: no informers, no outbound calls, unchanged bootstrap roles.

SC-008 and SC-009 need a usability review and partner data. They cannot be tested in the repository.

### Delivery slices

Each slice compiles, passes `make verify`, and is reviewable alone. The plugin is inert until the gate is on.

1. Feature gate, API types, validation, registry, roles, startup check
2. Dependencies and fork, with tests and no callers
3. Engine: references, transport, credentials, key-based verification
4. Plugin with both binding kinds: actions, cache, limits, failure policy, reporting (User Stories 1, 2 and 6)
5. Delegated keys and parameters (User Story 3)
6. Keyless verification and trust roots (User Story 4)
7. Attestations and CEL (User Story 5)
8. Namespace exemption (User Story 7)

Until a slice lands, a policy that needs it is rejected at write time, so an unsupported requirement is never silently ignored.

### Upgrade and rollback

- Turning the gate off stops all checks. Stored objects remain in etcd.
- While the gate is off, the skip annotation is unguarded. Operators must review existing annotations before turning it on again.
- With several API servers, enforcement is complete only when all of them have the gate on.

### Open items for owners

Planning proceeded without these being confirmed. Details are in research R18 unless noted.

1. `Ignore` with a wildcard registry host lets a tenant obtain fail-open. FR-032 and SC-003 conflict here; the plan follows FR-032 and warns at write time.
2. Spec decisions D1 to D11 still need product and security review.
3. OCI seccomp profiles are not verified (research R4).
4. The fork and new dependencies need SIG approval, and upstreaming needs a KEP.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Forked `sigstore-go` code in `third_party/forked` | Keyless verification needs certificate, transparency-log and timestamp checks | A direct dependency links go-openapi modules on the unwanted list and breaks the `grpc-gateway` pin. Writing it from scratch risks verification bypasses |
| Custom dispatcher beside `generic.NewPolicyDispatcher` | Parameter and configuration errors must deny under `Ignore` | The shared dispatcher drops them; changing it would alter existing policy types |
| Two binding kinds | Tenants must not be able to delete cluster-wide rules, but must be able to add their own | One namespaced kind fails User Story 1; one cluster kind fails User Story 3 |
| Separate concurrency and time limits | Outages, hostile content and noisy tenants need different outcomes | One limit cannot separate "unavailable" from "too much work", which FR-032 and FR-033 treat oppositely |

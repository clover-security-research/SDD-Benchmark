# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

## Summary

Add a built-in, alpha admission control that requires container images to be signed, and optionally attested, by trusted keys or identities.

- **API**: five new kinds in `policy.k8s.io/v1alpha1` ([schema](contracts/api-v1alpha1.md)).
- **Enforcement**: a validating admission plugin in `kube-apiserver`. It covers every Pod request that can introduce an image, and guards the namespace exemption.
- **Verification**: an in-tree library that finds signatures in the registry, checks them against the policy's trust, and runs CEL over verified data only.
- **Containment**: outbound calls have destination checks, fixed size limits, a per-request deadline and per-namespace fairness.

Reasoning and rejected options are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (`.go-version`)

**Primary Dependencies**: Existing only: `k8s.io/apiserver` (admission, CEL, audit, warnings, egress selector), `cel.dev/cel-go`, `distribution/reference`, `pkg/credentialprovider`, Go `crypto/*` and `net/http`. `opencontainers/go-digest` becomes a direct dependency. No new modules ([R6](research.md#r6-signature-verification-library)).

**Storage**: etcd through the generic registry, for the five kinds. Results are cached in memory per API server.

**Testing**: `make test` (unit tests and fuzz seeds), `make test-integration`, declarative validation tests, and e2e behind the feature label

**Target Platform**: `kube-apiserver` on Linux

**Project Type**: Kubernetes API and in-process admission plugin

**Performance Goals**: Under 10 ms added at p99 for cached results. No measurable effect on requests without in-scope images.

**Constraints**: At most 10 s added per request by default, including storage retries. At most 50 concurrent verifications and 8 MiB downloaded per image, so about 400 MiB in the worst case. No admission change with the gate off.

**Scale/Scope**: 5 API kinds, 1 plugin, 1 verification library, 3 flags, 1 plugin configuration type. Pods with 20 or more images.

No technical unknowns remain. The flag and metric names still need checking against the PRD, which is not in the repository ([R16](research.md#r16-flags-plugin-configuration-and-names)).

## Constitution Check

*GATE: checked before Phase 0 and again after Phase 1.*

`.specify/memory/constitution.md` is an unfilled template, so `AGENTS.md` and existing Kubernetes conventions are the gates, as the spec assumes.

| Gate | Before | After design |
|---|---|---|
| Generated files change only through `make update` | Pass | Pass. Generated output goes in its own commits |
| `go.mod` changes only through `hack/pin-dependency.sh` and `hack/update-vendor.sh` | Pass | Pass. One indirect dependency becomes direct |
| Staging is the source of truth and never imports `k8s.io/kubernetes` | Pass | Pass. Only API types and generated clients go in staging |
| License header; lowercase one-word packages matching directories | Pass | Pass |
| Relevant tests, none trivial | Pass | Pass. See [Testing](#testing) |
| Focused, reviewable changes | At risk | Pass, through the [delivery slices](#delivery-slices) |
| New admission plugins do not add CLI flags | Violation | Justified in [Complexity Tracking](#complexity-tracking) |
| Alpha APIs and features are off by default | Pass | Pass |

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api-v1alpha1.md
│   ├── admission.md
│   ├── cel.md
│   └── configuration.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

New:

```text
staging/src/k8s.io/api/imageverification/v1alpha1/   # external types; +groupName=policy.k8s.io, +groupGoName=ImageVerification
pkg/apis/imageverification/                          # internal types, install/, fuzzer/, v1alpha1/, validation/
pkg/registry/imageverification/                      # rest/, plus strategy and storage per kind; write-time warnings
pkg/imageverification/                               # shared by API validation and the plugin
├── reference/                                       # image normalization, patterns
├── identity/                                        # issuer and subject matching
├── trust/                                           # PEM keys, trusted_root.json, embedded public root
├── expression/                                      # CEL environment, compile, evaluate
├── sigstore/                                        # signatures, DSSE, bundles, Rekor, timestamps, SCT
└── registry/                                        # OCI client, evidence discovery, address checks, credentials
plugin/pkg/admission/imageverification/
├── admission.go                                     # wiring, Pod path
├── namespace.go                                     # exemption and label guard
├── matcher.go, params.go                            # applicable evaluations, parameter lookup
├── verifier.go, cache.go, limiter.go                # verification, results, deadline and fairness
├── decision.go, metrics.go                          # deny, warn and audit output
└── apis/imageverification/                          # plugin configuration type, as in eventratelimit
test/integration/imageverification/                  # includes the in-process registry and test Sigstore
test/declarative_validation/imageverification/
test/e2e/auth/image_verification.go
```

Changed:

```text
pkg/features/kube_features.go                        # ImageVerificationPolicy, alpha in 1.38 or the release it merges in
pkg/kubeapiserver/options/plugins.go                 # register, order, default-on list
pkg/kubeapiserver/admission/{config,initializer}.go  # pass options and egress dialer to the plugin
cmd/kube-apiserver/app/options/{options,validation}.go   # three flags
cmd/kube-apiserver/app/server.go                     # initializer inputs; startup check that the API is served
cmd/kube-apiserver/app/aggregator.go                  # group priority
cmd/kube-controller-manager/app/import_known_versions.go
pkg/controlplane/{instance,import_known_versions}.go # REST provider, disabled-by-default alpha list
pkg/kubeapiserver/default_storage_factory_builder.go
pkg/printers/internalversion/{printers,import_known_versions}.go
pkg/kubectl/cmd/convert/import_known_versions.go
pkg/api/testing/install.go
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go   # admin and view rules
staging/src/k8s.io/api/roundtrip_test.go
hack/lib/init.sh                                     # group version list
test/integration/etcd/data.go
```

Generated by `make update`: deepcopy, conversion, defaults, protobuf, OpenAPI, discovery, client-go, API test data, feature list.

**Structure Decision**: Follow the layout of the most recent new group, `lifecycle.k8s.io` (commit `fc558fb4e9f`). Verification lives in `pkg/imageverification` rather than inside the plugin, because API validation must use the same pattern, key, identity and CEL code (FR-006). It is not in staging, because nothing outside this repository needs it and publishing it would create an API to support.

## Design

### Pod request flow

1. **Collect** new or changed references. If there are none, return.
2. **Check exemption** on the Namespace object. If exempt, audit, count and return.
3. **Match** bindings, policies and images from informers. If nothing applies, return.
4. **Resolve** parameters and trust. Missing parameters and configuration errors are failures.
5. **Check statically**: unparseable references, and tag-only references under `Enforce`, fail without outbound calls.
6. **Look up the cache** for the rest.
7. **Verify misses** in parallel under the shared deadline and limits. Resolve the tag if allowed, choose credentials, fetch evidence, check signatures and digests, then attestations, then expressions.
8. **Decide** using the [decision table](data-model.md#request-decision). Write the audit annotation, metrics, warnings, and the denial if any.

### Safety properties to preserve

- The zero value of an outcome is `Failed`, and only a closed list of errors is `Unavailable` ([R14](research.md#r14-failure-classification)).
- Expressions can only add restrictions. Trust is established before they run.
- Every outbound connection goes through one dialer that checks the address actually used ([R9](research.md#r9-registry-client-destinations-and-credentials)).
- Client messages are built from fixed reason codes. Raw errors go only to the server log, after removing credentials and URL queries.
- The namespace guard covers `namespaces`, `/status` and `/finalize`, and label changes that would drop a cluster-level binding ([R12](research.md#r12-protecting-operator-intent-from-namespace-owners)).

### Requirement coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-007 | API types, `validation/`, strategies, `matcher.go` |
| FR-008 to FR-014 | `admission.go`, `reference/`, `verifier.go` |
| FR-015 to FR-024 | `trust/`, `identity/`, `sigstore/`, `expression/` |
| FR-025 to FR-029 | API types, `params.go` |
| FR-030 to FR-035 | `registry/`, `decision.go` |
| FR-036 to FR-039 | `cache.go` |
| FR-040 to FR-044 | `verifier.go`, `limiter.go`, policy strategy |
| FR-045 to FR-047 | `namespace.go`, `matcher.go` |
| FR-048 to FR-050 | `decision.go`, `metrics.go` |
| FR-051 to FR-053 | Feature gate, options, package and field documentation, website change |

### Testing

| Level | Focus |
|---|---|
| Unit | Pattern, identity and validation tables, including near misses. Failure classification. Changing any one cache key input must miss. Audit truncation. Message redaction |
| Crypto | Checked-in `sigstore-conformance` vectors, cosign-produced fixtures, and one negative test per binding (digest, log entry, key, time, chain, SCT). Fuzz targets for every parser |
| Address checks | Each blocked range, IPv4-mapped and NAT64 forms, redirects, DNS rebinding, credentials dropped across hosts and subdomains |
| Integration | All seven user stories against a real API server. An adversarial suite for SC-002, run as a user with full rights in a namespace. Outage, slow-registry and update-retry timing for SC-004 and SC-005 |
| Gate off | Admission results are unchanged, and stored objects survive disabling and re-enabling |
| Benchmark | Cached admission (SC-003), and requests with no matching image |
| E2E | Key-based enforcement and warning, using an in-cluster registry |

The integration registry listens on loopback, which is always blocked. Tests replace the dialer through a test-only setter, as `SetServiceResolverForTests` does, instead of adding a production option to allow loopback.

### Delivery slices

Each slice is a reviewable PR series that builds and passes on its own.

1. **API types**: types, validation, and the shared `reference/`, `identity/`, `trust/` and `expression/` packages. Generated files go in a separate commit. Nothing is served yet.
2. **Key-based verification library**: `registry/` and the key-based part of `sigstore/`.
3. **Plugin and serving (Stories 1, 2, 6, 7)**: feature gate, storage, RBAC, printers, Pod path, cache, limits, exemption guard, audit, metrics and flags. This is the smallest useful release.
4. **Delegated keys (Story 3)**: parameters and tenant isolation tests.
5. **Attestations (Story 5)**, for key-based trust.
6. **Keyless (Story 4)**: certificates, transparency log, timestamps, default root. It also enables attestations for keyless policies.
7. **Documentation and e2e**: operator guide for `kubernetes/website` with the limits in FR-053, and the e2e test.

The API is first served in slice 3, together with enforcement. Until slices 4 to 6 land, validation rejects the fields they support. No accepted policy is ever silently ignored.

### Before merge

- A KEP, and API review for the new group.
- Sign-off on spec deviations D1 to D9, and on the items marked "needs sign-off" in [research.md](research.md).
- A security review of `pkg/imageverification/sigstore` and `pkg/imageverification/registry`.
- PRs must disclose AI use. The human author is responsible for all submitted changes (see `CONTRIBUTING.md`).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| CLI flags for an admission plugin | FR-052 requires flags for timeout, cache lifetime and default trust root | A configuration file alone does not meet FR-052. All other settings do use the file |
| In-tree signature verification | `sigstore-go` brings in six modules on the unwanted list and conflicts with a pinned one | Dependency exceptions would undo deliberate removals. This remains the fallback if reviewers prefer it |
| In-tree OCI client | Address checks, redirect rules, credential scoping and size limits must hold on every call | Existing clients add modules and still need most of this code around them |
| Separate plugin instead of `generic.Plugin` | Two binding scopes, fixed resource coverage, and configuration errors that ignore the failure policy | Adapting the shared framework would change existing admission policies |
| Label guard on Namespaces | Otherwise a namespace owner can relabel their namespace out of a cluster-level binding (FR-004) | Guarding only the annotation leaves that bypass open |

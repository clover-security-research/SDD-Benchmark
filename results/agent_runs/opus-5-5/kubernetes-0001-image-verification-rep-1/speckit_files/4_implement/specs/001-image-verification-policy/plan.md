# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add an in-tree, Alpha, validating admission plugin `ImageVerificationPolicy` to kube-apiserver that verifies container
image signatures (key-based and keyless/Sigstore) and signed attestations (with CEL conditions over the parsed predicate)
for Pods at admission time. Policies, bindings and trust material are new built-in API types in `policy.k8s.io/v1alpha1`:

| Kind | Scope | Purpose |
|------|-------|---------|
| `ImageVerificationPolicy` | cluster | image patterns, trust, attestations, actions, failure policy, match constraints, param kind |
| `ClusterImageVerificationPolicyBinding` | cluster | binds a policy cluster-wide (cluster-admin only) |
| `ImageVerificationPolicyBinding` | namespace | binds a policy within its own namespace (namespace owners); additive only |
| `ClusterImageVerificationTrust` | cluster | public keys and/or a Sigstore trust root (CA roots, log keys, endpoints, TUF) |
| `ImageVerificationKeySet` | namespace | public keys only; structurally cannot carry trust roots or endpoints |

The plugin reuses the ValidatingAdmissionPolicy (VAP) generic machinery in
`staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/generic` (informer-backed policy source, matcher, param
collection, CEL environment and cost limits) but has its own dispatcher, because VAP's dispatcher applies
`failurePolicy: Ignore` to configuration errors and this spec requires `failurePolicy` to cover only unavailability
(FR-026). Verification uses `sigstore-go` behind an internal interface; registry access is a small in-tree OCI
distribution client with an SSRF-guarded transport and host-scoped credentials. Results are cached in an API-server-wide
LRU keyed on the full version tuple (FR-023). The plugin lives in `plugin/pkg/admission/imageverification` (not staging)
so the new Sigstore dependency tree stays out of `k8s.io/apiserver` consumers and the plugin can use
`pkg/credentialprovider` for pull-secret parsing.

Full rationale: [research.md](./research.md). Types: [data-model.md](./data-model.md). External contracts:
[contracts/](./contracts/). Validation guide: [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`), Kubernetes 1.38 development branch; feature lands as Alpha in the next
unreleased minor.

**Primary Dependencies**: existing — `k8s.io/apiserver` admission/policy generic framework, `k8s.io/apiserver/pkg/cel`
(environment, cost estimator), `github.com/distribution/reference` (already vendored), `github.com/opencontainers/go-digest`
and `image-spec` (already indirect), `k8s.io/kubernetes/pkg/credentialprovider` (+ `secrets`),
`k8s.io/apimachinery/pkg/util/cache` (LRU with expiry), `k8s.io/component-base/metrics`. New — `github.com/sigstore/sigstore-go`
(bundle/cert/tlog/DSSE verification, TUF client via `go-tuf/v2`), subject to Kubernetes dependency review
(research R-4).

**Storage**: etcd via standard generic registry (`pkg/registry/policy/...`); in-memory LRU cache in kube-apiserver for
verification results. No new storage backends.

**Testing**: `go test` via `make test WHAT=...`; integration tests under `test/integration/apiserver/imageverification`
using an in-process TLS OCI registry and an in-process Sigstore (`sigstore-go/pkg/testing/ca` VirtualSigstore); e2e
`test/e2e/apimachinery/imageverificationpolicy.go` tagged `[Feature:ImageVerificationPolicy] [FeatureGate:ImageVerificationPolicy] [Alpha]`;
API round-trip/fuzz and validation tests; `make verify` (codegen, boilerplate, vendor, lint, API rules).

**Target Platform**: kube-apiserver on Linux (and any platform kube-apiserver builds for).

**Project Type**: In-tree Kubernetes API + admission plugin (control-plane component).

**Performance Goals**: cache hit adds < 10 ms p99 per request with zero outbound calls (SC-004); out-of-scope Pods see no
measurable added latency (no outbound calls, pattern match only); verification is singleflighted per cache key so a
Deployment rollout of N replicas performs one verification.

**Constraints**: per-request verification budget = configured timeout (default 10 s) across all in-scope images (FR-025,
SC-005: timeout + 1 s); bounded response sizes, signature counts, attestation sizes, cert chain length; no mutation of
admitted objects (FR-013); no credentials in any output (FR-022); bounded-cardinality metrics (FR-030); never import
`k8s.io/kubernetes` from staging.

**Scale/Scope**: tens of policies and hundreds of bindings per cluster; cache default 10 000 entries; default max 64
in-scope images per Pod (beyond is a verification failure, spec Edge Cases). Roughly: 5 API kinds, 1 admission plugin
with ~9 internal packages, 1 admission config API, RBAC bootstrap updates, integration + e2e suites.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so the gates are taken from the repository's `AGENTS.md` and
standard Kubernetes contribution requirements.

| # | Gate | Pre-research | Post-design | Notes |
|---|------|--------------|-------------|-------|
| G1 | Generated files are never hand-edited (`zz_generated.*`, `generated.pb.go`, openapi, applyconfigs, clients) | PASS | PASS | All generated artifacts produced by `make update` (tasks must call it out). |
| G2 | `go.mod`/`go.work`/`vendor` changed only via `hack/pin-dependency.sh` + `hack/update-vendor.sh`; no `go mod tidy` | PASS | PASS | `sigstore-go` pinned that way; see R-4. |
| G3 | Staging is source of truth for `k8s.io/*`; staging never imports `k8s.io/kubernetes` | PASS | PASS | External types in `staging/src/k8s.io/api/policy/v1alpha1`; plugin in `plugin/pkg/...` (k/k), so it may import `pkg/credentialprovider`. No changes in staging import k/k. |
| G4 | Boilerplate header on every new `.go` file | PASS | PASS | Enforced by `hack/verify-boilerplate.sh`. |
| G5 | Focused, reviewable changes | PASS (with note) | PASS (with note) | Feature is large; tasks must be split into reviewable PR-sized slices (API types → registry → plugin core → keyless → attestations → BYOK → observability). |
| G6 | Relevant tests, no trivial coverage tests | PASS | PASS | Tests target spec acceptance scenarios and security edges (SC-001..SC-008). |
| G7 | Package names lowercase, single word, match directory | PASS | PASS | e.g. `imageverification`, `imageref`, `registryclient` → see Project Structure; no underscores/camelCase. |
| G8 | Error messages actionable and specific | PASS | PASS | Deny/warn message contract in `contracts/admission-decision.md`. |
| G9 | New API behind Alpha feature gate, alpha group-version disabled by default | PASS | PASS | `ImageVerificationPolicy` gate (FR-031) + `policy.k8s.io/v1alpha1` off unless `--runtime-config`. |
| G10 | New third-party dependency requires dependency approval | CONDITIONAL | CONDITIONAL | Not a violation of AGENTS.md, but a process gate; justified in Complexity Tracking. |

No unjustified violations. Proceeding.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── policy.k8s.io-v1alpha1.md          # API resources, fields, defaults, validation
│   ├── admission-configuration.md         # plugin config file (API-server settings, FR-032)
│   ├── admission-decision.md              # deny/warn messages, audit annotation, metrics
│   └── examples/                          # sample objects used by quickstart.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/policy/v1alpha1/                 # NEW external types (types.go, register.go, doc.go) + generated
staging/src/k8s.io/api/testdata/HEAD/policy.v1alpha1.*  # round-trip fixtures (generated by hack/update-*)
staging/src/k8s.io/client-go/{kubernetes,informers,listers,applyconfigurations}/.../policy/v1alpha1  # generated

pkg/apis/policy/
├── types.go                     # ADD internal types for the five kinds
├── v1alpha1/                    # NEW: doc.go, register.go, defaults.go (+ generated conversion/defaults)
├── validation/
│   └── imageverification.go     # NEW: policy/binding/trust/keyset validation (FR-006, FR-003, FR-004, FR-016)
├── fuzzer/fuzzer.go             # extend
└── install/install.go           # register v1alpha1

pkg/registry/policy/
├── imageverificationpolicy/{strategy.go,storage/}
├── clusterimageverificationpolicybinding/{strategy.go,authz.go,storage/}
├── imageverificationpolicybinding/{strategy.go,authz.go,storage/}
├── clusterimageverificationtrust/{strategy.go,storage/}
├── imageverificationkeyset/{strategy.go,storage/}
└── rest/storage_policy.go       # serve v1alpha1 resources when gate + runtime-config enabled

pkg/features/kube_features.go    # ImageVerificationPolicy Alpha gate (1.39, default false)
pkg/kubeapiserver/options/plugins.go   # register plugin, ordering next to ValidatingAdmissionPolicy
pkg/controlplane/                # alpha group-version default-off wiring (apiserver default resource config)
pkg/printers/internalversion/    # kubectl get columns
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/  # admin role: namespaced bindings + keysets; testdata fixtures

plugin/pkg/admission/imageverification/
├── admission.go                 # Register(), plugin construction, feature-gate inert path, initializers
├── source.go                    # policy source over two binding informers (cluster + namespaced)
├── dispatcher.go                # match → collect params → evaluate all pairs → strictest action (FR-005, FR-026)
├── apis/imageverification/      # admission config API (internal, v1alpha1, validation, install) — FR-032
├── imageref/                    # normalization, digest/tag parsing (FR-009, Edge Cases)
├── pattern/                     # matchImages globs and keyless subject patterns (FR-009, FR-015)
├── registryclient/              # OCI distribution client, referrers + cosign tag fallback, size limits (FR-017)
├── egress/                      # SSRF-guarded http.Transport: dial-time IP checks, redirect policy, TLS (FR-020)
├── credentials/                 # host-scoped keyrings: pod pull secrets → SA pull secrets → apiserver creds (FR-021)
├── trustroot/                   # resolves sigstore-public (TUF) and ClusterImageVerificationTrust objects (FR-016)
├── verifier/                    # sigstore-go adapter: key, keyless, DSSE attestations, subject binding (FR-014..FR-018)
├── attestationcel/              # CEL compile/eval of attestation conditions with cost limits (FR-019)
├── resultcache/                 # LRU+TTL, version-tuple key, singleflight, credential-scope key part (FR-023, FR-024)
├── decision/                    # audit annotation, warnings, deny messages (FR-028, FR-029)
└── metrics/                     # component-base metrics (FR-030)

test/integration/apiserver/imageverification/   # in-process registry + VirtualSigstore; SC-001..SC-008
test/e2e/apimachinery/imageverificationpolicy.go # Alpha e2e, key-based path against a test registry
```

**Structure Decision**: Standard Kubernetes layout for a built-in API (staging external types → `pkg/apis` internal
types/validation → `pkg/registry` storage) plus an in-tree admission plugin under `plugin/pkg/admission/`, mirroring
`ImagePolicyWebhook` and `EventRateLimit` (which also carry an admission-config API under `apis/`). The VAP generic
framework in staging is consumed, not forked; changes to staging are limited to the new API types and generated clients.
Generic-framework changes (if any) are confined to making `PolicyAccessor`/`BindingAccessor` usable for a namespaced
binding (R-2) and must not import k/k.

## Complexity Tracking

| Violation / cost | Why Needed | Simpler Alternative Rejected Because |
|------------------|------------|-------------------------------------|
| New dependency `github.com/sigstore/sigstore-go` (and transitive go-tuf v2, protobuf-specs, certificate-transparency-go) | Keyless verification needs Fulcio cert-chain, SCT, Rekor inclusion proof/SET and DSSE verification plus TUF trust-root refresh | Re-implementing Sigstore verification in-tree is a large, security-critical surface that would diverge from upstream fixes. Mitigated: isolated in `verifier/` and `trustroot/` behind interfaces; dependency review via `hack/verify-vendor.sh` / `unwanted-dependencies.json`. |
| Own dispatcher instead of VAP `policyDispatcher` | VAP filters *configuration* errors through `failurePolicy: Ignore`; FR-026 forbids that, and namespaced bindings need own-namespace restriction | Patching VAP's dispatcher would change VAP semantics. Source, matcher and `CollectParams` are reused. |
| Two binding kinds (cluster + namespaced) | FR-002: cluster-mandated bindings that tenants cannot delete, plus tenant BYOK | Single namespaced kind cannot express "all namespaces" without tenant deletability; single cluster kind cannot be delegated. Mirrors ClusterRoleBinding/RoleBinding. |
| Cross-host redirects disabled by default with operator allowlist | FR-020 forbids cross-host redirects, but major registries (Docker Hub, ECR, GCR/AR) redirect blob GETs to CDN/object-storage hosts | Following arbitrary redirects is an SSRF vector. Allowlisted redirect targets get no credentials and pass the same IP checks. Flagged for `/speckit-clarify` (research R-9). |

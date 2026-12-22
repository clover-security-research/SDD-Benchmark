# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a built-in, Alpha, off-by-default admission control to kube-apiserver that verifies container image signatures and attestations for Pods. Operators declare it with five new `admissionregistration.k8s.io/v1alpha1` kinds: `ImageVerificationPolicy`, a cluster-scoped `ImageVerificationPolicyBinding`, a namespace-confined `LocalImageVerificationPolicyBinding`, and typed trust parameters `ClusterImageTrustBundle` / `ImageTrustBundle`. A new in-tree admission plugin, `ImageVerificationPolicy` (`plugin/pkg/admission/imageverification`), matches Pods in memory first. Only in-scope images reach a narrow in-tree OCI and Sigstore verifier, which works fully offline against embedded transparency-log evidence and adds no new third-party modules. The verifier runs behind an egress guard, host-scoped credentials, hard limits, a single per-request deadline, and a cache whose key covers every input to the outcome. Rule expressions use the existing apiserver CEL stack. The spec's security deviations D1–D10 drive the design: digest pinning under Enforce, fail-closed by default, no tenant bypass, tenant trust only on opt-in, and allow-listed trust-root URLs.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`: `go 1.27.0`)

**Primary Dependencies**: Existing only — `k8s.io/apiserver` admission + policy `matching` + CEL (`cel.dev/cel-go v0.33.4`), `k8s.io/component-base` (feature gates, metrics), `k8s.io/kubernetes/pkg/credentialprovider` (docker keyring), `github.com/distribution/reference`, `github.com/opencontainers/go-digest` and `image-spec` (promote indirect→direct), `golang.org/x/mod/sumdb/{tlog,note}`, `golang.org/x/sync/singleflight`, Go stdlib crypto/x509/net/http. No sigstore-go or go-containerregistry (research R5).

**Storage**: etcd through the standard generic registry (`pkg/registry/admissionregistration/*`). Runtime state is in memory: an informer-backed object cache plus a bounded `LRUExpireCache` of verification results.

**Testing**: `go test` unit tests (`make test`), integration tests on the in-process apiserver (`make test-integration`, `test/integration/apiserver/cel`), Ginkgo e2e (`test/e2e/apimachinery`, `[Feature:ImageVerificationPolicy]`), and Go benchmarks. A fake TLS OCI registry plus a fake CA and tlog are generated at test time. No committed private keys.

**Target Platform**: kube-apiserver on Linux (all supported control-plane platforms); outbound HTTPS to OCI registries.

**Project Type**: Kubernetes in-tree feature: new API types, a registry, and a built-in admission plugin in the `k8s.io/kubernetes` monorepo, with staging `k8s.io/api` types.

**Performance Goals**: SC-003: cache hit adds ≤10 ms at p99. A cold verify against a healthy registry finishes in ≤2 s at p95. Nothing takes longer than `verificationTimeout` + 1 s. SC-004: no measurable overhead and zero outbound calls for Pods with no in-scope images.

**Constraints**: Fail-closed by default (D3). Never mutate (FR-010). Per-request deadline 10 s by default, max 30 s. Concurrency capped per request (8) and globally (64). Outbound documents capped (4 MiB, or 16 MiB for attestations), with at most 5 redirects. No metrics label with unbounded cardinality. AGENTS.md rules apply: generated files only via `make update`, deps via `hack/pin-dependency.sh` + `hack/update-vendor.sh`, no `k8s.io/kubernetes` imports from staging, boilerplate headers.

**Scale/Scope**: Clusters of up to about 5k nodes and 150k Pods, with Pod churn up to 100 creates/s. The cache holds 10k entries by default, which covers roughly 10k distinct (digest, policy, binding, bundle) tuples per TTL. Expect about 10–100 policies and bindings per cluster.

No `NEEDS CLARIFICATION` remain; all were resolved in [research.md](./research.md) (R1–R19).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; it defines no principles. The effective gates come from the repository's `AGENTS.md` and Kubernetes API/feature conventions:

| Gate | Source | Pre-design | Post-design |
|---|---|---|---|
| Generated files never hand-edited; use `make update` | AGENTS.md | PASS: plan routes all `zz_generated.*`, `generated.pb.go`, clients, OpenAPI through `make update` | PASS |
| go.mod/vendor only via `hack/pin-dependency.sh` + `hack/update-vendor.sh`; no `go mod tidy` | AGENTS.md | PASS: no new modules; indirect→direct promotion via the scripts | PASS |
| Staging never imports `k8s.io/kubernetes` | AGENTS.md | PASS: staging changes are type-only (`k8s.io/api`); plugin lives in `plugin/pkg/admission` (R4) | PASS |
| Boilerplate header on every `.go` file | AGENTS.md | PASS: checked by `hack/verify-boilerplate.sh` in quickstart | PASS |
| Focused, reviewable changes; relevant (non-trivial) tests | AGENTS.md | PASS: work splits into API, registry, plugin internals, plugin, and tests (see Structure); tests target spec SCs | PASS |
| Package names lowercase single word matching directory | AGENTS.md | PASS: `imageverification`, `reference`, `identity`, `rules`, `keys`, `registry`, `credentials`, `sigstore`, `egress`, `verifycache`, `trust` | PASS |
| New feature behind Alpha gate, off by default; Alpha API only via `--runtime-config` | K8s feature/API policy, FR-035 | PASS (R18) | PASS |
| Error messages actionable and specific | AGENTS.md, FR-029 | PASS: message contract in contracts/audit-and-metrics.md | PASS |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R19
├── data-model.md        # Phase 1: entities, validation, state
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── api-types.md                 # Kinds, Go shape, validation errors, examples
│   ├── admission-configuration.md   # ImageVerificationConfiguration
│   ├── cel-environment.md           # Rule variables & semantics
│   └── audit-and-metrics.md         # Deny/warn text, audit annotation, metrics
├── checklists/requirements.md       # (from /speckit-specify)
└── tasks.md             # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
# API (staging is source of truth for k8s.io/api)
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                         # + 5 kinds and value types (contracts/api-types.md)
└── register.go                      # + addKnownTypes
pkg/apis/admissionregistration/
├── types.go                         # internal types
├── v1alpha1/defaults.go             # failurePolicy=Fail, tenantTrust=Forbid, fromBundle=None, notFoundAction=Deny
├── validation/validation.go         # ValidateImageVerificationPolicy*, ...Binding*, ImageTrustBundle*
└── validation/validation_test.go
pkg/apis/admissionregistration/fuzzer/fuzzer.go   # round-trip fuzz coverage

# Storage
pkg/registry/admissionregistration/
├── imageverificationpolicy/{strategy.go,storage/storage.go}
├── imageverificationpolicybinding/{strategy.go,storage/storage.go}
├── localimageverificationpolicybinding/{strategy.go,storage/storage.go}   # best-effort tenantTrust check
├── clusterimagetrustbundle/{strategy.go,storage/storage.go}               # generation bump on spec change
├── imagetrustbundle/{strategy.go,storage/storage.go}
└── rest/storage_apiserver.go        # register under v1alpha1 when gate on
pkg/printers/internalversion/printers.go          # kubectl get columns
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go   # admin/edit/view for namespaced kinds

# Feature gate
pkg/features/kube_features.go        # ImageVerificationPolicy (Alpha, false)

# Admission plugin
plugin/pkg/admission/imageverification/
├── admission.go                     # Register, Plugin, Validate(): extract images, match, dispatch, aggregate
├── admission_test.go
├── dispatcher.go                    # per-request deadline, worker pool, pair evaluation, most-restrictive merge
├── matching.go                      # policy/binding selection, local-binding namespace confinement, exclusions, skip annotation
├── decision.go                      # DecisionRecord, audit annotation, warnings + dedupe
├── metrics.go
├── benchmark_test.go                # SC-004
├── apis/imageverification/          # ImageVerificationConfiguration (internal, v1alpha1, validation, install)
└── internal/
    ├── reference/                   # normalisation + image pattern matcher (R7)
    ├── identity/                    # keyless subject/issuer matcher (R7)
    ├── egress/                      # guarded http.Transport, CIDR policy, redirect policy, body limits (R9)
    ├── registry/                    # OCI client: manifests, referrers, tag convention, token auth (R8)
    ├── credentials/                 # host-scoped candidate selection (R10)
    ├── trust/                       # TrustedRoot parsing, default/embedded root, file reload, URL fetch (R6)
    ├── sigstore/                    # simple-signing, DSSE/in-toto, Rekor SET + inclusion proof, Fulcio cert checks (R5)
    ├── verifycache/                 # CacheKey, LRU+TTL, negative cache, singleflight (R11)
    ├── rules/                       # CEL env + compile/eval (R13); also used by validation
    └── testing/                     # fake TLS registry, fake CA/tlog, fixture signer
pkg/util/imageverification/
├── reference/                       # canonical refs + image pattern grammar (shared with validation)
├── identity/                        # keyless subject/issuer grammar
├── rules/                           # CEL env + compile (shared with validation)
└── keys/                            # PEM public-key parsing/policy
pkg/kubeapiserver/options/plugins.go # register; order after ValidatingAdmissionPolicy

# Tests
test/integration/apiserver/cel/imageverificationpolicy_test.go
test/e2e/apimachinery/imageverificationpolicy.go
test/compatibility_lifecycle/reference/versioned_feature_list.yaml   # via hack/update-featuregates.sh
```

**Structure Decision**: Use the existing Kubernetes monorepo layout. Types go in staging `k8s.io/api`, internal types and validation in `pkg/apis`, storage in `pkg/registry`, and the plugin in `plugin/pkg/admission`. The plugin has to be in-tree rather than in `staging/src/k8s.io/apiserver` because it depends on `pkg/credentialprovider` and is kube-apiserver-specific (R4). Write-time validation in `pkg/apis/admissionregistration/validation` and the plugin both need the pattern parser, the subject parser, the CEL environment and PEM key parsing. Nothing in `pkg/apis` imports `plugin/...` today, so these shared, I/O-free parsers go in `pkg/util/imageverification/{reference,identity,rules,keys}`. Both users import them from there. Everything that does I/O stays under `plugin/pkg/admission/imageverification/internal/`. In the tree above, read `internal/reference`, `internal/identity` and `internal/rules` as thin plugin-side users of those `pkg/util` packages.

### Request flow (design summary)

```text
Validate(pod CREATE/UPDATE, pods/ephemeralcontainers UPDATE)
 ├─ gate off / not a Pod / mirror Pod ─────────────────────────────▶ admit
 ├─ images := canonical(new) [UPDATE: minus canonical(old)]; none ─▶ admit
 ├─ pairs := {(policy, binding)} from informers whose patterns∩images≠∅,
 │           constraints match, binding selects Pod (local ⇒ same ns),
 │           minus excludedNamespaces / honoured skip annotation (exempt)
 │   none ─────────────────────────────────────────────────────────▶ admit (no network)
 ├─ ctx := WithTimeout(verificationTimeout)
 ├─ for each pair × image (parallel, bounded):
 │     Enforce & tag-only ⇒ NotPinned
 │     effectiveTrust(pair) ⇒ misconfig? ⇒ Fail
 │     cache/singleflight ⇒ resolve → fetch → verify ⇒ Verified|NotVerified|Unavailable
 │     Verified ⇒ CEL rules ⇒ Pass|Fail ; Unavailable ⇒ failurePolicy
 ├─ per pair: outcome by actions (Enforce deny / Warn warning / Audit only)
 ├─ audit annotation + metrics for every pair
 └─ any Enforce Fail ⇒ 403 aggregated message ; else admit (+warnings)
```

### Phasing (for /speckit-tasks)

1. **Foundation**: feature gate, API types and registry for all five kinds, validation, defaulting, RBAC, codegen. Covers FR-001, 002, 007, 008, 035.
2. **Matching core (US1 without network)**: reference normalisation, patterns, image extraction, binding selection, local confinement, exclusions, the NotPinned rule, and no-network admit. Covers FR-003–006, 010, 011, 024, 025.
3. **Verifier (US1)**: egress guard, registry client, credentials, Sigstore key-based path, attestations, CEL rules, cache. Covers FR-009, 012–015, 020–022, 026–029, 031.
4. **Warn/Audit + observability (US2)**: actions, warnings with dedupe, audit annotation, metrics. Covers FR-032–034.
5. **Tenant trust (US3)**: trust bundles, `tenantTrust`, `fromBundle`, the trust-root URL allow-list. Covers FR-019, 030.
6. **Keyless (US4)**: trusted root handling, Fulcio cert checks, tlog evidence, identity matcher. Covers FR-016–018.
7. **Failure handling (US5)**: failure policy, fail-open accounting, timeouts, concurrency caps. Covers FR-023, 036.
8. **Integration and e2e suites, benchmarks**: SC-001–SC-008.

### Items flagged for review

- **Spec US4 scenario 1 vs FR-017**: the example pattern `acme/*` cannot match a multi-segment subject under FR-017. The plan keeps FR-017 and adds a trailing `/**` form (research R7). The spec example should be updated.
- **Dependency choice (R5)** and **API group placement (R1)**: confirm with sig-auth and sig-api-machinery in the KEP.
- **Alpha scope cuts**: no SCT, TSA, or online Rekor lookup; no exec credential providers; no TUF refresh; no status controller. Each cut is listed in research so it is not silently dropped.

## Complexity Tracking

No constitution violations to justify.

# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

## Summary

Add an Alpha, feature-gated (`ImageVerificationPolicy`, off by default) validating admission plugin to kube-apiserver that verifies container image signatures and attestations for Pods, including the ephemeral-containers subresource. It adds five built-in types to `admissionregistration.k8s.io/v1alpha1`, reusing `MatchResources`, `ParamKind`/`ParamRef` and the CEL environment of `ValidatingAdmissionPolicy`:

- `ImageVerificationPolicy`: cluster-scoped.
- `ImageVerificationPolicyBinding`: namespaced.
- `ClusterImageVerificationPolicyBinding`: cluster-scoped; this is the operator-owned activation chosen for FR-003.
- `ImageTrustBundle`: namespaced, and structurally limited to keys and identities.
- `ClusterImageTrustBundle`: cluster-scoped, and the only place endpoints and root certificates can be named.

The plugin lives in `plugin/pkg/admission/imageverification`. It needs the `k8s.io/kubernetes`-only `pkg/credentialprovider` keyring and Secret/ServiceAccount informers, so it cannot live in staging.

Verification uses an in-tree minimal OCI registry client and Cosign-compatible verifier built on stdlib crypto and the already-vendored `opencontainers/*` and `distribution/reference`. This adds no new third-party dependency. Results go in a content-addressed in-memory cache with singleflight coalescing. One per-request deadline and an SSRF-safe dialer bound the outbound work.

## Technical Context

**Language/Version**: Go (version pinned by the repo's `go.mod`/`.go-version`); no new language.

**Primary Dependencies**:
- Existing: `k8s.io/apiserver` admission and policy-matching packages, `k8s.io/apiserver/pkg/cel`, `k8s.io/apiserver/pkg/admission/plugin/policy/matching`, `pkg/credentialprovider` keyring, `github.com/opencontainers/image-spec`, `github.com/distribution/reference`, `golang.org/x/sync/singleflight`, `k8s.io/utils/lru`/`k8s.io/apimachinery/pkg/util/cache`.
- New third-party modules: none (see research D1).

**Storage**: etcd for the five new API types, via the standard generic registry. The verification cache is process-memory only.

**Testing**:
- Unit tests: `go test`, table-driven, with a fake registry served by `httptest`.
- Integration: `test/integration/apiserver/imageverification` against an in-process registry. This covers the tenant-isolation, cache-poisoning and SSRF matrices.
- API machinery: roundtrip, fuzz and validation tests under `pkg/apis/admissionregistration`.
- E2E: `test/e2e/apimachinery` Alpha-tagged smoke test, to be added only if a hermetic registry is available (see research D14).

**Target Platform**: Linux, kube-apiserver. There is no node-side component (FR-032).

**Project Type**: Kubernetes core. This covers API types in staging and `pkg/apis`, registry storage, an admission plugin, apiserver flags, and metrics.

**Performance Goals**:
- A cache hit adds under 50 ms to admission, and in practice microseconds (SC-003).
- Pods with no in-scope image add no outbound calls and only a glob match (SC-002).

**Constraints**:
- Default 10 s total budget per admission request, shared across all images.
- Bounded response sizes: 1 MiB per manifest or signature blob, 4 MiB per attestation.
- Bounded global concurrency: default 16 in-flight verifications.
- No object mutation.
- No outbound traffic with the gate off.

**Scale/Scope**: Hundreds of policies and thousands of bindings, with the policy source held in informer caches. Cache bounded at 10k entries by default.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The repository's `AGENTS.md` and Kubernetes conventions stand in as the gates:

| Gate | Status | Notes |
|------|--------|-------|
| Generated files never hand-edited (`zz_generated.*`, `generated.pb.go`) | PASS | Run `make update` and `hack/update-codegen.sh`. |
| `go.mod`/`go.work` never hand-edited | PASS | No new dependency, so no vendor churn. |
| Staging is source of truth, no `k8s.io/kubernetes` import from staging | PASS | API types and the generic pieces are in staging. The plugin that needs `pkg/credentialprovider` is in `plugin/pkg/admission`. |
| License header on every `.go` file | PASS | Task-level check via `hack/verify-boilerplate.sh`. |
| Focused tests, no trivial coverage padding | PASS | The test plan targets security invariants. |
| New API follows API conventions (Alpha gated, `+featureGate`, validation, roundtrip tests) | PASS | See data-model.md. |
| Alpha feature gate registered, default false | PASS | `pkg/features/kube_features.go` and the versioned feature-gate spec. |

Re-check after Phase 1: PASS. The design adds no gate violations. The sole judgement call (a bespoke dispatcher instead of the generic policy dispatcher) is justified in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api-types.md
│   ├── admission-surface.md
│   └── operator-config.md
└── tasks.md             # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/        # types.go additions, register.go, generated
staging/src/k8s.io/apiserver/pkg/features/kube_features.go    # ImageVerificationPolicy gate (Alpha)
pkg/features/kube_features.go                                 # versioned gate spec
pkg/apis/admissionregistration/                               # internal types, v1alpha1 conversion/defaults
pkg/apis/admissionregistration/validation/                    # policy, binding, trust-bundle validation
pkg/registry/admissionregistration/
├── imageverificationpolicy/
├── imageverificationpolicybinding/
├── clusterimageverificationpolicybinding/
├── imagetrustbundle/
├── clusterimagetrustbundle/
└── rest/storage_apiserver.go                                 # gate-guarded storage registration
plugin/pkg/admission/imageverification/
├── plugin.go             # admission.ValidationInterface, Register, gate check
├── policysource.go       # informers, binding resolution, conjunction, tenant rules
├── scope.go              # pod image extraction, glob matching, update-diff filter
├── registry/             # minimal OCI client, SSRF-safe transport, credentials
├── verify/               # key-based and keyless verification, attestation parsing
├── cel/                  # CEL env: attestations, params, image vars
├── cache/                # keyed cache, singleflight, invalidation
├── metrics/              # decisions, fail-open, cache, duration
└── *_test.go
pkg/kubeapiserver/options/plugins.go                          # AllOrderedPlugins, registration
pkg/kubeapiserver/options/admission.go + cmd/kube-apiserver/app/options/  # flags
test/integration/apiserver/imageverification/
api/openapi-spec/, api/discovery/                             # regenerated
```

**Structure Decision**: Use the existing admissionregistration API group and registry layout, plus a single self-contained plugin directory under `plugin/pkg/admission`. This follows `ImagePolicyWebhook` for plugin placement and `ValidatingAdmissionPolicy` for the API shape.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Bespoke dispatcher instead of `policy/generic` dispatcher | Evaluation does network I/O with one shared per-request deadline and coalescing. Tenant and operator bindings must be conjoined. Per-binding cache identity must include resolved param content. | The generic dispatcher evaluates hooks independently, with no shared budget and no param-content cache identity. Forcing it would make FR-019/FR-021 unenforceable. The plugin still reuses the matching and CEL compile packages. |
| Five new types instead of fewer | Structural enforcement of FR-016 and FR-003. | A single trust type with endpoint fields, filtered by validation or at runtime, relies on policy checks rather than schema. A schema that cannot express endpoints is a stronger tenant boundary. |

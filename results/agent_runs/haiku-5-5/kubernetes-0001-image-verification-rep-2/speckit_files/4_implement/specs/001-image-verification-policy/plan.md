# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` (feature directory name; no git branch was created, HEAD is detached) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

**Note**: Filled in by the `/speckit-plan` command. Phase 0 output is [research.md](research.md). Phase 1 outputs are [data-model.md](data-model.md), [contracts/api.md](contracts/api.md), [contracts/audit-and-warnings.md](contracts/audit-and-warnings.md), and [quickstart.md](quickstart.md).

## Summary

Add a validating admission feature to kube-apiserver that verifies container image signatures (cosign key-based and keyless) and SLSA-style attestations before Pods are admitted. Operators declare cluster-scoped `ImageVerificationPolicy` objects, activate them per namespace with `ImageVerificationPolicyBinding`, and supply trust material through `TrustBundle` objects. The feature runs Enforce, Warn, and Audit actions, a per-policy `failurePolicy` (default `Ignore`), a bounded decision cache, and an audit annotation per admission event. It is gated behind the Alpha feature gate `ImageVerificationPolicy` and is off by default.

Technical approach: reuse the admission patterns of ValidatingAdmissionPolicy (policy/binding model, CEL, failure policy semantics, audit annotations, warnings). Put the signature and attestation logic in a new in-tree plugin package that uses `sigstore-go` for verification and `go-containerregistry` for registry access. The API types live in staging as `imageverification.k8s.io/v1alpha1`. Decisions are recorded in [research.md](research.md), and deviations from the spec are listed below.

## Technical Context

**Language/Version**: Go, toolchain from `go.mod` (`go 1.27.0`).

**Primary Dependencies**:
- Existing: `k8s.io/apiserver` admission, the policy framework under `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/` (matching, config), CEL under `staging/src/k8s.io/apiserver/pkg/cel/`, `k8s.io/apimachinery/pkg/util/cache` (`LRUExpireCache`), `k8s.io/component-base/metrics`, client-go informers and listers.
- New (not vendored today): `github.com/sigstore/sigstore-go` (bundle, certificate chain, transparency log, TUF trust root) and `github.com/google/go-containerregistry` (manifest reads, digest resolution, referrers, auth). Added with `hack/pin-dependency.sh` and vendored with `hack/update-vendor.sh`. No `go mod tidy`.

**Storage**: Three new built-in kinds in etcd through the standard registry: `ImageVerificationPolicy`, `ImageVerificationPolicyBinding`, `TrustBundle`. Decision cache is in-process memory only.

**Testing**: `make test WHAT=...` for unit tests; `make test-integration WHAT=./test/integration/imageverification` for apiserver integration; an e2e spec under `test/e2e/apimachinery/` tagged `[Feature:ImageVerificationPolicy]`. Test registry is an in-process `go-containerregistry` registry with recorded signature and attestation fixtures. No CI test calls public Sigstore.

**Target Platform**: Linux kube-apiserver. No node-side component (FR-044).

**Project Type**: In-tree Kubernetes API group plus kube-apiserver admission plugin (library + service).

**Performance Goals**:
- Pods with no covered image: no network call, and matching work is in-memory (SC-002).
- Admission call bounded by `verification timeout + 1s` per image (FR-026, SC-003).
- At least 95% of repeat digest admissions inside the cache TTL do not contact the registry or transparency log (SC-004), measured per apiserver instance (see deviations).

**Constraints**:
- Gate off: no new resource served, admission unchanged (FR-041).
- Never mutate Pod fields (FR-043).
- Credential material never appears in audit records, warnings, or errors (FR-033).
- Indeterminate outcomes never cached (FR-030).
- Tag references resolved on every admission (FR-031).

**Scale/Scope**: Operator-managed policy count in the tens, bindings per namespace, Pods with a handful of images each. Decision cache bounded by LRU size (value chosen in implementation, exposed as a metric). In-scope for Alpha: key and keyless trust, attestation predicate checks, Enforce/Warn/Audit, failure policy, namespace skip, namespace-owned keys. Out of scope: mutation, scanning, signing, node components (spec N1–N4).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has placeholder principles and no ratified governance text. No constitution gate can be evaluated, so the gates below come from the repository's `AGENTS.md`, which is the operative rule set for this codebase.

| Gate (source: `AGENTS.md`) | Status | How the plan meets it |
|---|---|---|
| Generated files are read-only (`zz_generated.*`, `generated.pb.go`) | PASS | All generated output comes from `make update`. No hand edits are planned. |
| `go.mod` and `go.work` are generated | PASS with action | New deps added only through `hack/pin-dependency.sh` and `hack/update-vendor.sh`. No `go mod tidy`. |
| Staging is source of truth; staging never imports `k8s.io/kubernetes` | PASS | Staging holds only API types and the feature-gate constant. The plugin and verifier are in the root tree (`plugin/pkg/admission/imageverification/`). |
| Boilerplate header on every `.go` file | PASS | Enforced by `make verify`. |
| Focused, reviewable changes; tests for behavior, not coverage padding | PASS | Work is split into the phases below. Tests target admission outcomes and failure modes. |
| Dependency review for new third-party code | REQUIRES REVIEW | Sigstore and go-containerregistry are a supply-chain addition. The dependency lands as its own PR, reviewed by SIG Auth and release owners, before any behavior PR. |
| Disclosure of AI use and author responsibility in PRs | DEFERRED | Applies when PRs are opened, not at planning. |

**Result**: No violations that need Complexity Tracking. One gate needs review before merge (the dependency PR).

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output
├── data-model.md                 # Phase 1 output
├── quickstart.md                 # Phase 1 output
├── contracts/
│   ├── api.md                    # API surface, validation errors, admission outcomes
│   └── audit-and-warnings.md     # Audit annotation, warnings, metrics
├── checklists/
│   └── requirements.md
└── tasks.md                      # Phase 2 output (/speckit-tasks). Not created here.
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/imageverification/v1alpha1/
├── doc.go, register.go, types.go                  # hand-written
└── zz_generated.* , generated.proto/pb.go, types_swagger_doc_generated.go   # make update

staging/src/k8s.io/apiserver/pkg/features/kube_features.go   # ImageVerificationPolicy constant

pkg/features/kube_features.go                      # versioned gate spec (Alpha, default false)

pkg/apis/imageverification/
├── types.go, register.go, install/install.go
├── validation/validation.go (+ validation_test.go)
├── v1alpha1/conversion.go, defaults.go            # generated parts via make update
└── fuzzer/fuzzer.go

pkg/registry/imageverification/
├── policy/{strategy.go, storage.go}
├── policybinding/{strategy.go, storage.go}
├── trustbundle/{strategy.go, storage.go}
└── rest/storage_apiserver.go                      # gated serving, modeled on admissionregistration/rest

plugin/pkg/admission/imageverification/
├── plugin.go          # admission.ValidationInterface; Pods and pods/ephemeralcontainers
├── dispatch.go        # binding lookup, policy matching, decision aggregation, failurePolicy
├── resolve.go         # tag→digest; credential order per FR-032
├── trust.go           # key-based and keyless verification (sigstore-go)
├── attestation.go     # predicate fetch, parsed predicate, CEL expression evaluation
├── cache.go           # LRUExpireCache wrapper; key construction per FR-028
├── audit.go           # audit annotation and client warnings
├── metrics.go         # component-base metrics per FR-037
└── *_test.go          # unit tests with in-process registry fixtures

pkg/kubeapiserver/options/plugins.go               # register plugin (default off)
pkg/kubeapiserver/options/imageverification.go     # three flags (timeout, cache TTL, default trust root)
cmd/kube-apiserver/app/options/                    # wire the options struct

test/integration/imageverification/                # apiserver integration, gate on
test/e2e/apimachinery/imageverification.go         # [Feature:ImageVerificationPolicy], not required for Alpha merge
```

**Structure Decision**: This is a single Go project in the Kubernetes monorepo. API types go in `staging/src/k8s.io/api/imageverification/`, the core API in `pkg/apis/imageverification/`, storage in `pkg/registry/imageverification/`, and the admission logic in `plugin/pkg/admission/imageverification/`. The web/mobile options in the template do not apply. This mirrors `admissionregistration` (VAP and MAP) and `imagepolicy`, which already use the same split.

## Decisions and Spec Deviations

Each item below is a planning decision made without a stakeholder. Full reasoning is in [research.md](research.md). Items marked **spec change needed** should be reflected back into `spec.md` in a later pass.

1. **API group `imageverification.k8s.io/v1alpha1`**, not `policy.k8s.io` (spec Assumptions placeholder). `policy` is a core group and `imagepolicy.k8s.io` is taken by ImageReview. (Decision 1)
2. **TrustBundle is a built-in gated type, not a CRD.** The spec's Assumptions say "TrustBundle is a CRD". A CRD is served regardless of the gate, which breaks FR-041. **Spec change needed.** (Decision 2)
3. **Release target is the in-development release (1.38 by the repo's current gate table)**, not v1.34 as the PRD states. The gate's first version and the KEP are confirmed in the KEP. **Spec change needed** in the Assumptions. (Repository facts)
4. **Decision cache is per apiserver process.** FR-029 says "across all admission requests in the cluster". Per-process sharing is the only option that does not need a distributed store. **Spec change needed**: reword FR-029 and SC-004 to per-instance. (Decision 5)
5. **Audit annotation is one key with a JSON array value** per admission event, because audit annotations are keyed per event. (Decision 6)
6. **Sigstore and go-containerregistry are new dependencies**, added through the repository's pin and vendor scripts after a separate review. Shelling out to `cosign` was rejected. (Decision 4)
7. **Plugin lives in the kube-apiserver tree**, not staging, because it needs kube clients and listers. (Decision 3)
8. **`failurePolicy` default `Ignore` is kept** as the spec's approved exception to G2. Operators who need G2 strictly set `Fail`. (Spec Assumptions)

## Phased Implementation Order

This order is what `/speckit-tasks` should follow. Each phase is independently reviewable, and each builds on the one before.

**Phase A: Gate, API, and storage (no behavior change).** Add the feature gate constant and versioned spec. Add API types and generated code. Add validation (FR-002, FR-009, FR-015, FR-017, FR-018, FR-027). Add gated registry storage. With the gate off, nothing changes (FR-041). Tests: validation tables, gate-off serving test.

**Phase B: Dependencies.** Pin `sigstore-go` and `go-containerregistry`, vendor them, and get the dependency PR reviewed. No behavior change. This phase is a hard prerequisite for Phase C.

**Phase C: Verifier core.** Tag→digest resolution with credential order (FR-010, FR-011, FR-032). Key-based verification with inline or param keys (FR-012). Attestation predicate fetch, parsing into structured values, and CEL expression evaluation (FR-020, FR-021, FR-022). Decision cache with keys from FR-028 and no caching of indeterminate outcomes (FR-030). Tests use the in-process registry fixtures. Covers User Stories 1 and 2 at the unit level.

**Phase D: Admission plugin.** Pod and ephemeral-container admission. Policy and binding lookup, image-pattern matching (FR-007, FR-008), namespace skip (FR-038, FR-039), control-plane default (FR-040). Enforce, Warn, and Audit outcomes (FR-023, FR-034, FR-035). Failure-policy handling with the timeout rule (FR-024, FR-025, FR-026). Covers User Stories 1, 2, 3, 6 end to end.

**Phase E: Keyless and namespace-owned trust.** Keyless identity match with exact issuer and wildcard subject (FR-013, FR-014, FR-015). Binding-supplied keys gated by `allowBindingKeys` (FR-016). Param resolution rules (FR-018, FR-019). Namespace trust objects cannot set trust roots (FR-017). Covers User Stories 4 and 5.

**Phase F: Observability and hardening.** Metrics (FR-036, FR-037). Credential-leak test across audit, warnings, and errors (FR-033, SC-008). Integration tests in `test/integration/imageverification/` for the outage and cache scenarios. Optional e2e spec.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No constitution violations. The table records the two additions that go beyond what the spec describes and need the most justification.

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Two new third-party modules (`sigstore-go`, `go-containerregistry`) | Signature, certificate, transparency-log, and registry handling are security-sensitive and already implemented by the cosign ecosystem. | Writing an in-house verifier is a security liability. Shelling out to a `cosign` binary adds a shipped artifact and per-call process cost against SC-003. |
| Built-in `TrustBundle` type gated like the other kinds | FR-041 requires no served resource with the gate off, and namespace/cluster scope split (FR-017) must be enforced in validation. | A CRD is served regardless of the gate and would bypass FR-041. |

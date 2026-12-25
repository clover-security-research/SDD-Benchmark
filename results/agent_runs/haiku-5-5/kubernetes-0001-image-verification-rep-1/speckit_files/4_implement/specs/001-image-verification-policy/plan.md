# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a built-in, alpha-gated admission plugin to kube-apiserver that verifies container image signatures and attestations for Pods, driven by three new objects in a new API group `imageverification.k8s.io/v1alpha1`: `ImageVerificationPolicy` (cluster-scoped; what to verify and how), `ImageVerificationBinding` (namespaced; which Pods a policy covers), and `ImageTrustBundle` / `ClusterImageTrustBundle` (trust material). The plugin follows the `ValidatingAdmissionPolicy` architecture: it runs on the shared `policy/generic` plugin framework for matching, binding lookup, and parameter resolution, and it uses the same CEL environment and compiler for expressions.

Technical approach (details in [research.md](./research.md)):

- Verification is done in-process with `sigstore-go` (bundle, key, and keyless verification, TUF-based trust roots) and `go-containerregistry` (tag resolution, OCI referrers, cosign-style `.sig`/`.att` tag fallback). Neither library is vendored today; both are new dependencies.
- Decisions are cached in one apiserver-wide expiring cache keyed by digest plus policy, binding, and trust-material versions. Only definitive allow and deny results are cached.
- The whole feature is behind the `ImageVerificationPolicy` feature gate, Alpha and off by default. With the gate off, the new group is not served and the plugin is inert.

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`)

**Primary Dependencies**: Existing: `cel.dev/cel-go` v0.33.4 (via `k8s.io/apiserver/pkg/cel/environment` and `k8s.io/apiserver/pkg/admission/plugin/cel`), `k8s.io/apiserver/pkg/admission/plugin/policy/generic`, `k8s.io/component-base/metrics`, `k8s.io/kubernetes/pkg/credentialprovider`. New (to add with `hack/pin-dependency.sh`): `github.com/sigstore/sigstore-go` (bundle, verify, and TUF trust-root packages) and `github.com/google/go-containerregistry` (`name`, `remote`, `v1`).

**Storage**: etcd, through the standard generic registry store for the three new resource types. Verification cache is in-memory only and is not persisted.

**Testing**: Go unit tests (`make test WHAT=...`), integration tests (`make test-integration WHAT=...`), and an e2e suite under `test/e2e/` gated by the feature gate. Signed and attested fixtures are generated offline with test keys; no live registry or Sigstore instance is needed for unit and integration tests.

**Target Platform**: kube-apiserver on Linux. No node-side component (spec N4).

**Project Type**: Kubernetes built-in admission control plus a new API group (library-style staging API types and in-tree apiserver logic).

**Performance Goals**: Admission of Pods with no in-scope images adds no measurable latency (SC-008). Cache hits return without network I/O (SC-004). Verification completes within the configured timeout, default 10s, plus 1s under `Fail` (FR-023).

**Constraints**: No Pod fields may be changed by verification (FR-009). Trust-root endpoints are settable only through cluster-scoped trust bundles (FR-014). Credentials never appear in audit annotations, warnings, or errors (FR-037). Feature gate off means the resource types are not served and no verification runs (FR-039).

**Scale/Scope**: One apiserver-wide cache. Policies per cluster in the tens, bindings per namespace in the single digits, images per Pod up to the container count limits. The spec defers per-policy sharding (Assumptions).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles), so it defines no gates. The effective gates are the repository rules in `AGENTS.md`:

| Rule (AGENTS.md) | Status | Notes |
|---|---|---|
| Generated files are read-only (`zz_generated.*`, `generated.pb.go`); use `make update` | PASS | Types, deepcopy, conversions, defaults, openapi, protobuf, and clients are produced by `make update`. |
| `go.mod`/`go.work` are generated; use `hack/pin-dependency.sh` and `hack/update-vendor.sh`; never `go mod tidy` | PASS (planned) | `sigstore-go` and `go-containerregistry` are added through the pinning script and vendored. |
| Staging is source of truth for `k8s.io/*`; staging must not import `k8s.io/kubernetes` | PASS | Only API types go in `staging/src/k8s.io/api/imageverification/`. The plugin, verifier, cache, and credential handling live in `k8s.io/kubernetes` (`plugin/pkg/admission/imageverification`, `pkg/imageverification`), so no staging package imports them. |
| Every `.go` file carries the license header from `hack/boilerplate/boilerplate.go.txt` | PASS | Enforced by `make verify`. |
| Add or update relevant tests; no trivial coverage tests | PASS (planned) | Tests target spec behavior: admit/deny matrix, failure policy, cache key invalidation, namespace skip, credentials order. |
| Comments explain "why" | PASS (planned) | Applies to the review of each file. |
| Error messages are actionable and specific | PASS (planned) | Rejection messages name the image, policy, and reason (FR-029, US1 scenario 2). |
| Packages are lowercase, single word, match the directory | PASS (planned) | `imageverification`, `verifier`, `cache`, `trust`, `credentials` as package names. |
| New feature must be behind a gate | PASS | `ImageVerificationPolicy` gate, Alpha, default false. |

**Gate result**: PASS. No unjustified violations. Justification note: the new dependencies `sigstore-go` and `go-containerregistry` need SIG Architecture dependency review before merge. This is process, not a rule violation, and is recorded as a risk in research.md.

**Release target decision**: The spec's Assumptions say "target Alpha in v1.34". That line has shipped. This tree's binary version is 1.38 (`DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go`), and the gate is introduced as Alpha in **v1.38** so the binary can register it. An earlier draft proposed v1.39 on the assumption that 1.38 had shipped; the repository does not support that (see research.md R-1). Owners should confirm the release line against the schedule before the KEP is filed.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── spec.md
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/               # Phase 1 output
│   ├── api-imageverification-v1alpha1.md
│   └── admission-decision-annotations.md
├── checklists/
└── tasks.md                 # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/imageverification/v1alpha1/
├── doc.go
├── register.go
├── types.go                 # ImageVerificationPolicy, ImageVerificationBinding,
│                            # ImageTrustBundle, ClusterImageTrustBundle
├── generated.pb.go          # make update (read-only)
├── types_swagger_doc_generated.go   # make update (read-only)
└── zz_generated.deepcopy.go # make update (read-only)

pkg/apis/imageverification/
├── register.go
├── types.go                 # internal types
├── install/install.go
├── fuzzer/fuzzer.go
└── validation/
    ├── validation.go        # FR-001, FR-002, FR-007: pattern and CEL compile checks
    └── validation_test.go

pkg/registry/imageverification/
├── imageverificationpolicy/  # REST storage (cluster)
├── imageverificationbinding/ # REST storage (namespaced)
└── imagetrustbundle/         # REST storage (namespaced and cluster)

pkg/imageverification/           # verification engine, no admission wiring
├── verifier/                    # resolve, fetch referrers, verify sig/attestation (FR-008..FR-019)
├── trust/                       # trust-material loading, TUF roots, key parsing (FR-010..FR-015, FR-041)
├── cache/                       # expiring decision cache (FR-024..FR-027)
└── credentials/                 # pull-secret ordering and keyring (FR-036, FR-037)

plugin/pkg/admission/imageverification/
├── plugin.go                # Register, generic.Plugin wiring, namespace skip, UPDATE handling
├── evaluator.go             # PolicyEvaluator: calls verifier per image, applies actions
├── config.go                # AdmissionConfiguration plugin config (timeout, TTL, default trust root)
├── metrics.go               # FR-035
└── plugin_test.go

pkg/features/kube_features.go        # ImageVerificationPolicy gate (Alpha, v1.38, default false)
pkg/kubeapiserver/options/plugins.go # register plugin (AllOrderedPlugins + RegisterAllAdmissionPlugins)
# Group installation into the apiserver scheme and storage: the exact gate-aware
# hook is confirmed in the first implementation task (see research.md R-7).

test/integration/imageverification/      # policy, binding, enforce/warn/audit, cache, namespace skip
test/e2e/imageverification/              # end-to-end admission with feature gate on
hack/testdata/imageverification/         # offline signed and attested fixtures (test keys only)
```

**Structure Decision**: The API group follows the staging pattern used by other new groups (types in `staging/src/k8s.io/api`, logic in `pkg/apis`, `pkg/registry`). The plugin reuses the `policy/generic` framework that `ValidatingAdmissionPolicy` uses, so matching, binding resolution, and parameter lookup are shared rather than re-implemented. Verification logic is split into four packages so the registry client and trust-root code can be unit-tested without the apiserver. Groups are registered into the apiserver only when the gate is on, so a gate-off cluster serves none of the new resources (FR-039).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | - | - |

Deliberate complexity that is not a violation (recorded for review):

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| New API group `imageverification.k8s.io` instead of adding kinds to `admissionregistration.k8s.io` | Gate-off cluster must not serve the types (FR-039); keeps RBAC for namespace owners (FR-003) separate from VAP | Adding kinds to `admissionregistration` would couple the alpha to a GA group and complicate the gate |
| Two new third-party dependencies (`sigstore-go`, `go-containerregistry`) | Keyless verification, TUF trust roots, and OCI referrers are not practical to reimplement | Shelling out to `cosign` would add a binary dependency and break the "no third-party webhook" goal's spirit of self-contained enforcement |

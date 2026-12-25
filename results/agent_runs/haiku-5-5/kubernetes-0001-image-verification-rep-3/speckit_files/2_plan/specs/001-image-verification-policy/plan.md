# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` (directory name only; no git branch created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add an Alpha, feature-gated (`ImageVerificationPolicy`) admission capability to kube-apiserver that verifies container image signatures and attestations for Pod create and update requests. Operators declare cluster-scoped `ImageVerificationPolicy` objects; a policy either applies cluster-wide (`activation: Cluster`, the enforcement path that namespace owners cannot remove) or only in namespaces that carry an `ImageVerificationPolicyBinding` (`activation: Namespaced`). Trust comes from PEM keys or keyless identities, resolved through a trust root that defaults to public Sigstore. Verification runs in an in-tree admission plugin: a mutating phase computes the decision and writes it as the `image-verification.k8s.io/decision` metadata annotation, and the validating phase enforces it. Results for definitive outcomes are cached per digest and per effective configuration.

Technical approach, from [research.md](./research.md):

- API objects live in the existing `admissionregistration.k8s.io/v1alpha1` group, next to ValidatingAdmissionPolicy, so they reuse its storage, RBAC and informer plumbing.
- Enforcement is an in-tree kube-apiserver admission plugin, registered in `pkg/kubeapiserver/options/plugins.go` and gated by the feature gate.
- Predicate expressions use the CEL environment already used by ValidatingAdmissionPolicy (`k8s.io/apiserver/pkg/cel`).
- Signature and attestation verification uses `sigstore-go`; registry access uses `go-containerregistry`. Both are new dependencies and require dependency approval (see Risks).
- The spec's cluster-wide enforcement requirement (FR-019) is met by cluster activation rather than by protecting bindings with RBAC alone.

## Technical Context

**Language/Version**: Go 1.27 (from the `go` directive in `go.mod`)

**Primary Dependencies**: Existing: `k8s.io/apiserver` (admission, CEL, audit, metrics), `cel.dev/cel-go` v0.33.4, `k8s.io/kubernetes/pkg/credentialprovider` (pull-secret keyring), `github.com/distribution/reference` and `github.com/opencontainers/go-digest` (vendored). New, pending dependency approval: `github.com/sigstore/sigstore-go` (bundle, Fulcio chain and Rekor verification) and `github.com/google/go-containerregistry` (registry transport, referrers, auth).

**Storage**: etcd, through the standard REST storage for the new `admissionregistration.k8s.io/v1alpha1` kinds. Verification caches are in-memory per kube-apiserver process. No new persistent storage.

**Testing**: `go test` through `make test WHAT=...`, integration tests through `make test-integration WHAT=...` (in-process kube-apiserver, `httptest` fake registry, no external network), e2e tests through the e2e framework with the `[Feature:ImageVerificationPolicy]` tag, which is not run by default in Alpha.

**Target Platform**: Linux kube-apiserver (control plane). No node-side component.

**Project Type**: Kubernetes control-plane feature (API types, REST storage, admission plugin, apiserver configuration). Not a standalone application.

**Performance Goals**: Cache hits add no registry or trust-endpoint call (FR-022). Per-image verification completes within the configured timeout (default 10 s, FR-018). Images in one Pod are verified concurrently. Target: at least 95% cache hit rate for repeated digests within TTL (SC-005).

**Constraints**: Pod spec is never changed by verification (FR-009); the only Pod mutation is the decision annotation in `metadata.annotations`, see research D4. Only definitive results are cached (FR-020). Tag references always contact the registry to resolve the tag (research D7). Default fail behavior is `Ignore` (FR-017). Default timeout 10 s; default cache TTL 5 min (FR-018, FR-021). All changes must pass `make update` and `make verify` with generated files regenerated, not hand-edited.

**Scale/Scope**: Alpha. Cluster-scoped policies are expected in the single digits per cluster and bindings in the hundreds per cluster. Verification concurrency is bounded per Pod by the number of in-scope images.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no ratified principles, so there are no constitution gates to evaluate. The repository's `AGENTS.md` rules are applied instead:

| Rule (AGENTS.md) | Plan compliance |
|---|---|
| Generated files are read-only; run `make update` | Types, deepcopy, conversion, protobuf, openapi, client-go and apply configurations are produced by `make update`. No hand edits. |
| `go.mod`/`go.work` are generated; use `hack/pin-dependency.sh` and `hack/update-vendor.sh`; never `go mod tidy` | New modules (sigstore-go, go-containerregistry) are added through these scripts only. |
| Staging is the source of truth for `k8s.io/*`; no `k8s.io/kubernetes` imports from staging | New API types go to `staging/src/k8s.io/api/admissionregistration/v1alpha1`. The engine, plugin and validation live in the main module (`pkg/`, `plugin/pkg/`). Nothing under staging imports `k8s.io/kubernetes`. |
| Boilerplate on every `.go` file | Applies to every new Go file. |
| Keep changes focused and reviewable | Work is split into an API commit, a generated-code commit, an engine commit, a plugin commit, and tests (see Project Structure). |
| Add tests that matter; no trivial coverage tests | Tests cover each spec acceptance scenario and each FR that changes behavior. |
| Comments explain "why" | Applies to all new code. |
| Error messages actionable and specific | Denial, warning and status messages name the policy, the image, and the cause (FR-016 limits what is revealed). |
| `make verify` clean | Required before merge. |

**Result: PASS, with one unresolved spec conflict.** FR-009 forbids any Pod modification, but FR-030 requires a Pod annotation. Research D4 resolves this by allowing one metadata annotation. The spec change is listed under Phase 1 outputs and must be confirmed in `/speckit-clarify`. The implementation must not start from the assumption that FR-009 is unchanged.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-admissionregistration-v1alpha1.md
│   ├── decision-annotation-and-audit.md
│   └── apiserver-configuration.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/admissionregistration/v1alpha1/
├── types.go                                  # + ImageVerificationPolicy, ImageVerificationPolicyBinding,
│                                             #   ImageTrustBundle, ClusterImageTrustBundle (+ List kinds)
├── register.go                               # + kinds registered
└── (zz_generated.*, generated.proto/.pb.go)  # make update only

staging/src/k8s.io/client-go/                 # generated clientset, informers, listers, applyconfigurations (make update only)
staging/src/k8s.io/kube-openapi/              # generated openapi (make update only)

pkg/apis/admissionregistration/
├── types.go, register.go, install/           # internal types for the new kinds
├── validation/validation.go                  # + validation for each kind (FR-001..FR-003, FR-024)
└── validation/validation_test.go

pkg/registry/admissionregistration/
├── imageverificationpolicy/                  # storage + strategy (cluster scoped)
├── imageverificationpolicybinding/           # storage + strategy (namespaced)
├── imagetrustbundle/                         # storage + strategy (namespaced)
├── clusterimagetrustbundle/                  # storage + strategy (cluster scoped)
└── rest/storage_apiserver.go                 # register storage behind the feature gate

pkg/features/kube_features.go                 # ImageVerificationPolicy gate, Alpha, default false

pkg/imageverification/                        # verification engine, no admission coupling
├── registry/                                 # tag resolution, referrers, credential chain (FR-008, FR-015)
├── sigstore/                                 # keyless and key-based verification, trust root (FR-010..FR-012)
├── predicate/                                # CEL environment and parsed attestation predicates (FR-014)
└── engine_test.go, fixtures/                 # signed test images generated in-test; no network

plugin/pkg/admission/imageverification/
├── admission.go                              # Admit (mutating: decision annotation) and Validate (enforce)
├── match.go                                  # Pod scope, namespace exemptions, activation (FR-004, FR-026..FR-027)
├── decision.go                               # policy conjunction and action handling (FR-005, FR-017)
├── cache.go                                  # TTL cache with full composite key (FR-013, FR-020..FR-022)
├── config.go                                 # AdmissionConfiguration plugin config (FR-035)
├── initializer.go                            # informers and clients (WantsExternalKubeInformerFactory etc.)
├── metrics.go                                # decision, fail-open, cache, duration metrics (FR-032)
└── *_test.go                                 # unit tests per file

pkg/kubeapiserver/options/plugins.go          # register plugin; place after MutatingAdmissionWebhook
pkg/kubeapiserver/options/plugins_test.go     # ordering assertions

test/integration/apiserver/imageverification/ # policy/binding lifecycle, authz, admission outcomes, cache, fail modes
test/e2e/auth/imageverification.go            # [Feature:ImageVerificationPolicy], not run by default in Alpha
```

**Structure Decision**: Use the existing layered layout of the main module. The API and its storage follow the ValidatingAdmissionPolicy pattern in `admissionregistration`. The verification engine is split out of the admission plugin under `pkg/imageverification/` so it can be unit tested without an apiserver. The admission plugin is in-tree under `plugin/pkg/admission/`, the same place as `imagepolicy`. No new top-level directories. The plugin is in-tree, not under staging, because it depends on main-module code (`pkg/credentialprovider`) that staging may not import.

## Phase Breakdown

Each phase is a reviewable commit or series. `make update` is run after each API change.

1. **API types and generated code.** Types, register, validation, `make update`. Gate off, storage not installed.
2. **REST storage behind the gate.** Strategies and storage under `pkg/registry/admissionregistration/`, installed only when `ImageVerificationPolicy` is enabled and `admissionregistration.k8s.io/v1alpha1` is enabled.
3. **Verification engine.** `pkg/imageverification/{registry,sigstore,predicate}` with unit tests against generated fixtures and an `httptest` registry.
4. **Admission plugin.** Scope matching, activation, decision conjunction, cache, mutating annotation, validating enforcement, warnings, audit annotations, metrics, plugin ordering.
5. **Integration and e2e tests.** Scenarios from the spec's acceptance criteria, authorization (SC-007), cache invalidation (SC-006), fail modes (SC-003, SC-004).
6. **Documentation for the Alpha release notes and feature docs pointer.** Kept out of the code commits.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Two new third-party modules (sigstore-go, go-containerregistry) | Sigstore bundle, Fulcio chain and Rekor verification and OCI referrers are not in vendor, and reimplementing them correctly is larger and riskier than a pinned dependency | Stdlib-only verification of key-based signatures alone was considered (research D5 fallback); it cannot satisfy keyless or attestation requirements (FR-010..FR-014) |
| Mutating phase writes a Pod annotation (conflicts with FR-009 literal reading) | FR-030 requires the decision on the Pod; a validating admission plugin cannot write metadata | Audit-only decision record was rejected because FR-030 and SC-009 require reading the decision from the Pod |
| Two new kinds for trust material (cluster and namespaced) | A single kind cannot be both cluster-scoped and namespaced; FR-023 requires namespace owners to supply keys without cluster-scoped permission | Reusing ConfigMap as the key carrier was rejected because it cannot carry the trust root fields (FR-012) without overloading an unrelated type |

## Phase 0 and Phase 1 outputs

- [research.md](./research.md): decisions D1–D12, each with rationale and alternatives. No `NEEDS CLARIFICATION` remains.
- [data-model.md](./data-model.md): entities, fields, validation rules, state and cache-key definition.
- [contracts/api-admissionregistration-v1alpha1.md](./contracts/api-admissionregistration-v1alpha1.md): API object contract.
- [contracts/decision-annotation-and-audit.md](./contracts/decision-annotation-and-audit.md): Pod annotation, warning, and audit contract.
- [contracts/apiserver-configuration.md](./contracts/apiserver-configuration.md): feature gate, plugin config, defaults.
- [quickstart.md](./quickstart.md): validation scenarios and commands.

**Spec changes this plan requires** (to be confirmed in `/speckit-clarify`; the spec is not edited by this step):

1. FR-009 and the "Pod is not modified" statements: permit exactly one change, the `image-verification.k8s.io/decision` metadata annotation (research D4).
2. Edge case "A namespace owner creates a binding that narrows which Pods a policy applies to": narrowing applies only to `activation: Namespaced` policies. Cluster-activated policies ignore binding selectors (research D1).
3. SC-005 and US6 scenario 3: cache hits apply to digest references. Tag references always contact the registry to resolve the tag (research D7).
4. PRD target release: the spec's Assumptions cite v1.34. The repository is on the in-development cycle after 1.38 (research D11). The gate version must be set to that release.

## Risks and open items for implementation

- **Dependency approval.** New modules need the Kubernetes dependency review. Fallback if rejected: stdlib-only key-based verification (no keyless, no attestation); this would require shipping the feature with a reduced scope and a spec change.
- **Multi-apiserver cache consistency.** Each kube-apiserver has its own cache; cache keys include object resource versions from that server's informers, so a stale informer can serve a decision for the previous configuration for at most the informer lag. This is not zero, and SC-006 should be stated per apiserver.
- **Tag drift.** Documented limitation (spec Assumptions). The decision annotation records the resolved digest; the kubelet may still pull a different digest later.
- **Controller retries.** Warnings repeat on each retry (spec edge case). Accepted for Alpha.

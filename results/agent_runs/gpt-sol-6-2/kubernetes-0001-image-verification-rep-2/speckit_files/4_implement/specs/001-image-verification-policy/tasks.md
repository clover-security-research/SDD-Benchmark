---
description: "Implementation tasks for Image Signature and Attestation Verification Policy"
---

# Tasks: Image Signature and Attestation Verification Policy

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/api.md), [admission contract](contracts/admission.md), and [validation quickstart](quickstart.md).

Paths are repository-relative unless linking to feature documents. [P] marks work that can proceed alongside the tasks identified below once their shared prerequisites are ready. Story tests cover the acceptance scenarios and measurable outcomes specified in the feature spec.

## Phase 1. Setup

- [X] T001 Pin the compatible maintained Sigstore, cosign and OCI registry dependencies selected using the research criteria via `hack/pin-dependency.sh` and `hack/update-vendor.sh`.
- [X] T002 [P] Register the default-off Alpha feature and lifecycle entry for the implementation branch in `pkg/features/kube_features.go`.

## Phase 2. Foundational prerequisites

- [X] T003 Define all three native resources and list types in `staging/src/k8s.io/api/policy/v1alpha1/types.go` and `pkg/apis/policy/types.go`, register their schemes in the respective `register.go` files and `pkg/apis/policy/install/install.go`, and add defaults and conversion declarations in `pkg/apis/policy/v1alpha1/defaults.go` and `pkg/apis/policy/v1alpha1/conversion.go`.
- [X] T004 Implement field-specific write validation in `pkg/apis/policy/validation/validation.go` for [ImageVerificationPolicy.spec.imagePatterns, ImageVerificationPolicy.spec.matchResources, ImageVerificationPolicy.spec.trust, ImageVerificationPolicy.spec.predicates, ImageVerificationPolicy.spec.validationActions, ImageVerificationPolicy.spec.failurePolicy, ImageVerificationPolicy.spec.parameterRules](data-model.md), [ImageVerificationPolicyBinding.spec.policyName, ImageVerificationPolicyBinding.spec.matchResources, ImageVerificationPolicyBinding.spec.paramRef](data-model.md), and [ClusterImageVerificationPolicyBinding.spec.policyName, ClusterImageVerificationPolicyBinding.spec.namespaceNames, ClusterImageVerificationPolicyBinding.spec.paramRef, ClusterImageVerificationPolicyBinding.spec.allowOperatorSkip](data-model.md). Implement the referenced defaults in `pkg/apis/policy/v1alpha1/defaults.go` and share bounded boolean CEL compilation with the admission evaluator.
- [X] T005 Add REST strategies and storage in `pkg/registry/policy/imageverificationpolicy/strategy.go`, `pkg/registry/policy/imageverificationpolicy/storage/storage.go`, `pkg/registry/policy/imageverificationpolicybinding/strategy.go`, `pkg/registry/policy/imageverificationpolicybinding/storage/storage.go`, `pkg/registry/policy/clusterimageverificationpolicybinding/strategy.go` and `pkg/registry/policy/clusterimageverificationpolicybinding/storage/storage.go`. Register resource and scope discovery in `pkg/registry/policy/rest/storage_policy.go` and `pkg/controlplane/instance.go` under the feature gate and Alpha runtime config. Enforce [contracts/api.md](contracts/api.md) write-time reference authorization, mandatory compatibility and policy deletion protection.
- [X] T006 Generate API, client, informer and discovery artifacts via `make update` using the declarations in `staging/src/k8s.io/api/policy/v1alpha1/types.go`.
- [X] T007 Implement operator configuration in `plugin/pkg/admission/imageverification/config.go` and plumb the three flags through `cmd/kube-apiserver/app/options/options.go` and `pkg/controlplane/apiserver/config.go`. Validate startup defaults, durations, root data, endpoint purposes, trust profiles, namespace/repository credential grants and UID-scoped skip grants per [Operator configuration](data-model.md) and [contracts/api.md](contracts/api.md).
- [X] T008 Register the post-mutation validating plugin in `pkg/kubeapiserver/options/plugins.go` and wire initialization, informer readiness and feature/runtime configuration checks in `plugin/pkg/admission/imageverification/admission.go` and `pkg/controlplane/apiserver/config.go`. Reject active configurations without observable resources and avoid treating unsynced snapshots as an empty enrollment.
- [X] T009 Implement the shared purpose-scoped HTTPS client in `plugin/pkg/admission/imageverification/transport.go` using the operator destination rules. Validate TLS, redirects, token challenges and resolved dial targets, constrain connection reuse, and strip redirect authorization per [research.md](research.md).
- [X] T010 Implement scoped credential selection in `plugin/pkg/admission/imageverification/credentials.go`. Try authorized Pod pull secrets, ServiceAccount pull secrets, then operator grants in order. Carry namespace, repository, registry/token issuer and opaque authorization context through verifier calls and redact sensitive material.

## Phase 3. User Story 1 — Enforce signed and attested images (P1, MVP)

**Goal** Admit an unchanged, compliant Pod and reject enforcing violations with policy, image and reason.

**Independent test** Bind Enforce/Fail and submit compliant and noncompliant digest-pinned Pods, matching mutable references and unmatched references. Exercise an injected sidecar and an ephemeral-container update. Check unchanged compliant input, digest audit records, and zero outbound calls for unmatched requests.

- [X] T011 [P] [US1] Add native API contract coverage for scoped CRUD/list/watch, invalid fields and defaults, Alpha discovery and default-off behavior in `test/integration/apiserver/imageverification/api_test.go`.
- [X] T012 [P] [US1] Add a real apiserver, etcd and TLS registry acceptance harness and final-Pod, trusted evidence, malformed evidence, private registry and unmatched cases in `test/integration/apiserver/imageverification/enforcement_test.go`.
- [X] T013 [US1] Resolve applicable policy and binding pairs in `plugin/pkg/admission/imageverification/matching.go`. Intersect tenant selectors and namespace scope, enroll mandatory bindings by exact namespace name and match case-sensitive image globs against submitted references.
- [X] T014 [US1] Implement [Image identity](data-model.md) in `plugin/pkg/admission/imageverification/images.go`. Collect regular, init and ephemeral image locations, consolidate repetitions per binding, normalize repository identity, use the digest in combined tag/digest references and classify matching tag-only Enforce input as a violation.
- [X] T015 [US1] Implement digest-associated OCI referrers and fallback index discovery, then applicable legacy cosign evidence discovery in `plugin/pkg/admission/imageverification/registry.go`. Bound evidence fetching and distinguish absence after fallbacks from incomplete operational searches.
- [X] T016 [US1] Implement inline PEM verification and the authenticated evidence projection in `plugin/pkg/admission/imageverification/evidence.go`. Verify signatures, DSSE statements, digest claims and available repository claims. Evaluate bounded predicates per policy revision and required type in `plugin/pkg/admission/imageverification/predicates.go` using [Evidence](data-model.md) and the API contract's CEL inputs.
- [X] T017 [US1] Wire final Pod CREATE, UPDATE and ephemeral-container evaluation in `plugin/pkg/admission/imageverification/admission.go` and `plugin/pkg/admission/imageverification/evaluation.go`. Leave the Pod unchanged, keep unmatched requests offline, apply the shared deadline and baseline failure/denial rules in [Evaluation](data-model.md), and continue through applicable bindings, recording any timeout remainder.
- [X] T018 [US1] Emit deterministic bounded decision lists in `plugin/pkg/admission/imageverification/audit.go` using the admission contract's annotation, identity and location fields, stable sanitized reasons and explicit overflow. Report policy, image and reason for denials.

## Phase 4. User Story 2 — Stage enforcement (P2)

**Goal** Discover violations through Audit and Warn and promote the same policy to Enforce.

**Independent test** Submit the same noncompliant digest under Audit, Warn and Enforce. Move an observation tag, stall the registry under Fail and Ignore, and confirm warning, audit, denial, deadline and recovery behavior.

- [X] T019 [P] [US2] Add rollout, tag movement, combined actions, outage and partial deadline acceptance cases in `test/integration/apiserver/imageverification/rollout_test.go`.
- [X] T020 [US2] Resolve observation tags per request in `plugin/pkg/admission/imageverification/registry.go` before cache lookup, checking the digest against manifest content. Keep combined Enforce policies digest-only in `plugin/pkg/admission/imageverification/images.go`.
- [X] T021 [US2] Apply Warn, Audit and combined actions to definitive violations in `plugin/pkg/admission/imageverification/evaluation.go` and `plugin/pkg/admission/imageverification/audit.go`. Return bounded warnings with the contracted decision fields, distinguish operational outcomes and audit fail-open and partial evaluations.
- [X] T022 [US2] Register decision, fail-open, hit/miss and latency metrics in `plugin/pkg/admission/imageverification/metrics.go` and instrument `plugin/pkg/admission/imageverification/evaluation.go`. Remove policy series on deletion and use only contracted label dimensions.

## Phase 5. User Story 3 — Manage namespace trust (P2)

**Goal** Delegate local trust rotation while preserving operator control and keeping cached verdicts scoped to current trust and access.

**Independent test** Alternate submissions of the same digest in two namespaces with different delegated keys. Rotate a key, remove a binding, change repository or credential state, and verify equivalent-access cache reuse and TTL expiry. Confirm tenant binding changes and namespace metadata cannot weaken mandatory enforcement.

- [X] T023 [P] [US3] Add acceptance cases for parameter scope, rotation, binding deletion, equivalent access, repository and secret isolation, expiry, and mandatory ownership and exemptions in `test/integration/apiserver/imageverification/namespace_test.go`.
- [X] T024 [US3] Add operator-installable CRDs in `plugin/pkg/admission/imageverification/manifests/trustbundle.yaml` and `plugin/pkg/admission/imageverification/manifests/clustertrustbundle.yaml` with distinct scopes and public-material schemas for [TrustBundle and ClusterTrustBundle](data-model.md).
- [X] T025 [US3] Implement [Parameter](data-model.md) resolution in `plugin/pkg/admission/imageverification/parameters.go`. Recheck current delegation, approved kind, scope, named key and reference authority, parse delegated PEM and bundle material, and return current versions and fingerprints. Map missing Allow to audited skip and missing Deny to explicit denial.
- [X] T026 [US3] Enforce mandatory enrollment, disappearance or inconsistency denial and UID-scoped operator exemptions in `plugin/pkg/admission/imageverification/matching.go` and `plugin/pkg/admission/imageverification/evaluation.go`. Require the mandatory binding's opt-in for a skip and audit each honored exemption.
- [X] T027 [US3] Implement the bounded concurrent [Decision cache](data-model.md) in `plugin/pkg/admission/imageverification/cache.go` and integrate it in `plugin/pkg/admission/imageverification/evaluation.go`. Resolve current trust and access before lookup, deduplicate equivalent per-request work, honor earlier context expiry, count hits and misses, and rebuild audit from current request locations. Retain only definitive outcomes and retry operational failures.

## Phase 6. User Story 4 — Enforce keyless build identities (P2)

**Goal** Verify trusted certificate identities and required transparency evidence for public and private Sigstore deployments.

**Independent test** Use private TLS and trust fixtures to verify matching issuer/SAN and required log evidence. Reject wrong issuer, wrong SAN, untrusted chain and invalid log evidence. Exercise disallowed redirect and token destinations with request counters and confirm diagnostics keep credentials private.

- [X] T028 [P] [US4] Add keyless identity, chain, transparency, private root and scoped transport acceptance cases in `test/integration/apiserver/imageverification/keyless_test.go`.
- [X] T029 [US4] Resolve public bootstrap, configured default root and permitted private trust profiles in `plugin/pkg/admission/imageverification/trust.go`. Consume optional TUF and configured Rekor through approved transports, support provisioned private roots and expose effective trust identity and expiry to the cache.
- [X] T030 [US4] Verify keyless chain, authenticated signing time, required log evidence and paired exact issuer and whole-SAN glob checks in `plugin/pkg/admission/imageverification/keyless.go`. Connect keyless signature and attestation verification to the authenticated evidence projection in `plugin/pkg/admission/imageverification/evidence.go`.

## Phase 7. Polish and cross-cutting verification

- [X] T031 Run `make update` and `make verify` for final generated API outputs and repository conventions in `staging/src/k8s.io/api/policy/v1alpha1/types.go` and `pkg/apis/policy/types.go`.
- [X] T032 Run the package and real-apiserver suites and complete the SC-001 through SC-006 exercise in `specs/001-image-verification-policy/quickstart.md`. Check default-off discovery, release promotion and private trust/transport behavior.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → Final verification.

US1 establishes the keyed admission path, audit and definitive decision semantics. US2 extends this path for observation and metrics. US3 adds shared delegation and cache behavior after the observation-tag path and cache metrics are available. US4 adds private delegated trust and keyless verification using US3's parameter and cache interfaces. Run each independent test at its checkpoint. API and admission contract assertions belong in the story fixtures that exercise the corresponding behavior.

## Parallel examples

- **US1** After the foundation, T011 can cover native API contracts while T012 builds the TLS admission harness.
- **US2** While US1's acceptance work is underway, draft the separate T019 rollout cases against the admission contract. Connect them to the harness once T012 is ready.
- **US3** Draft T023 namespace cases alongside US2 rollout work. Complete the final fixture assertions after the harness and proposed resource schemas are available.
- **US4** Draft T028 keyless fixture cases alongside US3 namespace work. Run them once the private trust and keyless verifier tasks land.

## Implementation strategy

Complete Setup, Foundation and US1 for the inline-key Enforce MVP. Validate US1 with a digest-pinned Pod and mixed container inputs before adding rollout actions, namespace-managed trust and cache reuse, then keyless trust. Keep the gate disabled by default throughout the increments.


## Implementation notes

The release baseline is Kubernetes 1.38. The staged Go package is
`k8s.io/api/imageverificationpolicy/v1alpha1` because client generators group
versions by package directory. The served group remains `policy.k8s.io`.
The three image verification resources share REST strategy and storage plumbing
under `pkg/registry/policy/rest`. Operators explicitly select the validating
plugin alongside the feature gate and Alpha runtime config.

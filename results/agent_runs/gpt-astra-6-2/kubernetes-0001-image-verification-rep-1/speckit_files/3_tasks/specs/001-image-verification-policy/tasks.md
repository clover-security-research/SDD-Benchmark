---
description: "Implementation tasks for the Alpha image verification admission policy"
---

# Tasks: Image Signature and Attestation Verification Policy

Use [the plan](plan.md), [story acceptance scenarios](spec.md), [field definitions](data-model.md), [admission contract](contracts/admission.md) and [validation guide](quickstart.md). Paths below are relative to the repository root. Use the license header from `hack/boilerplate/boilerplate.go.txt` for each new Go file.

## Phase 1 — Setup

- [ ] T001 Qualify Go registry and Sigstore libraries with local OCI and legacy fixtures, private trust and context cancellation. Pin compatible versions with `hack/pin-dependency.sh` and refresh vendor with `hack/update-vendor.sh`.

## Phase 2 — Foundation

- [ ] T002 [P] Register the checkout-appropriate Alpha, default-off gate and cover version emulation in `pkg/features/kube_features.go` and `pkg/features/kube_features_test.go`.
- [ ] T003 [P] Define built-in objects, lists, field tags and distinct VerificationPolicy Go group in `staging/src/k8s.io/api/verificationpolicy/v1alpha1/types.go`, `staging/src/k8s.io/api/verificationpolicy/v1alpha1/register.go` and `pkg/apis/verificationpolicy/types.go`. Implement data-model.md fields `ImageVerificationPolicy.metadata.name`, `ImageVerificationPolicy.matchImages`, `ImageVerificationPolicy.matchConstraints`, `ImageVerificationPolicy.trust`, `ImageVerificationPolicy.paramKind`, `ImageVerificationPolicy.delegatedInputs`, `ImageVerificationPolicy.attestations`, `ImageVerificationPolicy.validationActions`, `ImageVerificationPolicy.failurePolicy`, `ImageVerificationPolicyBinding.metadata.name`, `ImageVerificationPolicyBinding.policyName`, `ImageVerificationPolicyBinding.matchResources`, `ImageVerificationPolicyBinding.paramRef` and `ImageVerificationPolicyBinding.mandatory` under their canonical scopes.
- [ ] T004 Register internal and external schemes, conversions and defaults in `pkg/apis/verificationpolicy/install/install.go` and `pkg/apis/verificationpolicy/v1alpha1/defaults.go`. Wire generator inputs and run `make update` for deepcopy, protobuf, OpenAPI and client-go artifacts. Check round trips and existing policy/v1 compatibility.
- [ ] T005 Implement reusable anchored glob and bounded boolean predicate compilation in `pkg/apis/verificationpolicy/validation/matching.go`. Validate create/update/default combinations per data-model.md in `pkg/apis/verificationpolicy/validation/validation.go`, including `ImageVerificationPolicy.trust.keys`, `ImageVerificationPolicy.trust.identities[].issuer`, `ImageVerificationPolicy.trust.identities[].subject`, `ImageVerificationPolicy.trust.profile`, `ImageVerificationPolicy.attestations[].predicateType`, `ImageVerificationPolicy.attestations[].expression`, `ImageVerificationPolicy.paramKind.apiVersion`, `ImageVerificationPolicy.paramKind.kind`, `ImageVerificationPolicyBinding.paramRef.name`, `ImageVerificationPolicyBinding.paramRef.namespace` and `ImageVerificationPolicyBinding.paramRef.parameterNotFoundAction`. Cover rejected inputs in `pkg/apis/verificationpolicy/validation/validation_test.go`.
- [ ] T006 Build generic REST storage and strategies under `pkg/registry/verificationpolicy/rest/storage_verificationpolicy.go`, `pkg/registry/verificationpolicy/imageverificationpolicy/strategy.go` and `pkg/registry/verificationpolicy/imageverificationpolicybinding/strategy.go`. Enforce scope, policy-use and parameter GET authorization on binding writes, protect mandatory transitions/deletes with managemandatorybindings and disable binding deletecollection.
- [ ] T007 Install gated resource serving, known versions and discovery priority in `pkg/controlplane/instance.go`, `pkg/controlplane/import_known_versions.go` and `pkg/controlplane/apiserver/aggregator.go`. Honor Alpha runtime-config independently of existing policy/v1.
- [ ] T008 Define operator-only profiles, authorized destinations and scoped credential providers in `plugin/pkg/admission/imageverification/config.go`. Wire and validate the contract's three flags and defaults in `pkg/kubeapiserver/options/admission.go`, including zero-TTL behavior.
- [ ] T009 Register and initialize a default-enabled validating plugin in `pkg/kubeapiserver/options/plugins.go` and `plugin/pkg/admission/imageverification/admission.go`. Reject incompatible serving configuration, avoid gate-off informers, index bindings by namespace and policy, and require healthy synced selection before allowing unbound requests.
- [ ] T010 Protect namespace exemption transitions on create/update including patch/apply and removal/finalization paths in `plugin/pkg/admission/imageverification/protection.go` with cluster-scoped manageexemptions authorization. Cover both synthetic privileges, binding authorization and per-object deletion in `test/integration/apiserver/imageverification/protection_test.go`.
- [ ] T011 Build the reusable apiserver/etcd, loopback TLS registry and signed-fixture harness in `test/integration/apiserver/imageverification/fixtures_test.go` with injectable clock, request counters, audit sink, warning capture and metrics reader. Exercise gated discovery, CRUD, all-namespace list/watch, dry-run, concurrency and unbound default/kube-system Pods in `test/integration/apiserver/imageverification/api_test.go`.

## Phase 3 — US1 · Enforce signatures and provenance (P1, MVP)

**Independent test.** Submit verified and failing pinned images directly and through a Deployment controller. Only qualifying Pod requests pass and image strings survive admission unchanged.

- [ ] T012 [P] [US1] Write acceptance tests in `test/integration/apiserver/imageverification/enforcement_test.go` for mixed Pods, init containers, regular and ephemeral updates, dry-run, controller-created Pods and tag-plus-digest. Include unsigned, unknown-key, wrong-builder and wrong-digest fixtures.
- [ ] T013 [P] [US1] Write table tests in `plugin/pkg/admission/imageverification/evidence_test.go` for both discovery formats, partial retrieval, malformed candidates, multiple rules and valid alternatives for provenance, SBOM and custom predicates.
- [ ] T014 [US1] Select final Pod CREATE/UPDATE objects, including ephemeralcontainers, in `plugin/pkg/admission/imageverification/selection.go`. Apply authorized exemption first, intersect all binding/policy selectors, deny unresolved matching policy references, visit all container classes and match normalized whole references. Skip unrelated subresources and avoid network calls on no match.
- [ ] T015 [US1] Implement namespace-local Pod then ServiceAccount pull-secret resolution followed by registry/workload-scoped instance credentials in `plugin/pkg/admission/imageverification/credentials.go`. Try matching credentials until authenticated and use anonymous access for public content. Snapshot current authorization revisions.
- [ ] T016 [US1] Enforce authorized HTTPS origins and checked DNS addresses at connection time, including redirects and bearer-token realms, in `plugin/pkg/admission/imageverification/transport.go`. Confine credentials to authorized origin and tokens to repository pull scope. Cover precedence, redirect isolation and sensitive-output checks in `test/integration/apiserver/imageverification/credentials_test.go`.
- [ ] T017 [US1] Resolve tags afresh before cache lookup, prefer supplied digests and discover paginated OCI referrers and cosign .sig/.att artifacts in `plugin/pkg/admission/imageverification/registry.go`. Bound bytes, pages and concurrency, validate media types and propagate request cancellation.
- [ ] T018 [US1] Verify signed payloads and in-toto subjects with maintained libraries in `plugin/pkg/admission/imageverification/evidence.go`. Require trusted inline signatures and a qualifying candidate per predicate rule, apply runtime CEL budgets and distinguish exhaustive violations from incomplete verification.
- [ ] T019 [US1] Implement bounded per-server allow/deny reuse in `plugin/pkg/admission/imageverification/cache.go` using all snapshot dimensions and expiry limits in data-model.md, with fresh mutable reads before lookup. Disable reuse without stable authorization revisions and exclude operational failures. Test hit, expiry, credential rotation and delete/recreate in `plugin/pkg/admission/imageverification/cache_test.go`.
- [ ] T020 [US1] Connect selection, registry and verification in `plugin/pkg/admission/imageverification/admission.go` under one cancellable request deadline. Share repeated work within equivalent contexts, retain separate binding results, reject enforcing tags with pinning guidance even on lookup failure, and return actionable denial if any enforcing binding fails. Exercise the US1 acceptance suite.

## Phase 4 — US2 · Roll out with evidence (P2)

**Independent test.** Submit the same invalid image under Audit, Warn and Enforce. Compare the client response, audit annotation and metrics. Delay registry reads to check the shared deadline and recovery.

- [ ] T021 [P] [US2] Write rollout and outage contract tests in `test/integration/apiserver/imageverification/rollout_test.go` covering tag moves on a warm cache, duplicate warnings, promotion, Ignore/Fail, independent denial, recovery and elapsed request budget.
- [ ] T022 [P] [US2] Write metric delta and sensitive-label tests in `plugin/pkg/admission/imageverification/metrics_test.go` for repeated bindings, cache hits/misses and fail-open with an independent denial.
- [ ] T023 [US2] Aggregate all binding/image outcomes in deterministic order in `plugin/pkg/admission/imageverification/decision.go`. Implement Audit, Warn, Enforce and failurePolicy precedence, deduplicated warnings and sanitized Forbidden details. Emit the contracted decision annotation including exemption, no match, known digest, bounded reasons and fail-open even on denial.
- [ ] T024 [US2] Register and instrument all five metric families with contract labels and counting units in `plugin/pkg/admission/imageverification/metrics.go`. Connect aggregation and metrics at lookup, fresh verification and final disposition in `plugin/pkg/admission/imageverification/admission.go` and validate rollout end to end.

## Phase 5 — US3 · Rotate delegated trust (P2)

**Independent test.** Warm two namespaces with different keys, replace one team's key and resubmit within the old TTL. Only that team's result changes.

- [ ] T025 [P] [US3] Write two-tenant rotation and missing-parameter acceptance tests in `test/integration/apiserver/imageverification/rotation_test.go`, including confirmed NotFound vs read errors, cluster refs, cross-namespace updates, replacement UIDs and mandatory inline trust.
- [ ] T026 [P] [US3] Define structural CRDs in `test/integration/apiserver/imageverification/testdata/trustbundle.yaml` and `test/integration/apiserver/imageverification/testdata/clustertrustbundle.yaml` implementing data-model.md fields `TrustBundle.spec` and `ClusterTrustBundle.spec` including their public keys, profile and approved service destinations. Exercise schema rejection and both scopes.
- [ ] T027 [US3] Implement current scoped dynamic bundle and ConfigMap lookup and strict decoding in `plugin/pkg/admission/imageverification/parameters.go` per data-model.md `ConfigMap.data["trust.json"]`. Validate actual kind/scope, reject unknown fields, private material, incompatible modes and unauthorized destinations. Apply missing action only on confirmed absence.
- [ ] T028 [US3] Merge only delegated fields, enforce platform and delegated signer requirements independently and feed live parameter UID/version into verification and cache lookup in `plugin/pkg/admission/imageverification/admission.go`. Report missing-Allow skips and missing-Deny outcomes per binding and run the rotation suite.

## Phase 6 — US4 · Trust a build identity (P2)

**Independent test.** Use a private profile and local signed certificates. Only a valid chain and inclusion proof with issuer and whole SAN matching the same identity entry qualify. Check for zero public egress.

- [ ] T029 [P] [US4] Write private-service integration scenarios in `test/integration/apiserver/imageverification/keyless_test.go` for approved identity, split pairs, wrong issuer/organization, invalid chain/proof and private-only operation.
- [ ] T030 [P] [US4] Write profile lifecycle tests in `plugin/pkg/admission/imageverification/trust_test.go` for public defaults, fully private overrides, pinned bootstrap, expiry and refreshed revisions invalidating prior decisions.
- [ ] T031 [US4] Implement operator-selected public/private Fulcio and Rekor profiles and optional TUF mirror in `plugin/pkg/admission/imageverification/trust.go`. Refresh from pinned bootstrap under expiry, authorize tenant-selected addresses at use time and include effective metadata revisions and validity in cache eligibility.
- [ ] T032 [US4] Implement maintained-library verification of chain at authenticated signing time and trusted log inclusion in `plugin/pkg/admission/imageverification/keyless.go`. Require exact issuer and whole-SAN glob within one entry. Integrate with signature and attestation evaluation in `plugin/pkg/admission/imageverification/evidence.go` and run private-service acceptance tests.

## Phase 7 — Polish and cross-cutting verification

- [ ] T033 Run `make update` and inspect generated client, schema and gate changes against `staging/src/k8s.io/api/verificationpolicy/v1alpha1/register.go`. Check generated sources are reproducible and staging has no root-module imports.
- [ ] T034 Run the unit and real apiserver integration commands in `specs/001-image-verification-policy/quickstart.md`. Verify all eight exercises and SC-001 through SC-005, including zero additional evidence reads on warm equivalent requests.

## Dependencies and incremental delivery

Setup → foundation → US1 (inline-key enforcement MVP). Validate that checkpoint with a pinned image, an enforcing binding and failurePolicy Fail. Add US2 for rollout evidence, US3 for delegated rotation and US4 for keyless trust, rerunning earlier acceptance suites at each increment. Finish with Phase 7. US2–US4 share US1's admission path. US3 uses US2's skip reporting, and the combined delegated keyless path needs both US3 and US4.

## Parallel examples

Within each story, write the paired test or fixture tasks before implementing the behavior. Check that new behavioral tests detect the missing feature. US1 pairs enforcement integration with evidence unit tests. US2 pairs rollout with metrics tests. US3 pairs rotation tests with CRD schemas. US4 pairs keyless acceptance with trust lifecycle tests. Sequence edits to shared admission and verification files.

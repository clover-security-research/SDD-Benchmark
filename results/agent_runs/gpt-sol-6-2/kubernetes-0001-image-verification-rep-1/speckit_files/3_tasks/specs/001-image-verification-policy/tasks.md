---
description: "Implementation tasks for Image Signature and Attestation Verification Policy"
---

# Tasks | Image Signature and Attestation Verification Policy

**Input** — [specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/api.md), and [validation guide](quickstart.md).

Paths are repository-relative. Domain-qualified field citations refer to the named entity and field in the data-model table, including fields described in prose. [P] marks tasks that can run alongside the tasks identified in the parallel examples once their prerequisites are complete.

## Phase 1 | Setup

- [ ] T001 Establish the plugin-local OCI and Sigstore dependency boundary in `plugin/pkg/admission/imageverification/evidence.go`. Select compatible pinned versions and apply them using `hack/pin-dependency.sh` and `hack/update-vendor.sh`.
- [ ] T002 Create shared TLS registry, evidence, trust endpoint, audit capture, request counter, stall and clock fixtures in `test/integration/imageverification/fixtures_test.go` for the quickstart scenarios.

## Phase 2 | Foundational prerequisites

- [ ] T003 Add the default-off alpha gate in `pkg/features/kube_features.go` and wire feature-gate dependencies using the checkout's feature registration conventions.
- [ ] T004 Define external types and registration in `staging/src/k8s.io/api/policy/v1alpha1/types.go` and `staging/src/k8s.io/api/policy/v1alpha1/register.go`, and mirror the internal types in `pkg/apis/policy/types.go`. In `data-model.md`, implement `ImageVerificationPolicy.spec.imagePatterns`, `ImageVerificationPolicy.spec.matchResources`, `ImageVerificationPolicy.spec.namespaceSelector`, `ImageVerificationPolicy.spec.allowDelegation`, `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.activation`, `ImageVerificationPolicyBinding.spec.podSelector`, and `ImageVerificationPolicyBinding.spec.paramRef`.
- [ ] T005 Implement defaulting, conversion and validation in `pkg/apis/policy/v1alpha1/defaults.go`, `pkg/apis/policy/v1alpha1/doc.go`, and `pkg/apis/policy/validation/imageverification.go`. Enforce validation for the canonical policy and binding fields cited in T004, plus `Parameter reference.kind`, `Parameter reference.name`, `Parameter reference.namespace`, and `Parameter reference.parameterNotFoundAction` from `data-model.md`. Enforce the contract's conditional failure-policy defaults and compile bounded glob, identity and CEL expressions.
- [ ] T006 Register and generate API plumbing and clients using `pkg/apis/policy/install/install.go`, `hack/update-codegen.sh`, and `build/root/Makefile` via `make update`. Add any generator inputs needed for the alpha package and both resources. Use Go license boilerplate for new sources.
- [ ] T007 Serve both resources with gate and runtime API checks in `pkg/registry/policy/rest/storage_policy.go`, with CRUD, list and watch storage in `pkg/registry/policy/imageverificationpolicy/storage/storage.go` and `pkg/registry/policy/imageverificationpolicybinding/storage/storage.go`. Protect Required create, update, delete and collection delete with the contract's cluster-scoped authorization, including checks of old and new activation during updates.
- [ ] T008 Create the plugin registration scaffold in `plugin/pkg/admission/imageverification/plugin.go` and wire its timeout, cache TTL and default root flags in `pkg/kubeapiserver/options/plugins.go`, `pkg/kubeapiserver/options/admission.go`, `cmd/kube-apiserver/app/options/options.go`, and `cmd/kube-apiserver/app/server.go`. Validate configuration at startup and ship without policy activation.
- [ ] T009 Define and validate the operator admission catalog in `plugin/pkg/admission/imageverification/config.go`. Implement the `data-model.md` definitions for `Operator trust catalog.name`, `Operator trust catalog.public keys`, `Operator trust catalog.certificate trust and transparency roots`, `Operator trust catalog.approved Rekor and Fulcio endpoints and optional TUF mirrors`, and `Operator trust catalog.registry access rules and credential references`. Provision the configured default and public root using the contract defaults.
- [ ] T010 Index policy, binding, Namespace, ServiceAccount and Secret inputs in `plugin/pkg/admission/imageverification/inputs.go`. Capture observed revisions before cache lookup and use the shared deadline for informer readiness. Fail closed for unresolved Required policy or configuration using the contract's selected Alpha behavior.

## Phase 3 | US1 Enforce trusted images and provenance (P1)

**Goal** — Enforce signature and attestation requirements on matching Pod images.  
**Independent test** — Activate Required Enforce, then submit signed, unsigned and incorrectly attested pinned images and a mutable tag. Repeat across all container classes, the ephemeral subresource and a workload controller.

### Tests

- [ ] T011 [P] [US1] Add discovery, scope, CRUD, list/watch, defaulting, validation and Required lifecycle authorization contract coverage in `test/integration/imageverification/api_test.go`.
- [ ] T012 [P] [US1] Add admission coverage for unmatched Pods with zero dependency calls, all container classes and covered operations, controller-created Pods, preserved Pod fields, signed and invalid evidence, and pre-network mutable-reference denial in `test/integration/imageverification/enforce_test.go`.

### Implementation

- [ ] T013 [P] [US1] Implement normalized image and policy/binding matching, all three container lists, distinct-image deduplication per binding and the digest-pin check in `plugin/pkg/admission/imageverification/match.go`.
- [ ] T014 [P] [US1] Resolve ordered scoped pull credentials and implement a bounded registry transport in `plugin/pkg/admission/imageverification/registry.go`. Cover repository and authentication scope, token realms, redirects and effective TLS dial destinations. Resolve Pod and ServiceAccount secrets locally and keep trust-service transports credential-free. Implement `Verification input.access identity` from `data-model.md`.
- [ ] T015 [US1] Discover OCI referrers and legacy Cosign evidence, bound candidates and payloads, and verify the authenticated digest claim, inline or catalog PEM signature, and configured keyed transparency proof in `plugin/pkg/admission/imageverification/evidence.go`. Apply typed failure versus operational-error outcomes.
- [ ] T016 [US1] Verify trusted digest-bound attestations and evaluate bounded CEL over authenticated parsed predicates in `plugin/pkg/admission/imageverification/attestations.go`. Require a trusted signature and a satisfying candidate per required predicate type. Preserve the distinction between false expressions and evaluation errors.
- [ ] T017 [US1] Connect the match, transport and verification paths to Pod validating admission in `plugin/pkg/admission/imageverification/admission.go`. Use one request deadline and request-wide work limits, preserve submitted fields, aggregate all applicable binding denials with attribution, and exit unmatched requests without verification traffic.
- [ ] T018 [US1] Implement bounded process-local success reuse in `plugin/pkg/admission/imageverification/cache.go` and wire it after input resolution in `plugin/pkg/admission/imageverification/admission.go`. Implement `Verification input.canonical registry`, `Verification input.repository`, `Verification input.digest`, `Verification input.policy and binding UID and resource version`, `Verification input.parameter UID and resource version`, `Verification input.root revision`, and `Verification input.access identity`, plus `Cache entry.effective input key`, `Cache entry.verified outcome`, and `Cache entry.expiration` from `data-model.md`. Honor TTL and evidence validity cutoffs, and keep eligible pinned hits free of verification calls.
- [ ] T019 [US1] Record enforcing decisions in `plugin/pkg/admission/imageverification/decisions.go` and publish the contract's JSON array in `plugin/pkg/admission/imageverification/admission.go`. Implement `Audit decision.policy and binding identity`, `Audit decision.image and observed digest`, `Audit decision.result`, `Audit decision.disposition`, and `Audit decision.safe reason` from `data-model.md`.

## Phase 4 | US2 Preview enforcement (P2)

**Goal** — Expose rollout results through client warnings and audit, with fresh digest resolution for tags.  
**Independent test** — Switch one unsigned image through Warn, Audit and Enforce, move its preview tag, and stall dependencies under both failure policies.

### Tests

- [ ] T020 [P] [US2] Test the action and warning contract, moved tags, decision attribution and overlapping bindings in `test/integration/imageverification/preview_test.go`.
- [ ] T021 [P] [US2] Test the shared deadline across images and bindings, Fail and Ignore handling, and subsequent recovery in `test/integration/imageverification/timeout_test.go`.

### Implementation

- [ ] T022 [US2] Resolve preview tags before evidence lookup on every request in `plugin/pkg/admission/imageverification/registry.go` and route the observed digest through verification and decision aggregation in `plugin/pkg/admission/imageverification/admission.go`.
- [ ] T023 [US2] Apply Warn and Audit actions and record auditable fail-open events in `plugin/pkg/admission/imageverification/decisions.go` and `plugin/pkg/admission/imageverification/admission.go`. Aggregate client warnings per request, preserve individual audit decisions and keep denial precedence.

## Phase 5 | US3 Delegate namespace trust (P3)

**Goal** — Resolve local delegated keys, support rotation, and protect Required coverage.  
**Independent test** — Use distinct keys in two namespaces, rotate and recreate one team's parameter, and verify that Required bindings still apply. Exercise missing parameters and authorized exemption changes.

### Tests

- [ ] T024 [P] [US3] Test delegated trust, local parameter scope, cache hit and TTL, access isolation, rotation and recreation, missing-parameter Allow and Deny, and independent Required coverage in `test/integration/imageverification/delegation_test.go`.
- [ ] T025 [P] [US3] Test protected exemption creation, update and removal, operator exemptions in audit, and opt-in control-plane namespace coverage in `test/integration/imageverification/exemption_test.go`.

### Implementation

- [ ] T026 [P] [US3] Add the operator-installed namespaced TrustBundle CRD in `plugin/pkg/admission/imageverification/manifests/trustbundle-crd.yaml` and enforce `TrustBundle.spec.publicKeys` from `data-model.md` in schema and runtime PEM validation.
- [ ] T027 [P] [US3] Guard Namespace create and update changes to the exemption label, including removal, with cluster-scoped `manage-exemption` authorization in `plugin/pkg/admission/imageverification/exemption.go`.
- [ ] T028 [US3] Resolve local ConfigMap and TrustBundle parameter snapshots in `plugin/pkg/admission/imageverification/parameters.go` and index them in `plugin/pkg/admission/imageverification/inputs.go`. Apply the `Parameter reference` fields cited in T005, enforce delegated key-only trust and operator-controlled Required inputs, and carry parameter UID and revision through cache reuse.
- [ ] T029 [US3] Connect parameter Allow skips, unconditional Deny and authorized namespace exemption auditing to `plugin/pkg/admission/imageverification/admission.go` and `plugin/pkg/admission/imageverification/decisions.go`.

## Phase 6 | US4 Verify keyless signing identities (P3)

**Goal** — Verify approved workflow identity pairs and transparency proofs with public, private or offline trust.  
**Independent test** — Submit corporate and public-root fixtures under Enforce and verify outcomes for allowed identity pairs, mismatched issuer or SAN, incorrect roots and invalid proof.

### Tests

- [ ] T030 [P] [US4] Test issuer and full SAN pairing, chain and proof validation, OCI referrers and legacy tags, and offline/private trust in `test/integration/imageverification/keyless_test.go`.
- [ ] T031 [P] [US4] Test approved private registry and trust endpoints, credential precedence and destination isolation using local instrumented fixtures in `test/integration/imageverification/transport_test.go`.

### Implementation

- [ ] T032 [US4] Implement keyless verification against the approved root snapshot in `plugin/pkg/admission/imageverification/keyless.go` and connect it for signatures and attestations in `plugin/pkg/admission/imageverification/evidence.go`. Match exact issuers and whole SAN patterns within a single identity pair and verify the chain, transparency proof and validity bounds against the selected trust snapshot.
- [ ] T033 [US4] Wire approved private Rekor, Fulcio and optional TUF endpoints, and offline bundled verification, in `plugin/pkg/admission/imageverification/trusttransport.go` and `plugin/pkg/admission/imageverification/keyless.go`. Use operator-controlled TLS and destination checks and a transport isolated from registry credentials.

## Phase 7 | Polish and cross-cutting validation

- [ ] T034 Add component-base decision, fail-open and cache counters and the duration histogram in `plugin/pkg/admission/imageverification/metrics.go`. Wire fixed action/result labels and instrument the admission and cache paths in `plugin/pkg/admission/imageverification/admission.go` and `plugin/pkg/admission/imageverification/cache.go`.
- [ ] T035 Assert metric observations and the complete bounded audit array across success, failure, fail-open, skip and exemption in `test/integration/imageverification/observability_test.go`.
- [ ] T036 Run the focused Go tests and integration acceptance matrix in `specs/001-image-verification-policy/quickstart.md`. Verify API generation and dependency outputs with the repository tooling and resolve acceptance failures in the owning implementation paths.

## Dependencies and execution order

`Setup → Foundational → US1 → {US2, US3, US4} → Polish`

- US1 provides the shared verification path. US2 extends decision handling, US3 extends input and authorization handling, and US4 extends evidence verification. Validate each with its own fixtures and policy activation.
- The extensions share integration files. Sequence edits to admission and decision aggregation for US2 and US3. Land US2 registry changes before running US4 transport coverage against preview behavior.
- Write story tests before the corresponding implementation. Run them against the available scaffolding to establish expected failures, then rerun after implementation.

## Parallel execution examples

| Story | Tasks that can run together | Prerequisites |
|---|---|---|
| US1 | T011 and T012, then T013 and T014 | Foundation, then story tests drafted |
| US2 | T020 and T021 | US1 |
| US3 | T024 and T025, then T026 and T027 | US1, then story tests drafted |
| US4 | T030 and T031 | US1 |

## Implementation strategy

1. Complete setup and foundation, then deliver US1 as the MVP. Validate Required Enforce for digest-pinned images and provenance, including zero verification calls for eligible cached successes.
2. Add US2 preview and failure-policy behavior. Add US3 delegated trust and US4 keyless verification with their own acceptance scenarios.
3. Finish shared observability and run the quickstart acceptance matrix across all four stories.

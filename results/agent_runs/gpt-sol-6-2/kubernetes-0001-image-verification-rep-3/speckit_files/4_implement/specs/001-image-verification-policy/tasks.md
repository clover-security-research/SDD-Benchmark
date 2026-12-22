---
description: "Implementation tasks for Image Signature and Attestation Verification Policy"
---

# Tasks for Image Signature and Attestation Verification Policy

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [admission contract](contracts/admission.md), and [quickstart](quickstart.md).

**Format** `- [ ] Tnnn [P?] [USn?] Description with repository-relative paths`. [P] marks work that can run alongside other tasks once its prerequisites are complete.

## Phase 1 — Setup

- [ ] T001 Pin reviewed Cosign and go-containerregistry versions compatible with the repository Go toolchain using `hack/pin-dependency.sh` and `hack/update-vendor.sh`.
- [ ] T002 [P] Prepare a loopback TLS OCI registry and test-only signed fixtures covering OCI referrers and legacy Cosign layouts in `test/integration/apiserver/imageverification/fixtures_test.go`.

## Phase 2 — Foundational prerequisites

- [X] T003 [P] Declare the default-off Alpha ImageVerificationPolicy gate in `pkg/features/kube_features.go`, following the checkout's gate versioning conventions.
- [ ] T004 [P] Define and register Alpha resources, list types, and internal counterparts in `staging/src/k8s.io/api/policy/v1alpha1/types.go`, `staging/src/k8s.io/api/policy/v1alpha1/register.go`, `pkg/apis/policy/types.go`, and `pkg/apis/policy/register.go`; install the version in `pkg/apis/policy/install/install.go`.
- [ ] T005 Implement API defaults and validation in `pkg/apis/policy/v1alpha1/defaults.go` and `pkg/apis/policy/validation/validation.go`, citing `data-model.md` for ImageVerificationPolicy.matchConstraints, ImageVerificationPolicy.imagePatterns, ImageVerificationPolicy.trust, ImageVerificationPolicy.attestations, ImageVerificationPolicy.paramKind, ImageVerificationPolicy.delegatedNamespaces, ImageVerificationPolicy.validationActions, ImageVerificationPolicy.failurePolicy, ImageVerificationPolicyBinding.policyName, ImageVerificationPolicyBinding.managementClass, ImageVerificationPolicyBinding.matchConstraints, ImageVerificationPolicyBinding.imagePatterns, ImageVerificationPolicyBinding.paramRef, and ImageVerificationPolicyBinding.paramRef.parameterNotFoundAction. Use the contract's wire names for the grouped model fields and validate the Boolean CEL rules with the Kubernetes CEL environment.
- [ ] T006 [P] Implement TrustBundle validation and platform ownership checks in `pkg/apis/policy/validation/trustbundle.go` and `pkg/registry/policy/trustbundle/strategy.go`, citing `data-model.md` for TrustBundle.rootCertificates, TrustBundle.logVerificationKeys, TrustBundle.serviceReferences, TrustBundle.tufBootstrap, and TrustBundle.logInclusionRequirement (root certificates, log verification keys, service references, optional TUF bootstrap, and log inclusion requirement in the TrustBundle row).
- [ ] T007 Generate API conversions, defaults, deepcopy, OpenAPI, clients, listers and informers through `make update` using `Makefile` and the existing generation inputs. Apply the repository boilerplate to new Go sources.
- [ ] T008 Install native CRUD, list, watch and discovery for the cluster-scoped policies and bundles and namespaced bindings in `pkg/registry/policy/rest/storage_policy.go` and `pkg/controlplane/instance.go`. Protect platform binding writes with policy use authorization, check the old object on update and delete, and omit binding collection deletion in `pkg/registry/policy/imageverificationpolicybinding/storage/storage.go`.
- [ ] T009 Wire the gated validating plugin, shared informer readiness and startup settings in `pkg/kubeapiserver/options/plugins.go`, `pkg/kubeapiserver/admission/initializer.go`, `cmd/kube-apiserver/app/options/options.go` and `cmd/kube-apiserver/app/server.go`. Expose the contract's timeout, cache TTL and default trust root flags and load operator-controlled network, credentials, trust profile and exemption settings.
- [ ] T010 Build immutable effective snapshots and explicit readiness or invalid-configuration results in `plugin/pkg/admission/imageverification/snapshot.go`, citing `data-model.md` for Effective configuration.policy, Effective configuration.binding, Effective configuration.namespace, Effective configuration.parameters, Effective configuration.trustProfile, Effective configuration.transport, and Effective configuration.credentialAuthorizationRevisions (the corresponding inputs and revisions in the Effective configuration row).

## Phase 3 — User Story 1 · Enforce signed images and provenance (P1, MVP)

**Goal** Admit qualifying digest-pinned Pods and deny matched images that fail signature or provenance verification.

**Independent test** Bind Enforce and Fail with an inline public key and a provenance rule. Submit signed digest-pinned Pods and variants with bad evidence, false CEL, or tag-only references. Include init and ephemeral container failures and verify the image details in admission and audit.

- [ ] T011 [P] [US1] Write gated native API and admitted/denied Pod contract tests in `test/integration/apiserver/imageverification/enforce_test.go`, covering matching and unmatched Pods, all container types and Pod update paths, missing and invalid evidence, wrong signed digest, false CEL, tag-only denial, digest plus tag, and successful digest audit.
- [ ] T012 [P] [US1] Write match and evidence classification unit tests in `plugin/pkg/admission/imageverification/evaluation_test.go` covering intersected selectors, canonical repository glob semantics and conjunctive CEL checks on a single statement.
- [ ] T013 [P] [US1] Write cache eligibility and 100-request registry-read acceptance coverage in `test/integration/apiserver/imageverification/cache_test.go`, covering cached allow/deny, expiry, invalidation and exclusion of transient failures.
- [ ] T014 [P] [US1] Implement canonical image matching and policy/binding intersections in `plugin/pkg/admission/imageverification/match.go`. Enumerate regular, init and ephemeral images from the final Pod, including ephemeral subresource updates, and require explicit control-plane namespace coverage.
- [ ] T015 [P] [US1] Implement bounded, cancellation-aware OCI access through platform-approved HTTPS destinations in `plugin/pkg/admission/imageverification/transport.go`. Check token realms, redirects, DNS results and dial destinations, strip authentication on origin changes, and isolate registry authentication from trust services.
- [ ] T016 [P] [US1] Resolve authorized registry credentials in `plugin/pkg/admission/imageverification/credentials.go`. Enforce namespace, ServiceAccount, reference, registry and repository eligibility, try Pod secrets, ServiceAccount secrets and enabled instance credentials in order, and expose the authorization identity and validity limits for reuse.
- [ ] T017 [US1] Verify digest-bound image signatures and signed attestations using inline keys and the active trust profile in `plugin/pkg/admission/imageverification/evidence.go`. Support referrers and legacy Cosign evidence, check signed digest or statement subject, require applicable inclusion proof, and classify retrieval failures separately from missing or invalid evidence. Bound evidence count and bytes.
- [X] T018 [P] [US1] Evaluate parsed predicate maps with typed, cost-bounded CEL in `plugin/pkg/admission/imageverification/predicate.go`. Require at least one trusted statement per required type to satisfy every expression for its rule.
- [ ] T019 [US1] Integrate Pod CREATE, UPDATE and pods/ephemeralcontainers UPDATE in `plugin/pkg/admission/imageverification/admission.go`. Use one deadline and bounded remote concurrency per request, share equivalent work within it, evaluate every applicable binding and matching image, reject Enforce tag-only inputs before I/O, preserve the Pod fields, and aggregate denial and audit.
- [ ] T020 [US1] Implement decision serialization and Enforce/Fail/Ignore handling in `plugin/pkg/admission/imageverification/decision.go` and call it from `plugin/pkg/admission/imageverification/admission.go`. Cite `data-model.md` for Decision.policy, Decision.binding, Decision.imageFieldPath, Decision.submittedReference, Decision.canonicalRepository, Decision.digest, Decision.outcome, Decision.reason, and Decision.failOpen (the corresponding fields in the Decision row). Emit one sanitized JSON array under the contract annotation.
- [ ] T021 [US1] Implement and wire the bounded per-apiserver LRU in `plugin/pkg/admission/imageverification/cache.go` and `plugin/pkg/admission/imageverification/admission.go`. Cite `data-model.md` for Cache entry.effectiveConfiguration, Cache entry.authorizationKey, Cache entry.digest, Cache entry.repository, Cache entry.verdict, Cache entry.completionTime and Cache entry.expiryTime (the corresponding fields in the Cache entry row). Resolve current scope before lookup, bypass registry reads on eligible hits, and prevent stale in-flight results from satisfying new revisions.

## Phase 4 — User Story 2 · Roll out policy in stages (P2)

**Goal** Enable Audit and Warn rollout and surface fail-open outcomes.

**Independent test** Run one noncompliant Pod through Audit, Warn, Enforce and combined Warn plus Enforce. Stall verification and check default deadline cancellation, Fail denial and audited Ignore admission.

- [ ] T022 [P] [US2] Write rollout and timeout contract tests in `test/integration/apiserver/imageverification/rollout_test.go`, including tag re-resolution between requests and warnings retained with a denial.
- [ ] T023 [P] [US2] Write table-driven aggregate outcome and diagnostic redaction tests in `plugin/pkg/admission/imageverification/decision_test.go`.
- [ ] T024 [US2] Extend action aggregation in `plugin/pkg/admission/imageverification/decision.go` to audit all findings and emit one request-level warning with relevant details, including when another finding denies admission.
- [ ] T025 [US2] Resolve report-only tags afresh per request and access context in `plugin/pkg/admission/imageverification/admission.go` and `plugin/pkg/admission/imageverification/evidence.go`. Bypass verdict reuse for tag-only inputs and retain Enforce tag handling and the shared deadline.

## Phase 5 — User Story 3 · Manage team trust within a namespace (P2)

**Goal** Delegate namespace-local bindings and key rotation while protecting platform enforcement.

**Independent test** Verify one digest against two namespace-specific key sets, rotate one after informer observation, and exercise unauthorized binding, parameter and exemption changes.

- [ ] T026 [P] [US3] Write tenant authorization and rotation contract tests in `test/integration/apiserver/imageverification/delegation_test.go`. Cover delegation revocation, protected updates/deletes, cross-namespace and cluster reference authorization, parameter absence and invalidity, and attempts to self-exempt.
- [ ] T027 [P] [US3] Write parameter and exemption unit tests in `plugin/pkg/admission/imageverification/parameters_test.go`, including revision changes, approved object identities and missing-parameter outcomes.
- [ ] T028 [US3] Enforce tenant delegation on binding writes and protect parameter references for platform bindings in `pkg/registry/policy/imageverificationpolicybinding/strategy.go` and `pkg/registry/policy/imageverificationpolicybinding/storage/storage.go`. Recheck delegation during evaluation in `plugin/pkg/admission/imageverification/snapshot.go`.
- [ ] T029 [US3] Resolve delegated ConfigMap keys and authorized cluster parameters using discovery in `plugin/pkg/admission/imageverification/parameters.go`. Cite `data-model.md` for Parameter.kind, Parameter.name, Parameter.namespace, Parameter.publicKeys, and Parameter.trustSelector (the lookup scope and compatible public-key/trust selector in the Parameter row). Track object revisions, constrain delegated selections, and protect platform-bound parameter data by operator-controlled object identity.
- [ ] T030 [US3] Integrate missing-parameter Allow/Deny, malformed parameter handling and operator-approved namespace UID exemptions in `plugin/pkg/admission/imageverification/admission.go` and `plugin/pkg/admission/imageverification/snapshot.go`. Audit permitted skips and invalidate affected decisions on observed authorization or configuration changes.

## Phase 6 — User Story 4 · Trust a keyless build identity (P2)

**Goal** Verify approved issuer/subject identities with public or private Sigstore roots.

**Independent test** Submit signatures with a valid configured pair, mismatched issuer/subject pairs, an untrusted chain and missing inclusion evidence. Verify only the eligible signature passes.

- [ ] T031 [P] [US4] Write public-default and private-profile contract tests in `test/integration/apiserver/imageverification/keyless_test.go` with local trust fixtures, covering untrusted chains, mixed issuer/subject pairs, missing inclusion proof and trust rotation.
- [ ] T032 [P] [US4] Write identity pairing and log evidence tests in `plugin/pkg/admission/imageverification/keyless_test.go`, including full-subject RE2 matching and rejection of a signed entry timestamp alone.
- [ ] T033 [US4] Resolve operator-approved TrustBundle profiles, pinned sigstore-public bootstrap, and optional private TUF generations in `plugin/pkg/admission/imageverification/trust.go` and `plugin/pkg/admission/imageverification/snapshot.go`. Capture effective trust generations for invalidation and use the approved transport for trust endpoints.
- [ ] T034 [US4] Verify certificate chains, exact issuer and full-subject matches within a single configured pair, and required transparency-log inclusion in `plugin/pkg/admission/imageverification/keyless.go` and `plugin/pkg/admission/imageverification/evidence.go`. Apply the effective trust profile to image signatures and attestation signatures.

## Phase 7 — Polish and cross-cutting verification

- [ ] T035 Publish the decision, fail-open, cache hit/miss and duration metrics defined in `specs/001-image-verification-policy/contracts/admission.md` via `plugin/pkg/admission/imageverification/metrics.go` and the admission/cache call sites.
- [ ] T036 Validate metric names and labels, default-off API discovery and ordinary Pod behavior in `test/integration/apiserver/imageverification/server_test.go`.
- [ ] T037 Run the unit and integration commands and verify all acceptance scenarios in `specs/001-image-verification-policy/quickstart.md`. Run repository verification for generated API and dependency outputs through `Makefile`.

## Dependencies and execution order

- Setup → Foundation → US1 → US2, US3 and US4 → Polish. US2, US3 and US4 each extend the US1 baseline. Each can be tested without the other P2 increments. Coordinate shared admission, evidence and snapshot call sites in task order.
- Foundation proceeds from API declaration and gate to validation, generation, storage and startup, then snapshot construction. T005 and T006 can run together after T004.
- In US1, complete matching, transport and credentials before integrating evidence and admission. T017 requires T015 and T016. Complete predicate evaluation before T019 and decision reporting before cache integration.
- Write each story's contract and unit tests before its behavior changes. Run its independent test after integration. Complete all selected stories before final verification.

## Parallel examples

| Story | Concurrent tasks |
|---|---|
| US1 | T011 and T012 cover admission and evaluator tests. T014, T015 and T016 cover matching, transport and credentials in separate files. |
| US2 | T022 and T023 cover rollout integration and decision aggregation tests. |
| US3 | T026 and T027 cover delegation integration and parameter/exemption unit tests. |
| US4 | T031 and T032 cover keyless integration and identity/log unit tests. |

## Implementation strategy

Deliver the foundation and US1 first. Validate digest-pinned enforcement with an inline public key, trusted attestations and CEL provenance, including reusable verdicts. Then validate the rollout, namespace delegation and keyless increments independently against that baseline. Finish with the quickstart and generated-output verification.

---
description: "Implementation tasks for image signature and attestation verification"
---

# Tasks: Image signature and attestation verification

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contract](contracts/image-verification.md) and [acceptance suite](quickstart.md). Source paths are repository-relative. Use the repository license header for new Go files. Write each phase's tests first and confirm that missing behavior causes the expected failures.

## Phase 1: Setup

- [ ] T001 Pin compatible go-containerregistry and sigstore-go dependencies using `hack/pin-dependency.sh` and `hack/update-vendor.sh` per research.md. Verify the root module builds with the checkout toolchain.
- [ ] T002 Establish the offline integration harness in `test/integration/apiserver/imageverification/fixture_test.go` with real apiserver/etcd startup, configurable gate/runtime/plugin switches, audit capture, local TLS registry, deterministic evidence, request counters and controllable time.

## Phase 2: Foundational API and startup

- [ ] T003 [P] Cover both REST paths from the contract in `test/integration/apiserver/imageverification/api_test.go`: opt-in discovery matrix, CRUD/list/watch, scope, round trips, defaults and Invalid errors pointing to the offending field.
- [ ] T004 [P] Define external and internal objects, lists, registration, defaults and conversions in `staging/src/k8s.io/api/policyverification/v1alpha1/types.go`, `pkg/apis/policyverification/types.go` and `pkg/apis/policyverification/v1alpha1/defaults.go`. Register policy.k8s.io with a distinct groupGoName. Model policy revision using data-model.md `ImageVerificationPolicy.metadata.resourceVersion`.
- [ ] T005 Implement write-time validation in `pkg/apis/policyverification/validation/validation.go` using reusable pattern and cost-limited boolean CEL compilers. Apply data-model.md fields `ImageVerificationPolicy.spec.matchImages`, `ImageVerificationPolicy.spec.matchConstraints`, `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.paramKind`, `ImageVerificationPolicy.spec.requiredAttestations`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `Trust.key.publicKeys`, `Trust.keyless.identities`, `Trust.keyless.trustRoot`, `Trust.transparencyPolicy`, `Required attestation.predicateType` and `Required attestation.expression`. Validate paired issuer/subject patterns, exclusive fixed/delegated ownership, and action combinations and duplicates per contract.
- [ ] T006 Validate binding and delegation shapes in `pkg/apis/policyverification/validation/binding.go` against data-model.md fields `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.matchResources`, `ImageVerificationPolicyBinding.spec.paramRef`, `Parameter.paramKind.apiVersion`, `Parameter.paramKind.kind`, `Parameter.delegatedFields`, `Parameter.paramRef.name`, `Parameter.paramRef.namespace` and `Parameter.parameterNotFoundAction`. Reject unsupported GVKs and invalid scopes with field paths.
- [ ] T007 Install the schemes via `pkg/apis/policyverification/install/install.go` and `pkg/controlplane/import_known_versions.go`, wire API generators, and run `make update`. Verify generated conversions, deepcopy, protobuf, OpenAPI, typed clients, apply configurations, informers and listers.
- [ ] T008 Implement scoped strategies and generic stores through `pkg/registry/policyverification/rest/storage_policyverification.go`. Register the gated storage provider, group version priority and default-disabled API serving in `pkg/controlplane/instance.go` and its control-plane configuration.
- [ ] T009 Register the versioned Alpha disabled-by-default gate in `pkg/features/kube_features.go`, order the opt-in validating plugin in `pkg/kubeapiserver/options/plugins.go`, and parse, validate and inject the contract's TTL, timeout and default-root flags plus AdmissionConfiguration in `cmd/kube-apiserver/app/options/options.go`. Cover defaults, zero TTL, invalid budgets and disabled combinations in `cmd/kube-apiserver/app/options/validation_test.go`.
- [ ] T010 Initialize typed clients, namespace-indexed binding and policy informers, authorizer, matcher and cancellable verifier interfaces in `plugin/pkg/admission/imageverification/plugin.go`. Gate activation, wait for required informer sync and deny configuration errors such as dangling policies. Check policy existence/use and parameter read authorization on binding writes. Deny unsupported effective configurations until their verifier is available.

## Phase 3: US1 — Require signed builds with provenance (P1, MVP)

**Independent test** — Bind an inline-key Enforce policy, admit a signed digest with approved provenance unchanged, reject each noncompliant container and remove the binding to observe zero registry reads.

- [ ] T011 [P] [US1] Implement TestAdmission in `test/integration/apiserver/imageverification/admission_test.go` covering the independent test, controller-created Pods, mixed images, tag movement, explicit digest precedence, spec-bearing updates and kube-system opt-in.
- [ ] T012 [P] [US1] Add offline transport and verifier cases in `plugin/pkg/admission/imageverification/verifier_test.go` for both discovery layouts, credential fallback and scoping, disallowed redirects/challenges, missing evidence, malformed statements, wrong signer/digest/builder and multiple required rules.
- [ ] T013 [US1] Match policy and binding constraints, normalize and glob the whole image reference and visit all regular/init/ephemeral container paths via VisitContainersWithPath in `plugin/pkg/admission/imageverification/matching.go`. Inspect resulting Pods on create and spec-bearing updates (including ephemeralcontainers, resize and dynamic where present). Skip status, connect, unrelated payloads, exempt namespaces and unmatched images before network access.
- [ ] T014 [US1] Implement authorized pull-scoped manifest reads in `plugin/pkg/admission/imageverification/registry.go` using ordered Pod, ServiceAccount and instance keyrings and public anonymous access. Resolve tags anew and honor pinned digests. Enforce configured origins, TLS CAs, realms, repository scope, redirect and DNS/dial restrictions throughout transport. Keep credentials out of cross-origin and trust-service requests and diagnostics.
- [ ] T015 [US1] Retrieve digest-bound OCI referrers and cosign .sig/.att evidence in `plugin/pkg/admission/imageverification/evidence.go`. Bound sizes, candidate counts and concurrency, distinguish completed empty searches from unavailable evidence or exhausted limits, and propagate the request context.
- [ ] T016 [US1] Verify inline-key signatures and authenticated DSSE statements with supported libraries in `plugin/pkg/admission/imageverification/verifier.go`. Check the digest, predicate type and bounded CEL over parsed predicates, requiring one qualifying statement per rule. Preserve a signer verification interface for US4.
- [ ] T017 [US1] Aggregate all matching bindings and images in `plugin/pkg/admission/imageverification/evaluator.go` under one request deadline, group duplicate work and preserve original Pod fields. Populate data-model.md `Evaluation.original image`, `Evaluation.container paths`, `Evaluation.normalized repository`, `Evaluation.digest`, `Evaluation.policy/binding identities`, `Evaluation.effective inputs`, `Evaluation.result`, `Evaluation.action` and `Evaluation.reason`. Apply enforcing denials and failurePolicy independently and propagate skips and safe reasons to admission audit.

## Phase 4: US2 — Stage and observe a policy (P2)

**Independent test** — Submit the same violation under Audit, Warn and Enforce and compare each response, audit event and metric delta. Stall several endpoints to check the shared deadline and Fail/Ignore outcomes.

- [ ] T018 [P] [US2] Implement TestStagedRollout in `test/integration/apiserver/imageverification/rollout_test.go` including repeated client submissions, request-local warning deduplication and promotion while a prior decision is within TTL.
- [ ] T019 [P] [US2] Implement TestRequestBudget in `test/integration/apiserver/imageverification/budget_test.go` covering aggregate wait, cancellation, fail-open accounting, retries after timeouts and a simultaneous conclusive denial.
- [ ] T020 [US2] Implement bounded per-server evidence caching in `plugin/pkg/admission/imageverification/cache.go` per data-model.md `Cache entry.definitive result`, `Cache entry.safe reason`, `Cache entry.insertion time` and `Cache entry.expiry`. Key by the full canonical snapshot specified there, exclude secrets, insert under the observed revision, cache definitive positive and negative outcomes only, and perform fresh repository authorization and tag resolution before lookup. Test capacity, TTL, disabled reuse and concurrent revision changes in `plugin/pkg/admission/imageverification/cache_test.go`.
- [ ] T021 [US2] Apply current rollout actions after evidence evaluation or cache hits in `plugin/pkg/admission/imageverification/evaluator.go`. Emit the contract's JSON audit annotation for every decision and deduplicated client warnings in `plugin/pkg/admission/imageverification/reporting.go`, including available digests, exceptions, final outcome and safe reasons.
- [ ] T022 [US2] Register and update all five contract metrics with specified labels and units in `plugin/pkg/admission/imageverification/metrics.go`. Count ignored outages separately and measure cache lookups and verification duration.

## Phase 5: US3 — Rotate a team's signing keys (P2)

**Independent test** — Bind different tenant keys in two namespaces, reverse submission order, rotate a key as its tenant and observe the first decision using the new revision. A permissive tenant binding cannot override mandatory coverage.

- [ ] T023 [P] [US3] Implement TestCacheAndRotation in `test/integration/apiserver/imageverification/rotation_test.go` for two repository checks per two pinned submissions but one evidence fetch, denied-result reuse, expiry, access revocation and tenant isolation across rotation.
- [ ] T024 [P] [US3] Implement TestDelegation in `test/integration/apiserver/imageverification/delegation_test.go` covering both parameter scopes, missing/invalid inputs, restricted writes, namespace opt-in/exemption and mandatory plus permissive bindings.
- [ ] T025 [US3] Define structural CRDs in `examples/imageverification/trustbundles.yaml` for data-model.md `TrustBundle.spec.publicKeys`, `TrustBundle.spec.identities`, `TrustBundle.spec.requiredAttestations`, `TrustBundle.spec.root material`, `TrustBundle.spec.HTTPS service locations` and corresponding `ClusterTrustBundle.spec.publicKeys`, `ClusterTrustBundle.spec.identities`, `ClusterTrustBundle.spec.requiredAttestations`, `ClusterTrustBundle.spec.root material`, `ClusterTrustBundle.spec.HTTPS service locations`. Apply each kind's scope and validate structural shapes.
- [ ] T026 [US3] Resolve data-model.md `Parameter.data.keys.pem` and both installed bundle kinds in `plugin/pkg/admission/imageverification/parameters.go` via scoped, synchronized informers. Merge only explicitly delegated fields, validate required effective values, distinguish missing Allow/Deny from invalid configuration and pass parameter UID/revision plus canonical effective inputs to the cache.
- [ ] T027 [US3] Protect writes in `plugin/pkg/admission/imageverification/protection.go`: require cluster-level exempt for Namespace exemption changes and manageplatformcoverage for changes to platform- bindings, dependencies and coverage-affecting selectors/labels, including patch, replacement and collection deletion. Require fixed cluster-controlled mandatory trust.
- [ ] T028 [US3] Provide least-privilege tenant/operator roles and unconditional local mandatory binding examples in `examples/imageverification/rbac.yaml` and `examples/imageverification/bindings.yaml`. Show provisioning coverage before tenant workloads in new namespaces.

## Phase 6: US4 — Trust a build identity (P2)

**Independent test** — With public egress disabled, accept the approved issuer/workflow under a private root and reject a near-match identity, untrusted chain or invalid proof. Rotate the root and repeat.

- [ ] T029 [P] [US4] Implement TestPrivateTrust in `test/integration/apiserver/imageverification/private_trust_test.go` using local Fulcio/Rekor/TUF, both registry layouts, private root rotation, invalid proofs and credential-leak assertions per quickstart.md.
- [ ] T030 [P] [US4] Add table tests in `plugin/pkg/admission/imageverification/keyless_test.go` for entry pairing, exact issuer, literal punctuation, anchored subject wildcards spanning workflow paths, authenticated signing time and attestation signer qualification.
- [ ] T031 [US4] Load operator-default, policy-selected and explicitly delegated private roots in `plugin/pkg/admission/imageverification/roots.go`. Authenticate bootstrap material, mirror metadata and updates, enforce the configured endpoint boundary and carry the observed root revision into the cache snapshot.
- [ ] T032 [US4] Integrate library-based certificate-chain, digest signature and required authenticated transparency verification into the US1 signer interface in `plugin/pkg/admission/imageverification/keyless.go`. Fetch configured Rekor proofs and Fulcio material as needed within the shared budget. Require one complete allowed identity for signature and attestation evidence.

## Phase 7: Polish and cross-cutting validation

- [ ] T033 Provide runnable fixed-key, delegated and keyless sample policies in `examples/imageverification/policies.yaml`; verify them alongside bindings and CRDs against the served API.
- [ ] T034 Run `make update` via the root `Makefile` and review generated API compatibility, client and feature-gate artifacts. Run the package and integration commands in `specs/001-image-verification-policy/quickstart.md`, plus affected startup and control-plane tests. Confirm all six named integration scenarios pass offline.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → US3 → US4 → polish is the integration order. US2 consumes US1 evaluation results. US3's rotation acceptance requires the US2 cache. US4's private/delegated root acceptance requires US3 bundle resolution. Each story can run its own acceptance cases against those prerequisites.

| Story | Independent work available at phase entry |
|---|---|
| US1 | T011 admission fixtures and T012 verifier cases |
| US2 | T018 rollout cases and T019 request-budget cases |
| US3 | T023 rotation cases and T024 delegation cases |
| US4 | T029 private-service integration cases and T030 signer unit cases |

## Implementation strategy

Deliver the inline-key Enforce path through T017 as the MVP and run TestAdmission before expanding rollout. Validate each later increment with its independent test, then run the full offline suite and generated compatibility checks at T034.

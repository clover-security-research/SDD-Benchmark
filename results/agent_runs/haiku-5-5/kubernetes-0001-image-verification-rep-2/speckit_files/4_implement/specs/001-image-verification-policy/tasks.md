# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing section and phases A–F) explicitly requests unit, integration, and validation-table tests, and AGENTS.md requires tests for behavior.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. Phase order follows plan.md's "Phased Implementation Order" (A–F), re-cut by user story as described under "Mapping from plan.md phases" at the end.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US6)
- Include exact file paths in descriptions
- Constrained fields cite `data-model.md` and the exact `Entity.field` in the task that implements them. Task-specific additions are marked as such.
- Generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, OpenAPI, `vendor/`, `go.mod`, `go.sum`) are produced by `make update`, `hack/pin-dependency.sh`, or `hack/update-vendor.sh`. They are never hand-edited.

## Path Conventions

Single Go project in the Kubernetes monorepo (see plan.md, "Source Code"):

- API types: `staging/src/k8s.io/api/imageverification/v1alpha1/`
- Core API: `pkg/apis/imageverification/`
- Storage: `pkg/registry/imageverification/`
- Admission plugin and verifier: `plugin/pkg/admission/imageverification/`
- Integration tests: `test/integration/imageverification/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the two new third-party modules. This is plan.md Phase B and lands as its own PR after SIG Auth and release review. It is a hard prerequisite for Phase 3 onward (verifier code).

- [X] T001 Pin `github.com/sigstore/sigstore-go` and `github.com/google/go-containerregistry` in `go.mod` and `go.sum` using `hack/pin-dependency.sh` (never `go mod tidy`)
- [X] T002 Vendor both modules with `hack/update-vendor.sh`, producing changes under `vendor/` and `vendor/modules.txt`; no behavior change in this PR

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Gate, API types, validation, gated storage, flags, plugin skeleton, decision cache, audit and warning output, metrics, and policy/binding matching. Every user story depends on these. This is plan.md Phase A plus the shared parts of Phase C and D.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Feature gate and API types (plan.md Phase A)

- [X] T003 [P] Add the `ImageVerificationPolicy` feature gate constant in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`
- [X] T004 [P] Add the versioned gate spec in `pkg/features/kube_features.go`: Alpha, default `false`, first version 1.38 (FR-041)
- [X] T005 Hand-write API types in `staging/src/k8s.io/api/imageverification/v1alpha1/doc.go`, `register.go`, and `types.go`: cluster-scoped `ImageVerificationPolicy`, namespaced `ImageVerificationPolicyBinding`, and `TrustBundle` (cluster and namespaced). Field names and shapes follow `data-model.md` (entities ImageVerificationPolicy, ImageVerificationPolicyBinding, TrustBundle) and `contracts/api.md`
- [X] T006 Run `make update` to generate `staging/src/k8s.io/api/imageverification/v1alpha1/zz_generated.*`, `generated.proto`, `generated.pb.go`, `types_swagger_doc_generated.go`, and OpenAPI output. Depends on T005
- [X] T007 Add internal types, register, and install in `pkg/apis/imageverification/types.go`, `pkg/apis/imageverification/register.go`, and `pkg/apis/imageverification/install/install.go`. Depends on T005
- [X] T008 Add defaults in `pkg/apis/imageverification/v1alpha1/defaults.go`: `data-model.md` `ImageVerificationPolicy.spec.failurePolicy` defaults to `Ignore`; `data-model.md` `ImageVerificationPolicy.spec.trust.keys.allowBindingKeys` defaults to `false`; `data-model.md` `ImageVerificationPolicyBinding.spec.parameterNotFoundAction` defaults to `Deny`; `data-model.md` `ImageVerificationPolicy.spec.matchConstraints` defaults to Pods. Depends on T006
- [X] T009 [P] Add the fuzzer in `pkg/apis/imageverification/fuzzer/fuzzer.go`

### Core API validation (FR-002, FR-009, FR-027)

- [X] T010 Write table tests in `pkg/apis/imageverification/validation/validation_test.go` for base rules: `data-model.md` `ImageVerificationPolicy.spec.validationActions` (empty rejected with `spec.validationActions: Required value`; `Block` rejected with `spec.validationActions[0]`); `data-model.md` `ImageVerificationPolicy.spec.failurePolicy` (only `Fail` or `Ignore`); `data-model.md` `ImageVerificationPolicy.spec.matchImages` (glob patterns); `data-model.md` `ImageVerificationPolicy.spec.trust` (exactly one of `keys` or `keyless`); `data-model.md` `ImageVerificationPolicy.spec.trust.keys` (`pem` and/or `paramRef`, not both empty); binding setting `failurePolicy` or `validationActions` rejected per `data-model.md` ImageVerificationPolicyBinding rules (FR-027)
- [X] T011 Implement `pkg/apis/imageverification/validation/validation.go` so T010 passes. Enforces `data-model.md` `ImageVerificationPolicy.spec.validationActions` (non-empty subset of Enforce, Warn, Audit), `data-model.md` `ImageVerificationPolicy.spec.failurePolicy` (`Fail` or `Ignore`), `data-model.md` `ImageVerificationPolicy.spec.trust` (exactly one of `keys` or `keyless`), `data-model.md` `ImageVerificationPolicy.spec.trust.keys` (`pem` and/or `paramRef`, not both empty), and `data-model.md` `ImageVerificationPolicy.spec.matchImages` (glob syntax). Binding rejects `failurePolicy` and `validationActions` (`data-model.md` ImageVerificationPolicyBinding, FR-027). Errors use `field.Invalid` and `field.Required` and name the field path and reason, per `contracts/api.md`. Depends on T010

### Gated registry storage (plan.md Phase A)

- [X] T012 [P] Implement policy storage in `pkg/registry/imageverification/policy/strategy.go` and `pkg/registry/imageverification/policy/storage.go`: cluster-scoped, wires validation from T011
- [X] T013 [P] Implement binding storage in `pkg/registry/imageverification/policybinding/strategy.go` and `pkg/registry/imageverification/policybinding/storage.go`: namespaced, wires validation from T011
- [X] T014 [P] Implement trust bundle storage in `pkg/registry/imageverification/trustbundle/strategy.go` and `pkg/registry/imageverification/trustbundle/storage.go`: cluster and namespaced scope, wires validation from T011
- [X] T015 Write `test/integration/imageverification/serving_test.go`: with the gate off, all three resources return 404 (FR-041); with the gate on, all three are served. Depends on T012, T013, T014
- [X] T016 Implement gated serving in `pkg/registry/imageverification/rest/storage_apiserver.go`, modeled on `pkg/registry/admissionregistration/rest/storage_apiserver.go`. Register the group only when the gate is on. Depends on T015

### Flags and option wiring (FR-042)

- [X] T017 [P] Add three flags in `pkg/kubeapiserver/options/imageverification.go`: `--image-verification-timeout` (default `10s`), `--image-verification-cache-ttl` (default `5m`), `--image-verification-default-trust-root` (default `sigstore-public`)
- [X] T018 Wire the options struct from T017 into `cmd/kube-apiserver/app/options/`. Depends on T017

### Plugin skeleton and registration (FR-041, FR-043, research Decision 7)

- [X] T019 Write `plugin/pkg/admission/imageverification/plugin_test.go` cases: no-op when the gate is off; Pod `CREATE` and `UPDATE` and `pods/ephemeralcontainers` are handled; the Pod object is never mutated (FR-043)
- [X] T020 Implement `plugin/pkg/admission/imageverification/plugin.go` as `admission.ValidationInterface` only. Depends on T019
- [X] T021 Register the plugin in `pkg/kubeapiserver/options/plugins.go`, default off. Depends on T020

### Decision cache (FR-028, FR-029, FR-030)

- [X] T022 Write `plugin/pkg/admission/imageverification/cache_test.go`: key is digest, policy UID, policy generation, sorted (TrustBundle UID, resourceVersion) list, and trust-root version; TTL expiry; a policy generation change is a miss; indeterminate outcomes are never stored
- [X] T023 Implement `plugin/pkg/admission/imageverification/cache.go` as a wrapper over `k8s.io/apimachinery/pkg/util/cache` `LRUExpireCache`, one instance per apiserver process, bounded size, TTL from T017. Depends on T022

### Audit and warnings (FR-033, FR-034, FR-035)

- [X] T024 Implement `plugin/pkg/admission/imageverification/audit.go`: write one `image-verification.k8s.io/decision` annotation per admission event as a JSON array (`contracts/audit-and-warnings.md`); emit client warnings with agent `image-verification` carrying the same content; no credential content in any field

### Metrics (FR-036, FR-037)

- [X] T025 [P] Register the four component-base metrics in `plugin/pkg/admission/imageverification/metrics.go` with the names and labels in `contracts/audit-and-warnings.md`: `apiserver_image_verification_decisions_total`, `apiserver_image_verification_fail_open_total`, `apiserver_image_verification_cache_requests_total`, `apiserver_image_verification_duration_seconds`

### Matching and policy lookup (FR-005, FR-006, FR-007, FR-008)

- [X] T026 Write `plugin/pkg/admission/imageverification/dispatch_test.go` matching cases: `data-model.md` `ImageVerificationPolicy.spec.matchImages` glob rules (`*` stays in one path segment, `**` crosses segments, compared against the image as written in the Pod); `data-model.md` `ImageVerificationPolicyBinding.spec.matchResources` selector narrows Pods; a Pod with no covered image triggers no verification (FR-006); container, init, and ephemeral images are all matched (FR-007)
- [X] T027 Implement policy and binding lookup and image matching in `plugin/pkg/admission/imageverification/dispatch.go`. Matches `data-model.md` `ImageVerificationPolicy.spec.matchImages` (glob, `*` within a segment, `**` across segments) and `data-model.md` `ImageVerificationPolicyBinding.spec.matchResources` (label selector). Applicable policies (active binding in the Pod's namespace, selector matches, at least one image matches) are combined with AND (FR-005). Depends on T026

**Checkpoint**: Foundation ready. Gate off changes nothing; gate on serves the three kinds, matches policies, and writes audit records. User story work can begin.

---

## Phase 3: User Story 1 - Require signed images cluster-wide under Enforce (Priority: P1) 🎯 MVP

**Goal**: An enforcing policy with a trusted key rejects Pods with unsigned in-scope images, admits signed ones, and admits Pods outside the policy's image patterns with no verification step.

**Independent Test**: One policy with one key-based trust source and `Enforce`, one binding in namespace `payments`. A signed in-scope image is admitted, an unsigned in-scope image is rejected with a message naming the policy and image, and an out-of-scope image is admitted (spec.md User Story 1).

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail before implementing

- [X] T028 [P] [US1] Write `plugin/pkg/admission/imageverification/resolve_test.go`: a tag resolves to the digest served at admission and is re-resolved on every call (FR-010, FR-031); a digest reference is used as written (FR-010); a resolution failure is an indeterminate outcome (FR-011); credentials are tried in order Pod image pull secrets, then service account pull secrets, then cluster-level credentials, and the first that authenticates is used (FR-032)
- [X] T029 [P] [US1] Write `plugin/pkg/admission/imageverification/trust_test.go` key-based cases: inline PEM keys and `paramRef` keys (`data-model.md` `ImageVerificationPolicy.spec.trust.keys`) (FR-012); an image with several signatures passes when one matches a trusted key; a signature from another key is a deny
- [X] T030 [P] [US1] Write `test/integration/imageverification/enforce_test.go` covering User Story 1 acceptance scenarios 1–3 against an in-process `go-containerregistry` registry with recorded signature fixtures. Assert the rejection message format from `contracts/audit-and-warnings.md` (SC-001, SC-002)

### Implementation for User Story 1

- [X] T031 [US1] Implement `plugin/pkg/admission/imageverification/resolve.go`: tag-to-digest resolution on every admission, digest references used directly, credential order per FR-032, no credential content in returned errors (FR-033). Depends on T028
- [X] T032 [US1] Implement key-based verification in `plugin/pkg/admission/imageverification/trust.go` using sigstore-go. Consumes `data-model.md` `ImageVerificationPolicy.spec.trust.keys` (`pem` inline or `paramRef`). Depends on T029
- [X] T033 [US1] Implement Enforce aggregation in `plugin/pkg/admission/imageverification/dispatch.go`: a deny rejects with `pods "<name>" is forbidden: image verification failed: policy "<P>" denied image "<I>": <reason>`; an allow admits; an indeterminate outcome fails closed for now (US6 replaces this); use the cache from T023 for definitive decisions only; increment the decision counter from T025. Depends on T023, T027, T031, T032
- [X] T034 [US1] Wire `plugin/pkg/admission/imageverification/plugin.go` `Validate` to dispatch for Pod `CREATE` and `UPDATE` and for ephemeral containers. No-op when no applicable policy exists. Does not mutate the Pod (FR-006, FR-007, FR-043). Depends on T033
- [X] T035 [US1] Add create-time validation in `pkg/apis/imageverification/validation/validation.go` for inline PEM keys: each key in `data-model.md` `ImageVerificationPolicy.spec.trust.keys` (`pem`) must parse as a PEM public key. This is a task-specific addition on top of the canonical field rule and does not contradict it. Errors name the index. Depends on T011

**Checkpoint**: User Story 1 is functional. A cluster with the gate on can enforce signature checks with a key, and can be tested with the MVP steps from spec.md.

---

## Phase 4: User Story 2 - Require attestations such as SLSA provenance (Priority: P1)

**Goal**: In addition to a valid signature, every in-scope image must carry each required attestation predicate, and each expression over the parsed predicate must hold.

**Independent Test**: A policy requires a provenance attestation with a `predicate.builder.id` assertion. Three Pods: matching builder admitted, signed-but-no-provenance rejected naming the predicate type, different builder rejected naming the failed assertion (spec.md User Story 2).

### Tests for User Story 2 ⚠️

- [X] T036 [P] [US2] Write `plugin/pkg/admission/imageverification/attestation_test.go`: a missing required predicate type fails and the message names it (FR-020); the predicate is exposed to CEL as a parsed structured value so `predicate.builder.id` and `predicate.buildType` resolve (FR-021); any expression evaluating to false fails and the message names the expression (FR-022). Citations: `data-model.md` `ImageVerificationPolicy.spec.attestations[]`
- [X] T037 [P] [US2] Write `test/integration/imageverification/attestation_test.go` covering User Story 2 acceptance scenarios 1–3 with recorded provenance fixtures (SC-001)
- [X] T038 [US2] Add validation tests to `pkg/apis/imageverification/validation/validation_test.go`: `data-model.md` `ImageVerificationPolicy.spec.attestations[]` requires `predicateType`; each `expressions[]` entry must compile against the CEL environment, and the error names the field path and the compile reason (FR-009). Depends on T035

### Implementation for User Story 2

- [X] T039 [US2] Implement attestation validation in `pkg/apis/imageverification/validation/validation.go` so T038 passes. Implements `data-model.md` `ImageVerificationPolicy.spec.attestations[].predicateType` (required) and `ImageVerificationPolicy.spec.attestations[].expressions` (CEL compile). Depends on T038
- [X] T040 [US2] Implement attestation fetch and parse in `plugin/pkg/admission/imageverification/attestation.go`: referrers and attestation artifacts through go-containerregistry, envelope verification through sigstore-go, parsed predicate as a structured value. A required `data-model.md` `ImageVerificationPolicy.spec.attestations[].predicateType` that is absent fails the image. Depends on T036, T001, T002
- [X] T041 [US2] Implement CEL evaluation of `data-model.md` `ImageVerificationPolicy.spec.attestations[].expressions` in `plugin/pkg/admission/imageverification/attestation.go` using `staging/src/k8s.io/apiserver/pkg/cel/`. A false result fails the image; an evaluation error is an indeterminate outcome handled by US6. Depends on T040
- [X] T042 [US2] Combine signature and attestation results in `plugin/pkg/admission/imageverification/dispatch.go`: an image passes only when its signature check and every required attestation pass (spec.md edge case). Depends on T040, T041, T033

**Checkpoint**: User Stories 1 and 2 both work independently. Signature and provenance enforcement are the full P1 value.

---

## Phase 5: User Story 3 - Roll out a policy in Warn and Audit before Enforce (Priority: P2)

**Goal**: `Warn` and `Audit` admit Pods that would be rejected, with a client warning and an audit record. Changing the policy to `Enforce` produces the same verdicts. Namespace skip annotation exempts a namespace and is recorded.

**Independent Test**: A policy with `[Warn, Audit]` and an unsigned in-scope image admits the Pod with a warning and an audit deny. Changing to `[Enforce, Warn, Audit]` rejects the same Pod (spec.md User Story 3).

### Tests for User Story 3 ⚠️

- [X] T043 [P] [US3] Write `plugin/pkg/admission/imageverification/dispatch_test.go` cases: `Warn` plus `Audit` deny admits the Pod, emits one warning per (policy, image) with digest, and writes a deny audit record; adding `Enforce` rejects the same Pod (FR-023, FR-035, SC-006)
- [X] T044 [P] [US3] Write `plugin/pkg/admission/imageverification/skip_test.go`: the skip annotation `image-verification.k8s.io/skip: "true"` on the Namespace object exempts its Pods from all policies and records the exemption; the same annotation on a Pod or any other object is ignored (FR-038, FR-039)
- [X] T045 [P] [US3] Write `test/integration/imageverification/rollout_test.go`: the same Pod gets the same verdict under a `Warn`/`Audit` policy and then `Enforce` (SC-006); `kube-system` has no bindings by default (FR-040)

### Implementation for User Story 3

- [X] T046 [US3] Implement per-action semantics in `plugin/pkg/admission/imageverification/dispatch.go`: `Enforce` rejects; `Warn` warns and admits; `Audit` records only. A policy whose actions do not include `Enforce` never rejects (FR-023). Depends on T043
- [X] T047 [US3] Ensure `plugin/pkg/admission/imageverification/audit.go` emits one warning per (policy, image) pair under `Warn`, with the same content as the audit annotation (FR-035). Depends on T046
- [X] T048 [US3] Implement the namespace skip in `plugin/pkg/admission/imageverification/dispatch.go`: read the skip annotation from the Namespace object through the namespace lister only; write a single record with `"skipped": "namespace-skip-annotation"` and `"result": "allow"` (FR-038, FR-039). Depends on T044
- [X] T049 [US3] Verify that no bootstrap or default-binding code creates `ImageVerificationPolicyBinding` objects in `pkg/controlplane/` or `plugin/pkg/admission/imageverification/`, and add none. Control-plane namespaces are opt-in (FR-040)

**Checkpoint**: User Stories 1–3 work independently. Staged rollout is usable.

---

## Phase 6: User Story 4 - Namespace owner brings their own trusted key (Priority: P2)

**Goal**: A namespace owner can supply their own key through a namespace-scoped TrustBundle and a binding in their namespace, but only when the cluster policy allows binding-supplied keys. Namespace owners cannot set trust roots.

**Independent Test**: A policy with `allowBindingKeys: true` and a namespace owner with write only in their namespace. The owner's signed Pod is admitted, a Pod signed with another key is rejected, and the owner cannot create or edit the policy (spec.md User Story 4).

### Tests for User Story 4 ⚠️

- [X] T050 [US4] Add validation cases to `pkg/apis/imageverification/validation/validation_test.go`: `data-model.md` `ImageVerificationPolicyBinding.spec.paramRef` namespace must be empty (cluster) or the binding's own namespace; `data-model.md` `TrustBundle.spec.trustRoot` rejected on a namespace-scoped TrustBundle (`data-model.md` `TrustBundle.metadata.namespace`) (FR-017, SC-007); `data-model.md` `TrustBundle.spec.keys` must parse as PEM with the offending index named. Depends on T039
- [X] T051 [P] [US4] Write `plugin/pkg/admission/imageverification/param_test.go`: a cluster-scoped param resolves for any binding; a param in the binding's own namespace resolves; a param in another namespace is never resolved (FR-018); a missing param applies `data-model.md` `ImageVerificationPolicyBinding.spec.parameterNotFoundAction`, default `Deny`, and `Allow` admits (FR-019)
- [X] T052 [P] [US4] Write `test/integration/imageverification/namespace_key_test.go`: with `data-model.md` `ImageVerificationPolicy.spec.trust.keys.allowBindingKeys` true, a namespace key admits a signed Pod and rejects a Pod signed with another key; with `allowBindingKeys` false, the binding is rejected; a namespace owner cannot create or edit the policy and cannot set a trust root (SC-007)

### Implementation for User Story 4

- [X] T053 [US4] Implement in `pkg/apis/imageverification/validation/validation.go`: the binding `paramRef.namespace` rule (`data-model.md` `ImageVerificationPolicyBinding.spec.paramRef`); the namespace-scoped TrustBundle `trustRoot` rejection (`data-model.md` `TrustBundle.spec.trustRoot`, scope rule from `TrustBundle.metadata.namespace`); and PEM parsing for `data-model.md` `TrustBundle.spec.keys`. Depends on T050
- [X] T054 [US4] Implement in `pkg/registry/imageverification/policybinding/strategy.go`: reject a binding whose `data-model.md` `ImageVerificationPolicyBinding.spec.paramRef` supplies keys when the policy's `data-model.md` `ImageVerificationPolicy.spec.trust.keys.allowBindingKeys` is false, with the error `spec.paramRef: Forbidden: policy "<name>" does not accept binding-supplied keys`. Return a create warning when the `data-model.md` `ImageVerificationPolicyBinding.spec.policyName` names a missing or inactive policy (`contracts/api.md`). Depends on T013
- [X] T055 [US4] Implement param resolution in `plugin/pkg/admission/imageverification/param.go`: resolve `data-model.md` `ImageVerificationPolicyBinding.spec.paramRef` only from cluster scope or the binding's own namespace; apply `parameterNotFoundAction` (default `Deny`); the denial names the binding and the param. Depends on T051
- [X] T056 [US4] Implement binding-supplied keys in `plugin/pkg/admission/imageverification/trust.go`: keys from a namespace TrustBundle (`data-model.md` `TrustBundle.spec.keys`) feed key-based verification only when the policy allows them. The cache key includes each TrustBundle's `metadata.resourceVersion` (`data-model.md` TrustBundle, "Version for cache keys"). Depends on T032, T055

**Checkpoint**: User Stories 1–4 work independently.

---

## Phase 7: User Story 5 - Keyless verification tied to an OIDC issuer and workflow identity (Priority: P2)

**Goal**: Keyless signatures pass only when the certificate chains to the trust root, the issuer matches exactly, and the identity matches a configured `{issuer, subject}` entry. A bare `*` subject is rejected at create time.

**Independent Test**: A keyless policy with one `{issuer, subject}` entry. Matching identity admitted; other organization rejected; matching subject but wrong issuer rejected (spec.md User Story 5).

### Tests for User Story 5 ⚠️

- [X] T057 [US5] Add keyless validation cases to `pkg/apis/imageverification/validation/validation_test.go`: `data-model.md` `ImageVerificationPolicy.spec.trust.keyless.identities[].issuer` must be an exact `https` URL; `data-model.md` `ImageVerificationPolicy.spec.trust.keyless.identities[].subject` of `*` alone is rejected with the field path and reason (FR-009, FR-015); `data-model.md` `ImageVerificationPolicy.spec.trust.keyless` must have `identities[]` and cannot be set together with `keys`. Depends on T053
- [X] T058 [P] [US5] Write `plugin/pkg/admission/imageverification/keyless_test.go`: `https://github.com/acme/*` matches a workflow path containing `/` and `@` (FR-015); the issuer is an exact match (FR-014); a workflow in another org is rejected; a certificate with a matching subject but another issuer is rejected; the default trust root is `sigstore-public` (FR-013)
- [ ] T059 [P] [US5] Write `test/integration/imageverification/keyless_test.go` covering User Story 5 acceptance scenarios 1–3 with recorded keyless fixtures

### Implementation for User Story 5

- [X] T060 [US5] Implement keyless validation in `pkg/apis/imageverification/validation/validation.go` so T057 passes. Depends on T057
- [X] T061 [US5] Implement the identity matcher in `plugin/pkg/admission/imageverification/trust.go`: `*` matches any run of characters including `/` and `@`; issuer compared exactly; applies to `data-model.md` `ImageVerificationPolicy.spec.trust.keyless.identities[].subject` and `.issuer` (FR-014, FR-015). Depends on T058
- [X] T062 [US5] Implement keyless verification in `plugin/pkg/admission/imageverification/trust.go` using sigstore-go: certificate chain to the trust root and identity match against `data-model.md` `ImageVerificationPolicy.spec.trust.keyless`. The trust root is `sigstore-public` from the flag in T017, or the cluster-scoped `data-model.md` `TrustBundle.spec.trustRoot` referenced by the policy. A namespace-scoped TrustBundle cannot supply it (FR-017). Depends on T061

**Checkpoint**: User Stories 1–5 work independently.

---

## Phase 8: User Story 6 - A slow or unreachable registry does not wedge the cluster (Priority: P2)

**Goal**: With `failurePolicy: Ignore`, an unreachable registry admits the Pod within the timeout plus one second and records a fail-open event. With `Fail`, the Pod is rejected within the same window. Namespaces with no binding are unaffected.

**Independent Test**: Point a policy at a non-responding registry. `Ignore` admits within the window with a fail-open audit record; `Fail` rejects within the same window (spec.md User Story 6).

### Tests for User Story 6 ⚠️

- [X] T063 [P] [US6] Write `plugin/pkg/admission/imageverification/failure_test.go`: `Ignore` admits and records a fail-open audit record and increments the fail-open counter (FR-025, FR-036); `Fail` rejects with a message stating that verification could not complete and naming the policy and image (FR-025). Citations: `data-model.md` `ImageVerificationPolicy.spec.failurePolicy`
- [X] T064 [P] [US6] Write `plugin/pkg/admission/imageverification/timeout_test.go`: the per-image deadline is the lesser of the verification timeout and the remaining request deadline (FR-026); the call returns within timeout plus one second (SC-003); a CEL evaluation error follows `failurePolicy` (spec.md edge case); an indeterminate outcome is not cached (FR-030)
- [X] T065 [P] [US6] Write `test/integration/imageverification/outage_test.go`: an unreachable registry under `Ignore` and `Fail`, with the timing bounds above; a Pod in a namespace with no binding is admitted with no delay (User Story 6 scenario 3, SC-003)

### Implementation for User Story 6

- [X] T066 [US6] Replace the interim fail-closed handling in `plugin/pkg/admission/imageverification/dispatch.go`: an indeterminate outcome under `data-model.md` `ImageVerificationPolicy.spec.failurePolicy` `Fail` rejects; under `Ignore` it admits with `failOpen: true`. Depends on T063, T033
- [X] T067 [US6] Implement the per-image deadline in `plugin/pkg/admission/imageverification/resolve.go`, `trust.go`, and `attestation.go`: context from the flag in T017, cancelled at timeout plus one second (FR-026). Depends on T064, T031, T032, T040
- [X] T068 [US6] Record the fail-open counter per policy and the verification duration histogram in `plugin/pkg/admission/imageverification/dispatch.go` (FR-036, FR-037), and confirm indeterminate outcomes never reach the cache from T023 (FR-030). Depends on T066

**Checkpoint**: All six user stories work independently. Feature is functionally complete for Alpha.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story verification, observability checks, optional e2e, spec reconciliation, and quickstart validation (plan.md Phase F).

- [ ] T069 [P] Write `test/integration/imageverification/credential_leak_test.go`: no registry credential content appears in any audit annotation, client warning, or error across the acceptance suite (FR-033, SC-008)
- [ ] T070 [P] Write `test/integration/imageverification/cache_test.go`: at least 95% of repeat digest admissions within the TTL do not contact the registry or transparency log (SC-004); a policy edit makes decisions made against the old generation not reused (spec.md edge case)
- [X] T071 [P] Write `plugin/pkg/admission/imageverification/metrics_test.go`: decision counter by policy, action, and result; cache hit and miss counter; verification duration histogram (FR-037)
- [ ] T072 [P] Write `test/integration/imageverification/controller_test.go`: a Deployment with an unsigned in-scope image is accepted, and its ReplicaSet and Pods are rejected when created (spec.md edge case)
- [X] T073 Add the ephemeral-container update case to `plugin/pkg/admission/imageverification/plugin_test.go`: an update that adds an ephemeral container with an in-scope image verifies the new image (spec.md edge case, FR-007)
- [X] T074 [P] Write `test/e2e/apimachinery/imageverification.go` tagged `[Feature:ImageVerificationPolicy]`. Not required for the Alpha merge (plan.md Phase F, research Decision 9)
- [X] T075 [P] Reconcile `specs/001-image-verification-policy/spec.md` with plan.md deviations: Assumptions "TrustBundle is a CRD" becomes built-in gated type (FR-041); Assumptions target release becomes 1.38; FR-029 and SC-004 reworded to per-apiserver-instance cache
- [X] T076 Run `make update` and `make verify`. Confirm boilerplate headers on every new `.go` file and that no generated file was hand-edited. Run `make test WHAT=./plugin/pkg/admission/imageverification GOFLAGS=-v`, `make test WHAT=./pkg/apis/imageverification/...`, and `make test-integration WHAT=./test/integration/imageverification`
- [ ] T077 Run the steps in `specs/001-image-verification-policy/quickstart.md` (Steps 1–11) against a local cluster with the gate on, and record pass or fail for each step. Mark any step that cannot run in this environment as blocked, with the reason

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Separate PR, gated by dependency review.
- **Foundational (Phase 2)**: Depends on nothing in Setup for API, validation, and storage work (T003–T027). Verifier work in later phases needs Setup complete.
- **User Stories (Phases 3–8)**: All depend on Foundational. US1 is the MVP. US2 builds on US1's verifier path (T031–T034). US3 builds on US1 dispatch. US4 builds on US1 trust and US2 validation. US5 builds on US4 validation (T053). US6 builds on US1 dispatch and US2 attestation.
- **Polish (Phase 9)**: Depends on the stories it tests.

### User Story Dependencies

- **US1 (P1)**: Foundational only
- **US2 (P1)**: US1 verifier path
- **US3 (P2)**: US1 dispatch (T033–T034)
- **US4 (P2)**: US1 trust (T032), US2 validation (T039)
- **US5 (P2)**: US4 validation (T053)
- **US6 (P2)**: US1 dispatch (T033), US2 attestation (T040–T041)

### Within Each User Story

- Tests first and failing before implementation
- Validation before storage and verifier wiring
- Verifier components (resolve, trust, attestation) before dispatch
- Dispatch before plugin wiring
- Story complete before moving to the next priority

### Parallel Opportunities

- Foundational: T003, T004 together; T009 with T006–T008; T012, T013, T014 together; T017 and T025 alongside plugin work
- US1: T028, T029, T030 together
- US2: T036, T037 together
- US3: T043, T044, T045 together
- US4: T051, T052 together
- US5: T058, T059 together
- US6: T063, T064, T065 together
- Polish: T069–T072, T074, T075 together

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "resolve_test.go: tag and digest resolution, credential order (T028)"
Task: "trust_test.go: key-based verification (T029)"
Task: "test/integration/imageverification/enforce_test.go (T030)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (dependency PR merged after review)
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run the US1 acceptance scenarios and the Enforce path in quickstart.md Step 4
5. Stop here if the MVP is enough for the first review

### Incremental Delivery

1. Setup + Foundational: gate, API, storage, plugin skeleton, no behavior change with gate off
2. US1: key-based Enforce (MVP)
3. US2: attestations (P1 complete)
4. US3: Warn, Audit, skip
5. US4: namespace-owned keys
6. US5: keyless
7. US6: failure policy and timeouts
8. Polish and quickstart validation

---

## Mapping from plan.md phases

| plan.md phase | Where it lands in tasks.md |
|---|---|
| A: Gate, API, storage | Phase 2 (T003–T018) |
| B: Dependencies | Phase 1 (T001–T002) |
| C: Verifier core | Foundational cache and audit (T022–T025); US1 resolve and key trust (T031–T033); US2 attestation (T036–T042); US4 keys (T056); US5 keyless (T061–T062). Split by story so each story is independently testable |
| D: Admission plugin | Foundational matching (T026–T027); US1 wiring (T034); US3 actions and skip (T046–T048); US6 failure policy (T066–T068) |
| E: Keyless and namespace trust | US4 (T050–T056) and US5 (T057–T062) |
| F: Observability and hardening | Polish (T069–T077); decision counter and duration are recorded in US1 and US6 |

---

## Decisions recorded for this run

No stakeholder was available. These choices were made and are recorded here so a reviewer can redirect them.

1. **Tests included.** plan.md requests unit, integration, and validation tests in its Testing section and in phases A–F. Test tasks are written first in each phase.
2. **Phase mapping.** plan.md's A–F phases are re-cut by user story (spec priority order P1 then P2). Shared pieces (cache, audit, metrics, matching) are placed in Foundational, because every story needs them.
3. **Interim indeterminate handling.** US1 fails closed on an indeterminate outcome (T033). US6 (T066) replaces that with `failurePolicy` handling. This keeps US1 independently testable without implementing `Ignore` early.
4. **Task-specific addition.** Inline PEM parsing for policy keys (T035) is an addition on top of the canonical `data-model.md` rules. It does not contradict them.
5. **Constitution.** `.specify/memory/constitution.md` is the unfilled template, per plan.md. No constitution gates were evaluated. AGENTS.md was used as the rule set.
6. **Extension hooks.** `.specify/extensions.yml` does not exist in this repository, so no `before_tasks` or `after_tasks` hooks were run.
7. **Dependency review gate.** Phase 1 is a separate PR, and Phase 3 onward must not merge before it. This is a process gate, not a code task.

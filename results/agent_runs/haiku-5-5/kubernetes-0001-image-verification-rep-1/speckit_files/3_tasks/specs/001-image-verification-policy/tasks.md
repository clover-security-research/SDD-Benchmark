# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md's Testing section commits to unit, integration, and e2e tests, and AGENTS.md requires tests for behavior changes. Each story writes its tests before its implementation.

**Organization**: Tasks are grouped by user story (spec.md priorities: US1 P1, US2 P1, US3 P2, US4 P2) so each story can be implemented and tested independently.

**Citation convention**: Every task that implements a constrained field cites `data-model.md` and the exact `Entity.field`, for example `(data-model.md ImageVerificationPolicy.spec.failurePolicy)`. Constraints are not restated here.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1, US2, US3, US4)
- Every task names an exact file path. Generated files (`zz_generated.*`, `generated.pb.go`, `types_swagger_doc_generated.go`, openapi, clients) are produced only by `make update`.

## Path Conventions

- External API types: `staging/src/k8s.io/api/imageverification/v1alpha1/`
- Internal API, defaults, validation: `pkg/apis/imageverification/`
- REST storage: `pkg/registry/imageverification/`
- Verification engine (no admission wiring): `pkg/imageverification/{verifier,trust,cache,credentials}/`
- Admission plugin: `plugin/pkg/admission/imageverification/`
- Integration and e2e: `test/integration/imageverification/`, `test/e2e/imageverification/`
- Test fixtures: `hack/testdata/imageverification/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate, dependencies, and empty package skeletons that every later phase builds on.

- [ ] T001 Add the `ImageVerificationPolicy` feature gate (Alpha, `v1.39`, default `false`) in `pkg/features/kube_features.go` (research.md R-1)
- [ ] T002 Pin `github.com/sigstore/sigstore-go` and `github.com/google/go-containerregistry` with `hack/pin-dependency.sh`, then vendor them with `hack/update-vendor.sh` into `go.mod`, `go.sum`, and `vendor/`. Do not run `go mod tidy` (AGENTS.md; research.md R-5, R-6)
- [ ] T003 [P] Create the API group skeleton `staging/src/k8s.io/api/imageverification/v1alpha1/doc.go` and `staging/src/k8s.io/api/imageverification/v1alpha1/register.go` for group `imageverification.k8s.io`, version `v1alpha1`, with the license header from `hack/boilerplate/boilerplate.go.txt`
- [ ] T004 [P] Create the internal group skeleton `pkg/apis/imageverification/register.go` and `pkg/apis/imageverification/install/install.go` with the license header (plan.md Source Code)
- [ ] T005 [P] Create test fixtures in `hack/testdata/imageverification/`: a generator script and offline test keys that produce signed, unsigned, wrongly signed, and attested images (SLSA provenance with a builder identity). Use test keys only (plan.md Testing; quickstart.md Prerequisites)

**Checkpoint**: Gate exists, dependencies are vendored, package skeletons compile.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Types, validation, gating, storage, plugin shell, cache, and metrics. No user story can be completed without these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 Define external types in `staging/src/k8s.io/api/imageverification/v1alpha1/types.go` for `ImageVerificationPolicy`, `ImageVerificationBinding`, `ImageTrustBundle`, and `ClusterImageTrustBundle`, with the fields `ImageVerificationPolicy.metadata.name`, `ImageVerificationPolicy.spec.matchImages`, `ImageVerificationPolicy.spec.trust.keys`, `ImageVerificationPolicy.spec.trust.keyless`, `ImageVerificationPolicy.spec.trust.allowNamespaceKeys`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.matchConstraints`, `ImageVerificationBinding.metadata.namespace`, `ImageVerificationBinding.spec.policyName`, `ImageVerificationBinding.spec.matchResources`, `ImageVerificationBinding.spec.paramRef`, `ImageVerificationBinding.spec.paramNotFoundAction`, `ImageTrustBundle.spec.publicKeys`, `ImageTrustBundle.spec.trustRoot`, `ClusterImageTrustBundle.spec.publicKeys`, and `ClusterImageTrustBundle.spec.trustRoot` (data-model.md, all sections). Bindings have no image-pattern, attestation, action, or failure-policy fields (FR-004)
- [ ] T007 Add internal types in `pkg/apis/imageverification/types.go` mirroring the external types from T006, and register them in `pkg/apis/imageverification/register.go` (data-model.md ImageVerificationPolicy, ImageVerificationBinding, ImageTrustBundle, ClusterImageTrustBundle)
- [ ] T008 Add defaulting in `pkg/apis/imageverification/v1alpha1/defaults.go` for `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.trust.allowNamespaceKeys`, and `ImageVerificationBinding.spec.paramNotFoundAction` (data-model.md ImageVerificationPolicy.spec.failurePolicy; ImageVerificationPolicy.spec.trust.allowNamespaceKeys; ImageVerificationBinding.spec.paramNotFoundAction)
- [ ] T009 Run `make update` once after T006 to T008 to regenerate deepcopy, conversions, defaults, openapi, protobuf, and clients. Do not hand-edit any `zz_generated.*`, `generated.pb.go`, or `types_swagger_doc_generated.go` file (AGENTS.md)
- [ ] T010 [P] Write validation tests in `pkg/apis/imageverification/validation/validation_test.go` covering the rejection table in `contracts/api-imageverification-v1alpha1.md`. Tests must fail until T012 lands
- [ ] T011 [P] Add the API fuzzer in `pkg/apis/imageverification/fuzzer/fuzzer.go` for round-trip coverage of the internal types (plan.md Source Code)
- [ ] T012 Implement validation in `pkg/apis/imageverification/validation/validation.go`, with messages that name the field. Cover these rules: `ImageVerificationPolicy.spec.matchImages` must parse as an image reference pattern (FR-007); `ImageVerificationPolicy.spec.attestations` expressions and `ImageVerificationPolicy.spec.matchConstraints` must compile with the VAP CEL environment from `k8s.io/apiserver/pkg/cel/environment` (FR-007, FR-018); `ImageVerificationPolicy.spec.validationActions` needs at least one valid value; `ImageVerificationPolicy.spec.failurePolicy` must be a valid value; a policy needs `ImageVerificationPolicy.spec.trust.keys` or `ImageVerificationPolicy.spec.trust.keyless`; `ImageVerificationPolicy.spec.trust.keyless` identities need `issuer` and `subject` (data-model.md ImageVerificationPolicy constraints); `ImageVerificationPolicy.spec.trust.keyless` `trustRootRef` must reference a `ClusterImageTrustBundle` (FR-014); `ImageTrustBundle.spec.trustRoot` is rejected on namespaced bundles (FR-014); `ImageVerificationBinding.spec.policyName` is required and `ImageVerificationBinding.metadata.namespace` scopes the binding (data-model.md ImageVerificationBinding); `ImageVerificationBinding.spec.paramNotFoundAction` must be a valid value
- [ ] T013 Wire the group into the apiserver so it is served only when the `ImageVerificationPolicy` gate is on (FR-039). Add the REST storage provider in `pkg/registry/imageverification/rest/storage_imageverification.go`, modeled on `pkg/registry/resource/rest/storage_resource.go`, and register it in `pkg/controlplane/apiserver/apis.go`. Confirm the gate check hook in `apis.go` before writing (research.md R-7)
- [ ] T014 [P] Implement REST storage in `pkg/registry/imageverification/imageverificationpolicy/` (cluster scope), `pkg/registry/imageverification/imageverificationbinding/` (namespaced), and `pkg/registry/imageverification/imagetrustbundle/` (namespaced `imagetrustbundles` and cluster-scoped `clusterimagetrustbundles`). Strategies call the validation from T012 on create and update (contracts/api-imageverification-v1alpha1.md Serving)
- [ ] T015 Write the gate-off integration test in `test/integration/imageverification/gate_test.go`. With the gate off, `/apis/imageverification.k8s.io/v1alpha1` returns `404` and an unsigned in-scope Pod is admitted with no decision annotation (FR-039; quickstart.md step 2)
- [ ] T016 Add the admission plugin shell in `plugin/pkg/admission/imageverification/plugin.go`: `Register`, wiring onto `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/generic`, and an inert path when the gate is off (FR-039). Register it in `pkg/kubeapiserver/options/plugins.go` (`AllOrderedPlugins` and `RegisterAllAdmissionPlugins`)
- [ ] T017 Add plugin configuration in `plugin/pkg/admission/imageverification/config.go` with `verificationTimeout` (default `10s`, FR-022), `cacheTTL` (default `5m`, FR-025), `defaultTrustRoot` (default `sigstore-public`, FR-040), and apiserver-level registry credentials (FR-036). Follow `plugin/pkg/admission/imagepolicy/config.go`
- [ ] T018 [P] Define the four metrics in `plugin/pkg/admission/imageverification/metrics.go` with the names and labels from `contracts/admission-decision-annotations.md` (Metrics), registered with `k8s.io/component-base/metrics`. Instrumentation happens in Phase 7
- [ ] T019 [P] Write cache tests in `pkg/imageverification/cache/cache_test.go`: the key contains the digest, policy UID and generation, binding UID and resourceVersion, and trust-material resourceVersions (data-model.md Verification Cache Entry); entries expire after the TTL; only allow and deny are stored (FR-027)
- [ ] T020 Implement the bounded expiring cache in `pkg/imageverification/cache/cache.go`, shared across all admissions (FR-026). Reuse an existing `k8s.io/apimachinery` utility if one fits; otherwise implement a small bounded LRU with TTL (research.md R-9)
- [ ] T021 Write `test/integration/imageverification/defaults_test.go` to confirm no policies, bindings, or trust bundles exist in any namespace after bootstrap, including `kube-system` (FR-032). Also confirm the bootstrap RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` grants no namespace-scoped role write access to `imageverificationpolicies` or `clusterimagetrustbundles` (FR-003)

**Checkpoint**: Foundation ready. Types, validation, gating, storage, plugin shell, cache, and metrics definitions exist. User stories can now proceed.

---

## Phase 3: User Story 1 - Require trusted signatures on cluster images (Priority: P1) 🎯 MVP

**Goal**: An enforcing key-based or keyless policy rejects Pods whose in-scope images lack a valid trusted signature.

**Independent Test**: Create one cluster policy covering `registry.helios.internal/*` with a trusted key, bind it to namespace `payments`, and submit one signed Pod (admitted) and one unsigned Pod (rejected with a message naming the image and "no trusted signature found").

### Tests for User Story 1

> **NOTE: Write these tests first and confirm they fail before implementing T027 to T036**

- [ ] T022 [P] [US1] Write resolution tests in `pkg/imageverification/verifier/resolve_test.go` using an in-memory registry from go-containerregistry. A tag resolves to the digest the registry currently serves; a digest reference is verified directly with no tag lookup (FR-008)
- [ ] T023 [P] [US1] Write key-based verification tests in `pkg/imageverification/verifier/verify_key_test.go` using fixtures from T005. A signature passes when it verifies against any trusted key in `ImageVerificationPolicy.spec.trust.keys`, and fails against a key that is not trusted (FR-010)
- [ ] T024 [P] [US1] Write keyless matching tests in `pkg/imageverification/trust/keyless_test.go` against `ImageVerificationPolicy.spec.trust.keyless`. Cover the exact issuer, the wildcard subjects `https://github.com/acme/*` and `*@acme.com`, and an identity outside all entries (FR-011, FR-012)
- [ ] T025 [P] [US1] Write the decision-matrix tests in `plugin/pkg/admission/imageverification/plugin_test.go`: signed Pod admitted; unsigned Pod rejected with the rejection message from `contracts/admission-decision-annotations.md`; Pod with no in-scope image admitted without any verifier call (FR-005); multi-image Pod rejected naming only the failing image; Pod object unchanged after admission (FR-009)
- [ ] T026 [P] [US1] Write `test/integration/imageverification/signature_test.go` covering User Story 1 acceptance scenarios 1 to 5, using a registry fixture and the namespace `payments`

### Implementation for User Story 1

- [ ] T027 [US1] Implement key parsing in `pkg/imageverification/trust/keys.go`: load inline PEM keys from `ImageVerificationPolicy.spec.trust.keys` and keys from `ImageTrustBundle.spec.publicKeys` or `ClusterImageTrustBundle.spec.publicKeys` (data-model.md ImageVerificationPolicy.spec.trust.keys; ImageTrustBundle.spec.publicKeys; ClusterImageTrustBundle.spec.publicKeys)
- [ ] T028 [US1] Implement keyless identity matching in `pkg/imageverification/trust/keyless.go` against `ImageVerificationPolicy.spec.trust.keyless`, honoring its identities list with issuer and subject wildcards (data-model.md ImageVerificationPolicy.spec.trust.keyless, constraint on `keyless.identities[]`)
- [ ] T029 [US1] Implement trust-root loading in `pkg/imageverification/trust/trustroot.go`: a sigstore-go TUF client for the cluster default `sigstore-public`, overridable by `ClusterImageTrustBundle.spec.trustRoot`, and selected by `ImageVerificationPolicy.spec.trust.keyless` `trustRootRef` (data-model.md ClusterImageTrustBundle.spec.trustRoot; ImageVerificationPolicy.spec.trust.keyless)
- [ ] T030 [US1] Implement tag resolution in `pkg/imageverification/verifier/resolve.go` with `name.ParseReference` and `remote.Head`. Digest references skip resolution (FR-008; research.md R-6)
- [ ] T031 [US1] Implement signature discovery in `pkg/imageverification/verifier/referrers.go`: OCI referrers via `remote.Referrers`, falling back to the cosign `sha256-<hex>.sig` tag scheme (research.md R-6)
- [ ] T032 [US1] Implement signature verification in `pkg/imageverification/verifier/verify.go` with sigstore-go for key-based and keyless bundles. Return allow or deny with a short reason that contains no credential material (FR-010, FR-011)
- [ ] T033 [US1] Implement the per-image evaluator in `plugin/pkg/admission/imageverification/evaluator.go`, the `PolicyEvaluator` that calls the verifier for each in-scope image and applies `Enforce`. A rejection names the image, the policy, and the reason (FR-006, FR-029; contracts rejection message). Validation actions beyond `Enforce` come in Phase 5
- [ ] T034 [US1] Implement in-scope selection in `plugin/pkg/admission/imageverification/plugin.go`: match `containers`, `initContainers`, and `ephemeralContainers` images against `ImageVerificationPolicy.spec.matchImages`, narrowed by `ImageVerificationPolicy.spec.matchConstraints` and `ImageVerificationBinding.spec.matchResources`. A binding with a missing or inactive policy named by `ImageVerificationBinding.spec.policyName` is a no-op (FR-005; data-model.md ImageVerificationBinding.spec.policyName; spec Edge Cases)
- [ ] T035 [US1] Write the audit annotation `image-verification.k8s.io/decision` in `plugin/pkg/admission/imageverification/plugin.go` on every decision for an in-scope Pod, with the shape in `contracts/admission-decision-annotations.md` (FR-033, SC-005)
- [ ] T036 [US1] Enforce that the plugin never mutates the Pod. Review `plugin/pkg/admission/imageverification/plugin.go` and `evaluator.go` so only validation and the audit annotation are written (FR-009, SC-007)

**Checkpoint**: User Story 1 is functional and testable on its own. This is the MVP.

---

## Phase 4: User Story 2 - Require provenance attestations on cluster images (Priority: P1)

**Goal**: A policy requires named attestation predicate types; each must be present, trusted, and satisfy the policy's expressions.

**Independent Test**: Policy requires SLSA provenance with builder identity equal to one workflow. A Pod with the matching provenance is admitted; a signed Pod with no provenance, or with a different builder identity, is rejected.

### Tests for User Story 2

> **NOTE: Write these tests first and confirm they fail before implementing T042 to T044**

- [ ] T037 [P] [US2] Write attestation tests in `pkg/imageverification/verifier/attestation_test.go`: attestations discovered by referrers are verified with the same trust rules as signatures, and the parsed predicate is selected by `predicateType` (FR-016, FR-017)
- [ ] T038 [P] [US2] Write expression tests in `plugin/pkg/admission/imageverification/evaluator_test.go` for the `attestations` and `image` activation variables. A builder identity match allows; a mismatch denies and names the failed expression; a missing predicate denies and names the missing predicate type; an image missing one of two required attestations is denied (User Story 2 scenarios 1 to 4)
- [ ] T039 [P] [US2] Write tests in `plugin/pkg/admission/imageverification/evaluator_test.go` where an expression returns a non-boolean or fails at evaluation. The image is denied even when `ImageVerificationPolicy.spec.failurePolicy` is `Ignore` (FR-019; spec Assumptions)
- [ ] T040 [P] [US2] Write `test/integration/imageverification/attestation_test.go` covering User Story 2 acceptance scenarios 1 to 4

### Implementation for User Story 2

- [ ] T041 [US2] Implement attestation retrieval in `pkg/imageverification/verifier/attestation.go`: fetch in-toto attestation bundles via `pkg/imageverification/verifier/referrers.go`, verify them with `pkg/imageverification/verifier/verify.go`, and parse the predicate JSON into a map keyed by predicate type (FR-016, FR-017). Cite `ImageVerificationPolicy.spec.attestations`, whose `predicateType` and `expressions` fields come from data-model.md
- [ ] T042 [US2] Implement CEL evaluation in `plugin/pkg/admission/imageverification/cel.go` with `k8s.io/apiserver/pkg/admission/plugin/cel` and the VAP environment. Activation variables are `object`, `image` (reference, digest, registry, repository), `attestations`, and `namespaceObject` (FR-018; research.md R-4). A non-boolean result or an evaluation error fails the image regardless of failure policy (FR-019). Cite `ImageVerificationPolicy.spec.attestations` for the expressions
- [ ] T043 [US2] Update `plugin/pkg/admission/imageverification/evaluator.go` so an image passes only if every required attestation in `ImageVerificationPolicy.spec.attestations` is present, trusted, and satisfies its expressions (FR-016). Cite `ImageVerificationPolicy.spec.attestations`
- [ ] T044 [US2] Update the rejection message in `plugin/pkg/admission/imageverification/evaluator.go` to name the missing predicate type or the failed expression, per spec User Story 2 scenarios 2 and 3

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Roll out a policy safely in stages (Priority: P2)

**Goal**: Operators can run `Warn` and `Audit` before `Enforce`, can mark namespaces out of scope, and see fail-open decisions.

**Independent Test**: Policy with `Warn` and `Audit` admits an unsigned Pod with a warning and an audit record. Switching to `Enforce` rejects the same Pod. A namespace skip annotation admits it with `namespaceSkipped: true`.

### Tests for User Story 3

> **NOTE: Write these tests first and confirm they fail before implementing T049 to T053**

- [ ] T045 [P] [US3] Write tests in `plugin/pkg/admission/imageverification/plugin_test.go` for `Warn` plus `Audit`: the unsigned Pod is admitted, the warning names the policy and image with no credentials (FR-029, FR-037), and the audit outcome is `deny`. Changing the policy to `Enforce` rejects the same Pod (User Story 3 scenarios 1 and 2)
- [ ] T046 [P] [US3] Write namespace-skip tests in `plugin/pkg/admission/imageverification/plugin_test.go`: the Namespace annotation `image-verification.k8s.io/skip: "true"` admits the Pod, no policy is evaluated, and the audit record has `namespaceSkipped: true`. The same annotation on the Pod is ignored and the policy is enforced (FR-030, FR-031)
- [ ] T047 [P] [US3] Write failure-policy tests in `plugin/pkg/admission/imageverification/plugin_test.go` with an unreachable registry. Under `Ignore`, the Pod is admitted within `verificationTimeout` with a fail-open audit annotation (SC-003). Under `Fail`, the Pod is rejected within `verificationTimeout` plus 1 second with a "could not verify" message (FR-021, FR-023). Neither outcome is cached (FR-027)
- [ ] T048 [P] [US3] Write `test/integration/imageverification/rollout_test.go` covering User Story 3 acceptance scenarios 1 to 4

### Implementation for User Story 3

- [ ] T049 [US3] Implement validation actions in `plugin/pkg/admission/imageverification/evaluator.go`: `Enforce` rejects, `Warn` returns a warning through `k8s.io/apiserver/pkg/warning` in the format from `contracts/api-imageverification-v1alpha1.md` (Client warning), and `Audit` records only. Any combination is honored (FR-028). Cite `ImageVerificationPolicy.spec.validationActions`
- [ ] T050 [US3] Implement failure handling in `plugin/pkg/admission/imageverification/evaluator.go`: a timeout bounded by `verificationTimeout` from `plugin/pkg/admission/imageverification/config.go`, and a verification error or timeout handled by `ImageVerificationPolicy.spec.failurePolicy`. Under `Ignore`, admit with a `failOpen` entry in the decision annotation; under `Fail`, reject with the "could not verify" message (FR-021, FR-022, FR-023). Cite `ImageVerificationPolicy.spec.failurePolicy`
- [ ] T051 [US3] Record fail-open events in the audit annotation `image-verification.k8s.io/decision` with `outcome: failOpen` on each affected image in `plugin/pkg/admission/imageverification/plugin.go` (FR-034; contracts Fail-open event)
- [ ] T052 [US3] Implement the namespace skip in `plugin/pkg/admission/imageverification/plugin.go`: read `image-verification.k8s.io/skip` from the Namespace object through the admission namespace lister only, never from Pod annotations. Record `namespaceSkipped` in the decision annotation (FR-030, FR-031; research.md R-11)
- [ ] T053 [US3] Update `pkg/imageverification/cache/cache.go` call sites in `plugin/pkg/admission/imageverification/evaluator.go` so only definitive allow and deny results are written. Timeouts, fail-open results, and expression errors are not cached (FR-024, FR-027)

**Checkpoint**: User Stories 1 to 3 work independently.

---

## Phase 6: User Story 4 - Namespace owner brings their own signing key (Priority: P2)

**Goal**: A namespace owner verifies their workloads against a key in their own namespace, but only when the policy opts in; cluster-scoped objects stay out of reach.

**Independent Test**: As a namespace owner with write access only to `team-a`, create a binding and key bundle in `team-a`. A Pod signed with that key is admitted. Creating or changing a cluster-scoped policy from the same identity is denied.

### Tests for User Story 4

> **NOTE: Write these tests first and confirm they fail before implementing T059 to T062**

- [ ] T054 [P] [US4] Write tests in `plugin/pkg/admission/imageverification/plugin_test.go` where the policy sets `ImageVerificationPolicy.spec.trust.allowNamespaceKeys: true` and the binding references a same-namespace key bundle through `ImageVerificationBinding.spec.paramRef`. A Pod signed by that key is admitted, and a Pod signed only by a non-namespace key is rejected (User Story 4 scenarios 1 and 4)
- [ ] T055 [P] [US4] Write tests in `plugin/pkg/admission/imageverification/plugin_test.go` where the policy does not opt in. The namespace key is ignored, the policy's own trust applies, and the audit record has `namespaceKeyIgnored: true` (User Story 4 scenario 3)
- [ ] T056 [P] [US4] Write tests in `plugin/pkg/admission/imageverification/plugin_test.go` for a missing `ImageVerificationBinding.spec.paramRef` target. With `paramNotFoundAction: Deny` matching Pods are rejected; with `Allow` the policy runs without the parameter (spec Edge Cases)
- [ ] T057 [P] [US4] Write `test/integration/imageverification/namespace_owner_test.go`. A user with write access only in `team-a` can create an `ImageVerificationBinding` and an `ImageTrustBundle` there, and is denied on `imageverificationpolicies` and `clusterimagetrustbundles` (FR-003; SC-006; User Story 4 scenario 2)
- [ ] T058 [P] [US4] Write a rotation test in `plugin/pkg/admission/imageverification/plugin_test.go`: after a namespace key bundle's `resourceVersion` changes, the next admission is a cache miss and uses the new key (FR-024; spec Edge Cases on rotation)

### Implementation for User Story 4

- [ ] T059 [US4] Implement namespace key resolution in `plugin/pkg/admission/imageverification/plugin.go`: resolve `ImageVerificationBinding.spec.paramRef` from the binding's own namespace through the `policy/generic` parameter lister, and use its keys only when `ImageVerificationPolicy.spec.trust.allowNamespaceKeys` is true. Otherwise set `namespaceKeyIgnored` in the audit annotation (FR-015). Cite `ImageVerificationBinding.spec.paramRef`, `ImageVerificationPolicy.spec.trust.allowNamespaceKeys`, and `ImageTrustBundle.spec.publicKeys`
- [ ] T060 [US4] Implement `paramNotFoundAction` handling in `plugin/pkg/admission/imageverification/plugin.go`: `Deny` rejects matching Pods and `Allow` runs the policy without the parameter (spec Edge Cases). Cite `ImageVerificationBinding.spec.paramNotFoundAction`
- [ ] T061 [US4] Include trust-material versions in the cache key built in `plugin/pkg/admission/imageverification/evaluator.go`: the `resourceVersion` of each trust bundle and trust root used, and the policy UID and generation (data-model.md Verification Cache Entry; FR-024)
- [ ] T062 [US4] Confirm the namespace-owner boundary: a namespace-scoped `ImageTrustBundle` cannot carry `spec.trustRoot`, and cluster trust roots are reachable only through `ClusterImageTrustBundle` (FR-014). Cover this in `pkg/apis/imageverification/validation/validation_test.go` and in `test/integration/imageverification/namespace_owner_test.go` (data-model.md ImageTrustBundle.spec.trustRoot)

**Checkpoint**: All four user stories are independently functional.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, credentials, cache and e2e coverage, and repository verification.

- [ ] T063 [P] Write metrics tests in `plugin/pkg/admission/imageverification/metrics_test.go` for decision, fail-open, cache, and duration series, with label sets from `contracts/admission-decision-annotations.md`
- [ ] T064 Instrument decisions, fail-open events, cache hits and misses, and verification duration in `plugin/pkg/admission/imageverification/metrics.go` and the call sites in `plugin/pkg/admission/imageverification/evaluator.go` (FR-035). Image references and digests must not be labels (contracts Metrics)
- [ ] T065 [P] Write credential-order tests in `pkg/imageverification/credentials/credentials_test.go`: Pod `imagePullSecrets` from the Pod namespace, then the ServiceAccount's `imagePullSecrets`, then apiserver credentials. The first one that authenticates is used; if none does, verification fails (FR-036). Errors never include credential values (FR-037)
- [ ] T066 Implement the credential chain and redacted error type in `pkg/imageverification/credentials/credentials.go`, using the keyring in `pkg/credentialprovider` as the kubelet does (research.md R-10)
- [ ] T067 Wire the credential chain into `pkg/imageverification/verifier/resolve.go` and `pkg/imageverification/verifier/referrers.go`. Credentials are used for reads during admission only (FR-038)
- [ ] T068 [P] Write `test/integration/imageverification/cache_test.go`: after one verification, a second admission of the same digest within the TTL makes no registry or trust-endpoint call (FR-026; SC-004; quickstart.md step 7)
- [ ] T069 Write the e2e suite in `test/e2e/imageverification/` with the feature gate on, covering quickstart.md steps 3 to 8 and the SC-007 check that Pod fields are unchanged
- [ ] T070 Run `make update` and `make verify`. Confirm no generated file was hand-edited, every new `.go` file has the license header, and `go.mod`, `go.sum`, and `vendor/` match `hack/pin-dependency.sh` output
- [ ] T071 Review each new `.go` file for comments that explain why rather than what, and for error messages that name the field, image, or policy (AGENTS.md Communication Preferences)
- [ ] T072 Run quickstart.md end to end on a test apiserver built from this branch, and record any step that does not match the expected outcome

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phases 3 to 6)**: All depend on Foundational. US2 builds on US1's verifier (T032, T041). US3 and US4 build on the evaluator from US1
- **Polish (Phase 7)**: Depends on the stories that it instruments and tests

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories. MVP
- **US2 (P1)**: Starts after US1's verifier and evaluator (T032, T033). Adds attestations to the same pipeline
- **US3 (P2)**: Starts after US1's evaluator (T033). Independent of US2 except where expressions and actions interact in `evaluator.go`
- **US4 (P2)**: Starts after US1's plugin in-scope path (T034). Independent of US2 and US3

### Within Each User Story

- Tests are written first and must fail before implementation
- Trust and verifier packages before the evaluator
- Evaluator before plugin wiring
- Core behavior before audit, metrics, and integration

### Parallel Opportunities

- Setup: T003, T004, and T005 run in parallel
- Foundational: T010, T011, T014, T018, and T019 run in parallel once their inputs exist
- US1 tests T022 to T026 run in parallel
- US2 tests T037 to T040 run in parallel
- US3 tests T045 to T048 run in parallel
- US4 tests T054 to T058 run in parallel
- Different user stories can be staffed in parallel after US1's verifier and evaluator are in place

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Resolution tests in pkg/imageverification/verifier/resolve_test.go (T022)"
Task: "Key-based verification tests in pkg/imageverification/verifier/verify_key_test.go (T023)"
Task: "Keyless matching tests in pkg/imageverification/trust/keyless_test.go (T024)"
Task: "Decision-matrix tests in plugin/pkg/admission/imageverification/plugin_test.go (T025)"
Task: "Integration test in test/integration/imageverification/signature_test.go (T026)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run the US1 independent test and quickstart.md steps 1 to 3
5. Gate stays off by default, so an MVP can merge behind it

### Incremental Delivery

1. Setup and Foundational: API served only behind the gate, plugin inert
2. US1: signature enforcement (MVP)
3. US2: provenance attestations
4. US3: staged rollout, namespace skip, failure policy
5. US4: namespace-owner keys
6. Polish: metrics, credentials, cache, e2e

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- [Story] labels map each task to a user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing
- Dependencies that need a decision, such as the SIG Architecture review of `sigstore-go` and `go-containerregistry` (research.md R-5), are outside these tasks and belong in the PR description
- Release target (v1.39, research.md R-1) and failure-policy default (`Ignore`, spec Assumptions) are taken from the documents as written

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md defines the test layers (unit, `test/integration/apiserver/imageverification/`, `[Feature:ImageVerificationPolicy]` e2e) and each spec story has an Independent Test. Test tasks come first within each story.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented, tested and delivered as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task serves (US1–US7). Setup, Foundational and Polish tasks carry no story label.
- Field citations use the form `` `data-model.md` `Entity.field` ``.

## Path Conventions

Kubernetes monorepo. API types under `staging/src/k8s.io/api/`, control-plane code under `pkg/`, `plugin/pkg/`, `test/`. Generated files are produced only by `make update`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate the work on the open spec decisions and on the two new dependencies.

- [X] T001 Apply the four spec changes listed in plan.md "Spec changes this plan requires" to `specs/001-image-verification-policy/spec.md`: FR-009 permits exactly the `image-verification.k8s.io/decision` annotation; binding `podSelector` narrows only `activation: Namespaced` policies; SC-005 and US6 scenario 3 apply to digest references only; PRD target release is 1.39. No Phase 2 task starts before this.
- [X] T002 Add `github.com/sigstore/sigstore-go` with `hack/pin-dependency.sh` and vendor it with `hack/update-vendor.sh` (`go.mod`, `go.sum`, `vendor/`). Never run `go mod tidy`. Blocked on Kubernetes dependency approval (plan.md Risks). If refused, stop this path and follow the research D5 fallback, which is a spec change.
- [X] T003 Add `github.com/google/go-containerregistry` with `hack/pin-dependency.sh` and `hack/update-vendor.sh` (`go.mod`, `go.sum`, `vendor/`). Same approval gate as T002; run after T002 because both edit `go.mod`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API kinds, generated code, validation, storage, feature gate and plugin skeleton. Every user story needs these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 [P] Add the feature gate `ImageVerificationPolicy` in `pkg/features/kube_features.go`: Alpha, `Version: version.MustParse("1.39")`, default `false` (research D11; contracts/apiserver-configuration.md FR-034)
- [X] T005 Add the kinds `ImageVerificationPolicy` (cluster), `ImageVerificationPolicyBinding` (namespaced), `ImageTrustBundle` (namespaced), `ClusterImageTrustBundle` (cluster), their List types, the `TrustRoot` type, and the `status` types for the policy and binding, with fields from `data-model.md`, in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`
- [X] T006 Register the four kinds and their List types in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go` (after T005)
- [X] T007 [P] Add the internal types for the four kinds in `pkg/apis/admissionregistration/types.go` and register them in `pkg/apis/admissionregistration/register.go`; confirm `pkg/apis/admissionregistration/install/` picks them up
- [X] T008 Run `make update` to regenerate deepcopy, conversion, defaulters, `generated.proto`/`generated.pb.go`, openapi, clientset, informers, listers and apply configurations (`staging/src/k8s.io/client-go/`, `staging/src/k8s.io/kube-openapi/`). Depends on T005, T006, T007. Never hand-edit `zz_generated.*` or `generated.pb.go`.
- [X] T009 Set v1alpha1 defaults in `pkg/apis/admissionregistration/v1alpha1/defaults.go`: `ImageVerificationPolicy` `spec.activation` → `Namespaced` (`data-model.md` `ImageVerificationPolicy.spec.activation`); `spec.failureAction` → `Ignore` (`data-model.md` `ImageVerificationPolicy.spec.failureAction`); `spec.namespaceTrust` → `Forbidden` (`data-model.md` `ImageVerificationPolicy.spec.namespaceTrust`); `ImageVerificationPolicyBinding` `spec.parameterNotFound` → `Deny` (`data-model.md` `ImageVerificationPolicyBinding.spec.parameterNotFound`). Depends on T008.
- [X] T010 Write `ImageVerificationPolicy` validation in `pkg/apis/admissionregistration/validation/validation.go`: `spec.imagePatterns` non-empty and not `*` alone under `Enforce` (`data-model.md` `ImageVerificationPolicy.spec.imagePatterns`); exactly one trust mode, keys or keyless (`data-model.md` `ImageVerificationPolicy.spec.trust.keys`, `ImageVerificationPolicy.spec.trust.keyless.identities`); keyless identities non-empty with non-empty subject (`data-model.md` `ImageVerificationPolicy.spec.trust.keyless.identities`); `spec.trust.keyless.trustRoot` optional (`data-model.md` `ImageVerificationPolicy.spec.trust.keyless.trustRoot`); `spec.validationActions` at least one of `Enforce`/`Warn`/`Audit` (`data-model.md` `ImageVerificationPolicy.spec.validationActions`); `spec.timeout` and `spec.cacheTTL` greater than zero (`data-model.md` `ImageVerificationPolicy.spec.timeout`, `ImageVerificationPolicy.spec.cacheTTL`); `spec.scope` (`data-model.md` `ImageVerificationPolicy.spec.scope`). Errors name the field and the cause. Depends on T007.
- [X] T011 Write `ImageTrustBundle` and `ClusterImageTrustBundle` validation in `pkg/apis/admissionregistration/validation/validation.go`: each `spec.publicKeys[i]` parses as a PEM public key, error `spec.publicKeys[i]: not a PEM public key` (`data-model.md` `ImageTrustBundle.spec.publicKeys`, `ClusterImageTrustBundle.spec.publicKeys`); `spec.trustRoot` endpoints are HTTPS and at least one endpoint is set when `trustRoot` is set (`data-model.md` `TrustRoot.transparencyLogURL`, `TrustRoot.certificateAuthorityURL`, `TrustRoot.mirrorURL`, `TrustRoot.rootCertificates`). Depends on T010.
- [X] T012 Write `ImageVerificationPolicyBinding` validation in `pkg/apis/admissionregistration/validation/validation.go`: `spec.policyName` required (`data-model.md` `ImageVerificationPolicyBinding.spec.policyName`); `spec.podSelector` is a valid LabelSelector (`data-model.md` `ImageVerificationPolicyBinding.spec.podSelector`); `spec.trustBundleName` is a name only, with refusal reported in status, not at write time (`data-model.md` `ImageVerificationPolicyBinding.spec.trustBundleName`); `spec.parameterNotFound` is `Deny` or `Allow` (`data-model.md` `ImageVerificationPolicyBinding.spec.parameterNotFound`). The binding has no `validationActions`, `failureAction`, `imagePatterns`, `attestations` or `scope` fields (FR-003). Depends on T011.
- [X] T013 [P] Add cluster-scoped storage and strategies with a `status` subresource in `pkg/registry/admissionregistration/imageverificationpolicy/` and `pkg/registry/admissionregistration/clusterimagetrustbundle/`. Depends on T008.
- [X] T014 [P] Add namespaced storage and strategies in `pkg/registry/admissionregistration/imageverificationpolicybinding/` (with `status` subresource) and `pkg/registry/admissionregistration/imagetrustbundle/`. Depends on T008.
- [X] T015 Install the four storages in `pkg/registry/admissionregistration/rest/storage_apiserver.go` only when gate `ImageVerificationPolicy` and `admissionregistration.k8s.io/v1alpha1` are both enabled. Add no new RBAC roles; standard RBAC applies (contracts/api-admissionregistration-v1alpha1.md). Depends on T013, T014.
- [X] T016 [P] Write the `ImageVerificationConfiguration` type (`imageverification.admission.k8s.io/v1alpha1`) and its decoding in `plugin/pkg/admission/imageverification/config.go`, following `plugin/pkg/admission/imagepolicy/config.go`. Fields: `defaultTimeout` (0 < t ≤ 60s, error states value and range), `defaultCacheTTL` (zero is a startup warning), `defaultTrustRoot` (public Sigstore when omitted, FR-012), `clusterCredentialsFile` (read at startup; unreadable fails startup with the path). Contract: contracts/apiserver-configuration.md.
- [X] T017 [P] Write the informers and clients wiring in `plugin/pkg/admission/imageverification/initializer.go` for `ImageVerificationPolicy`, `ImageVerificationPolicyBinding`, `ImageTrustBundle`, `ClusterImageTrustBundle` and Namespaces (`WantsExternalKubeInformerFactory` and the matching interfaces).
- [X] T018 Write the plugin skeleton in `plugin/pkg/admission/imageverification/admission.go` implementing the mutating and validating admission interfaces for Pod CREATE and UPDATE (FR-006). With no policies it admits everything unchanged. Depends on T016, T017.
- [X] T019 Register the plugin in `pkg/kubeapiserver/options/plugins.go` after `MutatingAdmissionWebhook` and `ImagePolicyWebhook`, before `ValidatingAdmissionPolicy`. Registered always and active only when the gate is on, following the `ValidatingAdmissionPolicy` pattern. Add the ordering assertion in `pkg/kubeapiserver/options/plugins_test.go`. Depends on T004, T018.

**Checkpoint**: Gate off by default, kinds installed only behind gate and version, plugin registered and inert. User stories can begin.

---

## Phase 3: User Story 1 - Require signed images cluster-wide (Priority: P1) 🎯 MVP

**Goal**: A cluster-activated, enforcing `ImageVerificationPolicy` rejects Pods whose image under the pattern is not signed by the trusted keyless identity, and admits compliant Pods without changing their spec.

**Independent Test**: One policy matching `registry.helios.internal/*` with keyless identity A, `activation: Cluster`, `validationActions: [Enforce]`. Submit a signed Pod (admitted, spec unchanged) and an unsigned Pod (rejected, message names policy and image). Delete any binding; the unsigned Pod is still rejected.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests first and confirm they fail before implementation.**

- [X] T020 [P] [US1] Unit tests for Pod scope and activation in `plugin/pkg/admission/imageverification/match_test.go`: glob image match; `Namespaced` requires an active binding; `Cluster` ignores binding `podSelector`; control-plane namespaces such as `kube-system` excluded by default (FR-004, FR-027; `data-model.md` `ImageVerificationPolicy.spec.scope`)
- [X] T021 [P] [US1] Unit tests for tag resolution and digest passthrough in `pkg/imageverification/registry/resolve_test.go` against an `httptest` fake registry: a digest reference is not re-resolved; a tag is resolved on every call (FR-007, FR-008, research D7)
- [ ] T022 [P] [US1] Unit tests for keyless verification in `pkg/imageverification/sigstore/keyless_test.go` with signed bundles generated in-test and no network: valid chain and identity passes; wrong identity or chain fails (FR-010, FR-011, FR-012)
- [ ] T023 [P] [US1] Integration tests in `test/integration/apiserver/imageverification/enforce_test.go` for US1 acceptance scenarios 1–4, plus FR-019 (binding deleted while `Cluster` policy active, unsigned Pod still rejected) and FR-009 (Pod spec identical except the decision annotation)

### Implementation for User Story 1

- [X] T024 [US1] Implement reference parsing and tag resolution in `pkg/imageverification/registry/resolve.go` using `github.com/distribution/reference`: digest references used directly (FR-007), tags resolved through the registry manifest endpoint (FR-008). Depends on T003.
- [X] T025 [P] [US1] Implement the registry credential chain in `pkg/imageverification/registry/credentials.go` with `pkg/credentialprovider/secrets.MakeDockerKeyring`: Pod `imagePullSecrets` from the Pod namespace, then the ServiceAccount's, then the `clusterCredentialsFile` (T016); the first credential that authenticates wins. Errors do not echo registry paths (FR-015, FR-016).
- [X] T026 [P] [US1] Implement signature and attestation retrieval for a resolved digest in `pkg/imageverification/registry/referrers.go` with go-containerregistry: OCI referrers API, falling back to the `sha256-<digest>.sig` and `.att` tags (FR-015, research D6)
- [X] T027 [P] [US1] Implement keyless bundle verification in `pkg/imageverification/sigstore/keyless.go` with sigstore-go: Fulcio chain to the trust root, Rekor inclusion; returns the certificate issuer and subject. Default trust root is public Sigstore from config (FR-010 keyless, FR-012). Depends on T002.
- [X] T028 [US1] Implement the verification engine in `pkg/imageverification/engine.go`: `Verify(ctx, reference, policy, trust)` returns `{reference, digest, verified identities, reason}` per image; no admission types in this package. Depends on T024, T025, T026, T027.
- [X] T029 [US1] Implement Pod scope and activation in `plugin/pkg/admission/imageverification/match.go`: in-scope images from containers, init containers and ephemeral containers (FR-004); only matching images verified; `Namespaced` requires an active binding and honors `podSelector`; `Cluster` ignores `podSelector` (research D1); `spec.scope` limits resources and namespaces (`data-model.md` `ImageVerificationPolicy.spec.scope`); `ImageVerificationPolicyBinding.spec.podSelector` (`data-model.md` `ImageVerificationPolicyBinding.spec.podSelector`); binding lookup by `ImageVerificationPolicyBinding.spec.policyName` (`data-model.md` `ImageVerificationPolicyBinding.spec.policyName`). Depends on T017, T020.
- [X] T030 [US1] Implement conjunction over active policies in `plugin/pkg/admission/imageverification/decision.go`: every policy with an in-scope image is evaluated, and the Pod is admitted only if every in-scope image is allowed under every `Enforce` policy (FR-005). Denial text names the policy, the image reference and the cause (FR-016). Depends on T028, T029.
- [X] T031 [US1] Implement the mutating phase in `plugin/pkg/admission/imageverification/admission.go`: verify images concurrently per Pod, then write only `metadata.annotations["image-verification.k8s.io/decision"]` (FR-009, FR-030; research D3, D4). Dry-run requests verify but write no annotation (research D3). Depends on T030.
- [X] T032 [US1] Implement the validating phase in `plugin/pkg/admission/imageverification/admission.go`: reject with a Forbidden status naming policy and image on an `Enforce` deny (US1 scenario 2). For `pods/ephemeralcontainers` updates, enforce but do not write the annotation, which is not persisted there (research D4). Depends on T031.

**Checkpoint**: US1 works alone. Signed Pods are admitted unchanged, unsigned Pods under an enforcing `Cluster` policy are rejected, and removing a binding does not weaken enforcement.

---

## Phase 4: User Story 2 - Stage a new policy in warn and audit modes (Priority: P1)

**Goal**: `Warn` and `Audit` never reject a Pod, they produce a client warning and an audit record, and adding `Enforce` makes the same Pod fail.

**Independent Test**: Policy with `[Warn, Audit]`, non-compliant Pod is admitted with a warning and an audit record. Add `Enforce`, same Pod is rejected.

### Tests for User Story 2 ⚠️

- [X] T033 [P] [US2] Unit tests for action combinations in `plugin/pkg/admission/imageverification/decision_test.go`: `Enforce` denies; `Warn` and `Audit` alone always admit (SC-010); `Audit`-only produces no warning; top-level outcome follows contracts/decision-annotation-and-audit.md
- [ ] T034 [P] [US2] Integration tests in `test/integration/apiserver/imageverification/actions_test.go` for US2 scenarios 1–3 and SC-010: warning content equals the annotation; audit record exists; adding `Enforce` changes the result to rejection

### Implementation for User Story 2

- [X] T035 [US2] Add `Warn` and `Audit` handling in `plugin/pkg/admission/imageverification/decision.go`: `Warn` produces a warning, `Audit` produces an audit record, neither rejects; top-level `outcome` per contract (`deny` > `warn` > `audit` > `allow`). Depends on T030, T033.
- [X] T036 [US2] Return client warnings from `plugin/pkg/admission/imageverification/admission.go` under `Warn`, one line, same content as the annotation (FR-031; contracts/decision-annotation-and-audit.md). Depends on T035.
- [X] T037 [US2] Record audit annotations `image-verification.k8s.io/decision` and `image-verification.k8s.io/policy` in `plugin/pkg/admission/imageverification/admission.go` via `audit.AddAuditAnnotation` for every decision (FR-029; contract). Depends on T036.

**Checkpoint**: Staged rollout works. Warn and Audit are observable, and enforcement is a one-field change.

---

## Phase 5: User Story 3 - Team brings its own signing key to its namespace (Priority: P2)

**Goal**: A namespace owner supplies trust through a namespace-scoped `ImageTrustBundle` referenced by a binding, only where the policy permits (`namespaceTrust: Allowed`), and cannot change policy rules, actions or failure behavior.

**Independent Test**: Policy with `namespaceTrust: Allowed` and binding in T with `trustBundleName`. Pod signed by the team key is admitted; Pod signed by another key is rejected. Replacing the key in T takes effect without a cluster-scoped change. With `namespaceTrust: Forbidden`, the binding status reports refusal and policy trust is used.

### Tests for User Story 3 ⚠️

- [X] T038 [P] [US3] Unit tests for trust resolution in `plugin/pkg/admission/imageverification/trust_test.go`: `Forbidden` ignores binding trust and reports refusal; `Allowed` uses a bundle only for Pods in that namespace (FR-024, FR-025); missing parameter follows `parameterNotFound` (default `Deny` under `Enforce`)
- [X] T039 [P] [US3] Unit tests for key-based verification in `pkg/imageverification/sigstore/keyed_test.go` with generated PEM keys and signatures (FR-010 key-based)
- [ ] T040 [P] [US3] Integration tests in `test/integration/apiserver/imageverification/namespace_trust_test.go` for US3 scenarios 1–4 and SC-007: a namespace owner gets 403 creating or changing a policy, a `ClusterImageTrustBundle`, or a binding outside their namespace; a key replaced in the namespace takes effect on the next admission (SC-006)

### Implementation for User Story 3

- [X] T041 [P] [US3] Implement key-based verification in `pkg/imageverification/sigstore/keyed.go` for PEM public keys from `ClusterImageTrustBundle.spec.publicKeys`, `ImageTrustBundle.spec.publicKeys` or inline `ImageVerificationPolicy.spec.trust.keys` (`data-model.md` `ImageVerificationPolicy.spec.trust.keys`)
- [X] T042 [US3] Implement trust resolution in `plugin/pkg/admission/imageverification/trust.go`: cluster bundle reference from `ImageVerificationPolicy.spec.trust.keys`; namespace bundle from `ImageVerificationPolicyBinding.spec.trustBundleName` (`data-model.md` `ImageVerificationPolicyBinding.spec.trustBundleName`); `namespaceTrust` gate (`data-model.md` `ImageVerificationPolicy.spec.namespaceTrust`); `parameterNotFound` (`data-model.md` `ImageVerificationPolicyBinding.spec.parameterNotFound`); trust root override from `ImageTrustBundle.spec.trustRoot` and `ClusterImageTrustBundle.spec.trustRoot` (`data-model.md` `TrustRoot.transparencyLogURL`, `TrustRoot.certificateAuthorityURL`, `TrustRoot.mirrorURL`, `TrustRoot.rootCertificates`; FR-012). Depends on T041.
- [X] T043 [US3] Implement binding status conditions `PolicyFound`, `PolicyActive`, `ParameterFound`, `NamespaceTrustAccepted` with reason and message in `plugin/pkg/admission/imageverification/status.go` (FR-033; contracts/api-admissionregistration-v1alpha1.md). plan.md lists no status file, so this file is new and the status update is informer-driven; confirm this placement at review. Depends on T042.
- [X] T044 [US3] Extend `pkg/imageverification/engine.go` with the key-based path and the trust root input from T042. Depends on T028, T041.

**Checkpoint**: Namespace owners self-serve keys within the policy's limits, and the cluster controls scope and actions.

---

## Phase 6: User Story 4 - Keyless verification tied to a CI identity (Priority: P2)

**Goal**: Keyless identities match issuer and subject patterns, so `https://github.com/acme/*` admits any repository in that organization and a signature counts only if it matches some identity entry.

**Independent Test**: Keyless policy with issuer `https://token.actions.githubusercontent.com` and subject `https://github.com/acme/*`. Image signed by `acme/app` is admitted; `other-org/app` is rejected.

### Tests for User Story 4 ⚠️

- [X] T045 [P] [US4] Unit tests in `pkg/imageverification/sigstore/identity_test.go`: `https://github.com/acme/*` matches `https://github.com/acme/app` and not `https://github.com/other-org/app`; `*@acme.com` matches an email subject; wildcards cover a whole path segment or organization only (FR-011)
- [ ] T046 [P] [US4] Integration tests in `test/integration/apiserver/imageverification/keyless_test.go` for US4 scenarios 1–3, and the edge case where a valid signature matches no identity entry and does not count

### Implementation for User Story 4

- [X] T047 [P] [US4] Implement issuer and subject pattern matching in `pkg/imageverification/sigstore/identity.go` against `ImageVerificationPolicy.spec.trust.keyless.identities` (`data-model.md` `ImageVerificationPolicy.spec.trust.keyless.identities`), whole-identity matching only (FR-011)
- [X] T048 [US4] Apply identity matching in `pkg/imageverification/sigstore/keyless.go`: a signature passes only if its chain reaches the trust root and issuer and subject match at least one entry. Apply the policy-level `ImageVerificationPolicy.spec.trust.keyless.trustRoot` override (`data-model.md` `ImageVerificationPolicy.spec.trust.keyless.trustRoot`; FR-012). Depends on T027, T047.

**Checkpoint**: CI identity policies work with org-wide patterns and multiple identity entries.

---

## Phase 7: User Story 5 - Attestation predicates constrain what is admitted (Priority: P2)

**Goal**: Required attestations are checked by predicate type, and CEL expressions over the parsed predicate and identity decide admission. Missing or non-matching provenance is a denial, not a verification error.

**Independent Test**: Policy requiring provenance with builder identity X. Image with provenance X admitted; image with a valid signature but no provenance rejected; image with provenance Y rejected.

### Tests for User Story 5 ⚠️

- [X] T049 [P] [US5] Unit tests in `pkg/imageverification/predicate/predicate_test.go`: predicate type check; CEL over `predicate` and `identity`; builder identity equality and build type values
- [ ] T050 [P] [US5] Integration tests in `test/integration/apiserver/imageverification/attestation_test.go` for US5 scenarios 1–3
- [X] T051 [P] [US5] Add expression compile-error cases to `pkg/apis/admissionregistration/validation/validation_test.go`: an `attestations[i].expression` that does not type-check is rejected with the CEL error and position (`data-model.md` `ImageVerificationPolicy.spec.attestations`; contracts/api-admissionregistration-v1alpha1.md)

### Implementation for User Story 5

- [X] T052 [P] [US5] Build the CEL environment in `pkg/imageverification/predicate/env.go` from `k8s.io/apiserver/pkg/cel` with variables `predicate` (map) and `identity` (research D12, FR-014)
- [X] T053 [P] [US5] Parse the in-toto statement and SLSA predicate in `pkg/imageverification/predicate/parse.go` into the `predicate` map, exposing `predicateType` (FR-014)
- [X] T054 [P] [US5] Verify DSSE attestation envelopes for a resolved digest in `pkg/imageverification/sigstore/attestation.go` with sigstore-go, filtered by predicate type (FR-014). Depends on T002.
- [X] T055 [US5] Type-check `ImageVerificationPolicy.spec.attestations[i].expression` at write time in `pkg/apis/admissionregistration/validation/validation.go`, using the environment from `pkg/imageverification/predicate/env.go` (`data-model.md` `ImageVerificationPolicy.spec.attestations`). Depends on T052, T010.
- [X] T056 [US5] Evaluate required attestations in `pkg/imageverification/engine.go`: each `spec.attestations[i]` (`data-model.md` `ImageVerificationPolicy.spec.attestations`) must have an attestation of that predicate type whose expression is true; absent attestation is a `deny` for that image, not a verification error (edge case). Depends on T028, T052, T053, T054.

**Checkpoint**: Provenance-based admission works; builder and build-type constraints are enforced.

---

## Phase 8: User Story 6 - Registry outage does not stall the cluster (Priority: P2)

**Goal**: A verification bounded by timeout yields `Ignore` (admit, record fail-open) or `Fail` (deny, name the cause). Definitive results are cached per full composite key, and transient failures are never cached.

**Independent Test**: Policy pointed at an unresponsive registry. With `Ignore`, the Pod is admitted within timeout + 1 s and a fail-open record exists. With `Fail`, the Pod is denied within timeout + 1 s with a message that verification could not be completed. A second Pod with the same digest is served from cache with no registry call.

### Tests for User Story 6 ⚠️

- [X] T057 [P] [US6] Unit tests in `plugin/pkg/admission/imageverification/cache_test.go`: the key covers digest, policy and binding `resourceVersion`, trust bundle `resourceVersion`s, effective timeout and trust root, and namespace when namespace trust is used (FR-013, D8); only `allow` and `deny` are stored (FR-020); entries expire at TTL (FR-021)
- [ ] T058 [P] [US6] Integration tests in `test/integration/apiserver/imageverification/failmodes_test.go` for US6 scenarios 1–2 and SC-003, SC-004: timeouts and the `Ignore` and `Fail` results with the messages required
- [ ] T059 [P] [US6] Integration tests in `test/integration/apiserver/imageverification/cache_integration_test.go` for US6 scenario 3, SC-005 (cache hit does not contact the registry), and SC-006 (key replaced; next admission uses the new key, no stale allow)
- [X] T060 [US6] Add failure-mode unit cases to `plugin/pkg/admission/imageverification/decision_test.go`: `Ignore` admits with a fail-open record; `Fail` denies with a message naming the cause; an unresolved attestation denial is not overridden by `Ignore` (`data-model.md` `ImageVerificationPolicy.spec.failureAction`). Depends on T033.

### Implementation for User Story 6

- [X] T061 [P] [US6] Implement the TTL cache in `plugin/pkg/admission/imageverification/cache.go`: SHA-256 composite key (research D8, FR-013); only definitive results (FR-020); TTL from `ImageVerificationPolicy.spec.cacheTTL` or `defaultCacheTTL` (`data-model.md` `ImageVerificationPolicy.spec.cacheTTL`; FR-021); a hit never calls a registry or trust endpoint (FR-022). Stored shape follows `data-model.md` "Verification result cache entry".
- [X] T062 [US6] Enforce the per-call timeout in `pkg/imageverification/engine.go` from `ImageVerificationPolicy.spec.timeout` (`data-model.md` `ImageVerificationPolicy.spec.timeout`), falling back to `defaultTimeout` (FR-018, FR-035). Depends on T028.
- [X] T063 [US6] Implement the failure behavior in `plugin/pkg/admission/imageverification/decision.go` from `ImageVerificationPolicy.spec.failureAction` (`data-model.md` `ImageVerificationPolicy.spec.failureAction`): `Ignore` admits and records `image-verification.k8s.io/fail-open`; `Fail` denies with the cause. Depends on T035, T060.
- [X] T064 [US6] Wire the cache into `plugin/pkg/admission/imageverification/admission.go`: tags are resolved before the lookup (research D7); cache is consulted only for digest-keyed decisions; only definitive results are stored. Depends on T061, T063.

**Checkpoint**: Registry failures are bounded, configurable, and visible.

---

## Phase 9: User Story 7 - Operators audit every decision (Priority: P3)

**Goal**: Every decision, including skipped-by-annotation, is in the Pod annotation and the audit log with policy, reference, digest, outcome and cache flag. Namespace skip is read only from the Namespace object.

**Independent Test**: Compliant and non-compliant Pods under an `Audit`-mode policy. Their annotation and audit records name the policy, image, resolved digest and outcome. A Pod in a namespace with `image-verification.k8s.io/skip: "true"` is admitted and its audit record shows the skip.

### Tests for User Story 7 ⚠️

- [X] T065 [US7] Add record-encoding cases to `plugin/pkg/admission/imageverification/decision_test.go`: JSON keys in contract order; 16 KiB cap with top-level `truncated: true`; `images[].digest` empty when unresolved; `fromCache` populated (contracts/decision-annotation-and-audit.md). Depends on T060.
- [ ] T066 [P] [US7] Integration tests in `test/integration/apiserver/imageverification/audit_test.go` for US7 scenarios 1–2 and SC-008, SC-009: annotation and audit records agree; skip annotation on Namespace honored; skip annotation on a Pod ignored

### Implementation for User Story 7

- [X] T067 [US7] Implement decision record encoding in `plugin/pkg/admission/imageverification/decision.go` (contract key order, 16 KiB cap, `truncated`). Depends on T065.
- [X] T068 [US7] Read the skip annotation `image-verification.k8s.io/skip` from the Namespace object only in `plugin/pkg/admission/imageverification/match.go`; a skipped namespace yields outcome `skipped` for all policies (FR-026, FR-028). Depends on T029.
- [X] T069 [US7] Record the audit annotation `image-verification.k8s.io/skipped-by-annotation: "true"` for skipped Pods in `plugin/pkg/admission/imageverification/admission.go` (FR-026; contract). Depends on T068, T037.

**Checkpoint**: Every decision is traceable from the Pod or the audit log.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, e2e, cross-cutting checks, and PR preparation.

- [X] T070 [P] Implement the Alpha metrics in `plugin/pkg/admission/imageverification/metrics.go`: `apiserver_admission_image_verification_decisions_total` (`policy`, `outcome`), `fail_open_total` (`policy`), `cache_lookups_total` (`result`), `verification_duration_seconds` (`policy`, `result`) (FR-032; contracts/decision-annotation-and-audit.md)
- [X] T071 Wire metrics into `plugin/pkg/admission/imageverification/decision.go`, `plugin/pkg/admission/imageverification/cache.go` and `pkg/imageverification/engine.go`. Depends on T070, T064, T063.
- [X] T072 [P] Write the e2e test in `test/e2e/auth/imageverification.go` tagged `[Feature:ImageVerificationPolicy]`; not run by default in Alpha (plan.md Testing)
- [ ] T073 Add a leak test to `test/integration/apiserver/imageverification/enforce_test.go`: denial text, warnings, annotation and audit records contain only the decision and the requester's own resolved digest, with no registry paths or contents (FR-016)
- [ ] T074 Check every new `.go` file for the license header from `hack/boilerplate/boilerplate.go.txt`, and that no `staging/` code imports `k8s.io/kubernetes` (AGENTS.md constraints); run `make verify`
- [ ] T075 Run `make update`, `make verify`, `make test WHAT=./pkg/imageverification/...`, `make test WHAT=./plugin/pkg/admission/imageverification`, `make test WHAT=./pkg/apis/admissionregistration/validation`, and `make test-integration WHAT=./test/integration/apiserver/imageverification`; confirm the commands and results
- [ ] T076 Run quickstart.md sections 1–3 and record each row of the integration table and the manual steps against the expected results
- [X] T077 Draft Alpha release-note text for the release notes process only; keep it out of the code commits (plan.md Phase 6)
- [ ] T078 When opening the PR, disclose AI use and describe how it was used, remind the human author they are responsible for all submitted changes, and refer them to `CONTRIBUTING.md` (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 gates Phase 2; T002 and T003 gate the engine tasks.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3+)**: All depend on Foundational. US1 is the MVP. US2 builds on US1's decision path. US3 and US6 extend trust and failure handling. US4 and US5 extend the engine. US7 depends on US1, US2 and US6 outputs.
- **Polish (final phase)**: Depends on the stories it instruments.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependencies.
- **US2 (P1)**: After US1 (decision path, admission hooks).
- **US3 (P2)**: After US1 (engine, match). Independent of US2.
- **US4 (P2)**: After US1 (keyless path). Independent of US2 and US3.
- **US5 (P2)**: After US1 (engine). Independent of US2–US4.
- **US6 (P2)**: After US1 and US2 (decision path, warnings).
- **US7 (P3)**: After US1, US2, US6 (decision records, audit keys, fail-open).

### Within Each User Story

- Tests first, and they must fail before implementation.
- Engine packages (`pkg/imageverification/`) before plugin files that call them.
- Plugin match and trust before decision; decision before admission hooks.

### Parallel Opportunities

- Foundational: T004 and T007; T013 and T014; T016 and T017.
- US1 tests: T020–T023. US1 engine: T025, T026, T027 after T024.
- US3: T038–T040 and T041. US4: T045–T046 and T047. US5: T049–T051 and T052–T054.
- US6: T057–T059 and T061. Polish: T070 and T072.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "Unit tests for Pod scope and activation in plugin/pkg/admission/imageverification/match_test.go"
Task: "Unit tests for tag resolution in pkg/imageverification/registry/resolve_test.go"
Task: "Unit tests for keyless verification in pkg/imageverification/sigstore/keyless_test.go"
Task: "Integration tests in test/integration/apiserver/imageverification/enforce_test.go"

# Engine pieces after resolve.go:
Task: "Credential chain in pkg/imageverification/registry/credentials.go"
Task: "Signature and attestation retrieval in pkg/imageverification/registry/referrers.go"
Task: "Keyless bundle verification in pkg/imageverification/sigstore/keyless.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (T001 spec changes, T002–T003 dependencies approved)
2. Complete Phase 2 (T004–T019)
3. Complete Phase 3 (T020–T032)
4. **STOP and VALIDATE**: run US1 Independent Test and FR-019 check
5. Review before starting US2

### Incremental Delivery

1. Setup + Foundational → gate-off plumbing
2. US1 → cluster-wide enforcement (MVP)
3. US2 → warn and audit staging
4. US3 and US6 → namespace trust and failure handling (P2)
5. US4 and US5 → keyless identity patterns and attestations (P2)
6. US7 and Polish → decision records, metrics, e2e, PR

---

## Notes

- Dependency approval (T002, T003) is a hard gate; the fallback changes scope and needs a spec change.
- Generated files: change `staging/` types and run `make update`. Never hand-edit.
- Spec changes (T001) must land before Phase 2 so the FR-009 exception and the Namespaced-only selector are in the spec under review.
- Decisions made while generating these tasks, without a human to answer:
  - Test tasks are included. plan.md names test layers and each story has an Independent Test, so tests are treated as requested. Test tasks precede implementation in every story.
  - Files not named in plan.md are added: `plugin/pkg/admission/imageverification/trust.go` (T042), `plugin/pkg/admission/imageverification/status.go` (T043), `pkg/imageverification/sigstore/identity.go` (T047), `pkg/imageverification/sigstore/attestation.go` (T054). Each is a reviewable choice.
  - Binding status (FR-033) is written by an informer-driven loop in `status.go`. plan.md assigns no owner for status, so this is a choice to confirm at review.
  - The `Enforce` behavior for `pods/ephemeralcontainers` (T032) follows research D4: enforced, but no persisted annotation.
- Commit after each task or logical group, following AGENTS.md commit rules.

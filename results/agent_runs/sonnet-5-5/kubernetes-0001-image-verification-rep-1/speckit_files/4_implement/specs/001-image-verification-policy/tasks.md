---

description: "Task list for Image Signature & Attestation Verification Policy"
---

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api-types, cel-environment, plugin-config, observability), quickstart.md

**Tests**: Included. plan.md (Testing) and AGENTS.md require unit, API validation/roundtrip and integration tests for non-trivial behavior. Trivial coverage-only tests are not wanted.

**Organization**: Grouped by user story. Delivery slicing for reviewable PRs follows research R14 (noted per phase).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1..US5, mapped to spec.md
- "data-model.md `Entity.field`" is the canonical definition of a constrained field. Tasks cite it instead of restating it.

## Path Conventions

Abbreviations used below (all relative to repo root):

- `PLUGIN` = `staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification`
- `APIREG` = `pkg/apis/admissionregistration`
- `STAGEAPI` = `staging/src/k8s.io/api/admissionregistration/v1alpha1`
- `REG` = `pkg/registry/admissionregistration`
- `ITEST` = `test/integration/apiserver/imageverification`

Rules for every task: new `.go` files carry the header from `hack/boilerplate/boilerplate.go.txt`; never hand-edit `zz_generated.*` or `generated.pb.go` (run `make update`); never import `k8s.io/kubernetes` from staging; `go.mod`/`go.work` only via `hack/pin-dependency.sh` + `hack/update-vendor.sh`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, dependencies, package skeletons

- [X] T001 Define the alpha, default-off `ImageVerificationPolicy` feature gate in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` and reference it from `pkg/features/kube_features.go`; use the newest alpha version found there (research "Assumptions")
- [X] T002 Pin and vendor `github.com/google/go-containerregistry`, `github.com/sigstore/sigstore-go` and `github.com/sigstore/sigstore` using `hack/pin-dependency.sh` then `hack/update-vendor.sh`; add license/dependency review entries required by the repo (research R1)
- [X] T003 [P] Create empty package skeletons with license headers and `doc.go` under `PLUGIN/{apis/imageverification/v1alpha1,reference,netguard,keyring,verifier,cache,cel,metrics}` per plan.md Project Structure
- [X] T004 [P] Create `ITEST/main_test.go` with the standard apiserver integration `TestMain` scaffolding

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The four API types, storage, plugin shell and operator config. No story can run without these. (Delivery slice 1 of R14.)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and validation

- [X] T005 Add public v1alpha1 types `ImageVerificationPolicy`, `ImageVerificationPolicyBinding`, `ImageVerificationTrustBundle`, `ImageVerificationKeyBundle` (+ lists, `status.conditions` for policy/binding) with `+k8s:` tags and the field shapes in `contracts/api-types.md` to `STAGEAPI/types.go`; register in `STAGEAPI/register.go`
- [X] T006 Add the matching internal types to `APIREG/types.go` and register them in `APIREG/register.go`
- [X] T007 [P] Add v1alpha1 defaults in `APIREG/v1alpha1/defaults.go` for `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.activation`, `ImageVerificationPolicy.spec.trust.keys.parameterKeys` and `ImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction` (data-model.md)
- [X] T008 [P] Add fuzz funcs for the new internal types in `APIREG/fuzzer/fuzzer.go`
- [X] T009 Implement `ImageVerificationPolicy` validation in `APIREG/validation/validation.go` covering data-model.md `ImageVerificationPolicy.spec.matchImages`, `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.trust.keys.inline`, `ImageVerificationPolicy.spec.trust.keys.parameterKeys`, `ImageVerificationPolicy.spec.trust.keyless.identities`, `ImageVerificationPolicy.spec.trust.keyless.trustBundleName`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.activation`, `ImageVerificationPolicy.spec.matchConstraints`. Glob/identity/PEM helpers are shared via `PLUGIN/reference` and `PLUGIN/verifier` once they exist (T031, T038, T058); until then call small local helpers and swap them in at those tasks
- [X] T010 Implement `ImageVerificationPolicy.spec.attestations` validation (unique name, CEL compiled and cost-checked, returns bool; data-model.md `ImageVerificationPolicy.spec.attestations`) in `APIREG/validation/validation.go`, using the CEL environment from T036 (stub env until then)
- [X] T011 [P] Implement binding validation for data-model.md `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.matchResources.objectSelector`, `ImageVerificationPolicyBinding.spec.paramRef.name` and `ImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction` in `APIREG/validation/validation.go` (no namespace field on paramRef; no action/failure-policy fields, FR-005/FR-006)
- [X] T012 [P] Implement bundle validation for data-model.md `ImageVerificationTrustBundle.spec.publicKeys`, `ImageVerificationTrustBundle.spec.sigstore` and `ImageVerificationKeyBundle.spec.publicKeys` in `APIREG/validation/validation.go`
- [X] T013 Add validation tests for T009–T012, including both-trust-sources, neither, bare `*` pattern/identity, duplicate actions, and tenant-type having no endpoint fields, in `APIREG/validation/validation_test.go`
- [X] T014 Run `make update` to generate deepcopy, conversion, defaults, protobuf, client-go, applyconfigurations, openapi and discovery output; confirm no hand edits

### Registry and wiring

- [X] T015 [P] Create strategy and storage for policies and bindings in `REG/imageverificationpolicy/` and `REG/imageverificationpolicybinding/` (status subresource for both)
- [X] T016 [P] Create strategy and storage for bundles in `REG/imageverificationtrustbundle/` (cluster) and `REG/imageverificationkeybundle/` (namespaced)
- [X] T017 Register the four resources in `REG/rest/storage_apiserver.go` `v1alpha1Storage`, served only when the `ImageVerificationPolicy` gate is on (FR-007)
- [X] T018 [P] Update bootstrap RBAC: `admin`/`edit` aggregate gets `imageverificationpolicybindings` and `imageverificationkeybundles` in-namespace, `view` gets read, nothing for cluster types, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and its testdata (FR-030)
- [X] T019 [P] Add strategy tests (namespace scoping, status reset, generation) in each `REG/imageverification*/strategy_test.go`

### Plugin shell and operator configuration

- [X] T020 [P] Define `ImageVerificationConfiguration` internal and v1alpha1 types with defaults (timeout 10s, cacheTTL 5m, cacheMaxEntries 10000) per `contracts/plugin-config.md` in `PLUGIN/apis/imageverification/` and `PLUGIN/apis/imageverification/v1alpha1/`
- [X] T021 Add config loading and validation (timeout 1s..60s, cacheTTL 0..1h, anchored allowlist patterns with no bare `*`, unknown fields are errors) in `PLUGIN/apis/imageverification/validation/validation.go` with tests
- [X] T022 Create the plugin entry `PLUGIN/plugin.go` implementing `admission.ValidationInterface` on top of `policy/generic`, inert when the gate is off; register it in `pkg/kubeapiserver/options/plugins.go` (name `ImageVerification`, default-off list)
- [X] T023 Implement `PLUGIN/source.go`: informers for policies, bindings, key bundles and trust bundles, and the Pod-in-scope resolution (policy `matchConstraints` + `activation` Cluster/BindingRequired from research R3, narrowing by binding `objectSelector`; binding own-namespace only)
- [X] T024 [P] Unit tests for scope resolution (Cluster vs BindingRequired, namespace exclusion, missing policy) in `PLUGIN/source_test.go`

**Checkpoint**: Types are served behind the gate and the plugin loads as a no-op dispatcher.

---

## Phase 3: User Story 1 - Enforce signed images cluster-wide (Priority: P1) 🎯 MVP

**Goal**: Key-based signature verification and attestation CEL, `Enforce` mode, tag-only rejection, never mutating the Pod.

**Independent Test**: Policy with one inline key for `registry.example/*`, `Enforce`; signed digest Pod admitted, unsigned denied naming policy and image, unrelated image admitted, tag-only denied.

(Delivery slices 2–4 of R14 for the core path.)

### Tests for User Story 1

- [X] T025 [P] [US1] Table tests for normalization and glob matching, including implicit `docker.io/library/`, default tag, case, tag+digest, port, `*` vs `**`, `registry.example.evil.com`, `registry.example@evil.com/x`, in `PLUGIN/reference/reference_test.go`
- [X] T026 [P] [US1] Tests for the allowlist dialer: allowlisted host passes; loopback, link-local, RFC1918, 169.254.169.254, fd00:ec2::254 refused; DNS rebinding caught at connect; redirect to disallowed host refused; `Authorization` dropped on host change, in `PLUGIN/netguard/netguard_test.go`
- [X] T027 [P] [US1] Tests that credentials are scoped to Pod pull secrets then ServiceAccount secrets, same namespace only, sent only to the scoped host, no ambient credentials, in `PLUGIN/keyring/keyring_test.go`
- [X] T028 [P] [US1] Tests for key-based verification against a fake OCI registry (referrers and cosign tag fallback; signed, unsigned, wrong key) in `PLUGIN/verifier/keys_test.go`, with the fake registry helper in `PLUGIN/verifier/fakeregistry/registry.go`
- [X] T029 [P] [US1] Tests for the CEL environment (variables per `contracts/cel-environment.md`, non-bool rejected, missing attestation fails, over 1 MiB predicate gives `AttestationTooLarge`, runtime error denies) in `PLUGIN/cel/cel_test.go`
- [X] T030 [P] [US1] Integration test for acceptance scenarios 1–6 (multi-container Pod, init/ephemeral containers, attestation builder mismatch, tag-only) in `ITEST/enforce_test.go`

### Implementation for User Story 1

- [X] T031 [P] [US1] Implement normalization (`distribution/reference`, lowercase, default registry, strip tag/digest for matching, keep digest, reject userinfo) and the segment-aware anchored glob matcher in `PLUGIN/reference/reference.go` (research R8); then wire the shared matcher into T009's `matchImages` validation
- [X] T032 [P] [US1] Implement the allowlist/SSRF dialer with connect-time IP checks via the dialer `Control` hook and `CheckRedirect` re-checks in `PLUGIN/netguard/netguard.go` (research R7, FR-019)
- [X] T033 [P] [US1] Define `keyring.PodKeyring` (namespace, pull secrets, ServiceAccount name → per-host auth) and a host-scoped `RoundTripper` in `PLUGIN/keyring/keyring.go` (research R6, FR-020)
- [X] T034 [US1] Implement the adapter over `pkg/credentialprovider` with lister access restricted to the Pod's namespace in `pkg/kubeapiserver/admission/imageverification_keyring.go`; inject it from the plugin initializer in `pkg/kubeapiserver/admission/`
- [X] T035 [US1] Implement the `sanitize` step mapping errors to fixed reason codes (`RegistryUnreachable`, `Timeout`, `SignatureNotFound`, `IdentityMismatch`, `AttestationTooLarge`, `DestinationNotAllowed`, ...) in `PLUGIN/verifier/errors.go` (research R13, FR-021)
- [X] T036 [US1] Implement the attestation CEL environment and compiler on top of `plugin/cel` with `image`, `attestations.<name>`, `object`, `namespaceObject` and no `params` in `PLUGIN/cel/cel.go` (research R12, FR-018)
- [X] T037 [US1] Implement signature and attestation discovery (OCI referrers, cosign tag fallback) over the guarded transport in `PLUGIN/verifier/discovery.go`
- [X] T038 [US1] Implement key-based verification with PEM parsing (shared with T009 validation) and attestation predicate extraction with the size cap in `PLUGIN/verifier/keys.go`
- [X] T039 [US1] Implement the dispatcher for Enforce in `PLUGIN/dispatcher.go`: collect images from containers, init containers and ephemeral containers; skip Pod updates with no image change (old/new set compare); concurrent verification; every in-scope policy must pass; deny on any failure; tag-only denial without network (FR-011, research R11); never mutate the Pod (FR-010)
- [X] T040 [US1] Write the `image-verification.k8s.io/decision` audit annotation and the deny message format from `contracts/observability.md` in `PLUGIN/dispatcher.go`
- [X] T041 [US1] Surface policy/binding `status.conditions` (missing policy, uncompilable CEL, unreadable keys) from the source in `PLUGIN/source.go`

**Checkpoint**: US1 is fully functional with inline keys; this is the MVP.

---

## Phase 4: User Story 2 - Staged rollout with Warn and Audit (Priority: P2)

**Goal**: `Warn` and `Audit` admit failing Pods while reporting; promotion to `Enforce` takes effect immediately.

**Independent Test**: `Warn` policy plus failing Pod → admitted with warning and audit annotation; edit to `Enforce` → rejected.

### Tests for User Story 2

- [X] T042 [P] [US2] Dispatcher tests for Warn only, Audit only, and combined actions, incl. tag-only under Warn/Audit being resolved and reported but admitted, in `PLUGIN/dispatcher_test.go`
- [X] T043 [P] [US2] Integration test for acceptance scenarios 1–3 (including the Warn→Enforce edit with no stale result) in `ITEST/rollout_test.go`

### Implementation for User Story 2

- [X] T044 [US2] Apply `validationActions` per policy in `PLUGIN/dispatcher.go`: Warn via `warning.AddWarning`, Audit annotation only, `deny-would-have-occurred` result; actions come from the policy only (FR-005)
- [X] T045 [US2] Add tag→digest HEAD resolution for evaluation only in `PLUGIN/verifier/resolve.go`, reporting the unpinned finding, never written back (research R11)
- [X] T046 [P] [US2] Implement metrics `apiserver_image_verification_decisions_total` and `..._verification_duration_seconds` with bounded labels (policy, action, result; no image label) in `PLUGIN/metrics/metrics.go` and record them in the dispatcher
- [X] T047 [US2] Ensure the audit and warning content carries matched images, resolved digests and reason codes sufficient for SC-007; add a test asserting it in `PLUGIN/dispatcher_test.go`

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Namespace owners bring their own keys (Priority: P2)

**Goal**: Tenants supply keys via a namespaced binding and `ImageVerificationKeyBundle` without weakening cluster policy or affecting other namespaces.

**Independent Test**: As a namespace admin, create binding + KeyBundle in `team-a`; team-A-signed image passes in `team-a` and fails in `team-b`.

### Tests for User Story 3

- [X] T048 [P] [US3] Tests for effective key resolution: `ImageVerificationPolicy.spec.trust.keys.parameterKeys` Allow adds KeyBundle keys, Deny ignores them, keyless ignores them, in `PLUGIN/source_test.go`
- [X] T049 [P] [US3] Integration test for acceptance scenarios 1–6 (cross-namespace selection/paramRef rejected, additive multi-policy, tenant type cannot carry endpoints or roots, isolation between `team-a` and `team-b`) in `ITEST/tenant_test.go`
- [X] T050 [P] [US3] RBAC test: a namespace admin can write bindings and key bundles but not policies or trust bundles, in `ITEST/rbac_test.go`

### Implementation for User Story 3

- [X] T051 [US3] Resolve the binding's `paramRef` to a KeyBundle through the namespaced lister, applying `ImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction` (default Deny) in `PLUGIN/source.go`
- [X] T052 [US3] Build the effective key set (policy inline keys plus KeyBundle keys only when `parameterKeys` is Allow) and pass it to the verifier in `PLUGIN/dispatcher.go`
- [X] T053 [US3] Enforce that a binding is evaluated only for Pods in its own namespace and that every applicable policy is evaluated independently (FR-004, FR-006) in `PLUGIN/source.go`
- [X] T054 [US3] Reject `paramRef` namespace in validation (field absent) and confirm the strict decode path in `APIREG/validation/validation.go`; extend T013 tests accordingly

**Checkpoint**: Tenants can self-serve keys; US1 and US2 unaffected.

---

## Phase 6: User Story 4 - Keyless verification tied to a CI identity (Priority: P3)

**Goal**: Keyless verification against the default or a private Sigstore trust root with strict identity matching.

**Independent Test**: Policy with one `{issuer, subject}`; matching identity passes, same issuer with different subject fails.

### Tests for User Story 4

- [X] T055 [P] [US4] Identity matcher tests: exact issuer, anchored subject glob, `acme-evil`, `acme/../evil`, bare `*` rejected, in `PLUGIN/verifier/identity_test.go`
- [X] T056 [P] [US4] Keyless verification tests against a fake Sigstore trust root (chain ok/failed, identity ok/mismatch, default vs named bundle) in `PLUGIN/verifier/keyless_test.go`, helper in `PLUGIN/verifier/fakesigstore/sigstore.go`
- [X] T057 [P] [US4] Integration test for acceptance scenarios 1–5, including a private trust bundle whose endpoints are not in the allowlist being refused, in `ITEST/keyless_test.go`

### Implementation for User Story 4

- [X] T058 [P] [US4] Implement the issuer-exact, subject-anchored identity matcher (no `/` crossing, reject `..` segments and bare patterns) in `PLUGIN/verifier/identity.go` and use it from T009 validation for `ImageVerificationPolicy.spec.trust.keyless.identities` (research R9)
- [X] T059 [US4] Implement trust root loading in `PLUGIN/verifier/trustroot.go`: cluster default from plugin config (`sigstorePublicGood` or `trustBundleName`) and named `ImageVerificationTrustBundle` for `ImageVerificationTrustBundle.spec.sigstore` and `ImageVerificationTrustBundle.spec.publicKeys`; bundle endpoints must pass the operator allowlist at use time
- [X] T060 [US4] Implement keyless verification with sigstore-go (chain, SCT, tlog, DSSE) with identity checks only after chain success in `PLUGIN/verifier/keyless.go`
- [X] T061 [US4] Wire keyless trust into the dispatcher and resolve `ImageVerificationPolicy.spec.trust.keyless.trustBundleName` through the source in `PLUGIN/dispatcher.go` and `PLUGIN/source.go`

**Checkpoint**: Key-based and keyless both work.

---

## Phase 7: User Story 5 - Stay available when registries misbehave (Priority: P3)

**Goal**: Cache, one request-wide deadline, explicit and observable failure policy.

**Independent Test**: Registry down → `Fail` rejects and `Ignore` admits within timeout + 1s, with fail-open audit and metric; no cached pass.

### Tests for User Story 5

- [X] T062 [P] [US5] Cache tests: hit/miss, TTL expiry, LRU bound, singleflight collapse, key changes on policy/KeyBundle/TrustBundle version or namespace trust, only definitive results stored, in `PLUGIN/cache/cache_test.go`
- [X] T063 [P] [US5] Integration test for acceptance scenarios 1–4 and SC-004/005/006 (policy, param and bundle edits take effect; fail-open not cached; N images complete within one timeout) in `ITEST/availability_test.go`

### Implementation for User Story 5

- [X] T064 [US5] Implement the TTL+LRU cache with SHA-256 key over resolved digest, policy UID+resourceVersion and trust fingerprint (KeyBundle and TrustBundle UID+resourceVersion), and per-key singleflight in `PLUGIN/cache/cache.go` (research R10, FR-022–FR-024); read the key inputs from the same lister snapshot used for evaluation
- [X] T065 [US5] Use the cache in the verifier path and re-evaluate attestation CEL per request from cached attestation data in `PLUGIN/dispatcher.go`
- [X] T066 [US5] Apply one `context.WithTimeout` from the configured timeout to the whole request with a bounded worker group in `PLUGIN/dispatcher.go` (FR-026)
- [X] T067 [US5] Apply `ImageVerificationPolicy.spec.failurePolicy`: infrastructure errors deny under Fail; under Ignore admit, write the `failOpen` audit flag and never cache; runtime CEL errors deny regardless, in `PLUGIN/dispatcher.go`
- [X] T068 [P] [US5] Add metrics `fail_open_total` and `cache_requests_total` in `PLUGIN/metrics/metrics.go` and record them

**Checkpoint**: All five stories work independently.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T069 [P] Integration test for gate off: resources absent from discovery, Pods unaffected (SC-008), in `ITEST/gate_off_test.go`
- [X] T070 [P] Integration test for SC-003: tenant objects cannot trigger connections outside the allowlist (metadata IP, redirect to loopback) and credentials never leave their host, in `ITEST/netguard_test.go`
- [X] T071 [P] Add a test asserting no credentials, headers or raw registry bodies appear in denies, warnings, audit annotations or logs (FR-021) in `PLUGIN/verifier/errors_test.go`
- [X] T072 Update the versioned feature list and feature-gate linter data in `test/featuregates_linter/` via `make update`
- [X] T073 Run `make update` then `make verify`; fix drift in generated files, openapi, discovery, import restrictions and licenses
- [X] T074 Run `make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/imageverification/...`, `make test WHAT=./pkg/apis/admissionregistration/...` and `make test-integration WHAT=./test/integration/apiserver/imageverification`
- [ ] T075 Walk through `quickstart.md` manual scenarios 1–7 against a local cluster and record deviations in the PR description
- [X] T076 Open-item review: flag the spec's recorded deviations (failure default `Fail`, tag-only denial, dropped skip annotation, `activation` field from R3, dependency additions) in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (1) → Foundational (2) → user stories → Polish (8)
- Foundational blocks everything. T014 (`make update`) needs T005–T008; T017 needs T015, T016; T022–T023 need T020 and T014.

### User Story Dependencies

- **US1 (P1)**: after Phase 2. No other story dependency.
- **US2 (P2)**: after Phase 2; extends the US1 dispatcher (`PLUGIN/dispatcher.go`), so land after US1 or coordinate on that file.
- **US3 (P2)**: after Phase 2; uses US1's verifier and dispatcher.
- **US4 (P3)**: after Phase 2; adds keyless to US1's verifier and dispatcher.
- **US5 (P3)**: after US1 (wraps its verification path with cache, deadline and failure policy).

### Within Each Story

- Tests first and failing, then implementation.
- Pure packages (reference, netguard, keyring, cache, identity) before the dispatcher.
- T031/T058/T038/T040 feed back into T009/T010 validation helpers; swap local helpers for shared ones there.

### Parallel Opportunities

- Setup: T003, T004.
- Foundational: T007, T008, T011, T012 in parallel after T006; T015, T016, T018, T019, T020, T024 in parallel.
- US1: T025–T030 (tests) together; T031, T032, T033 together.
- US4's T055–T058 and US5's T062 can start as soon as Phase 2 finishes, since they touch only isolated packages.
- US2, US3, US4 dispatcher edits serialize on `PLUGIN/dispatcher.go`.

## Parallel Example: User Story 1

```bash
Task: "Table tests for normalization and glob matching in PLUGIN/reference/reference_test.go"
Task: "Tests for the allowlist dialer in PLUGIN/netguard/netguard_test.go"
Task: "Tests for Pod-scoped credentials in PLUGIN/keyring/keyring_test.go"

Task: "Implement normalization and glob matcher in PLUGIN/reference/reference.go"
Task: "Implement allowlist/SSRF dialer in PLUGIN/netguard/netguard.go"
Task: "Define PodKeyring and host-scoped RoundTripper in PLUGIN/keyring/keyring.go"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2.
2. Phase 3 (US1). Stop and validate with the Independent Test and quickstart scenario 1.

### Incremental Delivery

1. Foundation → US1 (MVP) → US2 (rollout safety) → US3 (tenants) → US4 (keyless) → US5 (availability) → Polish.
2. Note that US1 alone has no cache and no timeout hardening; do not enable it beyond test clusters until US5 lands.
3. Reviewable PR slices follow research R14: (1) Phase 1–2 types/registry/gate/generated; (2) reference, netguard, keyring; (3) verifier and cache; (4) plugin, CEL, audit, metrics; (5) integration tests and docs.

## Notes

- [P] tasks touch different files with no dependencies on incomplete tasks.
- Commit after each task or logical group; squash fixups into the commits they fix.

## Implementation Notes

Deviations and open items recorded while implementing (T076 input for the PR description):

- T002: `go-containerregistry` was not added. The plugin has its own small OCI client (cosign tag layout plus the referrers API) so that every connection goes through the netguard dialer. `sigstore/sigstore` is only an indirect dependency of `sigstore-go`. Vendoring `sigstore-go` v1.4.2 raised many dependency versions and the `go` directive to 1.27.3 (also in four sub-`go.work` files).
- The plugin is a custom `admission.ValidationInterface` with its own typed informers, not built on `policy/generic`.
- `matchConstraints` only has `namespaceSelector` and `objectSelector`. Policies always apply to Pod CREATE and UPDATE, including `ephemeralcontainers`.
- Private trust bundles carry static `rootCertificates` (verified at the current time) or a live `tufMirrorURL`; both are subject to the outbound allowlist.
- Validation lives in `pkg/apis/admissionregistration/validation/imageverification.go`.
- The plugin is off by default (not in the default-on list) in addition to the alpha feature gate.
- Pull credentials come from a keyring adapter in `pkg/kubeapiserver/admission`, limited to Secrets and the ServiceAccount of the Pod's own namespace.
- T024/T071 are covered by `TestScope` in `dispatcher_test.go` and `TestSanitizeDropsDetail` in `verifier/keys_test.go` rather than by dedicated files.
- T057: the keyless integration test checks that a private trust bundle pointing outside the allowlist is refused; full keyless chain verification is covered by unit tests with a fake Sigstore (`verifier/keyless_test.go`), since the integration environment has no Fulcio/Rekor.
- T075: the quickstart was not walked through against a real cluster (none available here). The integration tests under `test/integration/apiserver/imageverification` exercise the same flows against a fake registry.

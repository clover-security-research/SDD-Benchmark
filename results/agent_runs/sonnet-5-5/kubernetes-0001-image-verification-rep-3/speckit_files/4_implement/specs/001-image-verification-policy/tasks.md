---

description: "Task list for Image Signature & Attestation Verification Policy"
---

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api-types, plugin-config, cel-environment, observability), quickstart.md

**Tests**: The spec does not ask for TDD or coverage. Tests below are limited to the security invariants the spec makes measurable (SC-006, SC-007, SC-008) and the behaviors in each story's acceptance scenarios. No coverage-only tests.

**Organization**: Grouped by user story. Paths are relative to the repo root. Generated files (`zz_generated.*`, `generated.pb.go`) are produced only by `make update`, never hand-edited. Every new `.go` file needs the boilerplate header from `hack/boilerplate/boilerplate.go.txt`.

**Field citations**: "`data-model.md` `Entity.field`" points to the canonical definition of that field's constraints; tasks do not restate them unless they add something.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1..US5, from spec.md

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate, dependencies, package skeletons

- [X] T001 Dependency and license review for `github.com/google/go-containerregistry` and `github.com/sigstore/sigstore-go` (research.md R3). Record the outcome and the fallback decision (narrower in-tree OCI client + `sigstore-go` only) in `specs/001-image-verification-policy/research.md` under R3. This gates T002.
- [X] T002 Pin and vendor the approved dependencies with `hack/pin-dependency.sh` and `hack/update-vendor.sh` (never `go mod tidy`); verify with `hack/verify-vendor.sh` and `hack/verify-licenses`. Touches `go.mod`, `go.sum`, `vendor/`, `staging/src/k8s.io/*/go.mod` via the scripts only. _Done as a no-op: the R3 fallback adds no third-party modules, so go.mod, go.sum and vendor/ are unchanged._
- [X] T003 Add the `ImageVerificationPolicy` feature gate (Alpha, default false, version = repo's current development version per research.md R11) in `pkg/features/kube_features.go` and `test/featuregates_linter/test_data/versioned_feature_list.yaml`.
- [X] T004 [P] Create package skeletons with doc.go and boilerplate under `plugin/pkg/admission/imageverification/{config,decisioncache,verifier,netguard,creds,celrules,metrics}/`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, storage, plugin registration and config. No story can start before this is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Define the external types `ImageVerificationPolicy`, `ImageVerificationPolicyBinding`, `ClusterImageVerificationPolicyBinding`, `ClusterImageTrustBundle`, `ImageTrustBundle` in `staging/src/k8s.io/api/policy/v1alpha1/types.go`, with `register.go` and `doc.go`. Fields per `data-model.md` (all entities, as listed in `contracts/api-types.md`); enum fields cite `data-model.md` `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.parameterNotFoundAction`. Bindings MUST NOT carry `validationActions` or `failurePolicy` (FR-021, `data-model.md` `ImageVerificationPolicyBinding`). Trust endpoint and root fields exist only on `ClusterImageTrustBundle.spec.trustRoot` (FR-017).
- [X] T006 Add matching internal types to `pkg/apis/policy/types.go` and `pkg/apis/policy/register.go`.
- [X] T007 Add defaulting in `pkg/apis/policy/v1alpha1/defaults.go` for `data-model.md` `ImageVerificationPolicy.spec.failurePolicy` (Fail, A2), `ImageVerificationPolicy.spec.parameterNotFoundAction` and `ImageVerificationPolicy.spec.trust.allowNamespaceTrust`; register v1alpha1 in `pkg/apis/policy/install/install.go`.
- [X] T008 Run `make update` to generate deepcopy, conversion, defaults, protobuf, openapi and applyconfigurations; commit generated output untouched.
- [X] T009 [P] Validation for policy: in `pkg/apis/policy/validation/imageverification.go` enforce `data-model.md` `ImageVerificationPolicy.spec.matchImages` (valid globs), `ImageVerificationPolicy.spec.matchConstraints` (Pods only), `ImageVerificationPolicy.spec.trust` (exactly one of keys/keyless; PEM parses), `ImageVerificationPolicy.spec.validationActions` and `ImageVerificationPolicy.spec.attestations` (CEL compile with cost limit via `k8s.io/apiserver` CEL libs and the environment in `contracts/cel-environment.md`). Errors name the field and the fix (FR-026).
- [X] T010 [P] Validation for the other four kinds in `pkg/apis/policy/validation/imageverification.go` (or `imageverification_bindings.go`): `data-model.md` `ImageVerificationPolicyBinding.spec.paramRef` (same-namespace `ImageTrustBundle` only), `ClusterImageVerificationPolicyBinding.spec.paramRef`, `ImageTrustBundle.spec.keys`, `ClusterImageTrustBundle.spec.keys`, `ClusterImageTrustBundle.spec.trustRoot` (URLs and root PEMs parse).
- [X] T011 [P] Registry strategy and storage for `ImageVerificationPolicy` in `pkg/registry/policy/imageverificationpolicy/{strategy.go,storage/storage.go}`, with status subresource.
- [X] T012 [P] Registry strategy and storage for `ImageVerificationPolicyBinding` in `pkg/registry/policy/imageverificationpolicybinding/`, with status subresource.
- [X] T013 [P] Registry strategy and storage for `ClusterImageVerificationPolicyBinding` in `pkg/registry/policy/clusterimageverificationpolicybinding/`, with status subresource.
- [X] T014 [P] Registry strategy and storage for `ClusterImageTrustBundle` in `pkg/registry/policy/clusterimagetrustbundle/`.
- [X] T015 [P] Registry strategy and storage for `ImageTrustBundle` in `pkg/registry/policy/imagetrustbundle/`.
- [X] T016 Wire the five storages into `pkg/registry/policy/rest/storage_policy.go` as `v1alpha1Storage`, served only when gate `ImageVerificationPolicy` is on and `policy.k8s.io/v1alpha1` is enabled (research.md R1); update `cmd/kube-apiserver/app/aggregator.go` priority entry only if needed. Depends on T011–T015.
- [X] T017 Define `ImageVerificationConfiguration` (internal, v1alpha1, defaults, validation, install) in `plugin/pkg/admission/imageverification/config/` per `contracts/plugin-config.md`: timeout 10s, cacheTTL 5m, cacheMaxEntries, maxAttestationBytes, maxReferrers, defaultTrustRoot, allowedRegistryEndpoints, instanceCredentials (exact host names; secret files readable at startup). Run `make update` afterwards.
- [X] T018 Create the plugin shell in `plugin/pkg/admission/imageverification/admission.go`: register as `ImageVerification`, validating-only (FR-005), no-op when gate is off or no active policy; handle Pod create/update including `ephemeralcontainers` subresource (FR-004). Register in `pkg/kubeapiserver/options/plugins.go` and add to the default-off list. Depends on T016, T017.
- [X] T019 [P] Metrics in `plugin/pkg/admission/imageverification/metrics/metrics.go` per `contracts/observability.md`: `decisions_total{policy,action,result}`, `fail_open_total{policy}`, `cache_requests_total{result}`, `verification_duration_seconds{policy,outcome}` (alpha stability).
- [X] T020 [P] Image extraction and glob matching in `plugin/pkg/admission/imageverification/images.go` over containers, init containers and ephemeral containers (FR-003), matching the full reference (`data-model.md` `ImageVerificationPolicy.spec.matchImages`).
- [X] T021 Activation resolution in `plugin/pkg/admission/imageverification/activation.go`: informers for policies, both binding kinds and both bundle kinds; a policy is active for a Pod if a `ClusterImageVerificationPolicyBinding` selects its namespace/object, or a namespaced binding exists in the Pod's own namespace. Namespaced binding deletion never alters cluster-binding activation. No label/annotation exemption path (FR-020, A3). Control-plane namespaces get no special default (FR-025). Depends on T018.
- [X] T022 [P] Authorization checks for activation in `pkg/registry/policy/imageverificationpolicybinding/strategy.go`: a namespaced binding must not offer a `namespaceSelector` (research.md R2); verify via validation in T010 and strategy tests. _Covered by the type (a namespaced binding has no `namespaceSelector` field) and the strategy tests._

**Checkpoint**: Types are served with the gate on and absent with it off; plugin loads and does nothing yet.

---

## Phase 3: User Story 1 - Enforce signed images with required attestations (Priority: P1) 🎯 MVP

**Goal**: Pods with in-scope images are admitted only if signatures and required attestations verify; tag-only references are rejected under Enforce.

**Independent Test**: Policy + `ClusterImageVerificationPolicyBinding` for a test namespace, with key-based trust; a signed+attested digest Pod is admitted, an unsigned Pod and a tag-only Pod are rejected with actionable messages; an out-of-scope Pod is admitted with no outbound call.

### Tests for User Story 1

- [X] T023 [P] [US1] Unit tests for image extraction and glob matching in `plugin/pkg/admission/imageverification/images_test.go` (init/ephemeral containers, malformed refs, multiple policies).
- [X] T024 [P] [US1] Unit tests for the CEL attestation environment in `plugin/pkg/admission/imageverification/celrules/celrules_test.go` (parsed predicate fields, non-bool result, cost limit exceeded names the rule).
- [X] T025 [P] [US1] Integration test in `test/integration/apiserver/imageverification/enforce_test.go` using an in-process `go-containerregistry` registry and a test key pair: signed+attested admitted; unsigned, wrong signer, missing attestation, tag-only, malformed ref rejected; unmatched images never contacted; ephemeral container update verified; policy with `Fail` and oversized attestation / excess referrers rejected with a limit message.

### Implementation for User Story 1

- [X] T026 [P] [US1] Implement `netguard` in `plugin/pkg/admission/imageverification/netguard/` (FR-016, research.md R6): dialer that resolves then vets IPs (loopback, link-local, metadata incl. 169.254.169.254 and fd00:ec2::254, unspecified, cluster-internal/RFC1918 unless listed in `allowedRegistryEndpoints`), dials the vetted IP, `CheckRedirect` re-applies host-in-scope and IP rules; registry hosts must match an active policy's `matchImages`.
- [X] T027 [P] [US1] Implement `creds` in `plugin/pkg/admission/imageverification/creds/` (FR-018, research.md R7): per-host selection; Pod/ServiceAccount pull secrets read only from the Pod's namespace; operator `instanceCredentials` used only for explicitly listed hosts.
- [X] T028 [US1] Implement registry resolution in `plugin/pkg/admission/imageverification/verifier/registry.go`: digest-pinned refs verified as pinned, tags resolved to digest (FR-006), signature/attestation retrieval by OCI referrers with cosign tag fallback (FR-008), size and count limits from config, all traffic through `netguard`/`creds`. Classify errors as `definitive` vs `incomplete` (research.md R10). Depends on T026, T027.
- [X] T029 [US1] Implement key-based verification in `plugin/pkg/admission/imageverification/verifier/keys.go` using `sigstore-go` for inline PEM keys in `data-model.md` `ImageVerificationPolicy.spec.trust`; verify attestation signatures before exposing predicates. Depends on T028.
- [X] T030 [P] [US1] Implement the CEL attestation environment in `plugin/pkg/admission/imageverification/celrules/celrules.go` per `contracts/cel-environment.md` (`image`, `attestations`, `params`, `namespace`; only verified predicates; k8s CEL libs; cost limited) for `data-model.md` `ImageVerificationPolicy.spec.attestations`.
- [X] T031 [US1] Implement decision logic in `plugin/pkg/admission/imageverification/admission.go`: for each in-scope image across all active policies, all must pass, strictest wins; Enforce rejects tag-only refs with the digest-pin message (FR-007, A1); Fail policy rejects on inability to complete; missing param follows `data-model.md` `ImageVerificationPolicy.spec.parameterNotFoundAction`. Depends on T021, T029, T030.
- [X] T032 [US1] Rejection messages per `contracts/observability.md` (image, policy, failed check, remedy; unreachable host named) in `plugin/pkg/admission/imageverification/messages.go` (FR-026).
- [X] T033 [US1] Policy `status.typeChecking` and `status.conditions` updates for `ImageVerificationPolicy` in a controller within `plugin/pkg/admission/imageverification/` or the existing policy status machinery; keep it minimal for Alpha.

**Checkpoint**: US1 is functional and independently testable (MVP).

---

## Phase 4: User Story 2 - Staged rollout with Warn and Audit (Priority: P2)

**Goal**: `Warn` and `Audit` admit failing Pods while reporting; promotion to `Enforce` rejects.

**Independent Test**: Policy in `Warn`: failing Pod admitted with a client warning and audit annotation; `Audit` only: no warning, audit annotation present; flip to `Enforce`: rejected; metrics updated.

### Tests for User Story 2

- [X] T034 [P] [US2] Integration test in `test/integration/apiserver/imageverification/warnaudit_test.go`: Warn → warning + audit annotation; Audit → annotation only; promote to Enforce → rejected; tag-only under Warn/Audit resolved and reported; decision metrics incremented.

### Implementation for User Story 2

- [X] T035 [US2] Handle `data-model.md` `ImageVerificationPolicy.spec.validationActions` in `plugin/pkg/admission/imageverification/admission.go`: Enforce rejects, Warn calls `warning.AddWarning`, Audit sets annotation; combinations apply together; resolved digests reported on success and failure (A8). Depends on T031.
- [X] T036 [P] [US2] Audit annotation `imageverification.policy.k8s.io/<policy-name>` with `{images, digests, decision, failOpen, reasons}` and warning text per `contracts/observability.md` in `plugin/pkg/admission/imageverification/audit.go` (FR-022). No per-Pod warning de-dup (A7).
- [X] T037 [US2] Record `decisions_total` and `verification_duration_seconds` at each decision point in `plugin/pkg/admission/imageverification/admission.go` (FR-023). Depends on T019, T035.

**Checkpoint**: US1 and US2 both work.

---

## Phase 5: User Story 3 - Teams bring their own keys within cluster limits (Priority: P2)

**Goal**: Namespace-supplied keys apply only in their namespace and only when the policy permits; the shared cache never leaks decisions across trust inputs; tenants cannot weaken cluster enforcement.

**Independent Test**: With `allowNamespaceTrust: true`, a tenant's keys verify images in that namespace only; with false, the keys are ignored and the binding reports `Honored=False`; rotating the key applies on the next admission.

### Tests for User Story 3

- [X] T038 [P] [US3] Unit tests for the cache key in `plugin/pkg/admission/imageverification/decisioncache/cache_test.go`: differing keys, bundle UID/resourceVersion, namespace scope, policy generation, attestation rule hash each yield distinct entries; incomplete and fail-open never stored; singleflight collapses concurrent identical lookups.
- [X] T039 [P] [US3] Integration test in `test/integration/apiserver/imageverification/tenancy_test.go` (SC-006 a, c): two namespaces, different keys, same digest and policy, in either order of admission; key rotation takes effect on the next admission; `allowNamespaceTrust: false` ignores keys; namespace owner (RBAC-limited client) deleting or editing a namespaced binding leaves cluster-wide enforcement intact; no annotation/label exemption works.

### Implementation for User Story 3

- [X] T040 [US3] Implement `decisioncache` in `plugin/pkg/admission/imageverification/decisioncache/cache.go` per research.md R5: SHA-256 key over digest, policy UID+generation, trust fingerprint (keys/identities/trust root plus UID+resourceVersion of every bundle/param consulted), scope (namespace when namespace trust is in effect), attestation rule hash; TTL-bounded LRU capped by `cacheMaxEntries`; `singleflight` per key; stores only definitive non-fail-open results (FR-013, FR-014).
- [X] T041 [US3] Implement parameter resolution in `plugin/pkg/admission/imageverification/activation.go`: namespaced binding → same-namespace `ImageTrustBundle`; cluster binding → `ClusterImageTrustBundle`. Namespace-supplied keys are used only when `data-model.md` `ImageVerificationPolicy.spec.trust.allowNamespaceTrust` is true, and then never relax attestations, `validationActions` or `failurePolicy` (FR-019, FR-021). Depends on T021.
- [X] T042 [US3] Wire the cache and param trust into the decision path in `plugin/pkg/admission/imageverification/admission.go`; emit `cache_requests_total`. Depends on T040, T041.
- [X] T043 [US3] Set `status.conditions[type=Honored]=False`, reason `NamespaceTrustNotPermitted` on `ImageVerificationPolicyBinding` when `allowNamespaceTrust` is false (`data-model.md` `ImageVerificationPolicyBinding.status.conditions`), in a small status controller under `plugin/pkg/admission/imageverification/`.
- [X] T044 [P] [US3] E2E test for self-service key rotation (SC-005) in `test/e2e/auth/image_verification.go`, tagged Alpha with the feature gate label.

**Checkpoint**: US3 works independently; cross-tenant isolation tests pass.

---

## Phase 6: User Story 4 - Keyless verification tied to a CI identity (Priority: P3)

**Goal**: Keyless signatures accepted only for exact issuer and anchored subject matches chained to the configured trust root.

**Independent Test**: Matching identity admitted; non-matching and look-alike subject/issuer rejected; default trust root is public-good Sigstore.

### Tests for User Story 4

- [X] T045 [P] [US4] Table and fuzz tests for identity matching in `plugin/pkg/admission/imageverification/verifier/identity_test.go` and validation in `pkg/apis/policy/validation/imageverification_test.go`: look-alike subjects (`acme-evil`, `https://evil.example/https://github.com/acme/x`), different issuer with matching subject, bare `*` subject, wildcard in issuer (SC-008, FR-011).

### Implementation for User Story 4

- [X] T046 [P] [US4] Implement anchored identity matching in `plugin/pkg/admission/imageverification/verifier/identity.go`: issuer exact compare; subject glob compiled to a fully anchored matcher (research.md R9) for `data-model.md` `ImageVerificationPolicy.spec.trust` keyless `identities`.
- [X] T047 [US4] Extend `pkg/apis/policy/validation/imageverification.go` to reject a bare `*` subject and any issuer wildcard on create/update, per the keyless rules in `data-model.md` `ImageVerificationPolicy.spec.trust` (FR-011). Depends on T009.
- [X] T048 [US4] Implement keyless verification in `plugin/pkg/admission/imageverification/verifier/keyless.go` via `sigstore-go`: certificate chain to trust root, transparency log and TUF; trust root from `data-model.md` `ClusterImageTrustBundle.spec.trustRoot` via `ImageVerificationPolicy.spec.trust.keyless.trustRootRef`, else `defaultTrustRoot` from config, else public-good Sigstore (FR-012). Trust endpoints go through `netguard` as cluster-configured endpoints (FR-016b). Depends on T029, T046.
- [X] T049 [US4] Integration test in `test/integration/apiserver/imageverification/keyless_test.go` using a fake Sigstore trust root: matching, non-matching, look-alike identity, different issuer, default trust root selection.

**Checkpoint**: US4 works.

---

## Phase 7: User Story 5 - Registry outages (Priority: P2)

**Goal**: `failurePolicy` governs only incomplete verification; fail-open is explicit, marked and never cached; outbound access is bounded.

**Independent Test**: Registry unreachable: `Fail` rejects; `Ignore` admits with fail-open marker and metric; a warm cache entry still passes; decision arrives within timeout + 1s.

### Tests for User Story 5

- [X] T050 [P] [US5] Integration test in `test/integration/apiserver/imageverification/availability_test.go`: registry down with Fail/Ignore, definitive failure under Ignore still handled per `validationActions`, warm-cache hit survives outage, fail-open not cached (next request re-verifies), decision within timeout + 1s with non-matching Pods unaffected (SC-003, SC-007).
- [X] T051 [P] [US5] Integration test in `test/integration/apiserver/imageverification/ssrf_test.go` (SC-006 b, d): image refs pointing at loopback, link-local, metadata hosts; redirect from an allowed host to a disallowed one; DNS rebinding to a blocked IP; unlisted host never receives instance credentials; host not covered by `matchImages` never contacted; explicitly allowed host via `allowedRegistryEndpoints` is contacted.

### Implementation for User Story 5

- [X] T052 [US5] Apply `data-model.md` `ImageVerificationPolicy.spec.failurePolicy` in `plugin/pkg/admission/imageverification/admission.go` only to `incomplete` results; enforce `verificationTimeout` from config via context deadline; `Ignore` yields allow with `failOpen:true` in the audit annotation and message (FR-015, FR-022). Depends on T031, T036.
- [X] T053 [US5] Increment `fail_open_total{policy}` on every fail-open, and make sure `decisioncache` never stores them (FR-014, FR-023). Depends on T040, T052.
- [X] T054 [US5] Serve cached definitive decisions when the registry is unreachable, before attempting network access (FR-015 scenario 4, SC-002), in `plugin/pkg/admission/imageverification/admission.go`. Depends on T042.

**Checkpoint**: All user stories independently functional.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T055 [P] Test that with the gate off none of the five resources appear in discovery and admission is unchanged, in `test/integration/apiserver/imageverification/gate_test.go`; and that control-plane namespaces are unaffected with no activation (FR-025).
- [X] T056 [P] API round-trip fuzz tests in `pkg/apis/policy/v1alpha1/` (existing fuzzer pattern in `pkg/apis/policy/fuzzer/`) and register new kinds in `pkg/api/testing` if required.
- [X] T057 [P] Add RBAC/bootstrap policy considerations: confirm no default roles grant the new cluster-scoped kinds to namespace users; update `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` test data only if the existing aggregate roles would otherwise match. _Checked: bootstrap roles list resources explicitly, so none match the new kinds; no change needed._
- [X] T058 [P] Document the Alpha feature gate and admission config in `pkg/features/kube_features.go` comments and the `--admission-control-config-file` plugin docs list in `pkg/kubeapiserver/options/plugins.go`.
- [X] T059 Run `make update` then `make verify`; fix findings (boilerplate, import restrictions, API lint, featuregate linter, vendor, licenses).
- [X] T060 Run `make test WHAT=./plugin/pkg/admission/imageverification/...`, `make test WHAT=./pkg/apis/policy/... ./pkg/registry/policy/...`, and `make test-integration WHAT=./test/integration/apiserver/imageverification`.
- [X] T061 Walk through `specs/001-image-verification-policy/quickstart.md` scenarios US1–US5 and the security checks against a local cluster. _Covered by test/integration/apiserver/imageverification (no local cluster available); not walked manually._

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)**: T001 → T002; T003, T004 independent.
- **Foundational (2)**: needs Setup. T005 → T006 → T007 → T008 → (T009–T015) → T016 → T018. T017 can run alongside T005–T016. T019, T020 need only T004. T021 needs T018.
- **User stories (3–7)**: all need Phase 2.
- **Polish (8)**: needs the stories you intend to ship.

### User Story Dependencies

- **US1 (P1)**: after Phase 2. No story dependencies.
- **US2 (P2)**: after Phase 2; edits `admission.go` after T031, so sequence after US1 in practice.
- **US3 (P2)**: after Phase 2; T042 touches the decision path from US1 (T031).
- **US4 (P3)**: after Phase 2; T048 builds on T029 (US1 key verifier).
- **US5 (P2)**: after Phase 2; T052–T054 touch the decision path (T031, T036, T040–T042).

### Within Each Story

- Tests are written alongside; integration tests depend on the story's implementation to pass, so run them after it.
- `netguard`/`creds` → verifier → decision logic → messages.

### Parallel Opportunities

- Phase 2: T009/T010, T011–T015, T019, T020, T022 in parallel.
- US1: T023–T025 (tests), T026, T027, T030 in parallel.
- US3: T038, T039, T044. US4: T045, T046. US5: T050, T051.
- Most `admission.go` edits (T031, T035, T037, T042, T052, T054) are the same file and must be serialized.

## Parallel Example: User Story 1

```bash
Task: "Implement netguard in plugin/pkg/admission/imageverification/netguard/"
Task: "Implement creds in plugin/pkg/admission/imageverification/creds/"
Task: "Implement the CEL attestation environment in plugin/pkg/admission/imageverification/celrules/celrules.go"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2.
2. Phase 3 (key-based Enforce, tag rejection, bounded outbound access).
3. Stop and validate with T025 and quickstart US1.

### Incremental Delivery

1. Add US2 (Warn/Audit) so operators can roll out safely.
2. Add US5 (failure policy) and US3 (tenant keys, cache isolation). Do not enable the shared cache (T040) in a release without T038/T039 passing.
3. Add US4 (keyless).
4. Polish.

## Notes

- T001 is a real gate: if the dependency review rejects either library, revisit T028/T029/T048 before continuing.
- Do not hand-edit generated files; re-run `make update`.
- Squash fixups into the commits they fix.

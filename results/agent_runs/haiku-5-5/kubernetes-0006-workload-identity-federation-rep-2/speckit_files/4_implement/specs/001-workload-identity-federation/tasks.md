# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) and research.md R-16 map unit, benchmark, validation, registry, RBAC, kubectl and integration tests to FR/SC items, and AGENTS.md asks for relevant tests. The constitution is unfilled, so no test-first gate applies; each test task sits next to the implementation it covers.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US6)
- Include exact file paths in descriptions
- Field citations use `data-model.md` and the exact `Entity.field`; the canonical constraint lives there, not in this file

## Path Conventions

Kubernetes monorepo. Paths are relative to the repository root. Generated files (`zz_generated.*`, `generated.pb.go`, RBAC testdata) are produced by `make update` and never edited by hand (AGENTS.md).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the baseline and dependencies before any change

- [X] T001 Confirm `github.com/coreos/go-oidc/v3`, `github.com/go-jose/go-jose/v4`, `cel.dev/cel-go` and `golang.org/x/time` are in `go.mod` and `vendor/modules.txt`; if one is missing, add it only via `hack/pin-dependency.sh` followed by `hack/update-vendor.sh` (never `go mod tidy`)
- [X] T002 Record a baseline run of `make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc` and `make test WHAT=./pkg/kubeapiserver/authenticator` before changing code, so later regressions are attributable

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API type, gate, validation, storage, shared claim evaluation and issuer state. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Add feature gate `WorkloadIdentityFederation` with `{Version: 1.39, Default: false, PreRelease: Alpha}` in `pkg/features/kube_features.go`
- [X] T004 Add external types `WorkloadIdentityFederation`, `WorkloadIdentityFederationList`, spec (issuer, audiences, subjects, serviceAccountRef, claimMappings, claimValidationRules) and status (conditions, recentSubjects) for `authentication.k8s.io/v1alpha1` in `staging/src/k8s.io/api/authentication/v1alpha1/types.go`, with the short name `wif`; fields per `data-model.md` `WorkloadIdentityFederation.spec.*` and `WorkloadIdentityFederation.status.*`
- [X] T005 Add internal types mirroring T004 and register the kinds in `pkg/apis/authentication/types.go` and `pkg/apis/authentication/register.go`
- [X] T006 Run `make update` to regenerate deepcopy, conversion, defaults, openapi and protobuf output for the new types (`staging/src/k8s.io/api/authentication/v1alpha1/zz_generated.*.go`, `pkg/apis/authentication/v1alpha1/zz_generated.*.go`, `staging/src/k8s.io/api/authentication/v1alpha1/generated.pb.go`, `api/openapi-spec/`); do not hand-edit them
- [X] T007 [P] Add fuzzer functions for the new types in `pkg/apis/authentication/fuzzer/fuzzer.go` so round-trip tests cover them
- [X] T008 Export the per-field validators (issuer URL, CEL compile, claim validation rules) from `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go` without changing behaviour of the existing `AuthenticationConfiguration` validation
- [X] T009 Implement `ValidateWorkloadIdentityFederation` and `ValidateWorkloadIdentityFederationUpdate` in `pkg/apis/authentication/validation/validation.go`, taking the cluster's ServiceAccount issuers as input, covering: `data-model.md` `WorkloadIdentityFederation.spec.issuer.url` (https with host; not a cluster ServiceAccount issuer), `WorkloadIdentityFederation.metadata.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.name` (DNS label), `WorkloadIdentityFederation.spec.audiences` (each non-empty), `WorkloadIdentityFederation.spec.subjects` (`*` only as the final character of a non-empty prefix), `WorkloadIdentityFederation.spec.claimMappings.groups` and `WorkloadIdentityFederation.spec.claimValidationRules` (CEL compiles via the exported validators from T008). Messages name the field, the rule and the fix
- [X] T010 [P] Add table tests for each rule in T009 in `pkg/apis/authentication/validation/validation_test.go`, including the non-https, misplaced `*` and cluster-ServiceAccount-issuer cases
- [X] T011 Extract the claim-mapping and claim-validation evaluator (groups, extra, CEL expressions, validation rules, `getCredentialID`, `rateLimitedRoundTripper`) from `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` into exported helpers in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/claims_eval.go`, with no behaviour change; existing `oidc_test.go` must pass unchanged
- [X] T012 Create registry storage in `pkg/registry/authentication/workloadidentityfederation/storage.go`, modelled on `pkg/registry/certificates/clustertrustbundle`, for the `workloadidentityfederations` resource
- [X] T013 Create `pkg/registry/authentication/workloadidentityfederation/strategy.go` with prepare and validate hooks that call T009, and a per-namespace limit check that LISTs the namespace's federations and rejects creation at the limit (FR-010; message names the limit and the flag `--workload-identity-federation-max-per-namespace`)
- [X] T014 Add flag `--workload-identity-federation-max-per-namespace` (default 50) in `pkg/kubeapiserver/options/authentication.go` and pass the value to the strategy in T013
- [X] T015 Register the v1alpha1 federation storage only when the gate is on in `pkg/registry/authentication/rest/storage_authentication.go`, following the `pkg/registry/certificates/rest/storage_certificates.go` pattern
- [X] T016 [P] Add strategy tests for the per-namespace limit (create at limit rejected with the limit in the message; update not blocked) in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go`
- [X] T017 Implement the issuer registry in `pkg/kubeapiserver/authenticator/federation/registry.go`, keyed by (issuer URL, discovery URL, SHA-256 of CA PEM, egress selector type), refcounted by federations, sharing one key snapshot and one refresh loop per key (FR-025); the loop stops at refcount zero and is bound to the server lifecycle context. Uses `data-model.md` `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.issuer.discoveryURL` and `WorkloadIdentityFederation.spec.issuer.certificateAuthority`
- [X] T018 Implement the discovery fetcher in `pkg/kubeapiserver/authenticator/federation/discovery.go`: fetch the discovery document (or the discovery URL), read `jwks_uri`, fetch the JWKS; follow redirects (FR-022); use the federation CA when set, system roots otherwise (FR-023); route through `egressLookupForType` as the OIDC authenticator does (FR-024); keep the HTTP status, the first 1 KiB of the body, and dial, DNS or TLS error text for status (FR-028)
- [X] T019 Implement the last-good key set in `pkg/kubeapiserver/authenticator/federation/keyset.go` as a go-oidc `KeySet` serving the last successfully parsed snapshot; a failed refresh never replaces it (FR-026, D9); scheduled refresh every 10 minutes (FR-021)
- [X] T020 [P] Add unit tests in `pkg/kubeapiserver/authenticator/federation/discovery_test.go` and `pkg/kubeapiserver/authenticator/federation/keyset_test.go`: HTTP 503 with HTML body (message has URL, status, body cut at 1 KiB); unreachable host (message has error text); redirect followed; last-good keys kept after a failed refresh

**Checkpoint**: Foundation ready. The resource can be created and validated, the issuer state can fetch keys, and the shared claim evaluator is extracted. User story work can now begin.

---

## Phase 3: User Story 1 - Pipeline deploys without a stored kubeconfig (Priority: P1) 🎯 MVP

**Goal**: A namespace admin creates a federation for a CI issuer, subject and `deployer` ServiceAccount; a pipeline token from the matching branch authenticates as that ServiceAccount and is authorized by its RBAC; another branch's token is rejected.

**Independent Test**: In a cluster with the feature on, a namespace admin creates a federation for a test issuer, subject `repo:org/app:ref:refs/heads/main` and ServiceAccount `claims-api/deployer` with a RoleBinding. A token for that subject lists pods in `claims-api`. A token for `repo:org/app:ref:refs/heads/feature-x` returns 401. Deleting the federation ends access within 60 seconds.

### Tests for User Story 1

- [X] T021 [P] [US1] Add authenticator unit tests in `pkg/kubeapiserver/authenticator/federation/authenticator_test.go`: non-matching issuer returns `(nil, false, nil)`; bad signature rejected; `exp`, `nbf` and `iat` rejected beyond 60 s skew and accepted within it; `aud` mismatch rejected; empty audiences accept `kubernetes.io/workload-identity`; exact and `*`-prefix subjects; first matching federation in creation order decides; a federation failing one check does not block a later one that passes
- [X] T022 [P] [US1] Add a federation-delete revocation unit test in `pkg/kubeapiserver/authenticator/federation/registry_test.go`: after the informer delete event, the issuer is no longer matched and the refcount drops to zero

### Implementation for User Story 1

- [X] T023 [US1] Implement rate-limited unknown-`kid` refresh in `pkg/kubeapiserver/authenticator/federation/keyset.go` using `rate.Every(time.Minute)` with burst 1 per issuer, reusing the wrapper from `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/claims_eval.go` (D10, FR-021); when the limiter denies, the token is rejected as unauthenticated
- [X] T024 [US1] Implement token acceptance in `pkg/kubeapiserver/authenticator/federation/authenticator.go`: match unverified `iss` against registry issuers, try matching federations in creation order (FR-012, FR-013); verify the signature against the current snapshot on every request (FR-016); check time claims with 60 s skew (FR-015); check `aud` against `data-model.md` `WorkloadIdentityFederation.spec.audiences` with the default audience when empty; check `sub` against `data-model.md` `WorkloadIdentityFederation.spec.subjects` (empty means any); run claim validation rules through the shared evaluator; reject any token that is a cluster ServiceAccount token (FR-019); return unauthenticated when no federation passes
- [X] T025 [US1] Build the federated identity in `pkg/kubeapiserver/authenticator/federation/authenticator.go` per FR-017 and FR-018: username `system:serviceaccount:<sa-ns>:<sa-name>`, UID from the referenced ServiceAccount as observed by the lister, groups `system:serviceaccounts`, `system:serviceaccounts:<sa-ns>`, `system:authenticated`, extra `authentication.k8s.io/federation` as `<namespace>/<name>` and `authentication.kubernetes.io/credential-id` as `JTI=<jti>`
- [X] T026 [US1] Wire the federation authenticator into the token union in `pkg/kubeapiserver/authenticator/config.go` after the webhook authenticator, constructed only when `WorkloadIdentityFederation` is enabled (FR-014, R-01, R-12)
- [X] T027 [US1] Create the federation and ServiceAccount informers and the registry lifecycle post-start hook in `pkg/kubeapiserver/options/authentication.go`; reuse the ServiceAccount lister from the versioned informer near line 709
- [X] T028 [US1] Handle federation create, update and delete events in `pkg/kubeapiserver/authenticator/federation/registry.go` so a deleted federation stops authenticating within 60 s on this API server (FR-033, US1 AC4)
- [X] T029 [P] [US1] Add RBAC bootstrap rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: `get`, `list`, `watch` on `workloadidentityfederations` in `viewRules()` and `editRules()`; `create`, `update`, `patch`, `delete` through the `system:aggregate-to-admin` rule set (FR-038, FR-039, R-13)
- [X] T030 [US1] Run `make update` to regenerate RBAC testdata under `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/`, after T029
- [X] T031 [P] [US1] Create `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` following `create_serviceaccount.go`, with `--issuer` (URL, or `github` / `gitlab` shortcut that expands to the public issuer URL, FR-032), repeatable `--subject`, `--audience`, `--service-account`; register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`
- [X] T032 [P] [US1] Add kubectl create tests in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go` covering the `github` and `gitlab` shortcuts and the repeatable `--subject` flag
- [X] T033 [US1] Add integration tests in `test/integration/auth/workloadidentityfederation_test.go` using an `httptest` issuer (key helpers from `test/integration/apiserver/oidc/`): valid branch token authenticates as `system:serviceaccount:claims-api:deployer` and is authorized by RBAC (US1 AC1); feature-x token returns 401 (US1 AC2); ServiceAccount without RoleBindings is authenticated but forbidden (US1 AC3)

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - Team can see why its issuer does not work (Priority: P1)

**Goal**: A developer whose pipeline gets 401 runs `kubectl describe` on the federation and sees the issuer fetch result, whether the ServiceAccount exists, and recent subjects.

**Independent Test**: Create one federation pointing at an issuer that returns HTML with HTTP 200 and one at a host that refuses connections. Each shows `IssuerReady=False` with the URL and the specific failure in `kubectl describe`. A federation to a missing ServiceAccount shows `ServiceAccountFound=False` naming the looked-up ServiceAccount. A successful federation lists up to 20 recent subjects.

### Tests for User Story 2

- [X] T034 [P] [US2] Add status unit tests in `pkg/kubeapiserver/authenticator/federation/status_test.go`: `IssuerReady` reasons `NotYetFetched`, `Fetched`, `DiscoveryFailed`, `JWKSFailed`; message truncated at 1 KiB; `ServiceAccountFound=False` `NotFound` names `<namespace>/<name>`; recent subjects capped at 20 and distinct; a second write for the same subject within a minute is skipped
- [X] T035 [P] [US2] Add printer tests in `pkg/printers/internalversion/printers_test.go` for the federation table columns

### Implementation for User Story 2

- [X] T036 [US2] Implement the status writer in `pkg/kubeapiserver/authenticator/federation/status.go`: write `IssuerReady` and `ServiceAccountFound` conditions with `observedGeneration`; write them only from the instance holding lease `kube-system/workload-identity-federation-status` via `k8s.io/client-go/tools/leaderelection` (R-09, O-6); status is written asynchronously after create or update so the create call does not wait for the fetch (FR-027)
- [X] T037 [US2] Map fetch results from `pkg/kubeapiserver/authenticator/federation/discovery.go` to `IssuerReady` reasons and messages in `pkg/kubeapiserver/authenticator/federation/status.go`: the message contains the URL fetched, `HTTP <code>` when there was a response, the first 1 KiB of the body or the dial, DNS or TLS error (FR-028; contract message format in `contracts/workloadidentityfederation-v1alpha1.yaml`)
- [X] T038 [US2] Implement the missing-ServiceAccount grace window in `pkg/kubeapiserver/authenticator/federation/grace.go`: in-memory tombstone per `<namespace>/<name>` holding the last-seen UID and last-seen time, set on ServiceAccount delete or when observed missing; valid 24 h from last seen (FR-035, D8); the identity uses the last-seen UID during grace; not persisted, so a restart fails closed (O-3)
- [X] T039 [US2] Set `ServiceAccountFound` in `pkg/kubeapiserver/authenticator/federation/status.go`: `True` with `Found`; `False` with `NotFound` naming the looked-up `<namespace>/<name>` and noting the grace window when a tombstone is active (`data-model.md` `ServiceAccountFound` table)
- [X] T040 [US2] Implement recent-subject tracking in `pkg/kubeapiserver/authenticator/federation/status.go`: keep the 20 most recent distinct subjects with `lastSeenTime`, patch status, and throttle to at most one write per (federation UID, subject) per minute (FR-029, D11, `data-model.md` `FederationSubjectThrottle`); call it from the success path in `pkg/kubeapiserver/authenticator/federation/authenticator.go`
- [X] T041 [US2] Add printer columns for federations in `pkg/printers/internalversion/printers.go`
- [X] T042 [US2] Add describe output for federations in `staging/src/k8s.io/kubectl/pkg/describe/` showing spec, conditions and recent subjects (FR-030)
- [ ] T043 [US2] Extend `test/integration/auth/workloadidentityfederation_test.go` with: HTML-200 issuer gives `IssuerReady=False` with the URL and body in status (US2 AC1); refused connection gives the dial error (US2 AC2); missing ServiceAccount gives `ServiceAccountFound=False` (US2 AC3); a successful fetch and authentication lists the subject in `status.recentSubjects` (US2 AC4)

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - Central CI platform deploys into product namespaces (Priority: P2)

**Goal**: A federation in `ci-system` can reference `claims-api/deployer` only after `claims-api` opts in with the ServiceAccount annotation. Opt-in removal ends access within 60 seconds.

**Independent Test**: A federation in `ci-system` referencing `claims-api/deployer` is rejected before the opt-in and accepted after it. Removing the opt-in stops authentication within 60 seconds. A `ci-system` admin with no rights in `claims-api` still cannot list its ServiceAccounts or RoleBindings.

### Tests for User Story 3

- [X] T044 [P] [US3] Add unit tests in `pkg/serviceaccount/federation_optin_test.go` for the opt-in parser: comma-separated values with whitespace trimmed; `*` rejected; non-DNS-label entries rejected; empty value grants nothing

### Implementation for User Story 3

- [X] T045 [US3] Add the opt-in annotation key `authentication.kubernetes.io/federation-namespaces` constant and parser in a new file `pkg/serviceaccount/federation_optin.go` (D6, R-06); the parser's error text names the key
- [X] T046 [US3] Enforce the opt-in on federation create and update in `pkg/registry/authentication/workloadidentityfederation/strategy.go`: default `spec.serviceAccountRef.namespace` to `metadata.namespace` (`data-model.md` `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`); when different, perform a live GET of the ServiceAccount and reject when the federation's namespace is not listed; the message names the annotation key and the namespace to add (FR-006, SC-007)
- [X] T047 [US3] Check the opt-in during authentication in `pkg/kubeapiserver/authenticator/federation/authenticator.go` from the ServiceAccount informer, so removing the annotation stops authentication within 60 s (FR-033); a missing opt-in sets `ServiceAccountFound` to `False` with reason `OptInMissing` (`data-model.md` `ServiceAccountFound` table)
- [X] T048 [US3] Add the `OptInMissing` reason and message in `pkg/kubeapiserver/authenticator/federation/status.go`
- [X] T049 [US3] Extend `test/integration/auth/workloadidentityfederation_test.go` with: create in `ci-system` referencing `claims-api/deployer` is rejected before the opt-in with the annotation named (US3 AC1); accepted after the opt-in and authenticates as `claims-api/deployer` (US3 AC2); removing the opt-in stops authentication within 60 s; a `ci-system` admin without rights in `claims-api` gets 403 when listing its ServiceAccounts and RoleBindings (US3 AC3)

**Checkpoint**: All user stories through US3 should be independently functional

---

## Phase 6: User Story 4 - Cluster-to-cluster deployment from a build cluster (Priority: P2)

**Goal**: A federation with only `issuer` and `serviceAccountRef` accepts any subject from the build cluster's issuer, and reaches in-cluster or internal issuers through the existing egress routing.

**Independent Test**: With the build cluster's issuer trusted by a federation on the runtime cluster with no subject list and the default audience, a Job's projected token deploys into the runtime namespace. After the federation is deleted, a copied token is rejected.

### Tests for User Story 4

- [X] T050 [P] [US4] Add unit tests in `pkg/kubeapiserver/authenticator/federation/authenticator_test.go` for an empty `data-model.md` `WorkloadIdentityFederation.spec.subjects` accepting any subject from the issuer
- [ ] T051 [P] [US4] Add a test in `pkg/kubeapiserver/authenticator/federation/discovery_test.go` that an in-cluster service-name issuer is fetched through the egress selector lookup (FR-024)

### Implementation for User Story 4

- [X] T052 [US4] Return a client-visible warning on create and update when `data-model.md` `WorkloadIdentityFederation.spec.subjects` is empty, naming the issuer and the ServiceAccount (FR-011) via `WarningsOnCreate` and `WarningsOnUpdate` in `pkg/registry/authentication/workloadidentityfederation/strategy.go`
- [X] T053 [US4] Extend `test/integration/auth/workloadidentityfederation_test.go` with: empty subjects produce the create warning and accept a token with any subject and the default audience (US4 AC1); a token copied after federation deletion is rejected; an issuer reachable only through the egress selector is fetched (US4 AC2)

---

## Phase 7: User Story 5 - Existing group RBAC applies to pipeline runs (Priority: P2)

**Goal**: A federation's groups and extra claim mappings, copied from an existing authentication configuration entry, add mapped groups and extras to the ServiceAccount identity; username and UID cannot be mapped.

**Independent Test**: A token with a `groups` claim of `platform-admins` and a federation mapping that claim with prefix `oidc:` authenticates with group `oidc:platform-admins`, which an existing RoleBinding grants access through.

### Tests for User Story 5

- [X] T054 [P] [US5] Add unit tests in `pkg/kubeapiserver/authenticator/federation/claim_mapping_test.go`: groups with prefix `oidc:` are added to the identity; extra mapping adds values; a claim missing at request time yields unauthenticated, not an error; username and UID keys are not part of the mapping types
- [X] T055 [P] [US5] Add validation tests in `pkg/apis/authentication/validation/validation_test.go` for `data-model.md` `WorkloadIdentityFederation.spec.claimMappings.extra` keys (unique, not reserved) and the O-2 decision (no username or UID field exists, so a request mapping them is dropped with a warning)

### Implementation for User Story 5

- [X] T056 [US5] Apply `data-model.md` `WorkloadIdentityFederation.spec.claimMappings.groups` and `WorkloadIdentityFederation.spec.claimMappings.extra` through the shared evaluator from `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/claims_eval.go` in the identity construction in `pkg/kubeapiserver/authenticator/federation/authenticator.go` (FR-007, FR-017)
- [X] T057 [US5] Treat a claim mapping evaluation failure as unauthenticated in `pkg/kubeapiserver/authenticator/federation/authenticator.go`, not a server error (edge case); the outcome counter is added in T062
- [X] T058 [US5] Enforce extra key uniqueness and reserved-key rules for `data-model.md` `WorkloadIdentityFederation.spec.claimMappings.extra` in `pkg/apis/authentication/validation/validation.go`, and keep username and UID out of the internal and external claim mapping types in `pkg/apis/authentication/types.go` and `staging/src/k8s.io/api/authentication/v1alpha1/types.go` (O-2)

---

## Phase 8: User Story 6 - Security reviewer traces federated calls (Priority: P3)

**Goal**: Every federated request's audit event shows the ServiceAccount user and the federation's extras; federation writes appear in the audit log like any other object write.

**Independent Test**: A federated request's audit entry contains user `system:serviceaccount:claims-api:deployer` and extras for `claims-api/ci-main-branch` (the `<namespace>/<name>`) and the credential id. Creating, updating and deleting a federation each produce an audit event.

### Tests for User Story 6

- [ ] T059 [US6] Extend `test/integration/auth/workloadidentityfederation_test.go` to read the audit log for a federated request and assert the user and `authentication.k8s.io/federation` and `authentication.kubernetes.io/credential-id` extras (US6 AC1, FR-041, SC-006), and to assert create, update and delete audit events for federations (US6 AC2, FR-042)
- [X] T060 [US6] Extend `test/integration/auth/workloadidentityfederation_test.go` with a TokenReview request using the federated token, asserting the same username, UID, groups and extras as the authenticated request (FR-020, quickstart scenario 3)
- [X] T061 [P] [US6] Add a `kubectl auth whoami` output check in `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami_test.go` that a federated identity's extras print the federation key (FR-031); no change to `whoami.go` is expected

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Observability, performance, gate-off behaviour and verification

- [X] T062 [P] Add metrics in `pkg/kubeapiserver/authenticator/federation/metrics.go` following `pkg/serviceaccount/metrics.go`: federated authentication outcome counter (`success`, `no_match`, `invalid`), issuer fetch outcome counter, fetch duration histogram (FR-040 subset, R-15); increment from `authenticator.go` (including the claim mapping failure path from T057) and from `discovery.go`
- [X] T063 [P] Add `BenchmarkFederatedAuthenticate` in `pkg/kubeapiserver/authenticator/federation/authenticator_bench_test.go` comparing federated and ordinary token verification at 1,000 requests per second (SC-004, R-08); record the result in `specs/001-workload-identity-federation/research.md` under O-4. If the 2 ms p99 target is missed, cache parsed keys and compiled CEL programs at the verification layer; do not skip signature or time checks (FR-016)
- [X] T064 Add gate-off integration tests in `test/integration/auth/workloadidentityfederation_test.go`: with the gate off the resource is not served, a previously valid federated token returns 401, and ordinary ServiceAccount and operator-OIDC tokens are unaffected (SC-008, FR-037, downgrade edge case)
- [X] T065 Run `make update` as the final generator pass (`staging/src/k8s.io/api/authentication/v1alpha1/`, `pkg/apis/authentication/v1alpha1/`, `api/openapi-spec/`, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/`) and confirm the only changes are regenerated outputs
- [X] T066 Check that every new `.go` file in `pkg/kubeapiserver/authenticator/federation/`, `pkg/registry/authentication/workloadidentityfederation/`, `pkg/serviceaccount/federation_optin.go` and `test/integration/auth/workloadidentityfederation_test.go` carries the `hack/boilerplate/boilerplate.go.txt` header, and that no staging code imports `k8s.io/kubernetes` (AGENTS.md)
- [X] T067 Run `make verify` and fix any reported failures in the touched files under `pkg/kubeapiserver/authenticator/federation/`, `pkg/registry/authentication/workloadidentityfederation/`, `staging/src/k8s.io/kubectl/pkg/cmd/create/` and `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/`
- [ ] T068 Walk through `specs/001-workload-identity-federation/quickstart.md` scenarios 1 to 8 against the built control plane and record any deviation in `specs/001-workload-identity-federation/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational. US1 and US2 are both P1 and can run in parallel once Foundational is done; US3 to US5 build on US1's authenticator; US6 verifies behaviour from US1 to US5
- **Polish (Final Phase)**: Depends on the stories being complete

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories
- **US2 (P1)**: After Foundational. Shares `authenticator.go` with US1 (T040), so sequence T040 after T024/T025
- **US3 (P2)**: After US1 (uses the authenticator and the federation informer)
- **US4 (P2)**: After US1. Independent of US2 and US3
- **US5 (P2)**: After US1 (edits the identity construction)
- **US6 (P3)**: After US1, US2 and US5 (the audit and TokenReview checks assert their behaviour)

### Within Each User Story

- Tests written alongside implementation; test tasks run after their implementation tasks
- Authenticator and registry before wiring (T026 to T028)
- RBAC and kubectl after the API type exists (after T006)

### Parallel Opportunities

- T007 and T010 can run alongside T006 and T009 once their inputs exist
- T016 and T020 can run in parallel with other Foundational work in different files
- Within US1: T021, T022, T029, T031 and T032 are in different files
- US2 and US3 test tasks (T034, T035, T044) can run in parallel with their own package work
- Polish: T062 and T063 are in different files

---

## Parallel Example: User Story 1

```bash
# Unit tests in different files:
Task: "Authenticator unit tests in pkg/kubeapiserver/authenticator/federation/authenticator_test.go"
Task: "Registry delete revocation test in pkg/kubeapiserver/authenticator/federation/registry_test.go"

# kubectl and RBAC in different packages:
Task: "kubectl create in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go"
Task: "RBAC bootstrap rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 and User Story 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. Complete Phase 4: User Story 2
5. **STOP and VALIDATE**: run US1 and US2 independent tests and quickstart scenarios 1, 2, 4 and 6

Both stories are P1. US1 alone authenticates but gives no diagnosis; US2 is the spec's stated requirement for the feature to be usable.

### Incremental Delivery

1. Setup + Foundational: resource stored, validated, issuer keys fetched
2. US1 + US2: MVP (pipeline authentication and diagnosis)
3. US3: cross-namespace opt-in for central CI platforms
4. US4 and US5: build-cluster issuers and group mapping
5. US6: audit and TokenReview verification
6. Polish: metrics, SC-004 benchmark, gate-off behaviour, verification

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to a user story for traceability; Setup, Foundational and Polish carry no story label
- `test/integration/auth/workloadidentityfederation_test.go` is one file shared by US1 to US6 and the Polish gate-off tests, so those tasks are sequential
- Decision (story ordering): US1 and US2 are both P1 in spec.md; US2 is placed second and both form the MVP, since spec.md says diagnosis is required for the feature to be usable
- Decision (metrics): `metrics.go` sits in Polish (plan slice 4 covers metrics), and US5 refers to the outcome counter added in T062
- Decision (opt-in helper): the annotation parser is a new file `pkg/serviceaccount/federation_optin.go`, not an edit to an existing file, since plan.md leaves the location open
- Spec reading to confirm at review: FR-034 says deleting the ServiceAccount ends authentication within 60 s "subject to the re-sync grace in FR-035", and FR-035 keeps authenticating for up to 24 h. T038 implements the grace reading, so SA deletion does not revoke within 60 s; SC-003 excludes this window
- Open items O-1 to O-6 from research.md are unchanged by these tasks; O-4 is resolved by the T063 measurement
- Format validation: every task starts with `- [ ] T###`, carries a file path, and carries a `[US#]` label only inside a user story phase
- Open tasks: T043 (refused-connection case), T051, T059 and T068 are not done; see research.md D-7 for the reasons and quickstart.md Verification status.

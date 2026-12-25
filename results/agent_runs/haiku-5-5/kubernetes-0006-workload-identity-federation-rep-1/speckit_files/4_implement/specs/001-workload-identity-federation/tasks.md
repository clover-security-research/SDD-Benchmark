# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan defines unit, integration and benchmark test files, and the spec's success criteria (SC-003 revocation timing, SC-004 latency, SC-007 consent) can only be verified by tests.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US6)
- Include exact file paths in descriptions

## Conventions

- Every new `.go` file starts with the license header from `hack/boilerplate/boilerplate.go.txt`.
- Files under `staging/src/k8s.io/api/authentication/v1alpha1/` marked GENERATED are changed only by `make update` (T008). Never hand-edit `zz_generated.*` or `generated.pb.go`.
- Do not run `go mod tidy`. No new module dependency is expected (plan.md, Technical Context).
- Constrained fields cite `data-model.md` by `Entity.field` in the task that enforces them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and package skeleton used by every later phase

- [X] T001 Add the `WorkloadIdentityFederation` feature gate as Alpha from 1.39, default `false`, in `pkg/features/kube_features.go` (research.md D10; spec FR-001, FR-030)
- [X] T002 [P] Create the package skeleton `pkg/kubeapiserver/authenticator/federation/doc.go` with a package comment describing the federation authenticator and why it sits outside the operator token cache (plan.md D1)
- [X] T003 [P] Add discovery and JWKS test fixtures in `pkg/kubeapiserver/authenticator/federation/testdata/`: a discovery document, a JWKS with a test signing key, a signed-token generator helper for tests, and a non-JSON HTML page (used by US1, US5)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API type, storage, validation, flags, shared OIDC helpers, shared issuer entries, and the status controller. These block every user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add `WorkloadIdentityFederation`, `WorkloadIdentityFederationList`, `WorkloadIdentityFederationSpec`, `WorkloadIdentityFederationStatus`, `Issuer`, `ServiceAccountRef`, `ClaimOrExpression`, `ExtraMapping`, `ClaimValidationRule`, `RecentSubject`, and the condition type and reason constants to `staging/src/k8s.io/api/authentication/v1alpha1/types.go`, matching the field table in `data-model.md` (`WorkloadIdentityFederation`, `Issuer`, `ServiceAccountRef`, `RecentSubject`) and `contracts/workloadidentityfederation-api.md` §1–2
- [X] T005 Register the new kinds in `staging/src/k8s.io/api/authentication/v1alpha1/register.go` (depends on T004)
- [X] T006 Add the internal types to `pkg/apis/authentication/types.go` and register them in `pkg/apis/authentication/register.go`; add fuzzer entries under `pkg/apis/authentication/fuzzer/` for round-trip tests (depends on T004)
- [X] T007 Expose the short name `wif` for `workloadidentityfederations` the same way existing built-in resources expose theirs (check how `authentication.k8s.io` short names are registered before adding it), and mark the resource as having a `status` subresource in `staging/src/k8s.io/api/authentication/v1alpha1/types.go` (contracts §1; depends on T004)
- [X] T008 Run `make update` to regenerate `staging/src/k8s.io/api/authentication/v1alpha1/generated.proto` output, `generated.pb.go`, `zz_generated.deepcopy.go`, `zz_generated.model_name.go`, `types_swagger_doc_generated.go`, conversions, defaults, and OpenAPI (depends on T005, T006, T007). Never hand-edit the generated files
- [X] T009 Implement create and update validation in `pkg/apis/authentication/validation/validation.go`, each rejection naming the field and the problem (FR-023, contracts §1 error forms):
  - `spec.issuer.url` must be `https` (data-model.md: `Issuer.url`)
  - `spec.issuer.discoveryURL`, if set, must be `https` (data-model.md: `Issuer.discoveryURL`)
  - `spec.issuer.certificateAuthority`, if set, must parse as PEM (data-model.md: `Issuer.certificateAuthority`)
  - each `spec.subjects` entry is non-empty and `*` appears only as the last character (data-model.md: `WorkloadIdentityFederation.spec.subjects`)
  - each `spec.audiences` entry is non-empty (data-model.md: `WorkloadIdentityFederation.spec.audiences`)
  - `spec.serviceAccountRef.name` is a valid DNS label (data-model.md: `ServiceAccountRef.name`)
  - `spec.serviceAccountRef.namespace`, if set, is a valid DNS label (data-model.md: `ServiceAccountRef.namespace`)
  - `claimMappings` and `claimValidationRules` expressions compile, and the error gives the expression location (data-model.md: `WorkloadIdentityFederation.spec.claimMappings`, `WorkloadIdentityFederation.spec.claimValidationRules`)
  - `claimMappings` rejects username and UID, and the error names the unsupported field (data-model.md: `WorkloadIdentityFederation.spec.claimMappings`)
  (depends on T008)
- [X] T010 [P] Add validation tests in `pkg/apis/authentication/validation/validation_test.go`, one case per rule in T009, plus the accepted-input cases (issuer, subjects, audiences) (depends on T009 for expected messages)
- [X] T011 Add the three kube-apiserver flags to `BuiltInAuthenticationOptions` in `pkg/kubeapiserver/options/authentication.go`: `--authentication-federation-max-per-namespace` (default 50), `--authentication-federation-cache-ttl` (default 15m, `0` disables the cache), `--authentication-federation-serviceaccount-grace-period` (default 24h, `0` disables the grace period). Reject negative values with the flag name in the error (research.md D11; contracts §5; spec FR-008, FR-019)
- [X] T012 [P] Add flag default and validation tests in `pkg/kubeapiserver/options/authentication_test.go` (depends on T011 for flag names)
- [X] T013 Create the namespace-scoped REST strategy in `pkg/registry/authentication/workloadidentityfederation/strategy.go`: call the T009 validation on create and update, reset `status` on create and update, and enforce the per-namespace limit from `--authentication-federation-max-per-namespace` with the message in contracts §1 that names the current limit and the flag (FR-008; depends on T009, T011)
- [X] T014 Create the REST storage in `pkg/registry/authentication/workloadidentityfederation/storage/storage.go` with the `status` subresource, writable only by the server (contracts §1; depends on T013)
- [X] T015 Register the storage in `pkg/registry/authentication/rest/storage_authentication.go` only when the `WorkloadIdentityFederation` gate is on. Stored objects are not deleted when the gate is off (FR-001, FR-030; depends on T001, T014)
- [X] T016 [P] Add strategy and storage tests in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go` and `pkg/registry/authentication/workloadidentityfederation/storage/storage_test.go`: namespace limit message, status reset on create and update, status subresource write path (depends on T013, T014)
- [X] T017 Export the claim mapping and claim validation helpers from `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` without changing behavior, so the federation reuses the same CEL rules (research.md D3; FR-006, FR-007)
- [X] T018 Run the existing `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc_test.go` unchanged as the regression gate for T017. Adjust only call sites if a symbol was renamed (depends on T017)
- [X] T019 Implement the shared issuer entry in `pkg/kubeapiserver/authenticator/federation/issuer.go`: identity key is a hash of `(url, discoveryURL, CA bytes)` (data-model.md: `Issuer`); one `oidc.RemoteKeySet` on the rate-limited, metrics-wrapped HTTP client; refresh every 10 minutes and on unknown `kid`; keep the last good key set when a refresh fails; drop the entry when no federation uses it (FR-002, FR-018; research.md D3, D4; depends on T002, T003)
- [X] T020 [P] Add issuer tests in `pkg/kubeapiserver/authenticator/federation/issuer_test.go`: identical configurations share one entry and one fetch cycle; `Ready` ↔ `NotReady` transitions keep the last good key set (data-model.md: issuer state transitions) (depends on T019)
- [X] T021 Implement the status controller in `pkg/controlplane/controller/workloadidentityfederation/controller.go`: informers for federations and ServiceAccounts from the loopback client; fetch discovery and keys on create and update; write `IssuerReady` and `ServiceAccountFound` with the reasons in contracts §2 (`Discovered`, `FetchFailed`, `ParseFailed`, `TLSError`, `Found`, `NotFound`); the status write goes through the status subresource (FR-020; research.md D4, D5; depends on T019)
- [X] T022 Start the informers and the controller from `pkg/controlplane/apiserver/config.go` and `pkg/controlplane/apiserver/server.go`, next to `legacytokentracking` and `clusterauthenticationtrust`, only when the gate is on (research.md, Structure Decision; depends on T021)

**Checkpoint**: The resource is served behind the gate, validated, status is written by the controller, and the shared issuer entries exist. User story implementation can start.

---

## Phase 3: User Story 1 - Namespace admin lets a CI pipeline deploy without a stored kubeconfig (Priority: P1) 🎯 MVP

**Goal**: A federation in a namespace trusts an issuer's tokens for a subject and maps them to a ServiceAccount. A matching token authenticates as that ServiceAccount.

**Independent Test**: With the gate on, create a federation for `repo:vantor/claims-api:ref:refs/heads/main` mapping to `claims-api/deployer`. A token for `main` authenticates as `system:serviceaccount:claims-api:deployer`. Tokens for `feature-x`, a wrong audience, or an expired `exp` get `401`.

### Implementation for User Story 1

- [X] T023 [US1] Implement `AuthenticateToken` in `pkg/kubeapiserver/authenticator/federation/authenticator.go`: consider a token only when its unverified `iss` matches a federation issuer URL; try federations in creation order; each runs signature, `exp`/`nbf`/`iat` with 60 s tolerance, audience, subject, and claim validation; the first federation whose checks all pass authenticates; if all fail, return an aggregated error naming the closest federation (issuer matched, audience or subject did not). Every rejection is `401` (FR-009 to FR-011, FR-010; contracts §4; depends on T019)
- [X] T024 [US1] Derive the identity in `pkg/kubeapiserver/authenticator/federation/authenticator.go` with `serviceaccount.MakeUsername`, the ServiceAccount UID, and `serviceaccount.MakeGroupNames`. Extra data gets `authentication.kubernetes.io/workload-identity-federation: [<ns>/<name>]` and `user.CredentialIDKey` set to the token `jti` (FR-013; research.md D8; data-model.md: Derived identity; depends on T023)
- [X] T025 [US1] Wire the federation authenticator in `pkg/kubeapiserver/authenticator/config.go` as `union(tokencache(operatorUnion), federationAuth)`, federation last and outside the token-hash cache, built only when the gate is on (FR-015, FR-030; research.md D1; depends on T023, T015)
- [X] T026 [P] [US1] Add RBAC aggregation labels in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: write verbs (`create`, `update`, `patch`, `delete`) on `workloadidentityfederations` get `rbac.authorization.k8s.io/aggregate-to-admin: "true"`; read verbs get `rbac.authorization.k8s.io/aggregate-to-view: "true"` (FR-026, FR-027; research.md D9)
- [X] T027 [P] [US1] Add the FR-026 role matrix test in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go`: admin gets write and read, edit and view get read only (FR-026; depends on T026)
- [X] T028 [P] [US1] Implement `kubectl create workloadidentityfederation` (alias `wif`) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` with the flags in contracts §9. `--issuer github` and `--issuer gitlab` set the public issuer URLs; subjects and audiences are repeatable; subjects are not built from repository or branch names (FR-024; Assumptions)
- [X] T029 [US1] Register the subcommand in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` (depends on T028)
- [X] T030 [P] [US1] Add flag parsing and manifest-building tests in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go` (depends on T028)
- [X] T031 [P] [US1] Add authenticator unit tests in `pkg/kubeapiserver/authenticator/federation/authenticator_test.go` for US1 AS1 to AS4, FR-010 creation-order and first-success behavior, FR-014 (a federated token is rejected by the bound ServiceAccount token authenticator), and FR-015 (an operator-accepted token never reaches the federation). Use fixtures from T003 (depends on T023, T024)
- [X] T032 [US1] Add US1 integration tests in `test/integration/auth/workloadidentityfederation_test.go`: gate off returns `404` for the resource and `401` for a federated token (FR-030); gate on, `main` authenticates as `claims-api:deployer` with the extra data `claims-api/main-deploy`; `feature-x`, wrong audience, and expired token get `401` (US1 AS1 to AS4; quickstart.md step 3; depends on T025, T029)

**Checkpoint**: User Story 1 is fully functional and testable independently. This is the MVP.

---

## Phase 4: User Story 2 - Revoking a federation or its ServiceAccount ends access quickly (Priority: P1)

**Goal**: Deleting a federation or its ServiceAccount, or changing its spec, stops matching tokens within 60 seconds. A missing ServiceAccount keeps authenticating only within the grace period.

**Independent Test**: Authenticate with a federated token, delete the federation, and time how long until the token gets `401`. Repeat with deleting the ServiceAccount (grace disabled).

### Implementation for User Story 2

- [X] T033 [US2] Implement ServiceAccount resolution and the grace period in `pkg/controlplane/controller/workloadidentityfederation/controller.go`: record `lastSeen` per ServiceAccount; when it is missing, set `ServiceAccountFound` to `False` with reason `NotFound` and a message stating the grace state; a recreated ServiceAccount is used with its new UID (FR-019; data-model.md: ServiceAccount Reference transitions; depends on T021)
- [X] T034 [US2] Enforce revocation in `pkg/kubeapiserver/authenticator/federation/authenticator.go`: read the federation and ServiceAccount from the informer listers on each request; reject after the grace period expires (`0` disables the grace period); a deleted federation, or one whose generation changed so its subjects no longer match, is rejected from the next request (FR-017, FR-019; data-model.md: ServiceAccount Reference, `ServiceAccountRef.name`; depends on T023, T033)
- [X] T035 [US2] Add grace and revocation unit tests in `pkg/kubeapiserver/authenticator/federation/authenticator_test.go`: grace window accepted, grace expired rejected, grace `0` rejects immediately, recreated ServiceAccount uses the new UID, federation deleted rejected (depends on T034, T031)
- [X] T036 [US2] Add US2 integration tests in `test/integration/auth/workloadidentityfederation_test.go`: delete the federation (US2 AS1), delete the ServiceAccount with grace disabled (US2 AS2), and update subjects (US2 AS3), each checking rejection within 60 s (depends on T034, T032)

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Central CI platform deploys into product teams' namespaces (Priority: P2)

**Goal**: A federation in one namespace can reference a ServiceAccount in another namespace only when that ServiceAccount's owner has consented. Without consent, nothing authenticates.

**Independent Test**: In `ci-system`, create a federation that references `claims-api/deployer`. Without consent it reports `NotPermitted` and no token authenticates. With consent it authenticates. The `ci-system` admin has no rights in `claims-api`.

### Implementation for User Story 3

- [X] T037 [US3] Enforce consent at create and update in `pkg/registry/authentication/workloadidentityfederation/strategy.go`: when `serviceAccountRef.namespace` differs from the federation's namespace, the target ServiceAccount must carry `authentication.k8s.io/allowed-federation-namespaces` containing the federation's namespace (comma-separated, whitespace trimmed, empty entries ignored); otherwise reject with a message naming the annotation (data-model.md: `ServiceAccountRef.namespace` consent rule; FR-012; research.md D7; depends on T013)
- [X] T038 [US3] Report `NotPermitted` in `pkg/controlplane/controller/workloadidentityfederation/controller.go`: set `ServiceAccountFound` to `False` with reason `NotPermitted` and a message naming the consent annotation (contracts §2, §3; depends on T033)
- [X] T039 [US3] Check consent on every request in `pkg/kubeapiserver/authenticator/federation/authenticator.go`, so withdrawing the annotation takes effect within informer latency; a non-permitted reference authenticates no token (FR-012; research.md D7; depends on T034)
- [X] T040 [US3] Add US3 consent unit tests in `pkg/kubeapiserver/authenticator/federation/authenticator_test.go`: permitted reference authenticates, unpermitted reference authenticates nothing, annotation removed takes effect (depends on T039, T035)
- [X] T041 [US3] Add US3 integration tests in `test/integration/auth/workloadidentityfederation_test.go`: `payments/deployer` without consent is `NotPermitted` and rejected; `ci-system` admin with no RBAC in `claims-api` gains no permission (SC-007; US3 AS1 to AS3; depends on T037, T039, T036)

**Checkpoint**: User Stories 1 to 3 work independently.

---

## Phase 6: User Story 4 - Cluster-dedicated issuer and reuse of existing group RoleBindings (Priority: P2)

**Goal**: A federation with no subjects accepts any token from its issuer. Group claims map into `oidc:` groups so existing RoleBindings apply.

**Independent Test**: Create a federation with no subjects for the build cluster's issuer; any valid token from that issuer authenticates. Create a federation with the groups mapping `groups` and prefix `oidc:`; the identity includes `oidc:team-a`. Set `username` in claim mappings; creation is rejected naming the field.

### Implementation for User Story 4

- [X] T042 [US4] Accept any subject when `spec.subjects` is empty in `pkg/kubeapiserver/authenticator/federation/authenticator.go` (data-model.md: `WorkloadIdentityFederation.spec.subjects`, FR-004; depends on T023)
- [X] T043 [US4] Apply the groups and extra mappings in `pkg/kubeapiserver/authenticator/federation/authenticator.go` through the helpers exported in T017. Mapped groups carry the configured prefix and are added to the built-in groups (data-model.md: `WorkloadIdentityFederation.spec.claimMappings`; FR-006; depends on T017, T024)
- [X] T044 [US4] Add US4 unit tests in `pkg/kubeapiserver/authenticator/federation/authenticator_test.go`: empty subjects accept any subject, the `oidc:team-a` group appears, and the built-in groups remain (depends on T042, T043, T040)
- [X] T045 [US4] Add US4 integration tests in `test/integration/auth/workloadidentityfederation_test.go`: empty subjects with the build-cluster issuer authenticates (US4 AS1); the identity contains `oidc:team-a` and matches an existing `oidc:` RoleBinding (US4 AS2); username mapping is rejected with a message naming the field (US4 AS3; data-model.md: `WorkloadIdentityFederation.spec.claimMappings`; depends on T043, T041)

**Checkpoint**: User Stories 1 to 4 work independently.

---

## Phase 7: User Story 5 - Team diagnoses a failing issuer without API server logs (Priority: P2)

**Goal**: The federation's status shows what the API server received from the issuer and the recent subjects that authenticated.

**Independent Test**: Point a federation at a URL that returns a 302 to a login page. `IssuerReady` is `False` and the message has the URL, the status, and the body start. Fix the URL and the condition returns to `True`. After 25 subjects, the status lists the 20 most recent.

### Implementation for User Story 5

- [X] T046 [US5] Build `IssuerReady` messages in `pkg/controlplane/controller/workloadidentityfederation/controller.go`: fetched URL, final HTTP status after redirects, first 1 KiB of the body, or the connection or TLS error text. Reasons are `Discovered`, `FetchFailed`, `ParseFailed`, `TLSError`. Issuer bodies are untrusted and are not logged above debug (FR-021; spec Assumptions; contracts §2; depends on T021, T033)
- [X] T047 [P] [US5] Add message tests in `pkg/controlplane/controller/workloadidentityfederation/controller_test.go`: a 302 to a login page gives the URL, status, and body prefix (US5 AS1); an untrusted CA gives the TLS error (US5 AS2); a fixed URL returns the condition to `True` (depends on T046)
- [X] T048 [US5] Implement the recent-subject tracker in `pkg/kubeapiserver/authenticator/federation/subjects.go`: keep the 20 most recently seen distinct subjects with `lastSeen`, newest first; write to `status.recentSubjects` at most once per 60 s flush and only when the set changed (FR-022; research.md D6; data-model.md: `RecentSubject` rules; depends on T019)
- [X] T049 [P] [US5] Add tracker tests in `pkg/kubeapiserver/authenticator/federation/subjects_test.go`: 25 distinct subjects keep 20, subjects are distinct, a repeated request causes no status write, a flush happens only on change (depends on T048)
- [X] T050 [US5] Record successful authentications into the tracker from `pkg/kubeapiserver/authenticator/federation/authenticator.go` (FR-022; depends on T048, T034)
- [X] T051 [P] [US5] Add printer columns (Name, Issuer Ready, SA Found, Age) in `pkg/printers/internalversion/printers.go` (contracts §9; FR-025)
- [X] T052 [P] [US5] Add printer tests in `pkg/printers/internalversion/printers_test.go` (depends on T051)
- [X] T053 [US5] Show spec, conditions, and recent subjects in `kubectl describe` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` (FR-025; contracts §9)
- [X] T054 [US5] Add US5 integration tests in `test/integration/auth/workloadidentityfederation_test.go`: non-JSON issuer page gives `IssuerReady` `False` with the message parts (US5 AS1); TLS mismatch gives the TLS error (US5 AS2); 25 subjects show the 20 most recent (US5 AS3; depends on T046, T050, T045)

**Checkpoint**: User Stories 1 to 5 work independently.

---

## Phase 8: User Story 6 - Security reviews federated calls in audit and identity output (Priority: P3)

**Goal**: Federated calls are distinguishable in the audit log, and the identity output names the federation.

**Independent Test**: Make a federated request. The audit event has the ServiceAccount as user and the federation in extra data. `kubectl auth whoami` shows the federation in extra data.

### Implementation for User Story 6

- [X] T055 [US6] Add US6 integration test in `test/integration/auth/workloadidentityfederation_test.go` with an audit policy at `RequestResponse` for `serviceaccounts` and `workloadidentityfederations`. One federated request gives one event with `user.username` `system:serviceaccount:claims-api:deployer` and `user.extra` containing `claims-api/main-deploy` (FR-029; SC-006; US6 AS1; quickstart.md step 6; depends on T032)
- [X] T056 [P] [US6] Add a `kubectl auth whoami` output test in `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami_test.go` showing the federation key in extra data for a federated identity (FR-025; US6 AS2; contracts §9)

**Checkpoint**: All user stories are independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, verified-identity cache, performance measurement, and final verification

- [X] T057 [P] Implement the federation metrics in `pkg/kubeapiserver/authenticator/federation/metrics.go`: `apiserver_authentication_workload_identity_federation_attempts_total` (`result`: `success`, `cache_hit`, `no_match`, `invalid`), `..._issuer_fetches_total` and `..._issuer_fetch_duration_seconds` (`result`), and `..._cached_identities` gauge (FR-028; contracts §6; research.md D12)
- [X] T058 Wire the metrics into `authenticator.go` and `issuer.go` (depends on T057, T034, T019)
- [X] T059 Implement the verified-identity cache in `pkg/kubeapiserver/authenticator/federation/cache.go`. It stores only the derived identity, keyed by federation UID and generation, ServiceAccount UID and resourceVersion, issuer identity key, `sub`, `aud`, and the raw mapping-input claim values. TTL comes from `--authentication-federation-cache-ttl`; `0` disables it. Signature and time checks still run on every request, so the cache never authenticates a token on its own (FR-008, FR-016; data-model.md: Verified Identity Cache Entry; research.md D2; depends on T024, T011)
- [X] T060 [P] Add cache tests in `pkg/kubeapiserver/authenticator/federation/cache_test.go`: a cache hit still rejects a token with a bad signature or expired `exp`; differing group claims for the same subject get different identities; the entry is dropped when its federation or ServiceAccount changes (depends on T059)
- [X] T061 Wire the cache into `authenticator.go` after the signature and time checks, and remove entries on federation or ServiceAccount change (depends on T059, T058)
- [X] T062 [P] Write the SC-004 benchmark in `pkg/kubeapiserver/authenticator/federation/benchmark_test.go` at 1,000 requests per second, reporting p99 added latency (SC-004; quickstart.md step 5; depends on T061)
- [X] T063 Run the SC-003 revocation timing check over 100 trials in `test/integration/auth/workloadidentityfederation_test.go` and record the result (SC-003; depends on T036)
- [ ] T064 Run `make update` and then `make verify`. A second `make update` must show no diff (AGENTS.md; quickstart.md step 1; depends on all implementation tasks)
- [X] T065 [P] Check that every new `.go` file has the license header from `hack/boilerplate/boilerplate.go.txt` and that no `go.mod` or `go.work` change was made by hand (AGENTS.md constraints)
- [X] T066 Run the quickstart.md validation steps 2 to 6 and record the outcomes in `specs/001-workload-identity-federation/plan.md` next to the benchmark decision, following the fallback in spec Assumptions if the SC-004 budget is missed (depends on T062, T063, T064)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phase 3+)**: All depend on Foundational. P1 stories (US1, US2) go first; P2 (US3, US4, US5) and P3 (US6) follow in priority order.
- **Polish (Phase 9)**: Depends on the user stories it touches. The cache (T059 to T061) and benchmark (T062) depend on US1.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P1)**: Starts after US1's authenticator (T023) and wiring (T025). Revocation is enforced in the same authenticator.
- **US3 (P2)**: Starts after US2. Consent runs on the same authenticator path and the same controller.
- **US4 (P2)**: Starts after US1's identity derivation (T024). Independent of US2 and US3 at the logic level, but it shares the authenticator file.
- **US5 (P2)**: Starts after US2's controller work (T033). Independent of US3 and US4 at the logic level.
- **US6 (P3)**: Starts after US1's integration test (T032). Independent of other stories.

### Within Each User Story

- Tests and implementation for the same file are not parallel.
- Authenticator logic before the controller-side status in the same story.
- Integration tests last in each story, once the story's implementation is in.

### Parallel Opportunities

- Setup: T002 and T003 run in parallel with T001.
- Foundational: T010, T012, T016, T020 run in parallel with the work they test.
- US1: T026, T027, T028, T030, T031 touch separate files and run in parallel.
- US5: T047, T049, T051, T052 run in parallel with each other.
- Polish: T057, T060, T062, T065 run in parallel once their dependencies are done.

---

## Parallel Example: User Story 1

```bash
# Independent files, can run together after T023 and T024:
Task: "T026 Add RBAC aggregation labels in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"
Task: "T028 Implement kubectl create workloadidentityfederation in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go"
Task: "T031 Add authenticator unit tests in pkg/kubeapiserver/authenticator/federation/authenticator_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run T032 and quickstart.md step 3 (gate off and gate on)
5. Demo if ready

### Incremental Delivery

1. Setup and Foundational: resource served behind the gate, status written
2. US1: a pipeline authenticates with a federated token (MVP)
3. US2: revocation within 60 s and grace period
4. US3: cross-namespace consent
5. US4: cluster issuers and group mapping
6. US5: diagnostics and recent subjects
7. US6: audit and identity output
8. Polish: metrics, cache, benchmark, final verification

### Parallel Team Strategy

1. Team completes Setup and Foundational together.
2. Once US1 lands, one developer takes US2 and US3 (authenticator path), another takes US5 (controller and kubectl), and another takes US4 and US6.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- [Story] labels map each task to its user story for traceability.
- Each user story is independently completable and testable.
- Spec Success Criteria mapping: SC-001 (setup time) is covered by quickstart.md step 3 and is not a separate task. SC-002 by T032 and T036. SC-003 by T063. SC-004 by T062. SC-005 by T053 and the usability check, which is manual and out of scope for code tasks. SC-006 by T055. SC-007 by T041.
- Decision: `test/e2e/auth` is not generated. plan.md deferred the real-issuer e2e flow to this task list, but the integration tests in `test/integration/auth` cover every acceptance scenario, and no e2e auth suite exists in the repository. Add it as a follow-up if the release team asks for it.
- Decision: the verified-identity cache is in Polish (T059 to T061), not in US1. The authenticator is correct without it, and the cache is only needed if SC-004 cannot be met without it (plan.md; spec Assumptions).
- Commit after each task or logical group. Commit messages must not contain `@mentions`, `fixes #...`, or `Co-authored-by:`.

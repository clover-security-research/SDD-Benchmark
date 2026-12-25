---

description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan (R15) and quickstart require unit, integration and benchmark tests mapped to the FRs/SCs. Tests are meaningful per-requirement tests, not coverage filler.

**Organization**: Grouped by user story. Foundational work (types, storage, issuer fetch, engine skeleton) blocks all stories.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1..US8 from spec.md
- Paths are relative to the repo root.

## Repo rules that apply to every task

- Every new `.go` file starts with the license header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, generated clients/openapi/discovery. Run `make update`.
- Never edit `go.mod`/`go.work` or run `go mod tidy`. No new dependencies are planned (go-oidc is already vendored).
- Staging code must not import `k8s.io/kubernetes`; the engine takes interfaces and `pkg/` does the wiring.
- Field constraints live in `data-model.md`. Tasks cite `data-model.md` + `Entity.field` instead of copying rules. Entity is `WorkloadIdentityFederation` unless noted.

---

## Phase 1: Setup

**Purpose**: Gate and package scaffolding.

- [X] T001 Define the alpha, default-off `WorkloadIdentityFederation` gate in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` and register it in `pkg/features/kube_features.go` (research R12)
- [X] T002 [P] Create empty package skeletons with license headers: `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/doc.go`, `pkg/registry/authentication/workloadidentityfederation/doc.go`, `pkg/controlplane/controller/workloadidentityfederation/doc.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API type, storage, validation, shared issuer fetch, claim-mapping refactor, authenticator wiring. No story can start before this is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### API types and codegen

- [X] T003 Add `WorkloadIdentityFederation`, `WorkloadIdentityFederationList`, spec/status and nested types per `contracts/api-v1alpha1.md` in `staging/src/k8s.io/api/authentication/v1alpha1/types.go`; register in `register.go` (create if missing). Include the gen tags and `+genclient` markers.
- [X] T004 [P] Add internal types and registration in `pkg/apis/authentication/types.go` and `pkg/apis/authentication/register.go`
- [X] T005 Add defaulting (`serviceAccountRef.namespace` ← object namespace, per `data-model.md` `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`) in `pkg/apis/authentication/v1alpha1/defaults.go` and wire it in `register.go` there
- [X] T006 Run `make update` to generate deepcopy, conversion, protobuf, openapi, discovery, client-go clientset/informers/listers/applyconfigurations; commit generated output untouched. Verify with `make verify` subset (`hack/verify-codegen.sh`).

### Validation

- [X] T007 [P] Implement static spec validation in `pkg/apis/authentication/validation/validation.go` citing `data-model.md` for each of: `WorkloadIdentityFederation.spec.issuer.url`, `.spec.issuer.discoveryURL`, `.spec.issuer.certificateAuthority`, `.spec.audiences`, `.spec.subjects`, `.spec.serviceAccountRef.name`, `.spec.serviceAccountRef.namespace`, `.spec.claimValidationRules`. Task-specific addition: error text for subject patterns names the offending index.
- [X] T008 [P] Implement claim-mapping validation in `pkg/apis/authentication/validation/claimmappings.go` for `data-model.md` `WorkloadIdentityFederation.spec.claimMappings.groups` and `WorkloadIdentityFederation.spec.claimMappings.extra` (including static `system:` prefix rejection, A5) by adapting `CompileAndValidateJWTAuthenticator` with a fixed username expression (R2), so CEL errors are reported verbatim.
- [X] T009 [P] Add `status` validation in `pkg/apis/authentication/validation/validation.go` for `data-model.md` `WorkloadIdentityFederation.status.conditions`, `WorkloadIdentityFederation.status.recentSubjects` and `WorkloadIdentityFederation.status.federationCreator` (system-set only).
- [X] T010 [P] Table tests for T007–T009 in `pkg/apis/authentication/validation/validation_test.go` (subject patterns, audience bounds, CEL compile errors, reserved extra keys, reserved group prefix).

### OIDC refactor (FR-028)

- [X] T011 Refactor `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` to export (a) the issuer discovery/key-set/verifier and (b) the claim→groups/extra/validation-rule mapper from `jwtAuthenticator`, behaviour unchanged. Existing `oidc_test.go` must pass without edits.

### Issuer registry and safe fetch (shared by US1, US3, US6)

- [X] T012 [P] Implement connect-time IP policy in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/dialpolicy.go`: always deny loopback, link-local, unspecified, multicast; honour allow/deny CIDRs (deny wins); refusal text names the rule and echoes no response content (`contracts/operator-surface.md`, `contracts/issuer-fetch.md` item 6).
- [X] T013 [P] Implement the HTTP client builder in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/httpclient.go`: https-only, no env proxy, ≤5 redirects with per-hop scheme/host check, 10 s timeout, 1 MiB body caps, federation CA else system roots, egress lookup (Cluster for `.svc`/`.svc.cluster.local` only when the in-cluster option is on, ControlPlane otherwise; egress used only when lookup non-nil) (R8, FR-017).
- [X] T014 Implement the shared issuer registry in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/issuer.go`: keyed by `(url, discoveryURL, sha256(ca))`, ref-counted, one fetch loop per key (on first reference, every 10 min, on unknown `kid` via refuse-not-block rate limiter), keeps old keys after failed refresh, exposes last result. Depends on T011–T013.
- [X] T015 [P] Implement result-message formatting in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/message.go` for the three exhaustive failure forms in `contracts/issuer-fetch.md` (URL userinfo/query stripped, UTF-8 sanitized, body truncated to 1024 bytes).
- [X] T016 [P] Unit tests for T012–T015 in the same package: `dialpolicy_test.go` (metadata IP, loopback, rebind via resolver stub, CIDR precedence), `httpclient_test.go` (redirect to internal address refused, https-only, proxy env ignored, body cap), `issuer_test.go` (sharing, ref-count, flapping keeps keys), `message_test.go`.

### Storage, strategy, authenticator wiring

- [X] T017 Implement strategy and generic-registry storage (spec + `status` subresource) in `pkg/registry/authentication/workloadidentityfederation/strategy.go` and `storage/storage.go`; status strategy preserves spec and `data-model.md` `WorkloadIdentityFederation.status.federationCreator`; printer columns `ISSUER`, `SERVICEACCOUNT`, `READY`, `AGE` in `pkg/printers/internalversion/` (+ registration).
- [X] T018 Add the v1alpha1 storage map, shortname `wif`, and gate check in `pkg/registry/authentication/rest/storage_authentication.go`; pass the authorizer/config through `pkg/controlplane/instance.go`. Gate off ⇒ resource not served (R13).
- [X] T019 [P] Add operator options in `pkg/kubeapiserver/options/authentication.go` per `contracts/operator-surface.md`: `--workload-identity-federation-max-per-namespace` (≥1), `--workload-identity-federation-cache-ttl`, `--workload-identity-federation-allow-in-cluster-issuers`, `--workload-identity-federation-fetch-allow-cidrs`, `--workload-identity-federation-fetch-deny-cidrs`; error when set with the gate off; CIDR parse validation. Add options tests in `pkg/kubeapiserver/options/authentication_test.go`.
- [X] T020 Implement the engine core in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go`: interface-based inputs (federation lister/event source, ServiceAccountLister, `authorizer.Authorizer`, egress lookup), issuer-URL index ordered by creation time with deterministic tie-break, declines tokens until informers have synced. No claim evaluation yet.
- [X] T021 Wire the engine in `pkg/kubeapiserver/authenticator/config.go` as a second authenticator in an outer `tokenunion` **outside** `tokencache` and after webhook, only when the gate is on (R3); register federation informer wiring in `pkg/controlplane/apiserver/config.go`.
- [X] T022 [P] Add admin/edit/view rules for `workloadidentityfederations` (and `federate` on `serviceaccounts` for admin only), gated, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; refresh fixtures in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` via the repo's fixture update script (FR-026, R7).
- [X] T023 [P] Add metrics (the four in `contracts/operator-surface.md`, ALPHA, no issuer/subject/namespace labels) in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/metrics.go`; update `test/instrumentation/testdata/` stability list.

**Checkpoint**: Resource can be created with the gate on; engine is wired but authenticates nothing yet.

---

## Phase 3: User Story 1 - Trust a CI repository as a ServiceAccount (Priority: P1) 🎯 MVP

**Goal**: Valid token from a federated issuer authenticates as the referenced ServiceAccount.

**Independent Test**: Gate on; SA + RoleBinding + federation with test issuer and subject; valid token authenticates as the SA and is authorized only by its RBAC; invalid variants are rejected.

### Tests for User Story 1

- [X] T024 [P] [US1] Engine unit tests in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation_test.go`: acceptance, bad signature, expired, not-yet-valid beyond 60 s skew, wrong audience, wrong subject, empty subjects, missing `jti`, forged token with a known issuer/subject, first-match-wins ordering and skipping a failing federation (FR-009, FR-010, SC-005, SC-006).
- [X] T025 [P] [US1] Regression test that the ServiceAccount token authenticator rejects a federated-issuer token, in `pkg/serviceaccount/jwt_test.go` (FR-015, R4).
- [X] T026 [P] [US1] Integration test (US1 matrix, gate off ⇒ 404 and tokens rejected, operator authenticator precedence, SC-009) in `test/integration/apiserver/oidc/workloadidentityfederation_test.go` using an in-process OIDC issuer.

### Implementation for User Story 1

- [X] T027 [US1] Implement per-request verification in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go`: parse untrusted `iss`, candidate lookup, signature and `exp`/`nbf`/`iat` (60 s skew) via the shared issuer verifier, then audience (default `kubernetes.io/workload-identity` when `data-model.md` `WorkloadIdentityFederation.spec.audiences` is empty), subject prefix/exact matching per `data-model.md` `WorkloadIdentityFederation.spec.subjects`, and validation rules. No cached outcome may skip verification.
- [X] T028 [US1] Implement SA lookup per request through the lister and user construction in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/user.go`: username, UID, `system:serviceaccounts*`, `system:authenticated`, mapped groups/extra (non-reserved), `authentication.k8s.io/federation=<ns>/<name>`, `authentication.kubernetes.io/credential-id=JTI=<jti>` when `jti` exists (FR-011, FR-012, FR-013).
- [X] T029 [US1] Wire metrics (success, no_match, invalid) into the authenticate path in `federation.go`. Depends on T023, T027.
- [X] T030 [US1] Add the empty-subjects warning (A3) in `pkg/registry/authentication/workloadidentityfederation/strategy.go` via `WarningsOnCreate/Update`, with a strategy test in `strategy_test.go`.
- [X] T031 [US1] Verify TokenReview and `kubectl auth whoami` show the federation extra in `test/integration/auth/workloadidentityfederation_test.go` (FR-015); audit shows SA user and extras.

**Checkpoint**: MVP works end to end for same-namespace federations.

---

## Phase 4: User Story 2 - Revoke access quickly (Priority: P1)

**Goal**: Federation delete/update or SA delete ends access within 60 s, including cached evaluations.

**Independent Test**: Authenticate, delete the federation (separately the SA), confirm rejection ≤ 60 s.

### Tests for User Story 2

- [X] T032 [P] [US2] Cache unit tests in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/cache_test.go`: entry never outlives token `exp`; TTL cap; purge on federation update/delete and SA delete; SA recreation with new UID is not served; key change when any non-volatile claim changes; LRU eviction at 10 000; cache consulted only after verification (FR-023, A2).
- [X] T033 [P] [US2] Integration revocation tests (federation delete, SA delete and recreate, spec update re-evaluated, all ≤ 60 s) in `test/integration/apiserver/oidc/workloadidentityfederation_test.go`.

### Implementation for User Story 2

- [X] T034 [US2] Implement the claim-evaluation cache in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/cache.go`: key `(federation UID, resourceVersion, SA UID, claimsHash)` where `claimsHash` excludes `exp`,`nbf`,`iat`,`jti`; expiry `min(TTL, token exp)`; LRU 10 000 (see `data-model.md` verified-identity cache entry).
- [X] T035 [US2] Subscribe to federation and ServiceAccount informer events in `federation.go` to rebuild the index and purge cache by federation UID / SA UID; release issuer ref-count on delete (R6).
- [X] T036 [US2] Use the cache in the authenticate path after verification and record `cache_hit`; add cache-size gauge updates. Depends on T034.
- [X] T037 [P] [US2] Write `BenchmarkFederatedAuthenticate` (90% repeated subjects, 1 000 req/s, report p99) in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/benchmark_test.go` (FR-025, SC-003). Record the result in the PR; a miss reopens the budget, not verification (A2).

**Checkpoint**: US1 + US2 hold together.

---

## Phase 5: User Story 3 - See why an issuer is not working (Priority: P1)

**Goal**: `describe` shows spec, conditions and recent subjects with actionable issuer errors.

**Independent Test**: Captive-portal 200, 502, bad-cert issuers each yield a distinct `IssuerReady=False` message; missing SA ⇒ `ServiceAccountFound=False`.

### Tests for User Story 3

- [X] T038 [P] [US3] Controller unit tests in `pkg/controlplane/controller/workloadidentityfederation/controller_test.go`: fan-out to all federations sharing an issuer key, condition on change only, deterministic messages, write limiting ≤ 1 per federation per 60 s, merge-on-flush of `recentSubjects` (newest wins, cap 20), only fully authenticated subjects recorded.
- [X] T039 [P] [US3] Integration test for the three issuer failure modes and recentSubjects in `test/integration/apiserver/oidc/workloadidentityfederation_test.go`.

### Implementation for User Story 3

- [X] T040 [US3] Add subject recording (LRU 20 per federation, subject truncated to 256 chars) behind a narrow interface in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/subjects.go`, called only after successful authentication (R10).
- [X] T041 [US3] Implement the status writer in `pkg/controlplane/controller/workloadidentityfederation/controller.go`: server-side-apply to the `status` subresource under a fixed field manager, `IssuerReady` (reason `Fetched` on success) from issuer results, `ServiceAccountFound`, `recentSubjects` flush per T040 for `data-model.md` `WorkloadIdentityFederation.status.conditions` and `WorkloadIdentityFederation.status.recentSubjects`.
- [X] T042 [US3] Register the controller as a post-start hook with the loopback client in `pkg/controlplane/apiserver/config.go`, gate-guarded.
- [X] T043 [P] [US3] Add the describer for `WorkloadIdentityFederation` (Spec, Conditions, Recent Subjects, Events per `contracts/kubectl.md`) in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with a test in `describe_test.go`; register it in the describer map.

**Checkpoint**: Failures are diagnosable from `describe` alone.

---

## Phase 6: User Story 4 - Central CI platform deploys into product namespaces (Priority: P2)

**Goal**: Cross-namespace refs require consent from the target namespace, checked at write and at use.

**Independent Test**: With admin only in `ci-system`, creating a federation for `team-a/deployer` is rejected until `team-a` grants `federate`; revoke ⇒ rejected ≤ 60 s.

### Tests for User Story 4

- [X] T044 [P] [US4] Registry tests in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go`: forbidden message form from `contracts/api-v1alpha1.md`; creator stamping on create and spec-changing update; client-supplied `data-model.md` `WorkloadIdentityFederation.status.federationCreator` ignored on every verb; same-namespace needs no permission.
- [X] T045 [P] [US4] Engine consent tests in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/consent_test.go`: use-time check as recorded creator, 30 s cache keyed by `(federation UID, resourceVersion, SA UID)`, revoke lands < 60 s.
- [X] T046 [P] [US4] Integration consent matrix (reject → grant → accept → revoke → reject ≤ 60 s; SC-007) in `test/integration/auth/workloadidentityfederation_test.go`.

### Implementation for User Story 4

- [X] T047 [US4] Implement write-time consent and creator stamping in the registry (`pkg/registry/authentication/workloadidentityfederation/strategy.go`, `consent.go`) using the request user and the authorizer for `federate` on `serviceaccounts/<name>` in the target namespace; maintain `data-model.md` `WorkloadIdentityFederation.status.federationCreator`.
- [X] T048 [US4] Implement use-time consent in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/consent.go` and call it from the authenticate path for cross-namespace refs; deny ⇒ try next candidate.
- [X] T049 [US4] Pass the authorizer into storage and the engine in `pkg/registry/authentication/rest/storage_authentication.go` and `pkg/kubeapiserver/authenticator/config.go`.

**Checkpoint**: Cross-namespace trust requires target-namespace consent.

---

## Phase 7: User Story 5 - Map issuer claims to groups and extra (Priority: P2)

**Goal**: Group/extra mappings and validation rules behave as in the authentication config, with reserved values blocked.

**Independent Test**: Federation with claim+prefix and expression group mappings and a validation rule yields expected groups/extra and rejects when the rule fails.

### Tests for User Story 5

- [X] T050 [P] [US5] Mapping tests in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/mapping_test.go`: claim+prefix and expression groups, extra, failing validation rule ⇒ no match (later federation still tried), `system:` groups dropped at request time, reserved extra keys cannot override federation/credential-id extras (FR-013, SC-006).
- [X] T051 [P] [US5] Integration test for mappings and reserved values in `test/integration/apiserver/oidc/workloadidentityfederation_test.go`.

### Implementation for User Story 5

- [X] T052 [US5] Apply the exported claim mapper (T011) in the authenticate path in `federation.go`/`user.go`, populate cache values with post-filter groups/extra, and drop reserved values at request time (A5). Constraints come from `data-model.md` `WorkloadIdentityFederation.spec.claimMappings.groups`, `WorkloadIdentityFederation.spec.claimMappings.extra` and `WorkloadIdentityFederation.spec.claimValidationRules`.

**Checkpoint**: Existing `oidc:` group RoleBindings apply to pipelines.

---

## Phase 8: User Story 6 - Cluster-to-cluster trust (Priority: P2)

**Goal**: Internal, private-CA and redirecting issuers work, while unsafe destinations are refused.

**Independent Test**: Federate a second test cluster's issuer with a custom CA; a token from it authenticates; metadata/loopback/rebind/redirect-to-internal fetches are refused.

### Tests for User Story 6

- [X] T053 [P] [US6] Integration tests: custom CA, redirect followed, unknown `kid` refresh (rate-limited), `.svc` refused by default and allowed with the flag, SSRF refusals (metadata IP, loopback, DNS rebind, redirect to internal) in `test/integration/apiserver/oidc/workloadidentityfederation_test.go`.

### Implementation for User Story 6

- [X] T054 [US6] Reject federations whose `data-model.md` `WorkloadIdentityFederation.spec.issuer.url` equals a `--service-account-issuer` value or an operator JWT issuer, via an option passed to validation (`pkg/apis/authentication/validation/validation.go`, `pkg/registry/authentication/workloadidentityfederation/strategy.go`, wiring in `pkg/registry/authentication/rest/storage_authentication.go`) (R4).
- [X] T055 [US6] Wire operator fetch options (allow/deny CIDRs, in-cluster toggle) and the egress lookup from `pkg/kubeapiserver/options/authentication.go` through `pkg/kubeapiserver/authenticator/config.go` into the engine's HTTP client builder (T013).
- [X] T056 [US6] Ensure unknown-`kid` refresh path in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/issuer.go` retries once after a rate-limited refresh before rejecting, with a unit test in `issuer_test.go`.

**Checkpoint**: Cluster-to-cluster trust works under the fetch policy.

---

## Phase 9: User Story 7 - Same workflow against every cluster (Priority: P2)

**Goal**: Default audience semantics.

**Independent Test**: No-audience federations on two clusters accept the same default-audience token; a custom-audience federation rejects it.

### Tests for User Story 7

- [X] T057 [P] [US7] Audience tests (default only when empty; default rejected when custom list omits it) added to `federation_test.go` and the integration file `test/integration/apiserver/oidc/workloadidentityfederation_test.go`.

### Implementation for User Story 7

- [X] T058 [US7] Confirm candidate filtering by audience in the index lookup (FR-009) in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/federation.go` matches `data-model.md` `WorkloadIdentityFederation.spec.audiences` semantics; fix any gap found by T057.

**Checkpoint**: Audience rules verified.

---

## Phase 10: User Story 8 - Quick creation and operator control (Priority: P3)

**Goal**: One-command creation with `kubectl create wif`; per-namespace cap.

**Independent Test**: Dry-run output equals hand-written YAML; cap of 2 rejects the third create.

### Tests for User Story 8

- [X] T059 [P] [US8] Command tests in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go`: `github`/`gitlab` expansion, `--subject` required error text from `contracts/kubectl.md`, `name` vs `namespace/name`, repeatable/comma-separated flags, dry-run output equals expected YAML.
- [X] T060 [P] [US8] Cap tests in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go` and an integration case (cap 2, third create rejected with the message in `contracts/api-v1alpha1.md`).

### Implementation for User Story 8

- [X] T061 [US8] Implement `kubectl create workloadidentityfederation` (alias `wif`) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` and register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`.
- [X] T062 [US8] Implement the per-namespace cap in the registry create path (`pkg/registry/authentication/workloadidentityfederation/storage/storage.go`) using the T019 option; note the soft-cap race in a code comment explaining why it is accepted.
- [X] T063 [P] [US8] Add a `kubectl auth whoami` test showing the federation extra in `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami_test.go` (no production code change expected).

**Checkpoint**: All stories functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T064 [P] Gate-off equivalence test comparing the authenticator chain with the gate off to a build without the feature, in `pkg/kubeapiserver/authenticator/config_test.go` (SC-009, R13).
- [X] T065 [P] Confirm existing `oidc_test.go` and `tokencache` tests pass unchanged (FR-028): `make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/...` and `./staging/src/k8s.io/apiserver/pkg/authentication/token/cache/...`.
- [X] T066 Run `make update` and confirm only intended generated files changed (openapi, discovery, feature list, bootstrap fixtures, metrics list).
- [X] T067 Run the quickstart validation (`specs/001-workload-identity-federation/quickstart.md` sections 1, 2, 4) and record the benchmark result.
- [X] T068 Run `make verify` and fix findings (boilerplate, import restrictions, gofmt, API lint).
- [X] T069 Add a note to the PR/KEP follow-up list: SIG Auth sign-off on `federate` (A1) and the KEP (A10). Human action; no code.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (11)**.
- Inside Phase 2: T003 → T004/T005 → T006 (codegen) → T017/T018. T011 → T014. T012, T013, T015 are parallel → T014 → T020 → T021.

### User Story Dependencies

- **US1 (P1)**: after Phase 2. MVP.
- **US2 (P1)**: after US1 (adds cache and event purging to the same engine files).
- **US3 (P1)**: after Phase 2; independent of US2. Subject recording (T040) hooks into the US1 authenticate path.
- **US4 (P2)**: after US1 (needs the authenticate path and authorizer wiring).
- **US5 (P2)**: after US1 (T011 provides the mapper; T052 touches `federation.go`).
- **US6 (P2)**: after Phase 2; integration tests need US1.
- **US7 (P2)**: after US1.
- **US8 (P3)**: after Phase 2 (kubectl and cap are independent of the engine); T062 needs T019.

### Within Each Story

Tests are written first and should fail before implementation. Models → strategy/registry → engine → wiring.

### Parallel Opportunities

- Phase 2: T004, T007–T010, T012, T013, T015, T016, T019, T022, T023 once their prerequisites are met.
- After Phase 2: US3 (T038–T043), US6 (T053–T056) and US8 (T059–T063) can be staffed in parallel with US1; they touch different packages except for the shared `federation.go` and integration test file.
- Tasks that edit `federation.go` (T020, T027, T035, T036, T048, T052, T058) and the shared integration file are sequential.

### Parallel Example: Phase 2 fetch layer

```text
Task: "Connect-time IP policy in federation/dialpolicy.go"            (T012)
Task: "HTTP client builder in federation/httpclient.go"               (T013)
Task: "Result-message formatting in federation/message.go"            (T015)
```

---

## Implementation Strategy

### MVP First (US1)

1. Phase 1 and Phase 2 (including codegen and the OIDC refactor).
2. Phase 3 (US1). Stop and validate with T024–T026.
3. Add US2 immediately: a trust mechanism without 60 s revocation should not ship (both are P1).

### Incremental Delivery

US3 (diagnostics) → US4 (consent) → US5 (mappings) → US6 (fetch policy tests/wiring) → US7 → US8. Each ends at its checkpoint with tests green and `make verify` clean for touched packages.

---

## Notes

- Total: 69 tasks. Per phase: Setup 2, Foundational 21, US1 8, US2 6, US3 6, US4 6, US5 3, US6 4, US7 2, US8 5, Polish 6.
- Benchmark result (T037) decides whether the 2 ms budget holds; verification is never relaxed.
- Alpha: API may change incompatibly. Commit after each task or logical group, squashing fixups into the commits they fix.

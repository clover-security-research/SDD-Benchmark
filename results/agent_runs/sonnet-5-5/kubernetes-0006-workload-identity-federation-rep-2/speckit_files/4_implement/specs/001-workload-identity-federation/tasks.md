---

description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Testing section and SC-001..SC-007 require unit, integration, benchmark and golden-file tests, and the repo requires tests with code. Tests are listed before the implementation they cover and should fail first.

**Organization**: Grouped by user story. Stories US1 to US8 follow spec.md priorities.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1..US8, user story phases only
- Field constraints are cited as `data-model.md` `Entity.field`; the canonical rule lives there and is not restated.

## Conventions (apply to every task)

- Every new `.go` file starts with the license header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, openapi, clientsets or golden fixtures. Run `make update` (T006, and again where noted).
- No new modules: do not touch `go.mod`/`go.work`, never run `go mod tidy`.
- Staging never imports `k8s.io/kubernetes`. Code that needs kube informers or feature gates lives under `pkg/`.
- Comments explain why, not what. Error messages are actionable and specific.
- Paths are relative to the repo root. `$FEAT` = `pkg/kubeapiserver/authenticator/federation`.

---

## Phase 1: Setup

**Purpose**: Gate and package skeletons.

- [X] T001 Add the `WorkloadIdentityFederation` feature gate (Alpha, since 1.38, default false) to `pkg/features/kube_features.go` and the versioned gate list `pkg/features/versioned_kube_features.go` (research R-15).
- [X] T002 [P] Create package skeletons with `doc.go` (license header, package comment) for `pkg/kubeapiserver/authenticator/federation/`, `pkg/kubeapiserver/authenticator/federation/issuer/`, `pkg/registry/authentication/workloadidentityfederation/`, `pkg/controlplane/controller/workloadidentityfederation/` and `test/integration/apiserver/federation/`.

---

## Phase 2: Foundational (blocks all user stories)

**Purpose**: API type, serving wiring, and the shared OIDC extraction every story builds on.

**⚠️ CRITICAL**: No user story work starts until this phase is complete.

- [X] T003 Add `WorkloadIdentityFederation`, `WorkloadIdentityFederationList`, spec, status and `recentSubjects` types with `+genclient`, `+k8s:` tags and `status` subresource markers to `staging/src/k8s.io/api/authentication/v1alpha1/types.go`; register them in `staging/src/k8s.io/api/authentication/v1alpha1/register.go`. Fields follow `data-model.md` `WorkloadIdentityFederation.spec.*` and `WorkloadIdentityFederation.status.*`; there is no username or UID field (FR-006). Reuse the claim-mapping shapes from the apiserver authentication config for `claimMappings.groups`, `claimMappings.extra[]` and `claimValidationRules[]`.
- [X] T004 Add the matching internal types to `pkg/apis/authentication/types.go` and `pkg/apis/authentication/register.go`; wire v1alpha1 conversion and defaults in `pkg/apis/authentication/v1alpha1/` and install it in `pkg/apis/authentication/install/install.go`; add fuzzer funcs in `pkg/apis/authentication/fuzzer/` if the roundtrip test needs them. Depends on T003.
- [X] T005 [P] Export a reusable claims-mapper type from `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` (new file `claimsmapper.go` in the same package) covering CEL group/extra mapping, claim validation rules and credential-ID extraction; refactor `jwtAuthenticator.AuthenticateToken` to call it with no behaviour change (research R-2). Username and UID mapping are not exposed. The existing `oidc_test.go` must pass untouched.
- [X] T006 [P] Export the mapping/validation-rule expression validators from `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go` so WIF validation can call them (research R-2); keep existing callers and tests green.
- [X] T007 Run `make update` to generate deepcopy, conversion, protobuf, openapi, clientset/informers/listers and applyconfigurations for the new type. Commit generated output as produced. Depends on T003, T004.
- [X] T008 Serve v1alpha1 from `pkg/registry/authentication/rest/storage_authentication.go`: add a `v1alpha1Storage` map and register the version only when the gate is on and `authentication.k8s.io/v1alpha1` is enabled (research R-15). Resource storage is filled in by T014. Depends on T001, T004.
- [X] T009 [P] Write a discovery test in `pkg/registry/authentication/rest/storage_authentication_test.go` asserting that with the gate off the group's discovery output is unchanged and v1alpha1 is absent (SC-007, FR-001).
- [X] T010 [P] Add API roundtrip/fuzz coverage for the new kind in `pkg/api/testing/serialization_test.go` (and any `pkg/apis/authentication/v1alpha1` roundtrip test). Depends on T007.

**Checkpoint**: Type compiles and round-trips, the OIDC refactor is green, gate wiring exists.

---

## Phase 3: User Story 1 - Namespace admin trusts a CI repository (Priority: P1) 🎯 MVP

**Goal**: Create a same-namespace federation and authenticate a valid token as the ServiceAccount; reject everything else.

**Independent Test**: With a fake issuer, create ServiceAccount + RoleBinding + federation; a valid token is authorized as the ServiceAccount; wrong subject, audience, signature or expired token returns 401 (SC-004).

### Tests for User Story 1

- [X] T011 [P] [US1] Validation tests in `pkg/apis/authentication/validation/workloadidentityfederation_test.go` for `data-model.md` `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.issuer.discoveryURL`, `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `WorkloadIdentityFederation.spec.audiences`, `WorkloadIdentityFederation.spec.subjects`, `WorkloadIdentityFederation.spec.serviceAccountRef.name` and `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`. Assert the error texts in `contracts/api-workloadidentityfederation.md` and update ratcheting.
- [X] T012 [P] [US1] Strategy tests in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go`: namespaced, status reset on create, spec/status split between main and `/status` strategies, `serviceAccountRef.namespace` defaulting on create.
- [X] T013 [P] [US1] Authenticator unit tests in `$FEAT/authenticator_test.go`: valid token yields the identity in `data-model.md` "Resulting identity" (name, UID from lister, groups, federation extra, credential-ID extra, no `jti` case); rejects bad signature, expired/`nbf`/`iat` outside 60 s skew, wrong audience, default audience accepted with empty `audiences`, non-matching subject, exact and trailing-`*` and bare-`*` subjects, forged payload with a known subject and unsigned token; returns no opinion for unknown issuer with zero outbound calls; multiple federations ordered by creation time, namespace, name (FR-010); `Response.Audiences` set to the matched audiences (research R-1).
- [X] T061 [P] [US1] Issuer manager tests in `$FEAT/issuer/manager_test.go`: sharing by key `(url, discoveryURL, sha256(CA))` per `data-model.md` Issuer, ref-counting and removal, previous keys kept after failed refresh, unknown-`kid` refresh rate-limited, 1 MiB body cap, 10-minute refresh.

### Implementation for User Story 1

- [X] T014 [US1] Implement validation in `pkg/apis/authentication/validation/workloadidentityfederation.go` for `data-model.md` `WorkloadIdentityFederation.spec.issuer.url`, `.spec.issuer.discoveryURL`, `.spec.issuer.certificateAuthority`, `.spec.audiences`, `.spec.subjects` and `.spec.serviceAccountRef.name` / `.spec.serviceAccountRef.namespace`, plus `ValidateUpdate` and status validation. Error texts match `contracts/api-workloadidentityfederation.md`. Depends on T004.
- [X] T015 [US1] Implement the registry: `pkg/registry/authentication/workloadidentityfederation/strategy.go` (main + status strategy, table convertor with printer columns) and `storage/storage.go` (REST + status REST, short name `wif`). Wire into `pkg/registry/authentication/rest/storage_authentication.go`. Depends on T008, T014.
- [X] T016 [P] [US1] Implement the SSRF-safe HTTP client in `$FEAT/issuer/policy.go`: `DialContext` that resolves, checks every IP against the deny set, then dials the checked IP; https-only `CheckRedirect` that re-applies the policy (research R-7, FR-021, FR-022). Policy options (denied/allowed CIDRs, cluster services) come from a struct filled in T035; built-in defaults here. Tests in `$FEAT/issuer/policy_test.go` (loopback, link-local, 169.254.169.254, fd00:ec2::254, DNS rebinding, redirect to denied host, metadata never exemptable).
- [X] T017 [US1] Implement the shared issuer manager in `$FEAT/issuer/manager.go` and `fetcher.go`: entries keyed per `data-model.md` Issuer, go-oidc discovery plus `RemoteKeySet`, 10-minute refresh, rate-limited unknown-`kid` refresh, `io.LimitReader` 1 MiB, ref-counting API (`Acquire`/`Release`), lookup by issuer URL, and last-result recording. Uses `policy.go` and the CA from `data-model.md` `WorkloadIdentityFederation.spec.issuer.certificateAuthority`. Make T061 pass. Depends on T016.
- [X] T018 [US1] Implement the federation index in `$FEAT/index.go`: informer handlers over WIF objects maintaining `byIssuerURL` sorted by `(creationTimestamp, namespace, name)` and calling manager `Acquire`/`Release`. Depends on T017.
- [X] T019 [US1] Implement the authenticator in `$FEAT/authenticator.go` (`authenticator.Token`): extract untrusted `iss`, look up the manager, verify signature and time window (60 s skew), then per candidate check audience, subject, ServiceAccount existence from the lister and claim rules via the claims mapper from T005; build the user per `data-model.md` "Resulting identity". Reads listers on every request; no ServiceAccount or consent caching (research R-3, R-4). Generic failure only, details at V(4). Make T013 pass. Depends on T005, T018.
- [X] T020 [US1] Wire the authenticator last in `pkg/kubeapiserver/authenticator/config.go` (`Config.New`, after every token authenticator including webhook) when the gate is on, and build listers and clients in `BuiltInAuthenticationOptions.ApplyTo` in `pkg/kubeapiserver/options/authentication.go`. Add tests in `pkg/kubeapiserver/authenticator/config_test.go` that the gate-off authenticator chain is identical (SC-007). Depends on T019.
- [X] T021 [P] [US1] Metrics in `$FEAT/metrics.go` per `contracts/metrics.md` (`apiserver_federation_authentication_total`, `apiserver_federation_issuer_fetch_total`, `apiserver_federation_issuer_fetch_duration_seconds`, `apiserver_federation_cache_entries`), ALPHA stability, no subject/token labels; record from T017 and T019. Test with `component-base/metrics/testutil`.
- [X] T022 [US1] Integration test in `test/integration/apiserver/federation/federation_test.go` with a fake OIDC issuer (modelled on `test/integration/apiserver/oidc`): the full US1 scenarios 1 to 4, and a RoleBinding-based authorization check. Include gate-off behaviour (resource absent, token 401; US7 s1). Depends on T020.

**Checkpoint**: US1 delivers the MVP; works end to end by `kubectl apply` of a YAML.

---

## Phase 4: User Story 2 - Revocation and resilience (Priority: P1)

**Goal**: Deleting or changing a federation, or deleting the ServiceAccount, ends access within 60 s; recreated ServiceAccounts get the new UID.

**Independent Test**: Authenticate, delete the federation (then separately the ServiceAccount), and see 401 within 60 s; recreate the ServiceAccount and see the new UID.

- [X] T023 [P] [US2] Unit tests in `$FEAT/authenticator_test.go` (separate test functions): federation deleted, spec changed (subjects/audiences/issuer), ServiceAccount deleted, ServiceAccount recreated with a new UID (US2 s3), issuer unreachable after prior success keeps verifying with old keys.
- [X] T024 [US2] Implement the mapping cache in `$FEAT/cache.go`, keyed `(federation UID, generation, sha256(payload))`, expiry `min(configured TTL, exp − now)`, read only after signature and time verification succeeded, size reported through `apiserver_federation_cache_entries`; TTL 0 disables (FR-011, FR-020). Use it from T019's mapping path and count `cache_hit`. Tests in `$FEAT/cache_test.go`: changed claim is a miss, spec generation change is a miss, expired token never served, never consulted before verification.
- [X] T025 [US2] Integration test in `test/integration/apiserver/federation/revocation_test.go`: delete federation, delete ServiceAccount, change subjects; each yields 401 within 60 s (SC-002), plus SA recreation UID check.

**Checkpoint**: US1 and US2 independently verified.

---

## Phase 5: User Story 3 - Debug a failing issuer from the object (Priority: P1)

**Goal**: Status conditions carry the cause of every issuer failure; recent subjects are visible; `kubectl describe wif` shows it.

**Independent Test**: Issuers returning HTML 502, non-JSON, unreachable, bad TLS and a denied host each yield a distinct `IssuerReady=False` message.

### Tests for User Story 3

- [X] T026 [P] [US3] Fetch-failure tests in `$FEAT/issuer/fetcher_test.go`: message format `fetching <url>: HTTP <code>: <excerpt>`, ≤1 KiB excerpt, control-char sanitising, valid-UTF-8 truncation, excerpt only from a permitted host, dial/TLS error text, policy refusal names the matched rule (research R-8, FR-023).
- [X] T027 [P] [US3] Status controller tests in `pkg/controlplane/controller/workloadidentityfederation/controller_test.go`: conditions per `data-model.md` "Condition states", deterministic messages, no write when unchanged, `lastTransitionTime` preserved, shared issuer shows the same result for every federation (US3 s3), `recentSubjects` ≤20 newest first, merge by max `lastSeen`, flush ≤1 per 30 s per federation, `RetryOnConflict`.
- [X] T028 [P] [US3] Describer test in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go` for the WIF describer.

### Implementation for User Story 3

- [X] T029 [US3] Add failure recording and sanitising to `$FEAT/issuer/fetcher.go` (response recorder, host-permitted check, sanitiser); expose `lastResult` from the manager. Depends on T017; make T026 pass.
- [X] T030 [US3] Record observed subjects from the authenticator on success into an in-memory per-federation recent-subject tracker in `$FEAT/recent.go`, exposed to the controller (`data-model.md` `WorkloadIdentityFederation.status.recentSubjects[]`). Depends on T019.
- [X] T031 [US3] Implement the status controller in `pkg/controlplane/controller/workloadidentityfederation/controller.go` computing `IssuerReady`, `ServiceAccountFound` and `ConsentGranted` per `data-model.md` `WorkloadIdentityFederation.status.conditions[]` and flushing `data-model.md` `WorkloadIdentityFederation.status.recentSubjects[]` through the `/status` subresource; runs on every API server (research R-9). Register as a post-start hook in `pkg/controlplane/instance.go` when the gate is on. Depends on T015, T029, T030; make T027 pass.
- [X] T032 [US3] Add the WIF describer to `staging/src/k8s.io/kubectl/pkg/describe/describe.go` (metadata, spec, conditions with reason and message, recent subjects with last seen). Make T028 pass.
- [X] T033 [US3] Integration test in `test/integration/apiserver/federation/status_test.go` for the five failure types (SC-005), shared-issuer parity, and `recentSubjects` population.

**Checkpoint**: Issuer failures are diagnosable from the object alone.

---

## Phase 6: User Story 4 - Central CI platform, cross-namespace consent (Priority: P2)

**Goal**: A federation in namespace A can act as a ServiceAccount in B only when B's ServiceAccount consents.

**Independent Test**: Cross-namespace reference returns 401 until the ServiceAccount is annotated; works after; 401 again within 60 s after removal.

- [X] T034 [P] [US4] Consent unit tests in `$FEAT/consent_test.go`: same-namespace needs none (US4 s4), cross-namespace requires an exact `<namespace>/<name>` entry in `authentication.k8s.io/allowed-federations`, no wildcards, whitespace tolerance, withdrawal effective on next request, `serviceAccountRef.namespace` equal to the federation namespace treated as same-namespace (`data-model.md` `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`).
- [X] T035 [US4] Implement `$FEAT/consent.go` and call it in the authenticator before accepting a federation (reads the ServiceAccount lister on every request); set `ConsentGranted` message naming the annotation and value to add in the controller (`ConsentMissing`). Depends on T019, T031; make T034 pass.
- [X] T036 [US4] Integration test in `test/integration/apiserver/federation/consent_test.go`: `ci-system` → `team-a/deployer` per US4 s1 to s3 and the SC-006 negative case.

---

## Phase 7: User Story 5 - Cluster-to-cluster trust (Priority: P2)

**Goal**: Issuers with a private CA and permitted redirects work; any-subject trust is explicit.

**Independent Test**: A fake issuer with a custom CA authenticates through a federation that supplies that CA and `subjects: ["*"]`.

- [X] T037 [P] [US5] Tests in `$FEAT/issuer/manager_test.go` (new test functions): federation CA used instead of system roots, same URL with different CA gets a separate entry, https redirect followed and non-https refused.
- [X] T038 [US5] Ensure the HTTP client in `$FEAT/issuer/fetcher.go` applies `data-model.md` `WorkloadIdentityFederation.spec.issuer.certificateAuthority` as the only root set and honours `data-model.md` `WorkloadIdentityFederation.spec.issuer.discoveryURL`; add the egress-selector/cluster path for allowed in-cluster Service hosts (research R-7). Make T037 pass.
- [X] T039 [US5] Integration test in `test/integration/apiserver/federation/clusterissuer_test.go`: custom CA, bare `*` subject, redirect.

---

## Phase 8: User Story 6 - Map issuer claims to groups (Priority: P2)

**Goal**: Group and extra mappings with admission and runtime policy; validation rules enforced.

**Independent Test**: A mapping inside an allowed prefix yields the group; `system:` and out-of-list groups are rejected at create or fail authentication; reserved extra keys rejected.

- [X] T040 [P] [US6] Validation tests in `pkg/apis/authentication/validation/workloadidentityfederation_test.go` (new test functions) for `data-model.md` `WorkloadIdentityFederation.spec.claimMappings.groups`, `WorkloadIdentityFederation.spec.claimMappings.extra[]` and `WorkloadIdentityFederation.spec.claimValidationRules[]`: CEL compile errors, static `system:` prefix, empty allow-list rejects any group mapping (message in the contract), reserved extra domains.
- [X] T041 [P] [US6] Authenticator tests in `$FEAT/authenticator_test.go` (new test functions): mapped groups appear, runtime `system:` or off-list group fails authentication, reserved extra key fails, failing validation rule rejects, federation/credential-ID extras overwrite any mapped key (FR-012, FR-013).
- [X] T042 [US6] Extend `pkg/apis/authentication/validation/workloadidentityfederation.go` for `data-model.md` `WorkloadIdentityFederation.spec.claimMappings.groups`, `.spec.claimMappings.extra[]` and `.spec.claimValidationRules[]`, using the exported validators from T006. The allowed prefix list is passed in by the strategy (set up in T046). Depends on T006, T014.
- [X] T043 [US6] Apply the claims mapper in `$FEAT/authenticator.go` with the runtime group-prefix and extra-domain checks, compiling CEL once per federation generation and sharing the environment across an issuer (research R-5, R-11). Depends on T019, T024; make T041 pass.
- [X] T044 [US6] Integration test in `test/integration/apiserver/federation/mapping_test.go` covering US6 s1 to s4.

---

## Phase 9: User Story 7 - Operator control and coexistence (Priority: P2)

**Goal**: Flags for limit, cache TTL, group prefixes and issuer policy; precedence and own-issuer exclusion.

**Independent Test**: Run with the flags set and verify limits, deny rules, precedence, and metrics.

- [X] T045 [P] [US7] Flag tests in `pkg/kubeapiserver/options/authentication_test.go`: defaults and validation per `contracts/operator-flags.md` (`0` max rejected, `system:` prefix rejected, CIDR parse errors name the flag and value).
- [X] T046 [US7] Add the six flags to `pkg/kubeapiserver/options/authentication.go` (`AddFlags`, `Validate`, `ApplyTo`) and pass the values to the strategy (limit, prefixes), the authenticator (TTL) and the issuer policy (CIDRs, cluster services). Document in the flag help that they are inert unless the gate is on. Make T045 pass.
- [X] T047 [P] [US7] Tests for the per-namespace limit in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go` (new test functions): message text from `contracts/api-workloadidentityfederation.md`, limit via `BeginCreate`, updates not counted.
- [X] T048 [US7] Enforce the per-namespace limit in the registry (`BeginCreate`/`Validate` path in `strategy.go`, using a limited `List` from storage per research R-12). Make T047 pass.
- [X] T049 [P] [US7] Own-issuer and operator-issuer exclusion tests (FR-016, US7 s3) in `$FEAT/authenticator_test.go` and `$FEAT/issuer/manager_test.go` (new test functions), plus a test that federated tokens are rejected by the built-in ServiceAccount authenticator (FR-017).
- [X] T050 [US7] Implement the exclusion: collect `ServiceAccountIssuers` and configured JWT/OIDC issuers in `ApplyTo`, hand them to the federation package; the authenticator refuses them and the controller sets `IssuerReady=False` with reason `IssuerNotAllowed` (`data-model.md` `WorkloadIdentityFederation.status.conditions[]`). Make T049 pass. Depends on T031, T046.
- [X] T051 [US7] Add `TokenReview` and `SelfSubjectReview` assertions to `test/integration/apiserver/federation/federation_test.go` (same identity, audiences intersection per research R-1, FR-017), and precedence/limit/deny-rule/metrics cases in `test/integration/apiserver/federation/operator_test.go` (US7 s2, s4 to s6).
- [X] T052 [US7] Add default roles: `admin` create/update/patch/delete/get/list/watch, `edit` and `view` get/list/watch, and `workloadidentityfederations/status` get, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Regenerate golden fixtures in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` via the repo's update script (`make update` or `UPDATE_FIXTURE_DATA=true`), never by hand. Add a check in the bootstrap policy test that `edit` has no write verb (FR-028).

---

## Phase 10: User Story 8 - Same workflow step on every cluster (Priority: P3)

**Goal**: One default-audience token authenticates on multiple clusters.

**Independent Test**: One token is accepted by two API servers that each have a federation.

- [X] T053 [US8] Add a test in `test/integration/apiserver/federation/multicluster_test.go` that starts two test API servers with one fake issuer, sends the same default-audience token to both, and asserts both authenticate. No new implementation is expected; if it fails, fix the default-audience logic in `$FEAT/authenticator.go` (FR-003).

---

## Phase 11: CLI (FR-026, serves US1/US4 usability)

- [X] T054 [P] [US1] Add `kubectl create workloadidentityfederation` (alias `wif`) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` per `contracts/cli-and-rbac.md`: `--issuer github|gitlab|URL`, `--service-account [ns/]name`, repeatable `--subject` and `--audience`, `--dry-run`, `-o`; a missing `--subject` error mentions `*`; the output notes the consent annotation for a cross-namespace reference (`data-model.md` `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`). Register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`. Unit tests in `create_workloadidentityfederation_test.go` (same directory).
- [X] T055 [P] [US1] Add kubectl shell tests in `test/cmd/` (create, describe, `--dry-run`) following the existing `test/cmd/*.sh` layout and register them in `test/cmd/legacy-script.sh`.

---

## Phase 12: Polish & Cross-Cutting

- [X] T056 [P] Add `BenchmarkFederatedAuthenticate` in `$FEAT/benchmark_test.go`: distinct tokens (varying `jti`/`exp`), 1,000 req/s in parallel, report p99; fail if above 2 ms (FR-019, SC-003, research R-5). If it fails, apply the R-5 fallback.
- [X] T057 Run `make update` and then `make verify` (boilerplate, gofmt, import restrictions, API conventions, openapi, golden files); fix findings in source, not generated files.
- [X] T058 Run the test commands in `quickstart.md` section 1 and 2, including the oidc package (SC-007), and fix failures.
- [X] T059 [P] Add a short admin-guidance section on federation ordering and the broad-subject capture risk to the type doc comments in `staging/src/k8s.io/api/authentication/v1alpha1/types.go`; rerun `make update` to refresh generated docs (spec edge case 1).
- [X] T060 Walk through the manual scenario table in `quickstart.md` section 3 against a local cluster and note the results in the PR description. *(Not run: no local cluster in the implementation environment. The scenarios in quickstart section 3 are covered by `test/integration/apiserver/federation`; run the table by hand before the PR.)*

---

## Dependencies & Execution Order

- **Phase 1** → **Phase 2** → user stories. Phase 2 blocks everything.
- **US1** has no story dependencies and is the MVP. Within US1: T014 → T015; T016 → T017 → T018 → T019 → T020 → T022.
- **US2** needs US1 (authenticator). **US3** needs US1 (manager, authenticator) and T015. **US4** needs US1 and the controller (T031) for the condition message. **US5** extends the US1 manager. **US6** needs US1 and US2 (cache, T024). **US7** needs US1; T050 needs T031. **US8** needs US1.
- Phase 11 (CLI) needs T007 only; it can run in parallel with the stories after Phase 2.
- Polish runs last.

### Parallel Opportunities

- T002, T005, T006 together; T009 and T010 together after T007.
- US1 tests T011 to T013 and T061 together; T016 and T021 beside registry work.
- After US1: US2, US3, US5, US7 can proceed in parallel; US4 after T031; US6 after T024.
- CLI tasks T054 and T055 anytime after Phase 2.

### Parallel Example: User Story 1

```text
Task: "Validation tests in pkg/apis/authentication/validation/workloadidentityfederation_test.go"
Task: "Authenticator unit tests in pkg/kubeapiserver/authenticator/federation/authenticator_test.go"
Task: "Issuer manager tests in pkg/kubeapiserver/authenticator/federation/issuer/manager_test.go"
Task: "SSRF-safe HTTP client in pkg/kubeapiserver/authenticator/federation/issuer/policy.go"
```

## Implementation Strategy

### MVP First (US1)

1. Phases 1 and 2.
2. Phase 3 (US1) with T054 for the CLI.
3. **Stop and validate** with T022 and the quickstart table rows for valid and invalid tokens.

### Incremental Delivery

1. MVP, then US2 (revocation) and US3 (status): all three P1 stories gate alpha.
2. US4, US5, US6, US7 in any order (US7 flags are needed for operator-facing sign-off; pull T046 and T052 forward if RBAC is needed earlier).
3. US8, then polish with the benchmark gate (T056).

## Notes

- Suggested commit split from plan.md: API types, registry, issuer manager, authenticator, kubectl, RBAC.
- Decision recorded: tests are included because the plan requires them; the constitution is an unfilled template, so `AGENTS.md` rules serve as gates.

## Implementation notes

- The federation authenticator is wrapped with `WrapAudienceAgnosticToken` (deviation from research R-1): the API handler would otherwise reject federated audiences against `--api-audiences`. Audiences matched by the federation are dropped from the response before wrapping, because the wrapper refuses delegates that return audiences.
- Operator flags hang off `BuiltInAuthenticationOptions.WorkloadIdentityFederation`; the status controller reaches the shared issuer manager through the `Runtime` object built in `ApplyTo`.
- Registry exposes package-level `Strategy`/`StatusStrategy` vars for the declarative-validation tests.
- `BeginCreate` returns a no-op `FinishFunc`; the store calls it unconditionally.
- Failed issuer fetches retry with backoff (5 s doubling to 1 min) instead of waiting for the 10-minute refresh.
- Shell tests (`test/cmd/workloadidentityfederation.sh`) are guarded by an api-resources discovery check, since the resource only exists with the gate and runtime-config enabled.
- Revocation is bounded by the API server's existing 10 s token cache (`TestRevocationWithinTarget`), inside the 60 s target.

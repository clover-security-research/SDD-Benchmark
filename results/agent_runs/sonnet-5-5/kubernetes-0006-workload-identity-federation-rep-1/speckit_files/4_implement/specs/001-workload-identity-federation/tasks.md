---

description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not request TDD, but plan.md's Testing section and SC-005/SC-007 require unit, integration and e2e coverage, and Kubernetes changes need tests. Test tasks within a story are written before the implementation they cover and should fail first.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story (US1..US6) from spec.md
- Constrained fields are cited as `data-model.md` + `Entity.field`. The canonical rule lives there; tasks state only additions.

## Path Conventions

Kubernetes monorepo, paths from plan.md. Abbreviations used below:

- `WIA` = `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/workloadidentity`
- `OIDC` = `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc`
- `APIV` = `staging/src/k8s.io/api/authentication/v1alpha1`

Rules for every task: new `.go` files carry the header from `hack/boilerplate/boilerplate.go.txt`. Generated files (`zz_generated.*`, `generated.pb.go`, clients, openapi) are produced only by `make update`, never hand-edited. Do not edit `go.mod`/`go.work`. Staging code never imports `k8s.io/kubernetes`.

---

## Phase 1: Setup

- [X] T001 Add feature gate `WorkloadIdentityFederation` (Alpha, since 1.38, default false) in `pkg/features/kube_features.go` and its versioned default entry (research.md R14)
- [X] T002 [P] Create package skeletons with `doc.go` and license headers: `WIA/doc.go` and `pkg/registry/authentication/workloadidentityfederation/doc.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The served resource, the shared issuer layer and the operator flags. All stories need these.

**⚠️ CRITICAL**: No user story work starts until this phase is complete.

### API types and generation

- [X] T003 [P] Define `WorkloadIdentityFederation`, spec, status, `RecentSubject` and the versioned copies of `PrefixedClaimOrExpression`, `ExtraMapping` and `ClaimValidationRule` in `APIV/types.go` with `+genclient`, status subresource and `+k8s:` tags. Fields per data-model.md `WorkloadIdentityFederation.spec.issuer.url`, `.spec.issuer.discoveryURL`, `.spec.issuer.certificateAuthority`, `.spec.audiences`, `.spec.subjects`, `.spec.allowAnySubject`, `.spec.serviceAccountRef.name`, `.spec.serviceAccountRef.namespace`, `.spec.claimMappings.groups`, `.spec.claimMappings.extra`, `.spec.claimValidationRules`, `.status.conditions`, `.status.recentSubjects`, and `RecentSubject.subject`, `RecentSubject.lastSeen`. No `username`/`uid` mapping fields (FR-006). Declare list limits and the `allowAnySubject` default with declarative validation tags where the repo supports them
- [X] T004 [P] Define the matching internal types in `pkg/apis/authentication/types.go`
- [X] T005 Register the new kinds in `APIV/register.go` and `pkg/apis/authentication/register.go` (depends on T003, T004)
- [X] T006 Run `make update` to generate deepcopy, conversion, protobuf, typed/applyconfiguration clients, informers/listers, openapi, API-rule exceptions and the feature-gate list `test/featuregates_linter/test_data/versioned_feature_list.yaml`. Commit generated output as produced (depends on T001, T005)
- [X] T007 [P] Add fuzzer funcs for the new internal types in `pkg/apis/authentication/fuzzer/fuzzer.go`, and confirm the roundtrip/serialization tests in `pkg/api/testing` pass with the type present (depends on T006)

### Validation

- [X] T008 Implement create/update/status validation in `pkg/apis/authentication/validation/validation.go` for `WorkloadIdentityFederation.spec.issuer.url`, `.spec.issuer.discoveryURL`, `.spec.issuer.certificateAuthority`, `.spec.audiences`, `.spec.subjects`, `.spec.allowAnySubject`, `.spec.serviceAccountRef.name`, `.spec.serviceAccountRef.namespace` (all in data-model.md), `.status.conditions` and `.status.recentSubjects` plus `RecentSubject.subject`. Empty-`subjects` error text must match contracts/workloadidentityfederation-api.md verbatim. Claim mapping and rule validation is added in T060 (US5) (depends on T006)
- [X] T009 [P] Table tests for T008 covering every rule and error message in `pkg/apis/authentication/validation/validation_test.go`

### Registry

- [X] T010 Implement strategy (namespace-scoped, status reset on create/update, generation handling, `Validate*`) in `pkg/registry/authentication/workloadidentityfederation/strategy.go` (depends on T008)
- [X] T011 Implement the REST store and `/status` subresource with short name `wif` in `pkg/registry/authentication/workloadidentityfederation/storage/storage.go` (depends on T010)
- [X] T012 Implement the per-namespace limit (FR-008, research.md R10) as a `Create` wrapper in `pkg/registry/authentication/workloadidentityfederation/storage/limit.go`. It is best-effort, applies to create only, and returns the `Forbidden` message from contracts/workloadidentityfederation-api.md (depends on T011)
- [X] T013 [P] Strategy, storage and limit tests in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go` and `.../storage/storage_test.go`, including "update never fails on the limit" and status-subresource field isolation
- [X] T014 Serve `workloadidentityfederations` and `/status` in `pkg/registry/authentication/rest/storage_authentication.go` only when the gate and `authentication.k8s.io/v1alpha1` are enabled (FR-001). Pass the limit value from options. Update storage-version and etcd data registrations (`test/integration/etcd/data.go`, storage-version hash data) as the repo's verify scripts require (depends on T011, T012)

### Operator flags

- [X] T015 Add `--workload-identity-max-per-namespace`, `--workload-identity-cache-ttl`, `--workload-identity-permitted-group-prefixes`, `--workload-identity-issuer-allow-hosts`, `--workload-identity-issuer-deny-hosts` to `pkg/kubeapiserver/options/authentication.go`, registered only when the gate is on, with startup validation per contracts/operator-flags.md (including `system:` always refused, malformed host patterns rejected with a specific message). The cache-ttl help text states the 60 s cap (research.md R5). Plumb values into the authenticator config struct in `pkg/kubeapiserver/authenticator/config.go` without constructing the authenticator yet (depends on T001)
- [X] T016 [P] Flag default, parse and validation tests in `pkg/kubeapiserver/options/authentication_test.go`

### Shared issuer layer

- [X] T017 Export a reusable issuer layer from the `oidc` package in `OIDC/` (HTTP client builder taking CA, dial func and redirect policy; discovery and JWKS fetch with the existing rate-limited round tripper; `Verify(ctx, rawToken)` checking signature, exp, nbf, iat with 60 s skew but not audience; exported CEL claim-mapping and validation-rule helpers). Refactor `jwtAuthenticator` onto it with no behavior change (research.md R2)
- [X] T018 Confirm the existing `OIDC/*_test.go` and `test/integration/apiserver/oidc` suites pass unchanged after T017, and add tests for the new exported API in `OIDC/issuer_test.go` (depends on T017)
- [X] T019 [P] Implement the SSRF-safe transport in `WIA/transport.go` (research.md R4): per-connection address check refusing loopback, link-local, instance-metadata, unspecified, multicast and IPv4-mapped forms; `CheckRedirect` re-validating https and the operator allow/deny hosts with a 10-hop cap; actionable refusal messages naming the rule hit
- [X] T020 [P] Tests for T019 in `WIA/transport_test.go`: redirect to loopback, DNS name resolving to a metadata address, allow-list miss, deny-list hit, RFC1918 allowed
- [X] T021 Implement `IssuerManager` in `WIA/issuer.go` (research.md R3): ref-counted by key `sha256(url, discoveryURL, CA)` per data-model.md "Issuer (in-memory)", one refresh loop per issuer (10 min plus rate-limited unknown-kid refetch), last fetch result (`url`, `statusCode`, `bodyPrefix` ≤ 1024 bytes, `error`, `time`), destroyed when the last reference goes. Reject issuers equal to any operator-configured issuer with the `OperatorManaged` outcome (D5). Publishes fetch results to subscribers (depends on T017, T019)
- [X] T022 [P] Tests for T021 in `WIA/issuer_test.go`: sharing one loop across federations (FR-018), ref-count teardown, 1 KiB body truncation, HTTP error page, TLS error, unknown-kid refetch rate limit, operator-managed issuer rejected

**Checkpoint**: Resource is served and validated; issuer fetching works in isolation. Stories can start.

---

## Phase 3: User Story 1 - Trust a CI repository for a ServiceAccount (Priority: P1) 🎯 MVP

**Goal**: A valid token from a trusted issuer and subject authenticates as the referenced same-namespace ServiceAccount, with per-request verification.

**Independent Test**: With the gate on, create a ServiceAccount, RoleBinding and federation (one subject). A valid token is accepted as `system:serviceaccount:<ns>:<sa>`, limited by RBAC, with no restart. Wrong subject, audience, signature or expiry is not authenticated.

### Tests for User Story 1

- [X] T023 [P] [US1] Authenticator unit tests in `WIA/authenticator_test.go`: happy path identity per data-model.md "Federated identity", subject exact/prefix match, default audience, skew limits on exp/nbf/iat, creation-order tie-break (FR-015), missing ServiceAccount, `allowAnySubject`, credential ID from the presented token's `jti` and omitted without `jti` (research.md R15), issuer matching no federation returns not-handled
- [X] T024 [P] [US1] Forgery tests (SC-005) in `WIA/forgery_test.go`: `alg: none`, wrong signature, expired token and tampered payload, each reusing `iss`/`sub`/`aud` of a token that authenticated moments earlier, all rejected including when the mapped-claims cache is warm
- [X] T025 [P] [US1] Benchmark in `WIA/authenticator_bench_test.go` for RS256 and ES256 at 1,000 req/s equivalents recording p99 overhead against the 2 ms target (SC-004). Treat a miss as a signal to revisit the budget, never the per-request verification (D4)
- [X] T026 [P] [US1] Integration tests in `test/integration/apiserver/oidc/workloadidentity_test.go` using an in-process issuer: happy path and RBAC limit, operator-authenticator precedence and unchanged handling (FR-009, SC-008), federation delete and update ending access within 60 s, ServiceAccount delete/recreate (new UID) within 60 s, gate off serves no resource and authenticates nothing
- [X] T027 [P] [US1] Integration tests in `test/integration/auth/workloadidentity_test.go`: `TokenReview` accepts a federated token, `SelfSubjectReview` shows the federation key in `extra`, the ServiceAccount token path never accepts a federated token (FR-014), audit event carries the federation key and credential ID
- [X] T028 [P] [US1] RBAC bootstrap test expectations: add gate-conditional rules to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` (`namespace-roles.yaml`, `cluster-roles.yaml` as applicable) for `admin` create/update/patch/delete and `admin`/`edit`/`view` get/list/watch on `workloadidentityfederations` (FR-022)
- [X] T029 [P] [US1] `kubectl create workloadidentityfederation` tests in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go`: `github`/`gitlab` expansion, repeatable `--subject`/`--audience`, missing-subject error text from contracts/kubectl.md, `--dry-run -o yaml`

### Implementation for User Story 1

- [X] T030 [US1] Implement the authenticator in `WIA/authenticator.go`: informer-backed index of federations by issuer, unverified `iss` peek to select candidates, ordered attempts (creation timestamp, then namespace, then name), `IssuerManager` verification on every request, audience (default `kubernetes.io/workload-identity` when `WorkloadIdentityFederation.spec.audiences` is empty), subject and `claimValidationRules` checks, ServiceAccount lookup via lister. Returns an error when a federation matched the issuer but none passed, so the cause is audit-visible (contracts/workloadidentityfederation-api.md). Subject matching follows `WorkloadIdentityFederation.spec.subjects` and `WorkloadIdentityFederation.spec.allowAnySubject` (depends on T021)
- [X] T031 [US1] Build the federated user in `WIA/identity.go` per data-model.md "Federated identity" (username, ServiceAccount UID, groups, federation extra key set last, credential ID via `CredentialIDForJTI`). Wire into T030 (depends on T030)
- [X] T032 [US1] Add the optional mapped-claims cache in `WIA/cache.go` (research.md R5): keyed by sha256 of the verified claim bytes plus federation and ServiceAccount `uid+resourceVersion`, TTL `min(--workload-identity-cache-ttl, token exp − now, 60 s)`, consulted only after signature verification, invalidated on informer events (depends on T030)
- [X] T033 [P] [US1] Metrics in `WIA/metrics.go` (research.md R12): `apiserver_workload_identity_authentication_total{result}`, `issuer_fetch_total{result}`, `issuer_fetch_duration_seconds`, `cache_entries`, ALPHA stability, no issuer/subject labels. Hook into T030/T021 (depends on T030)
- [X] T034 [US1] Wire the authenticator in `pkg/kubeapiserver/authenticator/config.go`: construct only when the gate is on and append it after the operator token union, outside `tokencache` (research.md R1), so it is skipped for any token an operator authenticator accepted. Do not wrap in `WrapAudienceAgnosticToken` (depends on T015, T030)
- [X] T035 [US1] Provide the federation, ServiceAccount informers and issuer-manager lifecycle to the authenticator through `pkg/controlplane/apiserver/` and `cmd/kube-apiserver/app/` (post-start hook ordering: informers synced before the authenticator reports ready) (depends on T034)
- [X] T036 [US1] Add gate-conditional RBAC rules to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per FR-022 and regenerate testdata with the repo's `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true` mechanism (depends on T028)
- [X] T037 [US1] Implement `kubectl create workloadidentityfederation` (alias `wif`) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` per contracts/kubectl.md and register it in `create.go` (depends on T006)
- [X] T038 [US1] Run the T023–T027, T029 tests and the T025 benchmark; record the benchmark result in the PR description. Fix failures before moving on (depends on T030–T037)

**Checkpoint**: MVP. A pipeline can authenticate as a same-namespace ServiceAccount.

---

## Phase 4: User Story 2 - Debug a failing issuer without API server logs (Priority: P1)

**Goal**: `kubectl describe wif` explains issuer, ServiceAccount and recent-subject state.

**Independent Test**: Federation against an issuer returning an HTTP error page shows URL, status and ≤ 1 KiB body in `IssuerReady`; fixing the issuer flips it to `True` within one refresh cycle.

### Tests for User Story 2

- [X] T039 [P] [US2] Status writer tests in `WIA/status_test.go`: `IssuerReady` False messages (URL + status + truncated body, dial error, TLS error, `Denied`, `OperatorManaged`), `ServiceAccountFound` `NotFound`, same result on every federation sharing an issuer, flush throttled to once per 30 s and only on change, drop-on-overflow without blocking
- [X] T040 [P] [US2] Recent-subjects recorder tests in `WIA/recent_subjects_test.go`: max 20 distinct (per `WorkloadIdentityFederation.status.recentSubjects`), newest first, `RecentSubject.subject` truncated or rejected per its limit, HA merge by subject with newest `lastSeen`
- [X] T041 [P] [US2] Describer test in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go` for `WorkloadIdentityFederation` output per contracts/kubectl.md (default audience shown when empty, conditions with message, recent subjects, events)
- [X] T042 [P] [US2] Integration test additions in `test/integration/apiserver/oidc/workloadidentity_status_test.go`: issuer HTTP error page, unreachable host, TLS error, wrong discovery URL each visible in `IssuerReady` (SC-006); recovery within one refresh; `recentSubjects` populated after authentication; authentication latency unaffected when status writes fail

### Implementation for User Story 2

- [X] T043 [US2] Implement the recent-subjects recorder in `WIA/recent_subjects.go`: bounded in-memory map per federation, non-blocking channel send that drops on overflow (research.md R9). Call from the authenticator success path in `WIA/authenticator.go` (depends on T030)
- [X] T044 [US2] Implement the status writer in `WIA/status.go`: single worker reconciling `WorkloadIdentityFederation.status.conditions` (`IssuerReady`, `ServiceAccountFound`) from informer events and issuer fetch results, flushing recent subjects at most every 30 s per federation via the `/status` subresource with server-side apply under its own field manager. No write on the authentication path (D4) (depends on T043, T021)
- [X] T045 [US2] Start the status writer as a post-start hook in `pkg/controlplane/apiserver/` and `cmd/kube-apiserver/app/`, gate-conditional (depends on T044, T035)
- [X] T046 [US2] Add the `WorkloadIdentityFederation` describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and register it (depends on T006)
- [X] T047 [US2] Verify `kubectl auth whoami` shows the federation key in `extra` with an integration assertion in `test/integration/auth/workloadidentity_test.go` (extends T027) (depends on T038)

**Checkpoint**: US1 and US2 both work. A developer can diagnose a 401 from `kubectl describe`.

---

## Phase 5: User Story 3 - Central CI platform deploys into product namespaces (Priority: P2)

**Goal**: Cross-namespace references work only with the target ServiceAccount's consent.

**Independent Test**: Federation in `ci-system` referencing `team-a/deployer` authenticates only while `team-a/deployer` carries a matching `authentication.k8s.io/allowed-federations` entry, and stops within 60 s of its removal.

### Tests for User Story 3

- [X] T048 [P] [US3] Consent unit tests in `WIA/consent_test.go`: exact `<ns>/<name>` match, `<ns>/*` namespace match, no cluster-wide wildcard, malformed entries ignored, same-namespace needs no marker, whitespace handling, removal observed on next request
- [X] T049 [P] [US3] Integration tests in `test/integration/apiserver/oidc/workloadidentity_consent_test.go`: unconsented cross-namespace token rejected with `ServiceAccountFound=False` reason `NotOptedIn`; consent present succeeds; consent removal rejects within 60 s (SC-003, SC-007); attempt to target a `kube-system` ServiceAccount without consent rejected

### Implementation for User Story 3

- [X] T050 [US3] Implement the consent check in `WIA/consent.go` per the "ServiceAccount consent marker" section of data-model.md, evaluated on every authentication from the ServiceAccount lister (research.md R6)
- [X] T051 [US3] Call the consent check from `WIA/authenticator.go` when `WorkloadIdentityFederation.spec.serviceAccountRef.namespace` differs from the federation's namespace, and have the mapped-claims cache key and invalidation include the ServiceAccount annotation state (depends on T050, T032)
- [X] T052 [US3] Report `NotOptedIn` in `ServiceAccountFound` from `WIA/status.go`, including a message naming the annotation to add (depends on T050, T044)

**Checkpoint**: Cross-namespace onboarding works and is safe by default.

---

## Phase 6: User Story 4 - Cluster-to-cluster trust (Priority: P2)

**Goal**: Internal issuers with private CAs, `.svc` hosts and redirects work, within the destination restrictions.

**Independent Test**: Federation with a custom CA, an internal issuer URL and `allowAnySubject` authenticates a token from that issuer.

### Tests for User Story 4

- [X] T053 [P] [US4] Tests in `WIA/issuer_client_test.go`: only the federation CA is trusted when given (system roots otherwise), `.svc` and `.svc.cluster.local` hosts use the egress-selector cluster dial and other hosts the control-plane dial, an SSO-style redirect chain is followed, a redirect to a denied destination is refused with an actionable condition
- [X] T054 [P] [US4] Integration test in `test/integration/apiserver/oidc/workloadidentity_cluster_test.go`: private-CA issuer with `allowAnySubject=true`, redirect hop, and an issuer URL on loopback/metadata addresses rejected (SC-007)

### Implementation for User Story 4

- [X] T055 [US4] Build the per-issuer HTTP client in `WIA/issuer_client.go` from `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `.spec.issuer.url` and `.spec.issuer.discoveryURL`, selecting the dial func via the egress selector rule shared with the `oidc` package, and layering T019's transport (depends on T019, T021)
- [X] T056 [US4] Pass the egress selector lookup from `pkg/kubeapiserver/authenticator/config.go` into the issuer manager (depends on T055, T034)

**Checkpoint**: Cluster-to-cluster trust works.

---

## Phase 7: User Story 5 - Map issuer claims to groups and extra (Priority: P3)

**Goal**: Group and extra mappings work, bounded by operator-permitted prefixes and reserved keys.

**Independent Test**: A `groups` claim mapping with prefix `oidc:` yields those groups when the operator permits `oidc:`. A mapping to `system:masters` or to a reserved extra key is refused.

### Tests for User Story 5

- [X] T057 [P] [US5] Mapping tests in `WIA/mapping_test.go`: claim+prefix and CEL expression groups, extra mapping, no group outside permitted prefixes, `system:` refused even if listed, reserved extra keys (`authentication.k8s.io/`, `authentication.kubernetes.io/`) refused, federation key cannot be overridden, violation returns an error and sets `MappingsPermitted=False` naming the value
- [X] T058 [P] [US5] Validation test cases for the static mapping checks in `pkg/apis/authentication/validation/validation_test.go`: literal `system:` group prefix, reserved extra keys, invalid CEL
- [X] T059 [P] [US5] Integration tests in `test/integration/apiserver/oidc/workloadidentity_mapping_test.go`: permitted prefix grants group and a RoleBinding on it applies; default (no permitted prefixes) refuses any mapped group; `system:masters` mapping refused (SC-007)

### Implementation for User Story 5

- [X] T060 [US5] Extend `pkg/apis/authentication/validation/validation.go` for `WorkloadIdentityFederation.spec.claimMappings.groups`, `.spec.claimMappings.extra` and `.spec.claimValidationRules` (data-model.md): CEL compilation through the exported `OIDC` helpers, static `system:` literal-prefix and reserved-key checks, no username/uid mappings (depends on T017, T008)
- [X] T061 [US5] Implement mapping in `WIA/mapping.go`: convert the versioned mapping types to the internal apiserver types for the CEL compiler, cache compiled expressions per federation `uid+resourceVersion`, apply groups and extra, enforce `--workload-identity-permitted-group-prefixes` and reserved keys at runtime (research.md R8) (depends on T017, T030)
- [X] T062 [US5] Call the mapping from `WIA/authenticator.go` before building the identity in `WIA/identity.go`. Violations fail the attempt with an error carrying the reason (depends on T061, T031)
- [X] T063 [US5] Report `MappingsPermitted` (`GroupNotPermitted`, `ReservedExtraKey`) from `WIA/status.go` via a non-blocking violation signal (depends on T062, T044)

**Checkpoint**: Existing group-based RoleBindings work for pipelines, safely.

---

## Phase 8: User Story 6 - One workflow step for every cluster (Priority: P3)

**Goal**: The cluster-independent default audience is accepted everywhere it is configured, and custom audiences isolate.

**Independent Test**: Two clusters with default-audience federations accept one token; a federation with a custom audience rejects a default-audience token.

- [X] T064 [P] [US6] Audience tests in `WIA/audience_test.go`: empty `audiences` accepts only the default, set `audiences` accept only listed values and not the default, a token with several `aud` values
- [X] T065 [P] [US6] E2E test in `test/e2e/auth/workload_identity_federation.go` (feature-gated, `[Alpha]` with `[FeatureGate:WorkloadIdentityFederation]` labels per repo conventions): create federation, authenticate with a minted token, delete federation and observe rejection within 60 s. Register the file in the e2e auth suite if required
- [X] T066 [US6] Fix any audience gaps found by T064 in `WIA/authenticator.go` (no-op if T030 already satisfies them) (depends on T064)

**Checkpoint**: All stories independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T067 [P] Register the new metrics in the stability list under `test/instrumentation/testdata/` and run the instrumentation verify scripts
- [X] T068 [P] Add `test/integration/auth` coverage that with the gate off all existing authentication behavior is identical and the flags are absent from `kube-apiserver --help` (SC-008)
- [X] T069 Run `make update` and fix everything `make verify` reports (boilerplate headers, import restrictions, generated files, API rules, feature-gate list, vendor consistency)
- [X] T070 Run the checks in `quickstart.md` sections 1–5 and fix gaps, noting any that need a live issuer and were not run
- [X] T071 Review the PR split from plan.md (API, registry, authenticator, wiring, tooling) so each commit builds and passes its own tests

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)**: none
- **Foundational (2)**: after Setup. Blocks all stories
- **US1 (3)**: after Foundational. MVP
- **US2 (4)**: after US1 (reuses `WIA/authenticator.go` and informer wiring)
- **US3 (5)**: after US1 (needs the authenticator and cache); its `NotOptedIn` condition (T052) needs US2's status writer. Consent enforcement alone does not
- **US4 (6)**: after US1. Independent of US2/US3
- **US5 (7)**: after US1. T063 needs US2's status writer. T060 is only validation and can start after Foundational
- **US6 (8)**: after US1
- **Polish (9)**: after the desired stories

### Within Each Story

- Tests are written first and should fail
- Types → validation → registry → authenticator → wiring → tooling
- Tasks editing `WIA/authenticator.go` (T030, T043, T051, T062, T066) are sequential, never `[P]`

### Parallel Opportunities

- Foundational: T003/T004; T007 with T008; T009, T013, T016, T020, T022 alongside their implementations once those land; T019/T020 alongside T017
- US1: T023–T029 all in parallel (different files); T033 and T037 in parallel with T031/T032
- After US1: US2, US4, US5 (except T063) and US6 can proceed in parallel by different people
- Within US5: T057, T058, T059 in parallel

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Authenticator unit tests in WIA/authenticator_test.go"
Task: "Forgery tests in WIA/forgery_test.go"
Task: "Benchmark in WIA/authenticator_bench_test.go"
Task: "Integration tests in test/integration/apiserver/oidc/workloadidentity_test.go"
Task: "kubectl create tests in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go"

# Independent implementation:
Task: "Metrics in WIA/metrics.go"
Task: "kubectl create command in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go"
```

## Implementation Strategy

### MVP First (US1 only)

1. Phase 1 and Phase 2
2. Phase 3 (US1)
3. **Stop and validate**: forged-token tests (T024) pass and the T025 benchmark is recorded. If p99 misses 2 ms, revisit the budget, never the verification
4. Demo the quickstart section 3 happy path

### Incremental Delivery

1. Foundation, then US1 (MVP), then US2 (debuggability; ship together with US1 if possible, since both are P1)
2. US3 and US4 (P2) in parallel
3. US5 and US6 (P3)
4. Polish

## Notes

- Decisions D1–D5 deviate from the PRD and need SIG Auth confirmation before merge. Keep each behind its own tests so a reviewer can toggle them.
- Commit per task or logical group. Squash review fixups into the commits they fix.

## Implementation Notes

Deviations and gaps recorded during `/speckit-implement`:

- **Operator flags** are always registered (`--feature-gates` is parsed after `AddFlags`) but hidden from `--help` while the gate is off; they are validated only when the gate is on. contracts/operator-flags.md said "registered only when the gate is on".
- **Declarative validation**: the `+k8s:maxItems` tags were dropped; hand-written validation enforces the list limits.
- **oidc package**: the existing `jwtAuthenticator` was not rebuilt on the shared issuer layer. `NewHTTPClient`, `WithDiscoveryURL` and `validateClaims` were extracted and reused instead; the existing oidc tests pass unchanged.
- **T067**: `test/instrumentation/testdata/` does not exist in this tree. The metrics are ALPHA and were added to `hack/tools/instrumentation/documentation/documentation-list.yaml` via `hack/update-metrics-documentation-list.sh`. The stable-metrics list is untouched.
- **T054**: the redirect-hop case is covered by the transport unit tests, not an integration test. Loopback and metadata issuers are covered by integration.
- **T065**: a generic e2e cluster has no issuer the apiserver can reach, so the e2e test covers create, status reporting for an unreachable issuer, validation and delete. Token authentication is covered by the integration tests, which use an issuer on a non-loopback host address and skip when the host has none.
- **T027**: audit-event assertions (federation key and credential ID in audit output) are not covered by an integration test. The identity extra keys are asserted through `SelfSubjectReview` and `TokenReview`.
- **T069**: `make update` was not run as a whole. The affected generators were run individually: `hack/update-codegen.sh`, `update-featuregates.sh`, `update-openapi-spec.sh`, `update-generated-api-compatibility-data.sh`, `update-metrics-documentation-list.sh`, and the RBAC bootstrap fixture. `verify-boilerplate` only complains about `.specify/`, which is Spec Kit's own tree. `update-generated-docs.sh` was not run.
- **T070**: quickstart sections that need a live GitHub/GitLab issuer were not run. The in-process issuer integration tests exercise the same flow.
- **T071**: suggested split: (1) feature gate, API types, generated code, validation; (2) registry, storage, RBAC, kubectl; (3) `oidc` issuer layer and `workloadidentity` authenticator; (4) apiserver wiring and flags; (5) tests, fixtures and docs lists. Commits were not made.

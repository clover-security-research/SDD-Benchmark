---

description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec's "User Scenarios & Testing" section defines an independent test per story, SC-005/006/007 are security-test criteria, quickstart.md enumerates the required unit/integration scenarios, and AGENTS.md requires tests for behavior changes. Test tasks are listed before the implementation they cover and must fail first.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Kubernetes monorepo layout per plan.md "Project Structure": versioned API types in `staging/src/k8s.io/api/`, internal types and validation in `pkg/apis/authentication/`, storage in `pkg/registry/authentication/`, authenticator in `pkg/kubeapiserver/authenticator/federation/`, kubectl in `staging/src/k8s.io/kubectl/`. Every new `.go` file carries the header from `hack/boilerplate/boilerplate.go.txt`. Generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, clients, informers, listers, applyconfigurations, OpenAPI, swagger docs) are produced only by `make update`, never hand-edited.

Decisions made while generating this list (no one was available to ask):

- Security-critical behavior that the spec ties to later stories but whose absence would make the MVP unsafe is placed in Foundational or US1: own-issuer rejection (FR-006/D9) and per-namespace/issuer limits (FR-009) live in the registry strategy (Phase 2); full verification outside the token cache (D1), evaluation of all candidates with ambiguity denial (D8), default refusal of private/loopback/link-local destinations (D5) and the unknown-`kid` limiter (FR-024) are in US1. Later stories add the status/observability surface and opt-in relaxations on top.
- Until US4 lands, the US1 authenticator treats any cross-namespace `serviceAccountRef` as `target_unavailable` (fail closed). Until US6 lands, it emits no mapped groups or mapped extra (fail closed); `claimValidationRules` are enforced from US1 because the reused oidc authenticator applies them.
- All API types (federation and consent) and all object-local validation are generated once in Phase 2 so `make update` runs once; consent behavior is wired in US4.
- The `kubectl describe` describer is part of US3 (debugging uses it); `kubectl create` and printer columns are US8.
- The result cache, `--workload-identity-federation-cache-ttl` and the `cache_hit` metric value are not implemented (plan.md Complexity Tracking, research R-4).
- Decision made during `/speckit-implement`: the tree's binary version is 1.38 (`DefaultKubeBinaryVersion`), so the feature gate and `+k8s:prerelease-lifecycle-gen:introduced` use 1.38 instead of 1.39. With 1.39 the gate would be PreAlpha at the current emulation version and `RemoveUnavailableKinds` would drop both resources from serving.
- Decision made during `/speckit-implement`: the new kinds generate declarative-validation coverage tests, so both strategies embed `rest.DeclarativeValidation`, handwritten object-meta validation uses `pkg/apis/core/validation`, and `test/declarative_validation/authentication/*/declarative_validation_test.go` were added.
- Decision made during `/speckit-implement`: the `-o wide` SUBJECTS column reuses kubectl's existing `listWithMoreString` helper (`a,b,c + N more...`) instead of a new `+N more` format, to match other list columns.
- Decision made during `/speckit-implement`: the integration tests bind `system:aggregate-to-edit`/`system:aggregate-to-view`/`system:aggregate-to-admin` instead of `edit`/`admin`, because the clusterrole aggregation controller does not run in integration API servers. "Host resolving to 10.0.0.5" (quickstart section 3) is covered by the issuer client unit tests with a fake resolver, since integration tests cannot control DNS.
- Decision made during `/speckit-implement`: the e2e test serves its issuer from an nginx pod behind a Service ClusterIP and needs `--workload-identity-federation-allowed-private-cidrs` to cover the Service CIDR; it stops with an explicit message when the issuer is refused by policy.
- Result recorded for T082: `BenchmarkFederatedAuthenticate` measured ~151 µs/op (17 KB, 233 allocs) on a Xeon 8488C, far below the 2 ms SC-004 budget, so the research R-4 result cache is not needed.
- Result recorded for T086: `hack/update-codegen.sh` produced no further drift; `hack/update-openapi-spec.sh` added the v1alpha1 discovery/OpenAPI documents (paths and definitions purely additive); new files use the year-less boilerplate. Passing: verify-boilerplate (for feature files), verify-featuregates, verify-import-boss, verify-api-groups, verify-prerelease-lifecycle-tags, verify-description, verify-e2e-test-ownership, verify-test-featuregates, verify-cli-conventions, verify-spelling. The full `make verify` (including golangci-lint) was not run in this environment, which lacks `ss`/`netstat`/`openssl` (temporary shims outside the repo were used for the OpenAPI update).
- Result recorded for T087: quickstart section 1 unit packages pass (plus `pkg/controlplane/...`, `cmd/kube-apiserver/app/...`, `pkg/api/testing`, `k8s.io/api` roundtrip); section 2 `TestWorkloadIdentityFederation*` (4 tests), `test/integration/etcd` and `test/integration/apiserver/oidc` pass; section 5 `kubectl create wif` produces the github/gitlab issuer URLs and the "at least one --subject" error locally. The e2e test (section 6) was compiled and vetted but not run against a cluster.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and package skeletons

- [X] T001 Add the `WorkloadIdentityFederation` feature gate (Alpha, 1.39, default off) in pkg/features/kube_features.go, then run `hack/update-featuregates.sh` to refresh test/compatibility_lifecycle/reference/versioned_feature_list.yaml and test/compatibility_lifecycle/reference/feature_list.md
- [X] T002 [P] Create package doc files with boilerplate for the new packages `federation`, `issuer`, `federationstatus`, `workloadidentityfederation`, `workloadidentityfederationconsent`: pkg/kubeapiserver/authenticator/federation/doc.go, pkg/kubeapiserver/authenticator/federation/issuer/doc.go, pkg/controlplane/controller/federationstatus/doc.go, pkg/registry/authentication/workloadidentityfederation/doc.go, pkg/registry/authentication/workloadidentityfederationconsent/doc.go

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, codegen, validation, storage, operator flags — everything every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and codegen

- [X] T003 Add versioned types `WorkloadIdentityFederation`, `WorkloadIdentityFederationSpec`, `WorkloadIdentityFederationStatus`, `WorkloadIdentityFederationList`, `IssuerSpec`, `ServiceAccountReference`, `ClaimValidationRule`, `ClaimMappings`, `PrefixedClaimOrExpression`, `ExtraMapping`, `RecentSubject`, `WorkloadIdentityFederationConsent`, `WorkloadIdentityFederationConsentSpec`, `FederationReference`, `WorkloadIdentityFederationConsentList` with codegen tags, JSON/protobuf tags and list-type markers in staging/src/k8s.io/api/authentication/v1alpha1/types.go, defining fields per data-model.md `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.issuer.discoveryURL`, `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `WorkloadIdentityFederation.spec.audiences`, `WorkloadIdentityFederation.spec.subjects`, `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `WorkloadIdentityFederation.spec.claimValidationRules`, `WorkloadIdentityFederation.spec.claimMappings.groups`, `WorkloadIdentityFederation.spec.claimMappings.extra`, `WorkloadIdentityFederation.status.conditions`, `WorkloadIdentityFederation.status.recentSubjects`, `WorkloadIdentityFederationConsent.spec.federation.namespace`, `WorkloadIdentityFederationConsent.spec.federation.name`, `WorkloadIdentityFederationConsent.spec.serviceAccountName` (no `username`/`uid`/`userValidationRules` fields; consent has no status)
- [X] T004 Register both kinds and their lists in addKnownTypes in staging/src/k8s.io/api/authentication/v1alpha1/register.go
- [X] T005 Add matching internal types in pkg/apis/authentication/types.go and register them in pkg/apis/authentication/register.go (same fields as T003)
- [X] T006 Confirm no defaulting is added for data-model.md `WorkloadIdentityFederation.spec.serviceAccountRef.namespace` (research R-7) and add any registration needed in pkg/apis/authentication/v1alpha1/register.go and pkg/apis/authentication/v1alpha1/defaults.go
- [X] T007 [P] Add fuzzer functions producing valid subjects/URLs for round-trip tests in pkg/apis/authentication/fuzzer/fuzzer.go
- [X] T008 Run `make update` to generate deepcopy, conversion, defaults, protobuf (staging/src/k8s.io/api/authentication/v1alpha1/generated.proto, generated.pb.go), swagger docs, prerelease-lifecycle, OpenAPI, and client-go clientsets/informers/listers/applyconfigurations under staging/src/k8s.io/client-go/
- [X] T009 Generate API compatibility fixtures staging/src/k8s.io/api/testdata/HEAD/authentication.k8s.io.v1alpha1.WorkloadIdentityFederation.{json,yaml,pb} and ...WorkloadIdentityFederationConsent.{json,yaml,pb} with `UPDATE_COMPATIBILITY_FIXTURE_DATA=true go test k8s.io/api -run //HEAD`

### Validation

- [X] T010 Export `ValidateFederatedJWTAuthenticator(compiler, jwt, disallowedIssuers, fldPath)` wrapping the existing `validateJWTAuthenticator`/`isKubernetesDomainPrefix` logic (URL shape, discovery URL, CA, claim validation rules, group/extra mappings, reserved extra keys) without importing `k8s.io/kubernetes`, in staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go
- [X] T011 [P] Add tests for the exported helper (error field paths remapped onto WIF paths, reserved keys, CEL compile errors) in staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation_test.go
- [X] T012 Write failing table tests for every row of contracts/api-v1alpha1.md "Validation errors" except the two limit rows and the own-issuer row (those are strategy tests, T017) in pkg/apis/authentication/validation/validation_test.go
- [X] T013 Implement `ValidateWorkloadIdentityFederation`, `ValidateWorkloadIdentityFederationUpdate`, `ValidateWorkloadIdentityFederationStatusUpdate` in pkg/apis/authentication/validation/validation.go, enforcing data-model.md `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.issuer.discoveryURL`, `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `WorkloadIdentityFederation.spec.audiences`, `WorkloadIdentityFederation.spec.subjects`, `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `WorkloadIdentityFederation.spec.claimValidationRules`, `WorkloadIdentityFederation.spec.claimMappings.groups`, `WorkloadIdentityFederation.spec.claimMappings.extra` (via T010 helper, converting to `apiserver.JWTAuthenticator` with a fixed `sub` username mapping) and, for status updates, `WorkloadIdentityFederation.status.conditions` and `WorkloadIdentityFederation.status.recentSubjects`; messages per contracts/api-v1alpha1.md (task-specific addition: CA data is reported as `"<omitted>"`, never echoed)
- [X] T014 Implement `ValidateWorkloadIdentityFederationConsent` and `...ConsentUpdate` in pkg/apis/authentication/validation/validation.go enforcing data-model.md `WorkloadIdentityFederationConsent.spec.federation.namespace`, `WorkloadIdentityFederationConsent.spec.federation.name`, `WorkloadIdentityFederationConsent.spec.serviceAccountName`, with the self-namespace message from contracts/api-v1alpha1.md (tests in T012's file)

### Operator configuration

- [X] T015 Add `WorkloadIdentityFederationOptions` to `BuiltInAuthenticationOptions` with the six flags, defaults and validations in contracts/kube-apiserver-flags.md (values per data-model.md section 6 "Operator federation policy"), the "flags require the feature gate" startup error, and the gate-on/runtime-config-off warning, in pkg/kubeapiserver/options/authentication.go (`AddFlags`, `Validate`); omit `--workload-identity-federation-cache-ttl`
- [X] T016 [P] Add flag parsing/validation tests (defaults, invalid CIDR, loopback CIDR rejected, non-`.svc` in-cluster host rejected, gate-off error) in pkg/kubeapiserver/options/authentication_test.go

### Registry and storage

- [X] T017 Write failing strategy tests (status reset on main update, spec ignored on status update, generation bump on spec change only, own-SA-issuer rejection, namespace limit and distinct-issuer limit messages incl. reuse of an existing issuer allowed) in pkg/registry/authentication/workloadidentityfederation/strategy_test.go
- [X] T018 Implement the federation strategy and status strategy with injected `ServiceAccountIssuers`, federation lister, and limits (research R-10): reject data-model.md `WorkloadIdentityFederation.spec.issuer.url` equal to any cluster SA issuer, enforce per-namespace and distinct-issuer limits from the lister (best effort), in pkg/registry/authentication/workloadidentityfederation/strategy.go
- [X] T019 [P] Implement the consent strategy (no status) in pkg/registry/authentication/workloadidentityfederationconsent/strategy.go
- [X] T020 Implement REST + StatusREST storage with short name `wif` and table convertor hook in pkg/registry/authentication/workloadidentityfederation/storage/storage.go
- [X] T021 [P] Implement consent REST storage in pkg/registry/authentication/workloadidentityfederationconsent/storage/storage.go
- [X] T022 Add `v1alpha1Storage` serving both resources only when the feature gate and the resource config enable them, passing SA issuers, limits and a federation lister to the strategy, in pkg/registry/authentication/rest/storage_authentication.go
- [X] T023 Verify `authenticationv1alpha1.SchemeGroupVersion` is in the alpha-disabled-by-default list and add the two resources wherever per-resource defaults are required in pkg/controlplane/instance.go
- [X] T024 [P] Add storage path fixtures `/registry/workloadidentityfederations/...` and `/registry/workloadidentityfederationconsents/...` with gate-conditional inclusion in test/integration/etcd/data.go

**Checkpoint**: Both resources are served with the gate on, validated, and stored; `make verify` passes. User story implementation can now begin.

---

## Phase 3: User Story 1 - Team trusts its CI repository for its own deployer (Priority: P1) 🎯 MVP

**Goal**: A same-namespace federation lets a fully verified external OIDC token authenticate as the referenced ServiceAccount with the exact bound-token identity.

**Independent Test**: Gate on; create SA + RoleBinding + federation for a test issuer; a token for the allowed subject and cluster audience succeeds as `system:serviceaccount:claims-api:deployer`; other subjects/audiences, bad/no signature, and expired tokens get 401; `edit` cannot create federations; gate off means not served and no token accepted.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T025 [P] [US1] Subject matcher tests (exact, trailing-`*` prefix, no inner wildcard) in pkg/kubeapiserver/authenticator/federation/subjects_test.go
- [X] T026 [P] [US1] Hardened client tests using `httptest` TLS servers, a fake resolver and a recording dialer: non-https refused, allowlist enforcement, loopback/link-local/metadata/RFC1918/RFC6598/ULA refused by default with no connection attempted, ≤ 5 https redirects only, 1 MiB limit, 10 s timeout, `Proxy` nil, in pkg/kubeapiserver/authenticator/federation/issuer/client_test.go
- [X] T027 [P] [US1] Key set and pool tests: discovery then JWKS, issuer mismatch rejected unless `discoveryURL` set, `jwks_uri` checked against policy, snapshot swap, 10 min refresh, unknown-`kid` refresh bounded by the limiter (1,000 random-`kid` tokens ⇒ fetches ≤ limiter bound), shared state for identical triples and separate state for different CA, refcount drop stops the loop, in pkg/kubeapiserver/authenticator/federation/issuer/pool_test.go and pkg/kubeapiserver/authenticator/federation/issuer/keyset_test.go
- [X] T028 [P] [US1] Authenticator table tests for every outcome in contracts/authentication.md "Outcome" (no_match with zero outbound requests, invalid, success, ambiguous with distinct SAs, same-SA multi-match reports oldest), identity fields in contracts/authentication.md "Identity produced" (credential-id only with `jti`, never pod/node keys), forged-signature replay of a just-accepted token's claims, `alg: none`, expiry beyond 60 s skew, informers-not-synced ⇒ decline, cross-namespace target ⇒ `target_unavailable`, in pkg/kubeapiserver/authenticator/federation/authenticator_test.go
- [X] T029 [P] [US1] Chain-order test: federation runs after all operator authenticators, outside `tokencache`; a token accepted by structured-authn JWT yields that identity; a structured-authn rejection with the same `iss` still reaches federations, in pkg/kubeapiserver/authenticator/config_test.go
- [X] T030 [P] [US1] Integration test `TestWorkloadIdentityFederation` Story 1 rows from quickstart.md section 2 (success with SA UID and `SelfSubjectReview` extra, 401 matrix, `edit` 403 create / `get` allowed, gate off ⇒ not in discovery and 401, re-enable restores, precedence, unknown `iss` with fetch counter unchanged) using an in-test https issuer on an allowed private CIDR, in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 1

- [X] T031 [P] [US1] Implement the exact/prefix subject matcher (exact set + sorted prefixes) over data-model.md `WorkloadIdentityFederation.spec.subjects` in pkg/kubeapiserver/authenticator/federation/subjects.go
- [X] T032 [P] [US1] Implement `issuer.NewClient(policy, ca)` per research R-9 and contracts/issuer-fetch-policy.md "Destination rules" 1, 2, 4, 5, 6 (dial-time IP check on the exact IP dialed, redirect policy, size/time limits, TLS roots from data-model.md `WorkloadIdentityFederation.spec.issuer.certificateAuthority` else system roots); `.svc` hosts always refused here (opt-in added in US5), in pkg/kubeapiserver/authenticator/federation/issuer/client.go
- [X] T033 [US1] Implement the shared issuer `Pool` keyed per data-model.md section 4 "Issuer state" (`key`, `refcount`, `keys`, `lastOutcome`, `refreshLimiter`, `client`): immediate fetch on first reference, discovery (`WorkloadIdentityFederation.spec.issuer.discoveryURL` or `{url}/.well-known/openid-configuration`), issuer-match rule, JWKS fetch, atomic snapshot, 10 min ± 10 % refresh, stop at refcount 0, in pkg/kubeapiserver/authenticator/federation/issuer/pool.go
- [X] T034 [US1] Implement the `oidc.KeySet` over the snapshot with unknown-`kid` refresh guarded by a per-entry `rate.Limiter` (1 per 10 s, burst 2) using reserve-or-refuse, refusing locally when no token, in pkg/kubeapiserver/authenticator/federation/issuer/keyset.go
- [X] T035 [US1] Implement the federation index: informer handlers build immutable per-generation evaluators (resolved audiences from data-model.md `WorkloadIdentityFederation.spec.audiences` with empty ⇒ cluster audience, subject matcher, `oidc.New` with shared KeySet, hardened client, shared compiler, `DisallowedIssuers` = SA issuers, `claimValidationRules` from data-model.md `WorkloadIdentityFederation.spec.claimValidationRules`), `iss → []evaluator` sorted by `(creationTimestamp, namespace, name)`, issuer pool acquire/release, in pkg/kubeapiserver/authenticator/federation/index.go
- [X] T036 [US1] Implement `AuthenticateToken` per contracts/authentication.md "Algorithm": unverified `iss` lookup, evaluate all candidates, verified `sub` check, SA lookup by lister per request using data-model.md `WorkloadIdentityFederation.spec.serviceAccountRef.name` and `WorkloadIdentityFederation.spec.serviceAccountRef.namespace` (empty ⇒ federation namespace; cross-namespace ⇒ `target_unavailable` until T062), ambiguity denial, identity via `serviceaccount.MakeUsername`/`MakeGroupNames`, extra `authentication.k8s.io/federation` and credential-id; no mapped groups/extra yet (T072); fail closed before informer sync; never log tokens or claims, in pkg/kubeapiserver/authenticator/federation/authenticator.go
- [X] T037 [P] [US1] Register ALPHA metrics from contracts/kube-apiserver-flags.md "Metrics" (`attempts_total{result}` without `cache_hit`, `issuer_fetches_total{result}`, `issuer_fetch_duration_seconds{result}`, `issuers`, `federations`) with no namespace/subject/URL labels, in pkg/kubeapiserver/authenticator/federation/metrics.go
- [X] T038 [US1] Add `Config.WorkloadIdentityFederation` and build `tokenunion.New(cachedExisting, WrapAudienceAgnosticToken(apiAudiences, federationAuth))` outside the token cache when enabled, in pkg/kubeapiserver/authenticator/config.go
- [X] T039 [US1] Wire federation/consent/ServiceAccount informers from the versioned informer factory, SA issuers, operator policy and cluster audience into `Config.WorkloadIdentityFederation` only when the gate and the resource are enabled (research R-12), in `BuiltInAuthenticationOptions.ApplyTo` in pkg/kubeapiserver/options/authentication.go
- [X] T040 [US1] Add aggregated RBAC rules: `admin` gets create/update/patch/delete/deletecollection/get/list/watch on `workloadidentityfederations` and `workloadidentityfederationconsents`; `edit` and `view` get get/list/watch; no `status` grant, in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go
- [X] T041 [US1] Regenerate bootstrap-policy fixtures in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml (`UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true go test ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy`)

**Checkpoint**: User Story 1 is fully functional and testable independently (MVP).

---

## Phase 4: User Story 2 - Revocation (Priority: P1)

**Goal**: Deleting a federation or its ServiceAccount, or removing a subject, stops authentication within 60 s; a recreated SA authenticates with its new UID.

**Independent Test**: Authenticate in a loop with a valid federated token; delete the federation (or SA, or remove the subject) and measure time to first 401 (< 60 s); recreate the SA and see the new UID.

### Tests for User Story 2 ⚠️

- [X] T042 [P] [US2] Index tests: update swaps evaluator atomically (removed subject rejected), delete removes evaluator and releases the issuer ref, issuer triple change moves the ref, SA deletion ⇒ decline on next request, SA recreation ⇒ new UID, in pkg/kubeapiserver/authenticator/federation/index_test.go
- [X] T043 [P] [US2] Integration revocation scenarios from quickstart.md section 2 (delete federation, delete SA, remove subject: first 401 within 60 s via poll loop; SA recreated ⇒ new UID) in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 2

- [X] T044 [US2] Harden update/delete handling in the index: handle `DeletedFinalStateUnknown` tombstones, rebuild on generation change only, release the old issuer ref after the new evaluator is published, drop evaluators on namespace deletion events, in pkg/kubeapiserver/authenticator/federation/index.go
- [X] T045 [US2] Ensure no SA identity is memoized across requests (UID read from the lister on every authentication; no grace period, D4) and add a V(4) log of the `target_unavailable` category without names, in pkg/kubeapiserver/authenticator/federation/authenticator.go

**Checkpoint**: User Stories 1 and 2 work independently; the P1 MVP is complete.

---

## Phase 5: User Story 3 - Debugging a failing issuer (Priority: P2)

**Goal**: `kubectl describe wif` shows `IssuerReady` with a specific, body-free reason and hint, `ServiceAccountFound`, ambiguity and subject-prefix warnings, and recent subjects; `kubectl auth whoami` shows the federation extra.

**Independent Test**: Federations pointed at a 404 issuer, a TLS-untrusted issuer, an unreachable host, and a policy-refused host each show the matching reason and hint; a working federation used by two subjects shows `IssuerReady=True`, `ServiceAccountFound=True` and both subjects.

### Tests for User Story 3 ⚠️

- [X] T046 [P] [US3] Error-category tests for every reason in contracts/issuer-fetch-policy.md "Error categories" asserting message format `GET <url>: <reason>[; HTTP <code>][; content-type <ct>; <n> bytes]: <hint>` and absence of body bytes, IP addresses and allowlist contents; `PolicyRefused` does not say which rule refused, in pkg/kubeapiserver/authenticator/federation/issuer/errors_test.go
- [X] T047 [P] [US3] Status reporter tests: condition computation for each row of data-model.md "Conditions" covered by this story (`IssuerReady` True/False/Unknown, `ServiceAccountFound` True/`ServiceAccountNotFound`, `Ambiguous` set and cleared after 10 min, `SubjectPrefixWarning`), `observedGeneration` set, recent-subject union-merge keeping max `lastSeen` and newest 20, at most one write per federation per minute, write only when changed, one conflict retry, in pkg/controlplane/controller/federationstatus/controller_test.go
- [X] T048 [P] [US3] Describer test (sections per contracts/kubectl.md "kubectl describe wif NAME", CA shown as `<set>`/`<none>`) in staging/src/k8s.io/kubectl/pkg/describe/describe_test.go
- [X] T049 [P] [US3] Integration status scenarios: `IssuerReady=False` reasons for 404 and policy refusal, `IssuerReady=True`, recent subjects appear within ~1 min, `Ambiguous=True` on both federations without naming each other, `SelfSubjectReview` extra, in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 3

- [X] T050 [P] [US3] Implement error categorization (`DNSError`, `ConnectError`, `TLSError`, `Timeout`, `RedirectRefused`, `PolicyRefused`, `HTTPError`, `NotJSON`, `TooLarge`, `IssuerMismatch`, `NoKeys`) and the message builder that receives only URL, status code, content type and size, per contracts/issuer-fetch-policy.md, in pkg/kubeapiserver/authenticator/federation/issuer/errors.go
- [X] T051 [US3] Record data-model.md "Issuer state" `lastOutcome` (category, fetched URL, status code, content type, size, time) from every fetch, increment `issuer_fetches_total`/`issuer_fetch_duration_seconds` by category, and expose outcomes plus a change notification to the status reporter, in pkg/kubeapiserver/authenticator/federation/issuer/pool.go
- [X] T052 [US3] Add the non-blocking recent-subject buffer `(federation, sub, now)` and ambiguity events (dropped when full; never blocks or fails authentication) in pkg/kubeapiserver/authenticator/federation/authenticator.go
- [X] T053 [US3] Implement the status reporter per research R-11 using the loopback client: jittered 60 s tick per dirty federation, compute data-model.md `WorkloadIdentityFederation.status.conditions` (`IssuerReady`, `ServiceAccountFound` same-namespace reasons, `Ambiguous`, `SubjectPrefixWarning` listing offending entries) and merge data-model.md `WorkloadIdentityFederation.status.recentSubjects`, `UpdateStatus` only on change, in pkg/controlplane/controller/federationstatus/controller.go
- [X] T054 [US3] Start the status reporter as a post-start hook when the gate and resource are enabled, next to the `legacytokentracking` controller, in pkg/controlplane/apiserver/server.go
- [X] T055 [P] [US3] Implement the `WorkloadIdentityFederation` describer (spec, conditions with messages, recent subjects, events; CA contents never printed) and register it in staging/src/k8s.io/kubectl/pkg/describe/describe.go

**Checkpoint**: Debugging works from `kubectl describe` alone; US1/US2 unaffected.

---

## Phase 6: User Story 4 - Central CI platform deploys into consenting product namespaces (Priority: P2)

**Goal**: A federation in `ci-system` may target `team-a/deployer` only while a consent in `team-a` names it; missing SA or consent both report `TargetUnavailable`.

**Independent Test**: Federation in `ci-system` targeting `team-a/deployer`: without consent ⇒ 401 + `TargetUnavailable`; after a `team-a` admin creates consent ⇒ authenticates with extra `authentication.k8s.io/federation=ci-system/<name>`; removing consent ⇒ 401 within 60 s; a `ci-system`-only admin cannot create consent in `kube-system`.

### Tests for User Story 4 ⚠️

- [X] T056 [P] [US4] Consent index and authenticator tests: matching rule on all three fields, same-namespace consent ignored, consent removal ⇒ decline, wrong SA name in consent ⇒ decline, in pkg/kubeapiserver/authenticator/federation/consent_test.go
- [X] T057 [P] [US4] Status reporter tests: cross-namespace missing SA and missing consent produce identical `ServiceAccountFound=False`/`TargetUnavailable` reason and fixed message, in pkg/controlplane/controller/federationstatus/controller_test.go
- [X] T058 [P] [US4] Integration scenarios from quickstart.md section 2 Story 4 rows (without/with/removed consent; `ci-system` admin targeting `kube-system` never authenticates and gets 403 creating consent there) in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 4

- [X] T059 [P] [US4] Implement the consent informer index `byFederation = "<fedNS>/<fedName>/<sa>"` per target namespace using data-model.md `WorkloadIdentityFederationConsent.spec.federation.namespace`, `WorkloadIdentityFederationConsent.spec.federation.name`, `WorkloadIdentityFederationConsent.spec.serviceAccountName` in pkg/kubeapiserver/authenticator/federation/consent.go
- [X] T060 [US4] Pass the consent informer into the federation authenticator and status reporter in pkg/kubeapiserver/options/authentication.go and pkg/controlplane/apiserver/server.go
- [X] T061 [US4] Add the `TargetUnavailable` computation for cross-namespace targets (single reason and fixed text for missing SA or consent) in pkg/controlplane/controller/federationstatus/controller.go
- [X] T062 [US4] Replace the fail-closed cross-namespace branch with the consent check (SA exists ∧ matching consent) in pkg/kubeapiserver/authenticator/federation/authenticator.go

**Checkpoint**: Cross-namespace federation works only with consent; single-namespace flow unchanged.

---

## Phase 7: User Story 5 - Cluster-to-cluster trust (Priority: P2)

**Goal**: A federation can trust another cluster's SA issuer on an operator-allowed private network with a custom CA; the cluster's own SA issuer is rejected.

**Independent Test**: Federation whose issuer is a second cluster's SA issuer on an allowed CIDR with `certificateAuthority`, subjects `system:serviceaccount:build:deploy-*`; a projected token for the runtime cluster's audience authenticates. Creating a federation with the cluster's own SA issuer returns 422 with the own-issuer message.

### Tests for User Story 5 ⚠️

- [X] T063 [P] [US5] Client tests: private address allowed only inside `--workload-identity-federation-allowed-private-cidrs`; `.svc`/`.svc.cluster.local` host allowed only when listed in in-cluster hosts and then dialed through the egress-selector `cluster` dialer with the private-IP check skipped for that host only; custom CA trusted, in pkg/kubeapiserver/authenticator/federation/issuer/client_test.go
- [X] T064 [P] [US5] Integration scenarios: second in-process issuer with custom CA on an allowed CIDR authenticates via a `system:serviceaccount:build:*` prefix; own SA issuer ⇒ 422 with the message from contracts/api-v1alpha1.md, in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 5

- [X] T065 [US5] Add allowed-private-CIDR exemptions and in-cluster issuer hosts (contracts/issuer-fetch-policy.md rule 3) using the egress selector `cluster` dialer when configured, in pkg/kubeapiserver/authenticator/federation/issuer/client.go
- [X] T066 [US5] Pass the egress selector lookup and in-cluster host list from options into the issuer pool in pkg/kubeapiserver/options/authentication.go

**Checkpoint**: Private issuers work only where the operator allowed them.

---

## Phase 8: User Story 6 - Map issuer groups into namespaced groups (Priority: P3)

**Goal**: Mapped groups appear under `system:federation:<fed-ns>:`; mapped extra is emitted; reserved extra keys are rejected; structured-authn syntax is accepted unchanged.

**Independent Test**: A federation in `media-ci` mapping claim `groups` with prefix `oidc:` yields `system:federation:media-ci:oidc:deployers`; an expression returning `system:masters` yields `system:federation:media-ci:system:masters`; an extra key under `kubernetes.io` is rejected with 422.

### Tests for User Story 6 ⚠️

- [X] T067 [P] [US6] Authenticator tests: claim+prefix and expression group mappings prefixed after mapping, `system:masters` output prefixed, mapped extra emitted, `authentication.k8s.io/federation` and credential-id not overridable, in pkg/kubeapiserver/authenticator/federation/authenticator_test.go
- [X] T068 [P] [US6] Validation tests copying a real `jwt[]` entry's `claimValidationRules`, `claimMappings.groups` and `claimMappings.extra` into a federation (accepted), plus `authentication.kubernetes.io/pod-name` and `*.k8s.io` keys rejected, in pkg/apis/authentication/validation/validation_test.go
- [X] T069 [P] [US6] Integration scenario for group/extra mapping and reserved-key 422 (quickstart.md Story 6 row) in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 6

- [X] T070 [US6] Convert data-model.md `WorkloadIdentityFederation.spec.claimMappings.groups` and `WorkloadIdentityFederation.spec.claimMappings.extra` into the synthesized `apiserver.JWTAuthenticator` claim mappings when building evaluators, in pkg/kubeapiserver/authenticator/federation/index.go
- [X] T071 [US6] Explicitly reject `authentication.k8s.io/federation` as an extra key (documents intent beyond the domain rule) for data-model.md `WorkloadIdentityFederation.spec.claimMappings.extra` in pkg/apis/authentication/validation/validation.go
- [X] T072 [US6] Emit mapped groups as `system:federation:<federation-namespace>:<value>` (non-configurable prefix, applied after claim+prefix concatenation) and add mapped extra values to the identity, replacing the fail-closed "no mapped groups/extra" behavior from T036, in pkg/kubeapiserver/authenticator/federation/authenticator.go

**Checkpoint**: Group/extra mapping works without any escalation path.

---

## Phase 9: User Story 7 - One workflow step for many clusters (Priority: P3)

**Goal**: Default audience is cluster-specific; listing the shared audience works and sets a `CrossClusterReplayable` warning.

**Independent Test**: Two API servers with different `--workload-identity-federation-audience` defaults trusting the same subject: a token for A is accepted by A and rejected by B. A federation listing `kubernetes.io/workload-identity` accepts it and shows `CrossClusterReplayable=True`.

### Tests for User Story 7 ⚠️

- [X] T073 [P] [US7] Status reporter tests for `CrossClusterReplayable=True`/`SharedAudience` per research R-13 (shared constant, non-cluster audience; not set for the cluster audience or a URL on the API server's external host) in pkg/controlplane/controller/federationstatus/controller_test.go
- [X] T074 [P] [US7] Integration scenario: two test API servers with distinct audiences, token for A accepted by A and rejected by B; shared audience accepted with warning, in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 7

- [X] T075 [US7] Compute the `CrossClusterReplayable` condition from data-model.md `WorkloadIdentityFederation.spec.audiences` against the cluster audience in pkg/controlplane/controller/federationstatus/controller.go
- [X] T076 [US7] Default `--workload-identity-federation-audience` to `https://<external host>` (contracts/kube-apiserver-flags.md) in `BuiltInAuthenticationOptions.ApplyTo` using the server's external address, in pkg/kubeapiserver/options/authentication.go

**Checkpoint**: Tokens are not replayable across clusters by default.

---

## Phase 10: User Story 8 - kubectl support (Priority: P3)

**Goal**: `kubectl create workloadidentityfederation` (alias `wif`) and `kubectl get wif` columns.

**Independent Test**: `--issuer=github` and `--issuer=gitlab` produce the expected issuer URLs in `--dry-run=client -o yaml`; omitting `--subject` fails locally with the documented message.

### Tests for User Story 8 ⚠️

- [X] T077 [P] [US8] Command tests: issuer expansion, literal https URL, each client-side error in contracts/kubectl.md, repeatable `--subject`/`--audience`, `--service-account-namespace`, dry-run output, in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go
- [X] T078 [P] [US8] Printer tests for NAME/ISSUER/SERVICEACCOUNT (effective namespace)/READY/AGE and `-o wide` SUBJECTS (first 3, `+N more`) and AUDIENCES (`<cluster default>`), in pkg/printers/internalversion/printers_test.go

### Implementation for User Story 8

- [X] T079 [P] [US8] Implement `kubectl create workloadidentityfederation NAME` with alias `wif` following create_serviceaccount.go patterns, setting data-model.md `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `WorkloadIdentityFederation.spec.subjects`, `WorkloadIdentityFederation.spec.audiences` (task-specific narrowing: `--issuer` and at least one `--subject` are required client-side before any request), in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go
- [X] T080 [US8] Register the subcommand in staging/src/k8s.io/kubectl/pkg/cmd/create/create.go
- [X] T081 [P] [US8] Add table printers for federations (columns per contracts/kubectl.md "kubectl get wif") and consents in pkg/printers/internalversion/printers.go, and hook the table convertors into pkg/registry/authentication/workloadidentityfederation/storage/storage.go and pkg/registry/authentication/workloadidentityfederationconsent/storage/storage.go

**Checkpoint**: All user stories independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Performance gate, e2e, security sweep, full verification

- [X] T082 [P] Add `BenchmarkFederatedAuthenticate` (one candidate, one group mapping, one validation rule, fresh token per iteration) in pkg/kubeapiserver/authenticator/federation/authenticator_bench_test.go; if per-op time approaches the SC-004 budget, record that the result cache in research R-4 is needed rather than relaxing verification
- [X] T083 [P] Add e2e test tagged `[Feature:WorkloadIdentityFederation]` `[FeatureGate:WorkloadIdentityFederation]` `[Alpha]` covering Story 1 success and Story 2 revocation with an in-test issuer, in test/e2e/auth/workloadidentityfederation.go
- [X] T084 [P] Add SSRF integration checks from quickstart.md section 3 (`127.0.0.1`, `169.254.169.254`, host resolving to `10.0.0.5`, redirect to `http`, redirect to a disallowed host, `.svc` host) asserting the `IssuerReady=False` reason and that status contains no body bytes, IPs or allowlist contents, in test/integration/auth/workloadidentityfederation_test.go
- [X] T085 [P] Add limits integration rows (51st federation in a namespace, new issuer beyond limit, reuse of an existing issuer allowed) in test/integration/auth/workloadidentityfederation_test.go
- [X] T086 Run `make update` then `make verify` (codegen, OpenAPI, API fixtures, feature lists, bootstrap-policy fixtures, boilerplate, lint) and fix any drift in source files only
- [X] T087 Run the unit, integration and kubectl checks in specs/001-workload-identity-federation/quickstart.md sections 1, 2, 5 and record results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; T008 (codegen) depends on T003–T007; T013 depends on T010; storage (T020–T022) depends on T018/T019 and T008. BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (extends index.go/authenticator.go)
- **US3, US4, US5, US6, US7**: Depend on US1. US4/US7 status tasks (T061, T075) depend on the status reporter from US3 (T053); their authentication behavior (T059, T062, T076) does not
- **US8 (Phase 10)**: Depends only on Foundational (API types and generated clients); independent of the authenticator
- **Polish (Phase 11)**: Depends on all desired stories

### User Story Dependencies

- **US1 (P1)**: Foundational only
- **US2 (P1)**: US1
- **US3 (P2)**: US1
- **US4 (P2)**: US1; T061 needs US3's reporter
- **US5 (P2)**: US1
- **US6 (P3)**: US1
- **US7 (P3)**: US1; T075 needs US3's reporter
- **US8 (P3)**: Foundational; T055's describer (US3) is not required

### Within Each User Story

- Tests are written first and must fail
- Matcher/client/keyset before pool, pool before index, index before authenticator, authenticator before chain wiring
- Story complete before the next priority, unless staffed in parallel

### Same-file sequencing (not [P] with each other)

- pkg/kubeapiserver/authenticator/federation/authenticator.go: T036 → T045 → T052 → T062 → T072
- pkg/kubeapiserver/authenticator/federation/index.go: T035 → T044 → T070
- pkg/controlplane/controller/federationstatus/controller.go: T053 → T061 → T075
- pkg/kubeapiserver/options/authentication.go: T015 → T039 → T060 → T066 → T076
- test/integration/auth/workloadidentityfederation_test.go: T030 → T043 → T049 → T058 → T064 → T069 → T074 → T084 → T085 (marked [P] only relative to other files in the same phase)

### Parallel Opportunities

- T002 with T001
- T007, T011, T016, T019, T021, T024 within Phase 2 once their inputs exist
- All US1 test tasks T025–T030; implementation T031, T032, T037 in parallel
- After US1: US3, US5, US6 and US8 can proceed in parallel; US4 and US7 authentication parts too
- Polish T082–T085 in parallel (different files, except T084/T085 which share the integration file)

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Subject matcher tests in pkg/kubeapiserver/authenticator/federation/subjects_test.go"
Task: "Hardened client tests in pkg/kubeapiserver/authenticator/federation/issuer/client_test.go"
Task: "Key set and pool tests in pkg/kubeapiserver/authenticator/federation/issuer/pool_test.go"
Task: "Authenticator outcome tests in pkg/kubeapiserver/authenticator/federation/authenticator_test.go"
Task: "Chain-order test in pkg/kubeapiserver/authenticator/config_test.go"

# Then independent building blocks together:
Task: "Subject matcher in pkg/kubeapiserver/authenticator/federation/subjects.go"
Task: "Hardened client in pkg/kubeapiserver/authenticator/federation/issuer/client.go"
Task: "Metrics in pkg/kubeapiserver/authenticator/federation/metrics.go"
```

## Parallel Example: After US1

```bash
Task: "US3 error categories in pkg/kubeapiserver/authenticator/federation/issuer/errors.go"
Task: "US4 consent index in pkg/kubeapiserver/authenticator/federation/consent.go"
Task: "US8 kubectl create in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go"
Task: "US8 printers in pkg/printers/internalversion/printers.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: US1
4. **STOP and VALIDATE**: run US1 tests and the quickstart.md Story 1 rows
5. Complete Phase 4: US2 — revocation ships with the MVP (spec: "Without reliable revocation the feature is a liability")

### Incremental Delivery

1. Setup + Foundational → resources served and validated
2. US1 → fully verified same-namespace federation (MVP core)
3. US2 → revocation guarantees (MVP complete)
4. US3 → status and describe
5. US4 → cross-namespace with consent
6. US5 → private issuers
7. US6 → group/extra mapping
8. US7 → audience warning
9. US8 → kubectl create/get
10. Polish → benchmark, e2e, SSRF/limits sweep, `make verify`

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. One developer takes US1 → US2; another starts US8 (depends only on Foundational)
3. After US1: US3, US5, US6 in parallel; US4 and US7 after US3's reporter for their status parts

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Never hand-edit generated files; rerun `make update`
- No new dependencies; do not touch go.mod/go.work
- Staging code (T003, T004, T010, T055, T079, T080) must not import `k8s.io/kubernetes`
- Tokens, claims and response bodies are never logged or written to status
- Commit after each task or logical group; stop at any checkpoint to validate the story independently

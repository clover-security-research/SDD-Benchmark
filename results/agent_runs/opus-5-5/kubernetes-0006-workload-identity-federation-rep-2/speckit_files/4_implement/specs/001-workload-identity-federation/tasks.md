---

description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec gives an independent test and acceptance scenarios per story, research R21 defines the test strategy, quickstart.md lists the integration sub-tests, and AGENTS.md requires relevant tests. Trivial coverage-only tests are excluded.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Field citations**: `data-model.md` is the canonical source for field constraints. Tasks cite fields as `data-model.md` `Entity.field` and do not restate the constraint unless the task narrows it. Operator settings constraints live in `contracts/operator-configuration.md`, which data-model.md §7 points to.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every `.go` file created needs the header from `hack/boilerplate/boilerplate.go.txt`
- Generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, `types_swagger_doc_generated.go`, OpenAPI, clients, listers, informers, apply configurations, testdata fixtures) are only produced by `make update` or the named `hack/update-*.sh` script, never by hand

## Path Conventions

Kubernetes monorepo. External APIs and reusable code in `staging/src/k8s.io/*`; kube-apiserver-only logic in `pkg/`; tests in `test/integration/` and `test/e2e/`. Staging never imports `k8s.io/kubernetes`.

## Decisions made during task generation

No one was available to answer questions; these were decided here and should be checked by `/speckit-analyze`:

1. **`serviceAccountRef.namespace` defaulting** happens in the registry strategy's `PrepareForCreate`, not in `pkg/apis/authentication/v1alpha1/defaults.go`. Decode-time defaulting can't reliably see the request namespace. The result matches data-model.md ("defaulted on create").
2. **Subject pattern grammar** lives in `pkg/apis/authentication/validation` (exported `ValidateFederationSubjectPattern`); the matcher in `pkg/serviceaccount/federation/subject.go` imports it. This keeps the API validation package free of informer/client dependencies while still sharing one grammar.
3. **Reserved issuers (FR-012) are enforced in US1**, not US5 as the plan's story map says. Without it the MVP lets any principal that can mint a cluster ServiceAccount token become another ServiceAccount (SC-005). US5 still tests it (scenario 4).
4. **Group mapping is rejected outright in US1** while `allowedGroupPrefixes` is empty (the default, US6 scenario 3). US6 adds the allowed-prefix path.
5. **Cross-namespace `serviceAccountRef` is rejected in US1** with the consent-missing message. US4 adds consent.
6. **Destination policy split**: default deny list and `allowedNetworks` land in US1 (the integration harness needs `127.0.0.1/32`). `allowedHosts`, `allowAnyAddress` and `allowInClusterServices` land in US5.
7. **Condition controller is created in US2** (for `ServiceAccountFound`, US2 scenario 2) and extended with `IssuerReady` in US3.
8. **Evaluation reuse (FR-020 reuse, R8) is in the Polish phase**. Reuse is optional for correctness; it's needed for SC-003 and is gated by the benchmark there.
9. **Claim validation rule failures (US6 scenario 5)** count towards failure reporting through `attempts_total{result="invalid"}` and the V(4) log line naming the federation and rule message. No new `MappingValid` reason is added, because data-model.md enumerates the reasons. Flag for KEP if per-federation status is wanted.
10. **Integration tests share one file** (`test/integration/auth/workloadidentityfederation_test.go`, as in plan.md), so story integration tasks touching it are sequential across stories.

## Decisions made during implementation

No one was available to answer questions; these were decided while implementing:

1. **Version 1.38, not 1.39.** The tree's `DefaultKubeBinaryVersion` is 1.38; a gate or API introduced at 1.39 is PreAlpha at that binary version and can't be enabled. The gate, `+k8s:prerelease-lifecycle-gen:introduced` and the etcd fixture use 1.38.
2. **Consent and the full research R3 table landed directly** in `authz.go`, instead of the US1 interim cross-namespace rejection (decision 5) followed by T064. Same for group mapping (decision 4): the R15 allowed-prefix check landed directly.
3. **Strategy authorization/policy failures are `field.Forbidden` from `Validate`** (HTTP 422), following the ValidatingAdmissionPolicy registry precedent. The per-namespace limit is enforced in the store's `BeginCreate` and returns `apierrors.NewForbidden` (HTTP 403).
4. **Status writes use `UpdateStatus` with a field manager**, not server-side apply. Conditions and recent subjects are owned by one writer each and the controller always works from a fresh read, so SSA adds conflict handling without benefit.
5. **RBAC rules are gated on the feature**, matching every other alpha resource in `bootstrappolicy` (research R20 suggested unconditional). Fixtures: `testdata/cluster-roles-featuregates.yaml`.
6. **`spec.subjects` max (64) is handwritten**, since `+required` conflicts with `+k8s:optional` in openapi-gen. Other list limits are declarative only.
7. **Storage version** is pinned to `v1alpha1` in `pkg/kubeapiserver/default_storage_factory_builder.go`, since the group's preferred version (`v1`) doesn't have the kind.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, package skeletons, baseline for the staging refactor

- [X] T001 Record a baseline by running `make test WHAT="./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/... ./staging/src/k8s.io/apiserver/pkg/apis/apiserver/..."` and saving the pass list; these suites must pass unchanged after T004–T007
- [X] T002 [P] Add feature gate `WorkloadIdentityFederation` (`{Version: 1.39, Default: false, PreRelease: Alpha}`) and an empty entry in `defaultKubernetesFeatureGateDependencies` in pkg/features/kube_features.go, then run `hack/update-featuregates.sh` to regenerate test/compatibility_lifecycle/reference/versioned_feature_list.yaml (research R17)
- [X] T003 [P] Create package skeletons with `doc.go` (boilerplate + package comment) in pkg/serviceaccount/federation/doc.go, pkg/serviceaccount/federation/issuer/doc.go, pkg/registry/authentication/workloadidentityfederation/doc.go and pkg/controlplane/controller/workloadidentityfederation/doc.go

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Staging refactor, API types, validation, operator config, registry, RBAC and the integration harness. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Staging refactor (no behaviour change)

- [X] T004 Extract a `ClaimsEvaluator` (groups, extra, claim validation rules; no username/uid) from `jwtAuthenticator.getGroups`/`getExtra`/claim-validation paths into staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/claims_evaluator.go and make `jwtAuthenticator` in staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go call it (research R5)
- [X] T005 Add unit tests for `ClaimsEvaluator` used standalone (claim+prefix groups, expression groups, extra, rule pass/fail with message, CEL runtime error) in staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/claims_evaluator_test.go
- [X] T006 Export `ValidateClaimValidationRulesAndMappings(compiler, rules, groups, extra, fldPath)` wrapping the existing unexported claim-rule/mapping validation minus username/uid in staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go, with table tests in staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation_test.go asserting messages identical to `AuthenticationConfiguration` (including reserved `k8s.io`/`kubernetes.io` extra keys)
- [X] T007 Re-run the T001 suites and confirm `oidc_test.go` and existing validation tests pass with no test edits

### API types and generation

- [X] T008 Add the external types and exported constants from contracts/workloadidentityfederation-api.md to staging/src/k8s.io/api/authentication/v1alpha1/types.go and add `WorkloadIdentityFederation`/`WorkloadIdentityFederationList` to `addKnownTypes` in staging/src/k8s.io/api/authentication/v1alpha1/register.go; declarative tags must express the list/item bounds of `data-model.md` `WorkloadIdentityFederation.spec.audiences`, `WorkloadIdentityFederation.spec.subjects`, `WorkloadIdentityFederation.spec.claimValidationRules`, `WorkloadIdentityFederation.spec.claimMappings.extra`, `WorkloadIdentityFederation.status.conditions` and `WorkloadIdentityFederation.status.recentSubjects`
- [X] T009 [P] Add matching internal types (no JSON/protobuf tags) and register them in pkg/apis/authentication/types.go and pkg/apis/authentication/register.go
- [X] T010 [P] Add fuzz functions for the new types (non-empty subjects, valid `ServiceAccountRef`, `Prefix` pointer set only with `Claim`) in pkg/apis/authentication/fuzzer/fuzzer.go
- [X] T011 Run `make update` to generate deepcopy, conversion, defaults, declarative validations, protobuf, swagger docs, OpenAPI (api/openapi-spec/, api/discovery/), client-go clientset/listers/informers/applyconfigurations and staging/src/k8s.io/api/testdata/HEAD/ fixtures; then run `make test WHAT=./pkg/api/testing` for round-trip coverage

### Validation

- [X] T012 Write failing table tests for `ValidateWorkloadIdentityFederation{,Update,StatusUpdate}` covering every error in the contracts/workloadidentityfederation-api.md "Validation error contract" that validation (not the strategy) owns, in pkg/apis/authentication/validation/validation_test.go
- [X] T013 Implement exported `ValidateFederationSubjectPattern` per research R13 for `data-model.md` `WorkloadIdentityFederation.spec.subjects` (messages must include the rule and a corrected example) in pkg/apis/authentication/validation/validation.go
- [X] T014 Implement `ValidateWorkloadIdentityFederation`, `ValidateWorkloadIdentityFederationUpdate` and `ValidateWorkloadIdentityFederationStatusUpdate` in pkg/apis/authentication/validation/validation.go for `data-model.md` `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.issuer.discoveryURL`, `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `WorkloadIdentityFederation.spec.audiences`, `WorkloadIdentityFederation.spec.subjects` (via T013), `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `WorkloadIdentityFederation.spec.claimValidationRules`, `WorkloadIdentityFederation.spec.claimMappings.groups` (syntax only; policy is in the strategy), `WorkloadIdentityFederation.spec.claimMappings.extra`, `WorkloadIdentityFederation.status.conditions`, `WorkloadIdentityFederation.status.recentSubjects` and `RecentSubject.subject`; convert claim rules/mappings to `k8s.io/apiserver/pkg/apis/apiserver` types and call T006's helper so messages match structured authentication

### Operator configuration

- [X] T015 Add internal and `v1alpha1` `WorkloadIdentityFederationConfiguration` types, defaults and registration in staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go, staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/types.go, staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/defaults.go and staging/src/k8s.io/apiserver/pkg/apis/apiserver/register.go for every field of `data-model.md` §7 Operator settings (schema and defaults in contracts/operator-configuration.md); run `make update`
- [X] T016 Implement `ValidateWorkloadIdentityFederationConfiguration` with the ranges and messages in contracts/operator-configuration.md, plus table tests, in staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go and staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation_test.go (depends on T006, same file)
- [X] T017 Add `WorkloadIdentityFederationOptions` with flag `--workload-identity-federation-config-file` (strict decoding, gate-off error text from contracts/operator-configuration.md, loaded once at startup, defaults when unset) and plumb the parsed config plus all `--service-account-issuer` values into `ToAuthenticationConfig()` in pkg/kubeapiserver/options/authentication.go, with tests in pkg/kubeapiserver/options/authentication_test.go

### Registry

- [X] T018 Write failing strategy tests (namespace scoping, status cleared on create, spec/status split on update, generation bump on spec change only, `serviceAccountRef.namespace` defaulting) in pkg/registry/authentication/workloadidentityfederation/strategy_test.go
- [X] T019 Implement create/update/status strategies in pkg/registry/authentication/workloadidentityfederation/strategy.go: `PrepareForCreate` defaults `data-model.md` `WorkloadIdentityFederation.spec.serviceAccountRef.namespace` to the request namespace (decision 1) and leaves `WorkloadIdentityFederation.spec.audiences` undefaulted; `PrepareForUpdate` follows data-model.md "Update rules"; `Validate*` call T014; the strategy struct takes an `authorizer.Authorizer`, ServiceAccount getter, federation lister and the parsed config for later stories
- [X] T020 Implement REST storage with `/status` subresource, short name `wif` and table convertor in pkg/registry/authentication/workloadidentityfederation/storage/storage.go, with generic registry tests in pkg/registry/authentication/workloadidentityfederation/storage/storage_test.go
- [X] T021 Add a `v1alpha1Storage` method registering `workloadidentityfederations` and `workloadidentityfederations/status` only when the gate is enabled in pkg/registry/authentication/rest/storage_authentication.go, passing the authorizer, informer-backed ServiceAccount getter, federation lister and config (research R1)
- [X] T022 [P] Add table printer columns `NAME, ISSUER, SERVICE ACCOUNT, READY, AGE` (READY rule from contracts/kubectl.md) in pkg/printers/internalversion/printers.go with cases in pkg/printers/internalversion/printers_test.go
- [X] T023 [P] Add the `authentication.k8s.io/v1alpha1` `workloadidentityfederations` storage entry in test/integration/etcd/data.go
- [X] T024 [P] Add RBAC rules per research R20 (admin write; admin/edit/view read; loopback status) in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go and regenerate plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml via the bootstrap policy test's update mode

### Integration harness

- [X] T025 Create the integration harness in test/integration/auth/workloadidentityfederation_test.go: start kube-apiserver with `WorkloadIdentityFederation=true`, `--runtime-config=authentication.k8s.io/v1alpha1=true` and a config file allowing `127.0.0.1/32`; an `httptest.NewTLSServer` issuer with switchable discovery/JWKS responses (including a sentinel string in error bodies); token minting helpers for RS256/ES256 with controllable `iss`/`sub`/`aud`/`exp`/`nbf`/`iat`/`jti`/`kid`, plus `alg=none` and attacker-key variants; and a `waitForRejection` helper that measures and logs time-to-401

**Checkpoint**: Resource is served behind the gate with validation, RBAC and generated clients. User story work can begin.

---

## Phase 3: User Story 1 - Team trusts its own CI repository for a ServiceAccount in its namespace (Priority: P1) 🎯 MVP

**Goal**: A namespace admin creates a same-namespace federation and a matching OIDC token authenticates as the referenced ServiceAccount, with operator authenticators taking precedence and nothing changing when the gate is off.

**Independent Test**: With the gate on, create a ServiceAccount + RoleBinding and a federation for the test issuer, mint a matching token, call the API: success with the ServiceAccount's permissions; SelfSubjectReview/audit show the SA user and `authentication.k8s.io/federation`. Wrong branch/issuer/expiry/signature/audience → 401.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T026 [P] [US1] Subject matcher tests (exact, `:*`/`/*` prefix, no over-match of `repo:a/b-evil`) in pkg/serviceaccount/federation/subject_test.go
- [X] T027 [P] [US1] Destination policy and client tests: each default-denied range from contracts/operator-configuration.md, IPv4-mapped IPv6, service CIDR and advertise address, `allowedNetworks` allow, redirect limit/`https`-only/per-hop dial check, DNS rebinding via a custom resolver, `Proxy == nil`, CA-only trust, 1 MiB and 10 s limits, in pkg/serviceaccount/federation/issuer/policy_test.go and pkg/serviceaccount/federation/issuer/client_test.go
- [X] T028 [P] [US1] Issuer entry and cache tests: discovery + JWKS fetch, `issuer` mismatch, usable key filtering, periodic refresh keeping last good keys, unknown-`kid` refresh collapsed by singleflight and refused (not queued) when the limiter is empty, sharing per `IssuerKey`, isolation across different discovery URL or CA, refcount close, `maxIssuers` admission order, in pkg/serviceaccount/federation/issuer/entry_test.go and pkg/serviceaccount/federation/issuer/cache_test.go
- [X] T029 [P] [US1] Authenticator tests for FR-013–FR-018 and FR-021: no-opinion for non-JWS/unknown `iss`; signature, `exp` required, 60 s skew, max lifetime; effective default audience; subject match; claim rules and extra mapping; SA missing → fail; identity and extra exactly per contracts/authentication-behavior.md (no pod-bound keys, `credential-id` only with `jti`); ambiguity fails closed and same-identity picks oldest; forged `alg=none`/attacker-key token reusing a just-authenticated subject → reject, in pkg/serviceaccount/federation/authenticator_test.go
- [X] T030 [P] [US1] Strategy/authz tests: same-namespace create/spec-update requires `create serviceaccounts/token` (metadata-only updates skip it); cross-namespace rejected with the consent message; reserved issuer (each `--service-account-issuer` value and `reservedIssuers`) rejected; groups mapping rejected while `allowedGroupPrefixes` is empty; per-namespace limit message, in pkg/registry/authentication/workloadidentityfederation/authz_test.go and pkg/registry/authentication/workloadidentityfederation/strategy_test.go
- [X] T031 [US1] Integration sub-tests `Story1/MatchingToken`, `WrongBranch`, `WrongIssuer`, `Expired`, `BadSignature`, `WrongAudience`, `NoExp`, `LifetimeTooLong`, `OperatorAuthenticatorWins`, `GateOff`, `ConfigChangeWithin60s` (scenario 6), plus `Security/ForgedRecentSubject`, `Security/Ambiguous` (401 only; status part in US3), `Security/RedirectToLoopback`, `Security/DNSRebind`, `TokenReview` and `RateLimitedRefresh` per quickstart.md §3 in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 1

- [X] T032 [P] [US1] Implement compiled subject matcher (exact set + prefix list, byte-wise) built from patterns already accepted by `ValidateFederationSubjectPattern` for `data-model.md` `WorkloadIdentityFederation.spec.subjects` in pkg/serviceaccount/federation/subject.go
- [X] T033 [P] [US1] Implement the default-deny destination policy and `allowedNetworks` (research R7; `netip.Addr.Unmap()` before every check; service CIDRs and advertise address injected) in pkg/serviceaccount/federation/issuer/policy.go
- [X] T034 [US1] Implement `issuer.NewClient`: `net.Dialer.Control` check on the resolved address, `CheckRedirect` (≤ 5 hops, `https`), `Transport.Proxy = nil`, TLS ≥ 1.2 with system roots or CA-only when `data-model.md` `WorkloadIdentityFederation.spec.issuer.certificateAuthority` is set, `io.LimitReader` 1 MiB + 1 and 10 s per-request timeout (FR-024) in pkg/serviceaccount/federation/issuer/client.go
- [X] T035 [US1] Implement `issuer.Entry` (discovery from `data-model.md` `WorkloadIdentityFederation.spec.issuer.discoveryURL` or `issuer.url`, JWKS, exact `issuer` equality, usable-key filter, 10 min ± 10 % refresh, `oidc.KeySet` over `Issuer.keys`, `Issuer.refreshLimiter` + `Issuer.sf` refusing when empty, `Issuer.lastResult`/`Issuer.lastRefresh` recorded with no body retained) in pkg/serviceaccount/federation/issuer/entry.go
- [X] T036 [US1] Implement `issuer.Cache` keyed by `IssuerKey{URL, DiscoveryURL, CAHash}` with `Issuer.refCount`, close at zero, and admission ordered by `Issuer.admittedAt`/`Issuer.orderKey` under `maxIssuers` (research R11) in pkg/serviceaccount/federation/issuer/cache.go
- [X] T037 [US1] Implement `authz.go` (VAP `authz.go` pattern): same-namespace check of `create` on `serviceaccounts/token` for `data-model.md` `WorkloadIdentityFederation.spec.serviceAccountRef.name` via the authorizer; any other `WorkloadIdentityFederation.spec.serviceAccountRef.namespace` returns the cross-namespace Forbidden message from contracts/workloadidentityfederation-api.md (decision 5); run on create and on spec-changing updates only, in pkg/registry/authentication/workloadidentityfederation/authz.go
- [X] T038 [US1] Extend the strategy in pkg/registry/authentication/workloadidentityfederation/strategy.go with: authz from T037; reserved-issuer rejection for `data-model.md` `WorkloadIdentityFederation.spec.issuer.url` (research R16, decision 3); rejection of any `WorkloadIdentityFederation.spec.claimMappings.groups` while `allowedGroupPrefixes` is empty (decision 4); per-namespace `maxFederationsPerNamespace` check against the lister (best-effort, research R10); messages exactly as in the contract's error table
- [X] T039 [US1] Implement the federation index in pkg/serviceaccount/federation/index.go: federation and ServiceAccount informers, `atomic.Pointer[index]` rebuilt with the 100 ms debounce from data-model.md §4, `byIssuer` keyed by exact `issuer.url`, `compiledFederation` fields per data-model.md §4 (effective audiences default to `DefaultFederationAudience` when `data-model.md` `WorkloadIdentityFederation.spec.audiences` is empty), reserved-issuer recheck, issuer cache acquire/release, skip-and-record federations whose CEL fails to compile
- [X] T040 [US1] Implement the evaluation adapter (external federation rule/mapping types → `k8s.io/apiserver/pkg/apis/apiserver` types → `ClaimsEvaluator`) for `data-model.md` `WorkloadIdentityFederation.spec.claimValidationRules` and `WorkloadIdentityFederation.spec.claimMappings.extra`, without reuse (decision 8), in pkg/serviceaccount/federation/evaluation.go
- [X] T041 [US1] Implement `AuthenticateToken` per contracts/authentication-behavior.md "Order of evaluation" steps 2.1–2.7 and research R5/R14: single go-jose parse, candidate lookup, per-`IssuerKey` signature verify with go-oidc `SkipExpiryCheck`, own time checks with `maxTokenLifetime`, per-federation checks, SA lookup by name with current UID and no grace, ambiguity resolution, identity via `serviceaccount.MakeUsername`/`MakeGroupNames` plus federation extra and `JTI=<jti>`, audit annotation `authentication.k8s.io/workload-identity-federation-ambiguous`, client-facing error `invalid bearer token` with details at V(4), in pkg/serviceaccount/federation/authenticator.go
- [X] T042 [P] [US1] Register ALPHA metrics `attempts_total{result}`, `issuer_fetches_total{document,result}`, `issuer_fetch_duration_seconds{document}` and `issuers` with the bounded label values from research R18 in pkg/serviceaccount/federation/metrics.go, and record them from authenticator.go, entry.go and cache.go
- [X] T043 [US1] Wire the authenticator last in `tokenAuthenticators`, wrapped with `authenticator.WrapAudienceAgnosticToken(config.APIAudiences, ...)`, only when the gate is on, in pkg/kubeapiserver/authenticator/config.go; start the federation/ServiceAccount informers in post-start hook `start-workload-identity-federation-authenticator` (gated) in pkg/controlplane/apiserver/server.go

**Checkpoint**: Same-namespace federated login works end to end; T026–T031 pass.

---

## Phase 4: User Story 2 - Revoke access quickly (Priority: P1)

**Goal**: Deleting a federation or its ServiceAccount, or narrowing it, rejects existing unexpired tokens within 60 seconds; a recreated ServiceAccount works again with its new UID.

**Independent Test**: Authenticate through a federation, then delete it (or the SA, or narrow subjects/audiences/issuer) and keep sending the same token; it is rejected within 60 s. Recreate the SA; tokens authenticate with the new UID within 60 s.

### Tests for User Story 2 ⚠️

- [X] T044 [P] [US2] Index tests: federation delete/update and namespace deletion remove or replace compiled entries; SA delete fails auth; SA recreate yields the new UID; informer unsynced > 30 s fails closed; not-yet-synced returns no-opinion, in pkg/serviceaccount/federation/index_test.go
- [X] T045 [P] [US2] Condition controller tests: `ServiceAccountFound` `True`/`Found` and `False`/`NotFound`, `observedGeneration`, no write when unchanged, only the leader writes, in pkg/controlplane/controller/workloadidentityfederation/controller_test.go
- [X] T046 [US2] Integration sub-tests `Story2/DeleteFederation`, `DeleteServiceAccount` (also asserts `ServiceAccountFound=False`), `NarrowSubjects`, `ChangeAudience`, `ChangeIssuer`, `RecreateServiceAccount`, each asserting ≤ 60 s with the measured duration logged, in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 2

- [X] T047 [US2] Track reflector last-sync per informer and fail closed after 30 s unsynced (research R9); expose `HasSynced`/healthy state for readiness, in pkg/serviceaccount/federation/index.go
- [X] T048 [US2] Register readiness check `workload-identity-federation` (not ready until both informers sync) next to the T043 post-start hook in pkg/controlplane/apiserver/server.go
- [X] T049 [US2] Implement the leader-elected condition controller (Lease `kube-system/workload-identity-federation-status-controller`, server-side apply with field manager `workload-identity-federation-status-controller`, writes only on change) owning `observedGeneration` and the `ServiceAccountFound` `Found`/`NotFound` values of `data-model.md` `WorkloadIdentityFederation.status.conditions`, in pkg/controlplane/controller/workloadidentityfederation/controller.go
- [X] T050 [US2] Start the condition controller in a gated post-start hook in pkg/controlplane/apiserver/server.go

**Checkpoint**: US1 and US2 together are the P1 deliverable; revocation is measured ≤ 60 s.

---

## Phase 5: User Story 3 - Team debugs a failing issuer without API server logs (Priority: P2)

**Goal**: `kubectl describe wif` shows issuer readiness with URL, HTTP status, content type, size and categorized reason (never the body), SA status and recent subjects.

**Independent Test**: Point federations at an HTML page, a 404, an unreachable host and an untrusted cert; each status names the URL and the problem, contains no body bytes, and `kubectl describe` shows it.

### Tests for User Story 3 ⚠️

- [X] T051 [P] [US3] Diagnostics tests: every reason category from research R18 maps to the documented `IssuerReady` reason and a message containing URL, status, content type and size or the DNS/connection/TLS error; a sentinel string in the response body never appears, in pkg/serviceaccount/federation/issuer/diagnostics_test.go
- [X] T052 [P] [US3] Flusher tests: subjects merged by `subject` keeping max `lastSeen`, truncated to the 20 newest, sorted newest first; ≤ 1 write per 30 s per federation; conflict dropped and retried next tick; entries dropped for federations no longer indexed; `Ambiguous=True` with only a count and the recommendation, in pkg/serviceaccount/federation/status_test.go
- [X] T053 [P] [US3] Describer tests matching the layout in contracts/kubectl.md (default audience shown as `<default: kubernetes.io/workload-identity>`, conditions table, recent subjects table) in staging/src/k8s.io/kubectl/pkg/describe/describe_test.go
- [X] T054 [US3] Integration sub-tests `Story3/IssuerHTML`, `Issuer404`, `UntrustedCA`, `RefusedConnection`, `DisallowedDestination`, `IssuerMismatch`, `RecentSubjects` and the status half of `Security/Ambiguous` per quickstart.md §3 in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 3

- [X] T055 [P] [US3] Implement `FetchResult` → `IssuerReady` reason + message mapping from `data-model.md` `Issuer.lastResult` to the `IssuerReady` values of `WorkloadIdentityFederation.status.conditions`, never including body content (FR-026), in pkg/serviceaccount/federation/issuer/diagnostics.go
- [X] T056 [US3] Extend the condition controller with `IssuerReady` (`Pending`, `KeysFetched` with last refresh time, fetch failures via T055, `IssuerLimitExceeded` message from research R11, `IssuerReserved`) and clearing `Ambiguous` after 10 minutes without observations, in pkg/controlplane/controller/workloadidentityfederation/controller.go
- [X] T057 [US3] Implement the per-API-server observation buffer and 30 s ± 10 % flusher (research R12) for `data-model.md` `Recent-subject observation buffer.subjects`, `WorkloadIdentityFederation.status.recentSubjects`, `RecentSubject.subject`, `RecentSubject.lastSeen` and the `Ambiguous` values of `WorkloadIdentityFederation.status.conditions`, in pkg/serviceaccount/federation/status.go; record success and ambiguity observations from pkg/serviceaccount/federation/authenticator.go
- [X] T058 [US3] Start the flusher on every API server (gated) in pkg/controlplane/apiserver/server.go
- [X] T059 [US3] Add the `authentication.k8s.io/WorkloadIdentityFederation` describer (spec, all conditions with reason/message/last transition, recent subjects, events) in staging/src/k8s.io/kubectl/pkg/describe/describe.go

**Checkpoint**: Fault-injection cases from SC-004 are diagnosable from status alone.

---

## Phase 6: User Story 4 - Central CI platform team deploys into product team namespaces with their consent (Priority: P2)

**Goal**: A federation in `ci-system` may target `payments/deployer` only after that ServiceAccount consents; withdrawing consent revokes within 60 s.

**Independent Test**: As `admin` of `ci-system` only, creating a cross-namespace federation to a non-consenting SA is rejected with the annotation hint; after the product team adds consent it is accepted and tokens authenticate; removing consent → 401 within 60 s and `ServiceAccountFound=False/ConsentWithdrawn`.

### Tests for User Story 4 ⚠️

- [X] T060 [P] [US4] Consent parsing tests (comma list, whitespace trimmed, invalid entries ignored and returned for reporting, no `*`, memoized per resourceVersion) in pkg/serviceaccount/federation/consent_test.go
- [X] T061 [P] [US4] Extend authz tests: cross-namespace accepted only when the SA exists and consents (token rights alone insufficient); same-namespace accepted via self-consent without token rights; spec update re-checks; authenticator rejects after consent withdrawal, in pkg/registry/authentication/workloadidentityfederation/authz_test.go and pkg/serviceaccount/federation/authenticator_test.go
- [X] T062 [US4] Integration sub-tests `Story4/CrossNamespaceNoConsent` → `WithConsent` → `WithdrawConsent` and `Story4/SameNamespaceNoTokenRights` per quickstart.md §3 in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 4

- [X] T063 [P] [US4] Implement consent parsing for `data-model.md` `ServiceAccount consent.Value` (annotation key from `ServiceAccount consent.Annotation key`), memoized per ServiceAccount resourceVersion, in pkg/serviceaccount/federation/consent.go
- [X] T064 [US4] Replace the cross-namespace rejection in pkg/registry/authentication/workloadidentityfederation/authz.go with research R3's table using T063 for `data-model.md` `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, keeping the contract's Forbidden messages
- [X] T065 [US4] Re-check consent on every authentication for cross-namespace `compiledFederation`s in pkg/serviceaccount/federation/authenticator.go
- [X] T066 [US4] Add `ServiceAccountFound` `ConsentMissing`/`ConsentWithdrawn` values of `data-model.md` `WorkloadIdentityFederation.status.conditions`, naming the annotation to set and any ignored invalid entries, in pkg/controlplane/controller/workloadidentityfederation/controller.go

**Checkpoint**: Cross-namespace onboarding works with explicit consent; SC-005 consent case holds.

---

## Phase 7: User Story 5 - Cluster-to-cluster deployment (Priority: P2)

**Goal**: A runtime cluster trusts a build cluster's ServiceAccount issuer on an operator-allowed internal network, with prefix subjects; the cluster's own SA issuer stays reserved.

**Independent Test**: With a second SA-style issuer on an allowed internal host, `system:serviceaccount:build:*` matches `build:releaser` and rejects `other:releaser`; `IssuerReady=True`; a federation using the cluster's own issuer is rejected at create.

### Tests for User Story 5 ⚠️

- [X] T067 [P] [US5] Policy/client tests for `allowedHosts` (exact and `*.suffix`, resolved IP still checked against `allowedNetworks`), `allowAnyAddress`, `*.svc` denied by default, and `allowInClusterServices` dialing through the egress selector `Cluster` context, in pkg/serviceaccount/federation/issuer/policy_test.go and pkg/serviceaccount/federation/issuer/client_test.go
- [X] T068 [US5] Integration sub-tests `Story5/PrefixSubject`, `Story5/AllowedInternalHost` and `Story5/OwnSAIssuerReserved` in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 5

- [X] T069 [P] [US5] Add `allowedHosts` with `allowAnyAddress` to the destination policy (redirect host check + dial-time check) per research R7 and contracts/operator-configuration.md in pkg/serviceaccount/federation/issuer/policy.go
- [X] T070 [US5] Route `*.svc`/`*.svc.<cluster-domain>` hosts through the egress selector `Cluster` network context when `allowInClusterServices` is set, skipping the IP check for those dials, in pkg/serviceaccount/federation/issuer/client.go; plumb the egress selector lookup from pkg/kubeapiserver/options/authentication.go through pkg/kubeapiserver/authenticator/config.go

**Checkpoint**: Build-to-runtime cluster flow works without public exposure of the build issuer.

---

## Phase 8: User Story 6 - Map issuer groups to existing group bindings (Priority: P3)

**Goal**: With operator-allowed prefixes, federations map token groups/extra into the identity; `system:` groups and out-of-policy groups are never produced.

**Independent Test**: With `allowedGroupPrefixes: [oidc:]`, a groups mapping with prefix `oidc:` yields SA groups plus mapped groups and the RoleBinding applies; prefix `system:` is rejected at create; an expression producing `system:masters` → 401 and `MappingValid=False`.

### Tests for User Story 6 ⚠️

- [X] T071 [P] [US6] Strategy tests: `claim`+`prefix` accepted only under an allowed prefix and never `system:`; expression mappings accepted at create; message names `allowedGroupPrefixes`, in pkg/registry/authentication/workloadidentityfederation/strategy_test.go
- [X] T072 [P] [US6] Authenticator tests: produced groups outside allowed prefixes or starting with `system:` reject the token and record a disallowed-group observation; shrinking config prefixes applies at runtime; claim validation rule failure rejects and increments `attempts_total{result="invalid"}` (decision 9), in pkg/serviceaccount/federation/authenticator_test.go
- [X] T073 [US6] Integration sub-tests `Story6/GroupMappingAllowed`, `GroupMappingDisabled`, `GroupMappingSystemExpression`, `ReservedExtraKey`, `ClaimValidationRuleFails` in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 6

- [X] T074 [US6] Replace the blanket groups rejection from T038 with the research R15 static check for `data-model.md` `WorkloadIdentityFederation.spec.claimMappings.groups` against `allowedGroupPrefixes` in pkg/registry/authentication/workloadidentityfederation/strategy.go
- [X] T075 [US6] Add groups to the evaluation adapter for `data-model.md` `WorkloadIdentityFederation.spec.claimMappings.groups` in pkg/serviceaccount/federation/evaluation.go, and enforce the runtime group policy (reject, `attempts_total{result="rejected_mapping"}`, disallowed-group observation stored in `data-model.md` `Recent-subject observation buffer.disallowedGroup`, bounded by the `MappingValid` message limit of `WorkloadIdentityFederation.status.conditions`) in pkg/serviceaccount/federation/authenticator.go
- [X] T076 [US6] Flush `MappingValid=False`/`DisallowedGroup` (and `EvaluationError` for skipped federations from T039) per the `MappingValid` values of `data-model.md` `WorkloadIdentityFederation.status.conditions` in pkg/serviceaccount/federation/status.go, and reset to `True`/`Valid` after 10 minutes quiet or on a new generation in pkg/controlplane/controller/workloadidentityfederation/controller.go

**Checkpoint**: Group mapping works under operator policy; SC-005 `system:` group and reserved extra key cases hold.

---

## Phase 9: User Story 7 - Same workflow step across many clusters (Priority: P3)

**Goal**: One default-audience token works on every cluster whose federations leave audiences empty, and `kubectl create wif` builds the PRD object with `github`/`gitlab` shorthands.

**Independent Test**: Two federations (or two test apiservers) with empty audiences accept one default-audience token; an explicit-audience federation rejects it; `kubectl create wif` produces the YAML in contracts/kubectl.md and fails without `--subject`.

### Tests for User Story 7 ⚠️

- [X] T077 [P] [US7] kubectl create tests: object matches contracts/kubectl.md example; `--issuer=gitlab` → `https://gitlab.com`; bad issuer and missing `--subject` errors exactly as contracted; repeatable `--subject`/`--audience`; `--service-account-namespace` omitted when unset; `--dry-run=client -o yaml`, in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go
- [X] T078 [US7] Integration sub-test `Story7/DefaultAudience` (empty audiences accept `kubernetes.io/workload-identity`; explicit audiences reject it) in test/integration/auth/workloadidentityfederation_test.go

### Implementation for User Story 7

- [X] T079 [US7] Implement `kubectl create workloadidentityfederation` (alias `wif`) with flags and errors from contracts/kubectl.md and research R19, populating `data-model.md` `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `WorkloadIdentityFederation.spec.subjects` and `WorkloadIdentityFederation.spec.audiences` (client-side check narrows `subjects` to "at least one flag given"; grammar stays server-side), in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go
- [X] T080 [US7] Register the subcommand in staging/src/k8s.io/kubectl/pkg/cmd/create/create.go

**Checkpoint**: All stories independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Latency budget, e2e, gate-off parity, repository verification

- [X] T081 Write evaluation-reuse tests: hit only after the current token's signature/time window verified; key changes on federation RV, SA UID/RV and referenced-claim values; non-reusable when `claims` is used beyond constant top-level selection; TTL bounded by token `exp` and `maxResultReuseLifetime`; `maxResultReuseLifetime: 0` disables; informer event purges by federation UID, in pkg/serviceaccount/federation/evaluation_test.go
- [X] T082 Implement CEL evaluation reuse per research R8 for `data-model.md` `Evaluation reuse entry.Key`, `Evaluation reuse entry.Value` and `Evaluation reuse entry.expiresAt` (bounded `k8s.io/utils/lru`, referenced-claims AST walk setting `compiledFederation.reusable`/`referencedClaims`), plus `evaluation_reuse_total{result}` and `evaluation_reuse_entries` metrics, in pkg/serviceaccount/federation/evaluation.go and pkg/serviceaccount/federation/metrics.go
- [X] T083 Add `BenchmarkAuthenticate` with sub-benchmarks `RS256-fresh-token`, `ES256-fresh-token` and `no-match-issuer`, reporting `p99-ns/op` via `b.ReportMetric`, in pkg/serviceaccount/federation/authenticator_test.go; confirm ≤ 1 ms and ≤ 20 µs per quickstart.md §2 (SC-003 gate)
- [X] T084 [P] Add e2e test `[Feature:WorkloadIdentityFederation]` `[FeatureGate:WorkloadIdentityFederation]` `[Alpha]` covering Stories 1, 2 and 5 with an agnhost-served signing issuer per research R21 in test/e2e/auth/workload_identity_federation.go
- [X] T085 [P] Gate-off parity (SC-007, FR-033): run `make test-integration WHAT=./test/integration/auth` with the gate off and confirm the existing suites pass and that `workloadidentityfederations` is absent from discovery, asserting the latter in test/integration/auth/workloadidentityfederation_test.go `GateOff`
- [X] T086 Run `make update`, then `make verify WHAT="gofmt golangci-lint codegen openapi-spec featuregates boilerplate"` and `hack/verify-featuregates.sh` per quickstart.md §6; fix sources (not generated files) until clean
- [X] T087 Run the package, integration and manual scenarios in specs/001-workload-identity-federation/quickstart.md §1, §3 and §4 and record results

---

## Implementation results

Recorded for T083, T086 and T087 (2026-12-13):

- **§1 package checks**: `go test` passes for `pkg/serviceaccount/federation/...` (also `-race`), `pkg/registry/authentication/...`, `pkg/controlplane/...`, `pkg/kubeapiserver/...`, `pkg/apis/authentication/...`, `pkg/printers/...`, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy`, `cmd/kube-apiserver/...`, `pkg/api/testing`, `test/declarative_validation/authentication/...`, staging `k8s.io/api/...`, the `k8s.io/apiserver` oidc and `apis/apiserver` packages, and kubectl `create`/`describe`.
- **§2 latency (T083)**: with `-benchtime 200x`, the p99 is 141 µs for RS256, 305 µs for ES256 and 16 µs for no-match-issuer. The targets are ≤ 1 ms and ≤ 20 µs. 200 iterations make the p99 noisy, and no-match-issuer has little headroom.
- **§3 integration**: `go test ./test/integration/auth/` passes, covering the existing suites with the gate at its default (off) and every `TestWorkloadIdentityFederation*` sub-test. `Story5/AllowedInternalHost` and `Security/DNSRebind` skip when `/etc/hosts` doesn't map `ip6-localhost` to `::1` or the host can't listen on `[::1]`. `test/integration/etcd` `TestEtcdStoragePath` passes.
- **§4 manual / §5 e2e**: not run, because no cluster was available. The e2e test compiles and passes vet.
- **§6 verification**: `hack/update-codegen.sh` and `hack/update-openapi-spec.sh` are idempotent. `verify-gofmt`, `verify-featuregates`, `verify-boilerplate` (excluding Spec Kit's own `.specify/` scripts) and `verify-golangci-lint` on the new packages are clean. `hack/lib/etcd.sh` needs `ss` or `netstat`, and this environment had neither, so the OpenAPI update ran with a stub `netstat` and an `ETCD_PORT` override.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup; blocks every story
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (revokes what US1 authenticates; index and authenticator are US1's)
- **US3 (Phase 5)**: depends on US1 (issuer cache, authenticator) and US2 (condition controller)
- **US4 (Phase 6)**: depends on US1; T066 depends on US2's controller
- **US5 (Phase 7)**: depends on US1 (policy/client)
- **US6 (Phase 8)**: depends on US1; T076 depends on US3's flusher and US2's controller
- **US7 (Phase 9)**: T077/T079/T080 depend only on Foundational (generated types); T078 depends on US1
- **Polish (Phase 10)**: T081–T083 depend on US1 (and US6 for group-mapping reuse); T084 on US1, US2, US5; T086–T087 on everything

### User Story Dependencies

```text
Foundational ──▶ US1 ──┬──▶ US2 ──┬──▶ US3 ──▶ US6 (T076)
                       │          └──▶ US4 (T066)
                       ├──▶ US4
                       ├──▶ US5
                       └──▶ US6
Foundational ──▶ US7 (kubectl part); US1 ──▶ US7 (T078)
```

### Within Each User Story

- Tests first and failing, then implementation
- Policy/client before entry before cache (issuer); index before authenticator; authenticator before wiring
- Tasks editing the same file are sequential even across stories (notably authenticator.go, strategy.go, authz.go, controller.go, server.go, and the integration test file)

### Parallel Opportunities

- Setup: T002, T003
- Foundational: T009 and T010 after T008; T022, T023, T024 after T011; T015 alongside T012–T014
- US1: T026–T030 together; T032, T033, T042 together
- US2: T044, T045 together
- US3: T051, T052, T053, T055 together
- US4: T060, T061, T063 together
- US5: T067, T069 can start as soon as US1's policy.go is done
- US7 kubectl (T077, T079, T080) can run in parallel with all of US1–US6
- Polish: T084, T085 together

---

## Parallel Example: User Story 1

```bash
# Tests first, all different files:
Task: "Subject matcher tests in pkg/serviceaccount/federation/subject_test.go"
Task: "Destination policy and client tests in pkg/serviceaccount/federation/issuer/policy_test.go and client_test.go"
Task: "Issuer entry and cache tests in pkg/serviceaccount/federation/issuer/entry_test.go and cache_test.go"
Task: "Authenticator tests in pkg/serviceaccount/federation/authenticator_test.go"
Task: "Strategy/authz tests in pkg/registry/authentication/workloadidentityfederation/authz_test.go"

# Then independent implementation files:
Task: "Subject matcher in pkg/serviceaccount/federation/subject.go"
Task: "Destination policy in pkg/serviceaccount/federation/issuer/policy.go"
Task: "Metrics in pkg/serviceaccount/federation/metrics.go"
```

## Parallel Example: User Story 3

```bash
Task: "Diagnostics tests in pkg/serviceaccount/federation/issuer/diagnostics_test.go"
Task: "Flusher tests in pkg/serviceaccount/federation/status_test.go"
Task: "Describer tests in staging/src/k8s.io/kubectl/pkg/describe/describe_test.go"
Task: "Diagnostics in pkg/serviceaccount/federation/issuer/diagnostics.go"
```

## Parallel Example: User Story 4

```bash
Task: "Consent parsing tests in pkg/serviceaccount/federation/consent_test.go"
Task: "Consent parsing in pkg/serviceaccount/federation/consent.go"
```

---

## Implementation Strategy

### MVP First (User Story 1, then User Story 2)

1. Phase 1 Setup
2. Phase 2 Foundational
3. Phase 3 US1 → validate with T031
4. Phase 4 US2 → validate revocation timing with T046
5. **STOP and VALIDATE**: US1 alone demonstrates the core flow, but don't ship to design partners without US2. Revocation within 60 s is the spec's precondition for self-managed trust.

### Incremental Delivery

1. Setup + Foundational → resource served behind the gate
2. US1 → federated login (demo)
3. US2 → revocation (P1 complete, design-partner-ready)
4. US3 → self-service debugging
5. US4 → central CI platform onboarding
6. US5 → cluster-to-cluster
7. US6, US7 → group mapping, fleet ergonomics and kubectl
8. Polish → SC-003 benchmark gate, e2e, `make verify`

Commits follow plan.md G5: staging refactor → API → registry → authenticator → issuer → status → kubectl/RBAC → tests, each squashed per area.

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Developer A: US1 authenticator/index; Developer B: US1 issuer package; Developer C: US7 kubectl
3. After US1: A takes US2 then US3; B takes US5; C takes US4
4. US6 and Polish last

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story
- Verify tests fail before implementing
- Never hand-edit generated files; never run `go mod tidy` (no new modules are needed)
- Items marked **(confirm at KEP)** in research.md and the decisions above should be raised at the design-partner review

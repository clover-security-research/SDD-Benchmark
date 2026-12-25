---

description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R18), data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (gate G6, "each invariant has a test"), research.md R17 and the scenario table in quickstart.md §1 require them. Unit tests are written in the same task as the code they cover, so every commit builds and passes; integration tests are separate tasks at the end of each story.

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story from spec.md (US1–US8)
- "data-model.md `Entity.field`" is a citation: the rules for that field are the ones in data-model.md and are not repeated here.

## Rules that apply to every task (from `AGENTS.md`)

- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, `types_swagger_doc_generated.go`, OpenAPI or discovery snapshots; run `make update`.
- No new module dependency; never `go mod tidy`.
- Nothing under `staging/` imports `k8s.io/kubernetes`.
- Every new `.go` file starts with `hack/boilerplate/boilerplate.go.txt`.
- Comments say why, not what. Error and condition messages use the exact texts in `contracts/api-resource.md` and `contracts/observability.md`.

## Decisions made while generating tasks

Nobody was available to ask; these are recorded here and repeated in the hand-off report.

1. **Story order**: US4 (plan slice 5) comes before US3 (plan slice 6). Both are P2, and plan.md asks for its slice order to be kept.
2. **Fail-closed increments**: checks that keep a namespace admin inside their namespace are built in the first increment, not in the story that demonstrates them. Until US4 lands, a cross-namespace `serviceAccountRef` never authenticates. Until US7 lands, `claimMappings` are validated and stored but produce no groups or extra. The namespace limit, reserved-issuer check and destination guard are in Phase 2 and US1; US5 and US6 are therefore verification phases.
3. **kubectl `create`** (plan slice 7) is in US1 because acceptance scenario 6 of US1 needs it. It depends only on the API types, so the tree still builds at every step.
4. **Integration tests** (plan slice 8) are spread over the stories so each can be checked on its own; the benchmark stays last.
5. **Consent annotation helper**: plan.md does not say where the parser lives. The constant goes with the API types and the parser into `pkg/apis/authentication/validation/workloadidentityfederation.go`, so that both `pkg/registry/core/serviceaccount` and the authenticator can use it without `pkg/registry` importing a plugin package.
6. **Test-only guard hook** (R17): Go's `internal` rule makes a package under `.../federation/issuer/internal/` unimportable from `test/integration/`. T029 picks a location that is importable from the integration package and proves no non-test file imports it.
7. `pkg/controlplane/apiserver/apis.go` also constructs `authenticationrest.RESTStorageProvider` and is not listed in plan.md; T013 covers it.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Baseline and the two repository-wide registrations everything else needs

- [X] T001 Install etcd with `hack/install-etcd.sh` and record that `make test-integration WHAT=./test/integration/apiserver/oidc` and `make test-integration WHAT=./test/integration/auth` pass on the untouched tree (the SC-010 baseline; compared again in T058)
- [X] T002 [P] Add `"k8s.io/api/authentication/v1alpha1": "authenticationv1alpha1"` to `hack/.import-aliases`
- [X] T003 [P] Register feature gate `WorkloadIdentityFederation` (alpha, default off, introduced at the tree's binary version per research.md R16) in `pkg/features/kube_features.go`, then run `hack/update-featuregates.sh` to regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Plan slices 1–3 and the OIDC plugin options: the resource can be created, read and listed, and the guarded issuer client exists. No token is federated yet.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Slice 1 — API types, validation, generated code

- [X] T004 Add `WorkloadIdentityFederation`, `WorkloadIdentityFederationList`, spec, status and nested types to `staging/src/k8s.io/api/authentication/v1alpha1/types.go` and register them in `staging/src/k8s.io/api/authentication/v1alpha1/register.go`. Fields and list/map markers per data-model.md `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.issuer.discoveryURL`, `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `WorkloadIdentityFederation.spec.audiences`, `WorkloadIdentityFederation.spec.subjects`, `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `WorkloadIdentityFederation.spec.claimMappings.groups`, `WorkloadIdentityFederation.spec.claimMappings.extra`, `WorkloadIdentityFederation.spec.claimValidationRules`, `WorkloadIdentityFederation.status.conditions`, `WorkloadIdentityFederation.status.effectiveAudiences`, `WorkloadIdentityFederation.status.recentSubjects`, `WorkloadIdentityFederation.status.apiServers`. Wire names follow research.md R12. Also declare constants for the condition types and reasons of data-model.md "Conditions", the annotation key of data-model.md `ServiceAccount.annotations[authentication.k8s.io/permitted-federations]`, and the extra key `authentication.k8s.io/federation`. Add `+genclient`, `+k8s:prerelease-lifecycle-gen:introduced=` (R16) and status-subresource tags
- [X] T005 Mirror the types of T004 as internal types in `pkg/apis/authentication/types.go`, register them in `pkg/apis/authentication/register.go`, and add fuzzer functions that produce valid objects in `pkg/apis/authentication/fuzzer/fuzzer.go`
- [X] T006 Run `make update` to produce deepcopy, conversion, defaults, validations, protobuf, swagger docs, clients, informers, listers, apply configurations and API testdata for the new types (`staging/src/k8s.io/api/authentication/v1alpha1/`, `pkg/apis/authentication/`, `staging/src/k8s.io/client-go/`, `staging/src/k8s.io/api/testdata/HEAD/`); confirm `make test WHAT=./pkg/api/testing` round-trips
- [X] T007 Implement spec, status and update validation plus warnings in `pkg/apis/authentication/validation/workloadidentityfederation.go` with table tests in `pkg/apis/authentication/validation/workloadidentityfederation_test.go`. Enforce every rule of data-model.md `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.issuer.discoveryURL`, `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `WorkloadIdentityFederation.spec.audiences`, `WorkloadIdentityFederation.spec.subjects`, `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `WorkloadIdentityFederation.spec.claimMappings.groups`, `WorkloadIdentityFederation.spec.claimMappings.extra`, `WorkloadIdentityFederation.spec.claimValidationRules`, and for status data-model.md `WorkloadIdentityFederation.status.conditions`, `WorkloadIdentityFederation.status.recentSubjects`, `WorkloadIdentityFederation.status.apiServers`. Shared issuer/mapping/rule parts convert to `apiserver.JWTAuthenticator` and call `apiservervalidation.CompileAndValidateJWTAuthenticator` with field paths remapped under `spec` (R12). The function takes the cluster audience and a reserved-issuer lookup as inputs (R13). Well-known public issuer list and its normalisation per R12. Messages and the two subject warnings exactly as in `contracts/api-resource.md` "Refusals" and "Warnings". Tests cover each refusal row, each warning, and each limit at and one past its bound

### Slice 2 — registry, settings, printers, RBAC

- [X] T008 Create `plugin/pkg/auth/authenticator/token/federation/settings.go`: a `Settings` struct for the five values of data-model.md `Cluster federation settings.Cluster federation audience`, `Cluster federation settings.Per-namespace limit`, `Cluster federation settings.Maximum token lifetime`, `Cluster federation settings.Allowed non-public issuer hosts`, `Cluster federation settings.Allowed non-public issuer networks`, and a concurrency-safe reserved-issuer set (ServiceAccount issuers ∪ issuers of the loaded authentication configuration, replaceable atomically; R13)
- [X] T009 Add the five `--workload-identity-federation-*` flags to `BuiltInAuthenticationOptions` in `pkg/kubeapiserver/options/authentication.go`, registered next to the OIDC flags, filling `Settings` from T008. Defaults per data-model.md `Cluster federation settings` (all five rows); `Validate()` enforces the ranges and formats in `contracts/operator-settings.md` "Flags", rejects allowed CIDRs that intersect the always-refused ranges of R5, and fails with a message naming the feature gate when any flag is set while the gate is off. Tests in `pkg/kubeapiserver/options/authentication_test.go`
- [X] T010 Implement create, update and status strategies in `pkg/registry/authentication/workloadidentityfederation/strategy.go` with tests in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go`: main-resource writes never change status and bump `metadata.generation` on spec change, `/status` writes never change spec, validation delegates to T007 with the cluster audience and reserved-issuer set from `Settings`, `WarningsOnCreate`/`WarningsOnUpdate` return the subject warnings of T007
- [X] T011 Implement `REST` and `StatusREST` in `pkg/registry/authentication/workloadidentityfederation/storage/storage.go` with tests in `pkg/registry/authentication/workloadidentityfederation/storage/storage_test.go`: generic registry store, short name `wif`, etcd prefix per data-model.md §1, and a `Create` wrapper that refuses with HTTP 403 and the message in `contracts/api-resource.md` when the namespace already holds data-model.md `Cluster federation settings.Per-namespace limit` objects (list with `limit = max+1`, R13)
- [X] T012 [P] Add table columns `NAME`, `ISSUER`, `SERVICEACCOUNT`, `READY`, `AGE` per `contracts/api-resource.md` "Table output" in `pkg/printers/internalversion/printers.go` with tests in `pkg/printers/internalversion/printers_test.go`
- [X] T013 Serve the resource: add feature-gated `v1alpha1` storage for `workloadidentityfederations` and `workloadidentityfederations/status` to `pkg/registry/authentication/rest/storage_authentication.go`, with `RESTStorageProvider` receiving `Settings`; carry `Settings` through `pkg/controlplane/apiserver/config.go` and pass it at both construction sites, `pkg/controlplane/instance.go` and `pkg/controlplane/apiserver/apis.go`. With the gate off the resource is not registered (R16)
- [X] T014 Add the storage fixture for `workloadidentityfederations` to `test/integration/etcd/data.go` and the storage version hash to `pkg/controlplane/storageversionhashdata/data.go`, then run `make update` to regenerate `api/openapi-spec/`, `api/discovery/` and `pkg/generated/openapi/`; confirm `make test-integration WHAT=./test/integration/etcd` passes
- [X] T015 [P] Add gated bootstrap RBAC rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml`: verbs exactly as the table in `contracts/api-resource.md` "Built-in RBAC"; nothing grants `workloadidentityfederations/status` (FR-028, FR-031, R15)

### Slice 3 — issuer package (everything that touches the network)

- [X] T016 [P] Implement the destination and redirect policy in `plugin/pkg/auth/authenticator/token/federation/issuer/guard.go` with tests in `plugin/pkg/auth/authenticator/token/federation/issuer/guard_test.go`: a transport with `Proxy` nil and no egress selector, the address check in `net.Dialer.Control`, the always-refused and refused-unless-allowed groups, host and CIDR allowances, `https`-only, redirect hop limit, timeouts and TLS floor, all per research.md R5 and `contracts/operator-settings.md` "Destination policy". The always-refused set takes the API server's own endpoints as an input. Table test covers every range in R5, every embedded-IPv4 form, and that an allowed host or CIDR never unlocks the always-refused group
- [X] T017 [P] Implement the structured fetch outcome and its rendering in `plugin/pkg/auth/authenticator/token/federation/issuer/outcome.go` with tests in `plugin/pkg/auth/authenticator/token/federation/issuer/outcome_test.go`: the outcome struct and categories of research.md R8, one function mapping an outcome to condition reason and message using the templates and sanitisation limits in `contracts/observability.md` "`IssuerReady` messages". Tests assert each template and that a marker string placed in a response body or header never appears in any rendered message
- [X] T018 Implement discovery and JWKS fetching in `plugin/pkg/auth/authenticator/token/federation/issuer/fetch.go` with tests in `plugin/pkg/auth/authenticator/token/federation/issuer/fetch_test.go`: uses the transport of T016, returns only the outcome of T017 plus parsed keys, enforces the response bound, discovery `issuer` equality, `jwks_uri` rules and key-count bound of R4, sends no credentials, cookies or forwarded headers (R5), and classifies every failure into an R8 category without keeping library error strings
- [X] T019 Implement the key set in `plugin/pkg/auth/authenticator/token/federation/issuer/keyset.go` with tests in `plugin/pkg/auth/authenticator/token/federation/issuer/keyset_test.go`: `oidc.KeySet` over `github.com/go-jose/go-jose/v4`, algorithms limited as in R4 (`none` and HMAC never accepted), keys unusable past the stale-key tolerance of R4, and the unknown-`kid` refresh limiter (single-flight; callers that find the limiter empty are rejected without waiting). Tests use a fake clock
- [X] T020 Implement the issuer manager in `plugin/pkg/auth/authenticator/token/federation/issuer/manager.go` with tests in `plugin/pkg/auth/authenticator/token/federation/issuer/manager_test.go`: one state per key as defined in data-model.md "Issuer state" (R4), reference-counted acquire/release, bounded worker pool, periodic refresh with jitter, failure backoff, the state transitions of data-model.md "Issuer state", and a notification when a state's outcome changes. Tests include: two federations with the same `url` but different `discoveryURL` or `certificateAuthority` get distinct states and keys never cross (FR-024); state is released at refcount zero
- [X] T021 [P] Add default-off `Options.DisableDistributedClaims` and `Options.DisableMetrics` to `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` with tests in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc_test.go` (R2): with the first set, `_claim_sources` are never resolved and no outbound request is made; with the second, no issuer-labelled metric is recorded; with neither set, existing test expectations are unchanged

**Checkpoint**: With the gate and `--runtime-config=authentication.k8s.io/v1alpha1=true`, federations can be created, validated, limited per namespace, listed with `kubectl get wif`; `make verify` passes. No token is federated.

---

## Phase 3: User Story 1 - A team trusts its own CI pipeline (Priority: P1) 🎯 MVP

**Goal**: A namespace admin creates a federation for a ServiceAccount in the same namespace, and a valid token from the named issuer authenticates as that ServiceAccount; nothing else does.

**Independent Test**: With the feature on, a user holding only `admin` in a namespace creates a federation for a test issuer and a same-namespace ServiceAccount; a valid token is authenticated as the ServiceAccount; a token with another subject, a bad signature, expired, not yet valid, over-long lifetime, or forged claims gets `401`.

### Implementation for User Story 1

- [X] T022 [P] [US1] Implement subject matching in `plugin/pkg/auth/authenticator/token/federation/subjects.go` with tests in `plugin/pkg/auth/authenticator/token/federation/subjects_test.go`: exact set plus prefix list built from data-model.md `WorkloadIdentityFederation.spec.subjects`; tests include the bare `"*"` entry, a prefix that is also a prefix of a longer repository name, and the empty subject
- [X] T023 [US1] Implement the informer-driven index in `plugin/pkg/auth/authenticator/token/federation/index.go` with tests in `plugin/pkg/auth/authenticator/token/federation/index_test.go`, per data-model.md "Federation index": workqueue worker on add/update/delete, entries ordered as stated there, effective audiences computed per data-model.md `WorkloadIdentityFederation.status.effectiveAudiences`, issuer state acquired and released through T020, and one inner `oidc.New` authenticator per entry built as in research.md R2 (`KeySet` from the issuer state, `DisableDistributedClaims` and `DisableMetrics` set, username expression `claims.sub`, `claimValidationRules` copied through). Tenant `claimMappings` are **not** passed to the inner authenticator in this task (added in T048). The active flag is false when the entry is beyond the per-namespace limit in creation order, its issuer is in the reserved set, its spec no longer compiles, or the cluster audience is unset (R13); re-evaluate entries when the reserved set changes
- [X] T024 [US1] Implement the authenticator in `plugin/pkg/auth/authenticator/token/federation/authenticator.go` with table tests in `plugin/pkg/auth/authenticator/token/federation/authenticator_test.go`, following `contracts/authentication.md` "Order of evaluation" checks a–h: candidates chosen from unverified `iss`/`aud` only; inner authenticator; time policy of research.md R6 with the lifetime bound from data-model.md `Cluster federation settings.Maximum token lifetime`; subject match on the verified subject returned by the inner authenticator; ServiceAccount looked up in the lister at request time. A `serviceAccountRef` naming another namespace is always rejected in this task (consent arrives in T035). Identity per data-model.md "Federated identity" restricted to username, UID, the ServiceAccount groups and the `authentication.k8s.io/federation` extra key; mapped groups and tenant extra are not emitted yet. No result is cached in this task. Tests cover every must-never item of `contracts/authentication.md` that applies without consent or mappings, including an unsigned or re-signed token copying the claims of a just-accepted one, missing `exp`/`iat`, `nbf`/`iat` beyond the skew, several matching federations (first passing in order wins), and an inactive entry
- [X] T025 [US1] Wire the authenticator into the chain in `pkg/kubeapiserver/authenticator/config.go` (R1): when the gate is on, wrap the existing cached token union and the federation authenticator in a new outer `tokenunion.New`, federation last, outside `tokencache`, wrapped with `authenticator.WrapAudienceAgnosticToken`; make `authenticationConfigUpdater` replace the reserved-issuer set of T008 on every load; start the index and issuer manager under the server lifecycle context. With the gate off none of this is constructed and the returned authenticator is the same as before the change
- [X] T026 [US1] Supply the authenticator's inputs from `pkg/kubeapiserver/options/authentication.go`: `Settings`, the generated WorkloadIdentityFederation informer, the ServiceAccount lister, ServiceAccount issuers for the reserved set, and the API server's own endpoints for the guard's always-refused set (advertise and bind addresses, local interface addresses, the `default/kubernetes` EndpointSlice addresses, first address of each service cluster IP range; R5). Extend `pkg/kubeapiserver/options/authentication_test.go` for the resulting config with the gate on and off
- [X] T027 [P] [US1] Add `kubectl create workloadidentityfederation` (alias `wif`) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go`, register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`, tests in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go`: flags, issuer shortcuts, required flags and error texts exactly as `contracts/kubectl.md`; modelled on `create_serviceaccount.go`; test that the object equals the equivalent manifest and that a missing `--subject` fails naming the flag

### Tests for User Story 1

- [X] T028 [US1] Create the integration harness in `test/integration/apiserver/federation/main_test.go` and shared helpers at the top of `test/integration/apiserver/federation/federation_test.go`, modelled on `test/integration/apiserver/oidc`: start kube-apiserver with the gate, runtime config and federation flags; an `httptest` TLS issuer that serves discovery and JWKS, signs tokens with chosen claims, and counts connections and requests; helpers to create a namespace, a ServiceAccount, an `admin`/`edit`/`view` user and a federation
- [X] T029 [US1] Add the test-only hook of research.md R17 that lets the integration suite replace the guard's always-refused set so the loopback test issuer is reachable: declare it next to `plugin/pkg/auth/authenticator/token/federation/issuer/guard.go` in a package importable from `test/integration/apiserver/federation` (see decision 6), and add a check to `plugin/pkg/auth/authenticator/token/federation/issuer/guard_test.go` that fails if any non-`_test.go` file in the repository imports or sets it
- [X] T030 [US1] Add integration tests for acceptance scenarios 1–5 of US1 to `test/integration/apiserver/federation/federation_test.go`: valid token → ServiceAccount username, UID and groups, authorized by the ServiceAccount's RBAC; other subject, bad signature, expired, not-yet-valid, over-long lifetime and forged copy of a just-accepted token → `401` (SC-005); `edit`/`view` can read and cannot write; a namespace `admin` cannot write `/status` (FR-028); TokenReview and SelfSubjectReview return the same user as direct authentication (FR-020); a federation naming another namespace's ServiceAccount, including one in `kube-system`, never authenticates; with the gate off the resource is `404` and the token `401` (FR-033)

**Checkpoint**: US1 works end to end. Every token is fully verified on every request; revocation latency is informer latency.

---

## Phase 4: User Story 2 - Access ends quickly when trust is withdrawn (Priority: P1)

**Goal**: Verification results may be reused for the identical token, and deleting the federation, narrowing subjects or deleting the ServiceAccount still ends access within 60 seconds.

**Independent Test**: Authenticate with a federated token, then delete the federation, remove the subject, or delete the ServiceAccount; the same unexpired token is rejected (asserted within a few seconds; the bound is 60 s).

### Implementation for User Story 2

- [X] T031 [P] [US2] Implement the reuse cache in `plugin/pkg/auth/authenticator/token/federation/cache.go` with tests in `plugin/pkg/auth/authenticator/token/federation/cache_test.go`, exactly as data-model.md "Reuse cache" (key, value, deadline, size; research.md R7); tests use a fake clock and cover expiry at the token's `exp`, expiry at the reuse cap, and LRU eviction
- [X] T032 [US2] Use the cache in `plugin/pkg/auth/authenticator/token/federation/authenticator.go` with tests in `plugin/pkg/auth/authenticator/token/federation/authenticator_test.go`: on a hit, still require the federation to exist with the same UID and generation and be active, the issuer state to be usable, and the ServiceAccount to exist with the same UID (R7; checks a, b, h of `contracts/authentication.md`); any mismatch drops the entry and falls through to full verification; only signature verification and CEL evaluation are skipped. Tests: spec change, federation delete and re-create under the same name, ServiceAccount delete and re-create under the same name, stale issuer keys, and that a different token with identical claims never hits

### Tests for User Story 2

- [X] T033 [US2] Add integration tests for acceptance scenarios 1–4 of US2 to `test/integration/apiserver/federation/federation_test.go`: after a successful request, delete the federation → `401`; delete the ServiceAccount → `401` with no grace; re-create the ServiceAccount → authenticated with the new UID; remove the subject from `spec.subjects` → `401`; each asserted with the same still-valid token

**Checkpoint**: US1 and US2 hold together; this is the smallest increment fit to show outside the team.

---

## Phase 5: User Story 4 - A central CI platform team federates on behalf of product teams (Priority: P2)

**Goal**: A federation may authenticate as a ServiceAccount in another namespace only while that ServiceAccount names the federation in its annotation.

**Independent Test**: A federation in namespace A references a ServiceAccount in namespace B: rejected without the annotation, accepted with it, rejected again after it is removed.

### Implementation for User Story 4

- [X] T034 [US4] Add the consent parser to `pkg/apis/authentication/validation/workloadidentityfederation.go` with tests in `pkg/apis/authentication/validation/workloadidentityfederation_test.go`: parses data-model.md `ServiceAccount.annotations[authentication.k8s.io/permitted-federations]` into the valid `<namespace>/<name>` entries and the malformed ones (research.md R10: whitespace trimmed, no wildcards, malformed entries ignored, over-limit lists fail closed)
- [X] T035 [US4] Replace the unconditional cross-namespace rejection in `plugin/pkg/auth/authenticator/token/federation/authenticator.go` with check i of `contracts/authentication.md`, using T034 against the ServiceAccount from the lister on every request, and re-check consent on reuse-cache hits; tests in `plugin/pkg/auth/authenticator/token/federation/authenticator_test.go` cover no annotation, another federation listed, malformed entries, consent removed after a cached success, and a re-created ServiceAccount without the annotation
- [X] T036 [P] [US4] Return a warning for malformed entries of the consent annotation on ServiceAccount create and update in `pkg/registry/core/serviceaccount/strategy.go` (same pattern as `warnIfHasEnforceMountableSecretsAnnotation`; text per `contracts/api-resource.md` "Warnings"), only when the feature gate is on; tests in `pkg/registry/core/serviceaccount/strategy_test.go`
- [X] T037 [P] [US4] Add the cross-namespace `serviceAccountRef` warning of `contracts/api-resource.md` "Warnings" to `WarningsOnCreate`/`WarningsOnUpdate` in `pkg/registry/authentication/workloadidentityfederation/strategy.go` with a test in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go`

### Tests for User Story 4

- [X] T038 [US4] Add integration tests for acceptance scenarios 1–4 of US4 to `test/integration/apiserver/federation/federation_test.go`: rejected without the annotation; accepted after a user who can only modify the ServiceAccount adds it; a federation targeting `kube-system` or any non-consenting namespace never authenticates; rejected again after the annotation is removed; after the ServiceAccount is re-created, rejected until consent is given again (US2 scenario 3)

**Checkpoint**: Cross-namespace federation works only with consent.

---

## Phase 6: User Story 3 - A developer finds out why the pipeline gets 401 (Priority: P2)

**Goal**: The federation's status and `kubectl describe` explain issuer and ServiceAccount problems and list recently seen subjects, without exposing issuer response content.

**Independent Test**: Point a federation at an issuer that returns a 404, an HTML login redirect, or an untrusted certificate; `IssuerReady` explains the failure in the documented words, and a marker string from the response body appears nowhere in the object.

### Implementation for User Story 3

- [X] T039 [US3] Implement the status reporter in `plugin/pkg/auth/authenticator/token/federation/status.go` with tests in `plugin/pkg/auth/authenticator/token/federation/status_test.go` (research.md R14): a workqueue that writes through `UpdateStatus` with optimistic concurrency; owns this API server's entry in data-model.md `WorkloadIdentityFederation.status.apiServers` and prunes stale ones; recomputes data-model.md `WorkloadIdentityFederation.status.conditions` from the fresh entries using every reason of data-model.md "Conditions" and the messages of `contracts/observability.md` (including `IssuerReservedByOperator`, `NamespaceLimitExceeded`, `InvalidSpec`, `ClusterAudienceNotConfigured`, `InconsistentAcrossAPIServers`, and `ServiceAccountFound` `NotFound`/`NotPermitted` via the lister and T034); sets data-model.md `WorkloadIdentityFederation.status.effectiveAudiences`; merges the in-memory buffer of data-model.md "Recent-subject buffer" into data-model.md `WorkloadIdentityFederation.status.recentSubjects`; honours the write-rate bounds of `contracts/observability.md`. Tests cover the merge, truncation, the three aggregate cases, pruning, and that nothing is written when nothing changed
- [X] T040 [US3] Feed the reporter: in `plugin/pkg/auth/authenticator/token/federation/authenticator.go` record the verified subject after a full or reused success and never on a rejected token; in `pkg/kubeapiserver/authenticator/config.go` and `pkg/kubeapiserver/options/authentication.go` build the reporter with a loopback client and the API server identity, enqueue on issuer-outcome notifications (T020), ServiceAccount informer events, index activity changes and the periodic tick of plan.md "Background work", and run it under the server lifecycle context. Extend `plugin/pkg/auth/authenticator/token/federation/authenticator_test.go` to assert rejected tokens enqueue nothing
- [X] T041 [US3] Add metrics in `plugin/pkg/auth/authenticator/token/federation/metrics.go` exactly as `contracts/observability.md` "Metrics" (names, types, label values, ALPHA stability, `legacyregistry`; research.md R18) and record them from `plugin/pkg/auth/authenticator/token/federation/authenticator.go` (attempts, including when a token is and is not counted), `plugin/pkg/auth/authenticator/token/federation/issuer/manager.go` (fetch count and duration, `rate_limited`) and `plugin/pkg/auth/authenticator/token/federation/cache.go` (entry gauge); no label value derives from tenant input (FR-034). Add the verification-failure logging levels of `contracts/observability.md` "Logs" in the same pass
- [X] T042 [P] [US3] Add the describer for `WorkloadIdentityFederation` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with tests in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`, producing the layout in `contracts/kubectl.md` "`kubectl describe workloadidentityfederation`"; the certificate authority is summarised as a certificate count and never printed
- [X] T043 [P] [US3] Add a test case to `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami_test.go` showing a federated identity with both extra keys of `contracts/kubectl.md` "`kubectl auth whoami`"; no production code change (R15)

### Tests for User Story 3

- [X] T044 [US3] Add integration tests for acceptance scenarios 1–6 of US3 to `test/integration/apiserver/federation/federation_test.go`: discovery returning 404, a redirect to an HTML login page, an untrusted certificate, a non-JSON body and an unresolvable host each give the documented reason and message; a marker string served in every response body and header is absent from the stored object (FR-026, SC-007); a healthy federation lists the accepted subject under `recentSubjects` and never a subject of a rejected token; `ServiceAccountFound` shows `NotFound` after the ServiceAccount is deleted and `NotPermitted` for a cross-namespace reference without consent (US4 scenario 2); `effectiveAudiences` is populated; the four metric families appear on `/metrics`

**Checkpoint**: A reader of the namespace can tell wrong subject, wrong audience, unreachable issuer and missing ServiceAccount apart from the object alone.

---

## Phase 7: User Story 5 - A cluster operator turns the feature on and bounds it (Priority: P2)

**Goal**: Show that the operator's bounds hold: existing authenticators keep precedence, the per-namespace limit and reserved issuers are enforced, and the API server contacts only permitted destinations.

**Independent Test**: With defaults, an operator-configured authenticator's result is unchanged when a federation also matches; the 51st federation in a namespace is refused; a federation naming a loopback, link-local or unlisted private address causes no outbound connection.

The implementation for this story was built in Phase 2 and US1 (decision 2); this phase adds the proof and fixes whatever it finds.

### Tests for User Story 5

- [X] T045 [US5] Add integration tests for acceptance scenarios 1–3 of US5 to `test/integration/apiserver/federation/federation_test.go`: a token accepted by an operator JWT authenticator from the authentication configuration yields the operator's identity even when a federation matches it; a create beyond data-model.md `Cluster federation settings.Per-namespace limit` is refused with the limit in the message, and of federations created concurrently past the limit only the first in creation order authenticate while the rest report `NamespaceLimitExceeded`; a federation whose data-model.md `WorkloadIdentityFederation.spec.issuer.url` equals a ServiceAccount issuer or an operator issuer is refused; after an authentication-configuration reload adds an existing federation's issuer, that federation stops authenticating and reports `IssuerReservedByOperator`; with the cluster audience unset, tokens are rejected and the condition is `ClusterAudienceNotConfigured`
- [X] T046 [US5] Add issuer-contact integration tests to `test/integration/apiserver/federation/egress_test.go` (acceptance scenario 4 of US5, FR-021–FR-024), using the hook of T029 only to admit the test issuer's own address: issuer URL, `discoveryURL`, `jwks_uri` and a redirect target pointing at loopback, link-local, a private address not allowed by the operator, and the API server's own address each produce zero accepted connections on a listener at that address and `DestinationNotPermitted`; a private destination becomes reachable only through data-model.md `Cluster federation settings.Allowed non-public issuer hosts` or `Cluster federation settings.Allowed non-public issuer networks`; a fourth redirect hop is refused; two federations with the same issuer URL and different CA or discovery URL do not share keys; a flood of tokens with made-up `kid` values causes at most one JWKS request per limiter interval and no status write

**Checkpoint**: The control plane does nothing for a namespace beyond the operator's bounds.

---

## Phase 8: User Story 6 - A build cluster deploys into a runtime cluster (Priority: P3)

**Goal**: A dedicated internal issuer, once allowed by the operator, can be trusted for all its subjects with an explicit `"*"`.

**Independent Test**: With the issuer host allowed, a federation with `subjects: ["*"]` accepts a token for any subject minted for the federation's audience and rejects one minted for another audience.

No new production code is expected; `"*"` matching is in T022, its validation and warning in T007, the allowance in T016.

### Tests for User Story 6

- [X] T047 [US6] Add integration tests for acceptance scenarios 1–3 of US6 to `test/integration/apiserver/federation/federation_test.go`: a federation with `subjects: ["*"]` on the test issuer is created with the bare-`*` warning and accepts tokens for two different subjects; a token for another audience, including another namespace's default audience and a different cluster audience, is rejected; an empty or missing `subjects` list is refused with the message telling the user to write `"*"`; bare `"*"` on each well-known public issuer of research.md R12 is refused

**Checkpoint**: Cluster-to-cluster federation is demonstrated.

---

## Phase 9: User Story 7 - A team maps token groups to Kubernetes groups (Priority: P3)

**Goal**: Group and extra mappings take effect, with every mapped group forced under the federation's namespace prefix and system extra keys out of tenants' reach.

**Independent Test**: A federation with a groups mapping yields only groups starting with `federation:<namespace>:` besides the ServiceAccount groups; a mapping that yields `system:masters` matches no binding for the bare name.

### Implementation for User Story 7

- [X] T048 [US7] Pass data-model.md `WorkloadIdentityFederation.spec.claimMappings.groups` and `WorkloadIdentityFederation.spec.claimMappings.extra` into the synthesized `apiserver.JWTAuthenticator` in `plugin/pkg/auth/authenticator/token/federation/index.go` (research.md R2), with tests in `plugin/pkg/auth/authenticator/token/federation/index_test.go` for claim-based, prefixed and expression-based mappings and for an entry going inactive with `InvalidSpec` when a mapping no longer compiles
- [X] T049 [US7] Emit mapped groups and extra in `plugin/pkg/auth/authenticator/token/federation/authenticator.go` per data-model.md "Federated identity" and research.md R9: every group from the inner authenticator is rewritten under the namespace prefix, empty results dropped; tenant extra is applied first and system keys overwrite it; a mapping evaluation error rejects the token (check j of `contracts/authentication.md`). Tests in `plugin/pkg/auth/authenticator/token/federation/authenticator_test.go`: mappings yielding `system:masters`, `system:nodes`, another namespace's `federation:<other>:x`, a name containing `:`, and an empty string; no input produces a group outside the prefix other than the three fixed ones; reuse-cache hits return the same groups

### Tests for User Story 7

- [X] T050 [US7] Add integration tests for acceptance scenarios 1–3 of US7 to `test/integration/apiserver/federation/federation_test.go`: a token with group `release-managers` yields `federation:<ns>:release-managers` plus the ServiceAccount groups and nothing else; a mapping producing `system:masters` yields only `federation:<ns>:system:masters`, and a ClusterRoleBinding to bare `system:masters` does not authorize the caller (SC-006); a RoleBinding to the prefixed name does; creating a federation whose `extra` mapping sets `authentication.k8s.io/federation` or `authentication.kubernetes.io/credential-id` is refused

**Checkpoint**: Group-based grants work without widening anyone's reach.

---

## Phase 10: User Story 8 - Security reviews who authenticated as what (Priority: P3)

**Goal**: Each federated request is attributable in the audit log to a ServiceAccount, a federation and the token presented.

**Independent Test**: A federated request's audit event carries the ServiceAccount user, `authentication.k8s.io/federation` and, when the token has a `jti`, the credential ID of that token.

### Implementation for User Story 8

- [X] T051 [US8] Complete the credential ID in `plugin/pkg/auth/authenticator/token/federation/authenticator.go` per data-model.md "Federated identity" and research.md R9: carry `authentication.kubernetes.io/credential-id` from the verified token of this request, cap the `jti` as stated in `contracts/authentication.md` "Identity", omit the key when the token has no `jti`, and make sure a reuse-cache hit can only return the ID of the byte-identical token. Tests in `plugin/pkg/auth/authenticator/token/federation/authenticator_test.go`: no `jti`, over-long `jti`, non-string `jti`, two tokens of one subject

### Tests for User Story 8

- [X] T052 [US8] Add integration tests for acceptance scenarios 1–2 of US8 to `test/integration/apiserver/federation/federation_test.go` with an audit log backend enabled: a federated request's event has the ServiceAccount username and UID and both extra keys; two requests with different tokens for the same subject carry different credential IDs; a token without `jti` has the federation key only; creating and deleting a federation is audited as an ordinary write (FR-035)

**Checkpoint**: All eight user stories are implemented and verified.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Evidence and checks that span stories

- [X] T053 [P] Add `BenchmarkAuthenticateToken` (cold RS256 and ES256 paths, reused path, 1 and 50 candidate federations for one issuer) in `plugin/pkg/auth/authenticator/token/federation/benchmark_test.go`; run it as in quickstart.md §1 and record the numbers against SC-009 in the pull request description. If the cold path is not well under 1 ms per token, report that back to planning; do not weaken verification
- [X] T054 Walk the nine security invariants of plan.md "Security invariants" and the must-never list of `contracts/authentication.md`; for each, name the test that proves it in a comment block at the top of `plugin/pkg/auth/authenticator/token/federation/authenticator_test.go`, and add any test that is missing
- [X] T055 [P] Review flag help texts in `pkg/kubeapiserver/options/authentication.go` and field comments in `staging/src/k8s.io/api/authentication/v1alpha1/types.go` so they state the documented alpha limits flagged **[review]** in research.md (no proxy or egress-selector support, `federation:` group prefix reserved while the gate is on, consent by name, advice to set the cluster audience to the external API URL); re-run `make update` if type comments changed
- [X] T056 Run `make update`, then `make verify`, and fix findings without hand-editing generated files; confirm no file under `staging/` imports `k8s.io/kubernetes` and that `go.mod`, `go.work` and `vendor/` are unchanged or changed only by `hack/update-vendor.sh`
- [X] T057 Run every command of quickstart.md §1 and confirm each row of its scenario table has a passing test in `test/integration/apiserver/federation/`; add what is missing
- [X] T058 Re-run `make test-integration WHAT=./test/integration/apiserver/oidc` and `make test-integration WHAT=./test/integration/auth` with the gate off and compare with the T001 baseline (SC-010, FR-019)
- [X] T059 Walk through quickstart.md §2 on `hack/local-up-cluster.sh` (steps 1–9) and note any deviation from the expected results in the pull request description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks every story
- **US1 (Phase 3)**: after Foundational
- **US2 (Phase 4)**: after US1 (adds the reuse cache to the US1 authenticator)
- **US4 (Phase 5)**: after US2 (T035 edits the reuse path introduced by T032)
- **US3 (Phase 6)**: after US4 (the reporter's `NotPermitted` reason uses T034; T044 asserts it)
- **US5 (Phase 7)**: after US3 (T045/T046 assert conditions written by the reporter)
- **US6 (Phase 8)**: after US1; the bare-`*` assertions need nothing later
- **US7 (Phase 9)**: after US2 (T049 touches the reuse path)
- **US8 (Phase 10)**: after US2
- **Polish (Phase 11)**: after all stories that are to ship

These stories share one authenticator, so they are less independent than the template assumes: US1 is a hard prerequisite of all others. After US2, the chains US4 → US3 → US5, US6, US7 and US8 do not depend on each other, but most of them edit `authenticator.go` and `federation_test.go`, so run them one after another unless the editors coordinate.

### Task dependencies inside Phase 2

- T004 → T005 → T006 → T007
- T008 → T009; T007 + T008 → T010 → T011 → T013 → T014
- T012 and T015 need only T006
- T016, T017 → T018 → T019 → T020
- T021 is independent of everything but Setup

### Plan slice → tasks (commit grouping)

Commits should follow plan.md "Delivery slices"; each must build and pass `make verify`.

| Plan slice | Tasks |
|---|---|
| 1. Gate, API types, validation, generated code | T002–T007 |
| 2. Registry, wiring, flags, printers, RBAC | T008–T015 |
| 3. `issuer` package | T016–T020 |
| 4. OIDC options, authenticator, index, cache, chain wiring | T021–T026, T031, T032, T048, T049, T051 |
| 5. Cross-namespace consent | T034–T037 |
| 6. Status reporter and metrics | T039–T041 |
| 7. kubectl | T027, T042, T043 |
| 8. Integration suite and benchmark | T028–T030, T033, T038, T044–T047, T050, T052, T053 |

If commits are cut per slice rather than per story, the integration test tasks land with slice 8; the story checkpoints above are still the points at which to run them.

### Within Each User Story

- Implementation tasks in ID order; unit tests are part of each implementation task
- Integration test task last; it must pass before the checkpoint

### Parallel Opportunities

- Phase 1: T002, T003
- Phase 2: T012 and T015 with each other and with the registry chain; T016, T017 and T021 with each other and with slices 1–2; the whole `issuer` chain (T016–T020) alongside slices 1–2, since it does not use the API types
- US1: T022 and T027 alongside T023–T026; T028 can start once Phase 2 is done
- US2: T031 alongside nothing else in the story but independent of US1's last tasks
- US4: T036 and T037 with each other and with T034/T035
- US3: T042 and T043 with each other and with T039–T041

---

## Parallel Example: Foundational phase

```bash
# After T006 (generated code exists), three independent lines of work:
Task: "T007 validation in pkg/apis/authentication/validation/workloadidentityfederation.go"
Task: "T012 table columns in pkg/printers/internalversion/printers.go"
Task: "T015 RBAC rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"

# Independent of the API types from the start:
Task: "T016 destination guard in plugin/pkg/auth/authenticator/token/federation/issuer/guard.go"
Task: "T017 fetch outcome in plugin/pkg/auth/authenticator/token/federation/issuer/outcome.go"
Task: "T021 OIDC options in staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go"
```

## Parallel Example: User Story 1

```bash
Task: "T022 subject matching in plugin/pkg/auth/authenticator/token/federation/subjects.go"
Task: "T027 kubectl create in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go"
Task: "T028 integration harness in test/integration/apiserver/federation/main_test.go"
```

## Parallel Example: User Story 3

```bash
Task: "T042 describer in staging/src/k8s.io/kubectl/pkg/describe/describe.go"
Task: "T043 whoami test in staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami_test.go"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2 — resource usable, nothing federated
2. Phase 3 (US1) — same-namespace federation, every token fully verified, no reuse
3. **Stop and validate**: T030 passes; quickstart.md §2 steps 1, 3 and 9, and the token half of step 5 (`describe` output arrives with US3)
4. Phase 4 (US2) before showing it to anyone outside the team: the spec treats revocation as a ship condition even for alpha

### Incremental Delivery

1. US1 + US2 → core flow with dependable revocation
2. US4 → central CI platform teams
3. US3 → status, describe, metrics; from here the feature is debuggable without API server logs
4. US5 → proof of the operator's bounds
5. US6, US7, US8 in any order
6. Polish → benchmark, invariant audit, `make verify`, quickstart

### Parallel Team Strategy

1. One person on slices 1–2 (T004–T015), one on the `issuer` package (T016–T020), one on T021 and the integration harness design
2. After US2: one person takes US4 → US3 → US5; another takes US6, US7, US8, agreeing on the order of edits to `authenticator.go`
3. kubectl tasks (T027, T042, T043) can be done by anyone at any time after T006

---

## Notes

- A task that names a file not yet present creates it with the license header.
- Commit hygiene per `AGENTS.md`: no `@mentions`, no `fixes #`, no `Co-authored-by:`; squash fixups into the commit they fix; the pull request must disclose AI use, and the human author is responsible for everything submitted (see `CONTRIBUTING.md`).
- Items marked **[review]** in research.md (R5, R9, R10, R16) and the spec's "Decisions that depart from the PRD" are open for SIG Auth; implementing them as written does not close that review.
- The gate is registered at the tree's binary version (1.38 today), not the 1.39 named in the spec (R16).

---

## Implementation notes (recorded by `/speckit-implement`)

Nobody was available to answer questions; these are the decisions and deviations made while implementing.

- **T001/T057/T058 — how the integration suites were run**: this machine has neither `ss` nor `netstat`, so `make test-integration` refuses to start etcd. The baseline (T001) and the comparison (T058) were run as `go test ./test/integration/... -count=1` with `third_party/etcd` on `PATH`; the final federation run used `make test-integration` with a `netstat` stand-in on `PATH`. Baseline and final runs of `./test/integration/apiserver/oidc` and `./test/integration/auth` both pass; `./test/integration/etcd` passes with the new fixture.
- **Integration tests are split by story** instead of all living in `federation_test.go`: `federation_test.go` (harness, T030, T033, T038), `status_test.go` (T044), `operator_test.go` (T045), `egress_test.go` (T046), `subjects_test.go` (T047), `claims_test.go` (T050), `audit_test.go` (T052). Same package, same harness.
- **T014 — storage version hash**: `pkg/controlplane/storageversionhashdata/data.go` does not exist in this tree; the table is in `pkg/controlplane/instance_test.go` and only lists default-on APIs, so no entry was added for the alpha resource. Serialization fixtures were added under `staging/src/k8s.io/api/testdata/HEAD/`.
- **T019 — redirect to a refused destination** is reported as `DestinationNotPermitted` (the more specific reason), not `RedirectRefused`; a key set with more than 100 keys is reported as too large; a dial timeout is reported as `Connection`.
- **T007 — `spec.serviceAccountRef.name`** is validated as a DNS label, as the spec says.
- **T022/T024 — options plumbing**: the federation options carry `ResourceServed`, `APIServerAddresses` and `ServiceClusterIPRanges`, filled in `pkg/controlplane/apiserver/config.go` and `cmd/kube-apiserver/app/options/completion.go`, because the authentication options alone know neither.
- **T046 — host limits**: no link-local or non-host private address can be bound here, so those destinations are asserted by reported outcome only; the allow-list path is shown by the outcome changing from `DestinationNotPermitted` to a connection-level outcome, not by a successful fetch.
- **T053 — benchmark (SC-009)**, 192-core machine while other suites were running: cold RS256 ≈ 0.11 ms, cold ES256 ≈ 0.21 ms, reused ≈ 6 µs, 50 federations of one namespace on one issuer with the matching one last ≈ 2.5 ms. The single-candidate cold path is well under 1 ms; the 50-candidate worst case is not. Verification was not weakened; the signature is now checked once per issuer state and request, and the remaining cost is per-federation claim evaluation. **This goes back to planning.**
- **T056 — `make update` / `make verify`**: run script by script. Updated: codegen (re-run is a no-op), feature gate lists, OpenAPI spec and discovery fixtures, API compatibility data, generated docs, netparse. Verified: gofmt, boilerplate (new files; the untracked `.specify/` scripts fail it and are not part of this change), import-aliases, import-boss, imports, featuregates, test-featuregates, api-groups, prerelease-lifecycle-tags, description, spelling, cli-conventions, fieldname-docs, file-sizes, metrics-naming, netparse-cve, non-mutating-validation, pkg-names, prometheus-imports, readonly-packages, testing-import, test-code, generated-stable-metrics, typecheck, deadcode-elimination, golangci-lint on the touched packages. Not run: `verify-openapi-spec` and `verify-codegen` want a committed tree (their update scripts were run instead), and the vendor/license/e2e checks, which this change does not touch. `go.mod`, `go.work` and `vendor/` are unchanged; nothing under `staging/` imports `k8s.io/kubernetes`.
- **T059 — manual walk-through**: `hack/local-up-cluster.sh` cannot run here (no container runtime), so the steps were run against a standalone `kube-apiserver` + etcd built from this tree with the real `kubectl`. Steps 1, 2, 6, 7 (warning, `NotPermitted`, then `Found` after the annotation), 8 and 9 behave as documented, with `--issuer=github` reaching the public issuer through the unmodified destination guard. The parts of steps 3–5 and 7 that need a token signed by a real issuer were not run; the integration suite covers them. In step 9 `kubectl get wif` reports `NotFound` for the resource rather than "unknown resource type" when kubectl's discovery cache is still warm.
- **Slow exit of integration test binaries**: a test binary can wait minutes in the framework's goroutine-leak check after all tests pass. A plain `StartTestServer` with none of this feature's flags shows the same behaviour intermittently, so it was left alone.

---

description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan and `AGENTS.md` ask for relevant tests. Unit tests are part of the task that adds the code, so every task builds and passes on its own. Integration tests are separate tasks.

**Organization**: Tasks are grouped by user story. Decisions made while generating them are in [Notes](#notes).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the other [P] tasks next to it (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- R1 to R13 refer to [research.md](research.md); FR and SC numbers refer to [spec.md](spec.md)

## Path Conventions

Paths are relative to the repository root. To save space:

- `FED/` means `plugin/pkg/auth/authenticator/token/federation/`
- `ITEST/` means `test/integration/apiserver/federation/`

Field rules are cited as data-model.md `Entity.field` and are not repeated here. Implement the rule as written in [data-model.md](data-model.md).

---

## Phase 1: Setup

**Purpose**: Make a 1.39 alpha gate usable in this tree

- [X] T001 Bump `DefaultKubeBinaryVersion` to `1.39` in `staging/src/k8s.io/component-base/version/base.go`, as a separate commit (R10, precedent `493c07fbc33`). Skip if upstream has already done it
- [X] T002 Register the `WorkloadIdentityFederation` gate (alpha, off by default, introduced in 1.39) with its dependency entry in `pkg/features/kube_features.go`, then run `make update` to refresh `test/compatibility_lifecycle/reference/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The API, every write-time protection, the issuer fetcher and the `oidc` switches

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. T017 to T020 must merge before T028, so that no build authenticates federations without the write checks.

### API types and validation

- [X] T003 Add `WorkloadIdentityFederation`, its list, spec and status types to `staging/src/k8s.io/api/authentication/v1alpha1/types.go` and register them in `register.go` there. Follow the shape in `contracts/api.md`: namespaced, short name `wif`, `/status` subresource, `prerelease-lifecycle-gen:introduced=1.39`. Add list-type markers and a declarative validation tag wherever a tag exists for the rule (R8). Field comments must state the warnings the spec asks for: prefer exact subjects, custom audiences are weaker than the default, and a federated caller allowed to create tokens can mint one that outlives the federation. Field types come from:
  - data-model.md `WorkloadIdentityFederation.spec.issuer.url`, data-model.md `WorkloadIdentityFederation.spec.issuer.discoveryURL`, data-model.md `WorkloadIdentityFederation.spec.issuer.certificateAuthority`
  - data-model.md `WorkloadIdentityFederation.spec.audiences`, data-model.md `WorkloadIdentityFederation.spec.subjects`
  - data-model.md `WorkloadIdentityFederation.spec.serviceAccountRef.name`, data-model.md `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`
  - data-model.md `WorkloadIdentityFederation.spec.claimValidationRules`, data-model.md `WorkloadIdentityFederation.spec.claimMappings.groups`, data-model.md `WorkloadIdentityFederation.spec.claimMappings.extra`, data-model.md `WorkloadIdentityFederation.spec.allowedGroups`
  - data-model.md `WorkloadIdentityFederation.status.observedGeneration`, data-model.md `WorkloadIdentityFederation.status.audiences`, data-model.md `WorkloadIdentityFederation.status.conditions`, data-model.md `WorkloadIdentityFederation.status.recentSubjects`
- [X] T004 [P] Add the gated field data-model.md `ServiceAccount.acceptedFederations` to `ServiceAccount` in `staging/src/k8s.io/api/core/v1/types.go`, with `+featureGate=WorkloadIdentityFederation`
- [X] T005 Add the matching internal types to `pkg/apis/authentication/types.go` and `register.go`, and the ServiceAccount field to `pkg/apis/core/types.go`. Extend `pkg/apis/authentication/fuzzer/fuzzer.go` only if round-trip tests need it. Do not add a defaulter for data-model.md `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`; provide a helper that resolves it on read (depends on T003, T004)
- [X] T006 Add `authentication.Resource("workloadidentityfederations").WithVersion("v1alpha1")` to the encoding overrides in `pkg/kubeapiserver/default_storage_factory_builder.go`, then run `make update` to regenerate deepcopy, conversion, protobuf, OpenAPI, clients, informers, listers and `staging/src/k8s.io/api/testdata/HEAD` (depends on T005)
- [X] T007 [P] In `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go`, export a variant of `CompileAndValidateJWTAuthenticator` that takes a `*field.Path` (R8). Existing callers and tests stay unmodified; add a test for the path in `validation_test.go`
- [X] T008 Implement create, update and status-update validation in `pkg/apis/authentication/validation/validation.go`, with table tests in `validation_test.go` (depends on T006, T007). It takes the cluster audience and ServiceAccount issuers as arguments
  - Convert to an internal `JWTAuthenticator` and call the T007 variant. Supply the username mapping from `sub`, `MatchAny` and the effective audiences (default plus custom) internally, and never report an error against those synthetic fields
  - Issuer: data-model.md `WorkloadIdentityFederation.spec.issuer.url`, data-model.md `WorkloadIdentityFederation.spec.issuer.discoveryURL`, data-model.md `WorkloadIdentityFederation.spec.issuer.certificateAuthority`
  - Audience and subjects: data-model.md `WorkloadIdentityFederation.spec.audiences`, and data-model.md `WorkloadIdentityFederation.spec.subjects` including its "Subject rules" table. The error for a missing or `*` subject says what to enter (US1 scenario 6)
  - Target: data-model.md `WorkloadIdentityFederation.spec.serviceAccountRef.name`, data-model.md `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`
  - Claims: data-model.md `WorkloadIdentityFederation.spec.claimValidationRules`, data-model.md `WorkloadIdentityFederation.spec.claimMappings.groups`, data-model.md `WorkloadIdentityFederation.spec.claimMappings.extra`, data-model.md `WorkloadIdentityFederation.spec.allowedGroups`
  - Status: data-model.md `WorkloadIdentityFederation.status.audiences`, data-model.md `WorkloadIdentityFederation.status.conditions`, data-model.md `WorkloadIdentityFederation.status.recentSubjects`
  - Skip the checks that depend on flags or the shared-issuer list when an update leaves the spec unchanged
- [X] T009 [P] Validate data-model.md `ServiceAccount.acceptedFederations` on create and update in `pkg/apis/core/validation/validation.go`, with cases in `validation_test.go` (depends on T006)

### Flags, storage and wiring

- [X] T010 Add `--workload-identity-federation-audience` and `--workload-identity-federation-max-per-namespace` to a new options struct in `pkg/kubeapiserver/options/authentication.go`, with the rules and help text in `contracts/server-config.md` and R11. With the gate off, ignore them with a startup warning. Cover valid and refused values in `authentication_test.go`
- [X] T011 Implement `pkg/registry/authentication/workloadidentityfederation/strategy.go` and `strategy_test.go` (depends on T008): main and status strategies, generation bump on spec change, reset of status on main writes and of everything else on status writes, reset fields for server-side apply, and the lone-`*` warning of FR-011. The strategy is constructed with the cluster audience and ServiceAccount issuers rather than being a package-level value
- [X] T012 Implement `pkg/registry/authentication/workloadidentityfederation/storage/storage.go` and `storage_test.go`: generic registry store, status REST and short name `wif` (depends on T011)
- [X] T013 Serve the resource (depends on T010, T012): add a v1alpha1 storage map behind the gate to `pkg/registry/authentication/rest/storage_authentication.go`, with new provider fields for authorizer, cluster audience, ServiceAccount issuers and limit. Fill them in `pkg/controlplane/instance.go`, `pkg/controlplane/apiserver/apis.go` and `pkg/controlplane/apiserver/config.go`. Check that `cmd/kube-apiserver/app/aggregator.go` has a priority for `authentication.k8s.io/v1alpha1`, and add one if not
- [X] T014 [P] Add the resource to `test/integration/etcd/data.go` and run `make test-integration WHAT=./test/integration/etcd` (depends on T013)
- [X] T015 [P] Add declarative validation tests in `test/declarative_validation/authentication/workloadidentityfederation/declarative_validation_test.go`, modelled on `test/declarative_validation/lifecycle/evictionrequest/` (depends on T011)
- [X] T016 [P] Add the gated role rules from "Default permissions" in `contracts/api.md` to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, and regenerate its `testdata/`. Writes belong to `admin` only, so they must not go in `editRules`. No namespace role may write `/status` (FR-002)

### Write protection

- [X] T017 In `pkg/registry/authentication/workloadidentityfederation/storage/storage.go`, require `impersonate` for every group in data-model.md `WorkloadIdentityFederation.spec.allowedGroups` and every key in data-model.md `WorkloadIdentityFederation.spec.claimMappings.extra`, exactly as R7 describes (resource name for groups, empty resource name for extra keys). Wrap the update info like `pkg/registry/rbac/rolebinding/policybased/storage.go`. Check on create and on any spec change, skip metadata-only updates, and return `403` naming the missing permission. Test create, PUT, PATCH, apply and finalizer removal in `storage_test.go` (depends on T013)
- [X] T018 In the same `storage.go`, enforce the per-namespace limit on create with a consistent list under a per-namespace lock, returning `403` naming the limit (FR-004, R7). Test the boundary and concurrent creates (depends on T017)
- [X] T019 [P] In `pkg/registry/core/serviceaccount/strategy.go`, clear data-model.md `ServiceAccount.acceptedFederations` on create and restore the stored value on update when the gate is off. Test both gate states in `strategy_test.go` (depends on T009)
- [X] T020 In `pkg/registry/core/serviceaccount/storage/storage.go`, require `create` on `serviceaccounts/token` for any change to data-model.md `ServiceAccount.acceptedFederations`, including at creation and on removal (FR-025, R6). Authorize a `generateName` create with an empty name. With the generic control plane's always-deny authorizer the write must fail. Test PUT, PATCH, apply and create in `storage_test.go` (depends on T019)

### Issuer package and `oidc` options

- [X] T021 [P] Implement `FED/issuer/destination.go` and `destination_test.go` per R3: classify each hop, apply the address rules, and dial the address that was checked, re-checking it in the dialer's control hook. Implement the Direct class and the permitted-host matcher here; refuse Service and Proxied hops as `DestinationNotPermitted` until T053. Provide a `...ForTests` override for loopback issuers that no flag can reach. Table tests cover every range in R3 including IPv4-mapped, NAT64 and 6to4 forms, IP literals, several addresses with one forbidden, and DNS rebinding
- [X] T022 Implement `FED/issuer/fetcher.go` and `fetcher_test.go` per R2 and FR-033, FR-034 (depends on T021): discovery, issuer equality, then JWKS, with every redirect and the JWKS URL passing through T021. Return a typed failure holding only what data-model.md "Conditions" allows in an `IssuerReady` message: one of its `False` reasons, the hop URL without query, the status code and the sanitised media type. Tests produce every reason and assert that no response content appears in the failure
- [X] T023 Implement `FED/issuer/manager.go` and `manager_test.go` per R2 and the issuer entry state table in data-model.md (depends on T022): entries keyed by issuer URL, discovery URL and CA, reference counts, fetch schedule with back-off, last good keys kept, rate-limited refresh on unknown key ID, the 5 s wait budget and the 100-waiter cap. Distinguish "key not found" from "keys not available yet", which R4 needs. Expose results through a callback, so that this package does not import its parent. Tests use a fake clock and check that keys are never shared across discovery URLs or CAs
- [X] T024 [P] Add `DisableDistributedClaims` and `DisableMetrics` to `Options` in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go`; zero values keep today's behaviour (R1). In `oidc_test.go`, check that a distributed groups claim causes no request when disabled. Existing tests must pass unmodified
- [X] T025 Create the integration harness in `ITEST/main_test.go` and `ITEST/framework_test.go` (depends on T013, T021): an in-process HTTPS issuer with rotating keys and configurable discovery, a token minter, API server start-up with the gate, API and audience flag set, and clients for `admin`, `edit` and `view` users

**Checkpoint**: `make update && make verify` pass. Federations can be stored, are fully validated and protected, and authenticate nobody. Get the security review of `FED/issuer/` that the plan requires before going on.

---

## Phase 3: User Story 1 - Trust a CI repository for a team's own ServiceAccount (Priority: P1) 🎯 MVP

**Goal**: A namespace admin creates a federation, and a matching CI token acts as the ServiceAccount.

**Independent Test**: A user with only `admin` in the namespace creates a federation. A matching token acts as the ServiceAccount, and every non-matching token is refused.

### Tests for User Story 1

- [X] T026 [US1] Write `ITEST/trust_test.go` covering US1 scenarios 1 to 6: accepted token has exactly the ServiceAccount's permissions; wrong branch, repository and organization refused; a forged signature and an expired token refused right after a valid one was accepted (SC-005); tokens for another federation or cluster refused; `edit` and `view` can read but not write; missing or `*` subject refused with guidance

### Implementation for User Story 1

- [X] T027 [US1] Implement `FED/store.go` and `store_test.go`: compile federations from the informer into the in-memory form in data-model.md, indexed by default audience, each holding a reference to its issuer entry. Build each verifier with `oidc.New` as R1 describes. Leave the discovery URL and CA out of the options, because `KeySet` and `Client` exclude them, and pass a transport that always fails. A federation that does not compile, or no longer passes the flag-dependent checks, is inactive
- [X] T028 [US1] Implement `FED/authenticator.go` and `authenticator_test.go` (depends on T017, T018, T020, T027):
  - Steps 1 to 3 of R4 for selection. Tokens without a default audience are refused until US6
  - The candidate checks in `contracts/authentication.md`, including `exp` present and the 60 s `nbf` and `iat` checks after `oidc` succeeds
  - Identity from the ServiceAccount read through `ServiceAccountTokenGetter`. Discard the username, groups and extra returned by `oidc` for now
  - A reference to another namespace is always refused until US4
  - Refusals return `nil, false, nil` and log at `V(4)` with namespace and name only (R5). Refuse until the informers have synced
- [X] T029 [US1] Append the authenticator last in `Config.New` in `pkg/kubeapiserver/authenticator/config.go`, inside the token cache and wrapped by `WrapAudienceAgnosticToken`. Expose the operator's issuer and audience pairs through the atomic pointer that hot reload swaps, for FR-014. Test ordering, and exclusion before and after a reload, in `config_test.go` (depends on T028)
- [X] T030 [US1] Build the store, issuer manager and authenticator in `ApplyTo` in `pkg/kubeapiserver/options/authentication.go`, using the shared informers. Pass in from `pkg/controlplane/apiserver/config.go` whether `authentication.k8s.io/v1alpha1` is enabled; with the gate on and the API off, log a warning and do not start the informer (R10) (depends on T029)
- [X] T031 [P] [US1] Implement `kubectl create workloadidentityfederation` (alias `wif`) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` with tests beside it, and register it in `create.go`. Follow `contracts/kubectl.md`; commas in `--subject` and `--audience` are not separators
- [X] T032 [US1] Run `make test-integration WHAT=./test/integration/apiserver/federation` and fix any failure in `ITEST/trust_test.go` scenarios (depends on T026, T030)

**Checkpoint**: Story 1 works end to end. Do not offer it to tenants before Story 2.

---

## Phase 4: User Story 2 - Revoke access quickly (Priority: P1)

**Goal**: Deleting or editing a federation, or deleting the ServiceAccount, ends access within 60 seconds on every API server.

**Independent Test**: Authenticate continuously, delete either object, and measure when refusals start.

### Tests for User Story 2

- [X] T033 [US2] Write `ITEST/revocation_test.go` with two API servers sharing etcd: federation deleted, federation edited so the token no longer matches, and ServiceAccount deleted are each refused on both within 60 s; a recreated ServiceAccount works within 10 s with its new UID; objects held by a finalizer while being deleted are refused; `ServiceAccountFound` becomes `False`

### Implementation for User Story 2

- [X] T034 [US2] In `FED/store.go`, treat a federation with a `deletionTimestamp` as gone, and drop the old compiled form as soon as a spec change arrives, before the new one compiles (R12). Release issuer references on both paths. Extend `store_test.go`, including a delete that races with compilation
- [X] T035 [US2] In `FED/authenticator.go`, refuse a ServiceAccount with a `deletionTimestamp`, and re-check before returning that the federation used is still the current one. Test in `authenticator_test.go` (depends on T034)
- [X] T036 [US2] Create the status writer in `FED/status.go` with `status_test.go` (depends on T034). It uses the client passed to `ApplyTo`, and re-queues federations when their ServiceAccount changes. It writes data-model.md `WorkloadIdentityFederation.status.observedGeneration`, data-model.md `WorkloadIdentityFederation.status.audiences` and the `ServiceAccountFound` entry of data-model.md `WorkloadIdentityFederation.status.conditions`. For another namespace it reports `Unknown` with `ConsentRequired` until US4. Follow the condition-writing and disagreement rules in R9
- [X] T037 [US2] Start the status writer from `pkg/kubeapiserver/options/authentication.go`, tied to the server lifecycle context, and run `ITEST/revocation_test.go` (depends on T033, T035, T036)

**Checkpoint**: Stories 1 and 2 work. This is the smallest increment suitable for tenants.

---

## Phase 5: User Story 3 - Diagnose a failing issuer (Priority: P2)

**Goal**: A user with `view` can tell from the federation alone why its issuer is failing.

**Independent Test**: Point federations at issuers that fail in different ways, and tell the failures apart as a `view` user.

### Tests for User Story 3

- [X] T038 [US3] Write `ITEST/diagnosis_test.go`, reading as a `view` user: HTML login page, untrusted certificate, unresolvable name, issuer mismatch and unpermitted destination give distinct reasons; a marker string in response bodies and headers never appears in the object; recent subjects appear within 2 minutes, and refused tokens add none

### Implementation for User Story 3

- [X] T039 [US3] Add `IssuerReady` to `FED/status.go` from the T023 callback, using the reasons and message rules for data-model.md `WorkloadIdentityFederation.status.conditions`. `DestinationNotPermitted` says the operator must permit the host and reveals nothing about listeners. A failure while older keys are in use says so. Test every reason, and two disagreeing servers, in `status_test.go`
- [X] T040 [US3] Collect recent subjects in `FED/status.go`, fed by `FED/authenticator.go` only after full success, and flush them as R9 describes for data-model.md `WorkloadIdentityFederation.status.recentSubjects`. Test merging, truncation, the limit and the write rate with a fake clock (depends on T039)
- [X] T041 [P] [US3] Add `WorkloadIdentityFederationDescriber` to `staging/src/k8s.io/kubectl/pkg/describe/describe.go`, showing the fields in the order given in `contracts/kubectl.md`, with tests in `describe_test.go`. Escape terminal control characters in subjects and other free text
- [X] T042 [P] [US3] Add the columns in `contracts/kubectl.md` to `pkg/printers/internalversion/printers.go`, with tests in `printers_test.go`
- [X] T043 [US3] Run `ITEST/diagnosis_test.go` and fix any failure (depends on T038, T040)

**Checkpoint**: Issuer failures can be diagnosed without server logs.

---

## Phase 6: User Story 4 - Deploy into product teams' namespaces from a central CI platform (Priority: P2)

**Goal**: A federation can target a ServiceAccount in another namespace, but only while that ServiceAccount names it.

**Independent Test**: As an admin of only the source namespace, create a cross-namespace federation. It is refused before consent, works after it, and stops when consent is withdrawn.

### Tests for User Story 4

- [X] T044 [US4] Write `ITEST/consent_test.go` covering US4 scenarios 1 to 5: no consent, consent, withdrawal within 60 s, a `kube-system` target, and a user who can update the ServiceAccount but not create its tokens getting `403` by PUT, PATCH and apply. Also check that a source-only admin cannot tell from status whether the target exists

### Implementation for User Story 4

- [X] T045 [US4] In `FED/authenticator.go`, replace the blanket cross-namespace refusal with an exact match against data-model.md `ServiceAccount.acceptedFederations` on the ServiceAccount read for this request (FR-024). Test in `authenticator_test.go`, including near-miss names
- [X] T046 [US4] In `FED/status.go`, add `ConsentGranted`, and make `ServiceAccountFound` depend on consent, as specified for data-model.md `WorkloadIdentityFederation.status.conditions`. Assert in `status_test.go` that status is byte-identical, apart from times, for a missing ServiceAccount and one without consent
- [X] T047 [P] [US4] Show accepted federations in `kubectl describe serviceaccount` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`, with a test in `describe_test.go`
- [X] T048 [US4] Run `ITEST/consent_test.go` and fix any failure (depends on T044, T045, T046)

**Checkpoint**: Central CI platforms can deploy with each target's consent.

---

## Phase 7: User Story 5 - Deploy from a build cluster to a runtime cluster (Priority: P2)

**Goal**: Operators can permit internal and in-cluster issuers, and nothing else internal is reachable.

**Independent Test**: Permit the internal issuer host once, create a federation, and deploy with a projected token from the other cluster.

### Tests for User Story 5

- [X] T049 [US5] Write `ITEST/internal_issuer_test.go`: a second test API server's ServiceAccount issuer is permitted, and its token authenticates; `*` for it is accepted with a warning; an unpermitted host used directly, by redirect, as the JWKS URL or through DNS gives `DestinationNotPermitted`, and a listener records zero connections (SC-008)
- [X] T050 [P] [US5] Write `ITEST/egress_test.go`, using the egress setup in `test/integration/apiserver/oidc/egress_test.go` as a guide: a permitted Service host is reached over the `cluster` egress path, and other hosts are not

### Implementation for User Story 5

- [X] T051 [US5] Add `--workload-identity-federation-allowed-issuer-hosts` to `pkg/kubeapiserver/options/authentication.go` with the rules in `contracts/server-config.md`. The help text covers the proxy case and warns that whoever controls a permitted Service's endpoints controls where the fetch goes (R3). Test in `authentication_test.go`
- [X] T052 [US5] Pass the permitted hosts, `--service-cluster-ip-range`, the Service lister and the `cluster` egress dialer to the issuer manager through `pkg/kubeapiserver/options/authentication.go` and `pkg/controlplane/apiserver/config.go` (depends on T051)
- [X] T053 [US5] Implement the Service and Proxied classes in `FED/issuer/destination.go` per R3. Service: resolve by lister, refuse headless and `ExternalName`, never use a proxy. Proxied: require the host to be permitted. Extend `destination_test.go`, including loopback and link-local still refused for permitted hosts (depends on T052)
- [X] T054 [US5] Run `ITEST/internal_issuer_test.go` and `ITEST/egress_test.go` and fix any failure (depends on T049, T050, T053)

**Checkpoint**: Cluster-to-cluster deployment works. Ask the security reviewer to look at the T053 changes.

---

## Phase 8: User Story 6 - Reuse one workflow step across clusters (Priority: P2)

**Goal**: The default audience can be derived from the server address and federation name, tokens are useless on other clusters, and custom audiences resolve predictably.

**Independent Test**: The same step works against two servers, and swapping the tokens fails.

### Tests for User Story 6

- [X] T055 [US6] Write `ITEST/audience_test.go`: two servers with separate etcd prefixes, different cluster audiences and identical federations accept tokens derived by one shared function, and refuse each other's (SC-009). Also cover custom audiences: the oldest matching federation wins, a newer copy cannot take over, and a cluster without a federation audience needs a custom one

### Implementation for User Story 6

- [X] T056 [US6] Add the issuer plus custom-audience index to `FED/store.go`, ordered by creation time, namespace, name. Ignore stored entries of data-model.md `WorkloadIdentityFederation.spec.audiences` that now collide with the cluster audience (R11). Test in `store_test.go`
- [X] T057 [US6] Implement step 4 of R4 in `FED/authenticator.go`: evaluate candidates in order and take the first that passes. Refuse when an older candidate is undecided because its keys are not available. Never reach step 4 with a token that has an audience under the cluster prefix. Test each rule in `authenticator_test.go` (depends on T056)
- [X] T058 [US6] Run `ITEST/audience_test.go` and fix any failure (depends on T055, T057)

**Checkpoint**: Default and custom audiences both work.

---

## Phase 9: User Story 7 - Reuse existing group-based RoleBindings (Priority: P3)

**Goal**: Authorized teams can assert specific groups and extra attributes from token claims.

**Independent Test**: Create the same federation with and without the group authorization, and check the write and the resulting groups.

### Tests for User Story 7

- [X] T059 [US7] Write `ITEST/groups_test.go` covering US7 scenarios 1 to 4, plus: a changed spec without the permission gives `403`, a metadata-only update does not, extra keys need an unrestricted `userextras` grant, and a token with only a distributed groups claim authenticates without groups and causes no request

### Implementation for User Story 7

- [X] T060 [US7] In `FED/authenticator.go`, add the mapped groups that are in data-model.md `WorkloadIdentityFederation.spec.allowedGroups` and do not begin with `system:`, and the extra values from data-model.md `WorkloadIdentityFederation.spec.claimMappings.extra`, to the identity (FR-026 to FR-029). Mapped values never replace an attribute the server sets. Test in `authenticator_test.go`
- [X] T061 [US7] Run `ITEST/groups_test.go` and fix any failure (depends on T059, T060)

**Checkpoint**: Existing `oidc:` RoleBindings apply to federated callers whose operator allowed it.

---

## Phase 10: User Story 8 - Audit federated access (Priority: P3)

**Goal**: Audit events alone show the federation and external workload behind each request.

**Independent Test**: Make federated and in-cluster requests as one ServiceAccount, and tell them apart from audit events.

### Tests for User Story 8

- [X] T062 [US8] Write `ITEST/audit_test.go`: audit events carry the ServiceAccount, federation, issuer, subject and token ID; TokenReview and SelfSubjectReview return the same identity; a refused TokenReview has nothing about federation in `error`; no token appears in audit events or status (FR-023)

### Implementation for User Story 8

- [X] T063 [US8] Add constants for the three `authentication.k8s.io/federation*` keys to `staging/src/k8s.io/apiserver/pkg/authentication/serviceaccount/util.go`
- [X] T064 [US8] Set the extra attributes in data-model.md "Resulting identity" in `FED/authenticator.go`, taken from the verified token, leaving out the credential ID when there is no `jti`. Test in `authenticator_test.go` (depends on T063)
- [X] T065 [US8] Run `ITEST/audit_test.go` and fix any failure (depends on T062, T064)

**Checkpoint**: All user stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T066 [P] Implement the three metrics in `contracts/server-config.md` in `FED/metrics.go` with `metrics_test.go`, and record them from `FED/authenticator.go` and the T023 callback. Check that no label holds a tenant or token value and that federations do not appear in `apiserver_authentication_jwt_authenticator_*` (FR-042)
- [X] T067 [P] Write `ITEST/disabled_test.go`: with federations stored, restart with the gate off; tokens are refused, the server is healthy, federation flags only warn, and a ServiceAccount update preserves stored consent (FR-043). Existing ServiceAccount tokens work in both states (FR-041)
- [X] T068 [P] Write `ITEST/operator_jwt_test.go`: a token refused by an operator JWT authenticator for the same issuer and audience is not accepted by federation, while a federation-audience token from that issuer is, including after a config reload (FR-014)
- [X] T069 [P] Write `FED/authenticator_benchmark_test.go` for R13: RS256 and ES256 with 1, 50 and 1,000 federations sharing an issuer, plus many unrelated ones, reporting p99 through `b.ReportMetric`. Every iteration uses a distinct token
- [X] T070 Run the T069 benchmarks against SC-004 and tune `FED/authenticator.go` if needed. Do not add a verification shortcut. If the target is still missed, record the numbers in `specs/001-workload-identity-federation/research.md` under R13 for the target to be revisited (depends on T066, T069)
- [X] T071 Run the "Automated checks" in `specs/001-workload-identity-federation/quickstart.md`, including `make update && make verify`, and confirm that every row of its "Scenarios to cover" table has a test. Add any that are missing to `ITEST/`
- [ ] T072 Do the "Manual check with GitHub Actions" in `specs/001-workload-identity-federation/quickstart.md`, timing the setup against SC-001. It needs a reachable cluster and a GitHub repository; if they are unavailable, report it as not done

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup (T001-T002)
  └─ Foundational (T003-T025)
       └─ US1 (T026-T032)
            ├─ US2 (T033-T037)
            │    ├─ US3 (T038-T043)
            │    └─ US4 (T044-T048)
            ├─ US5 (T049-T054)   T049 asserts status, so it also needs T039 from US3
            ├─ US6 (T055-T058)
            ├─ US7 (T059-T061)
            └─ US8 (T062-T065)
                 └─ Polish (T066-T072), after all the stories being shipped
```

- **US1** is a hard dependency of every other story, because it creates the authenticator.
- **US2** creates the status writer that US3 and US4 extend.
- **US5**: its implementation (T051 to T053) needs only US1.
- **US6, US7 and US8** need only US1, and are independent of each other.

### Ordering inside the foundational phase

- API: T003 and T004 → T005 → T006 → T008 → T011 → T012 → T013
- Write protection: T013 → T017 → T018, and T009 → T019 → T020
- Issuer: T021 → T022 → T023, which needs nothing from the API tasks
- T007, T010 and T024 can start at once

### Within Each User Story

- The integration test comes first and fails until the implementation is done. Keep it out of merged commits until it passes.
- The store comes before the authenticator, and the authenticator before wiring.
- A story is complete when its integration test passes.

### Parallel Opportunities

- Foundational: the API chain, the issuer chain (T021 to T023) and T024 are three independent streams.
- `kubectl` tasks T031, T041 and T047 need only the generated client from T006. T041 and T047 share a file, so do them one after the other.
- After US1, the stories can be developed in parallel, but US2 to US8 all touch `FED/authenticator.go`, `FED/store.go` or `FED/status.go`. Merge them one at a time.
- In Polish, T066 to T069 are independent.

---

## Parallel Examples

```text
Foundational
  Stream A: T003, T004, T005, T006, T008, T011, T012, T013
  Stream B: T021, T022, T023
  Stream C: T007, T024, T010

US1:  T026 (integration test) | T027 → T028 (store, authenticator) | T031 (kubectl create)
US2:  T033 (integration test) | T034 → T035, T036
US3:  T038 (integration test) | T039 → T040 (status) | T041 (describe) | T042 (columns)
US4:  T044 (integration test) | T045 (authenticator) | T046 (status) | T047 (describe)
US5:  T049 | T050 (integration tests) | T051 → T052 → T053
US6:  T055 (integration test) | T056 → T057
US7:  T059 (integration test) | T060
US8:  T062 (integration test) | T063 → T064
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational, including the security review.
2. Complete US1, then stop and validate it with `ITEST/trust_test.go`.
3. Complete US2 before any tenant uses the feature. The spec gives both stories P1, because self-service trust is not safe without dependable revocation.

### Incremental Delivery

Each later story adds behaviour that was refused or dropped before it: cross-namespace targets (US4), internal destinations (US5), custom audiences (US6), and groups and extra attributes (US7). Stopping after any checkpoint is therefore safe. Suggested order: US3, US4, US5, US6, US8, US7. US8 moves ahead of US7 because it is small and audit attribution matters more to early users.

### Commits

Follow the plan's delivery order, keep generated code in its own commits, and squash fixes into the commits they fix. Do not add `Co-authored-by:` lines, `@mentions` or `fixes #...` to commit messages.

---

## Notes

**Before T003**: the PRD owners need to sign off the spec's departures from the PRD, because consent and the audience format shape the API. This is a decision for people, so it is not a task. Raise the ServiceAccount field with API reviewers at the same time.

Decisions made while generating these tasks:

| Decision | Reason |
|---|---|
| Write checks for consent, groups, extra keys and the limit are foundational, not in US4 and US7 | The plan requires them to merge before the authenticator |
| US1 refuses or drops whatever a later story enables | Each increment fails closed |
| The status writer starts in US2 with `ServiceAccountFound`, not in US3 | US2 scenario 2 requires that condition |
| Custom-audience selection is in US6 | US1 needs only the default audience, and US6 is the audience story |
| Integration tests are separate tasks, and unit tests are not | The plan wants each step to build and pass on its own |

Decisions made while implementing:

| Decision | Reason |
|---|---|
| T001 is part of the uncommitted changes | Nothing was committed. Put `base.go`, the removals in `api/`, and the `certificates.k8s.io/v1beta1` lines in `test/integration/etcd/data.go` into their own commit |
| `LeaseCandidate` `v1beta1` and parts of `resource.k8s.io/v1beta2` are gone from `api/` | Their lifecycle ends in 1.39, so T001 stops serving them. This is the output of `hack/update-openapi-spec.sh` |
| `TestEtcdStoragePath/1.38` still fails for 6 existing resources | It fails without this feature too, once T001 is applied. Storage version overrides from 1.37 have to be dropped in `pkg/kubeapiserver/default_storage_factory_builder.go`, which changes how unrelated resources are stored |
| Validation is in `pkg/apis/authentication/validation/federation.go` | It is large and separate from the TokenRequest rules in `validation.go` |
| Key requests also accept `application/jwk-set+json` | Kubernetes API servers answer 406 otherwise, which made US5 fail |

Never hand-edit `zz_generated.*` or `generated.pb.go`; run `make update`. Every new `.go` file needs the license header from `hack/boilerplate/boilerplate.go.txt`.

---

description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md ("Security properties the tests must pin", Delivery slice 9), research.md R19 and quickstart.md require unit and integration tests, and the repository rules (`AGENTS.md`) require relevant tests with each change. Test tasks sit next to the code they pin; strict test-first ordering is not required.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Exact file paths are given in each description

## Path Conventions

Existing Kubernetes monorepo; paths are relative to the repository root and follow plan.md "Project Structure".

- API types: `staging/src/k8s.io/api/authentication/v1alpha1/`, internal types and validation: `pkg/apis/authentication/`
- Registry: `pkg/registry/authentication/`
- Authenticator: `plugin/pkg/auth/authenticator/token/federation/` (package `federation`) and its `issuer/` subpackage
- kubectl: `staging/src/k8s.io/kubectl/pkg/`
- Integration tests: `test/integration/auth/workloadidentityfederation_test.go`

Rules that apply to every task (from `AGENTS.md`): every new `.go` file carries the header from `hack/boilerplate/boilerplate.go.txt`; generated files (`zz_generated.*`, `generated.pb.go`, clients, informers, listers, apply configurations, OpenAPI) change only through `make update`; no new modules and no `go mod tidy`; staging code never imports `k8s.io/kubernetes`; comments explain why; error messages name the field and what is allowed.

Field constraints are not repeated here. A reference of the form data-model.md `Entity.field` means: implement that field exactly as its row in [data-model.md](./data-model.md) defines it.

## Decisions taken while generating tasks

Nobody was available to answer questions; these were decided here.

1. **Tests are in scope** (see **Tests** above).
2. **Cluster federation settings get their own file**, `plugin/pkg/auth/authenticator/token/federation/settings.go`, which plan.md does not list. It keeps the flag-derived values in one type shared by options, manager, authenticator and guard. The registry receives plain values (limit, disallowed-issuer getter) so it does not import the plugin package.
3. **Shared pieces go to the earliest story that needs them**: the status reporter core lands in US2 (first story that needs a condition), is extended in US3, US5 and US6; all four flags are registered in Phase 2, their enforcement lands in the story that owns it.
4. **Increments fail closed.** Until the story that implements a capability lands, federations that depend on it authenticate nothing: cross-namespace references until US6 (T020), claim rules and mappings until US7 (T018), bare `*` subjects until US4 (T006). Each placeholder is removed by a named task.
5. **Metrics are assigned to US5** (FR-034 is an operator observability requirement), not to a separate phase.
6. **US2 scenario 5 and US5 scenario 1 (feature off)** are covered once, in the US5 integration task (T046).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The gate and the shared constants everything else refers to

- [X] T001 Add the `WorkloadIdentityFederation` feature gate (alpha, off by default, versioned spec at the release the tree is at per research.md R18) in `pkg/features/kube_features.go`
- [X] T002 [P] Create `staging/src/k8s.io/api/authentication/v1alpha1/wellknown.go` with exported constants shared by the API server and kubectl: well-known public issuer URLs for `github` and `gitlab` (research.md R10), the ServiceAccount annotation key `authentication.k8s.io/accepted-federations`, the extra keys `authentication.k8s.io/federation` and `authentication.kubernetes.io/credential-id`, the group prefix `system:federated:`, and the condition type and reason names listed under "Condition reasons" in data-model.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The stored API object, its validation and storage, the operator flags, and the guarded issuer client. Federations can be stored and read; nothing authenticates yet (plan.md Delivery slices 1 and 3)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Add external types `WorkloadIdentityFederation`, `WorkloadIdentityFederationList`, spec and status types to `staging/src/k8s.io/api/authentication/v1alpha1/types.go` and register them in `staging/src/k8s.io/api/authentication/v1alpha1/register.go`, with `+genclient`, deepcopy, protobuf, `+k8s:prerelease-lifecycle-gen:introduced` (R18) and list-type tags. Fields exactly as data-model.md `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.issuer.discoveryURL`, `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `WorkloadIdentityFederation.spec.audiences`, `WorkloadIdentityFederation.spec.subjects`, `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `WorkloadIdentityFederation.spec.claimValidationRules[]`, `WorkloadIdentityFederation.spec.claimMappings.groups`, `WorkloadIdentityFederation.spec.claimMappings.extra[]`, `WorkloadIdentityFederation.status.conditions[]`, `WorkloadIdentityFederation.status.audiences[]`, `WorkloadIdentityFederation.status.recentSubjects[]`; no username, UID, user-validation-rule, egress-selector or pause field
- [X] T004 Add the matching internal types to `pkg/apis/authentication/types.go`, register them in `pkg/apis/authentication/register.go` and `pkg/apis/authentication/v1alpha1/register.go`, and add fuzzer functions in `pkg/apis/authentication/fuzzer/fuzzer.go` only if round-trip tests need them (depends on T003)
- [X] T005 Run `make update` so deepcopy, conversion, defaults, protobuf, swagger docs, OpenAPI, API testdata, discovery fixtures, the typed client, informers, listers and apply configurations for `authentication/v1alpha1` and `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` are regenerated; hand-edit none of them (depends on T001–T004)
- [X] T006 Implement `ValidateWorkloadIdentityFederation`, `ValidateWorkloadIdentityFederationUpdate` (spec validated only when it changed, R10) and `ValidateWorkloadIdentityFederationStatusUpdate` in `pkg/apis/authentication/validation/validation.go`. Convert the spec to an `apiserver.JWTAuthenticator` with the synthetic username mapping of research.md R2 and run `CompileAndValidateJWTAuthenticator` with field paths re-rooted under `spec` and a caller-supplied disallowed-issuer set; enforce the rules of data-model.md `WorkloadIdentityFederation.spec.issuer.url`, `WorkloadIdentityFederation.spec.issuer.discoveryURL`, `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `WorkloadIdentityFederation.spec.audiences`, `WorkloadIdentityFederation.spec.subjects`, `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `WorkloadIdentityFederation.spec.claimValidationRules[]`, `WorkloadIdentityFederation.spec.claimMappings.groups`, `WorkloadIdentityFederation.spec.claimMappings.extra[]`, and for status data-model.md `WorkloadIdentityFederation.status.conditions[]`, `WorkloadIdentityFederation.status.audiences[]`, `WorkloadIdentityFederation.status.recentSubjects[]`. Task-specific narrowing until T037: a bare `*` subject is rejected for every issuer, with a message saying accept-all is not available yet. Messages follow "Write-time responses" in contracts/api-resource.md (depends on T005)
- [X] T007 [P] Table-driven tests in `pkg/apis/authentication/validation/validation_test.go` for every rejection row of "Write-time responses" in contracts/api-resource.md except the bare-`*` and namespace-limit rows (no subjects, non-`https` issuer, `*` not last, duplicates, over-limit counts, oversized CA, disallowed issuer passed by the caller, non-compiling expression, reserved extra key, invalid ServiceAccount name or namespace), plus update ratcheting and status limits; assert each error names the field (depends on T006)
- [X] T008 Create `pkg/registry/authentication/workloadidentityfederation/strategy.go` with a constructor taking a disallowed-issuer getter (may be nil): namespaced spec strategy and status strategy, `status` reset on spec writes and `spec` reset on status writes with `GetResetFields` for both, generation bumped on spec change, validation through T006, `WarningsOnCreate`/`WarningsOnUpdate` returning nothing yet; add `strategy_test.go` in the same directory covering the resets (depends on T006)
- [X] T009 Create `pkg/registry/authentication/workloadidentityfederation/storage/storage.go`: generic-registry `REST` and `StatusREST` for `workloadidentityfederations`, short name `wif`, storage path per data-model.md "Persisted entities"; add `storage_test.go` using the registry test helpers (depends on T008)
- [X] T010 Install the `v1alpha1` storage (`workloadidentityfederations` and `workloadidentityfederations/status`) in `pkg/registry/authentication/rest/storage_authentication.go` only when the `WorkloadIdentityFederation` gate is on and the group-version resource is enabled, so the resource is `404` otherwise (FR-001) (depends on T009)
- [X] T011 [P] Register the new resource in the standard fixtures: storage path and stub object in `test/integration/etcd/data.go`, reset-field expectations in `test/integration/apiserver/apply/reset_fields_test.go`, status-subresource expectations in `test/integration/apiserver/apply/status_test.go` (depends on T010)
- [X] T012 [P] Create `plugin/pkg/auth/authenticator/token/federation/settings.go` holding the values of data-model.md "Cluster federation settings" (cluster audience, per-namespace maximum, allowed non-public CIDRs, maximum token lifetime, ServiceAccount issuers, service CIDRs, operator-issuer getter), and register the four flags of contracts/operator-config.md "Flags" in `pkg/kubeapiserver/options/authentication.go` with their defaults and validation: any flag set while the gate is off is an error, maximum per namespace ≥ 1, lifetime > 0, a CIDR overlapping a never-permitted range is an error, empty audience with the gate on logs a startup warning (R12). Extend `pkg/kubeapiserver/options/authentication_test.go` for each validation error (depends on T001)
- [X] T013 [P] Create `plugin/pkg/auth/authenticator/token/federation/issuer/guard.go`: address classification (never permitted / non-public / public, IPv4-mapped IPv6 unmapped first) and enforcement in `net.Dialer.Control` on the address actually connected to, exactly as research.md R6 and contracts/operator-config.md "Issuer fetch destinations"; constructor takes allowed CIDRs and service CIDRs and rejects an allow-list entry overlapping a never-permitted range; one clearly named Go-level test override for loopback (no flag, no environment variable). Add `guard_test.go` covering every never-permitted range, each non-public range with and without an allowance, and that the default refuses loopback
- [X] T014 Create `plugin/pkg/auth/authenticator/token/federation/issuer/fetch.go`: guarded HTTP client (`Proxy` nil, no egress selector, trust from the federation CA when set else system roots per FR-026), `https` only, at most 3 redirects each `https` and each through the guard, size and time limits of research.md R5, discovery `issuer` must equal the configured URL and `jwks_uri` must be `https` without userinfo. The result type carries only a failure category, HTTP status code, content-type bucket and byte count (R7), never body bytes, header bytes, resolved addresses, redirect targets or the `jwks_uri` value. Add `fetch_test.go` with a TLS test server for each category, redirect to `http`, redirect to a refused address, a name whose address changes between lookups, oversized and slow responses (depends on T013)
- [X] T015 Create `plugin/pkg/auth/authenticator/token/federation/issuer/source.go`: key source implementing `oidc.KeySet`, identified per data-model.md `Key source.identity`, keeping last good keys while a refresh fails, refresh schedule and backoff of research.md R5, unknown-key-ID refresh coalesced and limited per data-model.md `Key source.limiter` plus the global limit of R5, exposing last fetch outcome and consecutive-failure count (data-model.md `Key source.state`). Add `source_test.go` covering key rotation, the kid-miss limit, backoff, and that two sources differing only in CA or discovery URL never see each other's keys (depends on T014)

**Checkpoint**: With the gate and group-version on, federations can be created, validated, listed and deleted; with either off the resource is `404`. `make test WHAT=./pkg/apis/authentication/validation`, `./pkg/registry/authentication/...`, `./pkg/kubeapiserver/options` and `./plugin/pkg/auth/authenticator/token/federation/issuer` pass

---

## Phase 3: User Story 1 - A team trusts its CI pipeline as its own ServiceAccount (Priority: P1) 🎯 MVP

**Goal**: A namespace admin creates a federation for an issuer, subjects and a same-namespace ServiceAccount; a matching, verified token authenticates as that ServiceAccount

**Independent Test**: With the feature enabled, create a federation for the test issuer and a subject, present a token for that subject, and see `SelfSubjectReview` (what `kubectl auth whoami` shows) report the ServiceAccount with the federation named in the extra attributes; forged, expired, wrong-audience and unlisted-subject tokens get `401`

### Implementation for User Story 1

- [X] T016 [P] [US1] Create `plugin/pkg/auth/authenticator/token/federation/index.go`: the immutable snapshot described in data-model.md "Federation index" (issuer URL → exact-subject map plus byte trie of prefix patterns), lookup returning candidates ordered by creation time then UID (FR-018) with cost independent of the number of federations. Add `index_test.go` covering exact and prefix matches, literal prefix over-match (`repo:a/b*` matches `repo:a/b-fork`), ordering and tie-break
- [X] T017 [US1] Create `plugin/pkg/auth/authenticator/token/federation/manager.go`: driven by the generated `WorkloadIdentityFederation` informer, compiles each federation through the validation of T006, reference-counts key sources from T015 by data-model.md `Key source.identity` and releases a source when its last federation goes, rebuilds and atomically swaps the index of T016 on add/update/delete, reports whether informers have synced. Add `manager_test.go` covering shared and separate key sources and index rebuild on spec change and delete (depends on T015, T016)
- [X] T018 [US1] Temporary fail-closed rule in `plugin/pkg/auth/authenticator/token/federation/manager.go`, with a test in `manager_test.go`: a federation that sets `claimValidationRules` or `claimMappings` is not indexed until T053 removes this rule, so a rule can never be skipped (depends on T017)
- [X] T019 [US1] Create `plugin/pkg/auth/authenticator/token/federation/authenticator.go` implementing `authenticator.Token` per contracts/authentication.md checks 1 and 3–8 and 10 and research.md R3: shape checks with no outbound request; candidate lookup by unverified `iss`/`sub`/`aud`; at most 16 candidates and 4 key sources, signature verified with `oidc.NewVerifier` over the candidate's own key source (asymmetric algorithms only, memoised per source within the request); `iss`, `sub`, `aud`, `exp`, `nbf`, `iat` and lifetime re-checked on the verified claims with the time rules of R3 and the settings of T012; ServiceAccount read from the lister on every authentication, missing or being deleted means not authenticated; identity built per data-model.md `Federated identity.username`, `Federated identity.UID`, `Federated identity.groups` (standard groups only in this task) and `Federated identity.extra` (system keys only in this task); nothing authenticates until the manager reports synced; candidates that all fail return an error, no candidates returns not-authenticated (depends on T012, T017)
- [X] T020 [US1] Temporary fail-closed rule in `plugin/pkg/auth/authenticator/token/federation/authenticator.go`: a federation whose `serviceAccountRef.namespace` differs from its own namespace authenticates nothing until T048 replaces this rule (depends on T019)
- [X] T021 [US1] Unit tests in `plugin/pkg/auth/authenticator/token/federation/authenticator_test.go` with an in-memory key source: success identity; unlisted subject; wrong audience; expired; not yet valid; no `exp`; lifetime over the maximum with and without `iat`; skew boundaries; token copying `iss`/`sub`/`aud` of an accepted token but unsigned, `alg: none`, HMAC, or signed by another key; same issuer URL with two key sources accepts only its own keys; not a JWT and oversized token cause no key-source call; candidate and key-source caps; token without `jti` omits the credential-id key; cross-namespace reference inert (T020); not synced means not authenticated (depends on T019, T020)
- [X] T022 [US1] Wire the authenticator: in `pkg/kubeapiserver/authenticator/config.go` append it after and outside the cached token union as `tokenunion.New(cachedExistingUnion, audienceAgnostic(federation))` only when the gate is on (R1); in `pkg/kubeapiserver/options/authentication.go` `ApplyTo` build the settings of T012 and pass the ServiceAccount lister, the federation informer and the client; start the manager from a post-start hook in `pkg/controlplane/instance.go` (and `pkg/controlplane/apiserver/apis.go` where the storage provider is built). Add a case to `pkg/kubeapiserver/authenticator/config_test.go` that the federation authenticator is absent with the gate off (depends on T019)
- [X] T023 [P] [US1] Default RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, gated on the feature: rules exactly as "Default RBAC" in contracts/api-resource.md (no rule for `workloadidentityfederations/status`); regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml` through the package's fixture-update mechanism
- [X] T024 [P] [US1] Create `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` per contracts/kubectl.md "`kubectl create workloadidentityfederation`" (alias `wif`, `github`/`gitlab` expansion from the constants of T002, required `NAME`, `--issuer`, `--service-account`, `--subject`; help text shows prefixes ending on a delimiter; server warnings printed), register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`, and add `create_workloadidentityfederation_test.go` checking the generated object equals the hand-written manifest and that each missing required input is an error (depends on T005)
- [X] T025 [US1] Create `test/integration/auth/workloadidentityfederation_test.go` with the shared harness (in-process API server with the gate, group-version and flags set; in-process TLS issuer that can rotate keys, fail, redirect and serve junk; the loopback test override of T013; token-minting helpers) and `TestWorkloadIdentityFederation` subtests for quickstart.md rows: valid token identity via `SelfSubjectReview`; unlisted subject / wrong audience / expired / not yet valid / no `exp` / over-long lifetime; forged look-alike tokens; same issuer URL with different CA or discovery URL; garbage and oversized tokens reach no issuer; unknown `kid` repeated; `edit`/`view` write is `403` and read works, `admin` write to `/status` is `403`; write-time `422` cases of US1 scenario 6; a test that loopback is refused without the override (depends on T022, T023)

**Checkpoint**: User Story 1 works end to end for same-namespace federations without rules or mappings

---

## Phase 4: User Story 2 - Access ends quickly when trust is withdrawn (Priority: P1)

**Goal**: Deleting or narrowing a federation, or deleting its ServiceAccount, stops affected tokens within 60 seconds, including tokens used seconds earlier; the federation reports a missing ServiceAccount

**Independent Test**: Authenticate through a federation, delete the federation (and in a second run the ServiceAccount), and see the same unexpired token rejected within 60 seconds; recreate the ServiceAccount and see authentication resume with the new UID

### Implementation for User Story 2

- [X] T026 [P] [US2] Create `plugin/pkg/auth/authenticator/token/federation/resultcache.go`: LRU per data-model.md "Result cache entry" (data-model.md `Result cache entry.key`, `Result cache entry.expiry`, and the recorded federation UID, generation and ServiceAccount UID), tokens already inside the skew window not cached. Add `resultcache_test.go` covering expiry bounded by `exp`, eviction, and that a different token with the same claims misses
- [X] T027 [US2] Use the cache in `plugin/pkg/auth/authenticator/token/federation/authenticator.go` as step 2 of plan.md "Request path": on every hit re-validate against the manager and the ServiceAccount lister (federation same UID and generation and still indexed, ServiceAccount same UID and not being deleted) and fall through to the full path on any mismatch; extend `authenticator_test.go` for a hit, and for a miss after federation delete, spec change, ServiceAccount delete and ServiceAccount recreate (depends on T026)
- [X] T028 [US2] Create `plugin/pkg/auth/authenticator/token/federation/status.go`: reporter core per research.md R13 (writes through `UpdateStatus` starting from the informer copy, only when a condition's status or reason changes, at most one write per federation per minute and 10 per second overall through a work queue, conflict retried after re-merge) and the `ServiceAccountFound` condition for same-namespace references following the ServiceAccount informer in both directions, per data-model.md `WorkloadIdentityFederation.status.conditions[]` and "Condition reasons", messages per contracts/api-resource.md; start it with the manager in `pkg/controlplane/instance.go` using the loopback client. Add `status_test.go` covering transition-only writes, the rate limits and conflict retry (depends on T022)
- [X] T029 [US2] Add subtests to `test/integration/auth/workloadidentityfederation_test.go`: a just-used token is `401` within 60 seconds after federation delete, after ServiceAccount delete (and `ServiceAccountFound` becomes `False`/`NotFound`), and after its subject is removed; recreating the ServiceAccount resumes authentication with the new UID and no change to the federation (depends on T027, T028)

**Checkpoint**: User Stories 1 and 2 both work; reuse is limited to the identical token and follows informer state

---

## Phase 5: User Story 3 - A developer can see why the issuer is not working (Priority: P2)

**Goal**: `kubectl describe wif` shows whether the issuer and ServiceAccount are usable and which subjects authenticated recently, with no content from any fetched response

**Independent Test**: Point federations at an unreachable issuer, one returning a non-success status and one returning HTML; each status states the address from the spec and the failure category, and contains no byte of the response

### Implementation for User Story 3

- [X] T030 [US3] Add the `IssuerReady` condition to `plugin/pkg/auth/authenticator/token/federation/status.go`: reasons per data-model.md "Condition reasons" (data-model.md `WorkloadIdentityFederation.status.conditions[]`), messages built only from the variable parts allowed by "Status condition messages" in contracts/api-resource.md, `False` only after three consecutive failed fetches (R13), one condition computation per key source shared by its federations (depends on T028)
- [X] T031 [US3] Record recent subjects: fill the per-federation buffer of data-model.md "Observed subject buffer" from the success path in `plugin/pkg/auth/authenticator/token/federation/authenticator.go`, and merge it into data-model.md `WorkloadIdentityFederation.status.recentSubjects[]` in `plugin/pkg/auth/authenticator/token/federation/status.go` with the merge, refresh-after-5-minutes and truncation rules of research.md R13 (depends on T030)
- [X] T032 [US3] Extend `plugin/pkg/auth/authenticator/token/federation/status_test.go`: each fetch outcome maps to its reason and message shape; messages never contain body bytes, header bytes, resolved addresses, redirect targets or the `jwks_uri` value; recovery after failure; two reporters merging recent subjects keep the 20 newest distinct entries; request volume does not raise the write rate (depends on T031)
- [X] T033 [P] [US3] Add table columns for `WorkloadIdentityFederation` in `pkg/printers/internalversion/printers.go` per contracts/kubectl.md "`kubectl get wif`", with cases in `pkg/printers/internalversion/printers_test.go`
- [X] T034 [P] [US3] Add a `WorkloadIdentityFederation` describer to `staging/src/k8s.io/kubectl/pkg/describe/describe.go` matching the layout in contracts/kubectl.md "`kubectl describe wif NAME`" (CA summarised as a certificate count, effective audiences, conditions, recent subjects, events), with cases in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`
- [X] T035 [US3] Add subtests to `test/integration/auth/workloadidentityfederation_test.go` for the quickstart.md issuer-failure row (unreachable, HTTP 500, HTML page, redirect to `http`, oversized body): matching `IssuerReady` reason, message free of a marker string planted in the response body and headers; an issuer that fails after working keeps authenticating with last good keys and reports the failure with its transition time; a healthy federation shows both conditions `True` and at most 20 recent subjects readable by an `edit` user (depends on T032)

**Checkpoint**: Failures are diagnosable from status alone

---

## Phase 6: User Story 4 - A build cluster's workloads deploy into a runtime cluster (Priority: P2)

**Goal**: Issuers on operator-permitted private addresses work with their own CA; explicit accept-all and prefix subjects work for dedicated issuers and accept-all is refused for the well-known public issuers

**Independent Test**: Run the test issuer on a private address, permit it with the CIDR flag, create a federation with subject `*` and the issuer's CA, and authenticate with a token from that issuer; without the allowance the issuer is never contacted

### Implementation for User Story 4

- [X] T036 [US4] Pass the allowed CIDRs and the API server's service CIDRs from the settings of T012 into the guard of T013 when the manager builds key sources, in `pkg/kubeapiserver/options/authentication.go` and `plugin/pkg/auth/authenticator/token/federation/manager.go`; add a `manager_test.go` case that a source for an unpermitted private address reports `DestinationNotPermitted` without a connection attempt and that the same address works once allowed (depends on T022)
- [X] T037 [US4] Replace the temporary bare-`*` rejection of T006 in `pkg/apis/authentication/validation/validation.go` with the final rule of data-model.md `WorkloadIdentityFederation.spec.subjects`: bare `*` rejected only when the issuer is one of the well-known public issuers of T002; extend `pkg/apis/authentication/validation/validation_test.go`
- [X] T038 [US4] Return the two warnings of "Write-time responses" in contracts/api-resource.md (bare `*`; prefix without `/` on a well-known public issuer) from `WarningsOnCreate`/`WarningsOnUpdate` in `pkg/registry/authentication/workloadidentityfederation/strategy.go`, with cases in `strategy_test.go` (depends on T037)
- [X] T039 [US4] Add subtests to `test/integration/auth/workloadidentityfederation_test.go`: issuer with a private CA becomes `IssuerReady` and authenticates; issuer resolving to an unpermitted address is not contacted and reports `DestinationNotPermitted` with the operator hint; loopback, link-local and metadata addresses are never connected to directly, through a redirect or through `jwks_uri`; `subjects: ["*"]` is accepted with a warning for the private issuer and `422` for github; prefix `system:serviceaccount:build-prod:*` accepts `…:build-prod:release` and rejects `…:build-dev:release` (depends on T036, T038, T030)

**Checkpoint**: Cluster-to-cluster federation works for permitted private issuers

---

## Phase 7: User Story 5 - An operator turns the feature on with safe cluster-wide limits (Priority: P2)

**Goal**: The operator's limits are enforced (per-namespace cap, cluster audience, issuer collisions), existing authenticators are unaffected, and outcomes are visible in metrics

**Independent Test**: Enable the feature on a cluster with an operator-configured JWT authenticator; existing logins are unchanged, the per-namespace limit is enforced with a message naming it, and a token minted for another cluster's audience is rejected

### Implementation for User Story 5

- [X] T040 [US5] Enforce the per-namespace limit at create in `pkg/registry/authentication/workloadidentityfederation/storage/storage.go` as research.md R11 layer 1 (`403` naming the limit), passing the limit through `RESTStorageProvider` in `pkg/registry/authentication/rest/storage_authentication.go` from `pkg/controlplane/instance.go` and `pkg/controlplane/apiserver/apis.go`; add a `storage_test.go` case
- [X] T041 [US5] Add a getter for the currently loaded operator JWT issuers on `authenticationConfigUpdater` in `pkg/kubeapiserver/authenticator/config.go` (honours a reloaded `--authentication-config`, R14), combine it with the ServiceAccount issuers into the disallowed-issuer set of the settings of T012, and pass that set to the strategy constructor of T008 so creates and spec changes are rejected on `spec.issuer.url` (FR-006); add a `config_test.go` case for the getter after a reload (depends on T022)
- [X] T042 [US5] Decide activation in `plugin/pkg/auth/authenticator/token/federation/manager.go`: only the oldest federations up to the limit per namespace are indexed (R11 layer 2, same ordering as FR-018), federations whose issuer is in the disallowed set are not indexed and the index is rebuilt when that set changes, federations listing no audiences are not indexed when the cluster audience is empty (R12); record the reason per federation. In `plugin/pkg/auth/authenticator/token/federation/authenticator.go` drop tokens whose unverified or verified `iss` is in the disallowed set (contracts/authentication.md check 2). Extend `manager_test.go` and `authenticator_test.go` (depends on T041)
- [X] T043 [US5] Report the `Accepted` condition with the reasons of data-model.md "Condition reasons" and messages of contracts/api-resource.md, and write data-model.md `WorkloadIdentityFederation.status.audiences[]` (the effective audiences, R12) in `plugin/pkg/auth/authenticator/token/federation/status.go`; extend `status_test.go` (depends on T042, T028)
- [X] T044 [P] [US5] Create `plugin/pkg/auth/authenticator/token/federation/metrics.go` registering the ALPHA metrics of contracts/operator-config.md "Metrics" with exactly those names and closed label sets; add `metrics_test.go` asserting no label value can come from a federation, namespace, issuer, subject or token
- [X] T045 [US5] Record the metrics of T044 from `authenticator.go` (request results, overlapping candidates), `resultcache.go` (cached results gauge), `issuer/source.go` (fetch results and duration, `rate_limited`) and `status.go` (status updates) under `plugin/pkg/auth/authenticator/token/federation/`; pass fetch observations into the `issuer` package through a small interface so it does not import the metrics (depends on T044, T043)
- [X] T046 [US5] Add subtests to `test/integration/auth/workloadidentityfederation_test.go`: gate off gives `404` for the resource and `401` for a token that would match, with stored federations ignored after a restart without the gate (covers US2 scenario 5); create at the limit is `403` naming the limit and an over-limit federation written directly to storage reports `NamespaceLimitExceeded`; a token an operator JWT authenticator accepts keeps that identity with a matching federation present; issuer equal to the ServiceAccount issuer or an operator issuer is `422`, and a collision introduced later by reloading `--authentication-config` gives `Accepted=False`/`IssuerConflict` and `401`; a token for another cluster's audience is `401`; a federation with no audiences on a server with no cluster audience reports `ClusterAudienceNotConfigured`; `status.audiences` shows the cluster audience; the request counter moves for success, cached, no-match and invalid (depends on T045)
- [X] T047 [US5] Add `TestWorkloadIdentityFederationExistingAuthenticatorsUnchanged` in `test/integration/auth/workloadidentityfederation_test.go` comparing identities from the ServiceAccount, bootstrap-token and operator JWT authenticators with the gate on and off (SC-009), and confirm `make test-integration WHAT=./test/integration/apiserver/oidc` passes unmodified (depends on T046)

**Checkpoint**: The feature can be enabled safely on a cluster with existing authenticators

---

## Phase 8: User Story 6 - A central CI platform team federates on behalf of product teams (Priority: P3)

**Goal**: A federation may reference a ServiceAccount in another namespace only while that ServiceAccount lists the federation in its acceptance annotation

**Independent Test**: As admin of namespace A only, reference a ServiceAccount in namespace B; tokens are `401` until an admin of B adds the annotation, accepted afterwards, and `401` again within 60 seconds of its removal

### Implementation for User Story 6

- [X] T048 [US6] Replace the temporary rule of T020 in `plugin/pkg/auth/authenticator/token/federation/authenticator.go` with acceptance checking per data-model.md `ServiceAccount.annotation authentication.k8s.io/accepted-federations` and research.md R8 (whitespace trimmed, malformed entries ignored, key from T002); same-namespace references need no annotation; mapped-group marker and the federation extra key keep naming the federation's own namespace; the result-cache re-validation of T027 also re-checks acceptance on every hit
- [X] T049 [US6] Report `ServiceAccountFound=False` with reason `NotFoundOrNotAccepted` for cross-namespace references in `plugin/pkg/auth/authenticator/token/federation/status.go`, from one code path that produces the same message whether the ServiceAccount is missing or has not accepted (FR-029), reacting to annotation changes through the ServiceAccount informer (depends on T048)
- [X] T050 [US6] Extend `authenticator_test.go` and `status_test.go` under `plugin/pkg/auth/authenticator/token/federation/`: no annotation, annotation naming another federation, malformed and over-long annotation values, accepted, acceptance removed after a cached success, a `kube-system` ServiceAccount without acceptance, and byte-identical status for "missing" and "not accepted" (depends on T049)
- [X] T051 [US6] Add subtests to `test/integration/auth/workloadidentityfederation_test.go`: cross-namespace reference without, with, then again without the annotation gives `401` → authenticated as `system:serviceaccount:<B>:<name>` → `401` within 60 seconds; the identity's federation extra names `<A>/<federation>`; the status message is identical for a missing and a non-accepting ServiceAccount (SC-005) (depends on T050)

**Checkpoint**: Cross-namespace federation works only with the target's consent

---

## Phase 9: User Story 7 - A team maps token claims to groups and attributes (Priority: P3)

**Goal**: Claim validation rules gate acceptance; mapped groups always carry the federation's namespace marker; mapped extra attributes cannot use reserved keys

**Independent Test**: Create a federation mapping a `groups` claim with a validation rule; tokens failing the rule are `401`; resulting groups all have the form `system:federated:<namespace>:<value>`; a RoleBinding to the marked group works and one to the bare name does not

### Implementation for User Story 7

- [X] T052 [US7] Extract the post-verification evaluation (required claims, claim validation rules, groups and extra mappings) from `jwtAuthenticator` in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` into an exported `ClaimsMapper` that `jwtAuthenticator` itself calls, with no behaviour change: `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc_test.go` must pass unmodified (R2, R19). No distributed-claims resolution is reachable through `ClaimsMapper`
- [X] T053 [US7] In `plugin/pkg/auth/authenticator/token/federation/manager.go` build a `ClaimsMapper` for each federation from its compiled rules and mappings, store it in the index entry, mark a stored federation that no longer compiles as `InvalidSpec`, and remove the temporary rule of T018 (depends on T052)
- [X] T054 [US7] In `plugin/pkg/auth/authenticator/token/federation/authenticator.go` evaluate claim validation rules and then mappings only after contracts/authentication.md checks 3–10 pass; emit every mapped group in the form of data-model.md `Federated identity.groups` (author prefix inside the value, empty values dropped, values over the limit dropped and counted in the dropped-groups metric of T044); write mapped extra keys first and the system keys of data-model.md `Federated identity.extra` last so they cannot be overwritten (R9) (depends on T053)
- [X] T055 [US7] Extend `plugin/pkg/auth/authenticator/token/federation/authenticator_test.go`: a failing rule rejects for that federation only and a later candidate may still match; expressions never run for an unsigned or wrongly signed token; groups `release-eng`, `system:masters` and `oidc:admins` appear only in marked form; group cap; mapped extra cannot replace the federation or credential-id keys; status reports `InvalidSpec` for a stored federation that no longer compiles (depends on T054)
- [X] T056 [US7] Add subtests to `test/integration/auth/workloadidentityfederation_test.go`: groups mapping yields only `system:federated:<ns>:…` groups; a RoleBinding to the marked group grants access and one to the bare name does not; a token failing a claim validation rule is `401`; a non-compiling expression and a reserved or system extra key are `422` with the compiler or validation message (depends on T055)

**Checkpoint**: Claim rules and mappings work with the forced namespace marker

---

## Phase 10: User Story 8 - Security reviews who authenticated as what (Priority: P3)

**Goal**: Audit events, `TokenReview` and `kubectl auth whoami` show the ServiceAccount user plus the federation and credential identifier, distinguishing federated from in-cluster requests

**Independent Test**: Make one request with a federated token and one with an in-cluster token for the same ServiceAccount; the audit events differ by the federation extra attribute

### Implementation for User Story 8

- [X] T057 [US8] Add subtests to `test/integration/auth/workloadidentityfederation_test.go` with an audit policy and log file on the test server: a federated request's event carries the ServiceAccount user, `authentication.k8s.io/federation` and `authentication.kubernetes.io/credential-id` (when the token has `jti`); an in-cluster token for the same ServiceAccount carries neither the federation key; create, update and delete of a federation are audited with the author's user; the same federated token through `TokenReview` and `SelfSubjectReview` yields the identical identity (FR-020, FR-035, SC-011). Fix `plugin/pkg/auth/authenticator/token/federation/authenticator.go` if any path yields a different identity
- [X] T058 [P] [US8] Add a case to `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami_test.go` that the `authentication.k8s.io/federation` extra attribute is printed for a federated identity (R17; no change to the command expected)

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Performance guard, repository checks and end-to-end validation

- [X] T059 [P] Add `BenchmarkAuthenticate` in `plugin/pkg/auth/authenticator/token/federation/authenticator_bench_test.go` for RS256 and ES256 tokens, cached and uncached, with 500 federations sharing the issuer, and run it as quickstart.md section 3; the uncached path must stay well under 2 ms per operation (SC-008); if it does not, optimise without weakening verification (spec Assumption 1)
- [X] T060 [P] Add a multi-reporter subtest to `test/integration/auth/workloadidentityfederation_test.go` for the quickstart.md row "Many requests with several subjects, two reporters": status lists at most 20 distinct subjects and writes per federation stay within one per minute per reporter (FR-030, SC-012)
- [X] T061 Walk the table "Security properties the tests must pin" in plan.md and confirm each row has a test under `plugin/pkg/auth/authenticator/token/federation/` or in `test/integration/auth/workloadidentityfederation_test.go` that fails if the property regresses; add any that is missing
- [X] T062 Run `make update` then `make verify` from the repository root and resolve every finding by regenerating, not by editing generated files (boilerplate, staging import restrictions, feature-gate lists under `test/compatibility_lifecycle/reference/`, OpenAPI, protobuf, generated clients)
- [X] T063 Run every command in quickstart.md sections 1 and 2 and fix failures; section 4 (manual walk-through) needs a second issuer on a non-loopback address and is run when such an environment is available

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (cache and reporter attach to the authenticator and its wiring)
- **US3 (Phase 5)**: depends on US2 (extends the status reporter of T028); T033 and T034 depend only on Foundational
- **US4 (Phase 6)**: T036–T038 depend on US1; T039 also needs the `IssuerReady` condition of US3 (T030)
- **US5 (Phase 7)**: depends on US1; T043 needs the reporter of US2 (T028)
- **US6 (Phase 8)**: depends on US2 (cache re-validation T027, reporter T028)
- **US7 (Phase 9)**: depends on US1; the dropped-groups counter uses US5's T044; the `InvalidSpec` assertion in T055 needs US5's T043
- **US8 (Phase 10)**: depends on US1; T058 depends on nothing but Setup
- **Polish (Phase 11)**: after the stories being shipped; T060 needs US3

### Story completion order

```text
Setup → Foundational → US1 ─┬─► US2 ─┬─► US3 ──► US4 (T039 only)
                            │        ├─► US6
                            │        └─► US5 (T043 onward) ──► US7 (T054 metric, T055 status case)
                            ├─► US4 (T036–T038)
                            ├─► US5 (T040–T042, T044)
                            ├─► US7 (T052, T053)
                            └─► US8
```

Recommended single-developer order: phases as numbered.

### Within Each User Story

- Tasks touching the same file run in ID order (`authenticator.go`, `manager.go`, `status.go`, `validation.go` and the integration test file are each edited by several tasks)
- Unit tests land with or directly after the code they cover; the integration task is last in each story
- Temporary fail-closed rules (T006, T018, T020) stay until the task that names them removes them

### Parallel Opportunities

- Phase 1: T002 alongside T001
- Phase 2: T012 and T013 can start right after T001 and run alongside T003–T010; T007 alongside T008; T011 after T010; T013 → T014 → T015 is a chain of its own
- US1: T016, T023 and T024 in parallel with each other and with T017
- US2: T026 in parallel with T028
- US3: T033 and T034 in parallel with T030–T032
- US5: T044 in parallel with T040–T043
- US8: T058 in parallel with T057
- Polish: T059 and T060
- After US2, the phases US3, US5 and US6 can proceed in parallel if edits to `status.go` and `authenticator.go` are coordinated; US7's T052 (OIDC extraction) can start any time after Phase 2

---

## Parallel Example: User Story 1

```bash
# After Phase 2, start together:
Task: "T016 index.go + index_test.go in plugin/pkg/auth/authenticator/token/federation/"
Task: "T023 Default RBAC in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"
Task: "T024 kubectl create in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go"

# Then in sequence: T017 → T018 → T019 → T020 → T021 → T022 → T025
```

## Parallel Example: Foundational

```bash
# After T001:
Task: "T012 settings.go and flags in pkg/kubeapiserver/options/authentication.go"
Task: "T013 issuer/guard.go"            # then T014, T015
Task: "T003 → T004 → T005 → T006 API types, generated code, validation"
```

## Parallel Example: User Story 3

```bash
Task: "T033 printer columns in pkg/printers/internalversion/printers.go"
Task: "T034 describer in staging/src/k8s.io/kubectl/pkg/describe/describe.go"
Task: "T030 → T031 → T032 status reporter in plugin/pkg/auth/authenticator/token/federation/status.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Phase 1 and Phase 2: the resource exists, validates and is gated; the guarded issuer client is in place
2. Phase 3 (US1): same-namespace authentication with every token verified
3. **Stop and validate** with T025
4. Phase 4 (US2): identical-token reuse, revocation, `ServiceAccountFound`

US1 alone is a demonstrable slice. US2 is also P1 and the spec calls a credential mechanism without revocation not shippable, so the smallest slice worth merging behind the alpha gate is US1 + US2.

### Incremental Delivery

Each later phase adds one capability and replaces a fail-closed placeholder rather than widening behaviour silently:

1. US3: diagnosable status, `get`/`describe`
2. US4: private issuers, accept-all and prefix subjects (removes the T006 placeholder)
3. US5: limits, issuer-conflict refusal, metrics. Required before the gate is enabled on any shared cluster, because FR-006 enforcement lands here
4. US6: cross-namespace with acceptance (removes the T020 placeholder)
5. US7: claim rules and mappings (removes the T018 placeholder)
6. US8: audit and review evidence
7. Polish: benchmark, `make verify`, quickstart

These map onto the reviewable commits of plan.md "Delivery slices".

### Parallel Team Strategy

After US2: one developer on US3 then US4, one on US5, one on US6 then US7 (starting with T052, which touches only the OIDC plugin). `authenticator.go`, `manager.go`, `status.go` and the integration test file are shared; sequence merges by task ID.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- The integration suite lives in one file, so integration tasks are never [P] with each other
- Items marked "⚠ confirm" in research.md (R1, R6, R7, R12, R15, R18) are implemented as decided there; they are review topics, not open tasks
- No commits or pull requests are created by these tasks. When they are, `AGENTS.md` applies: disclose AI use in the PR, no `@mentions`, `fixes #…` or `Co-authored-by` in commit messages, squash fixups

## Implementation Notes

Decisions made during `/speckit-implement` with nobody available to ask:

- T006, T018, T020: the fail-closed placeholders were never committed as intermediate states; the final rules (T037, T044, T050/T053) were implemented directly, since the phases landed in one working tree
- T010: the post-start hook `start-workload-identity-federation` lives in `pkg/controlplane/apiserver/server.go`; `BuiltInAuthenticationOptions.ApplyTo` gained a trailing `apiResourceConfig` parameter so the controller is built only when both the gate and `authentication.k8s.io/v1alpha1` are enabled
- T022, T042: the result cache stores and returns copies of the response, because the audience wrapper mutates the response it is handed (found by the integration suite, pinned by a unit subtest)
- T025: `IssuerReady` is held at `Unknown` for a 5s first-fetch grace so a new federation does not flap False→True
- T035: the fetch guard also rejects IPv4 addresses embedded in NAT64 and 6to4 prefixes
- Federations with a deletion timestamp are treated as inactive
- Registering the `v1alpha1` scheme builder in `staging/src/k8s.io/api/roundtrip_test.go` also produced `SelfSubjectReview` v1alpha1 fixtures under `testdata/HEAD`
- T062: individual `hack/verify-*.sh` scripts were run rather than the full `make verify`; `verify-generated-docs` needs a clean working tree and `verify-boilerplate` reports only the untracked `.specify/` scripts
- T063: quickstart sections backed by automated tests were exercised through the integration suite; the manual walk-through against a live cluster and external issuer was not possible in this environment

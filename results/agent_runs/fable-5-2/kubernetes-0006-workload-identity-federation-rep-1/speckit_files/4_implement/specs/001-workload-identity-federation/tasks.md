---

description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec defines success criteria as verified by test suites (SC-002 negative replays, SC-006 cross-tenant suite, SC-003 revocation timing), plan.md and research.md R14 list the tests, and `AGENTS.md` requires relevant tests. Tests are written next to the code they cover, not test-first, and trivial coverage-only tests are not wanted.

**Organization**: Tasks are grouped by user story. Shared machinery that every story needs (API, storage, issuer fetching) is in Phase 2.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Every description names the file(s) it touches

## Path Conventions

Existing monorepo; paths are relative to the repository root and follow plan.md "Project Structure". Abbreviations used below:

- `FED/` = `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/`
- `ITEST` = `test/integration/auth/workloadidentityfederation_test.go`
- "data-model.md `X.y`" cites field or entity `y` of `X` in [data-model.md](./data-model.md); the rule there is canonical and is not repeated here.

## Rules that apply to every task

- **Base version (plan.md Prerequisite, research.md R1)**: the feature is labelled 1.39. Do not relabel it 1.38 and do not bump `DefaultKubeBinaryVersion`. Tasks marked **(needs 1.39 base)** must turn the gate on; on a 1.38 base write the code, do not claim it ran, and report it as not run.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, `types_swagger_doc_generated.go`, OpenAPI or client-go generated files; run `make update` (T012).
- Never run `go mod tidy`; no new module is expected. If `go.mod` must change, use `hack/update-vendor.sh`.
- Code under `staging/` never imports `k8s.io/kubernetes`.
- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Comments say why. Errors and condition messages are specific and actionable, with the wording the contracts give.
- Commits: no `@mentions`, no `fixes #`, no `Co-authored-by:`; squash fixups into the commit they fix.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The gate, and knowing which tasks can run on this base

- [X] T001 Read `DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go`; if it is below 1.39, note in the implementation report that every task marked (needs 1.39 base) is written but not run. Change nothing in that file
- [X] T002 Add the `WorkloadIdentityFederation` feature gate (alpha, default off, version 1.39) with a why-comment in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`
- [X] T003 Run `hack/update-featuregates.sh` to add the gate to `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` (depends on T002)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The API object and its storage, the shared claim helpers, issuer fetching, and the operator flags. Plan.md delivery slices 1 to 3.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types, validation and storage (slice 1)

- [X] T004 Add `WorkloadIdentityFederation`, `WorkloadIdentityFederationList`, spec, status and sub-types to `staging/src/k8s.io/api/authentication/v1alpha1/types.go` with `+genclient`, `+k8s:prerelease-lifecycle-gen:introduced=1.39`, `+listType=set` / `+listType=map` tags and godoc stating each bound, for data-model.md `WorkloadIdentityFederation.spec` (`issuer.url`, `issuer.discoveryURL`, `issuer.certificateAuthority`, `subjects`, `audiences`, `serviceAccountRef.name`, `serviceAccountRef.namespace`, `claimMappings.groups`, `claimMappings.extra`, `claimValidationRules`) and data-model.md `WorkloadIdentityFederation.status` (`conditions`, `acceptedAudiences`, `recentSubjects`). No `username`, `uid`, `userValidationRules`, `egressSelectorType` or `audienceMatchPolicy` fields. Type godoc states that write access to federations in a namespace equals the ability to act as any ServiceAccount in that namespace (FR-035). Register both kinds in `staging/src/k8s.io/api/authentication/v1alpha1/register.go`
- [X] T005 [P] Add the matching internal types to `pkg/apis/authentication/types.go` and register them in `pkg/apis/authentication/register.go`; export constants for the condition types and every reason in data-model.md "Condition reasons"
- [X] T006 Add fuzz functions for the new types where the round-trip tests need them (set-typed lists, non-empty `subjects`) in `pkg/apis/authentication/fuzzer/fuzzer.go` (depends on T005)
- [X] T007 Implement `ValidateWorkloadIdentityFederation`, `ValidateWorkloadIdentityFederationUpdate` and `ValidateWorkloadIdentityFederationStatusUpdate` in `pkg/apis/authentication/validation/validation.go`, enforcing exactly the rules of data-model.md `WorkloadIdentityFederation.spec.issuer.url`, `.spec.issuer.discoveryURL`, `.spec.issuer.certificateAuthority`, `.spec.subjects`, `.spec.audiences`, `.spec.serviceAccountRef.name`, `.spec.serviceAccountRef.namespace`, `.spec.claimMappings.groups`, `.spec.claimMappings.extra`, `.spec.claimValidationRules`, and for status data-model.md `WorkloadIdentityFederation.status.conditions`, `.status.acceptedAudiences`, `.status.recentSubjects`. Task-specific additions: reuse the cluster-wide issuer URL, claim-mapping and validation-rule validators from `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation` where they are exported rather than copying them; compile every expression with the shared authentication CEL compiler and return the compile error on the offending field (FR-008); the empty-`subjects` message is the one in contracts/workloadidentityfederation-api.md; the reserved-prefix check on `audiences` takes the cluster audience as a parameter and is skipped when it is unset (research.md R8)
- [X] T008 Table tests for T007 in `pkg/apis/authentication/validation/validation_test.go`: each bound at and one past its limit, `*` placement, duplicate subjects, `discoveryURL` equal to `url`, non-`https` and userinfo URLs, unparsable PEM, non-compiling mapping and rule expressions (US7 scenario 4), custom audience under the reserved prefix, immutability-free update, status-only update
- [X] T009 [P] Create `pkg/registry/authentication/workloadidentityfederation/strategy.go`: namespaced create/update strategy that resets `status`, bumps `metadata.generation` on spec change and returns a warning for a `*` subject (FR-003); status strategy that resets everything but `status` (FR-010); reset-fields for server-side apply. Tests in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go` for both resets, generation and the warning
- [X] T010 Create `pkg/registry/authentication/workloadidentityfederation/storage/storage.go`: `REST` and `StatusREST` over the generic registry, short name `wif`, table convertor; `Create` counts the namespace's federations through an injected lister and returns `Forbidden` naming the limit when the namespace is full (FR-009, research.md R11). Tests in `pkg/registry/authentication/workloadidentityfederation/storage/storage_test.go` using the generic registry test harness plus the limit case (depends on T009)
- [X] T011 Serve the resource in `pkg/registry/authentication/rest/storage_authentication.go`: add a `v1alpha1Storage` that registers `workloadidentityfederations` and `workloadidentityfederations/status` only when the gate is on and the resource is enabled (FR-001, FR-038); add the limit and lister fields to `RESTStorageProvider` and set them where it is constructed in `pkg/controlplane/instance.go` and `pkg/controlplane/apiserver/apis.go`; add the storage-version entry the first persisted resource of this group needs (depends on T010)
- [X] T012 Run `make update` to produce deepcopy, conversion, defaults, protobuf, OpenAPI, swagger docs, typed client, informer, lister, apply configurations, API testdata under `staging/src/k8s.io/api/testdata/HEAD/`, `api/openapi-spec/` and `api/discovery/`; fix the hand-written sources, not the outputs, if a generator complains (depends on T004 to T007)
- [X] T013 [P] Add the etcd storage fixture for `workloadidentityfederations` (expected key `/registry/workloadidentityfederations/<ns>/<name>`, gate and `v1alpha1` enabled for it) in `test/integration/etcd/data.go` (needs 1.39 base to run) (depends on T012)
- [X] T014 [P] Add status-subresource and reset-fields entries for the resource in `test/integration/apiserver/apply/status_test.go` and `test/integration/apiserver/apply/reset_fields_test.go` (needs 1.39 base to run) (depends on T012)
- [X] T015 [P] Add table columns `NAME`, `ISSUER`, `SERVICEACCOUNT`, `READY`, `AGE` per contracts/kubectl.md (`READY` is `True` only when both conditions are `True`) in `pkg/printers/internalversion/printers.go`, with a case in `pkg/printers/internalversion/printers_test.go` (depends on T012)

### Shared claim helpers (slice 2)

- [X] T016 [P] Move the claims type, `stringOrArray`, lazy CEL claim values, `convertCELValueToStringList` and `checkValidationRulesEvaluation` from `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` into a new package `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/internal/jwtclaims/` and make `oidc.go` use it. Pure move: no behaviour change, no edits to existing `oidc` tests; `make test WHAT=./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc` passing unchanged is the proof. Keep it a separate commit

### Operator flags

- [X] T017 Add the five `--workload-identity-federation-*` flags and their start-up validation to `pkg/kubeapiserver/options/authentication.go` per contracts/kube-apiserver-flags.md and data-model.md "Operator configuration" (`Cluster federation audience`, `Per-namespace limit`, `Result reuse limit`, `Permitted issuer networks`, `Permitted issuer host names`); set while the gate is off they are ignored with a start-up warning (research.md R13); carry the per-namespace limit to the `RESTStorageProvider` field added in T011. Table tests for each validation row in `pkg/kubeapiserver/options/authentication_test.go` (depends on T011)

### Issuer fetching and destination guard (slice 3)

- [X] T018 [P] Create `FED/issuer/keyset.go`: immutable `kid → public key` snapshot (at most 64 keys), JWS signature verification with go-jose restricted to the asymmetric algorithms in contracts/token-authentication.md "Algorithm" (never `none` or HMAC), and a `HasKey(kid)` lookup. Tests in `FED/issuer/keyset_test.go` including an HMAC token signed with a public key as the secret
- [X] T019 [P] Create `FED/issuer/guard.go`: `net.Dialer.Control` policy on the address actually connected (after DNS, IPv4-mapped addresses unmapped), with the three address classes of research.md R6 (always refused; refused unless in an operator CIDR; public), exact-name host allow-list, and a redirect policy (`https` only, at most 3, same destination rules). Also `FED/issuer/internal/testhook/` (a variable permitting loopback) and `FED/issuer/issuertesting/` (`AllowLoopback(tb testing.TB)`); no flag or API may reach the variable. Tests per address class and for the redirect policy in `FED/issuer/guard_test.go`
- [X] T020 Create `FED/issuer/fetch.go`: discovery then key-set fetch with every bound in research.md R6 "Bounds per request", TLS roots from the federation CA or the system pool, no environment proxy, `jwks_uri` validated like the issuer URL, discovery `issuer` equal to the issuer URL (FR-022), and an outcome struct (reason from data-model.md "Condition reasons", step, URL, HTTP status) that never carries response bodies or headers; a redirect target is reported by origin only (research.md R12). Tests in `FED/issuer/fetch_test.go` against in-process TLS servers for each outcome: 404, HTML body, wrong `issuer`, untrusted certificate, oversize body, slow server, redirect to `http`, redirect to a refused address, `jwks_uri` on a refused address (depends on T018, T019)
- [X] T021 Create `FED/issuer/manager.go` implementing data-model.md `issuerEntry` and its state diagram: entries keyed by `issuerKey`, reference counts and referencing namespaces, fetch on first reference, 10 min jittered refresh, exponential backoff from 10 s, unknown-`kid` refresh through a per-entry limiter (`rate.Limit(0.1)`, burst 3), a 16-worker pool with a per-namespace in-flight cap of 2, atomic key-set pointer, outcome-change notifications, entry deleted on last dereference. Tests in `FED/issuer/manager_test.go` with a fake clock: keys never shared across different `issuerKey` values with the same URL, stale keys kept after a failed refresh, limiter holds under a stream of unknown `kid`s (FR-021), one slow issuer does not delay another (FR-025) (depends on T020)

**Checkpoint**: The resource can be created, validated, stored and listed with the gate on; issuer keys can be fetched safely. Nothing authenticates yet.

---

## Phase 3: User Story 1 - A team trusts its own CI repository for its own ServiceAccount (Priority: P1) 🎯 MVP

**Goal**: A federation in a namespace lets a validly signed token from its issuer, with a listed subject and the federation's audience, act as a ServiceAccount in the same namespace.

**Independent Test**: With the gate on and `--workload-identity-federation-audience` set, create a federation, a ServiceAccount and a RoleBinding in one namespace, present a token signed by a test issuer, and confirm the request is authorised exactly as the ServiceAccount; unsigned, wrongly signed and expired copies get 401.

**Scope notes (decided here, nobody to ask)**: the reserved-issuer check (FR-011b, FR-034) is in this story, not US4, because shipping the authenticator without it would let a federation accept tokens an operator authenticator rejected. Until US6 lands a federation whose ServiceAccount is in another namespace authenticates nothing. Until US7 lands `claimMappings` are validated and stored but add no groups or extra.

### Implementation for User Story 1

- [X] T022 [P] [US1] Create `FED/compile.go`: turn a federation spec into data-model.md `compiledFederation` (immutable): `issuerKey`, effective audiences (the default form of research.md R9 when `audiences` is empty and a cluster audience is set, none when it is unset; custom entries under the reserved prefix dropped), subject matcher per data-model.md `WorkloadIdentityFederation.spec.subjects` (exact set plus trailing-`*` prefixes), compiled `claimValidationRules`, resolved ServiceAccount namespace and name, `active` flag. Tests in `FED/compile_test.go` including `repo:acme/*` vs `repo:acme-evil/app`
- [X] T023 [US1] Create `FED/index.go` implementing data-model.md `index`: `issuer URL → audience → []*compiledFederation` and `namespace/name → *compiledFederation`, updated from federation informer events, empty until the informer has synced, takes and releases issuer references on the manager (T021), rebuilds every entry when the cluster audience is set. Tests in `FED/index_test.go` for add, update (new pointer), delete and reference counting (depends on T022)
- [X] T024 [P] [US1] Create `FED/identity.go` building data-model.md "Derived identity (`user.Info`)": ServiceAccount name, UID, the two ServiceAccount groups, extra `authentication.k8s.io/federation`, and `authentication.kubernetes.io/credential-id` only when the token has a string `jti`. The two fixed extra keys are written last. Tests in `FED/identity_test.go`
- [X] T025 [P] [US1] Create `FED/metrics.go` registering the four metrics of contracts/kube-apiserver-flags.md "Metrics" at ALPHA stability; no label may carry an issuer, namespace, subject or other tenant-supplied value (FR-037)
- [X] T026 [US1] Create `FED/authenticator.go` implementing `authenticator.Token` with steps 1 to 3 and 5 to 9 of plan.md "Request path" (step 4, the cache, is T033): unverified parse of `iss` and `aud` for routing only with the size limits of contracts/token-authentication.md "Form"; reserved-issuer lookup through an injected interface; index lookup; signature once per distinct `issuerKey` (at most 4); `exp`, `nbf`, `iat` with 60 s tolerance; per candidate subject match then validation rules (at most 16 candidates); selection per research.md R8 steps 5 and 6; ServiceAccount existence through an injected lister, no grace period (FR-015); reject any cross-namespace `serviceAccountRef` until T049; build the identity (T024); count metrics (T025); log reasons at `-v=4` only. Unknown `kid` rejects at once and signals the manager. Distributed claims are not resolved. Nothing read before signature verification may authenticate a request (FR-012) (depends on T021, T023, T024, T025)
- [X] T027 [US1] Table tests in `FED/authenticator_test.go` with an in-memory issuer: accepted token and exact identity (US1 scenario 1); wrong subject, wrong audience, bad signature, expired, missing `exp`, future `iat` and `nbf` beyond 60 s (scenario 2, FR-013); the SC-002 replays of an accepted token's `iss`/`sub`/`aud` in unsigned (`alg: none`), wrongly signed and expired tokens immediately after the genuine one succeeded (scenario 3); no `jti`; oversize token and more than 16 audiences; unknown `kid` rejected then accepted after refresh; reserved issuer gives no opinion; two federations in one namespace (oldest wins, tie by UID); federations in two namespaces accepting the same custom audience (rejected); same issuer URL with different CA never shares keys; missing ServiceAccount; cross-namespace reference rejected (depends on T026)
- [X] T028 [US1] Wire the chain in `pkg/kubeapiserver/authenticator/config.go`: add federation fields to `Config`; when the gate is on append the federation authenticator after the cached union as `tokenunion.New(cachedUnion, federation)`, wrapped with `authenticator.WrapAudienceAgnosticToken(config.APIAudiences, ...)`, also when no other token authenticator is configured (research.md R4); build data-model.md `reservedIssuers` from `config.ServiceAccountIssuers`, `serviceaccount.LegacyIssuer` and the active authentication configuration, and have `authenticationConfigUpdater.updateAuthenticationConfig` set it to old ∪ new before the swap, new after it, old on failure (research.md R5). Tests in a new `pkg/kubeapiserver/authenticator/config_test.go` for chain order, gate off (authenticator absent, FR-038) and the three reserved-set transitions (depends on T026)
- [X] T029 [US1] Construct and start the pieces in `ApplyTo` of `pkg/kubeapiserver/options/authentication.go`: federation and ServiceAccount informers and listers, issuer manager with the guard policy from the flags, index with the cluster audience and per-namespace limit, authenticator; start them with the server lifecycle context where the authentication-configuration reloader starts, after informer sync; pass the values into `kubeauthenticator.Config` in `ToAuthenticationConfig`. Nothing is constructed with the gate off (depends on T017, T028)
- [X] T030 [P] [US1] Add gated RBAC rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per contracts/workloadidentityfederation-api.md "Default RBAC": `admin` gets get, list, watch, create, update, patch, delete; `edit` and `view` get get, list, watch; nothing on `/status`, no `deletecollection`, no other role changes (FR-035). Regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles-featuregates.yaml` with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true`
- [X] T031 [US1] Create `ITEST` (needs 1.39 base) with a shared harness (API server with gate, `v1alpha1` and audience flag on; in-process TLS issuer permitted through `issuertesting.AllowLoopback`; token minting helper) and the US1 cases: valid token gets 200 and `SelfSubjectReview` shows the ServiceAccount, its UID, the federation extra and `JTI=` (scenarios 1 and 4); the same token through `TokenReview` (FR-020); the audit event's `user.extra` carries both attributes (FR-036); SC-002 replays get 401; `edit` and `view` users can read but not write, nobody but the system writes `/status` (scenario 5); a manifest without subjects gets 422 with the contract message (scenario 6) (depends on T011, T029, T030)

**Checkpoint**: User Story 1 works end to end. Every request verifies the token in full.

---

## Phase 4: User Story 2 - Access ends quickly when trust is withdrawn (Priority: P1)

**Goal**: Deleting or narrowing a federation, or deleting the ServiceAccount, cuts off tokens within 60 s on every API server, including tokens accepted moments earlier, while reuse of verified results keeps latency inside SC-004.

**Independent Test**: Authenticate with a token, withdraw trust in each supported way, and confirm the same token is rejected within 60 s on two API servers; recreate the ServiceAccount and confirm the token works again with the new UID.

### Implementation for User Story 2

- [X] T032 [P] [US2] Create `FED/cache.go` implementing data-model.md `cacheEntry`: bounded LRU of 16 384 entries keyed by HMAC-SHA256 of the token bytes with a per-process random key; every hit revalidated with the five checks of research.md R7 (expiry and reuse limit, issuer not reserved, compiled-federation pointer identity, `kid` still in the current key set, same ServiceAccount UID); any failure drops the entry; a reuse limit of 0 disables the cache; update `apiserver_federation_cache_entries`. Tests in `FED/cache_test.go` with a fake clock, one per FR-019 trigger plus eviction and TTL 0
- [X] T033 [US2] Add step 4 of plan.md "Request path" to `FED/authenticator.go`: look up the cache after the index lookup, count `cache_hit`, insert only fully verified results, and take the reuse limit from `--workload-identity-federation-cache-ttl` wired in `pkg/kubeapiserver/options/authentication.go` (FR-032). Extend `FED/authenticator_test.go`: a cached result is never returned for a different token with the same claims, never past `exp`, and junk tokens never enter the cache (depends on T026, T032)
- [X] T034 [US2] Add revocation cases to `ITEST` (needs 1.39 base) against two API servers sharing one etcd: delete the federation; narrow subjects; change audience, validation rule and issuer; delete the ServiceAccount; each gives 401 for the previously accepted token on both servers within 60 s (scenarios 1 to 3, SC-003); recreate the ServiceAccount and get 200 with the new UID without touching the federation (scenario 4); a token past `exp` is rejected with nothing else changed (scenario 5) (depends on T031, T033)

**Checkpoint**: User Stories 1 and 2 both hold; this is the smallest state that is safe to enable.

---

## Phase 5: User Story 3 - A developer finds out why a pipeline gets 401 (Priority: P2)

**Goal**: `kubectl describe wif` shows whether the issuer is reachable and why not, whether the ServiceAccount is available, the audiences a token must carry, and recent subjects.

**Independent Test**: Point federations at issuers that fail in each common way and confirm `status` alone identifies the failure, with no response content in it; a `view` user sees the same.

### Implementation for User Story 3

- [X] T035 [P] [US3] Create `FED/recorder.go` implementing data-model.md `recentSubjectRecorder`: per federation up to 20 pending `subject → lastSeen` pairs, written without blocking (drop on contention), drained by the controller; record only after full verification, from `FED/authenticator.go` step 9 (FR-029). Tests in `FED/recorder_test.go` including a contended write that must not block
- [X] T036 [US3] Create `pkg/controlplane/controller/workloadidentityfederation/controller.go`: for each federation write data-model.md `WorkloadIdentityFederation.status.conditions` (`IssuerReady` from the manager's outcome with the reasons of data-model.md "Condition reasons"; `ServiceAccountFound` from the ServiceAccount lister; `observedGeneration` set), data-model.md `WorkloadIdentityFederation.status.acceptedAudiences` from the compiled federation, and data-model.md `WorkloadIdentityFederation.status.recentSubjects` merged by subject with the newest time. `IssuerReady=False` messages contain the URL requested, the step and the HTTP status or failure category, never response bodies or headers (FR-027); a stale-keys failure says the previous keys remain in use. Writes go through `/status` with the loopback client, edge-triggered, with `resourceVersion` preconditions and the 60 s watch-based rate gate of research.md R12 (a new or changed spec bypasses the wait once; conflicts wait for the next window) (depends on T021, T023, T035)
- [X] T037 [US3] Tests in `pkg/controlplane/controller/workloadidentityfederation/controller_test.go` with fake clients and a fake clock: each reason and its message; no write when the outcome is unchanged; at most one write per federation per minute under sustained subjects (SC-010); another server's write resets the gate; subject truncation at a rune boundary and trim to 20; conflict not retried inside the window (depends on T036)
- [X] T038 [US3] Start the status controller from `ApplyTo` in `pkg/kubeapiserver/options/authentication.go` with the server lifecycle context and the loopback client, only when the gate is on (depends on T029, T036)
- [X] T039 [P] [US3] Add a `WorkloadIdentityFederation` describer to `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with the sections and order of contracts/kubectl.md (the CA PEM is not printed, only whether one is set), and tests in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go` (depends on T012)
- [X] T040 [US3] Add status cases to `ITEST` (needs 1.39 base): issuer returning 404 (URL, step and status code in the message, scenario 1); HTML page (`InvalidDiscoveryDocument`, no body text anywhere in the object, scenario 2); wrong `issuer`; untrusted certificate; working federation lists the exact accepted audience and the subject that just authenticated (scenario 4); a `view` user reads all of it (scenario 5); `ServiceAccountFound=False` after the ServiceAccount is deleted (US2 scenario 3) (depends on T031, T038)

**Checkpoint**: A developer with `view` can diagnose a 401 without API server logs.

---

## Phase 6: User Story 4 - A cluster operator enables and bounds the feature (Priority: P2)

**Goal**: The operator's controls hold: gate, cluster audience, per-namespace limit, permitted destinations, and operator-configured authentication unchanged.

**Independent Test**: Enable with defaults; operator authentication is unchanged, the 51st federation is refused, and federations naming loopback, link-local or unlisted internal destinations cause no connection to them.

### Implementation for User Story 4

- [X] T041 [US4] Enforce the namespace cap in `FED/index.go` (research.md R11): only the oldest N federations of a namespace are `active`; the rest take no issuer reference and never authenticate. Tests in `FED/index_test.go` for the cap and for promotion when an older federation is deleted (depends on T023)
- [X] T042 [US4] Report the operator-driven states in `pkg/controlplane/controller/workloadidentityfederation/controller.go`: `IssuerReserved` (re-evaluating every federation when `reservedIssuers` changes), `ClusterAudienceNotConfigured` with empty `acceptedAudiences`, `NamespaceLimitExceeded`, and `DestinationNotPermitted` with a message saying the cluster operator controls which internal destinations are allowed (US4 scenario 3, 4 and 6; US3 scenario 3). Extend `controller_test.go` in the same directory (depends on T036, T041)
- [X] T043 [US4] Return a best-effort warning on create and update when the issuer is currently reserved, through an injected lookup, in `pkg/registry/authentication/workloadidentityfederation/strategy.go`; pass the lookup and the cluster audience (for the reserved-prefix validation of T007) through `pkg/registry/authentication/rest/storage_authentication.go`. Extend `strategy_test.go` (depends on T009, T011, T028)
- [X] T044 [US4] Route allow-listed host names through the `cluster` egress selector when one is configured, directly otherwise, in `FED/issuer/guard.go`, and pass the egress lookup from `ApplyTo` in `pkg/kubeapiserver/options/authentication.go`; loopback and link-local stay refused whenever the API server makes the connection itself (FR-024). Tests in `FED/issuer/guard_test.go` for an allow-listed CIDR, an allow-listed host resolving to RFC 1918, and an allow-listed host resolving to loopback (depends on T019, T029)
- [X] T045 [US4] Add operator cases to `ITEST` (needs 1.39 base): gate off gives 404 for the resource and 401 for the token (scenario 1, FR-038); 51st federation gets 403 naming the limit (scenario 2); a federation naming the ServiceAccount issuer or a configured JWT issuer never authenticates and reports `IssuerReserved`, and tokens from that issuer get the same outcome as with the feature off whether the operator authenticator accepts or rejects them (scenario 3, SC-009); adding a JWT authenticator for an issuer in use stops its federations within 60 s; issuer URL, `jwks_uri` or redirect pointing at a loopback listener without the test hook, link-local or RFC 1918 results in no connection reaching the listener and `DestinationNotPermitted` (scenario 4, SC-007); no cluster audience gives `ClusterAudienceNotConfigured` and 401 (scenario 6) (depends on T031, T042, T043, T044)

**Checkpoint**: The feature can be enabled in a multi-tenant cluster with operator bounds in force.

---

## Phase 7: User Story 5 - A build cluster deploys into a runtime cluster (Priority: P2)

**Goal**: An internal issuer with a private CA, on a destination the operator allow-listed, works; `*` accepts every subject of a dedicated issuer.

**Independent Test**: Run an issuer with a private CA on an allow-listed internal address, create a federation with that CA and `*` or specific subjects, and authenticate with its token.

### Implementation for User Story 5

- [X] T046 [US5] Add build-cluster cases to `ITEST` (needs 1.39 base): issuer with a private CA set in `issuer.certificateAuthority` on an address allow-listed by `--workload-identity-federation-allowed-issuer-cidrs` and, separately, by `--workload-identity-federation-allowed-issuer-hosts`, authenticates as the ServiceAccount (scenario 1, US4 scenario 5); `subjects: ["*"]` accepts any subject and creation returns the warning header (scenario 2); a federation whose issuer URL equals this cluster's ServiceAccount issuer reports `IssuerReserved` and accepts nothing (scenario 3); the same issuer without the CA reports `CertificateNotTrusted` (depends on T045)

**Checkpoint**: No code beyond US1 and US4 is expected here; a failure in T046 is a bug in those phases.

---

## Phase 8: User Story 6 - A central CI platform team deploys into product teams' namespaces (Priority: P3)

**Goal**: A federation may act as a ServiceAccount in another namespace only while that ServiceAccount carries an opt-in naming the federation's namespace.

**Independent Test**: Create a cross-namespace federation with and without the opt-in; authentication succeeds only with it and stops within 60 s of its removal.

### Implementation for User Story 6

- [X] T047 [P] [US6] Create `FED/optin.go` parsing the annotation of data-model.md `ServiceAccount (core/v1), annotation only` (`authentication.k8s.io/allowed-federation-namespaces`); export the annotation key from `staging/src/k8s.io/api/authentication/v1alpha1/types.go` if no better home exists. No wildcard. Tests in `FED/optin_test.go`: whitespace, several entries, one invalid entry voids the whole value
- [X] T048 [P] [US6] Return a warning for an unparsable opt-in annotation on ServiceAccount create and update, only while the gate is on, in `pkg/registry/core/serviceaccount/strategy.go`, with a case in `pkg/registry/core/serviceaccount/strategy_test.go`
- [X] T049 [US6] Replace the blanket cross-namespace rejection in `FED/authenticator.go` step 8 with the opt-in check, evaluated on every authentication and for the chosen federation only (FR-016), and add the opt-in to the per-hit revalidation in `FED/cache.go` (research.md R7 check 5). Extend `FED/authenticator_test.go` and `FED/cache_test.go`: no annotation, annotation naming another namespace, annotation removed after a cached success, same-namespace reference ignores the annotation (depends on T033, T047)
- [X] T050 [US6] Make `ServiceAccountFound` cover the opt-in in `pkg/controlplane/controller/workloadidentityfederation/controller.go`: for a cross-namespace reference, `NotAvailable` with one message for "does not exist" and "has not opted in" (FR-026). Extend `controller_test.go` to assert the two cases are indistinguishable (depends on T036, T047)
- [X] T051 [US6] Add cross-namespace cases to `ITEST` (needs 1.39 base): without opt-in 401 and `NotAvailable` (scenario 1); with opt-in 200 as `system:serviceaccount:team-a:deployer` (scenario 2); a federation in a third namespace gets 401 (scenario 3); opt-in removed gives 401 on both API servers within 60 s (scenario 4, SC-003); a reference to a `kube-system` ServiceAccount gets 401 (scenario 5) (depends on T034, T049, T050)

**Checkpoint**: Cross-namespace use works only with consent.

---

## Phase 9: User Story 7 - A team maps token groups to Kubernetes groups (Priority: P3)

**Goal**: Group and extra mappings add attributes to the identity only in a form scoped to the federation's namespace.

**Independent Test**: Create a federation with a group mapping, present a token with group claims, and confirm the identity carries only `system:federated:<ns>:...` groups besides the ServiceAccount groups.

### Implementation for User Story 7

- [X] T052 [US7] Compile data-model.md `WorkloadIdentityFederation.spec.claimMappings.groups` and data-model.md `WorkloadIdentityFederation.spec.claimMappings.extra` in `FED/compile.go` using the `jwtclaims` helpers and the shared authentication CEL compiler; a `groups` mapping that resolves to a distributed-claim reference yields no groups (research.md R3). Extend `FED/compile_test.go` (depends on T016, T022)
- [X] T053 [US7] Apply the mappings in `FED/identity.go` per data-model.md "Derived identity (`user.Info`)": every mapped group as `system:federated:<fed-namespace>:<g>`, every mapped extra key as `federation.authentication.k8s.io/<fed-namespace>/<key>`, fixed keys written last; exceeding the runtime bounds of research.md R10 rejects the token. Evaluate per token in `FED/authenticator.go` so a reused result never carries another token's mapped values. Extend `FED/identity_test.go` and `FED/authenticator_test.go`: `system:masters` and `system:authenticated` come out scoped only (scenario 2); an extra mapping cannot override the federation or credential-id attributes (scenario 3); bounds (depends on T026, T052)
- [X] T054 [US7] Add mapping cases to `ITEST` (needs 1.39 base): `groups: ["release-managers"]` in `media-team` yields `system:federated:media-team:release-managers` and a RoleBinding on that group takes effect (scenario 1); a mapping producing `system:masters` grants nothing cluster-wide (scenario 2); scoped extra keys in `SelfSubjectReview` (scenario 3); a non-compiling expression gets 422 with the compile error (scenario 4) (depends on T031, T053)

**Checkpoint**: Mapped attributes cannot leave the federation's namespace scope.

---

## Phase 10: User Story 8 - One workflow step works against every cluster (Priority: P3)

**Goal**: A token obtained for one cluster is useless against another, and `kubectl create workloadidentityfederation` creates the object a manifest would.

**Independent Test**: Two API servers with different cluster audiences and identical federations: a token for A is accepted by A and rejected by B.

### Implementation for User Story 8

- [X] T055 [P] [US8] Create `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` per contracts/kubectl.md: flags `--issuer` (with `github` and `gitlab` expansion), `--service-account`, repeatable `--subject` and `--audience`, the usual dry-run, output, field-manager and validate flags; errors before any request with the contract's wording; no `--repo` or `--branch`. Register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`. Tests in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go`: object equals the manifest (scenario 2), missing `--subject` (scenario 3), missing `--issuer`, missing `--service-account` (depends on T012)
- [X] T056 [US8] Add the cross-cluster case to `ITEST` (needs 1.39 base): two API servers with separate etcd prefixes, different `--workload-identity-federation-audience` values and identical federations; the token minted for A's default audience gets 200 on A and 401 on B (scenario 1, SC-008) (depends on T031)

**Checkpoint**: All user stories are functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Suites that span stories, performance, and repository checks

- [X] T057 Add the cross-tenant suite to `ITEST` (needs 1.39 base), every case expected to fail for the attacker (SC-006): another namespace copies the victim's issuer and subjects (victim's identity unchanged); it lists the victim's default audience as a custom audience (422, research.md R8); an older, broader federation in another namespace with a shared custom audience (token rejected, not captured); a cross-namespace reference without opt-in; a mapped group aimed at another namespace's scoped prefix (depends on T051, T054)
- [X] T058 [P] Add `FED/bench_test.go`: uncached RS256 and ES256 verification, cache hit, and rejection cost with 1, 100 and 10 000 federations sharing an issuer (flat, FR-021); record the numbers against SC-004 in the PR description. If SC-004 cannot be met, the latency target gives way, not verification (spec D1)
- [X] T059 [P] Add a slow-issuer case to `FED/issuer/manager_test.go` and a sustained-traffic case to `ITEST` (needs 1.39 base): authentication for other federations and for non-federated requests is not delayed by a hanging issuer; at most one status write per federation per minute (SC-010) (depends on T040)
- [X] T060 Review flag help in `pkg/kubeapiserver/options/authentication.go` and field godoc in `staging/src/k8s.io/api/authentication/v1alpha1/types.go` against the contracts (bounds, default audience form, opt-in annotation, FR-035 statement, no proxy support, key-removal timing from plan.md decision P4), then re-run `make update` so generated docs and OpenAPI match
- [X] T061 Run the unit commands of quickstart.md section 1 and fix failures
- [X] T062 Run the integration commands of quickstart.md section 2 (needs 1.39 base) and fix failures; on a 1.38 base report them as not run
- [X] T063 Run `make verify` (at least the subset in quickstart.md section 4) and fix what it reports through the generators, not by editing outputs
- [X] T064 Draft the PR description in the implementation report, not in a new repository file: release note, AI-use disclosure, the decisions marked [review] in research.md and P1 to P10 in plan.md for SIG Auth, what was not run and why, and a reminder that the human author is responsible for the change and should read `CONTRIBUTING.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: after Setup; blocks every story
- **US1 (Phase 3)**: after Foundational
- **US2 (Phase 4)**: after US1 (adds the cache to US1's authenticator)
- **US3 (Phase 5)**: after US1; independent of US2
- **US4 (Phase 6)**: after US1 and US3 (reports through the status controller)
- **US5 (Phase 7)**: after US4 (tests only)
- **US6 (Phase 8)**: after US2 and US3 (cache revalidation, `ServiceAccountFound`)
- **US7 (Phase 9)**: after US1; independent of US2 to US6
- **US8 (Phase 10)**: T055 after Foundational; T056 after US1
- **Polish (Phase 11)**: after the stories being shipped

### Story completion order

```text
Setup → Foundational → US1 ─┬─ US2 ──────────┬─ US6 ─┐
                            ├─ US3 ─┬────────┘       ├─ Polish
                            │       └─ US4 ─ US5 ────┤
                            ├─ US7 ──────────────────┤
                            └─ US8 ──────────────────┘
```

### Files touched by several tasks (do these in task order, never in parallel)

- `FED/authenticator.go`: T026, T033, T035, T049, T053
- `FED/index.go`: T023, T041
- `FED/compile.go`: T022, T052
- `FED/identity.go`: T024, T053
- `FED/cache.go`: T032, T049
- `FED/issuer/guard.go`: T019, T044
- `pkg/kubeapiserver/options/authentication.go`: T017, T029, T033, T038, T044, T060
- `pkg/controlplane/controller/workloadidentityfederation/controller.go`: T036, T042, T050
- `pkg/registry/authentication/rest/storage_authentication.go`: T011, T043
- `staging/src/k8s.io/api/authentication/v1alpha1/types.go`: T004, T047, T060 (re-run `make update` after each)
- `ITEST`: T031, T034, T040, T045, T046, T051, T054, T056, T057, T059

### Within Each User Story

- Types and helpers before the code that uses them; code before its integration cases
- Unit tests land in the same commit as the code they cover
- A story is complete when its `ITEST` cases pass on a 1.39 base, or are written and reported as not run on an older one

### Parallel Opportunities

- Phase 2: T005 beside T004; T009, T016, T018, T019 beside one another and beside the API work; T013, T014, T015 after T012
- US1: T022, T024, T025, T030 together
- US2: T032 while T031 is being finished
- US3: T035 and T039 together
- US6: T047 and T048 together
- T055 (kubectl create) any time after T012
- After US1: US3, US7 and US8 can proceed in parallel with US2, subject to the shared-file list above

---

## Parallel Example: Foundational

```bash
Task: "T016 Move claim helpers to token/internal/jwtclaims"
Task: "T009 Create pkg/registry/authentication/workloadidentityfederation/strategy.go"
Task: "T018 Create FED/issuer/keyset.go"
Task: "T019 Create FED/issuer/guard.go and the loopback test hook"
```

## Parallel Example: User Story 1

```bash
Task: "T022 Create FED/compile.go"
Task: "T024 Create FED/identity.go"
Task: "T025 Create FED/metrics.go"
Task: "T030 Add gated RBAC rules in bootstrappolicy/policy.go"
```

## Parallel Example: User Story 3

```bash
Task: "T035 Create FED/recorder.go"
Task: "T039 Add the describer in staging/src/k8s.io/kubectl/pkg/describe/describe.go"
```

## Parallel Example: User Story 6

```bash
Task: "T047 Create FED/optin.go"
Task: "T048 Warn on an unparsable opt-in annotation in pkg/registry/core/serviceaccount/strategy.go"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1), then Phase 4 (US2). US1 alone is demonstrable; it is not safe to enable for tenants without US2's revocation suite passing, and plan.md puts the MVP line after the status controller, so the releasable minimum is US1 + US2 + US3
3. **Stop and validate**: quickstart.md sections 1 and 2 for those stories

### Incremental Delivery

1. Setup + Foundational: resource served, nothing authenticates
2. US1: same-namespace federation authenticates, reserved issuers respected
3. US2: result reuse with revocation
4. US3: status and describe
5. US4, US5: operator bounds, internal issuers
6. US6: cross-namespace with opt-in
7. US7: scoped mappings
8. US8: kubectl create, cross-cluster audience check
9. Polish

Suggested commits follow plan.md "Delivery slices"; T016 is always its own commit.

### Parallel Team Strategy

After Foundational: one developer on US1 then US2; a second on the kubectl tasks (T039, T055) and the status controller once T023 exists; a third on US7's compile work once T022 exists. `FED/authenticator.go` and `ITEST` are the contention points; hand them over in task order.

---

## Decisions taken while generating tasks

Nobody was available to ask. Each can be reversed by moving tasks, not rewriting them.

| # | Decision | Reason |
|---|---|---|
| K1 | Test tasks are included, written with the code rather than test-first | Spec success criteria are defined by test suites; research.md R14; `AGENTS.md` |
| K2 | Reserved issuers (FR-011b, FR-034) are built in US1; US4 keeps only their status reporting and integration proof | The authenticator is unsafe without them, and plan.md slice 4 puts them in the MVP |
| K3 | Until US6, cross-namespace references authenticate nothing; until US7, `claimMappings` add nothing | Keeps each intermediate state fail-closed |
| K4 | The issuer manager, fetcher and guard are Foundational, not US4 | US1 cannot verify a signature without keys; US4 adds the operator allow-list path |
| K5 | All five flags are parsed and validated in one Foundational task; each story wires the value it needs | One file, and the storage limit in slice 1 needs its flag |
| K6 | RBAC rules sit in US1 | US1 scenario 5; they also serve US3 scenario 5 |
| K7 | Gate-dependent tasks are marked (needs 1.39 base) rather than dropped or worked around | plan.md Prerequisite forbids relabelling to 1.38 or bumping the binary version |
| K8 | No task writes user documentation, a KEP or e2e tests | plan.md "Out of scope here" |

## Notes

- [P] tasks touch different files and have no unfinished dependency
- Every constrained field in data-model.md is cited by T004 (types) and T007 (validation); status fields again by T036, the annotation by T047, operator settings by T017, in-memory entities by T021 to T024, T028, T032 and T035
- SC-011 depends on design-partner reporting and has no task
- Commit after each task or logical group, following the commit rules at the top

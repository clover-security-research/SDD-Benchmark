---

description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `specs/001-workload-identity-federation/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. SC-005 and quickstart.md's "Scenarios the integration tests must cover" ask for them, and `AGENTS.md` requires relevant tests. Integration tests are separate tasks, written first in each story and failing until it is done. Unit tests belong to the task that adds the code, in a `_test.go` file beside it.

**Organization**: Grouped by user story. The plan delivers by PR instead; [Mapping to pull requests](#mapping-to-pull-requests) connects the two.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the neighbouring [P] tasks (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1 to US7)

## Conventions

- Paths are relative to the repository root. `WIF/` is short for `plugin/pkg/auth/authenticator/token/workloadidentity/`, and `WIFTEST/` for `test/integration/apiserver/workloadidentity/`.
- R1 to R18 are decisions in research.md. FR and SC numbers are in spec.md.
- Field citations have the form `data-model.md` `Entity.field`, for example `WorkloadIdentityFederation.spec.issuer.url` for the `issuer.url` row of that entity's Spec table. The rule in data-model.md is authoritative and is not repeated here.
- Until the story that relaxes a restriction is done, the code **refuses**: cross-namespace references (US4), non-public issuer addresses (US5), mapped groups and extra (US6). Every checkpoint is therefore safe on its own.

---

## Phase 1: Setup

- [X] T001 Add the `WorkloadIdentityFederation` feature gate (alpha, off, 1.38) to `pkg/features/kube_features.go`, then run `hack/update-featuregates.sh` to refresh `test/compatibility_lifecycle/reference/`
- [X] T002 [P] Create the authenticator package with `WIF/doc.go` (license header, package comment saying why it does not use `oidc.New`, per R1) and a `WIF/OWNERS` naming the SIG Auth authenticator reviewers, as `pkg/kubeapiserver/authenticator/OWNERS` does

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The stored API, operator settings and safe issuer fetching. At the end, federations can be stored and their keys fetched, but nobody can authenticate.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### OIDC refactor (no behaviour change)

- [X] T003 [P] In `staging/src/k8s.io/apiserver/pkg/authentication/cel/`, report actual cost in `EvaluationResult` (`mapper.go`, `interface.go`) and add a compiler constructor with a per-expression cost limit (`compile.go`), per R11. `NewDefaultCompiler` keeps its current limit. Unit-test that a hostile expression stops at the limit
- [X] T004 Extract groups mapping, extra mapping and claim validation from `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` into an exported `ClaimsEvaluator` in `claims_evaluator.go` beside it, and make `jwtAuthenticator` use it. It takes already verified claims, never resolves distributed claims, and can enforce a total cost budget across its expressions (R1, R11). Existing tests in `oidc_test.go` must pass unmodified (depends on T003)
- [X] T005 [P] In `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go`, export validation and compilation of claim mappings and claim validation rules that needs no username mapping, plus the issuer URL, discovery URL and CA checks. Error text for `AuthenticationConfiguration` must not change; cover the new entry points in `validation_test.go`

### API

- [X] T006 Add `WorkloadIdentityFederation` and its list, spec and status types to `staging/src/k8s.io/api/authentication/v1alpha1/types.go` and `register.go`: `+genclient`, `introduced=1.38`, fields and limits from data-model.md, shape from contracts/api.md. Field comments must cover the default audience, why it is safer than a custom one, and that open connections outlive revocation (R5)
- [X] T007 Add the internal types to `pkg/apis/authentication/types.go` and `register.go`, and hand-written conversions in `pkg/apis/authentication/v1alpha1/conversion.go` only if conversion-gen asks for them (depends on T006)
- [X] T008 Run `make update` to generate deepcopy, conversion, protobuf, OpenAPI, client, informer, lister and `staging/src/k8s.io/api/testdata/HEAD/` output. Do not hand-edit any of it (depends on T007)
- [X] T009 [P] Extend `pkg/apis/authentication/fuzzer/fuzzer.go` if the round-trip tests in `pkg/api/testing/` need it for the new type (depends on T008)
- [X] T010 Implement static validation for create, update and status update in `pkg/apis/authentication/validation/validation.go`, using T005 and the limited compiler from T003. Unit-test each rule in `validation_test.go`. Fields: `data-model.md` `WorkloadIdentityFederation.spec.issuer.url`, `data-model.md` `WorkloadIdentityFederation.spec.issuer.discoveryURL`, `data-model.md` `WorkloadIdentityFederation.spec.issuer.certificateAuthority`, `data-model.md` `WorkloadIdentityFederation.spec.audiences`, `data-model.md` `WorkloadIdentityFederation.spec.subjects`, `data-model.md` `WorkloadIdentityFederation.spec.serviceAccountRef.name`, `data-model.md` `WorkloadIdentityFederation.spec.serviceAccountRef.namespace`, `data-model.md` `WorkloadIdentityFederation.spec.claimMappings.groups`, `data-model.md` `WorkloadIdentityFederation.spec.claimMappings.extra[]`, `data-model.md` `WorkloadIdentityFederation.spec.claimValidationRules[]`, `data-model.md` `WorkloadIdentityFederation.status.conditions`, `data-model.md` `WorkloadIdentityFederation.status.recentSubjects[]`. Rules that need operator settings belong to T016 (depends on T005, T008)
- [X] T011 Create the strategy, status strategy and store in `pkg/registry/authentication/workloadidentityfederation/strategy.go` and `storage/storage.go`, with short name `wif`. Ordinary writes drop status; generation increases on spec changes only (FR-026). Unit-test in `strategy_test.go` and `storage/storage_test.go` (depends on T010)
- [X] T012 Serve the resource and `/status`: add `v1alpha1Storage` to `pkg/registry/authentication/rest/storage_authentication.go`, only when the gate is on and the resource is enabled, and set the storage version in `pkg/kubeapiserver/default_storage_factory_builder.go` (depends on T001, T011)
- [X] T013 [P] Add the etcd storage path and stub object to `test/integration/etcd/data.go` (depends on T012)

### Operator settings

- [X] T014 Add `WorkloadIdentityFederationConfiguration` to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/` (`types.go`, `register.go`, `v1alpha1/types.go`, `v1alpha1/register.go`) with validation and tests in `validation/validation_workload_identity_federation.go` and `_test.go`, following the file rules in contracts/operator-config.md. Run `make update`
- [X] T015 [P] Define every metric in contracts/metrics-and-audit.md in `WIF/metrics.go`, with a test that no label takes a caller-controlled value (FR-039) (depends on T002)
- [X] T016 Implement the operator settings snapshot in `WIF/settings.go`: immutable, swapped atomically, versioned, with change notification. It holds the T014 file, the flag values, the cluster's own ServiceAccount issuers, and the operator's JWT issuers, audiences and `extra` keys. Add the default audience format from contracts/api.md, and one function returning field errors for the settings-dependent rules (own issuers, operator audiences, cluster audience, others' default audiences, shared-issuer subjects per R15), for use by both the registry and the authenticator (FR-003, FR-005, FR-010 to FR-012, R14). Unit-test the three subjects FR-005 rejects and that built-in shared issuers cannot be weakened (depends on T006, T014)
- [X] T017 Add the three `--workload-identity-federation-*` flags, strict file loading and 10-second-poll reload in `pkg/kubeapiserver/options/workload_identity_federation.go`, called from `authentication.go`. Follow contracts/operator-config.md and R6: any flag with the gate off is a startup error, and a bad reload keeps the previous settings, logs and counts. Mention the lack of HTTP proxy support in the flag help (R7). Test in `workload_identity_federation_test.go` (depends on T015, T016)
- [X] T018 In `pkg/kubeapiserver/authenticator/config.go`, publish the operator's JWT issuers, audiences and `extra` keys, and whether a token webhook is configured, to the T016 settings: at startup and whenever `updateAuthenticationConfig` swaps the configuration. Test that a swap reaches the settings (depends on T016)

### Issuer fetching

- [X] T019 [P] Implement address classification and a `net.Dialer.Control` check on the resolved IP in `WIF/addresses.go`, covering every row of the R7 address table and a caller-supplied list of Service CIDRs. Addresses that need approval are refused for now (US5 adds approval). Table-test every class in `WIF/addresses_test.go`, including IPv4-mapped, NAT64, 6to4 and Teredo forms (depends on T002)
- [X] T020 Implement the fetcher in `WIF/fetcher.go` with the transport, redirect, time and size limits of R7 and the typed errors of R9: one error kind per `IssuerReady` failure reason that a fetch can produce, carrying only the values R9 lists. Test in `WIF/fetcher_test.go` that a marker planted in response bodies, headers, redirect targets and mismatched issuers never appears in an error, and that no credentials are sent (FR-028 to FR-030, FR-032, FR-033) (depends on T019)
- [X] T021 Implement shared issuer state in `WIF/issuers.go`: keyed by issuer settings, with refresh triggers, rate limiter, backoff, key limits and unknown-`kid` waiting per R8, and the state transitions in data-model.md "Issuer state". Test in `WIF/issuers_test.go` that identical settings share one fetch, different CAs or discovery URLs never share keys, a failed fetch keeps old keys, and an empty key set replaces them (FR-027) (depends on T015, T020)

### Wiring and test harness

- [X] T022 Create the component that owns the settings, and later the issuer state, index and cache, in `WIF/component.go`. Build it in `ApplyTo` in `pkg/kubeapiserver/options/authentication.go` when the gate is on, keep it on the completed options, and pass it through `pkg/controlplane/apiserver/config.go` to the REST provider in `pkg/controlplane/apiserver/apis.go` and `pkg/controlplane/instance.go`. Do not change the signature of `BuildGenericConfig`. In that function, before `ApplyTo` runs, tell the options whether the API is served, from `MergedResourceConfig`. If the gate is on but the API is not served, log a warning naming `--runtime-config=authentication.k8s.io/v1alpha1=true` and request no federation informer, which would never sync (R13) (depends on T012, T017, T018)
- [X] T023 Add issuer state to `WIF/component.go`, fed by the federation informer, and start refresh from a post-start hook in `pkg/controlplane/apiserver/server.go` that does not block readiness. Do nothing if the API is not served (depends on T021, T022)
- [X] T024 Give the component the cluster's Service CIDRs (the `--service-cluster-ip-range` values and any ServiceCIDR objects) from `cmd/kube-apiserver/app/server.go`, so that a publicly routable Service range is still treated as internal (R7) (depends on T023)
- [X] T025 Create the integration harness in `WIFTEST/main_test.go` and `WIFTEST/framework_test.go`: TLS test issuers that sign arbitrary tokens and misbehave on demand, two API servers on one etcd, clients for users with only `admin`, `edit` or `view`, and a settings-file writer. Add the test-only hook that replaces the address policy to `WIF/addresses.go`, modelled on `SetServiceResolverForTests`, with no flag (depends on T023)

**Checkpoint**: Federations can be stored, settings reload, and keys are fetched safely. No token is accepted. The SSRF review (plan PR 4) can happen here.

---

## Phase 3: User Story 1 - Trust one repository to deploy as a ServiceAccount (Priority: P1) 🎯 MVP

**Goal**: A namespace admin creates one object, and matching CI tokens authenticate as a ServiceAccount in the same namespace.

**Independent Test**: With a test issuer, create a ServiceAccount, RoleBinding and federation. A matching token gets exactly the ServiceAccount's permissions; non-matching and forged tokens get `401`.

### Tests for User Story 1

- [X] T026 [P] [US1] Authentication tests in `WIFTEST/authenticate_test.go`: exact identity produced (contracts/api.md "Identity produced"), wrong branch, expired, wrong audience, and a forged signature with the same claims straight after a valid token. Also federation created without a restart, one failing federation not blocking the next, and the oldest winning for a shared custom audience (FR-014, FR-017, FR-019)
- [X] T027 [P] [US1] API tests in `WIFTEST/api_test.go`: each row of contracts/api.md "Rejected writes" with its message, status in an ordinary write ignored, and `admin`, `edit` and `view` permissions (FR-005, FR-009, FR-011, FR-012, FR-026)
- [X] T028 [P] [US1] Chain tests in `WIFTEST/chain_test.go`: a token accepted by an operator JWT authenticator or webhook keeps its identity; `TokenReview` matches a direct request and refuses foreign audiences; with the gate off the API is absent and tokens are refused (FR-013, FR-022, SC-009)
- [X] T029 [P] [US1] Audit tests in `WIFTEST/audit_test.go`: every annotation in contracts/metrics-and-audit.md, including the issuer override, and none on the event of a `TokenReview` that merely reviews a federated token (FR-038, SC-007)

### Implementation for User Story 1

- [X] T030 [P] [US1] Implement the federation index in `WIF/index.go`, fed by the shared informer: buckets by issuer URL, FR-017 order, compiled expressions, subject matchers, effective audiences and bucket versions that ignore status writes (R4). A federation that breaks a T016 rule stays indexed but matches nothing, and is re-evaluated when settings change. Test in `WIF/index_test.go`
- [X] T031 [P] [US1] Run the T016 rules in `pkg/registry/authentication/workloadidentityfederation/strategy.go` on create, and on update only when the fields they cover changed (R14). Test messages and an unrelated metadata edit after a settings change in `strategy_test.go`
- [X] T032 [P] [US1] Enforce the per-namespace limit with `BeginCreate` and a per-namespace lock in `pkg/registry/authentication/workloadidentityfederation/storage/storage.go`; the `403` states the limit and current count (FR-009, R14). Test concurrent creates and a lowered limit in `storage/storage_test.go`
- [X] T033 [P] [US1] Add the RBAC defaults from contracts/api.md, only when the gate is on, to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, and update `policy_test.go` and `testdata/cluster-roles-featuregates.yaml`. No default role may write `/status`
- [X] T034 [US1] Implement the authenticator in `WIF/authenticator.go`, following the R3 order exactly, including raw-key claim decoding and the single-key rule for tokens without `kid`. Produce the identity in contracts/api.md with the ServiceAccount's current UID from the lister, treating one with a `deletionTimestamp` as absent. Refuse if informers have not synced or the reference is cross-namespace, and drop all mapped groups and extra. Record `attempts_total` and `duration_seconds`, and return errors that name neither federation nor failed check. Test each refusal in `WIF/authenticator_test.go`, that verification runs once per issuer settings, and that expressions never run before the earlier checks pass (FR-008, FR-014, FR-018, FR-021) (depends on T030)
- [X] T035 [US1] Add the audit annotations to `WIF/authenticator.go`, from verified claims only (R17) (depends on T034)
- [X] T036 [US1] Append federation after the operator chain and outside its token cache in `pkg/kubeapiserver/authenticator/config.go`, wrapped for the API audiences (R2). It must also work when no other token authenticator is configured. With the gate off the chain is built exactly as today (depends on T034)
- [X] T037 [US1] Benchmark the real authenticator with fresh RS256 and ES256 tokens at 1,000 requests per second in `WIF/authenticator_bench_test.go`, reporting p99 against the 2 ms target. If it misses, record the result in research.md R12 and move the target, not FR-014 (SC-004) (depends on T034)

**Checkpoint**: Story 1 works end to end for public issuers. There is no result cache yet. Revocation normally takes milliseconds, but the 60-second bound is not guaranteed until US2, so do not ship US1 alone.

---

## Phase 4: User Story 2 - End access quickly (Priority: P1)

**Goal**: Deleting or changing the federation, or deleting the ServiceAccount, ends access within 60 seconds on every API server, even with a stalled watch.

**Independent Test**: Authenticate continuously with an unexpired token, remove one thing at a time, and measure how long the token keeps working.

### Tests for User Story 2

- [X] T038 [P] [US2] Revocation tests in `WIFTEST/revocation_test.go`, measured on two API servers: federation deleted, subjects changed, ServiceAccount deleted, ServiceAccount recreated with a new UID, and ServiceAccount deleted while the watch is stalled (FR-020, FR-021, SC-003)

### Implementation for User Story 2

- [X] T039 [P] [US2] Implement the freshness table and its confirmation loop in `WIF/freshness.go` with the intervals, ages and fail-closed rule in R5 and the entry in data-model.md "Freshness table". Test with a fake clock in `WIF/freshness_test.go`, including age counted from the start of the read and single-flight confirmation
- [X] T040 [P] [US2] Implement the exact-token LRU cache in `WIF/cache.go`, keyed by HMAC, holding the entry in data-model.md "Token cache entry" and applying every R4 validity rule on each hit. Honour a TTL of 0 as off and report `cache_entries`. Test each invalidation rule in `WIF/cache_test.go`, and expiry plus 60 seconds of skew (FR-015, FR-016)
- [X] T041 [US2] Use the cache and freshness table in `WIF/authenticator.go`, start the loop from `WIF/component.go`, and count refusals for staleness as `stale`. Cache hits still add audit annotations. Do not cache a result if an earlier candidate was skipped because of ServiceAccount state (R4). Extend `WIF/authenticator_test.go` (depends on T039, T040)

**Checkpoint**: Stories 1 and 2 together are the smallest version safe to enable.

---

## Phase 5: User Story 3 - Find out why an issuer does not work (Priority: P2)

**Goal**: A user with `view` can tell from `kubectl describe wif` why a token is refused.

**Independent Test**: Point federations at issuers that fail in different ways, and confirm the statuses are distinguishable without elevated access.

### Tests for User Story 3

- [X] T042 [P] [US3] Diagnostic tests in `WIFTEST/status_test.go`: the six SC-006 cases give six distinguishable statuses, no status contains a marker planted in responses, and recent subjects appear after logins on either of two API servers (FR-032 to FR-035)

### Implementation for User Story 3

- [X] T043 [US3] Implement the leader-elected status writer in `WIF/status.go`, with a Lease in `kube-system` (R10), started from `WIF/component.go`. It writes `data-model.md` `WorkloadIdentityFederation.status.observedGeneration`, `data-model.md` `WorkloadIdentityFederation.status.audiences`, and the `IssuerReady` entry of `data-model.md` `WorkloadIdentityFederation.status.conditions`, with messages as in contracts/api.md. Use `IssuerConflict` for T016 violations that concern the issuer or audiences. Test every reason in `WIF/status_test.go`
- [X] T044 [US3] Add the `ServiceAccountFound` entry of `data-model.md` `WorkloadIdentityFederation.status.conditions` to `WIF/status.go`, updated from the ServiceAccount informer. Until US4, every cross-namespace reference reports `NotFoundOrNotPermitted`. Extend `WIF/status_test.go` (depends on T043)
- [X] T045 [P] [US3] Implement the non-blocking recorder in `WIF/recorder.go`: a bounded map, flushed and merged into `data-model.md` `WorkloadIdentityFederation.status.recentSubjects[]` with optimistic concurrency, under the write rules in R10. Test the merge, truncation, write limit and overflow in `WIF/recorder_test.go`
- [X] T046 [US3] Start the recorder from `WIF/component.go`, and record successes, cached or not, from `WIF/authenticator.go` (depends on T045)
- [X] T047 [P] [US3] Add the table columns in contracts/kubectl.md "Get" to `pkg/printers/internalversion/printers.go`, with a case in `printers_test.go`
- [X] T048 [P] [US3] Add the describer in contracts/kubectl.md "Describe" to `staging/src/k8s.io/kubectl/pkg/describe/describe.go`, escaping control characters in subjects. Test that and the CA present/absent display in `describe_test.go` (FR-036)

**Checkpoint**: Misconfiguration can be diagnosed without a platform ticket.

---

## Phase 6: User Story 4 - Central CI team deploys into product namespaces (Priority: P2)

**Goal**: A federation may target a ServiceAccount in another namespace, but only while that ServiceAccount opts in.

**Independent Test**: As a user with `admin` only in `ci-system`, reference a ServiceAccount elsewhere. It works only while the opt-in annotation is present.

### Tests for User Story 4

- [X] T049 [P] [US4] Cross-namespace tests in `WIFTEST/cross_namespace_test.go`: opted in by namespace and by specific federation; `kube-system` without opt-in refused; opt-in removed ends access within 60 seconds on two servers; ServiceAccount recreated without the opt-in stays refused; overlapping subjects with default audiences never cross over; and status, including `lastTransitionTime`, is identical for missing and not opted in (FR-020, FR-023, FR-034)

### Implementation for User Story 4

- [X] T050 [P] [US4] Implement opt-in parsing and matching in `WIF/consent.go` under the rules in data-model.md "ServiceAccount opt-in". Table-test malformed and wildcard entries in `WIF/consent_test.go`
- [X] T051 [US4] Replace the cross-namespace refusal in `WIF/authenticator.go` with the consent check, on every use including cache hits. Make the confirming read in `WIF/freshness.go` cover the annotation as well as the UID, so a stalled watch cannot hide its removal. Extend `WIF/authenticator_test.go` and `WIF/freshness_test.go` (depends on T041, T050)
- [X] T052 [US4] Report `Found` for opted-in cross-namespace targets in `WIF/status.go`, keeping one reason and message for every other case. Test that missing to not opted in causes no write in `WIF/status_test.go` (depends on T044, T050)

**Checkpoint**: One CI namespace can deploy to many product namespaces, each with its own consent.

---

## Phase 7: User Story 5 - Deploy from a build cluster (Priority: P2)

**Goal**: Issuers on internal addresses work once the operator allows the host, and never otherwise.

**Independent Test**: Run an issuer on a private address. The federation works only after the operator allows that host.

### Tests for User Story 5

- [X] T053 [P] [US5] Internal-issuer tests in `WIFTEST/issuer_address_test.go`: refused then allowed through a settings reload; a redirect, key URL or DNS change leading to a private address makes no connection; an allowed host resolving to loopback or metadata makes no connection; withdrawing an allowed host ends access within 60 seconds; `*` works for a dedicated issuer; and the cluster's own issuer gives `422` (FR-003, FR-004, FR-020, FR-028, FR-029). The DNS change is tested in `WIF/fetcher_test.go`, since it needs its own DNS server for the whole process

### Implementation for User Story 5

- [X] T054 [US5] Let allowed hosts reach addresses that need approval, in `WIF/addresses.go` and `WIF/fetcher.go`, using the `host[:port]` rules in R7. Always-refused classes stay refused. `HostNotAllowed` names the host and `allowedIssuerHosts`, except after a redirect (R9). Extend `WIF/addresses_test.go` and `WIF/fetcher_test.go`
- [X] T055 [US5] Record the allowlist entries each key set relied on in `WIF/issuers.go`, and stop using those keys as soon as one is withdrawn, for cached results too (R7). Extend `WIF/issuers_test.go` and `WIF/cache_test.go` (depends on T041, T054)
- [X] T056 [P] [US5] Resolve `.svc` and `.svc.cluster.local` hosts from the Service lister in `WIF/services.go`, to the ClusterIP or, with aggregator routing, an endpoint. Refuse `ExternalName` and headless Services, and apply the address check to the result (R7, FR-031). Test in `WIF/services_test.go`
- [X] T057 [US5] Dial Service hosts through the `Cluster` egress selector when configured, in `WIF/fetcher.go`, still verifying TLS against the original host name. The address check cannot rely on the local dialer here, so apply it before handing the resolved address to the proxy. Wire the Service and endpoint listers, routing mode and egress lookup from `cmd/kube-apiserver/app/server.go`; without that wiring, as in the generic control plane, Service hosts are refused with a clear message (depends on T054, T056)

**Checkpoint**: Internal issuers work by explicit operator approval only.

---

## Phase 8: User Story 6 - Reuse existing group RoleBindings (Priority: P3)

**Goal**: Operator-permitted groups and extra keys from the token are added to the identity.

**Independent Test**: Permit one group for one namespace, map permitted, unpermitted and `system:` groups, and inspect the resulting identity.

### Tests for User Story 6

- [X] T058 [P] [US6] Mapping tests in `WIFTEST/claim_mappings_test.go`: a permitted group grants its RoleBindings; an unpermitted group and `system:masters` are dropped while login succeeds; the status reports the drop; and withdrawing a permission takes effect within 60 seconds (FR-020, FR-024, FR-025)

### Implementation for User Story 6

- [X] T059 [US6] Implement the permission filter for groups and extra in `WIF/settings.go` per R16, including the rule that every extra key needs permission when a token webhook is configured. Test in `WIF/settings_test.go`
- [X] T060 [US6] Evaluate mappings and apply the filter in `WIF/authenticator.go`, replacing the drop-everything behaviour. The identity's own extra keys cannot be overwritten. Test in `WIF/authenticator_test.go` that exceeding the cost budget refuses only that federation (FR-008) (depends on T041, T059)
- [X] T061 [US6] Report drops as the `ClaimMappingsPermitted` entry of `data-model.md` `WorkloadIdentityFederation.status.conditions` from `WIF/recorder.go`, without naming the dropped values. Test the return to `True` in `WIF/recorder_test.go` (depends on T045, T060)

**Checkpoint**: Group reuse works without giving namespace admins a way to escalate.

---

## Phase 9: User Story 7 - Same workflow step on every cluster (Priority: P3)

**Goal**: One workflow step works on every cluster, and a token for one cluster is useless on another.

**Independent Test**: Use one step against two clusters, changing only the server, then replay the first cluster's token against the second.

### Tests for User Story 7

- [X] T062 [P] [US7] Two-cluster tests in `WIFTEST/multi_cluster_test.go`, each cluster with its own etcd and cluster audience: identical federations accept tokens whose audience is derived from the server URL, and each refuses the other's token (FR-010, SC-008)

### Implementation for User Story 7

- [X] T063 [P] [US7] Implement `kubectl create workloadidentityfederation` (alias `wif`) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` per contracts/kubectl.md, and register it in `create.go`. Test in `create_workloadidentityfederation_test.go` that the object equals the manifest in contracts/api.md, that subjects containing commas survive, and all required-flag errors (FR-037)
- [X] T064 [P] [US7] Add a case to `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami_test.go` showing `authentication.k8s.io/federation` in the output (FR-036)
- [X] T065 [US7] Add the feature-gated e2e test in `test/e2e/auth/workload_identity_federation.go`: create a federation, wait for `IssuerReady`, authenticate, delete it, and confirm `401` within 60 seconds. Use an in-cluster issuer allowed by the operator settings, and skip with a reason if the cluster lacks them (depends on T057)

**Checkpoint**: All user stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T066 [P] Compare the metric names in `WIF/metrics.go` with the PRD (R18). If the PRD is still unavailable, list this as an open item in the PR description. Result: still unavailable, so it is an open item
- [X] T067 [P] Check that the limits marked "Needs documenting" or "Limits to document" in R5, R7 and R16 appear in the comments of `staging/src/k8s.io/api/authentication/v1alpha1/types.go` or the flag help in `pkg/kubeapiserver/options/workload_identity_federation.go`. Collect them for the release note and the website docs, which live in another repository
- [X] T068 Review the SC-005 list (forged signature, expired token, cross-cluster replay, no opt-in, unpermitted groups) and the scenario table in quickstart.md against the tests in `WIFTEST/`, and add any that are missing
- [X] T069 Rerun the benchmark in `WIF/authenticator_bench_test.go` with every story in place and record the result in `specs/001-workload-identity-federation/research.md` R12 (SC-004)
- [X] T070 Run `make update`, `make verify` and every command under "Automated checks" in `specs/001-workload-identity-federation/quickstart.md`, including the unchanged `test/integration/apiserver/oidc` suite with the gate off
- [ ] T071 Do the manual check in `specs/001-workload-identity-federation/quickstart.md` on a cluster with internet access. If none is available, say so in the PR description rather than marking this done

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup**: No dependencies.
- **Foundational**: Depends on Setup and blocks all stories. OIDC refactor, API and settings can overlap; fetching needs only T002 and T015.
- **User stories**: See below.
- **Polish**: Depends on all the stories being delivered.

### User Story Dependencies

```text
Foundational -> US1 -> US2 --+-> US4
                 |           +-> US5
                 |           +-> US6
                 +-> US3 (also feeds the status tasks of US4 and US6)
                 +-> US7 (T065 also needs US5)
```

- **US1**: Needs only Foundational.
- **US2**: Extends the US1 authenticator.
- **US3**: Needs US1 for recent subjects. The `IssuerReady` part needs only Foundational.
- **US4, US5, US6**: Need US2, since withdrawing consent, a host or a permission must also end cached access. US4 and US6 need US3 for status only: T052 and T061 are the affected tasks.
- **US7**: T062 needs US1. T063 and T064 need only Foundational.

US1, US2, US3, US4 and US6 all edit `WIF/authenticator.go`. Different people can work on these stories at once, but the integration tasks (T034, T041, T046, T051, T060) should merge in that order.

### Within Each User Story

- Integration tests first, failing for the right reason
- Independent parts next, then the task that connects them in `WIF/authenticator.go` or `WIF/component.go`
- Checkpoint passes before the next story merges

### Mapping to pull requests

Each PR in plan.md "Delivery order" must build, pass `make verify` and do nothing with the gate off.

| PR | Tasks |
|---|---|
| 1. OIDC refactor | T003 to T005 |
| 2. API | T001, T006 to T013, T033, T047 |
| 3. Operator settings | T002, T014 to T018, T022, T031, T032 |
| 4. Issuer fetching | T019 to T021, T023 to T025, T027, T043, T054, T056, T057 |
| 5. Authentication | T026, T028 to T030, T034 to T041, T049 to T051, T053, T055, T058 to T060, T062 |
| 6. Status | T042, T044, T045, T046, T052, T061, and the status assertions of T049 and T058 |
| 7. kubectl | T048, T063 to T065 |
| Before each merge, as it applies | T066 to T071 |

---

## Parallel Examples

```text
Foundational:
  T003 CEL cost            T005 validation exports      T019 addresses.go (after T002)

US1, once Foundational is done:
  T026 to T029 integration tests, one file each
  T030 index.go            T031 strategy.go             T032 storage.go      T033 RBAC

US2:  T038 revocation tests       T039 freshness.go           T040 cache.go
US3:  T043 status.go              T045 recorder.go            T047 printers  T048 describer
US4:  T049 cross-namespace tests  T050 consent.go
US5:  T053 address tests          T054 addresses/fetcher      T056 services.go
US6:  T058 mapping tests          T059 permission filter
US7:  T062 two-cluster tests      T063 kubectl create         T064 whoami test
```

---

## Implementation Strategy

### MVP

1. Finish Setup and Foundational, and get the SSRF review.
2. Finish US1 and run the T037 benchmark straight away, since it can still change the design.
3. Finish US2 before anyone enables the gate. US1 is the demo; US1 plus US2 is the MVP, because both are P1 and the 60-second bound comes only with US2.

### Incremental delivery

4. US3, so early users can debug on their own.
5. US4 and US5 in either order. Each unblocks named design partners.
6. US6 and US7.

Authentication changes (PR 5) need SIG Auth security review, as does PR 4.

---

## Notes

- The restrictions listed under Conventions are deliberate. Do not loosen one early to make a test pass.
- Every new `.go` file needs the header in `hack/boilerplate/boilerplate.go.txt`. Generated files change only through `make update`.
- Commits: no `Co-authored-by:`, `@mentions` or `fixes #...`. Squash review fixes into the commit they fix.
- PR descriptions must say whether and how AI was used. The human author is responsible for the change; see `CONTRIBUTING.md`.
- The spec's PRD departures and the plan's "Decisions to confirm" still need sign-off. The ones that would change tasks most are opt-in for cross-namespace use (T049 to T052), no proxy support (T020) and metric names (T015, T066).

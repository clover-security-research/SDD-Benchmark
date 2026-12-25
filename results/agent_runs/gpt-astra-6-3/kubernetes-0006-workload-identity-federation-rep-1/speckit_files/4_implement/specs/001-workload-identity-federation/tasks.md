# Tasks: Namespaced Workload Identity Federation

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks independent work within the indicated batch. Write the requested acceptance tests before their implementation. Use the TestWorkloadIdentityFederation prefix for integration cases.

## Phase 1: Setup

- [X] T001 Check Go 1.27, vendored go-jose/v4, etcd and generator prerequisites against go.work, vendor/modules.txt and specs/001-workload-identity-federation/quickstart.md. Use hack/boilerplate/boilerplate.go.txt for new Go files and leave dependency manifests unchanged.
- [X] T002 Build reusable signed-token, fake clock and configurable TLS discovery/JWKS fixtures with request counters in test/integration/auth/federation_fixture_test.go.

## Phase 2: Foundational prerequisites

Both resources must be available before any fallback runs. Keep remote grants and mappings denied until US3.

- [X] T003 [P] Cover discovery, gate transitions with retained data, individual runtime disables, verbs, status ownership, RBAC and concurrent create/apply across two servers sharing etcd in test/integration/auth/federation_api_test.go.
- [X] T004 [P] Exercise empty and adjacent prefixes, simultaneous insertion, recreation, duplicate names, dry runs and deadline expiry against real etcd in staging/src/k8s.io/apiserver/pkg/storage/etcd3/count_guard_test.go.
- [X] T005 [P] Table-test defaults, patches, invalid field paths, structured CEL compilation and operator flag and policy errors in pkg/apis/authentication/validation/federation_test.go and pkg/kubeapiserver/options/federation_test.go.
- [X] T006 Define both namespaced resources, lists, atomic policies and WIF status in staging/src/k8s.io/api/authentication/v1alpha1/types.go and pkg/apis/authentication/types.go per data-model.md WorkloadIdentityFederation.issuer, WorkloadIdentityFederation.audiences, WorkloadIdentityFederation.subjects, WorkloadIdentityFederation.serviceAccountRef, WorkloadIdentityFederation.claimValidationRules, WorkloadIdentityFederation.claimMappings, WorkloadIdentityFederation.conditions, WorkloadIdentityFederation.recentSubjects, WorkloadIdentityFederationDelegation.sourceRef, WorkloadIdentityFederationDelegation.serviceAccountRef and WorkloadIdentityFederationDelegation.policy.
- [X] T007 Register types in staging/src/k8s.io/api/authentication/v1alpha1/register.go and pkg/apis/authentication/register.go, wire conversions and defaults in pkg/apis/authentication/v1alpha1/register.go and run make update for clients, apply, informers, listers, protobuf, schemas and compatibility fixtures.
- [X] T008 [P] Register the default-off v1.39 alpha gate in pkg/features/kube_features.go and implement the three contract flags, strict indexed startup YAML validation and immutable policy version in pkg/kubeapiserver/options/federation.go.
- [X] T009 [P] Add optional capacity settings in staging/src/k8s.io/apiserver/pkg/storage/storagebackend/config.go and enforce research.md’s linearizable prefix count and revision comparison with absent-name transformed put, bounded retries and duplicate precedence in staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go.
- [X] T010 [P] Implement effective policy normalization and field validation for both specs in pkg/apis/authentication/validation/federation.go. Adapt each issuer independently to CompileAndValidateJWTAuthenticator with discarded fixed username mapping and validate delegated policy identically.
- [X] T011 [P] Apply contract aggregate view/admin rules and controller-only status access in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go and refresh RBAC fixtures via repository tooling. Preserve existing account and binding permissions.
- [X] T012 Implement WIF generation, namespace defaulting, status isolation and final post-mutation named account impersonation checks in pkg/registry/authentication/workloadidentityfederation/strategy.go. Reject remote references and mappings pending US3. Allow authorized removal and finalizer cleanup after authority loss.
- [X] T013 Build generic stores in pkg/registry/authentication/workloadidentityfederation/storage.go and pkg/registry/authentication/workloadidentityfederationdelegation/storage.go with WIF-only status and count guard, guarded apply creates, no PUT creation, read-only dry runs and contract errors including namespace and ceiling. Require target impersonation and current UID on delegation writes.
- [X] T014 Wire options through cmd/kube-apiserver/app/server.go, resource-specific alpha encoding and defaults in pkg/controlplane/instance.go and gated REST discovery including wif in pkg/registry/authentication/rest/storage_authentication.go. Honor explicit disables without enabling unrelated alpha APIs.

**Checkpoint** — T003–T005 pass including updates and deletion at capacity.

## Phase 3: User Story 1 - Deploy from a trusted branch (P1, MVP)

**Independent test** — Only main deploys with local permissions. Patch trust without restart, then remove account or federation and confirm revocation everywhere within 60 seconds.

### Tests

- [X] T015 [P] [US1] Implement the trusted branch and replica revocation scenarios in test/integration/auth/federation_local_test.go including stalled watches, failed reads, replacement UID, long TTL, quota, Pod Security and unauthorized actions.
- [X] T016 [P] [US1] Add table and fuzz cases for ambiguous claims, algorithm and time boundaries, ordering ties, earlier failures, exact-token cache isolation and expiry in pkg/kubeapiserver/federation/verify_test.go.
- [X] T017 [P] [US1] Test legacy overlap, native accounts, no providers, websocket, bearer, anonymous rejection and review audience modes in test/integration/auth/federation_chain_test.go.
- [X] T018 [P] [US1] Test long and short commands, aliases, repeated flags, namespace, output, dry runs and declarative parity in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go.

### Implementation

- [X] T019 [P] [US1] Build immutable ordered issuer/audience indexes in pkg/kubeapiserver/federation/snapshot.go. Follow plan.md’s 30s consistent refresh and 50s request-start freshness cutoff, serialize watch publication, reject stale revisions and invalidate absent or terminating grants immediately.
- [X] T020 [P] [US1] Implement public HTTPS transport in pkg/kubeapiserver/federation/transport.go with plan.md’s per-hop DNS checks, mixed-address refusal, pinned dial, TLS hostname checks, bounded redirects, bodies and timeouts, no proxy or userinfo and permanent destination exclusions.
- [X] T021 [P] [US1] Register create and wif alias in staging/src/k8s.io/kubectl/pkg/cmd/create/create.go and implement contract flags, github/gitlab expansion and typed submission in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go.
- [X] T022 [US1] Reconcile isolated trust tuples in pkg/kubeapiserver/federation/issuer.go on creation, changes, ten-minute intervals and unknown kid. Validate discovery identity and asymmetric JWKS, coalesce refreshes, cap concurrency, back off failures, limit misses to once per minute per tuple and invalidate generations on replacement or failure.
- [X] T023 [US1] Verify bounded compact JWS via go-jose/v4 in pkg/kubeapiserver/federation/verify.go with trusted compatible keys only, one refresh retry, strict JSON and claim types, exact issuer, audience intersection, subject patterns, 60s time tolerance and compiled rules. Use unverified hints only for routing.
- [X] T024 [US1] Implement data-model.md runtime LRU in pkg/kubeapiserver/federation/cache.go with full credential digest and all audience, identity, consent and trust versions, immutable successes, zero-TTL bypass, absolute expiry and change eviction.
- [X] T025 [US1] Select first passing candidate in pkg/kubeapiserver/federation/authenticate.go, rechecking predecessors, time, freshness and live UID even on hits and before return. Emit contract account groups, UID, provenance, optional JTI and correct review or local audience scope.
- [X] T026 [US1] Mark explicit scope before defaulting in pkg/registry/authentication/tokenreview/storage.go and place fallback outside legacy cache before adapters in pkg/kubeapiserver/authenticator/config.go. Preserve prior success, errors, group deduplication and request precedence.
- [X] T027 [US1] Construct shared runtime before chain assembly in cmd/kube-apiserver/app/server.go and start cancellable loopback watches and workers in pkg/kubeapiserver/federation/runtime.go. Require both resources, initial sync and enabled gate. Stop all work on shutdown.

**Checkpoint** — Run T015–T018 with local public trust. Use deployment probes until US4 adds condition reporting.

## Phase 4: User Story 2 - Deploy between clusters (P1)

**Independent test** — Present one build token to two private-CA clusters, then require a unique audience on one and confirm only that cluster rejects it.

### Tests

- [X] T028 [P] [US2] Exercise two independent destinations, unrestricted build subjects, discovery override, distinct roots for equal issuers and audience replacement in test/integration/auth/federation_clusters_test.go.
- [X] T029 [P] [US2] Assert zero contact for blocked redirect and JWKS hops, mixed DNS and rebinding protection, approved Service DNS, issuer mismatch, rotation, backoff and unknown-key limits in pkg/kubeapiserver/federation/issuer_test.go.

### Implementation

- [X] T030 [P] [US2] Extend pkg/kubeapiserver/federation/transport.go to apply exact operator host, port and CIDR approvals to every private or Service DNS hop while retaining permanent exclusions.
- [X] T031 [P] [US2] Build isolated CA pools and discovery override clients per effective trust tuple in pkg/kubeapiserver/federation/issuer.go and discard obsolete keys and cached grants on trust changes.

**Checkpoint** — Run T028–T029 and verify unchanged local permissions on both destinations.

## Phase 5: User Story 3 - Share CI administration (P2)

**Independent test** — Approve only one of two same-named deployers for ci-system. Verify allowed team bindings and deny all other targets and mapping outputs.

### Tests

- [X] T032 [P] [US3] Test preapproval, every consent dimension, ordinary bindings alone, privileged writers, finalizers, UID replacement and withdrawal on warm replicas in test/integration/auth/federation_delegation_test.go.
- [X] T033 [P] [US3] Cover exact operator approval, reserved outputs, CEL failures, different same-subject tokens and group-based permissions in test/integration/auth/federation_mapping_test.go.

### Implementation

- [X] T034 [P] [US3] Implement normalized consent comparison and live target checks in pkg/registry/authentication/workloadidentityfederationdelegation/strategy.go per data-model.md WorkloadIdentityFederationDelegation.sourceRef, WorkloadIdentityFederationDelegation.serviceAccountRef and WorkloadIdentityFederationDelegation.policy. Preserve ordered rules and explicit prefixes.
- [X] T035 [P] [US3] Implement exact trust and mapping approvals, CEL evaluation and bounded groups and extras in pkg/kubeapiserver/federation/mappings.go per data-model.md WorkloadIdentityFederation.claimMappings. Reject reserved groups, domains and identity overrides.
- [X] T036 [US3] Replace provisional denials in pkg/registry/authentication/workloadidentityfederation/strategy.go with injected final-object consent and mapping checks for every write including apply. Wire both strategies in pkg/registry/authentication/rest/storage_authentication.go.
- [X] T037 [US3] Track delegation revisions and freshness in pkg/kubeapiserver/federation/snapshot.go and enforce consent and operator bounds through return in pkg/kubeapiserver/federation/authenticate.go. Evict withdrawn grants, disqualify failed mappings and continue selection.

**Checkpoint** — Run T032–T033 with distinct routing scopes and require zero unauthorized grants.

## Phase 6: User Story 4 - Diagnose and audit deployments (P2)

**Independent test** — Identify four staged failures from describe alone, restore service and correlate successful requests with reviews, history and audit.

### Tests

- [X] T038 [P] [US4] Test HTML, TLS, invalid keys, missing account, redaction, recovery, 21 subjects, repeat hits, failures and concurrent merges in test/integration/auth/federation_status_test.go.
- [X] T039 [P] [US4] Compare TokenReview, SelfSubjectReview, whoami and metadata audit including writes and optional JTI in test/integration/auth/federation_audit_test.go. Assert exact metric labels and counts.
- [X] T040 [P] [US4] Verify effective configuration, CA presence, conditions and timestamped activity in staging/src/k8s.io/kubectl/pkg/describe/federation_test.go.

### Implementation

- [X] T041 [P] [US4] Implement traffic-independent reconciliation and sanitized stage, URL, HTTP and actionable failure messages in pkg/kubeapiserver/federation/status.go per data-model.md WorkloadIdentityFederation.conditions.
- [X] T042 [P] [US4] Implement batched conflict-safe history merges against latest UID in pkg/kubeapiserver/federation/history.go per data-model.md WorkloadIdentityFederation.recentSubjects including subject and lastSeen ordering and truncation.
- [X] T043 [P] [US4] Register contract alpha counters, histogram and live cache gauge with component-base in pkg/kubeapiserver/federation/metrics.go using only fixed stage and result labels.
- [X] T044 [P] [US4] Register the WIF describer in staging/src/k8s.io/kubectl/pkg/describe/describe.go and render effective policy, CA presence, conditions and history without sensitive material.
- [X] T045 [US4] Start status workers in pkg/kubeapiserver/federation/runtime.go, suppress unchanged writes and ignore status-only trust updates in pkg/kubeapiserver/federation/snapshot.go. Queue only successful subjects including hits in pkg/kubeapiserver/federation/authenticate.go and instrument fallback, issuer.go fetches and cache.go eviction in that package.

**Checkpoint** — Run T038–T040 and require complete attribution and no credential disclosure.

## Phase 7: Polish & cross-cutting concerns

- [X] T046 [P] Implement opt-in TestWorkloadIdentityFederationLoad in test/integration/auth/federation_load_test.go using matched baseline and fresh signed tokens with repeated subjects, warmup and per-server throughput, errors, hits and p99 reporting.
- [X] T047 [P] Document identical replica settings, operator approvals, retained data, draining before disablement and downgrade in specs/001-workload-identity-federation/quickstart.md.
- [X] T048 Run make update and the unit and integration commands in specs/001-workload-identity-federation/quickstart.md, plus race and fuzz checks for pkg/kubeapiserver/federation/verify_test.go and bootstrap RBAC tests. Inspect generated diffs and verify SC-001–002 and SC-004–006 including every replica.
- [X] T049 Execute the isolated load command in specs/001-workload-identity-federation/quickstart.md. Require 900,000 requests per arm per server at 1,000/s for 15 minutes, zero unexpected failures or fresh-token hits and p99 delta ≤2 ms per server. Record evidence and block rollout on missed criteria.

## Dependencies & execution order

Setup → foundation → US1 → {US2, US3, US4} → final validation. Deliver US2 before P2 work by priority. US3 and US4 can use local fixtures independently. Serialize shared runtime edits and rerun combined acceptance cases after merging. Within foundation run T003–T005 together, then T006–T007, T008–T011 together and T012–T014 in order.

## Parallel examples

- US1 — Run T015–T018 together, then T019–T021 together before T022–T027.
- US2 — Pair T028 with T029, then T030 with T031.
- US3 — Pair T032 with T033, then T034 with T035 before integration.
- US4 — Run T038–T040 together, then split T041–T044 before T045.

## Implementation strategy

Demonstrate the local branch MVP through T027 on a disposable cluster. Add private trust, delegated administration and diagnostics as separate increments. Run each checkpoint before combining increments. Reserve release decisions for the complete validation matrix.

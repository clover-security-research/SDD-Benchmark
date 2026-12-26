# Tasks: Namespaced Workload Identity Federation

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks independent work within the indicated batch. Write the verification cases before implementing each story. Use the interface contract for exact wire values and errors.

## Phase 1: Setup

- [X] T001 Check the Go toolchain against ./go.work, confirm existing go-jose/v4 and CEL dependencies in go.mod and prepare integration etcd per specs/001-workload-identity-federation/quickstart.md. Use hack/boilerplate/boilerplate.go.txt for new Go files.
- [X] T002 Build reusable rotating TLS discovery/JWKS, signed token, clock and contact-count fixtures in test/integration/auth/federation_fixture_test.go with disposable keys and no credential logging.

## Phase 2: Foundational prerequisites

Complete before any story. Keep unsupported remote grants and unevaluated policies ineligible throughout incremental delivery.

- [X] T003 [P] Register the default-off v1.39 alpha gate in pkg/features/kube_features.go.
- [X] T004 [P] Define both namespaced resources and lists with metadata, structural list markers and protobuf tags in staging/src/k8s.io/api/authentication/v1alpha1/types.go and pkg/apis/authentication/types.go. Register in corresponding register.go files and pkg/apis/authentication/v1alpha1/register.go. Follow data-model.md WorkloadIdentityFederation.spec.issuer, WorkloadIdentityFederation.spec.audiences, WorkloadIdentityFederation.spec.subjects, WorkloadIdentityFederation.spec.serviceAccountRef, WorkloadIdentityFederation.spec.claimValidationRules, WorkloadIdentityFederation.spec.claimMappings, WorkloadIdentityFederation.status.conditions, WorkloadIdentityFederation.status.recentSubjects and WorkloadIdentityFederationApproval.spec.
- [X] T005 [P] Implement strict startup policy parsing and exact trust and output permission matching in pkg/kubeapiserver/authenticator/federation/policy.go. Cover omitted policy, invalid destinations, CA pinning and reserved outputs in pkg/kubeapiserver/authenticator/federation/policy_test.go.
- [X] T006 Implement defaults and conversion registration in pkg/apis/authentication/v1alpha1/defaults.go and pkg/apis/authentication/v1alpha1/conversion.go per data-model.md WorkloadIdentityFederation.spec.audiences and WorkloadIdentityFederation.spec.serviceAccountRef. Run make update for conversions, schemas, serialization, discovery clients, listers, informers and apply configurations under staging/src/k8s.io/client-go/.
- [X] T007 Extract reusable issuer and CEL validation in staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go and apply it in pkg/apis/authentication/validation/federation.go per data-model.md WorkloadIdentityFederation.spec.issuer, WorkloadIdentityFederation.spec.subjects, WorkloadIdentityFederation.spec.audiences, WorkloadIdentityFederation.spec.serviceAccountRef, WorkloadIdentityFederation.spec.claimValidationRules and WorkloadIdentityFederation.spec.claimMappings. Reject forbidden mapping keys before pruning in staging/src/k8s.io/apiserver/pkg/endpoints/handlers/federation.go across create, update, patch and apply, including permissive decoding.
- [X] T008 Implement grant main/status isolation, generation and history lifecycle in pkg/registry/authentication/workloadidentityfederation/strategy.go and immutable approval validation in pkg/registry/authentication/workloadidentityfederationapproval/strategy.go per data-model.md WorkloadIdentityFederation.status.conditions, WorkloadIdentityFederation.status.recentSubjects, WorkloadIdentityFederationApproval.spec.sourceRef.namespace, WorkloadIdentityFederationApproval.spec.sourceRef.name, WorkloadIdentityFederationApproval.spec.sourceRef.uid, WorkloadIdentityFederationApproval.spec.sourceRef.generation, WorkloadIdentityFederationApproval.spec.serviceAccountRef.name and WorkloadIdentityFederationApproval.spec.serviceAccountRef.uid. Enforce operator mapping permissions on writes.
- [X] T009 Bind and validate all three contract flags in pkg/kubeapiserver/options/authentication.go and unify gate and runtime resource selection in pkg/controlplane/instance.go. Reject partial activation and prevent runtime overrides of a disabled gate.
- [X] T010 Implement namespaced stores in pkg/registry/authentication/workloadidentityfederation/storage.go and pkg/registry/authentication/workloadidentityfederationapproval/storage.go. Install contract routes, wif alias and grant-only status in pkg/registry/authentication/rest/storage_authentication.go, configure storage encoding in pkg/controlplane/apiserver/config.go and APIService priority in cmd/kube-apiserver/app/aggregator.go.
- [X] T011 Set contract aggregation and internal publisher permissions in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go. Verify scoped verbs, status isolation and unchanged account and binding rights in test/integration/auth/federation_rbac_test.go.
- [X] T012 Exercise discovery, CRUD/watch, schema round trips, aliases, field causes, permissive override rejection, immutable consent, status conflicts and gate combinations against etcd in test/integration/auth/federation_api_test.go.

## Phase 3: User Story 1 – Deploy from a trusted branch (P1, MVP)

**Goal** Allow namespace admins to configure local deployment trust.
**Independent test** On two clean clusters change only the destination. Main creates a deployment, a different branch gets 401 and main gets 403 for secrets.

### Tests

- [X] T013 [P] [US1] Cover contract create syntax, completion, repeated literal values, aliases, dry runs and manifest parity in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go.
- [X] T014 [P] [US1] Add table and fuzz cases for ambiguous JWTs, algorithms, signatures, time boundaries, audience forms and subject patterns in pkg/kubeapiserver/authenticator/federation/verify_test.go.
- [X] T015 [P] [US1] Test discovery isolation, refresh clocks, TLS, DNS rebinding, mixed addresses, route selection and zero prohibited contacts across redirects in pkg/kubeapiserver/authenticator/federation/discovery_test.go.
- [X] T016 [P] [US1] Test branch outcomes, first passing candidate including timestamp ties, live UID, attribution, admission, Pod Security and quota in test/integration/auth/federation_branch_test.go.

### Implementation

- [X] T017 [P] [US1] Implement and register typed create, wif alias, completion, provider expansion, namespace, output and dry-run behavior in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go and staging/src/k8s.io/kubectl/pkg/cmd/create/create.go.
- [X] T018 [P] [US1] Build bounded HTTPS transport in pkg/kubeapiserver/authenticator/federation/transport.go per plan.md, checking every hop and resolved address, pinning dials with original TLS names, disabling proxies and enforcing service versus server egress.
- [X] T019 [P] [US1] Implement bounded routing parse and go-jose verification in pkg/kubeapiserver/authenticator/federation/verify.go per plan.md FR-008–012. Ignore supplied key locations, enforce compatible asymmetric keys and recheck verified claims with skew.
- [X] T020 [US1] Implement reference-counted discovery workers in pkg/kubeapiserver/authenticator/federation/discovery.go keyed by full trust configuration. Bound concurrency, sizes and retries, atomically publish verified snapshots, enforce scheduled and unknown-kid refresh intervals and research.md hard expiry, and release unused workers.
- [X] T021 [US1] Index synchronized grants by issuer, audience, target and configuration in pkg/kubeapiserver/authenticator/federation/index.go. Precompile subjects, deduplicate and order candidates per plan.md, ignore status-only churn and require fresh consistent grant and account reads before success. Skip terminating, remote and pending-policy candidates.
- [X] T022 [US1] Compose first-success verification and fresh account user.Info with contract groups and attribution in pkg/kubeapiserver/authenticator/federation/authenticator.go. Preserve local audience scope and never issue local credentials.
- [X] T023 [US1] Wire fallback outside native caches before bearer and WebSocket adapters in pkg/kubeapiserver/authenticator/config.go including native-free mode. Preserve prior outcomes on failure and prevent anonymous downgrade. Start gated loopback watches and workers with sync and shutdown handling in cmd/kube-apiserver/app/server.go.
- [X] T024 [US1] Automate create and manifest parity in test/cmd/federation.sh and run the two-cluster branch exercise in specs/001-workload-identity-federation/quickstart.md.

## Phase 4: User Story 2 – Control and revoke access (P1)

**Goal** Bound resource use and trust lifetime across servers.
**Independent test** Race 51 creations, verify 50 persist, preserve native identity and require every server to deny deleted trust within 60 seconds even with stalled watches.

### Tests

- [X] T025 [P] [US2] Exercise concurrent POST/apply, duplicate names, lowered limits, dry-run, status churn and contract errors in test/integration/auth/federation_limit_test.go.
- [X] T026 [P] [US2] Test native cache precedence, bound tokens, explicit/default TokenReview parity, incompatible audiences and failed bearer behavior in test/integration/auth/federation_review_test.go.
- [X] T027 [P] [US2] Test HA deletion, account replacement, GitOps churn, watch partitions, zero TTL, stale read races, disable and restart with stored grants in test/integration/auth/federation_revocation_test.go.

### Implementation

- [X] T028 [P] [US2] Add opt-in namespace capacity to staging/src/k8s.io/apiserver/pkg/storage/storagebackend/config.go and implement research.md revision-guarded prefix transactions for Create and missing GuaranteedUpdate in staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go with bounded cancellable retries and normal transforms.
- [X] T029 [P] [US2] Mark explicit audiences before defaulting in pkg/registry/authentication/tokenreview/storage.go and implement contract intersection and failure responses in pkg/kubeapiserver/authenticator/federation/audiences.go.
- [X] T030 [P] [US2] Build bounded candidate-only LRU and coalesced dependency reads in pkg/kubeapiserver/authenticator/federation/cache.go per plan.md with revision guards, 30-second refresh, 50-second cutoff, shorter TTL precedence and zero bypass. Test deadlines and eviction in pkg/kubeapiserver/authenticator/federation/cache_test.go.
- [X] T031 [US2] Propagate capacity only to grant storage in pkg/registry/authentication/workloadidentityfederation/storage.go through pkg/controlplane/apiserver/config.go. Translate capacity and retry exhaustion to contract errors while preserving existing-object semantics.
- [X] T032 [US2] Connect invalidation in pkg/kubeapiserver/authenticator/federation/index.go and integrate audience checks, fresh token evaluation and final dependency revision checks in pkg/kubeapiserver/authenticator/federation/authenticator.go. Verify disable-before-downgrade and unrelated API continuity per specs/001-workload-identity-federation/quickstart.md.

## Phase 5: User Story 3 – Delegate central deployment (P2)

**Goal** Require revocable destination consent.
**Independent test** Route two repositories to separately approved accounts, deny a binding-only third and withdraw the final approval within the HA deadline.

### Tests

- [X] T033 [P] [US3] Cover contract approval creation, multiple approvals, target isolation and recreation of either resource in test/integration/auth/federation_consent_test.go.
- [X] T034 [P] [US3] Test generation changes, terminating approvals and last-match withdrawal under stalled watches in pkg/kubeapiserver/authenticator/federation/consent_test.go.

### Implementation

- [X] T035 [US3] Implement exact live consent indexing in pkg/kubeapiserver/authenticator/federation/consent.go per data-model.md WorkloadIdentityFederationApproval.spec.sourceRef and WorkloadIdentityFederationApproval.spec.serviceAccountRef. Start synchronized approval watches in cmd/kube-apiserver/app/server.go.
- [X] T036 [US3] Include consent revisions in pkg/kubeapiserver/authenticator/federation/cache.go and replace remote exclusion with final consent checks in pkg/kubeapiserver/authenticator/federation/authenticator.go. Run multi-server withdrawal trials in test/integration/auth/federation_consent_test.go.

## Phase 6: User Story 4 – Deploy from a build cluster and reuse group permissions (P2)

**Goal** Apply claim policy and authorized extensions to a fixed account.
**Independent test** Two build subjects reach one runtime account. Only approved release groups gain binding access. Missing claims fail.

### Tests

- [X] T037 [P] [US4] Test contract policy pins, invalid CEL, cost exhaustion, wrong types, reserved keys and output denial in pkg/kubeapiserver/authenticator/federation/claims_test.go.
- [X] T038 [P] [US4] Exercise build issuer routing, empty subjects, group RBAC, extra parity, changed warm claims and restart after permission removal in test/integration/auth/federation_claims_test.go.

### Implementation

- [X] T039 [US4] Compile on spec change in pkg/kubeapiserver/authenticator/federation/index.go and evaluate with existing authentication CEL interfaces in pkg/kubeapiserver/authenticator/federation/claims.go per data-model.md WorkloadIdentityFederation.spec.claimValidationRules and WorkloadIdentityFederation.spec.claimMappings.
- [X] T040 [US4] Replace pending-policy exclusion in pkg/kubeapiserver/authenticator/federation/authenticator.go with per-request evaluation and operator checks on every output. Deduplicate groups, preserve fixed identity and continue to later candidates on errors.

## Phase 7: User Story 5 – Diagnose and audit a deployment (P2)

**Goal** Show safe readiness and recent successes and attribute each request.
**Independent test** Diagnose HTML 502, CA failure and absent account via describe alone. Recover readiness and match every sampled audit event to whoami and the winning grant.

### Tests

- [X] T041 [P] [US5] Test contract describe rendering and missing status in staging/src/k8s.io/kubectl/pkg/describe/federation_test.go.
- [X] T042 [P] [US5] Test redaction, degraded keys, shared fan-out, concurrent merges, obsolete work, 21 subjects, repeats and failure exclusion in pkg/kubeapiserver/authenticator/federation/status_test.go.
- [X] T043 [P] [US5] Assert contract metrics, grant write audit, optional JTI and identity parity across reviews and audit in test/integration/auth/federation_observability_test.go.

### Implementation

- [X] T044 [P] [US5] Implement safe endpoint, HTTP and transport diagnostics with bounded allowlisted excerpts per plan.md in pkg/kubeapiserver/authenticator/federation/diagnostics.go.
- [X] T045 [P] [US5] Register typed spec, condition, message and history output in staging/src/k8s.io/kubectl/pkg/describe/describe.go and exercise describe and auth whoami in test/cmd/federation.sh.
- [X] T046 [P] [US5] Define ALPHA component-base collectors and exact bounded result labels per contracts/interfaces.md in pkg/kubeapiserver/authenticator/federation/metrics.go.
- [X] T047 [US5] Implement optimistic multi-writer publisher in pkg/kubeapiserver/authenticator/federation/status.go per data-model.md WorkloadIdentityFederation.status.conditions and WorkloadIdentityFederation.status.recentSubjects. Merge newest observations on conflicts, discard stale work and batch successes every five seconds.
- [X] T048 [US5] Connect condition fan-out and fetch metrics in pkg/kubeapiserver/authenticator/federation/discovery.go, account changes in pkg/kubeapiserver/authenticator/federation/index.go, entry gauge in pkg/kubeapiserver/authenticator/federation/cache.go and once-per-attempt results and winning history in pkg/kubeapiserver/authenticator/federation/authenticator.go. Bind publisher lifetime to cmd/kube-apiserver/app/server.go.

## Phase 8: Polish & cross-cutting concerns

- [X] T049 Run make update and inspect generated changes under staging/src/k8s.io/api/authentication/v1alpha1/ and staging/src/k8s.io/client-go/ plus bootstrap, feature and metrics fixtures. Resolve drift at source only.
- [X] T050 Run specs/001-workload-identity-federation/quickstart.md package and integration commands, affected staging and control-plane tests, race and fuzz suites and test/cmd/federation.sh. Record failures and rerun after fixes.
- [X] T051 Execute the HA, 100-team, 140-cluster and matched fresh-token latency trials in specs/001-workload-identity-federation/quickstart.md. Record sanitized SC-001–005 outcomes and per-server throughput, errors and p99 deltas against spec.md thresholds. Remove disposable resources and credentials.

## Dependencies & execution order

Setup → foundation → US1 → US2 → (US3 and US4) → US5 → polish.
US3 and US4 independently extend US2. Serialize their shared authenticator edits. US5 can start its isolated tests after foundation and integrates last to cover all paths. Within each story establish failing tests, implement prerequisites, wire consumers and pass the independent test before advancing.

## Parallel examples

| Batch | Independent tasks |
|---|---|
| Foundation | T003, T004, T005 |
| US1 | T013–T016 together, then T017–T019 together |
| US2 | T025–T027 together, then T028–T030 together |
| US3 | T033 with T034 |
| US4 | T037 with T038 |
| US5 | T041–T043 together, then T044–T046 together |

## Implementation strategy

Demonstrate US1 on disposable clusters with fresh reads and local grants only. Complete US2 before HA rollout. Validate delegation and claim extensions separately, then reconcile telemetry and audit. Keep the gate off until every server supports the resources and shares operator policy and limits. Disable everywhere before downgrade and review retained grants before reactivation.

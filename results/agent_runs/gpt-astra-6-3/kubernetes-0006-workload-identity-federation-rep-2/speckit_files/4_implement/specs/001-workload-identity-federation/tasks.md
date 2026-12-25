# Tasks: Namespaced Workload Identity Federation

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md).

Paths start at repository root. [P] marks independent work within a ready batch. Apply hack/boilerplate/boilerplate.go.txt to new Go files. Keep staging independent of the root module. Use vendored dependencies and regenerate exclusively through make update.

## Phase 1: Setup

- [X] T001 Trace the cached union in pkg/kubeapiserver/authenticator/config.go and audience substitution in pkg/registry/authentication/tokenreview/storage.go against research.md and run the quickstart package baseline.
- [X] T002 Build reusable controlled HTTPS discovery, JWKS, signed token, fake time and multi-server etcd fixtures in test/integration/auth/federation_fixture_test.go with isolated client credentials and cleanup.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Register the default-off v1.39 alpha gate in pkg/features/kube_features.go and cover gate and runtime API combinations in pkg/controlplane/instance_test.go.
- [X] T004 [P] Define both resources and lists in staging/src/k8s.io/api/authentication/v1alpha1/types.go and pkg/apis/authentication/types.go per contracts/interfaces.md and data-model.md definitions for WorkloadIdentityFederation.metadata, WorkloadIdentityFederation.spec, WorkloadIdentityFederation.status, WorkloadIdentityFederationApproval.metadata and WorkloadIdentityFederationApproval.spec. Include patch and list semantics.
- [X] T005 Register both kinds in staging/src/k8s.io/api/authentication/v1alpha1/register.go and pkg/apis/authentication/register.go and connect version conversions and defaults in pkg/apis/authentication/v1alpha1/register.go. Run make update for schemas, clients, informers, serialization and gate artifacts.
- [X] T006 [P] Implement strict startup policy loading and default denial for destinations and mappings in pkg/kubeapiserver/authenticator/federation/policy.go with malformed and absent policy cases in pkg/kubeapiserver/authenticator/federation/policy_test.go.
- [X] T007 [P] Exercise concurrent allocation, missing index bootstrap, retry, dry-run, generated names, finalization, collection deletion and reduced limits in staging/src/k8s.io/apiserver/pkg/storage/etcd3/federation_test.go.
- [X] T008 Implement optional create and final-delete transaction constraints in staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go and pass configuration through staging/src/k8s.io/apiserver/pkg/storage/storagebackend/config.go. Preserve unconstrained behavior.
- [X] T009 Implement the private namespace slot map in pkg/registry/authentication/workloadidentityfederation/slots.go using consistent bootstrap, revision comparisons, UID-safe release, conflict retry and retained empty maps per plan.md. Return namespace-specific Forbidden errors.
- [X] T010 Wire and validate all three contract flags and policy loading in pkg/kubeapiserver/options/authentication.go and pkg/controlplane/instance.go. Derive one activation decision for storage, workers and authentication. Test invalid settings in pkg/kubeapiserver/options/authentication_test.go.

**Checkpoint** — Generated types build, storage tests pass and inactive servers start without federation dependencies.

## Phase 3: User Story 1 - Deploy from a trusted branch (P1, MVP)

**Independent test** — Use the quickstart main and other branch credentials with a local deployer. Verify deployment, forbidden secret reads, rejection of the other branch and removal on every replica within 60 seconds. Use direct requests until reporting lands.

### Tests

- [X] T011 [P] [US1] Cover invalid creates, merged patches, defaults, repeated issuers, subject patterns, CA parsing, status isolation and generation in pkg/apis/authentication/validation/federation_test.go and pkg/registry/authentication/workloadidentityfederation/strategy_test.go.
- [X] T012 [P] [US1] Race 51 creates across servers and check capacity recovery, role matrix, last valid policy, disabled discovery, retained data and re-enable in test/integration/auth/federation_storage_test.go.
- [X] T013 [P] [US1] Exercise redirects, address restrictions, egress, private roots, malformed metadata, rotation, throttling, sharing boundaries and isolated recovery in pkg/kubeapiserver/authenticator/federation/provider_test.go.
- [X] T014 [P] [US1] Test malformed tokens, signatures with identical claims, skew boundaries, cache expiry and disablement, ordering, failed candidate continuation and stale state in pkg/kubeapiserver/authenticator/federation/token_test.go.
- [X] T015 [P] [US1] Exercise branch deployment, RBAC, Pod Security, quota, operator precedence, local bound-token deletion, live edits, stalled watches and sustained removal across replicas in test/integration/auth/federation_test.go.
- [X] T016 [P] [US1] Cover both command names, provider aliases, explicit URLs, repeated flags, required arguments, output and both dry-run modes in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go.

### Implementation

- [X] T017 [US1] Extract structured issuer checks in staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go and implement field errors and defaulting in pkg/apis/authentication/validation/federation.go and pkg/apis/authentication/v1alpha1/defaults.go per data-model.md WorkloadIdentityFederation.spec.issuer.url, WorkloadIdentityFederation.spec.issuer.discoveryURL, WorkloadIdentityFederation.spec.issuer.certificateAuthority, WorkloadIdentityFederation.spec.serviceAccount.name, WorkloadIdentityFederation.spec.serviceAccount.namespace, WorkloadIdentityFederation.spec.subjects and WorkloadIdentityFederation.spec.audiences. Reject unsupported advanced policies until US4.
- [X] T018 [US1] Implement main and status strategies in pkg/registry/authentication/workloadidentityfederation/strategy.go per data-model.md WorkloadIdentityFederation.metadata.generation, WorkloadIdentityFederation.spec and WorkloadIdentityFederation.status. Validate merged updates and reset protected fields.
- [X] T019 [US1] Connect namespaced CRUD, watch, wif short name, system status and federation-only slot enforcement in pkg/registry/authentication/workloadidentityfederation/storage.go and pkg/registry/authentication/rest/storage_authentication.go under dual enablement.
- [X] T020 [US1] Apply contract admin, edit and view rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go while preserving existing account and role rights. Run make update for fixtures and defaults.
- [X] T021 [P] [US1] Build bounded credential-free HTTPS transport in pkg/kubeapiserver/authenticator/federation/transport.go enforcing origin, DNS address pinning, TLS hostname, redirect and egress rules from data-model.md step 5 for discovery and keys.
- [X] T022 [P] [US1] Implement synchronized loopback watches, consistent relists, event replay, stale denial and immutable ordered candidate indexes in pkg/kubeapiserver/authenticator/federation/snapshot.go per data-model.md steps 1–2 and ServiceAccount.metadata.uid. Reject remote targets pending US2.
- [X] T023 [P] [US1] Implement bounded signature-success LRU, expiry, zero TTL and key version eviction in pkg/kubeapiserver/authenticator/federation/cache.go per data-model.md step 3.
- [X] T024 [US1] Implement tuple-scoped asynchronous discovery and parsed key publication in pkg/kubeapiserver/authenticator/federation/provider.go with exact issuer checks, subscription cleanup, refresh coalescing, unknown kid handling, backoff, suspension and cache invalidation per data-model.md step 4.
- [X] T025 [US1] Implement first-success go-jose verification in pkg/kubeapiserver/authenticator/federation/token.go per data-model.md steps 2–3. Recheck claims, subject, effective audience, policy support, current account, freshness and candidate version on every decision. Build contract account groups, UID, federation and optional JTI extras.
- [X] T026 [US1] Start and cancel the manager in pkg/controlplane/instance.go and append fallback outside the cached union in pkg/kubeapiserver/authenticator/config.go per research.md. Exclude local issuers, handle empty chains, preserve bearer, websocket and anonymous behavior and keep federation out of TokenReview via a review-specific authenticator pending US3.
- [X] T027 [US1] Register and implement create with contract aliases, flags, validation, namespace, printers and dry-run in staging/src/k8s.io/kubectl/pkg/cmd/create/create.go and staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go.

## Phase 4: User Story 2 - Manage shared delivery (P1)

**Independent test** — Give two products identically named accounts and approve only one. Check local permissions, no central admin grant and revocation within 60 seconds.

- [X] T028 [P] [US2] Test immutable references, approval RBAC, duplicate consent, deletion, stale watches and either UID changing across replicas in test/integration/auth/federation_approval_test.go.
- [X] T029 [P] [US2] Test missing reference fields and mutation via patch in pkg/registry/authentication/workloadidentityfederationapproval/strategy_test.go.
- [X] T030 [US2] Validate approval creation and updates in pkg/registry/authentication/workloadidentityfederationapproval/strategy.go per data-model.md WorkloadIdentityFederationApproval.metadata.namespace, WorkloadIdentityFederationApproval.spec.source.namespace, WorkloadIdentityFederationApproval.spec.source.name, WorkloadIdentityFederationApproval.spec.source.uid, WorkloadIdentityFederationApproval.spec.serviceAccount.name and WorkloadIdentityFederationApproval.spec.serviceAccount.uid.
- [X] T031 [US2] Serve gated target-namespace approvals without status in pkg/registry/authentication/rest/storage_authentication.go and add contract rights in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go. Regenerate fixtures via make update.
- [X] T032 [US2] Add fresh approval collection and tuple index in pkg/kubeapiserver/authenticator/federation/snapshot.go and check live consent before remote success in pkg/kubeapiserver/authenticator/federation/token.go per data-model.md WorkloadIdentityFederation.metadata.uid and ServiceAccount.metadata.uid.

## Phase 5: User Story 3 - Reuse workflows across clusters (P2)

**Independent test** — Present one build token to two default trusts and a custom-only trust. Verify distinct local identities and custom denial until reissue.

- [X] T033 [P] [US3] Exercise build-cluster tokens, unrestricted subjects, omitted and empty defaults, multiple audiences and custom reissue in test/integration/auth/federation_clusters_test.go.
- [X] T034 [P] [US3] Test omitted, overlapping and disjoint review audiences and unchanged operator handling in pkg/registry/authentication/tokenreview/storage_test.go.
- [X] T035 [US3] Preserve explicit review intent before substitution in pkg/registry/authentication/tokenreview/storage.go with an internal context accessor in staging/src/k8s.io/apiserver/pkg/authentication/authenticator/audiences.go.
- [X] T036 [US3] Enable federation in the review chain in pkg/controlplane/instance.go and implement implicit API context and explicit three-way audience intersection with matching response audiences in pkg/kubeapiserver/authenticator/federation/token.go per research.md and data-model.md WorkloadIdentityFederation.spec.audiences. Keep global audiences unchanged.

## Phase 6: User Story 4 - Reuse approved group permissions (P2)

**Independent test** — Compare member and nonmember credentials for one subject. Only the approved member gains group permissions. Mapping failures grant nothing through that candidate.

- [X] T037 [P] [US4] Test claim, prefix, CEL typing, forbidden identity fields, reserved keys and rejected patch retention in pkg/apis/authentication/validation/mappings_test.go.
- [X] T038 [P] [US4] Test group bindings, extra arrays, same-subject changes, rule failures, exact source and trust grants and fallback after mapping errors in test/integration/auth/federation_mappings_test.go.
- [X] T039 [US4] Share structured JWT compilation in staging/src/k8s.io/apiserver/pkg/authentication/cel/federation.go and validate before persistence in pkg/apis/authentication/validation/federation.go per data-model.md WorkloadIdentityFederation.spec.claimValidationRules, WorkloadIdentityFederation.spec.claimMappings.groups and WorkloadIdentityFederation.spec.claimMappings.extra and the wire contract.
- [X] T040 [US4] Compile observed policies into bounded generation-scoped state in pkg/kubeapiserver/authenticator/federation/snapshot.go and evaluate rules and exact operator output permissions on every request in pkg/kubeapiserver/authenticator/federation/token.go. Preserve account identity and provenance.

## Phase 7: User Story 5 - Diagnose and audit access (P2)

**Independent test** — Show a sanitized HTML 502 separately from missing account state, restore the issuer and verify activity within 60 seconds and matching caller and audit identity.

- [X] T041 [P] [US5] Test shared condition fanout, missing accounts without consent, safe excerpts, recovery, stale writes, conflicts, 21 subjects, repeats and failures in pkg/kubeapiserver/authenticator/federation/status_test.go.
- [X] T042 [P] [US5] Compare direct requests, both reviews, whoami and Metadata audits including trust changes in test/integration/auth/federation_reporting_test.go. Assert metric counts, bounded labels and absence of credentials.
- [X] T043 [P] [US5] Test spec, independent conditions and activity formatting in staging/src/k8s.io/kubectl/pkg/describe/describe_test.go.
- [X] T044 [US5] Produce sanitized stage, destination, HTTP, TLS and connection diagnostics with bounded approved snippets in pkg/kubeapiserver/authenticator/federation/provider.go per contracts/interfaces.md and data-model.md WorkloadIdentityFederation.status.conditions[].message.
- [X] T045 [US5] Reconcile both conditions for every subscriber in pkg/kubeapiserver/authenticator/federation/status.go per data-model.md WorkloadIdentityFederation.status.conditions, WorkloadIdentityFederation.status.conditions[].type, WorkloadIdentityFederation.status.conditions[].status and WorkloadIdentityFederation.status.conditions[].observedGeneration. Discard obsolete results.
- [X] T046 [US5] Buffer successes and implement periodic conflict-safe loopback status merges in pkg/kubeapiserver/authenticator/federation/status.go per data-model.md WorkloadIdentityFederation.status.recentSubjects, WorkloadIdentityFederation.status.recentSubjects[].subject and WorkloadIdentityFederation.status.recentSubjects[].lastSeen. Wire workers and success notifications in pkg/kubeapiserver/authenticator/federation/manager.go.
- [X] T047 [P] [US5] Register all four contract metrics once per server in pkg/kubeapiserver/authenticator/federation/metrics.go and instrument token.go, provider.go and cache.go in that directory with one final outcome per fallback.
- [X] T048 [P] [US5] Register the federation describer and render spec, conditions and activity in staging/src/k8s.io/kubectl/pkg/describe/describe.go.
- [X] T049 [US5] Verify identity propagation through pkg/registry/authentication/tokenreview/storage.go and pkg/registry/authentication/selfsubjectreview/storage.go and request audit. Correct any dropped attribution and enforce Metadata review auditing in test/integration/auth/federation_reporting_test.go.

## Phase 8: Polish and cross-cutting concerns

- [X] T050 Run make update and inspect generated changes against staging/src/k8s.io/api/authentication/v1alpha1/types.go. Run quickstart.md package and integration commands plus affected staging storage, CEL, options, control-plane and bootstrap policy tests.
- [X] T051 [P] Run the HA lifecycle matrix in specs/001-workload-identity-federation/quickstart.md including uniform limits, over 100 central targets, sustained revocation, downgrade, retained data and coordinated rollback. Record worst replica delay and any unintended grants.
- [X] T052 [P] Run isolated fresh-token local and federation load comparisons and the 140-cluster workflow in specs/001-workload-identity-federation/quickstart.md. Record SC-003 and SC-005 measurements and sampled attribution.
- [ ] T053 [P] Run independent admin and developer pilots per specs/001-workload-identity-federation/quickstart.md and record SC-001 and SC-004 results. Clean up disposable resources and private files after each run.

## Dependencies & execution order

Setup → foundations → US1 → {US2, US3, US4} → US5 integration → polish. US2–US4 each depend only on US1. US5 reporting can start after US1 and needs the other stories for full parity checks. Serialize edits to shared token, snapshot and registry files in phase order. Run each story's tests before implementation and again at its checkpoint. Keep partial increments off outside test environments.

## Parallel examples

- US1 — T011–T016 together, then T021–T023 together after registry wiring.
- US2 — T028 and T029 cover integration and strategy independently.
- US3 — T033 and T034 separate cluster and review fixtures.
- US4 — T037 and T038 separate admission and authorization.
- US5 — T041–T043 together, then T047 and T048 after T046.

## Implementation strategy

Stop at T027 for the local branch MVP. Add target consent, cross-cluster review semantics and approved mappings incrementally. Complete reporting before running the full quickstart. Run T051–T053 on separate environments after T050. Treat unmeasured pilot criteria as outstanding.

---
description: "Implementation tasks for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Inputs** [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [API contract](contracts/api.md), [authentication contract](contracts/authentication.md), and [validation guide](quickstart.md).

Paths are repository-relative. `[P]` marks tasks that can run together once their prerequisites are met. Data model citations use the entity names and field descriptions from the model table, which uses prose rather than Go identifiers. API field spellings come from the API contract.

## Phase 1 — Setup

- [ ] T001 Register the default-off v1.39 alpha WorkloadIdentityFederation gate in `pkg/features/kube_features.go` and `pkg/features/versioned_kube_features.go`.
- [ ] T002 Define and register the namespaced alpha resources and lists in `staging/src/k8s.io/api/authentication/v1alpha1/types.go`, `staging/src/k8s.io/api/authentication/v1alpha1/register.go`, `pkg/apis/authentication/types.go`, and `pkg/apis/authentication/register.go`. Model `Federation.metadata`, `Federation.issuer configuration`, `Federation.target delegations`, and `Federation.status` from `data-model.md`. Add API generation markers and run `make update` for public schemas, conversions and typed clients.

## Phase 2 — Foundational prerequisites

- [ ] T003 [P] Extract reusable structured JWT rule compilation and group/extra mapping evaluation in `staging/src/k8s.io/apiserver/pkg/authentication/cel/federation.go` and migrate existing callers in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` while preserving OIDC behavior.
- [ ] T004 [P] Implement protected ConfigMap selection, revisioned validation and defaults in `cmd/kube-apiserver/app/options/options.go` and `pkg/kubeapiserver/federation/operator_policy.go`. Apply host/port/address allowlists, exact source/destination group policies, quota and reuse TTL from the API contract. Missing, invalid or stale policy must make the replica ineligible.
- [ ] T005 Implement federation write validation and defaulting in `pkg/apis/authentication/validation/federation.go` and `pkg/apis/authentication/v1alpha1/defaults.go` after T003. Implement `Issuer configuration.exact issuer URL`, `Issuer configuration.optional discovery URL`, `Issuer configuration.CA bundle`, `Issuer configuration.audience list`, `Federation.optional subject patterns`, `Federation.claim rules and mappings`, `Federation.target delegations`, `Target delegation.stable name`, `Target delegation.optional subject patterns`, and `Target delegation.ServiceAccount namespace/name/UID` per `data-model.md`, including overlap checks after selector intersection and reserved mapping checks.
- [ ] T006 Implement CRUD and isolated status storage in `pkg/registry/authentication/workloadidentityfederation/storage.go` and `pkg/registry/authentication/workloadidentityfederation/strategy.go`. Resolve live UIDs on eligible writes, preserve pins and require explicit replacement UID for rebinding per `data-model.md` `Target delegation.ServiceAccount namespace/name/UID`. Register gate and runtime-config-aware storage and short name in `pkg/registry/authentication/rest/storage_authentication.go` and `pkg/controlplane/apiserver/apis.go`.
- [ ] T007 [P] Implement namespace admin federation writes and admin/edit/view reads in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, with separate controller status permissions.
- [ ] T008 Implement protected quota reconciliation and coverage enforcement in `pkg/quota/v1/evaluator/federation.go`, `pkg/kubeapiserver/federation/quota.go`, and `cmd/kube-apiserver/app/config.go` after T004 and T006. Use shared object-count reservation with optimistic retries and block creates until the specific protected quota is current, including during deletion and limit transitions.
- [ ] T009 [P] Implement immutable issuer/audience candidate and ServiceAccount indexes plus source-backed freshness in `pkg/kubeapiserver/federation/snapshot.go` after T004 and T006. Deduplicate and sort by creation time then namespace/name. Confirm progress every 20 seconds and enforce a 40-second hard lease from confirmation start. Advance only through consumed confirmed revisions or consistent replacement snapshots. Use the earliest applicable lease and support adding a grant dependency.
- [ ] T010 Verify CRUD/defaulting/discovery, RBAC, status isolation, persisted objects under gate-off/runtime-config disablement and unsupported downgrade, plus quota coverage, limit transitions and concurrent real-etcd creates across servers in `test/integration/auth/federation_api_test.go`.

## Phase 3 — US1 Deploy from CI using a short-lived credential (P1, MVP)

**Independent test** Configure a local deployer and matching branch in two enabled clusters. Deploy with the same default audience on both, then reject different-branch, wrong-audience, bad-signature and invalid-time credentials after warming verification.

- [ ] T011 [P] [US1] Add authentication contract scenarios for precedence, candidate fallback, branch matching, request-audience intersection and token-specific cache checks in `test/integration/auth/federation_ci_test.go`.
- [ ] T012 [P] [US1] Add issuer transport and verification scenarios for HTTPS destination and selected IP restrictions, redirects, key rotation, stale keys, and bounded unknown-key refresh in `test/integration/apiserver/oidc/federation_issuer_test.go`.
- [ ] T013 [US1] Implement restricted HTTP discovery and JWKS lifecycle in `pkg/kubeapiserver/federation/transport.go` and `pkg/kubeapiserver/federation/issuer.go`. Implement `Issuer configuration.per-server issuer state` (validated keys, expiry and generation) from `data-model.md`. Enforce TLS and bounded fetches, validate discovery issuer equality, scope state sharing to identical policy, refresh on configuration change and within ten minutes, and coalesce bounded unknown-key refresh.
- [ ] T014 [US1] Implement asymmetric JWT verification and bounded positive reuse in `pkg/kubeapiserver/federation/verification.go` and `pkg/kubeapiserver/federation/cache.go` after T013. Apply signed issuer/audience checks, required and optional time claims with 60-second skew, signed subject and structured claim rules. Implement `Verification entry.process-keyed credential digest and scope`, `Verification entry.verified token-specific claims and expiry`, `Verification entry.issuer/key generation`, and `Verification entry.federation generation` per `data-model.md`, binding reuse to request audiences and operator policy and capping expiry by applicable validity.
- [ ] T015 [US1] Implement candidate fallback, verified global and target subject matching, fail-closed ambiguity and live local UID checks in `pkg/kubeapiserver/federation/authenticator.go` after T014. Recheck time, live authorization and all applicable generations and leases before success, including on reuse. Emit ServiceAccount identity and reserved federation/JTI extras per the authentication contract, intersect requested Kubernetes audiences independently, and deny cross-namespace targets until US2.
- [ ] T016 [US1] Wire per-server startup, readiness and shutdown in `pkg/controlplane/apiserver/config.go` and `cmd/kube-apiserver/app/config.go`, and add federation after the existing token chain and outside its result cache before bearer and websocket adaptation in `pkg/kubeapiserver/authenticator/config.go`. Verify ordinary authorization, Pod Security, quota and review identity through the integrated path.
- [ ] T017 [US1] Run the two-runtime-cluster CI deployment and wrong-branch checks in `specs/001-workload-identity-federation/quickstart.md` using manifests from the API contract until the create CLI ships in US5.

## Phase 4 — US2 Delegate deployment to a central CI team (P2)

**Independent test** Configure two local product identities and approve only one destination. Verify only the approved identity can deploy, then withdraw consent and check revocation on every server within 60 seconds.

- [ ] T018 [P] [US2] Add grant CRUD/authorization, 100-target enrollment, unenrolled control, generation-change and HA grant-withdrawal tests in `test/integration/auth/federation_delegation_test.go`.
- [ ] T019 [US2] Implement grant write validation and immutable approval in `pkg/apis/authentication/validation/federationgrant.go` and `pkg/registry/authentication/workloadidentityfederationgrant/storage.go`. Implement `Destination grant.immutable reference to source federation namespace/name/UID`, `Destination grant.delegation name`, `Destination grant.target ServiceAccount name/UID`, `Destination grant.approved source spec generation`, and the destination namespace relationship per `data-model.md`. Wire REST enablement in `pkg/registry/authentication/rest/storage_authentication.go` and destination admin authority in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [ ] T020 [US2] Add a watched grant index and its freshness lease in `pkg/kubeapiserver/federation/snapshot.go` and enforce exact current approval after target selection in `pkg/kubeapiserver/federation/authenticator.go`. Disable the grant-dependent path when its API is unserved and recheck approval before returning cached or freshly verified results.

## Phase 5 — US3 Deploy from a build cluster (P2)

**Independent test** Use an audience-bound projected Job token against a runtime cluster, then delete the federation or ServiceAccount and confirm every replica denies the old binding within 60 seconds, including after same-name recreation.

- [ ] T021 [P] [US3] Add build issuer and projected token fixture coverage in `test/integration/apiserver/oidc/federation_build_cluster_test.go`, exercising operator-approved internal destinations, custom roots and a real runtime write.
- [ ] T022 [P] [US3] Add HA revocation coverage for federation deletion, ServiceAccount deletion and recreation, invalidating edits, stalled watches and explicit rebinding in `test/integration/auth/federation_revocation_test.go`, using warm cache entries and timing each replica from the acknowledged mutation.
- [ ] T023 [US3] Execute the projected Job and local-binding revocation scenarios in `specs/001-workload-identity-federation/quickstart.md` against the T009–T016 runtime path, using the API contract manifests. Verify the old UID stays ineligible and explicit rebinding restores the replacement.

## Phase 6 — US4 Preserve approved group-based access (P2)

**Independent test** Use an existing group RoleBinding for a permission the ServiceAccount alone lacks. Verify an approved output grants access and an out-of-policy output fails authentication.

- [ ] T024 [P] [US4] Add structured group/extra mapping contract coverage for allowed, disallowed, reserved and dynamically evaluated outputs, cross-namespace scope and policy replacement with warm reuse in `test/integration/auth/federation_groups_test.go`.
- [ ] T025 [US4] Enforce exact operator authorization for evaluated groups and reject reserved groups and extra keys in `pkg/kubeapiserver/federation/claims.go` and connect the evaluator to final policy checks in `pkg/kubeapiserver/federation/authenticator.go` after T015 and T024. Apply static rejection where determinable in `pkg/apis/authentication/validation/federation.go`. Keep username, UID and intrinsic groups fixed and renew policy checks on reuse.

## Phase 7 — US5 Diagnose failures and verify identity (P3)

**Independent test** Induce discovery HTTP and TLS failures and remove a target. Verify actionable, sanitized describe output, then restore service and correlate whoami, reviews and audit records with the runtime ServiceAccount and federation.

- [ ] T026 [P] [US5] Add integration coverage for sanitized discovery and JWKS errors, missing targets, 21-subject eviction, timestamp refresh, multi-server status merge, TokenReview, SelfSubjectReview and ordinary request/write audit attribution in `test/integration/auth/federation_diagnostics_test.go`.
- [ ] T027 [P] [US5] Add create and describe CLI contract tests for aliases, flags, normal create options and status rendering in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go` and `staging/src/k8s.io/kubectl/pkg/describe/workloadidentityfederation_test.go`.
- [ ] T028 [US5] Implement bounded optimistic status publication in `pkg/kubeapiserver/federation/status.go` and wire issuer, target and successful authentication observations in `pkg/kubeapiserver/federation/authenticator.go`. Implement `Federation.status`, `Observed subject.verified subject string` and `Observed subject.server-observed last-seen time` per `data-model.md`, including UID/generation scope, max timestamp merge, 20-entry ordering and publication within 60 seconds. Report safe operation, endpoint authority and error category with per-target and aggregate conditions.
- [ ] T029 [P] [US5] Implement CLI creation and registration in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` and `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` after T027, including GitHub/GitLab aliases and a single local target.
- [ ] T030 [P] [US5] Add the federation describer and dispatch in `staging/src/k8s.io/kubectl/pkg/describe/workloadidentityfederation.go` and `staging/src/k8s.io/kubectl/pkg/describe/describe.go` after T027.
- [ ] T031 [US5] Register fixed-dimension authentication, issuer fetch and cache metrics in `pkg/kubeapiserver/federation/metrics.go` and instrument `pkg/kubeapiserver/federation/authenticator.go`, `pkg/kubeapiserver/federation/issuer.go` and `pkg/kubeapiserver/federation/cache.go` after T028. Count mutually exclusive authentication outcomes and exclude subjects, tokens, issuer and federation values from labels.

## Phase 8 — Polish and acceptance

- [ ] T032 Run `make update` for generated API, client, schema and feature gate artifacts and run the targeted package and integration suites in `specs/001-workload-identity-federation/quickstart.md`.
- [ ] T033 Implement and run fresh-token latency acceptance in `test/integration/apiserver/oidc/federation_load_test.go`. Compare equivalent authorized work at 1,000 requests/s/server with unique valid tokens and warmed issuer keys, require at most 2 ms added p99, and repeat revocation checks under load per `specs/001-workload-identity-federation/quickstart.md`.
- [ ] T034 Run the final two-cluster CI, build Job, 100-target enrollment, group delegation and diagnostics workflows in `specs/001-workload-identity-federation/quickstart.md` and record SC-001–005 results alongside the guide.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2, US3 and US4 → US5 → Acceptance. US3 uses US1's local binding path. US4 can verify local group delegation without US2, and needs US2 for the cross-namespace case. US5 can start its CLI work after the API types are generated, with end-to-end diagnostics validated after the runtime integrations. Serialize shared authentication and storage wiring.

| Story | Parallel example |
|---|---|
| US1 | Write T011 and T012 together before implementing the runtime path. |
| US2 | Write T018 while US1 runtime implementation proceeds against its separate fixtures. Run T019 then T020 once US1 is ready. |
| US3 | Write T021 and T022 together, then run T023 against the integrated runtime. |
| US4 | Write T024 alongside T018 or T022, then serialize T025 with T020 where both modify the authenticator. |
| US5 | Write T026 and T027 together, then implement T029 and T030 in parallel after T027. |

## Implementation strategy

Deliver Setup, Foundation and US1 as the MVP. Use a manifest and a short-lived CI token to validate same-namespace deployments on both clusters. Add destination approvals, build-cluster validation and approved group delegation in P2, then CLI, diagnostics and telemetry in P3. Complete acceptance after all five stories.

---
description: "Implementation tasks for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

Use [the plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/interfaces.md) and [acceptance guide](quickstart.md). Paths below are repository-relative. Field references use Federation and Grant for the two spec sections and Federation.status for the status section of the data model. New Go files use the repository boilerplate.

## Phase 1: Setup

- [X] T001 Establish the shared integration fixture in `test/integration/auth/federation_test.go` using a local TLS issuer, signed short-lived credentials, configurable keys, ServiceAccounts and a reusable API-server launcher supporting shared or independent etcd prefixes.

## Phase 2: Foundational prerequisites

- [X] T002 Register the default-off v1.39 alpha gate in `pkg/features/kube_features.go` and add positive namespace-limit and nonnegative decision-TTL options, defaults, validation and propagation in `pkg/kubeapiserver/options/authentication.go` per the operator contract.
- [X] T003 Define both namespaced resources, lists, spec/status shapes and generator markers in `staging/src/k8s.io/api/authentication/v1alpha1/types.go` and `pkg/apis/authentication/types.go`. Register internal and external kinds and their conversions in the corresponding authentication schemes.
- [X] T004 Implement defaulting and field-specific create/update validation in `pkg/apis/authentication/v1alpha1/defaults.go` and `pkg/apis/authentication/validation/validation.go` per data-model.md: Federation.issuer, Federation.discoveryURL, Federation.certificateAuthority, Federation.audiences, Federation.subjects, Federation.serviceAccountRef.name, Federation.serviceAccountRef.namespace, Federation.destinationMode, Federation.claimValidationRules, Federation.claimMappings.groups and Federation.claimMappings.extra. Reuse the structured authentication CEL compiler and enforce subject safety at admission and runtime.
- [X] T005 Implement grant admission in `pkg/apis/authentication/validation/validation.go` per data-model.md: Grant.sourceRef, Grant.sourceRef.namespace, Grant.sourceRef.name, Grant.sourceRef.uid, Grant.issuer, Grant.discoveryURL, Grant.certificateAuthority, Grant.subjects, Grant.audiences and Grant.serviceAccountName.
- [X] T006 Add gated destination rules and mapping approvals to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go` and the served AuthenticationConfiguration versions. Wire conversion, validation, atomic load/reload and trust epoch changes through `pkg/kubeapiserver/options/authentication.go`, including gate-off rejection and fail-closed defaults.
- [X] T007 Run `make update` via the root `Makefile` for API machinery, schemas, protobufs, client-go clients/informers, fixtures and gate outputs. Verify defaulting, conversion and wire round trips in `pkg/apis/authentication/v1alpha1/roundtrip_test.go`.
- [X] T008 [P] Implement an opt-in linearizable prefix-count and revision-guarded create transaction with bounded retry in `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go`. Expose it through generic storage, preserve duplicate precedence and dry-run semantics and exercise concurrent creates, deletes and status updates against real etcd in `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store_test.go`.
- [X] T009 [P] Add bootstrap rules for both kinds and the control-plane status writer in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` following the REST contract. Verify effective aggregated verbs, including denied tenant status writes, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go`.
- [X] T010 Implement main/status strategies, generation handling and REST storage for federations and main storage for grants in `pkg/registry/authentication/workloadidentityfederation/storage.go` and `pkg/registry/authentication/workloadidentityfederationgrant/storage.go`. Apply T008 only to new federations including apply/patch creates. Install through `pkg/registry/authentication/rest/storage_authentication.go` and control-plane version priorities. Check gate/resource configuration, short name, watch, status isolation, audit and disable/re-enable persistence in `test/integration/auth/federation_storage_test.go`.

## Phase 3: US1 — Deploy from a trusted branch (P1, MVP)

**Goal and independent test.** A namespace admin enrolls main and deploys without a stored credential or restart. Compare a feature branch, inspect whoami and audit, then revoke the policy or account on two replicas.

- [X] T011 [P] [US1] Add deployment, ordinary and explicit-audience TokenReview, audit, identity, authenticator precedence, fallback and candidate-order cases in `test/integration/auth/federation_direct_test.go`. Include gate-off and missing-resource configurations.
- [X] T012 [P] [US1] Write fake-clock expiry, nbf, iat, subject, skew and cache-boundary cases in `pkg/kubeapiserver/authenticator/federation/token_test.go`, plus two-replica watch-loss, deletionTimestamp, GitOps recreation and replacement UID trials in `test/integration/auth/federation_revocation_test.go`.
- [X] T013 [P] [US1] Register create workloadidentityfederation and wif in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`. Implement required flags, issuer aliases, account namespace parsing, repeated subjects/audiences, printers and dry runs in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` with sibling command tests.
- [X] T014 [US1] Build shared issuer reconciliation in `pkg/kubeapiserver/authenticator/federation/issuer.go`: validate discovery issuer and JWKS URI, enforce public HTTPS destination policy at every resolution, dial and redirect, pin checked addresses with correct TLS name, bound time/bytes/hops and drop credentials on redirects. Share by trust tuple, cancel obsolete work, refresh on changes and every ten minutes, expire stale keys, coalesce unknown-key refresh per tuple per 30 seconds, retry once and invalidate changed keys.
- [X] T015 [US1] Build immutable issuer/audience and source-UID indexes in `pkg/kubeapiserver/authenticator/federation/snapshot.go`. Observe policies, grants, account UIDs, operator/key changes and deletions. Batch consistent reads for active scopes, expire proofs 45 seconds from read start, publish monotonically and fence decision commits against changed epochs. Decline during unsynchronized startup and stale reads.
- [X] T016 [US1] Implement candidate iteration and signed-token checks in `pkg/kubeapiserver/authenticator/federation/token.go` using existing JOSE/CEL. Apply contract ordering, algorithms, times, exact issuer, effective audiences, subject grammar/safety and claim checks. Resolve direct local consent and current account UID. Skip unsupported mappings, unauthorized foreign/delegated targets and failed candidates. Produce standard account identity, federation extra and optional valid JTI.
- [X] T017 [US1] Add bounded success caching in `pkg/kubeapiserver/authenticator/federation/cache.go` keyed by process-keyed digest of the entire credential and audience context. Bind to candidate set, consent, account, operator and key epochs, recheck freshness and validity on hits, cap by expiry/TTL and support TTL zero.
- [X] T018 [US1] Compose federation after the cached existing token chain and before bearer/WebSocket adapters in `pkg/kubeapiserver/authenticator/config.go`. Preserve error/anonymous semantics. Mark explicit review audiences in `pkg/registry/authentication/tokenreview/storage.go` and return the contract audience set. Gate startup on both served resources and wire lifecycle workers, sync and shutdown in `pkg/controlplane/instance.go`. Run T011–T013 checks.

## Phase 4: US2 — Delegate central CI (P2)

**Goal and independent test.** Bind two distinct repositories to two destination accounts through one central policy. A third namespace with only a RoleBinding receives no deployment.

- [X] T019 [P] [US2] Add consent, direct foreign reference, source broadening/recreation, overlap, deduplication and unenrolled namespace cases in `test/integration/auth/federation_grant_test.go`.
- [X] T020 [P] [US2] Exercise warm-cache grant withdrawal at both servers during watch disruption in `test/integration/auth/federation_revocation_test.go`, including grant replacement and the 60-second deadline.
- [X] T021 [US2] Implement direct foreign and delegated resolution in `pkg/kubeapiserver/authenticator/federation/destination.go` and connect it in `pkg/kubeapiserver/authenticator/federation/token.go`. Match current source UID and exact trust tuple, intersect the same signed subject/audience with grant scope, resolve unique current destination and bind consent to cache and review results. Run T019–T020.

## Phase 5: US3 — Deploy between clusters (P2)

**Goal and independent test.** Authenticate a build Job's projected token using a private CA and a runtime audience. A build-API-only token fails.

- [X] T022 [P] [US3] Exercise two-cluster projected credentials, unrestricted subjects and private roots in `test/integration/apiserver/oidc/federation_cluster_test.go`, checking runtime identity and rejection of the build audience.
- [X] T023 [P] [US3] Cover disallowed resolved addresses, DNS changes, redirect/JWKS destinations, CA changes, key rotation and stale-key deadlines in `pkg/kubeapiserver/authenticator/federation/issuer_test.go`.
- [X] T024 [US3] Extend T014 via `pkg/kubeapiserver/authenticator/federation/transport.go` and `pkg/kubeapiserver/authenticator/federation/issuer.go` with operator-permitted private host/port/CIDRs, service DNS, direct/cluster egress and configured CA pools. Enforce address checks where resolution and dialing occur, decline unenforceable proxy paths and refresh on configuration changes. Run T022–T023.

## Phase 6: US4 — Reuse group permissions (P2)

**Goal and independent test.** Two credentials for one subject differ in group membership. Only the approved group-bearing credential gains its RoleBinding permissions.

- [X] T025 [P] [US4] Test same-subject distinct tokens, RBAC, extras, cache isolation and approval withdrawal in `test/integration/auth/federation_mapping_test.go`.
- [X] T026 [P] [US4] Cover claim/prefix and CEL forms, scope violations, reserved outputs and malformed claims in `pkg/kubeapiserver/authenticator/federation/mapping_test.go`.
- [X] T027 [US4] Implement signed group/extra evaluation in `pkg/kubeapiserver/authenticator/federation/mapping.go` and invoke before selection in `pkg/kubeapiserver/authenticator/federation/token.go`. Require exact approved tuple and mappings, enforce output permissions and protect system groups and reserved extra namespaces even with approval. Run T025–T026.

## Phase 7: US5 — Diagnose a failed workflow (P2)

**Goal and independent test.** A namespace reader distinguishes discovery HTTP, TLS and missing-account failures using describe, then sees readiness and recent successful subjects after recovery.

- [X] T028 [P] [US5] Test independent conditions, redaction, recovery and top-20 merge within 60 seconds under sustained multi-replica traffic in `test/integration/auth/federation_status_test.go`. Include hits, repeats, failures, ties, conflicts and object replacement.
- [X] T029 [P] [US5] Add describe rendering and output tests for trust spec, target, conditions and ordered history in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`.
- [X] T030 [US5] Compute independent issuer and destination conditions in `pkg/kubeapiserver/authenticator/federation/status.go` per data-model.md: Federation.status.conditions, Federation.status.conditions.type, Federation.status.conditions.observedGeneration, Federation.status.conditions.reason, Federation.status.conditions.message and Federation.status.conditions.lastTransitionTime. Aggregate authorized delegated targets. Report fetch stage, sanitized destination and status or actionable dial/TLS category using recognized safe excerpts per FR-010.
- [X] T031 [US5] Record fresh and cached successes and flush bounded ten-second batches in `pkg/kubeapiserver/authenticator/federation/history.go` per data-model.md: Federation.status.recentSubjects, Federation.status.recentSubjects.subject and Federation.status.recentSubjects.lastSeenTime. Wire workers in `pkg/controlplane/instance.go`, merge by maximum timestamp using UID/generation/resourceVersion fences and jittered retries within publication budget. Run T028–T029.

## Phase 8: US6 — Reuse a workflow across clusters (P3)

**Goal and independent test.** The same workflow requests fresh default-audience credentials at two independently enrolled clusters, changing only the server address.

- [X] T032 [P] [US6] Implement the two-runtime acceptance scenario in `test/integration/auth/federation_fleet_test.go` using independent storage and local policies. Verify identical workflow inputs apart from server address and demonstrate isolation with explicit distinct audiences.
- [X] T033 [P] [US6] Verify omitted, empty and explicit replacement audiences through API defaulting and persisted round trips in `pkg/apis/authentication/v1alpha1/defaults_test.go`. Run alongside T032 to validate the shared default implemented in T004 and consumed in T016.

## Phase 9: Polish and cross-cutting acceptance

- [X] T034 [P] Implement the four FR-014 metrics in `pkg/kubeapiserver/authenticator/federation/metrics.go`, wiring final decisions, shared fetch operations and live cache size into their owning paths. Test all contract label values, one outcome per invocation and existing-chain bypass in `pkg/kubeapiserver/authenticator/federation/metrics_test.go`.
- [X] T035 [P] Add the native-versus-federated load comparison in `test/integration/auth/federation_performance_test.go` per quickstart.md. Separate reused credentials from fresh per-step tokens, vary subjects and active namespaces and measure proof reads, status contention and publication delay.
- [X] T036 Run `make update` via `Makefile` and execute the package, real-etcd, CLI, multi-server and two-cluster checks in `specs/001-workload-identity-federation/quickstart.md`. Record SC-001–005 results, including errors, achieved rate and p99 delta per replica for each token mix at 1,000 requests/s. Require at most 2 ms added p99 and the specified withdrawal/publication bounds.

## Dependencies and parallel execution

Setup → foundation → US1. US2, US3, US4 and US6 each build on US1. US5 can begin on US1 and needs US2 for delegated target status. All stories precede final acceptance. Serialize integrations that edit the same request path. Write scenario tests before the corresponding behavior and verify each story at its checkpoint.

| Story | Parallel example |
|---|---|
| US1 | T011 end-to-end identity, T012 temporal/revocation tests and T013 CLI |
| US2 | T019 destination consent and T020 HA withdrawal |
| US3 | T022 projected-token integration and T023 transport tests |
| US4 | T025 authorization integration and T026 mapping unit cases |
| US5 | T028 status integration and T029 describe output |
| US6 | T032 fleet workflow and T033 API defaults |

## Implementation strategy

Deliver phases 1–3 as the direct, public-issuer MVP. Validate main-only deployment and revocation before extending trust to delegated destinations, private issuers and mapped permissions. Exercise each P2 scenario independently, then verify fleet portability and run the full alpha acceptance suite.

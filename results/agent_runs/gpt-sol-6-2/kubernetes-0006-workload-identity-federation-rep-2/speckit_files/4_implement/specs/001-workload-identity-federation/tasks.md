---
description: "Implementation tasks for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/interfaces.md), and [quickstart](quickstart.md).

**Checklist** — [P] marks work that can proceed alongside the tasks named under Parallel Opportunities once their prerequisites are met. [USn] links work to its acceptance scenarios. Write story tests before the corresponding implementation and confirm they fail for the expected reason.

## Phase 1 — Setup

- [X] T001 Register the default-off v1.39 alpha WorkloadIdentityFederation gate in `pkg/features/kube_features.go` and update the feature-gate inventory with the repository tooling.
- [X] T002 Add the gate-scoped operator policy and namespace cap and verification TTL flags, with startup validation, defaults, and gate-transition handling in `pkg/kubeapiserver/options/federation.go` and `pkg/kubeapiserver/options/authentication.go`. Apply the Operator and CLI contract and the Operator policy entity in `data-model.md`.

## Phase 2 — Foundational

- [X] T003 [P] Add the namespaced API and list type, structured issuer and claim types, target reference, status and versioned consent and rebind request types in `staging/src/k8s.io/api/authentication/v1alpha1/types.go`, `pkg/apis/authentication/types.go` and `staging/src/k8s.io/api/core/v1/types.go`. Register them through the respective API schemes.
- [X] T004 [P] Implement the optional atomic namespace-create cap in `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go` using the linearizable prefix count, absent-key and CreateRevision comparisons, and bounded retry described in research.md. Preserve existing storage transforms and dry-run semantics. Test concurrent creates and cap reductions in `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store_test.go`.
- [X] T005 Implement defaults and validation in `pkg/apis/authentication/v1alpha1/defaults.go` and `pkg/apis/authentication/validation/validation.go`. Apply the canonical rules in `data-model.md` for Issuer and matching policy fields `spec.issuer.url`, `spec.issuer.discoveryURL`, `spec.issuer.certificateAuthority`, `spec.audiences`, `spec.subjects`, `spec.claimValidationRules`, `spec.claimMappings.groups`, and `spec.claimMappings.extras`, and Target binding fields `spec.serviceAccountRef.name` and `spec.serviceAccountRef.namespace`. Reuse structured JWT validation and CEL environments. Run `make update` and verify generated API machinery and schema from `staging/src/k8s.io/api/authentication/v1alpha1/types.go`.
- [X] T006 Install gated native CRUD, watch, short name, system status and cap enforcement in `pkg/registry/authentication/workloadidentityfederation/storage/storage.go`, `pkg/registry/authentication/workloadidentityfederation/strategy.go` and `pkg/registry/authentication/rest/storage_authentication.go`. Protect status from normal writes and enforce the cap on all creates including apply, generated names and dry runs. Wire API version priority and availability in `pkg/controlplane/instance.go` and `cmd/kube-apiserver/app/server.go`.
- [X] T007 [P] Grant aggregated namespace admin mutation and local rebind access and admin, edit and view read access, with system-only federation status access, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [X] T008 [P] Guard server-managed approval metadata against ordinary ServiceAccount create and update, including patches and gate-disabled writes, in `pkg/registry/core/serviceaccount/strategy.go`. Apply the Foreign target approval entity rules in `data-model.md` for the server-managed ServiceAccount metadata and its source namespace/name, source UID and target UID.

## Phase 3 — US1 Deploy from CI using a short-lived credential (P1, MVP)

**Goal** — A branch-scoped external token authenticates as the configured local deployer and observes its RBAC permissions.

**Independent test** — Run the same default-audience CI configuration against two enabled clusters. Verify deployer permissions, rejection of an unrelated branch and audience, and revocation on each replica within 60 seconds of federation or account deletion.

- [X] T009 [P] [US1] Add API contract coverage for gate and runtime-config changes, discovery, defaults, CRUD, status permissions, role aggregation, and a two-server cap race in `test/integration/auth/federation_api_test.go`.
- [X] T010 [P] [US1] Add TLS issuer and token validation coverage for time boundaries, exact-token cache isolation, subject and audience matching, candidate fallthrough and tied timestamps, redirect and destination policy, and clock-driven refresh in `test/integration/apiserver/oidc/federation_test.go`.
- [X] T011 [P] [US1] Add shared-etcd tests for local UID binding, deletion with finalizers, replacement and explicit rebind, trust edits, and a stalled replica with a warmed cache in `test/integration/auth/federation_revocation_test.go`.
- [X] T012 [P] [US1] Add CLI create contract tests for required flags, aliases and repeatable values in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go`.
- [X] T013 [US1] Implement durable local resolution, observed target state and reference changes in `pkg/kubeapiserver/authenticator/federation_binding.go`. Apply the Target binding rules for `status.boundServiceAccountUID` and `status.boundTarget` in `data-model.md`, including persistence before use, previous UID retention and status-only update behavior.
- [X] T014 [P] [US1] Implement the local rebind PUT contract with federation UID, resourceVersion and live replacement UID checks in `pkg/registry/authentication/workloadidentityfederation/storage/rebind.go` and register it in `pkg/registry/authentication/rest/storage_authentication.go`.
- [X] T015 [P] [US1] Implement policy-scoped issuer retrieval and snapshot refresh in `pkg/kubeapiserver/authenticator/federation_issuer.go`. Enforce HTTPS, host and resolved-IP checks through redirects, pin the approved connection destination with TLS hostname verification, select cluster or API-server egress, and reject paths that cannot enforce the approved destination. Implement policy-isolated sharing, ten-minute refresh and bounded single-flight unknown-key refresh.
- [X] T016 [P] [US1] Extract reusable OIDC signature and verified claim evaluation in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` and implement the bounded digest-and-trust-revision verification cache in `pkg/kubeapiserver/authenticator/federation_cache.go`. Enforce required token times and skew on cache hits and miss paths.
- [X] T017 [P] [US1] Implement authoritative watch progress and fallback read barriers in `pkg/kubeapiserver/authenticator/federation_snapshot.go`. Apply the Runtime state rules for issuer snapshots, compiled policy/index, trust watermark and verification cache in `data-model.md`. Publish a 30-second lease after relevant events are applied, anchor it to operation start, discard late results, and invalidate on deletion, UID mismatch, policy and issuer trust changes.
- [X] T018 [P] [US1] Implement the kubectl create contract in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` and register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`.
- [X] T019 [US1] Integrate readiness and binding conditions, issuer/audience indexing, deterministic candidate ordering, validation rules, subject filtering, first passing identity and final lease/epoch rechecks in `pkg/kubeapiserver/authenticator/federation.go`. Construct standard ServiceAccount identity and federation/JTI extras. Fail closed for mappings pending US4. Apply `Federation status.conditions` in `data-model.md` for IssuerReady, ServiceAccountFound and observed generation.
- [X] T020 [US1] Wire federation as an availability-gated fallback outside the incumbent bearer cache in `pkg/kubeapiserver/authenticator/config.go` and `pkg/kubeapiserver/options/authentication.go`. Preserve incumbent successes and existing failure behavior when fallback fails. Intersect requested receiver audiences independently of issuer audiences and return only accepted receiver audiences in TokenReview.
- [X] T021 [US1] Run the dual-cluster CI walkthrough and verify role-scoped deployment with zero stored runtime credentials or onboarding restarts using `specs/001-workload-identity-federation/quickstart.md`.

## Phase 4 — US2 Delegate deployment to central CI (P1)

**Goal** — Product namespace administrators control consent for their ServiceAccounts.

**Independent test** — Approve two targets for federations sharing an issuer. Verify each identity, reject a third target with RBAC but no consent, and withdraw one grant while the other still works.

- [X] T022 [P] [US2] Add approval and rebind contract tests covering authorization, stale preconditions, idempotence, protected metadata and source recreation in `test/integration/auth/federation_approval_test.go`.
- [X] T023 [P] [US2] Add shared-etcd tests for two approved targets, a third unapproved target, withdrawal within 60 seconds on all replicas and explicit approval of a replacement in `test/integration/auth/federation_delegation_test.go`.
- [X] T024 [US2] Implement the approval PUT contract through `pkg/registry/core/serviceaccount/storage/federationapproval.go` and `pkg/registry/core/rest/storage_core.go`, including source-reference verification on grant and withdrawal after source deletion. Apply the Foreign target approval rules for the server-managed ServiceAccount metadata, source namespace/name, source UID, target UID and target resourceVersion in `data-model.md`.
- [X] T025 [P] [US2] Give target namespace admins approval permission in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [X] T026 [US2] Integrate foreign consent into binding and trust decisions in `pkg/kubeapiserver/authenticator/federation_binding.go` and `pkg/kubeapiserver/authenticator/federation_snapshot.go`. Check both live UIDs, fail closed on withdrawal, and require explicit fresh consent for replacement per the Target binding fields `status.boundServiceAccountUID` and `status.boundTarget` in `data-model.md`. Enforce the foreign replacement check in `pkg/registry/authentication/workloadidentityfederation/storage/rebind.go` and report `Federation status.conditions` TargetApproved independently of target existence as defined in `data-model.md`.

## Phase 5 — US3 Deploy from a build cluster (P2)

**Goal** — A runtime cluster accepts a dedicated build cluster issuer's workload token with normal authenticator precedence.

**Independent test** — Present a build ServiceAccount token with the default audience and an empty federation subject list. Verify the runtime deployer identity and verify that an incumbent identity wins when both match.

- [X] T027 [P] [US3] Exercise a Kubernetes-issued ServiceAccount token, empty subjects, and approved private discovery and JWKS egress in `test/integration/apiserver/oidc/federation_build_cluster_test.go`.
- [X] T028 [P] [US3] Verify incumbent authentication precedence and separate issuer and TokenReview receiver audiences in `test/integration/auth/federation_precedence_test.go`.
- [X] T029 [US3] Run the build-to-runtime TokenRequest and deployment workflow with the shared bearer implementation using `specs/001-workload-identity-federation/quickstart.md`. Verify scoped deployment and zero stored runtime credentials or onboarding restarts.

## Phase 6 — US4 Reuse approved group bindings (P2)

**Goal** — Authorized claim mappings can reuse RBAC group bindings while retaining ServiceAccount identity.

**Independent test** — Present verified claims yielding an approved group and confirm the existing binding authorizes the request. Confirm reserved and unapproved outputs reject the candidate.

- [X] T030 [P] [US4] Add mapping contract and RBAC tests covering CEL, prefixes, allowed extras and groups, reserved outputs, and candidate fallthrough in `test/integration/auth/federation_mapping_test.go`.
- [X] T031 [US4] Compile and evaluate structured group and extra mappings against verified claims, enforce operator allowlists and reserved identity rules, and attach permitted outputs in `pkg/kubeapiserver/authenticator/federation_mapping.go` and `pkg/kubeapiserver/authenticator/federation.go`. Apply Issuer and matching policy fields `spec.claimMappings.groups` and `spec.claimMappings.extras` in `data-model.md`. Apply the same destination policy and request budget to any supported distributed claim fetch.

## Phase 7 — US5 Diagnose and audit federated access (P2)

**Goal** — Namespace users can diagnose issuer failures and reviewers can attribute successful requests.

**Independent test** — Seed discovery, proxy HTTP and TLS failures and identify their causes through status. Restore trust, inspect whoami and audit attribution, and verify successful usage converges to the most recent 20 distinct subjects.

- [X] T032 [P] [US5] Test sanitized error and optional disclosure output, observed generation, top-20 merging across replicas and exclusion of failed attempts in `test/integration/auth/federation_status_test.go`.
- [X] T033 [P] [US5] Verify write and request audit events, SelfSubjectReview and TokenReview identity, credential ID and federation extras in `test/integration/controlplane/audit/federation_test.go`.
- [X] T034 [P] [US5] Verify generic describe and whoami presentation in `staging/src/k8s.io/kubectl/pkg/describe/federation_test.go` and `staging/src/k8s.io/kubectl/pkg/cmd/auth/federation_test.go`.
- [X] T035 [US5] Publish sanitized issuer conditions with actionable stage and failure reason and optional approved redacted response content under the contract limit in `pkg/kubeapiserver/authenticator/federation_status.go`. Apply `Federation status.conditions` in `data-model.md`.
- [X] T036 [US5] Buffer successful winning subjects and publish via optimistic concurrency in `pkg/kubeapiserver/authenticator/federation_status.go` and `pkg/kubeapiserver/authenticator/federation.go`. Apply `Federation status.recentSubjects`, `recentSubjects[].subject`, and `recentSubjects[].lastSeenTime` in `data-model.md`. Discard stale work and coalesce across replicas within the healthy publication goal.
- [X] T037 [US5] Register and instrument result-only authentication, issuer fetch and verification cache metrics from the interface contract in `pkg/kubeapiserver/authenticator/federation_metrics.go`, `pkg/kubeapiserver/authenticator/federation.go`, `pkg/kubeapiserver/authenticator/federation_issuer.go` and `pkg/kubeapiserver/authenticator/federation_cache.go`.

## Phase 8 — Polish and cross-cutting validation

- [X] T038 Run the repository unit and integration suites, generated-file checks and gate-disabled regression cases specified in `specs/001-workload-identity-federation/quickstart.md`. Resolve feature regressions and regenerate derived files with `make update` as needed.
- [X] T039 Run and record the latency acceptance measurements in `specs/001-workload-identity-federation/quickstart.md` at 1,000 requests/sec per instance, including freshly minted tokens, and verify at most 2 ms added at p99.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 ─┐
                         ├→ US3 ─┤
                         ├→ US4 ─┼→ Polish
                         └→ US5 ─┘
```

- T003 precedes T005, while T004 can proceed alongside API type work. T006 follows both T004 and T005. T007 and T008 can proceed alongside T006 after T005.
- US1 establishes the shared bearer path. US2 adds foreign consent, US3 exercises the existing path with a build issuer, US4 extends mapping behavior, and US5 extends status and diagnostics. Each later story can be validated against US1 without the other later stories. Coordinate edits to shared authenticator files across US2, US4 and US5.
- Within US1, complete the binding, issuer, verification and snapshot work before T019, then wire fallback and run acceptance. Within US2, complete approval storage and permissions before integrating foreign binding. Within US5, add status publication before subject history and final instrumentation.

### Parallel opportunities

| Story | Tasks that can run together |
|---|---|
| US1 | T009–T012 in separate test files. After tests, T014–T018 use separate implementation files. |
| US2 | T022 and T023 in separate integration files. T025 can proceed alongside T024. |
| US3 | T027 and T028 in separate integration suites. |
| US4 | T030 can run alongside the US3 test work after US1. |
| US5 | T032–T034 in separate integration and CLI test files. |

## Implementation strategy

1. Deliver Setup, Foundation and US1 first. Validate the local deployer workflow, bearer precedence and revocation before expanding the rollout.
2. Add US2 for delegated administration, validate build-cluster credentials in US3, then add US4 mappings and US5 diagnostics.
3. Run the complete regression and latency checks before closing the alpha implementation.

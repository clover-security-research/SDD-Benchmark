---
description: "Implementation tasks for Namespaced Workload Identity Federation"
---

# Tasks — Namespaced Workload Identity Federation

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [quickstart](quickstart.md).

Paths are repository-relative. Tests implement the specification's acceptance scenarios and the plan's integration and performance checks. Write the story tests first and verify they fail before implementing the corresponding behavior. Entity and field names in data-model citations refer to the model's field descriptions.

## Phase 1 — Setup

- [X] T001 Register the default-off Kubernetes 1.39 alpha WorkloadIdentityFederation gate in `pkg/features/kube_features.go`.
- [X] T002 [P] Add, default and validate the namespace cap and cache TTL flags in `pkg/kubeapiserver/options/authentication.go`; cover positive cap, zero TTL and negative values in `pkg/kubeapiserver/options/authentication_test.go`.
- [X] T003 [P] Build reusable integration fixtures for independent clusters, two directly addressable API servers over shared etcd, HTTPS issuer credentials, and namespace-scoped admins in `test/integration/auth/workloadidentityfederation_test.go`, reusing `test/utils/oidc`.

## Phase 2 — Foundations

- [X] T004 [P] Define and register public and internal federation/list types in `staging/src/k8s.io/api/authentication/v1alpha1/types.go`, `staging/src/k8s.io/api/authentication/v1alpha1/register.go`, `pkg/apis/authentication/types.go`, and `pkg/apis/authentication/register.go`; wire defaulting and conversion in `pkg/apis/authentication/v1alpha1/register.go` and `pkg/apis/authentication/v1alpha1/defaults.go`. Implement [data-model.md](data-model.md) fields `Federation.metadata`, `Federation.UID`, `Federation.resourceVersion`, `Federation.issuer`, `Federation.audiences`, `Federation.subjects`, `Federation.serviceAccountRef`, `Federation.claimValidationRules`, `Federation.claimMappings.groups`, and `Federation.claimMappings.extra` using the contract's wire names. Include `Status.conditions` and `Status.recentSubjects` from [data-model.md](data-model.md).
- [X] T005 [P] Define and validate operator issuer policy, exact mapping allowlists, destination origins, ports, dial networks and CA policy in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go`, its versioned `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1/types.go` and `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1beta1/types.go`, and `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go`; enforce configuration lifecycle and gate semantics in `pkg/kubeapiserver/options/authentication.go` after T002.
- [X] T006 Implement default audience, exact or prefix selectors, HTTPS and PEM validation, singleton target validation and structured claim/CEL validation with field errors in `pkg/apis/authentication/v1alpha1/defaults.go` and `pkg/apis/authentication/validation/workloadidentityfederation.go`. Apply [data-model.md](data-model.md) to `Federation.audiences`, `Federation.subjects`, `Federation.serviceAccountRef`, `Federation.claimValidationRules`, `Federation.claimMappings.groups`, `Federation.claimMappings.extra`, `Issuer.url`, `Issuer.discoveryURL`, `Issuer.certificateAuthority`, `Target ServiceAccount.name`, and `Target ServiceAccount.namespace`.
- [X] T007 Implement namespaced generic REST and status strategies with ignored client status on main writes, normal metadata/resource-version behavior, and gated registration with short name wif in `pkg/registry/authentication/workloadidentityfederation/strategy.go`, `pkg/registry/authentication/workloadidentityfederation/storage.go` and `pkg/registry/authentication/rest/storage_authentication.go`.
- [X] T008 Enforce the namespace cap with early dry-run validation and etcd transactions on create, update and physical deletion in `pkg/registry/authentication/workloadidentityfederation/index.go` and `pkg/registry/authentication/workloadidentityfederation/storage.go`. Count terminating objects, retry conflicts safely, reconcile restored membership before writes and support adding the issuer/audience assignment to the same transaction.
- [X] T009 Run `make update` after the API and operator config changes to refresh staged clients and API artifacts, component-config conversions and OpenAPI using `build/root/Makefile`; verify schemes and discovery use the generated artifacts.

## Phase 3 — US1 Deploy from CI with a short-lived credential (P1)

**Goal** Authenticate a CI workload as its namespace deployer with a default-audience, short-lived token.

**Independent test** Use identical main-branch credentials and workflow logic against two clusters. Confirm permitted reads, Forbidden writes, rejection of branch and audience mismatches and distributed revocation within 60 seconds.

- [X] T010 [P] [US1] Cover local auth, review audiences, ordinary authorization, invalid signature, expiry and skew, precedence, candidate ordering and fallback in `test/integration/auth/workloadidentityfederation_local_test.go`.
- [X] T011 [P] [US1] Cover CRUD and discovery, admin/edit/view permissions, dry-run, concurrent cap, restored membership, gated persisted objects and grant/target deletion and grant edits on both servers with warmed caches and stalled watches in `test/integration/auth/workloadidentityfederation_lifecycle_test.go`.
- [X] T012 [P] [US1] Cover alias resolution, selectors, namespace, dry-run and output options in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go`.
- [X] T013 [P] [US1] Implement immutable per-server watch-fed indexes, publish grant, target and policy generations atomically, renew freshness with authoritative reconciliation or confirmed storage progress every 15 seconds and fail closed by 30 seconds in `pkg/kubeapiserver/authenticator/federation_snapshot.go`. Use [data-model.md](data-model.md) fields `Federation.UID`, `Federation.resourceVersion`, `Federation.creationTimestamp`, `Federation.namespace`, `Federation.name` and `Target ServiceAccount.UID`; resolve live targets and invalidate obsolete state.
- [X] T014 [P] [US1] Implement shared issuer discovery/JWKS workers and JWT signature verification in `pkg/kubeapiserver/authenticator/federation_issuer.go`. Preserve configured egress and operator HTTPS, DNS/dial, redirect and TLS policy on every fetch; bound I/O, refresh discovery and keys every ten minutes and coalesce/rate-limit unknown-key refresh. Implement [data-model.md](data-model.md) fields `Issuer.metadata`, `Issuer.verificationKeys`, `Issuer.keyGeneration`, `Issuer.refreshDeadline` and `Issuer.health`; cancel obsolete workers and fail closed on unverifiable tokens.
- [X] T015 [P] [US1] Add gated aggregated namespace roles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` with admin writes and admin/edit/view reads. Preserve existing ServiceAccount and RoleBinding rights.
- [X] T016 [P] [US1] Register kubectl create in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` and implement issuer aliases, ServiceAccount reference, required repeated subject selectors, repeatable audiences and standard create options in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go`.
- [X] T017 [US1] Implement bounded positive verification reuse in `pkg/kubeapiserver/authenticator/federation_cache.go` after T014. Use [data-model.md](data-model.md) fields `Verified credential.fullTokenDigest`, `Verified credential.keyGeneration`, `Verified credential.verifiedClaims`, `Verified credential.tokenExpiration` and `Verified credential.reuseDeadline`; enforce current time and configured reuse, including zero, with separate verification of fresh credentials.
- [X] T018 [US1] Evaluate current issuer, audience, time with 60-second skew, subject, claim rules and local ServiceAccount eligibility in `pkg/kubeapiserver/authenticator/federation.go` after T013, T014 and T017. Reject cross-namespace references and grants with group or extra mappings until their enforcement lands. Continue after failed candidates and derive `Federated identity.username`, `Federated identity.UID`, `Federated identity.groups`, `Federated identity.federation` and `Federated identity.credentialID` per [data-model.md](data-model.md) and the review contract.
- [X] T019 [US1] Wire lifecycle and fallback after operator authentication in `pkg/kubeapiserver/authenticator/config.go`, `pkg/controlplane/apiserver/config.go` and `pkg/controlplane/instance.go`; preserve operator errors and audience behavior, share the chain with TokenReview and exclude final federated identities from outer token caches.

## Phase 4 — US2 Centralize CI trust with product team consent (P2)

**Goal** Allow central CI to manage destination grants while product teams control opt-in.

**Independent test** A CI admin restricted to ci-system can deploy into two consenting namespaces with distinct audiences. A third namespace with equivalent RBAC denies access, and withdrawing consent revokes access within 60 seconds.

- [X] T020 [P] [US2] Test multi-server destination audience conflicts, concurrent writes, dry-run, replacement of both UIDs, malformed or missing consent and withdrawal with warmed caches in `test/integration/auth/workloadidentityfederation_consent_test.go`.
- [X] T021 [US2] Implement explicit singleton cross-namespace audiences and transactional issuer/audience-to-target assignment validation, including existing local grants, conflicts on update, deletion, dry-run and restore, in `pkg/apis/authentication/validation/workloadidentityfederation.go`, `pkg/registry/authentication/workloadidentityfederation/index.go` and `pkg/registry/authentication/workloadidentityfederation/storage.go`.
- [X] T022 [US2] Parse and verify consent from current ServiceAccount annotations in `pkg/kubeapiserver/authenticator/federation_consent.go` and invoke from `pkg/kubeapiserver/authenticator/federation.go` after T021. Bind `Target ServiceAccount.consent` to both current UIDs per [data-model.md](data-model.md) and the consent contract, fail closed on stale or malformed consent and retain independent grants.

## Phase 5 — US3 Deploy from a build cluster (P2)

**Goal** Accept short-lived ServiceAccount credentials from an approved internal issuer.

**Independent test** Mint a build-cluster ServiceAccount token for the destination audience and verify through runtime TokenReview that it yields the runtime deployer's username and UID.

- [X] T023 [P] [US3] Add an internal TLS build-cluster TokenRequest-to-TokenReview scenario, including incorrect destination audience, in `test/integration/auth/workloadidentityfederation_build_test.go`.
- [X] T024 [P] [US3] Exercise approved and denied discovery/JWKS redirects and dial destinations, CA checks, rotation and bounded unknown-key refresh in `pkg/kubeapiserver/authenticator/federation_issuer_test.go`.
- [X] T025 [US3] Document the internal build issuer, egress and CA policy setup with runtime trust and a destination TokenRequest example in `specs/001-workload-identity-federation/quickstart.md`. Validate the scenario through T023 using the generic issuer implementation from US1.

## Phase 6 — US4 Reuse approved group bindings (P2)

**Goal** Apply existing RBAC group bindings through operator-approved claim mappings.

**Independent test** An approved group authorizes access through its existing binding and preserves the ServiceAccount username and UID. Reserved and unapproved outputs fail the candidate.

- [X] T026 [P] [US4] Test direct claim and CEL mappings, group authorization, extra allowlists, identity preservation, reserved outputs and live policy changes in `test/integration/auth/workloadidentityfederation_mappings_test.go`.
- [X] T027 [US4] Compile and evaluate mappings with structured authentication semantics and exact current operator allowlists in `pkg/kubeapiserver/authenticator/federation_mapping.go` and replace the interim mapping rejection in `pkg/kubeapiserver/authenticator/federation.go`. Enforce reserved groups and identity extra restrictions before adding `Federated identity.mappedGroups` and `Federated identity.extra` per [data-model.md](data-model.md). Fail invalid dynamic outputs and preserve the ServiceAccount principal.

## Phase 7 — US5 Diagnose and audit federation (P3)

**Goal** Make issuer health, recent subjects and federated request attribution visible to authorized readers.

**Independent test** Observe discovery, TLS and missing-account conditions, repair the grant, and authenticate 21 distinct subjects across both servers. Verify the 20 newest entries, repeat-subject timestamp refresh and matching review and audit attribution.

- [X] T028 [P] [US5] Test sanitized conditions and recovery, multi-server subject merge, TokenReview/Whoami and audit attribution, and bounded metric labels in `test/integration/auth/workloadidentityfederation_observability_test.go`.
- [X] T029 [P] [US5] Add describe output tests for spec, conditions and recent subjects in `staging/src/k8s.io/kubectl/pkg/describe/workloadidentityfederation_test.go`.
- [X] T030 [US5] Publish issuer and ServiceAccount conditions and merge bounded per-server successful-subject observations asynchronously via optimistic status writes in `pkg/kubeapiserver/authenticator/federation_status.go` and `pkg/controlplane/instance.go`. Enforce [data-model.md](data-model.md) fields `Status.conditions`, `Status.conditions.observedGeneration`, `Status.conditions.lastTransitionTime`, `Status.recentSubjects`, `Status.recentSubjects.subject` and `Status.recentSubjects.lastSeenTime`. Sanitize destinations and HTTP/connection/TLS results, omit upstream bodies, take the latest timestamp per subject and order newest first with a subject tie-break before truncating to 20.
- [X] T031 [US5] Instrument authentication outcomes, issuer fetch operation/outcome and duration, and cache size in `pkg/kubeapiserver/authenticator/federation_metrics.go`, `pkg/kubeapiserver/authenticator/federation.go`, `pkg/kubeapiserver/authenticator/federation_issuer.go` and `pkg/kubeapiserver/authenticator/federation_cache.go` using bounded labels. Verify existing request identity auditing and ordinary resource write auditing against T028.
- [X] T032 [US5] Register the federation describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and render spec, conditions and recent subjects in `staging/src/k8s.io/kubectl/pkg/describe/workloadidentityfederation.go` after T029.

## Phase 8 — Polish and cross-cutting validation

- [X] T033 [P] Benchmark fresh equal-claim JWTs and reused credentials separately against equivalent operator-authenticated requests in `pkg/kubeapiserver/authenticator/federation_bench_test.go`.
- [ ] T034 [P] Implement and run the integration load case in `test/integration/auth/workloadidentityfederation_load_test.go` at 1,000 authorized requests/s per API server and verify the 2 ms p99 delta for both workloads against the operator baseline.
- [X] T035 Run the targeted unit, integration and end-to-end validation in `specs/001-workload-identity-federation/quickstart.md`, verify generated artifacts through the repository workflow and record benchmark and load results there.

## Dependencies and execution order

- Setup → Foundations → US1 → US2, US3 and US4. US3 exercises the common issuer path and is independently deliverable once US1 lands. US2 and US4 share the candidate implementation, so serialize T022 and T027.
- US5 uses the shared verification, status and review infrastructure from US1. Its metrics and final acceptance run follow candidate and policy changes. Schedule its implementation after US2 and US4 to avoid edits to shared authentication files.
- Run Polish after the story phases. Run T033 and T034 before T035. Within each story, complete its test tasks before the applicable implementation and run the independent test at the checkpoint.

## Parallel examples

| Story | Work that can run concurrently |
|---|---|
| US1 | T010–T012 use distinct test files. After tests, T013–T016 use distinct implementation files. |
| US2 | T020 can run alongside US3's T023 and US4's T026 after US1. |
| US3 | T023 and T024 cover integration and issuer behavior in separate files. |
| US4 | T026 can run alongside US2's T020 and US3's T024 after US1. |
| US5 | T028 and T029 cover control-plane and CLI contracts in separate files. |

## Implementation strategy

1. Complete setup, foundations and US1 for the MVP. Verify both clusters and distributed revocation with the gate enabled and confirm persisted grants remain inert with the gate disabled.
2. Add central CI consent, validate build-cluster issuance and add approved claim mappings. Run each story's independent test before proceeding to shared observability.
3. Finish status, audit, metrics and describe, then run the full validation and release performance checks.

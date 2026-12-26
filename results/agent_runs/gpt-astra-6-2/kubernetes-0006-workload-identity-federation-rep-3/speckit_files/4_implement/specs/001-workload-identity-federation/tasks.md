---
description: "Implementation tasks for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/federation.md) and [acceptance scenarios](quickstart.md).

Paths are repository-relative. New Go files use the repository license header. Field citations use the entity and field names in [data-model.md](data-model.md), including descriptive field names for internal state. Tasks marked `[P]` can run together in the groups listed below. Write each story's tests first and confirm the missing behavior before implementing it.

## Phase 1: Setup

- [X] T001 Register the default-off v1.39 alpha gate in `pkg/features/kube_features.go` and its versioned gate table. Use it jointly with effective resource configuration throughout the implementation.
- [X] T002 Create the shared real-etcd integration fixture in `test/integration/auth/workloadidentityfederation_fixture_test.go` with a controllable HTTPS discovery/JWKS server, ephemeral signed credentials, per-replica clients and configurable runtime gates, profiles and audiences.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Define and register the public types in `staging/src/k8s.io/api/authentication/v1alpha1/types.go` and `register.go`, and internal equivalents in `pkg/apis/authentication/types.go` and `register.go`. Add conversion, lifecycle and schema annotations for data-model.md fields `WorkloadIdentityFederation.TypeMeta`, `WorkloadIdentityFederation.ObjectMeta`, `WorkloadIdentityFederation.spec`, `WorkloadIdentityFederation.status`, list fields `WorkloadIdentityFederation.ListMeta` and `WorkloadIdentityFederation.items`, `Spec.issuer`, `Spec.audiences`, `Spec.subjects`, `Spec.serviceAccountRef`, `Spec.claimValidationRules`, `Spec.claimMappings`, `Status.conditions` and `Status.recentSubjects`. Preserve omitted target namespace on round trip.
- [X] T004 [P] Extend internal and v1 AuthenticationConfiguration in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go` and `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1/types.go`. Validate the operator file at startup and on atomic reload in `pkg/kubeapiserver/options/authentication.go`. Implement data-model.md `Operator trust entry.Approved issuer`, `Operator trust entry.effective discovery URL`, `Operator trust entry.CA bundle`, `Operator trust entry.endpoint origins`, `Operator trust entry.approved destination CIDRs`, `Operator trust entry.group prefixes`, `Operator trust entry.extra-key allowlist` and `Operator trust entry.disclosure settings` per contract. Keep JWT configuration independent and publish profile generations for invalidation.
- [X] T005 [P] Add the opt-in atomic namespace cap to `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go` and propagate it through the storage interface and decorators. Implement the research revision guard for create and absent-to-present updates including apply, with dry-run, existing-key precedence, context-bounded retries and Forbidden identifying the limit.
- [X] T006 Implement field-specific validation in `pkg/apis/authentication/validation/validation.go` for data-model.md `Spec.issuer.url`, `Spec.issuer.discoveryURL`, `Spec.issuer.certificateAuthority`, `Spec.audiences`, `Spec.subjects`, `Spec.serviceAccountRef.name`, `Spec.serviceAccountRef.namespace`, `Spec.claimValidationRules`, `Spec.claimMappings.groups` and `Spec.claimMappings.extra`. Compile structured-auth CEL and validate mapping delegation against the active operator profile. Expose only supported mapping fields.
- [X] T007 Implement namespaced main/status REST strategies in `pkg/registry/authentication/workloadidentityfederation/strategy.go` and `pkg/registry/authentication/workloadidentityfederation/storage.go`. Enforce data-model.md `WorkloadIdentityFederation.spec` and `WorkloadIdentityFederation.status` write ownership, generation and apply resets. Wire capped storage, namespace filtering, cluster list/watch, status verbs and short name into `pkg/registry/authentication/rest/storage_authentication.go`.
- [X] T008 Register storage version, resource priority, discovery and OpenAPI serving through `pkg/controlplane/instance.go`. Wire both contract flags in `pkg/kubeapiserver/options/authentication.go` through startup, checking positive capacity (default 50) and nonnegative TTL (default 15m, zero disables reuse). Gate workers, authentication and storage on effective serving state.
- [X] T009 Grant scoped resource reads via view aggregation, writes via admin and status writes to control-plane writers in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`; verify effective admin/edit/view verbs without widening ServiceAccount or RoleBinding rights.
- [X] T010 Run `make update` from `Makefile` to regenerate conversions, deepcopy, protobuf, lifecycle, OpenAPI, typed clients, apply configs, listers, informers and feature-gate artifacts. Verify strict decoding and round trips in `pkg/apis/authentication/v1alpha1/roundtrip_test.go`.
- [X] T011 Exercise the resource/status contract and capacity with real etcd in `test/integration/apiserver/workloadidentityfederation_test.go`: race create and apply on multiple servers for one slot, free and reuse it, check dry-run, status ownership including apply, RBAC, and disable/downgrade/re-enable against retained objects. Verify disabled replicas stop serving, authenticating and running workers.

## Phase 3: US1 — Deploy from a trusted branch (P1, MVP)

**Independent test** — A fresh main-branch credential deploys with existing grants and gets 403 outside them. Another branch gets 401. Changing only the server works across 140 opted-in runtime configurations.

- [X] T012 [P] [US1] Add branch, portable and isolated audience, precedence, malformed credential, authorization and review scenarios in `test/integration/auth/workloadidentityfederation_branch_test.go`. Compare bearer, TokenReview, SelfSubjectReview and whoami, including equal timestamps and unavailable candidates.
- [X] T013 [P] [US1] Test both create spellings, issuer aliases, required flags, repeated values, namespace, output and dry-run in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go`.
- [X] T014 [US1] Build the approved HTTPS transport in `pkg/kubeapiserver/authenticator/federation/transport.go` using the contract's origin, connected-IP, SNI, redirect, timeout and body checks on every discovery and key fetch. Reject unsupported egress and prevent credential forwarding.
- [X] T015 [US1] Implement shared asynchronous discovery/key workers in `pkg/kubeapiserver/authenticator/federation/issuer.go` per research and data-model.md `Issuer trust state.Effective tuple`, `Issuer trust state.key set`, `Issuer trust state.readiness`, `Issuer trust state.last attempt`, `Issuer trust state.sanitized failure` and `Issuer trust state.freshness generation`. Isolate differing trust, refresh with jitter, coalesce unknown keys, back off on failure, cancel on last reference and replace workers on profile reload.
- [X] T016 [US1] Build policy and live account indexes in `pkg/kubeapiserver/authenticator/federation/snapshot.go` with watch replay, atomic consistent paginated baselines and independent 55-second freshness leases per research. Fail closed during startup, stale or incomplete rebuilds; discard overtaken snapshots. Order candidates by data-model.md `WorkloadIdentityFederation.ObjectMeta` creation timestamp and UID.
- [X] T017 [US1] Implement candidate evaluation in `pkg/kubeapiserver/authenticator/federation/verifier.go` using vendored verification primitives and trusted keys. Apply every FR-006 signature, algorithm, issuer, typed time, skew, audience, subject and validation-rule check to each fresh credential. Apply evaluation defaults, skip ineligible candidates and select the first fully passing live local target. Decline foreign targets or unsupported mappings until their respective story is implemented.
- [X] T018 [US1] Construct authoritative ServiceAccount identity, standard groups, federation extra and optional JTI using live target UID in `pkg/kubeapiserver/authenticator/federation/identity.go`. Compose federation after operator authenticators outside their token cache and before anonymous fallback in `pkg/kubeapiserver/authenticator/config.go`. Preserve request-header, certificate, bearer and websocket behavior and pass identity through ordinary authorization, quota, Pod Security and audit.
- [X] T019 [US1] Mark explicit review audiences in `pkg/registry/authentication/tokenreview/storage.go` and implement direct, omitted and explicit intersection semantics in `pkg/kubeapiserver/authenticator/federation/audiences.go`. Wire informer and verifier startup, reload and shutdown into `pkg/controlplane/instance.go`.
- [X] T020 [US1] Register create workloadidentityfederation and wif in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` and implement the typed command in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` per the CLI contract. Run both US1 suites.

## Phase 4: US2 — Trust a build cluster (P1)

**Independent test** — Two build jobs using a private CA and empty subject list receive the same runtime account. Within 60 seconds of deletion every replica declines its previous identity. Recreation uses the new UID.

- [X] T021 [P] [US2] Exercise private CA, approved Service DNS, alternate discovery, redirects, tuple sharing/isolation, key rotation and empty subjects in `test/integration/auth/workloadidentityfederation_build_test.go`. Include mismatched TLS and disallowed endpoint destinations.
- [X] T022 [P] [US2] Add HA deletion/recreation and stale-source scenarios in `test/integration/auth/workloadidentityfederation_revocation_test.go` with TTL exceeding the bound. Stall watches and interrupt baselines, delete account or federation during sync, and probe each replica with cached and fresh tokens past 60 seconds.
- [X] T023 [US2] Implement bounded exact-token reuse in `pkg/kubeapiserver/authenticator/federation/cache.go` and integrate it in `pkg/kubeapiserver/authenticator/federation/verifier.go` per data-model.md `Verification cache.Per-process bounded LRU` and data-model.md key components `Verification cache.process-keyed digest of entire bearer token`, `Verification cache.effective trust/key generation`, `Verification cache.policy UID/generation`, `Verification cache.audience mode/set` and `Verification cache.target UID`. Recheck precedence, freshness, target, consent, profile and credential validity on hits. Evict on relevant changes and honor both expiry bounds. Run build and HA scenarios with reuse enabled and disabled.

## Phase 5: US3 — Onboard teams to central CI (P2)

**Independent test** — Each of 100 approved subjects selects exactly its own deployer. Unconsenting, stale and ambiguous targets cannot receive that identity.

- [X] T024 [P] [US3] Test annotation validation and ordinary ServiceAccount updates in `pkg/registry/core/serviceaccount/strategy_test.go`, including malformed references, empty scopes and copied stale consent.
- [X] T025 [P] [US3] Add the 100-team central policy scenario to `test/integration/auth/workloadidentityfederation_consent_test.go`. Cover explicit namespace narrowing, both ambiguity cases, RoleBinding alone, withdrawal across replicas within 60 seconds and source/target recreation.
- [X] T026 [US3] Parse and validate the contract annotation on account create/update in `pkg/registry/core/serviceaccount/strategy.go`. Bind data-model.md `ServiceAccount consent.source namespace/name/UID`, `ServiceAccount consent.target name/UID` and `ServiceAccount consent.permitted subjects` using the contract's JSON fields. Return annotation-specific errors and preserve unrelated updates.
- [X] T027 [US3] Implement indexed consent resolution in `pkg/kubeapiserver/authenticator/federation/targets.go` and connect snapshot changes to verifier and cache invalidation. Intersect policy and consent subjects, check both live UIDs, and require exactly one distinct eligible target. Run the consent suites.

## Phase 6: US4 — Use existing group grants (P2)

**Independent test** — Two valid tokens with the same subject and different groups receive different RBAC decisions. Invalid or undelegated output yields no partial identity.

- [X] T028 [P] [US4] Test mapping compilation, typed evaluation and reserved or colliding output in `pkg/kubeapiserver/authenticator/federation/mapping_test.go` against the operator and policy contract.
- [X] T029 [P] [US4] Exercise existing oidc-prefixed grants, same-subject fresh tokens, allowed extras, operator precedence and profile withdrawal/reload with warm caches in `test/integration/auth/workloadidentityfederation_groups_test.go`.
- [X] T030 [US4] Implement verified-claim evaluation in `pkg/kubeapiserver/authenticator/federation/mapping.go` for data-model.md `Claim rules and mappings.claim/requiredValue`, `Claim rules and mappings.expression/message`, `Claim rules and mappings.claim/prefix`, `Claim rules and mappings.expression`, `Claim rules and mappings.key` and `Claim rules and mappings.valueExpression`. In `pkg/kubeapiserver/authenticator/federation/verifier.go` apply current operator limits before returning any mapped groups or extras, preserving authoritative fields. Run both mapping suites.

## Phase 7: US5 — Diagnose and audit a deployment (P2)

**Independent test** — Describe distinguishes an HTTP failure, TLS failure and missing account. After recovery, whoami and audit identify the same account and federation, and status shows successful subjects within one minute.

- [X] T031 [P] [US5] Add multi-replica diagnostics, history, audit and metric assertions in `test/integration/auth/workloadidentityfederation_status_test.go`. Include withheld text, HTTP and TLS errors, recovery, 21 successes plus repeats and failures, policy writes and successful request audit events.
- [X] T032 [P] [US5] Test describe rendering of policy spec, both conditions and timestamped subjects in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`.
- [X] T033 [US5] Classify discovery/key failures in `pkg/kubeapiserver/authenticator/federation/diagnostics.go` using the contract's stage, sanitized URL, HTTP status, dial/TLS context and bounded disclosure rules. Fan out shared issuer changes to every affected policy.
- [X] T034 [US5] Implement coalesced control-plane status writes in `pkg/kubeapiserver/authenticator/federation/status.go` per data-model.md `Status.conditions`, `Status.recentSubjects.subject` and `Status.recentSubjects.lastSeenTime`. Reconcile IssuerReady and ServiceAccountFound including implicit target counts. Merge successful observations from hits and fresh verification by UID on conflicts, reject stale generation work, preserve transition times and skip unchanged writes.
- [X] T035 [US5] Register and instrument the four FR-014 alpha metrics in `pkg/kubeapiserver/authenticator/federation/metrics.go` using the exact names, result values and label restrictions in `contracts/federation.md`; count one auth result per attempt and measure shared fetches and cache occupancy.
- [X] T036 [US5] Register the generated client-backed describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and verify namespace-readable diagnostics and successful request provenance with both US5 suites.

## Phase 8: Polish and release validation

- [X] T037 [P] Implement and run BenchmarkWorkloadIdentityFederation in `test/integration/auth/workloadidentityfederation_bench_test.go` per quickstart. Record matched open-loop native/federated p99 distributions at 1,000 requests/s/server with cold, fresh repeated-subject and exact-token traffic during background refresh and status writes. Report errors, throughput, hardware, mix and delta against the 2 ms budget.
- [X] T038 [P] Execute the two-cluster commands and full acceptance matrix in `specs/001-workload-identity-federation/quickstart.md`. Run focused unit/race, real-etcd, HA and kubectl suites and check mixed-version shutdown and re-enable with identical flags/profiles on replicas.
- [X] T039 Run final `make update` and relevant verification from `Makefile`; inspect generated metrics, CLI and API artifacts for reproducibility and confirm the default-off baseline.

**Performance acceptance result:** T037 and T038 were executed. SC-002 remains unmet across repeated measurements. See the recorded distributions and histograms in [quickstart.md](quickstart.md).

## Dependencies and parallel execution

Setup → foundation → US1. After US1, US2 supplies cache integration for the hot-cache checks in US3 and US4. US5 uses the completed target resolver and cache to report observations. Final validation follows all five stories. Within each story the listed test files can be developed together; integrate shared verifier and startup changes in phase order.

| Phase | Parallel example |
|---|---|
| Foundation | Public policy types, operator configuration and capped storage use separate source files. |
| US1 | Branch/TokenReview integration tests and create command tests. |
| US2 | Build issuer tests and stalled-replica revocation tests. |
| US3 | Annotation strategy tests and central-policy integration tests. |
| US4 | Mapping unit tests and RBAC integration tests. |
| US5 | Status/audit integration tests and describe output tests. |

## Implementation strategy

Deliver setup, foundation and US1 as the trusted-branch MVP with fresh verification on every request. Validate the portable audience and scoped authorization before adding reuse. Add the build-cluster, central-CI, group-mapping and diagnostics increments in order, rerunning earlier story checks at each checkpoint. Run the comparative benchmark on isolated capacity so other acceptance runs do not distort latency.

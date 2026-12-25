---
description: "Implementation tasks for namespaced workload identity federation"
---

# Tasks: Namespaced Workload Identity Federation

Use [spec.md](spec.md) for acceptance, [plan.md](plan.md) and [research.md](research.md) for integration decisions, [data-model.md](data-model.md) for invariants, [interfaces.md](contracts/interfaces.md) for public behavior and [quickstart.md](quickstart.md) for validation. Paths below are repository-relative. New Go files use the repository license header. Write the listed tests before implementing their behavior.

## Phase 1 — Setup

- [X] T001 Establish the gate-off baseline in test/integration/auth/workload_identity_federation_test.go with a reusable runtime server fixture, direct-replica clients, native bearer control and assertions for absent federation discovery and unchanged native authentication.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Declare the default-off v1.39 alpha gate in pkg/features/kube_features.go and register its versioned specification following the package convention.
- [X] T003 [P] Define both namespaced resource and list kinds in staging/src/k8s.io/api/authentication/v1alpha1/types.go and pkg/apis/authentication/types.go with metadata, client generation and schema annotations. Register in the corresponding register.go files, including pkg/apis/authentication/v1alpha1/register.go for conversion/defaulting. Model Federation.status.conditions, Federation.status.conditions[].type, Federation.status.conditions[].observedGeneration, Federation.status.recentSubjects, Federation.status.recentSubjects[].subject and Federation.status.recentSubjects[].lastSeen per [data-model.md](data-model.md).
- [X] T004 [P] Define and register operator policy in staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/types.go and staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go. Implement strict loading and validation for WorkloadIdentityFederationConfiguration.destinations, destinations[].host, destinations[].port, destinations[].allowedCIDRs, destinations[].egressClass and WorkloadIdentityFederationConfiguration.mappingGrants, including each grant's source namespace/name, issuer, target namespace/account, allowed groups and extra key/value sets per [data-model.md](data-model.md).
- [X] T005 Implement namespace-aware defaults and field-addressed validation in pkg/apis/authentication/v1alpha1/defaults.go and pkg/apis/authentication/validation/validation.go for WorkloadIdentityFederation.spec.issuer, WorkloadIdentityFederation.spec.discoveryURL, WorkloadIdentityFederation.spec.certificateAuthority, WorkloadIdentityFederation.spec.audiences, WorkloadIdentityFederation.spec.subjects, WorkloadIdentityFederation.spec.serviceAccountRef.name, WorkloadIdentityFederation.spec.serviceAccountRef.namespace and WorkloadIdentityFederation.spec.targetSelection per [data-model.md](data-model.md). Validate WorkloadIdentityFederationApproval.spec.federationRef.namespace, WorkloadIdentityFederationApproval.spec.federationRef.name, WorkloadIdentityFederationApproval.spec.federationRef.uid, WorkloadIdentityFederationApproval.spec.issuer, WorkloadIdentityFederationApproval.spec.subjects and WorkloadIdentityFederationApproval.spec.serviceAccountName against [data-model.md](data-model.md).
- [X] T006 Adapt staged structured JWT validators/compiler inputs in pkg/apis/authentication/validation/validation.go for WorkloadIdentityFederation.spec.claimValidationRules, WorkloadIdentityFederation.spec.claimMappings.groups and WorkloadIdentityFederation.spec.claimMappings.extra per [data-model.md](data-model.md). Reject invalid CEL types, conflicting forms, reserved destinations and duplicate keys on write. Cover accepted and rejected fields and 422 paths in pkg/apis/authentication/validation/validation_test.go.
- [X] T007 Run make update via Makefile for conversions, deep copies, protobuf, OpenAPI, clients, listers, informers and apply configurations. Verify round trips for both kinds in pkg/apis/authentication/v1alpha1/roundtrip_test.go and policy decoding with the staged scheme.
- [X] T008 Parse, validate and propagate all three contract flags in pkg/kubeapiserver/options/authentication.go including zero, omitted, invalid and negative inputs. Absent policy grants no destination or mapped identity. Cover startup defaults and errors in pkg/kubeapiserver/options/authentication_test.go.
- [X] T009 Implement the namespace count guard in staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go and expose opt-in storage plumbing. Follow the Namespace count counter in [data-model.md](data-model.md) and plan step 2 for consistent bootstrap, revision comparisons, atomic transformed writes and final removal. Test retries, concurrent initialization, finalizers, dry-run, preconditions, failed writes and restart in staging/src/k8s.io/apiserver/pkg/storage/etcd3/store_test.go.
- [X] T010 Add namespaced strategies/stores in pkg/registry/authentication/workloadidentityfederation/storage.go and pkg/registry/authentication/workloadidentityfederationapproval/storage.go. Wire the cap only on federation creation (including apply and generated names), preserve updates at capacity, return the contract's 403 and isolate status/spec/generation on both write paths.
- [X] T011 Register both resources, wif short name and federation status in pkg/registry/authentication/rest/storage_authentication.go and version priority in cmd/kube-apiserver/app/aggregator.go. Honor gate and per-resource runtime configuration, including inert persisted objects and disabled approval storage.
- [X] T012 Aggregate gated namespace permissions for both resources and restrict status mutation to the control-plane writer in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go. Verify view, edit, admin and status permissions plus the concurrent 51-create StorageAndRollout scenario in test/integration/auth/workload_identity_federation_test.go.
- [X] T013 Implement per-server immutable indexes in pkg/kubeapiserver/authenticator/federation/snapshot.go for the candidate, approval and account keys in [data-model.md](data-model.md). Publish changes atomically, discard failed compilations and relisted deletions, and implement per-collection authoritative revision barriers following plan step 3. Expose a final freshness/version check for every successful request.
- [X] T014 Start and stop synchronized watches and workers with the server in pkg/controlplane/instance.go. Gate on effective storage availability and keep cold or stale state ineligible. Keep status-only updates from changing trust versions.

## Phase 3 — US1: Deploy from the team's main branch (P1, MVP)

**Goal and independent test.** With equivalent trust on two clusters, change only the server address. Main can deploy as the current local account, feature receives 401 and an out-of-role main request receives 403. Identity reviews and audit identify the same source and target.

- [X] T015 [P] [US1] Add BranchAndReview with a controlled HTTPS issuer in test/integration/auth/workload_identity_federation_branch_test.go. Check two clusters, explicit/implicit TokenReview, SelfSubjectReview, audit extras, native precedence, branch rejection, 403 and independent credentials for one subject.
- [X] T016 [P] [US1] Table-test signature/issuer, expiry and skew boundaries, subjects, candidate ordering and cache invalidation in pkg/kubeapiserver/authenticator/federation/verifier_test.go. Include equal timestamps, changed keys and a newly eligible older candidate.
- [X] T017 [P] [US1] Test aliases, repeatable options, local/remote references, manifest equivalence and dry-run output in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go.
- [X] T018 [US1] Implement policy-bound HTTPS transport in pkg/kubeapiserver/authenticator/federation/transport.go. Check every initial URL, advertised JWKS and redirect, resolve and pin approved addresses, preserve TLS hostname and select approved Cluster or ControlPlane egress. Bound redirects, time, response sizes and concurrency, disable environment proxies and honor configured roots.
- [X] T019 [US1] Implement reference-counted issuer pools in pkg/kubeapiserver/authenticator/federation/issuer.go using the Process-local state issuer pool key in [data-model.md](data-model.md). Fetch on change and every ten minutes, validate issuer and usable asymmetric keys, coalesce unknown-kid refreshes at 30-second minimum intervals, version key replacements and suspend unhealthy pools.
- [X] T020 [US1] Verify each token using vendored JOSE in pkg/kubeapiserver/authenticator/federation/verifier.go. Route only by unverified issuer, apply plan step 5 time checks, configured audiences, subject filters and compiled rules to signed local claims. Disable distributed claim retrieval.
- [X] T021 [US1] Implement bounded cache/eviction in pkg/kubeapiserver/authenticator/federation/cache.go using the Process-local state credential cache key, verified inputs and deadline per [data-model.md](data-model.md). Bind TTL to token validity, trust versions and freshness and support zero TTL.
- [X] T022 [US1] Select candidates by creation time then UID in pkg/kubeapiserver/authenticator/federation/authenticator.go. Resolve a live local account, construct the contract identity and recheck versions and freshness before success even on a cache hit. Continue past ineligible candidates. Until US2/US4 are integrated, leave remote/fan-out candidates and candidates requiring mapped outputs ineligible.
- [X] T023 [US1] Mark implicit audiences in staging/src/k8s.io/apiserver/pkg/endpoints/filters/authentication.go and pkg/registry/authentication/tokenreview/storage.go using a staged authentication context helper. Implement the contract's implicit translation and explicit three-way intersection in the federation authenticator.
- [X] T024 [US1] Install the gated fallback after the cached incumbent union in pkg/kubeapiserver/authenticator/config.go for HTTP and websocket bearer paths. Preserve existing success, failure and anonymous behavior, ordinary admission, authorization, quota and audit.
- [X] T025 [US1] Implement and register the create command in staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go and staging/src/k8s.io/kubectl/pkg/cmd/create/create.go. Use the typed client and standard namespace, dry-run and output handling per the CLI contract.

## Phase 4 — US2: Delegate central CI (P2)

**Goal and independent test.** With two same-named deployers and one central source, issue only the identity uniquely approved by its owner. Withdraw approval, introduce ambiguity and recreate the source to verify each transition.

- [X] T026 [P] [US2] Add DelegationAndMapping delegation cases in test/integration/auth/workload_identity_federation_delegation_test.go covering explicit remote and fan-out modes, duplicate same-target approvals, conflicts, absent accounts, RoleBinding alone, source recreation and unavailable approval storage.
- [X] T027 [P] [US2] Build HARevocation in test/integration/auth/workload_identity_federation_ha_test.go. Poll each replica each second through trust deletion, approval withdrawal, account deletion/recreation and interrupted watch delivery. Enforce the 60-second limit and current UID on recovery.
- [X] T028 [US2] Implement the two selection modes in pkg/kubeapiserver/authenticator/federation/target.go per [data-model.md](data-model.md). Match source UID/name/namespace, exact issuer, verified subject and target name, deduplicate before checking account existence, reject ambiguity and terminating targets.
- [X] T029 [US2] Integrate selection and approval/account freshness checks into pkg/kubeapiserver/authenticator/federation/authenticator.go on fresh and cached credentials. Verify the two-team audit trail and recovery after withdrawal in T026–T027.

## Phase 5 — US3: Deploy from a build cluster (P2)

**Goal and independent test.** A build Job with a runtime-audience projected token can read permitted runtime resources via an approved private issuer. A token intended solely for the build API receives 401.

- [X] T030 [P] [US3] Exercise Service DNS, per-hop egress and address checks, TLS roots, redirects, key rotation and refresh coalescing with fixture transports in pkg/kubeapiserver/authenticator/federation/transport_test.go.
- [X] T031 [P] [US3] Add a two-cluster projected-volume Job scenario in test/e2e/auth/workload_identity_federation.go using quickstart.md's isolated credential probe. Exercise explicit runtime and build-only audiences with distinct cluster issuers.
- [X] T032 [US3] Wire the server egress selector and Service resolver to the federation transport in pkg/controlplane/instance.go for approved private destinations. Exercise T030–T031 with private PKI and an independently configured runtime.

## Phase 6 — US4: Reuse existing group bindings (P2)

**Goal and independent test.** Compare access to a resource bound only to an approved oidc: group for tokens with and without its verified claim. Reject a candidate if any expanded group or extra exceeds its grant.

- [X] T033 [P] [US4] Add the mapping portion of DelegationAndMapping in test/integration/auth/workload_identity_federation_mapping_test.go. Check bound-resource access, scoped grants, claim and CEL forms, reserved groups/domains and mixed approved/unapproved outputs.
- [X] T034 [P] [US4] Cover compiler types, optional claims, malformed extra keys and result validation in pkg/kubeapiserver/authenticator/federation/mapping_test.go.
- [X] T035 [US4] Evaluate compiled mappings against signed claims in pkg/kubeapiserver/authenticator/federation/mapping.go. Match operator grants to exact source, issuer and selected account and authorize every group and extra key/value. Enforce reserved namespaces and domains including subdomains.
- [X] T036 [US4] Integrate approved results into pkg/kubeapiserver/authenticator/federation/authenticator.go after target resolution on each request. Preserve the account username/UID, deduplicate groups, preserve built-in extras and skip unauthorized candidates.

## Phase 7 — US5: Diagnose a failed workflow (P2)

**Goal and independent test.** With namespace read access, distinguish HTTP, TLS and missing-target failures, recover the issuer, then identify the most recent successful subject and correlate the request with audit.

- [X] T037 [P] [US5] Build IssuerHealth in test/integration/auth/workload_identity_federation_health_test.go. Exercise HTML/HTTP and TLS failures, recovery, multi-target conditions and two-server observations for 21 distinct successes, repeat successes and a failed subject.
- [X] T038 [P] [US5] Test spec, conditions and timestamped recent-subject display in staging/src/k8s.io/kubectl/pkg/describe/describe_test.go including empty status.
- [X] T039 [US5] Implement lease-led conditions reconciliation in pkg/controlplane/controller/workloadidentityfederation/conditions.go. Initialize Unknown, populate observedGeneration, distinguish discovery/JWKS failures and target absence, and report sorted bounded missing targets or NoApprovedTargets. Classify and sanitize endpoints, HTTP codes and diagnostics per plan step 4.
- [X] T040 [US5] Implement bounded per-server success recording in pkg/controlplane/controller/workloadidentityfederation/subjects.go. Merge the model's top 20 subjects under resourceVersion retries, coalesce per object at ten-second intervals, guard UID replacement and preserve conditions. Connect success notifications and condition reconciliation in pkg/controlplane/instance.go without blocking authentication on status writes.
- [X] T041 [US5] Register and implement the federation describer in staging/src/k8s.io/kubectl/pkg/describe/describe.go and validate the namespace-reader recovery sequence in quickstart.md.

## Phase 8 — Polish and cross-cutting validation

- [X] T042 [P] Register and instrument the four alpha metrics from contracts/interfaces.md in pkg/kubeapiserver/authenticator/federation/metrics.go and the authentication, fetch and cache paths. Check exactly one terminal result per attempt, duration and eviction accounting with bounded labels.
- [X] T043 [P] Implement the Load scenario in test/integration/auth/workload_identity_federation_benchmark_test.go for one central source and 100 targets. Compare native, repeated-token and pre-minted fresh-token cohorts at 1,000 requests/s/server. Record throughput, errors, fetch/cache metrics and p99 delta against the 2 ms budget.
- [X] T044 Run the storage, rollout, review, delegation, health, HA and load scenarios from specs/001-workload-identity-federation/quickstart.md. Verify gate disable/re-enable, native compatibility, audit of resource writes, and the two-runtime workflow changing only server address. Record measured outcomes and any unavailable external trial separately.
- [ ] T045 Run make update via Makefile and verify reproducible generated output, staged package independence, focused package/integration tests and make verify before alpha sign-off.

  Validation ran. Both binaries built, all eight integration scenarios passed, cross-platform type checking passed, and an independent checkout reproduced all 46 checked generated files. Alpha sign-off remains open. Repository-wide verification returned a failure, including clean-worktree checks and checks against the supplied Spec Kit scripts. The sustained load measurements in [quickstart.md](quickstart.md) exceeded the incremental p99 budget.

## Dependencies and parallel execution

Setup → foundation → US1 → {US2, US3, US4, US5} → polish. US4 can validate against a local target independently of US2. The multi-target portion of US5 and combined mapping/delegation checks require US2. Serialize edits to the shared authenticator and server wiring. Each story's checkpoint is its independent test above.

| Phase | Work that can proceed together once prerequisites are ready |
|---|---|
| Foundation | T002, T003 and T004 touch distinct registration surfaces. |
| US1 | T015, T016 and T017 cover separate entry points. After the tests, CLI implementation T025 can proceed alongside verifier work. |
| US2 | T026 and T027 use separate fixtures for target selection and replica freshness. |
| US3 | T030 and T031 exercise transport and Job projection independently. |
| US4 | T033 and T034 cover authorization and expression semantics in separate packages. |
| US5 | T037 and T038 exercise controller behavior and CLI rendering independently. |
| Polish | T042 and T043 can be developed together. Run the measured comparison after instrumentation lands. |

## Implementation strategy

Deliver phases 1–3 as the local, main-branch MVP and run BranchAndReview before expanding trust. Add the P2 stories incrementally, using distinct namespaces and operator policy fixtures for their independent tests. Run combined HA, scale and rollout checks on the assembled feature before enabling the alpha gate in a trial cluster.

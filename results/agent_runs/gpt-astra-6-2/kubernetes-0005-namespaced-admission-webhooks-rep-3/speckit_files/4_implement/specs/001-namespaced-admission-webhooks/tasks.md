---
description: "Implementation tasks for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), the [API contract](contracts/api.md), the [platform contract](contracts/platform.md) and [quickstart.md](quickstart.md). Paths in tasks are relative to the repository root. New Go sources use the repository boilerplate. Generate derived files with `make update`. Within a phase, [P] identifies independent work in the parallel groups listed below.

## Phase 1 — Setup

- [X] T001 Build the shared TestNamespacedAdmissionWebhooks fixture in `test/integration/apiserver/admissionwebhook/namespaced_test.go` with two disposable API servers on shared etcd, per-replica gate/config controls, controllable time, recording TLS endpoints and distinct platform, team and workload identities. Provide subtest registration for the five quickstart scenarios.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Register the default-off v1.39 alpha gate in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` and wire its versioned defaults into the Kubernetes gate registry.
- [X] T003 [P] Define and register external and internal objects and lists in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, `pkg/apis/admissionregistration/types.go` and their register.go files. Model data-model.md fields NamespacedValidatingWebhookConfiguration.TypeMeta, NamespacedValidatingWebhookConfiguration.ObjectMeta, NamespacedValidatingWebhookConfiguration.webhooks, NamespacedValidatingWebhookConfiguration.status, NamespacedMutatingWebhookConfiguration.TypeMeta, NamespacedMutatingWebhookConfiguration.ObjectMeta, NamespacedMutatingWebhookConfiguration.webhooks and NamespacedMutatingWebhookConfiguration.status. Add generator markers, protobuf tags and separate entry schemas.
- [X] T004 Implement conversions, defaults and field validation in `pkg/apis/admissionregistration/v1alpha1/defaults.go` and `pkg/apis/admissionregistration/validation/validation.go` per data-model.md Entry.name, Entry.clientConfig, Entry.rules, Entry.objectSelector, Entry.matchConditions, Entry.failurePolicy, Entry.timeoutSeconds, Entry.sideEffects, Entry.admissionReviewVersions, Entry.scope, Entry.reinvocationPolicy, Delivery.URL, Delivery.service, Delivery.service.namespace, Delivery.service.name, Delivery.service.path, Delivery.service.port, Delivery.caBundle, Delivery.authSecretRef, Delivery.authSecretRef.namespace, Delivery.authSecretRef.name and Delivery.authSecretRef.key. Enforce entry count and reject forbidden fields before pruning across supported create/update/patch decoding paths, including permissive field validation.
- [X] T005 Run `make update` from `Makefile` to generate scheme helpers, deepcopy, conversions, protobuf, OpenAPI, apply configurations, typed/fake clients, listers and informers. Exercise JSON/protobuf round trips, defaults, invalid bounds and forbidden field presence in `pkg/apis/admissionregistration/v1alpha1/defaults_test.go` and the integration fixture.
- [X] T006 Implement atomic capacity accounting in `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go` and its registry adapter per data-model.md Namespace capacity.Shared namespace counter and Namespace capacity.configured maximum. Compare counter and object revisions in one transaction on creation and physical removal, including finalizers, retries and recreation. Support dry-run, normal conflicts, reduced limits and fenced reconstruction of missing counts. Reject split transaction domains at startup.
- [X] T007 Implement namespace-scoped main/status stores and strategies for both kinds through `pkg/registry/admissionregistration/rest/storage_apiserver.go` and `pkg/controlplane/instance.go`. Preserve status on main writes and metadata/spec on status writes, expose short names, list/watch across namespaces, discovery and table columns. Gate serving and preserve stored data on disable. Return contract Invalid/Forbidden/Conflict errors.
- [X] T008 [P] Aggregate admin writes and view reads for both kinds in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, and grant status writes to the reconciliation identity. Test effective namespace-bound permissions, including denial of patch for edit-only and view-only identities, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy_test.go`.
- [X] T009 [P] Define and validate versioned operator grant configuration and load one immutable snapshot for both plugins in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/config/namespaced.go`. Implement data-model.md Membership and grant.Owner UID, Membership and grant.target identity, Membership and grant.trusted assignment, Membership and grant.team label, Membership and grant.allowed review resources, Membership and grant.permitted fields, Membership and grant.audience and Membership and grant.optional credential grant per contracts/platform.md. Validate whole-object and wildcard grants at configuration write and expose the same checks for dispatch.
- [X] T010 Build revision-fenced owner/team and configuration indexes in `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced.go`. Establish shared etcd revision, watch progress and amortized authoritative read barriers including negative matches. Authorize proposed membership and dedicated membership writers, consume creation intent and bind persisted UID. Fence uncertain writes independently of failurePolicy and drain former-team deliveries before transfer. Apply owner/target exclusions first. Require fresh snapshots and reconciled counts after re-enable.
- [X] T011 Wire validated team-label, excluded-namespaces and max-per-namespace flags with contract defaults through `cmd/kube-apiserver/app/options/options.go` and `pkg/kubeapiserver/options/admission.go`. Inject shared policy, indexes and capacity settings. Reject inconsistent replica-local settings and conflicting explicit API/plugin disables under the gate.
- [X] T012 Exercise the gated REST contract in `test/integration/apiserver/admissionwebhook/namespaced_storage_test.go`: discovery, both kinds and aliases, CRUD/watch, status isolation, invalid inputs and two-replica mixed-kind races at capacity. Check dry-run, failed writes, final removal, retries, recreation, missing-counter recovery and gate toggles against shared etcd.

## Phase 3 — US1 Enforce a team rule once (P1, MVP)

**Goal and independent test.** One validator covers 40 payments namespaces. Update it once, add a member, transfer a member with a stalled replica, then delete the rule. Verify decisions and endpoint receipts for members and nonmembers.

- [X] T013 [P] [US1] Add the payments scenario in `test/integration/apiserver/admissionwebhook/namespaced_validation_test.go`. Cover Pods and Deployments, local and team entries, new member's first write, transfer, empty labels, exclusions, rule removal and equivalent decisions for CI, controllers and privileged callers.
- [X] T014 [P] [US1] Add a dedicated outbound client in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/util/namespaced_client.go`. Authorize exact Service or URL, path, CA and actual dial address before POST, use operator-approved egress and verified TLS, isolate transports and omit ambient credentials. Until delegated authentication and redirects are implemented, fail those deliveries without forwarding.
- [X] T015 [US1] Adapt the matcher in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go` to select entries using the fenced scope and grants. Match authorized proposed Namespace CREATE/UPDATE on the main resource only among cluster-scoped requests. Apply existing rules, selectors and CEL to every caller. Recheck full review disclosure including oldObject, Secret data and destination immediately before sending.
- [X] T016 [US1] Implement and register gated team validation through `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/validating/dispatcher.go` and `pkg/kubeapiserver/options/plugins.go`. Build standard v1 reviews preserving request attributes and dryRun. Validate responses, always reject explicit denial, honor failurePolicy for call failures, and return source-qualified approved reasons. Preserve platform checks and allow authorized team configuration maintenance through team admission.
- [X] T017 [US1] Add kind-checked manifest creation via both aliases to `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` and cover alias/manifest mismatches and ordinary create -f in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_test.go`.

## Phase 4 — US2 Apply defaults within platform policy (P1)

**Goal and independent test.** Submit a Pod through platform and team mutation and update a Namespace as GitOps. Verify the team sees platform defaults, the platform can reject the final sidecar, and only delegated business labels persist.

- [X] T018 [P] [US2] Exercise the final-object scenario including both directions of IfNeeded, equal configuration names, validating policies, Pod Security and protected Namespace fields in `test/integration/apiserver/admissionwebhook/namespaced_mutation_test.go`.
- [X] T019 [P] [US2] Implement decoded pre/post mutation authorization in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/namespaced_patch.go`. Reject changes outside delegated fields on every pass regardless of requester authority, including reserved labels, ownership and finalizers.
- [X] T020 [US2] Integrate scoped mutator and gated registration in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go` and `pkg/kubeapiserver/options/plugins.go`. Run after cluster mutations and MutatingAdmissionPolicy initially, order by config name, namespace and entry position. Isolate plugin reinvocation state by hook UID, re-evaluate membership/grants and current object each round, suppress team patch audit annotations and pass final objects to all validators.

## Phase 5 — US4 Diagnose and recover during an outage (P1)

**Goal and independent test.** Time out a team endpoint, identify its source, pause it as admin for 15 minutes, then advance the clock. Verify viewer denial, continued platform enforcement and automatic resumption.

- [X] T021 [P] [US4] Add outage and evidence scenarios to `test/integration/apiserver/admissionwebhook/namespaced_outage_test.go`, including gate off/on, same-name kinds, early denial, reinvocation, concurrent completions and absence of unsafe text, token and team patches.
- [X] T022 [P] [US4] Validate and evaluate data-model.md Pause.ObjectMeta.annotations in `pkg/apis/admissionregistration/validation/validation.go` and `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced.go`. Use server clock on create/change and every dispatch, preserve repair, status, pause and delete access under failing team hooks, retain RBAC and platform checks.
- [X] T023 [P] [US4] Implement and register pause in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go` and `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`. Test duration bounds, qualified and ambiguous names, namespace selection, authorization and resourceVersion-preconditioned patch conflicts in the sibling pause_test.go.
- [X] T024 [US4] Share source-qualified sanitized diagnostic formatting across dispatchers, status and events in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/errors/namespaced.go`. Implement all API contract error classes, approved denial messages, HTTP status, UTF-8-safe 1 KiB limit and safe fallback. Exclude raw bodies and credentials from audit, logs and traces.
- [X] T025 [US4] Reconcile data-model.md Status.coveredNamespaces, Status.lastCallTime and Status.lastError asynchronously in `staging/src/k8s.io/apiserver/pkg/admission/configuration/namespaced_status.go`. Union entry coverage even while paused, coalesce latest completion across replicas, retry UID/RV conflicts and clear errors on success. Emit repeated failure/timeout events on the correct object and stop reconciliation with gate off.
- [X] T026 [US4] Expose the three metrics with exact names, types and labels from contracts/api.md in `staging/src/k8s.io/apiserver/pkg/admission/metrics/namespaced.go`. Aggregate pause across same-name kinds, refresh at expiry without traffic, retire stale series and bound reason labels.
- [X] T027 [US4] Collect data-model.md Invocation.kind, Invocation.UID, Invocation.namespace, Invocation.name, Invocation.webhook, Invocation.round, Invocation.ordinal, Invocation.allowed and Invocation.mutated in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/request/namespaced_audit.go`. Wire both dispatchers and audit finalization in `staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go` to emit ordered per-key JSON lists on the original event even on denial, preserving colliding identities and all attempts.
- [X] T028 [US4] Add both resource describers in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and verify scope, pause, status and recent events in the sibling describe_test.go.

## Phase 6 — US3 Use a hosted policy service (P2)

**Goal and independent test.** Delegate one vendor key for primary and regional endpoints, rotate it and exercise allowed and unapproved redirects. Inspect destination receipts and resulting admission decisions.

- [X] T029 [P] [US3] Add the hosted HTTPS scenario in `test/integration/apiserver/admissionwebhook/namespaced_hosted_test.go`, with local/shared keys, rotation, relative and forbidden redirects, hop overflow, TLS errors, malformed v1 reviews, Fail/Ignore and explicit denial. Verify unauthorized destinations receive zero requests and no credential.
- [X] T030 [P] [US3] Implement a scoped Secret-key reader in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/util/namespaced_credentials.go` using owner, exact Secret identity/key and authorized destination binding. Enforce rotation within five minutes, isolate cache entries, and fail safely when lookup or authorization fails.
- [X] T031 [US3] Extend `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/util/namespaced_client.go` for bearer auth and explicit redirect POSTs under one deadline. Follow contracts/platform.md for permitted codes, relative locations, hop bound and canonicalization. Independently authorize actual dial target, trust roots, review and credential at every hop before forwarding bytes.

## Phase 7 — Polish and cross-cutting acceptance

- [X] T032 Implement and run BenchmarkNamespacedAdmissionWebhookNoMatch in `test/integration/apiserver/admissionwebhook/namespaced_bench_test.go` using the quickstart matched-workload methodology. Report both p99 distributions, verify zero calls and gate-on overhead below 1 ms, and profile revision-fence cost if missed.
- [X] T033 Execute all unit, integration, command and discovery/recovery smoke checks in `specs/001-namespaced-admission-webhooks/quickstart.md`, including existing cluster webhook regression coverage. Check named scenario results, run make update and inspect generated diffs.
- [X] T034 Record release evidence against SC-001–005 in `specs/001-namespaced-admission-webhooks/quickstart.md`: capture the 40-member result and developer diagnosis, compare partner policy counts and submission times to baseline over two quarters, and track team recovery durations separately from platform outages. Identify outstanding partner observations explicitly.

## Dependencies and parallel execution

Setup → foundation → US1. US1 supplies the shared matcher, maintenance exemptions and transport to US2, US4 and US3. US4's full reinvocation/audit acceptance depends on US2. US3 can proceed after US1, independently of US2 and US4. All stories precede final acceptance.

| Work group | Parallel example |
|---|---|
| Foundation | T002 and T003 can start together. T008 and T009 touch independent policy components. |
| US1 | T013 and T014 use separate integration and transport files. |
| US2 | T018 and T019 use separate chain-test and patch-authorization files. |
| US4 | T021, T022 and T023 cover separate fixture, server and CLI files. |
| US3 | T029 and T030 cover the hosted fixture and credential reader. |

## Implementation strategy

Deliver phases 1–3 as the validator MVP and validate payments isolation before expanding dispatch. Add mutation and outage recovery as P1 increments, then complete hosted credential delivery. Keep the gate off by default throughout. Use each story's independent test as its checkpoint and the final phase for full alpha acceptance.

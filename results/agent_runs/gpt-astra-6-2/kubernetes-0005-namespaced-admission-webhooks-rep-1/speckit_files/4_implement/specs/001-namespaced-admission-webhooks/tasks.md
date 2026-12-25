---
description: "Implementation tasks for Namespaced Admission Webhooks"
---

# Tasks: Namespaced Admission Webhooks

Use [the plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [contracts](contracts/admission.md) and [acceptance guide](quickstart.md). Paths are relative to the repository root. Tasks marked [P] can run together in the groups described below. New Go files require the repository boilerplate.

## Phase 1 — Setup

Establish the alpha gate and a reproducible integration fixture.

- [X] T001 [P] Register NamespacedAdmissionWebhooks as alpha, default off at 1.39 in `pkg/features/kube_features.go`.
- [X] T002 [P] Extend the real-etcd harness with shared storage, two API servers, test principals, TLS review recorders and an injectable clock in `test/integration/apiserver/admissionwebhook/namespaced_fixture_test.go`.

## Phase 2 — Foundation

Complete the shared API, capacity and delegation contracts before dispatching either kind.

- [X] T003 Define and register both external kinds and lists with generator annotations. Follow data-model.md for Configuration.TypeMeta, Configuration.ObjectMeta, Configuration.webhooks, Configuration.status, Entry.name, Entry.rules, Entry.objectSelector, Entry.matchConditions, Entry.matchPolicy, Entry.failurePolicy, Entry.timeoutSeconds, Entry.sideEffects, Entry.admissionReviewVersions, Entry.clientConfig, Entry.scope, Entry.reinvocationPolicy and Entry.namespaceSelector in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go`.
- [X] T004 Define the nested fields per data-model.md (Client configuration.url, Client configuration.service, Client configuration.service.namespace, Client configuration.service.name, Client configuration.service.path, Client configuration.service.port, Client configuration.caBundle, Client configuration.authSecretRef, Client configuration.authSecretRef.namespace, Client configuration.authSecretRef.name, Client configuration.authSecretRef.key, Status.coveredNamespaces, Status.lastCallTime and Status.lastError). Mirror and register the external shape internally in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, `pkg/apis/admissionregistration/types.go`, `pkg/apis/admissionregistration/register.go`.
- [X] T005 Implement conversion, defaults, field validation and round-trip cases for both kinds. Reject namespaceSelector even when normal decoding would prune it, including patch and apply. Test bounds, exclusivity and mutator-only fields in `pkg/apis/admissionregistration/v1alpha1/defaults.go`, `pkg/apis/admissionregistration/validation/validation.go`, `pkg/apis/admissionregistration/validation/validation_test.go`.
- [X] T006 Register and validate the versioned NamespacedWebhookPolicy AdmissionConfiguration and immutable shared snapshot per contracts/admission.md and data-model.md (Operator policy.provisioner grants, Operator policy.dispatch grants). Reject inconsistent settings at startup and default to no grant in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1/types.go`, `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/policy.go`.
- [X] T007 Run make update from the root to generate API machinery, schemas, protobufs, clients, apply configurations, informers, listers and feature inventory. Verify scheme registration and round trips in `Makefile`, `pkg/apis/admissionregistration/install/install.go`.
- [X] T008 Implement opt-in capacity transactions per data-model.md (Capacity.count, Capacity.counter revision), preserving encryption, preconditions, watch revisions and retry semantics. Handle finalizer/collection deletion, dry run and fenced repair of missing or inconsistent counters in `staging/src/k8s.io/apiserver/pkg/storage/interfaces.go`, `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go`.
- [X] T009 Implement namespaced main/status strategies for both kinds with separate field ownership per data-model.md (Configuration.status, Configuration.webhooks, Configuration.ObjectMeta). Bind both stores to one capacity backend, reject split backends and return Forbidden at the shared limit while permitting edits in `pkg/registry/admissionregistration/namespacedwebhookconfiguration/strategy.go`, `pkg/registry/admissionregistration/rest/storage_apiserver.go`.
- [X] T010 Mount the two namespaced resources, short names and status routes with standard CRUD, list/watch and pagination. Set gate-aware defaults individually, honor explicit overrides and retain storage across gate cycles in `pkg/registry/admissionregistration/rest/storage_apiserver.go`, `pkg/controlplane/apiserver/apis.go`.
- [X] T011 Wire and validate the three operator flags with contract defaults and propagate shared settings and operator policy to admission and storage in `cmd/kube-apiserver/app/options/options.go`, `pkg/kubeapiserver/options/admission.go`.
- [X] T012 Aggregate the specified main-resource verbs to admin and reads including status to view. Give the observation writer separate status permissions in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [X] T013 Verify discovery, namespace-scoped RBAC, status ownership, CRUD/patch/apply, mixed-kind last-slot races across replicas, final deletion, reduced limits and gate disable/re-enable against the same etcd in `test/integration/apiserver/admissionwebhook/namespaced_api_test.go`.

## Phase 3 — US1 · Enforce team rules (P1, MVP)

**Independent test.** Register Team and default validators, provision a second payments namespace and check receiver IDs and persistence for matching and unrelated workloads.

- [X] T014 [P] [US1] Write the coverage contract cases for first request, exclusions, empty labels, transfer, UID replacement, stale caches and privileged callers in `test/integration/apiserver/admissionwebhook/namespaced_coverage_test.go`.
- [X] T015 [P] [US1] Write review-contract cases for full authorized Secret data, absence of unauthorized sends, equivalent versions, dry-run, options, oldObject and userInfo in `test/integration/apiserver/admissionwebhook/namespaced_review_test.go`.
- [X] T016 [US1] Guard proposed and final Namespace membership on every write, including excluded namespaces, using trusted transition entitlements. Suppress team review on ownership transfer in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/membership.go`.
- [X] T017 [US1] Index both kinds by origin, scope and rule. Check consistent revisions or current reads, eligible origin and target UID, exclusions and deadline before dispatch. Fail closed on unsynchronized sources and fast-path unrelated entries in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/source.go`.
- [X] T018 [US1] Implement deterministic matching by config, origin and entry, including object selectors, equivalent versions and CEL. Limit cluster scope to Namespace CREATE/UPDATE and check grants for all disclosed data independently of requester identity in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/matching.go`.
- [X] T019 [US1] Send v1 reviews through an isolated HTTPS transport for approved Service and URL destinations. Bind grant checks to actual dial address, route, path, identity and trust roots. Disable automatic redirects and ambient authentication. Fail closed on unsupported credential or redirect cases pending US3 in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/client.go`.
- [X] T020 [US1] Register gated ordered team validation after platform validation. Validate response UID/version/decision, distinguish denial from call failure, enforce failurePolicy and dry-run rules, and propagate only safe outcomes in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/validating.go`, `pkg/kubeapiserver/options/plugins.go`.
- [X] T021 [US1] Register imperative nvwc and nmwc create aliases with namespace and repeatable --webhook-file input, exercising both aliases and manifest compatibility in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`, `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhook_test.go`.

## Phase 4 — US2 · Apply team defaults and ownership metadata (P1)

**Independent test.** Observe platform defaults at the team mutator and final workload at validators. A delegated Namespace label persists alone. Adding a protected edit to the same patch rejects the entire change.

- [X] T022 [P] [US2] Write ordering, sidecar/defaults, final validation, Pod Security, platform denial and cross-plugin IfNeeded cases in `test/integration/apiserver/admissionwebhook/namespaced_mutation_test.go`.
- [X] T023 [P] [US2] Write atomic patch cases for delegated labels, forbidden fields, list changes and removals under a privileged requester in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/patch_test.go`.
- [X] T024 [US2] Capture effective platform changes as protected postconditions. Retain request-local state per data-model.md (Admission invocation.round, Admission invocation.ordinal, Admission invocation.original identity, Admission invocation.deadline) in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/invocation.go`, `staging/src/k8s.io/apiserver/pkg/admission/chain.go`.
- [X] T025 [US2] Apply JSONPatch to a copy, enforce delegated paths and exact business labels plus platform postconditions, then publish atomically. Reject forbidden mutations under either failure policy in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/patch.go`.
- [X] T026 [US2] Register gated team mutation after platform webhooks and MutatingAdmissionPolicy. Preserve separate kind/UID/entry contexts, propagate changes across both plugin sets during reinvocation, and recheck final postconditions before validation in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating.go`, `pkg/kubeapiserver/options/plugins.go`, `staging/src/k8s.io/apiserver/pkg/admission/reinvocation.go`.

## Phase 5 — US4 · Diagnose rejection and recover (P1)

**Independent test.** Trace a denial to its owner, cause a timeout, pause for 15 minutes and retry across replicas. Other policies still run and expiry restores enforcement.

- [X] T027 [P] [US4] Write outage, pause authorization, expiry, removal, mixed-edit and platform-failure cases with a fake clock and two API servers in `test/integration/apiserver/admissionwebhook/namespaced_recovery_test.go`.
- [X] T028 [P] [US4] Write observation contract cases for reader-specific redaction, per-round audit including early rejection, metrics and repeated-failure events in `test/integration/apiserver/admissionwebhook/namespaced_observation_test.go`.
- [X] T029 [US4] Validate the RFC3339 pause annotation and 30-minute horizon on changes. Skip only authorized recovery-only edits, deletes and dedicated internal status writes across team origins. Observe acknowledged pauses immediately across replicas; resume at expiry or removal in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/recovery.go`, `pkg/apis/admissionregistration/validation/validation.go`.
- [X] T030 [US4] Classify TLS, dial, timeout, HTTP and malformed replies, prefix with namespace/config/webhook, whitelist audience-safe denial messages and limit printable response excerpts to the first 1024 bytes. Filter upstream warnings and annotations in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/diagnostics.go`.
- [X] T031 [US4] Reconcile distinct coverage including paused entries and coalesce latest completed call observations using UID, completion time and resource version. Clear errors on success and rate-limit WebhookTimeout and WebhookCallFailed events on the owning object in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/status.go`.
- [X] T032 [US4] Record all three contract metric families with exact labels, expiry and deletion cleanup. Buffer ordered per-invocation audit outcomes under the original requester, flush on all returns and omit team patch annotations in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/metrics.go`, `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/audit.go`.
- [X] T033 [US4] Implement and register kubectl admission pause with qualified or unique bare name, caller authorization, validity checks, ambiguity diagnostics and a version-preconditioned patch. Test command behavior in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go`, `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go`, `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`.
- [X] T034 [US4] Add describers for both kinds showing coverage, pause, last call and safe error, with output tests in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`, `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go`.

## Phase 6 — US3 · Use a hosted policy service (P2)

**Independent test.** Authenticate a review after an approved regional redirect, rotate the token and verify replacement within five minutes. An unapproved receiver gets zero requests.

- [X] T035 [P] [US3] Write redirect contract tests for HTTPS POST replay, per-hop data and credential authorization, original timeout, fourth hop, TLS roots and actual dial binding in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/redirect_test.go`.
- [X] T036 [P] [US3] Write hosted-service integration cases for own/shared tokens, cross-namespace Services, rotation, deletion, unavailable credentials and denial versus call failure under both policies in `test/integration/apiserver/admissionwebhook/namespaced_hosted_test.go`.
- [X] T037 [US3] Resolve Secret keys server-side under explicit owner/destination grants. Bound freshness including deletion and read failures, and prevent stale fallback or credential disclosure in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credentials.go`.
- [X] T038 [US3] Extend isolated transport to authorize each redirect and Secret binding before attaching a bearer token. Enforce the three-hop bound and one deadline from credential lookup through response processing, including approved shared-credential trust roots in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/client.go`.

## Phase 7 — Polish and cross-cutting validation

Validate the complete feature with both plugins active.

- [X] T039 Run the acceptance suite and CLI smoke scenarios for all four stories, including gate cycling with active hooks and credential redaction across every output. Run make update and check generator idempotence in `specs/001-namespaced-admission-webhooks/quickstart.md`.
- [X] T040 Measure the no-applicable-entry p99 delta against gate-off under matched load with many unrelated teams. Check the strict sub-millisecond bound and record sample sizes. Use the guide to distinguish rollout-only adoption and lead-time measurements from integration results in `specs/001-namespaced-admission-webhooks/quickstart.md`.

## Dependencies and execution order

Setup → foundation → US1. US2, US4 and US3 each build on the US1 dispatch path. Complete the P1 increments before the P2 hosted-service increment. Integrate shared dispatcher changes sequentially. Run polish after all four checkpoints.

The T040 measurement is complete. The strict latency acceptance criterion failed on the test host. See the measured results in quickstart.md.

## Parallel examples

- US1: T014 and T015 exercise membership and review disclosure in separate fixtures using the shared harness.
- US2: T022 and T023 cover chain ordering and patch authorization independently.
- US4: T027 and T028 cover recovery and observations independently.
- US3: T035 and T036 cover redirect transport and hosted-service behavior independently.

## Implementation strategy

Deliver setup, foundation and US1 as the validator MVP with an operator-approved endpoint. For each subsequent story, write the listed acceptance cases first, confirm the missing behavior, implement the increment and rerun its independent test. Validate the complete alpha against the quickstart before rollout.

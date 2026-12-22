---
description: "Implementation tasks for Namespaced Admission Webhooks"
---

# Tasks for Namespaced Admission Webhooks

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/feature.md), and [quickstart](quickstart.md).

**Format** — Each checkbox has a sequential ID. `[P]` marks work that can run alongside the named peer tasks. `[US1]` through `[US4]` map to the specification. Tests cover the specification's independent exercises and acceptance criteria. New Go files require repository boilerplate. Use `make update` for generated output.

## Phase 1 — Setup

- [ ] T001 Establish the gate-enabled etcd-backed test fixture with local TLS reviewers, sanitized invocation recording, platform and team identities, and an injectable clock in `test/integration/apiserver/admissionwebhook/namespaced_test.go`, using `specs/001-namespaced-admission-webhooks/quickstart.md`.

## Phase 2 — Foundation

- [ ] T002 [P] Write API and storage contract tests for CRUD/status, validation even with Warn/Ignore, defaults and the shared limit across concurrent servers, including dry-run, terminating objects, final deletion and namespace cleanup, in `pkg/apis/admissionregistration/validation/namespaced_test.go` and `pkg/registry/admissionregistration/namespacedwebhookconfiguration/storage/storage_test.go`.
- [ ] T003 [P] Register the default-off alpha gate and operator flag defaults in `pkg/features/kube_features.go` and `pkg/controlplane/apiserver/options/options.go`. Validate the team key, exclusion list and limit in `pkg/controlplane/apiserver/options/validation.go`.
- [ ] T004 Define internal and v1alpha1 types, scheme registration, defaults and explicit conversion for both kinds in `pkg/apis/admissionregistration/types.go`, `pkg/apis/admissionregistration/register.go`, `pkg/apis/admissionregistration/v1alpha1/defaults.go`, `pkg/apis/admissionregistration/v1alpha1/conversion.go`, `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` and `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go`. Use the data-model.md definitions for `Configuration.metadata.namespace`, `Configuration.metadata.name`, `Configuration.metadata.uid`, `Configuration.metadata.generation`, `Configuration.webhooks`, `Configuration.status.coveredNamespaces`, `Configuration.status.lastCallTime` and `Configuration.status.lastError`.
- [ ] T005 Validate registration in `pkg/apis/admissionregistration/validation/namespaced.go` with existing rule, selector and CEL validators. Reject namespaceSelector via the versioned decode sentinel in `staging/src/k8s.io/api/admissionregistration/v1alpha1/namespaced_decode.go` and exclude it from persistence and schema. Use data-model.md for `WebhookEntry.name`, `WebhookEntry.rules`, `WebhookEntry.objectSelector`, `WebhookEntry.matchConditions`, `WebhookEntry.failurePolicy`, `WebhookEntry.timeoutSeconds`, `WebhookEntry.sideEffects`, `WebhookEntry.admissionReviewVersions`, `WebhookEntry.reinvocationPolicy`, `WebhookEntry.scope`, `WebhookEntry.clientConfig`, `WebhookEntry.clientConfig.url`, `WebhookEntry.clientConfig.service`, `WebhookEntry.clientConfig.service.namespace`, `WebhookEntry.clientConfig.service.name`, `WebhookEntry.clientConfig.service.path`, `WebhookEntry.clientConfig.service.port`, `WebhookEntry.clientConfig.caBundle`, `WebhookEntry.clientConfig.authSecretRef`, `WebhookEntry.clientConfig.authSecretRef.namespace`, `WebhookEntry.clientConfig.authSecretRef.name`, `WebhookEntry.clientConfig.authSecretRef.key` and `Configuration.webhooks`, applying the alpha interface defaults and bounds from `specs/001-namespaced-admission-webhooks/contracts/feature.md`.
- [ ] T006 Implement the shared limit transaction with existing codec, transformer and watch behavior in `staging/src/k8s.io/apiserver/pkg/storage/etcd3/namespaced_webhook_count.go`. Apply data-model.md `CountState.namespace` and `CountState.count` to atomic physical creation/deletion, dry-run checks, compare-and-retry and cap reductions.
- [ ] T007 Implement namespaced strategies and storage, including exclusions, finalizer and collection cleanup, status isolation, UID/generation fencing and short names, in `pkg/registry/admissionregistration/namespacedwebhookconfiguration/strategy.go` and `pkg/registry/admissionregistration/namespacedwebhookconfiguration/storage/storage.go`. Apply data-model.md `Configuration.metadata.uid`, `Configuration.metadata.generation`, `Configuration.status`, `Provenance.author`, `Provenance.webhookEntry`, `Provenance.destination` and `Provenance.credentialReference` to private persistence and unchanged-entry provenance retention.
- [ ] T008 Wire API serving and admission options in `pkg/registry/admissionregistration/rest/storage_apiserver.go`, `pkg/controlplane/apiserver/config.go` and `pkg/kubeapiserver/options/plugins.go`. Apply the gate and per-resource runtime overrides to discovery, serving, watches and dispatch while preserving stored objects and counters. Generate clients, informers, apply configs, API schemas and machinery with `make update` from `Makefile`.
- [ ] T009 [P] Add aggregate namespace admin and view rules, scoped status reads and separately authorized status writes in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [ ] T010 Add versioned platform configuration and validated atomic grant-file reload in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/config/apis/webhookadmission/v1/types.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/config/namespaced_grants.go`, including fail-closed handling and reserved label configuration. Use data-model.md for `Grant.team`, `Grant.namespace`, `Grant.destination`, `Grant.secretNamespace`, `Grant.secretName` and `Grant.secretKey`. Run `make update` after configuration schema changes.
- [ ] T011 Implement isolated TLS transport in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/request/namespaced_transport.go`. Normalize canonical URL and Service identities, authorize the destination before every send, verify destination-specific TLS identity, use configured CA/system roots, and enforce the contract's HTTPS 307/308, three-hop and original-deadline rules. Provide a per-hop credential callback and fail closed for credential references until US3 supplies it. Apply data-model.md `CallState.secretValue` and `CallState.requestPayload` to invocation-local data.
- [ ] T012 Add shared v1 review invocation, response UID/version checks, failure policy handling, safe bounded diagnostic classification and patch-free ordinal audit reporting in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_call.go`. Use data-model.md for `CallState.configurationUID`, `CallState.generation`, `CallState.webhookIdentity`, `CallState.stage`, `CallState.invocationIndex`, `CallState.outcome`, `CallState.appliedMutation`, `CallState.completedAt` and `CallState.failureCategory`.

## Phase 3 — US1 Enforce team policy (P1)

**Goal** — A validating configuration covers its eligible namespace or team.

**Independent test** — Register a rejecting validator. Submit matching Pods and Deployments as users and controllers to two team namespaces, an unrelated namespace and an excluded namespace. Check authorized Namespace creation and transfer, unauthorized assignment and the absence of calls for Namespace DELETE and subresources.

- [ ] T013 [P] [US1] Add lifecycle and team coverage integration cases, including privileged requesters, RBAC/aliases, gate-off restart and re-enable, in `test/integration/apiserver/admissionwebhook/namespaced_validation_test.go`.
- [ ] T014 [P] [US1] Add candidate selection and membership-authorization tests for stale indexes, empty labels, transfer, removal, checks after platform mutation and dry-run matching in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source_test.go`.
- [ ] T015 [US1] Implement indexed candidate selection and deterministic configuration-name/namespace ordering in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go`. Resolve live positive membership and authorize effective Namespace CREATE/UPDATE through the original requester's `assign` on `namespaces/team-membership`. Apply data-model.md `Membership.namespace`, `Membership.label`, `Membership.value` and `WebhookEntry.scope`, with exclusions for both configuration hosts and targets.
- [ ] T016 [US1] Integrate the validating source and shared calls in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/webhook.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/validating/dispatcher.go`. Preserve platform and static sources, equivalent-resource matching, selectors, CEL and side-effect checks, and recheck membership after platform mutation.

## Phase 4 — US2 Apply team defaults (P1)

**Goal** — Team mutations follow initial platform mutation and preserve Namespace identity and platform enforcement.

**Independent test** — Submit a Pod to platform and team mutators and verify call order, IfNeeded reinvocation and final-object validation. Submit permitted and protected Namespace patches and check that a protected patch applies no operations.

- [ ] T017 [P] [US2] Test initial order, tie breaks, declaration order, cross-group reinvocation, final-object validation and platform denial in `test/integration/apiserver/admissionwebhook/namespaced_mutation_test.go`.
- [ ] T018 [P] [US2] Test protected Namespace patch paths and tentative outcomes, including ancestor and move/copy paths and Fail/Ignore, in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/namespaced_patch_test.go`.
- [ ] T019 [US2] Implement whole-patch protection in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/namespaced_patch.go` for immutable Namespace identity, the team label, Pod Security labels and operator-reserved keys/prefixes. Apply data-model.md `Membership.label` and `Membership.value` to the patch checks.
- [ ] T020 [US2] Add the ordered namespaced mutators to shared dispatch and reinvocation in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/dispatcher.go`. Re-evaluate eligibility and authorization on reinvocation, record applied mutation outcomes, and pass the final object to existing validating admission.

## Phase 5 — US3 Use a hosted policy engine (P2)

**Goal** — An approved HTTPS reviewer can use an author-readable or platform-granted credential.

**Independent test** — Authenticate to approved receivers directly and through approved redirects. Check live revocation and rotation, and verify unauthorized receivers get zero payloads and zero bearer headers.

- [ ] T021 [P] [US3] Test destination and credential authorization contracts, direct Secret authority, shared grants, revocation, rotation, TLS, redirect limits and failure policy in `test/integration/apiserver/admissionwebhook/namespaced_credentials_test.go`.
- [ ] T022 [P] [US3] Test credential reference defaults and persisted author behavior across metadata edits, changed tuples and object recreation in `pkg/registry/admissionregistration/namespacedwebhookconfiguration/credentials_test.go`.
- [ ] T023 [US3] Implement per-hop live credential authorization and Secret reads in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/request/namespaced_credentials.go`. Use data-model.md `Provenance.author`, `Provenance.destination`, `Provenance.credentialReference`, `Grant.destination` and `CallState.secretValue`. Bind the bearer header to the authorized receiver and construct a fresh header at each hop.
- [ ] T024 [US3] Wire the per-hop credential callback into `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/request/namespaced_transport.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_call.go`. Verify failures use entry policy and authorized rotation is visible within five minutes.

## Phase 6 — US4 Diagnose and recover from an outage (P2)

**Goal** — Authorized operators can identify and temporarily pause a failing configuration across its coverage.

**Independent test** — Induce a timeout and rejection. Check qualified and bounded output, status, audit, metrics and events. Pause for 15 minutes, verify independent enforcement continues, then verify calls on expiry and clear.

- [ ] T025 [P] [US4] Add timeout, pause, expiry, RBAC, recovery-write and observation contract tests in `test/integration/apiserver/admissionwebhook/namespaced_recovery_test.go`, including stale observations and secret/payload redaction.
- [ ] T026 [P] [US4] Add kubectl command tests for manifest creation, resource-specific aliases and dry-run in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhook_test.go`, pause namespace/name ambiguity and narrow patches in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go`, and typed status output in `staging/src/k8s.io/kubectl/pkg/describe/namespacedwebhook_test.go`.
- [ ] T027 [US4] Validate pause updates against server time in `pkg/registry/admissionregistration/namespacedwebhookconfiguration/strategy.go` and suppress namespaced calls for paused configurations and for recovery writes in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_source.go`. Apply data-model.md `Configuration.metadata.annotations["admission.k8s.io/paused-until"]` to validation, clearing, expiry and preserving existing provenance.
- [ ] T028 [US4] Implement coalesced status/event projection in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_status.go`. Use data-model.md `Configuration.status.coveredNamespaces`, `Configuration.status.lastCallTime`, `Configuration.status.lastError`, `CallState.configurationUID` and `CallState.generation` for distinct coverage during pauses, error clearing and stale observation fencing. Emit WebhookCallFailed or WebhookTimeout on repeated failures.
- [ ] T029 [US4] Add contract metrics with configuration-namespace labels in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/metrics/namespaced.go`. Wire outcomes and pause lifecycle through `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/namespaced_status.go`, including expiration without traffic and removal of stale series.
- [ ] T030 [P] [US4] Implement typed describe output in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and `staging/src/k8s.io/kubectl/pkg/describe/namespacedwebhook.go` with count, last call and last safe error.
- [ ] T031 [P] [US4] Implement manifest-backed resource-specific create commands in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_namespacedwebhook.go` and `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go` with aliases and standard namespace/dry-run handling.
- [ ] T032 [US4] Add `kubectl admission pause` in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go` and register the command in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`. Resolve a unique bare name or explicit kind/name and patch only the pause annotation while preserving concurrent changes.

## Phase 7 — Polish and cross-cutting validation

- [ ] T033 Run the API, storage, dispatch, integration and kubectl exercises in `specs/001-namespaced-admission-webhooks/quickstart.md` and verify generated output with repository targets in `Makefile`.
- [ ] T034 Measure added p99 for the identical warm workload with no candidates and gate on/off using `test/integration/apiserver/admissionwebhook/namespaced_latency_test.go` and `specs/001-namespaced-admission-webhooks/quickstart.md`. Verify SC-004 and record methods and measurements in `specs/001-namespaced-admission-webhooks/quickstart.md`.
- [ ] T035 Document how to collect adoption, coverage and recovery rollout measurements for SC-001–SC-003 in `specs/001-namespaced-admission-webhooks/quickstart.md`, distinguishing platform outages in the recovery measurements.

## Dependencies and execution order

- Setup → Foundation → US1 → US2. US2 reuses US1's membership and source. US3 uses Foundation's transport and provenance. Run its end-to-end verification with US1's validator. US4 uses US1's validating route for its recovery exercise and US2's mutating route for full two-phase verification. US4 can use credential-free reviewers.
- Foundation sequence is T004 → T005/T006 → T007 → T008, with T003 required by T008. T010 → T011 → T012; complete registration and generation before end-to-end verification. T002 and T003 can start together. T009 can run alongside T010 once resource names and serving are defined.
- US1 example — Run T013 and T014 together, then T015 → T016.
- US2 example — Run T017 and T018 together, then T019 → T020.
- US3 example — Run T021 and T022 together, then T023 → T024.
- US4 example — Run T025 and T026 together, then T027 → T028 → T029. T030 and T031 can run alongside T029 after status projection is defined. T032 follows the CLI test work.
- Start the final validation phase after all four stories. Use the story check before declaring each increment complete.

## Implementation strategy

- Start with Setup, Foundation and US1. Demonstrate team validating coverage with a destination-authorized HTTPS reviewer that needs no bearer credential. This is the MVP checkpoint. Both P1 stories are needed for the full enforcement and defaulting experience.
- Deliver US2 next for team mutation, then US3 for hosted credentials and US4 for recovery and telemetry. Release validation covers the entire alpha contract.
- The model describes several entities and fields in prose. The qualified field references above name those same concepts using Kubernetes field spelling where defined. File paths for new code are proposed locations within the plan's packages.

---
description: "Implementation tasks for Namespaced Admission Webhooks"
---

# Tasks for Namespaced Admission Webhooks

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contract](contracts/admission.md), and [validation guide](quickstart.md).

Paths are relative to the repository root. Tasks marked [P] can run alongside the listed peers once their prerequisites are complete. Acceptance tests cover the scenarios specified for each story.

## Phase 1 — Setup

- [ ] T001 Add the default-off, v1.39 alpha NamespacedAdmissionWebhooks gate and versioned registration in `pkg/features/kube_features.go`.
- [ ] T002 [P] Add shared integration fixtures for two apiservers on one etcd, synthetic TLS receivers, and a controllable clock in `test/integration/apiserver/admissionwebhook/namespaced_fixtures_test.go`.

## Phase 2 — Foundational prerequisites

- [ ] T003 Define both versioned configuration kinds, their lists, internal types, and status schema in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` and `pkg/apis/admissionregistration/types.go`. Implement the configuration and status fields defined by `data-model.md` (`Namespaced webhook configuration.metadata`, `Namespaced webhook configuration.webhooks`, `Namespaced webhook configuration.status`, `Status.coveredNamespaceCount`, `Status.lastCompletedCallTime`, `Status.lastCallError`).
- [ ] T004 Define the shared entry and endpoint schema in the same versioned and internal `types.go` files at `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` and `pkg/apis/admissionregistration/types.go`. Implement the fields in `data-model.md` (`Webhook entry.name`, `Webhook entry.clientConfig`, `Webhook entry.rules`, `Webhook entry.objectSelector`, `Webhook entry.matchConditions`, `Webhook entry.failurePolicy`, `Webhook entry.timeoutSeconds`, `Webhook entry.sideEffects`, `Webhook entry.admissionReviewVersions`, `Webhook entry.scope`, `Webhook entry.reinvocationPolicy`, `Destination.url`, `Destination.service`, `Destination.service.namespace`, `Destination.service.name`, `Destination.service.path`, `Destination.service.port`, `Destination.caBundle`, `Destination.credentialRef`, `Credential reference.namespace`, `Credential reference.name`, `Credential reference.key`).
- [ ] T005 [P] Register kinds and lists in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go` and `pkg/apis/admissionregistration/register.go`. Add conversion and defaulting inputs in `pkg/apis/admissionregistration/v1alpha1/conversion.go` and `pkg/apis/admissionregistration/v1alpha1/defaults.go`.
- [ ] T006 [P] Implement API field and update validation from T003–T004, including entry limits, v1 review support and namespaceSelector rejection, in `pkg/apis/admissionregistration/validation/validation.go`.
- [ ] T007 [P] Add operator settings for assignment key, exclusions, quota, and approved Namespace mutation fields with contract defaults in `pkg/kubeapiserver/options/namespaced_webhooks.go`.
- [ ] T008 [P] Implement control-plane-only, gate-controlled grant storage in `pkg/registry/admissionregistration/namespacedwebhook/grants.go` for the fields in `data-model.md` (`Platform grant.identity`, `Platform grant.scopeSubject`, `Platform grant.destinationIdentity`, `Platform grant.resolvedDestinationConstraints`, `Platform grant.credentialBinding`).
- [ ] T009 Implement cross-kind transactional quota in `pkg/registry/admissionregistration/namespacedwebhook/quota.go` per `data-model.md` (`Quota.namespaceUID`, `Quota.committedCombinedCount`), including enablement reconciliation, dry-run, final deletion, concurrent retries and Forbidden errors.
- [ ] T010 Implement main and status storage strategies and discovery for both kinds in `pkg/registry/admissionregistration/namespacedwebhook/storage.go` and `pkg/registry/admissionregistration/rest/storage_apiserver.go`. Enforce UID lifetime and immutable namespace per `data-model.md` (`Namespaced webhook configuration.metadata.uid`, `Namespaced webhook configuration.metadata.namespace`), preserve fields across subresource writes, and serve through the gate and runtime-config without migrating persisted records.
- [ ] T011 [P] Add gated aggregate admin and view permissions and a dedicated status writer in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.
- [ ] T012 Implement cross-apiserver authority coordination in `pkg/registry/admissionregistration/namespacedwebhook/authority.go`. Use versioned CAS, bounded send leases, and effective-generation publication for ownership, grant and Secret changes, following research.md. Wire all served mutation paths for the authority inputs through the fence so effective transitions drain or cancel old delivery.
- [ ] T013 Generate public API artifacts, clients, listers and informers from the API inputs with `make update`. Review `staging/src/k8s.io/client-go/kubernetes/typed/admissionregistration/v1alpha1/admissionregistration_client.go` and `staging/src/k8s.io/api/admissionregistration/v1alpha1/generated.proto`.

## Phase 3 — US1 Enforce team rules across namespaces (P1, MVP)

**Independent test** — Register a validating webhook in one team namespace. Verify calls from existing and newly provisioned team namespaces and on an authorized matching Namespace CREATE. Verify zero calls for unrelated or excluded namespaces and after effective ownership changes where prior authority no longer applies.

- [ ] T014 [P] [US1] Add Alpha API, RBAC, concurrent quota, dry-run and final-deletion contract tests in `test/integration/apiserver/admissionwebhook/namespaced_registration_test.go`.
- [ ] T015 [P] [US1] Add validation coverage for rules, selectors, CEL, dry-run, proposed membership on Namespace CREATE, ownership transitions across replicas, exclusions, and management resource exemptions in `test/integration/apiserver/admissionwebhook/namespaced_validation_test.go`.
- [ ] T016 [US1] Wire platform authorization of assignment changes and Namespace identity invalidation into `pkg/kubeapiserver/options/admission.go` using `pkg/registry/admissionregistration/namespacedwebhook/ownership.go`. Apply `data-model.md` (`Namespace membership.namespaceUID`, `Namespace membership.assignmentLabel`, `Namespace membership.exclusion`, `Namespace membership.effectiveOwnershipGeneration`), including proposed membership on authorized CREATE and platform-only ownership updates.
- [ ] T017 [US1] Index candidates by home and team in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/index.go`. Gate on readiness, verify published index generation before accepting negative results, compute coverage union, and keep the steady-state empty-candidate path free of authority reads.
- [ ] T018 [US1] Implement shared request selection, v1 AdmissionReview construction and response validation in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch.go`. Apply matching, dry-run constraints and request exemptions, carry original requester and applicable objects and options, and check UID, version and response shape.
- [ ] T019 [US1] Implement grant-authorized HTTPS and Service delivery, treating credential-bearing entries as authorization failures until T030 in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/transport.go`. Use the authority fence, approved pinned peers, configured TLS identity and CA or system roots, isolated transport, and per-hop checks for up to three same-origin redirects preserving the POST.
- [ ] T020 [US1] Implement valid explicit denials and Fail/Ignore handling with server-authored messages and classified failures in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/outcome.go`. Record the call fields defined in `data-model.md` (`Call outcome.requestAuditContext`, `Call outcome.registrationUID`, `Call outcome.namespace/name/entry`, `Call outcome.type`, `Call outcome.duration`, `Call outcome.result`, `Call outcome.mutationApplied`).
- [ ] T021 [US1] Register and wire team validation after cluster validating webhooks in `pkg/kubeapiserver/options/plugins.go` and `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/validating.go`. Verify the registration and validation suites.

## Phase 4 — US2 Apply team defaults (P1)

**Independent test** — Use platform mutation and a team mutator to submit a workload and a Namespace update. Check that the team sees platform defaults, validators see the final object, approved labels persist, protected changes are rejected, and platform policy can deny.

- [ ] T022 [P] [US2] Add integration cases for deterministic order, IfNeeded and final-object validation including platform denials in `test/integration/apiserver/admissionwebhook/namespaced_mutation_order_test.go`.
- [ ] T023 [P] [US2] Add Namespace patch contract cases for approved labels, protected fields and ownership changes in `test/integration/apiserver/admissionwebhook/namespaced_namespace_patch_test.go`.
- [ ] T024 [US2] Implement restricted Namespace patch application to a copy and validate the resulting diff before publishing in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/namespace_patch.go`.
- [ ] T025 [US2] Implement team mutation in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/mutating.go`. Order by configuration name, namespace on ties and entry index, and reuse request-scoped reinvocation with eligibility and authority rechecks.
- [ ] T026 [US2] Wire team mutation after both platform mutations in `pkg/kubeapiserver/options/plugins.go`. Preserve the validating phase and run both mutation suites.

## Phase 5 — US3 Use a hosted policy service (P2)

**Independent test** — Compare an authorized bearer-authenticated call with unauthorized destinations, unauthorized or revoked credentials, and cross-origin redirects. Verify delivery at the authorized endpoint and zero unauthorized disclosure, including across replicas.

- [ ] T027 [P] [US3] Add delivery contract tests for HTTPS and Service resolution, TLS, redirected POSTs, destination denial and redirect limits in `test/integration/apiserver/admissionwebhook/namespaced_destination_test.go`.
- [ ] T028 [P] [US3] Add grant and Secret tests for team and delegated use, missing keys, UID replacement and effective revocation across replicas in `test/integration/apiserver/admissionwebhook/namespaced_credential_test.go`.
- [ ] T029 [US3] Implement per-dispatch Secret key reads under the authority fence in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/credential.go`. Apply `data-model.md` (`Credential reference.namespace`, `Credential reference.name`, `Credential reference.key`, `Credential reference.value`, `Platform grant.credentialBinding`).
- [ ] T030 [US3] Bind bearer injection to verified, granted destination use in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/transport.go`. Reauthorize on each hop and classify unauthorized use and unavailable credentials as safe call failures. Run both delivery suites.

## Phase 6 — US4 Diagnose and recover from a webhook outage (P2)

**Independent test** — Trigger a denial and timeout, verify safe diagnostics and reporting, pause the failing configuration for 15 minutes, retry successfully subject to remaining policy, and advance the clock to verify resumption.

- [ ] T031 [P] [US4] Add integration cases covering pause admission and expiry, outage recovery, classified diagnostics, events, metrics, status ordering, and audit identity in `test/integration/apiserver/admissionwebhook/namespaced_recovery_test.go`.
- [ ] T032 [P] [US4] Add CLI contract tests for bare and qualified names, ambiguity, deadlines, and version-conditional patches in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause_test.go`.
- [ ] T033 [US4] Validate the pause annotation on main resource writes in `pkg/registry/admissionregistration/namespacedwebhook/storage.go`. Apply `data-model.md` (`Namespaced webhook configuration.metadata.annotations`) and the RFC3339 and 30-minute bound from the contract.
- [ ] T034 [US4] Apply configuration-specific pause filtering before dispatch and reinvocation, including clearing and automatic expiry, in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch.go`.
- [ ] T035 [P] [US4] Implement bounded asynchronous status and events in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/reporting.go`. Apply `data-model.md` (`Status.coveredNamespaceCount`, `Status.lastCompletedCallTime`, `Status.lastCallError`). Use configuration UID and completion ordering, clear errors on success or valid denial, and aggregate two consecutive failures per entry with rate limiting.
- [ ] T036 [P] [US4] Implement duration, rejection and pause metrics and dynamic series cleanup in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/metrics.go` using the contract label dimensions.
- [ ] T037 [P] [US4] Implement safe call summaries on the original request audit event in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/audit.go`. Include known allow and mutation outcomes and omit team patch bodies and credentials.
- [ ] T038 [P] [US4] Implement kubectl admission pause in `staging/src/k8s.io/kubectl/pkg/cmd/admission/pause.go` and register it in `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go`. Resolve kinds via discovery and patch the UTC deadline with a resource version precondition under ordinary patch permission.
- [ ] T039 [P] [US4] Add typed scope and status describers for both resources in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`.
- [ ] T040 [US4] Wire reporting and audit to call completion and pause transitions in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/dispatch.go`. Run the CLI and recovery suites and verify short-name discovery, create, inspect and describe.

## Phase 7 — Polish and cross-cutting verification

- [ ] T041 [P] Verify gate-off and re-enable against the same etcd, with original registrations and status retained, in `test/integration/apiserver/admissionwebhook/namespaced_gate_test.go`.
- [ ] T042 [P] Run matched p99 trials in `test/integration/apiserver/admissionwebhook/namespaced_latency_test.go` for gate off, enabled with no registrations, and enabled with unrelated registrations. Check the less-than-1-ms delta and zero unrelated callbacks.
- [ ] T043 Run the package and integration checks, disposable-cluster smoke test and timed outage drill in `specs/001-namespaced-admission-webhooks/quickstart.md`. Record results there and identify SC-001 and incident measurements requiring rollout data.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US3 → US4 → cross-cutting verification is the default delivery order.
- Foundation tasks T005–T008 can proceed on separate files after the schema is defined. T010 requires quota, scheme and validation. T013 requires the completed generation inputs.
- US1 supplies candidate selection, validation and authorized delivery shared by later stories. US2 requires shared dispatch and a working transport. US3 extends the transport and can proceed alongside US2 after US1. US4 requires shared dispatch and outcomes. Integrate changes to shared dispatch sequentially and complete all implemented call paths before final reporting verification.
- Write the acceptance cases before each story implementation. Run each story’s independent test at its checkpoint.

## Parallel examples

| Phase | Tasks that can run together |
|---|---|
| US1 | T014 registration acceptance and T015 validation acceptance |
| US2 | T022 mutation ordering and T023 Namespace patch acceptance |
| US3 | T027 destination contract and T028 credential contract |
| US4 | T031 recovery integration and T032 CLI contract. After T034, T035–T039 can proceed before T040. |
| Polish | T041 gate lifecycle and T042 latency trials |

## Implementation strategy

Complete Setup, Foundation and US1 for the MVP. Demonstrate team validation with an authorized test endpoint, both registration kinds available, and coverage verified in existing, newly provisioned, unrelated and excluded namespaces. Deliver mutation, credential delegation, and outage recovery as independently verified increments before running the lifecycle, latency and recovery checks.

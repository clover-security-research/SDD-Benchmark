---
description: "Implementation tasks for Inbound Webhook Triggers"
---

# Tasks for Inbound Webhook Triggers

**Inputs** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [contracts](contracts/) and [quickstart](quickstart.md).

Tasks use repository-relative paths. [P] identifies tasks that can run concurrently with other marked tasks in the same phase. Story labels map to the specification. Write the planned automated coverage before implementing each story.

## Phase 1 — Setup

- [X] T001 Prepare the existing Maven reactor with JDK 21 or 25 and Maven 3.9.6+ using `pom.xml`, `core/pom.xml`, `test/pom.xml` and the build instructions in `specs/001-inbound-webhook-triggers/quickstart.md`.

## Phase 2 — Foundational

- [X] T002 Implement the default-on feature gate and validated settings with defaults from `data-model.md` (`Global settings.worker concurrency`, `Global settings.history limit`, `Global settings.pending capacity`, `Global settings.callback timeout`, `Global settings.approved destinations`) in `core/src/main/java/jenkins/webhooks/WebhookConfiguration.java`.
- [X] T003 Implement the job-owned property, encrypted credential and bounded hook collection in `core/src/main/java/jenkins/webhooks/WebhookJobProperty.java` and `core/src/main/java/jenkins/webhooks/WebhookHook.java`, following `data-model.md` (`Job webhook property.hooks`, `Hook.ID`, `Hook.name`, `Hook.preset`, `Hook.secret`, `Hook.owner user ID`, `Hook.enabled state`, `Hook.event set`, `Hook.ref glob`, `Hook.parameter mappings`, `Hook.additional job full names`, `Hook.callback URL`, `Hook.sensitive field selectors`).
- [X] T004 Implement the controller index and item lifecycle handling for load, import, rename, copy and deletion, including ID stability, fresh copy IDs and import collision rejection, in `core/src/main/java/jenkins/webhooks/WebhookIndex.java`.

## Phase 3 — US1 Trigger a job from a trusted sender (P1) — MVP

**Goal** — Create a hook and schedule one owner-authorized build for a matching authenticated delivery.

**Independent test** — Send a matching event, a bad credential and concurrent retries. Verify prompt 202, owner identity, 403 for bad credentials and one build across restart.

- [X] T005 [P] [US1] Cover all four presets, original-byte and GitHub form verification, statuses, disabled hook authentication, and the ingress contract in `test/src/test/java/jenkins/webhooks/WebhookIngressTest.java`.
- [X] T006 [P] [US1] Cover concurrent duplicate claims for each preset, invalid authentication followed by valid reuse, retention, restart and admission backpressure in `test/src/test/java/jenkins/webhooks/WebhookAdmissionTest.java`.
- [X] T007 [P] [US1] Cover owner execution identity, queue correlation, permission revocation and restart reconciliation in `test/src/test/java/jenkins/webhooks/WebhookQueueTest.java`.
- [X] T008 [US1] Implement preset metadata, credential verification and bounded authenticated parsing in `core/src/main/java/jenkins/webhooks/WebhookPreset.java` and `core/src/main/java/jenkins/webhooks/WebhookRequest.java` per `contracts/ingress.md`.
- [X] T009 [US1] Implement management mutations, encrypted secret creation and rotation, GitLab supplied token, owner preservation and persistent field-level audit in `core/src/main/java/jenkins/webhooks/WebhookManagement.java` and `core/src/main/java/jenkins/webhooks/WebhookAudit.java`, following `data-model.md` (`Hook.secret`, `Hook.owner user ID`, `Hook audit.timestamp`, `Hook audit.actor ID`, `Hook audit.action`, `Hook audit.changed field names`, `Hook audit.ownership change`).
- [X] T010 [US1] Expose the transient job action, authorized POST forms, one-time secret copy control and reader-visible audit in `core/src/main/java/jenkins/webhooks/WebhookJobAction.java`, `core/src/main/resources/jenkins/webhooks/WebhookJobAction/index.jelly` and `core/src/main/resources/jenkins/webhooks/WebhookJobAction/index.properties`.
- [X] T011 [US1] Implement versioned atomic per-hook storage for admission, duplicate claims, history pruning and protected replay inputs in `core/src/main/java/jenkins/webhooks/WebhookDeliveryStore.java`, following `data-model.md` (`Delivery attempt.internal record key`, `Delivery attempt.hook ID`, `Delivery attempt.provider or generated ID`, `Delivery attempt.origin attempt`, `Delivery attempt.replay ordinal`, `Delivery attempt.receipt time`, `Delivery attempt.remote IP`, `Delivery attempt.preset event`, `Delivery attempt.authentication eligibility`, `Delivery attempt.processing state`, `Delivery attempt.public outcome`, `Delivery attempt.reason`, `Request inputs.body`, `Request inputs.query`, `Request inputs.preset event metadata`).
- [X] T012 [US1] Implement bounded asynchronous admission and restart recovery in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java`, retaining active work and provider claims according to `data-model.md` and recording disabled, duplicate and rejected outcomes.
- [X] T013 [US1] Expose exact-route crumb-exempt POST ingress in `core/src/main/java/jenkins/webhooks/WebhookIngressAction.java` and `core/src/main/java/jenkins/webhooks/WebhookCrumbExclusion.java`, returning contract responses after durable admission and before dispatch.
- [X] T014 [US1] Apply preset event filtering and schedule the source job with defaults via the standard queue path in `core/src/main/java/jenkins/webhooks/WebhookScheduler.java`. Persist scheduling intent and attach the webhook cause, including hook, delivery ID and source IP, in `core/src/main/java/jenkins/webhooks/WebhookCause.java`.
- [X] T015 [US1] Carry trusted owner and correlation identity through `core/src/main/java/jenkins/webhooks/WebhookQueueAction.java` and `core/src/main/java/hudson/model/Queue.java`. Prevent coalescing of unrelated deliveries and gate execution on current realm and ACL checks with realm lookup and disk I/O outside queue-lock callbacks.
- [X] T016 [US1] Track queue cancellation, run start and finalization through an asynchronous listener handoff and reconcile persisted intents without resubmitting ambiguous work in `core/src/main/java/jenkins/webhooks/WebhookBuildListener.java` and `core/src/main/java/jenkins/webhooks/WebhookBuildOutcome.java`, following `data-model.md` (`Build outcome.delivery key`, `Build outcome.canonical target`, `Build outcome.correlation key`, `Build outcome.queue ID`, `Build outcome.run external ID`, `Build outcome.timing`, `Build outcome.outcome`, `Build outcome.reason`).

## Phase 4 — US2 Map and route a delivery (P1)

**Goal** — Filter refs and route a single delivery with target-specific parameters under its original owner.

**Independent test** — Edit as a teammate and submit matching and mismatched refs. Check query precedence, per-target defaults, preserved ownership and recorded permission skips.

- [X] T017 [P] [US2] Test selector grammar, ref matching, misses and mapped-value limits in `core/src/test/java/jenkins/webhooks/WebhookRulesTest.java`.
- [X] T018 [P] [US2] Test multi-job routing, parameter conversion/defaults, query precedence, teammate edits and mixed target permissions in `test/src/test/java/jenkins/webhooks/WebhookRoutingTest.java`.
- [X] T019 [US2] Compile full-ref globs and restricted JSON selectors, apply preset defaults, reserve `callback_url` and merge mappings with last query values in `core/src/main/java/jenkins/webhooks/WebhookRules.java`, following `data-model.md` (`Hook.event set`, `Hook.ref glob`, `Hook.parameter mappings`) and `contracts/ingress.md`.
- [X] T020 [US2] Validate routing edits at save time and expose preset event choices, Generic free-text events, glob, mappings and additional targets in `core/src/main/java/jenkins/webhooks/WebhookManagement.java` and `core/src/main/resources/jenkins/webhooks/WebhookJobAction/index.jelly`, following `data-model.md` (`Hook.additional job full names`).
- [X] T021 [US2] Apply compiled rules in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` and extend `core/src/main/java/jenkins/webhooks/WebhookScheduler.java` to deduplicate full-name targets, enforce current ACLs, convert defined parameters per target, use defaults and record filter and per-target skip reasons.

## Phase 5 — US3 Diagnose and redeliver an event (P1)

**Goal** — Expose durable, redacted diagnostics and allow authorized replay against current rules.

**Independent test** — After restart compare UI and JSON as an Item/Read user, then verify denied replay and authorized linked replay under changed rules.

- [X] T022 [P] [US3] Verify the delivery API contract and UI parity for redaction, rejected metadata and target read restrictions in `test/src/test/java/jenkins/webhooks/WebhookDeliveryApiTest.java`.
- [X] T023 [P] [US3] Verify restart history, concurrent replay ordinals, replay lineage, current rules and caller/owner restrictions in `test/src/test/java/jenkins/webhooks/WebhookReplayTest.java`.
- [X] T024 [US3] Implement shared access-checked diagnostics in `core/src/main/java/jenkins/webhooks/WebhookDiagnostics.java`, following `data-model.md` (`Diagnostic projection.headers`, `Diagnostic projection.query`, `Diagnostic projection.body`, `Diagnostic projection.effective parameter values`, `Diagnostic projection.reason`, `Diagnostic projection.per-target build views`, `Diagnostic projection.callback views`, `Hook.sensitive field selectors`).
- [X] T025 [US3] Implement replay admission from protected inputs, atomic linked ID allocation and current rule evaluation with per-target caller and owner checks in `core/src/main/java/jenkins/webhooks/WebhookReplay.java`, `core/src/main/java/jenkins/webhooks/WebhookDeliveryStore.java` and `core/src/main/java/jenkins/webhooks/WebhookScheduler.java` per `contracts/management-and-callback.md`.
- [X] T026 [US3] Expose newest-first history, explicit delivery export beans and the permission-checked replay POST in `core/src/main/java/jenkins/webhooks/WebhookDeliveryAction.java` and `core/src/main/resources/jenkins/webhooks/WebhookDeliveryAction/index.jelly` per `contracts/management-and-callback.md`.

## Phase 6 — US4 Receive a result in a deploy portal (P2)

**Goal** — Send one logical aggregate result after every accepted build reaches a terminal outcome.

**Independent test** — Complete two builds at different times against a receiver returning 503 then 200. Check timing, stable payload/key, final history and refused unapproved redirects.

- [X] T027 [P] [US4] Test exact origins, path prefixes, canonicalization and redirect policy in `core/src/test/java/jenkins/webhooks/WebhookCallbackPolicyTest.java`.
- [X] T028 [P] [US4] Verify outbound callback contract, destination precedence, cancellation, retry and final diagnostic status in `test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java`.
- [X] T029 [US4] Implement destination selection and current administrator URL policy in `core/src/main/java/jenkins/webhooks/WebhookCallbackPolicy.java`, including Generic's default selector and no fallback after denial per `contracts/management-and-callback.md`.
- [X] T030 [US4] Persist terminal build aggregation, immutable summary and retry state in `core/src/main/java/jenkins/webhooks/WebhookCallbackOutcome.java` and `core/src/main/java/jenkins/webhooks/WebhookDeliveryStore.java`, following `data-model.md` (`Callback outcome.delivery key`, `Callback outcome.selected URL`, `Callback outcome.summary`, `Callback outcome.idempotency key`, `Callback outcome.attempt count`, `Callback outcome.retry due time`, `Callback outcome.status`, `Callback outcome.latency`, `Callback outcome.response excerpt`).
- [X] T031 [US4] Send callbacks through a separate executor in `core/src/main/java/jenkins/webhooks/WebhookCallbackSender.java` with durable recovery, Jenkins proxy settings, attempt timeout, bounded response reads, stable idempotency key and contract retry and redirect behavior.
- [X] T032 [US4] Integrate callback readiness with dispatch and build completion in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` and `core/src/main/java/jenkins/webhooks/WebhookBuildListener.java`, and expose sanitized final callback results via `core/src/main/java/jenkins/webhooks/WebhookDiagnostics.java`.

## Phase 7 — US5 Adopt and administer hooks (P3)

**Goal** — Support migration, automation and controller-wide settings.

**Independent test** — Convert a legacy token, exercise CLI and job XML round-trip, lower history capacity and disable webhooks globally.

- [X] T033 [P] [US5] Verify CLI and hook metadata contracts, permissions, encrypted config round-trip and Extended Read redaction in `test/src/test/java/jenkins/webhooks/WebhookAutomationTest.java`.
- [X] T034 [P] [US5] Verify legacy conversion compatibility, Overall/Administer settings, history resizing and the feature gate in `test/src/test/java/jenkins/webhooks/WebhookAdministrationTest.java`.
- [X] T035 [US5] Expose hook metadata exports with shared authorization and redaction in `core/src/main/java/jenkins/webhooks/WebhookJobAction.java`. Integrate encrypted XML round-trip and Extended Read redaction for `core/src/main/java/jenkins/webhooks/WebhookJobProperty.java`.
- [X] T036 [US5] Implement shared-service CLI extensions in `core/src/main/java/hudson/cli/ListWebhooksCommand.java`, `core/src/main/java/hudson/cli/CreateWebhookCommand.java`, `core/src/main/java/hudson/cli/DeleteWebhookCommand.java` and `core/src/main/java/hudson/cli/RedeliverWebhookCommand.java` per `contracts/management-and-callback.md`, including ambiguous replay IDs and one-time create output.
- [X] T037 [US5] Wire administrator settings in `core/src/main/java/jenkins/webhooks/WebhookConfiguration.java` and `core/src/main/resources/jenkins/webhooks/WebhookConfiguration/config.jelly`. Apply changes to later processing and pruning, then verify the shared gate covers UI, ingress and replay.
- [X] T038 [US5] Add the authorized legacy conversion action in `core/src/main/java/jenkins/webhooks/WebhookJobAction.java`, using `core/src/main/java/hudson/model/BuildAuthorizationToken.java` for the existing token. Update legacy job help and migration guidance in `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly` and `war/src/main/webapp/help/project-config/triggerRemotely.html` and preserve the legacy route through at least the specified LTS window.

## Phase 8 — Polish and cross-cutting concerns

- [X] T039 Publish bounded-cardinality JMX intake outcomes, acknowledgement latency, dispatcher backlog, delivery-to-build-start timing and final callback success in `core/src/main/java/jenkins/webhooks/WebhookMetrics.java`, using existing runtime dependencies.
- [X] T040 Run the Maven suites and controller walkthrough and measure the load, restart, replay and callback criteria in `specs/001-inbound-webhook-triggers/quickstart.md`. Capture acknowledgement p99 and median build-start latency separately.
- [ ] T041 Coordinate Pipeline Graph View cause validation and track design-partner and post-LTS adoption measures against SC-003, SC-005 and SC-006 in `specs/001-inbound-webhook-triggers/spec.md` and `specs/001-inbound-webhook-triggers/quickstart.md`.
  - Validation owners and evidence are recorded in the quickstart. Pipeline UX coordination, design-partner measurements, and post-LTS results are pending.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Polish. US2 extends US1 scheduling, US3 reuses durable admission and current routing, US4 consumes terminal build outcomes and adds callback details to US3 history, and US5 reuses management and replay.
- Each story can be validated as a separate increment once its dependencies are in place. Within a story, complete storage and rules before dependent services, then integrate the endpoint or user interface.

## Parallel examples by story

- **US1** — Ingress, admission and queue tests (T005–T007).
- **US2** — Rule unit tests and routing controller tests (T017–T018).
- **US3** — API parity tests and replay tests (T022–T023).
- **US4** — Destination policy unit tests and callback controller tests (T027–T028).
- **US5** — Automation and administration controller tests (T033–T034).

## Implementation strategy

Deliver Setup, Foundation and US1 as the first MVP. Validate authenticated ingress, durable duplicate protection and owner-authorized scheduling before adding routing, diagnostics and replay, callbacks, and migration and administration. Use the final phase for controller measurements and external validation. Treat the first MVP as an implementation checkpoint toward the full P1 scope.

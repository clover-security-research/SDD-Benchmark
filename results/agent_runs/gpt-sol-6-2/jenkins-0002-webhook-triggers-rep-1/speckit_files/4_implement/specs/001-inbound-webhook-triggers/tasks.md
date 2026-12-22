---
description: "Implementation tasks for Inbound Webhook Triggers"
---

# Tasks: Inbound Webhook Triggers

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP contract](contracts/ingress-and-callback.md), [management contract](contracts/management.md), and [quickstart](quickstart.md).

**Format** — `[ID] [P?] [Story?] Description`. Paired [P] tasks can run together at the dependency checkpoints below.

## Phase 1 — Setup

- [X] T001 Establish the core feature package and localized resource bundle in `core/src/main/java/jenkins/webhooks/package-info.java` and `core/src/main/resources/jenkins/webhooks/Messages.properties`, using the existing Maven reactor and dependencies.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Implement persistent admin-only controller configuration and the default-on global feature switch in `core/src/main/java/jenkins/webhooks/WebhookConfiguration.java`. Implement the canonical definitions in data-model.md for `Controller configuration.worker concurrency`, `Controller configuration.history retention`, `Controller configuration.callback timeout`, `Controller configuration.HTTPS approval rules`, and `Controller configuration.response-disclosure policy`.
- [X] T003 [P] Model the persisted job property and atomic validation in `core/src/main/java/jenkins/webhooks/WebhookJobProperty.java` and `core/src/main/java/jenkins/webhooks/WebhookDefinition.java`. Implement the canonical definitions in data-model.md for `Hook definition.job property`, `Hook definition.hook ID`, `Hook definition.name`, `Hook definition.preset`, `Hook definition.encrypted Secret`, `Hook definition.owner user ID`, `Hook definition.enabled`, `Hook definition.events`, `Hook definition.ref glob`, `Hook definition.parameter paths`, `Hook definition.extra job full names`, `Hook definition.callback`, and `Hook definition.sensitive selectors`.
- [X] T004 [P] Implement protected atomic journal records in `core/src/main/java/jenkins/webhooks/WebhookJournal.java`, `core/src/main/java/jenkins/webhooks/DeliveryAttempt.java`, and `core/src/main/java/jenkins/webhooks/AuthenticatedInput.java`. Implement the canonical definitions in data-model.md for `Delivery attempt.internal attempt UUID`, `Delivery attempt.hook ID`, `Delivery attempt.public delivery ID`, `Delivery attempt.original attempt UUID`, `Delivery attempt.receive time`, `Delivery attempt.remote IP`, `Delivery attempt.normalized event`, `Delivery attempt.disposition`, `Delivery attempt.reason`, `Delivery attempt.protected input reference`, `Delivery attempt.target outcomes`, `Delivery attempt.callback state`, `Authenticated input.body`, `Authenticated input.verified decoded query`, and `Authenticated input.required event metadata`, including restart index reconstruction, capacity reservation, retained claims, and pruning protections.
- [X] T005 [P] Build controller-wide hook indexing and authorization-aware staged job XML validation in `core/src/main/java/jenkins/webhooks/WebhookRegistry.java` and `core/src/main/java/hudson/model/AbstractItem.java`. Handle startup, save, rename, copy and delete, including fresh disabled copies and pre-publication collision checks.
- [X] T006 [P] Implement shared Item/Configure mutations and one-time secret disclosure in `core/src/main/java/jenkins/webhooks/WebhookManagement.java` and protected audit persistence in `core/src/main/java/jenkins/webhooks/HookAudit.java`. Implement the canonical definitions in data-model.md for `Hook audit.hook ID`, `Hook audit.actor user ID`, `Hook audit.instant`, `Hook audit.action`, and `Hook audit.changed field names`. Route writes through validated job configuration and keep audit values out of records.

## Phase 3 — User Story 1 · Start builds from a provider event (P1, MVP)

**Independent test** — Configure one job for each preset. Check matching, filtered, rejected and concurrent duplicate deliveries, owner execution and recovery of accepted work across restart.

- [X] T007 [P] [US1] Implement all four preset headers, authentication, request decoding, signed-query validation and preset extraction in `core/src/main/java/jenkins/webhooks/WebhookPreset.java` and `core/src/main/java/jenkins/webhooks/WebhookRequest.java` per the ingress contract.
- [X] T008 [P] [US1] Implement target records and normal quiet-period scheduling with persisted correlation and exported webhook causes in `core/src/main/java/jenkins/webhooks/TargetOutcome.java`, `core/src/main/java/jenkins/webhooks/WebhookScheduler.java`, `core/src/main/java/jenkins/webhooks/WebhookQueueAction.java`, and `core/src/main/java/jenkins/webhooks/WebhookCause.java`. Implement the canonical definitions in data-model.md for `Target outcome.attempt UUID`, `Target outcome.canonical target key`, `Target outcome.target name`, `Target outcome.phase`, `Target outcome.queue ID`, `Target outcome.build number`, `Target outcome.URL`, `Target outcome.terminal result`, `Target outcome.skip reason`, and `Target outcome.protected mapped values`.
- [X] T009 [P] [US1] Add read-gated job navigation, hook listing and basic authenticated creation/edit controls with standard POST and crumb handling in `core/src/main/java/jenkins/webhooks/WebhookJobAction.java`, `core/src/main/java/jenkins/webhooks/WebhookJobActionFactory.java`, and `core/src/main/resources/jenkins/webhooks/WebhookJobAction/index.jelly`. Show summaries without secrets and authorized operation results with one-time secrets.
- [X] T010 [US1] Implement the narrowly scoped crumb exemption and POST route in `core/src/main/java/jenkins/webhooks/WebhookRootAction.java` and `core/src/main/java/jenkins/webhooks/WebhookCrumbExclusion.java`. Apply bounded raw reads, contract status precedence, atomic durable admission and acknowledgment before worker release. Record disabled, duplicate and rejected attempts according to contract.
- [X] T011 [US1] Enforce current owner authentication, primary and target Read/Build, buildability and fail-closed queue execution identity in `core/src/main/java/jenkins/webhooks/WebhookOwnerAuthentication.java`, `core/src/main/java/jenkins/webhooks/WebhookScheduler.java`, and `core/src/main/java/jenkins/security/QueueItemAuthenticatorProvider.java`. Give webhook identity precedence for marked items and preserve normal authentication for other work.
- [X] T012 [US1] Implement the durable intent and receipt gate in `core/src/main/java/jenkins/webhooks/WebhookHandoff.java`, `core/src/main/java/jenkins/webhooks/WebhookQueueGate.java`, and `core/src/main/java/jenkins/webhooks/WebhookJournal.java`. Reconcile loaded queue/run markers before release, adopt recoverable intents, retry only unadmitted intents without markers, and handle missing receipted items per the plan without re-enqueueing them or rebinding replacement jobs. Capture lifecycle identifiers under lock and perform journal writes in background.
- [X] T013 [US1] Implement bounded workers, compiled event/ref matching and disposition updates in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` and `core/src/main/java/jenkins/webhooks/WebhookFilters.java`. Rebuild pending work after reconciliation and apply the global feature switch to worker startup.
- [X] T014 [US1] Show summary attempt dispositions and filter reasons under source Item/Read in `core/src/main/java/jenkins/webhooks/WebhookHistoryAction.java` and `core/src/main/resources/jenkins/webhooks/WebhookHistoryAction/index.jelly` so the MVP can diagnose unmatched deliveries.

## Phase 4 — User Story 2 · Dispatch a parameterized build across jobs (P1)

**Independent test** — Send a signed override to a primary job and two targets with different parameter definitions. Verify overrides, defaults, distinct targets, owner preservation on edit and isolation of revoked or invalid targets.

- [X] T015 [P] [US2] Implement compiled mapping paths, editable preset defaults, UTF-8 truncation and signed query overlay in `core/src/main/java/jenkins/webhooks/WebhookMappings.java`. Extract the reserved callback mapping separately from build parameters.
- [X] T016 [P] [US2] Implement target-local parameter materialization using declared definitions in `core/src/main/java/jenkins/webhooks/WebhookParameters.java`. Preserve defaults for absent inputs and return a target validation failure for unsupported explicit values.
- [X] T017 [US2] Wire primary-first canonical target selection, per-target authorization and validation, and independent scheduling outcomes in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` and `core/src/main/java/jenkins/webhooks/WebhookScheduler.java`. Resolve additional jobs by full name and distinguish missing, non-buildable and unauthorized targets.
- [X] T018 [US2] Expose mapping and additional-job controls in `core/src/main/resources/jenkins/webhooks/WebhookJobAction/index.jelly` and route edits through `core/src/main/java/jenkins/webhooks/WebhookManagement.java` with ownership preserved.

## Phase 5 — User Story 3 · Diagnose and redeliver from the job (P2)

**Independent test** — Restart with filtered and failed deliveries, inspect retained sanitized details as a reader, then verify a permitted replay creates a fresh linked ID and denied actors or rejected originals cannot schedule.

- [X] T019 [P] [US3] Build shared sanitized history projections in `core/src/main/java/jenkins/webhooks/WebhookHistory.java`, with safe header allowlisting, recursive sensitive selector redaction, rejected summaries, per-target Read checks and callback excerpt policy.
- [X] T020 [P] [US3] Implement replay authorization and durable linked admission in `core/src/main/java/jenkins/webhooks/WebhookRedelivery.java`. Require an authenticated retained original, evaluate the actor against current targets, and dispatch protected input with current configuration under current owner access.
- [X] T021 [US3] Serve expanded history and redelivery through `core/src/main/java/jenkins/webhooks/WebhookHistoryAction.java` and `core/src/main/resources/jenkins/webhooks/WebhookHistoryAction/index.jelly` using identical UI/API projections and protected POST handling.
- [X] T022 [US3] Implement `redeliver-webhook` in `core/src/main/java/hudson/cli/RedeliverWebhookCommand.java`, resolving ambiguous IDs per the contract and printing only the fresh ID.

## Phase 6 — User Story 4 · Receive the result of a deployment request (P2)

**Independent test** — Submit to two targets and an approved TLS receiver that returns 5xx then 2xx. Verify completion after both targets are terminal, stable retry identity, cancellation handling, persisted outcome and zero requests to denied destinations.

- [X] T023 [P] [US4] Add the SC-004 end-to-end acceptance coverage in `test/src/test/java/jenkins/webhooks/CallbackWebhookTest.java` using the quickstart fixture, including restart, queue cancellation, proxy transport, and policy checks.
- [X] T024 [P] [US4] Implement approved proxy-aware HTTPS callback transport in `core/src/main/java/jenkins/webhooks/WebhookCallbackTransport.java` with per-hop policy checks, bounded body reads, a full-attempt deadline and sanitized permitted response text.
- [X] T025 [US4] Implement durable callback selection, aggregation and retries in `core/src/main/java/jenkins/webhooks/WebhookCallbacks.java`, `core/src/main/java/jenkins/webhooks/CallbackOutcome.java`, and `core/src/main/java/jenkins/webhooks/WebhookJournal.java`. Implement the canonical definitions in data-model.md for `Callback outcome.attempt UUID`, `Callback outcome.selected destination`, `Callback outcome.payload snapshot`, `Callback outcome.attempt count`, `Callback outcome.next retry time`, `Callback outcome.status`, `Callback outcome.latency`, and `Callback outcome.optional sanitized excerpt`. Persist a single work item when all admitted targets are terminal, apply contract precedence and resume retry deadlines in a separate bounded executor.
- [X] T026 [US4] Connect terminal queue and run events and callback result projection in `core/src/main/java/jenkins/webhooks/WebhookHandoff.java`, `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java`, and `core/src/main/java/jenkins/webhooks/WebhookHistory.java`. Add hook callback configuration in `core/src/main/resources/jenkins/webhooks/WebhookJobAction/index.jelly`.

## Phase 7 — User Story 5 · Manage and migrate hooks (P3)

**Independent test** — Convert a legacy-token job, verify both routes, list through UI, JSON and CLI, round-trip configuration, reject hook 21 and restrict controller settings to administrators.

- [X] T027 [P] [US5] Add list, create and delete CLI commands in `core/src/main/java/hudson/cli/ListWebhooksCommand.java`, `core/src/main/java/hudson/cli/CreateWebhookCommand.java`, and `core/src/main/java/hudson/cli/DeleteWebhookCommand.java` using shared ACLs and validated configuration writes.
- [X] T028 [P] [US5] Add localized System settings and help in `core/src/main/resources/jenkins/webhooks/WebhookConfiguration/config.jelly` and `core/src/main/resources/jenkins/webhooks/WebhookConfiguration/help.html` for worker concurrency, retention, timeout, approval scopes and response disclosure.
- [X] T029 [US5] Complete UI management, audit display, secret-free JSON listing, migration banner and Generic placeholder example in `core/src/main/java/jenkins/webhooks/WebhookJobAction.java`, `core/src/main/java/jenkins/webhooks/WebhookManagement.java`, `core/src/main/resources/jenkins/webhooks/WebhookJobAction/index.jelly`, and `core/src/main/resources/jenkins/webhooks/Messages.properties`. Create a Generic hook using the legacy token with converter ownership, preserve the legacy route and link to webhooks from `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly`.
- [X] T030 [US5] Verify authorized XML and CLI configuration round trips, Job DSL and JCasC in plugin-equipped fixtures, lifecycle ID rules, one-time credentials, feature switch and role separation using `specs/001-inbound-webhook-triggers/quickstart.md`.

## Phase 8 — Polish and cross-cutting validation

- [X] T031 Instrument rolling outcome rates, acceptance latency, pending depth, time to build start and callback success without job or delivery labels, and expose admin-only JSON in `core/src/main/java/jenkins/webhooks/WebhookMetrics.java` and `core/src/main/java/jenkins/webhooks/WebhookConfiguration.java` with instrumentation at ingress, dispatch and callback completion.
- [X] T032 Run the functional, restart, compatibility and capacity scenarios in `specs/001-inbound-webhook-triggers/quickstart.md`. Verify Pipeline Graph View integration, Freestyle and non-buildable jobs, queue-lock scope, at-most-once scheduling and SC-001 under load. Capture design-partner and pre-release baselines for SC-003 and SC-005 when those environments are available.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US3 and US4 → US5 → final validation. US3 and US4 can begin together after US2. T026 requires T019 and T021 for the callback history projection. Verify each story with its own scenario.
- Within the foundation, T002–T004 can start together. Once they finish, T005 and T006 can proceed against the same validated property contract with separate files.
- HTTP ingress and its response contract belong to US1–US2. The callback contract belongs to US4. The management contract starts with job navigation and creation in US1, adds history and replay in US3, and completes management surfaces in US5.

## Parallel execution examples

| Story | Tasks that can start together |
| --- | --- |
| US1 | T007 request parsing, T008 target records and scheduling, T009 job entry point after foundation. Finish all three before ingress and handoff integration. |
| US2 | T015 mappings and T016 parameter validation before T017 dispatch integration. |
| US3 | T019 projections and T020 replay admission before T021 endpoints. |
| US4 | T023 acceptance fixture and T024 transport implementation. Integrate completion and projection after T021. |
| US5 | T027 CLI and T028 System views after the shared management and configuration interfaces are ready. |

## Implementation strategy

Complete the foundation and US1 for the MVP. Validate provider-to-build behavior and crash recovery before adding multi-target parameters, expanded history and replay, callbacks, and migration. Run each independent scenario at its story checkpoint and the full quickstart before release.

Use the specification's independent scenarios for story verification. SC-004 explicitly calls for end-to-end acceptance tests, so US4 includes a dedicated test task.

## Implementation verification

- The Jenkins WAR and BOM built on JDK 21. Eight webhook tests and sixteen existing build and legacy-token regression tests passed. Coverage includes the four presets, signed query overrides, concurrent duplicates, redelivery, bounded journal admission, queue and run recovery, and callback retries through a TLS proxy.
- A plugin-equipped controller loaded a Pipeline job and its encrypted webhook configuration through JCasC and Job DSL. Pipeline Graph View rendered the hook name, delivery ID, and source IP. CLI export and import preserved the hook ID and encrypted credential.
- Both the migrated Generic hook and the existing legacy token route started a build. The test controller rejected hook 21 and hid webhook ingress and management when the global system property was disabled.
- In an isolated controller, 300 signed deliveries at 50 per second all returned HTTP 202 with client-observed p99 of 89.5 ms. The workers filtered these deliveries and the pending count returned to zero. The queue lock review confirmed that journal writes and security-realm lookups run outside the queue lock.
- SC-003 design-partner measurements and SC-005 rollout baselines require their rollout environments.

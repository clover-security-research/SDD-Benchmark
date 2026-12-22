---
description: "Implementation tasks for Inbound Webhook Triggers"
---

# Tasks — Inbound Webhook Triggers

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/webhooks.md), and [validation quickstart](quickstart.md).

**Format** — `[P]` marks work that can run alongside the other tasks identified in the parallel examples once their prerequisites are ready. Story labels identify the acceptance scenario served by each task.

## Phase 1 — Setup

**Goal** — Use the existing Jenkins reactor and module layout.

- [ ] T001 Verify the JDK and Maven baseline and build the existing reactor as documented in `CONTRIBUTING.md` and `specs/001-inbound-webhook-triggers/quickstart.md`.
## Phase 2 — Foundational

**Goal** — Provide shared controller settings and durable delivery storage.

- [ ] T002 [P] Implement the feature switch and controller defaults, validation and administrator authorization in `core/src/main/java/jenkins/webhooks/WebhookSettings.java` using data-model.md definitions for `Controller settings.Enabled system property`, `Controller settings.worker count`, `Controller settings.per-hook retention`, `Controller settings.callback timeout` and `Controller settings.approved destinations`.
- [ ] T003 [P] Define stored receipt, claim and encrypted processor-only replay records in `core/src/main/java/jenkins/webhooks/DeliveryRecords.java` using data-model.md definitions for `Attempt.Internal UUID`, `Attempt.hook UUID`, `Attempt.external delivery ID`, `Attempt.receipt time`, `Attempt.servlet source IP`, `Attempt.event`, `Attempt.outcome and reasons`, `Attempt.optional original attempt link`, `Attempt.redacted request and mapped projection`, `Claim.Hook UUID and exact external ID`, `Claim.original internal UUID`, `Claim.processing and retention state`, `Replay input.Attempt UUID` and `Replay input.encrypted original payload and required normalized headers/query`.
- [ ] T004 Implement checksummed transactions, bounded group commit, atomic checkpoints, and restart recovery in `core/src/main/java/jenkins/webhooks/DeliveryJournal.java`. Commit attempt, claim and pending reservation together, retain claims independently of history trimming, preserve active records, and prune replay inputs according to data-model.md definitions for `Claim.processing and retention state` and `Replay input.encrypted original payload and required normalized headers/query`.
## Phase 3 — User Story 1 — Start a build from a provider event (P1, MVP)

**Goal** — Configure an authenticated hook and schedule its primary job under the recorded owner.

**Independent test** — Exercise all four presets on Freestyle and Pipeline, check rejected credentials and owner preservation on edit, and verify duplicate suppression under concurrency and after restart.

- [ ] T005 [P] [US1] Implement the job property, serialized mutation service and UUID registry in `core/src/main/java/jenkins/webhooks/WebhookProperty.java` and `core/src/main/java/jenkins/webhooks/WebhookRegistry.java`. Handle job copy, rename, deletion, reload and config.xml updates, enforce Configure authorization, and apply data-model.md definitions for `Hook.UUID`, `Hook.owning job`, `Hook.name`, `Hook.preset`, `Hook.Secret`, `Hook.owner user ID`, `Hook.enabled flag` and `Hook.attribution`.
- [ ] T006 [P] [US1] Implement provider credential verification and request normalization in `core/src/main/java/jenkins/webhooks/WebhookRequest.java` per contracts/webhooks.md, including bounded raw-body retention, streaming authentication for oversized signed bodies, GitHub form decoding, strict UTF-8, and event and ID extraction.
- [ ] T007 [US1] Expose exact POST ingress with narrowly scoped crumb exclusion in `core/src/main/java/jenkins/webhooks/WebhookRootAction.java` and `core/src/main/java/jenkins/webhooks/WebhookCrumbExclusion.java`. Apply contract status precedence, durable classification and acknowledgement, bounded intake and retryable storage or capacity failures.
- [ ] T008 [US1] Implement primary-job dispatch and current owner resolution in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java`. Add queue authentication, a pre-execution veto and persisted webhook cause in `core/src/main/java/jenkins/webhooks/WebhookQueueSecurity.java` and `core/src/main/java/jenkins/webhooks/WebhookCause.java`. Apply normal quiet periods and scheduling rules. Use data-model.md definitions for `Target dispatch.Attempt UUID and internal target token`, `Target dispatch.configured name`, `Target dispatch.resolved job reference`, `Target dispatch.owner ID`, `Target dispatch.queue ID` and `Target dispatch.state and reason`.
- [ ] T009 [US1] Record dispatch intent before scheduling and reconcile tokens against queue and run evidence before resuming dispatch in `core/src/main/java/jenkins/webhooks/WebhookLifecycle.java` and `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java`. Hand off listener work outside queue locks, resume undispatched targets, and finalize ambiguous intents as interrupted. Track started runs using data-model.md definitions for `Build reference.Target token`, `Build reference.job`, `Build reference.queue ID`, `Build reference.run number`, `Build reference.URL` and `Build reference.Jenkins Result`.
- [ ] T010 [US1] Implement the transient job action and localized hook management in `core/src/main/java/jenkins/webhooks/WebhooksAction.java`, `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`, and `core/src/main/resources/jenkins/webhooks/WebhooksAction/edit.jelly`. Include context-relative ingress URL, one-time secret issuance and copy, rotation, ownership transfer, enablement, deletion, and preset event selection. Validate and apply event selection using data-model.md definition for `Hook.event set` in `core/src/main/java/jenkins/webhooks/WebhookProperty.java` and `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java`.
## Phase 4 — User Story 2 — Route an event to the right builds (P1)

**Goal** — Filter, map and fan out deliveries according to each target’s job configuration.

**Independent test** — Send matching and nonmatching deliveries to a primary job and additional jobs with different parameter declarations. Verify query precedence, filter reasons and partial success when one target denies owner access.

- [ ] T011 [P] [US2] Implement preset ref extraction, ref glob validation and matching, JSONPath subset validation and extraction, preset mapping suggestions and byte-safe truncation in `core/src/main/java/jenkins/webhooks/WebhookRouting.java`. Implement data-model.md definitions for `Hook.optional ref glob` and `Hook.ordered mapping rows`.
- [ ] T012 [P] [US2] Implement per-target parameter binding in `core/src/main/java/jenkins/webhooks/WebhookParameters.java`, using ordinary Jenkins parameter definitions, defaults and validation. Apply last-value query overrides and reserve callback_url.
- [ ] T013 [US2] Extend job configuration and dispatch in `core/src/main/java/jenkins/webhooks/WebhookProperty.java`, `core/src/main/resources/jenkins/webhooks/WebhooksAction/edit.jelly` and `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` to use routing and binding, resolve unique target jobs under current owner permissions, and persist filter and scheduling reasons. Implement data-model.md definition for `Hook.additional full job names`.
## Phase 5 — User Story 3 — Diagnose and rerun a delivery (P1)

**Goal** — Provide redacted diagnostics and authorized replay under current settings.

**Independent test** — Inspect a filtered attempt through UI and REST as a reader. Replay a retained original with Build permission and verify the new ID, original link and current configuration. Verify rejected originals and unauthorized callers are refused in UI, REST and CLI.

- [ ] T014 [P] [US3] Create shared explicit reader projections in `core/src/main/java/jenkins/webhooks/WebhookHistory.java` for retained attempts, redacted headers, body, query and mapped values, and target reasons and run references filtered by current Item/Read. Keep encrypted replay input out of exports.
- [ ] T015 [P] [US3] Implement atomic replay ID allocation, original eligibility and primary Read and Build checks in `core/src/main/java/jenkins/webhooks/WebhookReplay.java`. Reuse ingress dispatch with current hook settings and enforce both requester and owner access at each target and before execution in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` and `core/src/main/java/jenkins/webhooks/WebhookQueueSecurity.java` using data-model.md definitions for `Attempt.optional original attempt link` and `Target dispatch.optional requester ID`.
- [ ] T016 [US3] Wire expanded delivery REST and replay POST per contracts/webhooks.md and equivalent localized history and redeliver controls in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/deliveries.jelly`.
- [ ] T017 [US3] Implement redeliver-webhook with job-scoped and hook-qualified lookup, ambiguity handling and shared authorization in `core/src/main/java/hudson/cli/RedeliverWebhookCommand.java`.
## Phase 6 — User Story 4 — Receive an aggregate result (P2)

**Goal** — Send a durable aggregate notification after all scheduled targets resolve.

**Independent test** — Approve a fixture that returns 503 then 200. Finish two builds at different times and verify one logical result containing both builds after the final completion, with retry status and latency visible in history.

- [ ] T018 [P] [US4] Implement per-hop outbound policy, approved redirect handling, validated direct connections and Jenkins proxy enforcement with configured deadlines in `core/src/main/java/jenkins/webhooks/WebhookCallbackTransport.java`.
- [ ] T019 [P] [US4] Implement callback destination precedence and configuration validation in `core/src/main/java/jenkins/webhooks/WebhookRouting.java` and `core/src/main/java/jenkins/webhooks/WebhookProperty.java`, and expose the default in `core/src/main/resources/jenkins/webhooks/WebhooksAction/edit.jelly`, using data-model.md definition for `Hook.optional default callback`.
- [ ] T020 [US4] Persist and resume one logical aggregate callback per eligible delivery, using a separate bounded executor, stable identity, worst Jenkins result, redacted terminal diagnostics and specified back-off in `core/src/main/java/jenkins/webhooks/WebhookCallbacks.java` and `core/src/main/java/jenkins/webhooks/WebhookLifecycle.java`. Apply data-model.md definitions for `Callback.Attempt UUID`, `Callback.protected resolved destination`, `Callback.logical result`, `Callback.retry count`, `Callback.next attempt time`, `Callback.final status`, `Callback.latency` and `Callback.redacted excerpt and reason`.
- [ ] T021 [US4] Expose callback status, latency and redacted response excerpt or failure reason in the shared projection and UI in `core/src/main/java/jenkins/webhooks/WebhookHistory.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/deliveries.jelly`.
## Phase 7 — User Story 5 — Adopt and administer hooks (P2)

**Goal** — Support migration, automation, controller tuning and operational diagnostics.

**Independent test** — Convert a legacy job and exercise both endpoints, round-trip protected configuration, adjust controller limits, and verify a reader can list a CLI-created hook without seeing its secret.

- [ ] T022 [P] [US5] Add localized Overall/Administer settings controls in `core/src/main/resources/jenkins/webhooks/WebhookSettings/config.jelly` and wire worker, retention and callback limits to live processing in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java`, `core/src/main/java/jenkins/webhooks/DeliveryJournal.java` and `core/src/main/java/jenkins/webhooks/WebhookCallbacks.java`.
- [ ] T023 [P] [US5] Implement authorized CLI list, create and delete with one-time secret output for create in `core/src/main/java/hudson/cli/ListWebhooksCommand.java`, `core/src/main/java/hudson/cli/CreateWebhookCommand.java` and `core/src/main/java/hudson/cli/DeleteWebhookCommand.java`.
- [ ] T024 [US5] Implement legacy conversion with shared cap and authorization, preserving the legacy endpoint, in `core/src/main/java/jenkins/webhooks/WebhookProperty.java`, `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`.
- [ ] T025 [US5] Expose safe hook list REST and reader-visible audit events in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`. Record create, edits, rotation and transfer through `core/src/main/java/jenkins/webhooks/WebhookProperty.java` using data-model.md definitions for `Audit event.Job and hook ID`, `Audit event.actor ID`, `Audit event.time`, `Audit event.action` and `Audit event.changed field names`.
- [ ] T026 [P] [US5] Export bounded-cardinality intake and callback metrics using existing monitoring conventions in `core/src/main/java/jenkins/webhooks/WebhookMetrics.java` and wire their producers in `core/src/main/java/jenkins/webhooks/WebhookRootAction.java`, `core/src/main/java/jenkins/webhooks/DeliveryJournal.java`, `core/src/main/java/jenkins/webhooks/WebhookLifecycle.java` and `core/src/main/java/jenkins/webhooks/WebhookCallbacks.java`.
## Phase 8 — Polish and cross-cutting validation

**Goal** — Complete documentation, compatibility checks and release acceptance.

- [ ] T027 [P] Document management, replay, the placeholder-secret Generic example, Bitbucket Data Center compatibility and the legacy migration window in `core/src/main/resources/jenkins/webhooks/WebhooksAction/help.html`. Link from `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly` and `core/src/main/resources/hudson/model/Job/_api.jelly`.
- [ ] T028 Run the contract and quickstart validation in `specs/001-inbound-webhook-triggers/quickstart.md`, including injected crash points and the acceptance benchmark. Verify queue-lock behavior, disabled mode, callback paths, protected XML and update-job round trips, Pipeline properties reconciliation, Job DSL and JCasC integration. Coordinate Pipeline Graph View attribution using `core/src/main/java/jenkins/webhooks/WebhookCause.java` and record any external compatibility dependencies in `specs/001-inbound-webhook-triggers/quickstart.md`.
- [ ] T029 Record staging diagnostic usability and callback acceptance results and the design-partner and post-release measurement procedures for SC-003 through SC-007 in `specs/001-inbound-webhook-triggers/quickstart.md`.


## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US3
                        US2 + US3 → US4
                        US3 + US4 → US5 → Polish
```

Ingress and dispatch integration can proceed alongside each other after T005–T006. The story checkpoint follows T010. US2 extends the primary dispatch path. US3 uses the routing outcomes and reuses dispatch with requester authorization. US4 extends the lifecycle and reader projection for callback results. US5 integrates controller tuning and management across those paths. Run each phase’s independent acceptance scenario at its checkpoint.

## Parallel execution examples

- Foundation — T002 settings and T003 record definitions.
- US1 — T005 hook configuration and T006 provider request parsing.
- US2 — T011 routing and T012 parameter binding.
- US3 — T014 history projection and T015 replay service and target authorization.
- US4 — T018 outbound transport and T019 destination configuration.
- US5 — T022 settings, T023 CLI and T026 metrics. Complete shared service prerequisites first. T026 can run alongside T023 and T024–T025 after T022 updates the shared producers.
- Polish — Start T027 help while preparing the T028 validation run.

## Implementation strategy

1. Deliver setup, foundation and US1 as the MVP. Verify provider authentication, execution identity and durable duplicate suppression.
2. Add US2 and US3 for routing, diagnostics and explicit replay. Validate each independently.
3. Add US4 aggregate callbacks and US5 migration and administration. Finish with compatibility, performance and staging validation.

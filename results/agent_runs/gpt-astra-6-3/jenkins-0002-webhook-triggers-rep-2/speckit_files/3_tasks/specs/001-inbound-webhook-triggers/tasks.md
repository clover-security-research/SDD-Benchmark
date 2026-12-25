# Tasks: Inbound Webhook Triggers

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/webhooks.md) and [acceptance runs](quickstart.md).

## Format and path conventions

Paths are repository-relative. [P] marks independent work within a ready group. Write the scenario tests before the corresponding implementation and rerun them at each checkpoint. Field citations use dotted names for the prose model. Hook, Audit and GlobalConfiguration refer to Configuration, Delivery to Arrival and retention, and Target and Callback to Target and callback.

## Phase 1 — Setup

Prepare the existing core and harness modules.

**Checkpoint** JDK 21 compiles the harness with existing dependencies.

- [ ] T001 Verify the Java 21 Maven baseline with mvn -pl core,test -am test-compile against `pom.xml` and `test/pom.xml` without adding runtime dependencies.
- [ ] T002 Create reusable JenkinsRule job, realm, ACL and HTTPS request fixtures in `test/src/test/java/jenkins/webhooks/WebhookFixtures.java`

## Phase 2 — Foundational prerequisites

Establish shared persistence, permissions and lifecycle boundaries.

**Checkpoint** Block all stories until configuration reloads safely and recovery precedes admission.

- [ ] T003 [P] Define immutable job configuration, encrypted secrets and field-only audit records in `core/src/main/java/jenkins/webhooks/Hook.java` per Configuration. See [data-model.md](data-model.md) for `Hook.uuid`, `Hook.name`, `Hook.ownerUserId`, `Hook.preset`, `Hook.secret`, `Hook.generation`, `Hook.enabled`, `Hook.events`, `Hook.refGlob`, `Hook.mappings`, `Hook.additionalFullNames`, `Hook.fallbackHttpsUrl`, `Hook.revision`. See [data-model.md](data-model.md) for `Audit.utcTime`, `Audit.actorId`, `Audit.operation`, `Audit.changedFieldNames`.
- [ ] T004 [P] Implement administrator-only persisted defaults and enabled property in `core/src/main/java/jenkins/webhooks/WebhookConfiguration.java` See [data-model.md](data-model.md) for `GlobalConfiguration.workerCount`, `GlobalConfiguration.visibleLimit`, `GlobalConfiguration.timeoutSeconds`, `GlobalConfiguration.approvedDestinations`, `GlobalConfiguration.enabled`.
- [ ] T005 [P] Implement shared fail-closed masking and safe error rendering for evidence, parameters, logs and excerpts in `core/src/main/java/jenkins/webhooks/WebhookRedaction.java` per contracts/webhooks.md.
- [ ] T006 [P] Define versioned receipt and routing snapshots in `core/src/main/java/jenkins/webhooks/Delivery.java` See [data-model.md](data-model.md) for `Delivery.hookUUID`, `Delivery.arrivalUUID`, `Delivery.sourceIP`, `Delivery.timestamp`, `Delivery.sequence`, `Delivery.deliveryId`, `Delivery.authenticationVerdict`, `Delivery.event`, `Delivery.query`, `Delivery.headers`, `Delivery.body`, `Delivery.revision`, `Delivery.actor`, `Delivery.parentArrival`, `Delivery.mappingSnapshot`, `Delivery.reasons`, `Delivery.targets`, `Delivery.callbackReference`, `Delivery.routingRules`.
- [ ] T007 Implement atomic metadata replacement, encrypted evidence, masked replay inputs, temporary file cleanup and per-hook locking in `core/src/main/java/jenkins/webhooks/DeliveryStore.java` per Arrival and retention.
- [ ] T008 Implement retention, evidence purge, unfinished pins, claim restoration and startup recovery barrier in `core/src/main/java/jenkins/webhooks/DeliveryStore.java` See [data-model.md](data-model.md) for `Delivery.reservation`, `Delivery.state`.

## Phase 3 — User Story 1 — Start a build once (P1, MVP)

Connect a job and acknowledge durable receipts independently of scheduling.

**Checkpoint** Race signed pushes, restart and repeat. Expect two initial 202s, one owner build overall, a duplicate row and 403 after rotation with the old proof.

### Scenario and contract tests

- [ ] T009 [P] [US1] Exercise the full receiver status matrix, real crumb chain, four proofs, raw GitHub forms, changed bytes and streamed limits in `test/src/test/java/jenkins/webhooks/WebhookReceiverTest.java`
- [ ] T010 [P] [US1] Race same and cross-hook IDs, disabled receipts, rotation, failed commits, eviction and restart around queue handoff in `test/src/test/java/jenkins/webhooks/WebhookRecoveryTest.java`
- [ ] T011 [P] [US1] Check CRUD, one-time disclosure, audit, hook 21, imports, copy, rename, deletion and owner revocation while queued in `test/src/test/java/jenkins/webhooks/WebhookJobTest.java`
### Implementation

- [ ] T012 [US1] Implement serialized whole-candidate validation, credential generation and rotation, Configure checks, target authorization, explicit human ownership transfer and trusted restoration in `core/src/main/java/jenkins/webhooks/HookService.java` per data-model.md Configuration.
- [ ] T013 [US1] Persist the optional hook list across form saves in `core/src/main/java/hudson/model/Job.java` and stage validated XML before live changes in `core/src/main/java/hudson/model/AbstractItem.java` and `core/src/main/java/hudson/model/ItemGroupMixIn.java` including update-job and programmatic imports.
- [ ] T014 [US1] Index jobs at startup and via ItemListener in `core/src/main/java/jenkins/webhooks/HookIndex.java` preserving renames, clearing copies, quarantining collisions and retiring deleted hooks while tracking active work.
- [ ] T015 [P] [US1] Implement all FR-05 proof and ID extractors with JCA constant-time comparison and strict post-proof decoding in `core/src/main/java/jenkins/webhooks/WebhookPreset.java` including FR-08 event choices and exact matching.
- [ ] T016 [P] [US1] Implement bounded admission, generation recheck, duplicate precedence, atomic claim and receipt, failure rollback and recovery of 10,000 processing slots in `core/src/main/java/jenkins/webhooks/WebhookAdmission.java` per data-model.md Arrival and retention.
- [ ] T017 [US1] Expose canonical HTTPS POST via UnprotectedRootAction in `core/src/main/java/jenkins/webhooks/WebhookReceiver.java` and exact POST CrumbExclusion in `core/src/main/java/jenkins/webhooks/WebhookCrumbExclusion.java` capturing bytes before binding and applying every receiver response in contracts/webhooks.md.
- [ ] T018 [US1] Persist queue and run keys, non-coalescing QueueAction and localized hook, ID and IP cause in `core/src/main/java/jenkins/webhooks/WebhookBuildAction.java` See [data-model.md](data-model.md) for `Target.arrivalUUID`, `Target.fullJobName`, `Target.owner`, `Target.retryActor`, `Target.validatedInputs`, `Target.decision`, `Target.queueId`, `Target.runExternalId`, `Target.number`, `Target.url`, `Target.result`.
- [ ] T019 [US1] Enforce marked owner precedence in `core/src/main/java/hudson/model/Queue.java` and recheck live realm identity and Build rights before execution outside queue locks in `core/src/main/java/hudson/model/Executor.java` cancelling revoked work without fallback.
- [ ] T020 [US1] Implement bounded workers, source resolution under owner ACL, buildability, explicit default ParametersAction, durable intent before scheduleBuild2, safe refusal and slot release in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java`
- [ ] T021 [US1] Enqueue lightweight queue and run listener events in `core/src/main/java/jenkins/webhooks/WebhookTracking.java` and serialize updates outside queue locks, reconciling restart matches, untouched and uncertain intents, cancellation and terminal results per data-model.md Target and callback.
- [ ] T022 [US1] Expose transient Job action, Read checks, crumb-protected configuration POSTs, safe errors and no-store one-time responses in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` per Job and CLI contract.
- [ ] T023 [US1] Render owner-first settings, audit, stable URL, event selection, management controls, Copy and basic arrival decisions in `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` with localized labels in `core/src/main/resources/jenkins/webhooks/Messages.properties`

## Phase 4 — User Story 2 — Route work across services (P1)

Route each delivery to eligible jobs using current owner rights.

**Checkpoint** Send main to four jobs, then a feature ref and two ENV overrides. Verify distinct starts, defaults, unchanged owner and an explained mismatch.

### Scenario and contract tests

- [ ] T024 [P] [US2] Cover preset paths, GitLab merge requests, glob boundaries, missing values, duplicate query keys and Unicode limits in `core/src/test/java/jenkins/webhooks/WebhookRoutingTest.java`
- [ ] T025 [P] [US2] Exercise repeated names, partial denials, target validation, teammate edits and equal-body distinct deliveries in `test/src/test/java/jenkins/webhooks/WebhookFanoutTest.java`
### Implementation

- [ ] T026 [P] [US2] Implement restricted path walker, preset defaults, null omission, stringification, query overlay and character-safe truncation reserving callback_url in `core/src/main/java/jenkins/webhooks/WebhookMappings.java` per Receiver contract.
- [ ] T027 [P] [US2] Implement nonrecursive whole-ref glob and actual versus expected event and ref diagnostics in `core/src/main/java/jenkins/webhooks/WebhookFilters.java`
- [ ] T028 [US2] Wire path and duplicate-name validation, distinct authorized targets and editable defaults into `core/src/main/java/jenkins/webhooks/HookService.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`
- [ ] T029 [US2] Reject ambiguous queries before admission in `core/src/main/java/jenkins/webhooks/WebhookReceiver.java` and use snapshots for filters, mappings and per-target dispatch in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` applying createValue, isValid, defaults and undeclared-name removal independently, recording partial skips or rejection if none start.

## Phase 5 — User Story 3 — Diagnose and retry (P2)

Share permission-filtered history and replay across interfaces.

**Checkpoint** Compare reader UI and depth=1 after restart. Retry a failed authenticated delivery under changed rules and deny rejected evidence or missing actor rights without starts.

### Scenario and contract tests

- [ ] T030 [P] [US3] Check escaped content, masking, hidden jobs, exported arrays, POST permissions, linked concurrent retries and restart in `test/src/test/java/jenkins/webhooks/WebhookHistoryTest.java`
- [ ] T031 [P] [US3] Check four commands with CLICommandInvoker including ambiguity, secret output and denied operations in `test/src/test/java/jenkins/webhooks/WebhookCliTest.java`
### Implementation

- [ ] T032 [P] [US3] Build newest-first Read-filtered DTOs excluding protected snapshots and inaccessible links in `core/src/main/java/jenkins/webhooks/WebhookViews.java`
- [ ] T033 [P] [US3] Implement server-side replay from authenticated evidence with current enabled rules, Read and all-target actor Build checks, separate owner checks and collision-safe linked allocation under lock in `core/src/main/java/jenkins/webhooks/WebhookReplay.java` See [data-model.md](data-model.md) for `Delivery.retrySuffix`.
- [ ] T034 [US3] Expose both JSON listings and arrival-specific redelivery POST in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and render side-by-side inert evidence, inputs, decisions, links and explained eligibility in `core/src/main/resources/jenkins/webhooks/WebhooksAction/deliveries.jelly`
- [ ] T035 [P] [US3] Implement safe list and silent delete in `core/src/main/java/hudson/cli/ListWebhooksCommand.java` and `core/src/main/java/hudson/cli/DeleteWebhookCommand.java`
- [ ] T036 [P] [US3] Implement preset-default creation and unambiguous replay with contract stdout and safe nonzero errors in `core/src/main/java/hudson/cli/CreateWebhookCommand.java` and `core/src/main/java/hudson/cli/RedeliverWebhookCommand.java`

## Phase 6 — User Story 4 — Receive the final result (P2)

Report one logical combined result after all accepted targets settle.

**Checkpoint** Delay a failure after a success. Verify silence until settlement, identical FAILURE posts on 503 then 200, visible attempts and no repeated builds.

### Scenario and contract tests

- [ ] T037 [P] [US4] Verify completion JSON, precedence, no-start suppression, cancellation, timeouts, retries, eviction and interrupted sends in `test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java`
- [ ] T038 [P] [US4] Test connection-time address enforcement, proxy trust, denied destinations and redirect limits in `core/src/test/java/jenkins/webhooks/WebhookDestinationTest.java`
### Implementation

- [ ] T039 [P] [US4] Enforce exact approved HTTPS destinations and explicit internal ranges at connection or trusted egress, failing closed on every hop in `core/src/main/java/jenkins/webhooks/WebhookDestination.java`
- [ ] T040 [P] [US4] Resolve query, mapping then fallback without falling through invalid choices, combine Jenkins results and atomically freeze contract JSON only for settled accepted work with a destination in `core/src/main/java/jenkins/webhooks/WebhookCompletion.java` See [data-model.md](data-model.md) for `Callback.destination`, `Callback.payload`, `Callback.logicalKey`.
- [ ] T041 [US4] Implement proxy-aware POST with arrival Idempotency-Key, isolated headers, manual approved 307/308 hops and whole-attempt timeout in `core/src/main/java/jenkins/webhooks/WebhookClient.java` per Completion POST contract.
- [ ] T042 [US4] Schedule durable sends separately from dispatch with 1/5/30 second retry delays for contract failures, restart budget recovery and sanitized outcomes in `core/src/main/java/jenkins/webhooks/WebhookNotifications.java` See [data-model.md](data-model.md) for `Callback.state`, `Callback.attemptNumber`, `Callback.dueTime`, `Callback.status`, `Callback.elapsedMilliseconds`, `Callback.safeError`, `Callback.excerpt`.
- [ ] T043 [US4] Connect settlement and pin release in `core/src/main/java/jenkins/webhooks/WebhookTracking.java` and expose fallback editing and reader-safe outcomes via `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` `core/src/main/java/jenkins/webhooks/WebhookViews.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/deliveries.jelly`

## Phase 7 — User Story 5 — Migrate and operate hooks (P3)

Convert legacy triggers and control controller-wide behavior.

**Checkpoint** Exercise both callers, lower retention to two per hook and restart disabled. Verify existing runs and callbacks settle while new work stops.

### Scenario tests

- [ ] T044 [P] [US5] Verify conversion permissions, encrypted reuse and unchanged legacy calls in `test/src/test/java/jenkins/webhooks/WebhookConversionTest.java`
- [ ] T045 [P] [US5] Check Administer restrictions, live settings, isolated retention, disabled restart and metric accuracy in `test/src/test/java/jenkins/webhooks/WebhookOperationsTest.java`
### Implementation

- [ ] T046 [P] [US5] Add Configure-only conversion POST using getEncryptedToken and acting owner without disclosure or legacy mutation in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly`
- [ ] T047 [P] [US5] Expose validated System settings and destination approvals in `core/src/main/resources/jenkins/webhooks/WebhookConfiguration/config.jelly` and apply worker, retention and timeout changes through `core/src/main/java/jenkins/webhooks/WebhookConfiguration.java`
- [ ] T048 [US5] Apply enabled checks to action visibility, receiver, CLI, admission, dispatch and replay through `core/src/main/java/jenkins/webhooks/WebhookConfiguration.java` retaining tracking and pending callbacks.
- [ ] T049 [US5] Instrument rolling outcome counts, acceptance and start histograms, pending gauge and logical callback success fraction in `core/src/main/java/jenkins/webhooks/WebhookMetrics.java` with administrator-only access and no job or delivery labels.
- [ ] T050 [US5] Document migration, legacy compatibility through at least 2028 LTS, signing and placeholder Generic curl in `war/src/main/webapp/help/project-config/triggerRemotely.html` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/help.jelly`

## Phase 8 — Polish and cross-cutting concerns

Verify release readiness without introducing runtime dependencies.

**Checkpoint** Record measured results and distinguish external release follow-up from local checks.

- [ ] T051 [P] Run Maven suites, WAR smoke and frontend checks per `specs/001-inbound-webhook-triggers/quickstart.md` on JDK 21 and 25, including plugin-equipped DSL, CasC, Pipeline restart identity and Graph View cause verification with Pipeline UX.
- [ ] T052 [P] Exercise ten-minute 50/s load, p99 ≤200 ms, saturation recovery, storage cleanup and queue lock timing in `test/src/test/java/jenkins/webhooks/WebhookLoadTest.java` per quickstart.md.
- [ ] T053 Record SC-01 through SC-05 evidence and outstanding partner, beta and post-LTS measurement dates in `specs/001-inbound-webhook-triggers/quickstart.md` against the specified baselines.

## Dependencies & execution order

```text
Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Polish
```

This is the recommended integration order. US2 extends US1 scheduling. US3 needs US2 for all-target authorization. US4 processing can start after US2, with T043 waiting for US3 views. US5 conversion can start after US1, while shutdown and metrics checks require replay and callbacks. Serialize changes to shared action and view files. Complete each phase checkpoint before advancing the integrated build.

## Parallel examples by story

| Story | Independent tasks once prerequisites are ready |
|---|---|
| US1 | Run T009–T011 together, then pair T015 with T016 after indexing. |
| US2 | Pair T024 with T025, then T026 with T027. |
| US3 | Pair T030 with T031, then T032 with T033. Split CLI files between T035 and T036 after T034. |
| US4 | Pair T037 with T038, then T039 with T040 before HTTP integration. |
| US5 | Pair T044 with T045, then T046 with T047. |

## Implementation strategy

Deliver T001–T023 first as the single-job MVP. Demonstrate signed admission, restart-safe deduplication and owner execution before adding routing. Complete both P1 stories before expanding diagnostics and notifications. Integrate operations last and run T051 and T052 on isolated controllers before consolidating evidence. Keep partner and longitudinal outcomes open until measured.

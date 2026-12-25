---
description: "Implementation tasks for job-owned inbound webhooks in Jenkins core"
---

# Tasks: Inbound Webhook Triggers

Use [the specification](spec.md) for acceptance criteria, [the plan](plan.md) and [research](research.md) for integration decisions, [the contract](contracts/webhooks.md) for wire behavior, and [the data model](data-model.md) for persistence rules. Paths are repository-relative. New class names below designate planned files. Model citations use the record and field wording from the model table.

## Phase 1 — Setup

- [X] T001 Verify the existing core, war and test reactor entry points in `pom.xml` against the JDK/Maven prerequisites and quick build in `specs/001-inbound-webhook-triggers/quickstart.md`. Use the existing core libraries and test harness.

## Phase 2 — Foundation

- [X] T002 [P] Implement the XStream-compatible job property and records in `core/src/main/java/jenkins/webhooks/WebhookJobProperty.java`, including older jobs with an absent property. [data-model.md](data-model.md) defines `Webhook job property.one per job`, `Webhook job property.Ordered hooks`, `Webhook job property.audit entries`. [data-model.md](data-model.md) defines `Hook.random UUID`, `Hook.Job association`, `Hook.name`, `Hook.preset`, `Hook.encrypted Secret`, `Hook.selected events`, `Hook.optional ref glob`, `Hook.ordered name/path mappings`, `Hook.distinct additional job full names`, `Hook.optional callback destination`, `Hook.enabled`, `Hook.owner user ID`, `Hook.creation and last-edit actors/times`, `Hook.revision`. [data-model.md](data-model.md) defines `Audit entry.Hook ID`, `Audit entry.time`, `Audit entry.actor`, `Audit entry.operation`, `Audit entry.changed field names`.
- [X] T003 [P] Implement positive setting validation, startup feature flag and administrator-only configuration in `core/src/main/java/jenkins/webhooks/WebhookConfiguration.java` and `core/src/main/resources/jenkins/webhooks/WebhookConfiguration/config.jelly`. Include approved callback destinations. [data-model.md](data-model.md) defines `Controller settings.Workers`, `Controller settings.history`, `Controller settings.timeout`.
- [X] T004 [P] Implement recoverable group-committed batches, encrypted restricted blobs written before journal references, torn-tail recovery, orphan collection and forced atomic checkpoint replacement under JENKINS_HOME/webhooks in `core/src/main/java/jenkins/webhooks/WebhookJournal.java`. [data-model.md](data-model.md) defines `Request evidence.keyed by attempt`, `Request evidence.Original query`, `Request evidence.bounded raw bytes`, `Request evidence.content type`, `Request evidence.diagnostic headers`, `Request evidence.authentication verdict`.
- [X] T005 Implement transactional admission and retention in `core/src/main/java/jenkins/webhooks/AdmissionStore.java`. Serialize capacity reservation, authenticated claims and independent duplicate rows, release capacity on durable dispatch disposition, retain evidence and claims through active or linked work and eviction, rebuild indexes on recovery. [data-model.md](data-model.md) defines `Controller settings.pending dispatches`. [data-model.md](data-model.md) defines `Admission index.hook UUID`, `Admission index.sender ID`, `Admission index.Reference authenticated original`, `Admission index.count of live/retained authenticated attempts`. [data-model.md](data-model.md) defines `Attempt.internal unique sequence within hook`, `Attempt.Display delivery ID`, `Attempt.optional original attempt key`, `Attempt.authenticated flag`, `Attempt.source address`, `Attempt.timestamp`, `Attempt.provider`, `Attempt.raw-input reference`, `Attempt.event/ref`, `Attempt.processing revision`, `Attempt.mapped values`, `Attempt.target decisions`, `Attempt.outcome/reason`, `Attempt.callback reference`, `Attempt.observed filter operand and pattern`.
- [X] T006 Implement serialized, atomic property and audit mutations and UUID lookup in `core/src/main/java/jenkins/webhooks/HookRegistry.java`. Enforce hook limits, Configure, editor Build on added targets, self-transfer, rotation, one-time generation and GitLab token entry. Rebuild before receipt, handle rename, copy with fresh identities/secrets, and deletion with cancellation of unscheduled work.
- [X] T007 Apply the same transition validation before live mutation via `core/src/main/java/hudson/model/AbstractItem.java`, `core/src/main/java/hudson/model/Job.java` and creation/copy paths in `core/src/main/java/hudson/model/ItemGroupMixIn.java` as applicable. Preserve unrelated form saves and authorized same-job XML round trips. Reject forged owner, audit, ID and secret changes atomically for config.xml, update-job and plugin callers.

## Phase 3 — US1 Build once for a matching push (P1, MVP)

**Goal and independent check.** Configure a GitHub hook on a job, submit the same signed main push concurrently and again after restart. Verify a durable 202 for each, one build with the specified cause and separate duplicate rows. A dev push shows the ref and unmatched pattern.

- [X] T008 [P] [US1] Encode the receipt status, Allow header, raw proof, preset fixtures, chunked overflow, disabled hook, saturation and rejected-ID reuse cases from contracts/webhooks.md in `test/src/test/java/jenkins/webhooks/WebhookReceiptTest.java`.
- [X] T009 [P] [US1] Exercise concurrent duplicate receipt and crash at durable accept, enqueue, claim and run-start boundaries, cancellation, restart and owner deletion in `test/src/test/java/jenkins/webhooks/WebhookRecoveryTest.java`. Assert build counts, safe resumption and explicit interrupted dispositions.
- [X] T010 [US1] Implement all four provider adapters, constant-time proof checks, supported media, event/ID/ref extraction, preset selectors and whole-ref glob validation in `core/src/main/java/jenkins/webhooks/WebhookPreset.java`. Use exact bytes for authentication before UTF-8 JSON or GitHub form decoding.
- [X] T011 [US1] Wire sessionless bounded POST, canonical crumb exclusion, trusted source address, durable 202 and all contract error paths to admission in `core/src/main/java/jenkins/webhooks/WebhookReceiver.java`. Gate unknown hooks and disabled feature before receipt.
- [X] T012 [US1] Implement persistent bounded worker dispatch in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java`. Pause/resume backlog with feature flag, evaluate current enabled/event/ref settings and persist reasons and stable target intents before scheduling the hook job. [data-model.md](data-model.md) defines `Target intent.attempt key`, `Target intent.resolved target`, `Target intent.Configured name`, `Target intent.resolved job`, `Target intent.owner and optional retry actor IDs`, `Target intent.effective typed parameters`, `Target intent.target decision/reason`, `Target intent.queue ID`, `Target intent.execution claim`, `Target intent.run ID/number/URL`, `Target intent.result`.
- [X] T013 [US1] Carry an intent-keyed QueueAction and plain-text webhook cause through `core/src/main/java/jenkins/webhooks/WebhookQueueAction.java` and `core/src/main/java/hudson/model/Queue.java`. Prevent unrelated coalescing, bind marked work to the current authorized owner before other authenticators, fail closed and preserve unmarked queue behavior.
- [X] T014 [US1] Integrate pre-user-code durable execution claims outside the queue lock via `core/src/main/java/hudson/model/Executor.java` and `core/src/main/java/jenkins/webhooks/WebhookRunTracker.java`. Bind claim to run externalizable ID, reconcile queue/run/claims before redispatch, resume only the same run, recover eligible absent unclaimed intents, and track cancellation, lost executables, started runs and terminal results after job/hook changes.
- [X] T015 [US1] Expose a feature-gated TransientActionFactory for all readable jobs, Configure-only crumb-protected lifecycle actions, owner-first settings, one-time secret copy with no-store, preset filters and basic attempt rows with filter diagnostics through `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`. Use the shared registry and localized strings.

## Phase 4 — US2 Dispatch a parameterized build across services (P1)

**Goal and independent check.** Have a second configurer add a target with different declared parameters. Submit one signed body with a query override. Verify distinct jobs run as the original owner with their own converted parameters. Revoke Build on one and check the readable partial outcome.

- [X] T016 [P] [US2] Cover all supported path forms, query precedence, missing/null, compound and multibyte values in `core/src/test/java/jenkins/webhooks/WebhookMappingTest.java`.
- [X] T017 [P] [US2] Exercise fan-out, defaults, conversion failures, owner and downstream identity, target permission changes and reader visibility in `test/src/test/java/jenkins/webhooks/WebhookFanoutTest.java`.
- [X] T018 [US2] Implement save-time path validation, editable provider defaults, independent query decoding and per-definition conversion per contract in `core/src/main/java/jenkins/webhooks/WebhookMapping.java`. Exclude callback_url from ParametersAction. Wire validation into `core/src/main/java/jenkins/webhooks/HookRegistry.java`.
- [X] T019 [US2] Add mapping and full-name target controls to `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`; persist through the registry. Extend `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` to resolve distinct targets, freeze decisions and effective parameters, submit eligible targets via ParameterizedJobMixIn, and record partial and zero-start outcomes with permission-filtered reasons.
- [X] T020 [US2] Propagate and recheck the marked owner authority at execution, credential use and run-derived scheduling boundaries in `core/src/main/java/jenkins/webhooks/WebhookQueueAction.java` and `core/src/main/java/jenkins/model/ParameterizedJobMixIn.java`. Cover downstream jobs and fail closed when the principal or required permission disappears.

## Phase 5 — US3 Diagnose and retry a delivery (P2)

**Goal and independent check.** As a reader, inspect masked evidence and permitted build links. Redeliver an authenticated attempt after changing settings. Verify a linked new attempt with current permissions and unchanged original, and that rejected rows cannot be replayed.

- [X] T021 [P] [US3] Assert both JSON export paths, masked UI/API detail, per-target Read and crumb-protected redelivery in `test/src/test/java/jenkins/webhooks/WebhookHistoryTest.java`.
- [X] T022 [P] [US3] Exercise the four CLI contracts, one-time create output, permissions, ambiguous delivery IDs and repeated attempts in `test/src/test/java/jenkins/webhooks/WebhookCliTest.java`.
- [X] T023 [US3] Build explicit permission-filtered DTOs and expandable delivery/audit views in `core/src/main/java/jenkins/webhooks/WebhookHistory.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`. Implement both contract API paths, bounded newest history, effective parameters, callback outcome and readable links. Mask credentials, cookies and sensitive fields across views/exports and expose safe diagnostics only for rejected requests.
- [X] T024 [US3] Add transactional replay allocation in `core/src/main/java/jenkins/webhooks/AdmissionStore.java` and the reader-visible POST action in `core/src/main/java/jenkins/webhooks/WebhooksAction.java`. Allocate collision-free original-rN and link atomically, reuse authenticated evidence, reevaluate current configuration and require initiator and owner Build at each target through dispatch/execution.
- [X] T025 [US3] Implement `core/src/main/java/hudson/cli/ListWebhooksCommand.java`, `core/src/main/java/hudson/cli/CreateWebhookCommand.java`, `core/src/main/java/hudson/cli/DeleteWebhookCommand.java` and `core/src/main/java/hudson/cli/RedeliverWebhookCommand.java` using the shared services, permission checks and outputs in contracts/webhooks.md. Resolve repeated IDs to authenticated originals and reject cross-hook ambiguity.

## Phase 6 — US4 Return a deploy request’s result (P2)

**Goal and independent check.** Hold one of two builds open while the other finishes. Have an approved portal return 503 then 200. Verify one stable logical report after both finish, the worst result, final diagnostics and unchanged build counts.

- [X] T026 [P] [US4] Test report shape, readiness, zero starts, cancellation and restart around transmission in `test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java`.
- [X] T027 [P] [US4] Verify destination precedence, proxy enforcement, redirects, deadlines, retry timing and multibyte masked excerpts in `core/src/test/java/jenkins/webhooks/CallbackTransportTest.java`.
- [X] T028 [US4] Persist one stable report per eligible attempt in `core/src/main/java/jenkins/webhooks/CallbackOutbox.java` after scheduling resolves and every started run terminates. Select query, mapped or configured destination, support Generic default mapping and omit absent destinations and zero starts. [data-model.md](data-model.md) defines `Callback outbox.unique attempt key`, `Callback outbox.Chosen destination`, `Callback outbox.stable serialized report`, `Callback outbox.attempt count`, `Callback outbox.next attempt time`, `Callback outbox.final status/error`, `Callback outbox.latency`, `Callback outbox.bounded masked response excerpt`.
- [X] T029 [US4] Implement independent restartable delivery in `core/src/main/java/jenkins/webhooks/CallbackTransport.java`. Use Jenkins proxy-aware client, enforce approved HTTP(S) destinations at connection and every manual redirect including proxy resolution, apply contract redirect/deadline limits and persist retries and final masked outcome for history. Wire optional hook default into `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`.

## Phase 7 — US5 Convert an existing remote trigger (P3)

**Goal and independent check.** Convert as a configurer, sign a Generic delivery with the original token, invoke the existing remote trigger and check both builds and the converter’s audit entry.

- [X] T030 [P] [US5] Add conversion ownership, authorization, encrypted token preservation and both-route acceptance cases to `test/src/test/java/hudson/model/BuildAuthorizationTokenMigrationTest.java`.
- [X] T031 [P] [US5] Update remote-trigger guidance in `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly` and linked legacy help/usage references to explain migration and continued legacy support through at least the 2028 LTS.
- [X] T032 [US5] Add a token-job-only Convert to webhook action in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`. Use BuildAuthorizationToken.getEncryptedToken and the shared creation transaction to persist a Generic hook and audit the converter, preserving the original route.

## Phase 8 — Polish and cross-cutting verification

- [X] T033 [P] Export administrator-visible rolling outcome counts per minute, receipt-to-commit latency, pending depth, acceptance-to-start latency and callback success fraction in `core/src/main/java/jenkins/webhooks/WebhookDiagnostics.java`. Keep instrumentation outside the queue lock.
- [X] T034 [P] Add localized help including a Generic curl example with placeholder secret and Bitbucket Data Center guidance in `core/src/main/resources/jenkins/webhooks/WebhooksAction/help.jelly` and `core/src/main/resources/jenkins/webhooks/Messages.properties`.
- [ ] T035 Run the core/module tests and all functional, restart, import and separate plugin compatibility trials in `specs/001-inbound-webhook-triggers/quickstart.md` on the supported JDKs. Verify Pipeline continuation, credential/downstream identity, Graph View cause with Pipeline UX, DSL/CasC round trips and reader diagnosis.
- [ ] T036 Execute the ten-minute load trial in `specs/001-inbound-webhook-triggers/quickstart.md`, check SC-001–004 including durable IDs, partner push-to-start times and comparative queue-lock profiling. Track the freeze, weekly and LTS milestones in `specs/001-inbound-webhook-triggers/plan.md`; capture pre-LTS ticket and legacy-job baselines and schedule SC-005 measurements at six months and one year.

## Dependencies and parallel execution

Setup → foundation → US1. US2 extends US1 scheduling. US3 extends US1 history and uses US2 target authorization for replay. US4 uses US2 multi-target completion and integrates its result into US3 history. US5 needs only US1 configuration and receipt. Serialize edits to the shared action and Jelly view. Finish with Phase 8 after all five checkpoints.

| Story | Parallel example |
|---|---|
| US1 | Write receipt-contract fixtures alongside the restart harness cases. |
| US2 | Write mapping unit cases alongside fan-out integration cases. |
| US3 | Write HTTP/UI assertions alongside CLI cases. |
| US4 | Write outbox readiness cases alongside transport policy cases. |
| US5 | Write migration tests alongside the legacy help update. |

## Implementation strategy

Deliver setup, foundation and US1 as the MVP. Validate the matching, duplicate and filtered push paths before adding fan-out. Add US2 through US5 incrementally, exercising each independent check and retaining earlier acceptance cases. Use the separate compatibility controller and load trial as release gates.

## Implementation verification

- T035 remains open for Pipeline UX team review. Local trials verified Graph View, resumed Pipeline execution, credential and downstream identity, and Job DSL/CasC round trips. The full reactor also exposed an icon whitespace assertion reproducible on the unmodified repository.
- T036 remains open. The final-format controller accounted for every acknowledgment after restart, with zero repeated builds. Sender p99 exceeded 200 ms. Design-partner timing, reader acceptance and the pre-LTS support and legacy-job baselines require participating installations. Measurements and follow-up dates are recorded in [plan.md](plan.md).

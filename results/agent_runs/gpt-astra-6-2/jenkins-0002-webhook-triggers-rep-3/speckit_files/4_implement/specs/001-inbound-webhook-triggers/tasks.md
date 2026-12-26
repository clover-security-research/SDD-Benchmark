---
description: "Implementation tasks for inbound webhook triggers in Jenkins core"
---

# Tasks: Inbound Webhook Triggers

Use [the plan](plan.md), [specification](spec.md), [research decisions](research.md), [data model](data-model.md), [delivery contract](contracts/delivery.md), [management contract](contracts/management.md) and [acceptance guide](quickstart.md). Paths below are repository-relative. Within each story, write its contract and acceptance tests first and observe the missing behavior before implementing it.

## Phase 1: Setup

- [X] T001 Establish the JDK 21 and Maven 3.9.6+ reactor baseline using `pom.xml`, `core/pom.xml` and `test/pom.xml`. Confirm core unit and Jenkins harness test discovery and use existing core dependencies throughout.

## Phase 2: Foundational prerequisites

- [X] T002 [P] Define the symbol-named data-bound job property and repeatable descriptors in `core/src/main/java/jenkins/webhooks/WebhookProperty.java`, including old jobs with no property. Implement data-model.md fields Hook.UUID, Hook.name, Hook.enabled, Hook.preset, Hook.Jenkins Secret, Hook.allowed events, Hook.ref glob, Hook.ordered name/path mappings, Hook.secondary full names, Hook.callback fallback, Hook.approved destinations/paths/target scope, Hook.creator, Hook.creation time, Hook.owner, Hook.version, Hook.last editor and Hook.edit time.
- [X] T003 [P] Implement persisted defaults, validation, Overall/Administer configuration and the default-on JVM switch in `core/src/main/java/jenkins/webhooks/WebhookConfiguration.java` and `core/src/main/resources/jenkins/webhooks/WebhookConfiguration/config.jelly` per data-model.md fields Controller settings.worker count, Controller settings.history limit and Controller settings.callback timeout.
- [X] T004 [P] Implement journal framing, single-writer group commit, atomic checkpoint replacement and committed-frame restart scanning in `core/src/main/java/jenkins/webhooks/WebhookJournal.java`. Keep protected files under controller home, pin live references through compaction and expose durable completion to callers.
- [X] T005 Implement per-job serialized actor-aware mutations in `core/src/main/java/jenkins/webhooks/HookManagement.java`. Enforce hook limit, action permissions, current build scope and owner-authorized parameter/destination scope. Generate and rotate protected secrets, accept write-only GitLab tokens, preserve ownership on edits and keep job-scoped deletion history. Persist data-model.md fields Audit.hook, Audit.sequence, Audit.action, Audit.time, Audit.actor and Audit.changed field names.
- [X] T006 Stage and authorize config diffs before live mutation in `core/src/main/java/hudson/model/AbstractItem.java`, `core/src/main/java/hudson/model/Job.java` and `core/src/main/java/jenkins/webhooks/HookManagement.java`. Cover creation, XML update, direct property replacement, provisioning and copy. Preserve authorized same-job metadata, apply extended-read redaction, reject forged identities and assign fresh IDs/secrets on copy. Maintain the UUID index on load, rename, move and delete, revoke pending work on deletion and defer cleanup until users release files.

## Phase 3: US1 — Build the revision a provider delivered (P1, MVP)

**Independent test.** Send simultaneous matching signed pushes with the same ID. Verify one build at the mapped revision and a distinct duplicate history entry. Send identical bodies with fresh IDs and distinct approved ENV query values and inspect both builds.

- [X] T007 [P] [US1] Cover all four provider rows, signed form bytes, missing or ambiguous credentials, unsupported methods/media, malformed and oversized chunked input, disabled/rejected ordering and admission responses from contracts/delivery.md in `test/src/test/java/jenkins/webhooks/ReceiptTest.java`.
- [X] T008 [P] [US1] Exercise the independent test, concurrent claims, restart before/after flush, queue insertion and durable start, cancellation and deleted runs in `test/src/test/java/jenkins/webhooks/DispatchRecoveryTest.java`. Assert durable admission and exactly one execution per accepted primary even with occupied executors.
- [X] T009 [P] [US1] Implement preset authentication over original bytes, constant-time JCA credential checks, event/ID/ref extraction, JSON and GitHub form decoding in `core/src/main/java/jenkins/webhooks/WebhookPreset.java` following contracts/delivery.md.
- [X] T010 [P] [US1] Implement compiled safe path traversal, whole-ref glob, event selection, preset mappings and approved query precedence in `core/src/main/java/jenkins/webhooks/WebhookMappings.java`. Handle missing paths/refs, repeated inputs, container conversion, UTF-8 limits and reserved callback_url according to contracts/delivery.md.
- [X] T011 [US1] Persist sanitized evidence and separately encrypted replay input in `core/src/main/java/jenkins/webhooks/DeliveryEvidence.java` per data-model.md fields Evidence.attempt UUID, Evidence.ordered multi-value headers/query, Evidence.bounded original payload, Evidence.content type, Evidence.selected normalized values, Evidence.effective target parameters and Evidence.policy for sensitive fields. Exclude credential headers and cookies before storage.
- [X] T012 [US1] Atomically admit attempts, claims, evidence, configuration snapshot and pending work in `core/src/main/java/jenkins/webhooks/DeliveryStore.java`. Implement data-model.md fields Delivery.internal attempt UUID, Delivery.hook UUID, Delivery.receipt instant, Delivery.source IP, Delivery.displayed provider/generated ID, Delivery.authenticated flag, Delivery.accepted-original pointer, Delivery.receipt configuration version, Delivery.event/ref, Delivery.decision and Delivery.reason. Allocate collision-safe public IDs including reserved replay suffixes, classify disabled/duplicate/rejected, enforce the global backlog, restore claims before opening ingress and pin active/retained claims during eviction.
- [X] T013 [US1] Expose only canonical POST receipt through `core/src/main/java/jenkins/webhooks/WebhookReceiver.java` and `core/src/main/java/jenkins/webhooks/WebhookCrumbExclusion.java`. Bound stream reads before decoding, separate raw query and entity, use servlet remote address, check switch and implement every contract response including Retry-After and 202 with attempt ID after durable flush.
- [X] T014 [US1] Dispatch pending work asynchronously in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` using receipt-time filters/mappings and current owner realm identity and primary Build Now authority. Apply declared parameter conversions, validation and defaults. Persist filtered, failed or triggered decisions and release backlog on dispatch closure. Suspend work while globally disabled and reauthorize on resume.
- [X] T015 [US1] Persist intent before scheduleBuild2, isolate deliveries from queue folding, and bind trusted queue items to owner before other authenticators in `core/src/main/java/jenkins/webhooks/WebhookQueueAction.java` and `core/src/main/java/hudson/model/Queue.java`. Implement data-model.md fields Dispatch intent.attempt, Dispatch intent.target, Dispatch intent.stable target correlation key, Dispatch intent.full name, Dispatch intent.primary flag, Dispatch intent.identity at dispatch, Dispatch intent.effective parameters and Dispatch intent.intent status. Fail closed if the owner disappears.
- [X] T016 [US1] Implement queue/run listeners, localized hook/name, delivery and IP cause, durable pre-execution start barrier and token reconciliation in `core/src/main/java/jenkins/webhooks/WebhookRunTracking.java` and `core/src/main/java/jenkins/webhooks/WebhookCause.java`. Record data-model.md fields Dispatch intent.queue ID, Dispatch intent.run external ID, Dispatch intent.build number, Dispatch intent.URL and Dispatch intent.terminal Jenkins Result. Serialize recovery per intent after queue/run loading, respect cancellation and durable start proof after deletion, and keep journal I/O outside queue locks.
- [X] T017 [US1] Provide a transient Webhooks action for every readable Job, preset configuration, receipt URL, one-time no-store secret copy and newest-first reader-safe attempt summaries in `core/src/main/java/jenkins/webhooks/WebhookAction.java` and `core/src/main/resources/jenkins/webhooks/WebhookAction/index.jelly`. Enforce switch, ordinary POST/crumb and permission checks server-side. Expose reader-scoped hook listing at webhooks/api/json.

## Phase 4: US2 — Maintain a team's multi-job hook (P1)

**Independent test.** Configure four targets including a repeated name, edit as a teammate and send an event. Verify one build per permitted job with its own parameters and the original owner. Transfer ownership explicitly and repeat. Revoke secondary then primary authority and inspect partial and zero-build outcomes.

- [X] T018 [P] [US2] Cover fan-out, target-specific binding/refusal, owner identity, transfer, authorization loss and restart mid-dispatch in `test/src/test/java/jenkins/webhooks/FanoutTest.java`.
- [X] T019 [P] [US2] Exercise management contract permissions, simultaneous creates at the limit, CLI and authorized/invalid XML and provisioning round trips in `test/src/test/java/jenkins/webhooks/HookManagementTest.java`; assert rollback and safe secret output.
- [X] T020 [US2] Extend `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` to freeze ordered unique targets, gate the entire dispatch on primary authority, independently authorize, bind and schedule each secondary, and persist partial/zero-build reasons using the per-target recovery path.
- [X] T021 [P] [US2] Expose team edit, enable/disable, rotate, delete, Take ownership, approved scope and reader-visible actor/time/changed-field audit through `core/src/main/java/jenkins/webhooks/WebhookAction.java` and `core/src/main/resources/jenkins/webhooks/WebhookAction/configure.jelly` using HookManagement and management contract error/visibility rules.
- [X] T022 [P] [US2] Implement management contract list, create and delete commands delegating to the shared service in `core/src/main/java/hudson/cli/ListWebhooksCommand.java`, `core/src/main/java/hudson/cli/CreateWebhookCommand.java` and `core/src/main/java/hudson/cli/DeleteWebhookCommand.java`. Apply switch, caller scope and one-time stdout secret handling.

## Phase 5: US3 — Diagnose and repeat a delivery (P2)

**Independent test.** As a reader explain a filtered push from its received ref and expected glob. As a builder replay an authenticated original after changing the job. Verify fresh linked ID, current parameters, new build and unchanged original.

- [X] T023 [P] [US3] Compare HTML and depth/tree REST output for sensitive source values, hidden jobs, ordered evidence, unsafe content and filtered reasons in `test/src/test/java/jenkins/webhooks/DeliveryDisclosureTest.java`.
- [X] T024 [P] [US3] Exercise authenticated POST/UI/CLI replay, ambiguous CLI selection, simultaneous replay IDs, disabled state, rejected sources and caller/owner permission loss in `test/src/test/java/jenkins/webhooks/RedeliveryTest.java`.
- [X] T025 [US3] Implement shared reader projection in `core/src/main/java/jenkins/webhooks/DeliveryView.java` using receipt-time and current sensitivity policy. Preserve safe original ordering/representation, mark protected values, suppress unsafe content and hidden-target details, and include visible parameter sources, build links and outcomes.
- [X] T026 [US3] Expose projected delivery list/detail and depth=1 API at the job-scoped management routes in `core/src/main/java/jenkins/webhooks/WebhookAction.java` and `core/src/main/resources/jenkins/webhooks/WebhookAction/deliveries.jelly`. Render inert localized evidence, filter explanations and a permission-checked Redeliver control.
- [X] T027 [US3] Implement atomic authenticated-source replay in `core/src/main/java/jenkins/webhooks/DeliveryStore.java` and `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` per data-model.md fields Delivery.replay parent and Delivery.replay sequence. Pin source during copy, reserve original-r<n>, snapshot current configuration and enforce both owner and invoker scope at acceptance and dispatch.
- [X] T028 [US3] Connect the crumb-protected POST returning 202 and hook-qualified/unqualified CLI lookup to replay in `core/src/main/java/jenkins/webhooks/WebhookAction.java` and `core/src/main/java/hudson/cli/RedeliverWebhookCommand.java`. Return the fresh ID and require qualification for ambiguous IDs.

## Phase 6: US4 — Receive a deploy request's result (P2)

**Independent test.** Start two jobs with different completion times and results. Have the selected recorder return 503 then 200. Verify no early POST, identical payload/ID on retry, overall FAILURE and redacted status, latency and preview in history.

- [X] T029 [P] [US4] Exercise the result contract, cancellation, zero builds, delayed completion, retry deadlines and restart around callback acknowledgement in `test/src/test/java/jenkins/webhooks/ResultNotificationTest.java`.
- [X] T030 [P] [US4] Cover selection precedence, invalid/overlong destinations, scope, redirects, timeouts and unsafe reflected response evidence in `core/src/test/java/jenkins/webhooks/CallbackPolicyTest.java`.
- [X] T031 [P] [US4] Implement destination selection and authorization in `core/src/main/java/jenkins/webhooks/CallbackPolicy.java` per contracts/delivery.md, including Generic default mapping, normalized path boundaries, administrator-trusted origins, direct-address or controlled proxy enforcement and full result-job scope per hop.
- [X] T032 [P] [US4] Freeze one notification after dispatch closes and all scheduled targets settle in `core/src/main/java/jenkins/webhooks/ResultNotification.java`. Omit zero-build or absent-destination notifications and aggregate actual builds with worst Jenkins Result. Implement data-model.md fields Notification.attempt, Notification.frozen logical callback ID, Notification.selected destination, Notification.authorized target scope and Notification.immutable result payload.
- [X] T033 [US4] Implement proxy-aware bounded POST, per-hop reauthorization, fresh headers, five-hop/cycle limits, whole-attempt deadline and durable retry scheduling in `core/src/main/java/jenkins/webhooks/CallbackSender.java`. Persist data-model.md fields Notification.attempt count, Notification.next retry, Notification.start/finish, Notification.redacted response preview, Notification.status/error and Notification.latency. Follow contract retry classes/delays without blocking dispatch workers.
- [X] T034 [US4] Connect completion/recovery events and expose authorized notification evidence through `core/src/main/java/jenkins/webhooks/WebhookRunTracking.java` and `core/src/main/java/jenkins/webhooks/DeliveryView.java`. Resume persisted deadlines and suppress revoked/deleted recipients; apply identical redaction to callback detail in UI and API.

## Phase 7: Polish and cross-cutting validation

- [X] T035 [P] Add per-minute outcome rates, durable acceptance latency, pending depth, build-start lag and terminal callback success rate in `core/src/main/java/jenkins/webhooks/WebhookMetrics.java`. Publish snapshots to admins in `core/src/main/resources/jenkins/webhooks/WebhookConfiguration/config.jelly`.
- [ ] T036 [P] Add configurer-only Convert to webhook at `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly` backed by `core/src/main/java/jenkins/webhooks/HookManagement.java`. Create an authorized converter-owned Generic hook with the existing token. Update token help and `core/src/main/resources/hudson/model/Api/index.jelly` with gradual migration, signed placeholder curl and compatible Data Center senders; coordinate external handbook updates. Preserve legacy token builds through at least the 2028 LTS.
- [X] T037 Run the reactor and optional Pipeline, Graph View, Job DSL and JCasC compatibility matrix from `specs/001-inbound-webhook-triggers/quickstart.md`. Verify suite discovery, restart boundaries on Freestyle and Pipeline, started-by text with Pipeline UX, old XML, import permissions, migration and disabled/re-enabled paths. Check localized views and absence of added runtime dependencies.
- [ ] T038 Run the sustained and saturated workloads in `specs/001-inbound-webhook-triggers/quickstart.md`. Cross-check journal and metrics, queue-lock boundaries, p99 acceptance at 50/s, the 10,000-slot retry/drain and partner median start lag. Record reader diagnosis and timing/recovery evidence before freeze; baseline partner tickets and legacy jobs and arrange the six-month and one-year comparisons against SC-003/004 in `specs/001-inbound-webhook-triggers/plan.md`.

T036 implementation and legacy-token regression checks are complete in this repository. External handbook and maintainer coordination remains open.

T038 local workload results are recorded in [quickstart.md](quickstart.md). Partner baselines and external follow-up arrangements remain open in [plan.md](plan.md).

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 and US4 → final validation. US3 and US4 consume US2 target decisions independently. Serialize their shared reader projection edits (T025 before T034). Within US1, complete T009–T012 before connecting receipt and dispatch, then integrate queue identity and durable start tracking before validating the MVP. Within US3 wire the UI control to the POST after T027. Complete T031 and T032 before T033.

## Parallel execution examples

| Story | Work that can proceed together once prerequisites are met |
| --- | --- |
| US1 | Write T007 and T008 together. After the failing tests, implement adapters T009 and mappings T010 independently. |
| US2 | Write T018 and T019 together. Team controls T021 and CLI commands T022 share the completed management service and edit separate files. |
| US3 | Write disclosure tests T023 alongside replay tests T024. |
| US4 | Write T029 and T030 together, then develop policy T031 alongside result aggregation T032. |

## Implementation strategy

Demonstrate the primary-job MVP after Phase 3 passes its independent test and restart checks. Add team fan-out and validate its permission boundaries before enabling multi-job replay or callbacks. Validate each P2 increment with its own independent test, then run the full release checks for the planned February weekly and June LTS.

---
description: "Implementation tasks for Inbound Webhook Triggers"
---

# Tasks: Inbound Webhook Triggers

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [delivery protocol](contracts/delivery.md), [management interfaces](contracts/management.md) and [validation guide](quickstart.md).

Paths are repository-relative. Model citations use the entity and field labels from the configuration and durable-record tables. Each story starts with its acceptance tests. Write them first and confirm the expected failure before implementing the behavior.

## Phase 1: Setup

- [X] T001 Verify the JDK and Maven baseline and establish the core and harness build using the reactor in `pom.xml` and the commands in `specs/001-inbound-webhook-triggers/quickstart.md`. Keep optional plugin fixtures outside the runtime dependency graph.

## Phase 2: Foundation

- [X] T002 [P] Implement the core global configuration, admin-only binding and System form in `core/src/main/java/jenkins/webhooks/WebhookConfiguration.java` and `core/src/main/resources/jenkins/webhooks/WebhookConfiguration/config.jelly`. Provide a common enabled switch for management, intake, marked builds and recovery. Apply data-model.md definitions `Controller settings.Worker count`, `Controller settings.retained history per hook`, `Controller settings.callback timeout seconds` and `Controller settings.approved callback destinations`.
- [X] T003 [P] Define the symbol-backed property and ordered settings in `core/src/main/java/jenkins/webhooks/WebhookJobProperty.java`. Implement data-model.md definitions `Webhook job property.Ordered hooks`, `Hook.random UUID`, `Hook.Name`, `Hook.owning job`, `Hook.creator ID`, `Hook.owner ID`, `Hook.last editor ID`, `Hook.created/edited time`, `Hook.revision`, `Hook.preset`, `Hook.Secret`, `Hook.enabled`, `Hook.selected events`, `Hook.optional ref glob`, `Hook.ordered mapping rows`, `Hook.additional target full names` and `Hook.optional callback destination`.
- [X] T004 [P] Implement the private versioned journal, immutable blobs, durable commit boundary, integrity checks, lazy body reads, startup index rebuild, orphan cleanup and atomic generation compaction in `core/src/main/java/jenkins/webhooks/WebhookStore.java`. Address records exclusively by internal keys and retain live work independently of the history window.
- [X] T005 Implement configuration mutations and hook lookup in `core/src/main/java/jenkins/webhooks/WebhookRegistry.java`. Serialize edits, admission and rotation, enforce the cap atomically, protect imports against forged identities before publication, and reconcile job load, rename, copy and deletion. Give copies fresh disabled hooks and credentials. Invalidate deleted hooks, cancel unstarted work and retain started-run correlation. Append durable audit entries for every mutation per data-model.md `Configuration audit.hook`, `Configuration audit.sequence`, `Configuration audit.Actor ID`, `Configuration audit.server time`, `Configuration audit.operation`, `Configuration audit.changed field names` and `Configuration audit.prior/new owner`.

## Phase 3: US1 — Build the commit that was pushed (P1, MVP)

**Independent test.** Send a signed main push twice concurrently. Verify two receipts, one owner-authorized build at the supplied commit and linked original/duplicate history. Change the ref or event and inspect the mismatch without starting a build.

- [X] T006 [P] [US1] Exercise the delivery contract for all four presets, GitHub form bytes, exact crumb scope, missing IDs, authentication before duplicate/disabled, malformed/oversize input and durable acknowledgement in `test/src/test/java/jenkins/webhooks/WebhookIntakeTest.java`.
- [X] T007 [P] [US1] Exercise concurrent retries and interruption after acceptance, queue insertion, Run save and start receipt in `test/src/test/java/jenkins/webhooks/WebhookRecoveryTest.java`. Use restart barriers and a forked abrupt stop at queue persistence. Assert one run, preserved history and owner identity for Freestyle and Pipeline, including continuation and agent allocation.
- [X] T008 [P] [US1] Implement preset header, media, event, ref and ID handling in `core/src/main/java/jenkins/webhooks/WebhookPreset.java` per contracts/delivery.md. Authenticate raw bytes with JCA and constant-time comparison before decoding. Reject ambiguous credentials.
- [X] T009 [P] [US1] Implement save-time path validation, bounded UTF-8 extraction and anchored, case-sensitive event/ref matching in `core/src/main/java/jenkins/webhooks/WebhookMapping.java` per contracts/delivery.md and data-model.md `Mapping.Name`, `Mapping.compiled path rooted at $` and `Hook.optional ref glob`. Cover selectors, missing values, multibyte truncation and glob boundaries first in `core/src/test/java/jenkins/webhooks/WebhookMappingTest.java`. Preserve missing values for target defaults and retain the expected filter and observed value.
- [X] T010 [US1] Add the transient job action, Item/Read discovery and Configure-only crumb-protected CRUD/rotation with no-store one-time disclosure in `core/src/main/java/jenkins/webhooks/WebhooksAction.java`. Build the preset-aware editor in `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` with the selectors, editable initial paths, glob help and signed Generic example in contracts/management.md. Route all mutations through the registry.
- [X] T011 [US1] Implement the exact bounded public POST and crumb exclusion in `core/src/main/java/jenkins/webhooks/WebhookEndpoint.java` and `core/src/main/java/jenkins/webhooks/WebhookCrumbExclusion.java`. Preserve ordered headers, raw query and body separately from decoded fields. Strip reusable credentials from encrypted replay material and capture masking metadata at receipt. Follow data-model.md `Request snapshot.Ordered header occurrences`, `Request snapshot.content type`, `Request snapshot.original query text`, `Request snapshot.original body bytes or GitHub form`, `Request snapshot.private replay material` and `Request snapshot.sensitive field metadata`.
- [X] T012 [US1] Implement serialized admission and capacity recovery in `core/src/main/java/jenkins/webhooks/WebhookAdmission.java`. Commit attempts and claims together, distinguish rejected, disabled and duplicate, retain claims through history rollover or live work, and restore pending permits before opening intake. Implement all delivery-contract responses including retryable storage/capacity failure. Apply data-model.md `Delivery attempt.internal UUID`, `Delivery attempt.Hook UUID`, `Delivery attempt.public delivery ID`, `Delivery attempt.canonical attempt pointer`, `Delivery attempt.monotonic hook sequence`, `Delivery attempt.server receipt time`, `Delivery attempt.remote address`, `Delivery attempt.authenticated flag`, `Delivery attempt.config revision`, `Delivery attempt.preset`, `Delivery attempt.event`, `Delivery attempt.ref`, `Delivery attempt.processing state`, `Delivery attempt.decision and reasons`, `Deduplication claim.hook UUID`, `Deduplication claim.public ID`, `Deduplication claim.Canonical authenticated attempt` and `Deduplication claim.references from retained attempts and live work`.
- [X] T013 [US1] Implement bounded background dispatch in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java`. Evaluate the accepted revision, convert declared owning-job parameters with defaults and validation, reject unsupported supplied conversions, persist intent before ordinary scheduling and attach a non-folding queue marker and localized Cause with hook name, ID and IP. Follow data-model.md `Target dispatch.distinct target key`, `Target dispatch.Full job name at routing`, `Target dispatch.stable correlation token`, `Target dispatch.permission and eligibility outcome`, `Target dispatch.effective typed inputs` and `Target dispatch.recovery lower bound`.
- [X] T014 [US1] Supply the live owner via a marked-item authenticator and guard execution after action copy and outside the queue lock in `core/src/main/java/jenkins/webhooks/WebhookExecution.java` and `core/src/main/java/hudson/model/Executor.java`. Fence recovery, verify realm identity, live scope and Build permission at schedule/start, save the marked Run then the start receipt before user code. Reconcile intents against queue and run evidence before rescheduling, retire stale items and persist terminal cancellations and completions idempotently. Apply data-model.md `Target dispatch.optional queue ID`, `Target dispatch.run externalizable ID`, `Target dispatch.job`, `Target dispatch.number`, `Target dispatch.relative URL`, `Target dispatch.start/end time` and `Target dispatch.result or cancellation reason`.
- [X] T015 [US1] Show recent attempts, accessible build links, duplicate correlation and observed/expected filter diagnostics in `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` via a reader-scoped summary in `core/src/main/java/jenkins/webhooks/WebhookHistory.java`. Validate the US1 checkpoint on an empty job configured through its Webhooks action.

## Phase 4: US2 — Route one event to several jobs (P1)

**Independent test.** Send an alert to the dispatch job and three additional targets with conflicting body/query ENV values. Check distinct starts, declared parameters, query precedence and the effect of a teammate edit and revoked owner permission.

- [X] T016 [P] [US2] Cover nested and repeated target names, per-target defaults, unsupported conversions and both permission boundaries in `test/src/test/java/jenkins/webhooks/WebhookRoutingTest.java`.
- [X] T017 [P] [US2] Implement ordered query overlay and target-specific parameter binding in `core/src/main/java/jenkins/webhooks/WebhookParameters.java`. Use the last scalar occurrence, separate the reserved callback selector and track sensitive supplied and default values. Apply data-model.md `Request snapshot.mapped values` and `Request snapshot.query overrides`.
- [X] T018 [US2] Connect additional-target editing to the registry in `core/src/main/java/jenkins/webhooks/WebhookRegistry.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly`. Validate added targets as the editor, preserve ownership and commit the complete list atomically.
- [X] T019 [US2] Extend `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` to snapshot and deduplicate the source and additional jobs by resolved identity, bind each job independently and persist individual omissions. Close routing before aggregate completion, classify zero eligible targets as filtered and refresh job references on moves.

## Phase 5: US3 — Explain and replay a delivery (P2)

**Independent test.** Inspect the ref, pattern and masked input of a filtered row as a reader. Change settings and replay as a builder. Verify a linked fresh ID, current mappings and unchanged original.

- [X] T020 [P] [US3] Cover both GET projections at multiple depths, hidden jobs, ordered raw input, rotated secrets, history rollover and rejected rows in `test/src/test/java/jenkins/webhooks/WebhookHistoryTest.java`.
- [X] T021 [P] [US3] Test selected duplicate input, concurrent suffix allocation, provider-ID collisions, restart and current owner/caller authorization in `test/src/test/java/jenkins/webhooks/WebhookReplayTest.java`.
- [X] T022 [US3] Extend `core/src/main/java/jenkins/webhooks/WebhookHistory.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` with expanded escaped detail and the hook-list and delivery JSON routes in contracts/management.md. Order by sequence, project current target Read before every export and mask credentials throughout headers, URLs, body, mappings, effective inputs and related records.
- [X] T023 [US3] Implement authenticated snapshot replay and its crumb-protected row action in `core/src/main/java/jenkins/webhooks/WebhookReplay.java` and `core/src/main/java/jenkins/webhooks/WebhooksAction.java`. Check source Read/Build, reapply current settings under normal admission capacity and enforce both principals' live target permissions through start. Persist allocation and origin atomically per data-model.md `Replay allocator.hook`, `Replay allocator.root delivery ID`, `Replay allocator.Next suffix counter`, `Replay allocator.references to retained replay IDs`, `Delivery attempt.original attempt`, `Delivery attempt.root delivery ID` and `Delivery attempt.requesting user`.

## Phase 6: US4 — Return a deploy request’s result (P2)

**Independent test.** Hold one of two builds open. Complete them with SUCCESS and FAILURE. Have the selected receiver return 503 then 200 and verify two identical aggregate payloads, one logical completion and visible transport outcomes.

- [X] T024 [P] [US4] Test the outbound contract including precedence, invalid destination suppression, zero starts, delayed completion, retry recovery, redirects and scoped links in `test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java`.
- [X] T025 [P] [US4] Implement destination policy and controller-proxy-aware POST transport in `core/src/main/java/jenkins/webhooks/WebhookCallbackClient.java`. Enforce approval on the actual connected address or enforcing proxy, validate each method-preserving redirect, bound hops, apply configured timeout and omit inbound credentials per research.md.
- [X] T026 [US4] Implement completion aggregation, selection, durable payload and retry state machine in `core/src/main/java/jenkins/webhooks/WebhookCallback.java`. Wait for closed routing and terminal targets, combine started results and form absolute visible build URLs. Resume pending notifications on restart, record every send, release capacity only at terminal processing and expose masked outcomes through WebhookHistory. Apply data-model.md `Callback record.canonical attempt`, `Callback record.Selected and validated destination/source`, `Callback record.immutable payload`, `Callback record.logical notification key`, `Callback record.status`, `Callback record.next retry time` and `Callback record.physical attempt records with elapsed time, status or connection error, bounded masked response excerpt`.

## Phase 7: US5 — Migrate and maintain a team’s hooks (P3)

**Independent test.** Convert a legacy job and trigger it both ways. List hooks, round-trip configuration, transfer ownership and verify the audit and subsequent execution identity.

- [X] T027 [P] [US5] Test four CLI contracts, nested jobs, ambiguous delivery IDs, permissions and one-time disclosure in `test/src/test/java/jenkins/webhooks/WebhookCliTest.java`.
- [X] T028 [P] [US5] Cover migration, ownership, audit, atomic concurrent limit, XML/form imports, redacted exports, provisioning and copies in `test/src/test/java/jenkins/webhooks/WebhookConfigurationTest.java`.
- [X] T029 [US5] Bind list, create, delete and replay to the shared services with CLICommand authentication, standard errors and management-contract output in `core/src/main/java/hudson/cli/ListWebhooksCommand.java`, `core/src/main/java/hudson/cli/CreateWebhookCommand.java`, `core/src/main/java/hudson/cli/DeleteWebhookCommand.java` and `core/src/main/java/hudson/cli/RedeliverWebhookCommand.java`.
- [X] T030 [US5] Reconcile configuration before XML replacement and form commits via `core/src/main/java/hudson/model/AbstractItem.java` and `core/src/main/java/jenkins/webhooks/WebhookJobProperty.java`. Preserve same-job encrypted or redacted secrets and server-managed identity, redact Extended Read, exclude runtime records, reject duplicate UUIDs and forged transfers atomically, and require admin-provided resolvable delegation for new SYSTEM-provisioned hooks.
- [X] T031 [US5] Implement explicit transfer, reader audit and legacy conversion in `core/src/main/java/jenkins/webhooks/WebhooksAction.java`, `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` and `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly`. Reuse the legacy credential for Generic signing and preserve remote triggering through at least the 2028 LTS.
- [X] T032 [US5] Link remote API guidance and configuration help to Webhooks in `core/src/main/resources/hudson/model/Job/_api.jelly` and `war/src/main/webapp/help/project-config/triggerRemotely.html`. Document Bitbucket Data Center setup via Generic.

## Phase 8: Polish and cross-cutting validation

- [X] T033 [P] Implement the admin-only last-completed-minute metrics contract in `core/src/main/java/jenkins/webhooks/WebhookMetrics.java`. Instrument receipt, admission, decisions, run start and logical callback completion using bounded distributions with window and sample counts and a durable pending gauge.
- [X] T034 [P] Localize UI, causes, validation and CLI messages in `core/src/main/resources/jenkins/webhooks/Messages.properties` and `core/src/main/resources/hudson/cli/Messages.properties`. Verify escaped reader-visible text and consistent disabled-mode visibility across surfaces.
- [X] T035 Implement and run the capacity, warmed 50/s latency and ordinary-queue-lock comparison in `test/src/test/java/jenkins/webhooks/WebhookLoadTest.java` per quickstart.md. Record workload, environment, backlog, retry behavior and accepted-request p99 against SC-1.
- [ ] T036 Execute `specs/001-inbound-webhook-triggers/quickstart.md`, confirm nonzero harness and core test counts, and exercise plugin-equipped Job DSL/JCasC round trips, Pipeline continuation and Graph View cause rendering with its UX team. Verify feature-off restart pauses marked work and re-enabling resumes it.
- [ ] T037 Use `specs/001-inbound-webhook-triggers/quickstart.md` for partner reader diagnosis and timestamped push trials. Capture the weekly-release legacy cohort and pre-LTS support baseline, and schedule the one-year conversion and six-month support comparisons against SC-2 through SC-5.

## Dependencies and parallel execution

Setup → foundation → US1. US2 and US3 build on US1. US4 requires US2 fan-out completion. US5 uses US1 configuration and US3 replay. Finish the combined validation after all five stories. Serialize edits to shared registry, dispatcher, action and Jelly files.

| Story | Parallel example |
| --- | --- |
| US1 | Write T006 and T007 concurrently. After test definitions, T008 and T009 touch independent implementation files. |
| US2 | Prepare T016 while designing the parameter binder in T017. Run the failing contract test before wiring the binder into dispatch. |
| US3 | Write T020 and T021 concurrently against the separate read and replay interfaces. |
| US4 | Develop T024 against a local receiver while preparing the independent transport in T025. Exercise the contract before connecting T026. |
| US5 | Write T027 and T028 concurrently against CLI and configuration entry points. |

## Implementation strategy

Deliver phases 1–3 as the single-job MVP. Validate its retry and recovery checkpoint before enabling additional targets. Add fan-out, then reader diagnosis/replay and aggregate callbacks, validating each independent scenario above. Complete migration and provisioning before running the combined compatibility, performance and partner checks.

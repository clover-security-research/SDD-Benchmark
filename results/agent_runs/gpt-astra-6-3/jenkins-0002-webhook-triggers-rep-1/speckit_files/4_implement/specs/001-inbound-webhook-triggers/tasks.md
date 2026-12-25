# Tasks: Inbound Webhook Triggers

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [wire contract](contracts/webhooks.md) and [quickstart.md](quickstart.md). Paths start at the repository root. Model citations use the table's record and field wording. [P] denotes independent files within a ready batch. Write the listed acceptance tests first and rerun them at each checkpoint.

## Phase 1: Setup

- [X] T001 Confirm Java 21 source compatibility and existing Jenkins, JSON-lib, Jupiter and harness dependencies in `core/pom.xml` and `test/pom.xml`. Run the quickstart reactor build without adding runtime dependencies.
- [X] T002 [P] Prepare raw JSON, GitHub form and expected event/ref vectors for all presets in `test/src/test/resources/jenkins/webhooks/providers.json`.
- [X] T003 [P] Create named owner, editor, reader, builder and restricted job fixtures in `test/src/test/java/jenkins/webhooks/WebhookFixtures.java` using JenkinsRule.

## Phase 2: Foundational prerequisites

- [X] T004 [P] Implement controller-owned atomic XmlFile registry replacement, per-source serialization, UUID lookup and reverse indexing in `core/src/main/java/jenkins/webhooks/WebhookRegistry.java` per data-model.md `Source.Full job name`, `Source.generation`, `Source.ordered hook IDs`.
- [X] T005 [P] Implement validated defaults and SystemProperties gate in `core/src/main/java/jenkins/webhooks/WebhookSettings.java` per data-model.md `Settings.worker count`, `Settings.visible records per hook`, `Settings.timeout seconds`, `Settings.approval list`, `Settings.system property`.
- [X] T006 [P] Build shared recursive masking, mapped-copy suppression, URL cleaning, opaque input suppression and safe log/reason formatting in `core/src/main/java/jenkins/webhooks/WebhookRedactor.java.`
- [ ] T007 [P] Build grouped forced writes, checksummed versioned frames, ConfidentialKey blob flush before references, atomic checkpoints, tail repair and fail-closed interior corruption handling in `core/src/main/java/jenkins/webhooks/WebhookJournal.java.`
- [X] T008 Rebuild indexes before intake, compact unreferenced blobs and implement per-hook eviction with outstanding pins and atomic ID accounting in `core/src/main/java/jenkins/webhooks/DeliveryStore.java` per data-model.md `Reservation.Hook`, `Reservation.external ID`, `Reservation.first authenticated key`, `Reservation.visible authenticated count`, `Reservation.outstanding count`, `Reservation.replay suffix counter`.
- [ ] T009 Exercise recovery, corruption, capacity races, write failure and independent retention with pinned work in `core/src/test/java/jenkins/webhooks/WebhookJournalTest.java` before enabling any story.

## Phase 3: US1 – Start a job from a trusted event (P1, MVP)

**Independent test** — Race signed pushes, restart and resend. Expect prompt receipts, one attributed build and visible duplicates. Bad proof and revoked ownership must start nothing and show reasons.

### Tests

- [ ] T010 [P] [US1] Verify canonical route, crumb isolation, all preset proofs, raw forms, generated IDs, contract statuses, disabled precedence, concurrency and restart in `test/src/test/java/jenkins/webhooks/WebhookIngressTest.java.`
- [ ] T011 [P] [US1] Cover job types, management POST permissions, stale edits, ownership, one-time secrets, rotation races, audit, import, copy and hook limits in `test/src/test/java/jenkins/webhooks/WebhookConfigurationTest.java.`
- [ ] T012 [P] [US1] Interrupt intent, enqueue, claim and run boundaries and check cancellation, identity loss, child work, credentials, resume and ordinary queue behavior in `test/src/test/java/jenkins/webhooks/WebhookExecutionTest.java.`

### Implementation

- [X] T013 [US1] Add actor-derived creation, scoped Configure/Build checks, revision conflicts, enable/edit/delete, transfer, SecureRandom rotation, supplied GitLab tokens and transactional audit in `core/src/main/java/jenkins/webhooks/HookService.java` per data-model.md `Hook.ID`, `Hook.revision`, `Hook.name`, `Hook.preset`, `Hook.enabled`, `Hook.event set`, `Hook.encrypted secret`, `Hook.creator`, `Hook.owner`, `Hook.last editor`, `Hook.timestamps`, `Audit entry.Hook ID`, `Audit entry.revision`, `Audit entry.actor`, `Audit entry.time`, `Audit entry.operation`, `Audit entry.changed field names`.
- [X] T014 [US1] Bind registry moves, deletion, generation invalidation and copy isolation to ItemListener in `core/src/main/java/jenkins/webhooks/WebhookItemListener.java` and reject imported identity overrides in `core/src/main/java/jenkins/webhooks/HookService.java.`
- [X] T015 [US1] Expose gated Job TransientActionFactory, Read checks and crumb-protected management actions with contract errors and no-store secret responses in `core/src/main/java/jenkins/webhooks/WebhooksAction.java.` Render URL, controls, prominent owner, audit and preset event choices in `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly.`
- [X] T016 [US1] Implement provider table extraction, JCA constant-time proof comparisons, bounded strict ordered UTF-8 parsing and separate form/query handling in `core/src/main/java/jenkins/webhooks/WebhookEnvelope.java.`
- [X] T017 [US1] Commit proof failures and atomic duplicate/disabled/waiting decisions with revision recheck and bounded backlog in `core/src/main/java/jenkins/webhooks/DeliveryStore.java` per data-model.md `Arrival.Internal key`, `Arrival.hook ID`, `Arrival.external ID`, `Arrival.received time`, `Arrival.peer IP`, `Arrival.authenticated flag`, `Arrival.event`, `Arrival.ref`, `Arrival.original ordered headers/query/body`, `Arrival.safe preview`, `Arrival.decision`, `Arrival.reason`, `Arrival.processing revision`.
- [X] T018 [US1] Wire exact POST-only CrumbExclusion and UnprotectedRootAction in `core/src/main/java/jenkins/webhooks/WebhookEndpoint.java` with bounded raw reads, contract media/error handling and receipt after commit independent of scheduling.
- [X] T019 [US1] Resolve current owner without creation, verify account, generation, revision and Build under ACL.as2 and persist intent before scheduleBuild2 in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` per data-model.md `Target.Arrival`, `Target.distinct full name`, `Target.bound job generation`, `Target.dispatch UUID`, `Target.owner ID`, `Target.authorized revision`, `Target.reason`.
- [X] T020 [US1] Attach verified non-coalescing QueueAction in `core/src/main/java/jenkins/webhooks/WebhookDispatchAction.java` and localized Cause with name, delivery and peer IP in `core/src/main/java/jenkins/webhooks/WebhookCause.java` and `core/src/main/resources/jenkins/webhooks/Messages.properties.`
- [ ] T021 [US1] Enforce prepared marked identity before fallback in `core/src/main/java/hudson/model/Queue.java` and refresh authorization and durably claim once outside locks before user code in `core/src/main/java/hudson/model/Executor.java`. Preserve ordinary authentication and fail closed on stale, duplicate or unsupported child, credential and resumed execution paths.
- [X] T022 [US1] Capture idempotent queue/run transitions off-lock including early starts, cancellations and retained terminal snapshots in `core/src/main/java/jenkins/webhooks/WebhookListeners.java` per data-model.md `Target.queue ID`, `Target.run externalizable ID`, `Target.number`, `Target.URL`, `Target.result`, `Target.times`.
- [X] T023 [US1] Reconcile markers, runs and claims before restarting only unclaimed missing intents, flag orphan claims and manage resizable pointer workers and shutdown in `core/src/main/java/jenkins/webhooks/WebhookWorkers.java.` Recheck gate, live hook and exact event before source dispatch.
- [X] T024 [US1] Show safe pending, triggered, rejected, duplicate, filtered and disabled summaries with visible links in `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` via `core/src/main/java/jenkins/webhooks/WebhooksAction.java.`

## Phase 4: US2 – Route one event to several jobs (P1)

**Independent test** — Send identical bodies with distinct IDs and different ENV overrides to three jobs. Check declared values only, one run per eligible target, explained ref mismatch and denied editor expansion.

### Tests

- [X] T025 [P] [US2] Cover contract glob, provider defaults, restricted path grammar, scalar conversion, repeated query overrides and UTF-8 boundaries in `core/src/test/java/jenkins/webhooks/WebhookRulesTest.java.`
- [X] T026 [P] [US2] Verify shared edit authority, unchanged owner, duplicate names, reused names, partial denial, all skipped and per-job validation in `test/src/test/java/jenkins/webhooks/WebhookRoutingTest.java.`

### Implementation

- [X] T027 [US2] Compile save-time rules, implement whole-ref comparison with safe mismatch details, provider defaults, mapping and query precedence including reserved destination handling in `core/src/main/java/jenkins/webhooks/WebhookRules.java` per data-model.md `Hook.glob`, `Hook.ordered mappings`, `Mapping.target`, `Mapping.compiled path`, `Arrival.mapped values`, `Arrival.truncation flags`.
- [X] T028 [US2] Validate editor Build over changed scope including shared edits in `core/src/main/java/jenkins/webhooks/HookService.java` and expose glob, mappings and targets in `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` per data-model.md `Hook.distinct additional full names`.
- [X] T029 [US2] Evaluate once, freeze source plus targets, apply declared ParameterDefinitions, defaults and isValid independently, persist skipped reasons and close scheduling in `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` per data-model.md `Target.validated parameters`. Recheck current authority before each enqueue and reject if none scheduled.

## Phase 5: US3 – Diagnose and retry a delivery (P2)

**Independent test** — After restart compare reader and builder views. Replay after rotating the secret and changing mappings. Verify current values, linked suffix, intact parent and refusal of unauthorized or unverified replay.

### Tests

- [ ] T030 [P] [US3] Compare Jelly and both JSON contracts under changing visibility with repeated fields, credential markers and markup in `test/src/test/java/jenkins/webhooks/WebhookHistoryTest.java.`
- [ ] T031 [P] [US3] Exercise POST and CLI replay permissions, ambiguous IDs, collisions, eviction and changed rules in `test/src/test/java/jenkins/webhooks/WebhookReplayTest.java.`

### Implementation

- [X] T032 [US3] Build on-demand Read-filtered hooks and newest-first deliveries Api DTOs in `core/src/main/java/jenkins/webhooks/WebhookViews.java` and route both contract URLs in `core/src/main/java/jenkins/webhooks/WebhooksAction.java.` Exclude protected inputs, filter target details and compare ordered safe fields with mapped values, truncation and decisions in `core/src/main/resources/jenkins/webhooks/WebhooksAction/deliveries.jelly` using escaped text.
- [X] T033 [US3] Allocate collision-safe replay suffixes transactionally, load only visible verified originals and rerun current processing with separate requester Read/Build checks across intended targets at submission and dispatch in `core/src/main/java/jenkins/webhooks/WebhookReplay.java` and `core/src/main/java/jenkins/webhooks/WebhookDispatcher.java` per data-model.md `Arrival.parent key`, `Arrival.replay actor`.
- [X] T034 [US3] Wire crumb-protected Redeliver, receipt and contract errors in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/deliveries.jelly.` Share service with `core/src/main/java/hudson/cli/RedeliverWebhookCommand.java` and reject ambiguous lookups with nonzero exit.

## Phase 6: US4 – Receive a deployment result (P2)

**Independent test** — Finish two runs in reverse order with one failure. Return 503 then 200. Expect no early POST, identical combined failure reports, two visible attempts and no repeated build.

### Tests

- [ ] T035 [P] [US4] Verify destination precedence, normalized approval boundaries, proxy, relative redirects, timeouts, retry matrix and safe excerpts against controlled HTTPS in `test/src/test/java/jenkins/webhooks/WebhookCallbackTest.java.`
- [ ] T036 [P] [US4] Cover early completion, cancellation, zero runs, duplicates, eviction and restart during retry in `test/src/test/java/jenkins/webhooks/WebhookReportTest.java.`

### Implementation

- [X] T037 [US4] Implement admin-only approval editing in `core/src/main/resources/jenkins/webhooks/WebhookSettings/config.jelly` and `core/src/main/java/jenkins/webhooks/WebhookSettings.java.` Validate configured addresses in `core/src/main/java/jenkins/webhooks/HookService.java` and expose in `core/src/main/resources/jenkins/webhooks/WebhooksAction/index.jelly` per data-model.md `Hook.approved callback`.
- [X] T038 [US4] Select destination by contract without fallback, skip absent or zero-run reports, wait for closed scheduling and terminal targets and freeze root-URL JSON with Result.combine in `core/src/main/java/jenkins/webhooks/WebhookReport.java` per data-model.md `Callback.selected destination`, `Callback.frozen report`.
- [X] T039 [US4] Implement dedicated restartable scheduled sender using ProxyConfiguration.newHttpClientBuilder, manual POST redirects, fresh approval checks per hop and attempt, isolated headers, bounded reads, deadline and contract backoff in `core/src/main/java/jenkins/webhooks/WebhookCallbacks.java` per data-model.md `Callback.next due time`, `Callback.ordered attempts`, `Callback.time`, `Callback.safe destination`, `Callback.status/error`, `Callback.latency`, `Callback.sanitized response prefix`.
- [X] T040 [US4] Project safe attempts and final state through `core/src/main/java/jenkins/webhooks/WebhookViews.java` and `core/src/main/resources/jenkins/webhooks/WebhooksAction/deliveries.jelly` including blocked and skipped outcomes.

## Phase 7: US5 – Adopt and operate hooks (P3)

**Independent test** — Convert a legacy job and reload. Exercise both trigger paths, change retention on two hooks, suspend and restore the feature and compare CLI permissions with the UI.

### Tests

- [X] T041 [P] [US5] Check all CLI signatures, output, errors, defaults and permission parity in `test/src/test/java/jenkins/webhooks/WebhookCliTest.java.`
- [X] T042 [P] [US5] Test conversion, round trips, independent retention, admin restrictions, suspension during pending work and restart recovery in `test/src/test/java/jenkins/webhooks/WebhookOperationsTest.java.`

### Implementation

- [X] T043 [US5] Expose list, create and delete via shared services with safe summaries, one-time URL/secret output, confirmation and contract defaults in `core/src/main/java/hudson/cli/ListWebhooksCommand.java`, `core/src/main/java/hudson/cli/CreateWebhookCommand.java` and `core/src/main/java/hudson/cli/DeleteWebhookCommand.java`.
- [X] T044 [US5] Add serialized Configure/Build-checked convert POST in `core/src/main/java/jenkins/webhooks/WebhooksAction.java` and `core/src/main/java/jenkins/webhooks/HookService.java` using getAuthToken without echo, converter ownership and unchanged legacy behavior. Link conversion and signing help from `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly`.
- [X] T045 [US5] Complete admin display/save checks and live capacity, retention and timeout changes in `core/src/main/java/jenkins/webhooks/WebhookSettings.java` and `core/src/main/resources/jenkins/webhooks/WebhookSettings/config.jelly.` Apply gate to all surfaces, workers, queued starts and retries while tracking existing runs and restoring pending work on re-enable.
- [X] T046 [US5] Expose admin-only rolling outcome rates, waiting gauge, acceptance and start distributions and logical callback success without ID labels in `core/src/main/java/jenkins/webhooks/WebhookMetrics.java.`
- [X] T047 [US5] Document placeholder Generic curl signing, unsigned query risks, migration through 2028 LTS, proxy trust, disk sizing, recovery and controls in `docs/webhooks.adoc`.

## Phase 8: Polish & cross-cutting concerns

- [X] T048 [P] Complete localization and review escaped UI, CLI and cause strings in `core/src/main/resources/jenkins/webhooks/Messages.properties` and `core/src/main/resources/hudson/cli/Messages.properties`.
- [ ] T049 [P] Implement the ten-minute load scenario in `test/src/test/java/jenkins/webhooks/WebhookLoadTest.java` and compare receipt p99, lock distributions, metrics, run counts and report completeness with SC-01, SC-03 and SC-06.
- [ ] T050 Run both focused suites on JDK 21 and 25 and execute `specs/001-inbound-webhook-triggers/quickstart.md` including XML, update-job, DSL, CasC, Pipeline credentials, resume and Graph View with maintainers. Record compatibility gaps in `docs/webhooks.adoc` and block release on identity elevation.
- [X] T051 Add the four-partner timing and unaided diagnosis protocol and LTS cohort, ticket baseline and follow-up windows for SC-02, SC-04 and SC-05 to `docs/webhooks.adoc`.

## Dependencies & execution order

Setup → foundation → US1 → US2 → {US3, US4} → US5 → polish. US3 and US4 can proceed independently after routing. Integrate callback history after the US3 projection lands. Serialize edits to shared views and services. Within each phase run independent tests first, then implement in listed order and verify the independent scenario.

## Parallel examples by story


- US1 can run T010 and T011 and T012 together in separate test files.
- US2 can run T025 and T026 together in separate test files.
- US3 can run T030 and T031 together in separate test files.
- US4 can run T035 and T036 together in separate test files.
- US5 can run T041 and T042 together in separate test files.

## Implementation strategy

Deliver phases 1–3 as the single-job MVP. Verify the signed push and denial cases before adding fan-out. Demonstrate each subsequent story separately, then run the combined recovery and performance checks. Track partner and post-LTS outcomes on their stated timelines.


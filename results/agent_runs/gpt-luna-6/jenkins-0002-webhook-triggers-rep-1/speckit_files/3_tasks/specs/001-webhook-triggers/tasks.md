---
description: "Task list for inbound webhook triggers"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-webhook-triggers/`

**Prerequisites**: `plan.md`, `spec.md`, `data-model.md`, `contracts/webhook-http.md`, `research.md`, `quickstart.md`

**Tests**: Focused test tasks are included because `quickstart.md` specifies feature validation classes and expected behavior.

**Organization**: Tasks are grouped by user story to allow incremental implementation and validation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in the phase because it edits separate files and has no incomplete-task dependency.
- **[Story]**: User story association for traceability.
- Every implementation and test task names its target file path.

## Path Conventions

- Jenkins core implementation: `core/src/main/java/jenkins/webhook/`
- Jenkins core resources: `core/src/main/resources/jenkins/webhook/`
- Feature tests: `core/src/test/java/jenkins/webhook/`

## Phase 1: Setup

**Purpose**: Establish the feature's package, resource, and test locations in the existing core module.

- [ ] T001 Create the webhook source, resource, and test package structure at `core/src/main/java/jenkins/webhook/`, `core/src/main/resources/jenkins/webhook/`, and `core/src/test/java/jenkins/webhook/`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the shared request-path security exclusion and queue identity mechanism required before story processing can safely schedule builds.

- [ ] T002 [P] Add a narrowly scoped crumb exclusion for only the inbound receiver path in `core/src/main/java/jenkins/webhook/WebhookCrumbExclusion.java`.
- [ ] T003 [P] Implement the serializable webhook queue cause and owner-aware `QueueItemAuthenticator` in `core/src/main/java/jenkins/webhook/WebhookCause.java` and `core/src/main/java/jenkins/webhook/WebhookQueueItemAuthenticator.java`, ensuring missing owners and denied targets never fall back to `SYSTEM`.

**Checkpoint**: Shared request security and owner-aware queue authentication are available to the user-story implementations.

---

## Phase 3: User Story 1 - Configure and securely trigger a job (Priority: P1) 🎯 MVP

**Goal**: Let a permitted job owner create a protected webhook and have authenticated matching deliveries queue builds with the hook owner's permissions.

**Independent Test**: Create a hook on a buildable job, send one correctly signed matching delivery, and verify exactly one build starts as its owner; send a missing or invalid proof and verify rejection with no build. Verify a disabled hook records and acknowledges valid deliveries without queuing a build.

### Tests for User Story 1

- [ ] T004 [P] [US1] Add provider proof and raw-body verification tests for GitHub, GitLab, Bitbucket Cloud, and Generic presets in `core/src/test/java/jenkins/webhook/WebhookProviderTest.java`.
- [ ] T005 [P] [US1] Add receiver tests for POST routing, 404/403/202 responses, body-size enforcement, disabled hooks, crumb exclusion, and one-time secret disclosure in `core/src/test/java/jenkins/webhook/WebhookReceiverTest.java`.

### Implementation for User Story 1

- [ ] T006 [US1] Implement the hook configuration model, `HookChange` audit entries, and buildable-job `JobProperty` in `core/src/main/java/jenkins/webhook/WebhookHook.java` and `core/src/main/java/jenkins/webhook/WebhookJobProperty.java`; use `data-model.md` definitions for `Hook.id`, `Hook.name`, `Hook.provider`, `Hook.secret`, `Hook.ownerUserId`, `Hook.events`, `Hook.referencePattern`, `Hook.parameterMappings`, `Hook.additionalJobNames`, `Hook.callbackUrl`, `Hook.enabled`, `Hook.historyLimit`, `Hook.changeHistory`, `HookChange.changedAt`, `HookChange.actorUserId`, `HookChange.operation`, and `HookChange.changedFields`, plus the `data-model.md` `Hook` relationship limit of 20 hooks per job.
- [ ] T007 [US1] Implement delivery and build-result records in `core/src/main/java/jenkins/webhook/WebhookDelivery.java` and `core/src/main/java/jenkins/webhook/WebhookBuildResult.java`; use `data-model.md` definitions for `Delivery.recordId`, `Delivery.deliveryId`, `Delivery.hookId`, `Delivery.receivedAt`, `Delivery.sourceAddress`, `Delivery.requestHeaders`, `Delivery.queryParameters`, `Delivery.requestBody`, `Delivery.event`, `Delivery.reference`, `Delivery.status`, `Delivery.outcome`, `Delivery.reason`, `Delivery.mappedParameters`, `Delivery.targetResults`, `Delivery.callback`, `Delivery.redeliveryOf`, `Delivery.redeliveredBy`, `Delivery.processingStartedAt`, `Delivery.completedAt`, and `Build Result.jobFullName`, `Build Result.state`, `Build Result.queueItemId`, `Build Result.buildNumber`, `Build Result.result`, `Build Result.url`, `Build Result.reason`, `Build Result.startedAt`, `Build Result.completedAt`.
- [ ] T008 [US1] Implement bounded per-job atomic receipt writes before acknowledgement and load pending receipts for asynchronous processing in `core/src/main/java/jenkins/webhook/WebhookDeliveryStore.java`.
- [ ] T009 [US1] Implement the persistent hook-ID registry and synchronize it with job property save, copy, rename, import, and deletion in `core/src/main/java/jenkins/webhook/WebhookHookRegistry.java` and `core/src/main/java/jenkins/webhook/WebhookJobLifecycleListener.java`.
- [ ] T010 [US1] Implement provider adapters that extract provider event, delivery ID, reference, branch, revision, and sender fields and verify each provider's proof against raw bytes in `core/src/main/java/jenkins/webhook/GitHubWebhookProvider.java`, `core/src/main/java/jenkins/webhook/GitLabWebhookProvider.java`, `core/src/main/java/jenkins/webhook/BitbucketCloudWebhookProvider.java`, and `core/src/main/java/jenkins/webhook/GenericWebhookProvider.java`.
- [ ] T011 [US1] Implement the unprotected `/webhook/{hookId}/` POST receiver, bounded request reading, authentication-before-parsing, rejected receipt recording, HTTPS endpoint generation, and contract response codes in `core/src/main/java/jenkins/webhook/WebhookRootAction.java`.
- [ ] T012 [US1] Implement asynchronous receipt dispatch and primary-job scheduling through Jenkins' queue using `WebhookCause` and the hook owner identity in `core/src/main/java/jenkins/webhook/WebhookDeliveryDispatcher.java` and `core/src/main/java/jenkins/webhook/WebhookDeliveryProcessor.java`.
- [ ] T013 [US1] Add the initial Webhooks job configuration form and create action, enforcing `Item.CONFIGURE` and showing the generated secret only in the successful create response in `core/src/main/java/jenkins/webhook/WebhookJobAction.java`, `core/src/main/resources/jenkins/webhook/WebhookJobAction/index.jelly`, and `core/src/main/resources/jenkins/webhook/WebhookJobAction/configure.jelly`.

**Checkpoint**: A job owner can create a hook and independently verify authenticated, owner-authorized build triggering and rejection behavior.

---

## Phase 4: User Story 2 - Filter events and pass selected data to builds (Priority: P1)

**Goal**: Filter deliveries by selected events and reference patterns, map payload values to build parameters, apply query overrides, and optionally schedule authorized additional jobs.

**Independent Test**: Configure event and reference filters, mappings, and an additional target; verify matching deliveries start the expected jobs with mapped values, query values override mappings, and nonmatching deliveries are recorded as filtered without starting builds.

### Tests for User Story 2

- [ ] T014 [P] [US2] Add tests for JSON path roots, nested and quoted fields, array indices, omitted unresolved paths, 4 KB truncation, query precedence, and target parameter filtering in `core/src/test/java/jenkins/webhook/WebhookParameterMapperTest.java`.
- [ ] T015 [P] [US2] Add integration tests for event/reference filters, authorized and denied additional jobs, and continued processing when one target is missing or denied in `core/src/test/java/jenkins/webhook/WebhookFilteringTest.java`.

### Implementation for User Story 2

- [ ] T016 [P] [US2] Implement provider-aware event and reference filtering, including safe filtered reasons, in `core/src/main/java/jenkins/webhook/WebhookEventFilter.java`.
- [ ] T017 [P] [US2] Implement JSON path resolution and default provider mappings for branch, revision, sender, and callback URL in `core/src/main/java/jenkins/webhook/WebhookParameterMapper.java`.
- [ ] T018 [US2] Apply mapped parameters followed by last-value query overrides, retain only parameters defined by each target job, and independently resolve/check/schedule additional job names as the hook owner in `core/src/main/java/jenkins/webhook/WebhookDeliveryProcessor.java`.

**Checkpoint**: Event filtering, mapping, overrides, and additional targets work with the authenticated receiver from US1.

---

## Phase 5: User Story 3 - Understand and redeliver incoming events (Priority: P1)

**Goal**: Give job readers safe, durable delivery history and allow audited redelivery of previously authenticated requests.

**Independent Test**: Send and inspect a filtered delivery, correct the filter, redeliver as a read-only user, and verify a new linked delivery re-runs mapping/filtering and starts a build under the hook owner's authority. Verify repeated provider IDs are recorded as duplicates and do not queue another build.

### Tests for User Story 3

- [ ] T019 [P] [US3] Add persistence tests for atomic receipt writes, restart recovery, retention pruning, duplicate detection, and authenticated redelivery links in `core/src/test/java/jenkins/webhook/WebhookPersistenceTest.java`.
- [ ] T020 [P] [US3] Add JenkinsRule integration tests for history permissions, redelivery authorization/audit fields, and credential redaction from UI/API responses in `core/src/test/java/jenkins/webhook/WebhookHistoryTest.java`.

### Implementation for User Story 3

- [ ] T021 [US3] Extend the receipt store with bounded history retention, restart recovery, and duplicate detection by retained hook/delivery ID in `core/src/main/java/jenkins/webhook/WebhookDeliveryStore.java`.
- [ ] T022 [US3] Add the job delivery history/detail action and safe `@Exported` API fields, with `Item.READ` checks and redaction of credential headers and sensitive callback URL components, in `core/src/main/java/jenkins/webhook/WebhookHistoryAction.java`, `core/src/main/resources/jenkins/webhook/WebhookHistoryAction/index.jelly`, and `core/src/main/resources/jenkins/webhook/WebhookHistoryAction/delivery.jelly`.
- [ ] T023 [US3] Implement read-authorized redelivery that skips only the original secret proof, assigns fresh delivery and record IDs, records the actor and original record, and re-runs current filters and owner authorization in `core/src/main/java/jenkins/webhook/WebhookRedeliveryService.java`.

**Checkpoint**: Readers can diagnose retained deliveries and safely replay authenticated history while every replay remains separately recorded.

---

## Phase 6: User Story 4 - Receive build results at a callback destination (Priority: P2)

**Goal**: Send each configured callback after its builds finish, or after a no-build outcome is finalized, and retain its result independently from build outcomes.

**Independent Test**: Send a delivery with a callback destination; verify no callback is sent until all queued builds finish, and verify callback content plus status, attempts, latency, and bounded response text appear in history. Verify no-build outcomes callback promptly and failed callbacks do not replace build results.

### Tests for User Story 4

- [ ] T024 [P] [US4] Add callback transport tests for proxy configuration, HTTP(S) and user-info validation, redirect checks, timeout, retry limits, and 4 KB response capture in `core/src/test/java/jenkins/webhook/WebhookCallbackTest.java`.
- [ ] T025 [P] [US4] Add JenkinsRule integration coverage for callbacks after all target builds complete and for callbacks on filtered/disabled outcomes in `core/src/test/java/jenkins/webhook/WebhookCallbackIntegrationTest.java`.

### Implementation for User Story 4

- [ ] T026 [US4] Implement callback outcome persistence in `core/src/main/java/jenkins/webhook/WebhookCallbackOutcome.java`, using `data-model.md` definitions for `Callback Outcome.destination`, `Callback Outcome.state`, `Callback Outcome.attemptCount`, `Callback Outcome.httpStatus`, `Callback Outcome.latencyMillis`, `Callback Outcome.responseText`, `Callback Outcome.lastAttemptAt`, and `Callback Outcome.failureReason`.
- [ ] T027 [US4] Implement callback selection and delivery through Jenkins proxy settings, validated bounded redirects, configured per-attempt timeout, response limit, and initial attempt plus up to three retries in `core/src/main/java/jenkins/webhook/WebhookCallbackDispatcher.java`.
- [ ] T028 [US4] Track all delivery-associated builds and trigger callback finalization after the last run completes, including restart recovery and no-build outcomes, in `core/src/main/java/jenkins/webhook/WebhookRunListener.java` and `core/src/main/java/jenkins/webhook/WebhookDeliveryProcessor.java`.
- [ ] T029 [US4] Expose callback state, status, latency, attempts, and bounded response text in the redacted delivery history view and detail API in `core/src/main/resources/jenkins/webhook/WebhookHistoryAction/index.jelly`, `core/src/main/resources/jenkins/webhook/WebhookHistoryAction/delivery.jelly`, and `core/src/main/java/jenkins/webhook/WebhookHistoryAction.java`.

**Checkpoint**: Callback outcomes are durable and visible, and callback failures remain separate from build results.

---

## Phase 7: User Story 5 - Manage hooks through supported job interfaces (Priority: P2)

**Goal**: Complete hook lifecycle management, CLI and web-service operations, configuration round trips, global administration, diagnostics, and remote-build token conversion.

**Independent Test**: Create/list/delete/redeliver hooks through supported management surfaces; verify hook configuration survives job export/import and copy; verify permissions and secret omission; convert an eligible remote-build token and confirm both the new hook and legacy remote route continue to work.

### Tests for User Story 5

- [ ] T030 [P] [US5] Add API, CLI, permission, secret omission, and job configuration round-trip tests in `core/src/test/java/jenkins/webhook/WebhookManagementTest.java` and `core/src/test/java/jenkins/webhook/WebhookCliTest.java`.
- [ ] T031 [P] [US5] Add tests for global worker/retention/timeout settings, feature hiding, diagnostics measures, and remote-build token conversion preserving the legacy trigger in `core/src/test/java/jenkins/webhook/WebhookGlobalConfigurationTest.java` and `core/src/test/java/jenkins/webhook/WebhookRemoteBuildConversionTest.java`.

### Implementation for User Story 5

- [ ] T032 [US5] Complete edit, enable/disable, secret regeneration, ownership transfer, and deletion actions with `Item.CONFIGURE` checks and `HookChange` audit entries in `core/src/main/java/jenkins/webhook/WebhookJobAction.java`, `core/src/main/resources/jenkins/webhook/WebhookJobAction/index.jelly`, and `core/src/main/resources/jenkins/webhook/WebhookJobAction/configure.jelly`.
- [ ] T033 [US5] Implement the `webhook-list`, `webhook-create`, `webhook-delete`, and `webhook-redeliver` CLI commands with contract permissions, JSON/text list output, and one-time create-secret output in `core/src/main/java/jenkins/webhook/WebhookListCommand.java`, `core/src/main/java/jenkins/webhook/WebhookCreateCommand.java`, `core/src/main/java/jenkins/webhook/WebhookDeleteCommand.java`, and `core/src/main/java/jenkins/webhook/WebhookRedeliverCommand.java`.
- [ ] T034 [US5] Expose the hook list API and its explicitly selected secret-free export fields, and preserve property configuration across supported core job configuration export/import workflows in `core/src/main/java/jenkins/webhook/WebhookJobAction.java` and `core/src/main/java/jenkins/webhook/WebhookJobProperty.java`.
- [ ] T035 [US5] Implement administrator settings for feature enabled/hidden state, bounded worker count, default history limit, callback timeout, and optional callback host allow-list in `core/src/main/java/jenkins/webhook/WebhookGlobalConfiguration.java` and `core/src/main/resources/jenkins/webhook/WebhookGlobalConfiguration/config.jelly`; use `data-model.md` definitions for `Webhook Global Configuration.enabled`, `Webhook Global Configuration.hidden`, `Webhook Global Configuration.workerCount`, `Webhook Global Configuration.defaultHistoryLimit`, `Webhook Global Configuration.callbackTimeoutSeconds`, and `Webhook Global Configuration.callbackAllowedHosts`.
- [ ] T036 [US5] Implement administrator-only delivery outcome, acknowledgement latency, queue depth, time-to-first-build, and callback success/failure diagnostics in `core/src/main/java/jenkins/webhook/WebhookMetrics.java`, `core/src/main/java/jenkins/webhook/WebhookGlobalConfiguration.java`, and `core/src/main/resources/jenkins/webhook/WebhookGlobalConfiguration/diagnostics.jelly`.
- [ ] T037 [US5] Add authorized conversion for eligible `AbstractProject` remote-build tokens to Generic hooks while retaining the existing token and remote-build endpoint in `core/src/main/java/jenkins/webhook/WebhookRemoteBuildConversionAction.java` and `core/src/main/java/hudson/model/AbstractProject.java`.

**Checkpoint**: Owners, administrators, CLI/API clients, and legacy remote-build users can manage and migrate hooks through the supported interfaces.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the feature meets its end-to-end operating expectations across user stories.

- [ ] T038 Add end-to-end JenkinsRule coverage for the quickstart's signed Generic delivery, query override, filtered/duplicate/disabled outcomes, redelivery, callback, diagnostics, and legacy conversion scenarios in `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`.
- [ ] T039 Run the focused webhook validation command documented in `specs/001-webhook-triggers/quickstart.md` and resolve failures in `core/src/main/java/jenkins/webhook/WebhookRootAction.java`, `core/src/main/java/jenkins/webhook/WebhookDeliveryStore.java`, `core/src/main/java/jenkins/webhook/WebhookCallbackDispatcher.java`, `core/src/test/java/jenkins/webhook/WebhookProviderTest.java`, `core/src/test/java/jenkins/webhook/WebhookReceiverTest.java`, `core/src/test/java/jenkins/webhook/WebhookPersistenceTest.java`, and `core/src/test/java/jenkins/webhook/WebhookIntegrationTest.java`.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes the feature locations.
- **Foundational (Phase 2)**: Depends on Setup and blocks story implementation because the receiver must bypass crumbs narrowly and scheduled work must preserve hook-owner identity.
- **User Stories (Phases 3-7)**: Depend on the shared foundation. Implement in priority order for the MVP, then continue incrementally.
- **Polish (Phase 8)**: Depends on the implemented stories selected for release.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; establishes hook configuration, registry, receiver, and base dispatch.
- **US2 (P1)**: Builds on US1's authenticated receipt and dispatcher so filters, mappings, and multiple targets can be applied.
- **US3 (P1)**: Builds on US1 receipts and US2 processing to provide durable diagnostic views and replay of real request data.
- **US4 (P2)**: Builds on US1 build scheduling and US2 callback destination mapping; uses US3 delivery persistence and history presentation.
- **US5 (P2)**: Completes and exposes the hook lifecycle from US1, the delivery API/history from US3, and the callback/admin integration from US4. Job DSL and Configuration-as-Code adapter validation occurs in their separate plugin repositories, as scoped in `plan.md`.

### Within Each User Story

- Write the listed focused tests before the corresponding implementation and make them fail for the missing behavior.
- Within US1, hook and delivery models plus durable receipt storage precede registry, receiver, and dispatch integration.
- Within US2, event filtering and parameter mapping are independent files; integrate them into the dispatcher after both are available.
- Within US3, US1's persisted delivery model/store precede history export and redelivery.
- Within US4, persist callback outcomes before dispatching callbacks; build completion tracking invokes the callback service.
- Within US5, mutation, CLI, API, global configuration, diagnostics, and legacy conversion can be split across separate files once the preceding story contracts exist.

### Parallel Opportunities

- Phase 2: T002 and T003 edit separate files and can proceed in parallel.
- US1: T004 and T005 are independent test files; provider adapters T010 can proceed independently of model and registry work after the shared interfaces are agreed.
- US2: T014, T015, T016, and T017 use separate test/implementation files; T018 integrates their completed behavior.
- US3: T019 and T020 are separate test files; T021 extends the store after US1's receipt foundation, while T022 and T023 build separate history and redelivery surfaces.
- US4: T024 and T025 are separate test files; T026 defines the outcome model before T027-T029 integrate callback processing and history display.
- US5: T030 and T031 are separate test files; CLI commands T033 and global configuration T035 can proceed in parallel after the hook/property interfaces are stable.
## Parallel Example: User Story 1

```bash
# Author independent receiver/provider tests in parallel:
Task: "T004 Add provider proof and raw-body verification tests in core/src/test/java/jenkins/webhook/WebhookProviderTest.java"
Task: "T005 Add endpoint response, disabled-hook, and secret disclosure tests in core/src/test/java/jenkins/webhook/WebhookReceiverTest.java"
```

## Parallel Example: User Story 2

```bash
# Start the independent filter/mapping tests and implementation together:
Task: "T014 Add JSON path, truncation, and query override tests in core/src/test/java/jenkins/webhook/WebhookParameterMapperTest.java"
Task: "T015 Add event/reference and additional-target tests in core/src/test/java/jenkins/webhook/WebhookFilteringTest.java"
Task: "T016 Implement provider-aware event/reference filtering in core/src/main/java/jenkins/webhook/WebhookEventFilter.java"
Task: "T017 Implement JSON path resolution and provider mappings in core/src/main/java/jenkins/webhook/WebhookParameterMapper.java"

# Integrate once those independent components are ready:
Task: "T018 Apply mappings, query overrides, target parameters, and per-target authorization in core/src/main/java/jenkins/webhook/WebhookDeliveryProcessor.java"
```

## Parallel Example: User Story 3

```bash
# Author persistence and history permission tests in separate files:
Task: "T019 Add atomic persistence, recovery, retention, duplicate, and redelivery tests in core/src/test/java/jenkins/webhook/WebhookPersistenceTest.java"
Task: "T020 Add history permissions, audit, and redaction tests in core/src/test/java/jenkins/webhook/WebhookHistoryTest.java"
```

## Parallel Example: User Story 4

```bash
# Cover callback transport separately from build-to-callback lifecycle integration:
Task: "T024 Add callback transport and retry tests in core/src/test/java/jenkins/webhook/WebhookCallbackTest.java"
Task: "T025 Add callback lifecycle tests in core/src/test/java/jenkins/webhook/WebhookCallbackIntegrationTest.java"
```

## Parallel Example: User Story 5

```bash
# Cover management interfaces and administrator/legacy behavior in separate suites:
Task: "T030 Add API, CLI, permissions, and configuration round-trip tests in core/src/test/java/jenkins/webhook/WebhookManagementTest.java"
Task: "T031 Add global configuration and remote-build conversion tests in core/src/test/java/jenkins/webhook/WebhookGlobalConfigurationTest.java"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1: hook property/registry, provider proof, receiver, owner-authorized queue scheduling, and initial creation UI.
3. Validate the US1 independent test criteria and stop at the US1 checkpoint for the smallest useful release.

### Incremental Delivery

1. Add US2 filtering, parameter mapping, query overrides, and additional jobs.
2. Add US3 durable history, safe API/UI views, duplicate handling, and redelivery.
3. Add US4 asynchronous callbacks and callback outcome history.
4. Add US5 lifecycle management, CLI/API coverage, administrator controls and diagnostics, and legacy remote-build conversion.
5. Complete Phase 8 end-to-end validation.

### Parallel Team Strategy

Complete Setup and Foundational work first. After US1 defines stable hook and dispatcher interfaces, assign independent test files, provider adapters, mapping/filter components, callback transport, CLI commands, and global configuration to separate contributors; integrate each story at its checkpoint.

## Notes

- `[P]` tasks edit independent files and have no dependency on incomplete tasks.
- Each story's independent test criteria are stated at the start of its phase.
- Data-model citations point implementers to canonical field constraints instead of duplicating constraint prose in task descriptions.
- The plan identifies Job DSL and Configuration-as-Code as external plugin repositories, so core tasks preserve the property seam and document the compatibility handoff.

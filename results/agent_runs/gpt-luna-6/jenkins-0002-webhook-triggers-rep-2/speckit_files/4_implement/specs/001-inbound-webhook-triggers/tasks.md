---

description: "Task list for Inbound Webhook Triggers"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: The feature spec does not explicitly request test implementation tasks. Each story below has independent test criteria; no test checklist items are generated.

**Organization**: Tasks are grouped by user story to enable independent implementation and delivery.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it uses different files and has no incomplete-task dependency.
- **[Story]**: User story mapping from `spec.md`.
- Descriptions identify implementation file paths.

## Path Conventions

- Jenkins core implementation: `core/src/main/java/jenkins/webhook/`
- Webhook queue security: `core/src/main/java/jenkins/webhook/security/`
- CLI commands: `core/src/main/java/hudson/cli/`
- Views and messages: `core/src/main/resources/jenkins/webhook/`
- Controller integration is in the existing `test` module if needed by later test work.

---

## Phase 1: Setup

**Purpose**: Establish the planned core package before adding the feature implementation.

- [X] T001 Add the webhook package declaration and package documentation in `core/src/main/java/jenkins/webhook/package-info.java`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist shared hook and delivery data and provide dispatch infrastructure required by the user stories.

- [X] T002 [P] Implement `WebhookJobProperty`, `Hook`, `ParameterMapping`, and `HookAuditEntry` persistence in `core/src/main/java/jenkins/webhook/WebhookJobProperty.java`, `core/src/main/java/jenkins/webhook/Hook.java`, `core/src/main/java/jenkins/webhook/ParameterMapping.java`, and `core/src/main/java/jenkins/webhook/HookAuditEntry.java`; follow `data-model.md` definitions for `Hook.id`, `Hook.name`, `Hook.provider`, `Hook.secret`, `Hook.selectedEvents`, `Hook.refPattern`, `Hook.parameterMappings`, `Hook.additionalTargets`, `Hook.callbackUrl`, `Hook.enabled`, `Hook.ownerId`, `Hook.createdAt`, `Hook.createdBy`, `Hook.updatedAt`, `Hook.updatedBy`, `Hook.auditHistory`, `ParameterMapping.parameterName`, `ParameterMapping.jsonPath`, and `ParameterMapping.source`.
- [X] T003 [P] Implement per-job, per-hook durable delivery records, retained-ID index, atomic ID reservation, and retention eviction in `core/src/main/java/jenkins/webhook/Delivery.java` and `core/src/main/java/jenkins/webhook/DeliveryStore.java`; use the canonical field definitions in `data-model.md` for `Delivery.recordId`, `Delivery.hookId`, `Delivery.providerDeliveryId`, `Delivery.receivedAt`, `Delivery.sourceAddress`, `Delivery.headers`, `Delivery.queryParameters`, `Delivery.body`, `Delivery.event`, `Delivery.ref`, `Delivery.outcome`, `Delivery.reason`, `Delivery.mappedParameters`, `Delivery.buildAttempts`, `Delivery.callback`, `Delivery.sourceRecordId`, and `Delivery.redelivery`.
- [X] T004 [P] Add persisted controller-wide webhook settings and validation in `core/src/main/java/jenkins/webhook/WebhookConfiguration.java`; follow `data-model.md` for `InstanceWebhookSettings.enabled`, `InstanceWebhookSettings.dispatcherWorkerCount`, `InstanceWebhookSettings.perHookHistoryLimit`, and `InstanceWebhookSettings.callbackTimeoutSeconds`.
- [X] T005 Implement the bounded delivery dispatcher and startup recovery for durable queued/in-progress deliveries in `core/src/main/java/jenkins/webhook/WebhookDispatcher.java`.

**Checkpoint**: Shared persisted state and dispatch infrastructure are ready for story implementation.

---

## Phase 3: User Story 1 - Configure a secure job hook (Priority: P1) 🎯 MVP

**Goal**: Let an authorized job owner configure a provider hook and securely trigger the job under the hook owner's authority.

**Independent Test**: Create an enabled hook, submit a matching request signed with its secret, and verify that a build is queued as the owner. Submit requests with missing and invalid proof and verify that they are rejected without builds; verify disabled hooks acknowledge valid requests without dispatch.

### Implementation for User Story 1

- [X] T006 [US1] Implement shared hook creation, editing, enable/disable, deletion, secret regeneration, explicit ownership transfer, and audit mutation services in `core/src/main/java/jenkins/webhook/HookService.java`; require `Item.CONFIGURE`, preserve owner identity on ordinary edits, and populate `HookAuditEntry.timestamp`, `HookAuditEntry.actorId`, `HookAuditEntry.action`, `HookAuditEntry.changedFields`, `HookAuditEntry.previousOwnerId`, and `HookAuditEntry.newOwnerId` as defined in `data-model.md`.
- [X] T007 [P] [US1] Implement GitHub, GitLab, Bitbucket Cloud, and Generic request authentication and normalization in `core/src/main/java/jenkins/webhook/provider/ProviderAdapter.java`, `core/src/main/java/jenkins/webhook/provider/GitHubAdapter.java`, `core/src/main/java/jenkins/webhook/provider/GitLabAdapter.java`, `core/src/main/java/jenkins/webhook/provider/BitbucketCloudAdapter.java`, and `core/src/main/java/jenkins/webhook/provider/GenericAdapter.java`; verify raw-body HMAC/token proof using constant-time comparisons and support GitHub form payload parsing after signature verification.
- [X] T008 [US1] Implement the POST-only opaque-ID ingress endpoint in `core/src/main/java/jenkins/webhook/WebhookRootAction.java`; enforce instance enablement, 5 MB size and content-type validation, 404 for unknown IDs, 403 and a rejected record for invalid proof, 202 plus a delivery ID for valid deliveries, durable deduplication reservation before acknowledgment, and asynchronous dispatch.
- [X] T009 [P] [US1] Implement owner-authorized scheduling and queue authentication in `core/src/main/java/jenkins/webhook/security/WebhookQueueItemAuthenticator.java` and `core/src/main/java/jenkins/webhook/security/WebhookQueueAction.java`; check the hook owner's current `Item.BUILD` permission for each target and never fall back to SYSTEM or another user.
- [X] T010 [US1] Implement job Webhooks configuration UI for creating and editing hooks in `core/src/main/java/jenkins/webhook/WebhookJobProperty.java` and `core/src/main/resources/jenkins/webhook/WebhookJobProperty/config.jelly`; reveal a generated secret only at creation/regeneration and allow a user-selected secret only for GitLab.
- [X] T011 [US1] Implement provider event defaults and job-target scheduling integration in `core/src/main/java/jenkins/webhook/WebhookBuildScheduler.java`; schedule the owning job with the hook owner's authority and record scheduling failures without disclosing secret material.

**Checkpoint**: A configured hook authenticates requests, acknowledges valid deliveries, and can securely start its own job.

---

## Phase 4: User Story 2 - Filter and direct builds from a delivery (Priority: P1)

**Goal**: Filter by provider event and ref, map payload/query values to parameters, and fan out to configured jobs.

**Independent Test**: Configure one accepted event/ref, two body mappings, a query override, and an additional target. Verify matching deliveries pass the effective parameters to supported targets, non-matching deliveries are recorded as filtered, oversized mapped values are capped, and unsupported target parameters are omitted.

### Implementation for User Story 2

- [X] T012 [P] [US2] Implement the bounded JSON path selector and provider default mappings in `core/src/main/java/jenkins/webhook/JsonValueSelector.java` and `core/src/main/java/jenkins/webhook/ParameterMapper.java`; support root, property, array-index, and quoted-property selectors, omit unsupported/missing/non-scalar values with diagnostics, and apply the UTF-8 value cap described by `data-model.md` for `ParameterMapping.jsonPath` and `Delivery.mappedParameters`.
- [X] T013 [US2] Implement event/ref extraction, event selection, and case-sensitive whole-string glob filtering in `core/src/main/java/jenkins/webhook/DeliveryProcessor.java`; use `data-model.md` definitions for `Delivery.event`, `Delivery.ref`, `Delivery.outcome`, and `Delivery.reason` when persisting normalized values and filter decisions.
- [X] T014 [US2] Apply query-string overrides after body mapping and select only parameters defined by each target job in `core/src/main/java/jenkins/webhook/ParameterMapper.java` and `core/src/main/java/jenkins/webhook/WebhookBuildScheduler.java`.
- [X] T015 [US2] Resolve the hook's own job plus each configured full-name additional target independently and continue fan-out after individual target failures in `core/src/main/java/jenkins/webhook/WebhookBuildScheduler.java`; implement `BuildAttempt.targetFullName`, `BuildAttempt.status`, `BuildAttempt.reason`, `BuildAttempt.queueId`, `BuildAttempt.runExternalizableId`, `BuildAttempt.buildNumber`, `BuildAttempt.buildUrl`, and `BuildAttempt.result` according to `data-model.md`.

**Checkpoint**: Matching deliveries map and filter values correctly, and fan-out processes each target independently.

---

## Phase 5: User Story 3 - Diagnose deliveries and safely retry them (Priority: P2)

**Goal**: Let job readers inspect retained delivery decisions and redeliver an accepted record with a new linked identity.

**Independent Test**: Inspect accepted, filtered, duplicate, disabled, and rejected records, including masked authentication headers and reasons. Redeliver an accepted record as a read-authorized user and verify processing repeats under a fresh record/delivery ID linked to its source.

### Implementation for User Story 3

- [X] T016 [US3] Complete retained-history deduplication behavior in `core/src/main/java/jenkins/webhook/DeliveryStore.java` and `core/src/main/java/jenkins/webhook/DeliveryProcessor.java`; record repeated retained provider IDs as duplicate with a link to the first record and do not schedule builds for them.
- [X] T017 [P] [US3] Implement the job Deliveries list and detail views in `core/src/main/resources/jenkins/webhook/WebhookAction/index.jelly` and `core/src/main/resources/jenkins/webhook/WebhookAction/delivery.jelly`; require `Item.READ` and display headers, query, body, mappings, filtering reasons, builds, and callback outcome while masking provider authentication header values.
- [X] T018 [US3] Implement delivery redelivery service and job action in `core/src/main/java/jenkins/webhook/RedeliveryService.java` and `core/src/main/java/jenkins/webhook/WebhookAction.java`; require `Item.READ`, skip provider-secret validation, create a fresh ID, link `Delivery.sourceRecordId`, set `Delivery.redelivery`, and re-run filtering, mapping, and scheduling.
- [X] T019 [US3] Apply configured per-hook retention and remove evicted records and their deduplication IDs together in `core/src/main/java/jenkins/webhook/DeliveryStore.java`; use `InstanceWebhookSettings.perHookHistoryLimit` from `data-model.md` and recover retained records/indexes after controller restart.

**Checkpoint**: Readers can explain delivery outcomes from history and safely request a linked redelivery.

---

## Phase 6: User Story 4 - Receive the result of started builds (Priority: P2)

**Goal**: Notify the selected HTTP callback once all builds from a delivery finish and retain the final callback outcome.

**Independent Test**: Trigger one and multiple builds with a callback configured per request and by default. Verify one callback is sent only after all builds complete, contains per-build and aggregate results, and its final status and response text appear in delivery history after success or retry exhaustion.

### Implementation for User Story 4

- [X] T020 [US4] Persist run completion updates and detect when every scheduled build attempt has finished in `core/src/main/java/jenkins/webhook/WebhookRunListener.java`; update `BuildAttempt.status`, `BuildAttempt.result`, and run identity fields from `data-model.md` without blocking build completion.
- [X] T021 [US4] Implement callback selection, payload serialization, proxy-aware HTTP delivery, redirects, timeout, and retry/backoff policy in `core/src/main/java/jenkins/webhook/CallbackDispatcher.java`; populate `CallbackResult.url`, `CallbackResult.overallResult`, `CallbackResult.attemptCount`, `CallbackResult.lastHttpStatus`, `CallbackResult.latencyMillis`, `CallbackResult.responseText`, `CallbackResult.state`, and `CallbackResult.completedAt` according to `data-model.md`.
- [X] T022 [US4] Connect completed deliveries to the bounded callback work queue and persist callback outcomes for job readers in `core/src/main/java/jenkins/webhook/WebhookDispatcher.java` and `core/src/main/java/jenkins/webhook/DeliveryStore.java`; do not send a callback when no build started.

**Checkpoint**: Each delivery that starts builds receives one final aggregate result callback, with durable visible outcome.

---

## Phase 7: User Story 5 - Manage hooks using existing job workflows (Priority: P3)

**Goal**: Support API, CLI, configuration round-tripping, global settings, and legacy remote-trigger conversion.

**Independent Test**: Create, list, and delete hooks through supported interfaces without exposing secrets in listings; export and restore job configuration; convert a legacy remote-trigger job and verify the old remote trigger continues to work.

### Implementation for User Story 5

- [X] T023 [US5] Implement the documented JSON management routes for hook list/create/delete, delivery list/detail, and redelivery in `core/src/main/java/jenkins/webhook/WebhookApi.java`; enforce `Item.READ` or `Item.CONFIGURE` per `contracts/webhook-http.md`, use the shared hook/redelivery services, and reveal generated secrets only in create/regenerate responses.
- [X] T024 [P] [US5] Implement `webhook-list`, `webhook-create`, `webhook-delete`, and `webhook-redeliver` CLI commands in `core/src/main/java/hudson/cli/WebhookListCommand.java`, `core/src/main/java/hudson/cli/WebhookCreateCommand.java`, `core/src/main/java/hudson/cli/WebhookDeleteCommand.java`, and `core/src/main/java/hudson/cli/WebhookRedeliverCommand.java`; follow `contracts/webhook-cli.md` for permissions, output, and secret visibility.
- [X] T025 [P] [US5] Add administrator controls for instance enablement, dispatcher worker count, per-hook history limit, and callback timeout in `core/src/main/resources/jenkins/webhook/WebhookConfiguration/config.jelly` using persisted `InstanceWebhookSettings` from `data-model.md`.
- [X] T026 [US5] Verify and implement job configuration export/import round-tripping for hooks and settings through `core/src/main/java/jenkins/webhook/WebhookJobProperty.java`; ensure API listings and exported JSON never expose `Hook.secret`.
- [X] T027 [US5] Add the authorized conversion action for legacy remote-trigger tokens in `core/src/main/java/jenkins/webhook/LegacyRemoteTriggerConverter.java` and `core/src/main/resources/jenkins/webhook/LegacyRemoteTriggerConverter/config.jelly`; create a Generic hook owned by the converting user while retaining the existing legacy token and behavior.
- [X] T028 [US5] Add operator and user documentation for provider setup, Generic signed curl delivery, permissions, CLI/API management, migration, and configured settings in `core/src/main/resources/jenkins/webhook/help-webhooks.html`.

**Checkpoint**: The same hook configuration is manageable through job workflows, and migration preserves existing remote triggering.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete cross-story behavior and make the documented end-to-end path executable.

- [X] T029 [P] Reconcile response codes, payload shapes, permission checks, and secret redaction across `core/src/main/java/jenkins/webhook/WebhookRootAction.java`, `core/src/main/java/jenkins/webhook/WebhookApi.java`, and `core/src/main/java/hudson/cli/` against `spec.md`, `contracts/webhook-http.md`, and `contracts/webhook-cli.md`.
- [X] T030 [P] Update `specs/001-inbound-webhook-triggers/quickstart.md` with the final endpoint, CLI output, and UI/API paths after implementation stabilizes.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes the feature package; no other feature work is required first.
- **Foundational (Phase 2)**: T002–T005 depend on the package setup and block all story work.
- **User Stories (Phases 3–7)**: Each story begins after Phase 2. Stories are organized for independent delivery; some service surfaces share the foundational property, store, and dispatcher.
- **Polish (Phase 8)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; provides secure hook configuration and ingress.
- **User Story 2 (P1)**: Starts after Phase 2; uses the authenticated ingress and scheduler from US1, so complete US1's T007–T011 before its end-to-end behavior.
- **User Story 3 (P2)**: Starts after Phase 2; uses delivery persistence from Phase 2 and ingress/processing from US1/US2.
- **User Story 4 (P2)**: Starts after Phase 2; depends on scheduled build tracking from US2 and retained deliveries from Phase 2.
- **User Story 5 (P3)**: Starts after Phase 2; management surfaces call the shared hook and redelivery services from US1 and US3.

### Parallel Opportunities

- In Phase 2, T002, T003, and T004 touch separate model/configuration files and can proceed in parallel; T005 follows the delivery store and configuration interfaces.
- In US1, provider adapters (T007) and queue authentication (T009) use separate files and can proceed in parallel after the shared model is available.
- In US2, selector/mapping work (T012) and event/ref processing (T013) can proceed in parallel; target fan-out (T015) follows the scheduler contract.
- In US3, delivery views (T017) can proceed separately from redelivery service work (T018); retention (T019) shares the store with duplicate handling (T016) and should follow it.
- In US5, CLI commands (T024) and administrator settings UI (T025) use separate files and can proceed in parallel.

### Within Each User Story

- Implement model/storage before services that consume it.
- Complete request authentication and ownership enforcement before provider delivery can schedule builds.
- Complete event/ref filtering and parameter mapping before fan-out is considered complete.
- Persist build completion before dispatching the aggregate callback.
- Reuse the shared service layer for UI, JSON API, and CLI behavior.

---

## Parallel Example: User Story 1

```bash
# After T002–T005 are complete, these tasks use separate files:
Task: "Implement provider adapters in core/src/main/java/jenkins/webhook/provider/"
Task: "Implement owner queue authentication in core/src/main/java/jenkins/webhook/security/"
```

## Parallel Example: User Story 5

```bash
# Once the shared services exist, management surfaces can be implemented separately:
Task: "Implement CLI commands in core/src/main/java/hudson/cli/"
Task: "Add global webhook settings UI in core/src/main/resources/jenkins/webhook/WebhookConfiguration/config.jelly"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete User Story 1 to configure a secure hook and trigger its own job.
3. Validate the story independently using its valid, invalid-secret, and disabled-hook criteria.
4. Deliver this secure single-job flow as the first increment.

### Incremental Delivery

1. Add User Story 2 for filtering, mappings, query overrides, and fan-out.
2. Add User Story 3 for delivery diagnosis, retention, deduplication, and redelivery.
3. Add User Story 4 for completion callbacks.
4. Add User Story 5 for management workflows and migration.
5. Complete cross-cutting contract and quickstart reconciliation.

### Parallel Team Strategy

1. Complete Setup and Foundational phases before story work.
2. Work on independent provider, queue security, UI, CLI, and settings files in parallel where the dependency notes allow.
3. Integrate each story against the shared hook, delivery, and dispatcher services before declaring its checkpoint complete.

---

## Notes

- `[P]` marks tasks that can proceed concurrently without editing the same files or depending on unfinished work.
- Every implementation task maps to one or more spec stories; non-story labels are used only for setup, shared foundation, and polish.
- Model constraints are cited from `data-model.md` at their implementing tasks so that document remains canonical.

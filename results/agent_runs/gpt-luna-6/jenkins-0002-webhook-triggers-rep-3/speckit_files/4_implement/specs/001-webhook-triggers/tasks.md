---

description: "Task list for inbound webhook triggers"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-webhook-triggers/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/webhook-api.md`, `quickstart.md`

**Tests**: Test tasks are included because the specification has mandatory independent test criteria and a feature quickstart with explicit validation scenarios.

**Organization**: Tasks are grouped by user story to allow each increment to be implemented and verified independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it uses separate files and has no dependency on unfinished work.
- **[Story]**: User story label from `spec.md`.
- Every implementation and test task names its target file path.

## Path Conventions

- Jenkins core implementation: `core/src/main/java/jenkins/webhook/`
- Server-rendered UI: `core/src/main/resources/jenkins/webhook/`
- Core tests: `core/src/test/java/jenkins/webhook/`
- Existing remote-trigger help: `war/src/main/webapp/help/project-config/triggerRemotely.html`

## Phase 1: Setup

**Purpose**: Project initialization and basic structure

The Java 21 Maven core module, Jenkins test harness, and source/resource/test roots described in `plan.md` already exist. No project initialization task is required.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared configuration, persistence, and asynchronous admission needed by all user stories.

- [X] T001 Add administrator settings for instance enablement, bounded processing capacity, per-hook history retention, callback timeout, and callback host allowlist in `core/src/main/java/jenkins/webhook/WebhookConfiguration.java` and `core/src/main/resources/jenkins/webhook/WebhookConfiguration/config.jelly`, following `specs/001-webhook-triggers/data-model.md` (`Global Webhook Configuration.feature enabled flag`, `Global Webhook Configuration.bounded processing/admission capacity`, `Global Webhook Configuration.default per-hook delivery history size`, `Global Webhook Configuration.callback timeout`, `Global Webhook Configuration.administrator allowlist of callback host origins`).
- [X] T002 Implement the persisted optional job property and hook configuration models, including validation, secret storage, timestamps, and secret-free audit events, in `core/src/main/java/jenkins/webhook/WebhookJobProperty.java`, following `specs/001-webhook-triggers/data-model.md` (`Hook.id`, `Hook.name`, `Hook.provider`, `Hook.secret`, `Hook.events`, `Hook.refPattern`, `Hook.mappings`, `Hook.additionalTargets`, `Hook.callbackUrl`, `Hook.enabled`, `Hook.ownerId`, `Hook.createdAt`, `Hook.updatedAt`, `Hook.auditEvents`, `ParameterMapping.name`, `ParameterMapping.selector`, `HookAuditEvent.timestamp`, `HookAuditEvent.actorId`, `HookAuditEvent.operation`, `HookAuditEvent.changedFields`, `HookAuditEvent.previousOwnerId`, `HookAuditEvent.newOwnerId`).
- [X] T003 Implement durable per-job delivery records, atomic persistence, per-hook deduplication tombstones, bounded visible history pruning, and pending-record recovery in `core/src/main/java/jenkins/webhook/DeliveryStore.java`, following `specs/001-webhook-triggers/data-model.md` (`Delivery.recordId`, `Delivery.deliveryId`, `Delivery.hookId`, `Delivery.originalDeliveryId`, `Delivery.receivedAt`, `Delivery.sourceAddress`, `Delivery.provider`, `Delivery.event`, `Delivery.ref`, `Delivery.requestHeaders`, `Delivery.queryParameters`, `Delivery.body`, `Delivery.state`, `Delivery.reason`, `Delivery.mappedParameters`, `Delivery.builds`, `Delivery.callback`, `Delivery.deliveryKey`, `BuildTarget.full job name`, `BuildOutcome.queue/build identifier`, `BuildOutcome.number`, `BuildOutcome.URL`, `BuildOutcome.final Jenkins result`, `BuildOutcome.target-specific failure`, `CallbackOutcome.destination`, `CallbackOutcome.attempt count`, `CallbackOutcome.HTTP status`, `CallbackOutcome.elapsed latency`, `CallbackOutcome.response text`, `CallbackOutcome.terminal status`, `CallbackOutcome.last error`).
- [X] T004 Implement bounded asynchronous admission and startup recovery coordination in `core/src/main/java/jenkins/webhook/WebhookService.java`; persist each accepted attempt and its delivery key before acknowledgment, suppress concurrent duplicate admission, and return overload when capacity is exhausted, using `Delivery.state` and `Delivery.deliveryKey` in `specs/001-webhook-triggers/data-model.md`.

**Checkpoint**: Shared configuration and durable delivery admission are ready for story implementation.

---

## Phase 3: User Story 1 - Configure an authenticated webhook (Priority: P1) 🎯 MVP

**Goal**: Let an authorized job user create an authenticated hook and trigger its job under the saved owner's authority.

**Independent Test**: Create a hook, send a matching authenticated delivery and confirm one build starts; send missing or invalid proof and confirm no build starts. Also verify a target the hook owner cannot build is not scheduled.

### Tests for User Story 1

- [X] T005 [P] [US1] Add Jenkins harness coverage for hook creation, secret round-trip without secret disclosure in projections, audit events, edit ownership retention, and explicit ownership transfer in `core/src/test/java/jenkins/webhook/WebhookJobPropertyTest.java`.
- [X] T006 [P] [US1] Add ingress tests for exact-body signature verification, provider token verification, unsupported content types, malformed payloads, oversized bodies, unknown IDs, disabled hooks, and response codes in `core/src/test/java/jenkins/webhook/WebhookRootActionTest.java`.
- [X] T007 [P] [US1] Add queue authorization tests proving builds run as the hook owner, require `Item.BUILD` on each target, and do not use `SYSTEM` to bypass authorization in `core/src/test/java/jenkins/webhook/WebhookQueueTest.java`.

### Implementation for User Story 1

- [X] T008 [US1] Implement item-scoped create, edit, delete, regenerate-secret, and take-ownership actions plus the job configuration form in `core/src/main/java/jenkins/webhook/WebhookAction.java`, `core/src/main/resources/jenkins/webhook/WebhookJobProperty/config.jelly`, and `core/src/main/resources/jenkins/webhook/WebhookAction/index.jelly`; enforce the 20-hook limit, unique non-empty names, generated opaque IDs, one-time secret display, and unchanged owner on ordinary edits using `specs/001-webhook-triggers/data-model.md` (`Hook.id`, `Hook.name`, `Hook.secret`, `Hook.ownerId`, `Hook.createdAt`, `Hook.updatedAt`, `Hook.auditEvents`).
- [X] T009 [US1] Implement the public `POST /webhook/{hookId}` ingress route in `core/src/main/java/jenkins/webhook/WebhookRootAction.java`; authenticate the exact received bytes before parsing, support JSON and GitHub form `payload`, enforce the 5 MiB limit, record attributable rejection/disabled outcomes, and return the contract's 202/400/403/404/413/503 responses without exposing credentials.
- [X] T010 [US1] Add a path-limited crumb exclusion for only the provider ingress route in `core/src/main/java/jenkins/webhook/WebhookCrumbExclusion.java`; leave item action mutations protected by normal Jenkins crumb checks.
- [X] T011 [US1] Schedule the hook's own job using its saved owner identity and normal queue authorization in `core/src/main/java/jenkins/webhook/WebhookQueueItemAuthenticator.java` and `core/src/main/java/jenkins/webhook/WebhookService.java`; resolve the owner at dispatch time, check `Item.BUILD`, attach delivery correlation metadata, and record unresolved-owner or unauthorized-target failure without privilege escalation, following `specs/001-webhook-triggers/data-model.md` (`Hook.ownerId`, `BuildTarget`, `BuildOutcome`).

**Checkpoint**: An authorized job owner can configure a hook and securely trigger the owned job; invalid credentials never schedule builds.

---

## Phase 4: User Story 2 - Filter deliveries and map build inputs (Priority: P1)

**Goal**: Apply provider event/ref filters, map payload and query values to declared parameters, and optionally trigger additional authorized jobs.

**Independent Test**: Configure an event/ref filter and mappings; verify matching and non-matching deliveries, query override precedence, 4 KiB value bounds, and applicable parameters on each authorized target.

### Tests for User Story 2

- [X] T012 [P] [US2] Add provider extraction tests for event, delivery ID, ref, Generic default event, supported starter mapping selectors, and missing provider fields in `core/src/test/java/jenkins/webhook/ProviderTest.java`.
- [X] T013 [P] [US2] Add selector parser tests for root values, dot properties, quoted keys, numeric array indexes, invalid syntax, missing/null values, scalar conversion, and compact object/array JSON conversion in `core/src/test/java/jenkins/webhook/PayloadSelectorTest.java`.
- [X] T014 [P] [US2] Add delivery-processing tests for event/ref filtering, explanatory filter reasons, body mapping, query precedence, value limits, undeclared parameter omission, and additional-target failures in `core/src/test/java/jenkins/webhook/WebhookMappingTest.java`.

### Implementation for User Story 2

- [X] T015 [P] [US2] Implement provider-specific event, delivery ID, and ref extraction for GitHub, GitLab, Bitbucket Cloud, and Generic in `core/src/main/java/jenkins/webhook/Provider.java`, following the header and selector contract in `specs/001-webhook-triggers/contracts/webhook-api.md`.
- [X] T016 [P] [US2] Implement the restricted payload selector parser and bounded value conversion in `core/src/main/java/jenkins/webhook/PayloadSelector.java`; support root, properties, quoted property names, and numeric array indexes, and omit missing/null values as defined by `specs/001-webhook-triggers/data-model.md` (`ParameterMapping.selector`, `ParameterMapping.selected string value`).
- [X] T017 [US2] Add provider event choices, Generic free-text event input, optional ref pattern, editable starter mappings, and additional target configuration to `core/src/main/resources/jenkins/webhook/WebhookJobProperty/config.jelly` and validation in `core/src/main/java/jenkins/webhook/WebhookJobProperty.java`, following `specs/001-webhook-triggers/data-model.md` (`Hook.events`, `Hook.refPattern`, `Hook.mappings`, `Hook.additionalTargets`, `ParameterMapping.name`, `ParameterMapping.selector`).
- [X] T018 [US2] Apply event and glob-style ref filters, extract and merge mapped body/query values with query precedence, cap each value at 4 KiB, and persist understandable filter/mapping outcomes in `core/src/main/java/jenkins/webhook/WebhookService.java`, following `specs/001-webhook-triggers/data-model.md` (`Delivery.event`, `Delivery.ref`, `Delivery.reason`, `Delivery.mappedParameters`, `ParameterMapping.selected string value`).
- [X] T019 [US2] Schedule configured additional targets independently, filter mapped values against each target's declared parameter definitions, enforce the hook owner's `Item.BUILD` permission per target, and record unavailable/unauthorized target failures while continuing other targets in `core/src/main/java/jenkins/webhook/WebhookService.java`, following `specs/001-webhook-triggers/data-model.md` (`Hook.additionalTargets`, `BuildTarget`, `BuildOutcome`).

**Checkpoint**: Matching deliveries pass through filters and deliver only applicable, bounded parameters to authorized targets.

---

## Phase 5: User Story 3 - Inspect and redeliver a delivery (Priority: P2)

**Goal**: Let read-authorized users diagnose recent delivery attempts and redeliver an authenticated stored request under current hook rules.

**Independent Test**: Inspect a filtered request as a read-only user, verify secret/signature masking and its filter reason, then redeliver after changing the filter and confirm a new record linked to the original is processed.

### Tests for User Story 3

- [X] T020 [P] [US3] Add tests for history retention, duplicate-attempt records, delivery list/detail projections, `Item.READ` access, and masking of credential-bearing headers in `core/src/test/java/jenkins/webhook/WebhookActionTest.java`.
- [X] T021 [P] [US3] Add redelivery tests proving only previously authenticated stored requests can be replayed, the original signature check is skipped, current filters/mappings are applied, and a new delivery ID links to the original in `core/src/test/java/jenkins/webhook/WebhookRedeliveryTest.java`.

### Implementation for User Story 3

- [X] T022 [US3] Implement `Item.READ`-protected hook delivery list and detail routes with stable JSON projections and `Item.READ`/`Item.CONFIGURE` boundaries in `core/src/main/java/jenkins/webhook/WebhookAction.java`; include configured recent history, source, event, identifier, outcome, builds, and callback status.
- [X] T023 [US3] Add the delivery list and detail views in `core/src/main/resources/jenkins/webhook/WebhookAction/deliveries.jelly` and `core/src/main/resources/jenkins/webhook/WebhookAction/delivery.jelly`; show received headers, query values, body, mappings, filter reason, builds, and callback details while masking token/signature values in views and JSON projections.
- [X] T024 [US3] Implement read-authorized redelivery in `core/src/main/java/jenkins/webhook/WebhookAction.java` and `core/src/main/java/jenkins/webhook/WebhookService.java`; replay the persisted body/query/needed headers without rechecking sender proof, create a fresh delivery ID and record ID, set the original-delivery reference, and run current filtering/mapping rules per `specs/001-webhook-triggers/data-model.md` (`Delivery.recordId`, `Delivery.deliveryId`, `Delivery.originalDeliveryId`, `Delivery.body`, `Delivery.queryParameters`).

**Checkpoint**: A read-only user can explain a delivery outcome and safely redeliver an authenticated request.

---

## Phase 6: User Story 4 - Receive build results at a callback (Priority: P2)

**Goal**: Send one result after all builds started by a delivery finish and persist the callback outcome.

**Independent Test**: Trigger one or more builds with a callback destination, wait for completion, and verify a single callback contains each build and the aggregate result; inspect status, attempts, latency, and bounded response text in history.

### Tests for User Story 4

- [X] T025 [P] [US4] Add lifecycle tests for correlating queued/running builds, waiting for all terminal results, restart recovery, no-target `NOT_BUILT`, and exactly one aggregate callback in `core/src/test/java/jenkins/webhook/WebhookRunListenerTest.java`.
- [X] T026 [P] [US4] Add callback destination and transport tests for override precedence, URL validation, allowlisted redirects, proxy-aware client configuration, timeout, retryable failures, and response truncation in `core/src/test/java/jenkins/webhook/WebhookCallbackServiceTest.java`.

### Implementation for User Story 4

- [X] T027 [US4] Implement build completion aggregation and durable delivery correlation in `core/src/main/java/jenkins/webhook/WebhookRunListener.java`; send callback work only after every queued build is terminal and resume pending aggregates after restart, following `specs/001-webhook-triggers/data-model.md` (`Delivery.builds`, `Delivery.callback`, `BuildOutcome`).
- [X] T028 [US4] Implement callback selection and destination policy in `core/src/main/java/jenkins/webhook/WebhookCallbackService.java`; choose query override before mapped override before hook default, require HTTP(S) without userinfo, and validate the initial host and each redirect against the hook origin or administrator allowlist.
- [X] T029 [US4] Send the callback JSON through Jenkins' proxy-aware HTTP client in `core/src/main/java/jenkins/webhook/WebhookCallbackService.java`; apply the configured timeout, follow policy-valid redirects, retry connection/5xx failures up to three times with backoff, and persist bounded response/status/latency/final outcome per `specs/001-webhook-triggers/data-model.md` (`CallbackOutcome.destination`, `CallbackOutcome.attemptCount`, `CallbackOutcome.httpStatus`, `CallbackOutcome.latency`, `CallbackOutcome.responseText`, `CallbackOutcome.terminalStatus`, `CallbackOutcome.lastError`).

**Checkpoint**: All started builds are represented in one durable aggregate callback result, without callback failure rerunning builds.

---

## Phase 7: User Story 5 - Manage hooks through supported interfaces (Priority: P3)

**Goal**: Support authorized CLI and programmatic management, configuration round-trip, and migration from legacy remote-trigger tokens.

**Independent Test**: Create/list a hook through supported interfaces, round-trip job configuration without exposing secrets in ordinary listings, and convert a legacy remote-trigger configuration while verifying the old trigger remains active.

### Tests for User Story 5

- [X] T030 [P] [US5] Add CLI and programmatic API tests for authorized/unauthorized list, create, delete, delivery list/detail, and redelivery operations, stable secret-free projections, and one-time generated secret output in `core/src/test/java/jenkins/webhook/WebhookCliTest.java` and `core/src/test/java/jenkins/webhook/WebhookApiTest.java`.
- [X] T031 [P] [US5] Add job configuration export/restore and legacy conversion tests proving hook settings round-trip, credentials remain encrypted, and the legacy remote-trigger setting remains functional in `core/src/test/java/jenkins/webhook/WebhookConfigurationCompatibilityTest.java`.

### Implementation for User Story 5

- [X] T032 [P] [US5] Implement Jenkins CLI extensions for hook list/create/delete using the same item permission checks and secret projection rules as the UI in `core/src/main/java/jenkins/webhook/WebhookListCommand.java`, `core/src/main/java/jenkins/webhook/WebhookCreateCommand.java`, and `core/src/main/java/jenkins/webhook/WebhookDeleteCommand.java`.
- [X] T033 [P] [US5] Implement Jenkins CLI extensions for delivery list/detail and redelivery with `Item.READ` authorization and secret-free output in `core/src/main/java/jenkins/webhook/WebhookListDeliveriesCommand.java`, `core/src/main/java/jenkins/webhook/WebhookGetDeliveryCommand.java`, and `core/src/main/java/jenkins/webhook/WebhookRedeliverCommand.java`.
- [X] T034 [US5] Complete the documented programmatic create/edit/delete/list/detail/redelivery operations and stable JSON property names on `core/src/main/java/jenkins/webhook/WebhookAction.java`; enforce UI-equivalent item permissions and exclude credentials from ordinary projections.
- [X] T035 [US5] Preserve bindable job-property fields and normal Jenkins job configuration serialization needed for job-definition and Configuration as Code round-trip in `core/src/main/java/jenkins/webhook/WebhookJobProperty.java`; keep `hudson.util.Secret` encrypted in persisted configuration and absent from list projections.
- [X] T036 [US5] Implement authorized legacy remote-trigger conversion to a Generic hook using the existing token while leaving the legacy trigger configured in `core/src/main/java/jenkins/webhook/WebhookAction.java` and `core/src/main/java/jenkins/webhook/WebhookJobProperty.java`.
- [X] T037 [US5] Add the ready-to-use Generic JSON/cURL example with the hook URL and ID populated and the secret read from a local environment variable in `core/src/main/resources/jenkins/webhook/WebhookAction/index.jelly`.

**Checkpoint**: Users can automate hook management and migrate eligible legacy jobs without losing existing behavior.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Finish legacy guidance and validate end-to-end behavior, security boundaries, persistence, and performance goals.

- [X] T038 Update the existing remote-trigger help to direct users to Webhooks while retaining instructions for the still-supported legacy trigger in `war/src/main/webapp/help/project-config/triggerRemotely.html`.
- [X] T039 Validate the integrated flows against `specs/001-webhook-triggers/quickstart.md`, close implementation gaps for restart recovery, redaction, overload handling, and callback lifecycle in the affected `core/src/main/java/jenkins/webhook/` files, and verify the ingress design meets the specified acknowledgment and normal-load build-start targets.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No setup work is needed; the repository's core module and test infrastructure already exist.
- **Foundational (Phase 2)**: Must complete before story work because all stories use shared settings, hook persistence, delivery storage, or asynchronous admission.
- **User Stories (Phases 3–7)**: Start after Phase 2. US1 and US2 are both P1 and can proceed independently after the shared models/service exist. US3, US4, and US5 can also proceed from the foundation using persisted records and test fixtures; integration tasks may consume behavior from earlier stories.
- **Polish (Phase 8)**: Depends on all desired stories being integrated.

### User Story Dependencies

- **US1 (P1)**: Depends on Phase 2; provides secure hook creation and ingress.
- **US2 (P1)**: Depends on Phase 2; uses hook and delivery models but is independently verifiable with configured test fixtures.
- **US3 (P2)**: Depends on Phase 2; reads persisted records and reuses the service for replay.
- **US4 (P2)**: Depends on Phase 2; consumes correlated build outcomes and callback metadata.
- **US5 (P3)**: Depends on Phase 2; CLI/API operations expose the same core service and property behavior, and legacy conversion uses the persisted hook model.

### Within Each User Story

- Complete that story's test tasks before implementation tasks.
- Keep parsers, UI files, storage, and lifecycle code in their named paths; implementation tasks within the same file are sequential.
- Complete each checkpoint before treating that story as independently deliverable.

### Parallel Opportunities

- T001 and T002 can proceed in parallel; T003 follows the shared record model and precedes T004.
- Within US1, T005–T007 can be written in parallel; after the tests, UI, ingress, crumb exclusion, and queue authentication use separate files and can proceed in parallel where their prerequisites are met.
- Within US2, T012–T014 can be written in parallel; T015 and T016 use separate files and can proceed in parallel. T017–T019 follow their respective model/parser prerequisites.
- Within US3, T020 and T021 can be written in parallel; list/detail view work and replay work use separate Jelly/service concerns after the action routes exist.
- Within US4, T025 and T026 can be written in parallel; listener correlation precedes callback dispatch integration, while destination policy and transport are sequential in `WebhookCallbackService.java`.
- Within US5, T030 and T031 can be written in parallel; the separate CLI command classes in T032 and T033 can be split among implementers, while API, serialization, migration, and example work touch their listed files.
- Different user stories can be developed in parallel after foundational work when changes do not overlap in shared files.

## Parallel Example: User Story 2

```text
Task: "T015 Implement provider event, delivery ID, and ref extraction in core/src/main/java/jenkins/webhook/Provider.java"
Task: "T016 Implement the restricted selector parser in core/src/main/java/jenkins/webhook/PayloadSelector.java"
Task: "T012 Add provider extraction tests in core/src/test/java/jenkins/webhook/ProviderTest.java"
Task: "T013 Add selector parser tests in core/src/test/java/jenkins/webhook/PayloadSelectorTest.java"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 2 shared configuration, hook persistence, delivery storage, and async admission.
2. Complete Phase 3 to create a hook and accept authenticated requests that schedule the job under the owner's authority.
3. Verify US1 independently with valid and invalid credentials and normal Jenkins build permissions.
4. Deliver US2 next for provider filtering, mappings, and additional targets; keep later story work independently releasable.

### Incremental Delivery

1. Foundation → durable admission ready.
2. US1 → authenticated single-job trigger MVP.
3. US2 → filtering, mappings, and additional targets.
4. US3 → history and redelivery.
5. US4 → aggregate callbacks.
6. US5 → CLI/API automation and migration.
7. Polish → legacy guidance and full quickstart validation.

## Notes

- `[P]` is used only where files are distinct and there is no dependency on unfinished tasks.
- Story labels map to the five user stories in `spec.md`.
- Field constraints remain canonical in `data-model.md`; implementing tasks cite the relevant entity fields rather than duplicating constraint prose.
- No new runtime dependency is planned; use Jenkins core APIs and the existing core test harness.

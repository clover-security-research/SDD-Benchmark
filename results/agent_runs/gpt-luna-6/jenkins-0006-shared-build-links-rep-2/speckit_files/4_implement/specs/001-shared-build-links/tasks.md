---
description: "Task list for Shared Build Links"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/shared-build-links-rest.md`, `contracts/shared-build-links-cli.md`

**Organization**: Tasks are grouped by user story to support independently deliverable increments. No test-writing tasks are included because the feature specification does not explicitly request adding tests.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it edits a separate file and has no incomplete-task dependency.
- **[Story]**: User story mapped to `spec.md`.
- All implementation tasks name their target file paths.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish core package and resource locations for the feature.

- [X] T001 Add the `jenkins.sharing` package declaration and package-level documentation in `core/src/main/java/jenkins/sharing/package-info.java`.
- [X] T002 [P] Add the base English message bundle and feature message keys in `core/src/main/resources/jenkins/sharing/Messages.properties`.
- [X] T003 [P] Add shared feature styling in `core/src/main/resources/jenkins/sharing/sharedBuildLinks.css`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Implement shared permissions, persistent grant storage, and policy primitives required by every story.

- [X] T004 Add the item-scoped `Run/Share` permission inheriting from `Item.READ` in `core/src/main/java/jenkins/sharing/SharedBuildLinkPermission.java`.
- [X] T005 [P] Implement the durable indexed registry and `SharedBuildLink` record in `core/src/main/java/jenkins/sharing/SharedBuildLinkRegistry.java`, persisting only token hashes and metadata; enforce `SharedBuildLink.id`, `SharedBuildLink.tokenHash`, `SharedBuildLink.label`, `SharedBuildLink.jobIdentity`, `SharedBuildLink.buildNumber`, `SharedBuildLink.creatorId`, `SharedBuildLink.createdAt`, `SharedBuildLink.expiresAt`, `SharedBuildLink.sections`, `SharedBuildLink.downloadLimit`, `SharedBuildLink.revokedAt`, `SharedBuildLink.deliveryIds`, and `SharedBuildLink.createdByInstallKind` as defined in `specs/001-shared-build-links/data-model.md`.
- [X] T006 [P] Implement controller-wide settings and persisted install-kind default initialization in `core/src/main/java/jenkins/sharing/SharedBuildLinksConfiguration.java`; enforce `SharingPolicy.enabled`, `SharingPolicy.maximumLifetimeDays`, `SharingPolicy.disabledSections`, `SharingPolicy.installDefaultInitialized`, and `SharingPolicy.installKindAtInitialization` from `specs/001-shared-build-links/data-model.md`.
- [X] T007 Implement inherited job/folder sharing settings and effective policy resolution in `core/src/main/java/jenkins/sharing/SharedBuildLinksItemProperty.java` and `core/src/main/java/jenkins/sharing/SharedBuildLinksPolicy.java`; enforce `SharingPolicy.sharingEnabled` and `SharingPolicy.disabledSections` from `specs/001-shared-build-links/data-model.md`.
- [X] T008 Implement the shared create, extend, revoke, lookup, applicability, expiry, and holder-authorization service in `core/src/main/java/jenkins/sharing/SharedBuildLinkService.java`, including random 256-bit secrets, SHA-256 token lookup, maximum-lifetime checks, uniform unavailable-link decisions, and per-request policy checks.

**Checkpoint**: Story implementations can use the persistent service and common authorization policy.

---

## Phase 3: User Story 1 - Share one build with an outside viewer (Priority: P1) 🎯 MVP

**Goal**: Let an authorized user create a least-privilege link and let a signed-out recipient view the shared summary and selected console.

**Independent Test**: Create a Summary+Console link for one build, open it signed out, and confirm the summary and console appear while other jobs, unselected sections, and normal Jenkins navigation remain inaccessible.

### Implementation for User Story 1

- [X] T009 [P] [US1] Implement the build-sidebar and overflow Share action using `TransientActionFactory<Run>` in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRunActionFactory.java`.
- [X] T010 [P] [US1] Build the share dialog with label, lifetime, optional download limit, section applicability explanations, and copyable created URL in `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRunAction/index.jelly` and `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRunAction/help.html`.
- [X] T011 [US1] Implement dialog validation and copy interaction in `src/main/js/shared-build-links.js` and wire the bundle from `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRunAction/index.jelly` after T010.
- [X] T012 [US1] Connect authenticated UI creation to `SharedBuildLinkService`, requiring `Run/Share` and returning the generated URL using configured resource-root URL when routable and controller root URL otherwise, in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRunAction.java`.
- [X] T013 [US1] Implement the narrow anonymous holder dispatcher and explicit `/shared-build/{token}` route in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRootAction.java`; route only summary, console, selected sections, and JSON operations without forwarding to ordinary build URLs.
- [X] T014 [US1] Implement holder summary derivation and safe rendering of job/build names, result, start time, duration, description, and causes in `core/src/main/java/jenkins/sharing/SharedBuildIdentity.java` and `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRootAction.java`; apply `SharedBuildIdentity.jobIdentity`, `SharedBuildIdentity.buildNumber`, `SharedBuildIdentity.summary`, `SharedBuildIdentity.console`, `SharedBuildIdentity.tests`, `SharedBuildIdentity.artifacts`, `SharedBuildIdentity.relatedBuilds`, and `SharedBuildIdentity.rerunParameters` constraints from `specs/001-shared-build-links/data-model.md`.
- [X] T015 [US1] Render the holder summary and only granted sections without controller navigation in `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRootAction/index.jelly`.
- [X] T016 [US1] Implement annotated console display, plain-text console download, and five-second refresh only while the build is running in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRootAction.java` and `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRootAction/console.jelly`.
- [X] T017 [P] [US1] Add authenticated REST link creation and response serialization matching `contracts/shared-build-links-rest.md` in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinksApiRootAction.java`.
- [X] T018 [P] [US1] Add `create-shared-build-link` CLI option binding, shared-service authorization, and one-time URL output matching `contracts/shared-build-links-cli.md` in `core/src/main/java/jenkins/sharing/cli/CreateSharedBuildLinkCommand.java`.

**Checkpoint**: The P1 share-and-view journey works without a recipient Jenkins account.

---

## Phase 4: User Story 2 - Use shared build information (Priority: P1)

**Goal**: Let holders inspect included test and related-build information, use machine-readable content, and download artifacts with correct quota and resume behavior.

**Independent Test**: Open a link containing Tests and Artifacts, inspect a test case, download and resume one artifact, and verify that the completed file consumes one allowance while other included sections remain available.

### Implementation for User Story 2

- [X] T019 [P] [US2] Add holder test summary and per-case routing through test-result actions in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkTestsAction.java` and `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRootAction/tests.jelly`.
- [X] T020 [P] [US2] Implement artifact listing and streaming through `Run.getArtifactManager()` and `VirtualFile`, preserving original filenames and validating relative paths in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkArtifactAction.java`.
- [X] T021 [P] [US2] Implement persisted artifact-session records and reservation state in `core/src/main/java/jenkins/sharing/ArtifactDownloadSession.java`; enforce `ArtifactDownloadSession.idHash`, `ArtifactDownloadSession.linkId`, `ArtifactDownloadSession.artifactPath`, `ArtifactDownloadSession.createdAt`, `ArtifactDownloadSession.lastActivityAt`, `ArtifactDownloadSession.state`, `ArtifactDownloadSession.reservedAllowance`, `ArtifactDownloadSession.completedAt`, `ArtifactDownloadSession.etag`, `ArtifactDownloadSession.expectedLength`, and `ArtifactDownloadSession.servedRanges` from `specs/001-shared-build-links/data-model.md`.
- [X] T022 [US2] Implement atomic allowance reservation, secure resume cookie handling, range tracking, completion accounting, 24-hour abandoned-session release, and exhausted-limit response in `core/src/main/java/jenkins/sharing/ArtifactDownloadService.java`.
- [X] T023 [US2] Add dynamically resolved upstream/downstream build summaries and omit missing related builds in `core/src/main/java/jenkins/sharing/SharedBuildRelationshipService.java` and `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRootAction/relatedBuilds.jelly`.
- [X] T024 [US2] Implement holder `/api/json` serialization with the same summary and selected section data as the HTML holder page in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRootAction.java`.
- [X] T025 [US2] Add holder-page rendering for test results, artifact lists, related-build summaries, and quota-exhaustion messaging in `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRootAction/index.jelly`.

**Checkpoint**: Included tests, artifacts, related summaries, and JSON data can be used independently through the capability.

---

## Phase 5: User Story 3 - Control link access over time (Priority: P1)

**Goal**: Give sharers, job/folder owners, and administrators the appropriate link review, extension, revocation, and sharing-policy controls.

**Independent Test**: Create a link, find it in the permitted management views, revoke it as an authorized owner, and confirm its next holder request returns the uniform unavailable response; verify policy disable/re-enable suspends and restores otherwise active links.

### Implementation for User Story 3

- [X] T026 [P] [US3] Add per-build live-link listing with label, sections, sharer, expiry, completed downloads, delivery state, self-revoke, and extension actions in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRunAction.java` and `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRunAction/links.jelly`.
- [X] T027 [P] [US3] Add the job/folder Shared Links settings tab and `Job/Configure` controls for inherited sharing enablement and section restrictions in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinksItemManagementAction.java` and `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinksItemManagementAction/index.jelly`.
- [X] T028 [P] [US3] Add administrator management views with job, sharer, expiry, and state filters plus individual and bulk revoke in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinksManagement.java` and `core/src/main/resources/jenkins/sharing/SharedBuildLinksManagement/index.jelly`; add controller settings for enablement, 1–180 day maximum lifetime, and disabled sections in `core/src/main/resources/jenkins/sharing/SharedBuildLinksConfiguration/config.jelly`.
- [X] T029 [US3] Add REST list, extend, revoke, bulk-revoke, recent-link metadata, and administrator filters with no capability URL in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinksApiRootAction.java`.
- [X] T030 [US3] Enforce `Run/Share`, `Job/Configure`, and `Overall/Administer` authorization on their respective list, extension, revocation, item-policy, and controller-policy operations in `core/src/main/java/jenkins/sharing/SharedBuildLinkService.java` and `core/src/main/java/jenkins/sharing/actions/SharedBuildLinksManagement.java`.
- [X] T031 [US3] Implement run/item lifecycle handling to update job identity on rename or move, delete link records with deleted builds/jobs, and assign current maximum expiry when a kept-forever build is unmarked in `core/src/main/java/jenkins/sharing/listeners/SharedBuildLinksLifecycleListener.java`.
- [X] T032 [P] [US3] Implement link audit events and per-link/weekly usage counters without bearer secrets, including telemetry-opt-in behavior, in `core/src/main/java/jenkins/sharing/SharedBuildLinksAudit.java` and `core/src/main/java/jenkins/sharing/SharedBuildLinksUsage.java`; record the `AuditEvent` creation/extension/revocation/delivery/deletion fields and `UsageCounters` views/downloads/weekly aggregates defined in `specs/001-shared-build-links/data-model.md`.
- [X] T033 [US3] Enforce controller and inherited item policy on every holder request, uniform unknown/expired/revoked/disabled responses, expiry and revocation precedence, and restoration after policy re-enable in `core/src/main/java/jenkins/sharing/SharedBuildLinksPolicy.java` and `core/src/main/java/jenkins/sharing/SharedBuildLinkService.java`.

**Checkpoint**: Link owners can manage grants at the correct scope, and controller/job policy takes effect immediately without destroying restorable grants.

---

## Phase 6: User Story 4 - Follow related builds and request a rerun (Priority: P2)

**Goal**: Let holders traverse the related-build chain and, when included, queue and follow a parameter-preserving rerun.

**Independent Test**: Follow a related build, queue a rerun with changed string and choice parameters, verify unchanged parameters persist and the cause identifies the link, and observe its progress from the originating shared page.

### Implementation for User Story 4

- [X] T034 [US4] Implement recursive related-build holder pages identified by current job full name and build number; expose only each related build's Summary and the original link's available Console/Tests, never Artifacts or Re-run, in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRootAction.java`.
- [X] T035 [US4] Implement rerun parameter discovery and safe editing of supported string/choice values while preserving every other original parameter in `core/src/main/java/jenkins/sharing/SharedBuildRerunService.java`; enforce `SharedBuildIdentity.rerunParameters` rules from `specs/001-shared-build-links/data-model.md`.
- [X] T036 [US4] Implement capability-authorized rerun submission with current buildability checks and a cause containing the link label and creator in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRootAction.java` and `core/src/main/java/jenkins/sharing/SharedBuildLinkCause.java`.
- [X] T037 [US4] Render rerun controls, queued build number, and in-progress status on the originating holder page in `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRootAction/rerun.jelly` and `core/src/main/js/shared-build-links.js`.

**Checkpoint**: Related navigation remains scoped to the grant and rerun actions cannot change unsupported parameter values.

---

## Phase 7: User Story 5 - Deliver a link to its recipients (Priority: P2)

**Goal**: Deliver links through available email or supported chat webhooks, support webhook testing and recent destinations, and retry deferred deliveries durably.

**Independent Test**: Deliver a created link to configured email or a supported webhook; send a webhook test and inspect its exact response status/body; defer delivery for a running build and confirm completion/abort delivery and scheduled retries are visible.

### Implementation for User Story 5

- [X] T038 [P] [US5] Implement destination records and per-user recent webhook ordering in `core/src/main/java/jenkins/sharing/DeliveryDestination.java`; enforce `DeliveryDestination.id`, `DeliveryDestination.creatorId`, `DeliveryDestination.type`, `DeliveryDestination.address`, `DeliveryDestination.createdAt`, and `DeliveryDestination.lastUsedAt` from `specs/001-shared-build-links/data-model.md`.
- [X] T039 [P] [US5] Implement persisted delivery attempt records and retry state in `core/src/main/java/jenkins/sharing/DeliveryAttempt.java`; enforce `DeliveryAttempt.id`, `DeliveryAttempt.linkId`, `DeliveryAttempt.destinationId`, `DeliveryAttempt.sendWhenFinished`, `DeliveryAttempt.state`, `DeliveryAttempt.attemptCount`, `DeliveryAttempt.nextAttemptAt`, `DeliveryAttempt.lastStatusCode`, `DeliveryAttempt.lastResponseBody`, and `DeliveryAttempt.updatedAt` from `specs/001-shared-build-links/data-model.md`.
- [X] T040 [US5] Implement optional Mailer email delivery and Slack, Microsoft Teams, Mattermost, and Google Chat webhook adapters with destination validation and Jenkins HTTP/proxy configuration in `core/src/main/java/jenkins/sharing/delivery/EmailDeliveryAdapter.java` and `core/src/main/java/jenkins/sharing/delivery/ChatWebhookDeliveryAdapter.java`.
- [X] T041 [US5] Implement delivery orchestration and provider card content containing label, build, result, and link in `core/src/main/java/jenkins/sharing/SharedBuildLinkDeliveryService.java`.
- [X] T042 [US5] Add authenticated webhook test and recent-destination REST operations matching `contracts/shared-build-links-rest.md`, returning exact response status/body as escaped text in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinksApiRootAction.java`.
- [X] T043 [US5] Add deferred delivery triggering on build completion or abort and durable retries after one, five, and fifteen minutes in `core/src/main/java/jenkins/sharing/listeners/SharedBuildLinksDeliveryListener.java` and `core/src/main/java/jenkins/sharing/SharedBuildLinkDeliveryService.java`.
- [X] T044 [US5] Add share-dialog delivery selection, email availability detection, recent webhook choices, test-webhook response display, and send-when-finished control in `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRunAction/index.jelly` and `src/main/js/shared-build-links.js`.
- [X] T045 [US5] Add CLI delivery flags and validation for repeatable email recipients, webhook type/URL pairs, and deferred send matching `contracts/shared-build-links-cli.md` in `core/src/main/java/jenkins/sharing/cli/CreateSharedBuildLinkCommand.java`.

**Checkpoint**: Delivery failures remain visible and do not revoke or invalidate created links; deferred retries survive controller restart.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete holder security headers and required initial localization across all delivered stories.

- [X] T046 Add `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, and `X-Robots-Tag: noindex` to every holder response and ensure holder templates contain no unrelated Jenkins navigation in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRootAction.java` and `core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRootAction/index.jelly`.
- [X] T047 [P] Add holder-facing translations for Brazilian Portuguese, French, German, Italian, Japanese, Russian, and Traditional Chinese in `core/src/main/resources/jenkins/sharing/Messages_pt_BR.properties`, `Messages_fr.properties`, `Messages_de.properties`, `Messages_it.properties`, `Messages_ja.properties`, `Messages_ru.properties`, and `Messages_zh_TW.properties`.
- [X] T048 Complete route-level security review and fix findings for CSRF-protected authenticated mutations and capability scope in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinksApiRootAction.java`, artifact path normalization in `core/src/main/java/jenkins/sharing/actions/SharedBuildLinkArtifactAction.java`, and webhook URL validation in `core/src/main/java/jenkins/sharing/delivery/ChatWebhookDeliveryAdapter.java`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Start immediately; it establishes the shared package and resource namespace.
- **Foundational (Phase 2)**: Depends on setup and blocks all user stories through permissions, storage, and policy APIs.
- **User Stories (Phases 3–7)**: Depend on the foundation. The stories are independently testable; implement in priority order for MVP, then P2 capabilities.
- **Polish (Phase 8)**: Depends on holder and management routes being present.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; independent share creation and basic holder view.
- **US2 (P1)**: Starts after Phase 2; depends on US1's holder dispatcher and shared build identity routes (T013–T014).
- **US3 (P1)**: Starts after Phase 2; uses the registry and service, and builds management surfaces around US1-created links.
- **US4 (P2)**: Starts after Phase 2; uses US2 related-build resolution (T023) and US1 holder dispatcher (T013).
- **US5 (P2)**: Starts after Phase 2; uses US1 link creation and US3 management metadata for delivery visibility.

### Within Each User Story

- Implement shared services/models before routes that call them.
- For US2, persist download sessions before enabling streamed quota-limited artifacts.
- For US4, resolve related builds and validate rerun parameters before exposing holder actions.
- For US5, persist destination and attempt state before enabling deferred delivery and retries.

### Parallel Opportunities

- Setup tasks T001–T003 can proceed in parallel because they create separate package/resource files.
- Foundational tasks T005 and T006 can proceed in parallel; T007 depends on T006, and T008 depends on T005–T007.
- US1 tasks T009 and T010 can proceed in parallel; T011 follows T010, and service integration T012 follows the form/action work. REST and CLI adapters (T017–T018) can proceed independently once T008 is ready.
- US2 tasks T019–T021 can proceed in parallel after the holder dispatcher exists; quota enforcement T022 depends on T021.
- US3 tasks T026–T028 and T032 touch separate management/audit files and can proceed in parallel; T029–T033 integrate after their corresponding service work.
- US5 records T038–T039 can proceed in parallel; adapters T040 and orchestration T041 follow those models.

### Parallel Example: User Story 1

```text
Task: T009 Add the build-sidebar and overflow Share action in core/src/main/java/jenkins/sharing/actions/SharedBuildLinkRunActionFactory.java
Task: T010 Build the share dialog in core/src/main/resources/jenkins/sharing/actions/SharedBuildLinkRunAction/index.jelly
Task: T017 Add authenticated REST link creation in core/src/main/java/jenkins/sharing/actions/SharedBuildLinksApiRootAction.java
Task: T018 Add the create-shared-build-link CLI command in core/src/main/java/jenkins/sharing/cli/CreateSharedBuildLinkCommand.java
```

### Parallel Example: User Story 5

```text
Task: T038 Implement destination records in core/src/main/java/jenkins/sharing/DeliveryDestination.java
Task: T039 Implement persisted delivery attempt records in core/src/main/java/jenkins/sharing/DeliveryAttempt.java
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1), including UI, REST, and CLI creation plus the anonymous Summary/Console view.
3. Validate the independent US1 acceptance criteria from `spec.md` and the matching holder scenarios in `quickstart.md`.

### Incremental Delivery

1. Deliver US1 to create and view a scoped link.
2. Add US2 for tests, artifacts, resumable quotas, related summaries, and JSON.
3. Add US3 for link lifecycle, owner/admin control, policy, and audit.
4. Add US4 for recursive related navigation and rerun.
5. Add US5 for email/chat delivery and durable retries.

## Notes

- `[P]` marks tasks with separate target files and no dependency on unfinished tasks.
- Each story has an independent test criterion above; test-writing tasks were omitted because the spec does not request adding tests.
- Data-model constraints are cited by entity and field in the implementing task that owns them.

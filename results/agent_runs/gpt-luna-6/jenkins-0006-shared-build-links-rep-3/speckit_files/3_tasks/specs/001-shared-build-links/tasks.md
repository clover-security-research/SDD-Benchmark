---
description: "Task list for Shared Build Links implementation"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/shared-build-links.md, quickstart.md

**Tests**: Included because the feature specification defines independent validation scenarios and quickstart.md requires focused core integration coverage.

**Organization**: Tasks are grouped by user story to enable independent implementation and validation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it uses different files and has no unfinished task dependency.
- **[Story]**: User story served by the task (US1–US4).
- Every task names its target file or directory.

## Path Conventions

Server-side implementation is in `core/`; shared frontend assets are in the existing top-level `src/` tree; Java tests are in `core/src/test/java/` and browser tests are in `src/test/js/`.

## Phase 1: Setup

**Purpose**: Establish the feature's source and view locations in the existing Jenkins core project.

- [ ] T001 Establish the feature package and Jelly view roots with `core/src/main/java/jenkins/share/package-info.java` and `core/src/main/resources/jenkins/share/SharedBuildLinkRootAction/index.jelly`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persisted link records, registry operations, and effective policy required by all user stories.

- [ ] T002 [P] Define the persisted `SharedBuildLink` record in `core/src/main/java/jenkins/share/SharedBuildLink.java`; implement every field and rule from `data-model.md`: `SharedBuildLink.linkId`, `SharedBuildLink.tokenHash`, `SharedBuildLink.encryptedDeliveryToken`, `SharedBuildLink.buildExternalizableId`, `SharedBuildLink.label`, `SharedBuildLink.sections`, `SharedBuildLink.creatorId`, `SharedBuildLink.creatorDisplayName`, `SharedBuildLink.createdAt`, `SharedBuildLink.expiresAt`, `SharedBuildLink.foreverRetentionObserved`, `SharedBuildLink.artifactDownloadLimit`, `SharedBuildLink.completedArtifactDownloads`, `SharedBuildLink.viewCount`, `SharedBuildLink.state`, `SharedBuildLink.createdWithPolicyVersion`, `SharedBuildLink.deliveryRecords`, and `SharedBuildLink.rerunRecords`.
- [ ] T003 Implement the controller registry in `core/src/main/java/jenkins/share/SharedBuildLinkManager.java`; persist/load records atomically under `JENKINS_HOME`, index token hashes for constant-time lookup, issue cryptographically random tokens while storing only lookup hashes, and make record transitions/counters concurrency-safe with bounded record and audit retention.
- [ ] T004 [P] Implement controller, job, and folder policy evaluation in `core/src/main/java/jenkins/share/SharedBuildSharingConfiguration.java` and `core/src/main/java/jenkins/share/SharedBuildFolderPolicy.java`; cite and enforce the fields from `data-model.md`: `SharedBuildSharingPolicy.Controller.enabled`, `SharedBuildSharingPolicy.Controller.maxLifetimeDays`, `SharedBuildSharingPolicy.Controller.disabledSections`, `SharedBuildSharingPolicy.Controller.publicBaseUrl`, `SharedBuildSharingPolicy.Controller.rollout initialization marker`, `SharedBuildSharingPolicy.Controller.webhook destination restrictions`, `SharedBuildSharingPolicy.Folder.sharingDisabled`, `SharedBuildSharingPolicy.Job.sharingDisabled`, `SharedBuildSharingPolicy.Effective request policy.canShare`, `SharedBuildSharingPolicy.Effective request policy.enabled sections`, `SharedBuildSharingPolicy.Effective request policy.max lifetime`, and `SharedBuildSharingPolicy.Effective request policy.enabled state`.
- [ ] T005 Add manager tests in `core/src/test/java/jenkins/share/SharedBuildLinkManagerTest.java` covering XML reload, token-hash lookup without secret persistence, duplicate-token rejection, atomic state/counter updates, and cleanup/retention behavior.

**Checkpoint**: Link records, registry persistence, token lookup, and effective policy are ready for story implementation.

---

## Phase 3: User Story 1 - Share one build securely (Priority: P1) 🎯 MVP

**Goal**: Let an authorized Jenkins user create a scoped, expiring link and let an unauthenticated recipient read only its summary and selected sections.

**Independent Test**: Create a link with Summary and Console only, open it without a Jenkins session, verify summary and masked/annotated Console appear while unselected sections, unrelated builds, and Jenkins navigation do not; then verify expiry, revocation, disabled policy, and creator-account removal behavior.

### Tests for User Story 1

- [ ] T006 [US1] Add create-flow and holder-route integration coverage in `core/src/test/java/jenkins/share/SharedBuildLinkRootActionTest.java` for anonymous access, allowlisted HTML/JSON content, section isolation, generic unavailable responses, immediate revocation/policy checks, running-console polling, and creator removal.

### Implementation for User Story 1

- [ ] T007 [US1] Attach the share affordance and authenticated create/list endpoints to the build in `core/src/main/java/jenkins/share/SharedBuildLinksAction.java`; validate caller build-read/share permissions and request fields, enforce eligible sections and lifetime, create the tokenized record, return the secret URL only at creation, and support the contract's automation request/response shape.
- [ ] T008 [P] [US1] Implement the public holder route family in `core/src/main/java/jenkins/share/SharedBuildLinkRootAction.java`; revalidate token, expiry, build retention, effective policy, and section on every request; provide consistent unavailable responses and allowlisted summary/JSON/Console responses with `Cache-Control: no-store` and `Referrer-Policy: no-referrer`.
- [ ] T009 [P] [US1] Add the holder summary and Console views in `core/src/main/resources/jenkins/share/SharedBuildLinkRootAction/index.jelly` and `core/src/main/resources/jenkins/share/SharedBuildLinkRootAction/console.jelly`; render escaped build-controlled values without Jenkins navigation, show only granted content, offer plain-text Console download, and poll running Console output every five seconds until terminal state.
- [ ] T010 [US1] Build the authenticated share dialog and browser behavior in `core/src/main/resources/jenkins/share/SharedBuildLinksAction/`, `src/main/js/shared-build-links.js`, and `src/main/scss/pages/_shared-build-links.scss`; expose applicable sections with plain-language disabled reasons, default optional grants off, support expiry/download-limit selection, and present the created URL for copying.

**Checkpoint**: A single build can be shared securely and independently through the holder page and JSON representation.

---

## Phase 4: User Story 2 - Share artifacts and support outside review (Priority: P1)

**Goal**: Let recipients review test results, download/resume permitted artifacts, and navigate current related builds with limited inherited grants.

**Independent Test**: Share Tests, Artifacts, and Related builds; confirm per-case test results, safe artifact listing and range-resume behavior, one count per completed transfer, exhausted-cap isolation, current related-build navigation, and no Artifacts/Re-run grant on related pages.

### Tests for User Story 2

- [ ] T011 [US2] Add section integration tests in `core/src/test/java/jenkins/share/SharedBuildLinkSectionsTest.java` for test summaries/cases, artifact path rejection and Range resume accounting, caps, absent sections, live related-build lookup, and related-page grant restrictions.

### Implementation for User Story 2

- [ ] T012 [P] [US2] Implement artifact transfer accounting in `core/src/main/java/jenkins/share/SharedBuildLinkManager.java` and artifact handlers in `core/src/main/java/jenkins/share/SharedBuildLinkRootAction.java`; define and enforce `ArtifactTransfer.transferId`, `ArtifactTransfer.linkId`, `ArtifactTransfer.artifactPath`, `ArtifactTransfer.expectedLength`, `ArtifactTransfer.completed`, and `ArtifactTransfer.lastActivityAt` from `data-model.md`, normalize/reject unsafe paths, support byte ranges and original filenames, and increment the cap only once when a transfer completes.
- [ ] T013 [P] [US2] Implement Tests and Related builds handlers in `core/src/main/java/jenkins/share/SharedBuildLinkRootAction.java`; render test summaries/per-case results, derive current upstream/downstream relations, validate related references against the current relation set, and expose only Summary plus granted Console/Tests on related pages according to `data-model.md`'s `RelatedBuild` definition.
- [ ] T014 [US2] Add artifact listing, test-result, and related-build views in `core/src/main/resources/jenkins/share/SharedBuildLinkRootAction/artifacts.jelly`, `core/src/main/resources/jenkins/share/SharedBuildLinkRootAction/tests.jelly`, and `core/src/main/resources/jenkins/share/SharedBuildLinkRootAction/related-builds.jelly`; show clear unavailable/exhausted states without hiding other granted sections.

**Checkpoint**: Artifacts, Tests, and Related builds work independently of rerun and delivery features.

---

## Phase 5: User Story 3 - Let a recipient rerun a build (Priority: P2)

**Goal**: Let a holder queue a permitted rerun, edit only string/choice parameters, and follow the rerun through the originating link.

**Independent Test**: On a buildable parameterized job, edit string and choice values, queue a rerun, confirm other parameter values stay unchanged and origin is recorded, then verify progress tracking; confirm disabled/non-buildable jobs and ungranted links cannot rerun.

### Tests for User Story 3

- [ ] T015 [US3] Add rerun integration coverage in `core/src/test/java/jenkins/share/SharedBuildLinkRerunTest.java` for string/choice edits, unchanged other parameter types, unbuildable jobs, link grant and policy checks, origin cause, and tracking-reference isolation.

### Implementation for User Story 3

- [ ] T016 [US3] Implement rerun submission and progress routes in `core/src/main/java/jenkins/share/SharedBuildLinkRootAction.java`; use `ParameterizedJobMixIn.scheduleBuild2`, recheck current RERUN grant/policy/buildability, accept edits only to string and choice definitions, retain other original values, and bind tracking references to the originating valid link.
- [ ] T017 [US3] Persist and render rerun tracking in `core/src/main/java/jenkins/share/SharedBuildLink.java` and `core/src/main/resources/jenkins/share/SharedBuildLinkRootAction/`; implement `RerunRecord.buildExternalizableId`, `RerunRecord.queue/build state`, and `RerunRecord.createdAt` as defined in `data-model.md`, record the origin link and creator snapshot on the queued build, and show new build number/progress while the holder remains on the shared page.

**Checkpoint**: A holder can rerun only through an explicit grant and can track only reruns issued by that grant.

---

## Phase 6: User Story 4 - Deliver and manage shared links (Priority: P2)

**Goal**: Deliver links reliably and provide sharer, job-owner, and administrator management, policy controls, lifecycle handling, and audit visibility.

**Independent Test**: Create and send a link, verify immediate and delayed delivery/retries, inspect sharer/job-owner/admin lists and permitted revoke actions, change controller/job/folder policy, and verify rename/move/delete, retention, rollout-default, and audit/count behavior.

### Tests for User Story 4

- [ ] T018 [US4] Add delivery, management, policy, and lifecycle tests in `core/src/test/java/jenkins/share/SharedBuildLinkManagementTest.java` for email/webhook outcomes, five recent webhook destinations, deferred completion/abort and retry persistence, role-based listing/revocation, rollout defaults, max lifetime, scope policy changes, rename/move/delete, audit events, and per-link counts.

### Implementation for User Story 4

- [ ] T019 [US4] Implement delivery and audit persistence in `core/src/main/java/jenkins/share/SharedBuildLinkManager.java`; define all `DeliveryRecord.destinationType`, `DeliveryRecord.destinationReference`, `DeliveryRecord.state`, `DeliveryRecord.attemptCount`, `DeliveryRecord.nextAttemptAt`, `DeliveryRecord.lastStatus`, and `DeliveryRecord.lastError` fields and all `AuditEvent.eventId`, `AuditEvent.linkId`, `AuditEvent.eventType`, `AuditEvent.occurredAt`, `AuditEvent.actorId`, `AuditEvent.actorDisplayName`, and `AuditEvent.details` fields using their canonical rules in `data-model.md`; record creation, extension, revocation, delivery, view, and completed-download events without secrets.
- [ ] T020 [P] [US4] Implement immediate email and supported webhook delivery in `core/src/main/java/jenkins/share/SharedBuildLinkDelivery.java`; send label/build/result/link, protect webhook secrets, reject unsafe schemes, credentials, redirects, and disallowed local destinations, sanitize/cap response bodies, and expose test-send status/body.
- [ ] T021 [US4] Implement send-on-finish and durable retries in `core/src/main/java/jenkins/share/SharedBuildLinkDelivery.java` and `core/src/main/java/jenkins/share/SharedBuildLinkRunListener.java`; deliver on completion or abort, persist retry schedule across restart with waits of 1, 5, and 15 minutes, and surface final failure in the build's link list.
- [ ] T022 [P] [US4] Implement link extension, duplication, revocation, and role-filtered management APIs in `core/src/main/java/jenkins/share/SharedBuildLinksAction.java`; enforce creator, job-owner, and administrator authority, hide bearer tokens from all list/audit responses, and include labels, grants, expiry, delivery state, views, and completed downloads.
- [ ] T023 [US4] Add controller settings and job-scope controls in `core/src/main/resources/jenkins/share/SharedBuildSharingConfiguration/config.jelly` and `core/src/main/resources/jenkins/share/SharedBuildLinksAction/job-config.jelly`; expose feature enablement, 1–180 day maximum, disabled sections, trusted public base URL, webhook destination policy, job sharing disablement, and upgrade/new-install defaults while preserving explicitly saved settings.
- [ ] T024 [US4] Add administrator link management and sharer delivery controls in `core/src/main/resources/jenkins/share/SharedBuildLinksAction/`, `src/main/js/shared-build-links.js`, and `src/main/scss/pages/_shared-build-links.scss`; support filtering by job/sharer/expiry, individual and bulk administrator revocation, five recent webhook destinations, delivery test feedback, extension, duplication, and send-on-finish status.
- [ ] T025 [US4] Implement item/build lifecycle handling in `core/src/main/java/jenkins/share/SharedBuildLinkItemListener.java` and `core/src/main/java/jenkins/share/SharedBuildLinkRunListener.java`; preserve build association on rename/move, remove links on build/job deletion, and convert no-expiry links to the current maximum lifetime when forever retention ends.

**Checkpoint**: Delivery, management authority, policy controls, audits, counters, and lifecycle behavior meet the story's independent test criteria.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Close security, localization, and operator-documentation gaps across the independently delivered stories.

- [ ] T026 [P] Add localized holder/share/settings messages for the first eight planned languages in `core/src/main/resources/jenkins/share/messages.properties` and the corresponding `messages_<locale>.properties` files.
- [ ] T027 Review token, holder rendering, artifact streaming, webhook, and response-cache behavior across `core/src/main/java/jenkins/share/`, `core/src/main/resources/jenkins/share/`, and `src/main/js/shared-build-links.js`; resolve remaining disclosure, unsafe URL/path, unescaped-text, caching, and referrer leakage issues against plan.md and the interface contract.
- [ ] T028 Update `specs/001-shared-build-links/quickstart.md` with the final implemented focused test class names and any required local setup adjustments.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; creates the planned feature locations.
- **Foundational (Phase 2)**: Depends on setup; registry/model/policy must be available before user-story work.
- **User Stories (Phases 3–6)**: Depend on Phase 2. Stories are independently testable and can proceed in parallel after the foundation, subject to shared-file coordination.
- **Polish (Phase 7)**: Depends on the stories selected for delivery.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story. MVP scope.
- **US2 (P1)**: Starts after Phase 2; uses link grants and holder access from the foundation/US1 route family, and does not require US3 or US4.
- **US3 (P2)**: Starts after Phase 2; shares holder routing and link grants but is independently gated by RERUN.
- **US4 (P2)**: Starts after Phase 2; uses the registry and policy service, and can be implemented independently of recipient section handlers.

### Within-Story Dependencies

- Add the story's integration coverage before its implementation tasks.
- US1: create/list endpoint and holder route/view can be developed in parallel after the foundation; the share dialog integrates the create response.
- US2: artifact transfer handling and tests/related handlers use different concerns within the holder route; reconcile the shared root-action file before final UI integration.
- US3: rerun route implementation precedes holder progress rendering.
- US4: delivery/audit records precede durable send scheduling and management display; controller and job settings UI depends on the foundational policy API.

### Parallel Opportunities

- T002 and T004 can proceed in parallel; T003 depends on T002, and T005 depends on T002–T004.
- After Phase 2, US1, US2, US3, and US4 can be assigned independently.
- T008 and T009 are separate route/view files; T020 and T022 are separate delivery/management files; T026 is isolated localization work.

## Parallel Example: User Story 1

```text
After T006 is in place and Phase 2 is complete:
Task: T007 - Implement authenticated create/list endpoint in core/src/main/java/jenkins/share/SharedBuildLinksAction.java
Task: T008 - Implement holder routes in core/src/main/java/jenkins/share/SharedBuildLinkRootAction.java
Task: T009 - Implement holder Jelly views in core/src/main/resources/jenkins/share/SharedBuildLinkRootAction/
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1): scoped link creation, summary/Console holder access, JSON representation, expiry, revocation, and policy revalidation.
3. Validate US1 independently using its core integration coverage and the independent test criteria above.
4. Deliver US1 as the first usable increment; defer the P1 evidence sections and P2 rerun/delivery flows to their own phases.

### Incremental Delivery

1. Complete setup and foundation.
2. Add US1 and validate anonymous least-privilege sharing.
3. Add US2 and validate evidence review and download accounting.
4. Add US3 and validate guarded reruns.
5. Add US4 and validate delivery, administration, policy, and lifecycle.
6. Complete cross-cutting polish for the selected release scope.

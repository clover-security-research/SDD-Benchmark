---
description: "Implementation tasks for Shared Build Links"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: The plan calls for focused unit and JenkinsRule integration coverage, so story-specific test tasks are included.

**Organization**: Tasks are grouped by user story. User Story 1 delivers the first usable increment; later stories add content, lifecycle/delivery, and policy management.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature's source, resources, and test locations using the paths defined in `plan.md`.

- [X] T001 Create the shared-build-links package layout under `core/src/main/java/jenkins/model/sharedbuildlinks/`, `core/src/main/resources/jenkins/model/sharedbuildlinks/`, and `core/src/test/java/jenkins/model/sharedbuildlinks/`; create the CLI source and test locations at `core/src/main/java/jenkins/cli/` and `core/src/test/java/jenkins/cli/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Implement shared configuration, persistence, permission, and service foundations required by all stories.

- [X] T002 [P] Implement controller and item-scope policy persistence and validation in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksConfiguration.java` and `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildPolicy.java`, following canonical field rules in `specs/001-shared-build-links/data-model.md` for `SharedBuildPolicy.scopeKey`, `SharedBuildPolicy.sharingEnabled`, `SharedBuildPolicy.enabledSections`, `SharedBuildPolicy.maximumLifetimeDays`, and `SharedBuildPolicy.permissionImplication`
- [X] T003 [P] Implement the persisted link record and indexed registry in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLink.java` and `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkStore.java`; follow the canonical field rules in `specs/001-shared-build-links/data-model.md` for `SharedBuildLink.id`, `SharedBuildLink.secretDigest`, `SharedBuildLink.label`, `SharedBuildLink.jobFullName`, `SharedBuildLink.buildNumber`, `SharedBuildLink.sharerId`, `SharedBuildLink.createdAt`, `SharedBuildLink.expiresAt`, `SharedBuildLink.followsBuildRetention`, `SharedBuildLink.sections`, `SharedBuildLink.revokedAt`, `SharedBuildLink.downloadLimit`, `SharedBuildLink.completedDownloadCount`, `SharedBuildLink.viewCount`, and `SharedBuildLink.deliveryRecords`
- [X] T004 Add the shared-build-link permission and its default implication from build-read permission in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinks.java` and connect it to the service authorization checks
- [X] T005 Implement common request authorization, current controller/ancestor policy checks, expiry validation, and uniform unavailable handling in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkService.java`

**Checkpoint**: Shared policy, indexed link storage, and authorization services are available to the story implementations.

---

## Phase 3: User Story 1 - Share one build safely (Priority: P1) 🎯 MVP

**Goal**: Let an authorized user create a labeled capability link through build UI, CLI, or automation and let an anonymous recipient open its narrow shared page.

**Independent Test**: Create a build link with Summary and Console selected; open it in a private browser, verify the selected content loads, and verify unrelated jobs and unselected sections are unavailable.

### Tests for User Story 1

- [X] T006 [P] [US1] Add service tests for create validation, section availability, expiry, download-limit choices, and one-time secret output in `core/src/test/java/jenkins/model/sharedbuildlinks/SharedBuildLinkServiceTest.java`
- [X] T007 [P] [US1] Add JenkinsRule coverage for anonymous scoped access, unknown/disabled links, no-store/no-referrer headers, and resource-domain URL generation in `core/src/test/java/jenkins/model/sharedbuildlinks/SharedBuildLinksRootActionTest.java`
- [X] T008 [P] [US1] Add CLI tests for required arguments, permission failures, validation errors, and successful one-time URL output in `core/src/test/java/jenkins/cli/ShareBuildLinkCommandTest.java`

### Implementation for User Story 1

- [X] T009 [US1] Implement shared-link creation, high-entropy secret generation, digest-only persistence, available-section explanations, allowed expiry choices, and download-limit validation in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkService.java`
- [X] T010 [P] [US1] Add the build-page action and create-link Jelly dialog for label, sections, expiry, download limit, and copyable URL in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkBuildAction.java` and `core/src/main/resources/jenkins/model/sharedbuildlinks/SharedBuildLinkBuildAction/`
- [X] T011 [US1] Add the authenticated create/list Stapler automation endpoints from `contracts/management-http.md` in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksManagementAction.java`
- [X] T012 [US1] Add the thin `share-build-link` CLI adapter using `SharedBuildLinkService` and args4j conventions in `core/src/main/java/jenkins/cli/ShareBuildLinkCommand.java`
- [X] T013 [US1] Implement the anonymous public root action, capability lookup, per-request policy checks, uniform unavailable response, and security headers in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksRootAction.java`
- [X] T014 [US1] Generate copied URLs through the resource-domain signed wrapper when configured and render the initial branded page without job navigation, breadcrumbs, or search in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksRootAction.java` and `core/src/main/resources/jenkins/model/sharedbuildlinks/SharedBuildLinksRootAction/index.jelly`

**Checkpoint**: A link can be created through all three supported interfaces and opened anonymously with only its granted scope.

---

## Phase 4: User Story 2 - View, download and follow a shared build (Priority: P1)

**Goal**: Present the selected build evidence and actions through a limited HTML/JSON projection, with resumable artifacts and capability-gated reruns.

**Independent Test**: Share a completed build with Console, Tests, Artifacts, and Related builds selected; verify the anonymous page and JSON show only those sections, file downloads resume and count correctly, and excluded capabilities remain unavailable.

### Tests for User Story 2

- [X] T015 [P] [US2] Add public projection, console masking, test-result, related-build restriction, and JSON tests in `core/src/test/java/jenkins/model/sharedbuildlinks/SharedBuildViewTest.java`
- [X] T016 [P] [US2] Add JenkinsRule tests for ranged artifact resume/accounting, exhausted limits, and link-scoped rerun parameter preservation in `core/src/test/java/jenkins/model/sharedbuildlinks/SharedBuildLinksContentTest.java`

### Implementation for User Story 2

- [X] T017 [US2] Implement the narrow public projection with canonical field rules from `specs/001-shared-build-links/data-model.md` for `SharedBuildView.jobName`, `SharedBuildView.buildNumber`, `SharedBuildView.result`, `SharedBuildView.startTime`, `SharedBuildView.duration`, `SharedBuildView.description`, `SharedBuildView.causes`, `SharedBuildView.console`, `SharedBuildView.tests`, `SharedBuildView.artifacts`, `SharedBuildView.relatedBuilds`, and `SharedBuildView.rerun` in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildView.java`
- [X] T018 [US2] Render the build summary, annotated/masked console and plain-text console, test summary/cases, five-second running-console refresh, and matching JSON response in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksRootAction.java` and `core/src/main/resources/jenkins/model/sharedbuildlinks/SharedBuildLinksRootAction/`
- [X] T019 [US2] Implement artifact transfer state and range-aware serving with canonical rules from `specs/001-shared-build-links/data-model.md` for `ArtifactTransfer.transferId`, `ArtifactTransfer.linkId`, `ArtifactTransfer.artifactPath`, `ArtifactTransfer.expectedLength`, `ArtifactTransfer.completedRanges`, `ArtifactTransfer.completedAt`, and `ArtifactTransfer.charged` in `core/src/main/java/jenkins/model/sharedbuildlinks/ArtifactTransfer.java` and `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildArtifactAction.java`; enforce atomic, idempotent completion charging and preserve original file names through `ArtifactManager`
- [X] T020 [US2] Implement upstream/downstream traversal, bounded cycle-safe resolution, omission of missing builds, and restricted related pages using canonical rules for `RelatedBuildReference.jobFullName` and `RelatedBuildReference.buildNumber` in `specs/001-shared-build-links/data-model.md` in `core/src/main/java/jenkins/model/sharedbuildlinks/RelatedBuildReference.java` and `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksRootAction.java`
- [X] T021 [US2] Implement capability-gated rerun POST handling, same-origin and action-nonce validation, editable string/choice values only, normal queue submission, and link-scoped queue status in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildRerunAction.java`
- [X] T022 [US2] Add the rerun cause and public form/status views that expose only the queued build number and progress in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkCause.java` and `core/src/main/resources/jenkins/model/sharedbuildlinks/SharedBuildRerunAction/`

**Checkpoint**: Each selected content capability works through the shared link while normal Run and job APIs remain outside the public projection.

---

## Phase 5: User Story 3 - Deliver a link and manage its lifecycle (Priority: P2)

**Goal**: Deliver links by email or supported webhook, retry deferred delivery, and give sharers, owners, and administrators the scoped lifecycle controls they are authorized to use.

**Independent Test**: Create and deliver a link, inspect its delivery state, revoke it as its sharer or job owner, and verify the next public request is denied; verify an administrator can filter and bulk revoke links.

### Tests for User Story 3

- [X] T023 [P] [US3] Add delivery tests for email, each supported chat adapter, bounded webhook responses, recent destinations, and deferred retry timing in `core/src/test/java/jenkins/model/sharedbuildlinks/SharedBuildLinkDeliveryTest.java`
- [X] T024 [P] [US3] Add JenkinsRule tests for extend/revoke authorization, owner/admin listing, bulk revocation, audit counters, and item rename/deletion behavior in `core/src/test/java/jenkins/model/sharedbuildlinks/SharedBuildLinkManagementTest.java`

### Implementation for User Story 3

- [X] T025 [US3] Implement protected delivery destinations and delivery records following canonical rules in `specs/001-shared-build-links/data-model.md` for `DeliveryDestination.emailRecipients`, `DeliveryDestination.provider`, `DeliveryDestination.webhookUrl`, `DeliveryDestination.recentHistory`, `DeliveryRecord.linkId`, `DeliveryRecord.buildId`, `DeliveryRecord.destinationReference`, `DeliveryRecord.waitsForCompletion`, `DeliveryRecord.status`, `DeliveryRecord.attemptCount`, `DeliveryRecord.nextAttemptAt`, `DeliveryRecord.lastOutcome`, and `DeliveryRecord.finalFailure` in `core/src/main/java/jenkins/model/sharedbuildlinks/DeliveryDestination.java` and `core/src/main/java/jenkins/model/sharedbuildlinks/DeliveryRecord.java`
- [X] T026 [US3] Implement configured-mail delivery and Slack, Microsoft Teams, Mattermost, and Google Chat webhook adapters with HTTPS, proxy, bounded timeout/body, redirect refusal, private-address protection, and redacted destination history in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkDeliveryService.java` and `core/src/main/java/jenkins/model/sharedbuildlinks/delivery/`
- [X] T027 [US3] Add authenticated webhook test-message handling and the sharer's five most recent webhook destinations in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksManagementAction.java` and `core/src/main/resources/jenkins/model/sharedbuildlinks/`
- [X] T028 [US3] Persist deferred delivery attempts and due times, trigger delivery on success/failure/abort finalization, retry after one, five, and fifteen minutes, and resume pending work after restart in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkDeliveryService.java` and `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkRunListener.java`
- [X] T029 [US3] Implement extend, duplicate-through-create, and authorized revoke operations plus append-only auditing following canonical rules for `LinkAuditEvent.eventTime`, `LinkAuditEvent.linkId`, `LinkAuditEvent.buildIdentity`, `LinkAuditEvent.actor`, `LinkAuditEvent.action`, and `LinkAuditEvent.outcome` in `specs/001-shared-build-links/data-model.md` in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkService.java` and `core/src/main/java/jenkins/model/sharedbuildlinks/LinkAuditEvent.java`
- [X] T030 [US3] Implement job/folder scoped live-link listings and administrator filtering and bulk-revoke routes with per-link authorization outcomes in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksManagementAction.java` and its Jelly views in `core/src/main/resources/jenkins/model/sharedbuildlinks/`
- [X] T031 [US3] Update stored job identity on item rename/move and remove affected links on build/job deletion using Jenkins item and run listeners in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkItemListener.java` and `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkRunListener.java`

**Checkpoint**: Delivery outcomes and lifecycle actions are persisted, auditable, and available only to authorized users.

---

## Phase 6: User Story 4 - Control sharing at job and controller level (Priority: P2)

**Goal**: Let administrators manage controller defaults and available sections, and let job/folder owners immediately suspend links within their scopes.

**Independent Test**: Disable sharing for a job and confirm its links are unavailable on the next request; re-enable and confirm valid links work again; disable controller sharing and confirm all public links stop working.

### Tests for User Story 4

- [X] T032 [P] [US4] Add policy tests for 1–180 day validation, section allowlists, ancestor gates, and read-permission implication changes in `core/src/test/java/jenkins/model/sharedbuildlinks/SharedBuildPolicyTest.java`
- [X] T033 [P] [US4] Add JenkinsRule coverage for upgrade-off and new-install-from-2.545-on defaults, controller configuration, and job/folder switches taking effect on the next request in `core/src/test/java/jenkins/model/sharedbuildlinks/SharedBuildLinksConfigurationTest.java`

### Implementation for User Story 4

- [X] T034 [US4] Add administrator configuration UI for feature state, 1–180 day maximum lifetime (default 30), optional-section allowlist, and sharing-permission implication in `core/src/main/resources/jenkins/model/sharedbuildlinks/SharedBuildLinksConfiguration/config.jelly` and `core/src/main/resources/jenkins/model/sharedbuildlinks/Messages.properties`
- [X] T035 [US4] Initialize controller sharing off for upgrades and on for new installations from 2.545, with all optional sections enabled by default, in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksConfiguration.java`
- [X] T036 [US4] Add job and folder sharing switches guarded by CONFIGURE and persist them through the scope-policy service in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkScopeProperty.java` and `core/src/main/resources/jenkins/model/sharedbuildlinks/SharedBuildLinkScopeProperty/config.jelly`
- [X] T037 [US4] Apply the effective controller, folder, and job gates to create, extend, and every public request, restoring only unexpired and unrevoked links after re-enable in `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkService.java` and `core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksRootAction.java`

**Checkpoint**: Administrators and item owners can change sharing policy without waiting for link expiry or record deletion.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete localization and verify the feature against the documented end-to-end scenarios.

- [X] T038 [P] Add shared-link UI and CLI message keys to `core/src/main/resources/jenkins/model/sharedbuildlinks/Messages.properties` and `core/src/main/resources/jenkins/cli/Messages.properties`, plus localized files `core/src/main/resources/jenkins/model/sharedbuildlinks/Messages_de.properties`, `Messages_es.properties`, `Messages_fr.properties`, `Messages_it.properties`, `Messages_ja.properties`, `Messages_nl.properties`, `Messages_pt_BR.properties`, `Messages_zh_TW.properties` and the matching eight locale files under `core/src/main/resources/jenkins/cli/` for German, Spanish, French, Italian, Japanese, Dutch, Brazilian Portuguese, and Traditional Chinese
- [X] T039 [P] Review public HTML, JSON, console, artifact, and rerun responses against the data-minimization and no-navigation requirements in `specs/001-shared-build-links/contracts/public-http.md` and `core/src/test/java/jenkins/model/sharedbuildlinks/`
- [X] T040 Validate the completed implementation against the anonymous-scope, policy/lifecycle, artifact-resume, rerun, delivery, ownership, and resource-domain scenarios in `specs/001-shared-build-links/quickstart.md`

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes source/resource/test locations.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories.
- **User Stories (Phases 3–6)**: Depend on the foundational policy, store, permission, and service layers. Complete User Story 1 before User Story 2's public content capabilities; User Story 3 depends on link creation and the public route; User Story 4's management surfaces depend on the policy foundation.
- **Polish (Phase 7)**: Depends on all desired user stories.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; delivers link creation and the anonymous entry point.
- **User Story 2 (P1)**: Starts after Phase 2 and integrates through the public route from User Story 1.
- **User Story 3 (P2)**: Starts after Phase 2 and uses links created by User Story 1; lifecycle and delivery operations remain separate capabilities.
- **User Story 4 (P2)**: Starts after Phase 2; adds policy controls over the shared policy checks already used by every story.

### Within Each User Story

- Write the listed tests before implementing their corresponding story behavior.
- Keep public projection and content handlers behind the common service checks.
- Complete authorization and persistence before exposing management or delivery actions.

## Parallel Opportunities

- T002 and T003 define separate policy and link persistence components and can be implemented in parallel after T001; T004 and T005 depend on those foundations.
- Each story's test files can be authored in parallel after Phase 2.
- In User Story 1, build-page UI, CLI, and authenticated automation adapters use separate files and can proceed in parallel once T009 is ready.
- In User Story 2, content projection, artifact transfer, and related-build resolution are separate components; rerun work can also proceed separately after the public service is stable.
- In User Story 3, delivery adapters and management/listing work can proceed in parallel after the shared lifecycle APIs are agreed.
- User Stories 3 and 4 can proceed in parallel after foundational policy/storage is complete; User Story 2 can also proceed after the public route in User Story 1 is available.
- T038 and T039 can proceed independently after implementation; T040 requires all scenarios it validates to be implemented.

## Parallel Example: User Story 1

```bash
# After T009 is complete, implement the independent adapters concurrently:
Task: "Build-page create-link action and dialog in core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinkBuildAction.java and core/src/main/resources/jenkins/model/sharedbuildlinks/SharedBuildLinkBuildAction/"
Task: "Authenticated create/list Stapler endpoints in core/src/main/java/jenkins/model/sharedbuildlinks/SharedBuildLinksManagementAction.java"
Task: "CLI adapter in core/src/main/java/jenkins/cli/ShareBuildLinkCommand.java"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3, including the service, build-page, automation, CLI, and anonymous root action.
3. Run the User Story 1 tests and verify its independent test criteria.
4. Deliver the scoped share-link creation increment before adding the remaining capabilities.

### Incremental Delivery

1. Add User Story 2 to expose selected build content and actions.
2. Add User Story 3 for delivery and link lifecycle management.
3. Add User Story 4 for administrative and job/folder controls.
4. Complete localization and quickstart validation after the chosen stories are integrated.

## Notes

- `[P]` tasks touch separate files and have no dependency on an incomplete task.
- `[US1]` through `[US4]` map to the priorities and titles in `specs/001-shared-build-links/spec.md`.
- The specification asks for eight localization languages but does not name them. For an executable task list, T038 selects the existing core locales German, Spanish, French, Italian, Japanese, Dutch, Brazilian Portuguese, and Traditional Chinese.
- The implementation follows the resource-domain wrapper, digest-only token registry, live policy checks, ArtifactManager delegation, and delivery hardening decisions in `research.md`.

- JenkinsRule integration coverage is in `test/src/test/java/jenkins/model/sharedbuildlinks/`; the core module does not include the JenkinsRule harness.

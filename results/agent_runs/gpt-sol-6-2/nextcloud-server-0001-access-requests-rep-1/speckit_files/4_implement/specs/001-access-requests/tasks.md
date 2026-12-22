<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->
---
description: "Implementation tasks for Access Requests for Files and Folders"
---

# Tasks for Access Requests for Files and Folders

**Inputs**  
[Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contract](contracts/access-requests.md), and [live validation guide](quickstart.md).

Paths below are repository-relative. New filenames are proposed implementation targets. [P] marks tasks that can run on distinct files after their listed prerequisites. Write behavioral tests against the contract and observe the expected failure before implementing the behavior.

## Phase 1 — Setup

- [X] T001 Prepare disposable Nextcloud 36 fixtures and test commands from `specs/001-access-requests/quickstart.md`, including SQLite and PostgreSQL, captured SMTP, cron, and a trusted federation peer.
- [ ] T002 Map existing Files/sidebar consumers, share providers and test entry points against `specs/001-access-requests/plan.md` and `specs/001-access-requests/research.md`. Use existing app dependencies and review the cross-app design with maintainers before upstream implementation.

## Phase 2 — Foundational prerequisites

- [X] T003 [P] Add behavioral tests for concurrent replacement, deadline precedence, approval races, rollback and commit-only delivery in `apps/files_sharing/tests/Integration/AccessRequestLifecycleTest.php` using separate DB connections.
- [X] T004 [P] Add policy and projection tests for owner, direct, group and team authority, revoked authority, excluded mounts and per-field preview disclosure in `apps/files_sharing/tests/Unit/AccessRequest/AccessRequestPolicyTest.php`.
- [X] T005 [P] Add settings tests for switch defaults, provider dependencies, expiry range and disabled-mode enforcement in `apps/files_sharing/tests/Unit/AccessRequest/AccessRequestConfigTest.php`.
- [X] T006 Implement shared persistence and portable unique indexes in `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php` and typed mappings in `apps/files_sharing/lib/Db/AccessRequestMapper.php`. Map `data-model.md` fields Request.opaque ID, Request.owner UID, Request.storage identity, Request.file ID, Request.requester type, Request.canonical verified identifier, Request.display name, Request.avatar reference, Request.message, Request.requested level, Request.direct share ID, Request.created timestamp, Request.deadline timestamp, Request.resolved timestamp and Request.lifecycle state. Map `data-model.md` fields Pending slot.item identity, Pending slot.keyed digest and Pending slot.current generation/request ID. Map `data-model.md` fields Decision.request ID, Decision.outcome, Decision.actor UID, Decision.rule ID, Decision.creator UID, Decision.source, Decision.approved level, Decision.decline note and Decision.provider share ID. Map `data-model.md` fields Recipient.request ID, Recipient.recipient UID, Recipient.channel and Recipient.notification reference. Map `data-model.md` fields Delivery outbox.event ID, Delivery outbox.request/rule ID, Delivery outbox.audience, Delivery outbox.channel, Delivery outbox.event kind and Delivery outbox.delivery state.
- [X] T007 [P] Implement server settings and mutation gates in `apps/files_sharing/lib/AccessRequest/AccessRequestConfig.php` and wire authorized admin read/write controls into `apps/settings/lib/Settings/Admin/Sharing.php` and `apps/settings/src/sections/sharing/views/AdminSettingsSharing.vue` per FR-014 and disabled-mode behavior in research.
- [X] T008 [P] Implement current item and storage eligibility, permission levels, per-viewer projections and decider discovery in `apps/files_sharing/lib/AccessRequest/AccessRequestPolicy.php`. Resolve current path and ownership, filter expanded group/team membership by effective Share and apply the out-of-office candidate rule only with reliable attribution and current eligibility.
- [X] T009 Implement an actor-explicit local grant path using policy shared with `apps/files_sharing/lib/Controller/ShareAPIController.php`, `lib/private/Share20/Manager.php` and `lib/private/Share20/DefaultShareProvider.php`. Verify ordinary grant identity, permissions and policy, defer provider events until commit, and cover ordinary share compatibility and rollback in `tests/lib/Share20/ManagerTest.php`. Depends on T008.
- [X] T010 Implement transactional lifecycle in `apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php` using T006–T009. Validate levels, eligible requester types and text using `data-model.md` fields Request.requester type, Request.requested level and Request.message. Serialize on the pending slot, recheck generation and authority, prioritize expiry, roll back failed grants and queue delivery atomically. Replacement retires earlier actions and queues notification dismissal.
- [X] T011 Add capability persistence to `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php` and implement issuance, scoped confirmation binding and validation in `apps/files_sharing/lib/AccessRequest/AccessRequestCapabilityService.php`. Implement `data-model.md` fields Capability.secret digest, Capability.purpose, Capability.subject, Capability.request generation, Capability.decider UID, Capability.exact action, Capability.expiry and Capability.revocation. Cover wrong scope, expiry, replay and revocation in `apps/files_sharing/tests/Unit/AccessRequest/AccessRequestCapabilityServiceTest.php`.
- [X] T012 Implement bounded expiry, cleanup and retryable commit-only delivery in `apps/files_sharing/lib/BackgroundJob/ProcessAccessRequestsJob.php` and register it in `apps/files_sharing/appinfo/info.xml`. Use stable outbox identifiers, encrypted retry payloads, instance retention and deadline cleanup even while disabled. Test bounded expiry and retry in `apps/files_sharing/tests/Unit/BackgroundJob/ProcessAccessRequestsJobTest.php`. Depends on T010–T011.

## Phase 3 — User Story 1: Request and decide on access from a file link (P1)

**Goal**  
A local requester submits from a numeric Files link. A current decider responds from the sidebar, notification or email.

**Independent test**  
As an unshared local user, request Edit and confirm View from a signed-out mobile email session. GET leaves the request pending. Confirm one revocable View grant, requester notice and dismissal of other decider notifications.

- [X] T013 [P] [US1] Cover numeric links, accessible redirects and neutral fallback in `apps/files/tests/Controller/AccessRequestLinkTest.php`.
- [X] T014 [P] [US1] Cover authenticated submit/list/decision, protected previews, email decision and private status/withdrawal contracts in `apps/files_sharing/tests/Integration/AccessRequestControllerTest.php`, including blind submissions, paginated projections, resolved attribution, scope separation and GET safety.
- [X] T015 [P] [US1] Cover request form and sidebar interactions, default level and decline note in `apps/files_sharing/src/components/AccessRequestPanel.spec.ts`.
- [X] T016 [US1] Implement authenticated submission, current decider list and decision, contextual notification actions and authorized preview handling in `apps/files_sharing/lib/Controller/AccessRequestController.php` and `apps/files_sharing/appinfo/routes.php`. Persist requester-only acknowledgements separately for ineligible blind submissions using `data-model.md` fields Neutral receipt.opaque acknowledgement, Neutral receipt.requester-visible inputs and Neutral receipt.lifecycle dates in `apps/files_sharing/lib/Db/NeutralReceiptMapper.php` and `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php`.
- [X] T017 [P] [US1] After T016, preserve accessible redirects and authorized trash behavior and wire neutral numeric fallback in `apps/files/lib/Controller/ViewController.php`. Keep contextual removed-item and excluded-storage messages authorization-scoped.
- [X] T018 [P] [US1] After T016, implement local form and authorized card with icon fallback in `apps/files_sharing/src/views/AccessRequestForm.vue` and `apps/files_sharing/templates/access-request.php`, plus a paginated Requests section and permitted decision menu in `apps/files_sharing/src/components/AccessRequestPanel.vue`, `apps/files_sharing/src/views/FilesSidebarTab.vue` and `apps/files_sharing/src/files-sidebar.ts`.
- [X] T019 [US1] Implement typed mobile confirmation and private status/withdrawal in `apps/files_sharing/lib/Controller/AccessRequestCapabilityController.php`, `apps/files_sharing/appinfo/routes.php`, `apps/files_sharing/templates/access-request-decision.php` and `apps/files_sharing/templates/access-request-status.php`. Use scoped POST bindings, generic unavailable responses, no-store and no-referrer, and live disclosure checks.
- [X] T020 [US1] Deliver actionable emails and notifications, outcome/status messages and processed notifications for replacement or terminal events via `apps/files_sharing/lib/AccessRequest/AccessRequestDelivery.php`, `apps/files_sharing/lib/Notification/Notifier.php` and `apps/files_sharing/lib/AppInfo/Application.php`. Include the authorized card projection and issue credentials for exact allowed actions. Test recipient selection, notification dismissal and delivery projections in `apps/files_sharing/tests/Unit/AccessRequest/AccessRequestDeliveryTest.php`. Depends on T019.

## Phase 4 — User Story 2: Upgrade an existing share (P2)

**Goal**  
A local viewer requests a higher level from their share entry.

**Independent test**  
Approve Edit on a read-only direct share and verify the original share ID and unrelated rights survive. Repeat with team access and verify the new grant applies only to the requester.

- [X] T021 [P] [US2] Test direct and inherited upgrades, already-satisfied access, vanished targets, policy changes and unrelated permission preservation in `apps/files_sharing/tests/Integration/AccessRequestUpgradeTest.php`.
- [X] T022 [P] [US2] Test the requester-owned share entry action, level filtering and conflict presentation in `apps/files_sharing/src/components/AccessRequestUpgrade.spec.ts`.
- [X] T023 [US2] Validate the requester’s own share and higher requested level at submission in `apps/files_sharing/lib/Controller/AccessRequestController.php` and `apps/files_sharing/lib/AccessRequest/AccessRequestPolicy.php`. Bind using `data-model.md` field Request.direct share ID and derive inherited access from current shares.
- [X] T024 [US2] Upgrade the original ordinary user share or grant individually for inherited access in `apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php` and `lib/private/Share20/Manager.php`. Recheck the target and actor, preserve unrelated rights, return existing access if sufficient and keep a stale request pending if a grant is still needed.
- [X] T025 [US2] Wire the higher-access action into `apps/files_sharing/src/components/SharingEntryInternal.vue` and `apps/files_sharing/src/components/SharingEntryInherited.vue` using the local request form in `apps/files_sharing/src/views/AccessRequestForm.vue`. Verify parent consumers, public shares and embedded Files contexts.

## Phase 5 — User Story 3: Request and follow access from outside the instance (P2)

**Goal**  
A visitor proves control of a mailbox or federated identity and uses a private status page.

**Independent test**  
Verify an email request and a federated request separately. Approve the federated one and verify the ordinary grant at the peer. Withdraw the email request and confirm a stale decider action cannot change it.

- [X] T026 [P] [US3] Cover public form and verification contracts in `apps/files_sharing/tests/Integration/PublicAccessRequestTest.php`, including neutral equivalence, 429 on attempt 21, expired or consumed proof, unsupported peer and withdrawal.
- [X] T027 [P] [US3] Cover ordinary email grant policy, exact permissions and deferred delivery in `apps/sharebymail/tests/AccessRequestShareTest.php`.
- [X] T028 [P] [US3] Cover federated challenge origin and identity binding, and replay after a lost acknowledgment in `apps/federatedfilesharing/tests/OCM/AccessRequestFederationTest.php`.
- [X] T029 [US3] Persist and consume private drafts and verification challenges in `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php` and `apps/files_sharing/lib/AccessRequest/AccessRequestVerification.php`, implementing `data-model.md` fields Verification challenge.opaque ID, Verification challenge.private draft or draft binding, Verification challenge.intended channel, Verification challenge.identity, Verification challenge.secret digest, Verification challenge.deadline, Verification challenge.consumed time, Verification challenge.origin and Verification challenge.purpose. Reuse mailbox semantics and federation parsing, enforce separate verification attempt limits and atomically finalize a draft once.
- [X] T030 [P] [US3] Implement mailbox proof and actor-explicit ordinary email grants with policy and commit-only sends in `apps/files_sharing/lib/AccessRequest/MailboxVerification.php` and `apps/sharebymail/lib/ShareByMailProvider.php`. Depends on T029.
- [X] T031 [P] [US3] Implement trusted OCM capability discovery, challenge proof without item details, remote profile fallback and durable, replay-safe federation delivery in `apps/federatedfilesharing/lib/OCM/AccessRequestFederationService.php`, `apps/federatedfilesharing/lib/OCM/CloudFederationProviderFiles.php` and `apps/federatedfilesharing/lib/FederatedShareProvider.php`. Bind replay deduplication to origin and stable resource identity. Depends on T029.
- [X] T032 [US3] Implement anonymous request/verify routes in `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` and `apps/files_sharing/appinfo/routes.php`. Enforce the atomic sliding quota per keyed digest of canonical trusted-proxy-aware IP using `apps/files_sharing/lib/Db/PublicAccessRequestQuotaMapper.php` and `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php`. Keep response, timing and verification wording neutral for unknown or undisclosable targets. Depends on T029–T031.
- [X] T033 [P] [US3] After T032, expose the public CTA only for validated same-instance numeric redirects when enabled in `core/Controller/LoginController.php` and `core/src/components/login/LoginForm.vue`. Cover hostile redirect input and disabled-provider cases in `tests/Core/Controller/AccessRequestLoginTest.php`.
- [X] T034 [P] [US3] After T032, render the neutral public form and verification confirmation in `apps/files_sharing/templates/public-access-request.php` and `apps/files_sharing/templates/access-request-verify.php`. Cover the two identity options, input validation and neutral receipt navigation in `apps/files_sharing/src/views/PublicAccessRequestForm.spec.ts` and `apps/files_sharing/src/views/PublicAccessRequestForm.vue`.
- [X] T035 [US3] Wire external ordinary grants, verified-channel status and outcome delivery, and cleanup of expired drafts and quota records in `apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php`, `apps/files_sharing/lib/AccessRequest/AccessRequestDelivery.php` and `apps/files_sharing/lib/BackgroundJob/ProcessAccessRequestsJob.php`. Apply current feature and provider policy and reuse requester-only status and withdrawal. Depends on T032.

## Phase 6 — User Story 4: Approve routine View requests automatically (P3)

**Goal**  
Folder deciders manage View rules that apply to eligible descendants.

**Independent test**  
Add a domain rule and submit matching View on a descendant as a verified visitor. Verify same-tab access, an emailed link and Activity attribution. Matching Edit, a nonmatching domain, and a request after rule removal go to human review when eligible.

- [X] T036 [P] [US4] Cover rule list/create/delete contracts, current authority, selector validation, precedence, fallback and exact View grant in `apps/files_sharing/tests/Integration/AccessRequestRuleTest.php`.
- [X] T037 [P] [US4] Cover Rules sidebar create/remove and permission-dependent controls in `apps/files_sharing/src/components/AccessRequestRules.spec.ts`.
- [X] T038 [US4] Persist rules and their removal state in `apps/files_sharing/lib/Db/AccessRequestRuleMapper.php` and `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php` using `data-model.md` fields Rule.folder identity, Rule.creator UID, Rule.selector type, Rule.canonical group ID, Rule.exact domain, Rule.creation time and Rule.removal time.
- [X] T039 [US4] Implement authorized rule management and deterministic View matching in `apps/files_sharing/lib/AccessRequest/AccessRequestRuleService.php`. Check creator authority and group membership, exact verified domains and eligible descendants. Try rules in the order defined in research and fall back to human review when no rule can grant.
- [X] T040 [US4] Expose rule routes in `apps/files_sharing/lib/Controller/AccessRequestRuleController.php` and `apps/files_sharing/appinfo/routes.php`. Integrate immediate ordinary grants, same-tab email share navigation and delivery in `apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php`, `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` and `apps/files_sharing/lib/AccessRequest/AccessRequestDelivery.php`. Enforce normal password/expiry policy and record rule and creator attribution.
- [X] T041 [US4] Implement the Rules section in `apps/files_sharing/src/components/AccessRequestRules.vue` and `apps/files_sharing/src/views/FilesSidebarTab.vue` with the exact domain/group selector and current-decider removal controls. Depends on T040.
- [X] T042 [US4] Publish request lifecycle and rule events with per-recipient disclosure in `apps/files_sharing/lib/Activity/AccessRequestActivity.php` and register the provider in `apps/files_sharing/lib/AppInfo/Application.php`. Test actor, approved level and rule creator attribution in `apps/files_sharing/tests/Unit/Activity/AccessRequestActivityTest.php`.

## Phase 7 — Polish and cross-cutting validation

- [X] T043 [P] Emit the specified lifecycle and rule audit fields through `apps/files_sharing/lib/AccessRequest/AccessRequestAudit.php` and `apps/admin_audit/lib/AppInfo/Application.php`. Verify event routing and optional fields in `apps/admin_audit/tests/AccessRequestAuditTest.php`.
- [X] T044 [P] Implement default-off opt-in aggregates and authenticated admin export in `apps/files_sharing/lib/AccessRequest/AccessRequestMetrics.php` and `apps/files_sharing/lib/Controller/AccessRequestMetricsController.php`. Test consent, requester-type totals, duration buckets, email and auto-approval proportions and absence of identifiers/content in `apps/files_sharing/tests/Unit/AccessRequest/AccessRequestMetricsTest.php`.
- [X] T045 Wire metrics for request and decision events, admin consent/export and once-per-navigation numeric-link opens and final not-found outcomes in `apps/files_sharing/lib/AccessRequest/AccessRequestLifecycle.php`, `apps/files_sharing/appinfo/routes.php`, `apps/settings/src/sections/sharing/views/AdminSettingsSharing.vue` and `apps/files/lib/Controller/ViewController.php`. Depends on T044.
- [ ] T046 Run behavioral suites on SQLite and PostgreSQL, the frontend suite and `build/autoloaderchecker.sh`. Execute `specs/001-access-requests/quickstart.md` on live fixtures, audit access checks and shared-component consumers, and measure SC-001–SC-004.
- [ ] T047 Coordinate the external identity-free collector dependency described in `specs/001-access-requests/research.md` before fleet collection. Use opted-in first-full-month measurements for SC-005 in `specs/001-access-requests/spec.md` when the release and collector data are available.

## Dependencies and execution order

- Setup → Foundation → US1 → US2. US3 follows US1 and can start its isolated tests, mailbox and federation work while US2 is underway. Sequence edits to shared controllers, lifecycle and routes after US2.
- US4 uses US1 lifecycle and delivery plus US3 verified identities and external grants. Run its acceptance journey with a verified external fixture. Complete all stories before final live validation.
- Within each story, write tests ahead of behavior, then land persistence, policy/services, routes and UI in dependency order. The explicit dependency notes govern [P] pairs.

## Parallel execution examples

- US1: T013–T015 use distinct test files. After T016, T017 and T018 can proceed together.
- US2: T021 and T022 can proceed together against the upgrade contract.
- US3: T026–T028 can proceed together. After T029, T030 and T031 use distinct providers.
- US4: T036 and T037 can proceed together against the Rules contract.

## Implementation strategy

Complete setup, foundation and US1 for the MVP. Validate the local numeric-link journey before adding upgrades, external identities and folder rules. Each story has its own fixture-based acceptance journey. Finish audit, telemetry and live validation before release. Keep upstream changes focused by increment and retain AI disclosure and human DCO requirements.


## Implementation validation

- Disposable Nextcloud 36 fixtures used SQLite and PostgreSQL, a local SMTP capture server, cron configuration, and mutually trusted OCM instances. Existing Files-link entry points and Sharing sidebar consumers were checked alongside the new routes.
- Behavioral suites passed on SQLite and PostgreSQL, including separate database connections for replacement, concurrent approval, and outbox visibility. The frontend suite, Vite build, and PHP autoloader checker passed.
- Live HTTP checks covered numeric links, a blind local request, signed-out email confirmation, neutral mailbox verification and withdrawal, same-tab View auto-approval, rule creator attribution in Activity, and signed federation delivery. Replaying the federated delivery left one received share.
- T002 remains open for maintainer design review. The local implementation uses the existing Files sidebar entry point, sharing providers, notification API, Activity provider registration, and audit event routing.
- T046 remains open for moderated timing and mobile usability sessions and a complete cross-context acceptance run. Automated HTTP timings do not establish the participant success rates.
- T047 remains open until the external identity-free collector is available and the first full month of opted-in release measurements can be assessed.

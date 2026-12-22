<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->
---
description: "Implementation tasks for File access requests"
---

# Tasks for File access requests

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [the interface contracts](contracts/access-requests.md) and [quickstart.md](quickstart.md). Paths are repository-relative except links to the feature documents. Proposed new filenames identify where to put the work. `[P]` marks work that can overlap the other tasks identified in the parallel examples once the stated prerequisites are ready.

The data model describes fields in prose. Dotted field citations use the table's record and field names so each reference resolves to its canonical definition. Repository coverage requirements and the design's validation scenarios drive the test tasks. Write the story tests against their contracts before implementing the behavior.

## Phase 1 — Setup

- [ ] T001 Prepare the PHP, Node, SQLite, PostgreSQL, SMTP capture and permitted federation peer fixtures using `specs/001-file-access-requests/quickstart.md` and `playwright.config.ts`. Include individual, group and team shares plus unavailable and excluded mounts.

## Phase 2 — Foundational prerequisites

- [ ] T002 Add portable schema, indexes and shared persistence in `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php` and `apps/files_sharing/lib/Db/AccessRequestMapper.php`. Map [data-model.md](data-model.md#data-model--file-access-requests) fields `Item reference.file ID`, `Item reference.canonical storage`, `Item reference.owner identity`, `Item reference.path`, `Request.opaque ID`, `Request.item reference`, `Request.requester type`, `Request.canonical identity`, `Request.saved name`, `Request.avatar reference`, `Request.correspondence address`, `Request.optional message`, `Request.level`, `Request.original full share ID`, `Request.creation`, `Request.deadline`, `Request.state`, `Request.completion timestamp`, `Request.actor`, `Request.channel`, `Request.decision level`, `Request.decline note`, `Request.full resulting share ID`, `Request.rule ID` and `Request.creator`. Enforce the unique pending key defined by `Pending slot.item`, `Pending slot.keyed requester identity`, `Pending slot.current pending request` and `Pending slot.target generation or stable storage identity` in [data-model.md](data-model.md#validation-and-transitions).
- [ ] T003 Add capability and generic receipt persistence and issuance in `apps/files_sharing/lib/Migration/Version36000Date20261208000001.php` and `apps/files_sharing/lib/Service/AccessRequestCapabilityService.php`. Implement [data-model.md](data-model.md#data-model--file-access-requests) fields `Capability.unique digest`, `Capability.request or receipt reference`, `Capability.purpose`, `Capability.bound user or mailbox`, `Capability.expiry`, `Capability.consumption/revocation state` and `Public receipt and rate window.generic receipt records`. Apply contract response headers and token redaction to capability pages.
- [ ] T004 Register typed defaults and shared feature gates in `apps/files_sharing/lib/Config/ConfigLexicon.php` and `apps/files_sharing/lib/Service/AccessRequestConfig.php`. Resolve external defaults from current sharing settings and expose deadline calculation for new requests.
- [ ] T005 Implement the atomic pending-slot transition boundary in `apps/files_sharing/lib/Service/AccessRequestStateService.php`. Enforce immutable outcomes and deadlines, replacement in one transaction, and retryable conflict while a grant is unresolved. Store lifecycle effects transactionally in a durable outbox in `apps/files_sharing/lib/Migration/Version36000Date20261208000002.php` and dispatch after commit through `apps/files_sharing/lib/BackgroundJob/AccessRequestDeliveryJob.php`, implementing `Approval operation and delivery.durable per-event and per-recipient delivery records` in [data-model.md](data-model.md#data-model--file-access-requests).
- [ ] T006 Cover schema uniqueness, slot transitions, typed defaults, capability scope and delivery retries on supported databases in `apps/files_sharing/tests/Integration/AccessRequestPersistenceTest.php` and `apps/files_sharing/tests/Service/AccessRequestCapabilityServiceTest.php`.

## Phase 3 — US1 · Request access from a file link (P1)

**Goal** — Let a signed-in colleague submit an access request from an existing numeric link.

**Independent test** — Open an unreadable eligible link, submit an Edit & share request with a message and resubmit. Verify a new deadline and that only the latest request remains pending. Compare unavailable presentations and check normal readable navigation.

- [ ] T007 [P] [US1] Cover the form, POST, replacement, validation, and unavailable response contract in `apps/files_sharing/tests/Controller/AccessRequestSubmissionControllerTest.php`.
- [ ] T008 [P] [US1] Cover readable links, privacy, trash guidance and the denied-link form in `tests/playwright/e2e/files_sharing/access-request-submission.spec.ts`.
- [ ] T009 [US1] Separate server-side eligible target resolution from visitor-authorized presentation in `apps/files_sharing/lib/Service/AccessRequestTargetService.php`. Reuse preview authorization for each display field and handle entitled trash and excluded-mount guidance.
- [ ] T010 [US1] Implement local identity, item-specific levels, message validation and transactional replacement via `apps/files_sharing/lib/Service/AccessRequestSubmissionService.php`. Acknowledge and issue private receipts without exposing item eligibility. Apply `Request.requester type`, `Request.canonical identity`, `Request.optional message` and `Request.level` from [data-model.md](data-model.md#validation-and-transitions).
- [ ] T011 [US1] Wire the form, acknowledgement and request reference in `apps/files_sharing/lib/Controller/AccessRequestSubmissionController.php`, `apps/files_sharing/appinfo/routes.php` and `apps/files_sharing/templates/access-request-form.php`. Route the numeric-link fallback through `apps/files/lib/Controller/ViewController.php` while preserving readable navigation.

## Phase 4 — US2 · Decide from Files, notifications or email (P1)

**Goal** — Give current deciders a common decision workflow that grants ordinary shares.

**Independent test** — Decide separate local requests from Files, notifications and signed-out mobile email. Verify the chosen level, ordinary share visibility, requester notification and authorized late-action attribution. Confirm that opening email GET leaves the request pending.

- [ ] T012 [P] [US2] Test live owner, direct and inherited group/team authority, out-of-office alerts, decision routes and capability boundaries in `apps/files_sharing/tests/Controller/AccessRequestDecisionControllerTest.php` and `apps/files_sharing/tests/Service/AccessRequestAuthorityTest.php`.
- [ ] T013 [P] [US2] Test policy refusal, competing transitions, interrupted grants and idempotent recovery in `apps/files_sharing/tests/Integration/AccessRequestDecisionTest.php`. Cover Files, notification and mobile confirmation in `tests/playwright/e2e/files_sharing/access-request-decision.spec.ts`.
- [ ] T014 [US2] Expand applicable direct and ancestor shares through existing group/team providers and recheck effective permission on the mounted node in `apps/files_sharing/lib/Service/AccessRequestAuthority.php`. Capture the last known authenticated modifier in `apps/files_sharing/lib/Listener/AccessRequestModifierListener.php` and use `IAvailabilityCoordinator` for read-entitled informational recipients. Persist `Recipient.request`, `Recipient.user ID`, `Recipient.saved display name`, `Recipient.alert reason`, `Recipient.recorded actionable status` and `Recipient.delivery references` from [data-model.md](data-model.md#data-model--file-access-requests) in `apps/files_sharing/lib/Db/AccessRequestRecipientMapper.php`, with schema in `apps/files_sharing/lib/Migration/Version36000Date20261208000003.php`.
- [ ] T015 [US2] Extract reusable normal create/update policy from `apps/files_sharing/lib/Controller/ShareAPIController.php` into `apps/files_sharing/lib/Service/ShareGrantPolicy.php`. Check the requested level against live authority, actor and owner policy before ordinary grants, and validate the returned share target, recipient and mask.
- [ ] T016 [US2] Add recoverable approval, decline, late attribution and ordinary local grants through `IManager` in `apps/files_sharing/lib/Service/AccessRequestDecisionService.php` and `lib/private/Share20/Manager.php`. Persist correlation before provider effects and reconcile before retrying. Implement `Approval operation and delivery.unique operation per request attempt`, `Approval operation and delivery.intended actor`, `Approval operation and delivery.mask`, `Approval operation and delivery.provider correlation and result` and `Approval operation and delivery.recovery state` from [data-model.md](data-model.md#validation-and-transitions) in `apps/files_sharing/lib/Db/AccessRequestOperationMapper.php` and `apps/files_sharing/lib/Migration/Version36000Date20261208000004.php`. Finalize only confirmed grants and honor the recovery and expiry rules.
- [ ] T017 [US2] Expose paginated authorized Files requests, decision actions and recipient-bound email confirmation in `apps/files_sharing/lib/Controller/AccessRequestDecisionController.php`, `apps/files_sharing/appinfo/routes.php` and `apps/files_sharing/templates/access-request-decision.php`. Keep GET read-only and require explicit CSRF-protected POST. Disclose the recorded actor only after rechecking authority.
- [ ] T018 [P] [US2] Wire the Requests sidebar, saved requester details, eligible picker default and optional decline note through `apps/files_sharing/lib/Listener/LoadSidebarListener.php`, `apps/files/src/components/FilesSidebar/FilesSidebarTab.vue` and `apps/files_sharing/src/components/AccessRequests.vue`.
- [ ] T019 [P] [US2] Wire recipient snapshots, notification and email actions, alert-only delivery, requester outcomes and terminal/replacement dismissal in `apps/files_sharing/lib/Notification/Notifier.php` and `apps/files_sharing/lib/Service/AccessRequestDeliveryService.php`. Offer requested approval, eligible lower View and decline, and deliver from committed outbox records.

## Phase 5 — US3 · Request more access on an existing share (P2)

**Goal** — Upgrade an eligible individual View share in place.

**Independent test** — Request Edit from the existing share entry, approve it and compare full share IDs and permission bits. Repeat with a removed, retargeted or already-sufficient share and verify no extra grant.

- [ ] T020 [P] [US3] Cover the full share ID, upgrade eligibility and conflict paths in `apps/files_sharing/tests/Integration/AccessRequestUpgradeTest.php`.
- [ ] T021 [P] [US3] Cover the View share entry and successful in-place upgrade in `tests/playwright/e2e/files_sharing/access-request-upgrade.spec.ts`.
- [ ] T022 [US3] Validate the recipient's exact eligible individual share at submission and recheck its target, live mask and policy at decision. Update through ordinary sharing, preserving existing bits and identity, in `apps/files_sharing/lib/Service/AccessRequestSubmissionService.php` and `apps/files_sharing/lib/Service/AccessRequestDecisionService.php`. Resolve `Request.original full share ID` against [data-model.md](data-model.md#data-model--file-access-requests).
- [ ] T023 [US3] Expose higher-level requests on the individual share entry in `apps/files_sharing/src/components/SharingEntryInternal.vue` and `apps/files_sharing/lib/Controller/AccessRequestSubmissionController.php`.

## Phase 6 — US4 · Request access as an external visitor (P2)

**Goal** — Accept email and federated visitors and grant ordinary shares through enabled providers.

**Independent test** — Use the numeric link sign-in CTA for each requester type, open its signed-out confirmation receipt, approve and verify actual provider permissions. Compare valid unreadable and unavailable responses and check that attempt 21 is throttled.

- [ ] T024 [P] [US4] Test external form contracts, indistinguishable acknowledgements, enabled types, verified contact routing and atomic rolling throttling in `apps/files_sharing/tests/Controller/AccessRequestExternalControllerTest.php`.
- [ ] T025 [P] [US4] Cover email and permitted peer grants, exact mask support, safe retry and ordinary delivery in `apps/files_sharing/tests/Integration/AccessRequestExternalGrantTest.php` and `tests/playwright/e2e/files_sharing/access-request-external.spec.ts`.
- [ ] T026 [US4] Add the canonical numeric-link sign-in CTA and single external form in `core/Controller/LoginController.php`, `core/src/views/Login.vue` and `apps/files_sharing/templates/access-request-form.php`. Gate the CTA on external request types without resolving the item for the visitor.
- [ ] T027 [US4] Validate required external name and one enabled identifier, normalize identity, resolve permitted federation profiles and verify correspondence delivery when needed in `apps/files_sharing/lib/Service/AccessRequestExternalIdentity.php`. Apply `Request.saved name`, `Request.avatar reference`, `Request.canonical identity` and `Request.correspondence address` from [data-model.md](data-model.md#validation-and-transitions). Wire generic acknowledgements and receipts through `apps/files_sharing/lib/Controller/AccessRequestSubmissionController.php` and `apps/files_sharing/lib/Service/AccessRequestDeliveryService.php`.
- [ ] T028 [US4] Count all public POST attempts centrally in `apps/files_sharing/lib/Controller/AccessRequestSubmissionController.php` and `apps/files_sharing/lib/Service/AccessRequestRateLimiter.php`. Persist `Public receipt and rate window.submission timestamps` and `Public receipt and rate window.keyed source IP` under the atomic rolling-window contract in `apps/files_sharing/lib/Migration/Version36000Date20261208000005.php`. Use [data-model.md](data-model.md#data-model--file-access-requests).
- [ ] T029 [US4] Integrate correlated, recoverable ordinary email and federation grants in `apps/files_sharing/lib/Service/AccessRequestDecisionService.php`, `apps/sharebymail/lib/ShareByMailProvider.php`, `apps/federatedfilesharing/lib/FederatedShareProvider.php` and `apps/federatedfilesharing/lib/Notifications.php`. Require permitted peers and a transport that preserves the exact approved mask. Send external outcomes, decline note and applicable ordinary share link through `apps/files_sharing/lib/Service/AccessRequestDeliveryService.php`.

## Phase 7 — US6 · Follow or withdraw a request (P2)

**Goal** — Expose requester status and withdrawal and expire stale requests.

**Independent test** — Open a pending receipt signed out, verify only permitted details, withdraw and check dismissal. Repeat across the expiry deadline and confirm the requester notice. Test Files for a local user without email.

- [ ] T030 [P] [US6] Test scoped GET/POST, permitted presentation, deadline behavior, withdrawal and dismissal in `apps/files_sharing/tests/Controller/AccessRequestStatusControllerTest.php`.
- [ ] T031 [P] [US6] Verify signed-out status and withdrawal, local no-email Files status, synthetic receipts and disabled-switch continuity in `tests/playwright/e2e/files_sharing/access-request-status.spec.ts`.
- [ ] T032 [US6] Add signed-out receipt and authenticated Files status, saved presentation, per-recipient visibility and explicit withdrawal in `apps/files_sharing/lib/Controller/AccessRequestStatusController.php`, `apps/files_sharing/appinfo/routes.php`, `apps/files_sharing/templates/access-request-status.php` and `apps/files_sharing/src/components/AccessRequests.vue`. Keep requester capabilities independent from decider authority.
- [ ] T033 [US6] Send confirmations to deliverable addresses, including registered local addresses, and wire withdrawal and expiry effects in `apps/files_sharing/lib/Service/AccessRequestDeliveryService.php`. Implement bounded expiry and capability/rate cleanup in `apps/files_sharing/lib/BackgroundJob/AccessRequestExpiryJob.php` and register the jobs in `apps/files_sharing/appinfo/info.xml`. Use the shared transition boundary for dismissal and expiry notice.

## Phase 8 — US5 · Automatically approve routine View requests (P3)

**Goal** — Apply inherited rules using live authority and verified identity.

**Independent test** — Create group and domain rules, request View for the folder and a descendant, and verify same-visit access and attribution. Exercise mailbox verification, removed rules, revoked authority, nonmatches and Edit requests.

- [ ] T034 [P] [US5] Cover rule management and verification contracts, oldest eligible match, ancestry, current creator authority and timeout fallback in `apps/files_sharing/tests/Controller/AccessRequestRulesControllerTest.php` and `apps/files_sharing/tests/Integration/AccessRequestAutoApprovalTest.php`.
- [ ] T035 [P] [US5] Cover group and verified domain grants, same-tab access, mailed links and manual fallback in `tests/playwright/e2e/files_sharing/access-request-rules.spec.ts`.
- [ ] T036 [US5] Persist and manage rules via `apps/files_sharing/lib/Migration/Version36000Date20261208000006.php`, `apps/files_sharing/lib/Db/AccessRequestRuleMapper.php` and `apps/files_sharing/lib/Service/AccessRequestRuleService.php`. Implement `Rule.ID`, `Rule.folder reference`, `Rule.creator UID`, `Rule.selector type`, `Rule.normalized group ID or exact email domain`, `Rule.creation and removal time` and `Rule.stable rule reference` from [data-model.md](data-model.md#data-model--file-access-requests). Check live folder authority and creator group membership.
- [ ] T037 [US5] Evaluate eligible inherited View rules in `apps/files_sharing/lib/Service/AccessRequestAutoApprovalService.php`. Use the shared grant service and record creator and rule. Issue purpose-bound mailbox verification, recheck current eligibility on confirmation, and queue manual review when verification is unsuccessful or times out before expiry through `apps/files_sharing/lib/BackgroundJob/AccessRequestExpiryJob.php`.
- [ ] T038 [US5] Wire Requests → Rules, explicit verification confirmation, and same-tab redirect after a confirmed share in `apps/files_sharing/lib/Controller/AccessRequestRulesController.php`, `apps/files_sharing/templates/access-request-verification.php`, `apps/files_sharing/appinfo/routes.php` and `apps/files_sharing/src/components/AccessRequests.vue`. Deliver the share link by email through `apps/files_sharing/lib/Service/AccessRequestDeliveryService.php`.

## Phase 9 — Polish and cross-cutting concerns

- [ ] T039 [P] Wire admin-only typed controls, bounds and inherited defaults through `apps/settings/lib/Settings/Admin/Sharing.php`, `apps/settings/src/sections/sharing/composables/useSharingSettings.ts` and `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue`. Verify gates and existing receipt continuity in `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.spec.ts` and `tests/playwright/e2e/files_sharing/access-request-settings.spec.ts`. Depends on T004 and the relevant submission, grant and status flows for end-to-end checks.
- [ ] T040 [P] Publish typed post-commit lifecycle events and route Activity to the owner and eligible deciders, with stable event IDs, in `apps/files_sharing/lib/Event/AccessRequestLifecycleEvent.php` and `apps/files_sharing/lib/Listener/AccessRequestActivityListener.php`. Subscribe and map restricted audit details in `apps/admin_audit/lib/AppInfo/Application.php` and `apps/admin_audit/lib/Listener/AccessRequestEventListener.php`. Verify audience, event coverage, attribution and audit fields in `apps/admin_audit/tests/Listener/AccessRequestEventListenerTest.php` and `apps/files_sharing/tests/Listener/AccessRequestActivityListenerTest.php`. Wire the producers after their story transitions are available.
- [ ] T041 [P] Record opted-in aggregate requester-type volume, decision time distribution, email share of decisions, auto-approval rate and deduplicated link outcomes using `apps/files_sharing/lib/Metrics/AccessRequestMetrics.php` and `apps/files/lib/Controller/ViewController.php`. Cover opt-out, aggregation and redirect deduplication in `apps/files_sharing/tests/Metrics/AccessRequestMetricsTest.php`. Use the finalized lifecycle event interface from T040.
- [ ] T042 Review changed entry points for authenticated, public and embedded consumers and verify event wiring in `apps/files/src/components/FilesSidebar/FilesSidebarTab.vue`, `apps/files_sharing/src/components/SharingEntryInternal.vue` and `tests/playwright/e2e/files_sharing/access-request-submission.spec.ts`. Run `build/autoloaderchecker.sh` and execute live and automated validation from `specs/001-file-access-requests/quickstart.md`. Record observed results and the SC-001/002/003 study measurements when participant and opt-in data are available.

## Dependencies and execution order

`Setup → Foundation → US1 → US2 → US3 and US4`. US6 uses the submission receipts and dismissal from US1–US2 and the external delivery channels from US4. US5 uses US2's decision service, US4's external identities and grants, and US6's receipt and expiry interfaces. US3 is independent of those later stories once US2 is complete. Shared route, service and component edits across phases should be sequenced or integrated together. T042 follows the other implementation and verification tasks.

## Parallel examples

- **US1** — T007 and T008 can define their tests together after the foundation.
- **US2** — T012 and T013 can define tests together. After T017, T018 and T019 can integrate their separate delivery surfaces.
- **US3** — T020 and T021 can define the persistence and browser tests together.
- **US4** — T024 and T025 can define the public contract and provider tests together.
- **US6** — T030 and T031 can define the status contract and browser tests together.
- **US5** — T034 and T035 can define the rule contracts and browser tests together.
- **Cross-cutting** — Settings and event subscribers can be developed concurrently after their prerequisites. Metrics can proceed alongside subscriber work once the event interface is stable.

## Implementation strategy

Validate US1 as the submission MVP. Add US2 before a rollout that needs requests resolved end to end. Deliver the individual-share upgrade, external flows and requester status as separate increments, then enable automatic View rules with their verification and expiry paths in place. The plan calls for discussing the cross-subsystem design with maintainers before implementation.

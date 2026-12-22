<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Tasks for File Access Requests

**Inputs** [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [interface contract](contracts/access-requests.md), and [quickstart](quickstart.md).

A task marked [P] can run alongside the other tasks identified in its phase's parallel example. New filenames are implementation targets. In field citations, `Entity.field` uses the canonical record name and the corresponding field phrase from the data model table. Tests cover new behavior per repository policy and the plan. Write the phase's tests before implementing that phase and verify they fail for the expected reason.

## Phase 1 — Setup

- [ ] T001 Prepare the disposable Nextcloud, SMTP capture, partner instance, and SQLite/PostgreSQL test configurations using `specs/001-file-access-requests/quickstart.md`. Use the toolchain in `package.json` and browser harness in `playwright.config.ts`.

## Phase 2 — Foundational

- [ ] T002 [P] Specify persisted lifecycle, uniqueness, deadline, replacement, stale-action, competing-transition and retry behavior in `apps/files_sharing/tests/Db/AccessRequestLifecycleTest.php`, using independent connections for concurrency.
- [ ] T003 [P] Specify defaults, mode inheritance, expiry bounds, and trusted-proxy rolling-hour quota behavior in `apps/files_sharing/tests/Service/AccessRequestSettingsTest.php`.
- [ ] T004 Create the portable schema and indexes in `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php` and transactional mapping in `apps/files_sharing/lib/Db/AccessRequestMapper.php`. Apply [data-model.md](data-model.md) to `Request.opaque ID`, `Request.stable file ID`, `Request.owner UID`, `Request.requester kind`, `Request.canonical identity where verified`, `Request.submitted profile`, `Request.verification provenance`, `Request.optional message`, `Request.requested level`, `Request.optional direct-share provider ID`, `Request.created and expiry timestamps`, `Request.state`, `Request.generation`, `Request.resolution timestamp`, `Request.actor`, `Request.channel`, `Request.granted level`, `Request.decline note`, `Request.rule and creator attribution`, `Request.resulting provider-qualified share ID`, `Pending slot.stable file ID`, `Pending slot.verified requester key`, `Pending slot.active request`, and `Pending slot.random claim key`.
- [ ] T005 [P] Implement settings, mode checks, and atomic quota reservations in `apps/files_sharing/lib/Service/AccessRequestSettings.php` and `apps/files_sharing/lib/Db/AccessRequestQuotaMapper.php` using `Settings and metrics.Sharing app settings` and `Settings and metrics.atomic quotas` in [data-model.md](data-model.md). Expose master, email, federation, auto-approval and expiry controls in `apps/settings/lib/Settings/Admin/Sharing.php` and `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue`. Use the existing admin-authorized settings path and cover persistence and validation in `apps/settings/tests/Settings/Admin/SharingTest.php`.
- [ ] T006 Implement generation-guarded submission, replacement, and terminal transitions with synchronous deadline enforcement in `apps/files_sharing/lib/Service/AccessRequestLifecycle.php`. Implement the transactional outbox in `apps/files_sharing/lib/Db/AccessRequestDeliveryMapper.php` and bounded expiry and delivery jobs in `apps/files_sharing/lib/BackgroundJob/ExpireAccessRequests.php` and `apps/files_sharing/lib/BackgroundJob/DeliverAccessRequestEffects.php`. Apply `Delivery record.stable lifecycle event ID`, `Delivery record.recipient`, `Delivery record.channel`, `Delivery record.retry state and timestamp`, `Delivery record.effect`, and `Delivery record.retryable mail secrets` from [data-model.md](data-model.md). Register jobs in `apps/files_sharing/appinfo/info.xml`.

## Phase 3 — US1 Request access from an existing link (P1)

**Goal** Let local users submit and track requests from internal links and let authorized deciders issue ordinary owner-managed shares.

**Independent test** Open an existing internal link with a local requester, request Edit, approve View from a notification, and open the item. Submit another request and withdraw from its private status link. Verify the resolved actions are inactive and compare authorized and generic fallback views.

- [ ] T007 [P] [US1] Test local entry, submission, disclosure and previews, status, withdrawal, session decisions, and owner disclosure routes from the contract in `apps/files_sharing/tests/Controller/AccessRequestControllerTest.php`. Cover unavailable and excluded storage, owner changes, unauthorized fields and token scope.
- [ ] T008 [P] [US1] Test effective deciders, direct/group/team deduplication, out-of-office modifier fallback, permission loss, policy failures, grant recovery and single mutation in `apps/files_sharing/tests/Service/AccessRequestDecisionTest.php` and `tests/lib/Share20/AccessRequestGrantTest.php`.
- [ ] T009 [P] [US1] Specify request-card and status behavior in `apps/files_sharing/src/components/AccessRequestCard.spec.ts` and the local link-to-notification journey in `tests/playwright/access-requests-local.spec.ts`.
- [ ] T010 [US1] Implement stable owner-home item resolution and authorized rich/generic projections in `apps/files_sharing/lib/Service/AccessRequestDisclosure.php`. Authorize preview retrieval before fetching and implement owner-only opt-in with ownership-change handling using `Disclosure preference.stable file ID` and `Disclosure preference.owner UID` in [data-model.md](data-model.md).
- [ ] T011 [US1] Implement local session identity, permission masks, optional message validation and pending-slot submission in `apps/files_sharing/lib/Service/AccessRequestSubmission.php` using `Request.requester kind`, `Request.optional message`, and `Request.requested level` in [data-model.md](data-model.md).
- [ ] T012 [P] [US1] Resolve and persist notification recipients in `apps/files_sharing/lib/Service/AccessRequestRecipients.php` and `apps/files_sharing/lib/Db/AccessRequestRecipientMapper.php`. Apply `Recipient.request ID`, `Recipient.recipient UID`, `Recipient.recorded role`, `Recipient.notification identifiers`, and `Recipient.delivery state` from [data-model.md](data-model.md). Recheck current authority for decision projections and actions.
- [ ] T013 [P] [US1] Implement scoped issuance, digest lookup, retention, outcome viewing, generation checks and clean confirmation sessions in `apps/files_sharing/lib/Service/AccessRequestCapabilities.php` and `apps/files_sharing/lib/Db/AccessRequestCapabilityMapper.php`. Apply `Capability.request ID`, `Capability.generation`, `Capability.random-token digest`, `Capability.purpose`, `Capability.bound subject`, `Capability.optional action and level`, `Capability.issued and expiry timestamps`, and `Capability.redemption metadata` from [data-model.md](data-model.md).
- [ ] T014 [P] [US1] Extract reusable sharing validation, including inherited attributes, in `apps/files_sharing/lib/Controller/ShareAPIController.php` and `lib/private/Share20/Manager.php`. Add scoped staging for ordinary owner-managed local grants in `lib/private/Share20/DefaultShareProvider.php`, with side effects dispatched after commit.
- [ ] T015 [US1] Coordinate grant staging, current authority and policy checks, single resolution, and retryable grant failures in `apps/files_sharing/lib/Service/AccessRequestDecision.php` and `apps/files_sharing/lib/Db/AccessRequestGrantMapper.php`. Apply `Grant attempt.request ID and generation`, `Grant attempt.unique operation ID`, `Grant attempt.actor`, `Grant attempt.chosen mask`, `Grant attempt.intended recipient and provider`, `Grant attempt.staged grant reference`, `Grant attempt.delivery phase`, and `Grant attempt.retry metadata` from [data-model.md](data-model.md).
- [ ] T016 [US1] Wire the local entry, submission, disclosure, thumbnail, status, withdrawal, sidebar listing, session decisions, and signed-out email decision GET/POST in `apps/files_sharing/lib/Controller/AccessRequestController.php` and `apps/files_sharing/appinfo/routes.php`. Implement explicit CSRF-protected confirmation, authorized terminal outcome links, private response headers, and clean navigation.
- [ ] T017 [P] [US1] Render localized decider actions, informational modifier notifications, and requester outcomes in `apps/files_sharing/lib/Notification/Notifier.php` and `apps/files_sharing/lib/Service/AccessRequestMail.php`. Deliver receipts where possible, bind email actions to their recipients and close outstanding notification actions after commit.
- [ ] T018 [P] [US1] Integrate the existing numeric redirect and local fallback in `apps/files/lib/Controller/ViewController.php`. Preserve successful links and existing sign-in redirects.
- [ ] T019 [P] [US1] Render the shared request card, pending card, status and decision confirmation in `apps/files_sharing/src/components/AccessRequestCard.vue`, `apps/files_sharing/src/views/AccessRequestStatus.vue`, and `apps/files_sharing/src/views/AccessRequestDecision.vue`. Register the entry bundle `apps/files_sharing/src/access-requests.ts` in `vite.config.ts` and mount it from `apps/files_sharing/templates/access-requests.php`.
- [ ] T020 [US1] Integrate owner disclosure and pending request listing, level selection and decline note in `apps/files_sharing/src/views/SharingTab.vue` and `apps/files_sharing/src/views/AccessRequests.vue`. Cover Files sidebar decisions and authenticated-context gating in `apps/files_sharing/src/views/SharingTab.spec.ts`.

## Phase 4 — US2 Request a higher permission level (P2)

**Goal** Let a direct share recipient request more permission and preserve the existing share.

**Independent test** Request Edit from a direct View share and approve in the sidebar. Verify editing works with the original share ID and share count. Repeat with a revoked target and verify a pending failure.

- [ ] T021 [P] [US2] Specify upgrade submission and decision contracts, strict increase, preservation of existing permissions and recipients, and rejection of stale targets in `apps/files_sharing/tests/Service/AccessRequestUpgradeTest.php` and `apps/files_sharing/tests/Controller/AccessRequestUpgradeControllerTest.php`.
- [ ] T022 [P] [US2] Specify the upgrade affordance in `apps/files_sharing/src/components/SharingEntryInternal.spec.ts`.
- [ ] T023 [US2] Resolve the eligible direct share from the authenticated recipient and node in `apps/files_sharing/lib/Service/AccessRequestSubmission.php` and `apps/files_sharing/lib/Controller/AccessRequestController.php`. Apply `Request.optional direct-share provider ID` from [data-model.md](data-model.md). Keep group/team grants intact when an individual grant is eligible.
- [ ] T024 [US2] Revalidate the direct share and union the selected mask with existing permissions under the grant fence in `apps/files_sharing/lib/Service/AccessRequestDecision.php` and `lib/private/Share20/Manager.php`. Stage updates through ordinary share policy, enforce a strict increase, and offer only valid decision levels.
- [ ] T025 [US2] Connect the eligible recipient's action to the existing request card and sidebar in `apps/files_sharing/src/components/SharingEntryInternal.vue` and `apps/files_sharing/src/views/AccessRequests.vue`.

## Phase 5 — US3 Request access from outside the instance (P2)

**Goal** Let visitors submit from login and let deciders grant ordinary email or federated shares by explicit signed-out confirmation.

**Independent test** Submit separate email and Cloud ID requests from login. Open decider links with GET, confirm on a phone without signing in, then verify the expected share types and private status receipts.

- [ ] T026 [P] [US3] Specify public entry, submission, status and email confirmation contracts, equivalent private/unavailable receipts, identity validation, quota and disabled modes in `apps/files_sharing/tests/Controller/ExternalAccessRequestControllerTest.php` and `tests/playwright/access-requests-external.spec.ts`.
- [ ] T027 [P] [US3] Specify restricted partner routing, redirect checks, delivery failure, reconciliation and deduplication in `apps/federatedfilesharing/tests/AccessRequestFederationTest.php` and `apps/sharebymail/tests/AccessRequestMailGrantTest.php`.
- [ ] T028 [US3] Implement administrator-approved canonical partner routing and private partner exceptions in `apps/federatedfilesharing/lib/AccessRequestDestinationPolicy.php` and `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue`. Apply `Settings and metrics.administrator partner policy` in [data-model.md](data-model.md), checking targets and redirects at connection time. Cover authorization and persistence in `apps/settings/tests/Settings/Admin/SharingTest.php`.
- [ ] T029 [US3] Stage ordinary email grants and delivery in `apps/sharebymail/lib/ShareByMailProvider.php`, then implement scoped federated staging, stable correlation, acceptance reconciliation and compensation in `apps/federatedfilesharing/lib/FederatedShareProvider.php` and `apps/files_sharing/lib/Service/AccessRequestDecision.php`. Apply `Grant attempt.unique operation ID`, `Grant attempt.delivery phase`, and `Grant attempt.retry metadata` in [data-model.md](data-model.md). Preserve the fence on ambiguous outcomes and report delivery failures to authorized deciders.
- [ ] T030 [US3] Enable public submission, generic receipts, and optional approved-destination profile enrichment in `apps/files_sharing/lib/Service/AccessRequestSubmission.php`, `apps/files_sharing/lib/Controller/AccessRequestController.php`, and `apps/files_sharing/lib/Service/AccessRequestMail.php`. Apply `Request.canonical identity where verified`, `Request.submitted profile`, `Request.verification provenance`, and `Pending slot.random claim key` in [data-model.md](data-model.md). Enforce quota before submission, keep directory enrichment distinct from ownership proof, and render default profile data without blocking status reads.
- [ ] T031 [US3] Connect validated same-instance destinations to the external request card in `core/Controller/LoginController.php`, `core/templates/login.php`, and `apps/files_sharing/src/components/AccessRequestCard.vue). Cover login link eligibility in `tests/Core/Controller/LoginControllerTest.php`.

## Phase 6 — US4 Automatically grant routine View requests (P3)

**Goal** Let current folder deciders manage group and domain rules for automatic View grants.

**Independent test** Exercise matching and nonmatching child requests, unverified and verified mailbox claims, same-tab opening and email delivery, and rule removal or revoked creator authority.

- [ ] T032 [P] [US4] Specify rules and verification GET/POST contracts, current authority, proof-bound promotion, deterministic selection, and removal/grant races in `apps/files_sharing/tests/Controller/AccessRequestRulesControllerTest.php` and `apps/files_sharing/tests/Service/AccessRequestRuleTest.php`.
- [ ] T033 [P] [US4] Specify rule management and verified email redirect behavior in `apps/files_sharing/src/views/AccessRequestRules.spec.ts` and `tests/playwright/access-requests-rules.spec.ts`.
- [ ] T034 [US4] Implement rule persistence, authorized listing/addition/deletion, and serialized View selection in `apps/files_sharing/lib/Db/AccessRequestRuleMapper.php` and `apps/files_sharing/lib/Service/AccessRequestRuleService.php`. Apply `Rule.stable folder ID`, `Rule.creator UID`, `Rule.group ID`, `Rule.normalized exact domain`, and `Rule.created timestamp` in [data-model.md](data-model.md). Recheck creator authority and group membership, select nearest-folder then lowest-ID matches, and record attribution through the grant path.
- [ ] T035 [US4] Implement explicit mailbox verification, verified pending-slot promotion, and automatic grant invocation for local and verified email candidates in `apps/files_sharing/lib/Service/AccessRequestSubmission.php` and `apps/files_sharing/lib/Controller/AccessRequestController.php`. Apply `Capability.purpose`, `Request.verification provenance`, and `Pending slot.verified requester key` from [data-model.md](data-model.md). Email the ordinary share link and redirect in the same tab only after successful verified automatic email approval.
- [ ] T036 [US4] Wire rule and verification routes in `apps/files_sharing/appinfo/routes.php` and `apps/files_sharing/lib/Controller/AccessRequestRulesController.php`. Add Requests → Rules and localized explicit verification UI in `apps/files_sharing/src/views/AccessRequestRules.vue`, `apps/files_sharing/src/views/AccessRequests.vue`, and `apps/files_sharing/src/access-requests.ts`.

## Phase 7 — Polish and cross-cutting concerns

- [ ] T037 [P] Test attribution and deduplication of every required lifecycle/rule event and private data exclusions in `apps/files_sharing/tests/Service/AccessRequestActivityTest.php` and `apps/admin_audit/tests/Listener/AccessRequestEventListenerTest.php`.
- [ ] T038 [P] Test metric definitions, opt-in gating, and aggregate-only output in `apps/files_sharing/tests/Service/AccessRequestMetricsTest.php`.
- [ ] T039 [P] Emit persisted typed lifecycle and rule events in `apps/files_sharing/lib/Event/AccessRequestLifecycleEvent.php` and wire Activity and enabled audit in `apps/files_sharing/lib/Activity/AccessRequestProvider.php`, `apps/admin_audit/lib/Listener/AccessRequestEventListener.php`, and `apps/files_sharing/lib/AppInfo/Application.php` and `apps/admin_audit/lib/AppInfo/Application.php`. Include applicable attribution and ordinary share IDs, with private links excluded.
- [ ] T040 [P] Collect aggregate request counts, decision latency, email decision share, automatic approval share and internal-link miss rate in `apps/files_sharing/lib/Service/AccessRequestMetrics.php` and `apps/files/lib/Controller/ViewController.php`. Use `Settings and metrics.aggregate metric counters and latency buckets` in [data-model.md](data-model.md), instrument fallback outcomes and expose aggregates through an opt-in integration point.
- [ ] T041 Verify translations, accessibility, access controls, token handling, federation routing and component consumers in `apps/files_sharing/src/views/SharingTab.vue` and `apps/files_sharing/src/components/SharingEntryInternal.vue`, including authenticated Files, public sharing, Smart Picker and reference widgets where applicable.
- [ ] T042 Run the live matrix in `specs/001-file-access-requests/quickstart.md`, including SQLite/PostgreSQL concurrency and fault injection, migration portability, frontend and browser tests, and `build/autoloaderchecker.sh`. Record trial and release measurement results against `specs/001-file-access-requests/spec.md` as the corresponding usability and post-GA windows become available.

## Dependencies and execution order

```text
Setup → Foundation → US1 ─┬→ US2 ─────────┐
                         └→ US3 → US4 ───┴→ Polish and full validation
```

US2 uses US1's request lifecycle, local decision service and sidebar. US3 uses US1's card, capability and decision flow. US4 uses US3's external email grant flow and US1's folder authority. Each story can be verified using its own fixtures once its dependencies are present. Deliver in phase order when working in one checkout. US2 and US3 share production files, so coordinate edits to the controller, submission, and decision services if work overlaps.

### Parallel examples

- Foundation — T002 and T003 can be drafted together. Once those tests are in place, T004 and T005 can proceed together before T006.
- US1 — T007–T009 can be drafted together. After disclosure and submission are in place, T012–T014 can proceed together before T015. After T016, T017–T019 can proceed together before T020.
- US2 — T021 and T022 can be drafted together. Implement T023–T025 in order.
- US3 — T026 and T027 can be drafted together. Complete T028 before using the partner policy in T029, then integrate public submission and entry in T030–T031.
- US4 — T032 and T033 can be drafted together. Implement T034–T036 in order.
- Polish — T037 and T038 can be drafted together. T039 and T040 can proceed together after those tests.

## Implementation strategy

Deliver setup, foundation and US1 for the MVP. Validate the local request-to-share path, notification decisions, status and withdrawal before adding the upgrade and external increments. Add rules after external approvals and delivery are working. Validate all increments together before submission, and measure usability and opted-in internal-link outcomes in the windows defined by the specification.

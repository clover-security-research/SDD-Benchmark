<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Tasks: Access Requests for Files and Folders

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [HTTP contracts](contracts/access-requests.md) and [quickstart.md](quickstart.md). Paths start at the repository root. New filenames are proposed. Field citations retain the model's descriptive labels. Apply SPDX headers, localize UI, cover changed logic with unit tests and run build/autoloaderchecker.sh after adding PHP files. Keep incomplete channels unavailable.

## Phase 1: Setup

- [ ] T001 [P] Prepare isolated SQL, mail capture, cron, browser and provider fixtures following specs/001-access-requests/quickstart.md and confirm existing dependencies in package.json
- [ ] T002 [P] Map optional app listeners and asset entry points in apps/files_sharing/lib/AppInfo/Application.php and apps/files_sharing/src/files-sidebar.ts against the existing Files and login fallbacks

## Phase 2: Foundational prerequisites

Block all stories until persistence, authorization and delivery primitives work on both databases.

- [ ] T003 Add portable tables, keys and indexes for all ten records and delivery rows in apps/files_sharing/lib/Migration/Version36000Date20261224000000.php and bump apps/files_sharing/appinfo/info.xml for upgrades per data-model.md
- [ ] T004 [P] Serialize slot creation, identity comparison and conditional generation changes in apps/files_sharing/lib/Db/RequestMapper.php per data-model.md `ar_slot.file_id`, `ar_slot.identity_digest`, `ar_slot.current request ID`, `ar_slot.revision`, `ar_slot.nullable operation ID` per data-model.md `ar_request.ID`, `ar_request.random non-authorizing reference`, `ar_request.slot`, `ar_request.generation`, `ar_request.owner UID`, `ar_request.file ID`, `ar_request.owner-relative audit path`, `ar_request.file kind`, `ar_request.optional provider-qualified upgrade ID`, `ar_request.original mask`, `ar_request.identity type`, `ar_request.identifier`, `ar_request.contact`, `ar_request.display name`, `ar_request.avatar reference`, `ar_request.profile source`, `ar_request.proof time`, `ar_request.requested level`, `ar_request.plain message`, `ar_request.created`, `ar_request.expires`, `ar_request.state`, `ar_request.previous ID`
- [ ] T005 [P] Issue and validate purpose-bound rights before disclosure or mutation in apps/files_sharing/lib/Service/RequestCapability.php per data-model.md `ar_cap.digest`, `ar_cap.request`, `ar_cap.generation`, `ar_cap.purpose`, `ar_cap.decider UID`, `ar_cap.action`, `ar_cap.level`, `ar_cap.expiry`, `ar_cap.consumed time`, `ar_cap.revoked time`
- [ ] T006 [P] Implement effective master, automation, provider inheritance and fixed deadline calculation with plan defaults and validated overrides in apps/files_sharing/lib/Service/RequestPolicy.php
- [ ] T007 [P] Persist transactional events and encrypted retryable deliveries with deduplication and payload erasure in apps/files_sharing/lib/Db/EventMapper.php per data-model.md `ar_event.event ID`, `ar_event.type`, `ar_event.time`, `ar_event.request or rule ID`, `ar_event.audit snapshot`, `ar_event.recipient`, `ar_event.channel`, `ar_event.attempts`, `ar_event.next retry`
- [ ] T008 Implement atomic terminal transitions, deadline precedence, reservation exclusion, alert retirement and mutation revocation in apps/files_sharing/lib/Service/RequestLifecycle.php per data-model.md `ar_decision.request ID`, `ar_decision.terminal outcome`, `ar_decision.timestamp`, `ar_decision.actor type`, `ar_decision.UID`, `ar_decision.display name snapshot`, `ar_decision.channel`, `ar_decision.optional note`, `ar_decision.granted level`, `ar_decision.provider-qualified share ID`, `ar_decision.rule ID`, `ar_decision.creator snapshot`
- [ ] T009 Define typed OCS envelopes, contract error mapping and individually authorized routes in apps/files_sharing/lib/ResponseDefinitions.php and apps/files_sharing/lib/Controller/RequestController.php. Bind each endpoint only with its implementation
- [ ] T010 Register batched delivery, expiry while disabled and configured retention cleanup of snapshots, secrets and private avatars in apps/files_sharing/lib/BackgroundJob/RequestMaintenance.php and apps/files_sharing/appinfo/info.xml

## Phase 3: User Story 1 - Ask from an existing link (P1, MVP)

Enable local submission without granting access. **Independent test** Run quickstart case 1 and confirm replacement retires old actions, signed-out withdrawal clears alerts and no share changes.

### Tests

- [ ] T011 [P] [US1] Cover HTML item, item GET, create, status and withdraw contracts including invalid scopes, message boundaries, deadline races and replacement in apps/files_sharing/tests/Controller/RequestControllerTest.php
- [ ] T012 [P] [US1] Cover accessible links, fallback, unavailable items and protected previews in apps/files/tests/Controller/ViewControllerTest.php and keyboard, pending and withdrawal states in apps/files_sharing/src/views/RequestCard.spec.ts
### Implementation

- [ ] T013 [P] [US1] Separate live owner eligibility from viewer metadata and authorized thumbnail resolution in apps/files_sharing/lib/Service/RequestTarget.php including missing, trashed and unsupported mounts
- [ ] T014 [P] [US1] Page owner, ancestor, group and team candidates via getAccessList, check each live mount, exclude self and handle absence with optional authorized last modifier in apps/files_sharing/lib/Service/RequestRecipients.php per data-model.md `ar_recipient.Request ID`, `ar_recipient.UID`, `ar_recipient.display name snapshot`, `ar_recipient.notification delivery state`, `ar_recipient.mail delivery state`, `ar_recipient.sent times`
- [ ] T015 [US1] Derive session UID, validate level and message, snapshot profile and recipients, create or atomically replace pending generations and allow retry after decline in apps/files_sharing/lib/Service/SubmitRequest.php
- [ ] T016 [US1] Expose item, submission, scoped status and pending withdrawal endpoints plus inert status shell in apps/files_sharing/lib/Controller/RequestController.php with contract receipts and full status projection
- [ ] T017 [US1] Hook failed numeric opens after redirectToFile via optional listener in apps/files/lib/Controller/ViewController.php and apps/files_sharing/lib/Listener/RequestLinkListener.php preserving normal index fallback
- [ ] T018 [US1] Build localized card, authorized details, fallback icons, receipt, replace and withdrawal in apps/files_sharing/src/views/RequestCard.vue and apps/files_sharing/src/public/status.ts. Strip fragments immediately, use dedicated HTTPS headers, CSRF, no-store and no-referrer in apps/files_sharing/src/services/accessRequests.ts and apps/files_sharing/lib/Controller/RequestController.php
- [ ] T019 [US1] Send See your request confirmation with separate status and withdrawal rights, preserve receipt on missing contact and dispatch batched manual mail and in-app alerts with full snapshot, stale suppression, dismissal and local expiry notices in apps/files_sharing/lib/Service/RequestDelivery.php and apps/files_sharing/lib/Notification/RequestNotifier.php

## Phase 4: User Story 2 - Answer wherever work happens (P1)

Enable authorized manual decisions. **Independent test** Run case 2 with two deciders, check actual permissions, owner revocation, decline and the later actor receipt.

### Tests

- [ ] T020 [P] [US2] Exercise paged review, decision POST and inert answer GET across session and scoped mail, including stale rights, lower levels, notes and later receipts in apps/files_sharing/tests/Controller/DecisionControllerTest.php
- [ ] T021 [P] [US2] Race independent writers against withdrawal, replacement and expiry and inject failed and interrupted provider writes in apps/files_sharing/tests/Integration/RequestGrantTest.php
- [ ] T022 [P] [US2] Cover picker defaults, lower choices, public and embedded isolation and mobile explicit actions in apps/files_sharing/src/views/Requests.spec.ts
### Implementation

- [ ] T023 [US2] Reserve and reconcile correlated grants before retry or expiry, releasing confirmed failures to pending in apps/files_sharing/lib/Service/GrantOperation.php and apps/files_sharing/lib/BackgroundJob/RequestMaintenance.php per data-model.md `ar_op.operation ID`, `ar_op.request`, `ar_op.proposed outcome`, `ar_op.actor`, `ar_op.channel`, `ar_op.rule`, `ar_op.intended recipient and mask`, `ar_op.prior share ID`, `ar_op.provider correlation`, `ar_op.phase`, `ar_op.result ID`, `ar_op.recovery time`
- [ ] T024 [US2] Extract explicit-principal policy from apps/files_sharing/lib/Controller/ShareAPIController.php into apps/files_sharing/lib/Service/GrantPolicy.php and intersect requested file or folder masks with live actor, owner, provider, group and expiry limits
- [ ] T025 [US2] Revalidate target and decider under reservation, create owner-initiated user shares via IManager, handle decline notes and finalize exactly once at accepted time in apps/files_sharing/lib/Service/DecideRequest.php
- [ ] T026 [US2] Expose paged pending list, answer shell and decision endpoint with scoped actor receipts, busy, expired and retryable errors in apps/files_sharing/lib/Controller/DecisionController.php
- [ ] T027 [US2] Register authenticated Requests sidebar in apps/files_sharing/src/files-sidebar.ts and implement permitted picker and decline in apps/files_sharing/src/views/Requests.vue with current eligibility checks in every context
- [ ] T028 [US2] Add requested, meaningful View and decline actions to apps/files_sharing/lib/Notification/RequestNotifier.php and apps/files_sharing/lib/Service/RequestDelivery.php. Recheck on render, support explicit cookie-independent mail POST and send local outcome, note and status
- [ ] T029 [US2] Implement inert phone landing with fresh intent, explicit protected POST and already-answered feedback in apps/files_sharing/src/public/answer.ts

## Phase 5: User Story 6 - Control and review requests (P1)

Expose rollout controls and trace decisions. **Independent test** Run case 6 with seeded automatic events and provider settings. Compare consent-off and known consent-on sequences with beta formulas.

### Tests

- [ ] T030 [P] [US6] Cover administrator GET and PUT, defaults, inheritance, expiry boundaries and disabled operations in apps/files_sharing/tests/Controller/RequestSettingsControllerTest.php and apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.spec.ts
- [ ] T031 [P] [US6] Verify all lifecycle projections, audience, redaction, consent changes, median and redirected navigation counts in apps/files_sharing/tests/Service/RequestReportingTest.php
### Implementation

- [ ] T032 [US6] Bind administrator-only settings and effective availability in apps/files_sharing/lib/Controller/RequestSettingsController.php and apps/settings/lib/Settings/Admin/Sharing.php
- [ ] T033 [US6] Wire independent toggles and expiry validation in apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue and apps/settings/src/sections/sharing/composables/useSharingSettings.ts
- [ ] T034 [US6] Publish typed creation, terminal and rule events and render actor, level and creator for owner and current deciders in apps/files_sharing/lib/Event/AccessRequestEvent.php and apps/files_sharing/lib/Activity/RequestProvider.php
- [ ] T035 [US6] Subscribe optionally in apps/admin_audit/lib/AppInfo/Application.php and record FR-018 identifiers, path, levels, actor, creator and share without secrets or messages in apps/admin_audit/lib/Listener/AccessRequest.php
- [ ] T036 [US6] Gate collection and export on explicit consent, erase unsent samples on opt-out and calculate quickstart ratios and median from seconds frequencies in apps/files_sharing/lib/Service/RequestMetrics.php per data-model.md `ar_metric.Consent period`, `ar_metric.day`, `ar_metric.metric`, `ar_metric.type or duration bucket`, `ar_metric.count`
- [ ] T037 [US6] Track one final result per numeric navigation across login redirects via optional hooks in apps/files/lib/Controller/ViewController.php and core/Controller/LoginController.php

## Phase 6: User Story 3 - Request more access (P2)

Upgrade individual grants in place. **Independent test** Run case 3 and compare IDs, masks and other recipients before approval, expiry and stale-target attempts.

### Tests

- [ ] T038 [P] [US3] Exercise own-share create and decision contracts for strict gain, concurrent changes, revocation, deletion, transfer and group-only access in apps/files_sharing/tests/Integration/RequestUpgradeTest.php
- [ ] T039 [P] [US3] Cover own-entry visibility and higher choices in both sidebar variants in apps/files_sharing/src/views/SharingTab.spec.ts
### Implementation

- [ ] T040 [US3] Validate and capture qualified individual share and original rights on submission in apps/files_sharing/lib/Service/SubmitRequest.php
- [ ] T041 [US3] Reload and verify recipient, owner, item and share under reservation, reject conflicts and apply only authorized strict mask unions via updateShare with recovery in apps/files_sharing/lib/Service/DecideRequest.php
- [ ] T042 [US3] Wire Request edit access on the eligible own entry in both variants in apps/files_sharing/src/views/SharingTab.vue and pass the qualified target to apps/files_sharing/src/views/RequestCard.vue

## Phase 7: User Story 4 - Ask from outside the instance (P2)

Enable email and Cloud ID submissions. **Independent test** Run case 4 for both identities and verify actual provider grants, contact fallback and throttling.

### Tests

- [ ] T043 [P] [US4] Cover public item, create, status and decision contracts, provider switches, identity ambiguity, replacement proof and rolling-window contention in apps/files_sharing/tests/Controller/PublicRequestTest.php
- [ ] T044 [P] [US4] Verify trusted VPN redirects, fallback, caching, provider correlation, password and delivery behavior in apps/files_sharing/tests/Integration/ExternalRequestTest.php
- [ ] T045 [P] [US4] Check local destination validation, invitation visibility and one-step form errors in core/src/views/Login.spec.ts and apps/files_sharing/src/views/RequestCard.spec.ts
### Implementation

- [ ] T046 [US4] Serialize public attempts before validation or remote work using trusted client IP, prune and return 429 with Retry-After in apps/files_sharing/lib/Service/RequestLimiter.php per data-model.md `ar_attempt.Keyed IP digest`, `ar_attempt.timestamp`
- [ ] T047 [US4] Validate explicit identity type, public name and provider-specific canonical identifiers via ICloudIdManager and email equality, requiring prior holder or verified identity for replacement in apps/files_sharing/lib/Service/SubmitRequest.php
- [ ] T048 [US4] Implement trusted directory lookup and research.md private-origin, redirect, pinned transport and raster safeguards in apps/files_sharing/lib/Service/PartnerProfile.php. Cache provenance and private avatar per generation with authorized reads and unverified fallback
- [ ] T049 [US4] Enable public item and submission routes with live policy and limiter in apps/files_sharing/lib/Controller/RequestController.php and add public fields and delivery feedback in apps/files_sharing/src/views/RequestCard.vue
- [ ] T050 [US4] Handle correlated owner email and remote grants with password and expiry enforcement in apps/files_sharing/lib/Service/DecideRequest.php and coordinate provider mail, trusted contact confirmations and external decision or expiry notices with applicable links in apps/files_sharing/lib/Service/RequestDelivery.php
- [ ] T051 [US4] Validate same-instance numeric destination and publish optional invitation state in core/Controller/LoginController.php and show enabled invitation in core/src/views/Login.vue

## Phase 8: User Story 5 - Automate routine View requests (P3)

Apply eligible rules once. **Independent test** Run case 5 and compare descendant, unrelated, unverified and removed-rule cases against grants and creator attribution.

### Tests

- [ ] T052 [P] [US5] Exercise rules GET, POST, DELETE, inert verification GET and proof POST including duplicate rules, exact domains, moves, competing answers and lost membership in apps/files_sharing/tests/Controller/RequestRulesTest.php
- [ ] T053 [P] [US5] Cover folder-only controls, verification and permitted same-tab navigation in apps/files_sharing/src/views/RequestRules.spec.ts
### Implementation

- [ ] T054 [US5] Serialize active duplicate checks and implement folder-scoped listing, creation and removal with live decider and creator membership checks and events in apps/files_sharing/lib/Service/RequestRules.php per data-model.md `ar_rule.ID`, `ar_rule.folder ID`, `ar_rule.owner UID`, `ar_rule.creator UID`, `ar_rule.kind`, `ar_rule.normalized group ID or domain`, `ar_rule.creation time`, `ar_rule.removal time`
- [ ] T055 [US5] Select nearest current ancestor then oldest match and ID in apps/files_sharing/lib/Service/AutomaticApproval.php. Recheck View, switches, owner, non-self creator authority, both memberships or exact verified domain under reservation and record rule attribution through DecideRequest
- [ ] T056 [US5] Evaluate before manual fan-out in apps/files_sharing/lib/Service/SubmitRequest.php and on proof while pending. Route nonmatches, unverified, higher and federated cases to manual review and send scoped mailbox instructions through apps/files_sharing/lib/Service/RequestDelivery.php
- [ ] T057 [US5] Expose folder rule endpoints, inert verification shell and exact mailbox proof POST in apps/files_sharing/lib/Controller/RequestRulesController.php. Return same-tab destination only for verified policy-permitted email success
- [ ] T058 [US5] Integrate Requests → Rules in apps/files_sharing/src/views/Requests.vue and apps/files_sharing/src/views/RequestRules.vue and handle explicit proof and same-tab success in apps/files_sharing/src/public/verify.ts and apps/files_sharing/src/views/RequestCard.vue

## Phase 9: Polish and cross-cutting concerns

Release only validated channels. Split review by story and keep human verification before submission.

- [ ] T059 [P] Regenerate apps/files_sharing/openapi.json from apps/files_sharing/lib/ResponseDefinitions.php and compare all endpoints and errors with specs/001-access-requests/contracts/access-requests.md
- [ ] T060 [P] Check translated feedback, keyboard and phone layouts, public shares and embedded consumers of apps/files_sharing/src/views/SharingTab.vue and apps/files_sharing/src/views/Requests.vue
- [ ] T061 Run build/autoloaderchecker.sh, build assets and execute Vitest, SQLite and PostgreSQL suites including Files, login, settings, audit and interrupted delivery recovery per specs/001-access-requests/quickstart.md
- [ ] T062 Run live cases 1–7 and record human repeat steps, provider limitations and SC-001–005 beta and first-month measurement schedule in specs/001-access-requests/quickstart.md

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US6 → US3 and US4 → US5 → Polish.

US6 can validate future channels with fixtures. US3 and US4 extend US2. Serialize their edits to SubmitRequest.php, DecideRequest.php and RequestCard.vue. US5 needs US4 provider support and US6 controls but can proceed independently of US3 once shared edits land. Repeat US6 with actual automatic approvals after US5.

## Parallel examples by story

| Story | Independent work after prerequisites |
|---|---|
| US1 | T011 controller and T012 UI tests, then T013 targets and T014 recipients |
| US2 | T020 contracts, T021 concurrency and T022 picker tests |
| US6 | T030 settings and T031 reporting tests |
| US3 | T038 provider and T039 sidebar tests |
| US4 | T043 API, T044 partner and T045 login tests |
| US5 | T052 rule API and T053 browser tests |

## Implementation strategy

Start with T001–T019 for a local submission and withdrawal MVP. Establish failing tests before each story’s implementation and repeat them with its independent scenario before advancing. Add manual decisions and administration before upgrades and external identities. Enable each provider only after proving correlated recovery. Add rules last and reconcile outcomes with actual shares and audit before rollout.

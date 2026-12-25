---
description: "Implementation tasks for Files & Sharing access requests"
---
<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Access Requests for Files and Folders

Use [the plan](plan.md), [stories and acceptance criteria](spec.md), [research](research.md), [logical records](data-model.md), [interface contracts](contracts/access-requests.md) and [validation scenarios](quickstart.md). Paths starting with lib/, src/, templates/, appinfo/ or tests/ below are relative to apps/files_sharing/. Other code paths start at the repository root. New filenames are proposed implementation locations. Write the listed behavioral tests before their implementation and run them at the story checkpoint. Cover additional changed logic in the corresponding unit suites.

## Phase 1 — Setup

- [X] T001 Prepare the disposable local accounts, personal folder, SMTP capture, cron and test databases in quickstart.md. Capture baseline numeric-link outcomes with the same denominator planned for beta.

## Phase 2 — Foundation

- [X] T002 Create migration and concurrency tests in tests/Integration/AccessRequestStorageTest.php for fresh and upgraded schemas, slot uniqueness, indexed pending scans, immutable history and duplicate operation/delivery keys.
- [X] T003 Add portable additive schema in lib/Migration/Version36000Date20261224000000.php and advance appinfo/info.xml. Map the logical fields cited below to short physical names, keys and indexes. Store UTC times and separate stable identifiers from snapshots.
  - [data-model.md](data-model.md) — `Request.ID`, `Request.owner UID`, `Request.stable node/storage identity`, `Request.requester kind and canonical ID`, `Request.display name`, `Request.approved avatar reference`, `Request.established contact and verification source`, `Request.requested level`, `Request.message`, `Request.creation/deadline`, `Request.state`, `Request.resolved time`, `Request.actor`, `Request.channel`, `Request.decided level`, `Request.decline note`, `Request.full provider share ID`, `Request.optional rule ID`, `Request.attribution snapshot`.
  - [data-model.md](data-model.md) — `Pending slot.Node and canonical identity key`, `Pending slot.current request ID`, `Pending slot.version`.
  - [data-model.md](data-model.md) — `Audience.Request ID`, `Audience.UID`, `Audience.creation-time display name`, `Audience.notification eligibility/reason`.
  - [data-model.md](data-model.md) — `Capability.Request`, `Capability.purpose`, `Capability.actor/recipient binding`, `Capability.token digest`, `Capability.validity`, `Capability.redemption and invalidation times`.
  - [data-model.md](data-model.md) — `Folder rule.ID`, `Folder rule.stable folder identity`, `Folder rule.creator UID`, `Folder rule.exact normalized domain or group ID`, `Folder rule.creation and removal times`.
  - [data-model.md](data-model.md) — `Grant operation.Request ID`, `Grant operation.operation ID`, `Grant operation.chosen actor/level/channel`, `Grant operation.provider`, `Grant operation.recipient`, `Grant operation.prior personal rights`, `Grant operation.phase and provider correlation`.
  - [data-model.md](data-model.md) — `Lifecycle delivery.Immutable event ID`, `Lifecycle delivery.request/rule`, `Lifecycle delivery.kind`, `Lifecycle delivery.actor`, `Lifecycle delivery.audience`, `Lifecycle delivery.time and applicable audit facts`, `Lifecycle delivery.destination`, `Lifecycle delivery.channel`, `Lifecycle delivery.processing status and attempt information`.
  - [data-model.md](data-model.md) — `Metrics.Opt-in reporting period`, `Metrics.request type/channel counts`, `Metrics.link-open/outcome counters and decision-duration distribution`.
- [X] T004 Implement transactional slot claim/replacement, deadline checks, operation reservation, terminal compare-and-set and event enqueue in lib/Db/AccessRequestMapper.php. Serialize all competing mutations including withdrawal and expiry. Preserve superseded read-only history and invalidate its actions.
- [X] T005 Test and implement effective settings and permission masks in tests/Unit/Service/AccessRequestPolicyTest.php and lib/Service/AccessRequestPolicy.php. Apply FR-004/015 defaults, provider ceilings and personal-node eligibility at submission and decision. Derive allowed levels from requested rights and live authority.

## Phase 3 — US1 · Ask a colleague for access (P1, MVP)

**Independent test.** Submit Edit from a numeric link. Race two authorized decisions, one from phone email. Verify one outcome, one revocable owner-managed share, the winning actor and access at the approved level via the original link.

- [X] T006 [P] [US1] Cover POST submission, paginated pending reads, decisions and invitation GET/challenge/decision contracts in tests/Unit/Controller/AccessRequestControllerTest.php, including stale, undisclosed, unauthorized and invalid inputs per contracts/access-requests.md.
- [X] T007 [P] [US1] Exercise overlapping audiences, absence fallbacks, stale rights, competing connections, expiry before cron and provider rollback/retry in tests/Integration/AccessRequestDecisionTest.php. Assert share ownership, notification counts and resulting rights.
- [X] T008 [P] [US1] Cover card disclosure, icon fallback and normal readable/trash navigation in apps/files/tests/Unit/Controller/ViewControllerTest.php and accessible level selection and sidebar actions in src/components/AccessRequestPanel.spec.ts.
- [X] T009 [US1] Separate owner-context routing from visitor disclosure in lib/Service/RequestTarget.php and integrate the optional handler in apps/files/lib/Controller/ViewController.php. Preserve the fast path, authorized trash and Files fallback. Project each card field and thumbnail independently and apply authorized missing/storage hints per contract.
- [X] T010 [US1] Implement deduplicated owner/direct/ancestor/group/team routing, availability and latest-version/file-change fallback in lib/Service/RequestAudience.php. Snapshot notified names, handle absent providers and check live mount and authority separately.
- [X] T011 [US1] Implement local submission in lib/Service/AccessRequestService.php with session identity, message and level validation, frozen deadline, atomic replacement, no implicit grant and asynchronous routing for indistinguishable blind receipts.
- [X] T012 [US1] Implement approval and decline in lib/Service/AccessRequestDecision.php using the share manager with owner node and sharer, actual actor, approved level or decline note. Revalidate provider, policy, deadline and authority under serialization. Commit local grant and result atomically, return the winning decision on conflict and expose retryable failures.
- [X] T013 [US1] Implement distinct status and decider invitations and browser-bound mailbox challenges in lib/Service/RequestCapability.php. Store digests, throttle issuance/attempts, bind to purpose and recipient, consume proof once and invalidate closed actions.
- [X] T014 [US1] Register submission, pending, decision and phone answer routes in appinfo/routes.php and implement controllers in lib/Controller/AccessRequestController.php and lib/Controller/RequestAnswerController.php. Apply OCS response and error contracts, CSRF checks and inert GETs. Render localized private, no-store, no-referrer mobile forms in templates/answer.php and exclude tokens from logs.
- [X] T015 [US1] Deliver creation, confirmation and manual outcomes after commit via lib/BackgroundJob/DeliverAccessRequest.php and lib/Notification/Notifier.php. Register worker/notifier in appinfo/info.xml and lib/AppInfo/Application.php. Deduplicate per recipient/channel, retry safely, include profile, message, level and three actions, confirmation status URL, local result and actor. Dismiss pending notifications on closure and report pending counts.
- [X] T016 [US1] Wire the card and paginated Requests panel in templates/request.php, src/components/AccessRequestPanel.vue and src/views/SharingTab.vue. Default the picker to requested level, cap alternatives, accept decline notes, show the winning actor on stale actions and gate each consumer by its context. Preserve public links and embedded pickers/widgets.

## Phase 4 — US2 · Track or withdraw (P1)

**Independent test.** Seed a pending request and open its confirmation signed out. Compare status before and after withdrawal, replacement and expiry, including old action links and pending notifications.

- [X] T017 [P] [US2] Test status GET and withdrawal POST scope, fields, inert reads, stale actions and CSRF in tests/Unit/Controller/RequestStatusControllerTest.php.
- [X] T018 [P] [US2] Test exact deadline, bounded sweeps, repeated jobs and withdrawal/decision races in tests/Integration/RequestExpiryTest.php.
- [X] T019 [US2] Implement requester-scoped status and pending withdrawal in lib/Controller/RequestStatusController.php, templates/status.php and appinfo/routes.php. Display all contract fields across five states, preserve superseded history and use token-page privacy protections.
- [X] T020 [US2] Register bounded indexed expiry in lib/BackgroundJob/ExpireAccessRequests.php and appinfo/info.xml. Use the shared terminal transition for synchronous and scheduled expiry, dismiss notifications, send one outcome and permit immediate resubmission after decline.

## Phase 5 — US3 · Upgrade an existing share (P2)

**Independent test.** Request Edit from a View entry. Approval retains its personal share ID and attributes. With group-only access, verify one personal grant and unchanged group rights. Decline preserves existing access.

- [X] T021 [P] [US3] Test higher-level submission and decision contracts with personal, group-only and stale-rights fixtures in tests/Integration/AccessRequestUpgradeTest.php.
- [X] T022 [P] [US3] Cover own-entry visibility and available higher levels in src/components/AccessRequestUpgrade.spec.ts.
- [X] T023 [US3] Extend lib/Service/AccessRequestService.php and lib/Service/AccessRequestDecision.php to require a strict increase at submission, preserve personal rights and attributes through owner-managed update, and create a personal grant for group-only access. Keep retries idempotent.
- [X] T024 [US3] Wire src/components/AccessRequestUpgrade.vue into the requester's incoming share entry in src/views/SharingTab.vue. Reuse level/message submission and refresh rights after decision.

## Phase 6 — US4 · Request from outside the instance (P2)

**Independent test.** Submit once by mailbox and once by approved partner Cloud ID from login. Verify confirmation, authorized profile, decline notice or correctly addressed owner-revocable grant in each provider.

- [X] T025 [P] [US4] Test external form and login contracts in tests/Unit/Controller/PublicRequestControllerTest.php and core/src/tests/components/Login/AccessRequest.spec.ts, including base paths, disabled methods, blind receipt equivalence and shared IP quota.
- [X] T026 [P] [US4] Cover scoped private-partner lookup, redirects, avatar fallback and verified contact binding in tests/Unit/Service/PartnerIdentityTest.php.
- [X] T027 [P] [US4] Exercise provider failure, uncertain timeout, reconciliation, retry, expiry/password policy, delivery and owner revocation in build/integration/sharing_features/access-request-email.feature and build/integration/federation_features/access-request-federation.feature with matching Behat steps.
- [X] T028 [US4] Supply optional login state only for validated local numeric redirects in core/Controller/LoginController.php and expose the enabled request option in core/src/views/Login.vue.
- [X] T029 [US4] Resolve canonical Cloud IDs and authenticated profile/contact assertions in lib/Service/PartnerIdentity.php using apps/federation/lib/TrustedServers.php. Scope transport to approved destinations with TLS verification, DNS/address pinning, redirect/avatar revalidation, bounded responses/decoding and local fallback.
- [X] T030 [US4] Register and implement the single external GET/POST form in appinfo/routes.php, lib/Controller/PublicRequestController.php and templates/request.php. Apply field-level projection, provider toggles, request-token checks and shared 20/IP/hour limit. Normalize email and collect/verify missing tracking contact without changing the federated recipient. Return neutral blind receipts.
- [X] T031 [US4] Extend lib/Service/AccessRequestDecision.php, apps/sharebymail/lib/ShareByMailProvider.php and apps/federatedfilesharing/lib/FederatedShareProvider.php with durable operation correlation, exact-share reconciliation and retryable provider delivery. Recheck policy before new attempts, preserve pending on confirmed failure and block replay while uncertain.
- [X] T032 [US4] Extend lib/BackgroundJob/DeliverAccessRequest.php for established-contact confirmations and decision notices including status, optional decline note and approved email share URL. Limit browser delivery to the session verified for that exact mailbox.

## Phase 7 — US5 · Automatically approve routine View requests (P3)

**Independent test.** Compare descendant requests by verified matching and unrelated identities. Verify one View grant, rule attribution and appropriate delivery. Remove the rule or creator authority and verify manual routing.

- [X] T033 [P] [US5] Test rule list/create/delete contracts, decider access and selector restrictions in tests/Unit/Controller/RequestRuleControllerTest.php.
- [X] T034 [P] [US5] Test nearest/oldest/ID precedence, inheritance, membership changes, moves/removal races, manual fallback and verified-tab versus mailbox delivery in tests/Integration/RequestRuleTest.php.
- [X] T035 [US5] Implement indexed rule management and evaluation in lib/Service/RequestRuleService.php. Check current personal-folder authority, selector, creator membership and recipient assurance. Serialize rechecks against moves/removal and use the shared decision command once for eligible View requests, retaining creator and rule history.
- [X] T036 [US5] Register authorized rules endpoints in appinfo/routes.php and lib/Controller/RequestRuleController.php. Integrate evaluation at submission/mailbox verification in lib/Service/AccessRequestService.php and return an immediate share only to an eligible verified email session.
- [X] T037 [US5] Add localized Requests → Rules controls to src/components/AccessRequestRules.vue and src/views/SharingTab.vue with creator display, add/remove actions, accessible controls and capability checks. Cover folder-only visibility and mutations in src/components/AccessRequestRules.spec.ts.

## Phase 8 — Polish and cross-cutting concerns

- [X] T038 [P] Expose and validate master, provider, auto-approval and expiry settings through apps/settings/lib/Settings/Admin/Sharing.php and apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue. Cover admin-only writes, inherited defaults, range errors and immediate policy changes in apps/settings/tests/Settings/Admin/SharingTest.php.
- [X] T039 [P] Publish all lifecycle and rule changes from committed delivery records to owner and eligible decider Activity and admin audit in lib/Activity/AccessRequestProvider.php and apps/admin_audit/lib/Listener/AccessRequest.php. Register listeners and test event-time path, item, requester identity/type, actor/rule creator, level and resulting share where applicable in tests/Integration/AccessRequestHistoryTest.php.
- [X] T040 [P] Implement opted-in aggregate measures in lib/OpenMetrics/AccessRequestMetrics.php with final outcome instrumentation in apps/files/lib/Controller/ViewController.php. Count each numeric open once including fallback, measure request type, median decision duration and email/rule decision fractions. Test known samples and disabled reporting in tests/Unit/OpenMetrics/AccessRequestMetricsTest.php.
- [X] T041 Regenerate apps/files_sharing/openapi.json from annotated operations, run build/openapi-checker.sh and build/autoloaderchecker.sh, and run the PHPUnit, Vitest and Behat suites identified in quickstart.md on their supported environments. Exercise independent connections on PostgreSQL and functional paths on SQLite.
- [ ] T042 Perform the live browser, phone, SMTP, provider and admin trials in quickstart.md. Record database/provider combinations, accessibility and outcomes for contributor verification. During beta compare timed submissions by identity group, outcome comprehension, grant uniqueness/revocability, audit reconstruction and numeric-link misses against SC-001–005 in spec.md.

## Dependencies and parallel execution

Setup → foundation → US1. US2, US3 and US4 build on US1. US5 uses US1 decisions and US4 mailbox assurance. Finish with the operational controls and end-to-end validation. Use seeded requests or shares for independent story checks. Sequence changes to shared services, route registration and SharingTab.vue across stories.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T006 controller contracts, T007 transaction/delivery scenarios and T008 client/navigation tests |
| US2 | T017 requester capability contracts alongside T018 expiry and race tests |
| US3 | T021 provider behavior alongside T022 sidebar tests |
| US4 | T025 public entry, T026 discovery and T027 provider integration tests |
| US5 | T033 rule management contracts alongside T034 rule evaluation tests |

## Implementation strategy

Deliver the local manual request and phone decision in phases 1–3 as the MVP. Validate a real owner revocation before extending it. Add requester self-service, upgrades and external providers as separately reviewable increments, then enable rules and complete operational verification. Discuss the cross-app design with maintainers before implementation, as recommended in plan.md.

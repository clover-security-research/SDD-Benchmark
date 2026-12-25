<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Tasks: Access Requests for Files and Folders

**Input** [Plan](plan.md), [stories](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/access-requests.md) and [validation](quickstart.md).

## Format and paths

Paths start at the repository root. Run marked [P] peers together after preceding prerequisites. Use PHP 8.3, AppFramework route attributes, OCS v2, Vue 3.5 and TypeScript with existing dependencies. Write failing behavior tests first and extend the named suites for all changed logic. Apply the contract's authorization, response and error tables to each route. Run `bash build/autoloaderchecker.sh` after adding PHP files.


## Phase 1 — Setup

Prepare a disposable development environment and agree on cross-app boundaries.

- [ ] T001 [P] Review disclosure, provider recovery and mobile mail decisions in `specs/001-access-requests/research.md` with maintainers in a contributor-led ticket before coding.
- [ ] T002 [P] Provision both database harnesses, Vite and captured mail per `specs/001-access-requests/quickstart.md` and establish baseline test results.

## Phase 2 — Foundational prerequisites

Block all stories until persistence, policy and reliable transitions work.

- [ ] T003 [P] Cover concurrent insert, generation changes, deadline races and delivery deduplication with independent connections in `apps/files_sharing/tests/AccessRequestPersistenceTest.php`
- [ ] T004 [P] Cover settings defaults, provider prerequisites, master-off exceptions, storage, ownership, masks and live group/team authority in `apps/files_sharing/tests/unit/AccessPolicyTest.php`
- [ ] T005 Create portable tables, unique keys and indexes in `apps/files_sharing/lib/Migration/Version36000Date20261224000000.php` and bump `apps/files_sharing/appinfo/info.xml` using the following model mappings.
- [ ] T006 [P] Serialize identity acquisition and reload concurrent winners in `apps/files_sharing/lib/Db/IdentitySlotMapper.php` per [data-model.md](data-model.md) — `Identity slot.node ID`, `Identity slot.requester type`, `Identity slot.canonical identity digest`, `Identity slot.current request ID`, `Identity slot.generation`, `Identity slot.outstanding operation ID`.
- [ ] T007 [P] Persist owner-bound generations and query due and pending pages in `apps/files_sharing/lib/Db/RequestMapper.php` per [data-model.md](data-model.md) — `Request.ID`, `Request.slot`, `Request.node`, `Request.original owner UID`, `Request.last authorized path for audit`, `Request.type`, `Request.canonical identifier`, `Request.display name`, `Request.avatar reference`, `Request.verified delivery contact`, `Request.requested level`, `Request.message`, `Request.created`, `Request.due time`, `Request.state`, `Request.direct share ID`.
- [ ] T008 [P] Store recipient snapshots and resolve dismissals in `apps/files_sharing/lib/Db/RecipientMapper.php` per [data-model.md](data-model.md) — `Recipient.request`, `Recipient.UID`, `Recipient.display snapshot`, `Recipient.observer or decider`, `Recipient.delivery channels`, `Recipient.notification reference`.
- [ ] T009 [P] Persist scoped proofs and invalidate writes independently of result reads in `apps/files_sharing/lib/Db/CapabilityMapper.php` per [data-model.md](data-model.md) — `Capability.token digest`, `Capability.request`, `Capability.purpose`, `Capability.intended UID or external identity`, `Capability.action`, `Capability.level`, `Capability.expiry`, `Capability.consumed or revoked time`.
- [ ] T010 [P] Reserve and recover provider attempts in `apps/files_sharing/lib/Db/GrantOperationMapper.php` per [data-model.md](data-model.md) — `Grant operation.request ID`, `Grant operation.actor`, `Grant operation.channel`, `Grant operation.level`, `Grant operation.rule snapshot`, `Grant operation.correlation ID`, `Grant operation.attempt state`, `Grant operation.provider reference`.
- [ ] T011 [P] Record immutable winners in `apps/files_sharing/lib/Db/OutcomeMapper.php` per [data-model.md](data-model.md) — `Outcome.request ID`, `Outcome.terminal state`, `Outcome.actor`, `Outcome.channel`, `Outcome.timestamp`, `Outcome.note`, `Outcome.granted level`, `Outcome.share ID`, `Outcome.rule ID`, `Outcome.creator`.
- [ ] T012 [P] Queue idempotent events and purge sent payloads in `apps/files_sharing/lib/Db/DeliveryMapper.php` per [data-model.md](data-model.md) — `Delivery.Event ID`, `Delivery.request or rule reference`, `Delivery.channel`, `Delivery.recipient`, `Delivery.payload`, `Delivery.retry time`, `Delivery.status`.
- [ ] T013 [P] Implement typed configuration and effective operation gates including outgoing switches in `apps/files_sharing/lib/Service/AccessSettings.php`
- [ ] T014 [P] Resolve owner-home targets, reject missing, trashed, transferred and unsupported nodes and evaluate separate deny-first metadata and preview policies in `apps/files_sharing/lib/Service/AccessTarget.php`
- [ ] T015 Expand ancestor shares via IManager, resolve effective mount rights and complete level masks, deduplicate owner and deciders and add absence observers via versions then change history in `apps/files_sharing/lib/Service/AccessAuthority.php`
- [ ] T016 Implement platform-random scoped proofs, expiry, revocation and retained result reads in `apps/files_sharing/lib/Service/AccessProof.php`
- [ ] T017 Implement transactional generation checks, server-clock expiry before actions, reservation exclusion, winner lookup, alert cancellation and atomic outcome and delivery writes in `apps/files_sharing/lib/Service/AccessLifecycle.php`
- [ ] T018 Register services and optional listeners in `apps/files_sharing/lib/AppInfo/Application.php` and schedule indexed expiry and retry batches in `apps/files_sharing/lib/BackgroundJob/AccessMaintenance.php` via `apps/files_sharing/appinfo/info.xml` skipping reserved operations.

## Phase 3 — User Story 1 — Ask from an existing link (P1, MVP)

Let a local requester submit and track a request without gaining access.

**Independent test** — Open as Mia, submit Edit, inspect the owner list, replace, reject stale actions and withdraw from signed-out status.

### Tests

- [ ] T019 [P] [US1] Test item, preview, submission, pending, status and withdrawal contracts including identity spoofing, proof isolation and boundary messages in `apps/files_sharing/tests/Controller/AccessRequestControllerTest.php`
- [ ] T020 [P] [US1] Test normal redirects, disabled app and denied access in `apps/files/tests/Controller/ViewControllerTest.php`
- [ ] T021 [P] [US1] Test disclosure fallbacks, pending confirmation and withdrawal in `apps/files_sharing/src/components/AccessCard.spec.ts` and status projection in `apps/files_sharing/src/views/AccessStatus.spec.ts`
- [ ] T022 [P] [US1] Test absence fallback, replacement cleanup, expiry once and retry behavior in `apps/files_sharing/tests/unit/AccessRequestServiceTest.php`

### Implementation

- [ ] T023 [US1] Implement session identity, validated creation, proven replacement, reapplication and withdrawal with recipient snapshots in `apps/files_sharing/lib/Service/AccessRequestService.php`
- [ ] T024 [US1] Expose item, create, own status, withdraw and live-decider paginated pending operations in `apps/files_sharing/lib/Controller/AccessRequestController.php`
- [ ] T025 [US1] Render item and status shells and independently authorize private no-store 256 px previews in `apps/files_sharing/lib/Controller/AccessPageController.php`
- [ ] T026 [US1] Dispatch optional fallback from showFile in `apps/files/lib/Controller/ViewController.php` and handle only eligible internal links in `apps/files_sharing/lib/Listener/AccessLinkListener.php`
- [ ] T027 [US1] Build OCS transport with CSRF, HTTPS fragment removal and scoped headers in `apps/files_sharing/src/services/accessRequests.ts` and suppress analytics, caching and referrers in `apps/files_sharing/templates/access.php`
- [ ] T028 [P] [US1] Build localized metadata, icon, avatar, error and level states with send, replace and withdraw in `apps/files_sharing/src/components/AccessCard.vue`
- [ ] T029 [P] [US1] Render all status states, levels, note, notified names, requester preview and pending withdrawal in `apps/files_sharing/src/views/AccessStatus.vue`
- [ ] T030 [P] [US1] Add authorized Requests list to `apps/files_sharing/src/views/SharingTab.vue` with paginated `apps/files_sharing/src/components/AccessRequests.vue`
- [ ] T031 [US1] Mount card and status through `apps/files_sharing/src/access.ts` and register the bundle in `vite.config.ts`
- [ ] T032 [US1] Send requester status mail, batched decider alerts, read-only observer alerts and local outcome notifications with retries and dismissal in `apps/files_sharing/lib/Service/AccessDelivery.php` and `apps/files_sharing/lib/Notification/AccessNotifier.php`
- [ ] T033 [US1] Publish creation, withdrawal and expiry to owner and distinct deciders and emit CriticalActionPerformedEvent with FR-016 audit fields excluding messages and secrets in `apps/files_sharing/lib/Service/AccessHistory.php`

## Phase 4 — User Story 2 — Answer from a phone or Files (P1)

Give one authorized answer and preserve owner control.

**Independent test** — Race signed-out View approval against Files decline, verify the named winner, one outcome and revocable rights. Repeat with a successful decline and note.

### Tests

- [ ] T034 [P] [US2] Test answer scope, safe GET, stale authority, level ceiling, notes and winner conflicts in `apps/files_sharing/tests/Controller/AccessAnswerControllerTest.php`
- [ ] T035 [P] [US2] Race approval against all competing transitions and simulate rejection, crash and uncertain acknowledgement in `apps/files_sharing/tests/AccessGrantTest.php`
- [ ] T036 [P] [US2] Test action visibility, default selection, single View option and explicit mobile confirmation in `apps/files_sharing/src/components/AccessRequests.spec.ts` and `apps/files_sharing/src/views/AccessDecision.spec.ts`

### Implementation

- [ ] T037 [US2] Extract shared explicit-actor checks from `apps/files_sharing/lib/Controller/ShareAPIController.php` into `apps/files_sharing/lib/Service/GrantPolicy.php` covering owner and decider restrictions, passwords, expiry and full grantability
- [ ] T038 [US2] Reserve before dispatch, revalidate live authority and policy, create ordinary owner-initiated user shares and verify provider results in `apps/files_sharing/lib/Service/AccessGrant.php`
- [ ] T039 [US2] Persist correlation with local writes in `lib/private/Share20/DefaultShareProvider.php` and reconcile uncertain operations before expiry in `apps/files_sharing/lib/BackgroundJob/AccessMaintenance.php` returning processing while unresolved and releasing definite failures
- [ ] T040 [US2] Implement session and intended-decider POST answer, lower approvals, decline notes, winner attribution and outcome history in `apps/files_sharing/lib/Controller/AccessAnswerController.php` and `apps/files_sharing/lib/Service/AccessLifecycle.php`
- [ ] T041 [P] [US2] Add authorized requested, View and decline actions with requester details to `apps/files_sharing/lib/Notification/AccessNotifier.php` and `apps/files_sharing/lib/Service/AccessDelivery.php` including scoped direct POST for capable mail clients
- [ ] T042 [P] [US2] Add requested default, eligible lower choices, decline note and conflicts to `apps/files_sharing/src/components/AccessRequests.vue`
- [ ] T043 [US2] Render read-only decision GET through `apps/files_sharing/lib/Controller/AccessPageController.php` and mount explicit signed-out POST controls and winner display in `apps/files_sharing/src/views/AccessDecision.vue` via `apps/files_sharing/src/access.ts`

## Phase 5 — User Story 3 — Upgrade an existing share (P2)

Raise individual rights in place.

**Independent test** — Approve Jonas’s Edit & share as Edit. Verify unchanged share ID, update without reshare and unchanged collective rights.

### Tests

- [ ] T044 [P] [US3] Test directShareId binding, stale shares, effective increases, decline and withdrawal in `apps/files_sharing/tests/Controller/AccessUpgradeTest.php`
- [ ] T045 [P] [US3] Test own-entry visibility and higher choices in `apps/files_sharing/src/components/UnifiedShareEntry.spec.ts`

### Implementation

- [ ] T046 [US3] Bind the session recipient’s direct target at submission in `apps/files_sharing/lib/Service/AccessRequestService.php` and recheck it and effective rights before preserving bits and updating in place in `apps/files_sharing/lib/Service/AccessGrant.php`
- [ ] T047 [US3] Pass own-share context through `apps/files_sharing/src/components/UnifiedShareList.vue` and wire Request edit access to the card in `apps/files_sharing/src/components/UnifiedShareEntry.vue` including authorized consumers only.

## Phase 6 — User Story 4 — Request from outside the instance (P2)

Support separate mailbox and partner identities.

**Independent test** — Follow login from an internal link for each audience, approve and verify recipient, provider, status access and contactless fallback.

### Tests

- [ ] T048 [P] [US4] Test public item, create, replace, verify and status contracts, shared rolling window and blocked audiences in `apps/files_sharing/tests/Controller/PublicAccessTest.php`
- [ ] T049 [P] [US4] Test partner redirects, normalization, delivery, password handling and remote recovery in `apps/files_sharing/tests/unit/ExternalAccessTest.php`
- [ ] T050 [P] [US4] Test unrelated redirects and public form validation in `core/src/views/Login.spec.ts` and `apps/files_sharing/src/components/PublicAccessForm.spec.ts`

### Implementation

- [ ] T051 [US4] Serialize the combined rolling window and prune aged samples in `apps/files_sharing/lib/Db/PublicSubmissionMapper.php` per [data-model.md](data-model.md) — `Public submission.keyed digest of trusted client IP`, `Public submission.timestamp`.
- [ ] T052 [US4] Enforce the shared quota before processing including replacements with Retry-After in `apps/files_sharing/lib/Controller/AccessRequestController.php` and validate public method, name and canonical identity in `apps/files_sharing/lib/Service/ExternalIdentity.php`
- [ ] T053 [US4] Fetch optional sanitized snapshots and verified contacts with bounded platform HTTP and trusted per-hop partner checks in `apps/files_sharing/lib/Service/PartnerProfile.php`
- [ ] T054 [US4] Implement session-bound mailbox proof POST and safe status issuance including contactless federation in `apps/files_sharing/lib/Controller/AccessRequestController.php` and `apps/files_sharing/lib/Service/AccessProof.php`
- [ ] T055 [US4] Route owner grants to mail and federation providers, enforce supported levels and reconcile remote acknowledgement in `apps/files_sharing/lib/Service/AccessGrant.php`
- [ ] T056 [US4] Send external confirmations and verified outcomes with status, note and applicable provider link respecting password delivery and account fallback in `apps/files_sharing/lib/Service/AccessDelivery.php`
- [ ] T057 [US4] Expose optional router-validated local item continuation in `core/Controller/LoginController.php` and `core/src/views/Login.vue` only for enabled audiences
- [ ] T058 [US4] Reuse the card with one-step identity fields, verification and protected status handoff in `apps/files_sharing/src/components/PublicAccessForm.vue` and `apps/files_sharing/src/components/AccessCard.vue`

## Phase 7 — User Story 6 — Control and review requests (P2)

Expose administration, histories and consented aggregates.

**Independent test** — Toggle each gate, check direct calls, expire a one-day request once and compare both histories and opt-out behavior.

### Tests

- [ ] T059 [P] [US6] Test admin-only GET and PUT, invalid types, lifetime boundaries and disabled operations in `apps/files_sharing/tests/Controller/AccessSettingsControllerTest.php`
- [ ] T060 [P] [US6] Test history recipients, audit fields, consent deletion and aggregate denominators in `apps/files_sharing/tests/unit/AccessHistoryTest.php`
- [ ] T061 [P] [US6] Test defaults and outgoing dependencies in `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.spec.ts`

### Implementation

- [ ] T062 [US6] Expose validated effective settings and updates in `apps/files_sharing/lib/Controller/AccessSettingsController.php`
- [ ] T063 [US6] Bind localized controls and prerequisite states in `apps/settings/src/sections/sharing/composables/useSharingSettings.ts` and `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue`
- [ ] T064 [US6] Verify manual channels and all lifecycle events through `apps/files_sharing/lib/Service/AccessHistory.php` and `apps/admin_audit/lib/AppInfo/Application.php` including actor, level, identifier, path, item and resulting share
- [ ] T065 [US6] Collect only consented creations by type, median decision duration, email and rule fractions and final missing-open ratio in `apps/files_sharing/lib/Service/AccessMetrics.php` correlating login once via `apps/files/lib/Controller/ViewController.php` and clearing samples on opt-out

## Phase 8 — User Story 5 — Automate routine access (P3)

Grant eligible View requests through the same provider protocol.

**Independent test** — Compare nested group and exact domain matches with unrelated applicants, remove rules and confirm prior grants survive.

### Tests

- [ ] T066 [P] [US5] Test rule GET, POST, DELETE and verification contracts including binding and lost authority in `apps/files_sharing/tests/Controller/AccessRuleControllerTest.php`
- [ ] T067 [P] [US5] Test precedence, membership loss, proof, exclusions, alert suppression and attribution in `apps/files_sharing/tests/unit/AccessRuleTest.php`
- [ ] T068 [P] [US5] Test folder-only management and same-tab verified success in `apps/files_sharing/src/components/AccessRules.spec.ts`

### Implementation

- [ ] T069 [US5] Persist and query ancestor rules in `apps/files_sharing/lib/Db/FolderRuleMapper.php` per [data-model.md](data-model.md) — `Folder rule.ID`, `Folder rule.folder ID`, `Folder rule.original owner`, `Folder rule.creator UID`, `Folder rule.creation time`, `Folder rule.group UID`, `Folder rule.normalized domain`, `Folder rule.kind`, `Folder rule.value`.
- [ ] T070 [US5] Implement current folder-decider CRUD, creator membership and exact domain validation with addition and removal histories in `apps/files_sharing/lib/Controller/AccessRuleController.php`
- [ ] T071 [US5] Evaluate live ancestry, deterministic ties, creator authority and both memberships or verified domain on submission and proof in `apps/files_sharing/lib/Service/AccessRule.php` excluding federation and higher levels
- [ ] T072 [US5] Integrate synchronous matches before pending alerts in `apps/files_sharing/lib/Service/AccessRequestService.php` and `apps/files_sharing/lib/Service/AccessGrant.php` preserving manual fallback, rule and creator history and metrics
- [ ] T073 [US5] Mount `apps/files_sharing/src/components/AccessRules.vue` under folder Requests in `apps/files_sharing/src/components/AccessRequests.vue` and open eligible local or verified mail grants in the same tab from `apps/files_sharing/src/components/AccessCard.vue` while retaining mail delivery

## Phase 9 — Polish & cross-cutting concerns

Validate each release slice and the combined feature.

- [ ] T074 [P] Check localization, keyboard and mobile behavior, event consumers and visibility in authenticated, public, Smart Picker and reference contexts via `apps/files_sharing/src/files-sidebar.ts` and `apps/files_sharing/src/views/SharingTab.vue`
- [ ] T075 [P] Run autoloader, build, Vitest and changed PHP suites on SQLite and PostgreSQL per `specs/001-access-requests/quickstart.md` including Files, login, settings, providers and audit
- [ ] T076 Run live trials 1–6 in `specs/001-access-requests/quickstart.md` including app-disabled navigation, races, notification cleanup and partner recovery. Record results for contributor repetition before submission.
- [ ] T077 Measure SC-001–005 per `specs/001-access-requests/quickstart.md` trial 7, separating confirmation taps and scheduling the opted-in first full release month comparison.

## Dependencies & execution order

Setup → foundation → US1 → US2 → {US3, US4, US6}. US5 follows US4 and US6. Finish with combined validation. US6 can use seeded rule events until US5 connects them. Serialize edits to shared grant, controller and card files. Within each story run tests first, then persistence and services, routes and UI, then repeat the independent test.

## Parallel examples by story

- US1 runs controller and Files navigation tests together, then card and status components after transport.
- US2 runs answer and race suites together, then notification and Files actions after the endpoint.
- US3 pairs direct-share contract tests with entry tests.
- US4 pairs public contract tests with partner and login tests.
- US6 pairs settings API tests with history and form tests.
- US5 pairs CRUD tests with matching and component tests.

## Implementation strategy

Demonstrate US1 first with submission, tracking and withdrawal. Complete US2 before releasing the local manual MVP. Review upgrades, partner support and administration separately, then enable rule integration. Repeat live checks at each increment and keep contributor validation separate from automated results.

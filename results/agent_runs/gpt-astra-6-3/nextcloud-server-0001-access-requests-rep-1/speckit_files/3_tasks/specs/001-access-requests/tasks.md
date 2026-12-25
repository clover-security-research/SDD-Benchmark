<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Access Requests for Files and Folders

Use [specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] marks independent work within a batch. US numbers retain specification IDs. Apply the contract’s error codes, translated messages and response shapes throughout. Cover each logic change with failing behavior tests first, including adjacent Vue specs and affected provider suites. Add SPDX headers and run `build/autoloaderchecker.sh` after adding PHP files.

## Phase 1: Setup

- [ ] T001 Verify the disposable PHP, Vue, database, cron, SMTP and partner environments against specs/001-access-requests/quickstart.md and establish baseline suite results.
- [ ] T002 Create reusable owner, requester, overlapping decider, clock and captured delivery fixtures in apps/files_sharing/tests/Integration/AccessRequestFixture.php.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Cover migration portability, slot conflicts and immutable results in apps/files_sharing/tests/Integration/RequestStoreTest.php using separate connections.
- [ ] T004 [P] Cover disabled settings, expiry bounds, permission masks and capability separation in apps/files_sharing/tests/Service/RequestPolicyTest.php.
- [ ] T005 Create indexed tables and uniqueness constraints in apps/files_sharing/lib/Migration/Version36000Date20261224000000.php for all records below per data-model.md. Verify fresh install and upgrade.
- [ ] T006 [P] Map request snapshots and slot identity in apps/files_sharing/lib/Db/RequestMapper.php per data-model.md `ar_request.opaque reference`, `ar_request.file ID`, `ar_request.owner UID`, `ar_request.path snapshot`, `ar_request.requester kind`, `ar_request.canonical identifier`, `ar_request.display name`, `ar_request.avatar reference`, `ar_request.contact`, `ar_request.proof time`, `ar_request.message`, `ar_request.requested enum`, `ar_request.upgrade provider`, `ar_request.upgrade ID`, `ar_request.created`, `ar_request.expires`, `ar_request.state`, `ar_request.revision`, `ar_slot.file ID`, `ar_slot.kind`, `ar_slot.identity digest`, `ar_slot.current pending request ID`, `ar_slot.revision`.
- [ ] T007 [P] Map terminal outcomes and recipient history in apps/files_sharing/lib/Db/ResultMapper.php per data-model.md `ar_result.request`, `ar_result.terminal state`, `ar_result.actor`, `ar_result.channel`, `ar_result.time`, `ar_result.decline note`, `ar_result.granted level`, `ar_result.provider share ID`, `ar_result.rule`, `ar_result.creator snapshot`, `ar_recipient.request`, `ar_recipient.UID`, `ar_recipient.display snapshot`, `ar_recipient.advisory flag`, `ar_recipient.notification delivery state`, `ar_recipient.mail delivery state`.
- [ ] T008 [P] Implement scoped issuance, deadline checks, consumption and closed feedback in apps/files_sharing/lib/Service/RequestCapability.php per data-model.md `ar_action.token digest`, `ar_action.request`, `ar_action.purpose`, `ar_action.intended subject`, `ar_action.action`, `ar_action.level`, `ar_action.deadline`, `ar_action.consumed time`.
- [ ] T009 [P] Implement typed defaults, outgoing dependencies, opt-in and whole-day validation in apps/files_sharing/lib/Service/RequestSettings.php and live file/folder level mapping in apps/files_sharing/lib/Service/RequestPolicy.php.
- [ ] T010 [P] Implement transactional event enqueue and independent idempotent retries with protected secret disposal and obsolete notice suppression in apps/files_sharing/lib/Service/RequestDelivery.php and apps/files_sharing/lib/BackgroundJob/DeliverRequests.php per data-model.md `ar_delivery.event ID`, `ar_delivery.channel`, `ar_delivery.recipient`, `ar_delivery.event snapshot`, `ar_delivery.attempts`, `ar_delivery.next attempt`, `ar_delivery.completion`.
- [ ] T011 Implement slot insert retry, identity comparison, revision guard, expiry precedence, busy handling and atomic result, cleanup and delivery commits in apps/files_sharing/lib/Service/RequestLifecycle.php.
- [ ] T012 Register jobs and services in apps/files_sharing/lib/AppInfo/Application.php and apps/files_sharing/appinfo/info.xml. Establish typed OCS errors, session protection and CSRF-safe public forms with no-store, no-referrer, secret redaction and no external resources in apps/files_sharing/lib/Controller/RequestController.php and apps/files_sharing/templates/request.php.

## Phase 3: User Story 1 – Ask from an existing link (P1, MVP)

**Goal** Submit a local request without changing access.
**Independent test** Open a private link as Mia, submit Edit, verify pending and denied read, replace then withdraw. Check ordinary opens and disabled fallback.


### Tests
- [ ] T013 [P] [US1] Exercise item GET/POST, preview disclosure, missing and unsupported nodes, Unicode boundaries, replacement races and self withdrawal in apps/files_sharing/tests/Controller/RequestControllerTest.php.
- [ ] T014 [P] [US1] Check accessible and disabled redirects in apps/files/tests/Controller/ViewControllerTest.php and card validation and pending states in apps/files_sharing/src/components/RequestCard.spec.ts.

### Implementation
- [ ] T015 [US1] Resolve live home nodes, owner and mount eligibility in apps/files_sharing/lib/Service/RequestItem.php. Apply identical disclosure checks to card fields and GET preview route in apps/files_sharing/appinfo/routes.php serving the standalone thumbnail with icon fallback.
- [ ] T016 [US1] Implement session item reads, validated submission, revision-bound replacement and self withdrawal in apps/files_sharing/lib/Controller/RequestController.php and apps/files_sharing/appinfo/routes.php through the lifecycle service. Queue creation and confirmation events.
- [ ] T017 [US1] Add optional failed-lookup event dispatch in apps/files/lib/Controller/ViewController.php and register apps/files_sharing/lib/Listener/RequestLinkListener.php in apps/files_sharing/lib/AppInfo/Application.php preserving normal navigation when unavailable.
- [ ] T018 [US1] Mount localized keyboard-accessible apps/files_sharing/src/components/RequestCard.vue via apps/files_sharing/src/request.ts and vite.config.ts with permitted metadata, levels, message errors, receipt, replacement and pending withdrawal.

## Phase 4: User Story 2 – Answer from any channel (P1)

**Goal** Resolve manual requests once across Files, notifications and mail.
**Independent test** Approve View from signed-out mail, retry in Files, verify winner, cleared notifications and one owner-revocable share surviving decider removal. Decline another with a note and check delivery.


### Tests
- [ ] T019 [P] [US2] Cover queue pagination, authority changes, advisory scope, action preview, claim binding and decline errors in apps/files_sharing/tests/Controller/DecisionControllerTest.php.
- [ ] T020 [P] [US2] Race approvals and expiry and simulate clean failure, interrupted persistence and delivery retry in apps/files_sharing/tests/Integration/GrantTest.php.
- [ ] T021 [P] [US2] Check picker limits, defaults and answered feedback in apps/files_sharing/src/components/RequestDecision.spec.ts.

### Implementation
- [ ] T022 [US2] Resolve current owner and direct, inherited, group and team Share holders in batches in apps/files_sharing/lib/Service/RequestRecipients.php. Exclude requester, deduplicate, add absence advisory via versions then activity and reconcile on rights changes and queue reads.
- [ ] T023 [US2] Implement reservation and recovery storage in apps/files_sharing/lib/Db/GrantMapper.php per data-model.md `ar_grant.request`, `ar_grant.operation ID`, `ar_grant.actor`, `ar_grant.channel`, `ar_grant.rule`, `ar_grant.creator snapshot`, `ar_grant.target level`, `ar_grant.prior share version`, `ar_grant.prior mask`, `ar_grant.provider`, `ar_grant.share ID`, `ar_grant.processing stage`, `ar_grant.lease`.
- [ ] T024 [US2] Reuse apps/files_sharing/lib/Controller/ShareAPIController.php and lib/private/Share20/Manager.php policy in apps/files_sharing/lib/Service/RequestGrant.php. Recheck deadline, master, live owner, item, actor limits, requested mask, groups, outgoing, password and expiry before reservation and provider write.
- [ ] T025 [US2] Persist operation correlation atomically with owner-initiated user shares in lib/private/Share20/DefaultShareProvider.php via IManager. Implement clean rollback, due expiry and leased reconciliation without ambiguous replay in apps/files_sharing/lib/BackgroundJob/RecoverGrants.php. Flag unresolved outcomes for review.
- [ ] T026 [US2] Implement paged pending and decision OCS routes plus read-only action GET and bound confirmation POST in apps/files_sharing/lib/Controller/DecisionController.php and apps/files_sharing/appinfo/routes.php. Serialize approval and decline, validate note only for decline and restrict winner feedback to related actions.
- [ ] T027 [US2] Deliver contextual notices once per channel, advisory without actions, requested/View/decline choices, mobile confirmation and supported signed POST, cleanup and local outcomes in apps/files_sharing/lib/Notification/Notifier.php and apps/files_sharing/lib/Service/RequestMail.php.
- [ ] T028 [US2] Register Files Requests in apps/files_sharing/src/files_views/requests.ts and apps/files_sharing/src/files_views/shares.ts. Share apps/files_sharing/src/components/RequestDecision.vue across queue and mail landing with authorized picker, note and stale feedback.

## Phase 5: User Story 3 – Follow or withdraw a request (P1)

**Goal** Let requesters track and close their own requests.
**Independent test** Open confirmation signed out, verify notified names and presentation, withdraw and retry an old decision. Advance another request past expiry before cron and verify timely notice.


### Tests
- [ ] T029 [P] [US3] Cover session and capability status, cross-scope denial, closed states and disabled-master withdrawal in apps/files_sharing/tests/Controller/RequestStatusTest.php.
- [ ] T030 [P] [US3] Race withdrawal, replacement, expiry and grant reservation and check notification timing in apps/files_sharing/tests/Integration/RequestExpiryTest.php.

### Implementation
- [ ] T031 [US3] Implement requester-only status and token withdrawal routes in apps/files_sharing/lib/Controller/StatusController.php and apps/files_sharing/appinfo/routes.php including history, outcome levels and reason. Reject obsolete actions.
- [ ] T032 [US3] Register hourly apps/files_sharing/lib/BackgroundJob/ExpireRequests.php in apps/files_sharing/appinfo/info.xml and send confirmation, status links, expiry within one day and cleanup through apps/files_sharing/lib/Service/RequestMail.php with missing-contact receipt fallback.
- [ ] T033 [US3] Render all states, reference, notified names, requester presentation and pending-only withdrawal in apps/files_sharing/src/components/RequestStatus.vue mounted from apps/files_sharing/src/request.ts.

## Phase 6: User Story 4 – Upgrade an existing share (P2)

**Goal** Raise only the requester’s editable individual share.
**Independent test** Request Edit & share from View, grant Edit and compare ID, count, attributes and unrelated access. Repeat after concurrent edit and expect refusal.


### Tests
- [ ] T034 [P] [US4] Cover item upgrade options, removed targets, ownership changes and mask preservation in apps/files_sharing/tests/Integration/RequestUpgradeTest.php.
- [ ] T035 [P] [US4] Verify higher choices and hidden group, public and embedded actions in apps/files_sharing/src/views/SharingTab.spec.ts.

### Implementation
- [ ] T036 [US4] Resolve eligible provider and share at intake in apps/files_sharing/lib/Service/RequestItem.php and guard version, recipient and prior rights through IManager update in apps/files_sharing/lib/Service/RequestGrant.php and lib/private/Share20/DefaultShareProvider.php. Correlate in place and reject reductions or duplicates.
- [ ] T037 [US4] Wire Request edit access beneath the individual share in apps/files_sharing/src/views/SharingTab.vue and apps/files_sharing/src/files-sidebar.ts using the shared card and refresh all eligible consumers.

## Phase 7: User Story 5 – Ask from outside the instance (P2)

**Goal** Accept email and remote requests from login.
**Independent test** Submit each type from the same numeric redirect, verify protected email and VPN partner shares, then mix items and types until throttled.


### Tests
- [ ] T038 [P] [US5] Test item and proof GET/POST, duplicate privacy, invalid discovery, avatar redirects and rolling concurrent quota in apps/files_sharing/tests/Controller/PublicRequestTest.php.
- [ ] T039 [P] [US5] Exercise provider correlation, password policy and retry isolation in apps/files_sharing/tests/Integration/ExternalGrantTest.php.
- [ ] T040 [P] [US5] Check eligible login links and single-form validation in core/src/views/Login.spec.ts and apps/files_sharing/src/components/PublicRequest.spec.ts.

### Implementation
- [ ] T041 [P] [US5] Serialize trusted IRequest IP intake across items and identities, prune and return Retry-After in apps/files_sharing/lib/Service/RequestLimit.php per data-model.md `ar_limit.keyed IP digest`, `ar_limit.accepted timestamp`.
- [ ] T042 [P] [US5] Implement one-use mailbox and partner proof with revision checks and payload disposal in apps/files_sharing/lib/Service/RequestProof.php per data-model.md `ar_proof.challenge digest`, `ar_proof.identity`, `ar_proof.submitted payload`, `ar_proof.original slot revision`, `ar_proof.proof purpose`.
- [ ] T043 [P] [US5] Normalize identities and discover trusted VPN partners via configured HTTP client in apps/files_sharing/lib/Service/RequestIdentity.php. Bound responses, validate each redirect, cache allowed avatars and separate invalid IDs from optional profile fallback.
- [ ] T044 [US5] Implement public item and proof routes in apps/files_sharing/lib/Controller/PublicRequestController.php and apps/files_sharing/appinfo/routes.php. Gate each channel, allow first manual intake with redacted unverified receipt, require proof for replacement and return generic duplicate acknowledgement.
- [ ] T045 [US5] Integrate ordinary external grants in apps/sharebymail/lib/ShareByMailProvider.php and apps/federatedfilesharing/lib/FederatedShareProvider.php with transactional operation mapping and post-commit invitations. Preserve existing flows and send status and applicable protected links via apps/files_sharing/lib/Service/RequestMail.php using verified destinations or partner contact.
- [ ] T046 [US5] Supply optional same-instance numeric redirect URL in core/Controller/LoginController.php and core/src/views/Login.vue preserving login return. Mount apps/files_sharing/src/components/PublicRequest.vue from apps/files_sharing/src/request.ts with shared card, identity fields, proof, retry guidance and missing-contact status fallback.

## Phase 8: User Story 7 – Control rollout and review decisions (P2)

**Goal** Control availability and trace outcomes.
**Independent test** Toggle each channel separately, trace an approval to its share in Activity and audit and compare known counts with metrics off and on.


### Tests
- [ ] T047 [P] [US7] Verify admin GET/PUT authorization, defaults, invalid days and live outgoing dependencies in apps/files_sharing/tests/Controller/RequestSettingsTest.php.
- [ ] T048 [P] [US7] Check event audiences, audit fields, opt-in, median, empty ratios and redirect counting in apps/files_sharing/tests/Integration/RequestReportingTest.php.

### Implementation
- [ ] T049 [US7] Implement admin settings routes in apps/files_sharing/appinfo/routes.php and apps/files_sharing/lib/Controller/RequestSettingsController.php and expose initial values via apps/settings/lib/Settings/Admin/Sharing.php.
- [ ] T050 [US7] Wire all switches, inheritance, expiry validation and save errors in apps/settings/src/sections/sharing/AccessRequests.vue and its sharing section parent.
- [ ] T051 [US7] Publish committed lifecycle and rule events to owner and deciders in apps/files_sharing/lib/Activity/RequestProvider.php and emit CriticalActionPerformedEvent in apps/files_sharing/lib/Listener/RequestAudit.php with FR-21 identifiers, path, levels, actor, time, attribution and share correlation. Exclude secrets and apply separate history and audit retention.
- [ ] T052 [US7] Gate collection and exposure in apps/files_sharing/lib/OpenMetrics/RequestMetrics.php and correlate numeric opens once through apps/files/lib/Controller/ViewController.php. Compute all FR-22 measures with plan denominators and unavailable empty ratios per data-model.md `ar_metric.monthly counters`, `ar_metric.duration frequencies`.

## Phase 9: User Story 6 – Automate routine View requests (P3)

**Goal** Approve eligible View requests immediately with attributable folder rules.
**Independent test** Match nested local and confirmed email requests, verify attribution and same-tab protected access plus mail. Remove rules and verify manual routing for new requests and unchanged existing shares.


### Tests
- [ ] T053 [P] [US6] Cover folder rule GET/POST/DELETE, membership, normalization and removal authority in apps/files_sharing/tests/Controller/RequestRuleTest.php.
- [ ] T054 [P] [US6] Verify precedence, proof, creator revocation, disabled automation, remote and higher-level exclusions, notification suppression and reporting in apps/files_sharing/tests/Integration/AutomaticGrantTest.php.

### Implementation
- [ ] T055 [US6] Implement indexed rule persistence in apps/files_sharing/lib/Db/RequestRuleMapper.php per data-model.md `ar_rule.folder ID`, `ar_rule.creator UID`, `ar_rule.created time`, `ar_rule.kind`, `ar_rule.group ID`, `ar_rule.normalized exact domain`.
- [ ] T056 [US6] Add current folder decider CRUD in apps/files_sharing/lib/Controller/RequestRuleController.php and apps/files_sharing/appinfo/routes.php checking creator membership on selection and emitting attributed add/remove events without touching grants.
- [ ] T057 [US6] Invoke apps/files_sharing/lib/Service/RequestRules.php before manual routing in apps/files_sharing/lib/Service/RequestLifecycle.php. Match live ancestors nearest then earliest then ID, current local group or proven exact domain. Recheck creator authority and match under grant guard in apps/files_sharing/lib/Service/RequestGrant.php. Credit rule and creator, skip manual delivery on success and route unmatched cases manually.
- [ ] T058 [US6] Add folder Requests → Rules list, creator, group/domain selection and removal in apps/files_sharing/src/components/RequestRules.vue and apps/files_sharing/src/files-sidebar.ts. Revalidate proof before same-tab protected redirect in apps/files_sharing/lib/Controller/PublicRequestController.php and apps/files_sharing/src/components/PublicRequest.vue and queue email copy.

## Phase 10: Polish and cross-cutting concerns

- [ ] T059 Regenerate apps/files_sharing/openapi.json from typed controllers and compare all routes, envelopes, statuses and error codes with specs/001-access-requests/contracts/interfaces.md.
- [ ] T060 Audit localized keyboard and mobile flows, sidebar event handling and unsupported action hiding across authenticated, public, Smart Picker and reference consumers of apps/files_sharing/src/files-sidebar.ts and apps/files_sharing/src/request.ts.
- [ ] T061 Run build/autoloaderchecker.sh, build, Vitest, SQLite and PostgreSQL suites including changed apps and core per specs/001-access-requests/quickstart.md. Verify fresh and upgraded schemas and recovery with independent connections.
- [ ] T062 Execute live scenarios in specs/001-access-requests/quickstart.md with captured mail and cron. Record SC-01 and SC-03–05 trials including mail landing steps, arrange human repetition before submission and measure SC-02 over the first full opted-in month.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → (US4 ∥ US5) → US7 → US6 → Polish.

US2 consumes pending requests. US3 completes delivery and closure across channels. US4 and US5 can branch from the local lifecycle, serializing shared route and provider edits. US7 integrates external switches and reporting before US6 supplies rule events. Verify each independent test before advancing. Keep incomplete entry points disabled.

## Parallel examples

Run each row together after preceding prerequisites. Finish test batches before implementation.

- Foundation — T003 + T004
- Foundation — T006 + T007 + T008 + T009 + T010
- US1 — T013 + T014
- US2 — T019 + T020 + T021
- US3 — T029 + T030
- US4 — T034 + T035
- US5 — T038 + T039 + T040
- US5 — T041 + T042 + T043
- US7 — T047 + T048
- US6 — T053 + T054

## Implementation strategy

Demonstrate US1 first with fixtures. Complete all P1 stories before enabling the local workflow. Review local lifecycle and UI, external delivery, then rules and reporting in focused increments. Discuss provider transaction boundaries with maintainers before implementation.


---
description: "Implementation tasks for access requests in Files sharing"
---

<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Access Requests for Files and Folders

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/access-requests.md) and [acceptance guide](quickstart.md).

Paths start at the repository root. New filenames identify proposed implementation locations. Field citations use the logical record and field labels in the data model. Write the indicated behavior tests first and observe the expected failure before implementing each increment.

## Phase 1 — Setup

- [ ] T001 Prepare the local test checkout, database connections, enabled apps, mail capture, personal-storage fixtures and approved partner instance specified in `specs/001-access-requests/quickstart.md`. Verify baseline numeric link navigation and existing provider sharing.

## Phase 2 — Foundation

- [ ] T002 [P] Cover migration uniqueness, historical retention, independent connections and rollback against real storage in `apps/files_sharing/tests/Integration/AccessRequestStorageTest.php`.
- [ ] T003 [P] Cover independent settings, provider-derived defaults, master/rules defaults, expiry boundaries and invalid writes in `apps/settings/tests/Settings/Admin/SharingTest.php` and `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.spec.ts`.
- [ ] T004 Add the app migration in `apps/files_sharing/lib/Migration/Version36000Date20261224000000.php` and wire the app version in `apps/files_sharing/appinfo/info.xml`. Implement the keys, indexes, relationships and snapshot retention for the following [data-model.md](data-model.md) fields:
  - `Request.Opaque public reference`, `Request.numeric item ID`, `Request.owner at submission`, `Request.verified identity key`, `Request.name/avatar reference`, `Request.delivery snapshot`, `Request.requested level`, `Request.message`, `Request.created/deadline`, `Request.state`, `Request.decided level`, `Request.actor UID`, `Request.channel`, `Request.note`, `Request.decision time`, `Request.rule ID`, `Request.creator snapshot`, `Request.provider-qualified share ID`.
  - `Pending slot.Item`, `Pending slot.identity kind`, `Pending slot.digest of canonical identity`, `Pending slot.current request ID`, `Pending slot.revision`.
  - `Recipient.Request ID`, `Recipient.distinct UID`, `Recipient.display name at send`, `Recipient.notification object`, `Recipient.delivery status per channel`.
  - `Credential.Random secret digest`, `Credential.purpose`, `Credential.request generation or verification challenge`, `Credential.recipient`, `Credential.action`, `Credential.deadline`, `Credential.consumption time`.
  - `Rule.Folder ID`, `Rule.creator UID`, `Rule.kind`, `Rule.canonical group ID or exact domain`, `Rule.creation time`.
  - `Delivery/event.Unique event ID`, `Delivery/event.reference`, `Delivery/event.kind`, `Delivery/event.actor/channel`, `Delivery/event.item/path snapshot`, `Delivery/event.identity kind`, `Delivery/event.identifier`, `Delivery/event.levels`, `Delivery/event.share ID`, `Delivery/event.audience`, `Delivery/event.retry state`.
  - `Telemetry.Opt-in interval`, `Telemetry.UTC date`, `Telemetry.requester type`, `Telemetry.decision channel`, `Telemetry.outcome counters`, `Telemetry.anonymous latency samples`.
- [ ] T005 Implement validated settings reads and administrative writes in `apps/files_sharing/lib/Service/AccessRequestSettings.php`, extend initial state in `apps/settings/lib/Settings/Admin/Sharing.php` and connect all five controls in `apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue`. Enforce bounds and provider policy on the server.
- [ ] T006 Implement generation creation, canonical identity comparison, unique-key conflict retry and conditional transitions in `apps/files_sharing/lib/Db/AccessRequestStore.php`. Check the clock inside the transaction, preserve superseded history, atomically persist grant, outcome and delivery work, and roll back when grant staging fails.
- [ ] T007 Implement purpose-, recipient-, action- and generation-bound credential issuance, expiry, constant-time digest verification and single-use consumption where applicable in `apps/files_sharing/lib/Service/AccessRequestCredentials.php`. Cover wrong-purpose, replay and stale credentials in `apps/files_sharing/tests/Service/AccessRequestCredentialsTest.php`.
- [ ] T008 Implement retryable post-commit dispatch with deduplication per event and destination in `apps/files_sharing/lib/BackgroundJob/DeliverAccessRequest.php` and register processing in `apps/files_sharing/appinfo/info.xml`. Test retries and redacted operational failures in `apps/files_sharing/tests/BackgroundJob/DeliverAccessRequestTest.php`.

## Phase 3 — US1 · Ask a colleague for access and get an answer (P1, MVP)

**Independent test** — Follow an unshared numeric file link as Mia, request Edit and approve from a phone. Verify actual edit access and owner revocation. Repeat with two deciders choosing different levels, then with decline, withdrawal and expiry.

- [ ] T009 [P] [US1] Test local submission, item listing, decision, withdrawal, status and mobile decision contracts including CSRF, authority changes, generic responses and stale winner visibility in `apps/files_sharing/tests/Controller/AccessRequestControllerTest.php`.
- [ ] T010 [P] [US1] Exercise two-connection replacement, withdrawal, expiry and competing approvals, failed grant rollback, one surviving owner grant and dismissal for all recipients in `apps/files_sharing/tests/Integration/AccessRequestLifecycleTest.php`.
- [ ] T011 [P] [US1] Test field-level disclosure, icon fallback, pending and unavailable states in `apps/files_sharing/src/components/AccessRequestCard.spec.ts`, and grant selection, decline note and answered state in `apps/files_sharing/src/components/AccessRequestList.spec.ts`.
- [ ] T012 [US1] Implement personal-node resolution and per-field disclosure including preview access in `apps/files_sharing/lib/Service/AccessRequestPolicy.php`. Resolve current owner, actor mount, effective Share rights and outgoing restrictions before each sensitive read or mutation. Test trash, transfer and unsupported mounts in `apps/files_sharing/tests/Service/AccessRequestPolicyTest.php`.
- [ ] T013 [US1] Resolve the owner and effective direct/group/team sharers in batches in `apps/files_sharing/lib/Service/AccessRequestRecipients.php`. During active absence check latest version author then file-change actor. Snapshot distinct eligible recipients and display names. Test overlapping audiences, lost rights and missing history in `apps/files_sharing/tests/Service/AccessRequestRecipientsTest.php`.
- [ ] T014 [US1] Implement local UID submission, message/level validation, replacement, withdrawal, decline and deadline expiry in `apps/files_sharing/lib/Service/AccessRequestService.php`. Require a deliverable requester address or show remediation. Queue confirmation/status mail and lifecycle events. Schedule indexed expiry sweeps in `apps/files_sharing/lib/BackgroundJob/ExpireAccessRequests.php` and `apps/files_sharing/appinfo/info.xml`.
- [ ] T015 [US1] Implement owner-rooted local grants in `apps/files_sharing/lib/Service/AccessRequestGrant.php` through `lib/private/Share20/Manager.php`. Validate requested, chosen, grantable and provider-supported file/folder masks against both owner and decider immediately before commit. Test every level and owner revocation after decider removal in `apps/files_sharing/tests/Service/AccessRequestGrantTest.php`.
- [ ] T016 [US1] Expose authenticated OCS submission, item review, decision and withdrawal in `apps/files_sharing/lib/Controller/AccessRequestController.php` and `apps/files_sharing/appinfo/routes.php`. Apply the contract envelopes and 400/403/404/409 semantics, including generic undisclosed receipts.
- [ ] T017 [US1] Serve login-free read-only status and recipient-specific confirmation in `apps/files_sharing/lib/Controller/AccessRequestLinkController.php` and `apps/files_sharing/templates/accessrequest.php`. Show authorized names, levels, presentation, expiry, replacement explanation and outcome note. Require a deliberate form-token POST for withdrawal and fresh decider mailbox proof plus CSRF for decisions. Prevent shared caching and token leakage.
- [ ] T018 [US1] Render the localized common card in `apps/files_sharing/src/components/AccessRequestCard.vue` and mount it from the signed-in fallback in `apps/files/lib/Controller/ViewController.php`. Preserve successful redirects and trash handling. Render only authorized descriptive fields and 256 px preview, generic unknown/hidden cards, and policy-approved unsupported or unavailable messages.
- [ ] T019 [US1] Register the Requests section in `apps/files_sharing/src/files-sidebar.ts` and `apps/files_sharing/src/views/SharingTab.vue`. Implement the grantable level selector, requested default, decline note and winning actor display in `apps/files_sharing/src/components/AccessRequestList.vue`.
- [ ] T020 [US1] Deliver localized request email and notifications with requester presentation, item, message, level, common reference and all three recipient-specific actions via `apps/files_sharing/lib/Notification/Notifier.php` and `apps/files_sharing/lib/Service/AccessRequestMail.php`. Show the exact grant on mobile confirmation. Clear every pending notification at closure, deliver local decision/expiry outcomes and retain Files review when decider mail fails.
- [ ] T021 [US1] Verify numeric links, status, all three decision surfaces and notification dismissal end to end in `build/integration/sharing_features/access-requests.feature`. Include concurrent winner visibility, first-attempt withdrawal, 1,000/1,001-character messages and owner revocation.

## Phase 4 — US2 · Ask for more access (P2)

**Independent test** — Seed Jonas with View and another recipient with unchanged access. Ask for Edit & share through Jonas’s entry, approve Edit and verify the original share ID, update capability and absence of reshare rights.

- [ ] T022 [P] [US2] Test strict upgrades, lower approval adding nothing, direct grant attributes, inherited View and unrelated recipients in `apps/files_sharing/tests/Integration/AccessRequestUpgradeTest.php`.
- [ ] T023 [P] [US2] Test own-entry visibility and effective-permission filtering in `apps/files_sharing/src/views/SharingTab.spec.ts`.
- [ ] T024 [US2] Compare effective permissions on submission in `apps/files_sharing/lib/Service/AccessRequestService.php` and augment only the individual grant in `apps/files_sharing/lib/Service/AccessRequestGrant.php`. Preserve stronger rights and existing attributes, use a personal grant for missing inherited rights, and record no-op approvals without duplicate shares.
- [ ] T025 [US2] Wire “ask for more access” into the recipient’s own share entry in `apps/files_sharing/src/views/SharingTab.vue` using `apps/files_sharing/src/components/AccessRequestCard.vue`; offer only higher levels and refresh the entry after decision.

## Phase 5 — US3 · Request from outside the instance (P2)

**Independent test** — Use the same signed-out form once for email and once for a partner Cloud ID. Verify each identity, approve and open each ordinary share as its recipient. Repeat with pending withdrawal and an unverifiable partner.

- [ ] T026 [P] [US3] Test public submission, status and proof contracts in `apps/files_sharing/tests/Controller/PublicAccessRequestControllerTest.php`, including unknown/hidden equivalence through correspondence, 21st submission throttling and withheld share URLs.
- [ ] T027 [P] [US3] Test challenge binding, verified delivery, private peer restrictions, redirect checks and profile fallback in `apps/federatedfilesharing/tests/AccessRequestIdentityTest.php`.
- [ ] T028 [P] [US3] Cover staged provider rollback, password handoff, stable IDs and ambiguous delivery reconciliation in `apps/sharebymail/tests/AccessRequestDeliveryTest.php` and `apps/federatedfilesharing/tests/AccessRequestDeliveryTest.php`.
- [ ] T029 [US3] Implement queued public submissions and short-lived mailbox challenges in `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` and `apps/files_sharing/appinfo/routes.php`. Rate-limit before lookup, validate kind, name, identifier, level and message, bind explicit confirmation to the browser/address, and reserve slots only after proof. Keep undisclosable receipts pending until withdrawal/expiry with generic status and mail.
- [ ] T030 [US3] Implement the fresh challenge and authenticated remote-account assertion binding canonical Cloud ID to verified mailbox in `apps/federatedfilesharing/lib/Controller/AccessRequestIdentityController.php` and its app routes. In `apps/federation/lib/Service/AccessRequestPartner.php` enforce approved private HTTPS origin/address, TLS and redirect/media checks. Use standard protected transport for public hosts, with continuation guidance when verification fails.
- [ ] T031 [US3] Stage email and federated grants via `lib/private/Share20/Manager.php`, `apps/sharebymail/lib/ShareByMailProvider.php` and `apps/federatedfilesharing/lib/FederatedShareProvider.php`. Preserve ordinary calls, restrictions, provider ID/token and remote correlation. Deliver only after commit, reconcile ambiguous remote results before retry, and keep unstageable requests pending.
- [ ] T032 [US3] Integrate verified external identities and grants in `apps/files_sharing/lib/Service/AccessRequestService.php` and `apps/files_sharing/lib/Service/AccessRequestMail.php`. Reuse verified partner presentation or submitted name/Cloud ID/icon across status, notification and email. Send confirmation, expiry and decision mail to verified destinations and deliver approved email links with provider password/expiry controls.
- [ ] T033 [US3] Expose the external option in `core/src/views/Login.vue` only for validated local numeric return routes with an available provider. Mount `apps/files_sharing/src/components/AccessRequestCard.vue` on the public page with explicit identity kind, proof instructions and generic receipt. Exercise login visibility and public card state in `apps/files_sharing/src/components/AccessRequestCard.spec.ts`.
- [ ] T034 [US3] Extend `build/integration/sharing_features/access-requests.feature` for verified email and private partner delivery, login-free withdrawal, provider disablement and independent owner revocation. Check existing public shares and embedded reference/Smart Picker numeric links for navigation and disclosure regressions.

## Phase 6 — US4 · Automatically grant routine View access (P3)

**Independent test** — Request a nested item as a local group member, a browser-verified domain recipient and an unrelated visitor. Verify automatic View and attribution for the first two, manual review for the third and continued access after rule removal.

- [ ] T035 [P] [US4] Test list/create/delete authority and folder scope in `apps/files_sharing/tests/Controller/AccessRequestRuleControllerTest.php`; test current ancestry, overlapping selectors, group departure, creator authority loss, domain proof, moves and rule removal races in `apps/files_sharing/tests/Service/AccessRequestRuleTest.php`.
- [ ] T036 [P] [US4] Test folder-only rule controls, creator group choices and removal in `apps/files_sharing/src/components/AccessRequestRules.spec.ts`.
- [ ] T037 [US4] Implement exact-domain and creator-group rule management in `apps/files_sharing/lib/Service/AccessRequestRule.php` and expose contracted routes through `apps/files_sharing/lib/Controller/AccessRequestRuleController.php` and `apps/files_sharing/appinfo/routes.php`. Validate current folder authority and settings, enforce selector uniqueness, and enqueue rule change events.
- [ ] T038 [US4] Evaluate View submissions in `apps/files_sharing/lib/Service/AccessRequestService.php` using nearest eligible ancestor (including self), then lowest rule ID. Recheck rule, creator, current membership, identity proof, ancestry, owner and settings inside the guarded grant transition. Preserve rule/creator attribution and existing grants after removal.
- [ ] T039 [US4] Add Requests → Rules in `apps/files_sharing/src/components/AccessRequestRules.vue` and `apps/files_sharing/src/views/SharingTab.vue`. For a qualifying browser-bound email approval, return the ordinary share destination via `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` and open it in the same tab from `apps/files_sharing/src/components/AccessRequestCard.vue` while retaining mail delivery.

## Phase 7 — Polish and cross-cutting concerns

- [ ] T040 [P] Project committed creation, human/automatic decisions, withdrawal, expiry and rule changes to authorized owner/decider Activity in `apps/files_sharing/lib/Activity/AccessRequestProvider.php` and restricted audit in `apps/admin_audit/lib/Listener/AccessRequestListener.php`. Register both consumers, test audience checks, deduplication and applicable actor, rule/creator, kind/identifier, item/path, levels and share ID in `apps/files_sharing/tests/Activity/AccessRequestProviderTest.php` and `apps/admin_audit/tests/Listener/AccessRequestListenerTest.php`.
- [ ] T041 [P] Implement opt-in counters and duration samples in `apps/files_sharing/lib/Service/AccessRequestMetrics.php` and admin-only reporting in `apps/files_sharing/lib/Command/AccessRequestReport.php`. Count one terminal outcome per numeric open in `apps/files/lib/Controller/ViewController.php`, including baseline before enablement. Test equivalent opted-in 30-day windows, unavailable denominators/coverage, accepted counts by kind, approval/decline median, email/rule fractions over all decisions, anonymization and retention in `apps/files_sharing/tests/Service/AccessRequestMetricsTest.php`.
- [ ] T042 [P] Complete typed responses in `apps/files_sharing/lib/ResponseDefinitions.php` and regenerate `apps/files_sharing/openapi.json`. Compare all authenticated and public operations with `specs/001-access-requests/contracts/access-requests.md` for envelopes, authority and failure semantics.
- [ ] T043 Run `build/autoloaderchecker.sh` for new PHP classes and the SQLite, PostgreSQL, Vitest, Behat and affected provider/settings/core suites from `specs/001-access-requests/quickstart.md`. Resolve failures and confirm unit coverage for changed behavior.
- [ ] T044 Execute the live scenarios in `specs/001-access-requests/quickstart.md` on normally protected instances. Have the contributor repeat them before submission. Record beta first-attempt times per identity kind, phone comprehension across surfaces, exact grants/non-grants, rule attribution/revocation and the opted-in baseline comparison against SC-001–005.

## Dependencies and parallel execution

Setup → foundation → US1 → {US2, US3}. US4 uses US1’s grant transition and US3’s verified mailbox flow. US2 and US3 can use separately seeded identities and shares. Serialize edits to their shared service and integration feature. Finish all four stories before final validation.

| Story | Parallel example after prerequisites |
|---|---|
| US1 | T009 controller contracts, T010 database races and T011 Vue states use separate fixtures and files. |
| US2 | T022 grant tests and T023 sidebar tests can start together against a seeded View share. |
| US3 | T026 public contracts, T027 peer identity and T028 provider delivery tests can start together. |
| US4 | T035 rule contracts and matching tests can run alongside T036 component tests. |

## Implementation strategy

Deliver phases 1–3 as the local-request MVP and demonstrate submission, phone decision and owner revocation. Add upgrades and external requests as separately testable increments, then enable folder automation. Introduce opt-in baseline measurement before rollout so the before/after comparison has full coverage. The plan recommends maintainer discussion before provider changes and staged review by subsystem.

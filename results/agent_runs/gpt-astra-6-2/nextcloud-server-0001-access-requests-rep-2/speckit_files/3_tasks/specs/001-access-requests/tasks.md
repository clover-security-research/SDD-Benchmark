---
description: "Implementation tasks for Access Requests for Files and Folders"
---
<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Access Requests for Files and Folders

Use [spec.md](spec.md) for acceptance, [plan.md](plan.md) and [research.md](research.md) for integration decisions, [data-model.md](data-model.md) for record invariants, and [the interface contract](contracts/access-requests.md) for routes and responses. Paths are repository-relative. Field citations use the record and descriptive field names from the data model. Write each phase’s behavior tests first and verify they fail for the intended reason.

## Phase 1 — Setup

- [ ] T001 Verify the development stack and test harness in `specs/001-access-requests/quickstart.md`. Prepare SQLite and PostgreSQL test databases, mail capture and two disposable instances with the specified users and providers.

## Phase 2 — Foundation

- [ ] T002 [P] Cover migration uniqueness, history retention and query indexes in `apps/files_sharing/tests/Integration/AccessRequestSchemaTest.php`, and config defaults, invalid settings and provider overrides in `apps/files_sharing/tests/Config/AccessRequestConfigTest.php`.
- [ ] T003 [P] Cover disclosure, deletion, excluded mounts, level masks and effective resharing authority for files and folders in `apps/files_sharing/tests/Service/AccessRequestPolicyTest.php`. Exercise authorized and anonymous projections independently of target lookup.
- [ ] T004 Add the versioned migration in `apps/files_sharing/lib/Migration/Version34000Date20261224000000.php` and advance `apps/files_sharing/appinfo/info.xml` for upgrade discovery using the repository’s migration version convention. Implement the canonical records, native identifiers, indexes and constraints from [data-model.md](data-model.md):

  - [data-model.md](data-model.md) `Verification challenge.Opaque reference`, `Verification challenge.candidate item`, `Verification challenge.recipient type`, `Verification challenge.normalized identity`, `Verification challenge.self-reported label`, `Verification challenge.requested level`, `Verification challenge.optional message`, `Verification challenge.contact mailbox`, `Verification challenge.proof purpose`, `Verification challenge.expiry`, `Verification challenge.consumed time`.
  - [data-model.md](data-model.md) `Request.Immutable reference`, `Request.item ID`, `Request.owner UID`, `Request.verified recipient type/key`, `Request.delivery contact`, `Request.display-name/avatar snapshot or fallback`, `Request.requested level`, `Request.message`, `Request.submitted/due times`, `Request.status`, `Request.time`, `Request.actor UID`, `Request.granted level`, `Request.decline note`, `Request.provider-qualified share ID`, `Request.rule and creator snapshot`, `Request.replaced request reference`, `Request.original direct share ID`.
  - [data-model.md](data-model.md) `Active slot.item`, `Active slot.recipient type`, `Active slot.canonical recipient key`, `Active slot.active request reference`.
  - [data-model.md](data-model.md) `Notified decider.request`, `Notified decider.UID`, `Notified decider.display name at dispatch`, `Notified decider.per-channel delivery state`.
  - [data-model.md](data-model.md) `Capability.Token digest`, `Capability.request reference`, `Capability.purpose`, `Capability.recipient`, `Capability.allowed level/action`, `Capability.expiration`, `Capability.revocation/use state`.
  - [data-model.md](data-model.md) `Rule.ID`, `Rule.folder ID`, `Rule.owner`, `Rule.creator UID`, `Rule.group ID`, `Rule.canonical exact email domain`, `Rule.created and removed time`.
  - [data-model.md](data-model.md) `Grant operation and delivery.request operation`, `Grant operation and delivery.stable provider correlation`, `Grant operation and delivery.reserved actor`, `Grant operation and delivery.level`, `Grant operation and delivery.channel`, `Grant operation and delivery.phase`, `Grant operation and delivery.transition`, `Grant operation and delivery.recipient`, `Grant operation and delivery.attempts`, `Grant operation and delivery.next attempt time`.
  - [data-model.md](data-model.md) `Lifecycle event.Reference`, `Lifecycle event.time`, `Lifecycle event.event type`, `Lifecycle event.actor`, `Lifecycle event.item ID`, `Lifecycle event.owner-relative path snapshot`, `Lifecycle event.requester type/key`, `Lifecycle event.levels`, `Lifecycle event.decider`, `Lifecycle event.rule/creator`, `Lifecycle event.share ID`.
- [ ] T005 Implement validated typed settings in `apps/files_sharing/lib/Config/AccessRequestConfig.php` and effective feature flags in `apps/files_sharing/lib/Capabilities.php` using [data-model.md](data-model.md) Settings.master, Settings.email, Settings.federation, Settings.automatic approvals, Settings.expiry, Settings.partner destinations and Settings.reporting consent. Recheck master and available provider permissions on each operation.
- [ ] T006 Extract reusable sharing checks from `apps/files_sharing/lib/Controller/ShareAPIController.php` into `apps/files_sharing/lib/Service/AccessRequestPolicy.php`. Separate owner-context live node resolution from visitor field/preview disclosure. Check acting principal, effective folder/file permissions and provider policy before granting.

## Phase 3 — US1 · Ask from a colleague’s link (P1, MVP)

**Independent test.** Follow an unshared link, request Edit and verify receipt without access. Approve View from one notification, then try Edit from another. Verify one owner-managed View share and the recorded decider. Repeat with withdrawal before either decision.

- [ ] T007 [P] [US1] Test authenticated submission, paged pending lists, status/withdrawal, decision responses and mobile email GET/POST against the contract in `apps/files_sharing/tests/Controller/AccessRequestControllerTest.php`, including plain text, invalid input, purpose mismatch and stale receipts.
- [ ] T008 [P] [US1] Test simultaneous submit/replace, decide/withdraw/expire, provider rollback, changed authority and worker restart against real databases in `apps/files_sharing/tests/Integration/AccessRequestLifecycleTest.php`. Verify one grant, one outcome and idempotent delivery.
- [ ] T009 [P] [US1] Test card, private status and sidebar actions in `apps/files_sharing/src/components/AccessRequestCard.spec.ts` and `apps/files_sharing/src/components/AccessRequestList.spec.ts`. Cover character boundaries, receipt, displayed profile, decline note and permitted level selection.
- [ ] T010 [P] [US1] Cover numeric link opening, entitled trash handling and hidden/missing page and image equivalence in `apps/files/tests/Controller/ViewControllerTest.php` and `apps/files_sharing/tests/Controller/AccessRequestPageControllerTest.php`. Cover group/team deduplication and absence fallbacks in `apps/files_sharing/tests/Service/AccessRequestDecidersTest.php`.
- [ ] T011 [US1] Implement transactional active-slot creation, replacement, private generic receipts, pending pagination and compare-and-set terminal transitions in `apps/files_sharing/lib/Db/AccessRequestMapper.php`. Snapshot expiry, revoke predecessor mutations, preserve status history and enqueue lifecycle/delivery records atomically.
- [ ] T012 [US1] Resolve owner and distinct eligible direct, ancestor, group and team sharers in batches in `apps/files_sharing/lib/Service/AccessRequestDeciders.php`. During active owner absence consult latest version author then change Activity, filter by current authority and snapshot notified names.
- [ ] T013 [US1] Implement session-bound local submission, validation and first-winner approve/decline/withdraw in `apps/files_sharing/lib/Service/AccessRequestService.php`. Enforce live policy, requested ceiling and server deadline before mutation. Commit ordinary owner-managed user share, outcome and delivery together. Return recorded winner to eligible stale deciders.
- [ ] T014 [US1] Implement purpose-bound capability issue, digest lookup, scoped session exchange, expiry and mutation revocation in `apps/files_sharing/lib/Service/AccessRequestCapabilities.php`. Preserve separately retained read access, redirect to clean URLs and suppress referrers, caching and secret logging.
- [ ] T015 [US1] Expose authenticated create/list/decide and browser card, preview, private status, withdrawal and recipient-specific email confirmation in `apps/files_sharing/lib/Controller/AccessRequestController.php`, `apps/files_sharing/lib/Controller/AccessRequestPageController.php` and `apps/files_sharing/appinfo/routes.php`. Use contract authentication, CSRF and error semantics; a preview or GET performs no decision.
- [ ] T016 [US1] Wire the inaccessible branch of `apps/files/lib/Controller/ViewController.php` to the card. Render authorized metadata and preview fallback, localized levels, note counter and generic receipt in `apps/files_sharing/src/components/AccessRequestCard.vue`. Render all requester-visible fields and pending withdrawal in `apps/files_sharing/src/components/AccessRequestStatus.vue`. Mount browser views through `apps/files_sharing/templates/access.php` and `vite.config.ts`.
- [ ] T017 [US1] Add the paged Requests list to `apps/files_sharing/src/views/SharingTab.vue` via `apps/files_sharing/src/components/AccessRequestList.vue`. Default to requested level when allowed, offer eligible lower levels and optional decline note. Add deliberate mobile confirmation in `apps/files_sharing/src/components/AccessRequestDecision.vue`.
- [ ] T018 [US1] Render three scoped decider actions, item, profile, note and level in `apps/files_sharing/lib/Notification/Notifier.php` and `apps/files_sharing/lib/Service/AccessRequestMail.php`. Send receipt/status mail, local outcome notifications and decision mail, close stale notifications, and keep counts in notifications only.
- [ ] T019 [US1] Register and implement batched deadline finalization and retryable per-recipient/channel delivery in `apps/files_sharing/lib/BackgroundJob/ExpireAccessRequests.php`, `apps/files_sharing/lib/BackgroundJob/DeliverAccessRequestEvents.php` and `apps/files_sharing/appinfo/info.xml`. Send expiry mail once and resume recorded work after restart.

## Phase 4 — US2 · Upgrade an existing share (P2)

**Independent test.** Seed a direct View share, request Edit & share and approve Edit. Verify editing through the same share ID with no new resharing right. Repeat with decline and confirm the note and original permissions.

- [ ] T020 [P] [US2] Test authenticated submission with a targeted direct share and approve/decline via the existing decision endpoint in `apps/files_sharing/tests/Integration/AccessRequestUpgradeTest.php`. Include concurrent permission changes, wrong recipient/item, revoked target and inherited-only access.
- [ ] T021 [P] [US2] Test incoming-entry eligibility, available higher levels and submitted share ID in `apps/files_sharing/src/components/AccessRequestUpgrade.spec.ts`.
- [ ] T022 [US2] Implement exact owner-share locking and permission union in `apps/files_sharing/lib/Service/AccessRequestUpgrade.php`, invoked by `apps/files_sharing/lib/Service/AccessRequestService.php`. Re-read the locked share, preserve attributes and other recipients, reconcile competing creations and require fresh review for revoked targets.
- [ ] T023 [US2] Mount `apps/files_sharing/src/components/AccessRequestUpgrade.vue` on the recipient’s own entry in `apps/files_sharing/src/views/SharingTab.vue`; use effective permissions, submit through the common card and refresh the entry on outcome.

## Phase 5 — US3 · Request from outside the instance (P2)

**Independent test.** From signed-out links submit an email and a partner Cloud ID request. Verify the identities, decide deliberately by email on a phone and open both ordinary shares as the intended recipients.

- [ ] T024 [P] [US3] Test public receipt, shared IP quota, challenge consumption, identity binding and private status isolation in `apps/files_sharing/tests/Controller/PublicAccessRequestControllerTest.php`. Cover login CTA gating, numeric target and subdirectory installations in `tests/Core/Controller/LoginControllerTest.php`.
- [ ] T025 [P] [US3] Test scoped private partner transport, redirect and connection address checks, remote proof and fallback avatars in `apps/federatedfilesharing/tests/AccessRequestPartnerTest.php`. Exercise uncertain sends, reconciliation, restart and deadline ordering in `apps/files_sharing/tests/Integration/ExternalAccessGrantTest.php`.
- [ ] T026 [P] [US3] Cover signed-out form, receipt, mobile decision and credential delivery through two live instances in `tests/playwright/access-requests-external.spec.ts`, including provider disablement and separate password delivery.
- [ ] T027 [US3] Implement scoped partner discovery, profile/image retrieval and authenticated account/contact proof in `apps/federatedfilesharing/lib/AccessRequestPartner.php`. Canonicalize Cloud IDs, pin approved destinations at connection and redirect, bound network/image work and fall back on unavailable profiles.
- [ ] T028 [US3] Implement public submit and verification GET/POST in `apps/files_sharing/lib/Controller/PublicAccessRequestController.php` and `apps/files_sharing/appinfo/routes.php`. Apply one trusted-proxy-aware public quota, generic receipts/challenges, scoped confirmation, independent mailbox proof when needed and atomic promotion after verification. Purge expired challenges in `apps/files_sharing/lib/BackgroundJob/ExpireAccessRequests.php`.
- [ ] T029 [US3] Wire validated internal-link CTA into `core/Controller/LoginController.php` and `core/src/views/Login.vue`. Extend `apps/files_sharing/src/components/AccessRequestCard.vue` with one capability-gated public form, self-reported name, recipient choice and generic confirmation.
- [ ] T030 [US3] Implement durable external grant preparation, reservation, dispatch and reconciliation in `apps/files_sharing/lib/Service/ExternalAccessGrant.php`. Integrate `apps/sharebymail/lib/ShareByMailProvider.php`, `apps/federatedfilesharing/lib/FederatedShareProvider.php` and scoped OCM dispatch in `lib/private/Federation/CloudFederationProviderManager.php`. Reauthorize before first dispatch, return 202 on uncertainty, reconcile before retry, finalize only confirmed grants and release definitive failures for review or expiry.
- [ ] T031 [US3] Connect external grants to the common decision service in `apps/files_sharing/lib/Service/AccessRequestService.php` and verified outcome delivery in `apps/files_sharing/lib/Service/AccessRequestMail.php`. Preserve ordinary password, expiry, ownership and revocation behavior and include status and applicable share links.

## Phase 6 — US4 · Automate routine folder requests (P3)

**Independent test.** Add group and exact-domain rules to a parent. Submit matching View requests on a child. Check attributed local access and the verified visitor’s same-tab share and mail. Remove the rule as another decider and confirm a fresh request stays pending.

- [ ] T032 [P] [US4] Test rule list/add/remove endpoints and grant-time rechecks in `apps/files_sharing/tests/Controller/AccessRequestRulesControllerTest.php` and `apps/files_sharing/tests/Service/AccessRequestRulesTest.php`. Include ancestry moves, revoked authority, lost membership, unverified mailbox, subdomain, tie-break, automation disabled and Edit requests.
- [ ] T033 [P] [US4] Test inherited origin/creator, add/remove controls and verified same-tab redirect in `apps/files_sharing/src/components/AccessRequestRules.spec.ts` and `tests/playwright/access-request-rules.spec.ts`.
- [ ] T034 [US4] Implement rule persistence and deterministic nearest-active-ancestor matching in `apps/files_sharing/lib/Service/AccessRequestRules.php`. Check origin decider authority for mutations and creator membership for group rules. Expose list/create/delete per contract in `apps/files_sharing/lib/Controller/AccessRequestRulesController.php` and `apps/files_sharing/appinfo/routes.php`.
- [ ] T035 [US4] Invoke rule evaluation immediately after verified creation in `apps/files_sharing/lib/Service/AccessRequestService.php`. Recheck creator authority, membership or verified exact domain, requested level and ancestry at grant/dispatch. Use common decision path, record rule and creator, mail share and redirect only the mailbox-verified session on confirmed approval in `apps/files_sharing/lib/Controller/PublicAccessRequestController.php`.
- [ ] T036 [US4] Add Rules under Requests in `apps/files_sharing/src/components/AccessRequestList.vue` and `apps/files_sharing/src/components/AccessRequestRules.vue`. Show creator/origin and authorized actions at the origin.

## Phase 7 — Polish and cross-cutting work

- [ ] T037 Add authorized admin settings API and UI with behavior tests in `apps/files_sharing/lib/Controller/AccessRequestSettingsController.php`, `apps/files_sharing/tests/Controller/AccessRequestSettingsControllerTest.php`, `apps/settings/src/sections/sharing/views/AdminSettingsSharing.vue` and its colocated spec. Cover defaults, invalid expiry, individual/master switches, reporting consent and instance-admin-only partner configuration.
- [ ] T038 Deliver recorded lifecycle and rule events through `apps/files_sharing/lib/Activity/Providers/AccessRequest.php` and `apps/files_sharing/lib/Listener/AccessRequestAuditListener.php`. Register integrations in `apps/files_sharing/lib/AppInfo/Application.php` and test read-time audience filtering, audit fields and attribution for every transition in `apps/files_sharing/tests/Integration/AccessRequestEventsTest.php`.
- [ ] T039 Implement opt-in aggregates in `apps/files_sharing/lib/OpenMetrics/AccessRequests.php` and final link-outcome instrumentation in `apps/files/lib/Controller/ViewController.php`. Test exact median, type counts, email/automatic fractions, once-per-open outcomes including disabled-feature fallback, reporting windows and opt-out in `apps/files_sharing/tests/Integration/AccessRequestMetricsTest.php`. Deploy baseline measurement before enabling the partner rollout.
- [ ] T040 Describe OCS responses in `apps/files_sharing/lib/ResponseDefinitions.php`, regenerate `apps/files_sharing/openapi.json` and validate all routes, envelopes, error codes and browser semantics against `specs/001-access-requests/contracts/access-requests.md`.
- [ ] T041 Run `build/autoloaderchecker.sh`, build assets and execute the PHP, database, Vue and browser suites in `specs/001-access-requests/quickstart.md`. Check every changed component consumer in Files, public shares, references and Smart Picker. Add behavior coverage for any remaining changed logic.
- [ ] T042 Perform the live contributor walkthrough and partner measurements in `specs/001-access-requests/quickstart.md`, including actual open/edit/revoke, audit traceability, per-cohort submission timing, mobile comprehension and equal 30-day windows against SC-001–005.

## Dependencies and parallel execution

Setup → Foundation → US1 → {US2, US3}; US1 + US3 → US4. US2 and US3 have independent acceptance fixtures but share the decision service; serialize edits to that file. Integrate all stories before final validation.

| Story | Parallel work after prerequisites |
| --- | --- |
| US1 | Controller contracts, database races, Vue behavior and link/authority tests use separate fixtures and files. |
| US2 | Database upgrade cases and incoming-entry tests can be written together. |
| US3 | Public endpoint, transport/recovery and browser tests can be written together. |
| US4 | Rule policy/API tests and UI/browser cases can be written together. |

## Implementation strategy

Deliver the local request-to-decision journey as the MVP. Validate its independent test before adding upgrades or enabling external recipients. Validate both external provider handoffs before enabling inherited email-domain grants. Stage administration, Activity, audit and opt-in baseline instrumentation before the partner beta. Use the release checks in the quickstart for freeze readiness.

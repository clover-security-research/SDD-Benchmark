---
description: "Implementation tasks for Nextcloud 36 Service Accounts"
---

<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Tasks: Service Accounts

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [live scenarios](quickstart.md).

Paths are relative to the server root. New source filenames are proposed implementation targets. Field citations use the logical record and field names in the data-model table. Within each phase, write the specified tests first and confirm they fail for the intended behavior. Cover changed logic in its owning unit suite as well as through the entry points below. Apply the interface contract's role, status, pagination, CSRF and cache rules to each endpoint.

## Phase 1: Setup

- [X] T001 Prepare disposable fresh and upgrade fixtures following `specs/001-service-accounts/quickstart.md`, including the pre-conversion file IDs, permissions and working credentials; confirm baseline DAV, mail, cron and SQLite/PostgreSQL test access.
- [X] T002 Establish shared account, actor, controlled-clock and provider fixtures in `tests/lib/ServiceAccounts/ServiceAccountFixtures.php` using the repository bootstrap and existing user/group services.

## Phase 2: Foundation

- [X] T003 [P] Write policy and role matrix tests in `tests/lib/ServiceAccounts/PolicyTest.php` for defaults, boundaries, suspension, delegated inspection and current manager eligibility.
- [X] T004 [P] Write fresh-install, upgrade, uniqueness and transaction rollback checks in `tests/lib/ServiceAccounts/RepositoryTest.php`; include ordinary users and conflicting revisions.
- [X] T005 Implement typed policy and instance-admin-only writes in `lib/private/ServiceAccounts/Policy.php` per data-model.md: Instance policy.Enabled, Instance policy.delivery enabled, Instance policy.Maximum lifetime and Instance policy.Manager eligibility.
- [X] T006 Add portable service marker and manager tables in `core/Migrations/Version36000Date20261225000001.php`; implement guarded updates in `lib/private/ServiceAccounts/Repository.php` per data-model.md: Service account.unique canonical local UID, Service account.description, Service account.created/converted timestamps, Service account.scan enabled, Service account.audience mode, Service account.default scope, Service account.revision and Assignment / audience.(account, principal type, principal ID). Use IUser for Service account.display name, Service account.enabled state and Service account.memberships, preserving files and shares.
- [X] T007 Implement shared request authorization in `lib/private/ServiceAccounts/Authorization.php` and register the dedicated delegated setting in `apps/settings/lib/AppInfo/Application.php`. Resolve named/group assignments and policy eligibility at use time, distinguish inspection, stewardship and instance-only operations, and retain administrator inspection during suspension.
- [X] T008 Establish post-commit secret-free event and deduplicated notification intent handling in `lib/private/ServiceAccounts/EventPublisher.php`; register Activity, notification and administrative audit consumers via `core/AppInfo/Application.php` and `apps/admin_audit/lib/AppInfo/Application.php`. Test rollback, retry, audience and payload filtering in `tests/lib/ServiceAccounts/EventPublisherTest.php`.

## Phase 3: US1 — Hand a warehouse account to its team (P1)

**Goal and independent check** — A delegate creates Warehouse scanners, the notified lead manages access, and an unrelated folder owner finds the sharee but cannot manage it. Verify group-derived access disappears on removal using Files share resolution.

- [X] T009 [P] [US1] Test list/detail/create, manager replacement, access and membership routes against the actor matrix and failure mapping in `tests/Core/Controller/ServiceAccountControllerTest.php`, including duplicate UID, no eligible named manager and privileged groups.
- [X] T010 [P] [US1] Cover badge, filter, manager notice navigation, sharing visibility and direct-versus-group access in `tests/integration/features/service-account-ownership.feature`, including last-manager loss and reassignment.
- [X] T011 [US1] Implement transactional passwordless local creation and manager assignment in `lib/private/User/Database.php` and `lib/private/ServiceAccounts/AccountService.php`. Require a unique local UID and eligible named human per data-model.md Service account.unique canonical local UID. Reject subsequent password writes, password login, recovery and interactive grants through shared backend/session guards and `core/Controller/LostController.php`.
- [X] T012 [US1] Register ownership routes in `core/routes.php` and implement list/detail/create/managers/access/group operations in `core/Controller/ServiceAccountController.php`. Filter direct user shares to folders; enforce grant authority and exclude privileged groups in shared membership operations including provisioning paths.
- [X] T013 [US1] Handle manager assignment, user deletion, group membership and eligibility changes in `lib/private/ServiceAccounts/StewardshipListener.php`. Notify newly assigned people once and alert both admin audiences when the last eligible manager disappears; emit creation, manager and membership audit and group Activity.
- [X] T014 [US1] Add policy controls, delegated Accounts inventory, Service filter/badge, creation, assignment and membership actions in `apps/settings/src/sections/account-management/ServiceAccounts.vue`. Register Personal settings and implement its managed-account list, direct shares and authorized group picker in `apps/settings/src/views/ManagedServiceAccounts.vue`; wire both views and localized notification links into Settings.
- [X] T015 [US1] Enrich ordinary user results in `apps/files_sharing/lib/Controller/ShareesAPIController.php` and render description and Service badge in the corresponding picker consumers. Cover authenticated, public and embedded selection where available in `apps/files_sharing/tests/Controller/ShareesAPIControllerTest.php`; preserve existing share visibility and permissions.

## Phase 4: US2 — Migrate and control a backup credential (P1)

**Goal and independent check** — Convert a seeded local backup UID, compare file IDs and old DAV access, exercise read-only and writable grants, then renew, rotate, revoke and disable. Confirm interactive sessions end and each deadline applies on the next request.

- [X] T016 [P] [US2] Cover token issue/list/renew/revoke, disable/delete, conversion and existing self-rotation contracts, including idempotent OCC results and role refusals, in `tests/integration/features/service-account-credentials.feature`.
- [X] T017 [P] [US2] Test scope intersection, cached and concurrent resolution, conversion rollback, dual deadlines, reminders, sibling isolation and legacy unknown metadata in `tests/lib/ServiceAccounts/CredentialServiceTest.php`; exercise DAV write operations and share creation in `tests/integration/features/service-account-scopes.feature`.
- [X] T018 [US2] Add inventory and generation tables in `core/Migrations/Version36000Date20261225000002.php` and map them in `lib/private/ServiceAccounts/CredentialRepository.php` per data-model.md: Credential.stable ID, Credential.account UID, Credential.Name, Credential.creator UID, Credential.device name, Credential.origin, Credential.issued time, Credential.approved lifetime, Credential.last human review, Credential.review deadline, Credential.first/last use, Credential.last IP, Credential.integration authority, Credential.revocation time; Credential generation.unique provider ID, Credential generation.Logical credential, Credential generation.sequence, Credential generation.issued time, Credential generation.secret expiry and Credential generation.state. Keep scope and native material with the provider.
- [X] T019 [US2] Implement guarded identity-preserving conversion in `lib/private/ServiceAccounts/ConversionService.php` and `lib/private/Authentication/Token/PublicKeyTokenProvider.php`. Preflight backend, encryption and privileges, serialize concurrent issuance, preserve permanent secrets/scopes with capped deadlines, clear stored personal passwords, invalidate interactive sessions and pending grants, flush caches after commit and audit conversion. A matching rerun preserves deadlines.
- [X] T020 [US2] Enforce feature/account, listed generation, scope, expiry, review and revocation before cached authentication in `lib/private/User/Session.php`; guard generic token issuance, Login Flow v2, reset and provisioning/OCC mutations through the common identity/token paths. Record successful use/IP and verify ordinary users retain existing behavior.
- [X] T021 [US2] Intersect token grants with existing ACLs for route, DAV, share and storage operations in `lib/private/Files/Storage/Wrapper/PermissionsMask.php` and the request mount setup; verify writes, streams, move, copy, delete and share restrictions before accepting read-only grants in `lib/private/Authentication/Token/TokenScopes.php`.
- [X] T022 [US2] Implement named issuance, inventory, renewal, all-generation revocation and current-generation self-rotation in `lib/private/ServiceAccounts/CredentialService.php` and `core/Controller/AppPasswordController.php`. Apply the two clocks, current policy, default scope, explicit integration authority and one-time secret responses. Emit required Activity/audit and register a deduplicated seven-day/immediate-window mail and notification job in `core/AppInfo/Application.php` for fresh and upgraded installs.
- [X] T023 [US2] Implement disablement and instance-admin deletion through `lib/private/ServiceAccounts/AccountService.php` and all existing admin/provisioning paths. Close auth first, cancel work, use normal file deletion, retry cleanup idempotently and emit lifecycle Activity/audit. Extend cleanup alongside each later record type.
- [X] T024 [US2] Wire credential, conversion and lifecycle OCS actions in `core/Controller/ServiceAccountController.php` and `core/routes.php`; register `core/Command/User/ConvertToService.php` in `core/register_command.php`. Reuse conversion preflight and report actionable diagnostics without secrets.
- [X] T025 [US2] Wire Accounts conversion and admin deletion in `apps/settings/src/sections/account-management/ServiceAccounts.vue` and inventory, issue, review, renew, revoke and disable in `apps/settings/src/views/ManagedServiceAccounts.vue`. Show the secret only on issue and distinguish unused from historically unknown fields.

## Phase 5: US3 — Pair a floor of devices (P1)

**Goal and independent check** — Print a two-place code and submit three simultaneous device requests from one address. Exactly two receive independently revocable tokens. Five wrong attempts exhaust a fresh code and trigger one notice.

- [X] T026 [P] [US3] Test management and sessionless pairing contracts, leading zeroes, boundaries, generic failures, supersession and expiry in `tests/Core/Controller/PairingControllerTest.php`.
- [X] T027 [P] [US3] Exercise concurrent final-place and fifth-failure races, transactional rollback and independent device revocation with separate database connections in `tests/integration/features/service-account-pairing.feature`.
- [X] T028 [US3] Add invitation storage in `core/Migrations/Version36000Date20261225000003.php` and implement `lib/private/ServiceAccounts/PairingService.php` per data-model.md: Pairing invitation.one current revision per account, Pairing invitation.Keyed verifier, Pairing invitation.creation, Pairing invitation.expiry, Pairing invitation.allowance, Pairing invitation.used and Pairing invitation.failure counts. Serialize issuance/replacement, failure counting and place consumption with credential creation; retry revision conflicts. Issue at account default scope and policy maximum; record first pair once, audit outcomes and publish pairing/exhaustion Activity and notice after commit.
- [X] T029 [US3] Register issue and TLS sessionless redemption in `core/routes.php` and `core/Controller/PairingController.php`; return secret-bearing payloads once, support concurrent installers sharing an IP, and remove invitations on deletion.
- [X] T030 [US3] Add issue/replace/print controls in `apps/settings/src/views/ManagedServiceAccounts.vue` and printable installer instructions in `apps/settings/src/components/PairingSheet.vue` showing server, account, code, expiry, places and device-name entry.

## Phase 6: US4 — Keep a scanner hub connected (P2)

**Goal and independent check** — Use an approved receiver that returns 503 then 204. Confirm stable retries, redacted history and retirement on acknowledgement. Repeat with a 24-hour outage and cancellation during delivery.

- [X] T031 [P] [US4] Test own-account inspection, destination registration, manual samples, history pagination and instance delivery suspension for each actor in `tests/Core/Controller/DeliveryControllerTest.php`.
- [X] T032 [P] [US4] Cover approved LAN and redirect bindings, total timeout, transient outage, duplicate jobs, cancellation and late acknowledgement using a controlled receiver and clock in `tests/lib/ServiceAccounts/HandoverTest.php`.
- [X] T033 [US4] Implement durable records and due-work indexes in `core/Migrations/Version36000Date20261225000004.php` per data-model.md: Destination approval and binding.Admin-approved account, Destination approval and binding.canonical HTTPS receiver, Destination approval and binding.permitted network/address binding, Destination approval and binding.revision; Handover.unique open row per credential, Handover.Stable event ID, Handover.old/new provider IDs, Handover.destination revision, Handover.encrypted retry payload, Handover.start, Handover.cutoff, Handover.due time, Handover.lease and Handover.terminal outcome; Attempt.Account, Attempt.event/test ID, Attempt.timestamp, Attempt.sanitized destination, Attempt.HTTP status or connection failure, Attempt.duration and Attempt.redacted response prefix.
- [X] T034 [US4] Implement account-bound receiver approval, revisioned selection and sample/rotation transport in `lib/private/ServiceAccounts/DeliveryClient.php`. Check current policy and approval on each send and redirect; pin approved addresses including LAN while retaining TLS hostname verification. Apply the redirect, timeout, payload and redaction contract and persist each attempt.
- [X] T035 [US4] Register and implement `lib/private/ServiceAccounts/RotationJob.php` for every cron cycle on new/upgraded installations. Batch claim 30-day due tokens, stage one replacement, send outside locks, persist stable retries with contractual backoff, revalidate before 2xx promotion. On cutoff discard replacement and notify managers. Wire cancellation/secret erasure to destination change, self-rotation, policy, revocation, disablement and deletion; clean attempt history on deletion. Emit required Activity and audit events.
- [X] T036 [US4] Wire integration detail and destination/test/history actions in `core/Controller/DeliveryController.php` and `core/routes.php`. Bind authorized integrations to their UID and current scope; add administrator trust editing and manager configuration, testing and history to `apps/settings/src/sections/account-management/ServiceAccounts.vue` and `apps/settings/src/views/ManagedServiceAccounts.vue`.

## Phase 7: US5 — Deliver and reprint a ward scan (P2)

**Goal and independent check** — Deliver to two recipients with different folders. After personal confirmation verify five newest files, previews and reprint bytes on the requesting device. Recheck all four operations after audience removal.

- [X] T037 [P] [US5] Cover scan settings, upload, challenge/poll/confirm/end, listing, preview and print contracts, including wrong actor, scope, device, recipient and session expiry, in `tests/Core/Controller/ScanControllerTest.php`.
- [X] T038 [P] [US5] Test badge ambiguity/privacy, quota, unavailable folder, collision suffixes, first successful default creation, folder containment, ordering and audience changes in `tests/lib/ServiceAccounts/ScanServiceTest.php`.
- [X] T039 [US5] Add audience and confirmation storage in `core/Migrations/Version36000Date20261225000005.php`; implement recipient preferences/confirmation in `lib/private/ServiceAccounts/ScanSessionService.php` per data-model.md: Assignment / audience.(account, group); Personal scan settings / confirmation.Private badge account property, Personal scan settings / confirmation.Custom folder node ID, Personal scan settings / confirmation.recipient, Personal scan settings / confirmation.account, Personal scan settings / confirmation.provider generation, Personal scan settings / confirmation.device, Personal scan settings / confirmation.folder, Personal scan settings / confirmation.expiry, Personal scan settings / confirmation.verifier and Personal scan settings / confirmation.end/redeem state. Require personal-session approval of the named device, single redemption and explicit end; invalidate and clean up on lifecycle changes.
- [X] T040 [US5] Implement private badge property and owner/admin editing through `lib/public/Accounts/IAccountManager.php` and Settings profile consumers. Add an owner-only folder picker in `apps/files/src/components/ScansFolderSetting.vue` and audience/enable controls in `apps/settings/src/views/ManagedServiceAccounts.vue`; wire both into their settings views and omit badge values from discovery.
- [X] T041 [US5] Implement `lib/private/ServiceAccounts/ScanService.php` using current device scope, account audience, private exact recipient lookup, recipient-owned Files nodes and current permissions before every operation. Lock collision-safe uploads, handle quota and custom-folder loss, record successful delivery Activity, and serve the five newest immediate files, authorized previews and selected bytes per contract.
- [X] T042 [US5] Register scan routes in `core/routes.php` and implement `core/Controller/ScanController.php`, including personal approval page, device polling, no-store binary responses, uniform lookup failures and session termination. Verify end-of-session list/preview clearing with a device fixture in `tests/integration/features/service-account-scans.feature`.

## Phase 8: Polish and cross-cutting concerns

- [X] T043 Implement local admin-only reporting in `lib/private/ServiceAccounts/ReportingService.php` and the admin Settings view, adding storage via `core/Migrations/Version36000Date20261225000006.php` per data-model.md: Reporting.first-pair instant, Reporting.converted/native, Reporting.paired/manual, Reporting.last rotation source, Reporting.daily aggregate counts. Wire transactional counters at successful transitions, separate samples, preserve anonymous totals across deletion and verify every FR-027 denominator, empty sample and median against fixtures in `tests/lib/ServiceAccounts/ReportingServiceTest.php`.
- [X] T044 Publish operator and integrator guidance in `apps/settings/doc/service-accounts-admin.rst` and `apps/settings/doc/service-accounts-integrators.rst`; link from settings and cover policy, migration, recovery, pairing sheet, receiver registration, rotation, idempotent acknowledgement and failed handovers.
- [X] T045 Cover localized Settings/Files components and end-to-end account, pairing, delivery and scan journeys with Vitest and Playwright using `apps/settings/src/views/ManagedServiceAccounts.spec.ts` and `tests/playwright/service-accounts.spec.ts`; verify UI state after denial or session end.
- [X] T046 Run focused and touched regression suites on both databases using `autotest.sh`, run frontend tests/build, verify new files' SPDX headers and run `build/autoloaderchecker.sh` after new PHP files. Review auth, group, discovery and callback boundaries through direct requests.
- [ ] T047 Execute `specs/001-service-accounts/quickstart.md` on disposable fresh and upgraded instances, including supported encrypted storage, actual installer timing, backup review cutoff, ward isolation and the 140-device handover trial. Record SC-001–006 outcomes and outstanding human acceptance before submission.

T047 remains open for the timed installer and unaided warehouse and ward participant trials. The automated observations are recorded in [quickstart.md](quickstart.md).

## Dependencies and execution order

Setup → Foundation → US1 → US2 → {US3, US4, US5} → Polish. US2 reuses ownership authorization and creation guards. Pairing, delivery and scanning each use the US2 credential service and can be verified with independent account fixtures. US5 can use a manually issued device credential. Coordinate shared route, UI and cleanup edits sequentially when those stories overlap.

## Parallel examples

| Story | Independent tasks after its prerequisites |
|---|---|
| US1 | T009 controller matrix alongside T010 ownership scenario |
| US2 | T016 lifecycle contract alongside T017 scope and clock tests |
| US3 | T026 endpoint contract alongside T027 database race scenarios |
| US4 | T031 operational API alongside T032 handover state tests |
| US5 | T037 device contracts alongside T038 Files behavior tests |

## Implementation strategy

Validate US1 first as the ownership MVP. Add migration and scoped tokens, then pairing for the 14 January design-partner beta. Validate delivery and scanning separately for the 4 February trial. Apply the relevant regression and live checks at each increment and complete reporting and cohort acceptance before the 18 February freeze.

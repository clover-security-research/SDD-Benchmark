---
description: "Implementation tasks for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input** — [Specification](spec.md), [plan](plan.md), [model](data-model.md), [research](research.md), [API and browser contract](contracts/api.md) and [quickstart](quickstart.md). Paths below are repository-relative. Field references use the record and field labels from the model table. New module names are proposed implementation paths.

## Phase 1 — Setup

- [X] T001 Provision the checkout with `tools/provision` and establish the enabled/disabled compatibility baseline using existing key, webhook and event tests selected from `specs/001-api-tokens-connected-apps/quickstart.md`.
- [X] T002 Inventory registered methods, authentication transports, resource lookups and composite response fields from `zproject/urls.py` and `zerver/decorator.py` for the FR-003 operation catalogue. Identify explicit self-inspection and event transport exceptions before enabling issuance.

## Phase 2 — Foundation

- [X] T003 Implement default-enabled operator configuration in `zproject/default_settings.py` and realm controls in `zerver/models/realms.py` and `zerver/actions/realm_settings.py`. Implement [data-model.md](data-model.md) fields `Realm policy.Creation permission group`, `Realm policy.approval group` and `Realm policy.lifetime cap in days`. Initialize existing and new realms, enforce admin/owner edit boundaries and exclude guests.
- [X] T004 Define the credential and channel membership tables in `zerver/models/api_tokens.py` and export them via `zerver/models/__init__.py`. Implement [data-model.md](data-model.md) fields `API token.ID`, `API token.realm`, `API token.acting UserProfile`, `API token.kind`, `API token.name`, `API token.grant set`, `API token.channel-limited boolean`, `API token.issued`, `API token.expiry`, `API token.last-used`, `API token.revoked`, `API token.revocation reason`, `API token.suffix`, `API token.rotation interval`, `API token.next due time`, `API token.approved destination`, `API token.encrypted signing key` and `API token.token/channel pairs`; index expiry and due work.
- [X] T005 Add generation storage and verifier lookup in `zerver/models/api_tokens.py` per [data-model.md](data-model.md) fields `Secret generation.Token FK`, `Secret generation.generation`, `Secret generation.secret digest`, `Secret generation.suffix`, `Secret generation.issued time` and `Secret generation.overlap deadline`. Generate additive migrations under `zerver/migrations/`; verify existing realm defaults and full keys after migration.
- [X] T006 Implement shared locked issuance, expiry calculation, bot ownership, realm consistency, quota and invalidation actions in `zerver/actions/api_tokens.py`. Count approved unclaimed grants, serialize concurrent creates, validate channels and live authority, distinguish omitted and empty selections, enforce caps from issuance and interpret custom dates in the editor's timezone.
- [X] T007 Wire atomic password change/reset and deactivation revocation through `zerver/actions/users.py` and the repository's password reset completion path. Cover suspended feature, both generations, reactivation and unaffected users in `zerver/tests/test_api_tokens.py` before exposing credentials.

## Phase 3 — US1 Give one integration limited access (P1, MVP)

**Independent test** — Read history, search and a held poll with a two-channel zuliprc. Remove one channel during the poll. Check excluded messages, DMs and files, denied writes, allowed bot sends, actor attribution and authentication after expiry.

- [X] T008 [P] [US1] Add API contract and authorization tests in `zerver/tests/test_api_tokens.py` for create/list/edit/revoke/self, one-time disclosure, policy and quota races, all nine grant families, unsupported methods, full-key compatibility and user/bot attribution.
- [X] T009 [P] [US1] Add buffered and held-poll access tests in `zerver/tests/test_event_queue.py` for restricted snapshots, membership loss, edits, invalidation, unknown event types and queue reuse by another credential.
- [X] T010 [P] [US1] Cover single/bulk file access, shared files, private staging, eventual message association and restricted download bytes in `zerver/tests/test_upload.py`.
- [X] T011 [US1] Implement FR-005 secret generation in `zerver/actions/api_tokens.py` and integrate digest authentication and scoped request identity in `zerver/decorator.py` across email/key, webhook parameter and upload transports. Preserve full-key behavior and uniform invalid-key responses.
- [X] T012 [US1] Implement the reviewed nine-grant catalogue in `zerver/lib/api_tokens.py` and enforce it through `zerver/decorator.py`. Require live user rights, close unknown operations and prevent stronger credential issuance. Project composite results or require all relevant grants.
- [X] T013 [US1] Intersect channel permissions before pagination, search, counts and narrow matches in `zerver/lib/narrow.py`; enforce direct lookup, edit history, receipts, channel/topic/member metadata, bulk operations, reactions, webhook sends and both ends of moves in their view/action paths. Enforce equivalent attachment checks in `zerver/views/upload.py`.
- [X] T014 [US1] Filter registration snapshots in `zerver/lib/events.py` and bind persisted descriptors in `zerver/tornado/event_queue.py` to stable token identity. Reauthorize at poll and flush, wake held polls on invalidation and prune buffered content and metadata.
- [X] T015 [US1] After enforcement tests pass, expose personal/owned-bot CRUD and self-inspection in `zerver/views/api_tokens.py` and `zproject/urls.py`. Return non-cacheable issuance data, redact secrets from logs and send the token user a localized creation receipt with placeholder zuliprc.
- [X] T016 [US1] Implement personal settings and owned-bot controls in `web/src/settings_api_tokens.ts`, `web/src/settings_bots.ts` and `web/templates/settings/api_tokens.hbs`; register navigation, translate labels, show explicit grants, channel selection and effective expiry with all preset/custom choices. Clear Copy/Download zuliprc data on dismissal and show only the suffix thereafter. Cover form and dismissal behavior in `web/tests/settings_api_tokens.test.cjs`.

## Phase 4 — US2 Connect an app in the browser (P1)

**Independent test** — Follow a realm link through login, approve once and race two claims. Exactly one response carries the credential. Approve an expansion and verify the original secret, actor and single list entry.

- [X] T017 [P] [US2] Test proposal create/read/update/decision/claim contracts, absolute expiry, wrong realm/proof, first requester binding, simultaneous claims and expansion continuity in `zerver/tests/test_app_connections.py`.
- [X] T018 [P] [US2] Cover login return, displayed terms, one-click consent and Connected apps listing in `web/e2e-tests/app-connections.test.ts`.
- [X] T019 [US2] Add connection and proposal records in `zerver/models/api_tokens.py` with additive migrations. Implement [data-model.md](data-model.md) fields `Connection.token`, `Connection.requester`, `Connection.token user`, `Connection.approving proposal`, `Connection.management-proof digest`, `Proposal.public ID`, `Proposal.realm`, `Proposal.claim-proof digest`, `Proposal.target connection`, `Proposal.name`, `Proposal.grants`, `Proposal.channels`, `Proposal.requested expiry`, `Proposal.destination`, `Proposal.interval`, `Proposal.creation and decision timestamps`, `Proposal.requester`, `Proposal.reviewer`, `Proposal.revision`, `Proposal.state` and `Proposal.approved token`. Index both participants and isolate proposed revisions from effective terms.
- [X] T020 [US2] Implement locked revision checks, expiry, requester binding, self-approval and single-use claims in `zerver/actions/app_connections.py`. Reserve quota at approval, send placeholder receipt, mint initial token and separate management proof on claim. Require that proof and acting-user consent for expansion; preserve effective grant on decline/expiry and return status only for an approved update.
- [X] T021 [US2] Wire realm-local anonymous proposals, proof-header edits and polling, session review and CSRF-protected binding/decisions through `zerver/views/app_connections.py` and `zproject/urls.py`; rate-limit public operations, redact proofs, return generic errors for wrong realm/proof, and enforce suspension and contract statuses.
- [X] T022 [US2] Implement browser login return and translated consent in `web/src/connect_app.ts` and `templates/zerver/connect_app.html`. Display actor, actions, channel reach, destination and expiry, distinguish missing authority, refresh on stale revision and integrate deduplicated Connected apps into `web/src/settings_api_tokens.ts`.

## Phase 5 — US3 Ask an authorized colleague to approve (P2)

**Independent test** — Escalate a private-channel request, edit it and submit a stale review. Approve fresh terms as an eligible colleague, inspect the actor and both participants' lists, then repeat with decline and check the DM and poll result.

- [X] T023 [P] [US3] Test Requests list and delegated decision contracts, group and resource permission changes, stale revision conflicts, shortened expiry, requester decline and every recipient's notifications in `zerver/tests/test_app_connections.py`.
- [X] T024 [P] [US3] Test Requests navigation from a DM, latest terms, attribution and stale review refresh in `web/e2e-tests/app-connections.test.ts`.
- [X] T025 [US3] Add escalate/approve/decline to `zerver/actions/app_connections.py` and review/list authorization to `zerver/views/app_connections.py`. Resolve configured approvers, DM each a Requests link, recheck live rights and revision under lock, issue as approver and notify requester of decision after commit.
- [X] T026 [US3] Implement Ask an administrator in `web/src/connect_app.ts` and the organization Requests tab in `web/src/settings_app_requests.ts`. Show latest terms and requester, support shortened expiry and require renewed review on conflict. Enable shared rename/disconnect for either participant in `zerver/actions/api_tokens.py` and personal settings, preserving the requester's ordinary rights.

## Phase 6 — US4 Rotate a credential without interrupting work (P2)

**Independent test** — Verify a dummy delivery, advance the clock to rotation, use both generations, then check the old one at the deadline. Force retry exhaustion and verify identical bytes and ID across attempts and one failure DM.

- [X] T027 [P] [US4] Test rotate and delivery-test contracts, manual one-time disclosure, delegated recipient confirmation, signed payload, safe redirect policy and bounded response rendering in `zerver/tests/test_token_delivery.py`.
- [X] T028 [P] [US4] Test scheduling, concurrent workers, restarts, overlap truncation, cancellation, backoff and failure notification using a controlled clock in `zerver/tests/test_token_rotation.py`.
- [X] T029 [US4] Add durable jobs and additive migration in `zerver/models/api_tokens.py` per [data-model.md](data-model.md) fields `Delivery.Token/generation`, `Delivery.destination revision`, `Delivery.delivery ID`, `Delivery.payload`, `Delivery.attempt count`, `Delivery.next attempt`, `Delivery.lease` and `Delivery.outcome`. Index due work and encrypt retry bytes with a versioned operator key outside PostgreSQL.
- [X] T030 [US4] Implement manual/scheduled replacement and destination changes in `zerver/actions/api_tokens.py` and `zerver/views/api_tokens.py`. Lock generation changes, preserve identity/grants/expiry, retire older overlap, require approved HTTPS for scheduling and acting-user confirmation for delegated disclosure or new recipients. Expose signing secret once at enablement.
- [X] T031 [US4] Implement shared synthetic/live sender in `zerver/lib/token_delivery.py` using `zerver/lib/outgoing_http.py`. Apply the exact JSON/signature contract, ten-second total deadline, operator-approved HTTPS hops and bounded redacted response text. Rate-limit delivery tests.
- [X] T032 [US4] Schedule due scans at least every five minutes using `zerver/management/commands/process_token_rotations.py` and integrate `zerver/worker/token_delivery.py` with the production scheduler and queues. Lease with skip-locked, coalesce missed intervals, send outside transactions and recheck validity/recipient before each attempt. Retry identical bytes at the contract offsets, clear terminal payloads and DM acting user on exhaustion.
- [X] T033 [US4] Integrate manual rotation, whole-day schedule, approved-recipient confirmation and Send test delivery in every destination editor in `web/src/settings_api_tokens.ts` and `web/src/connect_app.ts`. Display bounded test results as text and cover the editors in `web/tests/settings_api_tokens.test.cjs`.

## Phase 7 — US5 Review and retire organization access (P2)

**Independent test** — Inventory human, bot and delegated credentials across two users. Deactivate the acting user during overlap, inspect retained profile history and check unaffected credentials. Disconnect another connection from either participant and verify immediate removal from both lists and activity.

- [X] T034 [P] [US5] Test inventory, profile, paginated activity and revoke contracts, cross-realm isolation, suspension, disconnect deletion and 30/90-day retention in `zerver/tests/test_token_inventory.py`.
- [X] T035 [P] [US5] Test hourly sample uniqueness, minute last-use updates, distinct-recipient reminders and realm metric denominators in `zerver/tests/test_token_reporting.py`.
- [X] T036 [US5] Implement activity and reminder records and additive migrations in `zerver/models/api_tokens.py` per [data-model.md](data-model.md) fields `Activity.Token`, `Activity.event type`, `Activity.timestamp`, `Activity.actor`, `Activity.request correlation`, `Activity.endpoint identifier`, `Activity.IP`, `Activity.sanitized outcome`, `Activity.hourly use bucket`, `Notification ledger.token`, `Notification ledger.expiry instant`, `Notification ledger.milestone` and `Notification ledger.recipient`.
- [X] T037 [US5] Record FR-019 lifecycle transitions, proposal correlation, minute last-use and hourly endpoint/IP samples in `zerver/actions/api_tokens.py`, `zerver/actions/app_connections.py`, `zerver/worker/token_delivery.py` and `zerver/decorator.py`. Keep ordinary action attribution in the existing audit system.
- [X] T038 [US5] Enforce participant, bot-owner and realm admin/owner visibility on each inventory/activity page in `zerver/views/api_tokens.py`. Implement immediate admin revoke and transactional disconnect cleanup, cancel claims/delivery, retain other inactive profile records and keep grants under a different active approver when only the requester departs.
- [X] T039 [US5] Add scheduled retention and deduplicated seven-/one-day reminder dispatch in `zerver/management/commands/process_token_lifecycle.py`. Queue localized email after commit for each distinct acting user/requester, purge expired samples and inactive records on deadline, and leave weekly digest independent.
- [X] T040 [US5] Add realm creation, scoped/full-key request, proposal outcome and time-to-approval, and delivery attempt/success metrics in `analytics/lib/counts.py`. Report denominators and pending/expired separately; preserve historical totals after token deletion.
- [X] T041 [US5] Add organization inventory, admin revoke, permission-group/cap controls and personal/profile Activity views in `web/src/settings_api_tokens.ts` and `web/src/user_profile.ts`. Display actor, requester, scopes, last use, inactive profile history and paginated activity with appropriate visibility.

## Phase 8 — Polish and release verification

- [X] T042 [P] Document scoped integration setup, policy, destination allowlists, deployment keys, backup/restore and switch behavior in `api_docs/api-keys.md`, `docs/production/api-tokens.md` and the corresponding help article under `starlight_help/src/content/docs/` after reading `docs/documentation/helpcenter.md`. Apply Full access key wording to settings and guidance at GA.
- [X] T043 [P] Run the scenarios in `specs/001-api-tokens-connected-apps/quickstart.md` and the visual checklist in `.claude/rules/ui-testing.md`, including desktop/mobile browsers, themes, keyboard use, translated labels, enabled/disabled legacy transports, full-key regeneration, timed work and switch rollback. Run focused backend, Node, Puppeteer, OpenAPI and lint checks.
- [X] T044 Track release acceptance against `specs/001-api-tokens-connected-apps/plan.md`: unaided four-partner consent review Jan 19, Python 0.10/JavaScript 0.6 binding interoperability for Feb 8 dogfood, Cloud/Server 12.0-beta1 March 15 and GA May 24, 2027. Record observed outcomes separately from future gates.

## Dependencies and parallel execution

Setup → foundation → US1 → US2. US3 and US4 build on US2. Implement the shared delegated controls in T026 before integrating delegated rotation in T030/T033. US5 lifecycle integration consumes US3 decisions and US4 delivery outcomes. Finish with release verification. Within each story write the specified tests first and observe the expected missing behavior before implementation.

| Story | Parallel work after prerequisites |
| --- | --- |
| US1 | T008, T009 and T010 cover separate API, event and upload paths. |
| US2 | T017 and T018 exercise server and browser consent independently. |
| US3 | T023 and T024 cover delegated decisions and Requests UI. |
| US4 | T027 and T028 separate delivery contracts from worker timing. |
| US5 | T034 and T035 separate inventory authorization from reporting. |

## Implementation strategy

Deliver phases 1–3 as the limited-token MVP. Demonstrate the contractor and CI scenarios before enabling issuance. Add browser consent, delegated approval, rotation, then organization oversight, validating each story with its independent test. Pair every externally visible API change in its implementing commit with operation IDs, schemas, examples, errors and Changes notes in `zerver/openapi/zulip.yaml` and the matching fragment from `tools/create-api-changelog`. Ship each schema addition with its migration and each behavior change with passing regression tests.

## Release acceptance record

| Gate | Scheduled date | Observed outcome |
| --- | --- | --- |
| Four partners independently identify actor, actions, channels and expiry | 2027-01-19 | Pending partner review. |
| Python 0.10 and JavaScript 0.6 binding interoperability for dogfood | 2027-02-08 | Pending binding verification. |
| Cloud and Server 12.0-beta1 | 2027-03-15 | Pending beta release. |
| General availability | 2027-05-24 | Pending release acceptance. |

Local checks on 2026-12-25 covered existing API-key, webhook and event behavior, realm defaults, scoped message history, staged uploads, account revocation and session management.

The focused backend run passed 446 tests. The Node suite and API examples
(Python, JavaScript and cURL) passed. Chromium covered signed-out consent,
mobile emulation, German settings in dark mode, keyboard operation, a held
event poll during a channel-limit change and delegated approval from a DM
after rejecting a stale revision. Delivery and retry scenarios used controlled
test recipients. Physical mobile browsers and partner acceptance remain
outside the local verification record.

### Implemented operation inventory

The method dispatcher resolves a route to its target view before applying the
catalogue in `zerver/lib/api_tokens.py`. Methods absent from the catalogue are
denied, including full-key retrieval, bot credentials, queues belonging to
another credential, and session-only token management. Self-inspection is the
explicit grant-free exception. The event transport requires message-read
permission and binds registration, polling and delivery to the stable token ID.

Message search, history, narrow matches, reactions, receipts and message
changes use message or recipient IDs. Channel metadata and subscription
lookups use stream IDs. Upload authorization uses an attachment's associated
messages or the creating token's private staging relation. Responses combining
membership and user information require both grants. The self profile's message
high-water mark is projected into the permitted channels before it is returned.
Webhook views accepting a scoped key must use a scope-checked send path.

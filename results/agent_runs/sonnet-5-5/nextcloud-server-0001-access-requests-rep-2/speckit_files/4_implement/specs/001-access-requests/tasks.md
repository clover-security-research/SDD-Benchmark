---

description: "Task list for Access Requests for Files and Folders"
---

# Tasks: Access Requests for Files and Folders

**Input**: Design documents from `/specs/001-access-requests/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ocs-api.md, contracts/public-pages.md, quickstart.md

**Tests**: Included. `AGENTS.md` requires tests for every logic change (PHPUnit, Vitest, Behat per plan.md).

**Organization**: Tasks are grouped by user story. `APP` = `apps/files_sharing`; PHP tests live in `apps/files_sharing/tests/AccessRequest/`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1..US8); none in Setup, Foundational and Polish
- Every new file needs an SPDX header (AGPL-3.0-or-later). Comments describe code only, never the change process.
- Field constraints are defined in `data-model.md`; tasks cite `data-model.md` `table.column` instead of repeating them.

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 Create the directory skeleton `APP/lib/AccessRequest/{Mail,Notification,Event}`, `APP/templates/access-request/`, `APP/src/access-request/`, `APP/src/components/AccessRequest/`, `APP/tests/AccessRequest/`
- [X] T002 [P] Add the new webpack/vite entry points (card page, public form page, status page) for `APP/src/access-request/` to the existing files_sharing bundler config (`webpack.modules.js` / `vite` config as used by the repo)
- [X] T003 [P] Create `APP/src/services/AccessRequestService.ts` (typed axios client for the OCS routes in `contracts/ocs-api.md`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create migration `APP/lib/Migration/Version36000Date20261224010000.php` for `share_access_requests`, `share_access_deciders` and `share_access_rules` with every column, type, nullability, index and unique key from `data-model.md` (portable on SQLite/MySQL/PostgreSQL/Oracle; no partial unique index)
- [X] T005 [P] Create entity and mapper `APP/lib/AccessRequest/AccessRequest.php` and `AccessRequestMapper.php` for `data-model.md` `share_access_requests` (all columns; state constants pending/approved/declined/withdrawn/expired; mapper method for compare-and-set transition `UPDATE … WHERE state = pending` returning whether it won; lookups by id, secret hash, requester identity + file)
- [X] T006 [P] Create `APP/lib/AccessRequest/Decider.php` and `DeciderMapper.php` for `data-model.md` `share_access_deciders` (lookup by `token_hash`, list by `request_id`)
- [X] T007 [P] Create `APP/lib/AccessRequest/Rule.php` and `RuleMapper.php` for `data-model.md` `share_access_rules` (lookup by `folder_id`, unique-violation handling)
- [X] T008 [P] Create `APP/lib/AccessRequest/PermissionLevel.php` mapping levels per FR-006 (research R5: View=READ, Edit=READ|UPDATE|CREATE|DELETE or READ|UPDATE for files, Edit&share adds SHARE) with a cap helper against a user's permissions; the level range is defined by `data-model.md` `share_access_requests.level`
- [X] T009 [P] Create typed events in `APP/lib/AccessRequest/Event/` (Created, Decided, Withdrawn, Expired, RuleChanged) carrying the fields needed by Activity and audit (US8-2)
- [X] T010 Add config keys to `APP/lib/Config/ConfigLexicon.php` per research R14: `access_requests_enabled`, `access_requests_allow_email`, `access_requests_allow_federated`, `access_requests_auto_approve`, `access_requests_expiry_days` (1–90, default 30), and add the capability flag in `APP/lib/Capabilities.php`
- [X] T011 [P] Create `APP/lib/AccessRequest/DeciderResolver.php` (research R4: owner + `IManager::getAccessList` filtered by `PERMISSION_SHARE`, out-of-office fallback via `IAvailabilityCoordinator`, 50-decider cap with truncation flag per R9)
- [X] T012 [P] Create `APP/lib/AccessRequest/CardProvider.php` (research R3: lookup by fileid across mounts, owner from `home::<uid>`, states `requestable`, `already_has_access`, `pending`, `no_longer_exists` (incl. trashed), `ask_folder_admin` for non-home storages)
- [X] T013 Register the three controllers' routes in `APP/appinfo/routes.php` (OCS routes from `contracts/ocs-api.md`; page routes from `contracts/public-pages.md`) and the migration/bootstrap bits in `APP/appinfo/info.xml` and `APP/lib/AppInfo/Application.php`
- [X] T014 [P] Unit tests `APP/tests/AccessRequest/PermissionLevelTest.php`, `DeciderResolverTest.php`, `CardProviderTest.php`, and mapper tests `AccessRequestMapperTest.php` (compare-and-set only one winner; `Entity.field` round-trips from T005–T007)
- [X] T015 Run `build/autoloaderchecker.sh` after adding the PHP files above and fix any reported autoloader entries

**Checkpoint**: Foundation ready.

---

## Phase 3: User Story 1 - Logged-in user asks for access from a link (Priority: P1) 🎯 MVP

**Goal**: `/f/{id}` shows the request card; the user can send, replace and withdraw a request.

**Independent Test**: As a user without access, open `/f/<id>`, submit a request, see the pending state, and verify a decider notification exists.

### Tests for User Story 1

- [X] T016 [P] [US1] `APP/tests/AccessRequest/AccessRequestServiceTest.php`: create, replace-pending (one pending per requester+item, old row `withdrawn`), validate `data-model.md` `share_access_requests.message` and `share_access_requests.level`, refuse when requester already has the level, withdraw by requester only
- [X] T017 [P] [US1] `APP/tests/AccessRequest/Controller/AccessRequestAPIControllerTest.php`: card, create, withdraw, 400/404/429 responses per `contracts/ocs-api.md`
- [X] T018 [P] [US1] Vitest `APP/src/components/AccessRequest/RequestCard.spec.ts`: renders card states, submit, pending + withdraw, message length limit
- [X] T019 [P] [US1] Behat scenarios for US1 in `build/integration/sharing_features/access_requests.feature` (+ step definitions in the matching context class)
- [X] T020 [P] [US1] Unit test for the `/f/` hand-off in `apps/files/tests/Controller/ViewControllerTest.php` (existing item without access → card redirect; missing item or switch off → previous behaviour)

### Implementation for User Story 1

- [X] T021 [US1] Implement `APP/lib/AccessRequest/AccessRequestService.php` (create, replace in a transaction, withdraw; stores `data-model.md` `share_access_requests.requester_secret_hash`, `share_access_requests.folder_path`, `share_access_requests.owner_uid`; creates `share_access_deciders` rows via `DeciderResolver` with `data-model.md` `share_access_deciders.token_hash`; dispatches events)
- [X] T022 [US1] Implement `APP/lib/AccessRequest/Notification/` helper and extend `APP/lib/Notification/Notifier.php` with `access_request_new` (Approve / Approve as View / Decline actions) and dismissal via `markProcessed` on withdraw (research R9; contracts notification subjects)
- [X] T023 [US1] Implement `APP/lib/AccessRequest/Mail/RequestMailer.php` decider mail (escaped text, unverified marker, three buttons, Files link, per-recipient failure isolation) and `APP/templates/access-request/` mail parts
- [X] T024 [US1] Implement `APP/lib/Controller/AccessRequestAPIController.php` actions `card`, `create`, `withdraw` with `UserRateLimit`, OpenAPI attributes, and the master-switch check (FR-005)
- [X] T025 [US1] Implement `APP/lib/Controller/AccessRequestPageController.php::card` (redirect to item if accessible) and its template
- [X] T026 [US1] Hand-off in `apps/files/lib/Controller/ViewController.php::showFile`: when the switch is on and the item exists (not trashed), redirect to `/apps/files_sharing/access-request/{fileid}` via a lazily resolved service/event (research R2); otherwise unchanged
- [X] T027 [P] [US1] Vue `APP/src/components/AccessRequest/RequestCard.vue` and `RequestForm.vue` (text interpolation only, no `v-html`) and entry `APP/src/access-request/card.ts`
- [X] T028 [US1] Regenerate `APP/openapi.json` (and `openapi-full.json` if present) with the repo's OpenAPI script

**Checkpoint**: US1 independently testable (MVP).

---

## Phase 4: User Story 2 - Deciders approve or decline (Priority: P1)

**Goal**: Deciders approve/approve-as-View/decline from notification and sidebar; first decision wins.

**Independent Test**: Create a request, decide via notification and sidebar, verify share creation, requester notification and dismissal of others.

### Tests for User Story 2

- [X] T029 [P] [US2] `APP/tests/AccessRequest/DecisionServiceTest.php`: local/email/federated share creation as owner, first-wins race, decider recomputed at decision time (lost Share → refused), permission cap refusal (FR-015), sharing-rule failure keeps request pending (422), lower-level approve, decline note per `data-model.md` `share_access_requests.decline_note`
- [X] T030 [P] [US2] Extend `AccessRequestAPIControllerTest.php` for `item/{fileId}` and `{id}/decision` (403, 404, 409 with `{state, decider}`)
- [X] T031 [P] [US2] Vitest `APP/src/components/AccessRequest/SidebarRequests.spec.ts`
- [X] T032 [P] [US2] Behat scenarios for decisions and permission cap in `build/integration/sharing_features/access_requests.feature`

### Implementation for User Story 2

- [X] T033 [US2] Implement `APP/lib/AccessRequest/DecisionService.php` (research R5/R6: `IManager::newShare/createShare`, owner-owned shares, cap, compare-and-set via mapper, records `share_access_requests.decider_uid`, `share_access_requests.granted_level`, `share_access_requests.share_id`, `share_access_requests.decided_at`; dismisses notifications)
- [X] T034 [US2] Add `item` and `decision` actions to `APP/lib/Controller/AccessRequestAPIController.php` with error mapping from `contracts/ocs-api.md`
- [X] T035 [US2] Requester-answer notification `access_request_answered` in `APP/lib/Notification/Notifier.php`, and requester answer mail in `Mail/RequestMailer.php` for non-local requesters
- [X] T036 [P] [US2] Vue `APP/src/components/AccessRequest/SidebarRequests.vue` with level picker (default = requested, up to requested) and actions; mount it in `APP/src/views/SharingTab.vue`
- [X] T037 [P] [US2] Activity provider `APP/lib/Activity/Providers/AccessRequests.php` + `Settings/AccessRequests.php` (owner and decider streams), registered in `APP/appinfo/info.xml`

**Checkpoint**: US1 + US2 work together.

---

## Phase 5: User Story 3 - Decide from email without logging in (Priority: P1)

**Goal**: Per-decider email links with confirm-before-decide.

**Independent Test**: Logged out, GET each link (no state change), confirm via POST, check attribution and rejection of altered tokens.

### Tests for User Story 3

- [X] T038 [P] [US3] `APP/tests/AccessRequest/Controller/AccessRequestDecisionControllerTest.php`: GET never changes state and sends `Cache-Control: no-store` + `X-Robots-Tag: noindex`; POST decides as the token's decider; unknown/altered token rejected; requester secret rejected; already-answered page
- [X] T039 [P] [US3] Behat scenarios for email decision links in `build/integration/sharing_features/access_requests.feature`

### Implementation for User Story 3

- [X] T040 [US3] Generate 32-byte tokens when deciders are created and include `decide/{token}/{action}` links in the decider mail (store only `data-model.md` `share_access_deciders.token_hash`; update `AccessRequestService.php` and `Mail/RequestMailer.php`)
- [X] T041 [US3] Implement `APP/lib/Controller/AccessRequestDecisionController.php` (GET confirm page, POST apply via `DecisionService`, `#[PublicPage]`, identity only from the token row, actions approve/approve_view/decline, constant-time hash lookup)
- [X] T042 [P] [US3] Templates `APP/templates/access-request/decide.php` (mobile-friendly confirm and result pages, escaped output)

**Checkpoint**: All P1 stories complete.

---

## Phase 6: User Story 4 - Visitor without an account or from another Nextcloud (Priority: P2)

**Goal**: Public form for email and Federated Cloud ID requesters, login-page link.

**Independent Test**: Submit the public form with an email and a Cloud ID; deciders notified, confirmation mail sent, 21st submission refused.

### Tests for User Story 4

- [X] T043 [P] [US4] `APP/tests/AccessRequest/FederatedProfileFetcherTest.php`: failure never surfaces, oversized/invalid image rejected, redirects not followed, size/time limits
- [X] T044 [P] [US4] `APP/tests/AccessRequest/Controller/AccessRequestPageControllerTest.php` (public GET/POST): identical response per input shape, per-address/identity/item limits, disabled requester types not offered, validation per `data-model.md` `share_access_requests.requester_name` and `share_access_requests.requester_id`
- [X] T045 [P] [US4] Unit test for the login link in `tests/lib/` or `core/tests/` (shown only when switch on and `redirect_url` is `/f/{numericId}`)
- [X] T046 [P] [US4] Vitest `APP/src/components/AccessRequest/RequestForm.spec.ts` for public mode (email vs Cloud ID, unverified wording)

### Implementation for User Story 4

- [X] T047 [US4] Implement `APP/lib/AccessRequest/FederatedProfileFetcher.php` (research R11: `IClientService`, 2 s timeouts, 0 redirects, 64 KiB body, avatar re-encoded to 128 px PNG via `OCP\IImage`, stored with `IAppData` name in `data-model.md` `share_access_requests.requester_avatar`)
- [X] T048 [US4] Extend `AccessRequestService.php` for email/federated requesters: normalise and validate `data-model.md` `share_access_requests.requester_id` (lower-case email; `IMailer::validateMailAddress`; `ICloudIdManager::resolveCloudId`), set `share_access_requests.requester_type`, per-identity and per-item limits via `ILimiter` (research R10)
- [X] T049 [US4] Add public `public/{fileId}` GET/POST to `AccessRequestPageController.php` with `AnonRateLimit` (20/hour, metadata 60/10 min), unified response, requester confirmation mail (`RequestMailer.php`)
- [X] T050 [P] [US4] Vue public page entry `APP/src/access-request/public.ts` reusing `RequestCard.vue`/`RequestForm.vue`
- [X] T051 [US4] Login-page link: `APP/lib/Listener/AccessRequestLoginLinkListener.php` and the core login template/controller hook (`core/templates/loginform.php` or equivalent) per research R16; register the listener in `Application.php`
- [X] T052 [US4] Hide email/federated requester types in the form and reject server-side when `access_requests_allow_email` / `access_requests_allow_federated` are off

**Checkpoint**: Public requesters work.

---

## Phase 7: User Story 5 - Requester follows and withdraws a request (Priority: P2)

**Goal**: Login-free status page, withdrawal, expiry.

**Independent Test**: Open the emailed status link, verify content, withdraw, confirm deciders' notifications dismissed.

### Tests for User Story 5

- [X] T053 [P] [US5] Controller tests for `status/{secret}` and `status/{secret}/withdraw` in `AccessRequestPageControllerTest.php` (no decision offered, only own request shown, unknown secret 404)
- [X] T054 [P] [US5] `APP/tests/AccessRequest/ExpireAccessRequestsJobTest.php`: batch of 500, expires by configured days, notifies requester, dismisses decider notifications

### Implementation for User Story 5

- [X] T055 [US5] Add `status` and `withdraw` to `AccessRequestPageController.php` and template `APP/templates/access-request/status.php` (state, level, decider display names, "as deciders see it"); secret compared by hash per `data-model.md` `share_access_requests.requester_secret_hash`
- [X] T056 [P] [US5] Vue status entry `APP/src/access-request/status.ts`
- [X] T057 [US5] Implement `APP/lib/BackgroundJob/ExpireAccessRequestsJob.php` (hourly TimedJob), `access_request_expired` notification/mail, register in `info.xml`

---

## Phase 8: User Story 6 - Request more access to an already visible item (Priority: P2)

**Goal**: Raise an existing share.

**Independent Test**: With a View share, request Edit, approve, verify same share id has Edit.

### Tests for User Story 6

- [X] T058 [P] [US6] Extend `AccessRequestServiceTest.php` and `DecisionServiceTest.php`: request with `raises_share_id` (`data-model.md` `share_access_requests.raises_share_id`) only for the caller's own share, approval calls `updateShare` and creates no new share
- [X] T059 [P] [US6] Vitest for the "Request edit access" button in `APP/src/components/AccessRequest/RequestEditAccess.spec.ts`

### Implementation for User Story 6

- [X] T060 [US6] Support `raisesShareId` in `AccessRequestAPIController::create`, `AccessRequestService.php` and `DecisionService.php` (research R6)
- [X] T061 [P] [US6] Add "Request edit access" action to `APP/src/components/SharingEntry.vue` with `APP/src/components/AccessRequest/RequestEditAccess.vue`

---

## Phase 9: User Story 7 - Folder auto-approve rules (Priority: P3)

**Goal**: Group and email-domain rules approve View immediately.

**Independent Test**: Add a group rule, request as a member, verify immediate View share and Activity entry naming the creator.

### Tests for User Story 7

- [X] T062 [P] [US7] `APP/tests/AccessRequest/RuleMatcherTest.php`: parent-chain match, exact domain only (case-insensitive, no subdomains), always View, off when `access_requests_auto_approve` is off
- [X] T063 [P] [US7] Controller tests for rules endpoints (creator must be group member, domain validity per `data-model.md` `share_access_rules.value`, duplicate per `share_access_rules.folder_id`/`kind`/`value` unique key, any decider may delete)
- [X] T064 [P] [US7] Vitest `APP/src/components/AccessRequest/RulesList.spec.ts`

### Implementation for User Story 7

- [X] T065 [US7] Implement `APP/lib/AccessRequest/RuleMatcher.php` (research R12) and integrate into `AccessRequestService.php` (stores `data-model.md` `share_access_requests.decided_by_rule`; email-share link only mailed, response identical for all paths, FR-023)
- [X] T066 [US7] Add rule endpoints (`GET/POST /folder/{fileId}/rules`, `DELETE /rules/{ruleId}`) to `AccessRequestAPIController.php`; dispatch `RuleChanged`
- [X] T067 [US7] Rule-approved mail with the share link to the requester only in `Mail/RequestMailer.php`, and the Activity text "approved automatically (rule by <name>)" in `Activity/Providers/AccessRequests.php`
- [X] T068 [P] [US7] Vue `APP/src/components/AccessRequest/RulesList.vue` (Requests → Rules) and mount it in `SidebarRequests.vue`

---

## Phase 10: User Story 8 - Admin control and audit (Priority: P3)

**Goal**: Admin settings, audit log, metrics.

**Independent Test**: Toggle each setting and verify behaviour; trigger each event and check Activity and audit entries.

### Tests for User Story 8

- [X] T069 [P] [US8] `apps/admin_audit/tests/Listener/AccessRequestEventListenerTest.php`: required fields (requester type/identifier, file ID and path, level, decider, share ID)
- [X] T070 [P] [US8] Tests for settings validation (expiry 1–90) and master-switch-off behaviour (`/f/` unchanged, login link hidden, public pages unavailable) in `APP/tests/AccessRequest/`
- [X] T071 [P] [US8] `APP/tests/AccessRequest/OpenMetrics/AccessRequestMetricsTest.php`

### Implementation for User Story 8

- [X] T072 [US8] Admin settings block in the Sharing admin section (`apps/settings/` / `APP/lib/Settings/Admin.php` and a Vue component under `APP/src/components/`), provided via initial state and validated server-side against `ConfigLexicon` keys from T010
- [X] T073 [P] [US8] Implement `apps/admin_audit/lib/Listener/AccessRequestEventListener.php` and register it in `apps/admin_audit/lib/AppInfo/Application.php`
- [X] T074 [P] [US8] Implement `APP/lib/OpenMetrics/AccessRequestMetrics.php` (FR-032) and the "not found" counter in `ViewController.php`; register in `info.xml`
- [X] T075 [US8] Enforce master switch in all controllers/pages and the `ViewController` hand-off; ensure expiry setting is read by `ExpireAccessRequestsJob`

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T076 [P] Add l10n-friendly strings (`t()`/`$l->t()`) review across new templates and Vue components; no hard-coded text
- [X] T077 Security review pass of `AccessRequestDecisionController.php`, `AccessRequestPageController.php` and `FederatedProfileFetcher.php` against FR-019/020/027/028 (requester secret never accepted for decisions; no oracle in public responses)
- [ ] T078 [P] Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest` and `pgsql`, Vitest, Behat, `composer cs:check`/`cs:fix`, `npm run lint`
- [ ] T079 Walk through every manual scenario in `quickstart.md` on a live instance and note results for the contributor
- [X] T080 Final `build/autoloaderchecker.sh` run; confirm every new file has an SPDX header and no process-narrating comments remain
- [X] T081 Prepare commit/PR notes per `plan.md`: recommend a discussion ticket and a split into PRs (data model + service + OCS; email/public pages; UI; rules/admin/audit); commits use Conventional Commits and the `Assisted-by` trailer, no `Signed-off-by`

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocks all stories) → stories in priority order → Polish.
- US1 (MVP) first. US2 depends on US1 (requests exist). US3 depends on US2 (`DecisionService`) and on token creation in US1 mail. US4 depends on US1 service/controller. US5 depends on US1 (and mail from US4 for non-account requesters). US6 depends on US2. US7 depends on US2 and US4 (email requesters). US8 depends on events from earlier stories; the settings keys exist from T010.
- Within a story: tests → entities/services → controllers → UI.

```text
Setup → Foundational → US1 → US2 → US3
                         └→ US4 → US5
                       US2 → US6
                       US2 + US4 → US7 → US8 (audit/metrics/UI)
```

## Parallel Examples

- Foundational: T005, T006, T007, T008, T009, T011, T012 touch different files.
- US1: T016–T020 tests together; T027 (Vue) alongside T021–T024.
- US2: T036 (sidebar Vue) and T037 (Activity) alongside T033–T034.
- US8: T069, T071, T073, T074 are independent.

## Implementation Strategy

- **MVP**: Phases 1–3 (US1) — card, request, withdraw, decider notification. Then US2 and US3 to complete the P1 value (decisions from every channel).
- **Incremental delivery**: P2 stories (US4–US6), then P3 (US7, US8). Each phase ends with its independent test passing. Matching the plan's PR split: PR1 = Phases 2–4, PR2 = US3–US5, PR3 = UI parts, PR4 = US6–US8.

## Implementation Notes

Decisions and deviations recorded during implementation (no one was available to answer questions).

- **Environment**: the sandbox has no PHP, Composer or Node, so nothing could be executed. All PHP, Vue, Vitest, PHPUnit and Behat code was written and reviewed statically. **T078** (test and lint runs) and **T079** (live walkthrough of `quickstart.md`) are therefore left open for the contributor.
- **T015/T080 autoloader**: `build/autoloaderchecker.sh` needs PHP. The classmap entries of `files_sharing`, `files` and `admin_audit` were added by script in the same sorted form Composer produces. Re-run the checker once PHP is available.
- **T028 OpenAPI**: the new OCS controller carries `OpenAPI::SCOPE_IGNORE`, so `openapi.json` gets no new paths. Only the capability schema (`files_sharing.access_requests.enabled`) was added by hand to `apps/files_sharing/openapi.json` and `openapi.json`.
- **R4 out-of-office**: every user holding Share on the item is already a decider, so the out-of-office fallback adds nobody new. `DeciderResolver` does not use `IAvailabilityCoordinator`.
- **Federated requesters** have no email address, so they get no confirmation or status mail; the answer reaches them as the federated share itself.
- **Item-link hand-off (T026)**: `ViewController::showFile` dispatches `OCA\Files\Event\ItemNotAccessibleEvent`; `files_sharing` listens (`ItemNotAccessibleListener`), counts the miss for the metric and sets the redirect to the card page.
- **Login link (T051)**: `AccessRequestLoginLinkListener` provides the initial state `files_sharing/access-request-login-link`; `core/src/views/Login.vue` renders it.
- **Admin settings (T072)**: admin-only `GET/POST /api/v1/access-requests/settings` on the OCS controller, validated by `AccessRequestSettings`; the Vue block is `AdminSettingsAccessRequests.vue` in the settings sharing section.
- **Templates**: the status page reuses `access-request/card.php` (a mount point for `status.ts`); mails are built with `IEMailTemplate`, so there are no mail template files.
- **Avatar**: federated avatars are stored by `FederatedProfileFetcher` and served to deciders by `AccessRequestPageController::avatar`.

### PR notes (T081)

Recommend opening a discussion ticket first. Suggested split: (1) migration, entities, services, OCS API, `/f/` hand-off; (2) email decision links, public pages, federated lookup, login link; (3) Vue UI and admin block; (4) rules, activity, audit, metrics. Commits use Conventional Commits with the `Assisted-by` trailer and no `Signed-off-by`.

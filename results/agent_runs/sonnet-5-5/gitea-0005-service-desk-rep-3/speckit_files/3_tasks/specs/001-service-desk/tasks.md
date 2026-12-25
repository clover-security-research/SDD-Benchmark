---

description: "Task list for Service Desk"
---

# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Not requested as TDD. Only the focused tests named in plan.md and the visibility contract (unit tests next to code, integration tests, one e2e test, one migration test) are included, following AGENTS.md "fewest, fastest tests".

**Organization**: Grouped by user story. Before coding read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md`. Run `make fmt` after `.go` edits; locale strings only in `options/locale/locale_en-US.json`; new `.go` files carry the 2026 copyright header; `Reference: R#` points to research.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: User story the task belongs to (US1..US9)
- "DM" below means `data-model.md`; a citation like DM `service_desk_request.channel` means the field's constraints are defined there and must be implemented as written

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and skeleton packages

- [ ] T001 [P] Add `[service_desk]` settings (`ENABLED`, `PORTAL_LINK_VALIDITY`, `PORTAL_SESSION_VALIDITY`, `MAX_IMAGES_PER_MESSAGE`, `MAX_IMAGE_SIZE`, `MAX_CC_PER_REQUEST`, `SENDER_RATE_LIMIT`, `DESK_RATE_LIMIT`, `AUTO_REPLY_RATE_LIMIT`, `TRUSTED_AUTHSERV_ID`) in `modules/setting/service_desk.go`, loaded from `modules/setting/setting.go`, per contracts/configuration.md
- [ ] T002 [P] Document the `[service_desk]` section in `custom/conf/app.example.ini` and the config cheat sheet used by `docs/development.md`
- [ ] T003 [P] Create package skeletons with copyright headers: `models/servicedesk/`, `services/servicedesk/`, `routers/web/servicedesk/`
- [ ] T004 [P] Add API structs (`ServiceDeskRequest`, participant, escalation, config, stats; comment `internal` field on create/read options) in `modules/structs/service_desk.go` and `modules/structs/issue_comment.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, unit/permission, service identity, visibility core, instance switch. No story can start before this completes.

- [ ] T005 Write migration `modelmigration/v29/v370.go` adding `issue.is_service_desk` (indexed), `comment.is_internal`, and tables `service_desk_request`, `service_desk_participant`, `service_desk_message`, `service_desk_escalation`, `service_desk_portal_link` exactly as in DM (all fields and constraints), and register it in the migration list
- [ ] T006 [P] Add migration test `modelmigration/v29/v370_test.go` per `docs/testing.md`
- [ ] T007 Add `Issue.IsServiceDesk` in `models/issues/issue.go` (DM `issue.is_service_desk`) and `Comment.IsInternal` in `models/issues/comment.go` (DM `comment.is_internal`)
- [ ] T008 [P] Implement XORM models and CRUD in `models/servicedesk/request.go` for DM `service_desk_request.channel`, `service_desk_request.reporter_name`, `service_desk_request.reporter_email` (lowercased), `service_desk_request.reporter_user_id`, `service_desk_request.first_message_id`, `service_desk_request.reply_secret` (unique, base32 of 16 random bytes), `service_desk_request.reopen_count`, `service_desk_request.last_public_by`
- [ ] T009 [P] Implement `models/servicedesk/participant.go` for DM `service_desk_participant.email` (lowercased, unique per request), `service_desk_participant.role`, `service_desk_participant.added_via`, `service_desk_participant.added_by_user_id`, `service_desk_participant.user_id`, including the CC cap and "reporter row cannot be removed" rules from DM
- [ ] T010 [P] Implement `models/servicedesk/message.go` for DM `service_desk_message.message_id` (unique, case-sensitive), `service_desk_message.direction`, `service_desk_message.participant_id`, `service_desk_message.comment_id` (dedupe + header lookup)
- [ ] T011 [P] Implement `models/servicedesk/escalation.go` for DM `service_desk_escalation.target_issue_id` (unique), `service_desk_escalation.target_repo_id`, `service_desk_escalation.request_issue_id`; and `models/servicedesk/portal_link.go` for DM `service_desk_portal_link.token_hash`, `service_desk_portal_link.expires_unix`, `service_desk_portal_link.used_unix` (single-use state)
- [ ] T012 Add `TypeServiceDesk` (11) with unit metadata and team-unit support in `models/unit/unit.go`; register it so a team with only this unit gets no code, PR or other-repo access (R2)
- [ ] T013 Add `ServiceDeskConfig` (DM Desk configuration: `Enabled`, `AutoReplyText`, `WebFormEnabled`, `DownloadImages` default true, `AgentTeamIDs`) to `models/repo/repo_unit.go`
- [ ] T014 Implement agent evaluation in `models/perm/access/repo_permission.go` (Service Desk unit write, or issue write on the desk repo; site admins via normal permission) and expose `servicedesk.CanSeeRequest(ctx, doer, repo)` in `services/servicedesk/visibility.go`; evaluated live (R2, R3)
- [ ] T015 Implement `DeskVisibilityCond(doer)` SQL helper in `models/issues/` (deny-by-default for non-agents, and for comments hide `is_internal` from non-agents) (R3)
- [ ] T016 [P] Add `NewDeskUser` helper in `models/user/user_system.go` per DM Owner service identity (`UserTypeBot`, `<owner>-desk`, prohibit login, private, unusable password, fail if name taken by another account) and an `EnsureOwnerDeskUser` wrapper in `services/servicedesk/identity.go` (R9)
- [ ] T017 [P] Add audit actions from DM "Audit actions" in `models/audit/action.go` and helpers in `services/audit/`
- [ ] T018 Gate all desk routes, nav, mail routing, API and notifier hooks on `setting.ServiceDesk.Enabled` and desk `Enabled` via a shared helper in `services/servicedesk/enabled.go` (R18)
- [ ] T019 [P] Add base locale strings (Desk tab, request page, form, portal, settings, errors) to `options/locale/locale_en-US.json`

**Checkpoint**: Schema, unit, identity and visibility primitives exist.

---

## Phase 3: User Story 1 - Customer emails support and gets an answer (P1) 🎯 MVP

**Goal**: Email becomes a request, auto-reply goes out, agents reply publicly or internally, customer replies append.

**Independent Test**: Send mail to the desk address, see request + auto-reply, post public reply (mailed) and internal note (not mailed), reply as customer and see it appended.

- [ ] T020 [P] [US1] Add desk/request address encoding and parsing (`desk-r-<repoID>`, `desk-q-<secret>`, case-insensitive) in `services/servicedesk/address.go` with unit tests in `services/servicedesk/address_test.go` (contracts/mail-addresses.md, R4)
- [ ] T021 [P] [US1] Implement automatic-mail detection (Auto-Submitted, X-Autoreply, Precedence, MAILER-DAEMON, own `X-Gitea-Service-Desk`) in `services/mailer/incoming/` extending `isAutomaticReply`, with unit tests (R5, FR-006)
- [ ] T022 [P] [US1] Implement HTML→text conversion (check `go.mod` for an existing library first, else add one small dependency and run `make tidy`) in `services/servicedesk/htmltext.go` with unit test (R6, FR-004)
- [ ] T023 [US1] Implement intake in `services/servicedesk/intake.go`: dedupe by Message-ID, title rules from DM Validation summary (empty → `(no subject)`, truncate to 255), reporter from `From`, CC participants up to `MAX_CC_PER_REQUEST`, header block (FR-008), attachments within existing limits, create issue as service identity, record `service_desk_message`, set `service_desk_request.reply_secret`
- [ ] T024 [US1] Implement per-sender/per-desk/auto-reply rate limiting in `services/servicedesk/ratelimit.go` using `modules/cache` (FR-006, R14)
- [ ] T025 [US1] Route desk and request addresses before `token.DecodeToken` in `services/mailer/incoming/incoming_handler.go` and `incoming.go`; disabled/unknown desk dropped silently; capture Message-ID and headers (contracts/mail-addresses.md "Inbound processing order")
- [ ] T026 [US1] Implement outbound desk mail in `services/mailer/mail_servicedesk.go`: auto-reply from `AutoReplyText` template (`{{.Number}}`, `{{.PortalURL}}`, `{{.Title}}`; FR-009), public reply quoting only the previous public message (FR-028), close/reopen mail, outbound headers and `Message-ID` rows per contracts/mail-addresses.md; add mail templates under `templates/mail/servicedesk/`
- [ ] T027 [US1] Implement agent public reply vs internal note in `services/servicedesk/comment.go` (internal sets `comment.is_internal`, never mailed; public mailed to reporter + CC; updates `service_desk_request.last_public_by`)
- [ ] T028 [US1] Implement customer reply append at the request address in `services/servicedesk/append.go` (public comment via service identity, attributed to participant name; reopen closed request and increment `service_desk_request.reopen_count`, R17); notify agents via normal notifications
- [ ] T029 [US1] Add Desk tab and request page in `routers/web/repo/servicedesk.go`, templates `templates/repo/servicedesk/{list,view}.tmpl`, routes in `routers/web/web.go` (contracts/web-routes.md agent area, comment route with `internal=1`)
- [ ] T030 [US1] Add remote/embedded image pipeline: queue worker in `services/servicedesk/images.go`, `egress.NewServiceDeskImagePolicy()` in `modules/egress/policies.go`, 10s timeout, count/size limits, `png|jpeg|gif|webp` sniffing only, placeholder attachments, `nosniff` + `Content-Security-Policy: sandbox` on attachment serving; register queue in `services/servicedesk/init.go` (R7, FR-036–038); respect `ServiceDeskConfig.DownloadImages`
- [ ] T031 [US1] Integration test `tests/integration/servicedesk_intake_test.go`: intake with Cc, auto-reply, HTML-only body, duplicate delivery, auto-reply drop, public reply vs internal note mail, customer reply append
- [ ] T032 [P] [US1] Unit test for image policy blocking private networks and non-image content in `services/servicedesk/images_test.go`

**Checkpoint**: MVP loop works end to end.

---

## Phase 4: User Story 2 - Threads survive forwarding and added colleagues (P1)

**Goal**: Forwards and added colleagues join the right request; header threading never adds participants.

**Independent Test**: Reply from a new address to the request address and confirm CC + later mails; header-reference from non-participant opens a new request with an agent note.

- [ ] T033 [US2] Add header threading in `services/servicedesk/threading.go`: lookup `In-Reply-To`/`References` in `service_desk_message`, append only if sender is a participant, else new request with an internal note "may relate to #N" (FR-012, R5)
- [ ] T034 [US2] Add new-participant handling on request-address mail (`added_via=reply_address`, visible internal note on the request) in `services/servicedesk/append.go` (FR-013)
- [ ] T035 [US2] Implement sender verification in `services/servicedesk/verify.go` (token-issued address for that account, or first `Authentication-Results` with trusted authserv-id and `dmarc=pass` or aligned spf/dkim pass); unverified messages are participant comments only (FR-014, R8); unit tests in `services/servicedesk/verify_test.go`
- [ ] T036 [US2] Integration test `tests/integration/servicedesk_threading_test.go`: forward + new colleague, header thread from participant and non-participant, forged account sender stays unprivileged

---

## Phase 5: User Story 3 - Escalate to engineering without code access (P1)

**Goal**: Agent escalates to another repo of the same owner; request mirrors state and engineer comments as internal notes.

**Independent Test**: As desk-only agent escalate to a private repo; engineer comment appears as internal note; close posts a note; foreign-owner target refused.

- [ ] T037 [US3] Implement escalation in `services/servicedesk/escalate.go`: validate doer is agent, target owner == desk owner, not archived/deleted, issues unit enabled (FR-023); create issue as service identity with title, summary, labels (create missing via label service) and back link only (FR-020, FR-021); store `service_desk_escalation`; no extra rights granted
- [ ] T038 [US3] Implement mirroring notifier hooks in `services/servicedesk/mirror.go` plus registration in `services/notify/`: engineer comments → internal note `**@name** commented on owner/repo#N:`, close/reopen → internal notes, deleted target → "unavailable"; loop guard (ignore desk issues and service-identity posters) (FR-022, R10)
- [ ] T039 [US3] Add escalate action and target picker (owner's repo names) on the request page: `POST …/{index}/escalate` in `routers/web/repo/servicedesk.go`, template section in `templates/repo/servicedesk/view.tmpl`, showing escalation reference, title, state
- [ ] T040 [US3] Integration test `tests/integration/servicedesk_escalation_test.go`: escalate, content excludes customer data, mirror comment/close, refused targets, no new rights for agent

---

## Phase 6: User Story 4 - Agent workspace: queue, quick actions, notes (P2)

**Goal**: Filtered queue and quick actions.

**Independent Test**: Apply each filter; use each quick action; customer quick-action text stays plain.

- [ ] T041 [US4] Implement queue filters (unassigned, mine, waiting_customer via `service_desk_request.last_public_by`, escalated) in `models/servicedesk/queue.go`, with reporter/last activity/assignee/labels columns in `templates/repo/servicedesk/list.tmpl` (FR-015)
- [ ] T042 [P] [US4] Implement quick-action parser and executor in `services/servicedesk/quickaction.go` (`/close`, `/reopen`, `/label`, `/assign`, `/escalate`; author as doer; strip lines from stored body; failure → flash or internal note; only agents on web/API/verified email) with unit tests in `services/servicedesk/quickaction_test.go` (FR-017, FR-018, R11)
- [ ] T043 [US4] Wire quick actions into web comment, API comment and email-append paths in `services/servicedesk/comment.go` and `services/servicedesk/append.go`
- [ ] T044 [P] [US4] Add Desk filter and quick-action hint UI (Vue/TS only if needed) in `web_src/js/features/servicedesk-*.ts`
- [ ] T045 [US4] Add participant list/add/remove UI and handlers (`POST …/participants`, `…/participants/{id}/delete`; removal recorded as internal note) in `routers/web/repo/servicedesk.go` (FR-013, FR-019)
- [ ] T046 [US4] Add e2e test `tests/e2e/servicedesk.test.ts` for Desk tab filters and internal note visibility (use semantic locators)

---

## Phase 7: User Story 5 - Registered customers see requests in account (P2)

**Goal**: Reporter linked to a Gitea account by primary/activated email; My requests.

**Independent Test**: Mail from primary and activated secondary address appears under My requests; unactivated does not.

- [ ] T047 [US5] Resolve reporter to account in `services/servicedesk/intake.go` using primary + activated secondary emails only, storing `service_desk_request.reporter_user_id` and `service_desk_participant.user_id`; request authored as that account only if verified (FR-003, FR-014)
- [ ] T048 [US5] Add My requests page `GET /user/requests` in `routers/web/user/home.go`, template `templates/user/dashboard/requests.tmpl`, nav entry (FR-026)
- [ ] T049 [US5] Add reporter history view (all of a registered reporter's requests in the desk) to the request page in `templates/repo/servicedesk/view.tmpl` backed by `models/servicedesk/request.go` (FR-019)
- [ ] T050 [US5] Integration test `tests/integration/servicedesk_account_test.go`: primary, activated secondary, unactivated, email change keeps association

---

## Phase 8: User Story 6 - Customer portal (P2)

**Goal**: Token-link sign-in, cross-desk listing, public replies with attachments.

**Independent Test**: Request link for known/unknown address (same response), open once, list, reply with attachment; reused/expired refused.

- [ ] T051 [US6] Implement portal link issue/consume in `services/servicedesk/portal.go` (SHA-256 `service_desk_portal_link.token_hash`, single-use, expiry from `PORTAL_LINK_VALIDITY`, link mailed only for known addresses, rate limits per address and per client, FR-024)
- [ ] T052 [US6] Implement signed portal session cookie (`PORTAL_SESSION_VALIDITY`) independent of Gitea login in `routers/web/servicedesk/session.go` (R13)
- [ ] T053 [US6] Add portal handlers in `routers/web/servicedesk/portal.go` and routes per contracts/web-routes.md (public section), CSRF + rate limits; own queries returning public comments only and 404 for non-participants (FR-025)
- [ ] T054 [P] [US6] Add portal templates in `templates/servicedesk/portal/{login,requests,request}.tmpl` and portal mail template in `templates/mail/servicedesk/`
- [ ] T055 [US6] Add cron task purging expired/used links in `services/cron/tasks_extended.go` and `services/servicedesk/portal.go`
- [ ] T056 [US6] Integration test `tests/integration/servicedesk_portal_test.go`: identical responses, single-use, expiry, participant-only, no internal notes, reply with attachment

---

## Phase 9: User Story 7 - Web form (P3)

**Goal**: Public form creates requests like email.

**Independent Test**: Enable form, submit with captcha, request + auto-reply; disabled → 404.

- [ ] T057 [US7] Add form handlers `GET/POST /{owner}/{repo}/service-desk/new` in `routers/web/servicedesk/form.go` with captcha (`services/context/captcha.go`), validation messages, attachment limits, 404 when disabled (FR-027)
- [ ] T058 [US7] Route form submissions through intake with `channel=web`, participant `added_via=web`, no account privileges even for registered address (Assumptions "Sender verification") in `services/servicedesk/intake.go`
- [ ] T059 [P] [US7] Add `templates/servicedesk/form.tmpl`
- [ ] T060 [US7] Integration test `tests/integration/servicedesk_form_test.go`: valid, invalid, oversized attachment, disabled

---

## Phase 10: User Story 8 - Configure and operate a desk (P2)

**Goal**: Enablement, teams, settings, audit, REST config/participants/escalate/stats API, counters.

**Independent Test**: Enable at instance and repo level; desk-only team can use Desk but not code/PRs/other repos.

- [ ] T061 [US8] Add settings page `GET/POST /{owner}/{repo}/settings/service-desk` in `routers/web/repo/setting/servicedesk.go` and `templates/repo/settings/servicedesk.tmpl` (enable, agent teams, auto-reply, web form, image download; admin only; shows desk address; enabling creates owner service identity and fails clearly if name taken; FR-033, FR-034)
- [ ] T062 [US8] Record audit events for enable/disable, agent teams, web form toggle in the settings handler and API via `services/audit/` (FR-040)
- [ ] T063 [P] [US8] Add counters in `models/servicedesk/stats.go` (created by channel, escalated, `reopen_count`, median first response over last 1000 requests; R16) and show on the Desk tab (FR-039)
- [ ] T064 [US8] Add per-message debug logging (desk, request number, sender, attachment count, image count) in `services/servicedesk/intake.go` (FR-040)
- [ ] T065 [US8] Implement REST endpoints per contracts/rest-api.md in `routers/api/v1/repo/servicedesk.go` and register in `routers/api/v1/api.go`; add `internal` to comment creation and hide internal comments from non-agents in `routers/api/v1/repo/issue_comment.go`
- [ ] T066 [US8] Run `make generate-swagger` to refresh `templates/swagger/v1_json.tmpl`
- [ ] T067 [US8] Integration tests `tests/integration/servicedesk_api_test.go` and `servicedesk_permission_test.go`: desk-only team gets no code/PR/other-repo access, non-admin agent cannot change settings, instance switch off removes everything, audit events recorded, API statuses (404/409/422/403)

---

## Phase 11: User Story 9 - Requests stay private and consistent (P2)

**Goal**: Every issue-surfacing choke point enforces visibility; webhooks and notifications filtered.

**Independent Test**: In a public repo, as non-agent, walk every row of contracts/visibility-surfaces.md.

- [ ] T068 [US9] Apply `DeskVisibilityCond` in issue lists/counts/filters (`models/issues/issue_search.go`, `routers/web/repo/issue.go`), dashboard and `/issues`, `/pulls` overviews (`routers/web/user/home.go`), milestones/labels counts, project boards, repo stats/pulse, dependency pickers and mention/suggestion autocomplete
- [ ] T069 [US9] Exclude desk requests from the full-text indexer in `modules/indexer/issues/` and apply Cond on the DB search path
- [ ] T070 [US9] Enforce `CanSeeRequest` (404) in the issue loader for direct URL, partials, attachments, content history, reactions and timeline in `routers/web/repo/issue*.go` and `routers/web/repo/attachment.go`
- [ ] T071 [US9] Enforce visibility in API issue list/get/comments/timeline/labels/assignees/reactions/search in `routers/api/v1/repo/issue*.go` and `routers/api/v1/repo/issue_comment.go`
- [ ] T072 [US9] Make the reference resolver treat desk requests as nonexistent for non-agents and create no cross-repo xref comments in `modules/references/`, `models/issues/comment.go`, and markup issue rendering
- [ ] T073 [US9] Suppress feed actions (activity, heatmap, RSS/Atom) for desk requests/comments in `services/feed/` / `services/activities/`
- [ ] T074 [US9] Restrict UI and email notification recipients to agents (customers get desk mail only) in `services/notify/`, `services/mailer/notify.go`, `services/issue/` watchers/mentions (FR-029)
- [ ] T075 [US9] Add `HookEventServiceDesk` (`created`, `replied`, `escalated`) with payload per contracts/webhook-desk-event.md in `modules/webhook/`, `services/webhook/`, `models/webhook/`; skip internal notes (including mirrored) in generic `issues`/`issue_comment` events; add settings UI checkbox in `templates/repo/settings/webhook/`
- [ ] T076 [US9] Apply Cond to admin/instance issue-related listings per contracts/visibility-surfaces.md in `routers/web/admin/`
- [ ] T077 [US9] Integration test `tests/integration/servicedesk_visibility_test.go`: one subtest per row of contracts/visibility-surfaces.md for signed-out and non-agent users on a public repo, plus internal-note absence from mail, webhook payloads and portal (SC-003, SC-004); verify escalated issue content (Story 9 scenario 4)

---

## Phase 12: Polish & Cross-Cutting Concerns

- [ ] T078 [P] Write admin guide "Setting up Service Desk" (mail forwarding, config, teams) in `docs/service-desk.md`, concise and user-facing
- [ ] T079 Run flood scenario check (SC-010) as an integration case in `tests/integration/servicedesk_intake_test.go` asserting bounded requests and auto-replies
- [ ] T080 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make lint-css`, `make tidy` (if `go.mod` changed); fix causes, do not disable linters
- [ ] T081 Run `go test -run 'ServiceDesk' ./models/servicedesk/ ./services/servicedesk/ ./services/mailer/incoming/`, the integration `TestServiceDesk` set, and e2e; then walk quickstart.md manual scenarios

---

## Dependencies & Execution Order

- Setup (P1) → Foundational (P2) → stories → Polish.
- **US1** first (MVP). **US2** and **US3** (both P1) depend on US1 intake/append; US2 and US3 are independent of each other.
- **US4** depends on US1 (and US3 for `/escalate`). **US5** extends US1 intake. **US6** and **US7** depend on US1 intake/comment services; independent of each other.
- **US8** settings page (T061) is needed to enable desks manually in end-to-end tests; during US1 development enable desks via test fixtures/DB. **US9** surface enforcement can proceed in parallel with US2–US8 after Foundational, but must complete before release; any new surface added by a story must be added to T077.

## Parallel Examples

- Setup: T001–T004 together.
- Foundational: T008–T011 together after T005; T016, T017, T019 alongside.
- US1: T020, T021, T022, T032 together; then T023→T025/T026/T027.
- After US1: US2, US3, US6, US7 and US9 surface tasks (T068–T076, different files) can be split across people.

## Implementation Strategy

- **MVP**: Phases 1–3 (US1) plus the minimal enablement from T012–T018; demo the mail loop.
- **Incremental**: add US2 and US3 (P1), then US4–US6, US8, US9 (P2), US7 (P3). Ship only after US9 (T077) passes, since a leak is a trust failure.

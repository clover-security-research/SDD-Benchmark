---

description: "Task list for Gitea Service Desk"
---

# Tasks: Gitea Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) and SC-003/SC-004/SC-005 require integration tests, a visibility-surface matrix and one e2e test. Per `AGENTS.md` they are kept few and fast and extend existing tests where possible (`docs/testing.md`).

**Organization**: Tasks are grouped by user story. Story phases are ordered by priority (P1, then P2, then P3), so US7 and US9 (P3) come after US8 (P2).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US9)
- All paths are relative to the repository root. `data-model.md` is `specs/001-service-desk/data-model.md`.

## Conventions for every task

- Before touching an area, read `docs/guidelines-backend.md` (Go), `docs/guidelines-frontend.md` (TS, CSS, Vue, templates), `docs/testing.md` (tests) and `docs/development.md` (config, migrations).
- Go: add the current year to the copyright header of new `.go` files, run `make fmt` after edits and `make lint-go` before finishing. Templates: `make lint-templates`. TS/CSS: `make lint-js` / `make lint-css`.
- Locale strings go only in `options/locale/locale_en-US.json`.
- Run single tests with `go test -run '^TestName$' ./modulepath/`.
- Every new surface that reads issues or comments uses the default-deny filters from Phase 2. Never add an opt-in on mail, notification, feed, webhook or quoting paths.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeletons, config and unit registration

- [X] T001 Add the `[service.desk]` settings (`ENABLED` default false, `PORTAL_LINK_TTL` default 168h, `MAX_REMOTE_IMAGES` default 20, `MAX_REMOTE_IMAGE_SIZE` default 5 MiB written as `5 * 1024 * 1024`, `AUTH_RESULTS_SERVER_ID` default the `[email.incoming]` host) in `modules/setting/service_desk.go`, load it from the settings loader, and document the keys in `custom/conf/app.example.ini`
- [X] T002 [P] Add `TypeServiceDesk` (11) to `models/unit/unit.go`, register it in `AllRepoUnitTypes` but not in any default unit list, with name/description/perm strings in `options/locale/locale_en-US.json`
- [X] T003 [P] Add `ServiceDeskConfig` (`AgentTeamIDs`, `AckTemplate`, `WebFormEnabled`, `ImageDownload` default true, `EscalationTargetIDs`) with `FromDB`/`ToDB` and a `ServiceDeskConfig()` accessor in `models/repo/repo_unit.go`, following `data-model.md` `ServiceDeskConfig`
- [X] T004 [P] Add API structs `DeskRequest`, `DeskParticipant`, `DeskConfig`, `DeskEscalateOption`, `DeskAddParticipantOption` in `modules/structs/desk.go` per `contracts/rest-api.md`
- [X] T005 [P] Create empty package files with copyright headers: `models/desk/desk.go`, `services/desk/request.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, default-deny visibility, mail tokens, desk bot and agent check that every story relies on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Add migration 370 in `modelmigration/migrations.go` with a `v1_29` package file creating `desk_request`, `desk_participant`, `desk_escalation`, `desk_message_ref`, `desk_portal_token`, `desk_stat`, `desk_first_response`, `desk_comment_author` and the columns `issue.is_desk_request` (index `(repo_id, is_desk_request)`) and `comment.is_internal`, as laid out in `data-model.md`
- [X] T007 Add `IsDeskRequest` to the issue model and `IsInternal` to the comment model in `models/issues/issue.go` and `models/issues/comment.go`
- [X] T008 [P] Create `DeskRequest` in `models/desk/request.go` per `data-model.md` `desk_request.reporter_name`, `desk_request.reporter_email` (stored lower-cased), `desk_request.reporter_user_id`, `desk_request.source` (`email` or `web`), `desk_request.first_message_id` and `desk_request.reply_secret` (random, never shown), with create-with-issue-in-one-transaction and lookup helpers
- [X] T009 [P] Create `Participant` in `models/desk/participant.go` per `data-model.md` `desk_participant.email` (unique per `(request_id, email)`, lower-cased), `desk_participant.role`, `desk_participant.added_via` and `desk_participant.from_comment_id`, with an upsert that keeps the strongest existing role
- [X] T010 [P] Create `MessageRef` in `models/desk/message_ref.go` per `data-model.md` `desk_message_ref.message_id` (unique) and `desk_message_ref.request_id`
- [X] T011 [P] Create `Escalation` in `models/desk/escalation.go` per `data-model.md` `desk_escalation.target_issue_id` (indexed) and `desk_escalation.created_by_id`
- [X] T012 [P] Create `PortalToken` in `models/desk/portal_token.go` per `data-model.md` `desk_portal_token.token_hash` (SHA-256 hex, unique), `desk_portal_token.kind` (`link` or `session`), `desk_portal_token.expires_unix` and `desk_portal_token.used_unix`, plus an expired-row cleanup function
- [X] T013 [P] Create `Stat`, `FirstResponse` and `CommentAuthor` models in `models/desk/stat.go` and `models/desk/comment_author.go` per `data-model.md` `desk_stat.repo_id`, `desk_first_response.request_id` and `desk_comment_author.comment_id`
- [X] T014 Implement default-deny filters: `IssuesOptions` excludes `is_desk_request` issues unless an explicit agent option is set (`models/issues/issue_search.go`), `FindCommentsOptions` and comment loaders exclude `is_internal` unless an explicit agent-view option is set (`models/issues/comment.go`, `comment_list.go`)
- [X] T015 [P] Apply the same default-deny to `issue_user`/dashboard queries in `models/issues/issue_user.go`, to activity/feed actions in `models/activities/` (action listing and `NotifyWatchers` targets), and to notification creation in `models/activities/notification.go`
- [X] T016 [P] Add `is_desk_request` as an indexer field and exclude desk issues from general search results in `modules/indexer/issues/` (internal, db, bleve, elasticsearch, meilisearch backends and `indexer.go` data model)
- [X] T017 [P] Make cross-reference rendering and issue/comment API converters skip desk requests and internal notes for non-agents in `services/convert/issue.go`, `services/convert/issue_comment.go` and `models/issues/issue_xref.go`
- [X] T018 Implement `CanViewRequest`, `IsAgent` (members of teams with write on the Service Desk unit, or anyone with write on the issues unit, FR-017), `IsEntitledToIssue` and the shared agent-view option helpers in `services/desk/visibility.go` and `services/desk/agent.go`
- [X] T019 Make direct `/{owner}/{repo}/issues/{index}` views and issue API endpoints return 404 for desk requests to non-entitled viewers in `routers/web/repo/issue_view.go`, `routers/web/repo/issue.go` and `routers/api/v1/repo/issue.go` (use `services/desk/visibility.go`)
- [X] T020 Add two non-user-bound handler types to `services/mailer/token/token.go`: desk token (repo ID + MAC) and request token (request ID + HMAC over ID and `desk_request.reply_secret`), key derived from `setting.SecretKey`; add encode/verify helpers in `services/desk/address.go`
- [X] T021 Implement the per-owner desk bot (`<owner>-desk`, non-interactive, login disabled, no password, no team membership, clear error when the name is taken) in `services/desk/bot.go`
- [X] T022 Add desk-aware outbound helpers in `services/mailer/mail_desk.go`: desk `From` display name, request-specific `Reply-To`, random `Message-ID` recorded as `desk_message_ref`, `In-Reply-To`/`References` from recorded IDs, `Auto-Submitted` support (contracts/email-addresses.md "Outbound headers")
- [X] T023 Add route registration scaffolding that returns 404 when `setting.ServiceDesk.Enabled` is false or the repo lacks the unit: `routers/web/repo/desk/desk.go` with a `reqDeskAgent` middleware, wired in `routers/web/web.go`
- [X] T024 [P] Unit tests for token encode/verify (tampering, wrong secret, hyphenated names) in `services/desk/address_test.go`, and for the default-deny filters in `models/issues/issue_desk_test.go` with fixtures in `models/fixtures/` (extend existing fixtures where possible)

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - A customer emails support and gets a tracked request (Priority: P1) 🎯 MVP

**Goal**: A message to the desk address becomes a request with participants, attachments and an acknowledgement.

**Independent Test**: Enable a desk, send an email with `Cc` and an attachment to the desk address, and verify the request, the participants and the acknowledgements.

### Tests for User Story 1

- [X] T025 [P] [US1] Unit tests for `Authentication-Results` evaluation (topmost header only, wrong server ID, dmarc/dkim/spf alignment, missing header) in `services/desk/intake_mail_test.go`
- [X] T026 [P] [US1] Integration test for intake (new sender, Cc participants, auto-reply dropped, HTML-only with inline image, registered sender verified vs unverified) in `tests/integration/desk_intake_test.go`, reusing the helpers of `tests/integration/incoming_email_test.go`

### Implementation for User Story 1

- [X] T027 [P] [US1] Implement sender authentication from `Authentication-Results` (R-06) in `services/desk/auth_results.go`
- [X] T028 [P] [US1] Implement HTML to text conversion with `Necoro/html2text` and `cid:` inline image mapping (R-10) in `services/desk/html.go`
- [X] T029 [US1] Implement `CreateRequest` (issue with `is_desk_request`, `desk_request` row, reporter participant, capped CC participants per `data-model.md` Validation summary, attachments under existing limits with a note for dropped ones, author per FR-003, issue body holds message text only per R-08) in `services/desk/request.go`
- [X] T030 [US1] Implement mail intake mapping (auto-reply detection, recipient token lookup, sender authentication, subject/body/attachments, debug log line per FR-042) in `services/desk/intake_mail.go`
- [X] T031 [US1] Add the desk branch to the incoming-mail handler (token found → `services/desk`, otherwise the existing user-token path; disabled/deleted desk dropped silently) in `services/mailer/incoming/incoming_handler.go` and `incoming.go`
- [X] T032 [US1] Implement the acknowledgement (default or admin template, request number and portal link, `Auto-Submitted`, skip automated senders, per-address-per-window cap with cache counters R-12) in `services/desk/notify.go` and `templates/mail/desk/ack.tmpl`
- [X] T033 [P] [US1] Implement async remote image fetching through a dedicated `modules/egress` policy that always blocks private/loopback/link-local, 10 s timeout, count and size limits, content sniffing, placeholder attachment with URL and status only (R-09) in `services/desk/images.go`, with a queue registered in `services/desk/desk.go` and `routers/init.go`
- [X] T034 [P] [US1] Unit test the image fetcher (internal IP refused, non-image yields placeholder, size limit) in `services/desk/images_test.go`

**Checkpoint**: Email intake works end to end and can be tested alone.

---

## Phase 4: User Story 2 - Agents work the queue with public replies and internal notes (Priority: P1)

**Goal**: Agents list, filter, reply publicly, write internal notes and use quick actions.

**Independent Test**: As an agent: assign, post an internal note, post a public reply, use `/label`, `/assign`, `/close`; the reply is emailed to the reporter and CC, the note is not.

### Tests for User Story 2

- [X] T035 [P] [US2] Unit tests for quick-action parsing (own line only, agent-only, rights checked, applied after save) in `services/desk/agent_test.go`
- [X] T036 [P] [US2] Integration test for reply, note, filters and quick actions (note never emailed, customer slash commands stay text) in `tests/integration/desk_agent_test.go`

### Implementation for User Story 2

- [X] T037 [US2] Implement queue listing with filters `unassigned`, `mine`, `waiting` (last public message from an agent), `escalated`, paginated, in `services/desk/queue.go` and `models/desk/queue.go`
- [X] T038 [US2] Implement public reply and internal note creation (`is_internal`, agent-view option, desk permission checks R-03) in `services/desk/agent.go`
- [X] T039 [US2] Implement quick actions `/close`, `/reopen`, `/label`, `/assign`, `/escalate` parsing and post-save application as the author in `services/desk/quick_actions.go` (non-agents never run them; `/escalate` delegates to the US4 function once available and reports it as unavailable until then)
- [X] T040 [US2] Implement public-reply emails to reporter and CC participants (public content only, previous public message quoted, close/reopen mails per FR-030) in `services/desk/notify.go` and `templates/mail/desk/reply.tmpl`
- [X] T041 [US2] Notification rules: watchers get new requests and replies, internal notes notify only agents (FR-031) in `services/desk/notify.go` and `services/notify/` call sites
- [X] T042 [P] [US2] Add the Desk tab handlers: queue, request view, reply/note POST in `routers/web/repo/desk/queue.go` and `routers/web/repo/desk/request.go`
- [X] T043 [P] [US2] Add templates `templates/repo/desk/queue.tmpl`, `templates/repo/desk/request.tmpl` and the **Desk** header tab in `templates/repo/header.tmpl` (reporter, last activity, assignee, labels, participants, internal-note styling); strings in `options/locale/locale_en-US.json`
- [X] T044 [P] [US2] Add the internal-note toggle and quick-action hint in `web_src/js/features/repo-desk.ts` and register it in `web_src/js/index.ts`; Vitest test in `web_src/js/features/repo-desk.test.ts`
- [X] T045 [US2] Add the "history of a person" view across desks the agent serves (FR-016) in `routers/web/repo/desk/people.go` and `templates/repo/desk/people.tmpl`

**Checkpoint**: US1 and US2 give a working intake and answer loop.

---

## Phase 5: User Story 3 - Email threads survive replies, forwarding and added colleagues (Priority: P1)

**Goal**: Replies land in the right request and forwarded colleagues join the thread, with proof of membership.

**Independent Test**: Send a reply to the request reply address, a reply to the desk address with a recorded thread reference, and a reply from a new colleague; all append to the same request.

### Tests for User Story 3

- [X] T046 [P] [US3] Integration test for threading: reply address, recorded `In-Reply-To`, forwarded colleague added, guessed request number discloses nothing and adds nobody, reply on a closed request reopens (counts a customer reopen) in `tests/integration/desk_threading_test.go`

### Implementation for User Story 3

- [X] T047 [US3] Implement append-to-request from the request address (public comment with `desk_comment_author`, CC added only when the token verified, FR-010) in `services/desk/intake_mail.go`
- [X] T048 [US3] Implement thread matching through `desk_message_ref` for the plain desk address, never accepting guessable issue Message-IDs (R-05), in `services/desk/intake_mail.go`
- [X] T049 [US3] Apply the sender rule of FR-003 to threaded messages (FR-011) and reopen closed requests on participant public replies (FR-012) in `services/desk/request.go`
- [X] T050 [US3] Log and drop unverifiable tokens with an info log and no response (contracts/email-addresses.md) in `services/mailer/incoming/incoming_handler.go`

**Checkpoint**: P1 stories complete. This is the MVP.

---

## Phase 6: User Story 4 - Escalate to engineering without code access (Priority: P2)

**Goal**: One-action escalation to a permitted repository with mirrored progress and no access leak.

**Independent Test**: As an agent with no access to a private target, escalate; the issue exists with title, summary, labels and back-link, the request shows its state, engineer comments appear as internal notes, closing posts a note.

### Tests for User Story 4

- [X] T051 [P] [US4] Integration test for escalation (non-accessible private target, refused non-permitted and other-owner targets, no contact data in the target issue, mirrored comments and close note, bot has no access beyond permitted targets) in `tests/integration/desk_escalate_test.go`

### Implementation for User Story 4

- [X] T052 [US4] Implement escalation (target in `ServiceDeskConfig.EscalationTargetIDs` of the same owner and not the desk repo per `data-model.md` `desk_escalation` rules, issue created by the bot with title, summary, labels created if missing, back-link, sharing notice, no contact details or notes) in `services/desk/escalate.go`
- [X] T053 [US4] Manage the bot's collaborator write on permitted targets only, adding on list addition and removing on list removal (R-07, FR-021) in `services/desk/bot.go`
- [X] T054 [US4] Mirror engineer comments as internal notes prefixed with the display name and post a close note via notifier hooks keyed on `desk_escalation.target_issue_id` in `services/desk/escalate.go` and `services/notify/` registration in `services/desk/desk.go`
- [X] T055 [US4] Hide reporter contact details from non-agents on escalated issues (FR-025) in `services/desk/visibility.go`
- [X] T056 [P] [US4] Add the escalate handler and request-view panel (names only, reference/title/state) in `routers/web/repo/desk/escalate.go` and `templates/repo/desk/request.tmpl`
- [X] T057 [US4] Wire `/escalate` in `services/desk/quick_actions.go` to `Escalate`

**Checkpoint**: Escalation works independently of the portal and form.

---

## Phase 7: User Story 5 - Customers follow requests in a portal (Priority: P2)

**Goal**: Email-link sign-in, list, reply and upload, with no internal notes.

**Independent Test**: Request a link for an address, follow it, list requests, reply with an attachment; internal notes are never shown.

### Tests for User Story 5

- [X] T058 [P] [US5] Integration test for the portal (identical response for known/unknown address, single-use link, expired link, session scoped to address, no internal notes, reply with attachment, rate limit) in `tests/integration/desk_portal_test.go`

### Implementation for User Story 5

- [X] T059 [US5] Implement link issuing (hash-only storage, TTL from `PORTAL_LINK_TTL`, mail only when requests exist, per-address and per-source cache rate limits), consume-once and session creation (R-11) in `services/desk/portal.go`
- [X] T060 [US5] Implement portal views and replies (public content only, uploads as attachments, comments authored as that participant via `desk_comment_author`) in `services/desk/portal.go`
- [X] T061 [P] [US5] Add portal routes and handlers (`HttpOnly`, `Secure`, `SameSite=Lax` cookie scoped to portal paths, CSRF on POSTs) in `routers/web/desk/portal.go`, registered in `routers/web/web.go`
- [X] T062 [P] [US5] Add templates `templates/desk/portal_login.tmpl`, `templates/desk/portal_requests.tmpl`, `templates/desk/portal_request.tmpl` and `templates/mail/desk/portal_link.tmpl`
- [X] T063 [P] [US5] Add a cron task removing expired portal tokens in `services/cron/tasks_extended.go`

**Checkpoint**: Portal works independently.

---

## Phase 8: User Story 6 - Registered customers see requests in their account (Priority: P2)

**Goal**: **My requests** for registered customers and a per-person history for agents.

**Independent Test**: A verified message from an account address creates a request listed in My requests; an agent can open that person's other requests.

### Implementation for User Story 6

- [X] T064 [US6] Implement the My requests query (by `desk_request.reporter_user_id`, public content only) in `models/desk/request.go` and `services/desk/request.go`
- [X] T065 [P] [US6] Add the `GET /user/desk` handler and `templates/user/dashboard/desk.tmpl` with a dashboard navigation entry in `routers/web/user/desk.go` and `templates/user/dashboard/navbar.tmpl`
- [X] T066 [US6] Extend `tests/integration/desk_intake_test.go` to assert verified senders appear in My requests, non-agent customers never see other requests or notes, and agents reach the person's other requests

**Checkpoint**: Registered users are served independently of portal usage.

---

## Phase 9: User Story 8 - Desk admin sets up and governs the desk (Priority: P2)

**Goal**: Repository admins enable and configure the desk; instance admins gate the feature.

**Independent Test**: Enable the instance setting and a desk, grant a team only the Service Desk unit; members work requests but have no code access.

### Tests for User Story 8

- [X] T067 [P] [US8] Integration test for settings and governance (instance off means 404 and no mail handling, desk-only team has no code access, non-admin refused, audit events recorded, bot created and cannot sign in, name collision reported) in `tests/integration/desk_settings_test.go`

### Implementation for User Story 8

- [X] T068 [US8] Add settings handlers (enable, agent teams, ack template, web form, image download, escalation targets) restricted to repo admins in `routers/web/repo/setting/desk.go` and `templates/repo/settings/desk.tmpl`, with the settings navigation entry in `templates/repo/settings/navbar.tmpl`
- [X] T069 [US8] Create the desk bot when the owner's first desk is enabled (call into `services/desk/bot.go`) and validate `EscalationTargetIDs` belong to the owner in `services/desk/config.go`
- [X] T070 [P] [US8] Add audit actions for desk enabled/disabled, agent teams, web form toggled and escalation targets changed in `services/audit/` (event types, templates and locale strings), emitted from `services/desk/config.go`
- [X] T071 [P] [US8] Show the desk address on the settings page and the first-response median and counters from FR-041 in `templates/repo/settings/desk.tmpl`
- [X] T072 [US8] Implement desk statistics (created by source, escalations, customer reopens, first-response samples, median on read) in `services/desk/stats.go` and expose them through `modules/metrics`, incrementing from intake, escalate and reopen paths per `data-model.md` `desk_stat.repo_id` and `desk_first_response.request_id`
- [X] T073 [US8] Delete desk rows with requests and repositories (`desk_request`, `desk_participant`, `desk_escalation`, `desk_message_ref`, `desk_stat`, `desk_comment_author`) in `models/repo/repo.go` deletion list and `services/issue/issue.go` `DeleteIssue` (R-17)

**Checkpoint**: A desk can be set up from the UI.

---

## Phase 10: User Story 7 - Public web form (Priority: P3)

**Goal**: A captcha-protected form creates requests like email does.

**Independent Test**: Enable the form, submit it, and verify the request, acknowledgement and participants match an emailed one.

### Tests for User Story 7

- [X] T074 [P] [US7] Integration test for the form (enabled/disabled, captcha failure, rate limit, signed-in attribution vs anonymous with a registered address, source `web`) in `tests/integration/desk_form_test.go`

### Implementation for User Story 7

- [X] T075 [US7] Implement form intake through the shared `CreateRequest` with `source=web` and attribution only for a visitor signed in as the account owning the address in `services/desk/intake_form.go`
- [X] T076 [P] [US7] Add `GET/POST /{owner}/{repo}/desk/new` with the instance captcha (`services/context/captcha.go`), per-source and per-address rate limits and CSRF in `routers/web/desk/form.go`
- [X] T077 [P] [US7] Add `templates/desk/form.tmpl` and its locale strings

**Checkpoint**: Both intake channels work.

---

## Phase 11: User Story 9 - Integrations and API (Priority: P3)

**Goal**: REST endpoints and the `desk_request` webhook, with visibility preserved.

**Independent Test**: Call each endpoint as an agent and as a non-agent; subscribe a webhook and observe events.

### Tests for User Story 9

- [X] T078 [P] [US9] Integration test for the API (agent success, non-agent 404, config 403, participant added gets only future replies, 422 on non-permitted target) in `tests/integration/desk_api_test.go`
- [X] T079 [P] [US9] Visibility-surface matrix on a public desk repository (anonymous, signed-in non-agent, agent) over web, API, search, feeds/RSS, dashboards, notifications, cross-references and webhook payloads in `tests/integration/desk_visibility_test.go` (SC-003)

### Implementation for User Story 9

- [X] T080 [US9] Implement REST handlers (list requests, list/add participants, escalate, get/patch config) with `reqDeskAgent` and admin guards in `routers/api/v1/repo/desk.go`, route registration in `routers/api/v1/api.go`, swagger annotations, and `internal: true` on comments for agents in `services/convert/issue_comment.go`
- [X] T081 [US9] Implement participants added by agents with `added_via=agent` and `from_comment_id` so only future public replies are sent (FR-039) in `services/desk/request.go`
- [X] T082 [P] [US9] Add `HookEventDeskRequest` (`desk_request`) in `modules/webhook/type.go`, payload structs in `modules/structs/hook.go`, the payload builder in `services/webhook/` (no reporter fields, `reply` only for public replies) and the hook event settings UI in `templates/repo/settings/webhook/settings.tmpl`
- [X] T083 [US9] Fire `created`, `replied`, `escalated` actions from `services/desk/request.go`, `services/desk/agent.go` and `services/desk/escalate.go`
- [X] T084 [US9] Restrict issue and issue-comment webhook delivery for desk requests to repo-level hooks of the desk repository, never internal notes, and never to org or system hooks (R-13) in `services/webhook/notifier.go`
- [X] T085 [US9] Run `make generate-swagger` and commit `templates/swagger/v1_json.tmpl`

**Checkpoint**: All user stories complete.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story verification, docs and quality gates

- [X] T086 [P] Add one Playwright test of the agent workflow (open the Desk tab, reply, note, escalate) in `tests/e2e/desk.test.ts`, with semantic locators
- [X] T087 [P] Verify SC-008: with `ENABLED = false`, add assertions to the existing integration tests (no desk routes, no mail branch, issue lists unchanged) in `tests/integration/desk_settings_test.go`
- [X] T088 [P] Document the Service Desk concisely and user-facing in the `app.example.ini` comments, and in `docs/` if a user-facing docs location exists
- [X] T089 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js` and `make lint-css` and fix the causes
- [X] T090 Run the automated checks and manual scenarios from `specs/001-service-desk/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup and blocks every story
- **US1 (P1)**: after Foundational
- **US2 (P1)**: after Foundational. Needs `CreateRequest` (T029) to test end to end, so it follows US1 in practice
- **US3 (P1)**: after US1 (extends `intake_mail.go` and `request.go`)
- **US4 (P2)**: after Foundational and US2 (uses the agent view and quick actions)
- **US5 (P2)**, **US6 (P2)**: after US1
- **US8 (P2)**: after Foundational. Tests for earlier stories enable desks through fixtures or the config service instead of the UI
- **US7 (P3)**: after US1
- **US9 (P3)**: after US2 and US4 (escalate endpoint)
- **Polish**: after all desired stories

### Within Each Story

- Tests first, confirm they fail, then models, services, handlers and templates
- Tasks touching the same file (for example `services/desk/intake_mail.go` in T030, T047, T048) run sequentially

---

## Parallel Examples

```text
# Foundational models (different files):
T008, T009, T010, T011, T012, T013

# US1 independent pieces:
T025, T026, T027, T028, T033

# US2 views:
T042, T043, T044

# After US1: US5, US6 and US7 can proceed in parallel
```

---

## Implementation Strategy

### MVP First (US1, US2, US3)

1. Phase 1 and Phase 2
2. US1 intake, then validate
3. US2 workspace, then US3 threading
4. Stop and validate the P1 loop (email in, agent answers, customer replies)

### Incremental Delivery

1. MVP above
2. Add US8 (settings UI), US4 (escalation), US5 (portal), US6 (My requests)
3. Add US7 (form) and US9 (API and webhooks)
4. Polish and the full visibility matrix (T079) before release

## Notes

- [P] tasks touch different files and have no unfinished dependencies
- Constrained fields cite `data-model.md` and their `Entity.field`; their constraints are not restated here
- Commit after each task or logical group, with Conventional Commits and the `Assisted-by` trailer from `AGENTS.md`

---

description: "Task list for the Service Desk feature"
---

# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Technical Context, design note 1), research.md §16 and quickstart.md name the tests this feature must ship with: unit tests for the pure parts, one table-driven visibility test, integration tests driving the mail handler, one e2e test and a migration test. Only those are listed, following the repository rule "fewest, fastest tests".

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Existing Gitea monolith; all paths are relative to the repository root and follow plan.md "Project Structure".
- Short names used below: **data-model** = `specs/001-service-desk/data-model.md`, **research** = `specs/001-service-desk/research.md`, **contracts/…** = `specs/001-service-desk/contracts/…`, **quickstart** = `specs/001-service-desk/quickstart.md`.
- Field constraints are defined only in data-model; tasks cite `Entity.field` and do not restate them.

## Decisions taken while generating tasks

Nobody was available for questions; these were decided here and should be reviewed.

1. **Migration location.** plan.md and data-model name `modelmigration/v1_27`. In this checkout that directory ends at migration 342 and the newest registered migration is 369 in `modelmigration/v29`. Tasks therefore put the migration in `modelmigration/v29/v370.go`; the implementer must re-check the next free number in `modelmigration/migrations.go` before writing it.
2. **Tests are generated** for the reason given under **Tests** above; no additional per-surface tests are added.
3. **Rate limiting is split across stories.** plan.md groups all limits with US8. The limiter itself is created in US6 (first story that needs one, for sign-in links) and extended in US8 with the request and form limits, which also cover email intake. An MVP that stops after US1–US3 has no request rate limit; `MAX_CC_PER_MESSAGE` is enforced from US1.
4. **Sender confirmation stays in US7** as plan.md orders it. Until then every emailed message is unconfirmed and authored by the desk identity, which is the spec's safe fallback (FR-012).
5. **Settings page is split.** US1 delivers enable/disable and the desk address; US5 adds the escalation consent; US8 adds the web form switch; US9 completes the rest.
6. **Shared files.** `options/locale/locale_en-US.json`, `routers/web/web.go` and `routers/api/v1/api.go` are edited by many tasks. Each task adds its own strings and routes; tasks marked [P] must apply those small edits serially when run in parallel.
7. The six open items in plan.md "Open items for human review" remain open and are not turned into tasks.

Every task follows `AGENTS.md`: read the `docs/` guide for the area touched first, run `make fmt` after Go edits and the matching `make lint-*` target, add the current year to copyright headers of new `.go` files, and edit only `locale_en-US.json` for strings.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The instance switch and the unit every other task hangs on

- [X] T001 Add unit `TypeServiceDesk` as specified in data-model "Repository unit `TypeServiceDesk`" (value, name key, URI, not a default unit) in `models/unit/unit.go`, with its name and description strings in `options/locale/locale_en-US.json`
- [X] T002 Add the `[service_desk]` section with every key and default of contracts/configuration.md in new `modules/setting/service_desk.go`, load it from `modules/setting/setting.go`, and add the unit to the globally disabled units when `ENABLED = false` following the Actions precedent in `modules/setting/repository.go` (research §1)
- [X] T003 [P] Document the `[service_desk]` section and the `[cron.cleanup_desk_portal_tokens]` task in `custom/conf/app.example.ini` exactly as in contracts/configuration.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistent types and the default-deny visibility layer (research §3, §4 and its appendix). Requests must be invisible before any intake exists.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models and migration

- [X] T004 [P] Add `ServiceDeskConfig` with the fields data-model `ServiceDeskConfig.AcknowledgementText`, `ServiceDeskConfig.WebFormEnabled`, `ServiceDeskConfig.ImageDownloadEnabled`, `ServiceDeskConfig.EscalationAllowed` and `ServiceDeskConfig.EscalationAllowedByID`, and wire it as the unit's config type, in `models/repo/repo_unit.go`
- [X] T005 [P] Add the system user of data-model "System user" (`ServiceDeskUserID`, name `gitea-service-desk`) in `models/user/user_system.go` and reserve its name in `models/user/user.go`; it must stay refused as a permission subject (research §5)
- [X] T006 [P] Add the column data-model `issue.is_desk_request` to the `Issue` struct in `models/issues/issue.go`
- [X] T007 [P] Add comment type data-model `comment.CommentTypeDeskNote` (value, content and attachments supported, no mail reply, not counted as conversation) in `models/issues/comment.go`
- [X] T008 [P] Create the `desk_request` model with data-model `desk_request.id`, `desk_request.issue_id`, `desk_request.repo_id`, `desk_request.source`, `desk_request.reply_token`, `desk_request.last_public_by`, `desk_request.first_response_unix`, `desk_request.customer_reopen_count` and `desk_request.created_unix`, its enums, reply-token generation and getters by issue, id and token, in new `models/desk/request.go`
- [X] T009 [P] Create the `desk_participant` model with data-model `desk_participant.id`, `desk_participant.issue_id`, `desk_participant.email`, `desk_participant.name`, `desk_participant.role`, `desk_participant.source`, `desk_participant.added_by_id`, `desk_participant.removed` and `desk_participant.created_unix`, its enums, and the read-time linked-account join described under that table, in new `models/desk/participant.go`
- [X] T010 [P] Create the `desk_message` model with data-model `desk_message.id`, `desk_message.issue_id`, `desk_message.comment_id`, `desk_message.channel`, `desk_message.sender_email`, `desk_message.sender_name`, `desk_message.confirmed_user_id`, `desk_message.message_id` and `desk_message.created_unix` in new `models/desk/message.go`
- [X] T011 [P] Create the `desk_escalation` model with data-model `desk_escalation.id`, `desk_escalation.issue_id`, `desk_escalation.target_issue_id`, `desk_escalation.target_repo_id`, `desk_escalation.target_ref`, `desk_escalation.target_title`, `desk_escalation.target_is_closed`, `desk_escalation.doer_id`, `desk_escalation.created_unix` and `desk_escalation.updated_unix` in new `models/desk/escalation.go`
- [X] T012 [P] Create the `desk_portal_token` model with data-model `desk_portal_token.id`, `desk_portal_token.email`, `desk_portal_token.token_hash`, `desk_portal_token.expires_unix` and `desk_portal_token.created_unix`, lookup by hash and deletion of expired rows, in new `models/desk/portal_token.go`
- [X] T013 Add one migration creating data-model `issue.is_desk_request` and the five tables of T008–T012 with all declared indexes in new `modelmigration/v29/v370.go`, register it in `modelmigration/migrations.go`, and add its test `modelmigration/v29/v370_test.go` (see decision 1 for the path)
- [X] T014 Delete `desk_request`, `desk_participant`, `desk_message` and `desk_escalation` rows as data-model "Deletion" requires when an issue is deleted in `services/issue/issue.go` and when a repository is deleted in `services/repository/delete.go`

### Permission and guards (research §3.2)

- [X] T015 Add `IsDeskAgent` (data-model "Derived, not stored": agent of a desk) and the per-issue projection `Permission.ForIssue` in `models/perm/access/repo_permission.go`, with unit test `TestPermissionForIssue` in `models/perm/access/repo_permission_test.go`
- [X] T016 Add the single-issue guard middleware to every web route carrying an issue `{index}` or comment `{id}` in `routers/web/web.go`, and make the loaders that take issue IDs from a form or a comment check each issue in `routers/web/repo/issue.go`, `routers/web/repo/issue_comment.go` and `routers/web/repo/mention.go` (non-agents get the same `404` as a missing issue)
- [X] T017 Add the same guard to the API issue and comment route groups in `routers/api/v1/api.go` and their loaders in `routers/api/v1/repo/issue.go` and `routers/api/v1/repo/issue_comment.go`, and filter tracked-time listings per issue in `routers/api/v1/repo/issue_tracked_time.go`
- [X] T018 [P] Serve attachments through the projected permission of the attachment's own issue in `routers/web/repo/attachment.go`
- [X] T019 [P] Disable dependencies and pinning on requests in `routers/web/repo/issue_dependency.go`, `routers/web/repo/issue_pin.go`, `routers/api/v1/repo/issue_dependency.go`, `routers/api/v1/repo/issue_pin.go` and `models/issues/issue_pin.go`

### Lists, index and counters (research §3.1, §3.3)

- [X] T020 Make `IssuesOptions` exclude requests by default and add the explicit includes `OnlyDeskRequests` and `DeskRequestRepoIDs` in `models/issues/issue_search.go` and `models/issues/issue_stats.go`, with a unit test of the conditions in new `models/issues/issue_search_test.go`
- [X] T021 Add `is_desk_request` to the indexer document and `SearchOptions` in `modules/indexer/issues/internal/model.go`, `modules/indexer/issues/util.go` and `modules/indexer/issues/dboptions.go`, apply it in the `bleve`, `elasticsearch`, `meilisearch` and `db` backends under `modules/indexer/issues/`, bump each `issueIndexerLatestVersion`, and extend the shared backend test cases in `modules/indexer/issues/internal/tests/tests.go`
- [X] T022 [P] Add the request exclusion to the raw readers: `models/activities/repo_activity.go`, `services/issue/suggestion.go` and `routers/web/repo/issue_poster.go`
- [X] T023 [P] Exclude requests from repository, milestone and label counters in `models/issues/issue_update.go`, `models/issues/milestone.go`, `models/issues/label.go` and `models/repostats/repo.go`
- [X] T024 [P] Pass `DeskRequestRepoIDs` only for repositories where the viewer is an agent, and check each issue on card moves, in `services/projects/issue.go`, `routers/web/repo/projects.go`, `routers/api/v1/shared/project.go` and the milestone issue list in `routers/web/repo/milestone.go`

### Side effects (research §3.3, §4)

- [X] T025 [P] Drop comments of type `CommentTypeDeskNote` in the create, update and delete comment fan-out functions of `services/notify/notify.go`
- [X] T026 [P] Write no activity-feed rows for requests in `services/feed/notifier.go`
- [X] T027 [P] Restrict UI notification recipients and the read side to viewers who pass the projected permission in `models/activities/notification_list.go`, `routers/web/user/notification.go` and `routers/api/v1/notify/threads.go`
- [X] T028 [P] Apply the same per-recipient check to notification mail in `services/mailer/mail_issue.go` and to existing reply-by-email tokens in `services/mailer/incoming/incoming_handler.go`
- [X] T029 [P] Hide cross-reference comments and issue-title summaries of requests from viewers who fail the projected permission in `models/issues/issue_xref.go`, `services/issue/comments.go`, `services/convert/issue_comment.go` and `services/markup/renderhelper_issueicontitle.go`
- [X] T030 [P] Omit the title of requests from audit metadata in `services/audit/notifier.go`
- [X] T031 [P] Add read-only `is_desk_request` to the API issue in `modules/structs/issue.go` and `services/convert/issue.go`

### Desk service core

- [X] T032 Implement enabling and disabling a desk (unit row with `ServiceDeskConfig`, refused when the mailer is off), reading its config and the agent check wrapper in new `services/desk/desk.go`; saving settings must carry data-model `ServiceDeskConfig.EscalationAllowed` and `ServiceDeskConfig.EscalationAllowedByID` over unchanged
- [X] T033 [P] Reset data-model `ServiceDeskConfig.EscalationAllowed` on transfer to another owner in `services/repository/transfer.go`
- [X] T034 [P] Keep the Service Desk unit out of the anonymous/everyone public-access settings in `routers/web/repo/setting/public_access.go`

### Visibility test

- [X] T035 Write the table-driven integration test `TestDeskVisibility` in new `tests/integration/desk_visibility_test.go`, with requests, a note and attachments created directly in the database (fixtures of quickstart "Fixtures" added under `models/fixtures/`), walking every surface of the research appendix as anonymous, signed-in non-agent, watcher and agent (SC-004); it must pass before Phase 3 starts

**Checkpoint**: A request inserted into the database is unobservable to non-agents on every surface and fully usable by agents through the issue page and API

---

## Phase 3: User Story 1 - A customer emails support and an agent answers (Priority: P1) 🎯 MVP

**Goal**: Email to a desk address creates a request; participants get an acknowledgement; an agent's public reply reaches them by email; their replies land on the same request.

**Independent Test**: quickstart Scenario 1 — enable a desk, mail its address from an address with no account, answer as an agent, reply from the mail client; one request holds the conversation and every participant got the right emails.

### Tests for User Story 1

- [X] T036 [P] [US1] Unit test of the address grammar and message references (cases of contracts/email.md "Addresses": hyphenated names, `support-12`, long names, case, disjoint from base32 tokens, forged reference) in new `services/desk/address_test.go`
- [X] T037 [P] [US1] Unit test of HTML to Markdown conversion (paragraphs, breaks, links, lists, quotes, emphasis, code, images) in new `services/desk/html2md_test.go`
- [X] T038 [US1] Integration test `TestDeskIntake` driving the mail handler with crafted envelopes and asserting on captured mail, covering acceptance scenarios US1-1 to US1-9 and the disabled or archived desk, in new `tests/integration/desk_intake_test.go`

### Implementation for User Story 1

- [X] T039 [P] [US1] Implement desk and reply address building and parsing and HMAC message references per contracts/email.md "Addresses" and "Outgoing customer email" (key: data-model `desk_request.reply_token`) in new `services/desk/address.go`
- [X] T040 [P] [US1] Implement the HTML to Markdown converter on `golang.org/x/net/html` (research §8) in new `services/desk/html2md.go`
- [X] T041 [US1] Implement body selection, reply trimming, the placeholder title and replacement of every image reference by the fixed placeholder text (contracts/email.md "Message content"; downloads come in US9) in new `services/desk/content.go`
- [X] T042 [P] [US1] Implement participant creation at intake with the validation rules under data-model `desk_participant` (one reporter, valid address, mail-loop addresses rejected, `MAX_CC_PER_MESSAGE`) writing data-model `desk_participant.role` and `desk_participant.source` in new `services/desk/participant.go`
- [X] T043 [US1] Implement intake in new `services/desk/intake.go`: create a request (issue with data-model `issue.is_desk_request`, `desk_request.source`, a `desk_message` row with `desk_message.channel`, `desk_message.sender_email`, `desk_message.sender_name`, `desk_message.message_id`) authored by the desk identity, or append a public comment from an existing participant; store attachments through the existing upload with the "file not accepted" line; drop a redelivered `Message-ID`; reopen a closed request and increment data-model `desk_request.customer_reopen_count`; update `desk_request.last_public_by`; write the FR-050 trace-level record
- [X] T044 [US1] Route `desk=` and `req=` tokens to `services/desk` after the automatic-reply check, following steps 1–4 of contracts/email.md "Routing an incoming message", and leave every other token to the existing handlers, in `services/mailer/incoming/incoming.go`
- [X] T045 [P] [US1] Implement the public-conversation allow-list of data-model "Derived, not stored" (content, comment, close, reopen) and previous-public-message selection in new `services/desk/portal.go`
- [X] T046 [P] [US1] Create the customer mail templates `templates/mail/desk/acknowledgement.tmpl`, `templates/mail/desk/reply.tmpl` and `templates/mail/desk/state.tmpl` (portal entry link only, quoted previous public message, agent display name without address)
- [X] T047 [US1] Implement the customer mail composer with the headers of contracts/email.md "Outgoing customer email", one message per participant on the existing mail queue, using data-model `ServiceDeskConfig.AcknowledgementText` or the built-in text, in new `services/mailer/mail_desk.go`
- [X] T048 [US1] Implement agent public-reply bookkeeping (data-model `desk_request.last_public_by`, `desk_request.first_response_unix`) in new `services/desk/reply.go`
- [X] T049 [US1] Implement the desk notifier in new `services/desk/notifier.go` and register it at service start: acknowledgement on creation, mail to non-removed participants on agent public reply, close and reopen, and relay of a customer's message to the other participants except addresses already on the customer's email
- [X] T050 [US1] Add the minimal settings page — enable, disable, desk address, mailer-off and incoming-off explanations — in new `routers/web/repo/setting/desk.go` and `templates/repo/settings/desk.tmpl`, linked from `templates/repo/settings/navbar.tmpl`, with the routes of contracts/web-routes.md "Settings" in `routers/web/web.go`
- [X] T051 [US1] Show "received through the desk from *name* <*address*>" from the `desk_message` row on the request content and on customer comments for agents in `routers/web/repo/issue_view.go` and `templates/repo/issue/view_content/comments.tmpl`

**Checkpoint**: quickstart Scenario 1 passes; `TestDeskVisibility` still passes with requests created by email

---

## Phase 4: User Story 2 - Customer data and internal notes stay inside the desk (Priority: P1)

**Goal**: Agents choose explicitly between public reply and internal note; notes never leave the desk; agents see reporter and participants beside the request.

**Independent Test**: quickstart Scenario 2 — on a public desk repository, a request with a note and a public reply is checked as anonymous visitor, watching non-agent and reporter by email.

### Tests for User Story 2

- [X] T052 [P] [US2] Extend `TestDeskVisibility` in `tests/integration/desk_visibility_test.go` with a note and its attachment created through the service, the reporter's email view (reply quotes the previous public message, never the note — US2-2), no notification or mail to a watching non-agent (US2-4) and no `issue_comment` webhook delivery for note create, edit and delete (US2-7)
- [X] T053 [P] [US2] E2E test of the reply/note choice (no default until chosen, note rendered distinct) in new `tests/e2e/desk.test.ts`

### Implementation for User Story 2

- [X] T054 [US2] Implement creating, editing and deleting an internal note (data-model `comment.CommentTypeDeskNote`) without the generic comment events, with a direct UI notification to agents only, in `services/desk/reply.go`
- [X] T055 [US2] Accept the explicit visibility choice on comment submission for requests and call the note service for notes, rejecting a submission without a choice, in `routers/web/repo/issue_comment.go`
- [X] T056 [US2] Load notes into the timeline for agents only in `routers/web/repo/issue_view.go` and render them with the "Internal note" label and distinct background in `templates/repo/issue/view_content/comments.tmpl`
- [X] T057 [P] [US2] Add the internal-note styling in new `web_src/css/repo/desk.css` and import it in `web_src/css/index.css`
- [X] T058 [US2] Replace the comment submit control on requests with the two-way choice **Reply to customer** / **Add internal note**, remembered for the session only after the agent picks one, in `templates/repo/issue/view_content.tmpl` and new `web_src/js/features/repo-desk.ts` (initialised from `web_src/js/index.ts`)
- [X] T059 [US2] Add the desk sidebar for agents — reporter name and address, CC participants with data-model `desk_participant.role` and `desk_participant.source` — in new `templates/repo/desk/sidebar.tmpl`, included from `templates/repo/issue/view_content/sidebar.tmpl` with data loaded in `routers/web/repo/issue_view.go`

**Checkpoint**: quickstart Scenario 2 passes; SC-003 and SC-004 hold for email and all Gitea surfaces

---

## Phase 5: User Story 3 - An agent works the desk queue (Priority: P1)

**Goal**: A Desk tab with filters, quick actions in agent comments, and agents who hold only the Service Desk permission.

**Independent Test**: quickstart Scenario 3 — as a member of a team with write on Service Desk only, open the Desk tab, use each filter and work a request to closure with quick actions only.

### Tests for User Story 3

- [X] T060 [P] [US3] Unit test of quick-action parsing (own line only, each action, removal from stored text, action-only comment) in new `services/desk/quickaction_test.go`
- [X] T061 [US3] Integration test `TestDeskQueue` in new `tests/integration/desk_queue_test.go`: each filter, tab hidden and `404` for non-agents (US3-3), quick actions applied for an agent and plain text in a customer's mail (US3-4, US3-5), watching agents notified (US3-6), Service-Desk-only team member can work requests and gets `404` on code and other repositories (US3-7)

### Implementation for User Story 3

- [X] T062 [US3] Add queue filter conditions for `unassigned`, `mine`, `waiting_on_customer` (data-model `desk_request.last_public_by`) and `escalated` (existence of a `desk_escalation` row) on top of `OnlyDeskRequests` in `models/issues/issue_search.go` and `models/desk/request.go`
- [X] T063 [US3] Implement the queue handler `GET /{owner}/{repo}/desk` (agents only; state switch, filters, label, milestone and keyword filters; reporter, last activity, assignee, labels per row) in new `routers/web/repo/desk.go` with its route in `routers/web/web.go`
- [X] T064 [P] [US3] Create the queue template reusing the issue list partials in new `templates/repo/desk/queue.tmpl`
- [X] T065 [US3] Show the Desk tab to agents only in `templates/repo/header.tmpl`, and land a user whose only access is the Service Desk unit on the Desk tab in `routers/web/repo/view_home.go`
- [X] T066 [P] [US3] Implement quick-action parsing and application (`/close`, `/reopen`, `/label`, `/assign` with the existing assignability check; `/escalate` reports "not available" until US5) through the existing issue services with the agent as doer in new `services/desk/quickaction.go` (research §11)
- [X] T067 [US3] Strip and apply quick actions before a comment on a request is stored, only when the doer is an agent, in `routers/web/repo/issue_comment.go` and `routers/api/v1/repo/issue_comment.go`; an action-only comment stores no comment

**Checkpoint**: Stories 1–3 form the minimum loop: intake, confidential handling, queue. quickstart Scenarios 1–3 pass.

---

## Phase 6: User Story 4 - Colleagues join a forwarded thread (Priority: P2)

**Goal**: Someone who received a forwarded thread can reply and joins as CC; nobody else can; agents manage participants.

**Independent Test**: quickstart Scenario 5.

### Tests for User Story 4

- [X] T068 [US4] Integration test `TestDeskThreading` in new `tests/integration/desk_threading_test.go`: join by reply address and by valid reference (US4-1), guessed owner/repo/number opens a new request and joins nothing (US4-2), participant source shown (US4-3), removed participant gets no mail and cannot rejoin (US4-4)

### Implementation for User Story 4

- [X] T069 [US4] Extend intake step 5 of contracts/email.md in `services/desk/intake.go`: a sender proving the token or a valid reference of the addressed desk becomes a CC participant with data-model `desk_participant.source` thread; a sender with `desk_participant.removed` set is dropped; other recipients of the reply are not added
- [X] T070 [US4] Implement adding and removing CC participants by an agent (data-model `desk_participant.added_by_id`, `desk_participant.removed`; the reporter cannot be removed; re-adding clears the tombstone) in `services/desk/participant.go`
- [X] T071 [US4] Add the participant routes of contracts/web-routes.md "Agent workspace" in `routers/web/repo/desk.go` and `routers/web/web.go`
- [X] T072 [US4] Add the add and remove controls to `templates/repo/desk/sidebar.tmpl`

**Checkpoint**: quickstart Scenario 5 passes

---

## Phase 7: User Story 5 - Escalating a request to engineering (Priority: P2)

**Goal**: An agent without access to the target opens an engineering issue from a request, sees its reference, title and state, and receives engineers' comments as internal notes.

**Independent Test**: quickstart Scenario 6.

### Tests for User Story 5

- [X] T073 [US5] Integration test `TestDeskEscalation` in new `tests/integration/desk_escalation_test.go`: refused before consent, across owners, to archived or issue-less targets (US5-8); issue content and labels without customer data (US5-1, US5-6); snapshot on the request (US5-2); mirrored comment and close as notes (US5-3); agent still gets `404` on the target (US5-4); banner (US5-5); `/escalate` (US5-7); consent reset on transfer

### Implementation for User Story 5

- [X] T074 [US5] Implement allowing and revoking escalation by the owning user or an organization owner (data-model `ServiceDeskConfig.EscalationAllowed`, `ServiceDeskConfig.EscalationAllowedByID`) in `services/desk/desk.go`, with audit actions added in `models/audit/action.go` and their messages in `services/audit/message.go`
- [X] T075 [US5] Add `POST /{owner}/{repo}/settings/desk/escalation` and the escalation status block in `routers/web/repo/setting/desk.go`, `templates/repo/settings/desk.tmpl` and `routers/web/web.go`
- [X] T076 [US5] Implement escalation in new `services/desk/escalation.go` (research §12): candidate repositories, refusal reasons (FR-035), target issue created as the desk identity with title, summary, labels created by name when missing and a link back, and the `desk_escalation` row with data-model `desk_escalation.target_issue_id`, `desk_escalation.target_ref`, `desk_escalation.target_title`, `desk_escalation.target_is_closed` and `desk_escalation.doer_id`
- [X] T077 [US5] Mirror new comments and close/reopen on a target issue to the request as `CommentTypeDeskNote` naming the engineer, and refresh the snapshot columns on title and state change, in `services/desk/notifier.go`
- [X] T078 [US5] Add the escalate dialog data and submit routes of contracts/web-routes.md in `routers/web/repo/desk.go` and `routers/web/web.go`
- [X] T079 [P] [US5] Create the escalate dialog (repository choice, editable title, summary) in new `templates/repo/desk/escalate_dialog.tmpl` and its behaviour in `web_src/js/features/repo-desk.ts`
- [X] T080 [US5] Show escalations from the snapshot only (reference, title, state; no link an agent cannot open) in `templates/repo/desk/sidebar.tmpl`
- [X] T081 [US5] Show the escalation banner to all readers of a target issue (FR-033) in `routers/web/repo/issue_view.go` and `templates/repo/issue/view_content.tmpl`
- [X] T082 [US5] Connect `/escalate <owner>/<repo>` to the escalation service in `services/desk/quickaction.go`

**Checkpoint**: quickstart Scenario 6 passes; SC-005 holds

---

## Phase 8: User Story 6 - Following requests in the portal (Priority: P2)

**Goal**: An account-less reporter signs in by emailed link and reads and answers every request their address is on.

**Independent Test**: quickstart Scenario 7.

### Tests for User Story 6

- [X] T083 [US6] Integration test `TestDeskPortal` in new `tests/integration/desk_portal_test.go`: identical confirmation with and without requests (US6-1), expiry (US6-2), list across two desks (US6-3), reply with attachment (US6-4), same `404` for foreign request, note attachment and random id (US6-5), no sign-in URL in any other captured mail (US6-6), sign-in link rate limit; add the reporter-in-portal and reporter-in-My-requests columns to `TestDeskVisibility`

### Implementation for User Story 6

- [X] T084 [P] [US6] Implement the fixed-window limiter on `modules/cache` (research §9) with the `PORTAL_LINKS_PER_ADDRESS` and `PORTAL_LINKS_PER_IP` limits in new `services/desk/ratelimit.go`
- [X] T085 [US6] Implement sign-in links (random token stored only as data-model `desk_portal_token.token_hash`, `desk_portal_token.expires_unix` from `PORTAL_LINK_LIFETIME`), the viewer address set, the request list of data-model "Portal / My requests list" and the single-request view over the public conversation in `services/desk/portal.go`
- [X] T086 [P] [US6] Add the sign-in email (no `Reply-To`, the only mail carrying a token) in new `templates/mail/desk/signin.tmpl` and `services/mailer/mail_desk.go`
- [X] T087 [US6] Implement the portal handlers of contracts/web-routes.md "Portal and My requests" (entry, link request, link sign-in with session id regeneration and `Referrer-Policy: no-referrer`, list, request, logout) in new `routers/web/desk/portal.go` with routes under `/-/desk/portal` in `routers/web/web.go`
- [X] T088 [P] [US6] Create the portal pages `templates/desk/portal/entry.tmpl`, `templates/desk/portal/list.tmpl` and `templates/desk/portal/request.tmpl` (no labels, assignees, other participants' addresses, notes or events other than close and reopen)
- [X] T089 [US6] Implement portal reply and attachment upload through intake with data-model `desk_message.channel` portal, and attachment download that checks active participation and the comment type, in `routers/web/desk/portal.go` and `services/desk/intake.go`
- [X] T090 [P] [US6] Add the `cleanup_desk_portal_tokens` cron task in `services/cron/tasks_basic.go`

**Checkpoint**: quickstart Scenario 7 passes

---

## Phase 9: User Story 7 - Customers with accounts see their requests in their account (Priority: P3)

**Goal**: Verified addresses link requests to accounts; confirmed senders are shown as the account; forged senders gain nothing.

**Independent Test**: quickstart Scenario 4.

### Tests for User Story 7

- [X] T091 [P] [US7] Unit test of `Authentication-Results` evaluation (trusted id, header position, `dmarc=pass` for the `From` domain, injected copy, other authserv-id, empty setting) in new `services/desk/sender_test.go`
- [X] T092 [US7] Integration test `TestDeskSender` in new `tests/integration/desk_sender_test.go`: verified address listed under My requests with public content only (US7-1), unverified address not linked (US7-2), confirmed sender authored by the account (US7-3), forged agent address with `/close` authored by the desk identity and nothing closed (US7-4, SC-007), trusted `dmarc=fail` dropped

### Implementation for User Story 7

- [X] T093 [P] [US7] Implement sender confirmation per contracts/email.md "Sender confirmation" in new `services/desk/sender.go`
- [X] T094 [US7] Use the confirmation in `services/desk/intake.go` and `services/mailer/incoming/incoming.go`: author content as the confirmed account and record data-model `desk_message.confirmed_user_id`, drop a trusted `dmarc=fail`, and parse quick actions only when the confirmed account is an agent of the desk
- [X] T095 [US7] Serve the portal handlers for a signed-in account with its activated addresses as the viewer set, author its replies as the account with data-model `desk_message.channel` account, in `routers/web/desk/portal.go` and `services/desk/portal.go`
- [X] T096 [P] [US7] Add the **My requests** link to the dashboard menu in `templates/user/dashboard/navbar.tmpl`, shown only when Service Desk is on
- [X] T097 [US7] Show the linked account on the reporter and a link to that reporter's other requests in the same desk (queue filtered by reporter address) in `templates/repo/desk/sidebar.tmpl` and `routers/web/repo/desk.go`

**Checkpoint**: quickstart Scenario 4 passes

---

## Phase 10: User Story 8 - Opening a request through the web form (Priority: P3)

**Goal**: An anonymous visitor opens a request through a form protected by captcha and rate limits.

**Independent Test**: quickstart Scenario 8.

### Tests for User Story 8

- [X] T098 [US8] Integration test `TestDeskWebForm` in new `tests/integration/desk_form_test.go`: submission creates a request with source web form and an acknowledgement (US8-1), `404` when the form or desk is off (US8-2), account address entered while signed out is authored by the desk identity (US8-4), sixth submission from one IP gets `429` (US8-5), per-sender email request limit

### Implementation for User Story 8

- [X] T099 [US8] Add the `REQUESTS_PER_SENDER`, `REQUESTS_PER_DESK` and `FORM_SUBMISSIONS_PER_IP` limits to `services/desk/ratelimit.go` and apply the request limits to new requests in `services/desk/intake.go`
- [X] T100 [US8] Implement the form handlers of contracts/web-routes.md "Web form" (show, submit through intake with data-model `desk_request.source` web form, attachment upload, captcha when configured, `429` page) in new `routers/web/repo/desk_form.go`, registered outside the repository permission middleware in `routers/web/web.go`
- [X] T101 [P] [US8] Create the form and confirmation pages in new `templates/repo/desk/form.tmpl` and `templates/repo/desk/form_done.tmpl`
- [X] T102 [US8] Add the web form switch (data-model `ServiceDeskConfig.WebFormEnabled`), the form link and the "no captcha configured" note to `routers/web/repo/setting/desk.go` and `templates/repo/settings/desk.tmpl`

**Checkpoint**: quickstart Scenario 8 passes

---

## Phase 11: User Story 9 - Setting up and running a desk (Priority: P3)

**Goal**: Complete settings, audit, API, the desk webhook event, figures, remote images and the administrator guide.

**Independent Test**: quickstart Scenarios 9 and 10, and step 1 of Scenario 1 (everything absent while the feature is off).

### Tests for User Story 9

- [X] T103 [P] [US9] Unit tests for the image policy and download in new `services/desk/images_test.go` and `modules/egress/policies_test.go`, using a local `httptest` server: loopback, link-local and private targets refused, redirect to loopback refused, HTML and SVG declared as PNG rejected, count and size limits, identical placeholder for every failure (quickstart Scenario 9, SC-008)
- [X] T104 [US9] Integration test `TestDeskAPI` in new `tests/integration/desk_api_test.go`: every route of contracts/rest-api.md as agent, non-agent and repository admin (US9-7), feature off answers `404` everywhere (US9-1), disabled desk drops mail (US9-6), one audit record per settings change (US9-5), `desk` webhook deliveries without participant addresses (US9-8), acknowledgement text change (US9-4)

### Implementation for User Story 9

- [X] T105 [US9] Implement agent team listing and assignment through the existing team–repository services (research §2), saving data-model `ServiceDeskConfig.AcknowledgementText` and `ServiceDeskConfig.ImageDownloadEnabled`, and the figures of data-model "Desk figures" (FR-049) in `services/desk/desk.go`
- [X] T106 [US9] Complete the settings page — agent teams with the "all repositories" note, acknowledgement text, image download switch, figures, and the note that subscribed webhooks receive request content — in `routers/web/repo/setting/desk.go` and `templates/repo/settings/desk.tmpl`
- [X] T107 [US9] Record audit events for desk enabled, disabled, agent teams changed and web form toggled (FR-047) in `models/audit/action.go`, `services/audit/message.go` and the callers in `services/desk/desk.go`
- [X] T108 [P] [US9] Add `WithPublicOnly` in `modules/egress/policy/policy.go` and `NewServiceDeskImagePolicy` (security mode and allow-list, no proxy) in `modules/egress/policies.go`
- [X] T109 [US9] Implement image download, validation by decoding, storage as attachments and the fixed placeholder per contracts/configuration.md "Image download rules" in new `services/desk/images.go`, and call it from `services/desk/content.go` when data-model `ServiceDeskConfig.ImageDownloadEnabled` is set
- [X] T110 [P] [US9] Add the API and webhook structs of contracts/rest-api.md and contracts/webhook-events.md in new `modules/structs/desk.go`, register them in `routers/api/v1/swagger/options.go` and new `routers/api/v1/swagger/desk.go`, and add converters in new `services/convert/desk.go`
- [X] T111 [US9] Implement the API handlers of contracts/rest-api.md (settings, requests, participants, notes, escalations) in new `routers/api/v1/repo/desk.go`, with routes in `routers/api/v1/api.go`, and expose notes as `desk_note` in the timeline through `services/convert/issue_comment.go`; then run `make generate-swagger`
- [X] T112 [P] [US9] Add event type `HookEventDesk` in `modules/webhook/type.go`, make it selectable in `models/webhook/webhook.go` and `templates/repo/settings/webhook/settings.tmpl`, and deliver `DeskPayload` in `services/webhook/notifier.go` and `services/webhook/payloader.go`
- [X] T113 [US9] Emit `request_created`, `request_replied` and `request_escalated` from `services/desk/notifier.go`
- [X] T114 [P] [US9] Write the administrator guide "Setting up Service Desk" (enabling, forwarding `support@`, `TRUSTED_AUTHSERV_ID`, outbound-request settings and the proxy limitation) in new `docs/service-desk.md`

**Checkpoint**: All user stories are functional; quickstart Scenarios 9 and 10 pass

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Verification across stories

- [X] T115 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make lint-css` and `make swagger-validate` and fix every finding at its cause (quickstart "Automated checks")
- [X] T116 Run the existing `TestIncomingEmail` in `tests/integration/incoming_email_test.go` unchanged and confirm it passes (SC-012)
- [X] T117 [P] Check each new integration test in `tests/integration/desk_*_test.go` runs under 2 s and `tests/e2e/desk.test.ts` under 4 s; replace any `sleep` with a deterministic wait
- [X] T118 [P] Review every new string in `options/locale/locale_en-US.json` and every new template under `templates/repo/desk/`, `templates/desk/portal/` and `templates/mail/desk/` for `tw-*` utilities over inline styles and for customer data that must not appear (agent addresses, sign-in tokens)
- [X] T119 Walk through quickstart Scenarios 1–10 manually on a development build and record any deviation
- [X] T120 [P] Note the companion configuration cheat-sheet change for the new `app.example.ini` keys in the pull request description, as `docs/development.md` requires

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T002 depends on T001.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories. Inside it: T004–T012 first, then T013, T014; T015 before T016–T019, T024 and T027–T029; T020 before T021, T022 and T024; T032 after T004 and T015; T035 last.
- **User Stories (Phases 3–11)**: All depend on Foundational.
- **Polish (Phase 12)**: Depends on all stories that are to ship.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependency.
- **US2 (P1)**: After Foundational. Its email checks (quoting, T052) need US1's composer (T045–T049); note creation and rendering (T054–T059) do not.
- **US3 (P1)**: After Foundational. The queue (T062–T065) is independent; quick actions touch the same handler as T055, so run T067 after it.
- **US4 (P2)**: After US1 (intake, reply address) and US2 (sidebar, T059).
- **US5 (P2)**: After US2 (notes, sidebar) and US3 (`/escalate` hook, T066).
- **US6 (P2)**: After US1 (intake, public conversation, composer).
- **US7 (P3)**: After US1; My requests (T095–T096) after US6; quick actions by email after US3.
- **US8 (P3)**: After US1 (intake, acknowledgement) and US6 (limiter, T084).
- **US9 (P3)**: After US1. API routes for participants and escalations need US4 and US5; the form switch in the API needs US8; images (T108, T109) need only US1.

```text
Setup → Foundational → US1 ─┬→ US2 ─┬→ US4
                            │       └→ US5 (also after US3)
                            ├→ US3
                            ├→ US6 ─┬→ US7
                            │       └→ US8
                            └→ US9 (API parts after US4, US5, US8)
```

### Within Each User Story

- Unit tests marked [P] are written first and must fail before the code they cover exists.
- Each integration test is written at the start of its story, fails, and passes at the story's checkpoint.
- Models before services, services before handlers, handlers before templates that need their data.

### Parallel Opportunities

- Phase 2: T004–T012 together; then T018, T019, T022–T031, T033, T034 together once T015 and T020 are in.
- US1: T036, T037, T039, T040, T042, T045, T046 together.
- After US1: US2, US3, US6 and the image tasks of US9 (T103, T108, T109) can proceed in parallel, subject to decision 6 on shared files.
- After US6: US7 and US8 in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests and pure parts together:
Task: "Unit test of the address grammar and message references in services/desk/address_test.go"
Task: "Unit test of HTML to Markdown conversion in services/desk/html2md_test.go"
Task: "Implement desk and reply address building and parsing in services/desk/address.go"
Task: "Implement the HTML to Markdown converter in services/desk/html2md.go"
Task: "Implement participant creation at intake in services/desk/participant.go"
Task: "Implement the public-conversation allow-list in services/desk/portal.go"
Task: "Create the customer mail templates in templates/mail/desk/"
```

## Parallel Example: Foundational

```bash
# Models together:
Task: "Create the desk_request model in models/desk/request.go"
Task: "Create the desk_participant model in models/desk/participant.go"
Task: "Create the desk_message model in models/desk/message.go"
Task: "Create the desk_escalation model in models/desk/escalation.go"
Task: "Create the desk_portal_token model in models/desk/portal_token.go"
```

---

## Implementation Strategy

### MVP First

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational — `TestDeskVisibility` green before any intake exists
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart Scenario 1 and `TestDeskVisibility`
5. US1 alone is demonstrable, but a desk should not be offered to real customers before US2 and US3: the three P1 stories together are the minimum loop the spec describes, and request rate limits arrive only with US8 (decision 3)

### Incremental Delivery

1. Setup + Foundational → requests are a safe, invisible issue kind
2. US1 → email in, reply out, reply back
3. US2 → internal notes and the agent view; US3 → queue and quick actions (**shippable minimum**)
4. US4 → forwarded threads; US5 → escalation; US6 → portal
5. US7 → accounts and sender confirmation; US8 → web form and intake limits; US9 → administration, API, webhook, images, guide
6. Polish

### Parallel Team Strategy

1. The team completes Setup and Foundational together; the visibility layer is reviewed as one unit
2. One developer takes US1; once its intake and composer exist, others take US2, US3 and US6
3. US4 and US5 follow US2/US3; US7 and US8 follow US6; US9's image and webhook tasks can start any time after US1

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task, apart from the shared files named in decision 6
- Field types, lengths, enum values and indexes come from data-model only; where a task and data-model disagree, data-model wins
- Routes, headers and payloads come from contracts/ only
- Commit after each task or logical group, with Conventional Commit messages
- Stop at any checkpoint to validate the story against its quickstart scenario

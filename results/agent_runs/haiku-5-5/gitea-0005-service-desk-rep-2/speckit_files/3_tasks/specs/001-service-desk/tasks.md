# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan (Testing, `tests/integration/`, `tests/e2e/desk.test.ts`) and quickstart.md name the test files and test cases this feature must have. Write each story's tests first and confirm they fail before the implementation tasks of that story.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US8)
- Field constraints cite `data-model.md` as `Entity.field`; the constraint itself is not restated here

## Conventions

- New Go files get the copyright header with the year 2026 (AGENTS.md).
- Desk user-facing strings are added only to `options/locale/locale_en-US.json` (T089).
- The default auto-reply text is not in the repository. The implementer uses the English default in T018 and records it in `research.md` R7.
- Agents are members of teams holding `TypeServiceDesk`, plus users with write access to issues in the desk repository (spec Assumptions).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the new package locations used by later tasks

- [ ] T001 Create the Go packages `models/desk/` and `services/desk/` with a package file each (copyright 2026, package doc comment only)
- [ ] T002 [P] Create the template directories `templates/repo/desk/`, `templates/desk/` and `templates/mail/desk/` with a placeholder file in each so the directories are tracked by git; remove the placeholders once real templates exist

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Unit type, desk configuration, tables, bot identity, audit actions, comment type, and the non-agent visibility rule. No user story can start until this phase is complete.

**CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T003 Add `TypeServiceDesk` to the unit list and its `Units` map in `models/unit/unit.go` so it is a repository unit that teams can be granted (research R6)
- [ ] T004 [P] Add the Service Desk unit config struct in `models/repo/repo_unit.go` with `Enabled` (`data-model.md` Configuration `Desk.Enabled`, default off), `AutoReplyTemplate` (`Desk.AutoReplyTemplate`, empty falls back to the default text), `WebFormEnabled` (`Desk.WebFormEnabled`, default off) and `DownloadImages` (`Desk.DownloadImages`, default on)
- [ ] T005 [P] Add the instance settings in `modules/setting/service_desk.go` (new), section `[service_desk]`: portal link lifetime 7 days (`data-model.md` Configuration, Portal link lifetime), maximum images per message 20 and maximum image size 5 MB (Configuration, image rows); the 10-second download timeout is a fixed constant, not a setting (Configuration, image download timeout). Register the section in the settings loader.
- [ ] T006 [P] Document the new `[service_desk]` options in `custom/conf/app.example.ini` following `docs/development.md`; keep the wording short and user-facing
- [ ] T007 [P] Add the six table models in `models/desk/` (new files `request.go`, `participant.go`, `message.go`, `escalation.go`, `portal.go`). Field constraints from `data-model.md`: `desk_request.issue_id` (unique), `desk_request.source` (enum `email`/`web_form`), `desk_request.reporter_email` (lowercased), `desk_request.poster_user_id` (zero when none), `desk_request.first_response_unix` (nullable), `desk_request.customer_reopens` (int), `desk_participant.email` (lowercased), `desk_participant.user_id` (zero when none), `desk_participant.role` (enum `reporter`/`cc`), `desk_participant.added_by` (enum `intake`/`thread`/`agent`), `desk_message.message_id` (unique, with angle brackets), `desk_message.comment_id` (nullable), `desk_message.direction` (enum `inbound`/`outbound`), `desk_escalation.target_issue_id` (kept after deletion), `desk_portal_link.email` (lowercased), `desk_portal_link.token_hash` (unique, SHA-256), `desk_portal_link.used_unix` (nullable), `desk_portal_session.token_hash` (unique, SHA-256), `desk_portal_session.email`
- [ ] T008 Add migration `modelmigration/v1_27/v343.go` creating the six desk tables with the indexes and unique keys from `data-model.md` (`desk_request.issue_id`, `desk_request.repo_id`, `desk_request.reporter_email`, `desk_request.poster_user_id`, `desk_request.created_unix`, `desk_participant.request_id` with unique `(request_id, email)`, `desk_message.message_id`, `desk_escalation.target_issue_id`, `desk_portal_link.expires_unix`, `desk_portal_link.token_hash`, `desk_portal_session.expires_unix`, `desk_portal_session.token_hash`). Register it after v342 in `modelmigration/migrations.go`. Depends on T007.
- [ ] T009 [P] Add `CommentTypeDeskInternalNote` after the last existing value in `models/issues/comment.go` (no schema change; `data-model.md` Enumerations, Comment type)
- [ ] T010 [P] Add the desk bot system user with ID `-6` next to `Ghost` and the other system users in `models/user/user_system.go`; it does not sign in (research R5)
- [ ] T011 [P] Add the desk audit actions `repository:desk:enable`, `repository:desk:disable`, `repository:desk:teams`, `repository:desk:web_form` in `models/audit/action.go` (`contracts/audit-events.md`)
- [ ] T012 Add the agent check `IsDeskAgent(ctx, repo, doer)` in `models/desk/agent.go`: true for members of a team holding `TypeServiceDesk` on the repository, and for users with write access to issues in that repository; it must not import `models/issues` (avoids an import cycle). Depends on T003, T007.
- [ ] T013 Add a viewer-aware option to comment loading in `models/issues/comment_list.go` that excludes `CommentTypeDeskInternalNote` unless the caller is a desk agent; the default excludes them. Depends on T009, T012.
- [ ] T014 [P] Write `TestDeskUnitAccess` in `models/perm/access/` (new test cases in the existing access tests): a user whose only access is a team with the Service Desk unit can use the desk but cannot read code, pull requests or other repositories (FR-031, SC-004). Write before the unit config (T003) takes effect and confirm it fails without the fix.
- [ ] T015 [P] Write `TestDeskVisibility` in `models/issues/` covering comment loading with and without the agent option (T013). Desk internal notes must be absent for non-agent loads (SC-003).

**Checkpoint**: Foundation ready. User story implementation can begin.

---

## Phase 3: User Story 1 - Desk setup by a repository admin (Priority: P1)

**Goal**: A repository admin enables a desk, grants Service Desk to teams, edits the auto-reply and toggles the web form and image download; agents see the Desk tab and other users do not.

**Independent Test**: Enable a desk on a repository, grant one team the Service Desk unit, and confirm that the team's members see the Desk tab while other members do not (spec US1 Independent Test).

### Tests for User Story 1

- [ ] T016 [P] [US1] Write `tests/integration/desk_setup_test.go` (new): enabling and disabling the desk, granting a team and checking that only its members get the Desk tab, and that a non-agent gets 404 on `/{owner}/{repo}/desk` (`contracts/http-api.md` Errors)

### Implementation for User Story 1

- [ ] T017 [US1] Implement settings save and load in `services/desk/settings.go`: enabling sets the Service Desk unit enabled and disabling keeps requests; team grants add and remove `TeamUnit` rows of `TypeServiceDesk`; the diff of teams is returned for the audit event (research R7, R6)
- [ ] T018 [US1] Implement the auto-reply default and fallback in `services/desk/settings.go`: an empty `Desk.AutoReplyTemplate` uses the English default with the request number and portal link placeholders. Record the chosen text in `research.md` R7 because the requirements text is not in the repository.
- [ ] T019 [US1] Record audit events in `services/desk/settings.go` through `services/audit` for enable, disable, team changes and web form toggles only (`contracts/audit-events.md`); auto-reply and image toggles are not audited. Depends on T011, T017.
- [ ] T020 [US1] Add the settings handler in `routers/web/repo/desk_settings.go` (new) for `GET` and `POST /{owner}/{repo}/settings/desk`, restricted to repository admins; register the routes in `routers/web/web.go`. Depends on T017, T019.
- [ ] T021 [US1] Create the settings page template `templates/repo/desk/settings.tmpl` using `tw-*` utilities and no inline `style`; fields for enable, agent teams, auto-reply template, web form and image download
- [ ] T022 [US1] Show the Desk tab in `templates/repo/header.tmpl` only when the desk is enabled and the viewer is a desk agent (`IsDeskAgent`, T012); add the `/{owner}/{repo}/desk` route stub in `routers/web/repo/desk.go` (new) that returns 404 to non-agents. Depends on T012, T017.

**Checkpoint**: User Story 1 is functional and independently testable (admins configure a desk, agents see the tab, others do not).

---

## Phase 4: User Story 2 - Customer opens a request by email (Priority: P1)

**Goal**: An email from an address with no account, sent to the desk address, becomes a request with acknowledgements to the sender and CC addresses.

**Independent Test**: From an address with no Gitea account, send an email with a Cc to the desk address; confirm a request exists with that subject and text, and that the sender and Cc addresses each received an acknowledgement (spec US2 Independent Test).

### Tests for User Story 2

- [ ] T023 [P] [US2] Write `TestDeskTokens` in `services/mailer/token/` (new cases): a desk token and a desk-reply token verify without a user, and fail once the signature is altered (quickstart section 2)
- [ ] T024 [P] [US2] Write `TestDeskIntake` in `services/desk/intake_test.go` (new): one request and one first comment per message; the same Message-ID again creates nothing; an out-of-office message creates nothing; a disabled desk drops the message; the sender is attributed to a matching account, otherwise to the desk bot
- [ ] T025 [US2] Write the email-intake cases in `tests/integration/desk_intake_test.go` (new): anonymous email with Cc creates a request and a CC participant, with acknowledgements to both (US2.1, US2.2); an out-of-office message creates nothing (US2.4); duplicate delivery creates nothing

### Implementation for User Story 2

- [ ] T026 [US2] Add the desk intake and desk reply token types and their verification in `services/mailer/token/token.go` (research R1, R2): the key comes from `setting.SecretKey` with a fixed purpose label, not from `user.Rands`; lifetime is the existing one-year lifetime. Keep the user-bound format unchanged.
- [ ] T027 [US2] Add the desk payloads (repository ID for intake, issue ID for reply) in `services/mailer/incoming/payload/payload.go`. Depends on T026.
- [ ] T028 [US2] Route desk-intake tokens to a new `DeskHandler` in `services/mailer/incoming/incoming_handler.go` and `services/mailer/incoming/incoming.go`; keep the automatic-reply skip before routing (FR-006). Depends on T027.
- [ ] T029 [US2] Implement attribution in `services/desk/intake.go` (new): the reporter is the lowercased sender (`desk_request.reporter_email`); the poster is the account whose primary or activated secondary email matches, else the desk bot (`desk_request.poster_user_id`, zero when none); a CC that matches an account does not change the reporter (research R4)
- [ ] T030 [US2] Implement intake in `services/desk/intake.go`: create the issue (title is the subject, or the first 255 characters of the first body line when missing, as in `data-model.md` Validation rules; body is the message text), `desk_request` with `source` `email` (`desk_request.source`), reporter `desk_participant` (`desk_participant.role`, `added_by` `intake`) and CC participants from To and Cc except the desk address, `desk_message` inbound (`desk_message.direction`), and the first comment, all in one `db.WithTx()`. Depends on T007, T008, T029.
- [ ] T031 [US2] Store attachments in `services/desk/intake.go` through `services/attachment` under `setting.Attachment` limits (FR-002); do not create a request when the transaction fails, and do not add attachments whose type is refused. Depends on T030.
- [ ] T032 [US2] Log each received message at debug level in `services/desk/intake.go` with desk, request number, sender address, attachment count and image count (FR-034). Depends on T030.
- [ ] T033 [US2] Add the outbound mail helper and acknowledgement template in `services/mailer/mail_desk.go` (new) and `templates/mail/desk/acknowledgement.tmpl`: `Reply-To` is the request reply address (desk-reply token, T026), a Message-ID is generated and stored as `desk_message` outbound before sending, `From` uses the desk name (research R15). Depends on T026, T030.
- [ ] T034 [US2] Send the acknowledgement from `services/desk/intake.go` to the sender and each CC participant with the request number, reply address and portal link, using the desk's auto-reply text (T018) (spec US2 acknowledgement; SC-001). Depends on T018, T033.
- [ ] T035 [US2] Convert HTML-only messages to Markdown-like text in `modules/htmlutil/html2text.go` (new), keeping paragraphs, links, lists and emphasis (FR-004, research R11); no new third-party dependency. Depends on nothing else.
- [ ] T036 [US2] Implement images in `services/desk/images.go` (new) (research R12): fetch referenced images through the instance proxy with a 10-second timeout; limit to the instance image count and size from T005; store each as an attachment; on failure store a text attachment with the address, HTTP status and the first bytes of the response; when `Desk.DownloadImages` is off, keep the remote image as a link. The request is always created (spec edge case). Depends on T005, T004.
- [ ] T037 [US2] Call the HTML conversion (T035) and image handling (T036) from the intake path in `services/desk/intake.go` for each message. Depends on T030, T035, T036.

**Checkpoint**: User Story 2 is functional and independently testable (email intake, acknowledgements, attachments and images).

---

## Phase 5: User Story 3 - Agent works the request (Priority: P1)

**Goal**: An agent works the queue, assigns and labels requests, writes an internal note, and posts a public reply that is emailed to the customer. Non-agents do not see desk requests in the Issues list.

**Independent Test**: As an agent, work one request through an internal note and a public reply; confirm the reply is emailed to the reporter and CC participants and that the note is visible only in Gitea (spec US3 Independent Test).

### Tests for User Story 3

- [ ] T038 [P] [US3] Write `TestDeskQuickActions` in `services/desk/quickactions_test.go` (new): `/close`, `/reopen`, `/label <name>` and `/assign @user` on their own line are applied after save for agents only; non-agent quick actions are stored as plain text (FR-016)
- [ ] T039 [P] [US3] Write `TestDeskReply` in `services/desk/reply_test.go` (new): an agent public reply sets `waiting_on_customer` and `first_response_unix` once; an internal note is never passed to the mailer; a reply after access removal is refused and posts nothing (`contracts/http-api.md` Errors)
- [ ] T040 [P] [US3] Write `tests/integration/api_desk_test.go` (new): the queue and request endpoints, title edit by agents only, comment with `internal` flag, internal notes omitted for non-agents, desk requests omitted from the Issues API for non-agents (SC-003, US3.4)
- [ ] T041 [P] [US3] Add to `TestDeskVisibility` in `models/issues/`: the issue search option excludes desk requests for non-agents (T045), with a test for a non-agent search by request title (research R10)

### Implementation for User Story 3

- [ ] T042 [US3] Implement the queue query in `models/desk/queue.go` (new): open requests with reporter, last activity, assignee and labels, and filters `unassigned`, `mine`, `waiting` (`desk_request.waiting_on_customer`) and `escalated`. Depends on T007.
- [ ] T043 [US3] Add the Desk queue and request view handlers in `routers/web/repo/desk.go` for `GET /{owner}/{repo}/desk` and `GET /{owner}/{repo}/desk/{index}`; templates `templates/repo/desk/queue.tmpl` and `templates/repo/desk/request.tmpl`. Depends on T042, T022.
- [ ] T044 [US3] Implement public reply and internal note in `services/desk/reply.go` (new): the agent check is repeated at submit time and refuses without posting (403, "You no longer have access to this desk"); a public reply sets `desk_request.waiting_on_customer` and `desk_request.first_response_unix` (first only); internal notes are saved as `CommentTypeDeskInternalNote` and never reach the mailer (FR-014, FR-015). Depends on T012, T013.
- [ ] T045 [US3] Add the issue search option in `models/issues/issue_search.go` that excludes issues with a `desk_request` row, and apply it in the Issues list in `routers/web/repo/issue.go`, the issue API in `routers/api/v1/repo/issue.go`, and global search for non-agents. Read the indexer search path first (`modules/indexer/issue`); if the indexer returns IDs, apply the exclusion in the database query after the indexed search (research R10 risk).
- [ ] T046 [US3] Add the public reply email with quoting of the previous message below the new text in `services/mailer/mail_desk.go` and `templates/mail/desk/reply.tmpl`; the reply carries the request reply address and the stored Message-ID with `In-Reply-To` and `References` (FR-007, FR-012, research R15). Depends on T033, T044.
- [ ] T047 [US3] Send public replies from `services/desk/reply.go` to the reporter and every CC participant by email (FR-014, US3.2) and show them on the request in the portal (spec US3.2, portal reads public comments in US6). Depends on T044, T046.
- [ ] T048 [US3] Parse and apply quick actions for agents in `services/desk/quickactions.go` (new): `/close`, `/reopen`, `/label <name>`, `/assign @user` on their own lines, after the comment is saved (FR-016); non-agent text is stored as plain text. Depends on T044.
- [ ] T049 [US3] Implement close and reopen notices in `services/desk/notify.go` (new): the reporter and CC participants are emailed on close and reopen (FR-028), and agents get watched-repository notifications for new requests and replies (FR-029); verify with an assertion in `tests/integration/api_desk_test.go`. Depends on T046, T048.
- [ ] T050 [US3] Add the API structs in `modules/structs/desk.go` (new) for the request, queue, comment and title patch bodies, following `contracts/http-api.md` response shape. Depends on T001.
- [ ] T051 [US3] Add the API endpoints in `routers/api/v1/repo/desk.go` (new): `GET /repos/{owner}/{repo}/desk/requests` (queue with filters; set `X-Total-Count`), `GET /repos/{owner}/{repo}/desk/requests/{index}`, `PATCH /repos/{owner}/{repo}/desk/requests/{index}` (title, agents only), and `POST /repos/{owner}/{repo}/desk/requests/{index}/comments` (`internal` true or false). Register routes in `routers/api/v1/api.go` and definitions in `routers/api/v1/swagger/options.go`. Depends on T050, T044.
- [ ] T052 [US3] Make the existing issue comment list endpoints in `routers/api/v1/repo/issue_comment.go` pass the viewer to the comment loader (T013), so internal notes are omitted for non-agents (FR-015, SC-003). Depends on T013.
- [ ] T053 [US3] Add the queue and request UI controls in `templates/repo/desk/request.tmpl` and `templates/repo/desk/queue.tmpl`: reply box with public and internal choice, and quick-action help; use `tw-*` utilities and `flex-*` helpers. Depends on T043, T044.
- [ ] T054 [P] [US3] Add the reply box and quick-action helpers in `web_src/js/features/repo-desk.ts` (new) only if the form needs client behavior; use `!` for values that always exist (AGENTS.md)

**Checkpoint**: User Stories 1 to 3 are functional and independently testable. This is the P1 core.

---

## Phase 6: User Story 4 - Customer replies and colleagues join the thread (Priority: P2)

**Goal**: Customer replies to a reply address or to the plain desk address (via `In-Reply-To` or `References`) are added to the request. New addresses become CC participants and account addresses post as the account.

**Independent Test**: Reply to a desk acknowledgement from a new address and confirm the reply appears on the request and the new address receives the next public reply (spec US4 Independent Test).

### Tests for User Story 4

- [ ] T055 [P] [US4] Write `TestDeskThreading` in `services/desk/thread_test.go` (new): matching uses only stored Message-IDs from `In-Reply-To` and `References`, never the subject (research R3); a disabled or missing desk opens a new request in the desk the message was sent to (spec edge case)
- [ ] T056 [US4] Add cases to `tests/integration/desk_intake_test.go`: a customer reply to a request's reply address adds a public comment and a closed request reopens with one customer reopen (`desk_request.customer_reopens`); a threaded message from an unknown address adds a CC participant (`desk_participant.added_by` `thread`); a threaded message from an account address posts as that account; duplicate threaded delivery creates no second comment

### Implementation for User Story 4

- [ ] T057 [US4] Implement the desk-reply path in `services/desk/thread.go` (new): verify the desk-reply token (T026); drop and log when the desk is disabled; add the message as a public comment; reopen a closed request and increment `desk_request.customer_reopens`; clear `waiting_on_customer` (data-model state transitions). Depends on T026, T044.
- [ ] T058 [US4] Implement threading lookup in `services/desk/thread.go`: match `In-Reply-To` or `References` against `desk_message.message_id`; a message with no match and the plain desk address opens a new request (T030); a match whose desk is missing or disabled opens a new request in the desk the message was sent to (research R3). Depends on T057, T030.
- [ ] T059 [US4] Add participants on thread in `services/desk/thread.go`: a sender not yet a participant becomes `desk_participant` with `role` `cc` and `added_by` `thread` (FR-010); a sender matching an account posts as that account (FR-011); enforce the unique `(request_id, email)` rule. Depends on T057.
- [ ] T060 [US4] Route the desk-reply and threading paths in `services/mailer/incoming/incoming_handler.go` (threading when there is no token but a stored Message-ID is referenced, step 3 of `contracts/email-intake.md`). Depends on T028, T058.
- [ ] T061 [US4] Apply agent quick actions in email replies from `services/desk/quickactions.go` (T048) on the threaded path; only desk agents' lines are processed. Depends on T048, T057.

**Checkpoint**: User Story 4 is functional and independently testable.

---

## Phase 7: User Story 5 - Escalation to engineering without code access (Priority: P2)

**Goal**: An agent escalates a request to a same-owner repository the agent cannot access. The engineering issue carries a back-link; its comments and state changes appear on the request as internal notes.

**Independent Test**: As an agent with no access to a target repository, escalate a request to it; confirm the engineering issue exists with a back-link, that a comment on it appears on the request as an internal note, and that closing it is shown on the request (spec US5 Independent Test).

### Tests for User Story 5

- [ ] T062 [P] [US5] Write `TestDeskEscalation` in `services/desk/escalation_test.go` (new): the checks run in order (agent, organization owner, same owner, target exists, request open); a failed check creates no issue; the bot creates the issue and labels in the target repository (research R5, FR-018, FR-021); a personal desk is refused
- [ ] T063 [US5] Add cases to `tests/integration/desk_intake_test.go`: an escalation opens an issue with a back-link and a comment on it appears as an internal note naming the commenter (US5.1, US5.3); a non-agent `/escalate` in email creates no escalation (US5.6)

### Implementation for User Story 5

- [ ] T064 [US5] Implement escalation in `services/desk/escalation.go` (new): checks in the order of research R5; create the issue as the desk bot with the request title, agent summary, request labels (created in the target when missing) and a link back to the request; record `desk_escalation` (`target_issue_id` is kept after deletion); run in `db.WithTx()`. The bot is not added to any team (research R5). Depends on T010, T012.
- [ ] T065 [US5] Copy escalated-issue comments back to the request in `services/issue/` (hook in the comment function) as `CommentTypeDeskInternalNote` naming the commenter; skip comments that originated on the request so there is no loop (FR-020, research R17). Depends on T009, T064.
- [ ] T066 [US5] Record close and reopen of an escalated issue as an internal note on the request in the status-change function in `services/issue/` (FR-020); update the escalation state shown on the request. Depends on T064.
- [ ] T067 [US5] Show the escalation as unavailable when the target issue or repository is deleted, in the query in `models/desk/escalation.go` (new) with a left join, keeping the history (spec edge case, `contracts/http-api.md` `unavailable`). Depends on T007, T064.
- [ ] T068 [US5] Add the escalation handler `POST /{owner}/{repo}/desk/{index}/escalate` in `routers/web/repo/desk.go` (fields `target`, `summary`; 422 when the target is missing or not in the same owner, `contracts/http-api.md` Errors) and the partial `templates/repo/desk/escalation.tmpl`. Depends on T064.
- [ ] T069 [US5] Show the escalated issue's reference, title and state on the request in `templates/repo/desk/request.tmpl` (FR-019). Depends on T067, T043.
- [ ] T070 [US5] Add the escalation API endpoint `POST /repos/{owner}/{repo}/desk/requests/{index}/escalations` in `routers/api/v1/repo/desk.go` with body `{ "target", "summary" }` (201). Depends on T064, T051.
- [ ] T071 [US5] Add `/escalate <owner>/<repo>` on its own line for agents in `services/desk/quickactions.go`, for both the web and the email paths (FR-016, FR-021, US5.5); non-agents' `/escalate` is ignored (US5.6). Depends on T048, T064.

**Checkpoint**: User Story 5 is functional and independently testable.

---

## Phase 8: User Story 6 - Customer follows requests in the portal (Priority: P2)

**Goal**: A customer without an account enters an email address, receives a single-use 7-day sign-in link, and sees all their requests across desks with replies and attachments. They can reply and upload files.

**Independent Test**: Request the sign-in link for an address that has requests, follow it, and confirm the requests, replies and attachments are listed and a reply can be added (spec US6 Independent Test).

### Tests for User Story 6

- [ ] T072 [P] [US6] Write `TestDeskPortal` in `services/desk/portal_test.go` (new): a link is single-use (`desk_portal_link.used_unix`) and expires at 7 days (`desk_portal_link.expires_unix`); a session lists requests across desks excluding disabled desks; internal notes and agents are never shown (FR-022, FR-023, FR-025)
- [ ] T073 [US6] Write `tests/integration/desk_portal_test.go` (new): the link request returns the same response for addresses with and without requests (FR-022, SC-007); a used or expired link shows "request a new link" and no requests (US6.5)

### Implementation for User Story 6

- [ ] T074 [US6] Implement portal link and session persistence in `models/desk/portal.go` (new): SHA-256 of the random token stored as `desk_portal_link.token_hash` and `desk_portal_session.token_hash`; lowercased `desk_portal_link.email` and `desk_portal_session.email`; `desk_portal_session.expires_unix` set to 7 days after creation, `desk_portal_link.expires_unix` per T075. Depends on T007.
- [ ] T075 [US6] Implement the portal service in `services/desk/portal.go` (new): issue a link (send the email only if the address has requests); open a link in a transaction that marks it used (FR-025); create and end sessions (7 days, research R13); list requests across desks for the session email. Depends on T005, T074.
- [ ] T076 [US6] Add the sign-in email in `services/mailer/mail_desk.go` and `templates/mail/desk/signin.tmpl`. Depends on T033, T075.
- [ ] T077 [US6] Add the portal handlers in `routers/web/desk/portal.go` (new): `GET /desk/portal`, `POST /desk/portal/link`, `GET /desk/portal/signin/{token}` (sets the 7-day session cookie), `POST /desk/portal/signout`; register in `routers/web/web.go`. Depends on T075.
- [ ] T078 [US6] Add the portal list and reply pages in `routers/web/desk/portal.go` and templates `templates/desk/portal.tmpl`, `templates/desk/portal_signin.tmpl`: list requests with public replies and attachments; the reply and attachment upload `POST /desk/portal/requests/{id}/comments` add a public comment through `services/desk/reply.go` (FR-024). Depends on T077, T044.
- [ ] T079 [US6] Ensure the portal never shows internal notes, disabled desks, or desk agents in `services/desk/portal.go` (FR-015, `contracts/http-api.md` Portal). Depends on T075, T013.

**Checkpoint**: User Story 6 is functional and independently testable.

---

## Phase 9: User Story 7 - Registered customer sees requests in their account (Priority: P2)

**Goal**: A customer whose email belongs to a Gitea account sees their requests under **My requests** on the dashboard, and agents see one history per reporter across the account's addresses.

**Independent Test**: Open a request from the address of an existing account and confirm it appears under **My requests** for that account (spec US7 Independent Test).

### Tests for User Story 7

- [ ] T080 [P] [US7] Write `TestDeskReporterHistory` in `services/desk/history_test.go` (new): a request from a primary or activated secondary address, or threaded from one, is listed for the account; an unactivated secondary address is not used; an agent sees one history across the account's addresses (US7.1, US7.2)

### Implementation for User Story 7

- [ ] T081 [US7] Implement the reporter history query in `services/desk/history.go` (new): requests where `desk_request.poster_user_id` is the account, or a `desk_participant` row has the account's `user_id` or an email matching the account's primary or activated emails. Depends on T007.
- [ ] T082 [US7] Add the My requests tab to the dashboard in `routers/web/user/home.go` and the template `templates/user/dashboard/desk_requests.tmpl` (FR-026). Depends on T081.
- [ ] T083 [US7] Show the reporter's combined history in the request view for agents in `templates/repo/desk/request.tmpl` (US7.2). Depends on T081, T043.

**Checkpoint**: User Story 7 is functional and independently testable.

---

## Phase 10: User Story 8 - Customer opens a request from the web form (Priority: P3)

**Goal**: A visitor fills in the desk's web form and gets the same request and acknowledgement as an email from the same address.

**Independent Test**: Enable the web form, submit it from an address with no account, and confirm the request and acknowledgement match those of an email (spec US8 Independent Test).

### Tests for User Story 8

- [ ] T084 [US8] Add cases to `tests/integration/desk_intake_test.go`: a valid web form submission creates a request exactly as an email from that address does (FR-027); a form that is disabled says so and creates nothing (US8.3)

### Implementation for User Story 8

- [ ] T085 [US8] Add the form handlers in `routers/web/desk/form.go` (new): `GET` and `POST /{owner}/{repo}/desk/new`, using the instance's captcha as the other public forms do (`setting.Service.CaptchaType`); a disabled form returns the "not available" page. Depends on T004.
- [ ] T086 [US8] Call the intake function (T030) from the form handler with source `web_form` and the form's email as the reporter; the form name is written as the first line of the first comment body, since `data-model.md` has no name column (recorded in `research.md` R14). Depends on T030, T085.
- [ ] T087 [US8] Create the form template `templates/desk/form.tmpl` with fields name, email, subject, description and attachments, and the disabled message; `tw-*` utilities only. Depends on T085.

**Checkpoint**: All user stories are functional and independently testable.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Generated artifacts, strings, lint and end-to-end verification

- [ ] T088 Write the e2e test `tests/e2e/desk.test.ts` (new): admin enables the desk, grants Service Desk to a team, and an agent works a request through an internal note and a public reply, with semantic locators (role and label); keep it within the per-test budget (AGENTS.md)
- [ ] T089 [P] Add the English UI strings for all desk pages to `options/locale/locale_en-US.json` only (other locales sync automatically)
- [ ] T090 [P] Run `make generate-swagger` after the API changes in T051, T070
- [ ] T091 Run `make fmt`, then `make lint-go`, `make lint-templates`, `make lint-js` and `make lint-css` on the changed files and fix the causes, not the linters
- [ ] T092 Run the unit and integration test commands in `specs/001-service-desk/quickstart.md` sections 2 and 3, and the e2e command in section 4
- [ ] T093 Run the quickstart manual checks in `specs/001-service-desk/quickstart.md` section 5 on a local instance and record the result
- [ ] T094 [P] Verify that the desk unit grants no code, pull request or other repository access with the tests from T014, and that SC-003 holds across email, portal, web form and API paths
- [ ] T095 Check that every new `.go` file has the 2026 copyright header, and that no TS file uses `?.` or `??` on a value that always exists (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 10)**: Depend on Foundational
- **Polish (Final Phase)**: Depends on the user stories that it verifies

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational; no story dependencies
- **US2 (P1)**: Starts after Foundational; uses the desk configuration of US1 (T017) for enable state and images, so T017 and T022 should land first
- **US3 (P1)**: Uses the intake of US2 (T030) and the desk tab of US1 (T022)
- **US4 (P2)**: Uses the reply path and quoting of US3 (T044, T046)
- **US5 (P2)**: Uses the agent quick actions of US3 (T048) and the email path of US4 (T061)
- **US6 (P2)**: Uses the public reply service of US3 (T044) and the mail helper of US2 (T033)
- **US7 (P2)**: Uses the request model only (T007)
- **US8 (P3)**: Uses the intake of US2 (T030)

### Within Each User Story

- Tests are written first and fail before implementation
- Models before services; services before handlers; handlers before templates

### Parallel Opportunities

- T002, T004, T005, T006, T007, T009, T010, T011, T014, T015 can run in parallel within Phase 2 (T008 waits for T007)
- Story test tasks marked [P] (T023 and T024, T038 to T041, T055, T062, T072, T080) can run in parallel within their story
- US6 and US7 can run in parallel after US3 is complete, as they touch different files
- Polish tasks T089 and T090 can run in parallel

---

## Parallel Example: User Story 2

```bash
# Launch the unit tests for the story together:
Task: "TestDeskTokens in services/mailer/token/"
Task: "TestDeskIntake in services/desk/intake_test.go"

# Launch independent implementation work together:
Task: "Add desk tokens in services/mailer/token/token.go"
Task: "Add HTML to text conversion in modules/htmlutil/html2text.go"
Task: "Add images handling in services/desk/images.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 to 3)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phases 3 to 5: US1, US2, US3 (all P1)
4. **STOP and VALIDATE**: run the P1 checks in quickstart.md sections 2 to 3
5. Ship behind the desk being disabled by default (plan, Phasing)

US1 alone is only an admin setting, so the MVP is the three P1 stories together; the template's "typically just US1" does not fit this feature.

### Incremental Delivery

1. Foundation → P1 MVP (US1 to US3)
2. Add US4 and US5 (threading and escalation, P2)
3. Add US6 and US7 (portal and account history, P2)
4. Add US8 (web form, P3)
5. Polish

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to its user story for traceability
- Each user story is independently completable and testable
- Security review is required before GA for the desk bot escalation path (research R5) and for unverified sender attribution (spec Assumptions); these are not implementation tasks
- Decisions made without a reviewer are listed in `research.md` ("Decisions taken without a reviewer")

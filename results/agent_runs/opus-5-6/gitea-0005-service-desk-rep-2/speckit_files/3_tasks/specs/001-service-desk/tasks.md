# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included, because the spec sets test-based success criteria (SC-003, SC-005 to SC-007) and the plan names the tests. They are kept few, as `AGENTS.md` asks: unit tests for isolated logic, one integration test per story, one shared visibility test.

**Organization**: Tasks are grouped by user story. Stories 7, 2 and 1 are all P1 and are ordered by dependency: a desk must exist before requests can be worked, and requests must be workable before customers can write in.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the neighboring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: User story from spec.md (US1 to US7)
- `R1` to `R36` are decisions in research.md; `FR-0xx` and `SC-0xx` are in spec.md.
- Fields are cited as `table.field` and defined in data-model.md, which is the only source for their rules.

## Rules for every task

- Read the guide in `docs/` for the area before changing it, and follow `AGENTS.md`.
- Add new texts to `options/locale/locale_en-US.json` only, in the task that uses them. This file is shared, so parallel tasks must merge their additions there.
- Run `make fmt` after Go changes and the matching `make lint-*` before finishing.
- `models/servicedesk` may import `models/issues`, never the reverse. Lower packages that must know about desks use the issue flag, the comment type or the unit.
- Anything not visible to a person returns the same "not found" as something that does not exist.
- A task that adds a table holding request or desk data also extends `models/servicedesk/delete.go`, once T044 has created it.

---

## Phase 1: Setup

**Purpose**: Settings and the open prior-art check

- [ ] T001 Check how GitHub handles comparable behavior (reply-by-email addresses, private notes, transferring or linking issues across repositories) and add the findings with links to "Prior art" in `specs/001-service-desk/research.md`. If a finding contradicts a decision, add it to "Decisions to confirm" there; do not change the design
- [ ] T002 [P] Add the `[service_desk]` settings with defaults and startup validation from `contracts/configuration.md` in `modules/setting/service_desk.go`, load them from `modules/setting/setting.go`, cover defaults, invalid limits and the 24-hour session maximum in `modules/setting/service_desk_test.go`, and document them in `custom/conf/app.example.ini`
- [ ] T003 Add `TRUSTED_AUTHSERV_IDS` in `modules/setting/incoming_email.go` and `custom/conf/app.example.ini`, and report a `REPLY_TO_ADDRESS` with more than 25 characters around `%{token}` in the local part as a startup problem. Do this only when Service Desk and incoming mail are both enabled, so existing instances keep starting (depends on T002)

---

## Phase 2: Foundational (Visibility)

**Purpose**: Requests are protected on every surface before any can be created. Ordinary issues behave exactly as before.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and permission

- [ ] T004 Create migration 370 in `modelmigration/v29/v370.go` with all 16 tables, the unique constraints and indexes of data-model.md and the `issue.is_desk_request` column, register it in `modelmigration/migrations.go`, and test it in `modelmigration/v29/v370_test.go`, including that existing issues get `false`
- [ ] T005 Add the request flag in `models/issues/issue.go` and `CommentTypeInternalNote` (39) with its name in `models/issues/comment.go`, following data-model.md `issue.is_desk_request` and the `comment` row of "Changes to existing models". Refuse the note type on ordinary issues and any later change of either value (depends on T004)
- [ ] T006 [P] Add unit `TypeServiceDesk` (11) in `models/unit/unit.go` following the `repo_unit` row of "Changes to existing models" in data-model.md: globally disabled while the instance switch is off, never a default unit. Exclude it from anonymous and public access in `models/perm/access/repo_permission.go` and `routers/web/repo/setting/public_access.go`, and from Actions token permissions in `services/actions/permission_parser.go`
- [ ] T007 In `models/perm/access/repo_permission.go`, add the agent check of R4, set only where an individual user's permission is computed, and replace `CanReadIssuesOrPulls(bool)` and `CanWriteIssuesOrPulls(bool)` with methods taking the issue through a small interface (R3). Extend `models/perm/access/repo_permission_test.go` for: write on Service Desk or Issues is an agent; read level, missing or disabled unit, Actions token, deploy key and anonymous are not (depends on T005, T006)

### Permission callers

The build is broken from T007 until T012 is done; merge these tasks together. In each file also convert direct `unit.TypeIssues` checks that guard one specific issue.

- [ ] T008 [P] Convert callers in `models/issues/issue_label.go`, `models/issues/issue_update.go` and `models/issues/issue_xref.go`; being the poster of a request grants nothing (FR-009)
- [ ] T009 [P] Convert callers in `services/context/repo.go`, `services/convert/issue.go`, `services/issue/{commit,issue,label,comments}.go`, `services/mailer/incoming/incoming_handler.go`, `services/markup/renderhelper_issueicontitle.go` and `services/projects/issue.go`
- [ ] T010 [P] Convert callers in `routers/api/v1/repo/issue*.go` and `routers/api/v1/shared/project.go`. All existing issue, comment, timeline, label and attachment endpoints return 404 for requests, also to agents (R31)
- [ ] T011 [P] Convert callers in `routers/web/repo/{compare,issue,issue_list,issue_timetrack,issue_content_history,issue_dependency,issue_page_meta,milestone,issue_view,pull,projects,issue_comment}.go`. Check agents before posters everywhere, so a customer with an account cannot edit or close a request, and return 404 from content history to non-agents
- [ ] T012 Search `templates/` for uses of the changed methods and unit checks on an issue, and convert them, starting with `templates/repo/issue/filters.tmpl` and `templates/shared/issuelist.tmpl` (depends on T008, T009, T010, T011)

### Default exclusion

- [ ] T013 Exclude requests by default in the loaders and searches of `models/issues/issue.go`, `models/issues/issue_list.go`, `models/issues/issue_search.go` and `models/issues/issue_stats.go`, with an explicit option that takes the repositories where the caller verified the agent (R2). `GetIssueByID` stays unrestricted; check the issue in each web and API caller that passes a user-supplied ID (depends on T012)
- [ ] T014 [P] Exclude requests from milestone, label, repository and project counts, including recalculation, in `models/issues/milestone.go`, `models/issues/milestone_list.go`, `models/issues/label.go`, `models/repostats/repo.go`, `models/repo/repo.go`, `models/project/issue.go` and `models/unittest/consistency.go`. Creating, closing, reopening and deleting a request must not change stored counts (`models/issues/issue_update.go`, `services/issue/issue.go`) (depends on T013)
- [ ] T015 [P] Exclude requests from raw queries on `issue` in `models/activities/{action,repo_activity,statistic,user_heatmap}.go`, `models/organization/org_worktime.go`, `models/issues/{tracked_time,stopwatch,dependency}.go` and `models/repo/user_repo.go` (poster filter), then search `models/`, `services/` and `routers/` for further joins (depends on T013)
- [ ] T016 [P] Never index requests and never return them from shared search in `modules/indexer/issues/util.go`, `modules/indexer/issues/indexer.go`, `modules/indexer/issues/db/` and `services/indexer/notify.go`; expose the restricted database search for the Desk tab (R8) (depends on T013)
- [ ] T017 [P] Hide requests in references: titles in `services/markup/renderhelper_issueicontitle.go`, "referenced from" entries in `models/issues/issue_xref.go` and `routers/web/repo/issue_view.go`, previews in `routers/web/repo/issue.go`, and suggestions in `services/issue/suggestion.go`, `routers/web/repo/{issue_poster,mention}.go`. In `services/issue/commit.go` and `models/issues/issue_xref.go`, commit and pull request keywords change a request only if the actor is an agent (R10) (depends on T013)
- [ ] T018 [P] Leave request cards and their counts out of project boards for non-agents, and list requests on milestone pages for agents only, in `services/projects/issue.go`, `routers/web/repo/projects.go`, `routers/web/org/projects.go`, `routers/api/v1/shared/project.go` and `routers/web/repo/milestone.go` (depends on T013)
- [ ] T019 Refuse dependencies, time tracking, pinning, locking, moving and conversion for requests (R9, FR-039) in `models/issues/{dependency,tracked_time,stopwatch,issue_pin,issue_lock}.go`, and hide their controls in `templates/repo/issue/sidebar/` (depends on T015, same files)
- [ ] T020 [P] Check the message an attachment belongs to when serving, linking or deleting it: agents only for requests, uploader only while unlinked (R24). Change `GetAttachmentLinkedTypeAndRepoID` in `services/repository/repository.go`, `routers/web/repo/attachment.go` and, where needed, `models/repo/attachment.go` (depends on T013)

### Events

- [ ] T021 Deliver request events only to notifiers that declare support, in `services/notify/notifier.go`, `services/notify/null.go` and `services/notify/notify.go`; test in `services/notify/notify_test.go` that a notifier without the declaration gets nothing (R7) (depends on T005)
- [ ] T022 Opt in for in-app notifications and agent mail, filtering recipients to current agents: `services/uinotification/notify.go`, `services/mailer/notify.go`, `services/mailer/mail_issue.go` and `SendIssueAssignedMail`. Filter stored notifications when read or counted in `models/activities/notification.go`, `models/activities/notification_list.go`, `routers/web/user/notification.go` and `routers/api/v1/notify/`. Webhooks, feeds, Actions, project workflows, the indexer and `services/audit/notifier.go` stay out (FR-040, FR-041, FR-073) (depends on T021, T007)

### Proof

- [ ] T023 Write `TestServiceDeskVisibility` in `tests/integration/service_desk_test.go`: insert a request, a note and an attachment with a unique text through the models, then visit every surface of `contracts/visibility.md` on a public and a private repository as anonymous visitor, reader, code-only member and agent, with the desk on and with the instance switch off. Later stories extend this test with their surfaces and roles (depends on all of Phase 2)

**Checkpoint**: Existing tests pass unchanged and the visibility test finds no trace of a request for non-agents. Nothing visible has changed for users.

---

## Phase 3: User Story 7 - An admin sets up a desk (Priority: P1)

**Goal**: A repository admin can enable, configure and disable a desk and choose agent teams.

**Independent Test**: Enable a desk on an organization repository, choose a team, and check the shown address, permissions and audit log (quickstart scenario 1).

- [ ] T024 [P] [US7] Create the desk model with enable, disable and update functions in `models/servicedesk/desk.go`, validating per data-model.md `service_desk.repo_id`, `service_desk.is_enabled`, `service_desk.confirmation_text`, `service_desk.public_addresses`, `service_desk.is_form_enabled` and `service_desk.download_images`. Disabling keeps unit and data (R5)
- [ ] T025 [P] [US7] Create desk addresses in `models/servicedesk/address.go`: the `desk-<owner>-<repo>` default, the shortened form with random suffix, rotation, and lookup of the current address, per data-model.md `service_desk_address.token` and `service_desk_address.is_current` (R11). Add the startup check that stored addresses still fit the 64-character local part. Cover ambiguous names, long names and reserved old addresses in `models/servicedesk/address_test.go`
- [ ] T026 [P] [US7] Create the bot link model in `models/servicedesk/bot.go` per data-model.md `service_desk_bot.owner_id` and `service_desk_bot.user_id`, and creation of the login-prohibited bot user with a free name in `services/servicedesk/bot.go`. Never reuse an existing account (R27)
- [ ] T027 [US7] Refuse access tokens, SSH and GPG keys, team, organization and collaborator membership, and enabling login for desk bots in `models/auth/access_token.go`, `models/asymkey/{ssh_key,gpg_key_add}.go`, `services/org/team.go`, `models/organization/org.go`, `services/repository/collaboration.go` and `services/user/update.go`. These packages cannot import `models/servicedesk`, so add the lookup by table name in `models/user/user.go`. Remove the bot link with its owner in `services/user/delete.go` and `services/org/org.go` (depends on T026)
- [ ] T028 [P] [US7] Define all new actions of `contracts/configuration.md` "Audit events" in `models/audit/action.go`; later tasks only record them
- [ ] T029 [US7] Implement enabling (unit, address, bot), disabling and updating with audit events in `services/servicedesk/settings.go`; a desk cannot be enabled while the instance switch is off or the repository is archived (depends on T024, T025, T026, T028)
- [ ] T030 [US7] Rotate the desk address on repository rename and transfer in `services/repository/transfer.go`, and for all desks of a renamed user or organization in `RenameUser` in `services/user/user.go`. Create `DeleteDeskByRepoID` in `models/servicedesk/desk.go` and call it from `services/repository/delete.go` (depends on T024, T025)
- [ ] T031 [US7] Add `GET` and `POST /{owner}/{repo}/settings/service_desk` in `routers/web/repo/setting/service_desk.go` and `routers/web/web.go`, with actions `enable`, `disable`, `update`, `add_team` and `remove_team` as in `contracts/web-routes.md`. Team actions use `services/repository/repo_team.go`, today's authority check and the existing audit actions; teams with access to all repositories cannot be removed (R6) (depends on T029)
- [ ] T032 [US7] Create the page in `templates/repo/settings/service_desk.tmpl` and its entry in `templates/repo/settings/navbar.tmpl`: desk address, incoming mail and trusted server status, forwarding reminder, teams with the warning about their other permissions. Check that the new permission is offered in `templates/org/team/new.tmpl` (depends on T031)
- [ ] T033 [US7] Write `TestServiceDeskSettings` in `tests/integration/service_desk_test.go`: enable, colliding names get different addresses, team added, audit entries, non-admin refused, bot refused a token and team, rename and transfer give a new address, disabled desk keeps requests hidden (depends on T031, T030, T027)

**Checkpoint**: A desk can be enabled and configured. It does not receive anything yet.

---

## Phase 4: User Story 2 - An agent works the queue and discusses internally (Priority: P1)

**Goal**: Agents work requests in the Desk tab with private notes, public replies, triage and quick actions.

**Independent Test**: With an agent, a participant and an unrelated reader, add a note and a public reply and inspect every place each can see the request. Requests are created through the service function until Story 1 adds email; checks of customer email and portal follow in Stories 1 and 4.

### Models

- [ ] T034 [P] [US2] Create the request model in `models/servicedesk/request.go` per data-model.md `service_desk_request.issue_id`, `service_desk_request.public_id`, `service_desk_request.reporter_name`, `service_desk_request.reporter_email`, `service_desk_request.reporter_lower_email`, `service_desk_request.source`, `service_desk_request.is_verified`, `service_desk_request.last_public_by_agent`, `service_desk_request.first_public_reply_unix`, `service_desk_request.reopened_count` and `service_desk_request.skipped_participants`, with the transitions of data-model.md "State transitions", Request
- [ ] T035 [P] [US2] Create the participant model in `models/servicedesk/participant.go` per data-model.md `service_desk_participant.name`, `service_desk_participant.email`, `service_desk_participant.lower_email`, `service_desk_participant.role`, `service_desk_participant.added_via`, `service_desk_participant.added_by_email`, `service_desk_participant.added_by_user_id`, `service_desk_participant.removed_unix` and `service_desk_participant.removed_by_user_id`
- [ ] T036 [P] [US2] Create message details in `models/servicedesk/message.go` per data-model.md `service_desk_message.comment_id`, `service_desk_message.channel`, `service_desk_message.sender_name`, `service_desk_message.sender_email`, `service_desk_message.is_verified` and `service_desk_message.is_customer`
- [ ] T037 [P] [US2] Create reply keys in `models/servicedesk/reply_key.go` per data-model.md `service_desk_reply_key.secret` and `service_desk_reply_key.retired_unix`, with atomic replacement of the current key
- [ ] T038 [P] [US2] Create the escalation model in `models/servicedesk/escalation.go` per data-model.md `service_desk_escalation.target_issue_id` and `service_desk_escalation.is_target_gone`; this story needs it only for the queue filter

### Services

- [ ] T039 [US2] Implement `CreateRequest` and `AddParticipantMessage` in `services/servicedesk/request.go`. In one transaction they store issue or comment, request, participants, message details and first reply key; the author is the bot unless the caller passes a verified account (R17). Apply the title and participant limits of `contracts/email.md` "Limits on content", leave out this instance's desk and reply addresses and the desk's public addresses (FR-010), handle reopening on a participant's message, and create no mentions, cross-references or quick actions from customer content (FR-012). Refuse if the desk is not accepting messages (depends on T034, T035, T036, T037)
- [ ] T040 [US2] Implement adding and removing CC participants in `services/servicedesk/participants.go`: validation, the same address exclusions as T039, a `system` note naming who caused each change, a new reply key and an audit event on removal (FR-010, FR-019) (depends on T039)
- [ ] T041 [US2] Implement agent public replies and internal notes, with an optional state change, in `services/servicedesk/reply.go`. The kind cannot change later; `services/issue/comments.go` must keep it on edit. Public replies are refused while the desk is off; notes and triage still work (R5) (depends on T039)
- [ ] T042 [US2] Implement the quick action parser and runner in `services/servicedesk/quick_action.go` for `/close`, `/reopen`, `/label` and `/assign`, per `contracts/email.md` "Quick actions" and R26. `/escalate` is recognized and reported as unavailable until T086. Cover quotes, code blocks, unknown labels and an empty remainder in `services/servicedesk/quick_action_test.go` (depends on T041)
- [ ] T043 [P] [US2] Allow only agents as assignees of requests in `services/issue/assignee.go` and `models/issues/assignees.go`, and offer only agents in `routers/web/repo/issue_page_meta.go` and in `@` suggestions on desk pages (FR-034, R10)
- [ ] T044 [US2] Extend issue deletion in `services/issue/issue.go` with `DeleteRequestData` in the new `models/servicedesk/delete.go` and use it for repository deletion too. Also delete files attached to comments, for all issues, and cover that in `services/issue/issue_test.go` (R35, FR-050) (depends on T039, T038)

### Rendering and pages

- [ ] T045 [P] [US2] Add a render option in `modules/markup/render.go` and `modules/markup/html_node.go` that replaces external media by a marker with the URL as plain text, and one that disables repository shorthand links and mentions; set them for requests in `services/markup/renderhelper.go`. Test both in `modules/markup/html_test.go` (R10, R23)
- [ ] T046 [P] [US2] Add middleware in `routers/common/service_desk.go` that sends the `Content-Security-Policy` header of R23, limiting images and media to the instance, `data:` and the configured storage and avatar hosts
- [ ] T047 [US2] Add `GET /{owner}/{repo}/desk` in `routers/web/repo/service_desk.go` and `routers/web/web.go` for agents only, with all filters of `contracts/web-routes.md` including `escalated`, search through the restricted database search, sorting and paging (depends on T039, T038)
- [ ] T048 [US2] Add `GET /desk/{index}`, `POST /desk/{index}/comments`, participant routes, `POST /desk/attachments` and `POST /desk/{index}/delete` (repository admins, with audit event) in `routers/web/repo/service_desk.go`. Reuse the handlers of `routers/web/repo/issue_view.go` through a loader that serves only requests, and redirect agents from `/issues/{index}` and `/pulls/{index}` (R25). List the reporter's other requests in this desk by address and by all activated addresses of the account (FR-067). Apply T046 (depends on T047, T040, T042, T044, T046)
- [ ] T049 [US2] Let the existing title, label, milestone, project, assignee and due date routes work for agents who have only the Service Desk permission, in `routers/web/web.go` and `routers/web/repo/{issue,issue_label,milestone,projects}.go`. Check every selected item and reject the whole bulk action if one is not permitted (depends on T048)
- [ ] T050 [US2] Create `templates/repo/desk/list.tmpl` with reporter, last activity, assignee and labels, and the Desk tab with its count for agents in `templates/repo/header.tmpl` (depends on T047)
- [ ] T051 [US2] Create `templates/repo/desk/view.tmpl` and its parts for details, participants, other requests and composer, reusing `templates/repo/issue/view_content/`. Mark unverified senders on the request and each message, style notes distinctly, list recipients of a public reply and show quick action failures (FR-008, FR-028, FR-029) (depends on T048, T045)
- [ ] T052 [US2] Implement the composer in `web_src/js/features/service-desk.ts`, registered in `web_src/js/index.ts`: no preselected kind, button text and style follow the kind. Add styles in `web_src/css/repo/service-desk.css` and a test in `web_src/js/features/service-desk.test.ts` (depends on T051)
- [ ] T053 [US2] Write `TestServiceDeskWorkspace` in `tests/integration/service_desk_test.go`: a desk-only agent on a private repository can work requests and gets 404 for code, issues and pull requests; desk routes never serve ordinary issues; filters; note stays a note after editing; non-agent assignee refused; participant removal; deletion leaves no rows or files. Extend `TestServiceDeskVisibility` with contact details and desk routes (depends on T049, T051)

**Checkpoint**: Agents can work requests created through the service function; notes and requests are invisible to everyone else.

---

## Phase 5: User Story 1 - A customer emails support and gets an answer (Priority: P1)

**Goal**: Email creates requests, replies thread onto them, and participants get answers by email.

**Independent Test**: Email an enabled desk from an address with no account, reply as agent, reply again as customer, and check that everything is on one request and the customer received the answer (quickstart scenarios 2, 3 and 9).

### Models and rules

- [ ] T054 [P] [US1] Create mail references in `models/servicedesk/mail.go` per data-model.md `service_desk_mail.desk_id`, `service_desk_mail.message_hash`, `service_desk_mail.direction` and `service_desk_mail.message_id`. Deleting a request keeps the row with `service_desk_mail.request_id` 0 (R14, R15)
- [ ] T055 [P] [US1] Create hourly counters with an atomic conditional update in `models/servicedesk/rate_limit.go` per data-model.md `service_desk_rate_limit.scope`, `service_desk_rate_limit.key_hash` and `service_desk_rate_limit.window_unix`. Refused messages are counted in a separate scope per desk; keep counters at least 24 hours for the settings page. Test concurrent use and IPv6 /64 grouping in `models/servicedesk/rate_limit_test.go` (R20)
- [ ] T056 [P] [US1] Create the remote image model in `models/servicedesk/image.go` per data-model.md `service_desk_image.id`, `service_desk_image.issue_id`, `service_desk_image.comment_id`, `service_desk_image.url`, `service_desk_image.state`, `service_desk_image.reason`, `service_desk_image.attachment_id` and `service_desk_image.attempts`
- [ ] T057 [P] [US1] Create the customer view query in `models/servicedesk/customer_view.go`, naming exactly the fields and comment types of data-model.md "Customer view", plus a lookup of the previous public message. Test in `models/servicedesk/customer_view_test.go` that notes and their attachments are never returned

### Intake

- [ ] T058 [P] [US1] Implement sender verification in `services/mailer/incoming/verify.go` with `github.com/emersion/go-msgauth/authres` v0.7.2 (add it and run `make tidy`) and account lookup per R16 and R17. Test forged lower headers, untrusted servers, several `From` addresses, domain mismatch and accounts that may not sign in, in `services/mailer/incoming/verify_test.go` (FR-006, FR-007)
- [ ] T059 [US1] Convert HTML-only messages with `github.com/JohannesKaufmann/html-to-markdown/v2` v2.5.3 (add it and run `make tidy`) in `services/mailer/incoming/html.go`; new requests keep the full text, replies use `services/mailer/incoming/reply.go` (R18, FR-020, FR-021). Keep the content of existing reply-by-email unchanged (after T058, both change `go.mod`)
- [ ] T060 [P] [US1] Implement address and reference resolution in the order of R13 in `services/mailer/incoming/address.go`, reading all listed headers and never sending an answer. Test in `services/mailer/incoming/address_test.go` with a table of message headers as sent by Outlook, Gmail and Apple Mail, forwarded threads, added colleagues, guessed and old addresses, and an agent replying with support in Cc (SC-003, SC-006)
- [ ] T061 [US1] Implement image handling in `services/servicedesk/images.go` per R21 and R22: placeholders for linked images, embedded images stored at once, trackers dropped, downloads in a queue through `modules/egress`, limits of FR-024, type checked by content, interrupted jobs queued again. With `download_images` off, linked images only get the marker (FR-026). Hook it into `CreateRequest` and `AddParticipantMessage` so that portal and form use it too. Test internal addresses, redirects, slow, oversized and non-image responses in `services/servicedesk/images_test.go` (SC-007) (depends on T056)
- [ ] T062 [US1] Resolve `desk-image:<id>` when rendering in `services/markup/renderhelper.go`, only within its own issue: stored attachment, or marker with the reason for agents and without it for customers (FR-025) (depends on T061, T045)
- [ ] T063 [US1] Implement the desk mail handler in `services/servicedesk/intake.go` following the table in `contracts/email.md` "Incoming": new request, threaded message, old keys, participants from `To` and `Cc`, allowed attachments and a `system` note for skipped ones, limits per sender and desk. Store the mail hash in the same transaction. Log the result at debug level without content or address secrets (FR-003, FR-004, FR-014 to FR-019, FR-078) (depends on T060, T058, T059, T061, T054, T055)
- [ ] T064 [US1] Call the resolver and the desk handler from `processMessages` in `services/mailer/incoming/incoming.go`. Personal reply and unsubscribe tokens keep working unchanged; processed messages are deleted as today, messages over a limit stay in the mailbox (depends on T063)
- [ ] T065 [US1] In `services/mailer/incoming/incoming_handler.go`, post an agent's reply through `services/servicedesk/reply.go` as a note if the notification was about a note and as a public reply otherwise, run quick actions from new text only, and email failures to the agent. Reject people who are no longer agents (FR-031, FR-032) (depends on T042)

### Outgoing mail

- [ ] T066 [US1] Build customer mail in `services/mailer/mail_service_desk.go` with templates in `templates/mail/servicedesk/` for confirmation, public reply and closed or reopened, with the headers and content of `contracts/email.md` "Outgoing to participants". Store each random `Message-ID` as mail reference. Keep bodies and reply addresses out of the trace log in `services/mailer/sender/message.go` (R30, FR-072, FR-075, FR-078) (depends on T057, T054)
- [ ] T067 [US1] Create the desk notifier in `services/servicedesk/notifier.go` and start it in `routers/init.go`: confirmations (CC participants only if the sender is verified, limited per recipient), public replies, and state changes, joined with a reply into one email. No mail to the author, one per person and event, none if only quick actions were written (FR-011, FR-033, FR-074) (depends on T066, T055)
- [ ] T068 [US1] State in agent notifications whether a reply becomes a note or goes to the customer, in `services/mailer/mail_issue_common.go` and `templates/mail/repo/issue/default.tmpl`, and send agents who are participants only the customer mail for public events (FR-032, FR-074) (depends on T067)
- [ ] T069 [US1] Show the number of messages held back by limits in the last 24 hours in `routers/web/repo/setting/service_desk.go` and `templates/repo/settings/service_desk.tmpl` (depends on T055)
- [ ] T070 [P] [US1] Add the daily task `cleanup_service_desk` in `services/cron/tasks_basic.go`, removing expired limit counters; T072 adds tokens and sessions (depends on T055)
- [ ] T071 [US1] Write `TestServiceDeskEmail` in `tests/integration/service_desk_test.go`: the five acceptance scenarios, the same message twice, reply to a closed and to a deleted request, removed participant, automatic reply, public support address in `To`, quick actions in customer text, and that the quoted message is never a note (depends on T064, T065, T068)

**Checkpoint**: The email loop works. Confirmations link to the portal, so do not release before Phase 6 is done.

---

## Phase 6: User Story 4 - A customer follows requests in the portal (Priority: P2)

**Goal**: Customers sign in with an emailed link and read and answer their requests without an account.

**Independent Test**: Request a link for an address that is reporter on one request and CC on another desk's request, and check that exactly those two are listed and can be answered (quickstart scenario 6).

- [ ] T072 [P] [US4] Create portal tokens and sessions in `models/servicedesk/portal.go` per data-model.md `service_desk_portal_token.token_hash`, `service_desk_portal_token.expires_unix`, `service_desk_portal_token.used_unix`, `service_desk_portal_session.session_hash` and `service_desk_portal_session.expires_unix`. Use a token with one conditional update and add expired rows to the cleanup in `services/cron/tasks_basic.go`. Test double use and expiry in `models/servicedesk/portal_test.go`
- [ ] T073 [US4] Implement link requests, sign-in, sign-out and access from current participants in `services/servicedesk/portal.go`. The link is queued whether or not the address is known; the response never depends on it. Limit per address silently and per client with 429. Add the sign-in email to `services/mailer/mail_service_desk.go` and `templates/mail/servicedesk/` (R32, FR-061 to FR-064) (depends on T072)
- [ ] T074 [US4] Add the `/-/desk` portal routes of `contracts/web-routes.md` "Customers" in `routers/web/servicedesk/portal.go` and `routers/web/web.go`, outside `RequireSignInViewStrict`, with the listed response headers and the header from T046. The session cookie is separate from Gitea's login (depends on T073, T046)
- [ ] T075 [US4] Implement the shared customer view handler in `routers/web/servicedesk/request.go`: view, reply with files through `AddParticipantMessage` as a verified sender, reopening, and attachments of public messages only. Without a session every ID shows the address entry with status 200 (FR-037, FR-065, FR-076) (depends on T074, T057)
- [ ] T076 [US4] Create `templates/servicedesk/{base,entry,sign_in,list,request}.tmpl` showing only customer view fields and the desk's name, and read the token from the URL fragment on confirmation in `web_src/js/features/service-desk.ts` (depends on T075)
- [ ] T077 [US4] Write `TestServiceDeskPortal` in `tests/integration/service_desk_test.go`: the five acceptance scenarios, use with `REQUIRE_SIGNIN_VIEW`, identical responses for known and unknown addresses, and loading the page not using up the link. Extend `TestServiceDeskVisibility` with the participant role on all surfaces (SC-005) (depends on T076)

**Checkpoint**: First releasable version: setup, workspace, email and portal.

---

## Phase 7: User Story 5 - A visitor uses the web form (Priority: P2)

**Goal**: Signed-out visitors can submit a request with files from a web page.

**Independent Test**: Enable the form, submit it signed out, and check request, attachments and confirmation email (quickstart scenario 7).

- [ ] T078 [US5] Add `GET` and `POST /-/desk/form/{owner}/{repo}` in `routers/web/servicedesk/form.go` and `routers/web/web.go`, outside `RequireSignInViewStrict` and with the portal's headers. Use the captcha of `services/context/captcha.go`, the limits per client, sender and desk, the attachment rules, and `CreateRequest` with source `web`. Verified only for a signed-in user's own activated address (R33, FR-068 to FR-071)
- [ ] T079 [US5] Create `templates/servicedesk/form.tmpl` and its submission in `web_src/js/features/service-desk.ts`; files are sent with the form, and input stays after a failed captcha or validation (depends on T078)
- [ ] T080 [US5] Add the form switch with audit events and the form's address to `services/servicedesk/settings.go` and `templates/repo/settings/service_desk.tmpl` (depends on T078)
- [ ] T081 [US5] Write `TestServiceDeskForm` in `tests/integration/service_desk_test.go`: the four acceptance scenarios, a private repository with `REQUIRE_SIGNIN_VIEW`, the same answer for an address with and without account, 404 for unknown and renamed repositories, and the client limit (depends on T079, T080)

**Checkpoint**: Requests can be submitted without email.

---

## Phase 8: User Story 3 - An agent escalates a bug to engineering (Priority: P2)

**Goal**: Agents open issues in repositories the owner allowed, and engineering updates appear on the request.

**Independent Test**: As an agent without access to a private repository of the same owner, escalate a request, comment on and close the new issue as engineer, and check what the agent sees and still cannot see (quickstart scenario 5).

- [ ] T082 [P] [US3] Create the escalation scope in `models/servicedesk/escalation_scope.go` per data-model.md `service_desk_escalation_scope.desk_id`, `service_desk_escalation_scope.owner_id`, `service_desk_escalation_scope.mode`, `service_desk_escalation_repo.desk_id` and `service_desk_escalation_repo.repo_id`, with a check that also covers a changed owner. Reset the scope on transfer in `services/repository/transfer.go`
- [ ] T083 [P] [US3] Create the map of copied comments in `models/servicedesk/copied_comment.go` per data-model.md `service_desk_copied_comment.escalation_id` and `service_desk_copied_comment.source_comment_id`
- [ ] T084 [US3] Add the `escalation_scope` action, for owners only and with audit event, to `services/servicedesk/settings.go`, `routers/web/repo/setting/service_desk.go` and `templates/repo/settings/service_desk.tmpl`, telling the owner what agents will see (FR-051) (depends on T082)
- [ ] T085 [US3] Implement escalation in `services/servicedesk/escalation.go`: check agent, desk, scope and target at each use, then create only the issue and missing labels as the bot. The body names the agent, links back by plain URL, carries the sharing notice, and has no active mentions or references. Refuse the desk's own repository, and refuse every unavailable target with the same error; a public target needs confirmation. Record the audit event (R28, FR-052 to FR-055, FR-058, FR-060) (depends on T082)
- [ ] T086 [US3] Run `/escalate` from `services/servicedesk/quick_action.go`: in notes only, the rest of the comment is the summary, public targets refused with a pointer to the dialog. Extend `services/servicedesk/quick_action_test.go` (depends on T085)
- [ ] T087 [US3] Copy new, edited and deleted comments, closing and reopening of escalated issues as notes naming their author in `services/servicedesk/notifier.go` (create and register it in `routers/init.go` if Story 1 has not done so), checking scope, owner and desk for each event. Mention attachments without copying them, trigger no actions or references, and mark deleted or moved targets as gone (R29, FR-057, FR-059) (depends on T085, T083)
- [ ] T088 [US3] Add `GET /desk/{index}/escalate/repos` and `POST /desk/{index}/escalate` in `routers/web/repo/service_desk.go`, and show each escalation's reference, title and state, read under the current scope, in `templates/repo/desk/view.tmpl` (FR-056). Without a scope no repository names are returned (depends on T085)
- [ ] T089 [US3] Create the dialog in `templates/repo/desk/escalate.tmpl` and `web_src/js/features/service-desk.ts` with editable title and empty summary, repository search and the confirmation for public targets. Show the sharing notice on the escalated issue from the escalation record in `templates/repo/issue/view_content.tmpl` (depends on T088)
- [ ] T090 [US3] Write `TestServiceDeskEscalation` in `tests/integration/service_desk_test.go`: the six acceptance scenarios, copied edit and deletion, withdrawn scope, transferred desk, moved and deleted target, and no customer mail for copies (depends on T086, T087, T089)

**Checkpoint**: Escalation works and grants no access.

---

## Phase 9: User Story 6 - A registered customer sees requests in their account (Priority: P3)

**Goal**: Customers with an account find their requests under My requests.

**Independent Test**: Send a request from an account's activated address to a desk on a private repository and open My requests as that account (quickstart scenario 8).

- [ ] T091 [US6] Add the `/user/requests` routes of `contracts/web-routes.md` "Signed-in customers" in `routers/web/user/requests.go` and `routers/web/web.go`. List by the user's activated addresses, matched on `reporter_lower_email`, and reuse the customer view of `routers/web/servicedesk/request.go` and the header from T046. A CC participant who is not the reporter gets 404 here and uses the portal (FR-066)
- [ ] T092 [US6] Create `templates/user/requests/{list,view}.tmpl` and the menu entry in `templates/base/head_navbar.tmpl`, shown only when Service Desk is on (depends on T091)
- [ ] T093 [US6] Write `TestServiceDeskMyRequests` in `tests/integration/service_desk_test.go`: the three acceptance scenarios, including an unverified request, and access ending when the address is removed from the account (depends on T092)

**Checkpoint**: All user stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: API, webhooks, metrics, documentation and final checks

### API

- [ ] T094 [P] Define the objects of `contracts/api.md` in `modules/structs/service_desk.go`, convert them in `services/convert/service_desk.go`, and register them in `routers/api/v1/swagger/repo.go` and `routers/api/v1/swagger/options.go`
- [ ] T095 Implement the 11 operations of `contracts/api.md` in `routers/api/v1/repo/service_desk.go` and `routers/api/v1/api.go` with the same services as the web pages, its error table, token scopes and `X-Total-Count`. Run `make generate-swagger` (FR-049) (depends on T094)
- [ ] T096 Write `TestAPIServiceDesk` in `tests/integration/api_service_desk_test.go`: each operation, missing scope, public-only and Actions tokens, non-agent, and equal errors for unknown and out-of-scope escalation targets (depends on T095)

### Webhooks

- [ ] T097 [P] Add the `service_desk` event in `modules/webhook/type.go`, `modules/structs/hook.go`, `models/webhook/webhook.go`, `routers/web/repo/setting/webhook.go`, `services/forms/repo_form.go` and `templates/repo/settings/webhook/settings.tmpl`. "All events" does not include it, and the page says so (FR-040)
- [ ] T098 Opt in and send the payloads of `contracts/webhooks.md` in `services/webhook/notifier.go`, `services/webhook/payloader.go` and `services/webhook/general.go`: only to subscribed webhooks, bot as sender of customer messages, nothing for notes, one-line text for chat formats. Test in `services/webhook/webhook_test.go` that an "all events" webhook gets nothing and that no payload has contact details (depends on T097)

### Metrics

- [ ] T099 [P] Add `GET /desk/metrics` with the figures of FR-077 in `services/servicedesk/metrics.go`, `routers/web/repo/service_desk.go` and `templates/repo/desk/metrics.tmpl`; compute the median in Go and test it in `services/servicedesk/metrics_test.go` (R34)

### Release

- [ ] T100 Write one end-to-end test in `tests/e2e/service-desk.test.ts`: enable a desk with the form, submit a request, add a note and a public reply through the composer
- [ ] T101 Search templates, raw SQL and notifiers again for surfaces missing from `contracts/visibility.md`, add any to `TestServiceDeskVisibility`, and check that `models/servicedesk/delete.go` covers every table of data-model.md
- [ ] T102 [P] Draft the admin guide "Setting up Service Desk" and the configuration reference for the separate documentation repository in `specs/001-service-desk/admin-guide.md`: enabling, agent teams, forwarding `support@`, trusted servers that remove forged headers, outbound proxy responsibility, limits, renames (SC-002)
- [ ] T103 Run the commands of "Automated checks" in `specs/001-service-desk/quickstart.md`, also on MySQL, PostgreSQL and MSSQL, and fix failures (depends on all tasks above)
- [ ] T104 Run the ten manual scenarios of `specs/001-service-desk/quickstart.md`, including the log search at trace level, and measure SC-001 and SC-004 (depends on T103)

---

## Dependencies & Execution Order

### Phases

```text
Setup ─ Foundational ─ US7 ─ US2 ─┬─ US1 ─ US4 ─┬─ US5
                                  │             └─ US6
                                  └─ US3
API, webhooks, metrics: after the stories they expose. Final checks: last.
```

| Story | Needs | Why |
|---|---|---|
| US7 (P1) | Foundational | Desk, address and bot |
| US2 (P1) | US7 | Requests belong to a desk |
| US1 (P1) | US2 | Email creates and answers requests |
| US4 (P2) | US1 | Customer view query, sign-in mail and limits |
| US5 (P2) | US1, US4 | Confirmation mail, limits, page layout |
| US3 (P2) | US2 | Notes and quick actions. Independent of email and portal; only the "no customer mail for copies" check in T090 needs US1 |
| US6 (P3) | US1, US4 | Verified senders and customer view |

US1 and US4 must ship in the same release, because confirmations link to the portal.

### Within a phase

- Models, then services, then routes, then pages, then the integration test.
- Parallel tasks share `options/locale/locale_en-US.json`. `routers/web/web.go`, `services/servicedesk/settings.go` and `tests/integration/service_desk_test.go` are also touched by several stories, so merge them one story at a time.

## Parallel Examples

- **Foundational**: T008, T009, T010 and T011 convert callers by layer. After T013, tasks T014, T015, T016, T017, T018 and T020 cover separate surfaces.
- **US7**: T024, T025, T026 and T028 (models and audit actions).
- **US2**: T034 to T038 (models). T045 and T046 can run beside the services.
- **US1**: T054 to T057 (models). T058 and T060 can run side by side.
- **US3**: T082 and T083. The whole story can run beside US1 and US4.
- **US4, US5, US6**: sequential inside each story; US5 and US6 can run side by side.
- **Polish**: T094, T097, T099 and T102.

## Implementation Strategy

**First release (MVP)**: Phases 1 to 6, that is Stories 7, 2, 1 and 4. Story 1 alone is not enough: it needs a desk (7), a place to answer (2), and the portal its confirmations link to (4).

**Then, each on its own**: web form (US5), escalation (US3), My requests (US6), API and webhooks and metrics.

Each phase can be reviewed and merged separately. The instance switch stays off by default, so unfinished stories are not visible. Phase 2 should be its own pull request, with no change in behavior for ordinary issues. Stop at each checkpoint and run the story's independent test.

## Notes

**Decisions made while writing the tasks** (nobody was available to ask):

- P1 stories are ordered 7, 2, 1 by dependency. Escalation (P2) comes before My requests (P3) by priority; the plan lists them the other way round. Neither depends on the other.
- The check of the reply address length applies only when Service Desk and incoming mail are enabled, so that instances not using it are not stopped at startup.
- My requests is limited to requests where the user is the reporter, as FR-066 says. Registered CC participants use the portal.
- The admin guide is drafted under `specs/`, since the documentation repository is not part of this checkout.

**Needed from people before release**: confirmation of the spec's "Deviations from the PRD" and of "Decisions to confirm" in research.md. No task covers this. SC-008 and SC-009 can only be measured during the beta and after release.

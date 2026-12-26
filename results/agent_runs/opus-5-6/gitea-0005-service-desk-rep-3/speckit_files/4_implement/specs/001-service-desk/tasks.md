---

description: "Task list for Service Desk"
---

# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. SC-005 and SC-006 are defined in terms of tests, and plan.md requires each phase to carry its own. Write a story's tests first and see them fail. Keep them few: one integration file per story, unit tests for pure logic.

**Organization**: Grouped by user story. Story 8 (P1) comes first among the P1 stories because nothing works before a desk is enabled.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighboring tasks (different files, no dependency on an unfinished task)
- **[Story]**: User story from spec.md

## Conventions for every task

- `R1` to `R23` refer to research.md, `V1` to `V29` to the numbered surfaces in contracts/visibility.md.
- "data-model.md: `entity.field`" cites the canonical definition of that field. Constraints are defined there and not repeated here.
- Read the guides in `docs/` that AGENTS.md names for the area before changing it.
- Add user-visible strings to `options/locale/locale_en-US.json` in the task that needs them. This shared file does not count against [P].
- Add a `.devtest.yml` file beside each new mail template, like the existing ones in `templates/mail/`.
- Business logic goes in `models/servicedesk` or `services/servicedesk`. `services/issue` and `services/repository` may import only `models/servicedesk`, never `services/servicedesk`.
- Never log message content, reply addresses or sign-in links (FR-060).

---

## Phase 1: Setup

**Purpose**: Migration number and settings

- [X] T001 Check in `modelmigration/migrations.go` that ID 370 is still free. If not, use the next free ID here and in T004, and correct it in `specs/001-service-desk/research.md` (R1), `plan.md` and `data-model.md`
- [X] T002 [P] Add `modules/setting/service_desk.go` with the `[service_desk]` settings and `TRUSTED_AUTHSERV_ID` in `modules/setting/incoming_email.go`, as listed in contracts/webhooks.md. Load them from `modules/setting/setting.go` and document all of them in `custom/conf/app.example.ini`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data, agent permission and invisibility of requests

**⚠️ CRITICAL**: No code that creates requests may be merged before this phase is complete.

### Data and permission

- [X] T003 [P] Add `TypeServiceDesk` (11, `repo.service_desk`) in `models/unit/unit.go`, listed in `AllRepoUnitTypes` and `NotAllowedDefaultRepoUnits` and in no default list (R4). Extend `models/unit/unit_test.go`
- [X] T004 Add migration 370 in `modelmigration/v29/v370.go`, register it in `modelmigration/migrations.go`, and test it in `modelmigration/v29/v370_test.go`. It creates the eight `service_desk*` tables with all indexes of data-model.md and adds the column of data-model.md: `issue.is_service_desk`, using `SyncWithOptions` with `IgnoreDropIndices` (depends on T001)
- [X] T005 [P] Add `IsServiceDesk` to `Issue` in `models/issues/issue.go`, per data-model.md: `issue.is_service_desk`
- [X] T006 [P] Add the desk model with lookups by repository and address in `models/servicedesk/desk.go`, per data-model.md: `service_desk.repo_id`, `service_desk.is_enabled`, `service_desk.address_key`, `service_desk.support_addresses`, `service_desk.auto_reply`, `service_desk.form_enabled`, `service_desk.fetch_remote_images`
- [X] T007 [P] Add the request model with reply token generation and replacement in `models/servicedesk/request.go`, per data-model.md: `service_desk_request.issue_id`, `service_desk_request.repo_id`, `service_desk_request.created_unix`, `service_desk_request.source`, `service_desk_request.reply_token`, `service_desk_request.last_public_from_agent`, `service_desk_request.first_response_unix`, `service_desk_request.customer_reopen_count`
- [X] T008 [P] Add the participant model in `models/servicedesk/participant.go` with the status transitions of data-model.md and the limit checked under a lock on the request that works on all four databases. Fields per data-model.md: `service_desk_participant.issue_id`, `service_desk_participant.lower_email`, `service_desk_participant.email`, `service_desk_participant.name`, `service_desk_participant.role`, `service_desk_participant.added_via`, `service_desk_participant.added_by_participant_id`, `service_desk_participant.status`, `service_desk_participant.unsubscribe_token`, `service_desk_participant.auto_replied_unix`. Test transitions and the limit in `models/servicedesk/participant_test.go`
- [X] T009 [P] Add the message model in `models/servicedesk/message.go`, including "is this comment public" where a missing row means internal, and the latest public message before a given one. Fields per data-model.md: `service_desk_message.issue_id`, `service_desk_message.comment_id`, `service_desk_message.kind`, `service_desk_message.from_agent`, `service_desk_message.sender_email`, `service_desk_message.sender_name`, `service_desk_message.is_verified`, `service_desk_message.source`, `service_desk_message.copied_comment_id`, `service_desk_message.skipped_files`
- [X] T010 [P] Add the escalation model in `models/servicedesk/escalation.go`, per data-model.md: `service_desk_escalation.issue_id`, `service_desk_escalation.target_repo_id`, `service_desk_escalation.target_issue_id`, `service_desk_escalation.target_index`, `service_desk_escalation.creator_id`
- [X] T011 [P] Add three models. `models/servicedesk/sign_in_token.go`, per data-model.md: `service_desk_sign_in_token.token_hash`, `service_desk_sign_in_token.lower_email`, `service_desk_sign_in_token.used_unix`, `service_desk_sign_in_token.expires_unix`. `models/servicedesk/inbound.go`, per data-model.md: `service_desk_inbound.repo_id`, `service_desk_inbound.message_hash`, `service_desk_inbound.created_unix`. `models/servicedesk/rate_limit.go` with the limits of R18, per data-model.md: `service_desk_rate_limit.limit_key`, `service_desk_rate_limit.window_unix`, `service_desk_rate_limit.count`; exceeding a limit records one admin notice per key and window. Test single use and the atomic counter in `models/servicedesk/rate_limit_test.go` and `sign_in_token_test.go`
- [X] T012 [P] Add the "Service Desk" system user (ID `-6`, `gitea:service-desk`) in `models/user/user_system.go`, following `NewActionsUser`, resolvable wherever a stored poster ID is loaded (R6). Extend `models/user/user_system_test.go`
- [X] T013 [P] Define the audit actions of contracts/webhooks.md in `models/audit/action.go`, and check that `organization:team:permission` is recorded when only a team's Service Desk unit changes
- [X] T014 Add the private agent flag and `IsServiceDeskAgent()` in `models/perm/access/repo_permission.go`, set only in `GetIndividualUserRepoPermission` (R4). Add `AgentRepoIDs(ctx, doer)` in `models/servicedesk/agent.go`, consistent with it. In `models/perm/access/repo_permission_test.go` cover: admin, team and individual write, "everyone" write, anonymous, Actions token, deploy key (depends on T003, T006)
- [X] T015 Delete all rows of a request when its issue is deleted, and a message row with its comment, in `services/issue/issue.go` and `services/issue/comments.go` through a helper in `models/servicedesk/delete.go`, following "Deletion" in data-model.md (depends on T006 to T011)

### Invisibility

- [X] T016 Write the table-driven test `tests/integration/service_desk_visibility_test.go` with requests, notes and attachments inserted directly: one case per surface V1 to V28, run as each viewer in contracts/visibility.md, comparing the response with that for a missing issue, and repeated with the desk disabled and the instance setting off. It must fail now and pass at the end of this phase (depends on T004 to T014)
- [X] T017 Add `Issue.CanRead(perm)` and `Issue.CanWrite(perm)` in `models/issues/issue.go` as in contracts/visibility.md, with a unit test in `models/issues/issue_test.go` (depends on T005, T014)
- [X] T018 Add `IssuesOptions.ServiceDesk` in `models/issues/issue_search.go`, apply it in `issue_stats.go` and every other query that builds issue conditions, with requests excluded by default (depends on T005)
- [X] T019 Add `is_service_desk` with the same default exclusion to `modules/indexer/issues/internal/model.go`, `dboptions.go`, `db/`, `bleve/`, `elasticsearch/` and `meilisearch/`, fill it in `modules/indexer/issues/util.go`, and increase the three index versions. Add cases to `modules/indexer/issues/internal/tests/` (depends on T018)
- [X] T020 Add the `ServiceDeskNotifier` marker in `services/notify/notifier.go`, and make every issue and comment event in `services/notify/notify.go` skip unmarked notifiers for requests. Mark UI notifications, mailer, indexer, project automation and audit; leave webhook for T096. Test in `services/notify/notify_test.go` that an unmarked notifier receives nothing (V22, V24, V25) (depends on T005)
- [X] T021 Use `CanRead` and `CanWrite` for the issue page before any redirect, and for actions, comments, edit history, dependencies, locking, pinning, watching and time tracking, in `routers/web/repo/issue*.go` and `CanSelfChangeOrAccessContent` in `services/issue/issue.go`; requests cannot be pinned (V1 to V6) (depends on T017)
- [X] T022 [P] Do the same for all `{index}` and comment `{id}` routes in `routers/api/v1/repo/issue*.go`, and leave requests out of `ListIssues`, `SearchIssues`, `ListRepoIssueComments` and `ListPinnedIssues` for everyone, with the exclusion for comments in `FindCommentsOptions` in `models/issues/comment.go` (V5, V6, V11, V12, R21) (depends on T017, T018)
- [X] T023 [P] Resolve the linked issue and use `CanRead` in `ServeAttachment` in `routers/web/repo/attachment.go` and `GetAttachmentLinkedTypeAndRepoID` in `services/repository/repository.go`, for every attachment URL (V7) (depends on T017)
- [X] T024 Leave requests out of the Issues tab, its counts and author filter for everyone, and include them only for agents in global search, the dashboard and `#` suggestions, in `routers/web/repo/issue_list.go`, `models/repo/user_repo.go`, `routers/web/user/home.go`, `routers/common/issue_filter.go`, `services/issue/suggestion.go` and `models/issues/issue.go` (V8 to V10) (depends on T017, T018)
- [X] T025 [P] Show request cards and count them per viewer in `services/projects/issue.go`, `models/project/issue.go`, `routers/web/repo/projects.go`, `routers/web/org/projects.go` and `routers/api/v1/shared/project.go` (V13) (depends on T018)
- [X] T026 Leave requests out of stored repository, milestone and label counters and their repair queries, and list them per viewer, in `models/issues/issue_update.go`, `milestone.go`, `label.go`, `models/repostats/repo.go`, `models/unittest/consistency.go` and `routers/web/repo/milestone.go` (V14, V15) (depends on T018)
- [X] T027 [P] Check references inside one repository too, in `models/issues/issue_xref.go`, `FilterReadableComments` in `services/issue/comments.go`, `services/convert/issue_comment.go` and `services/markup/renderhelper_issueicontitle.go`. A reference from a request shows only to agents (V16, V17) (depends on T017)
- [X] T028 Require `CanWrite` for closing by commit or pull request in `services/issue/commit.go` and `services/pull/merge.go`, without the poster exception, and limit mentions to agents in `ResolveIssueMentionsByVisibility` in `models/issues/issue_update.go` (V18, V19) (depends on T017, T026)
- [X] T029 [P] Limit notifications to agents on creation and display, and issue email to agents, in `models/activities/notification_list.go`, `routers/web/user/notification.go`, `routers/api/v1/notify/` and `services/mailer/mail_issue.go` (V20, V21, FR-053) (depends on T017)
- [X] T030 [P] Allow only agents as assignees of requests, and ignore the Service Desk unit for assignment to other issues, in `CanBeAssigned` in `models/perm/access/repo_permission.go`, `GetRepoAssignees` in `models/repo/user_repo.go` and `services/issue/assignee.go` (V26) (depends on T014, T024)
- [X] T031 [P] Leave requests out of repository activity and time totals, and show their details only to agents, in `models/activities/repo_activity.go`, `models/issues/tracked_time.go`, `models/issues/stopwatch.go`, `models/organization/org_worktime.go` and `routers/web/user/stop_watch.go` (V23, V27) (depends on T018)
- [X] T032 Search `models/`, `services/`, `routers/` and `templates/` for remaining uses of `CanReadIssuesOrPulls`, `CanWriteIssuesOrPulls` and direct `issue` queries. Convert every use that holds an issue, check V28 in `services/websocket/`, and make `tests/integration/service_desk_visibility_test.go` pass completely (depends on T021 to T031)

**Checkpoint**: Requests inserted in the database are invisible to everyone but agents. No feature is visible yet.

---

## Phase 3: User Story 8 - A desk admin sets up a desk (Priority: P1)

**Goal**: A desk admin enables a desk, picks agent teams, and edits its settings.

**Independent Test**: Enable a desk, configure it, and confirm that non-admins cannot.

### Tests for User Story 8

- [X] T033 [P] [US8] Write `tests/integration/service_desk_settings_test.go`: enable, edit and disable as desk admin; refused for others; Desk tab for agents only; a repository admin cannot change team units; instance setting off gives not found; colliding addresses (`halvard/support-eu`, `halvard-support/eu`) differ; rename keeps the address; transfer disables the desk; audit events

### Implementation for User Story 8

- [X] T034 [US8] Generate desk addresses in `services/servicedesk/address.go`, with a conflict-safe hash suffix, per R7 and data-model.md: `service_desk.address_key`. Also format request addresses there. Unit test in `services/servicedesk/address_test.go`
- [X] T035 [US8] Implement enabling (creates the row and the unit), disabling (keeps both) and updating, with audit events, in `services/servicedesk/desk.go`. Validate input per data-model.md: `service_desk.support_addresses`, `service_desk.auto_reply` (depends on T034)
- [X] T036 [P] [US8] On transfer, disable the desk and drop its address so it is generated again on enabling, in `services/repository/transfer.go`. On deletion, remove all desk rows in `services/repository/delete.go`. Follow data-model.md "States" and "Deletion"; escalation permissions follow in T077
- [X] T037 [P] [US8] Offer only None and Write for Service Desk on the team pages and in the team API, in `routers/web/org/teams.go`, `routers/api/v1/org/team.go`, `templates/org/team/new.tmpl` and `templates/org/team/sidebar.tmpl`. Never offer it in `routers/web/repo/setting/public_access.go`, and reject it there on submission (FR-003). Hide it while the instance setting is off
- [X] T038 [US8] Add the settings page: `routers/web/repo/setting/service_desk.go`, `templates/repo/settings/service_desk.tmpl`, `templates/repo/settings/navbar.tmpl`, a form in `services/forms/repo_form.go` and routes in `routers/web/web.go`, per contracts/web.md. Show the address, or why email intake is unavailable. Fields per data-model.md: `service_desk.is_enabled`, `service_desk.support_addresses`, `service_desk.auto_reply`, `service_desk.fetch_remote_images` (depends on T035)
- [X] T039 [US8] On the same page, list teams that are agents with their other units, and add or remove them on this repository under `CanDoerManageOrgRepoCollaboratorTeam`, with audit events, in `routers/web/repo/setting/service_desk.go` and `services/servicedesk/desk.go` (R5) (depends on T038)
- [X] T040 [US8] Add the Desk tab for agents in `templates/repo/header.tmpl` and a plain paginated list of open requests at `GET /desk` in `routers/web/repo/service_desk.go`, `templates/repo/desk/list.tmpl` and `routers/web/web.go`. Admit holders of only the Service Desk unit; not found for non-agents, for a disabled instance setting and without a desk (depends on T035)

**Checkpoint**: Desks can be set up. They receive nothing yet.

---

## Phase 4: User Story 1 - A customer opens a request by email (Priority: P1) 🎯 MVP

**Goal**: An email to the desk address becomes a request, and participants get a confirmation.

**Independent Test**: Enable a desk, send an email with an attachment and a Cc to the desk address, and check the request, its participants and the confirmation emails.

### Tests for User Story 1

- [X] T041 [P] [US1] Write unit tests in `services/servicedesk/`: `attribution_test.go` (forged, foreign, repeated and missing authentication results, two `From` addresses), `automatic_test.go` (each rule of R11, and mail through a listed group), `html_test.go`
- [X] T042 [P] [US1] Write `services/servicedesk/images_test.go` with a local HTTP server: loopback and redirect to loopback refused, also with a proxy; oversized, slow, SVG and mislabeled responses; no cookies, `Referer` or credentials sent; all failures give one of the two texts of R13
- [X] T043 [P] [US1] Write `tests/integration/service_desk_email_test.go`, feeding messages to the handler: participants, support address excluded, skipped files, duplicate, several desk addresses, disabled and unknown desk, rate limit, unverified sender claiming a user's address, header injection through name and subject, customer text with mentions, references and commands, confirmation without submitted text

### Implementation for User Story 1

- [X] T044 [US1] Collect recipients and choose the target as in contracts/email.md "Incoming" steps 1 and 2, in `services/mailer/incoming/recipient.go` and `incoming.go`. Leave mail without a desk or request address on today's path, and never accept a personal token from `References` for a request. For desk mail, retry temporary failures and leave messages in the mailbox as in R9. Test in `services/mailer/incoming/incoming_test.go`
- [X] T045 [P] [US1] Implement the `Authentication-Results` parser and the choice of author, limited to active accounts allowed to sign in with an activated address, in `services/servicedesk/attribution.go` (R10, FR-011, FR-012), per data-model.md: `service_desk_message.is_verified`
- [X] T046 [P] [US1] Detect automatic, list and own mail in `services/servicedesk/automatic.go` (R11)
- [X] T047 [P] [US1] Convert HTML to Markdown, keeping image positions and dropping scripts, styles, forms and hidden elements, in `services/servicedesk/html.go` (R12)
- [X] T048 [P] [US1] Add `models/renderhelper/service_desk.go` and its test: customer text without mention, reference or commit links, and no external media in any request text (R12). Use it for request bodies and comments in `routers/web/repo/issue_view.go` and in the `body_html`-producing code of `services/convert/`
- [X] T049 [US1] Implement `CreateRequest` in `services/servicedesk/intake.go`: one transaction for issue, side rows, attachments and duplicate check, with customer text excluded from mentions and references, then notification. Apply "Validation" of data-model.md to subject, name, address, attachments and message, and data-model.md: `service_desk_inbound.message_hash`, `service_desk_request.source`, `service_desk_participant.role`, `service_desk_participant.added_via`, `service_desk_message.skipped_files`. It must also serve the web form (depends on T045, T047)
- [X] T050 [US1] Handle desk addresses in `services/mailer/incoming/service_desk_handler.go`: drop, limit, verify, derive participants and create, in the order of contracts/email.md. Over a limit, leave the message in the mailbox (R18). Debug log as in FR-060 (depends on T044, T046, T049)
- [X] T051 [US1] Send the confirmation in `services/servicedesk/participant_mail.go` with `templates/mail/servicedesk/confirmation.tmpl` and the headers of contracts/email.md, one message per person, once each per data-model.md: `service_desk_participant.auto_replied_unix`, within the limit on automatic emails, and not for a disabled desk. The portal link is added in T088 (depends on T049)
- [X] T052 [P] [US1] Add `NewServiceDeskPolicy()` in `modules/egress/policies.go`, with a test in `policies_test.go` (R13)
- [X] T053 [US1] Add the `service_desk` queue and image downloads in `services/servicedesk/images.go` and start it from `routers/init.go`: replace links with stored attachments or the unavailable text, within the limits of R13 and only if the desk allows it, per data-model.md: `service_desk.fetch_remote_images`. Store embedded images directly during intake (depends on T052, T049)
- [X] T054 [US1] Show the recorded sender, the unverified mark, skipped files and a generic avatar on requests, in `templates/repo/issue/view_content.tmpl`, `templates/repo/issue/view_content/comments.tmpl`, `templates/repo/desk/list.tmpl` and `routers/web/repo/issue_view.go`, per data-model.md: `service_desk_message.sender_name`, `service_desk_message.sender_email`, `service_desk_message.is_verified` (depends on T048, T049)
- [X] T055 [P] [US1] Add the cron task `cleanup_service_desk` in `services/cron/tasks_basic.go` and `models/servicedesk/cleanup.go`, with the retention in data-model.md "Deletion"

**Checkpoint**: Emailed requests appear on the Desk tab and are confirmed.

---

## Phase 5: User Story 2 - An agent works a request (Priority: P1)

**Goal**: An agent triages a request, discusses it in notes and answers the customer.

**Independent Test**: With an account whose only grant is the Service Desk unit on the desk repository, triage, annotate and answer a request, then check what the customer received.

### Tests for User Story 2

- [X] T056 [P] [US2] Write `services/servicedesk/quick_action_test.go`: own lines only, code blocks ignored, removal of command lines, comments with only commands
- [X] T057 [P] [US2] Write `tests/integration/service_desk_agent_test.go` with a unit-only agent: queue filters; note reaches no participant; public reply quotes the previous public message and not a note; quick actions with missing permission; emailed reply to a note and to a public message; forged agent `From` runs nothing; an agent who lost access is ignored; no access to code, ordinary issues or label management. Add a unit-only viewer to `tests/integration/service_desk_visibility_test.go`

### Implementation for User Story 2

- [X] T058 [US2] Admit holders of the Service Desk unit to the per-request routes and the label, milestone, project, assignee and status routes in `routers/web/web.go`, and to the per-issue routes in `routers/api/v1/api.go`, as in contracts/web.md. Lists, creation, and label and milestone management stay closed, and handlers rely on `CanRead` and `CanWrite`
- [X] T059 [US2] Implement `CreateAgentMessage` in `services/servicedesk/message.go`: comment and kind in one transaction, then notification, updating data-model.md: `service_desk_request.last_public_from_agent`, `service_desk_request.first_response_unix`. Make `CreateIssueComment` in `services/issue/comments.go` refuse requests (R14), per data-model.md: `service_desk_message.kind`, `service_desk_message.from_agent`
- [X] T060 [US2] Make customer text read-only, forbid adding files to a request's body and changing a message's kind, and never email on edits, in `services/servicedesk/message.go`, `routers/web/repo/issue.go`, `issue_comment.go`, and `routers/api/v1/repo/issue.go`, `issue_comment.go`, `issue_attachment.go`, `issue_comment_attachment.go`, with the statuses of contracts/api.md (depends on T059)
- [X] T061 [US2] Parse and run `/close`, `/reopen`, `/label` and `/assign` after saving, each with the permission of the same action in the UI, in `services/servicedesk/quick_action.go`. Remove command lines before storing public replies, on creation and on edit, and return failures to the caller (R15) (depends on T059)
- [X] T062 [US2] Require the choice between public reply and internal note in `routers/web/repo/issue_comment.go`, `services/forms/repo_form.go` and `templates/repo/issue/view_content.tmpl`, make it clearly visible while writing with `web_src/js/features/service-desk.ts` and `web_src/css/repo/service-desk.css`, mark notes in the timeline, and show quick action failures to the agent only. Closing with a comment must send it with the chosen kind (depends on T061)
- [X] T063 [P] [US2] Add `service_desk_visibility` and `service_desk_errors` to comment creation and responses in `modules/structs/issue_comment.go`, `routers/api/v1/repo/issue_comment.go` and `services/convert/issue_comment.go`, with the default of contracts/api.md (depends on T061, T060)
- [X] T064 [US2] Email public replies, closing and reopening to active participants in `services/servicedesk/notifier.go` and `participant_mail.go`, with `templates/mail/servicedesk/reply.tmpl` and `status.tmpl`, as in contracts/email.md: quote, embedded images, names of other files, nothing for a disabled desk (FR-051). Register the notifier with the marker of T020 (depends on T059)
- [X] T065 [P] [US2] State in agent emails whether a reply becomes a note or goes to the customer, in `services/mailer/mail_issue_common.go` and `templates/mail/repo/issue/default.tmpl` (FR-028) (depends on T059)
- [X] T066 [US2] For requests, let `ReplyHandler` in `services/mailer/incoming/incoming_handler.go` check agent permission now, derive the kind from the referenced message, call `CreateAgentMessage`, and email quick action failures to the agent alone (contracts/email.md) (depends on T061)
- [X] T067 [US2] Complete the queue with reporter, last activity, assignee, labels, search and the filters of FR-025, in `routers/web/repo/service_desk.go`, `models/servicedesk/request_list.go` and `templates/repo/desk/list.tmpl` (depends on T059)
- [X] T068 [US2] Add a sidebar section with reporter, source, participants and reply address in `templates/repo/issue/view_content/sidebar_service_desk.tmpl`, included from `sidebar.tmpl`, with data prepared in `routers/web/repo/issue_view.go`. Hide pinning and other actions not available for requests

**Checkpoint**: Minimum usable service desk: requests arrive and are answered.

---

## Phase 6: User Story 3 - Customers and colleagues continue the thread by email (Priority: P1)

**Goal**: Replies join the request, colleagues can join, and agents control who takes part.

**Independent Test**: Reply as the reporter, then from a second address using the forwarded reply address, and check the thread, the participants and later deliveries.

### Tests for User Story 3

- [X] T069 [P] [US3] Write `tests/integration/service_desk_thread_test.go`: every row of the table "Message to a request address" in contracts/email.md; message to the desk address with a valid, an invented and a replaced identifier; changed letter case; participant limit; bottom-posted reply; who is emailed (R20); unsubscribe with one click; repository renamed

### Implementation for User Story 3

- [X] T070 [US3] Implement `AddParticipantMessage` in `services/servicedesk/message.go`, serving email and later the portal: join, reopen, hold or refuse as in contracts/email.md, updating data-model.md: `service_desk_request.customer_reopen_count`, `service_desk_request.last_public_from_agent`, `service_desk_message.kind`, and joining per data-model.md: `service_desk_participant.added_via`, `service_desk_participant.added_by_participant_id`, `service_desk_participant.status`
- [X] T071 [US3] Handle request addresses and thread identifiers (R8) in `services/mailer/incoming/service_desk_handler.go`, with limits, duplicate check, `extractReply` and its fallback (R12), new `To` and `Cc` addresses, and the "locked" answer at most once per hour with `templates/mail/servicedesk/locked.tmpl` (depends on T070)
- [X] T072 [US3] Email a customer's message to the other active participants as in R20, in `services/servicedesk/notifier.go` and `participant_mail.go` (depends on T070)
- [X] T073 [US3] Add, restore and remove participants, replace the reply address, and accept or discard held messages, in `services/servicedesk/participant.go`, `routers/web/repo/service_desk.go` and `routers/web/web.go`, per contracts/web.md and data-model.md: `service_desk_participant.status`, `service_desk_request.reply_token` (depends on T070)
- [X] T074 [US3] Show these controls, how each person joined, and held messages with accept and discard, in `templates/repo/issue/view_content/sidebar_service_desk.tmpl` and `comments.tmpl` (depends on T073)
- [X] T075 [US3] Add unsubscribing in `routers/web/servicedesk/unsubscribe.go`, `templates/servicedesk/unsubscribe.tmpl` and `routers/web/web.go`, exempt only its `POST` from cross-origin protection, and add the link and headers of contracts/email.md in `participant_mail.go`, per data-model.md: `service_desk_participant.unsubscribe_token`

**Checkpoint**: All P1 stories work. This is the P1 release of plan.md.

---

## Phase 7: User Story 4 - An agent escalates to engineering (Priority: P2)

**Goal**: An agent hands a request to a repository they cannot access and follows its progress.

**Independent Test**: As an agent without access to a private repository that accepts escalations, escalate a request, comment on and close the resulting issue as an engineer, and check the request.

### Tests for User Story 4

- [X] T076 [P] [US4] Write `tests/integration/service_desk_escalation_test.go`: the three permission modes; unknown and disallowed target give the same answer; warning for a wider audience; quick action refused for a public target; missing labels created; back-link gives nothing to the engineer; comment copied, edited, deleted; closed and reopened; permission withdrawn, target archived, transferred and deleted; agent gains no access; reporter details appear nowhere in the target

### Implementation for User Story 4

- [X] T077 [US4] Store and check the escalation permission in `models/servicedesk/escalation_permission.go` with a key in `models/user/setting_options.go`, per data-model.md: `service_desk.escalation.mode`, `service_desk.escalation.repo_ids` (section "Escalation permission"). Drop a repository from it on transfer and deletion in `services/repository/transfer.go` and `delete.go`
- [X] T078 [US4] Add the owner pages in `routers/web/org/setting/service_desk.go`, `routers/web/user/setting/service_desk.go`, a shared `routers/web/shared/servicedesk/escalation.go`, `templates/org/settings/service_desk.tmpl`, `templates/user/settings/service_desk.tmpl` with both navbars, and `routers/web/web.go`, with audit events. Show the permission read-only on `templates/repo/settings/service_desk.tmpl` (depends on T077)
- [X] T079 [US4] Implement `Escalate` in `services/servicedesk/escalation.go`: check the target, warn about a wider audience, open the issue as the desk bot with title, summary, labels, back-link and the notice of FR-041, without references or mentions from the summary (R16, FR-038, FR-039), per data-model.md: `service_desk_escalation.target_issue_id`, `service_desk_escalation.target_index` (depends on T077)
- [X] T080 [P] [US4] Copy comments, edits, deletions, closing, reopening and deletion of the target to internal notes in `services/servicedesk/escalation_notifier.go`, checking the permission for each event, without attachments, per data-model.md: `service_desk_message.copied_comment_id`, `service_desk_message.source` (depends on T079)
- [X] T081 [P] [US4] Add the target list and dialog with editable title and summary and the warning, in `routers/web/repo/service_desk.go`, `routers/web/web.go`, `templates/repo/desk/escalate.tmpl` and `web_src/js/features/service-desk.ts`, and show escalations with title and state, or "no longer shared" or "no longer available", in `templates/repo/issue/view_content/sidebar_service_desk.tmpl` (contracts/web.md, FR-037, FR-040) (depends on T079)
- [X] T082 [P] [US4] Add `/escalate <owner>/<repo>` in `services/servicedesk/quick_action.go`, and refuse it for targets with a wider audience with a pointer to the dialog (FR-038) (depends on T079)

**Checkpoint**: Requests can be escalated and followed.

---

## Phase 8: User Story 5 - A customer follows requests in the portal (Priority: P2)

**Goal**: A customer signs in with an emailed link and sees every request they take part in.

**Independent Test**: Request a link, sign in, and check the listed requests, visible content, reply and upload.

### Tests for User Story 5

- [X] T083 [P] [US5] Write `tests/integration/service_desk_portal_test.go`: same answer for known and unknown addresses; `GET` does not consume a link; used and expired link; no token in stored rows; requests of two desks; hidden content of the table "Participant view"; other request and attachment give not found; reply reopens; removal ends access at once; session expiry, sign-out and no access to the rest of Gitea; headers of contracts/web.md

### Implementation for User Story 5

- [X] T084 [US5] Create sign-in links through the queue, always and with the limits of R18, and consume them, in `services/servicedesk/sign_in.go`, with `templates/mail/servicedesk/sign_in.tmpl` (R17), per data-model.md: `service_desk_sign_in_token.token_hash`, `service_desk_sign_in_token.used_unix`, `service_desk_sign_in_token.expires_unix`
- [X] T085 [P] [US5] Build the shared participant view in `services/servicedesk/participant_view.go`, returning only what contracts/web.md "Participant view" allows, and render it with `templates/servicedesk/request.tmpl`. Unit test in `services/servicedesk/participant_view_test.go` that notes, held messages and unclassified comments never appear, per data-model.md: `service_desk_message.kind`
- [X] T086 [US5] Add the address form, sign-in, sign-out and session handling in `routers/web/servicedesk/sign_in.go`, `templates/servicedesk/sign_in.tmpl` and `routers/web/web.go`, and the script that moves the fragment into the form in `web_src/js/features/service-desk.ts`. Use the captcha settings and regenerate the session (R17) (depends on T084)
- [X] T087 [US5] Add the request list, request page, reply with files and attachment download in `routers/web/servicedesk/portal.go`, `templates/servicedesk/list.tmpl` and `routers/web/web.go`, checking participation on every request and replying through `AddParticipantMessage` as a verified sender (depends on T085, T086)
- [X] T088 [US5] Add the link to the portal entry page, never a sign-in link, to `templates/mail/servicedesk/confirmation.tmpl`, `reply.tmpl` and `status.tmpl` (FR-047) (depends on T087)

**Checkpoint**: Customers can follow all their requests without an account.

---

## Phase 9: User Story 6 - A customer uses the web form (Priority: P2)

**Goal**: A visitor opens a request from a form.

**Independent Test**: Enable the form, submit it signed out, and compare the request with an emailed one.

### Tests for User Story 6

- [X] T089 [P] [US6] Write `tests/integration/service_desk_form_test.go`: signed-out request is unverified even with a user's address; signed-in user with a confirmed and with a foreign address; files over the limits; rate limit by address and network source; disabled form, desk and instance setting give not found; a private desk shows only its name

### Implementation for User Story 6

- [X] T090 [US6] Add the form in `routers/web/servicedesk/form.go`, `services/forms/service_desk_form.go`, `templates/servicedesk/new.tmpl` and `routers/web/web.go`, with captcha, files in the same submission, limits of R18 and `CreateRequest`. The author is an account only if signed in with that confirmed address (FR-049, FR-050)
- [X] T091 [US6] Add the form switch with its audit event and the form's link to `routers/web/repo/setting/service_desk.go` and `templates/repo/settings/service_desk.tmpl`, per data-model.md: `service_desk.form_enabled` (depends on T090)

**Checkpoint**: Desks work without incoming email.

---

## Phase 10: User Story 7 - A registered customer sees requests in their account (Priority: P2)

**Goal**: Users find their requests under My requests, and agents see one history per account.

**Independent Test**: Send requests from two confirmed addresses of one account and check My requests and the agent's view.

### Tests for User Story 7

- [X] T092 [P] [US7] Write `tests/integration/service_desk_my_requests_test.go`: two confirmed addresses, unconfirmed and removed address, no access to the private repository or the normal issue page, a portal session gives no access here and the reverse, agent history limited to desks where they are an agent

### Implementation for User Story 7

- [X] T093 [US7] Add My requests with list, request page, reply and attachments in `routers/web/user/service_desk.go`, `routers/web/web.go`, `templates/servicedesk/my_requests.tmpl` and the user menu in `templates/base/head_navbar.tmpl`, reusing the participant view of T085 and finding requests through activated addresses, per data-model.md: `service_desk_participant.lower_email`, `service_desk_participant.status`
- [X] T094 [P] [US7] Show the reporter's linked account and their other requests, with unverified ones marked, on the request page: query in `models/servicedesk/history.go` limited to `AgentRepoIDs`, output in `routers/web/repo/issue_view.go` and `templates/repo/issue/view_content/sidebar_service_desk.tmpl` (FR-048)

**Checkpoint**: All user stories work.

---

## Phase 11: Integrations, Polish & Cross-Cutting Concerns

- [X] T095 Add the operations of contracts/api.md in `modules/structs/service_desk.go`, `services/convert/service_desk.go`, `routers/api/v1/repo/service_desk.go`, `routers/api/v1/swagger/` and `routers/api/v1/api.go`, calling the services used by the web UI. Run `make generate-swagger`. Test access, pagination, optional `PATCH` fields and the equal 422 answers in `tests/integration/api_service_desk_test.go` (FR-055)
- [X] T096 [P] Add `service_desk_request` and `service_desk_comment` in `modules/webhook/type.go`, `models/webhook/webhook.go` (`HasEvent`), `services/webhook/notifier.go` (with the marker of T020) and its chat formats, `services/forms/repo_form.go`, `routers/web/repo/setting/webhook.go`, `routers/api/v1/utils/hook.go` and `templates/repo/settings/webhook/settings.tmpl`, with the payload rules of contracts/webhooks.md. In `tests/integration/repo_webhook_test.go` test that "All events" sends nothing, and that notes, addresses and the count of notes never appear (FR-054)
- [X] T097 [P] Show the counters of FR-059 on the Desk tab, for the last 90 days as in plan.md, in `models/servicedesk/statistics.go`, `routers/web/repo/service_desk.go` and `templates/repo/desk/list.tmpl`, per data-model.md: `service_desk_request.first_response_unix`, `service_desk_request.customer_reopen_count`, `service_desk_request.source`. Unit test the median in `models/servicedesk/statistics_test.go`
- [X] T098 [P] Write the admin guide `docs/service-desk.md` with the topics of FR-062, the need for the mail server to remove forged authentication results, a review of who has issue write access, and the network rules for images
- [X] T099 [P] Write `tests/e2e/service-desk.test.ts`: choosing reply or note, the escalation dialog with its warning, and portal sign-in through a link with a fragment
- [X] T100 Extend `tests/integration/service_desk_visibility_test.go` with the participant view (V29), the new API and webhooks, and a request with a reporter who has an account, an escalation and a held message (SC-005) (depends on T095, T096)
- [X] T101 Run `make fmt`, `make lint-go lint-js lint-css lint-templates`, `make generate-swagger swagger-check`, `make test-migration` and the unit and integration tests of `specs/001-service-desk/quickstart.md`, the latter also with `GITEA_TEST_DATABASE` set to `mysql`, `pgsql` and `mssql`. Fix causes, and report any database that could not be tested
- [X] T102 Go through the scenarios of `specs/001-service-desk/quickstart.md` on a running instance with the test mail server, including the SC-001 measurement with 100 messages and slow images, and fix what fails (depends on T101)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup → Foundational → US8 → US1 ┬→ US2 ┬→ US3 → US5 → US7
                                 │      └→ US4
                                 └→ US6
All stories → Phase 11
```

- **US8** needs only the foundation.
- **US1** needs a desk from US8.
- **US2** can be built and tested with requests inserted directly. It needs the participant email of T051 for replies.
- **US3** needs the mail routing of US1 and the messages of US2.
- **US4** needs US2. It does not need US3 and can start in parallel with it.
- **US5** needs `AddParticipantMessage` (T070) of US3.
- **US6** needs `CreateRequest` (T049) of US1 only, and can start once US1 is done.
- **US7** needs the participant view (T085) of US5.

### Within each story

Tests first, then models, services, routes and templates. Tasks without [P] run in the listed order.

### Shared files

US4, US5, US6 and US7 all touch `routers/web/web.go`. US4 and US5 touch `web_src/js/features/service-desk.ts`. US4 and US7 touch `sidebar_service_desk.tmpl`, US4 and US6 the repository settings page. Merge these in small steps when working in parallel.

## Parallel Opportunities

- **Foundational**: the models T006 to T011 with T012 and T013; after T017 and T018, the surfaces T022, T023, T025, T027, T029 and T031
- **US8**: T036 and T037 beside the settings page
- **US1**: T045, T046, T047, T048, T052, T055
- **US2**: T063 and T065 once their dependencies are done
- **US3**: the test T069 beside T070; the rest shares files
- **US4**: T080, T081 and T082 use different files once T079 is done
- **US5**: T084 and T085 use different files
- **US6**: test T089 beside T090
- **US7**: T093 and T094
- **Phase 11**: T096, T097, T098, T099

### Example: User Story 1

```text
Task: "Authentication-Results parser and author choice in services/servicedesk/attribution.go"
Task: "Automatic and list mail detection in services/servicedesk/automatic.go"
Task: "HTML to Markdown in services/servicedesk/html.go"
Task: "Render helper in models/renderhelper/service_desk.go"
Task: "Egress policy in modules/egress/policies.go"
```

---

## Implementation Strategy

### MVP

1. Phases 1 and 2. Stop and check that the visibility test passes completely.
2. US8 and US1: emailed requests arrive and are confirmed. This is the smallest increment that can be demonstrated.
3. US2: agents can answer. This is the smallest increment worth using.

### Incremental delivery

1. P1 release: add US3.
2. Add US4, US5, US6 and US7 in any order the dependencies allow. Each is complete on its own.
3. Phase 11 before a general release. T096 and T095 can move forward if a pilot needs them.

---

## Requirement Coverage

| Requirements | Tasks |
|---|---|
| FR-001 to FR-006 | T002, T003, T012, T014, T037, T038, T039, T040, T058 |
| FR-007 to FR-014 | T034, T044, T045, T049, T050, T054 |
| FR-015 to FR-018 | T048, T047, T052, T053, T046 |
| FR-019 to FR-024 | T070, T071, T073, T074, T075 |
| FR-025 to FR-030 | T067, T059, T060, T062, T065, T066, T061 |
| FR-031 to FR-035 | T016 to T032, T085, T100 |
| FR-036 to FR-042 | T077, T078, T079, T080, T081, T082 |
| FR-043 to FR-048 | T084, T086, T087, T088, T093, T094 |
| FR-049, FR-050 | T090, T091 |
| FR-051 to FR-055 | T064, T072, T051, T029, T096, T095, T063 |
| FR-056 to FR-062 | T011, T050, T013, T097, T015, T098 |

## Decisions Made Here

- **Tests are included**, for the reasons at the top.
- **A plain request list comes with US8**, so that the Desk tab of its first scenario leads somewhere and US1 can be checked. US2 completes it.
- **Portal links are added to emails in US5** (T088), not in US1. Before that they would lead to a missing page. The link in US1 scenario 1 is therefore complete only with US5. In a release without the portal, participants see the names of non-image files in replies but cannot download them.
- **Setup scenarios that name later features** are completed there: form and portal without email (US8 scenario 3) in US5 and US6, the audit event for escalation targets (US8 scenario 4) in US4.
- **Agents see a person's history** in the sidebar of the request page. FR-048 requires it, but contracts/web.md names no place for it.

## Not Covered by Tasks

These need people or outside systems:

- The four decisions under "Need a decision" in plan.md, above all the release target.
- The companion pull request to the documentation repository for the new settings.
- Replies from real mail clients (SC-004), link-rewriting products (SC-008), and adoption goals (SC-002, SC-003, SC-009, SC-010).

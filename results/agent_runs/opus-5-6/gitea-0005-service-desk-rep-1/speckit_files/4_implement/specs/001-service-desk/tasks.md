---

description: "Task list for the Service Desk feature"
---

# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included, because plan.md and quickstart.md name the tests and SC-004 to SC-007 are defined as test results. They are kept few, as `AGENTS.md` asks: unit tests where logic stands alone, and one integration file per area.

**Organization**: Tasks are grouped by user story. All paths are relative to the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks, in different files, once the tasks it depends on are done (see [Dependencies](#dependencies--execution-order))
- **[Story]**: The user story the task belongs to
- **R1–R39** refer to [research.md](./research.md), **FR/SC** to [spec.md](./spec.md). `table.field` names refer to the definition in [data-model.md](./data-model.md), which is the only source for types, limits and defaults.

## Decisions made while writing the tasks

- **Order of the P1 stories**: Story 8 comes first, because a desk must exist before it can receive mail. This matches the plan's delivery order.
- **All desk tables are defined in the foundation**, since one migration creates them (R39) and new installations create tables from the registered structs. Stories add only the queries they need.
- **Escalation approval belongs to Story 4**, as in the plan, although Story 8 mentions it. Until then `service_desk.escalation_mode` stays at its default.
- **Webhooks receive nothing about requests until T108.** The plan opts webhooks in with the dispatcher, but without the subscription rule existing hooks would get customer content.
- **Calls without an issue**: R2 replaces two permission helpers, but a few callers have no issue at hand (list pages, milestones, compare). They check the unit directly instead.

---

## Phase 1: Setup

**Purpose**: Confirm the open research points and add the instance setting

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md`. Check R1 and R24 against GitLab's current Service Desk, confidential issue and internal note documentation, and record sources and any differences in `specs/001-service-desk/research.md`
- [X] T002 [P] Add the `[service_desk]` section in `modules/setting/service_desk.go`, load it from `modules/setting/setting.go`, document it in `custom/conf/app.example.ini`, and test defaults and invalid values in `modules/setting/service_desk_test.go`, following `contracts/configuration.md` (FR-001, FR-002)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The request marker, the tables, and hiding requests on every surface (plan step 1)

**⚠️ CRITICAL**: No user story can start before this phase is complete, because every story creates data that must already be hidden

### Schema

- [X] T003 [P] Add `TypeServiceDesk` (11) to `models/unit/unit.go` with name and description keys in `options/locale/locale_en-US.json`. Include it in `AllRepoUnitTypes` and `NotAllowedDefaultRepoUnits`, and in no default list. Its `URI` is `/desk`. Extend `models/unit/unit_test.go` (R7, FR-004)
- [X] T004 [P] Add the columns `issue.is_desk` in `models/issues/issue.go` and `comment.is_internal` in `models/issues/comment.go`, both defined in data-model.md, and the new `issue` index from the same section. Add `IsDeskRequest()` and `IsPullRequest()` methods on `Issue`, and make the values settable only at creation
- [X] T005 [P] Create the desk configuration structs in `models/servicedesk/`, all fields as defined in data-model.md:
  - `models/servicedesk/desk.go`: `service_desk.repo_id`, `service_desk.is_enabled`, `service_desk.ack_text`, `service_desk.support_addresses`, `service_desk.is_form_enabled`, `service_desk.is_image_download_enabled`, `service_desk.escalation_mode`, `service_desk.created_unix`, `service_desk.updated_unix`
  - `models/servicedesk/address.go`: `service_desk_address.repo_id`, `service_desk_address.lower_key`, `service_desk_address.is_current`, `service_desk_address.created_unix`
  - `models/servicedesk/escalation_target.go`: `service_desk_escalation_target.repo_id`, `service_desk_escalation_target.target_repo_id`
  - `models/servicedesk/bot.go`: `desk_bot.owner_id`, `desk_bot.user_id`
- [X] T006 [P] Create the request structs in `models/servicedesk/`, all fields as defined in data-model.md:
  - `models/servicedesk/request.go`: `desk_request.issue_id`, `desk_request.repo_id`, `desk_request.source`, `desk_request.reporter_name`, `desk_request.reporter_email`, `desk_request.reporter_lower_email`, `desk_request.is_verified`, `desk_request.reply_secret`, `desk_request.is_waiting_on_customer`, `desk_request.is_escalated`, `desk_request.first_reply_seconds`, `desk_request.customer_reopen_count`, `desk_request.created_unix`
  - `models/servicedesk/participant.go`: `desk_participant.issue_id`, `desk_participant.lower_email`, `desk_participant.email`, `desk_participant.name`, `desk_participant.role`, `desk_participant.added_via`, `desk_participant.added_by_id`, `desk_participant.added_by_message_id`, `desk_participant.created_unix`, `desk_participant.removed_unix`, `desk_participant.removed_by_id`
  - `models/servicedesk/message.go`: `desk_message.repo_id`, `desk_message.dedupe_key`, `desk_message.issue_id`, `desk_message.comment_id`, `desk_message.sender_name`, `desk_message.sender_email`, `desk_message.is_verified`, `desk_message.source`, `desk_message.notices`, `desk_message.created_unix`
  - `models/servicedesk/remote_image.go`: `desk_remote_image.issue_id`, `desk_remote_image.comment_id`, `desk_remote_image.url`, `desk_remote_image.placeholder`, `desk_remote_image.status`, `desk_remote_image.attachment_id`, `desk_remote_image.reason`
- [X] T007 [P] Create the escalation and portal structs in `models/servicedesk/`, all fields as defined in data-model.md:
  - `models/servicedesk/escalation.go`: `desk_escalation.issue_id`, `desk_escalation.target_repo_id`, `desk_escalation.target_issue_id`, `desk_escalation.target_ref`, `desk_escalation.agent_id`, `desk_escalation.is_sharing`, `desk_escalation.stopped_unix`, `desk_escalation.stopped_by_id`, `desk_escalation.snapshot_title`, `desk_escalation.snapshot_is_closed`, `desk_escalation.is_target_deleted`, `desk_escalation.created_unix`; `desk_mirrored_comment.escalation_id`, `desk_mirrored_comment.source_comment_id`, `desk_mirrored_comment.note_comment_id`
  - `models/servicedesk/portal.go`: `desk_portal_link.lower_email`, `desk_portal_link.token_hash`, `desk_portal_link.created_unix`, `desk_portal_link.expires_unix`, `desk_portal_link.used_unix`; `desk_portal_session.lower_email`, `desk_portal_session.token_hash`, `desk_portal_session.created_unix`, `desk_portal_session.expires_unix`
- [X] T008 Register the migration in `modelmigration/migrations.go` and write it in `modelmigration/v29/v370.go` (or the next free number), adding everything from T004–T007 as R39 describes. Test in `modelmigration/v29/v370_test.go` that existing issues and comments keep the default values

### Permission

- [X] T009 In `models/perm/access/repo_permission.go`, add `IsDeskAgent()` (R7) and replace `CanReadIssuesOrPulls` and `CanWriteIssuesOrPulls` with `CanReadIssue` and `CanWriteIssue` on a small interface (R2). Exclude the desk unit from the "write on any unit" rule in `CanBeAssigned`, so that a desk-only agent is not assignable to ordinary issues. Unit-test in `models/perm/access/repo_permission_test.go`: public repository reader, desk-only team, issue writer, repository admin, job token, deploy key
- [X] T010 Convert the model callers in `models/issues/issue_label.go`, `models/issues/issue_update.go` and `models/issues/issue_xref.go`, including the "poster may" shortcuts, which must come after the read check (R2)
- [X] T011 [P] Convert the service callers: `services/context/repo.go`, `services/convert/issue.go`, `services/issue/` (`issue.go`, `comments.go`, `commit.go`, `label.go`, `creation.go`, `suggestion.go`), `services/projects/issue.go`, `services/markup/renderhelper_issueicontitle.go`, `services/mailer/mail_issue.go`, `services/mailer/incoming/incoming_handler.go`. A commit must not close or reference a request unless the committer is an agent
- [X] T012 [P] Convert the web callers in `routers/web/repo/`: `issue.go`, `issue_view.go`, `issue_list.go`, `issue_comment.go`, `issue_dependency.go`, `issue_content_history.go`, `issue_timetrack.go`, `issue_stopwatch.go`, `issue_page_meta.go`, `issue_pin.go`, `projects.go`, `milestone.go`, `pull.go`, `compare.go`, `mention.go`, and in `routers/web/shared/project/`. Non-agents get the existing not-found response
- [X] T013 [P] Convert the API callers in `routers/api/v1/repo/issue*.go`, `routers/api/v1/shared/project.go` and `routers/api/v1/api.go`, with `404` for non-agents (`contracts/api.md`, "Existing endpoints")
- [X] T014 Search `models/`, `services/`, `routers/` and `templates/` for remaining direct `CanRead`, `CanWrite`, `CanAccess` and `HasAccessUnit` checks made on a concrete issue, and convert each one in its file

### Queries

- [X] T015 Exclude requests by default in `models/issues/issue_search.go`, `models/issues/issue_stats.go` and `models/issues/issue_list.go`, with the opt-in field `DeskRepoIDs`. Add `GetAgentDeskRepoIDs(ctx, doer)` in `models/servicedesk/desk.go`, limited by an API token's repositories where one is used. Unit-test the zero value and the opt-in in `models/issues/issue_test.go` (R1)
- [X] T016 Add `is_desk` and the same default to `modules/indexer/issues/internal/`, `modules/indexer/issues/dboptions.go`, `modules/indexer/issues/util.go` and the `db/`, `bleve/`, `elasticsearch/` and `meilisearch/` indexers there. Raise the three index versions, and add cases to `modules/indexer/issues/internal/tests/tests.go`
- [X] T017 Pass `DeskRepoIDs` for the current user in `routers/web/repo/issue_list.go`, `routers/web/repo/issue.go`, `routers/web/user/home.go`, `routers/web/repo/projects.go`, `routers/web/org/projects.go`, `routers/web/repo/milestone.go`, `services/projects/issue.go`, `routers/api/v1/repo/issue.go` and `routers/api/v1/shared/project.go`
- [X] T018 [P] Never count requests in the counters of repositories, labels, milestones and projects: `models/issues/issue_update.go`, `models/issues/milestone.go`, `models/issues/label.go`, `models/project/issue.go`, `models/repostats/repo.go`, `models/unittest/consistency.go` (R3)
- [X] T019 [P] Exclude requests from the remaining direct queries: `models/repo/user_repo.go` (posters), `models/repo/repo_list.go`, `models/activities/repo_activity.go`, `models/activities/statistic.go`, `models/issues/milestone_list.go` and `models/issues/issue_watch.go`. Check every other query that names the `issue` table and note in the pull request why any is left unchanged (R3)
- [X] T020 [P] In `models/activities/notification_list.go` and the unread count in `models/activities/notification.go`, join the issue and re-check that the user is currently an agent, also for `routers/api/v1/notify/` and `routers/web/user/notification.go` (R3, FR-064)
- [X] T021 [P] Filter the repository-wide comment list by the same condition in `models/issues/comment.go` and `routers/api/v1/repo/issue_comment.go` (R3)

### Surfaces and side effects

- [X] T022 Check the issue, not only the unit, when serving an attachment in `routers/web/repo/attachment.go`, `routers/api/v1/repo/issue_attachment.go` and `routers/api/v1/repo/issue_comment_attachment.go`. Files of requests are for agents only here (R3, FR-040, FR-042)
- [X] T023 [P] Create no reference comments from text on a request, and keep references to a request on the request only, in `models/issues/issue_xref.go`. Render the link to a request as a plain link for non-agents in `services/markup/renderhelper_issueicontitle.go` (R4)
- [X] T024 [P] Refuse pins, dependencies (either direction), time tracking, stopwatches and moving for requests in `services/issue/`, `routers/web/repo/` and `routers/api/v1/repo/issue_*.go` (`422` for agents), and hide the controls in `templates/repo/issue/sidebar/` and `templates/repo/issue/view_content/sidebar.tmpl` (R5)
- [X] T025 Make the dispatcher skip notifiers that do not opt in to requests, in `services/notify/notifier.go`, `services/notify/notify.go` and `services/notify/null.go`. Opt in the notifiers of `services/mailer/`, `services/uinotification/`, `services/indexer/`, `services/audit/`, `services/projects/` and `services/websocket/`, but not `services/webhook/` yet. Test in `services/notify/notify_test.go` that a new notifier gets nothing and that Actions and the feed are skipped (R34, FR-044)
- [X] T026 Limit recipients of Gitea's normal notifications for requests to agents in `services/mailer/mail_issue.go`, `services/mailer/mail_issue_common.go` and `services/uinotification/notify.go`, whether they watch, are mentioned, are assigned or posted (FR-064)
- [X] T027 Delete desk rows and stored files with a comment, request, repository or owner, following the Deletion table of data-model.md: add `models/servicedesk/delete.go` and call it from `services/issue/issue.go`, `services/issue/comments.go`, `services/repository/delete.go`, `services/user/delete.go` and `services/org/org.go`. Unit-test in `models/servicedesk/delete_test.go` (R37, FR-070)
- [X] T028 Write one table-driven visibility test in `tests/integration/service_desk_visibility_test.go`. It inserts a request with an internal note and an attachment in a public repository, then reads every surface of R3 and the call sites of R2 as a signed-out visitor, a reader, the request's poster, and an agent, with the desk enabled and disabled. Only the agent may find it (SC-005, FR-040)

**Checkpoint**: Requests can exist and are hidden everywhere. All existing tests pass unmodified, apart from those that call a renamed helper.

---

## Phase 3: User Story 8 - Admins set up and control a desk (Priority: P1)

**Goal**: A desk can be enabled and configured, has an address, a bot and agent teams, and leaves other repositories unchanged

**Independent Test**: Enable the feature and one desk, and confirm that the settings take effect, are audited, and leave other repositories unchanged

### Tests for User Story 8

- [X] T029 [P] [US8] Unit-test address assignment and lookup in `services/servicedesk/address_test.go`: case, `a-b/c` against `a/b-c`, repository `support-412` against request 412, names over the length limit, a key taken over after a rename (FR-008)
- [X] T030 [P] [US8] Test settings in `tests/integration/service_desk_settings_test.go`: everything not found while the feature is off, roles, teams with and without the unit, audit events without customer data, rename of repository and owner, transfer, and no change to a second repository

### Implementation for User Story 8

- [X] T031 [P] [US8] Define the audit actions of `contracts/configuration.md` in `models/audit/action.go`, and helpers in `services/audit/` where the existing ones do not fit (FR-068)
- [X] T032 [P] [US8] Implement `services/servicedesk/address.go`: assign the current key (`service_desk_address.lower_key` and `service_desk_address.is_current` in data-model.md), build desk and request addresses, and resolve a token to a desk or request (R12)
- [X] T033 [P] [US8] Implement `services/servicedesk/bot.go`: create the owner's bot on first need, with a free name, as R9 describes (`desk_bot.owner_id` and `desk_bot.user_id` in data-model.md). Test the name conflict in `services/servicedesk/bot_test.go`
- [X] T034 [US8] Keep a desk bot free of credentials and memberships: refuse access tokens, keys, team membership and collaboration in `models/auth/access_token.go`, `models/asymkey/ssh_key.go`, `services/org/team.go` and `services/repository/collaboration.go`, and return `403` from `routers/api/v1/user/app.go` and an error in `routers/web/admin/users.go`, for site admins too (R9, FR-053)
- [X] T035 [US8] Implement `services/servicedesk/desk.go`: read, enable, disable and update a desk with its unit row, validating `service_desk.ack_text` and `service_desk.support_addresses` against data-model.md, and recording audit events. Disabling keeps unit and grants (R6, FR-003)
- [X] T036 [US8] Derive, add and remove agent teams in `services/servicedesk/team.go` with the rules of R8, never storing the choice (FR-005)
- [X] T037 [US8] Offer the unit with "No access" and "Write" in `routers/web/org/teams.go` and `templates/org/team/new.tmpl`, and accept the same two values in `routers/api/v1/org/team.go`. Hide it while the feature is off
- [X] T038 [US8] Follow renames and transfers (R13) in `services/servicedesk/notifier.go`, called directly from `services/user/user.go` for an owner rename. A transfer applies the state change of `service_desk` in data-model.md and removes the keys
- [X] T039 [US8] Add the settings page: `routers/web/repo/setting/service_desk.go`, `templates/repo/settings/service_desk.tmpl`, an entry in `templates/repo/settings/navbar.tmpl`, routes in `routers/web/web.go`, and texts in `options/locale/locale_en-US.json`. Show the address with a copy button, the notices for missing incoming or outgoing mail, the public repository notice, and which teams only an owner can change. Leave out the escalation section until T076 (`contracts/web-routes.md`, "Settings")

**Checkpoint**: A desk can be set up. Its address exists but is not served yet.

---

## Phase 4: User Story 1 - A customer opens a request by email (Priority: P1)

**Goal**: A message to the desk address becomes one request, and each participant gets one acknowledgement

**Independent Test**: Enable a desk, send a message to its address from an outside mailbox, and confirm that the request exists with the right content and that the acknowledgement arrives. A repository admin can view it at this point; desk-only teams follow in Story 2

### Tests for User Story 1

- [X] T040 [P] [US1] Unit-test `services/servicedesk/sender_test.go`: every row of quickstart scenario 5, multiple and malformed `From`, repeated headers, and each drop rule of R15, including that `Precedence: list` is accepted (FR-012, FR-016, SC-006)
- [X] T041 [P] [US1] Unit-test `services/servicedesk/image_test.go` with a local HTTP server: refused internal addresses, a redirect to one, other schemes, timeout, size, count, SVG, a wrong declared type, and no response text in the unavailable file (FR-022–FR-025, SC-007)
- [X] T042 [P] [US1] Test intake in `tests/integration/service_desk_intake_test.go`: attribution, participants without desk and support addresses, title fallbacks, attachments left out, a duplicate, an automatic reply, a retry after a temporary error, limits, the acknowledgement's content, and that log lines contain no secret or text

### Implementation for User Story 1

- [X] T043 [P] [US1] Review and add `html-to-markdown/v2`, run `make tidy`, and wrap it in `modules/htmltomarkdown/htmltomarkdown.go` with the clean-up of R19 and tests in `modules/htmltomarkdown/htmltomarkdown_test.go`. If the review rejects the library, write the converter on `golang.org/x/net/html` behind the same function and note it in `specs/001-service-desk/research.md`
- [X] T044 [P] [US1] Implement the limits of R33 with the instance cache and `modules/globallock` in `services/servicedesk/ratelimit.go`, with a test of window, key and IPv6 grouping in `services/servicedesk/ratelimit_test.go` (FR-018)
- [X] T045 [P] [US1] Implement `services/servicedesk/sender.go`: parse the single `From`, apply the drop rules (R15), decide verification (R14), and choose the author (R10, FR-011–FR-013)
- [X] T046 [P] [US1] Add a rendering mode for requests in `modules/markup/` and `models/renderhelper/repo_comment.go` that removes media addresses outside this instance, and for customer messages also turns off mention, issue and commit links (R21, FR-020, FR-021). Test both in `modules/markup/html_test.go`
- [X] T047 [US1] Implement `services/servicedesk/participant.go`: add addresses under FR-015 with the limits stated for `desk_participant` in data-model.md, setting `desk_participant.role` and `desk_participant.added_via` as defined there
- [X] T048 [US1] Implement remote images in `services/servicedesk/image.go`: replace every remote image by a placeholder, queue the downloads after commit, fetch through `modules/egress`, check the actual type, and swap in the stored file or `image-unavailable.txt` without overwriting an agent's edit (R20). Move `desk_remote_image.status` and set `desk_remote_image.reason` as data-model.md defines
- [X] T049 [US1] Implement new requests in `services/servicedesk/intake.go`: one transaction for issue, request, participants, message row and attachments, with inline images stored and linked. Generate `desk_request.reply_secret`, compute `desk_message.dedupe_key` and fill `desk_message.notices` as data-model.md defines. Never create reference comments, mentions or automation (R16, FR-010, FR-019, FR-043)
- [X] T050 [US1] Split message handling in `services/mailer/incoming/incoming.go` as R11 orders: user tokens first, then desk addresses in the listed headers, then references. Move the automatic reply check behind routing, so that existing tokens behave as before. Leave desk mail unread while the feature is off, and retry temporary errors as R16 describes. Keep `services/mailer/incoming/incoming_test.go` and `tests/integration/incoming_email_test.go` unmodified and passing, and add routing cases to the former (FR-009)
- [X] T051 [P] [US1] Add a flag to `services/mailer/sender/message.go` that suppresses the trace log of the body, set through a constructor used by desk mail (R22, FR-069)
- [X] T052 [US1] Implement participant mail in `services/servicedesk/mail.go` with templates in `templates/mail/servicedesk/`: common headers of `contracts/email.md`, one message per recipient, `Message-ID` with the code of R17, and the acknowledgement, queued after commit (FR-017, FR-063)
- [X] T053 [US1] Show the reporter, source, sender of each message, verified or unverified mark, participants and notices to agents on the request page, in `routers/web/repo/issue_view.go`, `templates/repo/issue/view_content.tmpl`, `templates/repo/issue/view_content/comments.tmpl` and a new `templates/repo/issue/sidebar/desk_request.tmpl` (FR-014, FR-043)
- [X] T054 [US1] Log one debug line per processed message with the fields of FR-069 and masked secrets in `services/servicedesk/intake.go` (R36)

**Checkpoint**: Email becomes requests and is acknowledged. Story 1 works with a repository admin as the viewer.

---

## Phase 5: User Story 2 - An agent works a request (Priority: P1)

**Goal**: Agents with only the Service Desk unit work a queue, write notes and replies, and participants get only the replies

**Independent Test**: With an existing request, use an agent who has only the Service Desk unit to filter the queue, post one note and one reply, and check what each participant receives

### Tests for User Story 2

- [X] T055 [P] [US2] Unit-test the parser in `services/servicedesk/quickaction_test.go`: own line, code blocks, quotes, unknown names, only actions, and mixed text (FR-037, FR-038)
- [X] T056 [P] [US2] Test agent work in `tests/integration/service_desk_agent_test.go`: a desk-only agent reaches the queue and request but no code, ordinary private issue or other repository; mail after a note and then a reply; a reply with `/label` and `/close` in one email; each filter; assignment to a non-agent refused; answers to notification emails with a right and a wrong `From`

### Implementation for User Story 2

- [X] T057 [US2] Admit desk agents to the issue, attachment, label and milestone routes in `routers/web/web.go`, `services/context/permission.go` and `routers/api/v1/api.go`, where the Issues unit is required today. Ordinary issues and the issue list must still need the Issues unit
- [X] T058 [P] [US2] Add queue queries to `models/servicedesk/request.go`: state, the filters of FR-033, label, text, paging on the new index with `id` as tiebreaker, and a reporter's other requests across all activated addresses of a linked account (R26, FR-034)
- [X] T059 [US2] Add the queue in `routers/web/repo/desk.go` and `templates/repo/desk/list.tmpl`, its route in `routers/web/web.go`, and the **Desk** tab in `templates/repo/header.tmpl`. Send agents without code access there from `routers/web/repo/view.go`, and link a reporter's other requests from `templates/repo/issue/sidebar/desk_request.tmpl`, by request number and not address
- [X] T060 [US2] Add internal notes to `services/issue/comments.go` and `routers/web/repo/issue_comment.go`, setting `comment.is_internal` (data-model.md) at creation only, and refusing it on ordinary issues. Edits never change it (FR-035)
- [X] T061 [US2] Keep `desk_request.is_waiting_on_customer` and `desk_request.first_reply_seconds` current by the event table of data-model.md, in the same transaction as the comment, in `services/servicedesk/request.go`. Include deletion of the latest public message
- [X] T062 [US2] Send public replies and state changes to participants from `services/servicedesk/notifier.go` through `services/servicedesk/mail.go`: the previous public message quoted, one email for a reply with a state change (R23), never to the author's own address, and no agent address. The per-recipient limit applies only to mail caused by participants (FR-061, FR-062)
- [X] T063 [US2] Implement `services/servicedesk/quickaction.go` with `/close`, `/reopen`, `/label` and `/assign`: strip the lines before saving, save an actions-only comment as an internal note, run each action with the agent's permissions, and return failures to the agent only. `/escalate` answers that escalation is unavailable until T083 (R25)
- [X] T064 [US2] Allow only agents as assignees of a request in `services/issue/assignee.go`, `models/repo/user_repo.go`, `routers/web/repo/issue_page_meta.go` and `routers/api/v1/repo/issue_assignee.go`, and only agents to change title, labels, assignees or milestone, also when the poster asks (FR-039)
- [X] T065 [US2] Handle agents' answers to notification emails in `services/mailer/incoming/incoming_handler.go`: note for a note, public reply otherwise, only from an activated address of the account, with quick actions and failure mails as in the last table of `contracts/email.md` (FR-036)
- [X] T066 [US2] Give the editor its two modes in `templates/repo/issue/view_content.tmpl`, `web_src/js/features/service-desk.ts` (loaded from `web_src/js/index.ts`) and `web_src/css/repo.css`, keep the text when switching, and mark notes in `templates/repo/issue/view_content/comments.tmpl` (R24)
- [X] T067 [US2] Add an e2e test in `tests/e2e/service-desk.test.ts`: open the queue, switch the editor mode, post a note and a reply, and see both marked correctly

**Checkpoint**: Stories 8, 1 and 2 form the smallest usable product for a demonstration.

---

## Phase 6: User Story 3 - The conversation survives replies and forwarding (Priority: P1)

**Goal**: Replies from any mailbox that received the thread land on the right request, and guesses land nowhere

**Independent Test**: Reply to a desk email from the reporter's mailbox and from a new mailbox, and confirm that both land on the same request and that the new address receives the next public reply

### Tests for User Story 3

- [X] T068 [P] [US3] Add a set of real-looking replies from common clients, including Outlook, Gmail, Apple Mail and forwarded threads, in `services/servicedesk/testdata/replies/`, with a table test in `services/servicedesk/reply_test.go` that checks the chosen request and the text left after removing quotes and signature (SC-004)
- [X] T069 [P] [US3] Test threading in `tests/integration/service_desk_threading_test.go`: every row of quickstart scenario 4, plus a wrong secret, a reference from another desk, a locked request, a replaced reply address, and customer text with `/escalate` (SC-006)

### Implementation for User Story 3

- [X] T070 [P] [US3] Remove quoted text and signatures from replies in `services/mailer/incoming/reply.go` for text, and in `modules/htmltomarkdown/htmltomarkdown.go` for HTML-only replies. Opening messages keep everything (FR-031)
- [X] T071 [US3] Extend `services/servicedesk/intake.go` to find an existing request by reply address, or by a genuine `In-Reply-To` or `References` on the same desk, and add a public comment. Drop and log wrong secrets, ignore empty replies, reopen a closed request, and raise `desk_request.customer_reopen_count` (data-model.md) when it reopens (R12, R17, FR-026–FR-028, FR-032)
- [X] T072 [US3] Let a new sender join as CC in `services/servicedesk/participant.go`, add further addressees under FR-015, and block removed addresses by `desk_participant.removed_unix` (data-model.md). Send the locked notice from `services/servicedesk/mail.go` and `templates/mail/servicedesk/` (R18, FR-029)
- [X] T073 [US3] Add viewing, adding and removing participants and replacing the reply address in `services/servicedesk/participant.go`, `routers/web/repo/desk.go`, `routers/web/web.go` and `templates/repo/issue/sidebar/desk_request.tmpl`, showing how and when each person joined (FR-030, FR-026)

**Checkpoint**: The full email loop works.

---

## Phase 7: User Story 4 - An agent escalates to engineering (Priority: P2)

**Goal**: An agent opens an issue in an approved repository they cannot access, and follows it from the request

**Independent Test**: With escalation approved by the owner, escalate as an agent without access to the target, comment on and close the new issue as an engineer, and check what appears on the request

### Tests for User Story 4

- [X] T074 [P] [US4] Test escalation in `tests/integration/service_desk_escalation_test.go`: approval by role, every refusal, no access gained by agent or bot, no customer details on the new issue, public confirmation, copied comments with edit, delete, close and reopen, stopped sharing, withdrawn approval, a disabled desk, a deleted target, two escalations of one request, and `/escalate` in the web UI and by email

### Implementation for User Story 4

- [X] T075 [US4] Implement approval in `services/servicedesk/escalation.go` and `models/servicedesk/escalation_target.go`: only the approvers of R27, stored in `service_desk.escalation_mode` and `service_desk_escalation_target.target_repo_id` under the rules of data-model.md, with an audit event (FR-006)
- [X] T076 [US4] Add the escalation section to `routers/web/repo/setting/service_desk.go`, `templates/repo/settings/service_desk.tmpl` and `routers/web/web.go`, not found for anyone but approvers, and visible as a read-only state to other desk admins
- [X] T077 [US4] Create escalated issues in `services/servicedesk/escalation.go` as the desk bot, with the checks and label matching of R27, the public check of R28, the content of FR-045 and FR-046, a `desk_escalation` row and `desk_request.is_escalated` (both in data-model.md), and an audit event. Give the same answer for a target that is not approved and one that does not exist
- [X] T078 [US4] Add the target list and the escalate action to `routers/web/repo/desk.go` and `routers/web/web.go`, and the dialog in `templates/repo/issue/sidebar/desk_escalate.tmpl` with `web_src/js/features/service-desk.ts`: prefilled title, reminder about customer details, warning and required checkbox for a public target, and text kept after an error (FR-047, FR-049)
- [X] T079 [US4] List a request's escalations with reference, title, state and "no longer available" in `templates/repo/issue/sidebar/desk_request.tmpl`, read through the desk service and not the agent's permissions, from the snapshot fields `desk_escalation.snapshot_title` and `desk_escalation.snapshot_is_closed` (data-model.md) once sharing ended (FR-050)
- [X] T080 [US4] Copy comments and state changes in `services/servicedesk/mirror.go` through a queue fed by `services/servicedesk/notifier.go`, creating, updating and deleting internal notes as R29 describes and recording `desk_mirrored_comment.source_comment_id` and `desk_mirrored_comment.note_comment_id` (data-model.md). Check sharing, approval and desk state before each copy, and never copy from the request to the issue (FR-050, FR-052)
- [X] T081 [US4] Show the sharing notice on the escalated issue in `routers/web/repo/issue_view.go` and `templates/repo/issue/view_content.tmpl`, and add the stop-sharing action to `routers/web/repo/desk.go` and `routers/web/web.go` for people with write access to issues there, setting `desk_escalation.is_sharing`, `desk_escalation.stopped_unix` and `desk_escalation.stopped_by_id` (data-model.md) (FR-051)
- [X] T082 [US4] Handle the lifecycle in `services/servicedesk/notifier.go` and `models/servicedesk/delete.go`: set `desk_escalation.is_target_deleted` (data-model.md) when the issue or its repository is deleted, and remove target rows when either repository changes owner
- [X] T083 [US4] Run `/escalate` from `services/servicedesk/quickaction.go` with the request's title and the rest of the comment as summary, refusing public targets with an explanation (FR-047, FR-048)
- [X] T084 [US4] Extend `tests/e2e/service-desk.test.ts` with one escalation to a public repository, through the warning and the confirmation

**Checkpoint**: Support and engineering work together without shared access.

---

## Phase 8: User Story 5 - A customer follows requests in the portal (Priority: P2)

**Goal**: A visitor signs in with their address only, and reads and answers the requests they take part in

**Independent Test**: Request a link for an address on two requests in different desks, sign in, and confirm that exactly those two appear without internal notes

### Tests for User Story 5

- [X] T085 [P] [US5] Test the portal in `tests/integration/service_desk_portal_test.go`: the same response for known and unknown addresses, a link used once, twice at the same time and after expiry, opening without confirming, session end and sign-out, exactly the right requests across desks, a removed participant, foreign requests and files, no agent-only content, uploads, and access with `REQUIRE_SIGNIN_VIEW`

### Implementation for User Story 5

- [X] T086 [P] [US5] Add link and session queries to `models/servicedesk/portal.go`: store only `desk_portal_link.token_hash` and `desk_portal_session.token_hash`, use a link by the conditional update on `desk_portal_link.used_unix`, and apply `desk_portal_link.expires_unix` and `desk_portal_session.expires_unix`, all as data-model.md defines. Test in `models/servicedesk/portal_test.go` (FR-055, FR-056)
- [X] T087 [P] [US5] Implement the allow-listed customer view in `services/servicedesk/customer_view.go` for a set of addresses: list, one request, and one file, with links rewritten and unavailable-image links as plain text (R21, R31). Test in `services/servicedesk/customer_view_test.go` that notes, labels, escalations and their files never appear (FR-041, FR-042)
- [X] T088 [US5] Implement sign-in in `services/servicedesk/portal.go`: limits of R33, the lookup and the mail in the background, and the link as a URL fragment. Add the mail in `services/servicedesk/mail.go` and `templates/mail/servicedesk/` (R30, FR-054)
- [X] T089 [US5] Accept replies and files from the customer view in `services/servicedesk/intake.go` as verified messages with the portal's value of `desk_message.source` and the page's submission ID as `desk_message.dedupe_key` (data-model.md), under the same rules for closed, locked and removed as email (FR-057)
- [X] T090 [US5] Add the portal routes of `contracts/web-routes.md` in `routers/web/servicedesk/portal.go` and `routers/web/web.go`, outside the sign-in requirement, with a cookie limited to the portal path, `no-referrer`, no caching and no indexing. Check access again for every request and file (FR-060)
- [X] T091 [US5] Add the pages in `templates/servicedesk/` (link request, confirmation, list, and a shared request view), the fragment reading in `web_src/js/features/service-desk.ts`, and texts in `options/locale/locale_en-US.json`. The shared view offers no reply box when locked, and says that a reply reopens a closed request
- [X] T092 [P] [US5] Remove expired links and sessions in a cron task in `services/cron/tasks_basic.go`, with its name in `options/locale/locale_en-US.json`

**Checkpoint**: Links in acknowledgements lead somewhere. From here on an instance may turn the feature on.

---

## Phase 9: User Story 6 - A registered customer sees requests in their account (Priority: P2)

**Goal**: People with a Gitea account find their requests under **My requests**

**Independent Test**: Send a request from an activated secondary address of an account and confirm that it appears under **My requests** for that account

### Tests for User Story 6

- [X] T093 [P] [US6] Test **My requests** in `tests/integration/service_desk_my_requests_test.go`: activated, not activated and later removed addresses, a private desk repository that stays closed, an unverified opening message, a reply from an account with two addresses on the request, and a verified email authored by the account

### Implementation for User Story 6

- [X] T094 [US6] Add the routes of `contracts/web-routes.md`, "My requests", in `routers/web/servicedesk/my_requests.go` and `routers/web/web.go`, using the customer view of T087 for all activated addresses, looked up on each request (FR-058)
- [X] T095 [US6] Choose the sending address for replies as `contracts/web-routes.md` states in `services/servicedesk/customer_view.go`, and author them by the account
- [X] T096 [US6] Add the list page in `templates/servicedesk/requests.tmpl` (shared with the portal), reuse the shared request view of T091, and link it from `templates/user/dashboard/navbar.tmpl`, only while the feature is on

**Checkpoint**: One history per person, for customers and agents.

---

## Phase 10: User Story 7 - A visitor uses the web form (Priority: P3)

**Goal**: A visitor without an account opens a request from a web page

**Independent Test**: Enable the form, submit it signed out, and confirm that the request matches one created by email

### Tests for User Story 7

- [X] T097 [P] [US7] Test the form in `tests/integration/service_desk_form_test.go`: the same not-found page for a missing repository, desk or form, a private repository with `REQUIRE_SIGNIN_VIEW`, captcha, files, a double submission, the limit, and verification for a stranger's address, an own address and a portal session

### Implementation for User Story 7

- [X] T098 [US7] Add the form routes in `routers/web/servicedesk/form.go` and `routers/web/web.go`, registered as R32 describes, with the instance's captcha through `services/context/captcha.go`, and files posted with the form (FR-059, FR-060)
- [X] T099 [US7] Create the request through `services/servicedesk/intake.go` with the web values of `desk_request.source` and `desk_message.source` (data-model.md), participants added as "form", and verification by session or account (FR-012)
- [X] T100 [US7] Add the form and confirmation page in `templates/servicedesk/form.tmpl` with texts in `options/locale/locale_en-US.json`, keeping the text after an error, and extend `tests/e2e/service-desk.test.ts` with one signed-out submission

**Checkpoint**: All user stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: API, webhook, metrics, documentation and final checks (plan step 9)

### API

- [X] T101 Define the types of `contracts/api.md` in `modules/structs/service_desk.go`, add `desk_request` in `modules/structs/issue.go` and `internal` and `quick_action_errors` in `modules/structs/issue_comment.go`, and convert them in `services/convert/service_desk.go`, `services/convert/issue.go` and `services/convert/issue_comment.go`
- [X] T102 Add the configuration, team and approval endpoints in `routers/api/v1/repo/service_desk.go` and `routers/api/v1/api.go`, using the services of T035, T036 and T075, with the scopes of the contract (FR-065)
- [X] T103 Add the request, participant and escalation endpoints in `routers/api/v1/repo/service_desk.go` and `routers/api/v1/api.go`, using the services of T058, T073 and T077. A repository-restricted token must also allow the escalation target
- [X] T104 Accept `internal` and return `quick_action_errors` in `routers/api/v1/repo/issue_comment.go`, with `422` for ordinary issues, and make it impossible to set `desk_request` in `routers/api/v1/repo/issue.go`
- [X] T105 Add the annotations in `routers/api/v1/swagger/service_desk.go`, including that a public comment is emailed to customers, and run `make generate-swagger`
- [X] T106 Test the API in `tests/integration/api_service_desk_test.go`: each role, scope, status code and the feature turned off, and that API and web UI refuse the same things (FR-007)

### Webhook

- [X] T107 [P] Add the `desk_request` event in `modules/webhook/type.go`, outside `AllEvents()`, with its payload type in `modules/structs/hook.go`, and make it selectable in `services/forms/repo_form.go`, `routers/web/repo/setting/webhook.go`, `routers/api/v1/utils/hook.go` and `templates/repo/settings/webhook/settings.tmpl`, with the note about customer text
- [X] T108 Opt `services/webhook/notifier.go` in to requests with the delivery rule of `contracts/webhook.md` in `services/webhook/webhook.go`, and send the three actions. Internal notes cause no delivery, and author objects use the no-reply address (R35, FR-066)
- [X] T109 Add the event to `services/webhook/payloader.go`, `services/webhook/general.go` and the chat formats in `services/webhook/`, as a one-line summary without message text
- [X] T110 Test in `tests/integration/service_desk_webhook_test.go` that a hook with "All events", one with issue events only and one with `desk_request` each receive exactly what the contract states, and that no payload has an address, a note or a reply address

### Metrics and migration

- [X] T111 [P] Compute the counters of FR-067 in `models/servicedesk/metrics.go`, with the median as an ordered query, and show them in `routers/web/repo/desk.go` and `templates/repo/desk/metrics.tmpl`. Test the median for no, one, even and odd counts in `models/servicedesk/metrics_test.go`
- [X] T112 Skip requests in `services/migrations/gitea_downloader.go`, decoding `desk_request` there until the SDK has the field, with a test in `services/migrations/gitea_downloader_test.go` (R38)

### Documentation

- [X] T113 [P] Write "Setting up Service Desk" in `docs/service-desk-setup.md` with the five topics of FR-071, how to test the trusted header, the issue number gaps of R3, and the shared cache needed by several processes (R33). Prepare the matching change for the separate documentation repository

### Final checks

- [X] T114 Extend `tests/integration/service_desk_visibility_test.go` with surfaces added since T028: queue, metrics, portal, **My requests**, form, API, webhooks and mail, plus a participant looking for internal notes (SC-005)
- [X] T115 Fill one desk with 50,000 requests and time the queue and each filter on SQLite and PostgreSQL. Fix queries in `models/servicedesk/request.go` that take over 2 seconds, and record the results in the pull request (SC-009)
- [X] T116 Run all scenarios of `specs/001-service-desk/quickstart.md` against a local mail server, note the time from delivery to acknowledgement (SC-001) and for form and escalation (SC-002, SC-003), and follow `docs/service-desk-setup.md` from the start (SC-008)
- [X] T117 Run the tests in `tests/integration/` on MySQL, PostgreSQL and MSSQL and `make test-migration`, then `make fmt`, `make tidy`, `make generate-swagger`, `make lint-go`, `make lint-js`, `make lint-css` and `make lint-templates`, and fix what they report
- [X] T118 Prepare the pull request text as `./AGENTS.md` requires, with before and after screenshots of the changed pages, and mention the index rebuild after the upgrade for the release notes

---

## Dependencies & Execution Order

### Story order

```text
Setup (T001–T002)
  └─ Foundational (T003–T028)
       └─ US8 desk setup (T029–T039)
            └─ US1 intake (T040–T054)
                 ├─ US2 agent workspace (T055–T067)
                 │    ├─ US3 threading (T068–T073)
                 │    └─ US4 escalation (T074–T084)
                 └─ US5 portal (T085–T092)
                      ├─ US6 My requests (T093–T096)
                      └─ US7 web form (T097–T100)
Polish (T101–T118) after the stories it exposes
```

- **US3** needs US2 only so that new CC participants receive public replies. Intake of replies can be built right after US1.
- **US4** needs internal notes (T060) and quick actions (T063) from US2.
- **US5** can start after US1. Its replies share the rules for closed and locked requests with T071, so build T089 after T071.
- **US7** needs US5 only for verification by portal session. The rest needs US1.
- **Polish**: T102 needs US8 and US4, T103 needs US2–US4, T111 needs US2–US4, T107–T110 need US4. T112 needs T101. T113 can start after US4.

### Inside the phases

- **Foundational**: T003–T007 → T008. T009 needs T003 and T004. T010–T013 need T009, and T014 comes after them. T015 → T016 → T017. T018–T027 need T008 and T009. T028 is last.
- **Every story**: write its tests first and see them fail. Then models, services, routes and templates.
- Many tasks touch `routers/web/web.go`, `options/locale/locale_en-US.json`, `services/servicedesk/intake.go`, `services/servicedesk/mail.go` and `templates/repo/issue/`. Do not run two of these at the same time, even across stories.

### Turning the feature on

Each phase can be merged while `[service_desk] ENABLED` is off. No instance should turn it on before US5 is complete, because acknowledgements link to the portal.

---

## Parallel Examples

```text
# Foundational, after nothing else
T003 unit | T004 issue and comment columns | T005 desk structs | T006 request structs | T007 escalation and portal structs

# Foundational, after T010
T011 service callers | T012 web callers | T013 API callers

# US8
T029 address test | T030 settings test | T031 audit actions | T032 address.go | T033 bot.go

# US1
T040–T042 tests | T043 converter | T044 limits | T045 sender | T046 rendering | T051 mail log flag

# US2
T055 parser test | T056 agent test | T058 queue queries

# US3
T068 reply set | T069 threading test | T070 quote removal

# US4
T074 escalation test alongside T075

# US5
T085 portal test | T086 portal queries | T087 customer view | T092 cron

# US6 and US7, by two people once US5 is done
T093–T096 | T097–T100

# Polish
T107 webhook event | T111 metrics | T113 admin guide
```

---

## Implementation Strategy

### MVP

1. Setup and Foundational. Merge this alone, and first.
2. US8, US1 and US2. Together they are the smallest usable product, as the specification says of Stories 1 and 2; neither works without a desk from US8.
3. **Stop and validate** with quickstart scenarios 1, 2, 3 and 5 on a test instance.

### Incremental delivery

1. MVP: a test instance can take requests and answer them.
2. US3: replies thread. This completes the P1 stories.
3. US4: escalation.
4. US5 and US6: portal and **My requests**. The feature may now be turned on for real use.
5. US7: web form.
6. Polish: API, webhook, metrics, guide, and final checks.

### Several developers

After US1, one person can take US2 and then US4, a second US3, and a third US5 and then US6 and US7. Agree on who edits the shared files named above.

---

## Notes

- SC-010 measures adoption after the release, so no task covers it.
- Security-relevant tasks to review with extra care: T009–T028, T034, T045, T048, T062, T065, T071, T077, T087 and T108.
- If a surface that shows issues turns up during the work and is not listed here, add it to T028's table together with the fix.
- Commit after each task or logical group, with the message format of `AGENTS.md`.

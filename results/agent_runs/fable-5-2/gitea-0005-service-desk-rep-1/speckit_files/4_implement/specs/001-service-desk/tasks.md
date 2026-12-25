---

description: "Task list for the Service Desk feature"
---

# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md and quickstart.md name the tests the implementation has to provide (one integration test per user story, `TestServiceDeskConfidentiality`, `TestServiceDeskRemoteImages`, unit tests for parsers, a migration test and one e2e file). TDD was not requested, so each story's tests follow its implementation tasks; a test file that does not compile would break the whole `tests/integration` package.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Existing Gitea monolith; paths are relative to the repository root and follow the layers of plan.md, "Source Code": `modelmigration/`, `models/`, `modules/`, `services/`, `routers/`, `templates/`, `web_src/`, `options/locale/`, `tests/`.
- New packages: `models/desk`, `services/desk`, `routers/web/desk`.
- "R*n*" refers to decision R*n* in research.md. "data-model.md `Entity.Field`" is the canonical definition of that field; tasks do not repeat its constraints.
- User-visible strings go into `options/locale/locale_en-US.json` in the task that introduces them; no other locale file is edited. Because that file and `routers/web/web.go` are shared, tasks that add strings or routes are not marked [P].
- Repository rules in `AGENTS.md` apply to every task: `make fmt` after Go edits, lint what changed, copyright header with the current year on new `.go` files.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Operator switch and package skeletons

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md` and `specs/001-service-desk/research.md` before touching code, as `AGENTS.md` requires
- [X] T002 Add the `[service_desk]` section with every key and default of contracts/configuration.md in `modules/setting/service_desk.go`, load it from `modules/setting/setting.go`, and document it in `custom/conf/app.example.ini` (R16)
- [X] T003 [P] Create the packages `models/desk` and `services/desk` with their unit-test entry points `models/desk/main_test.go` and `services/desk/main_test.go`, following `models/issues/main_test.go` and `services/issue/main_test.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, the Service Desk permission, the desk identity and confidentiality of requests on every existing surface. After this phase a request created in a test is invisible everywhere except to agents, before any intake exists (plan.md, "Design overview" step 1).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add `unit.TypeServiceDesk = 11` (`repo.service_desk`, `/desk`) in `models/unit/unit.go`: not a default unit, refused in the `DEFAULT_*_REPO_UNITS` lists, globally disabled when `[service_desk] ENABLED` is false, and not grantable to anonymous or all signed-in users in `routers/web/repo/setting/public_access.go` (R3, data-model.md "`repo_unit`")
- [X] T005 Add `ServiceDeskConfig` as the unit configuration in `models/repo/repo_unit.go` with an accessor in `models/repo/repo.go`, fields and defaults per data-model.md `ServiceDeskConfig.Enabled`, `ServiceDeskConfig.AckText`, `ServiceDeskConfig.WebFormEnabled`, `ServiceDeskConfig.FetchRemoteImages`, `ServiceDeskConfig.AliasAddresses`, `ServiceDeskConfig.EscalateAllOwnerRepos`
- [X] T006 [P] Add the system user per data-model.md `user.ServiceDeskUserID` (ID, name, full name) in `models/user/user_system.go` and add its name to the registry and reserved names in `models/user/user.go` (R4)
- [X] T007 Add the agent predicate of data-model.md "Access rules" (`CanWrite(TypeServiceDesk) || CanWrite(TypeIssues)`, false while the feature is off) in `models/perm/access/repo_permission.go`
- [X] T008 [P] Declare every action of data-model.md "Audit actions" with its message in `models/audit/action.go`
- [X] T009 Add the column per data-model.md `issue.IsDeskRequest` in `models/issues/issue.go` and a desk-request selector on `IssuesOptions` whose zero value excludes requests, applied in `applyConditions` (`models/issues/issue_search.go`) and `applyIssuesOptions` (`models/issues/issue_stats.go`) (R2 layer 1)
- [X] T010 Add the comment types per data-model.md `comment.CommentTypeDeskNote` and `comment.CommentTypeDeskEvent` in `models/issues/comment.go`, with mail-reply support for the note type and their names in `options/locale/locale_en-US.json` (R1)
- [X] T011 [P] Create the `desk_address` model in `models/desk/address.go` per data-model.md `desk_address.RepoID`, `desk_address.AddressKey`, `desk_address.CreatedUnix`, with key assignment as in R5 and lookup by key and by repository
- [X] T012 [P] Write migration 370 in `modelmigration/v29/v370.go` with `modelmigration/v29/v370_test.go` and register it in `modelmigration/migrations.go`: the eight tables of data-model.md "New tables" with their indexes, and `issue.IsDeskRequest` added with `SyncWithOptions` and the ignore-drop options
- [X] T013 Add the per-issue read and write predicate (request: agent of its repository; anything else: today's unit rule) in `models/issues/issue_access.go` (R2 layer 2; depends on T007, T009)
- [X] T014 Add `is_desk_request = false` to the raw queries over `issue` named in R2: `models/issues/issue_pin.go`, `models/issues/tracked_time.go`, `models/issues/dependency.go`, `models/issues/issue_project.go`, `services/issue/suggestion.go`, `routers/web/repo/issue_poster.go` and `models/activities/repo_activity.go`
- [X] T015 Leave requests out of the stored counters: `UpdateRepoIssueNumbers` in `models/repo/repo.go`, the corrections in `models/repostats/repo.go`, label counters in `models/issues/label.go` and milestone counters in `models/issues/milestone.go`
- [X] T016 [P] Add the `is_desk_request` field to the issue index document and `SearchOptions` with default exclusion in `modules/indexer/issues/internal/model.go`, `modules/indexer/issues/dboptions.go`, `modules/indexer/issues/util.go` and the `db`, `bleve`, `elasticsearch` and `meilisearch` backends under `modules/indexer/issues/`, bumping `issueIndexerLatestVersion` in the three external backends
- [X] T017 Make content posted by the desk identity inert when saved: early returns in `createCrossReferences` (`models/issues/issue_xref.go`) and `FindAndUpdateIssueMentions` (`models/issues/issue_update.go`), and apply the per-issue predicate in `verifyReferencedIssue` (R7, R2)
- [X] T018 [P] Add a `markup.RenderOptions` switch that makes `PostProcessDefault` skip the mention, issue-reference and commit-reference processors in `modules/markup/render.go` and `modules/markup/html.go`, with a unit test in `modules/markup/html_test.go` (R7)
- [X] T019 Apply the per-issue predicate in the web single-issue paths: `GetActionIssue`, `getActionIssues`, `GetIssueInfo` in `routers/web/repo/issue.go`, `prepareIssueViewLoad` in `routers/web/repo/issue_view.go` (agents are redirected to `/desk/{index}`, everybody else gets "not found") and the remaining direct `GetIssueByIndex` callers in `routers/web/repo/`, `projects.go` and `milestone.go` included; refuse pinning, dependencies, time tracking and locking for requests (contracts/web-routes.md "Existing routes")
- [X] T020 Apply the per-issue predicate in `ServeAttachment` in `routers/web/repo/attachment.go`, also for files linked to a comment of a request
- [X] T021 Apply the per-issue predicate in the API: `getRepoIssueByIndexForDoer` in `routers/api/v1/repo/issue.go` and the reaction, dependency, attachment, comment and project handlers under `routers/api/v1/repo/issue*.go`; answer 422 on pin, dependency, tracked-time, stopwatch and lock endpoints for requests; add `is_desk_request` to `modules/structs/issue.go` and `internal` to `Comment` and `TimelineComment` in `modules/structs/issue_comment.go`, filled in `services/convert/issue.go` and `services/convert/issue_comment.go` (contracts/rest-api.md "Changes to existing endpoints")
- [X] T022 Drop reference entries whose source is a request the viewer cannot read in `FilterReadableComments` (`services/issue/comments.go`) and apply the predicate in `services/markup/renderhelper_issueicontitle.go`
- [X] T023 Implement the per-notifier behaviour of the table in R2: write nothing for requests in `services/feed/notifier.go`, never trigger workflows in `services/actions/notifier.go`, and deliver nothing in `services/webhook/notifier.go` (the opt-in is added in T104)
- [X] T024 Filter recipients with the per-issue predicate in `CreateOrUpdateIssueNotifications` (`models/activities/notification_list.go`), `mailIssueCommentBatch` (`services/mailer/mail_issue.go`) and the mention recipients in `services/mailer/mail_issue_common.go`, so that only agents are notified about a request
- [X] T025 Apply the per-issue predicate in the reply-by-email handler `services/mailer/incoming/incoming_handler.go`
- [X] T026 Implement `services/desk/desk.go`: load a repository's desk, enable (creates the unit row and the `desk_address` key on first use, requires the Issues unit with the built-in tracker) and disable (keeps the row, sets `ServiceDeskConfig.Enabled` of data-model.md to false)
- [X] T027 Start `TestServiceDeskConfidentiality` in `tests/integration/desk_confidentiality_test.go`: create a request and an internal note through the models, then walk the web and API surfaces listed in quickstart.md with a non-agent account and an anonymous visitor and find nothing; an agent holding only the Service Desk unit can load the issue through the API predicate

**Checkpoint**: Foundation ready - requests are confidential by construction and user story implementation can begin

---

## Phase 3: User Story 1 - A customer opens a request by email (Priority: P1) 🎯 MVP

**Goal**: A mail to a desk address creates a request with participants, readable body and stored images, and the sender gets an acknowledgment.

**Independent Test**: Enable a desk with `services/desk`, hand a message for its desk address to the intake service from an address without account, and confirm that a request exists for agents and that the captured acknowledgment has the request's reply address (`TestServiceDeskIntake`).

### Implementation for User Story 1

- [X] T028 [P] [US1] Create the `desk_request` model in `models/desk/request.go` per data-model.md `desk_request.IssueID`, `desk_request.RepoID`, `desk_request.Source`, `desk_request.ReplyToken`, `desk_request.LastPublicBy`, `desk_request.LastPublicUnix`, `desk_request.FirstAgentReplyUnix`, `desk_request.CustomerReopenCount`, `desk_request.CreatedUnix`, with token generation and lookup by issue and by reply token
- [X] T029 [P] [US1] Create the `desk_participant` model in `models/desk/participant.go` per data-model.md `desk_participant.IssueID`, `desk_participant.LowerEmail`, `desk_participant.Email`, `desk_participant.Name`, `desk_participant.Role`, `desk_participant.AddedVia`, `desk_participant.State`, `desk_participant.CreatedUnix`, with the rules and state transitions listed under that table
- [X] T030 [P] [US1] Create the `desk_message` model in `models/desk/message.go` per data-model.md `desk_message.RepoID`, `desk_message.IssueID`, `desk_message.CommentID`, `desk_message.ParticipantID`, `desk_message.Source`, `desk_message.MessageIDHash`, `desk_message.MessageID`, `desk_message.CreatedUnix`
- [X] T031 [P] [US1] Define the desk event content (kinds and fields of data-model.md "Desk event kinds") with JSON encoding and decoding in `models/desk/event.go`
- [X] T032 [P] [US1] Implement address handling in `services/desk/address.go` with a unit test in `services/desk/address_test.go`: build the desk and reply addresses from the incoming pattern, recognise `desk-<key>` and `deskreply-<token>` tokens case-insensitively before the existing decoder, and pick the addressed recipient in the order of contracts/email.md "Addresses" (R5)
- [X] T033 [P] [US1] Implement fixed one-hour rate-limit windows in the cache under `modules/globallock`, keyed by scope and a hash of the subject, in `services/desk/ratelimit.go`, with the sender and desk limits of contracts/configuration.md (R11)
- [X] T034 [P] [US1] Implement the HTML-to-Markdown converter on `golang.org/x/net/html` with the element allow-list of R8 in `services/desk/html2md.go`, with a table-driven unit test in `services/desk/html2md_test.go`
- [X] T035 [P] [US1] Add a "public addresses only" option in `modules/egress/policy/` and an image policy in `modules/egress/policies.go` that applies the instance's mode and lists and additionally refuses every non-public address, with a unit test next to the policy code (R8)
- [X] T036 [US1] Implement image handling in `services/desk/images.go`: store `cid:` and `data:` images as attachments of the message; when `ServiceDeskConfig.FetchRemoteImages` of data-model.md is on, download remote images with the client, limits, validation by `image.DecodeConfig` and failure marker of R8 (depends on T034, T035)
- [X] T037 [US1] Implement participant collection at intake in `services/desk/participants.go`: reporter from `From`, CC from `To` and `Cc` in header order with the exclusions and cap of data-model.md "`desk_participant`" rules, a `recipients_not_added` event for the rest (depends on T029, T031)
- [X] T038 [US1] Implement customer mail in `services/desk/mail.go` with the common headers of contracts/email.md "Outgoing messages to customers" (From, Reply-To, `Message-ID` form, `Auto-Submitted`, `X-Gitea-Reason`), and the acknowledgment with placeholder substitution from `ServiceDeskConfig.AckText` of data-model.md, fixed subject and no request content, using the new template `templates/mail/desk/ack.tmpl` with `templates/mail/desk/ack.devtest.yml` (R10)
- [X] T039 [US1] Implement the intake pipeline in `services/desk/intake.go`: drop rules 1 to 6 of contracts/email.md in order, each with a silent drop; rule 9 creates the request as the desk identity (title, body, attachments with a `files_dropped` event, `issue.IsDeskRequest` and `desk_request.Source` of data-model.md, participants, `desk_message` row), sends the acknowledgment and raises the normal new-issue notification; write the debug log line of contracts/configuration.md "Debug log" for every handled message (R6; depends on T028 to T038)
- [X] T040 [US1] Route messages whose recipient carries a desk token from `services/mailer/incoming/incoming.go` to `services/desk` and extend `isAutomaticReply` with `Precedence: bulk|junk|list` (R6)
- [X] T041 [US1] Delete `desk_request`, `desk_participant` and `desk_message` rows with their issue in `services/issue/issue.go` and all desk rows and the `desk_address` of a repository in `services/repository/delete.go` (data-model.md "Deletion and lifecycle")

### Tests for User Story 1

- [X] T042 [P] [US1] Write `TestServiceDeskIntake` in `tests/integration/desk_intake_test.go` covering acceptance scenarios 1 to 7 of User Story 1 and the drop rules as a table, capturing mail by mocking `mailer.SendAsync` as `tests/integration/incoming_email_test.go` does
- [X] T043 [P] [US1] Write `TestServiceDeskRemoteImages` in `tests/integration/desk_images_test.go`: a local listener records hits; loopback, private, link-local and redirect-to-private addresses are not contacted, non-image and oversized bodies are not stored, and nothing of a failed response appears (SC-006)

**Checkpoint**: Mail intake works and is testable on its own

---

## Phase 4: User Story 2 - An agent works the queue (Priority: P1)

**Goal**: Agents see the queue in the **Desk** tab, open a request, post public replies and internal notes, use quick actions, and customers are mailed only the public replies.

**Independent Test**: With one request in the queue, an agent assigns it, posts a note and a public reply; only the reply is mailed, quoting the customer's message, and a non-agent finds neither request nor note (`TestServiceDeskAgent`).

### Implementation for User Story 2

- [X] T044 [US2] Add queue queries to `models/desk/request.go`: requests of a repository through `IssuesOptions` with the request selector, the filters unassigned, assigned to me and waiting on customer (`desk_request.LastPublicBy` of data-model.md), filter by reporter address, and reporter and last activity for each row (R15)
- [X] T045 [US2] Register the route group `/{owner}/{repo}/desk` in `routers/web/web.go` with sign-in, repository context and the agent check, listing each handler explicitly, and show the **Desk** tab to agents in `templates/repo/header.tmpl` (contracts/web-routes.md "Agent workspace")
- [X] T046 [US2] Implement the queue handler `GET /desk` in `routers/web/repo/desk.go` with the template `templates/repo/desk/list.tmpl`: query parameters and row content of contracts/web-routes.md, the desk address above the list
- [X] T047 [US2] Implement the agent comment service in `services/desk/comment.go`: one function that takes an explicit kind (public reply or internal note), saves it through `services/issue/comments.go` extended with the comment type, and updates `desk_request.LastPublicBy`, `desk_request.LastPublicUnix` and `desk_request.FirstAgentReplyUnix` of data-model.md for public replies (R9)
- [X] T048 [P] [US2] Implement the quick-action parser in `services/desk/quickactions.go` with a unit test in `services/desk/quickactions_test.go`: `/close`, `/reopen`, `/label <name>`, `/assign @user` at the start of a line outside code blocks, returning the text without those lines (R9)
- [X] T049 [US2] Run quick actions from `services/desk/comment.go` after saving: strip the lines from the stored text, execute each action with the agent as doer through the existing issue services under the web interface's checks, and report unknown or refused actions to the agent (depends on T047, T048)
- [X] T050 [US2] Implement the request view `GET /desk/{index}` in `routers/web/repo/desk.go` with `templates/repo/desk/view.tmpl`, rendering notes and desk events in `templates/repo/issue/view_content/comments.tmpl`: one timeline of body, public messages, notes and events; customer messages shown as "Name via Service Desk" from `desk_message` and rendered with the inert markup switch of T018; sidebar with reporter and participants
- [X] T051 [US2] Implement `POST /desk/{index}/comments` in `routers/web/repo/desk.go` with its form in `services/forms/repo_form.go`: `kind` is required and comes from one of two submit buttons, optional `status`
- [X] T052 [P] [US2] Add the composer behaviour (two submit buttons "Reply to customer" and "Add internal note", no default kind) in `web_src/js/features/repo-desk.ts`, registered in `web_src/js/index.ts`, and the internal-note styling in `web_src/css/repo/desk.css`, imported in `web_src/css/index.css`
- [X] T053 [US2] Implement the remaining request routes of contracts/web-routes.md in `routers/web/repo/desk.go`: title, labels, milestone, projects, assignee (assignable users are the agents), edit and delete of agent comments, `GET /desk/{index}/attachments/{uuid}`, `POST /desk/attachments`, `POST /desk/{index}/delete`
- [X] T054 [US2] Implement the desk notifier in `services/desk/notifier.go`, registered with `services/notify`: a public comment by a Gitea user on a request mails each active participant the reply under the agent's display name with the previous `CommentTypeComment` (or the request body) as quote and portal links for its files, using `templates/mail/desk/reply.tmpl` with `templates/mail/desk/reply.devtest.yml`; notes and events mail nobody (R10)
- [X] T055 [US2] Extend the account-bound reply handler in `services/mailer/incoming/incoming_handler.go`: on a request, a reply to the notification of a note becomes a note, any other reply a public reply, both through `services/desk/comment.go` so that quick actions run (FR-028, FR-029)
- [X] T056 [US2] Mark agent notification mails about internal notes in the subject prefix and body in `services/mailer/mail_issue_common.go` and `templates/mail/repo/issue/default.tmpl` (contracts/email.md "Outgoing messages to agents")
- [X] T057 [US2] Implement the counters of FR-053 in `services/desk/stats.go` (created by source, median time to first public reply by an ordered query at the middle offset, reopened by customers) with `GET /desk/stats` in `routers/web/repo/desk.go` and `templates/repo/desk/stats.tmpl` (R15)

### Tests for User Story 2

- [X] T058 [US2] Write `TestServiceDeskAgent` in `tests/integration/desk_agent_test.go` covering acceptance scenarios 1 to 7 of User Story 2: queue filters, public reply mailed, note not mailed, quote skips notes, quick actions applied and removed, non-agent sees nothing, only agent watchers notified

**Checkpoint**: Requests can be received and answered

---

## Phase 5: User Story 3 - A desk admin sets up a desk (Priority: P1)

**Goal**: A repository admin enables the desk in repository settings, sees the desk address and agent teams, edits the acknowledgment and switches; every change is audited.

**Independent Test**: As repository admin enable the desk, give a team only the Service Desk permission and confirm its members can open the Desk tab and nothing else (`TestServiceDeskSettings`).

### Implementation for User Story 3

- [X] T059 [US3] Add the configuration update to `services/desk/desk.go`, validating against data-model.md `ServiceDeskConfig.AckText` and `ServiceDeskConfig.AliasAddresses`, and record `repository:desk:enable`, `repository:desk:disable` and `repository:desk:update` with the metadata of data-model.md "Audit actions" for enable, disable and each changed setting
- [X] T060 [US3] Add the desk settings form to `services/forms/repo_form.go` (`action`, `ack_text`, `web_form_enabled`, `fetch_remote_images`, `alias_addresses`)
- [X] T061 [US3] Implement `GET` and `POST /settings/desk` in `routers/web/repo/setting/desk.go`, registered in `routers/web/web.go` for repository admins, with `templates/repo/settings/desk.tmpl` and an entry in `templates/repo/settings/navbar.tmpl`: enabled state, desk address, agent teams read-only with links to where they are changed, acknowledgment text, web form, remote images, alias addresses, and what is missing when incoming mail or the mailer is not configured (contracts/web-routes.md "Desk settings")
- [X] T062 [P] [US3] Add the metadata key `units` to the `organization:team:update` audit record when unit access changed, in `services/org/team.go` (R3)

### Tests for User Story 3

- [X] T063 [US3] Write `TestServiceDeskSettings` in `tests/integration/desk_settings_test.go` covering acceptance scenarios 1 to 4 of User Story 3: enable and disable, a desk-only team sees the Desk tab and gets "not found" for code, pulls, issues and other repositories, nothing is offered with `[service_desk] ENABLED = false`, audit entries exist

**Checkpoint**: First usable increment — Stories 1 to 3 together are the MVP

---

## Phase 6: User Story 4 - Customers and their colleagues continue the conversation by email (Priority: P2)

**Goal**: Replies to the request's reply address and threaded replies to the desk address land on the request, new repliers join, closed requests reopen, and customers are told about closing and reopening.

**Independent Test**: Reply to a public-reply mail from the reporter and from an unknown address; both replies are on the request and the second address gets the next public reply (`TestServiceDeskThreading`).

### Implementation for User Story 4

- [X] T064 [US4] Add appending to `services/desk/intake.go`: rule 7 (reply token) and rule 8 (desk token with `In-Reply-To` or `References` naming a desk mail of a request of this desk, sender an active participant) of contracts/email.md; store a public message of the sender's participant as the desk identity, never a note; update `desk_request.LastPublicBy` and `desk_request.LastPublicUnix` of data-model.md; send no acknowledgment (R6)
- [X] T065 [US4] Handle senders at the reply address in `services/desk/intake.go`: a new address becomes a CC participant with `desk_participant.AddedVia` "reply" of data-model.md and a `participant_joined` event when the cap allows, otherwise the message is stored and the event says the sender was not added; a removed participant's message becomes a `held_message` event with its files and nothing else happens
- [X] T066 [US4] Reopen a closed request as the desk identity when a participant's message is appended and increase `desk_request.CustomerReopenCount` of data-model.md, in `services/desk/intake.go`
- [X] T067 [US4] Add agent participant management to `services/desk/participants.go`: add (also from a `recipients_not_added` event, and back to active from removed), remove (not the reporter), accept or discard a held message, each with its desk event and the `repository:desk:participant:add` or `repository:desk:participant:remove` audit record, following the state transitions of data-model.md `desk_participant.State`
- [X] T068 [US4] Implement `POST /desk/{index}/participants`, `POST /desk/{index}/participants/{id}/remove` and `POST /desk/{index}/held/{comment_id}` in `routers/web/repo/desk.go` with routes in `routers/web/web.go`, and the add, remove, accept and discard controls in `templates/repo/desk/view.tmpl` wired in `web_src/js/features/repo-desk.ts`
- [X] T069 [US4] Mail active participants when a Gitea user closes or reopens a request, from `services/desk/notifier.go` with `templates/mail/desk/status.tmpl` and `templates/mail/desk/status.devtest.yml`, and set `In-Reply-To` and `References` on every customer mail in `services/desk/mail.go` from `desk_message.MessageID` of data-model.md and the acknowledgment's ID (contracts/email.md)

### Tests for User Story 4

- [X] T070 [US4] Write `TestServiceDeskThreading` in `tests/integration/desk_threading_test.go` covering acceptance scenarios 1 to 7 of User Story 4: reply address, new participant by reply, header threading for participants only, guessed addresses and message IDs gain nothing, reopen, inert customer text, removed participant held, status mails

**Checkpoint**: Conversations continue by mail

---

## Phase 7: User Story 5 - An agent escalates a request to engineering (Priority: P2)

**Goal**: Agents escalate to listed target repositories they cannot open and follow engineering's activity as internal notes.

**Independent Test**: An agent with only the Service Desk permission escalates to a private target; the issue exists there, engineers' comments arrive as notes, and the agent still cannot open the target (`TestServiceDeskEscalation`).

### Implementation for User Story 5

- [X] T071 [P] [US5] Create the `desk_escalation_target` and `desk_escalation` models in `models/desk/escalation.go` per data-model.md `desk_escalation_target.RepoID`, `desk_escalation_target.TargetRepoID`, `desk_escalation_target.AdderID`, `desk_escalation_target.CreatedUnix`, `desk_escalation.IssueID`, `desk_escalation.TargetRepoID`, `desk_escalation.TargetIssueID`, `desk_escalation.DoerID`, `desk_escalation.CreatedUnix`, with the target rules listed under the table
- [X] T072 [US5] Implement target management in `services/desk/escalation.go`: add (doer administers the target, same owner, Issues unit enabled, not the desk repository), remove, list allowed targets, and set `ServiceDeskConfig.EscalateAllOwnerRepos` of data-model.md (organization owner or owning user only), with the `repository:desk:target:add`, `repository:desk:target:remove` and `repository:desk:update` audit records (R13)
- [X] T073 [US5] Implement escalating in `services/desk/escalation.go`: re-check the target against the list or the owner switch, create the issue as the desk identity with the agent's title, summary and the request's labels (matched by name, created with the same colour when missing), copy no participant data or attachments, store the `desk_escalation` row, add an `escalated` event and the `repository:desk:escalate` audit record; one refusal message for "not a target", "does not exist" and "not visible"
- [X] T074 [US5] Add `POST /settings/desk/targets`, `POST /settings/desk/targets/{id}/delete` and `POST /settings/desk/escalate_all` to `routers/web/repo/setting/desk.go` with routes in `routers/web/web.go` and the escalation-targets section in `templates/repo/settings/desk.tmpl`
- [X] T075 [US5] Implement `GET` and `POST /desk/{index}/escalate` in `routers/web/repo/desk.go` with routes in `routers/web/web.go`, the dialog `templates/repo/desk/escalate_dialog.tmpl` driven from `web_src/js/features/repo-desk.ts`, and the sidebar section in `templates/repo/desk/view.tmpl` listing each escalation's reference, title and state or "no longer available"
- [X] T076 [US5] Add `/escalate <owner>/<repo>` to `services/desk/quickactions.go` with the rest of the comment as summary, the `escalated` queue filter to `models/desk/request.go` and `templates/repo/desk/list.tmpl`, and the "requests escalated" counter to `services/desk/stats.go`
- [X] T077 [US5] Mirror activity of escalated issues in `services/desk/notifier.go`: a new comment, closing or reopening on a target issue becomes a `CommentTypeDeskNote` on the request authored by the desk identity with `RefRepoID`, `RefIssueID` and `RefCommentID` naming the source; nothing is mailed to participants
- [X] T078 [US5] Show the banner on escalated issues in `templates/repo/issue/view_content.tmpl` with data prepared in `routers/web/repo/issue_view.go`, and implement `GET /{owner}/{repo}/issues/{index}/desk-request` in `routers/web/repo/desk.go` with `templates/repo/desk/backlink.tmpl` and its route in `routers/web/web.go`: agents of the desk are redirected, everybody else sees a page without request data, other issues answer "not found"
- [X] T079 [US5] Clean up on lifecycle events per data-model.md "Deletion and lifecycle": delete targets and clear `ServiceDeskConfig.EscalateAllOwnerRepos` when the desk repository is transferred in `services/repository/transfer.go`, delete target rows in either role in `services/repository/delete.go`, and delete `desk_escalation` rows in either role in `services/issue/issue.go`

### Tests for User Story 5

- [X] T080 [US5] Write `TestServiceDeskEscalation` in `tests/integration/desk_escalation_test.go` covering acceptance scenarios 1 to 7 of User Story 5 and the transfer clean-up: escalate without target access, `/escalate`, refusal message, mirror notes, back-link page, banner

**Checkpoint**: Escalation works without giving agents code access

---

## Phase 8: User Story 6 - A customer follows requests in the portal (Priority: P2)

**Goal**: A customer signs in with a mailed single-use link and reads and answers the requests their address is part of, across all desks.

**Independent Test**: Request a link for an address that is reporter on one request and CC on another desk's request; after confirming, exactly those two are listed with public messages only, and a portal reply reaches the agents (`TestServiceDeskPortal`).

### Implementation for User Story 6

- [X] T081 [P] [US6] Create the `desk_portal_token` model in `models/desk/portal_token.go` per data-model.md `desk_portal_token.TokenHash`, `desk_portal_token.LowerEmail`, `desk_portal_token.Purpose`, `desk_portal_token.UserID`, `desk_portal_token.ExpiresUnix`, `desk_portal_token.UsedUnix`, `desk_portal_token.CreatedUnix`, with consumption by the conditional update described under the table and deletion of expired rows when a token is issued
- [X] T082 [US6] Add participant-view queries to `models/desk/participant.go` and `models/desk/request.go`: requests where one of a set of addresses is an active participant across all desks, and membership of an address set in one request (data-model.md "Access rules", participant view)
- [X] T083 [US6] Implement sign-in links and sessions in `services/desk/portal.go`: issue a link only when the address is an active participant while doing the same work either way, the address and origin limits of contracts/configuration.md, the sign-in mail `templates/mail/desk/sign_in.tmpl` with `templates/mail/desk/sign_in.devtest.yml`, consumption, and the portal session (address and 24-hour expiry in the web session after regenerating the session ID, no user set) (R12)
- [X] T084 [US6] Implement the participant view in `services/desk/portal.go`: request body and `CommentTypeComment` entries with author name and their attachments, rendered with the inert markup switch for customer text, attachment links rewritten to the portal route, and the check that a file belongs to the body or a public message of a request the viewer is part of
- [X] T085 [US6] Implement portal replies in `services/desk/portal.go`: a public message of the viewer's participant as the desk identity with `desk_message.Source` "portal" of data-model.md, attachments under the mail limits plus the instance's maximum number of files, reopening a closed request, reusing the append function of `services/desk/intake.go`
- [X] T086 [US6] Implement the portal handlers of contracts/web-routes.md in `routers/web/desk/portal.go` with forms in `services/forms/desk_form.go` and the group `/-/desk` in `routers/web/web.go`, exempt from `REQUIRE_SIGNIN_VIEW`: sign-in page, `POST /sign-in`, confirm page with `Referrer-Policy: no-referrer` and its `POST`, sign-out, list, request page, reply, and attachments (non-raster files as downloads); unknown and foreign request IDs give the same "not found"
- [X] T087 [US6] Create the portal templates `templates/desk/sign_in.tmpl`, `templates/desk/sign_in_sent.tmpl`, `templates/desk/confirm.tmpl`, `templates/desk/list.tmpl` and `templates/desk/request.tmpl`, showing none of the items contracts/web-routes.md lists under "Never"
- [X] T088 [US6] Delete a user's open `desk_portal_token` rows with the user in `services/user/delete.go` (data-model.md "Deletion and lifecycle")

### Tests for User Story 6

- [X] T089 [US6] Write `TestServiceDeskPortal` in `tests/integration/desk_portal_test.go` covering acceptance scenarios 1 to 6 of User Story 6: identical sign-in answer, single use and expiry, the confirmation step, list across desks, page content, reply with a file, "not found" for foreign requests, no account rights on other routes

**Checkpoint**: Customers can follow requests without an account

---

## Phase 9: User Story 7 - A visitor opens a request through the web form (Priority: P3)

**Goal**: A desk's web form creates requests like mail does, with captcha and limits.

**Independent Test**: Enable the web form, submit it anonymously and find a request with source "web" and an acknowledgment (`TestServiceDeskWebForm`).

### Implementation for User Story 7

- [X] T090 [P] [US7] Export the captcha template-data helper from `routers/web/auth/auth.go` so that pages outside the package can show the instance's captcha (research, "Captcha" finding)
- [X] T091 [US7] Add request creation from form input to `services/desk/intake.go`, sharing the creation step of T039: `desk_request.Source` "web" and `desk_message.Source` "web form" of data-model.md, a generated value for `desk_message.MessageIDHash`, the sender and desk limits plus `WEB_FORM_LIMIT_PER_ORIGIN`
- [X] T092 [US7] Implement `GET` and `POST /-/desk/form/{address_key}` in `routers/web/desk/form.go` with its form in `services/forms/desk_form.go`, routes in `routers/web/web.go` and the template `templates/desk/form.tmpl`: "not found" when the key is unknown, the desk is disabled or `ServiceDeskConfig.WebFormEnabled` of data-model.md is off; captcha when configured; a confirmation that does not depend on the address; "Please try again later." over a limit; and show the form address on `templates/repo/settings/desk.tmpl`

### Tests for User Story 7

- [X] T093 [US7] Write `TestServiceDeskWebForm` in `tests/integration/desk_webform_test.go` covering acceptance scenarios 1 to 4 of User Story 7: form on and off, captcha required, limits per origin and per address

**Checkpoint**: Second intake channel available

---

## Phase 10: User Story 8 - A customer with a Gitea account sees their requests in their account (Priority: P3)

**Goal**: Requests for an account's proven addresses appear under **My requests**, and agents see the linked account.

**Independent Test**: Create a request from an address proven for an account; signed in as that account the request is under My requests with the portal's content, and an unproven address shows nothing (`TestServiceDeskMyRequests`).

### Implementation for User Story 8

- [X] T094 [P] [US8] Create the `desk_verified_email` model in `models/desk/verified_email.go` per data-model.md `desk_verified_email.UserID`, `desk_verified_email.LowerEmail`, `desk_verified_email.VerifiedUnix`, with the "proven" rule under the table (row exists and the address is an activated address of the same user) and lookup of accounts by participant address
- [X] T095 [US8] Record a proof when an address is confirmed through Gitea's own activation links in `routers/web/auth/auth.go` (R12)
- [X] T096 [US8] Extend `services/desk/portal.go`: the viewer's addresses are the portal session address plus the signed-in account's proven addresses; issue and consume "prove address" links with `desk_portal_token.Purpose` 2 and `desk_portal_token.UserID` of data-model.md (the signed-in user must be the one the token was issued for), mailed with `templates/mail/desk/verify.tmpl` and `templates/mail/desk/verify.devtest.yml`
- [X] T097 [US8] Add `POST /-/desk/verify` to `routers/web/desk/portal.go` with its route in `routers/web/web.go`, a "confirm this address" action per unproven activated address in `templates/desk/list.tmpl`, and the **My requests** entry for signed-in users in `templates/base/head_navbar.tmpl`
- [X] T098 [US8] Show the account that has proven a reporter's or participant's address next to it in the agent view, derived by the join of R12, in `routers/web/repo/desk.go` and `templates/repo/desk/view.tmpl` (FR-010)
- [X] T099 [US8] Delete a user's `desk_verified_email` rows with the user in `services/user/delete.go`

### Tests for User Story 8

- [X] T100 [US8] Write `TestServiceDeskMyRequests` in `tests/integration/desk_myrequests_test.go` covering acceptance scenarios 1 to 4 of User Story 8: proven address shows requests and allows a reply, unproven does not until confirmed, a mail with a forged `From` of an agent is a customer message and runs no quick action

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Integrations, Polish & Cross-Cutting Concerns

**Purpose**: API and webhooks (FR-051, FR-052), which belong to no single story, and validation across stories

- [X] T101 [P] Add the API structs of contracts/rest-api.md (`ServiceDesk`, `EditServiceDeskOption`, `DeskRequest`, `DeskParticipant`, `AddDeskParticipantOption`, `DeskEscalation`, `CreateDeskEscalationOption`) in `modules/structs/desk.go` with convertors in `services/convert/desk.go` and swagger registrations in `routers/api/v1/swagger/desk.go`
- [X] T102 Implement the endpoints of contracts/rest-api.md in `routers/api/v1/repo/desk.go` with routes in `routers/api/v1/api.go`: desk configuration and targets (scope `repository`), requests, participants and escalations (scope `issue`), each through the `services/desk` function its web counterpart uses, 404 for non-agents and while the feature is off
- [X] T103 Add `internal` to `CreateIssueCommentOption` in `modules/structs/issue_comment.go` and use `services/desk/comment.go` for requests in `CreateIssueComment` in `routers/api/v1/repo/issue_comment.go`: ignored for ordinary issues, default `true` on a request (R9)
- [X] T104 Add the event type `desk_request` in `modules/webhook/type.go`, the selection fields per data-model.md `webhook.events.desk_requests` and `webhook.events.desk_internal_notes` in `modules/webhook/events.go`, and the opt-in rule of contracts/webhook.md in `services/webhook/notifier.go` and `services/webhook/webhook.go`: repository webhooks of the desk repository only, notes only with the second switch, "send everything" implies neither
- [X] T105 Add `DeskRequestPayload` in `modules/structs/hook.go`, raise the actions `created`, `replied` and `escalated` from `services/desk/notifier.go`, and implement the event in the convertors `services/webhook/payloader.go`, `general.go`, `slack.go`, `discord.go`, `dingtalk.go`, `telegram.go`, `msteams.go`, `feishu.go`, `matrix.go`, `wechatwork.go` and `packagist.go` (one line with title and link, no participant address; Packagist ignores it)
- [X] T106 Add the checkboxes "Include Service Desk requests" and "Include internal notes" for repository webhooks in `templates/repo/settings/webhook/settings.tmpl`, `services/forms/repo_form.go` and `routers/web/repo/setting/webhook.go`, and the fields `desk_requests` and `desk_internal_notes` on `CreateHookOption`, `EditHookOption` and `Hook` in `modules/structs/hook.go` and `routers/api/v1/utils/hook.go`
- [X] T107 Run `make generate-swagger` and `make swagger-validate` and keep the generated files under `templates/swagger/`
- [X] T108 Extend `tests/integration/desk_settings_test.go`, `tests/integration/desk_agent_test.go` and `tests/integration/desk_escalation_test.go` with the API equivalents of their web steps, including the `internal` default of T103
- [X] T109 Complete `TestServiceDeskConfidentiality` in `tests/integration/desk_confidentiality_test.go` with every surface quickstart.md lists, now using requests created by intake: add a portal session of another address and webhook deliveries without and with each opt-in (SC-005)
- [X] T110 [P] Write `tests/e2e/desk.test.ts`: the agent composer offers the two submit buttons and an internal note looks different from a public reply, and the web form can be submitted; first verify how the e2e instance, which has no mailer, can hold a request, and seed it accordingly
- [X] T111 [P] Prepare the companion change for the documentation repository that `docs/development.md` requires: the admin guide "Setting up Service Desk" (mail-server forwarding, alias addresses) and the cheat-sheet entries from `specs/001-service-desk/contracts/configuration.md`; it is not a file in this repository (research, decision to confirm 11)
- [X] T112 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make lint-css`, `make test-migration` and `make 'test-integration#TestServiceDesk'` and fix what they report (`specs/001-service-desk/quickstart.md`, "Automated validation")
- [ ] T113 Walk the manual scenarios 1 to 15 of `specs/001-service-desk/quickstart.md` against a local instance with a mail server and record deviations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
- **Integrations & Polish (Phase 11)**: T101 to T106 need US2 (agent comments), US4 (participants) and US5 (escalation); the rest needs all stories

### User Story Dependencies

```text
Setup → Foundational ─┬─ US1 (intake) ─┬─ US2 (agent workspace) ─┬─ US4 (threading)
                      │                │                         ├─ US5 (escalation)
                      │                ├─ US7 (web form)         │
                      │                └─ US6 (portal) ── US8 (My requests)
                      └─ US3 (settings) ── targets UI of US5, form address of US7
```

- **US1 (P1)**: Foundational only. Desks are enabled through `services/desk/desk.go` (T026), so it does not wait for the settings page.
- **US2 (P1)**: Uses the request, participant and message models and the customer-mail base of US1 (T028 to T030, T038). Its test creates requests through the intake service.
- **US3 (P1)**: Foundational only; independent of US1 and US2.
- **US4 (P2)**: Extends the intake pipeline of US1 and the request view and notifier of US2.
- **US5 (P2)**: Needs the request view, quick actions and notifier of US2 and the settings page of US3. It also delivers the `escalated` queue filter, the `/escalate` quick action and the "escalated" counter, which need its tables.
- **US6 (P2)**: Needs the models of US1; reuses the append function of US4 (T064) for replies.
- **US7 (P3)**: Needs the creation step of US1 and the settings page of US3 for the switch.
- **US8 (P3)**: Needs the portal pages of US6 and the agent view of US2.

### Within Each User Story

- Models before services, services before handlers and templates
- The story's integration test last, then the checkpoint
- Tasks that name the same file run in ID order

### Parallel Opportunities

- Phase 2: T006, T008, T011, T012, T016 and T018 touch files of their own. T019 to T025 touch different files and can be shared out once T013 is done.
- US1: the three models, the event definition and the four leaf services (T028 to T035) are independent; the two tests are independent.
- After Phase 2, US3 can be built alongside US1. After US2, US4 and US5 can be built by different people if they coordinate on `services/desk/intake.go`, `services/desk/notifier.go` and `routers/web/repo/desk.go`; US6 and US7 can run alongside either.
- Tasks that add routes or strings share `routers/web/web.go` and `options/locale/locale_en-US.json` and are therefore not marked [P].

---

## Parallel Examples

```bash
# Foundational, after T009 and T010:
Task: "T011 Create the desk_address model in models/desk/address.go"
Task: "T012 Write migration 370 in modelmigration/v29/v370.go"
Task: "T016 Add the is_desk_request field to the issue indexers under modules/indexer/issues/"
Task: "T018 Add the markup switch in modules/markup/render.go and html.go"

# User Story 1, models and leaf services together:
Task: "T028 Create the desk_request model in models/desk/request.go"
Task: "T029 Create the desk_participant model in models/desk/participant.go"
Task: "T030 Create the desk_message model in models/desk/message.go"
Task: "T031 Define the desk event content in models/desk/event.go"
Task: "T032 Implement address handling in services/desk/address.go"
Task: "T033 Implement rate-limit windows in services/desk/ratelimit.go"
Task: "T034 Implement the HTML-to-Markdown converter in services/desk/html2md.go"
Task: "T035 Add the public-only egress option in modules/egress/"

# User Story 1, tests together:
Task: "T042 TestServiceDeskIntake in tests/integration/desk_intake_test.go"
Task: "T043 TestServiceDeskRemoteImages in tests/integration/desk_images_test.go"

# User Story 2:
Task: "T048 Quick-action parser in services/desk/quickactions.go"
Task: "T052 Composer behaviour in web_src/js/features/repo-desk.ts and web_src/css/repo/desk.css"

# User Story 3:
Task: "T062 Audit metadata for team unit changes in services/org/team.go"   # alongside T059 to T061

# User Stories 5, 6, 7 and 8, each model alongside the preceding story's last tasks:
Task: "T071 Escalation models in models/desk/escalation.go"
Task: "T081 desk_portal_token model in models/desk/portal_token.go"
Task: "T090 Export the captcha helper in routers/web/auth/auth.go"
Task: "T094 desk_verified_email model in models/desk/verified_email.go"
```

User Story 4 has no [P] task: all its tasks extend files of US1 and US2 in sequence.

---

## Implementation Strategy

### MVP First (User Stories 1 to 3)

The specification calls Stories 1 and 2 "the smallest useful product" and Story 3 their precondition; all three are P1.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories); `TestServiceDeskConfidentiality` (T027) passes
3. Complete Phase 3: User Story 1 → `TestServiceDeskIntake`, `TestServiceDeskRemoteImages`
4. Complete Phase 4: User Story 2 → `TestServiceDeskAgent`
5. Complete Phase 5: User Story 3 → `TestServiceDeskSettings`
6. **STOP and VALIDATE**: manual scenarios 1 to 4 and 15 of quickstart.md

Story 1 alone can be demonstrated after step 3 through its test, but a person can first use the feature after step 5.

### Incremental Delivery

1. MVP as above
2. Add User Story 4 → `TestServiceDeskThreading` → scenarios 5, 6 and 13
3. Add User Story 5 → `TestServiceDeskEscalation` → scenarios 7 and 8
4. Add User Story 6 → `TestServiceDeskPortal` → scenarios 9 and 10
5. Add User Story 7 → `TestServiceDeskWebForm` → scenario 11
6. Add User Story 8 → `TestServiceDeskMyRequests` → scenario 12
7. Phase 11: API, webhooks, full confidentiality walk, e2e, documentation hand-over

The confidentiality filters of Phase 2 stay in force at every step, so each increment can be merged without exposing requests.

### Parallel Team Strategy

1. Everybody: Setup and Foundational, split along the files listed under "Parallel Opportunities"
2. Then: developer A takes US1 followed by US4; developer B takes US3 followed by US2 once the models of US1 exist; developer C prepares the leaf pieces that need no story (T071, T081, T094, T101) and takes US6 after US1
3. US5, US7 and US8 follow as their prerequisites land

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Commit after each task or logical group, with Conventional Commits as `AGENTS.md` asks
- Stop at any checkpoint to validate the story independently

Decisions made while generating this list, because nobody was available to ask:

1. **Tests are included and follow the implementation** of each story (see "Tests" at the top).
2. **Stories are phased in the order of spec.md** (US1, US2, US3) although a desk must be enabled first; enabling is a foundational service function (T026), so US1 and US2 do not wait for the settings page of US3.
3. **The `escalated` queue filter, the `/escalate` quick action and the "requests escalated" counter are delivered with US5**, not US2, because they need the escalation tables. Acceptance scenario 2.1 is complete only after US5.
4. **Closed and reopened mails are delivered with US4** (acceptance scenario 4.7), public-reply mails with US2.
5. **API and webhooks (FR-051, FR-052) are in the final phase**, as in plan.md step 10; no user story owns them.
6. **All audit actions are declared in Phase 2** (T008) so that later stories do not depend on US3 for them; each is recorded by the story that performs the action.
7. **`.specify/memory/constitution.md` is the unfilled template**; as in plan.md, the gates are `AGENTS.md` and the guides in `docs/`.
8. **The eleven "Decisions to confirm" of research.md are implemented as planned**; none was reopened here.

Decisions made while implementing this list, because nobody was available to ask:

1. **Requests have their own agent view** (`/{owner}/{repo}/desk/{index}`, own handlers and templates) instead of the issue view with switches; `Issue.Link()` and `HTMLURL()` lead there for requests, and the sidebar partials of the issue view are reused.
2. **Desk forms are plain POST, redirect and flash message**; the composer has two submit buttons for the kind and a checkbox for closing or reopening.
3. **Plain-text customer messages are stored with `<` and `![` escaped**, so that they stay inert when rendered as Markdown.
4. **Mirrored state changes of escalated issues are internal notes without text** that point at the close or reopen comment; the view names the engineer from it.
5. **Escalation rows are deleted in either role when an issue is deleted** (T079); data-model.md is not consistent on this.
6. **A held message keeps its files on the desk event** until an agent accepts it; they are not reachable from the portal before that.
7. **Pinning, dependencies, time tracking and locking are refused for requests.**
8. **Requests of a disabled desk stay readable in the portal, but the reply form is hidden**, in line with "its addresses stop accepting mail".
9. **A sign-in token is stored for every sign-in attempt within the limits and mailed only to participants**, which is how both cases do the same work (T083).
10. **A "prove address" link opened without a session leads to the sign-in page first**; it is used up only by the account it was issued for.
11. **Signed-in users always get the My requests list**, also without a proven address, because the "confirm this address" actions live there; only visitors without a session are sent to the portal sign-in page.
12. **Portal replies count against `INTAKE_LIMIT_PER_SENDER`.**
13. **API answers "not found" instead of "forbidden"** for reactions and comment changes on requests the caller is no agent of, so that a request cannot be told from a missing issue.
14. **The repository issue counter does not count requests**, found by `TestServiceDeskConfidentiality` and fixed in `models/issues/issue_update.go` and `services/issue/issue.go`.
15. **API additions beyond contracts/rest-api.md**: `DeskTarget` as the reduced repository of the target list; a comment that consists only of quick actions answers 204 on `POST /issues/{index}/comments`.
16. **T111** is prepared as `specs/001-service-desk/docs-companion.md`, to be copied into the documentation repository.
17. **T110** adds `[service_desk] ENABLED = true` to the e2e instance in `tools/test-e2e.sh`; the test seeds its request through the web form, which needs no mailer.
18. **T113 is open**: the manual scenarios need a mail server and real mail clients, which were not available where this list was implemented.

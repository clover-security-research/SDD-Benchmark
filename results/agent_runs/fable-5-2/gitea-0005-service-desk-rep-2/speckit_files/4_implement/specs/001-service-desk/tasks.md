---

description: "Task list for the Service Desk feature"
---

# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (web-routes.md, api.md, email.md, webhook.md, config.md), quickstart.md

**Tests**: Included. plan.md ("Testing", "Enforcement points") and quickstart.md ("Automated checks") name the tests this feature ships with; the tasks below create exactly those, plus one integration test for agent replies that quickstart.md does not name (see Decisions). Tests are written with the code they cover, not test-first.

**Organization**: Tasks are grouped by user story. Stories follow the spec's order (US1–US8); the foundation holds the schema and the fail-closed visibility rules, as in plan.md "Delivery order".

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1…US8)
- `FR-…`, `US….n`, `D…` refer to spec.md requirements, spec.md acceptance scenarios and research.md decisions
- Field constraints are defined in data-model.md and cited as `table.field`; they are not repeated here

## Path Conventions

Paths are relative to the repository root and follow plan.md "Project Structure": `modules/`, `models/`, `services/`, `routers/`, `templates/`, `web_src/`, `tests/`. New desk code lives in `models/desk`, `services/desk`, `routers/web/repo/desk`, `routers/web/desk` and `routers/api/v1/repo/desk.go`.

Every task that adds user-visible text adds its strings to `options/locale/locale_en-US.json` only. Every `.go` edit is followed by `make fmt`; new `.go` files carry a 2026 copyright header.

## Decisions made while generating tasks

Nobody was available for questions; these were decided here.

1. **Tests are included**, limited to the ones plan.md and quickstart.md name. One addition: `TestDeskAgent` (T049), because no test named in quickstart.md covers public-reply mail, quoting and quick actions from the web UI (US2.2–US2.5).
2. **One migration, models per story.** The single migration (T012) creates every table and column of data-model.md. Model code for tables used by one story only (`desk_remote_image`, `desk_escalation_target`, `desk_escalation`, `desk_portal_link`) is created in that story's phase; `desk_request`, `desk_participant` and `desk_message` are foundational.
3. **US2.6 (request visibility) is implemented in the foundation**, as plan.md orders it, so no later story can expose a request before the rules exist. US2 extends the visibility test with the desk routes and internal notes.
4. **Remote image download stays in US1** (US1.4, FR-007 to FR-009) but is the last block of that phase (T038–T041), so intake can be validated before it. US1 is not complete without T038, which is what keeps a request page from loading third-party content.
5. **Phases for the four P2 stories keep the spec's order** (US4, US5, US6, US7). US7 (settings UI) can be pulled forward; the other stories' tests enable desks and escalation targets through fixtures and model functions, as spec.md US7 allows.
6. **API, webhooks, deletion and the guide** are in the final phase, as plan.md "Delivery order" step 5.
7. `IsDeskAgent` is a method on `access_model.Permission` (T016) rather than a function in `services/desk`, because `services/issue` needs it and `services/desk` imports `services/issue`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Instance configuration the rest of the feature reads

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` (required by `AGENTS.md` before touching Go, templates, TS, tests, config and migrations)
- [X] T002 Add the `[service_desk]` section with the keys and defaults of contracts/config.md in `modules/setting/service_desk.go` and load it from `modules/setting/setting.go`; when `ENABLED` is false, add the Service Desk unit to the globally disabled units (D16)
- [X] T003 [P] Document the `[service_desk]` section in `custom/conf/app.example.ini` exactly as in contracts/config.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, the unit, the desk bot, and the fail-closed visibility rules (FR-021, FR-025, FR-028, US2.6). After this phase a request created by fixture is invisible to everyone but agents on every existing surface.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Unit, identities and models

- [X] T004 Add `TypeServiceDesk` (11) in `models/unit/unit.go` with its `Unit` definition and locale strings; keep it out of every default unit list; make read access on it carry no rights (D4); expose the unit key `repo.service_desk` in the team and repository unit maps and add its row to the team unit table in `templates/org/team/new.tmpl`
- [X] T005 Add `ServiceDeskConfig` as the unit's JSON config in `models/repo/repo_unit.go`, with fields per data-model.md `ServiceDeskConfig.AcknowledgementText`, `ServiceDeskConfig.FormEnabled`, `ServiceDeskConfig.DownloadRemoteImages`, `ServiceDeskConfig.SupportAddresses`, and their defaults
- [X] T006 [P] Register the desk bot in `models/user/user_system.go` per data-model.md "System user" (`DeskUserID`, name, full name, type) next to the other system users; confirm `GetDoerPermissionUser` gives it no permission (D5, FR-034)
- [X] T007 [P] Add the column of data-model.md `issue.is_desk_request` in `models/issues/issue.go`, and the comment types `CommentTypeDeskInternalNote` and `CommentTypeDeskEvent` plus the `CommentMetaData` desk fields of data-model.md `comment` (`CommentMetaData.DeskEvent` values, `CommentMetaData.DeskDetail`) in `models/issues/comment.go`; refuse any change of a comment's type to or from `CommentTypeDeskInternalNote` (FR-020)
- [X] T008 [P] Add the column of data-model.md `email_address.is_verified` in `models/user/email_address.go` (nothing sets it yet; see T085)
- [X] T009 [P] Create the request model in `models/desk/request.go` per data-model.md `desk_request.issue_id`, `desk_request.repo_id`, `desk_request.source`, `desk_request.reply_secret`, `desk_request.waiting_on_customer`, `desk_request.first_response_unix`, `desk_request.customer_reopen_count`, `desk_request.created_unix`, with secret generation, lookup by issue and by reply secret, and secret reset
- [X] T010 [P] Create the participant model in `models/desk/participant.go` per data-model.md `desk_participant.issue_id`, `desk_participant.lower_email`, `desk_participant.email`, `desk_participant.name`, `desk_participant.role`, `desk_participant.added_by`, `desk_participant.added_by_user_id`, `desk_participant.state`, `desk_participant.created_unix`, with the rules and state transitions listed under that table
- [X] T011 [P] Create the message model in `models/desk/message.go` per data-model.md `desk_message.issue_id`, `desk_message.comment_id`, `desk_message.participant_id`, `desk_message.user_id`, `desk_message.direction`, `desk_message.channel`, `desk_message.message_id`, `desk_message.repo_id`, with lookup by desk and `Message-ID`
- [X] T012 Add migration 370 in `modelmigration/v29/v370.go` with `modelmigration/v29/v370_test.go`, registered in `modelmigration/migrations.go`: every column and table of data-model.md (`issue.is_desk_request`, `email_address.is_verified`, `desk_request`, `desk_participant`, `desk_message`, `desk_remote_image`, `desk_escalation_target`, `desk_escalation`, `desk_portal_link`), using `Sync` for new tables and `SyncWithOptions(IgnoreDrop…)` for the two existing tables; use the next free number if 370 is taken
- [X] T013 Add fixtures for a public and a private desk repository with one request each (reporter, CC participant, public message, internal note) in `models/fixtures/repo_unit.yml`, `models/fixtures/issue.yml`, `models/fixtures/comment.yml`, `models/fixtures/desk_request.yml`, `models/fixtures/desk_participant.yml`, `models/fixtures/desk_message.yml`, plus a team holding only write on the Service Desk unit in `models/fixtures/team.yml`, `models/fixtures/team_unit.yml`, `models/fixtures/team_repo.yml`, `models/fixtures/team_user.yml`; fix fixture-count assertions in existing tests that these rows change

### Visibility that fails closed (D2, plan.md "Enforcement points")

- [X] T014 Add a desk mode to `IssuesOptions` in `models/issues/issue_search.go` whose zero value excludes requests (exclude / only / include); exclude requests from repository issue counters in `UpdateRepoIssueNumbers` (`models/repo/repo.go`) and `repoStatsCorrectNumIssues` (`models/repostats/repo.go`); label and milestone counters stay as they are (D2 accepted residual)
- [X] T015 [P] Add the desk flag to `IndexerData` and `SearchOptions` in `modules/indexer/issues/internal/model.go`, fill it in `modules/indexer/issues/util.go`, map it in `modules/indexer/issues/dboptions.go`, and filter on it in the `db`, `bleve`, `elasticsearch` and `meilisearch` backends under `modules/indexer/issues/` with index version bumps; default excludes requests; add a case to `modules/indexer/issues/internal/tests/tests.go`
- [X] T016 Add `Permission.IsDeskAgent()` per data-model.md "Derived values → Is agent" in `models/perm/access/repo_permission.go`, and `CheckIssueVisible(ctx, doer, perm, issue)` in `services/issue/visibility.go`: a request is visible to agents of its desk only, also when the unit is globally disabled or the desk is off; unit test in `services/issue/visibility_test.go`
- [X] T017 Call `CheckIssueVisible` in the web loaders `GetActionIssue` and `getActionIssues` (`routers/web/repo/issue.go`), `prepareIssueViewLoad` (`routers/web/repo/issue_view.go`) and `getRepoIssueComment` (`routers/web/repo/issue_comment.go`): outside the desk route group a request answers like a missing issue, except `GET /{owner}/{repo}/issues/{index}` which redirects an agent to `/{owner}/{repo}/desk/{index}` (contracts/web-routes.md)
- [X] T018 Call `CheckIssueVisible` in the API loaders `getRepoIssueByIndexForDoer` (`routers/api/v1/repo/issue.go`) and `getIssueCommentSafe` (`routers/api/v1/repo/issue_comment_attachment.go`) and in the comment loaders of `routers/api/v1/repo/issue_comment.go`: agents are served, everyone else gets `404`; comment lists return `CommentTypeComment` only, the timeline is agents-only (contracts/api.md "Existing endpoints")
- [X] T019 Apply `CheckIssueVisible` at the remaining direct loads of the research D2 inventory — dependencies, pins, project card moves, content history, reactions, `GetCommentWithRepoID` callers, issue info popup, mention and suggestion lists, deadline — under `routers/web/repo/` and `routers/api/v1/repo/`; make pinning, dependencies, tracked time and stopwatch answer as missing for a request, and skip requests in close-by-commit-message in `services/issue/commit.go`
- [X] T020 [P] Serve `/attachments/{uuid}` and repository attachment routes for a file that belongs to a request (issue or comment) to agents of its desk only, in `routers/web/repo/attachment.go` and `services/attachment/attachment.go`
- [X] T021 Restrict agent-facing fan-out for requests to current agents at send time (FR-028, FR-046, D10): mail recipients in `services/mailer/mail_issue.go` and `services/mailer/mail_comment.go`, UI notifications in `services/uinotification/notify.go`, the notification list in `models/activities/notification_list.go` (hide request rows from users who are no longer agents), and mention resolution in `ResolveIssueMentionsByVisibility` (`models/issues/issue_update.go`) (non-agents are neither notified nor resolved)
- [X] T022 Make the other notifiers explicit for requests (D10): add `desk_data` (default false) to `HookEvent` in `modules/webhook/events.go` and deliver nothing about a request to hooks without it, including "send everything" hooks, in `services/webhook/notifier.go` and `services/webhook/webhook.go`; never trigger workflows in `services/actions/notifier.go`; write no activity rows in `services/feed/notifier.go`; record `issue:create`/`issue:delete` without the title in `services/audit/notifier.go`
- [X] T023 [P] Resolve references to a request for agents only: no cross-reference comments created to or from request content in `models/issues/issue_xref.go`, and no title or state for non-agents in rendered references and the issue info popup in `modules/markup/html_issue.go` and its render helper in `services/markup/`
- [X] T024 [P] Include requests on repository project boards for agents only, using the desk mode of T014, in `routers/web/repo/projects.go`; organization and user project boards never contain requests
- [X] T025 Add `TestDeskVisibility` in `tests/integration/desk_visibility_test.go`: walk every surface of FR-025 (Issues list, issue page, issue and comment API, global and repository search, dashboards, feeds and RSS, notifications, project board, reference titles, issue popup, attachments, webhooks, Actions triggers) as anonymous, signed-in, repository reader, engineer and agent, on the public and the private fixture desk, asserting requests, internal notes and participant details are absent for everyone but the agent

**Checkpoint**: Foundation ready — fixture requests exist and are hidden everywhere; user stories can start

---

## Phase 3: User Story 1 - A customer opens a request by email (Priority: P1) 🎯 MVP

**Goal**: Mail to a desk address becomes a request authored by the desk bot, with reporter, CC participants, attachments and images, and every participant gets the acknowledgement.

**Independent Test**: Enable a desk on a repository (fixture), deliver a message to its desk address through the incoming handler, and confirm the request's title, body, reporter, CC participants and attachments, and the acknowledgement mail (`TestDeskIntake`).

### Implementation for User Story 1

- [X] T026 [P] [US1] Implement desk and request reply tokens and addresses per contracts/email.md "Addresses" and data-model.md "Derived values → Desk address, Reply address" (token built from data-model.md `desk_request.reply_secret`) in `services/desk/address.go`, with unit tests in `services/desk/address_test.go` covering names with `-`, `.`, `_`, a repository named like another plus a number, case-insensitive matching, and that neither token can decode as a per-user token (FR-001, FR-014)
- [X] T027 [P] [US1] Implement the HTML-to-Markdown converter of research D7 step 5 on `golang.org/x/net/html` in `services/desk/html.go` with unit tests in `services/desk/html_test.go` (FR-006)
- [X] T028 [P] [US1] Implement address-based intake limits (new requests per sender per desk and per desk, counted on data-model.md `desk_participant.created_unix` and `desk_request.created_unix`, limits from T002) in `services/desk/limit.go` with unit tests in `services/desk/limit_test.go` (FR-012, D12)
- [X] T029 [US1] Extend `services/mailer/incoming/incoming.go`: recognise desk and request tokens before the per-user token, search `To`, `Cc`, `Delivered-To` and `X-Original-To`, and extend `isAutomaticReply` with the bulk, list and bounce checks of research D7 step 1; unit tests in `services/mailer/incoming/incoming_test.go`; per-user reply and unsubscribe tokens keep working unchanged (FR-001, FR-011)
- [X] T030 [US1] Implement the shared intake function in `services/desk/intake.go` per research D7 steps 2–8 and contracts/email.md "Inbound" (desk-token rows): silent stop when Service Desk or the desk is off, duplicate check on data-model.md `desk_message.message_id`, limits (T028), title and body, creation as the desk bot through `issue_service` with the request, reporter, CC participants (cap and ignored addresses per data-model.md `desk_participant` rules, source per data-model.md `desk_request.source`) and message rows in one transaction, and desk events `recipients_skipped` (count only) and `attachment_skipped` (data-model.md `CommentMetaData.DeskEvent`); `From` never selects an account (FR-002 to FR-005, FR-010, FR-027)
- [X] T031 [US1] Store mail attachments through `attachment_service.UploadAttachmentForIssue` under the instance limits, and inline `cid:` images that sniff as PNG, JPEG, GIF or WebP with the body pointing at the stored copies, in `services/desk/images.go` and `services/desk/intake.go` (FR-002, FR-006, US1.3)
- [X] T032 [US1] Dispatch desk-token mail from `services/mailer/incoming/incoming.go` to the intake function with a new handler in `services/mailer/incoming/incoming_handler.go`; nothing is sent back for dropped mail
- [X] T033 [US1] Implement unsubscribe: HMAC token from the reply secret and participant ID (research D9) in `services/desk/participant.go`, routes `GET`/`POST /-/desk/unsubscribe/{token}` (confirm page, one-click post) in `routers/web/desk/unsubscribe.go` registered in `routers/web/web.go`, template `templates/desk/unsubscribe.tmpl`; sets data-model.md `desk_participant.state` to unsubscribed (FR-018)
- [X] T034 [US1] Implement customer mail composition in `services/desk/mail.go` with the headers of contracts/email.md "Outbound to reporters and CC participants" (sender display name, request reply address, secret-free `Message-ID`, threading headers, `Auto-Submitted`, `List-Unsubscribe`), one message per active participant, and the acknowledgement mail with template `templates/mail/desk/ack.tmpl`: placeholders per data-model.md `ServiceDeskConfig.AcknowledgementText`, request number, invitation to reply, link to `/-/desk`, no sign-in link, no copy of the sender's message (FR-013, FR-045)
- [X] T035 [US1] Create the desk notifier in `services/desk/notifier.go`, registered with `services/notify` from the service initialisation in `routers/init.go`, sending the acknowledgement when a request is created
- [X] T036 [US1] Limit intake logging in `services/desk/intake.go` and the desk branch of `services/mailer/incoming/incoming.go` to desk, request number, sender address and attachment/image counts at trace level; never subject, body, reply tokens or sign-in tokens (FR-054)
- [X] T037 [US1] Add `TestDeskIntake` in `tests/integration/desk_intake_test.go`, delivering parsed messages to the incoming handler as `tests/integration/incoming_email_test.go` does: US1.1–US1.3, US1.5–US1.7, HTML-only body, CC cap, support and instance addresses ignored, rate limit, duplicate `Message-ID`, and acknowledgement content and headers

### Images without third-party requests (US1.4)

- [X] T038 [US1] Add a render option that turns every image or media element whose source is not a stored attachment into a link in `modules/markup/render.go` and the HTML post-processing under `modules/markup/`, with a test in `modules/markup/html_test.go`; request bodies and messages are always rendered with it (D8 "Rendering")
- [X] T039 [P] [US1] Add the policy option `WithPublicOnly()` in `modules/egress/policy/policy.go` with `TestPolicyPublicOnly` in `modules/egress/policy/policy_test.go`, and `NewServiceDeskPolicy()` in `modules/egress/policies.go`: instance egress mode and allow list apply, restricted and reserved classes are refused even when allowed, IP-literal hosts are refused behind `[proxy]` (FR-008, D8)
- [X] T040 [P] [US1] Create the remote image model in `models/desk/remote_image.go` per data-model.md `desk_remote_image.issue_id`, `desk_remote_image.comment_id`, `desk_remote_image.url`, `desk_remote_image.state`, `desk_remote_image.reason`, `desk_remote_image.attachment_uuid`
- [X] T041 [US1] Implement the unique queue `desk_remote_image` in `services/desk/images.go` per research D8: queued by intake only when data-model.md `ServiceDeskConfig.DownloadRemoteImages` is on and within the count limit, `http`/`https` only, 3 redirects, 10 s, size limit plus one byte, stored only when the content sniffs as PNG, JPEG, GIF or WebP with name and type from the sniffed type, link replaced on success, reason code only on failure, nothing from the response stored or logged; unit tests in `services/desk/images_test.go` for refused, failed, too large and not-an-image (FR-007 to FR-009, SC-008)

**Checkpoint**: Email creates requests and acknowledgements; requests are visible only through the API to agents until US2 adds the Desk tab

---

## Phase 4: User Story 2 - An agent works the queue (Priority: P1)

**Goal**: Agents see the queue in the **Desk** tab, open a request, post public replies (mailed to participants with the previous public message quoted) and internal notes (never mailed), and use quick actions.

**Independent Test**: With a fixture request, sign in as the agent of the Service-Desk-only team, post one internal note and one public reply, and check what the reporter is mailed and what a non-agent can reach (`TestDeskAgent`, `TestDeskVisibility`).

### Implementation for User Story 2

- [X] T042 [US2] Add the desk route scope in `services/context/repo.go` (agent required, Service Desk unit enabled, loaders return requests only, Issues write granted for the loaded request — D4) and the `/{owner}/{repo}/desk` route group in `routers/web/web.go`, mounting the existing issue handlers listed in contracts/web-routes.md "Issue actions" (title, labels, milestone, projects, assignees, close/reopen, lock, edit/delete comment, reactions, attachments, watch); title edits are agent-only (FR-024) and assignee candidates are agents
- [X] T043 [US2] Implement the queue `GET /{owner}/{repo}/desk` in `routers/web/repo/desk/queue.go` with `templates/repo/desk/queue.tmpl`: reporter, last activity, assignee, labels; `state`, `filter` (`unassigned`, `mine`, `waiting` on data-model.md `desk_request.waiting_on_customer`, `escalated`), `q`, `labels`, `page`; add the **Desk** tab for agents in `templates/repo/header.tmpl` (FR-019)
- [X] T044 [US2] Implement the request view `GET /{owner}/{repo}/desk/{index}` in `routers/web/repo/desk/view.go` with `templates/repo/desk/view.tmpl`: public messages with sender, internal notes, desk events, participants with how each was added, skipped attachments and images; missing for an index that is not a request
- [X] T045 [US2] Implement public reply and internal note in `services/desk/message.go`: public reply as `CommentTypeComment` with a `desk_message` row (data-model.md `desk_message.direction`, `desk_message.channel`), internal note as `CommentTypeDeskInternalNote` without one, maintaining data-model.md `desk_request.waiting_on_customer` and `desk_request.first_response_unix`
- [X] T046 [P] [US2] Implement the quick-action parser and executor in `services/desk/quickaction.go` per research D15: the five commands on their own line, each checked against the agent's own permissions, executed lines removed, command-only text creates no comment, failures returned without revealing anything about other repositories and recorded as `quick_action_failed` where no response channel exists; `/escalate` reports the generic escalation failure until T065 wires it; unit tests in `services/desk/quickaction_test.go` (FR-022)
- [X] T047 [US2] Implement `POST /{owner}/{repo}/desk/{index}/comments` in `routers/web/repo/desk/comment.go` with `templates/repo/desk/compose.tmpl` and the visibility toggle in `web_src/js/features/desk.ts` (registered in `web_src/js/index.ts`): `visibility` required with no default, submit label and frame show "Reply to customer" / "Add internal note", no "make public" action on a note, quick actions applied with failures in a flash message (FR-020, FR-022)
- [X] T048 [US2] Send public-reply mail and closed/reopened mail to active participants from `services/desk/notifier.go` and `services/desk/mail.go` with `templates/mail/desk/reply.tmpl` and `templates/mail/desk/status.tmpl`: the reply followed by the quoted previous public message per data-model.md "Derived values → Previous public message", attachments as links to `/-/desk/requests/{id}/attachments/{uuid}`, never text from an internal note or mirrored comment; mark internal notes in agent notification mail (subject prefix and body) in `services/mailer/mail_issue_common.go` (FR-043, FR-044, contracts/email.md)
- [X] T049 [US2] Add `TestDeskAgent` in `tests/integration/desk_agent_test.go`: US2.1–US2.5 and US2.7 — queue filters, public reply mailed to reporter and CC with the right quote when the latest entry is an internal note, no mail for an internal note, each quick action including a refused one, and a member of the Service-Desk-only team working the desk while code, pull requests and other repositories stay closed (FR-048)
- [X] T050 [US2] Extend `TestDeskVisibility` in `tests/integration/desk_visibility_test.go` with the `/desk` routes and with internal notes on the comment API, timeline, notifications and mentions of a non-agent (US2.4, US2.6)
- [X] T051 [P] [US2] Add the compose-toggle case to `tests/e2e/desk.test.ts`: switching visibility changes the submit label and frame, and posting an internal note shows it marked as internal

**Checkpoint**: Requests come in by email and get answered — the minimum useful product

---

## Phase 5: User Story 3 - The conversation continues by email (Priority: P1)

**Goal**: Replies to a request's reply address are appended as public customer messages; unknown senders on that address become CC participants; agents reply by email through their personal reply address.

**Independent Test**: Reply to a public-reply mail as the reporter, then from a second address to the same reply address, and verify both land on the request and the second address is a participant marked "thread" (`TestDeskIntake`).

### Implementation for User Story 3

- [X] T052 [US3] Implement customer messages in `services/desk/message.go` and `services/desk/intake.go` per contracts/email.md "Inbound" (request-token rows): authored by the desk bot with the participant recorded, quoted reply text stripped with `extractReply`, unknown sender added as CC with data-model.md `desk_participant.added_by` = thread and a `participant_added` desk event, unsubscribed sender becomes active, removed sender and unknown secret dropped silently, a message on a closed request reopens it as the desk bot and increments data-model.md `desk_request.customer_reopen_count`; quick-action lines stay text and no agent permission applies whoever `From` claims to be (FR-015, FR-017, FR-023, US3.4–US3.6)
- [X] T053 [US3] Dispatch request-token mail to T052 in `services/mailer/incoming/incoming_handler.go`, and thread desk-token mail by `In-Reply-To`/`References` — matched against the desk's outbound `Message-ID` pattern and data-model.md `desk_message.message_id` — only when the sender is an active participant of that request, otherwise open a new request (FR-016, D6)
- [X] T054 [US3] Handle agent replies in `ReplyHandler` (`services/mailer/incoming/incoming_handler.go`): for a request, drop the mail unless the token's user is an agent; store as internal note when the notification was about an internal note, else as public reply, using the comment reference carried in `services/mailer/incoming/payload/payload.go`; apply quick actions and record failures as a desk event (FR-022, US3.7, D15)
- [X] T055 [US3] Implement agent participant management in `services/desk/participant.go` and `routers/web/repo/desk/participant.go` (routes in `routers/web/web.go`, controls in `templates/repo/desk/view.tmpl`): add a CC participant (data-model.md `desk_participant.added_by` = agent, `desk_participant.added_by_user_id`), remove a CC participant (data-model.md `desk_participant.state` = removed, refused for the reporter), reset the reply address (new data-model.md `desk_request.reply_secret`), each with its desk event (FR-017, D6)
- [X] T056 [US3] Extend `TestDeskIntake` in `tests/integration/desk_intake_test.go` with US3.1–US3.7: reply from the reporter, reply from a new address, desk-address threading for participant and non-participant, made-up secret, `/close` from a customer and from a forged agent `From`, removed participant, reopen on reply, agent mail reply to a public notification and to an internal-note notification, old reply address dead after reset

**Checkpoint**: All P1 stories work together: intake, answering and threaded email conversation

---

## Phase 6: User Story 4 - Escalation to engineering (Priority: P2)

**Goal**: An agent without access to an engineering repository escalates a request to an available target; engineers' comments and state changes come back as internal notes.

**Independent Test**: With the Service-Desk-only agent, escalate a fixture request to a private target repository, comment on and close the new issue as an engineer, and check the request (`TestDeskEscalation`).

### Implementation for User Story 4

- [X] T057 [P] [US4] Create the escalation target model in `models/desk/escalation_target.go` per data-model.md `desk_escalation_target.repo_id`, `desk_escalation_target.target_repo_id`, `desk_escalation_target.added_by_id`
- [X] T058 [P] [US4] Create the escalation model in `models/desk/escalation.go` per data-model.md `desk_escalation.issue_id`, `desk_escalation.target_repo_id`, `desk_escalation.target_issue_id`, `desk_escalation.creator_id`, `desk_escalation.state`, with lookup by escalated issue
- [X] T059 [US4] Implement target management and `Escalate` in `services/desk/escalation.go` per research D14: adding requires the same owner and admin rights of the adding user on the target; escalation checks the target row, then creates the issue as the desk bot with title, the agent's summary, a back-link line and the request's labels (created in the target when missing), no attachments and no participant data; unknown, unavailable and unreadable targets return one identical error; an `escalated` desk event is added to the request (FR-027, FR-029 to FR-031, FR-034)
- [X] T060 [US4] Mirror from escalated issues in `services/desk/notifier.go` and `services/desk/escalation.go`: each new `CommentTypeComment` becomes an internal note authored by the desk bot with the engineer and source comment in the metadata, close and reopen add `escalation_closed` / `escalation_reopened` desk events, nothing is mailed to participants, no quick action is parsed, edits and deletions are not propagated (FR-023, FR-032, US4.7)
- [X] T061 [US4] End escalations (data-model.md `desk_escalation.state` = ended, `escalation_ended` desk event) when the target is removed, the escalated issue is deleted (`services/issue/issue.go`), or either repository is deleted (`services/repository/delete.go`) or transferred to another owner (`services/repository/transfer.go`, which also removes the target rows)
- [X] T062 [US4] Implement `POST /{owner}/{repo}/desk/{index}/escalate` in `routers/web/repo/desk/escalate.go` (route in `routers/web/web.go`) with the dialog `templates/repo/desk/escalate.tmpl` and its behavior in `web_src/js/features/desk.ts`: only available targets offered, editable title, summary, `confirm_wider_audience` required with a warning when the target is readable by more people than the desk
- [X] T063 [US4] Show escalations on the request view (`templates/repo/desk/view.tmpl`, `routers/web/repo/desk/view.go`) as "Escalated to R#N — open/closed" read from the escalated issue, or as ended; implement the queue's `escalated` filter in `routers/web/repo/desk/queue.go`
- [X] T064 [US4] Show the origin banner on the escalated issue, driven by the `desk_escalation` row, in `templates/repo/issue/view_content.tmpl` with its data loaded in `routers/web/repo/issue_view.go`; the back-link leads to the desk URL, which is missing for non-agents (FR-033, US4.5, US4.6)
- [X] T065 [US4] Wire `/escalate <owner>/<repo>` to `Escalate` in `services/desk/quickaction.go` with the same single failure message
- [X] T066 [US4] Add `TestDeskEscalation` in `tests/integration/desk_escalation_test.go`: US4.1–US4.7 by button and quick action, identical failure for a missing and a non-target repository, labels created, no attachment or address copied, mirrored comment and close/reopen events without customer mail, banner, back-link missing for the engineer, ending on target removal and on deleting the escalated issue

**Checkpoint**: Escalation works for an agent holding only the Service Desk unit

---

## Phase 7: User Story 5 - The customer portal (Priority: P2)

**Goal**: A participant signs in with a mailed single-use link and sees, across all desks, the customer view of the requests their address participates in, and can reply with attachments.

**Independent Test**: Request a sign-in link for an address that participates in requests of two desks, confirm it, and verify the list, the content shown and the content withheld (`TestDeskPortal`).

### Implementation for User Story 5

- [X] T067 [P] [US5] Create the sign-in link model in `models/desk/portal_link.go` per data-model.md `desk_portal_link.lower_email`, `desk_portal_link.token_hash`, `desk_portal_link.created_unix`, `desk_portal_link.expires_unix`, `desk_portal_link.used_unix`, with the conditional-update consume described under that table and deletion of expired rows
- [X] T068 [P] [US5] Add the fixed-window counter on the instance cache to `services/desk/limit.go` with the constants of research D12 for sign-in links per address (counted on data-model.md `desk_portal_link.created_unix`), sign-in link requests per client and portal replies per identity; unit tests in `services/desk/limit_test.go`
- [X] T069 [US5] Implement sign-in links and sessions in `services/desk/portal.go` per research D9: 32 random bytes with only the hash stored, validity and session lifetime from T002, a link mailed only to an address that is an active participant somewhere and within limits, session keys separate from account sign-in and checked on every portal request; sign-in mail with `templates/mail/desk/signin.tmpl` in `services/desk/mail.go` (link `…/-/desk/signin#<token>`, validity, no unsubscribe header); unit tests in `services/desk/portal_test.go` (FR-035, FR-037)
- [X] T070 [US5] Implement the customer view in `services/desk/portal.go`: for an identity (set of addresses), list requests where data-model.md `desk_participant.state` is active or unsubscribed across all desks, and load one request as body plus `CommentTypeComment` rows with their attachments only, rendered with the option of T038 and with attachment links rewritten to the portal route; anything else is indistinguishable from missing (FR-026, FR-036, FR-038)
- [X] T071 [US5] Implement the entry and sign-in routes of contracts/web-routes.md "Portal" in `routers/web/desk/portal.go` (group `/-/desk` in `routers/web/web.go`) with `templates/desk/entry.tmpl` and `templates/desk/signin.tmpl`: identical confirmation for every address, static sign-in page whose **Continue** button posts the token copied from the URL fragment by `web_src/js/features/desk.ts`, one generic error for invalid, used or expired tokens, sign-out
- [X] T072 [US5] Implement the list, request, reply, upload and attachment routes of contracts/web-routes.md "Portal" in `routers/web/desk/requests.go` with `templates/desk/list.tmpl` and `templates/desk/request.tmpl`: replies are public messages authored by the desk bot with the participant recorded (data-model.md `desk_message.channel` = portal), no quick actions, instance attachment limits, rate limited, an unsubscribed participant becomes active on reply; every route answers as missing when Service Desk is off (FR-039)
- [X] T073 [P] [US5] Register the daily cron task `cleanup_desk_portal_links` in `services/cron/tasks_basic.go` (FR-055)
- [X] T074 [US5] Add `TestDeskPortal` in `tests/integration/desk_portal_test.go`: US5.1–US5.6 — identical entry response and mail only for a participant, per-address limit, single use, expiry, stored hash cannot sign in, list across two desks, no internal note, mirrored comment, note attachment, assignee, label or escalation in the view, foreign request ID and attachment UUID missing, reply with upload
- [X] T075 [P] [US5] Add the sign-in confirm case to `tests/e2e/desk.test.ts`: opening the link consumes nothing until **Continue** is pressed, then the list is shown

**Checkpoint**: Customers follow and answer their requests without an account

---

## Phase 8: User Story 6 - The web form (Priority: P2)

**Goal**: A public form on the desk repository creates a request exactly as an email from that address would.

**Independent Test**: Enable the form for a fixture desk, submit it signed out, and compare the request and acknowledgement with an emailed one (`TestDeskForm`).

### Implementation for User Story 6

- [X] T076 [US6] Implement `GET`/`POST /{owner}/{repo}/desk/new` in `routers/web/repo/desk/form.go` (routes in `routers/web/web.go`, outside the agent requirement) with the form struct in `services/forms/repo_form.go` and `templates/repo/desk/form.tmpl`: name, email, subject, description, attachments, the instance's captcha through `context.VerifyCaptcha`; calls the intake function of T030 with data-model.md `desk_request.source` = web form and `desk_participant.added_by` = form; confirmation shows the request number; missing when data-model.md `ServiceDeskConfig.FormEnabled` is off, the desk is off or the repository has no desk (FR-042)
- [X] T077 [US6] Add the per-client form limit (research D12) to `services/desk/limit.go` using the counter of T068 and apply it with the per-address intake limit in `routers/web/repo/desk/form.go`, independent of captcha, answering with a generic "try again later"
- [X] T078 [US6] Add `TestDeskForm` in `tests/integration/desk_form_test.go`: US6.1–US6.3 — same request structure, reporter record and acknowledgement as email, missing when disabled or no desk, both rate limits

**Checkpoint**: Two intake channels produce identical requests

---

## Phase 9: User Story 7 - Setting up and administering a desk (Priority: P2)

**Goal**: Repository admins enable and configure the desk, manage agent teams and escalation targets, with audit records; the instance switch turns everything off.

**Independent Test**: As a repository admin enable a desk, change each setting and check its effect and audit record; as a non-admin confirm the settings are unreachable (`TestDeskSettings`).

### Implementation for User Story 7

- [X] T079 [P] [US7] Register the audit actions of contracts/config.md "Audit actions" in `models/audit/action.go` with their message templates
- [X] T080 [P] [US7] Implement the per-desk counters of data-model.md "Derived values" (created by source, median first response, escalated, reopened by customers) in `services/desk/stats.go` with a unit test in `services/desk/stats_test.go` (FR-053, D17)
- [X] T081 [US7] Implement `GET`/`POST /{owner}/{repo}/settings/desk` in `routers/web/repo/setting/desk.go` (routes in `routers/web/web.go`, link in `templates/repo/settings/navbar.tmpl`) with `templates/repo/settings/desk.tmpl`: enable/disable the unit (disabling keeps every `desk_*` row), acknowledgement text validated per data-model.md `ServiceDeskConfig.AcknowledgementText`, web form, remote images, support addresses validated per data-model.md `ServiceDeskConfig.SupportAddresses`; shows the desk address (empty when incoming mail is off), form address and counters; repository admins only; records `repository:desk:enable`, `repository:desk:disable` and `repository:desk:form:update` (FR-047, FR-052)
- [X] T082 [US7] Implement agent teams on the settings page in `routers/web/repo/setting/desk.go`: list teams attached to the repository with write on the Service Desk unit, attach and detach under the existing `CanDoerManageOrgRepoCollaboratorTeam` rules (organization repositories only), recording `repository:desk:team:add` / `repository:desk:team:remove`; record the same actions when a team's Service Desk right changes for a desk repository in `services/org/team.go` (D4, FR-052)
- [X] T083 [US7] Implement escalation targets on the settings page in `routers/web/repo/setting/desk.go` using T059: add (one generic error for anything but a same-owner repository the admin administers) and remove (ends its escalations, T061), recording `repository:desk:target:add` / `repository:desk:target:remove` (FR-029, FR-052)
- [X] T084 [US7] Add `TestDeskSettings` in `tests/integration/desk_settings_test.go`: US7.1–US7.5 — tab and address after enabling, agent team grants the desk and nothing else, target rules, one audit event per change, settings unreachable for non-admins, and with `[service_desk] ENABLED = false` the tab, settings, form, portal and queue are missing, desk mail is dropped and requests stay hidden from non-agents

**Checkpoint**: A desk can be set up end to end through the UI

---

## Phase 10: User Story 8 - Customers with an account (Priority: P3)

**Goal**: Accounts with a verified address see their requests under **My requests** without a sign-in link, and agents see one history per person.

**Independent Test**: Create requests from an address verified on an account, sign in and open **My requests**; repeat with an account that only claims the address (`TestDeskPortal`).

### Implementation for User Story 8

- [X] T085 [US8] Set data-model.md `email_address.is_verified` at the four points of research D13 — activation-code confirmation and administrator-set addresses in `services/user/email.go` and `routers/web/admin/users.go`, addresses from an authentication source in `services/auth/` and `services/externalaccount/`, and a signed-in user completing a portal sign-in link for one of their own addresses in `routers/web/desk/portal.go`; never at self-registration without confirmation (FR-041)
- [X] T086 [US8] Offer **Verify** for unverified addresses using the existing activation mail in `routers/web/user/setting/account.go` and `templates/user/settings/account.tmpl`
- [X] T087 [US8] Compute the account link of a participant at read time by joining data-model.md `desk_participant.lower_email` to verified addresses in `models/desk/participant.go` (nothing stored), and expose it on the agent's request view with that person's other requests in desks where the viewer is an agent, in `routers/web/repo/desk/view.go` and `templates/repo/desk/view.tmpl` (FR-005, US8.4)
- [X] T088 [US8] Serve **My requests** from the portal routes in `routers/web/desk/requests.go` for a signed-in account with identity = its verified addresses: same customer view (T070), replies authored by the account (data-model.md `desk_message.user_id`, `desk_message.channel` = account) without quick actions and without any agent or repository right; show the offer to verify when the account has unverified addresses; link **My requests** from `templates/user/dashboard/navbar.tmpl` (FR-040, US8.3)
- [X] T089 [US8] Extend `TestDeskPortal` in `tests/integration/desk_portal_test.go` with US8.1–US8.4: verified account sees its requests and replies as itself, claimed-only address sees nothing, customer view only for a registered reporter, agent history limited to desks where the agent is an agent

**Checkpoint**: All user stories are functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: API, webhooks, deletion, documentation and final validation (plan.md "Delivery order" step 5)

- [X] T090 [P] Add the API structs of contracts/api.md in `modules/structs/desk.go`, `is_desk_request` on `Issue` in `modules/structs/issue.go`, `has_service_desk` on `Repository` and `EditRepoOption` in `modules/structs/repo.go`, and conversions in `services/convert/desk.go` (the reply secret is never returned)
- [X] T091 Implement the agent and admin endpoints of contracts/api.md in `routers/api/v1/repo/desk.go`, registered in `routers/api/v1/api.go` with the token scopes stated there: same permission rules as the web UI, `internal` required on message creation, quick actions applied with results in the response, one `404` for every refused escalation target, `EditDeskOption` validated per data-model.md `ServiceDeskConfig.AcknowledgementText` and `ServiceDeskConfig.SupportAddresses` and audited like T081–T083; handle `has_service_desk` in `routers/api/v1/repo/repo.go`; run `make generate-swagger` (FR-050)
- [X] T092 Add `TestAPIDesk` in `tests/integration/api_desk_test.go`: each endpoint as agent, admin, repository reader and anonymous, pagination headers, and `404` when Service Desk is off
- [X] T093 Add the `desk_request` event in `modules/webhook/type.go` and its payload in `modules/structs/hook.go`, fire it (created, replied, escalated) from `services/desk/notifier.go` through `services/webhook/notifier.go`, add `comment.internal` and `issue.is_desk_request` to existing payloads, and add a `DeskRequest` method to every payload convertor in `services/webhook/` (`payloader.go`, `slack.go`, `discord.go`, `msteams.go`, `matrix.go`, `telegram.go`, `feishu.go`, `dingtalk.go`, `wechatwork.go`, `packagist.go`, `general.go`) per contracts/webhook.md (FR-051)
- [X] T094 Add the `desk_data` option and the `desk_request` event to hook create/edit in `routers/web/repo/setting/webhook.go`, `services/forms/repo_form.go`, `templates/repo/settings/webhook/settings.tmpl` and the API hook options in `modules/structs/hook.go` and `routers/api/v1/utils/hook.go`
- [X] T095 Add `TestDeskWebhook` in `tests/integration/desk_webhook_test.go`: a "send everything" hook without `desk_data` receives nothing about a request, an opted-in hook receives `desk_request`, `issues` and `issue_comment` with internal notes marked
- [X] T096 Delete desk rows with their request in `services/issue/issue.go` (`DeleteIssue`, same transaction) and with their repository in `services/repository/delete.go`, per data-model.md "Deletion", with a case in `services/issue/issue_test.go` (FR-055)
- [X] T097 [P] Write the administrator guide "Setting up Service Desk" in `docs/service-desk.md`: enabling the feature, enabling a desk, forwarding a `support@` address to the desk address, support addresses, agent teams, webhooks opt-in; concise and user-facing (FR-056)
- [X] T098 Re-walk the research D2 inventory (`GetIssueByIndex`, `GetIssueByID`, `GetCommentByID` call sites) against the final code and add any surface not yet covered to `tests/integration/desk_visibility_test.go` (SC-003, SC-004)
- [X] T099 Run the automated checks and manual scenarios of `specs/001-service-desk/quickstart.md`, including `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make generate-swagger`, `make swagger-check` and `make test-migration`, and fix what they report

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phases 3–10)**: All depend on the foundation; see below for the links between stories
- **Polish (Phase 11)**: T090–T095 need US2 (messages) and, for escalation endpoints and events, US4; T096 needs the models of US1, US4 and US5; T098–T099 come last

### User Story Dependencies

```text
Foundation ─┬─▶ US1 ─┬─▶ US3
            │        ├─▶ US6 (uses intake T030 and the counter from US5 T068)
            │        └─▶ US5 ──▶ US8
            ├─▶ US2 ─┬─▶ US3 (agent replies, participant controls on the view)
            │        └─▶ US4
            └─▶ US7 (target management T083 needs US4 T059; the rest needs only the foundation)
```

- **US1 (P1)**: Foundation only
- **US2 (P1)**: Foundation only (works on fixture requests); independent of US1
- **US3 (P1)**: US1 (intake, addresses, mail) and US2 (message service, quick actions, request view)
- **US4 (P2)**: US2 (request view, internal notes, quick actions)
- **US5 (P2)**: US1 (customer mail, participants); T038 for rendering
- **US6 (P2)**: US1 (intake function); T068 from US5 for the per-client limit
- **US7 (P2)**: Foundation; T083 needs T059 (US4), counters are complete once US1, US2 and US4 fill their fields. May be done before US4–US6
- **US8 (P3)**: US5 (customer view and portal routes), US2 (request view)

### Within Each User Story

- Models before services, services before routes and templates
- A story's integration test is its last backend task and must pass before the checkpoint
- Tasks in one story that touch `routers/web/web.go`, `services/desk/notifier.go`, `services/desk/mail.go`, `services/desk/limit.go` or `web_src/js/features/desk.ts` are sequential

### Parallel Opportunities

- Setup: T003 alongside T002
- Foundation: T006–T011 together after T004–T005; T015, T020, T023 and T024 alongside the loader tasks T017–T019 once T014 and T016 are done
- US1: T026, T027, T028 together; T039 and T040 together
- US2: T046 alongside T043–T045; T051 once T047 is done
- US4: T057 and T058 together
- US5: T067, T068 and T073 together; T075 once T071 is done
- US7: T079 and T080 together
- After the foundation, US1 and US2 can be built in parallel by two developers; after US2, US4 and US7 can run alongside US3

---

## Parallel Example: User Story 1

```bash
# Independent building blocks of intake:
Task: "Implement desk and request reply tokens in services/desk/address.go"   # T026
Task: "Implement the HTML-to-Markdown converter in services/desk/html.go"      # T027
Task: "Implement address-based intake limits in services/desk/limit.go"        # T028

# Remote images, once intake works:
Task: "Add WithPublicOnly() in modules/egress/policy/policy.go"                # T039
Task: "Create the remote image model in models/desk/remote_image.go"           # T040
```

## Parallel Example: User Story 2

```bash
Task: "Implement the queue in routers/web/repo/desk/queue.go"                  # T043
Task: "Implement the quick-action parser in services/desk/quickaction.go"      # T046
```

## Parallel Example: User Story 4

```bash
Task: "Create the escalation target model in models/desk/escalation_target.go" # T057
Task: "Create the escalation model in models/desk/escalation.go"               # T058
```

## Parallel Example: User Story 5

```bash
Task: "Create the sign-in link model in models/desk/portal_link.go"            # T067
Task: "Add the fixed-window counter to services/desk/limit.go"                 # T068
Task: "Register cleanup_desk_portal_links in services/cron/tasks_basic.go"     # T073
```

---

## Implementation Strategy

### MVP First

US1 alone creates requests nobody can read in the web UI, so the smallest product worth showing is **US1 + US2** (spec.md US2: "together with intake this is the minimum useful product").

1. Phase 1: Setup
2. Phase 2: Foundational — stop and run `TestDeskVisibility`; nothing may ship before it passes
3. Phase 3: US1 — validate with `TestDeskIntake`
4. Phase 4: US2 — validate with `TestDeskAgent` and the extended `TestDeskVisibility`
5. **STOP and VALIDATE**: quickstart.md manual scenarios 2–4 (desk enabled by fixture or by inserting the unit)

### Incremental Delivery

1. Foundation → requests are hidden by default
2. US1 + US2 → requests arrive and are answered (MVP)
3. US3 → the conversation continues by email (completes P1)
4. US7 → desks are set up through the UI (may come before step 3 if a demo needs it)
5. US4 → escalation; US5 → portal; US6 → web form
6. US8 → My requests
7. Polish → API, webhooks, deletion, guide, full quickstart

### Parallel Team Strategy

1. Everyone on Setup and the foundation; the visibility tasks T017–T024 split well by file
2. Then: Developer A on US1 → US3, Developer B on US2 → US4, Developer C on US7 → US5 (after US1) → US6
3. US8 and Polish once their prerequisites have landed

---

## Notes

- The spec's 15 departures from the PRD and the 10 planning decisions in research.md "Decisions needing sign-off" are still unconfirmed by the PM and engineering lead; the tasks follow spec.md and plan.md as written.
- Security-relevant rules that tasks must not relax: the sender address never selects an account (T030, T052); quick actions run at exactly three entry points (T046, T047, T054, T091); reply secrets and sign-in tokens are never logged or returned (T036, T069, T090); remote downloads keep nothing but a validated image (T041); escalation failures are indistinguishable (T059, T065, T091); existing hooks receive nothing until opted in (T022).
- The configuration cheat sheet belongs to the separate documentation repository and is not part of these tasks (plan.md "Open items").
- [P] tasks touch different files and have no dependency on an incomplete task.
- Commit after each task or logical group, with Conventional Commits and the trailers required by `AGENTS.md`.

### Decisions made during implementation

Nobody was available to answer questions, so these were decided as follows.

- **T013 (fixtures)**: no rows were added to `models/fixtures/*.yml`. Those files state that tests must prepare their own data, and new issue rows there change counts asserted by many existing tests. The desk, its agent team, reader team and requests are created by the helper `prepareDesk` in `tests/integration/desk_test.go`; the public desk for the visibility test is enabled on `user2/repo1` inside the test.
- **Uploads of customers (T072, T076)**: the portal reply and the web form take files as ordinary multipart fields of the same post. The separate `POST /-/desk/requests/{id}/attachments` route of contracts/web-routes.md was not added: without an account there is nobody an uploaded but unsent file could belong to.
- **Wider audience (T059, T062)**: a target is "readable by more people than the desk" when it is not private. The dialog then requires `confirm_wider_audience`; the quick action `/escalate` reports such a target as unavailable, because it has no way to confirm.
- **Generic issue API (T091)**: `POST …/issues/{index}/comments` on a request answers `422` and points to the desk messages endpoint, so visibility is always chosen explicitly. The generic `/issues/{index}` API routes serve a request to agents who can also read the Issues unit; an agent with nothing but the Service Desk unit uses the `/desk` endpoints, as in the web UI.
- **Admin API (T091)**: `GET`/`PATCH …/desk` answer `403` to signed-in non-admins, like the other repository admin endpoints.
- **Unsubscribe token (T033)**: `<issue id>-<participant id>-<HMAC>` keyed by the request's reply secret, so nothing is stored and resetting the reply address also invalidates old unsubscribe links.
- **Disabling a desk (T081)**: every `desk_*` row and request is kept; the settings stored with the unit (acknowledgement text, support addresses, web form, remote images) return to their defaults when the desk is enabled again.
- **Escalation dialog (T062)**: lives in `templates/repo/desk/escalate.tmpl`, included by the request view.
- **End-to-end tests (T051, T075)**: `tools/test-e2e.sh` enables Service Desk and a mailer that writes mails to files, so the portal test can follow the sign-in link.
- **Exported names**: `desk_service.Address` and `desk_service.Token` instead of `DeskAddress`/`DeskToken`, as required by the linter.
- **Migration test fixture (T099)**: the new `issue.is_desk_request` column lowers the issue insert batch size from 47 to 45, so the recorded `Test_MigrateFromGiteaToGitea` issue-list fixture was renamed to the new `limit`.

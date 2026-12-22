---

description: "Task list for Service Desk implementation"
---

# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec makes every story independently testable and SC-003/SC-006 require automated leak and forgery tests; research R20 and quickstart.md define them. Per AGENTS.md, write the fewest, fastest tests: unit tests where logic is isolated, one integration file per story, one visibility walk, two e2e tests, one migration test.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US7, numbered as in spec.md)
- Include exact file paths in descriptions

## Path Conventions

Gitea monolith at repository root: `models/`, `modelmigration/`, `modules/`, `services/`, `routers/`, `templates/`, `web_src/`, `options/locale/`, `tests/`. Paths follow plan.md "Project Structure".

## Decisions made while generating tasks

Nobody was available for questions, so these were decided here:

- **Phase order for equal priority**: Stories 7, 1 and 2 are all P1. They are ordered US7 → US1 → US2 because every story needs an enabled desk (plan.md "Implementation Phases").
- **Desk setup tests**: plan.md lists no integration file for Story 7, so its tests go in a new `tests/integration/service_desk_settings_test.go`.
- **My requests tests**: they share the public request view with the portal, so they go in `tests/integration/service_desk_portal_test.go` as `TestServiceDeskMyRequests`.
- **Agent history (Story 5)**: "agents see all of that person's requests together" is delivered as a `reporter` filter on the Desk queue, linked from the reporter in the request sidebar.
- **Participant exclusion rules** live in a new `services/servicedesk/participant.go`, because intake, the agent UI, the API and the portal all add participants.
- **Fixtures**: desk tables get fixture files, mostly empty, so tables are reset between tests. Desk requests used by tests are created through the services rather than by adding `issue` fixtures, so existing fixture-based counts don't shift.
- **Metrics (FR-044)** go in the Polish phase, as plan.md lists them there. The counter fields they read are maintained from US1 onward.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and dependencies that everything else builds on

- [X] T001 Add `github.com/JohannesKaufmann/html-to-markdown/v2` to `go.mod` and run `make tidy` (research R11; justify it in the PR per docs/guidelines-backend.md)
- [X] T002 [P] Create the `[service_desk]` setting struct with `ENABLED`, `PORTAL_LINK_VALIDITY`, `MAX_REMOTE_IMAGES` and `MAX_REMOTE_IMAGE_SIZE` (defaults per research R17; write the size as `5 * 1024 * 1024`) in `modules/setting/service_desk.go`, and load it from `LoadSettings()` in `modules/setting/setting.go`
- [X] T003 [P] Document the `[service_desk]` section in `custom/conf/app.example.ini`, exactly as in contracts/config-and-webhook.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Unit, bot, schema, agent permission and the visibility choke points (research R5). Desk requests must be invisible to non-agents before any story can create them.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Unit, bot identity and schema

- [X] T004 Add `TypeServiceDesk` (11) to `models/unit/unit.go` with name key `repo.service_desk`, URI `/desk` and `MaxAccessMode` Write, include it in `AllRepoUnitTypes` but not in the default, fork, mirror or template unit lists; add `repo.service_desk` and `repo.service_desk.desc` (explains Write makes members desk agents with no code access) to `options/locale/locale_en-US.json`. Do not add it to `routers/web/repo/setting/public_access.go`.
- [X] T005 [P] Add the system user `ServiceDeskUserID = -6` (`gitea-service-desk`, full name "Service Desk", `UserTypeBot`) next to `ActionsUserID` in `models/user/user_system.go`, and resolve it wherever system users are looked up by ID (research R6)
- [X] T006 Add `IsDeskRequest` to `Issue` in `models/issues/issue.go` and `IsInternal` to `Comment` in `models/issues/comment.go`, per `data-model.md` `issue.is_desk_request` and `comment.is_internal` (both with the declared index); make comment creation reject `IsInternal` on issues that are not desk requests; add `FindCommentsOptions.ExcludeInternal` in `models/issues/comment.go`
- [X] T007 [P] Create the Desk and Escalation target models with getters (`GetDeskByRepoID`, `GetDeskByAddressToken`, list/insert/delete targets) in `models/servicedesk/desk.go`, per `data-model.md` `service_desk.repo_id`, `service_desk.is_enabled`, `service_desk.address_token`, `service_desk.ack_text`, `service_desk.web_form_enabled`, `service_desk.download_images`, `service_desk.support_aliases`, `service_desk_escalation_target.desk_id` and `service_desk_escalation_target.target_repo_id`; declare all indexes on the structs and register with `db.RegisterModel`
- [X] T008 [P] Create the Request model with `GetRequestByIssueID`, `GetRequestByReplyKey` and `RegenerateReplyKey` (26 lower-case base32 chars from `crypto/rand`) in `models/servicedesk/request.go`, per `data-model.md` `desk_request.issue_id`, `desk_request.repo_id`, `desk_request.reporter_lower_email`, `desk_request.linked_user_id`, `desk_request.source`, `desk_request.address_confirmed`, `desk_request.reply_key`, `desk_request.skipped_cc_count`, `desk_request.waiting_on_customer`, `desk_request.last_activity_unix`, `desk_request.first_response_unix` and `desk_request.customer_reopen_count`
- [X] T009 [P] Create the Participant model with list/insert/delete by issue and list by lower email in `models/servicedesk/participant.go`, per `data-model.md` `desk_participant.issue_id`, `desk_participant.lower_email`, `desk_participant.display_name`, `desk_participant.role`, `desk_participant.added_via` and `desk_participant.linked_user_id`; refuse deleting the reporter
- [X] T010 [P] Create the Desk message model with lookup by issue and by `(issue_id, message_id)` in `models/servicedesk/message.go`, per `data-model.md` `desk_message.issue_id`, `desk_message.comment_id`, `desk_message.source`, `desk_message.from_lower_email`, `desk_message.from_name`, `desk_message.linked_user_id`, `desk_message.message_id` and `desk_message.dropped_attachments`
- [X] T011 [P] Create the Escalation model with list by request and by target issue in `models/servicedesk/escalation.go`, per `data-model.md` `desk_escalation.issue_id`, `desk_escalation.target_repo_id`, `desk_escalation.target_issue_id`, `desk_escalation.target_ref`, `desk_escalation.last_title`, `desk_escalation.last_is_closed`, `desk_escalation.target_unavailable` and `desk_escalation.doer_id`
- [X] T012 [P] Create the Portal sign-in link model in `models/servicedesk/portal_token.go`, per `data-model.md` `desk_portal_token.lower_email`, `desk_portal_token.token_hash`, `desk_portal_token.expires_unix` and `desk_portal_token.used_unix`; redemption uses a conditional `UPDATE … WHERE id = ? AND used_unix = 0` (research R13), plus `DeleteExpiredOrUsedPortalTokens`
- [X] T013 Write migration `AddServiceDeskTables` creating all seven tables and the two columns from data-model.md in `modelmigration/v29/v370.go`, register `newMigration(370, "Add service desk tables", v29.AddServiceDeskTables)` in `modelmigration/migrations.go`, and add `modelmigration/v29/v370_test.go`
- [X] T014 [P] Add fixture files `service_desk.yml`, `service_desk_escalation_target.yml`, `desk_request.yml`, `desk_participant.yml`, `desk_message.yml`, `desk_escalation.yml` and `desk_portal_token.yml` (empty `[]` unless a unit test needs rows) in `models/fixtures/`, plus `models/servicedesk/main_test.go`
- [X] T015 Add data cleanup on deletion per data-model.md "Cleanup on deletion": model helpers in `models/servicedesk/desk.go`, called from `services/repository/delete.go` (repository), `services/issue/issue.go` (issue deletion, including marking escalations whose target issue is deleted as `desk_escalation.target_unavailable`) and `services/user/delete.go` (zero `desk_request.linked_user_id`, `desk_participant.linked_user_id` and `desk_message.linked_user_id`)

### Agent permission

- [X] T016 Add `Permission.IsDeskAgent()` (`CanWrite(TypeServiceDesk) || CanWrite(TypeIssues)`) and the desk bot's contextual permission (issue write in repos with an enabled desk; issue and label write in a configured escalation target only during an escalation call) in `models/perm/access/repo_permission.go`, with a unit test in `models/perm/access/repo_permission_test.go` showing Read on the unit (public org repo) never makes an agent (research R2, R6)
- [X] T017 Implement `AgentRepoIDs(ctx, doer)` memoized in the request context cache, and `IsAgent(ctx, doer, repo)`, in `services/servicedesk/agent.go` (research R4)

### Visibility choke points (research R5; always applied, even when the instance toggle is off)

- [X] T018 Add `IssuesOptions.DeskAgentRepoIDs` and the condition `is_desk_request = false OR repo_id IN (…)` in `models/issues/issue_search.go`; set it from `AgentRepoIDs` in every caller: `routers/web/repo/issue_list.go`, `routers/web/user/home.go`, `routers/api/v1/repo/issue.go`, `services/projects/issue.go` and `routers/common/issue_filter.go`
- [X] T019 [P] Add `IndexerData.IsDeskRequest` and `SearchOptions.DeskAgentRepoIDs`, exclude internal comments from indexed comment text, and bump the Elasticsearch and Meilisearch index versions in `modules/indexer/issues/internal/model.go`, `modules/indexer/issues/util.go`, `modules/indexer/issues/dboptions.go`, `modules/indexer/issues/bleve/`, `modules/indexer/issues/elasticsearch/` and `modules/indexer/issues/meilisearch/`
- [X] T020 Add `CanViewIssue(ctx, doer, perm, issue)` in `services/issue/issue.go` and return 404 for desk requests to non-agents in `routers/web/repo/issue.go` (`GetActionIssue`, `getActionIssues`), `routers/web/repo/issue_view.go` and the single-issue getters under `routers/api/v1/repo/issue*.go` (including reactions and timeline)
- [X] T021 In `FilterReadableComments` in `services/issue/comments.go`, drop internal comments for non-agents and drop cross-reference comments whose source is a desk request the doer can't see; use `ExcludeInternal` and the desk issue filter in the repo-wide comment list in `routers/api/v1/repo/issue_comment.go`
- [X] T022 [P] Make `GetAttachmentLinkedTypeAndRepoID` consider `CommentID` in `services/repository/repository.go`, and deny attachments of desk requests and internal comments to non-agents in `routers/web/repo/attachment.go` and the issue/comment attachment endpoints under `routers/api/v1/repo/`
- [X] T023 [P] In `notifyWatchers` in `services/feed/feed.go`, insert action rows for desk requests only for agents, never for the org or public actor profile
- [X] T024 [P] Filter UI notification receivers to agents for desk requests and internal comments in `models/activities/notification_list.go` and `services/uinotification/notify.go`
- [X] T025 [P] In `services/mailer/mail_issue.go`, skip non-agent recipients for desk requests and never mail internal comments to non-agents, including a registered reporter who authored the issue
- [X] T026 [P] Allow only agents to be mentioned on desk requests in `ResolveIssueMentionsByVisibility` in `models/issues/issue_update.go`
- [X] T027 [P] Treat desk requests as unreadable for non-agents in `services/markup/renderhelper_issueicontitle.go` and its `GetIssueInfo` path
- [X] T028 [P] Add `Comment.IsInternal` (`is_internal`) in `modules/structs/issue_comment.go` and fill it in `services/convert/issue_comment.go`
- [X] T029 Create `TestServiceDeskVisibility` in `tests/integration/service_desk_visibility_test.go`: create a desk request with an internal note and attachment through the models, then assert that an anonymous visitor, a repo reader and a non-agent watcher see no title, note text, reporter address or attachment on each R5 surface (issue page, issues list, API issue/comment/timeline/attachment endpoints, search, feeds, notifications, mail, markdown refs). Later stories extend it.

**Checkpoint**: Desk rows can exist without leaking. User story work can begin.

---

## Phase 3: User Story 7 - Desk admin sets up a desk (Priority: P1)

**Goal**: A repository admin enables a desk, picks agent teams, edits the acknowledgement, manages escalation targets, the web form and image downloading, through the web UI and the API.

**Independent Test**: As a repository admin, enable a desk and see its address; a team with Write on only the Service Desk unit can work requests but gets 404 on code, PRs and non-desk issues; a colliding address is refused; changes are audited.

### Tests for User Story 7

- [X] T030 [P] [US7] Unit tests for address token derivation, collision refusal, support alias validation and the target permission check in `services/servicedesk/desk_test.go`
- [X] T031 [P] [US7] `TestServiceDeskSettings` (web enable + audit events, Service-Desk-only team can open the Desk route but gets 404 on `/src`, PRs and non-desk issues, API `GET/PATCH /service_desk` incl. 409, escalation target PUT 403/204, instance toggle off → 404) in `tests/integration/service_desk_settings_test.go`

### Implementation for User Story 7

- [X] T032 [P] [US7] Add the six `repository:service_desk:*` audit actions and messages from contracts/config-and-webhook.md in `models/audit/action.go`
- [X] T033 [US7] Implement `EnableDesk`, `DisableDesk`, `UpdateDesk` (ack text, web form, image downloading, support aliases), `SetAgentTeams` (writes `team_unit` rows with `TypeServiceDesk`/Write), `AddEscalationTarget` (admin's own issue write + issues unit enabled in the target, research R15) and `RemoveEscalationTarget`, each recording its audit event, plus `DeskAddress(desk)` built from `REPLY_TO_ADDRESS`, in `services/servicedesk/desk.go`; per `data-model.md` `service_desk.address_token` the token is set on first enable only, and `service_desk.support_aliases` entries must parse as addresses
- [X] T034 [P] [US7] Add a `RequireServiceDeskEnabled` 404 guard for `[service_desk] ENABLED = false`, used by all desk web and API routes, in `services/servicedesk/desk.go` callers via `routers/web/web.go` and `routers/api/v1/api.go`
- [X] T035 [P] [US7] Create the settings form `ServiceDeskSettingsForm` in `services/forms/service_desk_form.go`
- [X] T036 [US7] Implement the settings page handlers in `routers/web/repo/setting/service_desk.go` and register `GET/POST /{owner}/{repo}/settings/service_desk` in `routers/web/web.go`
- [X] T037 [US7] Create `templates/repo/settings/service_desk.tmpl` (enable toggle, read-only desk address with a hint when incoming mail is off, agent teams for org repos, ack text, web form toggle with URL, image downloading, support aliases, escalation targets add/remove) and add the navbar entry in `templates/repo/settings/navbar.tmpl`; add `repo.service_desk.*` settings strings to `options/locale/locale_en-US.json`
- [X] T038 [P] [US7] Add `ServiceDesk` and `EditServiceDeskOption` in `modules/structs/service_desk.go` and `ToServiceDesk` in `services/convert/service_desk.go` (contracts/rest-api.md)
- [X] T039 [US7] Implement `GET/PATCH /repos/{owner}/{repo}/service_desk` and `GET/PUT/DELETE …/service_desk/escalation_targets[/{target_owner}/{target_repo}]` (with `X-Total-Count`) in `routers/api/v1/repo/service_desk.go`, register routes with `reqRepoAdmin()` in `routers/api/v1/api.go`, register structs in `routers/api/v1/swagger/repo.go` and `routers/api/v1/swagger/options.go`, and run `make generate-swagger`

**Checkpoint**: A desk can be enabled and configured; agents are defined by the unit.

---

## Phase 4: User Story 1 - Customer opens a request by email and gets an answer (Priority: P1) 🎯 MVP

**Goal**: Email to the desk address creates a request with an acknowledgement; an agent's public reply reaches the customer; the customer's reply threads into the same request.

**Independent Test**: Email the desk address from an address with no account (Cc two colleagues), reply publicly as an agent, reply from the customer mailbox; one request holds all three messages, the reporter and CCs got the ack and the reply, and an out-of-office reply is dropped.

### Tests for User Story 1

- [X] T040 [P] [US1] Unit tests for token dispatch (`desk-`, `req-`, per-user), auto-reply detection, participant normalization (case, display names, excluded addresses, 10-cap) and the threading guard in `services/servicedesk/intake_test.go`
- [X] T041 [P] [US1] Unit tests for HTML-to-Markdown with `cid:` rewriting in `services/servicedesk/htmlmd_test.go`
- [X] T042 [P] [US1] Unit tests for the image downloader against `httptest` servers (redirect to loopback, non-image, SVG, oversize, short-timeout, count limit) in `services/servicedesk/images_test.go`
- [X] T043 [P] [US1] `TestServiceDeskIntake` covering Story 1 scenarios 1–6, forged `In-Reply-To` from a non-participant (new request), duplicate Message-ID, Cc-only/`Delivered-To` desk address, disabled desk drop, and outbound headers (`Reply-To`, `References`, `Auto-Submitted` on ack only), driving the incoming handler directly in `tests/integration/service_desk_intake_test.go`

### Implementation for User Story 1

- [X] T044 [P] [US1] Implement participant rules in `services/servicedesk/participant.go`: lower-case matching, never insert desk addresses of any desk, `[mailer] FROM`, the desk's support aliases or any desk/request token address, cap 10 CCs per inbound message and return the skipped count (per `data-model.md` `desk_participant.lower_email`, `desk_participant.role`, `desk_participant.added_via` and `desk_request.skipped_cc_count`)
- [X] T045 [P] [US1] Implement HTML-only mail to Markdown and `cid:` inline image storage/rewriting in `services/servicedesk/htmlmd.go` (research R11)
- [X] T046 [P] [US1] Implement the `service_desk_images` unique queue and egress-policy downloader (`egress.NewSecurityPolicy("service-desk-images")`, 10s timeout, `LimitReader`, `typesniffer` image-only excluding SVG, placeholder `> Image not downloaded: <url> (<reason>)`), and rewrite remote images to plain links when `service_desk.download_images` (`data-model.md`) is off, in `services/servicedesk/images.go` (research R12)
- [X] T047 [US1] Implement `HandleIncoming` in `services/servicedesk/intake.go`: drop auto-replies, unknown/disabled desks and unknown keys; dedupe by `data-model.md` `desk_message.message_id`; thread from the desk address only for existing participants (research R9); create the request as the desk bot with "(no subject)" fallback, the header block (FR-015) and `issue.is_desk_request` set; add comments from reply addresses (add non-participant senders with `added_via = reply`, reopen closed requests and increment `desk_request.customer_reopen_count`); store attachments within instance limits and record rejects in `desk_message.dropped_attachments`; update `desk_request.last_activity_unix` and `desk_request.waiting_on_customer` in the same transaction; queue images; never run quick actions (FR-033)
- [X] T048 [US1] Log one debug line per message (desk, request number, attachment and image counts, outcome per contracts/config-and-webhook.md) and errors without sender addresses in `services/servicedesk/intake.go` (FR-045)
- [X] T049 [US1] Extend `searchTokenInHeaders` to scan `Cc` for desk tokens only, dispatch `desk-`/`req-` tokens to `servicedesk.HandleIncoming`, and mark unknown desk mail handled, in `services/mailer/incoming/incoming.go`
- [X] T050 [P] [US1] Create customer mail templates `templates/mail/servicedesk/ack.tmpl`, `templates/mail/servicedesk/reply.tmpl` and `templates/mail/servicedesk/status.tmpl`, with their strings in `options/locale/locale_en-US.json`
- [X] T051 [US1] Implement customer mail (ack, public reply quoting only the previous public message, close/reopen status) with the headers from contracts/email.md, sent via `mailer.SendAsync`, in `services/servicedesk/mail.go`; reply addresses use `data-model.md` `desk_request.reply_key` with the `req-` prefix
- [X] T052 [US1] Create the `servicedesk` notifier (embedding `notify.NullNotifier`) that sends the public-reply mail for agents' non-internal comments and status mail on close/reopen, and sets `desk_request.waiting_on_customer` and `desk_request.first_response_unix` (`data-model.md`) on agent public replies, in `services/servicedesk/notifier.go`; register it and the image queue in `servicedesk.Init` called from `routers/init.go`
- [X] T053 [US1] Show the header block, a "received by email from name <address>" label on desk-bot-authored entries, and the dropped-attachments and skipped-CC notices on desk requests in `templates/repo/issue/view_content/comments.tmpl` and `templates/repo/issue/view_content/conversation.tmpl` (or the matching files under `templates/repo/issue/view_content/`), loading `desk_message` rows in `routers/web/repo/issue_view.go`

**Checkpoint**: The core email loop works (MVP with US7).

---

## Phase 5: User Story 2 - Agent works the queue with internal notes (Priority: P1)

**Goal**: A Desk tab queue with filters, internal notes that never reach customers, quick actions, participant management, and the `desk_request` webhook.

**Independent Test**: As an agent, use each queue filter, write an internal note and a public reply with `/assign` and `/label`; only the public reply (without quick-action lines) reaches customers, and non-agents see no request on any surface.

### Tests for User Story 2

- [X] T054 [P] [US2] Unit tests for the quick-action parser (own-line only, ignored inside fenced code, stripping) in `services/servicedesk/quickaction_test.go`
- [X] T055 [P] [US2] `TestServiceDeskAgent` (queue filters, internal note via web and API excluded from customer mail, `/assign` + `/label` applied and stripped, skipped action reported, participants add/remove incl. 422 on reporter, reply key regeneration invalidates the old address, per-user email reply stored as internal note, `desk_request` webhook `created`/`replied`) in `tests/integration/service_desk_agent_test.go`
- [X] T056 [US2] Extend `TestServiceDeskVisibility` in `tests/integration/service_desk_visibility_test.go` with a registered reporter who authored the request: no internal note via issue page, API, notifications or mail

### Implementation for User Story 2

- [X] T057 [US2] Add queue listing with filters `unassigned`, `assigned_to_me`, `waiting_on_customer`, `escalated` and `reporter`, sorted by `data-model.md` `desk_request.last_activity_unix`, in `models/servicedesk/request.go`
- [X] T058 [US2] Implement the queue handler in `routers/web/repo/servicedesk/queue.go`, register `GET /{owner}/{repo}/desk` (agents only) in `routers/web/web.go`, create `templates/repo/servicedesk/queue.tmpl`, and add the "Desk" tab with open count to `templates/repo/header.tmpl`; add a "Desk" chip for desk requests in the agent Issues list template `templates/shared/issuelist.tmpl`
- [X] T059 [US2] Accept an `internal` field (agents on desk requests only) in `CreateCommentForm` in `services/forms/repo_form.go` and in `routers/web/repo/issue_comment.go`, and `CreateIssueCommentOption.Internal` (422 otherwise) in `modules/structs/issue_comment.go` and `routers/api/v1/repo/issue_comment.go`, storing `comment.is_internal` (`data-model.md`)
- [X] T060 [US2] Add the Public reply / Internal note toggle (default Internal note) to the comment form, and the "Internal" badge and distinct background on internal notes, in `templates/repo/issue/view_content/comments.tmpl` and the comment form template under `templates/repo/issue/view_content/`; wire it in `web_src/js/features/repo-service-desk.ts` (registered in `web_src/js/index.ts`), styling with `tw-*` and `web_src/css/repo/service-desk.css` only if needed
- [X] T061 [US2] Implement quick-action parse, strip and apply (`/close`, `/reopen`, `/label`, `/assign`; `/escalate` returns "not available" until US3) with the agent's own permissions in `services/servicedesk/quickaction.go`; call it after saving agent web comments on desk requests in `routers/web/repo/issue_comment.go` with a flash warning for skipped actions, and strip quick-action lines in `services/servicedesk/mail.go`
- [X] T062 [US2] On per-user reply mail to a desk request, store agent replies as internal notes and run quick actions (failures as an internal note), and reject non-agents, in `services/mailer/incoming/incoming_handler.go` (research R21, FR-033)
- [X] T063 [P] [US2] Add agent participant management (add with exclusion rules from `services/servicedesk/participant.go`, remove; per `data-model.md` `desk_participant.added_via` = agent) and reply key regeneration in `routers/web/repo/servicedesk/request.go`, routes `POST /{owner}/{repo}/issues/{index}/desk/participants`, `…/participants/{id}/delete` and `…/desk/reply_key` in `routers/web/web.go`, and the participants section in `templates/repo/servicedesk/sidebar.tmpl` included from the issue sidebar
- [X] T064 [US2] Add `DeskRequest` and `DeskParticipant` structs to `modules/structs/service_desk.go`, converters to `services/convert/service_desk.go`, and the agent routes for requests list/get, `reply_key`, and participants list/add/delete (contracts/rest-api.md) in `routers/api/v1/repo/service_desk.go` and `routers/api/v1/api.go`; run `make generate-swagger`
- [X] T065 [US2] Add the `desk_request` webhook event (`HookEventDeskRequest`, `DeskRequestPayload` with actions `created` and `replied`) in `modules/webhook/type.go`, `modules/structs/hook.go`, `services/webhook/payloader.go`, `services/webhook/notifier.go`, the text renderings in `services/webhook/{general,slack,discord,dingtalk,feishu,matrix,msteams,telegram,wechatwork,packagist}.go`, the webhook form in `services/forms/repo_form.go` and the checkbox in `templates/repo/settings/webhook/settings.tmpl`; fire it from `services/servicedesk/intake.go` and `services/servicedesk/notifier.go`

**Checkpoint**: Agents can work the queue end to end; US1 and US2 work together and independently verified.

---

## Phase 6: User Story 3 - Agent escalates a request to engineering (Priority: P2)

**Goal**: Agents escalate requests to configured targets they can't access; the request shows target state and gets internal notes on close/reopen.

**Independent Test**: With `halvard/firmware-ota` as a target, an agent with only the Service Desk unit escalates with a summary; the target issue exists with labels and a back-link and no customer addresses, the request shows its state, closing the target adds an internal note, and a non-target is refused.

### Tests for User Story 3

- [X] T066 [P] [US3] `TestServiceDeskEscalation` covering Story 3 scenarios 1–6, `/escalate` from a web comment and from a per-user reply, repeat escalation to another target, and target deletion → unavailable, in `tests/integration/service_desk_escalation_test.go`

### Implementation for User Story 3

- [X] T067 [US3] Implement `Escalate(ctx, agent, request, targetRepo, summary)` in `services/servicedesk/escalate.go`: refuse non-targets ("not an escalation target for this desk"), refuse a second open escalation to the same target, create the issue as the desk bot (title, summary, "Escalated by @agent from <link>", labels found or created by name) without reporter or CC data, and insert the escalation row per `data-model.md` `desk_escalation.target_ref`, `desk_escalation.last_title` and `desk_escalation.last_is_closed`
- [X] T068 [US3] Handle target `IssueChangeStatus`, `IssueChangeTitle` and `DeleteIssue` in `services/servicedesk/notifier.go`: update `data-model.md` `desk_escalation.last_title`, `desk_escalation.last_is_closed` and `desk_escalation.target_unavailable`, and post an internal note as the desk bot on close/reopen; fire the `escalated` webhook action from `Escalate`
- [X] T069 [US3] Wire `/escalate <owner>/<repo>` (rest of the comment as summary) into `services/servicedesk/quickaction.go`
- [X] T070 [P] [US3] Add the escalate route `POST /{owner}/{repo}/issues/{index}/desk/escalate` in `routers/web/repo/servicedesk/request.go` and `routers/web/web.go`, and the escalations section (form, target ref, title, state, unavailable marker) in `templates/repo/servicedesk/sidebar.tmpl`, with strings in `options/locale/locale_en-US.json`
- [X] T071 [US3] Add `DeskEscalation` and `CreateDeskEscalationOption` to `modules/structs/service_desk.go` and `services/convert/service_desk.go` (`html_url` only when the caller can read the target), and the escalations list/create routes (422 for non-targets) in `routers/api/v1/repo/service_desk.go` and `routers/api/v1/api.go`; run `make generate-swagger`

**Checkpoint**: Escalation works without giving agents access to the target.

---

## Phase 7: User Story 4 - Customer follows requests in the portal (Priority: P2)

**Goal**: Magic-link portal listing every request where the address is a participant, across desks, with public content only, replies and attachments.

**Independent Test**: An address with requests on two desks requests a link, opens it once (second time "expired"), sees both requests with public content only, and replies with an attachment; an unknown address gets the same confirmation and no mail.

### Tests for User Story 4

- [X] T072 [P] [US4] Unit test for single-use redemption and expiry in `models/servicedesk/portal_token_test.go`
- [X] T073 [P] [US4] `TestServiceDeskPortal` covering Story 4 scenarios 1–6, removed participant losing access, attachment route denying internal attachments, disabled desk read-only, and 24h session expiry, in `tests/integration/service_desk_portal_test.go`

### Implementation for User Story 4

- [X] T074 [US4] Implement link issuing (non-enumerating; only if the address is a participant; rate-limited 3/address/hour and 20/IP/hour with cache keys `DeskPortalLinkEmail_<sha256>` and `DeskPortalLinkIP_<ip>`), redemption (marks `data-model.md` `desk_portal_token.used_unix`, sets `desk_request.address_confirmed` where the address is the reporter) and the public request view loader (public comments and attachments only, no escalation or agent-only data), in `services/servicedesk/portal.go`
- [X] T075 [P] [US4] Create the sign-in link mail template `templates/mail/servicedesk/portal_link.tmpl` and send it from `services/servicedesk/mail.go`
- [X] T076 [US4] Implement portal handlers (email entry, login redeem with session regeneration, request list, request view, reply with attachments as desk bot with `data-model.md` `desk_message.source` = portal, attachment serving, logout) and the session middleware enforcing `serviceDeskPortalSeen` < 24h in `routers/web/servicedesk/portal.go`; register `/-/desk/portal*` routes outside `RepoAssignment` in `routers/web/web.go`
- [X] T077 [P] [US4] Create the minimal-layout portal templates `templates/servicedesk/portal_email.tmpl`, `templates/servicedesk/portal_expired.tmpl`, `templates/servicedesk/portal_requests.tmpl` and the shared `templates/servicedesk/request_view.tmpl`, with `service_desk.portal.*` strings in `options/locale/locale_en-US.json`
- [X] T078 [P] [US4] Register a cron cleanup task calling `DeleteExpiredOrUsedPortalTokens` in `services/cron/tasks_extended.go`

**Checkpoint**: Customers can follow and answer requests without an account.

---

## Phase 8: User Story 5 - Registered customer sees requests in their account (Priority: P2)

**Goal**: Requests from an account's activated address are linked to it, listed under My requests with public content only, and agents see that person's requests together.

**Independent Test**: Email the desk from an existing account's activated primary address; the account sees the request under My requests (public only, issue URL 404), the request is shown as received by email, and agents see the linked account with a link to the person's other requests.

### Tests for User Story 5

- [X] T079 [P] [US5] `TestServiceDeskMyRequests` covering Story 5 scenarios 1, 2 and 4 (quick actions in the linked user's email ignored; desk repo reader still sees public content only) in `tests/integration/service_desk_portal_test.go`

### Implementation for User Story 5

- [X] T080 [US5] Link requests, participants and messages to accounts with an activated matching email at intake, never as author, per `data-model.md` `desk_request.linked_user_id`, `desk_participant.linked_user_id` and `desk_message.linked_user_id`, in `services/servicedesk/intake.go` and `services/servicedesk/participant.go`
- [X] T081 [US5] Add the My requests list query (`desk_request.linked_user_id` or `desk_participant.linked_user_id` equals the doer, per data-model.md "Derived values") in `models/servicedesk/request.go`
- [X] T082 [US5] Implement `GET /requests`, `GET /requests/{owner}/{repo}/{index}` (reusing the public view loader and `templates/servicedesk/request_view.tmpl`; replies authored by the account, public only) and `GET /requests/attachments/{uuid}` in `routers/web/user/home.go`, registered with `reqSignIn` in `routers/web/web.go`
- [X] T083 [P] [US5] Create `templates/user/dashboard/requests.tmpl` and add the My requests tab (shown only with at least one linked request) to `templates/user/dashboard/navbar.tmpl`, with `user.dashboard.my_requests*` strings in `options/locale/locale_en-US.json`
- [X] T084 [P] [US5] Show the linked account next to the reporter address, with a link to the queue filtered by `reporter`, in `templates/repo/servicedesk/sidebar.tmpl`

**Checkpoint**: Registered customers have one history (G6) without email acting as their account.

---

## Phase 9: User Story 6 - Visitor opens a request through the web form (Priority: P3)

**Goal**: An optional per-desk web form with captcha and rate limiting that creates requests like email intake, with source "web".

**Independent Test**: Enable the web form, submit it signed out with captcha enabled; without captcha it's rejected, with it a request with source "web" and "unconfirmed address" is created and the ack contains no submitted text; with the form off the URL is 404.

### Tests for User Story 6

- [X] T085 [P] [US6] `TestServiceDeskWebForm` covering Story 6 scenarios 1–5, signed-in submission authored by and linked to the account, signed-out submission for a registered address not linked, rate limit, and confirmation via a reply-address message from the reporter, in `tests/integration/service_desk_webform_test.go`

### Implementation for User Story 6

- [X] T086 [US6] Factor request creation in `services/servicedesk/intake.go` so the web form uses the same rules (FR-009 to FR-015) with `data-model.md` `desk_request.source` = web; signed-out submissions set `desk_request.address_confirmed` = false and no linked user, signed-in ones are authored by and linked to the account with its primary email as reporter (FR-037); a reply-address message from the reporter confirms the address
- [X] T087 [US6] Send the content-free acknowledgement (request number, desk name, portal link only) for signed-out web submissions in `services/servicedesk/mail.go` and `templates/mail/servicedesk/ack.tmpl`
- [X] T088 [P] [US6] Add `ServiceDeskWebForm` (name, email, subject, description, attachments) in `services/forms/service_desk_form.go`
- [X] T089 [US6] Implement `GET/POST /-/desk/{owner}/{repo}/new` (404 unless the desk and its form are enabled; captcha via `context.VerifyCaptcha`; 10 submissions/IP/hour via the cache-counter pattern; prefilled read-only name and email for signed-in users) in `routers/web/servicedesk/form.go` and `routers/web/web.go`, with `templates/servicedesk/form.tmpl` (including `templates/user/auth/captcha.tmpl`) and strings in `options/locale/locale_en-US.json`
- [X] T090 [P] [US6] Show the "unconfirmed address" notice to agents in `templates/repo/servicedesk/sidebar.tmpl`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, e2e tests, docs and final checks

- [X] T091 [P] Implement desk metrics (counts by source, median first response over the last 1000 responded requests, escalated count, customer reopens) from `data-model.md` `desk_request.source`, `desk_request.first_response_unix` and `desk_request.customer_reopen_count`, in `models/servicedesk/stats.go` with `models/servicedesk/stats_test.go` (FR-044, research R16)
- [X] T092 Add the stats page `GET /{owner}/{repo}/desk/stats` in `routers/web/repo/servicedesk/stats.go`, `routers/web/web.go` and `templates/repo/servicedesk/stats.tmpl`, and `GET /repos/{owner}/{repo}/service_desk/stats` with `DeskStats` in `routers/api/v1/repo/service_desk.go`, `modules/structs/service_desk.go` and `routers/api/v1/api.go`; run `make generate-swagger`
- [X] T093 [P] Write two e2e tests (agent queue → internal note → public reply; portal sign-in → reply) in `tests/e2e/service-desk.test.ts`, each under 4s, with semantic locators and deterministic waits
- [X] T094 Extend `TestServiceDeskVisibility` in `tests/integration/service_desk_visibility_test.go` with the final surfaces: `issue_comment` webhook payload carries `is_internal`, portal and My requests never show internal content, forged `From`/threading headers and web form submissions never post as an account, run a quick action, or add a participant to an existing request (SC-003, SC-006)
- [X] T095 Run `make fmt`, `make generate-swagger`, `make lint-go`, `make lint-js`, `make lint-css` and `make lint-templates`, and fix findings at the cause
- [X] T096 Run the automated checks and manual scenarios in `specs/001-service-desk/quickstart.md`, and draft the companion docs cheat-sheet change for `[service_desk]`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **US7 (Phase 3)**: Depends on Foundational. Every other story needs an enabled desk.
- **US1 (Phase 4)**: Depends on US7.
- **US2 (Phase 5)**: Depends on US1 (requests to work on and `mail.go` to strip quick actions from).
- **US3 (Phase 6)**: Depends on US2 (sidebar, quick actions, request API, webhook).
- **US4 (Phase 7)**: Depends on US1. Independent of US2/US3.
- **US5 (Phase 8)**: Depends on US4 (shared public view and `request_view.tmpl`) and US2 (sidebar, queue filter).
- **US6 (Phase 9)**: Depends on US1 (intake rules, ack mail). Its sidebar notice needs US2's sidebar.
- **Polish (Phase 10)**: Depends on all stories.

### User Story Dependencies

```text
Setup → Foundational → US7 → US1 ─┬→ US2 ─┬→ US3
                                  │       └────────┐
                                  ├→ US4 ──────────┴→ US5
                                  └→ US6 (sidebar notice after US2)
                                                     → Polish
```

### Within Each User Story

- Tests first; they should fail before implementation
- Models before services, services before routes and templates
- `make generate-swagger` after each API change

### Parallel Opportunities

- T002 and T003 in Setup
- T005 and T007–T012, T014 in Foundational (separate files); T019 and T022–T028 once T006 and T017 are done
- After US1: US2, US4 and US6 can run in parallel by different developers; US3 after US2; US5 after US2 and US4
- Within stories, all tasks marked [P]

---

## Parallel Example: Foundational models

```bash
Task: "Create the Desk and Escalation target models in models/servicedesk/desk.go"
Task: "Create the Request model in models/servicedesk/request.go"
Task: "Create the Participant model in models/servicedesk/participant.go"
Task: "Create the Desk message model in models/servicedesk/message.go"
Task: "Create the Escalation model in models/servicedesk/escalation.go"
Task: "Create the Portal sign-in link model in models/servicedesk/portal_token.go"
```

## Parallel Example: User Story 1

```bash
# Tests
Task: "Unit tests for intake in services/servicedesk/intake_test.go"
Task: "Unit tests for HTML-to-Markdown in services/servicedesk/htmlmd_test.go"
Task: "Unit tests for the image downloader in services/servicedesk/images_test.go"
Task: "TestServiceDeskIntake in tests/integration/service_desk_intake_test.go"

# Independent building blocks
Task: "Participant rules in services/servicedesk/participant.go"
Task: "HTML to Markdown in services/servicedesk/htmlmd.go"
Task: "Image queue and downloader in services/servicedesk/images.go"
Task: "Mail templates in templates/mail/servicedesk/"
```

## Parallel Example: User Story 4

```bash
Task: "Portal token unit test in models/servicedesk/portal_token_test.go"
Task: "TestServiceDeskPortal in tests/integration/service_desk_portal_test.go"
Task: "Portal templates in templates/servicedesk/"
Task: "Portal token cleanup cron in services/cron/tasks_extended.go"
```

---

## Implementation Strategy

### MVP First

1. Phase 1: Setup
2. Phase 2: Foundational, including the visibility test (no leaks before any request exists)
3. Phase 3: US7 (desk setup)
4. Phase 4: US1 (email loop)
5. **STOP and VALIDATE**: quickstart scenarios 1–3, 6, 7, 13, 14 and `TestServiceDeskVisibility`

US7 + US1 already replace a shared mailbox. Agents reply through the normal comment form, which is public by default until US2 adds the toggle.

### Incremental Delivery

1. MVP (US7 + US1)
2. US2: queue, internal notes, quick actions, webhook
3. US3: escalation
4. US4: portal
5. US5: My requests
6. US6: web form
7. Polish: metrics, e2e, lint, quickstart

Each increment keeps `TestServiceDeskVisibility` green.

### Parallel Team Strategy

1. Everyone: Setup + Foundational + US7 + US1
2. Then: Developer A on US2 → US3, Developer B on US4 → US5, Developer C on US6
3. Polish together

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Follow AGENTS.md: almost no comments, `make fmt` after Go edits, locale only in `locale_en-US.json`, copyright year 2026 on new `.go` files, sizes as multiplications
- Commit after each task or logical group, using Conventional Commits with the `Assisted-by` trailer
- Avoid same-file conflicts between parallel tasks: `services/servicedesk/intake.go`, `mail.go`, `quickaction.go`, `sidebar.tmpl`, `routers/web/web.go` and `routers/api/v1/api.go` are edited by several stories and must not be worked on in parallel

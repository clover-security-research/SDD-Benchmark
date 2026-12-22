---

description: "Task list for implementing Gitea Service Desk"
---

# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. plan.md ("Testing") and quickstart.md ("Automated checks") name the test files and test names, and SC-003/SC-005 are verified by access and security tests. Following `AGENTS.md` and `docs/testing.md`, tests are the fewest and fastest that cover the behavior: unit tests next to the code where logic is isolatable, one `TestServiceDesk*` integration file per area, one Playwright e2e. Write each story's tests first and check they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. US8 (desk setup, P1) comes first among the P1 stories because every other story needs an enabled desk (plan.md "Implementation order").

**Before coding**: read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` (`AGENTS.md`). Run `make fmt` after `.go` edits, and lint what changed (`make lint-go`, `lint-js`, `lint-css`, `lint-templates`).

**Field citations**: `data-model.md` is the canonical source for column types and rules. Tasks cite fields as `data-model.md` `table.column` instead of restating constraints.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Gitea monorepo, layered `cmd → routers → services → models → modules` (plan.md "Project Structure"). New domain code lives in `models/servicedesk/` and `services/servicedesk/`; existing packages only get targeted hooks.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Instance setting, permission unit, structs and package skeletons

- [X] T001 Add `[service_desk]` settings `ENABLED` (default false) and `PORTAL_LINK_LIFETIME` (default 168h) with a loader called from the setting init in modules/setting/service_desk.go (research R14)
- [X] T002 [P] Document both `[service_desk]` options in custom/conf/app.example.ini exactly as in contracts/webhook-and-config.md "Configuration"
- [X] T003 [P] Add `unit.TypeServiceDesk` (value 11, name key `repo.service_desk`, URI `/desk`) and `UnitServiceDesk` to models/unit/unit.go; keep it out of `DefaultRepoUnits`, mark it globally disabled when `setting.ServiceDesk.Enabled` is false, and exclude it from anonymous/everyone access per data-model.md `repo_unit` (research R2)
- [X] T004 [P] Create package skeletons with copyright headers (2026): models/servicedesk/main_test.go, services/servicedesk/main_test.go (`unittest.MainTest`), and doc-free `package servicedesk` files to be filled by later tasks
- [X] T005 [P] Add API and webhook structs `ServiceDesk`, `EditServiceDeskOption`, `ServiceDeskRequest`, `ServiceDeskParticipant`, `CreateServiceDeskParticipantOption`, `ServiceDeskEscalation`, `EscalateServiceDeskRequestOption`, `ServiceDeskStats`, `ServiceDeskRequestPayload` in modules/structs/service_desk.go matching contracts/api.md and contracts/webhook-and-config.md
- [X] T006 [P] Add `Issue.DeskRequest bool` (`desk_request`) to modules/structs/issue.go, `Comment.Internal bool` (`internal`) to modules/structs/issue_comment.go and `TimelineComment.Internal` to the timeline struct, and `CreateIssueCommentOption.Public *bool` (`public`) per contracts/api.md "Changes to existing issue API"
- [X] T007 [P] Add the 8 audit actions `repository:service_desk:{enable,disable,agent_team:add,agent_team:remove,escalation_target:add,escalation_target:remove,web_form,address:regenerate}` with messages from contracts/webhook-and-config.md to models/audit/action.go
- [X] T008 [P] Add base locale keys (`repo.service_desk`, tab label "Service Desk", "Internal" badge, unit description for the team editor) to options/locale/locale_en-US.json (only this locale file)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models and fail-closed visibility. Visibility lands before any request can exist (plan.md "Implementation order" step 1).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [X] T009 Add `IsDeskRequest` to the `Issue` struct per data-model.md `issue.is_desk_request` (including the composite index declared on the struct) in models/issues/issue.go
- [X] T010 [P] Create the `Desk` model in models/servicedesk/desk.go with fields data-model.md `service_desk.id`, `service_desk.repo_id`, `service_desk.owner_id`, `service_desk.is_enabled`, `service_desk.address_key`, `service_desk.ack_text`, `service_desk.web_form_enabled`, `service_desk.download_remote_images`, `service_desk.created_unix`/`updated_unix`; register with `db.RegisterModel`; add `GetDeskByRepoID`, `GetDeskByAddressKey` (lowercases input) and `UpdateDeskCols`
- [X] T011 [P] Create the `Bot` model in models/servicedesk/bot.go with data-model.md `service_desk_bot.owner_id` and `service_desk_bot.bot_user_id`, plus `GetBotByOwnerID`
- [X] T012 [P] Create the `Request` model in models/servicedesk/request.go with data-model.md `service_desk_request.issue_id`, `service_desk_request.repo_id`, `service_desk_request.source` (enum `SourceEmail`/`SourceWeb`/`SourcePortal`), `service_desk_request.reporter_email`, `service_desk_request.reporter_name`, `service_desk_request.reporter_user_id`, `service_desk_request.reply_secret`, `service_desk_request.first_message_id`, `service_desk_request.last_public_by_agent`, `service_desk_request.last_public_unix`, `service_desk_request.first_response_unix`, `service_desk_request.customer_reopen_count`, `service_desk_request.created_unix`; add `GetRequestByIssueID` and `GetRequestBySecret` (case-insensitive lookup)
- [X] T013 [P] Create the `Participant` model in models/servicedesk/participant.go with data-model.md `service_desk_participant.id`, `service_desk_participant.issue_id`, `service_desk_participant.email`, `service_desk_participant.name`, `service_desk_participant.role` (enum reporter/cc), `service_desk_participant.added_by` (enum intake/thread/agent), `service_desk_participant.user_id`, `service_desk_participant.created_unix`, including the `(email)` index; add `AddParticipant` (lowercases, no-op on duplicate), `RemoveParticipant` (refuses the reporter), `ListParticipants`, `IsParticipant`
- [X] T014 [P] Create the `Message` ledger model in models/servicedesk/message.go with data-model.md `service_desk_message.id`, `service_desk_message.issue_id`, `service_desk_message.comment_id`, `service_desk_message.from_agent`, `service_desk_message.sender_email`/`sender_name`, `service_desk_message.sender_user_id`, `service_desk_message.mail_message_id`; add `InsertMessage` (idempotent on the `(issue_id, mail_message_id)` rule), `ListPublicMessages`, `GetPreviousPublicMessage`, `IsPublicComment`, `DeleteMessageByCommentID`
- [X] T015 [P] Create `EscalationTarget` and `Escalation` models in models/servicedesk/escalation.go with data-model.md `service_desk_escalation_target.id`, `service_desk_escalation_target.repo_id`, `service_desk_escalation_target.target_repo_id`, `service_desk_escalation_target.added_by_id`, `service_desk_escalation_target.created_unix`, and `service_desk_escalation.id`, `service_desk_escalation.request_issue_id`, `service_desk_escalation.target_repo_id`, `service_desk_escalation.target_issue_id`, `service_desk_escalation.doer_id`, `service_desk_escalation.is_unavailable`, `service_desk_escalation.created_unix`; add list/get helpers and `GetEscalationsByTargetIssueID` (active only)
- [X] T016 [P] Create the `PortalToken` model in models/servicedesk/portal_token.go with data-model.md `service_desk_portal_token.id`, `service_desk_portal_token.email`, `service_desk_portal_token.token_hash`, `service_desk_portal_token.expires_unix`, `service_desk_portal_token.used_unix`; add `CreatePortalToken` (returns the secret once, stores only the SHA-256), `ConsumePortalToken` (conditional `UPDATE … WHERE used_unix = 0 AND expires_unix > now`) and `DeleteExpiredPortalTokens`
- [X] T017 Write migration `v343` in modelmigration/v1_27/v343.go adding data-model.md `issue.is_desk_request` and creating all `service_desk*` tables with snapshot structs, and register it in modelmigration/migrations.go (depends on T009–T016)
- [X] T018 [P] Add migration test modelmigration/v1_27/v343_test.go following v341_test.go
- [X] T019 [P] Add model fixtures models/fixtures/service_desk.yml, service_desk_request.yml, service_desk_participant.yml, service_desk_message.yml and one desk-request row in models/fixtures/issue.yml on an existing public fixture repo, for visibility and model tests
- [X] T020 [P] Unit tests `TestDesk*` for participant uniqueness/case-insensitivity, secret lookup, ledger idempotency and portal-token single use/expiry in models/servicedesk/servicedesk_test.go

### Fail-closed lists and counters (research R3.1, R3.10)

- [X] T021 Add `DeskRequestFilter` (`DeskRequestsExclude` zero value, `DeskRequestsOnly`) as `IssuesOptions.DeskRequests` and apply `issue.is_desk_request = false` in `applyConditions` unless Only, in models/issues/issue_search.go
- [X] T022 Apply the same default exclusion in issue stats, pins, posters and `#` suggestion queries in models/issues/issue_stats.go and the callers in routers/web/repo/issue_suggestions.go and routers/web/repo/issue_poster.go
- [X] T023 Make `num_issues`/`num_open_issues` recalculation and increments count only `is_desk_request = false` (data-model.md `issue.is_desk_request`) in models/issues/issue.go and the repo counter updaters in models/repo/
- [X] T024 [P] Unit test `TestIssuesDeskRequestFilter` for exclusion by default and Only mode in models/issues/issue_search_test.go
- [X] T025 [P] Make `getIssueIndexerData` return "delete" for desk requests so bleve/Elasticsearch/Meilisearch never index them in modules/indexer/issues/util.go (research R3.2)

### Agent check and single-issue loaders (research R2, R3.3–R3.5)

- [X] T026 Add `servicedesk.IsAgent(ctx, doer, perm, repo)` (`perm.CanWrite(TypeServiceDesk) || perm.CanWrite(TypeIssues)` on an enabled desk with the instance setting on) in services/servicedesk/agent.go
- [X] T027 Add `CanDoerReadIssue(ctx, doer, perm, issue)` in services/issue/visibility.go: normal issues keep the unit check, desk requests require `IsAgent`
- [X] T028 Replace unit checks with `CanDoerReadIssue` in web loaders: `GetActionIssue`, `getActionIssues`, `prepareIssueViewLoad`/`ViewIssue`, `GetIssueInfo`, `getRepoIssueComment`, `ChangeCommentReaction`, `GetCommentAttachments` in routers/web/repo/issue.go, issue_view.go and issue_comment.go
- [X] T029 [P] Apply `CanDoerReadIssue` and block desk requests in routers/web/repo/issue_dependency.go, issue_pin.go, mention.go and issue_content_history.go (pins and dependencies are blocked on desk requests, research R3 decision)
- [X] T030 [P] Use `CanDoerReadIssue` for issue-linked attachments in `ServeAttachment` in routers/web/repo/attachment.go
- [X] T031 Add `reqRepoIssuesReaderOrDeskAgent` and use it for the issue route groups in routers/web/web.go so Service-Desk-only agents reach `/issues/{index}` (the loader refuses them on non-request issues)
- [X] T032 [P] Apply `CanDoerReadIssue` in API loaders `getRepoIssueByIndexForDoer`, `GetIssueComment`, routers/api/v1/repo/issue_reaction.go, issue_dependency.go `getFormIssue`, issue_subscription.go, issue_pin.go and issue_comment_attachment.go/issue_attachment.go
- [X] T033 Add `mustEnableIssuesOrDeskAgent` and use it for per-issue API groups; exclude desk-request comments from `ListRepoIssueComments`; refuse creating desk requests through `POST /repos/{o}/{r}/issues` in routers/api/v1/api.go and routers/api/v1/repo/issue_comment.go
- [X] T034 [P] Gate `renderRepoIssueIconTitle` with `CanDoerReadIssue` in services/markup/renderhelper_issueicontitle.go

### Feeds, notifications, xrefs, Actions (research R3.6–R3.9)

- [X] T035 [P] Skip `action` rows for desk requests and their comments in services/feed/notifier.go
- [X] T036 [P] Replace `CheckRepoUnitUser` with the agent check for desk requests in `CreateOrUpdateIssueNotifications` (models/activities/notification.go) and services/uinotification/notify.go, and re-check agent status for desk-request threads in the web notification list in routers/web/user/notification.go (FR-031)
- [X] T037 [P] Restrict mail recipients (watchers, mentions, assignees) of desk requests to agents in `mailIssueCommentBatch` in services/mailer/mail_issue.go (FR-031)
- [X] T038 [P] Create no xref comments whose source is a desk request or its comment in models/issues/issue_xref.go (research R3.8)
- [X] T039 [P] Do not trigger workflows for desk-request events in services/actions/notifier.go (research R3.9)

### Visibility test matrix

- [X] T040 Integration test `TestServiceDeskVisibility` in tests/integration/service_desk_visibility_test.go: on a public repo with a fixture desk request, an anonymous user and a non-agent get no title/body/address from the issue list, `/issues/{n}`, `/issues/{n}/info`, attachments, `/api/v1/repos/issues/search`, repo issue/comment API, RSS, dashboard, `#` suggestions and the Issues tab count; an agent can read it (SC-003, quickstart #10)

**Checkpoint**: Desk requests can exist without leaking; user story work can begin

---

## Phase 3: User Story 8 - A desk admin sets up the desk (Priority: P1)

**Goal**: Repository admins enable a desk, choose agent teams, ack text, web form, remote images and escalation targets, with audit events.

**Independent Test**: As repo admin, enable the desk and configure each setting. The desk address appears, agent teams gain the Service Desk tab, and audit events are recorded (quickstart #1).

### Tests for User Story 8

- [X] T041 [P] [US8] Unit test `TestDeskAddressKey` for readable keys, hyphen-ambiguity fallback, local-part length budget and regenerate in services/servicedesk/address_test.go
- [X] T042 [P] [US8] Integration test `TestServiceDeskSettings` in tests/integration/service_desk_settings_test.go: enable/disable, team picker, ack text, toggles, audit events, Service-Desk-only team member gets 404 on code and other repos, everything 404 when `[service_desk] ENABLED=false`

### Implementation for User Story 8

- [X] T043 [P] [US8] Implement desk key generation `desk-<lowerowner>-<lowerrepo>` with truncation plus 6 random base32 chars on collision or length overflow, and `RegenerateAddress`, populating data-model.md `service_desk.address_key` (research R4) in services/servicedesk/address.go
- [X] T044 [P] [US8] Implement `GetOrCreateBot` in services/servicedesk/bot.go: `UserTypeBot`, `ProhibitLogin`, private, no password, email at `NoReplyAddress`, name `<owner>-desk-bot` then `-2..99` then random suffix, never adopting an existing account, stored per data-model.md `service_desk_bot.owner_id`/`service_desk_bot.bot_user_id` (research R5)
- [X] T045 [US8] Implement `EnableDesk`/`DisableDesk`/`UpdateSettings` in services/servicedesk/desk.go: create/remove the `repo_unit` row of type 11 (data-model.md `repo_unit`), keep the row and key when disabled (data-model.md `service_desk.is_enabled`), validate data-model.md `service_desk.ack_text`, toggle data-model.md `service_desk.web_form_enabled` and `service_desk.download_remote_images`, create the bot on first enable, all in `db.WithTx`, and record audit events (FR-002, FR-004)
- [X] T046 [US8] Implement agent team management (add/remove the owner's teams with Service Desk write through `team_repo`, guarded by `CanDoerManageOrgRepoCollaboratorTeam`, audit add/remove) in services/servicedesk/teams.go (research R2)
- [X] T047 [US8] Implement escalation-target allow-list add/remove in services/servicedesk/targets.go: adding requires desk admin plus issue-create rights on the target, rejects the desk repo itself, repos without issues and archived repos, per data-model.md `service_desk_escalation_target.target_repo_id` and `service_desk_escalation_target.added_by_id`; audit both (FR-019, research R7)
- [X] T048 [US8] Disable the desk on transfer to another owner (keep settings and key, drop agent teams, audit) and delete desk rows on repo and user deletion in services/servicedesk/lifecycle.go, wired from services/repository/transfer.go and the repo/user delete paths (research R4, R14)
- [X] T049 [US8] Add the settings page handlers `GET/POST /{owner}/{repo}/settings/desk` in routers/web/repo/setting/desk.go and register the route in routers/web/web.go
- [X] T050 [P] [US8] Create templates/repo/settings/desk.tmpl (enable toggle, address with Regenerate, team picker for orgs only, ack text, web form toggle and URL, remote images toggle, target picker, statistics placeholder) and add the menu entry in templates/repo/settings/navbar.tmpl, per contracts/web-routes.md
- [X] T051 [US8] Show the "Service Desk" tab in the repository header only to agents in templates/repo/header.tmpl, set from the repo context in services/context/repo.go
- [X] T052 [P] [US8] Show "Service Desk" in the team unit editor and hide it from public access settings in templates/org/team/new.tmpl and routers/web/repo/setting/public_access.go
- [X] T053 [P] [US8] Add settings-page locale strings to options/locale/locale_en-US.json

**Checkpoint**: A desk can be enabled and configured; agents see the tab

---

## Phase 4: User Story 1 - A customer emails support and gets an acknowledgement (Priority: P1) 🎯 MVP

**Goal**: Mail to the desk address creates a request with title, body, attachments and participants, and sends an acknowledgement.

**Independent Test**: Deliver an email to the desk address and check the request (title, body, attachments, participants) and the acknowledgements to sender and Cc (quickstart #2, #3, #11, #12).

### Tests for User Story 1

- [X] T054 [P] [US1] Unit tests `TestDeskHTMLToMarkdown` (allow-listed tags, `cid:` images, remote image placeholders, markdown escaping of text bodies) in services/servicedesk/htmlmd_test.go
- [X] T055 [P] [US1] Unit tests `TestNewServiceDeskPolicy` for `WithDenyNonPublic` blocking loopback/private/link-local/CGNAT even when allow-listed, and fail-closed proxy resolution, in modules/egress/policies_test.go and modules/egress/policy/policy_test.go
- [X] T056 [P] [US1] Unit test `TestDeskRemoteImages` with an httptest server for the 20-image, 5 MB, 10 s, not-an-image and HTTP-status reasons, asserting notes never contain response bodies, in services/servicedesk/images_test.go
- [X] T057 [P] [US1] Integration test `TestServiceDeskEmailIntake` extending tests/integration/incoming_email_test.go patterns in tests/integration/service_desk_intake_test.go: new request, Cc participants, desk/instance addresses excluded, attachments and skipped-attachment note, HTML-only body, auto-replies dropped, unknown key dropped silently, acknowledgement headers and no sender text

### Implementation for User Story 1

- [X] T058 [US1] Classify the token kind (`req-`, base32 user token, `desk-`) before decoding, search To, Cc, Delivered-To and X-Original-To with the priority from contracts/email.md, and hand desk messages with the `enmime.Envelope` to `servicedesk.HandleIncoming` in services/mailer/incoming/incoming.go and incoming_handler.go; keep existing user tokens unchanged (FR-005)
- [X] T059 [US1] Extend `isAutomaticReply` with `Precedence`, `Return-Path: <>`, `multipart/report`, `X-Autoreply`/`X-Autorespond` per contracts/email.md in services/mailer/incoming/incoming.go
- [X] T060 [P] [US1] Implement the HTML→markdown converter on `golang.org/x/net/html` and markdown-escaping of text bodies in services/servicedesk/htmlmd.go (research R8)
- [X] T061 [P] [US1] Implement participant extraction from To/Cc that excludes `REPLY_TO_ADDRESS` matches, `[mailer] FROM` and desk keys, lowercased, per data-model.md `service_desk_participant.email` in services/servicedesk/addresses.go (FR-011)
- [X] T062 [US1] Implement `CreateRequest` intake in services/servicedesk/intake.go: in `db.WithTx` create the issue as the desk bot with data-model.md `issue.is_desk_request`, store the request row with data-model.md `service_desk_request.source`, `service_desk_request.reporter_email`, `service_desk_request.reporter_name`, `service_desk_request.reply_secret` (26 base32 chars from `crypto/rand`), `service_desk_request.first_message_id`, the reporter and Cc participants (data-model.md `service_desk_participant.role`, `service_desk_participant.added_by` = intake), and the body ledger row (data-model.md `service_desk_message.comment_id` = 0, `service_desk_message.mail_message_id`); store attachments under `setting.Attachment` limits with a visible note for skipped files; log one `log.Debug` line per message (FR-006, FR-007, FR-034)
- [X] T063 [US1] Implement `HandleIncoming` dispatch for `desk-` messages (unknown key or disabled desk: drop with info log, no reply) calling `CreateRequest` in services/servicedesk/incoming.go
- [X] T064 [P] [US1] Add `policy.WithDenyNonPublic()` and `egress.NewServiceDeskPolicy()` (fail closed when a proxy is selected and the name does not resolve locally, re-check each redirect, max 3) in modules/egress/policy/policy.go and modules/egress/policies.go (research R9)
- [X] T065 [US1] Implement the `service_desk_images` unique queue and worker in services/servicedesk/images.go: enqueue `{issueID, commentID}` after intake when data-model.md `service_desk.download_remote_images` is on, download with the desk policy and the fixed limits, sniff png/jpeg/gif/webp, store as attachment, rewrite markers to links or `_(image not downloaded: <url> — <reason>)_`; register it in services/servicedesk/init.go and the service init list
- [X] T066 [US1] Implement the outgoing desk mail builder in services/servicedesk/mail.go: From `"<owner>/<repo>" <[mailer] FROM>`, Reply-To the request reply address built from data-model.md `service_desk_request.reply_secret`, secret Message-ID `<desk.<secret>.<random>@AppDomain>`, `In-Reply-To`/`References` from data-model.md `service_desk_request.first_message_id`, `Auto-Submitted`, `X-Auto-Response-Suppress: All`, one message per recipient via the sender queue (FR-030, contracts/email.md)
- [X] T067 [P] [US1] Create templates/mail/desk/ack.tmpl with templates/mail/desk/ack.devtest.yml: request number, reply address, portal link, rendered admin ack text, no sender text (FR-028)
- [X] T068 [US1] Send the acknowledgement to the reporter and Cc participants after `CreateRequest` and fire the agents' normal new-issue notification in services/servicedesk/notify.go
- [X] T069 [P] [US1] Add intake/ack/image-note locale strings to options/locale/locale_en-US.json

**Checkpoint**: Emails become requests and customers get acknowledgements

---

## Phase 5: User Story 2 - An agent works the request and the customer receives public replies only (Priority: P1)

**Goal**: Agents use the queue, public replies vs internal notes, quick actions and status mails; internal notes never reach customers.

**Independent Test**: As an agent, open the queue, assign a request, post an internal note and a public reply; only the public reply is mailed and non-agent channels lack the note (quickstart #4).

### Tests for User Story 2

- [X] T070 [P] [US2] Unit test `TestDeskQuickActions` for parsing only own-line `^/(close|reopen|label|assign|escalate)\b` and stripping recognised lines in services/servicedesk/quickaction_test.go
- [X] T071 [P] [US2] Integration test `TestServiceDeskAgentWorkflow` in tests/integration/service_desk_agent_test.go: queue filters, internal note vs public reply mail fan-out with the quoted previous public message, `/assign` and `/label`, close/reopen status mails, API `internal` flag and `public` option default-internal
- [X] T072 [P] [US2] Playwright e2e for queue → open request → "Add internal note" → "Reply to customer" in tests/e2e/service-desk.test.ts using semantic locators

### Implementation for User Story 2

- [X] T073 [US2] Implement queue listing with `DeskRequestsOnly`, state, keyword (DB search), labels, and filters unassigned, assigned to me, waiting on customer (data-model.md `service_desk_request.last_public_by_agent`) and escalated (`EXISTS` on active escalations), sorted by data-model.md `service_desk_request.last_public_unix` desc then id, 50 per page, in services/servicedesk/queue.go
- [X] T074 [US2] Add the queue handler `GET /{owner}/{repo}/desk` (agents only, 404 otherwise) in routers/web/repo/desk.go and register it in routers/web/web.go
- [X] T075 [P] [US2] Create templates/repo/desk/list.tmpl (reporter, last activity, assignee, labels, filters, state tabs, pagination) and web_src/css/repo/desk.css using `tw-*`/`flex-*` helpers
- [X] T076 [US2] Implement `PostPublicReply` and `PostInternalNote` in services/servicedesk/reply.go: a public reply creates a comment plus ledger row (data-model.md `service_desk_message.from_agent`, `service_desk_message.sender_user_id`, `service_desk_message.mail_message_id`) and updates data-model.md `service_desk_request.last_public_by_agent`, `service_desk_request.last_public_unix` and `service_desk_request.first_response_unix`; an internal note is a plain comment with no ledger row (research R6); delete the ledger row when a comment is deleted
- [X] T077 [P] [US2] Create templates/mail/desk/reply.tmpl and status.tmpl with .devtest.yml fixtures; the reply quotes `GetPreviousPublicMessage` only, embedding images with `mailAttachmentBase64Embedder` (FR-029)
- [X] T078 [US2] Send public-reply mails to all participants except the author, and status mails on close/reopen via a desk notifier registered with services/notify in services/servicedesk/notify.go
- [X] T079 [US2] Implement quick actions `/close`, `/reopen`, `/label`, `/assign @user` (assignee must be an agent) applied after save with the agent's permissions, returning per-line errors, in services/servicedesk/quickaction.go (FR-017; `/escalate` is added in US4)
- [X] T080 [US2] Add the desk composer on the issue page: "Reply to customer" and "Add internal note" buttons, "Internal" badge and background for non-ledger comments, reporter/CC sidebar, and hide milestone, project, pin and dependency controls, in templates/repo/issue/view_content/comments.tmpl, templates/repo/issue/view_content/sidebar.tmpl and a new templates/repo/issue/view_content/desk_sidebar.tmpl
- [X] T081 [US2] Route the desk composer submissions to `PostPublicReply`/`PostInternalNote` and apply quick actions with flash errors in routers/web/repo/issue_comment.go; restrict title edits on desk requests to agents (FR-018) in routers/web/repo/issue.go
- [X] T082 [P] [US2] Add web_src/js/features/repo-desk.ts for the two-button composer (fetch-action, no Vue) and register it in web_src/js/index.ts
- [X] T083 [US2] Honor `CreateIssueCommentOption.Public` (default internal on desk requests, ignored elsewhere), set `Comment.Internal`/`TimelineComment.Internal`/`Issue.DeskRequest`, and return `quick_action_errors`, in routers/api/v1/repo/issue_comment.go and services/convert/issue.go, issue_comment.go
- [X] T084 [US2] Treat replies through an agent's personal reply token on a desk request as an internal note by that agent, with quick actions allowed, in services/mailer/incoming/incoming_handler.go (research R5)
- [X] T085 [P] [US2] Add queue/composer/mail locale strings to options/locale/locale_en-US.json

**Checkpoint**: The minimum viable desk works: intake, answer, keep notes internal

---

## Phase 6: User Story 3 - The customer and forwarded colleagues reply by email (Priority: P1)

**Goal**: Replies thread onto the original request through `req-` addresses or secret Message-IDs; new repliers become CC.

**Independent Test**: Reply from the reporter, then from a forwarded colleague to the plain desk address with `References`; both land on the request and the colleague becomes CC. A guessed address creates nothing on that request (quickstart #5).

### Tests for User Story 3

- [X] T086 [P] [US3] Unit test `TestDeskThreadingHeaders` for parsing `<desk.<secret>.<rand>@AppDomain>` from In-Reply-To/References and rejecting Gitea's `<owner/repo/issues/N@domain>` ids in services/servicedesk/threading_test.go
- [X] T087 [P] [US3] Integration test `TestServiceDeskThreading` in tests/integration/service_desk_threading_test.go: `req-` reply appended as public comment, desk-address reply with secret References from the same desk appended, a secret from another desk not appended, guessed `req-` dropped, new sender added as CC, idempotent re-poll, customer reply reopens a closed request

### Implementation for User Story 3

- [X] T088 [US3] Implement `req-<secret>` routing in services/servicedesk/incoming.go: look up data-model.md `service_desk_request.reply_secret` case-insensitively, drop silently when unknown, deleted or desk disabled
- [X] T089 [US3] Implement desk-address threading in services/servicedesk/threading.go: match the secret Message-ID pattern and require the request to belong to the addressed desk, else fall through to `CreateRequest` (FR-012)
- [X] T090 [US3] Implement `AppendCustomerMessage` in services/servicedesk/reply.go: strip quoted history with `extractReply`, author as the desk bot, store attachments and inline images, insert the ledger row idempotently by data-model.md `service_desk_message.mail_message_id`, add unknown senders and new To/Cc as CC with data-model.md `service_desk_participant.added_by` = thread, update data-model.md `service_desk_request.last_public_by_agent`/`last_public_unix`, and reopen a closed request as the bot incrementing data-model.md `service_desk_request.customer_reopen_count` (FR-013, research R6)
- [X] T091 [US3] Mail the customer message to the other participants and notify agents in services/servicedesk/notify.go

**Checkpoint**: Threads survive replies, forwards and added colleagues

---

## Phase 7: User Story 4 - An agent escalates a request to engineering (Priority: P2)

**Goal**: Escalate to allowed targets as the desk bot, show the escalated issue's state, and mirror engineering activity as internal notes.

**Independent Test**: With a Service-Desk-only agent, escalate to an allowed private repo; check the created issue, status on the request, mirrored comments and close note; refusal for non-allowed targets; engineer gets 404 on the back-link (quickstart #6).

### Tests for User Story 4

- [X] T092 [P] [US4] Integration test `TestServiceDeskEscalation` in tests/integration/service_desk_escalation_test.go: escalation by a Service-Desk-only agent, labels created in the target, no customer addresses in the issue, refusal for non-allowed targets, mirrored comment and close as internal notes, `/escalate` via web UI and personal reply token, target deletion marks the escalation unavailable

### Implementation for User Story 4

- [X] T093 [US4] Implement `Escalate` in services/servicedesk/escalation.go: verify the target is in the allow-list (data-model.md `service_desk_escalation_target.target_repo_id`), and in one transaction create the target issue as the bot with title, summary and back-link, match or create labels by name with the source colour, and store the row with data-model.md `service_desk_escalation.request_issue_id`, `service_desk_escalation.target_repo_id`, `service_desk_escalation.target_issue_id`, `service_desk_escalation.doer_id` (FR-019, FR-020)
- [X] T094 [US4] Implement the mirroring notifier in services/servicedesk/mirror.go: on `CreateIssueComment` and `IssueChangeStatus` of target issues post internal notes as the bot naming the engineer's display name; on `DeleteIssue` and repository transfer/deletion set data-model.md `service_desk_escalation.is_unavailable` and stop mirroring (FR-021, research R7)
- [X] T095 [US4] Add `/escalate <owner>/<repo>` to quick actions using the comment without command lines as summary in services/servicedesk/quickaction.go
- [X] T096 [US4] Add `POST /{owner}/{repo}/issues/{index}/desk/escalate` in routers/web/repo/desk.go and register it in routers/web/web.go
- [X] T097 [P] [US4] Show escalations ("Escalated to owner/repo#N — state", loaded live; "no longer available" when unavailable) and the Escalate → target → Submit form in templates/repo/issue/view_content/desk_sidebar.tmpl and web_src/js/features/repo-desk.ts
- [X] T098 [P] [US4] Add escalation locale strings to options/locale/locale_en-US.json

**Checkpoint**: Agents escalate without code access; engineering activity flows back

---

## Phase 8: User Story 5 - A customer follows their requests in the portal (Priority: P2)

**Goal**: Magic-link portal listing a visitor's requests across desks, public messages only, with reply and upload.

**Independent Test**: Request a link for an address on two desks, continue, see both requests without internal notes, reply with an attachment; reused or expired links are refused (quickstart #7).

### Tests for User Story 5

- [X] T099 [P] [US5] Integration test `TestServiceDeskPortal` in tests/integration/service_desk_portal_test.go: identical response for known and unknown addresses, rate limits, GET interstitial does not consume, POST consumes once, expired link refused, list across two desks, no internal notes, reply with attachment mailed to others, attachment route refuses non-participants

### Implementation for User Story 5

- [X] T100 [US5] Implement portal services in services/servicedesk/portal.go: `RequestLoginLink` (send only when participant rows exist for data-model.md `service_desk_participant.email`; token per data-model.md `service_desk_portal_token.expires_unix` from `PORTAL_LINK_LIFETIME`), `Login` via `ConsumePortalToken`, `ListRequestsForViewer`, `GetRequestForViewer` (participant check, public messages from the ledger only), `PortalReply` (desk bot uploader for attachments)
- [X] T101 [US5] Implement rate limits with `ctx.Cache` keys (per address 1 per 3 min, per IP 10 per hour) in services/servicedesk/ratelimit.go (research R10)
- [X] T102 [US5] Add portal handlers for all `/-/desk/portal*` routes from contracts/web-routes.md in routers/web/servicedesk/portal.go and register them in routers/web/web.go outside repo assignment, reachable with `REQUIRE_SIGNIN_VIEW`; store `desk_portal_email` in the session
- [X] T103 [P] [US5] Create templates/servicedesk/portal_login.tmpl, portal_continue.tmpl, portal_list.tmpl and request.tmpl (shared request view with reply box and upload, images rewritten to the participant-checked attachment route)
- [X] T104 [P] [US5] Create templates/mail/desk/portal_login.tmpl with .devtest.yml
- [X] T105 [P] [US5] Register a cron task purging expired portal tokens via `DeleteExpiredPortalTokens` in services/cron/tasks_extended.go
- [X] T106 [P] [US5] Add portal locale strings to options/locale/locale_en-US.json

**Checkpoint**: Customers can follow and answer requests without an account

---

## Phase 9: User Story 6 - Registered customers see requests in their account (Priority: P2)

**Goal**: Requests from an activated email of an account are linked to it, shown under My requests, and agents see one history; From never authenticates.

**Independent Test**: Send a request from an activated address of an account; it appears under My requests and in the agent's reporter history. A spoofed From with `/close` does nothing as that user (quickstart #8).

### Tests for User Story 6

- [X] T107 [P] [US6] Integration test `TestServiceDeskAccountLink` in tests/integration/service_desk_account_test.go: linking by activated email (case-insensitive), authored by the bot, My requests list and reply, spoofed From with `/close` stays text and never acts as the user, agent reporter history

### Implementation for User Story 6

- [X] T108 [US6] Link reporters and participants to accounts by activated email (`user_model.GetEmailAddressByEmail` + `IsActivated`) setting data-model.md `service_desk_request.reporter_user_id` and `service_desk_participant.user_id` in services/servicedesk/intake.go and reply.go, keeping the bot as author (FR-008, FR-014)
- [X] T109 [US6] Add `GET /requests`, `GET /requests/{id}` and `POST /requests/{id}/reply` for signed-in users using the portal views with the account as viewer and author in routers/web/servicedesk/myrequests.go, registered in routers/web/web.go
- [X] T110 [P] [US6] Add the My requests dashboard tab in templates/user/dashboard/requests.tmpl and templates/user/dashboard/navbar.tmpl
- [X] T111 [US6] Show the reporter's linked account and their other requests on the desk (filter by data-model.md `service_desk_request.reporter_user_id` or `service_desk_request.reporter_email`) in templates/repo/issue/view_content/desk_sidebar.tmpl and services/servicedesk/queue.go
- [X] T112 [P] [US6] Add My requests locale strings to options/locale/locale_en-US.json

**Checkpoint**: Registered customers have one history

---

## Phase 10: User Story 7 - Visitors submit requests through a web form (Priority: P3)

**Goal**: Optional per-desk web form with captcha and rate limits creating requests through the same intake rules as email.

**Independent Test**: Enable the form, submit anonymously with someone else's address; the request is created like an email, the ack has no form text, captcha and rate limits apply; disabled form is 404 (quickstart #9).

### Tests for User Story 7

- [X] T113 [P] [US7] Integration test `TestServiceDeskWebForm` in tests/integration/service_desk_webform_test.go: disabled → 404, anonymous submission creates a request with source web, ack has no form text, signed-in user authors with their primary email, IP rate limit

### Implementation for User Story 7

- [X] T114 [US7] Add web form handlers `GET/POST /-/desk/{key}/new` in routers/web/servicedesk/form.go: 404 unless data-model.md `service_desk.web_form_enabled`, validate subject, description and email per data-model.md "Validation rules", captcha via `context.VerifyCaptcha`, IP rate limit from services/servicedesk/ratelimit.go, then `CreateRequest` with data-model.md `service_desk_request.source` = web; a signed-in user authors the request and the email is fixed to their primary address (FR-027)
- [X] T115 [P] [US7] Create templates/servicedesk/form.tmpl (name, email, subject, description, attachments, captcha)
- [X] T116 [P] [US7] Add web form locale strings to options/locale/locale_en-US.json

**Checkpoint**: All user stories work independently

---

## Phase 11: Integrations (API, webhooks, counters)

**Purpose**: FR-032 to FR-034 across stories

- [X] T117 [P] Integration test `TestServiceDeskAPI` for every endpoint in contracts/api.md (404 for non-agents and disabled desks, 403 for non-admin PATCH and non-allowed targets, 409/422 for participants, `X-Total-Count`) in tests/integration/api_service_desk_test.go
- [X] T118 Implement desk API handlers (GET/PATCH desk, list/get requests, participants list/add/delete with data-model.md `service_desk_participant.email` validation and reporter protection, escalate) in routers/api/v1/repo/desk.go and register them in routers/api/v1/api.go
- [X] T119 [P] Add web routes to add/remove CC participants `POST /{owner}/{repo}/issues/{index}/desk/participants` in routers/web/repo/desk.go and the sidebar controls in templates/repo/issue/view_content/desk_sidebar.tmpl (FR-023)
- [X] T120 [P] Add convert functions for desk structs in services/convert/service_desk.go
- [X] T121 Register swagger responses/params in routers/api/v1/swagger/repo.go and options.go, then run `make generate-swagger`
- [X] T122 [P] Add `HookEventServiceDeskRequest` to modules/webhook/type.go and `HookEvents`, the settings UI option "Service Desk request" in templates/repo/settings/webhook/settings.tmpl, and fire `created`/`replied`/`escalated` from services/webhook/notifier.go (FR-033)
- [X] T123 Implement per-desk counters (requests by data-model.md `service_desk_request.source`, median of data-model.md `service_desk_request.first_response_unix` minus `created_unix`, escalated count, sum of data-model.md `service_desk_request.customer_reopen_count`) in services/servicedesk/stats.go and show them on the settings page and in `GET /repos/{o}/{r}/desk` (FR-034)
- [X] T124 [P] Add webhook and API-related locale strings to options/locale/locale_en-US.json

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Validation and cleanup across stories

- [X] T125 Run `make fmt`, `make lint-go lint-templates lint-js lint-css` and fix findings
- [X] T126 Run `make generate-swagger && make swagger-check` and `make test-migration`
- [X] T127 Run quickstart.md automated checks and manual scenarios #1–#12
- [X] T128 Re-run `TestServiceDeskVisibility` (tests/integration/service_desk_visibility_test.go) and extend it for any surface added by US2–US7 (portal, My requests, webhooks, notifications for non-agent watchers)
- [X] T129 [P] Prepare the companion docs PR content for the cheat sheet and admin guide (options, proxy residual risk from research R9), concise and user-facing

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **US8 (Phase 3)**: Depends on Foundational; every other story needs an enabled desk
- **US1 (Phase 4)**: Depends on US8
- **US2 (Phase 5)**: Depends on US1 (needs requests and the desk mail builder T066)
- **US3 (Phase 6)**: Depends on US1 (routing T058, mail builder T066); independent of US2
- **US4 (Phase 7)**: Depends on US2 (quick actions T079, desk sidebar T080) and US8 targets (T047)
- **US5 (Phase 8)**: Depends on US1; independent of US2–US4
- **US6 (Phase 9)**: Depends on US1 and reuses the portal views from US5 (T100, T103)
- **US7 (Phase 10)**: Depends on US1 (`CreateRequest`) and the rate limiter T101 from US5
- **Integrations (Phase 11)**: Depends on the stories whose operations it exposes (US2 for participants/queue, US4 for escalate)
- **Polish (Phase 12)**: Depends on all desired stories

### Within Each User Story

- Tests first, and they must fail before implementation
- Models before services, services before routes, routes before templates and JS
- Commit after each task or logical group

### Parallel Opportunities

- Setup: T002, T003, T005–T008 in parallel after T001
- Foundational: models T010–T016 in parallel; T024, T025, T029, T030, T032, T034–T039 in parallel once T021/T026/T027 exist
- After US1: US2, US3 and US5 can proceed in parallel by different developers
- Locale tasks touch one file; do them sequentially or merge carefully

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Unit tests TestDeskHTMLToMarkdown in services/servicedesk/htmlmd_test.go"
Task: "Unit tests TestNewServiceDeskPolicy in modules/egress/policies_test.go"
Task: "Unit test TestDeskRemoteImages in services/servicedesk/images_test.go"
Task: "Integration test TestServiceDeskEmailIntake in tests/integration/service_desk_intake_test.go"

# Independent building blocks together:
Task: "HTML→markdown converter in services/servicedesk/htmlmd.go"
Task: "Participant extraction in services/servicedesk/addresses.go"
Task: "WithDenyNonPublic and NewServiceDeskPolicy in modules/egress/"
Task: "Acknowledgement template templates/mail/desk/ack.tmpl"
```

## Parallel Example: Foundational

```bash
Task: "Desk model in models/servicedesk/desk.go"
Task: "Request model in models/servicedesk/request.go"
Task: "Participant model in models/servicedesk/participant.go"
Task: "Message model in models/servicedesk/message.go"
Task: "Escalation models in models/servicedesk/escalation.go"
Task: "PortalToken model in models/servicedesk/portal_token.go"
```

---

## Implementation Strategy

### MVP First

1. Complete Phase 1: Setup and Phase 2: Foundational (visibility before any request exists)
2. Complete Phase 3: US8 (enable a desk)
3. Complete Phase 4: US1 (email intake and acknowledgement)
4. **STOP and VALIDATE**: quickstart #1–#3 and `TestServiceDeskVisibility`
5. Complete Phase 5: US2 to reach the minimum viable desk the spec describes (intake + answering with internal notes)

### Incremental Delivery

1. Setup + Foundational → no-leak foundation
2. US8 + US1 → requests arrive (first demo)
3. US2 → agents answer (MVP desk)
4. US3 → threading (Nordpeak's ask)
5. US4 → escalation (Halvard's ask)
6. US5 + US6 → portal and My requests (Quayside's ask)
7. US7 → web form (OpenCairn)
8. Integrations → API, webhooks, counters

### Parallel Team Strategy

1. Team completes Setup + Foundational + US8 + US1 together
2. Then: Developer A on US2 → US4, Developer B on US3, Developer C on US5 → US6 → US7
3. Integrations and Polish at the end

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps the task to its user story for traceability
- Desk requests must stay invisible to non-agents on every surface; any new surface gets a case in `TestServiceDeskVisibility`
- Only `options/locale/locale_en-US.json` is edited
- Use Conventional Commits with the `Assisted-by` trailer (`AGENTS.md`)
- Implementation decisions (made without a reviewer, all tasks completed):
  - Migration is `v370` in `modelmigration/v29`, not `v343`, because 343–369 were already taken
  - No fixtures were added (T019): the fixture files forbid new test data, so tests create desks and requests themselves
  - `CanDoerReadIssue(ctx, perm, issue)` takes the doer's permission, not the doer; the permission already carries the doer
  - Image notes and the skipped-attachments note are stored in the issue content, so they stay in English and need no locale keys (T069)
  - Image download failures also use the reasons `unreachable` and `storage failed`
  - Email replies by agents through their personal reply address become internal notes on desk requests; public replies go through the composer or the API
  - The desk notifier is always registered and checks `[service_desk] ENABLED` per event, so cleanup on delete still runs after the desk is turned off
  - `PATCH /repos/{owner}/{repo}/desk` works on a disabled desk for repo admins so `{"enabled": true}` can turn it on; `GET` returns 404 while it is disabled
  - "My requests" is linked from the top navbar instead of `templates/user/dashboard/navbar.tmpl`, which only shows tabs for organizations (T110)
  - Escalation targets are added by typing `owner/repo`; portal and web form uploads use a plain file input
  - `make swagger-check` only reports the regenerated spec as uncommitted; `make swagger-validate` passes
  - Docs companion (T129): `[service_desk] ENABLED` and `PORTAL_LINK_LIFETIME`, the `delete_expired_desk_portal_tokens` cron task, and the proxy residual risk are documented in `custom/conf/app.example.ini`, ready to copy to the config cheat sheet and admin guide
  - Visibility (T128): `TestServiceDeskVisibility` now covers web and API notifications for non-agent watchers; portal and My requests have their non-participant cases in `TestServiceDeskPortal` and `TestServiceDeskAccountLink`; webhooks only reach repository webhooks, which admins configure

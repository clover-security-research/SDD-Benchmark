---

description: "Task list for Service Desk implementation"
---

# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. plan.md (Technical Context → Testing, Constitution Check) and quickstart.md (Automated checks) require unit tests for parsers and filters, one integration test per story (`tests/integration/service_desk_*_test.go`), a migration test and one Playwright file `tests/e2e/service-desk.test.ts`. Keep them few and fast (integration < 2s, e2e < 4s each; see `docs/testing.md`).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Decisions made while generating tasks** (no one was available to ask):

- User Story 8 (P1) is scheduled as the first story phase, before Stories 1–3, because spec.md says it is "required for any of the other stories to be usable" and plan.md puts it in the foundation.
- Quick actions `/close`, `/reopen`, `/label`, `/assign` belong to Story 2 (spec Story 2.5); `/escalate` belongs to Story 4 (spec Story 4.5), not to the later "integrations" phase suggested by plan.md, so each story is complete on its own.
- Agent email replies through the existing per-user reply token (FR-017 exception) belong to Story 3 (threading).
- REST API endpoints, the `service_desk_request` webhook event and metrics (FR-037–FR-039) are cross-cutting and get their own phase after the stories, as plan.md "Implementation phases" step 4 describes.
- Escalation-target management (settings UI and permission rule) belongs to Story 8 (spec Story 8.3/8.4); escalating to a target belongs to Story 4.
- Escalation targets are managed in a new file `services/servicedesk/targets.go` instead of `desk.go` to keep files focused; everything else follows plan.md's file layout.

**Decisions made during implementation** (no one was available to ask):

- Audit action IDs use the existing `repository:` family (`repository:service_desk:enable`, …) instead of `repo:service_desk:*` from research R16, to match the other repository audit actions in `models/audit/action.go`.
- The rate-limit key column is named `limit_key` instead of `key`, because `key` is a reserved word in MySQL; the model field stays `Key`.
- Model types use short names inside `models/servicedesk` (`Desk`, `Request`, `Participant`, …) to avoid stutter; table names follow data-model.md (`service_desk`, `service_desk_request`, …).
- Service Desk access below Write counts as no access, so public, anonymous and org-public read floors never grant it; a desk agent is anyone with Service Desk Write or Issues Write (or site admin).
- `IssuesOptions` and the issue indexer hide desk requests by default; callers opt in with `DeskAgentRepoIDs` (or `AllDeskRequests`/admin doer), so any list that is not updated fails closed. Milestone pages and the subscriptions list keep the default and show no desk requests.
- Desk agents without Issues permission reach desk requests through the normal issue routes: `repo.DeskRequestAccess`/`DeskCommentAccess` return 404 for non-agents and grant Issues Write only when every addressed issue is a desk request. The REST API does not widen the generic `/issues` endpoints for Service-Desk-only agents (the dedicated `/service_desk` endpoints cover them), to avoid leaking non-desk issues through same-repo dependencies.
- Repository issue counters (`num_issues`) still include desk requests; only counts, never titles or content, are exposed.
- Disabling a desk keeps the Service Desk repository unit so agent team permissions survive a re-enable. Removing an agent team unlinks the repository from the team, or sets the team's Service Desk unit to None when the team covers all repositories.
- Escalation rows of a deleted target issue are kept so the request still shows the last known title and state; rows are deleted only with the request issue.
- Placeholders, quick-action failure notes and mirrored escalation notes stored in issue content are English, as content is stored once for all viewers.
- Quick-action command lines stay in the comment text (research R12); the web UI reports failures as a flash message, API and email replies as an agent-only internal note (plus the `X-Gitea-Quick-Action-Errors` header for the API).
- The portal lists and opens only requests of enabled desks; replies from the portal and My requests are added like email replies (posted by the desk bot, attributed to the address) and never run quick actions.
- Portal content links to attachments are rewritten to the portal/My requests attachment routes, which only serve attachments of the request body and its public comments; external images are blocked unless the visitor chooses "Show external images".
- The web form, when submitted by a signed-in user, always uses the account's primary email and display name; anonymous submissions are posted by the desk bot.
- Captcha page data moved into `context.SetCaptchaData` so the sign-in, sign-up and web form pages share it.
- A daily `cleanup_service_desk` cron task (enabled by default) purges used or expired portal tokens and old rate-limit rows.
- T115: the documentation lives in the separate Gitea docs repository and cannot be pushed from here; the `[service_desk]` options are documented in `custom/conf/app.example.ini` and the user-facing behaviour in spec.md/quickstart.md is the source for the companion docs PR.
- The e2e instance enables `[service_desk] ENABLED = true` in `tools/test-e2e.sh`, because every desk route is 404 while the instance switch is off.
- T118: `make swagger-check` diffs against the last commit, so it reports the regenerated swagger files as changed until the work is committed; `make generate-swagger` itself runs without warnings. Lint, migration and formatting targets pass.
- T094's test lives in `tests/integration/service_desk_my_requests_test.go`, matching the other `service_desk_*_test.go` names.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Gitea monolith at the repository root (plan.md → Project Structure): `modules/`, `models/`, `modelmigration/`, `services/`, `routers/`, `templates/`, `web_src/js/`, `options/locale/`, `tests/`. New Go files carry a 2026 copyright header; run `make fmt` after Go edits.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and package scaffolding shared by every story

- [X] T001 [P] Create `[service_desk]` settings (ENABLED=false, IMAGE_MAX_COUNT=20, IMAGE_MAX_SIZE=5 * 1024 * 1024, IMAGE_TIMEOUT=10s, PORTAL_LINK_LIFETIME=168h, ACK_PER_ADDRESS_PER_HOUR=5, PORTAL_LINKS_PER_ADDRESS_PER_HOUR=5, PORTAL_LINKS_PER_IP_PER_HOUR=20, FORM_SUBMISSIONS_PER_IP_PER_HOUR=10) per contracts/webhooks-config.md in modules/setting/service_desk.go and call `loadServiceDeskFrom(cfg)` from the loader list in modules/setting/setting.go
- [X] T002 [P] Document the `[service_desk]` section with defaults in custom/conf/app.example.ini
- [X] T003 [P] Create package `models/servicedesk` with `main_test.go` (unittest.MainTest) and package `services/servicedesk` with `main_test.go` in models/servicedesk/main_test.go and services/servicedesk/main_test.go

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Unit type, schema, models, visibility helpers, address tokens and rate limiter used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Permission unit

- [X] T004 Add `TypeServiceDesk = 11` (`repo.service_desk`, max access Write) to the unit list, `AllRepoUnitTypes` and the units map, not to default units, in models/unit/unit.go (contracts/webhooks-config.md "Repository unit")
- [X] T005 Exclude `TypeServiceDesk` from the anonymous, everyone, public and org-public `minAccessMode` floors in `GetIndividualUserRepoPermission` so it is granted only by team units, collaborator mode, repo admin/owner and site admin (research R2) in models/perm/access/repo_permission.go
- [X] T006 Add `TestServiceDeskUnitPermission` (public repo: anonymous/signed-in non-member get no Service Desk access; team with only Service Desk=Write gets it without code access) in models/perm/access/repo_permission_test.go

### Schema and models

- [X] T007 [P] Add `IsDeskRequest` per data-model.md `issue.is_desk_request` to the Issue struct in models/issues/issue.go
- [X] T008 [P] Add `IsInternal` per data-model.md `comment.is_internal` to the Comment struct and to `CreateCommentOptions` in models/issues/comment.go
- [X] T009 [P] Create `ServiceDesk` model with fields data-model.md `ServiceDesk.id`, `ServiceDesk.repo_id`, `ServiceDesk.owner_id`, `ServiceDesk.is_enabled`, `ServiceDesk.ack_text`, `ServiceDesk.web_form_enabled`, `ServiceDesk.remote_images_enabled`, `ServiceDesk.bot_id`, `ServiceDesk.created_unix`, `ServiceDesk.updated_unix`, plus `GetByRepoID`, `GetEnabledByRepoID`, `ListByOwnerID` in models/servicedesk/desk.go
- [X] T010 [P] Create `ServiceDeskRequest` model with fields data-model.md `ServiceDeskRequest.id`, `ServiceDeskRequest.issue_id`, `ServiceDeskRequest.desk_id`, `ServiceDeskRequest.source`, `ServiceDeskRequest.reply_secret`, `ServiceDeskRequest.last_public_by_agent`, `ServiceDeskRequest.customer_replied_while_closed`, `ServiceDeskRequest.customer_reopen_count`, `ServiceDeskRequest.first_response_unix`, `ServiceDeskRequest.last_activity_unix`, `ServiceDeskRequest.created_unix`, source enum constants, `GetByIssueID`, `GetByID` in models/servicedesk/request.go
- [X] T011 [P] Create `ServiceDeskParticipant` model with fields data-model.md `ServiceDeskParticipant.id`, `ServiceDeskParticipant.request_id`, `ServiceDeskParticipant.email`, `ServiceDeskParticipant.name`, `ServiceDeskParticipant.role`, `ServiceDeskParticipant.added_via`, `ServiceDeskParticipant.added_by_message_id`, `ServiceDeskParticipant.added_by_user_id`, `ServiceDeskParticipant.user_id`, `ServiceDeskParticipant.created_unix`, role/added_via enum constants, email normalisation (lowercase, trim) on insert, `ListByRequest`, `GetByRequestAndEmail`, `ListRequestIDsByEmails` in models/servicedesk/participant.go
- [X] T012 [P] Create `ServiceDeskMessage` model with fields data-model.md `ServiceDeskMessage.id`, `ServiceDeskMessage.request_id`, `ServiceDeskMessage.comment_id`, `ServiceDeskMessage.from_email`, `ServiceDeskMessage.from_name`, `ServiceDeskMessage.channel`, `ServiceDeskMessage.mail_message_id`, `ServiceDeskMessage.skipped_attachments`, `ServiceDeskMessage.created_unix`, channel enum constants, `ExistsByMailMessageID`, `GetByCommentID` in models/servicedesk/message.go
- [X] T013 [P] Create `ServiceDeskEscalationTarget` model with fields data-model.md `ServiceDeskEscalationTarget.id`, `ServiceDeskEscalationTarget.desk_id`, `ServiceDeskEscalationTarget.target_repo_id`, `ServiceDeskEscalationTarget.added_by`, `ServiceDeskEscalationTarget.created_unix`, plus `ListByDesk`, `IsTarget` in models/servicedesk/escalation_target.go
- [X] T014 [P] Create `ServiceDeskEscalation` model with fields data-model.md `ServiceDeskEscalation.id`, `ServiceDeskEscalation.request_issue_id`, `ServiceDeskEscalation.target_issue_id`, `ServiceDeskEscalation.escalated_by`, `ServiceDeskEscalation.last_title`, `ServiceDeskEscalation.last_is_closed`, `ServiceDeskEscalation.created_unix`, plus `ListByRequestIssue`, `ListByTargetIssue` in models/servicedesk/escalation.go
- [X] T015 [P] Create `ServiceDeskPortalToken` model with fields data-model.md `ServiceDeskPortalToken.id`, `ServiceDeskPortalToken.token_hash`, `ServiceDeskPortalToken.email`, `ServiceDeskPortalToken.expires_unix`, `ServiceDeskPortalToken.used_unix`, `ServiceDeskPortalToken.created_unix`, plus `Consume` as conditional `UPDATE … WHERE used_unix = 0 AND expires_unix > now` and `DeleteExpiredOrUsed` in models/servicedesk/portal_token.go
- [X] T016 [P] Create `ServiceDeskRateLimit` model with fields data-model.md `ServiceDeskRateLimit.id`, `ServiceDeskRateLimit.key`, `ServiceDeskRateLimit.window_start`, `ServiceDeskRateLimit.count`, plus `Allow(ctx, key, limit)` using the conditional increment of research R9 inside `db.WithTx` and `DeleteExpired` in models/servicedesk/rate_limit.go
- [X] T017 Register all eight models with `db.RegisterModel` and add cascade helper `DeleteByIssueID` (request, participants, messages, escalations of a request issue) in models/servicedesk/servicedesk.go
- [X] T018 Write migration "Add service desk tables and columns" creating the eight tables and adding data-model.md `issue.is_desk_request` and `comment.is_internal` with the indexes of data-model.md (UNIQUE `ServiceDesk.repo_id`, UNIQUE (`ServiceDeskParticipant.request_id`, `ServiceDeskParticipant.email`), UNIQUE (`ServiceDeskEscalationTarget.desk_id`, `ServiceDeskEscalationTarget.target_repo_id`), UNIQUE `ServiceDeskPortalToken.token_hash`, UNIQUE `ServiceDeskRateLimit.key`) using frozen struct copies in modelmigration/v29/v370.go and append `newMigration(370, …)` in modelmigration/migrations.go
- [X] T019 Add migration test checking new tables and columns exist and default to false in modelmigration/v29/v370_test.go
- [X] T020 [P] Add `IsDeskRequest bool` (`is_desk_request`) to `Issue` in modules/structs/issue.go and `IsInternal bool` (`is_internal`) to `Comment` in modules/structs/issue_comment.go, filled from data-model.md `issue.is_desk_request` and `comment.is_internal` in services/convert/issue.go and services/convert/issue_comment.go

### Visibility helpers

- [X] T021 Add `DeskRequestCond(agentRepoIDs)` (`is_desk_request = false OR repo_id IN (…)`, skipped for site admins) and `InternalCommentCond` (`is_internal = false OR agent`) builders using data-model.md `issue.is_desk_request` and `comment.is_internal`, and add `DeskAgentRepoIDs []int64` / `IsSiteAdmin` fields to `IssuesOptions` applied in `applyConditions` and issue counts, in models/issues/issue_search.go and models/issues/comment_list.go
- [X] T022 Implement `IsAgent(ctx, doer, repo)` (`CanWrite(TypeServiceDesk) || CanWrite(TypeIssues)`, research R2), `AgentRepoIDs(ctx, doer)`, `CanSeeIssue(ctx, doer, issue)` and `CanSeeComment(ctx, doer, issue, comment)` per data-model.md "Visibility rule" in services/servicedesk/access.go
- [X] T023 [P] Add `IsDeskRequest` to `IndexerData` and `DeskAgentRepoIDs` to `SearchOptions`, filter desk requests in the bleve, elasticsearch, meilisearch and db backends and bump each backend's index version in modules/indexer/issues/internal/model.go, modules/indexer/issues/bleve/bleve.go, modules/indexer/issues/elasticsearch/elasticsearch.go, modules/indexer/issues/meilisearch/meilisearch.go, modules/indexer/issues/db/db.go and modules/indexer/issues/util.go

### Addresses and Message-IDs

- [X] T024 Implement desk token `desk-<owner>-<repo>`, reply token `deskr-<base36 id>-<secret>` with data-model.md `ServiceDeskRequest.reply_secret` generation (16 random bytes, lowercase base32) and constant-time comparison, `DeskAddress(repo)`, `ReplyAddress(req)`, Message-ID build/parse `<desk/<id>/<secret>/<kind>/<nanos>@AppDomain>`, and desk token resolution over every hyphen split following user and repo redirects (zero or several enabled desks → no match) per contracts/email.md in services/servicedesk/address.go
- [X] T025 Add table-driven unit tests for token build/parse, hyphenated owner/repo resolution, wrong-secret rejection and Message-ID parsing in services/servicedesk/address_test.go

### Routing

- [X] T026 Add `[service_desk] ENABLED` gate middleware returning 404 and empty route groups for `/{owner}/{repo}/desk`, `/{owner}/{repo}/settings/service_desk`, `/-/service-desk/…` and `/user/requests` per contracts/web-routes.md in routers/web/web.go

**Checkpoint**: Foundation ready — `make fmt`, `go test ./models/perm/access/ ./services/servicedesk/...` and `make test-migration` pass

---

## Phase 3: User Story 8 - A desk admin sets up and controls the desk (Priority: P1)

**Goal**: Repository admins enable/disable a desk, see its addresses, pick agent teams, edit the acknowledgement, toggle web form and remote images, manage escalation targets; every change is audited.

**Independent Test**: Enable a desk, pick an agent team with only the Service Desk permission, edit the acknowledgement, and verify the desk address is shown, team members can reach the queue route, and each change is in the audit log; with the instance switch off everything is 404.

### Tests for User Story 8

- [X] T027 [P] [US8] Integration test `TestServiceDeskSettings` (enable shows desk and form address; collision with an existing desk refused; agent team gets Service Desk unit; audit rows for enable, team, web form, remote images, targets; non-org-owner admin can only add targets they administer; instance off → 404) in tests/integration/service_desk_settings_test.go

### Implementation for User Story 8

- [X] T028 [P] [US8] Add audit actions `repo:service_desk:enable|disable|agent_team_add|agent_team_remove|web_form|remote_images|escalation_target_add|escalation_target_remove` (research R16) in models/audit/action.go
- [X] T029 [US8] Implement desk bot lazy creation per data-model.md Desk bot (`user.type = UserTypeBot`, `prohibit_login`, name `<owner>-service-desk` with numeric suffix if taken, no notifications, no memberships) and store it in data-model.md `ServiceDesk.bot_id` in services/servicedesk/bot.go
- [X] T030 [US8] Implement `EnableDesk` (validates instance switch, Issues unit enabled and no address collision via `address.go`; adds `TypeServiceDesk` repo unit; creates bot), `DisableDesk`, `UpdateSettings` for data-model.md `ServiceDesk.is_enabled`, `ServiceDesk.ack_text` (narrowing: trim surrounding whitespace before the length check), `ServiceDesk.web_form_enabled`, `ServiceDesk.remote_images_enabled`, and `SetAgentTeams` (team-repo link + team unit Service Desk=Write), each recording its audit action, in services/servicedesk/desk.go
- [X] T031 [US8] Implement `AddEscalationTarget` / `RemoveEscalationTarget` enforcing data-model.md `ServiceDeskEscalationTarget.target_repo_id` and `ServiceDeskEscalationTarget.added_by` rules (same owner, not the desk repo, Issues enabled, not archived; org owner any repo, otherwise admin of target) with audit records in services/servicedesk/targets.go
- [X] T032 [US8] Implement GET/POST settings handlers and escalation target add/delete handlers (repo admin) in routers/web/repo/setting/service_desk.go and register them in routers/web/web.go
- [X] T033 [P] [US8] Create settings page (enable toggle, desk address, web form URL, ack text, web form and remote image toggles, agent team picker, escalation target list with add/remove) in templates/repo/settings/service_desk.tmpl and add the navbar entry (only when instance switch on) in templates/repo/settings/navbar.tmpl
- [X] T034 [P] [US8] Add settings, unit and audit strings (`repo.service_desk`, `repo.settings.service_desk.*`, unit name/description) in options/locale/locale_en-US.json

**Checkpoint**: Desks can be configured; nothing yet arrives in them

---

## Phase 4: User Story 1 - A customer emails support and gets a request (Priority: P1) 🎯 MVP

**Goal**: Email to a desk address creates a desk request with attachments and images stored locally, acknowledgements go to reporter and Cc, agents are notified, and non-agents cannot see the request on any surface.

**Independent Test**: Enable a desk, send an email with a Cc recipient, an attachment and an inline image to the desk address, and verify the request appears for agents only with content, attachment and image stored, and that both addresses receive the acknowledgement.

### Tests for User Story 1

- [X] T035 [P] [US1] Unit tests for HTML→Markdown (paragraphs, links, lists, quotes, code, tables, `cid:` and remote `<img>` hooks) in services/servicedesk/htmltomd/htmltomd_test.go
- [X] T036 [P] [US1] Extend auto-reply tests (Precedence bulk/list/junk, `multipart/report`, empty Return-Path, mailer-daemon/postmaster, sender is an incoming/desk address) in services/mailer/incoming/incoming_test.go
- [X] T037 [P] [US1] Unit test for image worker against an `httptest` server on loopback (refused as "not allowed"), non-image ("not an image"), oversize ("too large"), HTTP 404 ("HTTP 404"), count limit, and placeholder never containing the response body, in services/servicedesk/images_test.go
- [X] T038 [P] [US1] Integration test `TestServiceDeskIntake` building on tests/integration/incoming_email_test.go (new request with title/body/reporter/Cc participants/attachment/inline image, ack to both addresses without submitted content, empty-subject title fallback, auto-reply dropped, duplicate Message-ID ignored, disabled desk ignores mail) in tests/integration/service_desk_intake_test.go
- [X] T039 [P] [US1] Integration test `TestServiceDeskVisibility` covering FR-024 surfaces for anonymous and non-agent users on a public desk repo (issue list, issue page, API issue get/list/search, `/issues` dashboard search, repo and org RSS/Atom, dashboard feed, cross-reference from another repo, attachment URL, notifications) asserting 404/absence and no participant email addresses, in tests/integration/service_desk_visibility_test.go

### Implementation for User Story 1

- [X] T040 [P] [US1] Implement HTML→Markdown converter on `golang.org/x/net/html` with an image callback for rewriting `<img>` (research R5) in services/servicedesk/htmltomd/htmltomd.go
- [X] T041 [US1] Extend `isAutomaticReply` with the FR-013 conditions of contracts/email.md, recognise `desk-`/`deskr-` tokens before user-token decoding, extend `searchTokenInHeaders` to `Cc` (user tokens keep priority) and hand the envelope to `servicedesk.HandleIncoming` in services/mailer/incoming/incoming.go
- [X] T042 [US1] Implement `HandleIncoming` / `CreateRequest` for new requests in one `db.WithTx`: issue with data-model.md `issue.is_desk_request` = true posted by the desk bot, title fallback (first body line truncated to 255 runes, else "(no subject)"), data-model.md `ServiceDeskRequest.source` = email, `ServiceDeskRequest.reply_secret`, `ServiceDeskRequest.last_activity_unix`; reporter and Cc participants with data-model.md `ServiceDeskParticipant.role`, `ServiceDeskParticipant.added_via` = intake, excluding desk/incoming addresses (data-model.md `ServiceDeskParticipant.email`); origin row with data-model.md `ServiceDeskMessage.from_email`, `ServiceDeskMessage.from_name`, `ServiceDeskMessage.channel`, `ServiceDeskMessage.mail_message_id` (skip if already stored), attachments and inlines via the attachment uploader with skipped files recorded in data-model.md `ServiceDeskMessage.skipped_attachments` and listed in the body, `cid:` rewrite, and the debug intake log of research R15, in services/servicedesk/intake.go
- [X] T043 [US1] Implement remote image handling: placeholder markers at intake, unique queue `service_desk_images` with one job per message when data-model.md `ServiceDesk.remote_images_enabled` is true, fetch with `egress.NewSecurityPolicy("service-desk-image")` transport, http/https only, `IMAGE_TIMEOUT`, `IMAGE_MAX_SIZE + 1` read limit, `typesniffer` image check, `IMAGE_MAX_COUNT`, store as attachment and rewrite the marker, failure text `[image not retrieved: <url> (<reason>)]` (research R7) in services/servicedesk/images.go
- [X] T044 [P] [US1] Add a `RenderContext` option that turns external `<img>` into links and enable it for desk request issue and comment content in modules/markup/render.go and modules/markup/html.go
- [X] T045 [US1] Implement acknowledgement mail (contracts/email.md `ack`: From display name = repo name, Reply-To = reply address, root Message-ID, `Auto-Submitted: auto-replied`, only number + data-model.md `ServiceDesk.ack_text` + portal link) rate limited by `ack:<email>` via data-model.md `ServiceDeskRateLimit.key` in services/servicedesk/mail.go
- [X] T046 [P] [US1] Create ack mail template and devtest data in templates/mail/servicedesk/ack.tmpl and templates/mail/servicedesk/ack.devtest.yml
- [X] T047 [US1] Restrict issue notification recipients (mail and UI) for desk requests to agents of the desk who watch or participate (FR-025) in services/mailer/mail_issue.go, services/uinotification/notify.go and models/activities/notification_list.go
- [X] T048 [US1] Skip `action` rows for desk requests in `NewIssue`, `IssueChangeStatus` and `CreateIssueComment` so feeds, RSS/Atom and dashboards never show them in services/feed/notifier.go
- [X] T049 [US1] Apply `DeskAgentRepoIDs` from `servicedesk.AgentRepoIDs` to issue lists, counts and indexer search in web and API handlers in routers/web/repo/issue_list.go, routers/web/user/home.go, routers/api/v1/repo/issue.go and services/indexer issue data (`IsDeskRequest` when indexing) in modules/indexer/issues/util.go
- [X] T050 [US1] Return 404 for desk requests to non-agents on single-issue access (web issue view, API issue get, timeline, reactions, attachments, content history) via `servicedesk.CanSeeIssue` in routers/web/repo/issue_view.go, routers/web/repo/attachment.go, routers/web/repo/issue_content_history.go, routers/api/v1/repo/issue.go and routers/api/v1/repo/issue_reaction.go
- [X] T051 [US1] Drop cross-reference comments whose referenced issue is a desk request the viewer cannot see in `FilterReadableComments` in services/issue/comments.go
- [X] T052 [US1] Delete desk rows via `servicedesk.DeleteByIssueID` when an issue is deleted, in services/issue/issue.go (`DeleteIssue`)
- [X] T053 [P] [US1] Add intake, placeholder and ack strings in options/locale/locale_en-US.json

**Checkpoint**: Email creates requests visible to agents only; acknowledgements sent

---

## Phase 5: User Story 2 - An agent works a request from the desk queue (Priority: P1)

**Goal**: Agents use a filtered queue, see the request header, post public replies (emailed with public quote) and internal notes (never shown or sent to customers), change state (state mail), use quick actions, and Service-Desk-only agents have no code access.

**Independent Test**: With a request present, as an agent filter the queue, assign, post one internal note and one public reply, and verify reporter and Cc receive only the public reply and the internal note is invisible to non-agents.

### Tests for User Story 2

- [X] T054 [P] [US2] Unit test for quick-action line parsing (only own-line commands, arguments, unknown commands ignored) in services/servicedesk/quickaction_test.go
- [X] T055 [P] [US2] Integration test `TestServiceDeskAgent` (queue filters; Service-Desk-only agent can view request but `/src`, `/pulls` are 404; public reply mails reporter and Cc with latest earlier public message quoted, not the internal note; internal note sends no customer mail and is hidden from non-agents in web, API comments, timeline and attachments; close/reopen sends state mail; non-agent title edit refused; `/label` and `/assign` applied, failing action flashed) in tests/integration/service_desk_agent_test.go
- [X] T056 [P] [US2] E2E test: agent opens queue, posts an internal note and a public reply via the Public reply / Internal note toggle, sees the internal badge, in tests/e2e/service-desk.test.ts

### Implementation for User Story 2

- [X] T057 [US2] Implement queue query with filters unassigned, assigned_to_me, waiting_on_customer (data-model.md `ServiceDeskRequest.last_public_by_agent`), escalated (exists in `service_desk_escalation`), customer_replied (data-model.md `ServiceDeskRequest.customer_replied_while_closed`), state, sorting by data-model.md `ServiceDeskRequest.last_activity_unix`, with pagination in models/servicedesk/request.go
- [X] T058 [US2] Implement queue handler `GET /{owner}/{repo}/desk` (desk agent, reporter, last activity, assignee, labels) in routers/web/repo/servicedesk.go and register it in routers/web/web.go
- [X] T059 [P] [US2] Create queue template with filter menu in templates/repo/servicedesk/queue.tmpl and add the **Service Desk** tab for agents when the desk is enabled in templates/repo/header.tmpl
- [X] T060 [US2] Allow desk agents without Issues read to open desk requests and comment on them (issue view, comment, assign, label, state routes), denying them non-desk issues and other units, in routers/web/repo/issue_view.go, routers/web/repo/issue_comment.go and the issue route group middleware in routers/web/web.go
- [X] T061 [US2] Prepare request header view model (reporter name/address, Cc participants, source per data-model.md `ServiceDeskRequest.source`, "via email" attribution from data-model.md `ServiceDeskMessage.from_name`/`ServiceDeskMessage.from_email`) for desk requests in routers/web/repo/servicedesk.go and render it in templates/repo/servicedesk/request_header.tmpl included from templates/repo/issue/view_content.tmpl
- [X] T062 [US2] Add `is_internal` to the web comment form, accepted only on desk requests from agents, storing data-model.md `comment.is_internal`, in routers/web/repo/issue_comment.go and services/issue/comments.go (`CreateIssueComment` option)
- [X] T063 [P] [US2] Add Public reply / Internal note toggle to the comment form and an internal badge on internal comments in templates/repo/issue/view_content.tmpl and templates/repo/issue/view_content/comments.tmpl, with toggle behaviour in web_src/js/features/repo-service-desk.ts registered in web_src/js/index.ts
- [X] T064 [US2] Filter internal comments for non-agents in comment loading for issue view, API comment list/get, timeline and comment attachments using `InternalCommentCond` and `CanSeeComment` in routers/web/repo/issue_view.go, routers/api/v1/repo/issue_comment.go and routers/web/repo/attachment.go
- [X] T065 [US2] Implement desk notifier (`CreateIssueComment`, `IssueChangeStatus`) updating data-model.md `ServiceDeskRequest.last_public_by_agent`, `ServiceDeskRequest.first_response_unix`, `ServiceDeskRequest.last_activity_unix`, clearing `ServiceDeskRequest.customer_replied_while_closed` on agent reply/reopen, and triggering reply and state mails; register it in services/servicedesk/notifier.go
- [X] T066 [US2] Implement `reply` mail (quotes most recent earlier comment with data-model.md `comment.is_internal` = false, else the original body) and `state` mail (`Auto-Submitted: auto-generated`) to all participants, per contracts/email.md, in services/servicedesk/mail.go
- [X] T067 [P] [US2] Create reply and state mail templates and devtest data in templates/mail/servicedesk/reply.tmpl, templates/mail/servicedesk/reply.devtest.yml, templates/mail/servicedesk/state.tmpl and templates/mail/servicedesk/state.devtest.yml
- [X] T068 [US2] Implement quick actions `/close`, `/reopen`, `/label <name>`, `/assign @user` on desk requests, run after save as the author through normal service functions, only for agent comments from web UI/API/authenticated email; return failures for flash and as internal note (research R12) in services/servicedesk/quickaction.go and call it from routers/web/repo/issue_comment.go
- [X] T069 [US2] Restrict title edits of desk requests to agents (FR-035) in routers/web/repo/issue.go (`UpdateIssueTitle`) and routers/api/v1/repo/issue.go (`EditIssue`)
- [X] T070 [P] [US2] Add queue, header, reply/note, quick-action and mail strings in options/locale/locale_en-US.json

**Checkpoint**: Agents can answer customers from Gitea; internal notes stay internal

---

## Phase 6: User Story 3 - The customer and colleagues continue the conversation by email (Priority: P1)

**Goal**: Replies to request reply addresses and trusted thread headers land on the original request; new senders become Cc participants; guessed addresses are rejected; closed requests get flagged; agents can manage participants and reply by email.

**Independent Test**: Reply to a desk email from the reporter, then from a new address after forwarding, then send a new email with a desk Message-ID in `In-Reply-To` to the plain desk address; all land on the original request, the new address becomes Cc; a wrong-secret reply address adds nothing.

### Tests for User Story 3

- [X] T071 [P] [US3] Integration test `TestServiceDeskThreading` (reply address → public comment; forwarded reply adds Cc with `added_via = thread`; plain desk address with trusted `In-Reply-To` threads, untrusted or other-desk Message-ID creates a new request; wrong secret adds nothing; closed request stays closed and is flagged customer_replied; disabled desk or deleted request rejects reply address; agent user-token reply posts as agent and runs quick actions; agent add/remove participant) in tests/integration/service_desk_thread_test.go

### Implementation for User Story 3

- [X] T072 [US3] Implement `AddMessageToRequest` in one `db.WithTx`: resolve `deskr-` token (desk enabled, request exists, secret matches) or trusted thread header of the same desk, post a public comment as the bot with an origin row (data-model.md `ServiceDeskMessage.comment_id`, `ServiceDeskMessage.mail_message_id` duplicate check), add unknown senders as Cc with data-model.md `ServiceDeskParticipant.added_via` = thread and `ServiceDeskParticipant.added_by_message_id`, set data-model.md `ServiceDeskRequest.last_public_by_agent` = false, and for closed requests set `ServiceDeskRequest.customer_replied_while_closed` and increment `ServiceDeskRequest.customer_reopen_count`, in services/servicedesk/intake.go
- [X] T073 [US3] Route user-token replies on desk requests from agents to a public agent comment with quick actions (FR-017 exception) and ignore them from non-agents in services/mailer/incoming/incoming_handler.go
- [X] T074 [US3] Set `In-Reply-To`/`References` on all desk mails to the request root Message-ID plus the incoming Message-ID that started the thread (contracts/email.md) in services/servicedesk/mail.go
- [X] T075 [US3] Implement agent participant add/remove (reject desk/incoming addresses and removing the reporter; record data-model.md `ServiceDeskParticipant.added_by_user_id` with `ServiceDeskParticipant.added_via` = agent) in services/servicedesk/participants.go
- [X] T076 [US3] Add participant add/delete handlers `POST /{owner}/{repo}/desk/requests/{index}/participants[/delete]` in routers/web/repo/servicedesk.go and register them in routers/web/web.go
- [X] T077 [P] [US3] Create participants panel (list, "added by message …" link, add/remove forms) in templates/repo/servicedesk/participants.tmpl included from templates/repo/issue/view_content.tmpl, and the "customer replied" marker in templates/repo/servicedesk/queue.tmpl
- [X] T078 [P] [US3] Add threading and participant strings in options/locale/locale_en-US.json

**Checkpoint**: MVP complete (US8 + US1 + US2 + US3) — desk replaces a shared mailbox

---

## Phase 7: User Story 4 - Escalation to engineering without code access (Priority: P2)

**Goal**: Agents escalate to configured targets only; an issue authored by the desk bot is created without customer contact data; engineering comments and state changes mirror into internal notes.

**Independent Test**: Configure an engineering repo as target, escalate as an agent without access to it, comment on and close the resulting issue as an engineer, and verify the request shows link, state, and internal notes for comment and closure.

### Tests for User Story 4

- [X] T079 [P] [US4] Integration test `TestServiceDeskEscalation` (escalate to configured target as Service-Desk-only agent; target issue authored by bot with title, summary, labels created when missing, back-link, "Escalated by @agent", no participant emails; refused for non-target via UI and quick action; engineer comment and close mirrored as internal notes; deleted target keeps last state; `/escalate` quick action) in tests/integration/service_desk_escalation_test.go
- [X] T080 [P] [US4] Extend the e2e test with escalation through the modal in at most three interactions (open, pick target, confirm) in tests/e2e/service-desk.test.ts

### Implementation for User Story 4

- [X] T081 [US4] Implement `Escalate(ctx, agent, request, targetRepo, summary)`: refuse unless the target is a current data-model.md `ServiceDeskEscalationTarget.target_repo_id` of the desk, not archived and Issues enabled; create issue as the bot (data-model.md `ServiceDesk.bot_id`) with title, summary, labels (create missing), back-link and escalating agent; insert row with data-model.md `ServiceDeskEscalation.request_issue_id`, `ServiceDeskEscalation.target_issue_id`, `ServiceDeskEscalation.escalated_by`, `ServiceDeskEscalation.last_title`, `ServiceDeskEscalation.last_is_closed`; add internal note on the request; without granting the bot any repository permission (FR-028) in services/servicedesk/escalation.go
- [X] T082 [US4] Implement mirroring notifier for `CreateIssueComment` and `IssueChangeStatus` on escalated target issues: internal note (data-model.md `comment.is_internal`) on each linked request naming the engineer, skip comments by the bot, update data-model.md `ServiceDeskEscalation.last_title` and `ServiceDeskEscalation.last_is_closed`, in services/servicedesk/escalation.go and register it in services/servicedesk/notifier.go
- [X] T083 [US4] Add `/escalate <owner>/<repo>` to quick actions using `Escalate` with the "not a configured escalation target" failure in services/servicedesk/quickaction.go
- [X] T084 [US4] Add escalate handler `POST /{owner}/{repo}/desk/requests/{index}/escalate` and escalation panel data (reference, title, state, falling back to last known values when unreachable) in routers/web/repo/servicedesk.go and register it in routers/web/web.go
- [X] T085 [P] [US4] Create escalate modal (configured target select, summary, confirm) and escalation panel in templates/repo/servicedesk/escalate_modal.tmpl included from templates/repo/servicedesk/request_header.tmpl, with modal behaviour in web_src/js/features/repo-service-desk.ts
- [X] T086 [P] [US4] Add escalation strings in options/locale/locale_en-US.json

**Checkpoint**: Agents escalate without code access and follow engineering in internal notes

---

## Phase 8: User Story 5 - The customer follows requests in the portal (Priority: P2)

**Goal**: Passwordless portal: request a single-use sign-in link, see all own requests across desks with public content only, reply and upload.

**Independent Test**: Request a portal link for an address on two requests in different desks, open it, verify both requests with public content only, post a reply and see it on the request; unknown address gets the same confirmation.

### Tests for User Story 5

- [X] T087 [P] [US5] Integration test `TestServiceDeskPortal` (identical confirmation for known/unknown address, mail only to known; link single use, expired/used page; list across two desks; no internal notes or their attachments; reply with upload added like an email reply; other request id → 404; removed participant loses access; rate limit per address and per IP) in tests/integration/service_desk_portal_test.go

### Implementation for User Story 5

- [X] T088 [US5] Implement portal service: `RequestLink` (rate limits `portal:addr:`/`portal:ip:` via data-model.md `ServiceDeskRateLimit.key`; mail only when the address is a participant; 32 random bytes with SHA-256 stored in data-model.md `ServiceDeskPortalToken.token_hash`, data-model.md `ServiceDeskPortalToken.email`, data-model.md `ServiceDeskPortalToken.expires_unix` from `PORTAL_LINK_LIFETIME`), `ConsumeLink` (conditional update of data-model.md `ServiceDeskPortalToken.used_unix`), session key helpers, `ListRequestsForEmails`, `GetPublicRequestForEmails` (404 unless current participant), and `PortalReply` reusing `AddMessageToRequest` with data-model.md `ServiceDeskMessage.channel` = portal in services/servicedesk/portal.go
- [X] T089 [US5] Implement `portal_link` mail in services/servicedesk/mail.go with templates/mail/servicedesk/portal_link.tmpl and templates/mail/servicedesk/portal_link.devtest.yml
- [X] T090 [US5] Implement portal handlers (sign-in form, login by token, logout, list, view, reply with uploads, attachment download restricted to public messages of the session's requests) in routers/web/servicedesk/portal.go and register `/-/service-desk/portal…` routes in routers/web/web.go
- [X] T091 [P] [US5] Create portal templates (public-only rendering with the external-image option) in templates/servicedesk/portal_login.tmpl, templates/servicedesk/portal_list.tmpl and templates/servicedesk/portal_view.tmpl
- [X] T092 [US5] Add cron task purging expired/used portal tokens and expired rate-limit rows in services/cron/tasks_extended.go
- [X] T093 [P] [US5] Add portal strings in options/locale/locale_en-US.json

**Checkpoint**: Customers see their requests without an account

---

## Phase 9: User Story 6 - Registered customers see requests in their account (Priority: P2)

**Goal**: Requests whose participant address is a verified email of an account show under **My requests**; agents see the reporter's history; email sender is never treated as the account.

**Independent Test**: Mail the desk from a verified email of a Gitea account; the request appears under that account's My requests with public content only, the poster is the desk bot, and agents can list the person's other requests.

### Tests for User Story 6

- [X] T094 [P] [US6] Integration test `TestServiceDeskMyRequests` (linked on intake; listed under `/user/requests` and `GET /api/v1/user/service_desk/requests` public-only; poster is the bot and no quick actions run from `From`-only identity; linked after activating a secondary email; agent reporter history lists other requests only on desks the agent works) in tests/integration/service_desk_myrequests_test.go

### Implementation for User Story 6

- [X] T095 [US6] Set data-model.md `ServiceDeskParticipant.user_id` on participant insert from primary or activated secondary emails, and add `RelinkEmail(ctx, email)` in models/servicedesk/participant.go
- [X] T096 [US6] Call `RelinkEmail` when a user activates, adds as primary or deletes an email in services/user/email.go
- [X] T097 [US6] Implement My requests handler listing requests for all activated emails of the signed-in user and detail views reusing portal views with account authorisation in routers/web/user/requests.go and register `/user/requests` in routers/web/web.go
- [X] T098 [P] [US6] Create My requests page in templates/user/dashboard/requests.tmpl and add the dashboard entry in templates/user/dashboard/navbar.tmpl
- [X] T099 [US6] Implement reporter history handler `GET /{owner}/{repo}/desk/requests/{index}/reporter` limited to desks the agent works in routers/web/repo/servicedesk.go, linked from templates/repo/servicedesk/request_header.tmpl
- [X] T100 [US6] Add `GET /user/service_desk/requests` returning `ServiceDeskPortalRequest` in routers/api/v1/user/service_desk.go, struct in modules/structs/service_desk.go, route in routers/api/v1/api.go
- [X] T101 [P] [US6] Add My requests strings in options/locale/locale_en-US.json

**Checkpoint**: Registered customers see requests in their account

---

## Phase 10: User Story 7 - Visitors open requests through a web form (Priority: P3)

**Goal**: Optional per-desk web form with captcha and rate limit creating requests through the intake rules.

**Independent Test**: Enable the form, submit anonymously with an attachment, verify request (source web form) and acknowledgement; disabled form → 404; exceeding the limit → "try again later".

### Tests for User Story 7

- [X] T102 [P] [US7] Integration test `TestServiceDeskWebForm` (anonymous submission with attachment creates request with source web_form and bot poster plus ack; signed-in submission authored by the user; disabled form or desk → 404; per-IP limit → try again later) in tests/integration/service_desk_form_test.go

### Implementation for User Story 7

- [X] T103 [US7] Implement `SubmitForm` reusing `CreateRequest` with data-model.md `ServiceDeskRequest.source` = web_form, data-model.md `ServiceDeskParticipant.added_via` = web_form, data-model.md `ServiceDeskMessage.channel` = web_form, poster = signed-in user or bot, and `form:ip:` rate limit via data-model.md `ServiceDeskRateLimit.key`, refusing when data-model.md `ServiceDesk.web_form_enabled` or `ServiceDesk.is_enabled` is false, in services/servicedesk/form.go
- [X] T104 [US7] Implement GET/POST form handlers with `context.VerifyCaptcha` and captcha page data in routers/web/servicedesk/form.go and register `/-/service-desk/{owner}/{repo}/new` in routers/web/web.go
- [X] T105 [P] [US7] Create the form template (name, email, subject, description, attachments, captcha) in templates/servicedesk/form.tmpl
- [X] T106 [P] [US7] Add web form strings in options/locale/locale_en-US.json

**Checkpoint**: All user stories functional

---

## Phase 11: Integrations (API, webhooks, metrics)

**Purpose**: FR-037–FR-039 across all stories

- [X] T107 [P] Define `ServiceDesk`, `EditServiceDeskOption`, `ServiceDeskEscalationTarget`, `ServiceDeskRequest`, `ServiceDeskParticipant`, `ServiceDeskEscalation`, `CreateServiceDeskParticipantOption`, `CreateServiceDeskEscalationOption` per contracts/api.md in modules/structs/service_desk.go, and converters in services/convert/service_desk.go
- [X] T108 Implement desk settings, escalation target, request list/get, participant and escalation endpoints per contracts/api.md (404 when off or not allowed, pagination with `X-Total-Count`, desk admin for PATCH, target rules for PUT/DELETE) in routers/api/v1/repo/service_desk.go, routes in routers/api/v1/api.go, swagger options in routers/api/v1/swagger/options.go and responses in routers/api/v1/swagger/repo.go
- [X] T109 Add optional `is_internal` to `CreateIssueCommentOption` (agents on desk requests only, else 422), run quick actions as the token user and return failures in `X-Gitea-Quick-Action-Errors` in modules/structs/issue_comment.go and routers/api/v1/repo/issue_comment.go
- [X] T110 [P] Add `HookEventServiceDeskRequest` (`service_desk_request`) and `ServiceDeskRequestPayload` (created, replied, escalated) in modules/webhook/type.go and modules/structs/hook.go, fire it from services/webhook/notifier.go via servicedesk notifier events, support it in every convertor in services/webhook/ (general, slack, discord, dingtalk, feishu, matrix, msteams, telegram, wechatwork, packagist no-op), and add the checkbox in templates/repo/settings/webhook/settings.tmpl
- [X] T111 [P] Add gauges `gitea_service_desk_requests{desk,source}`, `gitea_service_desk_first_response_seconds_median{desk}`, `gitea_service_desk_escalated{desk}`, `gitea_service_desk_customer_reopened{desk}` computed from data-model.md `ServiceDeskRequest.source`, `ServiceDeskRequest.first_response_unix`, `ServiceDeskRequest.customer_reopen_count` and escalation rows in modules/metrics/collector.go with the query in models/servicedesk/stats.go
- [X] T112 Integration test `TestAPIServiceDesk` (settings get/patch with audit, targets put/delete rules, requests list filters with `X-Total-Count`, participants add/remove 422 cases, escalation 422 for non-target, `is_internal` comment, webhook `service_desk_request` delivered) in tests/integration/api_service_desk_test.go
- [X] T113 Run `make generate-swagger` and include the regenerated templates/swagger/v1-swagger.generated.json and templates/swagger/v1-openapi3.generated.json
- [X] T114 [P] Add webhook event and API-related strings in options/locale/locale_en-US.json

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Verification and documentation across all stories

- [X] T115 [P] Prepare the companion docs PR for the Gitea docs repository (config cheat sheet `[service_desk]`, Service Desk usage page: setup, addresses, portal, web form, escalation) per AGENTS.md and docs/development.md
- [X] T116 Review every FR-024 surface (issue/pull search, dashboards, RSS/Atom, notifications API, reactions, attachments, timeline, cross-references, indexer) against `servicedesk.CanSeeIssue` / `CanSeeComment` and add missing filters in the affected handler files under routers/web/ and routers/api/v1/
- [X] T117 Check issue list queries use the indexed data-model.md `issue.is_desk_request` column without per-row subqueries (plan Performance Goals) in models/issues/issue_search.go
- [X] T118 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-templates`, `make swagger-check` and `make test-migration`; fix causes, no suppressions
- [X] T119 Run all service desk tests (`go test ./services/servicedesk/... ./services/mailer/incoming/... ./models/servicedesk/...`, `make 'test-integration#TestServiceDesk'`, `GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e`) and validate manual scenarios in specs/001-service-desk/quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — blocks all stories
- **US8 (Phase 3)**: depends on Foundational; needed to create desks for every other story (tests of other stories may create desks directly through `services/servicedesk` if run earlier)
- **US1 (Phase 4)**: depends on US8 (desk enable, bot)
- **US2 (Phase 5)**: depends on US1 (requests exist; ack mail helper in `mail.go`)
- **US3 (Phase 6)**: depends on US1 (intake) and US2 (reply mail, quick actions for agent email replies)
- **US4 (Phase 7)**: depends on US2 (internal notes, quick actions) and US8 (targets)
- **US5 (Phase 8)**: depends on US3 (`AddMessageToRequest`)
- **US6 (Phase 9)**: depends on US1; detail views reuse US5 portal views (T097 after T091)
- **US7 (Phase 10)**: depends on US1 (`CreateRequest`)
- **Integrations (Phase 11)**: depends on US2 (comments), US3 (participants), US4 (escalation)
- **Polish (Phase 12)**: depends on all prior phases

### Within Each User Story

- Tests are written first and fail before implementation
- Models before services, services before handlers, handlers before templates wiring
- Tasks editing the same file (`services/servicedesk/mail.go`, `intake.go`, `quickaction.go`, `routers/web/web.go`, `options/locale/locale_en-US.json`, `routers/web/repo/servicedesk.go`) are sequential across stories

### Parallel Opportunities

- Phase 1: T001, T002, T003
- Phase 2: model tasks T007–T016 and T020, T023 in parallel; then T017 → T018 → T019
- After US1: US7 (Phase 10) can run in parallel with US2; after US3: US4, US5 in parallel; US6 after US5 templates
- Within stories: all test tasks marked [P], template and locale tasks marked [P]

---

## Parallel Example: Foundational models

```bash
Task: "Create ServiceDesk model in models/servicedesk/desk.go"
Task: "Create ServiceDeskRequest model in models/servicedesk/request.go"
Task: "Create ServiceDeskParticipant model in models/servicedesk/participant.go"
Task: "Create ServiceDeskMessage model in models/servicedesk/message.go"
Task: "Create ServiceDeskPortalToken model in models/servicedesk/portal_token.go"
Task: "Create ServiceDeskRateLimit model in models/servicedesk/rate_limit.go"
```

## Parallel Example: User Story 1

```bash
Task: "Unit tests for HTML→Markdown in services/servicedesk/htmltomd/htmltomd_test.go"
Task: "Extend auto-reply tests in services/mailer/incoming/incoming_test.go"
Task: "Unit test for image worker in services/servicedesk/images_test.go"
Task: "Integration test TestServiceDeskIntake in tests/integration/service_desk_intake_test.go"
Task: "Integration test TestServiceDeskVisibility in tests/integration/service_desk_visibility_test.go"
Task: "Implement HTML→Markdown converter in services/servicedesk/htmltomd/htmltomd.go"
Task: "Add RenderContext external-image option in modules/markup/render.go"
```

## Parallel Example: User Story 2

```bash
Task: "Unit test for quick-action parsing in services/servicedesk/quickaction_test.go"
Task: "Integration test TestServiceDeskAgent in tests/integration/service_desk_agent_test.go"
Task: "E2E test in tests/e2e/service-desk.test.ts"
Task: "Create reply and state mail templates in templates/mail/servicedesk/"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 US8 (desk can be enabled)
3. Phase 4 US1 → **validate**: email creates hidden request + acks (quickstart scenarios 1–4)
4. Phase 5 US2 and Phase 6 US3 → **validate** quickstart scenarios 5–7; this is the MVP named in spec.md (Stories 1–3 with 8)

### Incremental Delivery

1. MVP (US8, US1, US2, US3)
2. US4 escalation → quickstart scenario 8
3. US5 portal → scenario 9; US6 My requests → scenario 10
4. US7 web form → scenario 11
5. Integrations (API, webhooks, metrics) → scenario 13; Polish → scenario 12 and full test run

### Parallel Team Strategy

1. Team completes Setup + Foundational + US8 together
2. Developer A: US1 → US3; Developer B: visibility surfaces (T047–T051) then US2; Developer C: US7 after US1, then US5/US6
3. Integrations and Polish together at the end

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Field constraints live in data-model.md; tasks cite `Entity.field` instead of restating them
- Commit after each task or logical group with Conventional Commits and the `Assisted-by` trailer (AGENTS.md)
- Stop at any checkpoint to validate a story independently

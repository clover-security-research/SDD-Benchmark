# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) and quickstart.md (Automated checks) define unit and integration tests for this feature, so they count as requested. Each test task is the fewest needed to cover its behavior.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US8)
- Every task names its file path(s)

## Decisions Recorded While Generating This List

1. **Migration number is 370, not 361.** plan.md and data-model.md say 361, but `modelmigration/migrations.go` already registers 361 through 369 (latest: 369 "Add runner_name to action_task"). Tasks use 370 and `modelmigration/v29/v370.go`.
2. **Tests are included** because plan.md and quickstart.md require them.
3. **Escalation writes through the desk bot, with no Owners-team grant** (research.md R-009). This resolves the spec Assumption flagged for security review. It is the plan's decision, not a new one.
4. **Threading follows FR-013 as written** (a Message-ID match adds the sender as a participant without the reply secret). This conflicts with SC-008, which the plan flags. **Human decision needed before the thread-route task T046 is merged.** The implementation follows the plan until a human decides otherwise.
5. **FR-034 metrics** are computed by a service function (T080). The spec does not say where they are shown, so no UI is added in 1.27.
6. **Constitution**: `.specify/memory/constitution.md` is still the unfilled template. Gates come from `AGENTS.md` and `docs/`.
7. **No user-facing docs directory** exists in this checkout (`docs/` holds only contributor guides), so no user documentation task is listed. Operator settings go in `custom/conf/app.example.ini` (T002).

## Path Conventions

Paths are repository-relative, as in plan.md's Source Code layout. Migration numbering follows Decision 1.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency and operator-facing configuration sample

- [ ] T001 Add `github.com/JohannesKaufmann/html-to-markdown/v2` to `go.mod` and `go.sum` with `go get`, then run `make tidy` (research.md R-004; license and upstream commit are checked at PR time)
- [ ] T002 [P] Add a `[service_desk]` section (`ENABLED = false`, `PORTAL_LINK_LIFETIME = 168h`, `REMOTE_IMAGE_LIMIT = 20`, `REMOTE_IMAGE_MAX_SIZE = 5242880`) and `DESK_ADDRESS` under `[email.incoming]` to `custom/conf/app.example.ini` (contracts/configuration.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared unit, settings, data model, migration, token format and desk bot. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T003 Add `TypeServiceDesk` (value 11) to the enum in `models/unit/unit.go`, append it to `AllRepoUnitTypes` and add its `Units` entry. Do not add it to `DefaultRepoUnits` (research.md R-001)
- [ ] T004 Add the `ServiceDeskConfig` struct to `models/repo/repo_unit.go`, following `IssuesConfig`, with fields `AutoReplyTemplate` (built-in default text), `WebFormEnabled` (default false) and `DownloadRemoteImages` (default true). Canonical defaults are in data-model.md `ServiceDeskConfig.AutoReplyTemplate`, `ServiceDeskConfig.WebFormEnabled` and `ServiceDeskConfig.DownloadRemoteImages`
- [ ] T005 [P] Create `modules/setting/service_desk.go` to load the `[service_desk]` section with defaults from contracts/configuration.md (`PORTAL_LINK_LIFETIME` 168 hours, `REMOTE_IMAGE_LIMIT` 20, `REMOTE_IMAGE_MAX_SIZE` as `5 * 1024 * 1024`). The feature stays off unless `ENABLED` is true (FR-036)
- [ ] T006 [P] Add `DeskAddress` loaded from `[email.incoming] DESK_ADDRESS` to `modules/setting/incoming_email.go`. Add a startup check modeled on `checkReplyToAddress` that requires exactly one `%{desk}` in the local part (contracts/configuration.md). Extend `modules/setting/incoming_email_test.go` with the failing cases
- [ ] T007 [P] Create `models/desk/request.go` with the `desk_request` struct and its indexes `(repo_id, status)` and `(repo_id, reporter_user_id)`. Constraints are canonical in data-model.md `desk_request.issue_id` (UNIQUE, NOT NULL), `desk_request.repo_id` (INDEX, NOT NULL), `desk_request.source` (NOT NULL; `email` or `web_form`), `desk_request.reporter_email` (INDEX, NOT NULL, lower-cased), `desk_request.reporter_user_id` (INDEX; 0 when no account), `desk_request.reply_secret_hash` (NOT NULL), `desk_request.status` (INDEX, NOT NULL; `awaiting_agent` or `awaiting_customer`), `desk_request.customer_reopen_count` (NOT NULL, default 0)
- [ ] T008 [P] Create `models/desk/participant.go` with the `desk_participant` struct and an insert-if-absent helper. Constraints are canonical in data-model.md `desk_participant.issue_id` (UNIQUE with `email`), `desk_participant.email` (NOT NULL, lower-cased), `desk_participant.role` (NOT NULL; `reporter` or `cc`), `desk_participant.added_by` (NOT NULL; `intake`, `thread` or `agent`), `desk_participant.user_id` (INDEX)
- [ ] T009 [P] Create `models/desk/message.go` with the `desk_message` struct. Constraints are canonical in data-model.md `desk_message.message_id` (UNIQUE, NOT NULL), `desk_message.issue_id` (INDEX, NOT NULL) and `desk_message.direction` (NOT NULL; `in` or `out`)
- [ ] T010 [P] Create `models/desk/escalation.go` with the `desk_escalation` struct. Constraints are canonical in data-model.md `desk_escalation.issue_id` (UNIQUE, NOT NULL; one escalation per request, research.md R-011), `desk_escalation.target_repo_id` (INDEX, NOT NULL), `desk_escalation.target_issue_id` (INDEX, NOT NULL) and `desk_escalation.escalated_by` (NOT NULL)
- [ ] T011 [P] Create `models/desk/portal.go` with the `desk_portal_link` struct. Constraints are canonical in data-model.md `desk_portal_link.secret_hash` (UNIQUE, NOT NULL), `desk_portal_link.email` (INDEX, NOT NULL, lower-cased), `desk_portal_link.expires_unix` (INDEX, NOT NULL) and `desk_portal_link.used_unix` (NOT NULL, default 0)
- [ ] T012 Create `modelmigration/v29/v370.go` that calls `x.SyncWithOptions` for the five desk tables only, with indexes in struct tags (data-model.md Migration). Register `newMigration(370, "Add service desk tables", ...)` in `modelmigration/migrations.go`. Update `modelmigration/migrations_test.go` if it asserts the migration count
- [ ] T013 [P] Append an internal-note comment type (`CommentTypeDeskInternalNote`) to the enum in `models/issues/comment.go` (data-model.md Other changes)
- [ ] T014 [P] Add the four audit actions `repo:service_desk:enable`, `repo:service_desk:disable`, `repo:service_desk:agent_teams` and `repo:service_desk:web_form` to `models/audit/action.go` (FR-033)
- [ ] T015 [P] Add `NewDeskImagePolicy()` to `modules/egress/policies.go` using `policy.NewPolicy` with `policy.WithLocalNeedsIPAllow()` and no allow list, so private, loopback and link-local addresses are refused (research.md R-008). Add a test next to the egress policies that denies `127.0.0.1` and `10.0.0.1`
- [ ] T016 Add token version 2 to `services/mailer/token/token.go`: version byte `2`, repository ID, issue index and a 16-byte random secret, packed with `util.PackData` and encoded as base32 without padding. Decoding checks the version byte first, and version 1 stays unchanged. Add unit tests to `services/mailer/token/token_test.go` (research.md R-005)
- [ ] T017 Create `services/desk/bot.go` with a get-or-create function for the owner's desk bot: `user.UserTypeBot`, `ProhibitLogin = true`, no team membership (data-model.md Desk bot; research.md R-009)
- [ ] T018 Add `desk` to the reserved owner names in `models/user/user.go` (list near line 649), so `/desk/portal` cannot collide with `/{owner}/{repo}` (research.md R-012)

**Checkpoint**: Foundation ready. Migration, models, unit, settings, token v2 and desk bot exist. User story work can begin.

---

## Phase 3: User Story 1 - Customer opens a request by email (Priority: P1) 🎯 MVP

**Goal**: An unknown customer's email to a desk address creates one request with subject, text and attachments. Cc recipients become participants. Each sender and Cc receives the auto-reply. Automatic replies create nothing. HTML-only mail becomes Markdown with its images stored.

**Independent Test**: Send an email from an address with no account to the desk address, with a subject, text and one attachment. Verify one request exists with that subject, text and attachment, and that the sender received the confirmation.

### Tests for User Story 1

- [ ] T019 [P] [US1] Unit test for desk routing in `services/mailer/incoming/desk_test.go`: desk address match, automatic replies and desk-own senders ignored, and a Message-ID already in `desk_message` skipped
- [ ] T020 [US1] Integration test in `tests/integration/desk_intake_test.go`: an email from an unknown sender creates exactly one request with subject, body and attachment, and Cc becomes a `cc` participant. The auto-reply goes to sender and Cc, and an out-of-office message creates nothing

### Implementation for User Story 1

- [ ] T021 [P] [US1] Create `services/desk/markdown.go` to convert HTML-only bodies to Markdown with `github.com/JohannesKaufmann/html-to-markdown/v2` (FR-004, research.md R-004)
- [ ] T022 [P] [US1] Create `services/desk/images.go` for remote image download: at most 4 in parallel, 10-second timeout, `REMOTE_IMAGE_LIMIT` images and `REMOTE_IMAGE_MAX_SIZE` per image, `egress.NewDeskImagePolicy()` client. A failed or non-image download becomes an `image-unavailable` attachment with URL, HTTP status and first 2 KB, and the body links to it. When `ServiceDeskConfig.DownloadRemoteImages` is false, nothing is fetched and original links stay (FR-007 to FR-010; spec edge cases)
- [ ] T023 [US1] Create `services/desk/intake.go` with `Intake`: upload attachments through `services/attachment` (oversized ones dropped with a body note), generate the 16-byte reply secret and store its SHA-256 in `desk_request.reply_secret_hash`, and in one `db.WithTx` insert the issue, `desk_request`, reporter, `cc` participants (To and Cc minus the desk address and sender) and the inbound `desk_message` row. The `desk_message.message_id` unique index makes re-delivery a no-op. Account lookup by `user_model.GetUserByEmail` sets `reporter_user_id` and author; otherwise the desk bot is the author (FR-002 to FR-005, FR-003). Depends on T021 and T022
- [ ] T024 [US1] Create `services/mailer/incoming/desk.go` to map a parsed message to intake. It resolves the repository from the desk address repository ID and drops the message silently if the repository or its desk is gone (spec edge case). Depends on T023
- [ ] T025 [US1] Update `services/mailer/incoming/incoming.go` to route desk messages before the existing path. Skip automatic replies (`isAutomaticReply`) and messages from the desk's own address or `[mailer] FROM`, marking them handled. Leave the version 1 token path unchanged (contracts/inbound-mail.md steps 1, 2, 4 and 6). Depends on T024
- [ ] T026 [US1] Create `services/mailer/mail_desk.go` and `templates/mail/desk/auto_reply.tmpl` for outbound desk mail: random Message-ID `<desk.<22 base32 chars>@AppDomain>` stored as `desk_message` with direction `out`, `Reply-To` set to the request reply address (token version 2 with the secret), `From` as the repository display name with `[mailer] FROM`, and subject `[<repo>#<index>] <title>`. The auto-reply body comes from `ServiceDeskConfig.AutoReplyTemplate`, includes the request number and the portal link, and is sent once per recipient (contracts/inbound-mail.md; FR-011, FR-002)
- [ ] T027 [US1] Hook the auto-reply into `services/desk/intake.go` (T023) so the sender and each Cc receive it after the transaction commits. Depends on T026
- [ ] T028 [P] [US1] Register a new-request notification for agents in `services/desk/notify.go`, through `notify_service.RegisterNotifier` as in `services/audit/notifier.go` (FR-019). Notifications go to agents only

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently. Send an email from an unknown address and see one request and an auto-reply.

---

## Phase 4: User Story 2 - Agent works the queue and replies (Priority: P1)

**Goal**: Agents see the Desk view with reporter, last activity, assignee, labels and filters. They can post internal notes, public replies (emailed to reporter and participants) and quick actions. Non-agents see neither the queue nor internal notes.

**Independent Test**: As an agent, open the queue, assign a request, post an internal note and then a public reply. Verify that the note appears only to agents and the reply is emailed to all external participants.

### Tests for User Story 2

- [ ] T029 [P] [US2] Unit test in `services/desk/quickactions_test.go`: command-only lines are parsed (`/close`, `/reopen`, `/label <name>`, `/assign @user`), inline commands are ignored, and lines from non-agents are not applied (FR-018, research.md R-010)
- [ ] T030 [US2] Integration test in `tests/integration/desk_permissions_test.go`: a repository reader who is not an agent gets 404 on the Desk view and request view, does not see desk requests in the repository issue list or API issue list, and does not see internal notes in the comment API. An agent sees all three (FR-030, FR-031)

### Implementation for User Story 2

- [ ] T031 [P] [US2] Update `models/issues/issue_search.go` to add an option that excludes desk requests (subquery on `desk_request.issue_id`) unless the viewer is an agent. Use it in the repository issue list, user dashboard and API issue list (FR-030, research.md R-002)
- [ ] T032 [P] [US2] Apply the same desk exclusion to search results in `modules/indexer/issues` (research.md R-002 open risk)
- [ ] T033 [US2] Filter internal-note comments for non-agents in comment loading used by `routers/api/v1/repo/issue_comment.go` and the web issue view (FR-017, FR-031; contracts/http.md API visibility)
- [ ] T034 [US2] Create `routers/web/repo/desk.go` with the Desk view `GET /{owner}/{repo}/desk`: paginated open requests with reporter, last activity, assignee and labels, and filters `unassigned`, `mine`, `waiting` and `escalated`. Non-agents get 404 (FR-016, FR-030; contracts/http.md)
- [ ] T035 [P] [US2] Create `templates/repo/desk/list.tmpl` for the Desk view, using `tw-*` utilities and `flex-*` helpers per AGENTS.md
- [ ] T036 [US2] Add the request view `GET /{owner}/{repo}/desk/{index}` to `routers/web/repo/desk.go`, showing public and internal comments and participants. Non-agents get 404 (FR-017)
- [ ] T037 [P] [US2] Create `templates/repo/desk/view.tmpl` for the request view, with reporter, participants, comments and the reply and note form
- [ ] T038 [US2] Create `services/desk/reply.go` with agent public-reply and internal-note saves, and `POST /{owner}/{repo}/desk/{index}/comments` in `routers/web/repo/desk.go`. A public reply sets `desk_request.status` to `awaiting_customer` and sets `first_response_unix` on the first reply (data-model.md state transitions; FR-034)
- [ ] T039 [US2] Extend `services/mailer/mail_desk.go` so a public reply goes to the reporter and every participant, one message each, quoting the previous message below the new text (FR-027). Internal notes are never sent (FR-031). Depends on T026 and T038
- [ ] T040 [US2] Add quick-action handling to `services/desk/quickactions.go` for `/close`, `/reopen`, `/label <name>` and `/assign @user`, applied after the agent's comment is saved and ignored for non-agents (FR-018, research.md R-010). `/escalate` is added in T057. Depends on T029

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently. An agent can take a request from queue to sent public reply.

---

## Phase 5: User Story 3 - Customer replies and the thread stays together (Priority: P1)

**Goal**: A customer's reply to a desk email is appended to the same request. A forwarded colleague's reply is appended and added as a participant. Replies with a wrong secret are rejected. Re-delivery does not duplicate a comment. Registered addresses post as their account.

**Independent Test**: Reply to a request email from the original address, then reply from a colleague's address that was never on the request. Verify both replies are appended to the same request with no new request, and that the colleague now receives public replies.

### Tests for User Story 3

- [ ] T041 [P] [US3] Unit test in `services/desk/reply_test.go`: the reply-address secret check (match accepted, mismatch and unknown request refused), and the reopen rule (a reply on a closed request reopens it and increments `customer_reopen_count`)
- [ ] T042 [US3] Integration test in `tests/integration/desk_threading_test.go`: a reply to the reply address is appended without a new request; a colleague reply via `References` is appended and becomes a participant, and gets the next public reply; a wrong-secret message is rejected with no comment and no participant; a re-delivered message is appended once

### Implementation for User Story 3

- [ ] T043 [US3] Add the reply-address route to `services/mailer/incoming/desk.go`: decode the version 2 token, load the request by repository ID and index, compare the SHA-256 of the secret with `desk_request.reply_secret_hash` in constant time, and reject a mismatch with an info log that does not include the token (contracts/inbound-mail.md step 3; FR-011, SC-008)
- [ ] T044 [US3] Add the thread route to `services/mailer/incoming/desk.go`: match `In-Reply-To` and `References` against `desk_message` rows with direction `out`, append to that request, and add the sender as a `desk_participant` with `added_by` `thread` if new. Lower-case the address and never store the desk address (FR-013, FR-014; data-model.md `desk_participant.email`). Follows FR-013 as written. See Decision 4
- [ ] T045 [US3] Add the customer-reply path to `services/desk/reply.go`: append a public comment, reopen a closed request and set status to `awaiting_agent` with `customer_reopen_count` incremented, and insert the inbound `desk_message` row in the same transaction (FR-012, R-007, R-013)
- [ ] T046 [US3] In `services/mailer/incoming/desk.go`, post a reply from an activated address of a Gitea account (`GetUserByEmail`) as that account and set `desk_participant.user_id` (FR-015). Depends on T043 and T044
- [ ] T047 [US3] Make the reply route in `services/mailer/incoming/desk.go` call `services/desk/reply.go` (T045) for both the reply-address and thread routes, so every reply uses one code path. Depends on T043, T044, T045

**Checkpoint**: At this point, User Stories 1, 2 AND 3 should all work. Replies by customers and colleagues stay in one thread.

---

## Phase 6: User Story 4 - Escalate a bug to an engineering repository (Priority: P2)

**Goal**: An agent escalates a request to a repository of the same owner without access to it. The issue is created as the desk bot. The request shows the escalated issue. Engineer comments and close or reopen events appear on the request as internal notes.

**Independent Test**: As an agent with no access to a target repository in the same owner, escalate a request to it. Verify the issue is created there, the request shows its state, and that a comment and then the close of the issue appear on the request as internal notes.

### Tests for User Story 4

- [ ] T048 [US4] Integration test in `tests/integration/desk_escalation_test.go`: an agent without access to the target escalates; the issue has the request title, summary, labels (created if missing) and link back; an engineer comment becomes an internal note prefixed with the display name and is not sent to participants; the close is recorded; a second escalation is refused; a deleted target shows as unavailable without error

### Implementation for User Story 4

- [ ] T049 [US4] Create `services/desk/escalation.go` with `Escalate`: check the target has the same owner and an enabled issues unit, create the issue as the desk bot through the existing issue service, create missing labels in the target (on failure, log and skip), and insert `desk_escalation`. A second escalation is refused with a message naming the existing target (research.md R-009, R-011)
- [ ] T050 [US4] Add the link back and the agent's summary to the issue body in `services/desk/escalation.go` (FR-020). Depends on T049
- [ ] T051 [US4] Create `services/desk/mirror.go`: a notifier that copies new comments and state changes on linked target issues to the request as internal notes, prefixed with the commenter's display name (FR-021, research.md R-009). Register it the same way as `services/audit/notifier.go`. The mirror must run in the target's transaction context
- [ ] T052 [US4] Add `POST /{owner}/{repo}/desk/{index}/escalate` with fields `target` and `summary` to `routers/web/repo/desk.go`. Only agents on the desk repository may escalate; the agent does not need access to the target (FR-020; contracts/http.md)
- [ ] T053 [US4] Show the escalated issue's reference, title and state on the request in `templates/repo/desk/view.tmpl`, and show "unavailable" when the target is deleted (FR-021; spec edge case)
- [ ] T054 [US4] Add the `/escalate <owner>/<repo>` quick action to `services/desk/quickactions.go` and call `services/desk/escalation.go` from it, from the web and from email replies (FR-018). Depends on T049 and T040

**Checkpoint**: At this point, User Story 4 works. Escalation and mirroring work for agents without target access.

---

## Phase 7: User Story 5 - Customer follows requests in the portal (Priority: P2)

**Goal**: A customer enters an email address, receives a single-use sign-in link that lasts 7 days, and sees every request where that address is reporter or participant, across desks. They see public replies and attachments only, and can reply and upload.

**Independent Test**: Request a sign-in link for an address that is a reporter on two requests in two different desks. Open the link and verify both requests are listed, with public replies only, and that a reply posted in the portal reaches the agents and participants.

### Tests for User Story 5

- [ ] T055 [P] [US5] Unit test in `services/desk/portal_test.go`: the redemption rule. A link redeems once, an expired link is refused, and the response for an unknown address matches the response for a known one (FR-022, research.md R-012)
- [ ] T056 [US5] Integration test in `tests/integration/desk_portal_test.go`: a sign-in link is issued; a session lists requests across desks with public comments only; a portal reply is posted and reaches participants; a second use of the link is refused

### Implementation for User Story 5

- [ ] T057 [US5] Create `services/desk/portal.go` with `CreateSignInLink`: a random 32-byte token, SHA-256 stored in `desk_portal_link.secret_hash`, lower-cased `desk_portal_link.email`, `expires_unix` = created + `PORTAL_LINK_LIFETIME`. Send the link asynchronously through the mailer queue (research.md R-012; FR-022)
- [ ] T058 [US5] Add `Redeem` to `services/desk/portal.go` as one conditional update `used_unix = 0 AND expires_unix > now`, so a second use or an expired link affects zero rows and is refused (FR-022; data-model.md portal link state). Depends on T057
- [ ] T059 [P] [US5] Add `templates/mail/desk/portal_link.tmpl` and its send function in `services/mailer/mail_desk.go`
- [ ] T060 [US5] Create `routers/web/desk/portal.go`: `GET` and `POST /desk/portal` (identical response for known and unknown addresses), `GET /desk/portal/sign-in/{token}`, `GET /desk/portal/requests`, `GET /desk/portal/requests/{repo_id}/{index}`, `POST .../comments` with uploads, and `POST /desk/portal/sign-out`. Sessions use `modules/session` with a 24-hour expiry (FR-022, FR-023, FR-024; contracts/http.md)
- [ ] T061 [US5] Implement the portal list in `routers/web/desk/portal.go`: requests where the signed-in address matches `desk_request.reporter_email` or a `desk_participant.email` across all desks, with public comments and attachments only. Never show internal notes, participant lists or the secret (FR-023)
- [ ] T062 [US5] Make the portal comment `POST` call the customer-reply path in `services/desk/reply.go` (T045), so uploads and replies reach participants as in FR-012 (FR-024). Depends on T045 and T060
- [ ] T063 [P] [US5] Create portal templates in `templates/desk/portal/`: the email form, the "check your email" page, the request list, the request view, and the refusal page with a link to request a new link
- [ ] T064 [US5] Register the portal routes in `routers/web/web.go` (depends on T060)

**Checkpoint**: At this point, User Story 5 works. Customers follow and reply to requests in the portal without an account.

---

## Phase 8: User Story 6 - Visitor opens a request through the web form (Priority: P2)

**Goal**: A visitor fills in the desk's web form. With a valid captcha, the request is created the same way an email from that address would create it, with no account attribution.

**Independent Test**: Submit the form for a desk with it enabled. Verify a request is created with the entered details and attachments, and the same request appears in the queue as one created by email.

### Tests for User Story 6

- [ ] T065 [US6] Integration test in `tests/integration/desk_webform_test.go`: an enabled form with a valid captcha creates a request with `source` `web_form` and no `reporter_user_id`, even if the address belongs to an account; the disabled form shows "not available"; a failed captcha creates nothing

### Implementation for User Story 6

- [ ] T066 [US6] Create `routers/web/repo/desk_form.go` with `GET` and `POST /{owner}/{repo}/desk/new`. Show the "not available" page when the form is disabled. Run `services/context.VerifyCaptcha` before intake (FR-026; contracts/http.md)
- [ ] T067 [US6] Extend `services/desk/intake.go` to accept `source` `web_form`, disable account attribution so the desk bot is the author and `reporter_user_id` stays 0 (FR-026, FR-003). Depends on T023
- [ ] T068 [P] [US6] Create `templates/repo/desk/new.tmpl` and `templates/repo/desk/unavailable.tmpl`
- [ ] T069 [US6] Register the form route in `routers/web/web.go` (depends on T066)

**Checkpoint**: At this point, User Story 6 works. Web form requests and email requests take one path.

---

## Phase 9: User Story 7 - Desk admin configures the desk (Priority: P2)

**Goal**: A repository admin enables the desk, chooses agent teams, edits the auto-reply, toggles the web form and remote images. Changes to enablement, agent teams and the web form are audited.

**Independent Test**: As a repository admin, enable the desk, add an agent team, and change the auto-reply. Verify the settings apply to new requests and that the audit log records the changes.

### Tests for User Story 7

- [ ] T070 [US7] Integration test in `tests/integration/desk_settings_test.go`: an admin enables the desk, and a team with write access to the desk unit becomes agents without code access. Enabling, agent-team and web-form changes are audited. A non-admin is refused (FR-028, FR-029, FR-033)

### Implementation for User Story 7

- [ ] T071 [US7] Create `routers/web/repo/setting/desk.go`: admin-only handlers for enabling or disabling the desk unit, editing `AutoReplyTemplate`, toggling `WebFormEnabled` and `DownloadRemoteImages` (FR-028)
- [ ] T072 [P] [US7] Create `templates/repo/settings/desk.tmpl` and link it from `templates/repo/settings/options.tmpl`
- [ ] T073 [P] [US7] Create `services/audit/desk.go` with helpers for the four `repo:service_desk:*` actions through `RecordScoped` (FR-033)
- [ ] T074 [US7] Record an audit event in `routers/web/org/teams.go` when a team's unit grant on `TypeServiceDesk` changes (FR-033; contracts/http.md Audit table)
- [ ] T075 [US7] Call the audit helpers from `routers/web/repo/setting/desk.go` (T071) on enable, disable and web-form change. Depends on T071 and T073

**Checkpoint**: At this point, User Story 7 works. Admins configure the desk and every change is audited.

---

## Phase 10: User Story 8 - Registered customer sees their requests in their account (Priority: P3)

**Goal**: A customer with a matching account sees the requests they raised or were copied on under **My requests** on the dashboard.

**Independent Test**: Create a Gitea account with a secondary email address that is activated. Send a request from that address. Verify the request appears under My requests for that account and that a later reply by email is posted as the account.

### Tests for User Story 8

- [ ] T076 [US8] Extend `tests/integration/desk_intake_test.go` with a case: a request from an activated secondary address appears under **My requests** for that account and records it as reporter (FR-025, FR-003)

### Implementation for User Story 8

- [ ] T077 [US8] Add a **My requests** tab to `routers/web/user/home.go`: requests where `desk_request.reporter_user_id` or a `desk_participant.user_id` matches the signed-in user, across desks (FR-025)
- [ ] T078 [P] [US8] Create `templates/user/dashboard/desk_requests.tmpl` and include it from `templates/user/dashboard/dashboard.tmpl` (depends on T077)

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, logging, UI strings, e2e check, lint and full validation

- [ ] T079 [P] Create `services/desk/metrics.go` to compute per desk the requests by `source`, escalations, customer reopens from `desk_request.customer_reopen_count`, and median first-response time from `first_response_unix - created_unix` (FR-034, research.md R-013). Add `services/desk/metrics_test.go`
- [ ] T080 [P] Add the FR-035 debug log to `services/desk/intake.go`: desk, request number, sender address, attachment count and image count
- [ ] T081 [P] Add one e2e flow for the Desk view in `tests/e2e/desk.test.ts`, using semantic locators and finishing under 4 seconds (quickstart.md; AGENTS.md)
- [ ] T082 Add all new UI strings to `options/locale/locale_en-US.json` only (AGENTS.md)
- [ ] T083 Add the copyright header with the year 2026 to every new `.go` file
- [ ] T084 Run `make generate-swagger` only if an API response type changed. contracts/http.md says none should, so confirm and skip if none changed
- [ ] T085 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-css`, `make lint-templates` on changed files (Makefile targets), then `make test-backend`, `make test-integration` and `GITEA_TEST_E2E_FLAGS='desk' make test-e2e`
- [ ] T086 Run the scenarios S1 to S9 in specs/001-service-desk/quickstart.md and record each outcome, including any failure
- [ ] T087 Record a decision for each security review item and for the FR-013 versus SC-008 tension in specs/001-service-desk/research.md ("Security review items"). These are human decisions. Leave the items open and list them in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phase 3+)**: All depend on Foundational
  - US1 (intake) is the MVP and is needed by US2, US3, US6, US7 and US8
  - US2 and US3 need US1's request rows
  - US4 needs US2's agent workspace and the quick actions
  - US5 needs US3's customer-reply path
  - US6 needs US1's intake
  - US7 needs US1's images setting and US2's agent view
  - US8 needs US1's account attribution
- **Polish (Phase N)**: Depends on the stories that are being shipped

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependencies
- **US2 (P1)**: Starts after US1 (needs request rows)
- **US3 (P1)**: Starts after US1 (needs intake and reply address). Its thread route is the item in Decision 4
- **US4 (P2)**: Starts after US2 (agent view, quick actions)
- **US5 (P2)**: Starts after US3 (customer-reply path)
- **US6 (P2)**: Starts after US1 (intake)
- **US7 (P2)**: Starts after US1 (remote image setting) and US2 (agent view)
- **US8 (P3)**: Starts after US1 (account attribution)

### Within Each User Story

- Tests first, and they must fail before implementation
- Models before services; services before routes; routes before templates where they depend on the route
- Story complete before the next priority, except where the dependencies above allow parallel work

### Parallel Opportunities

- Phase 1: T001 and T002 are independent
- Phase 2: T005 to T011, T013 to T015 touch different files and can run in parallel. T003, T004, T012, T016, T017 and T018 are sequential within their files
- US1: T019 and T021 to T022 can run in parallel. T028 can run alongside T023
- US2: T029, T031, T032, T035 and T037 can run in parallel
- US5: T055, T059 and T063 can run in parallel
- Polish: T079, T080, T081 can run in parallel

---

## Parallel Example: User Story 1

```text
# Start tests and independent helpers together:
Task: "T019 Unit test for desk routing in services/mailer/incoming/desk_test.go"
Task: "T021 Create services/desk/markdown.go for HTML to Markdown"
Task: "T022 Create services/desk/images.go for remote image download"

# Then, after those land:
Task: "T023 Create services/desk/intake.go with Intake"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: send an email from an unknown address; one request and one auto-reply exist
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: intake works (MVP)
3. US2 + US3: agents work the queue and customers reply by email (core P1 workflow)
4. US4: escalation
5. US5, US6, US7: portal, web form and admin configuration (P2)
6. US8: My requests (P3)
7. Polish: metrics, e2e, lint and quickstart validation

---

## Notes

- [P] tasks touch different files with no dependency on incomplete tasks
- [Story] labels map each task to its user story for traceability
- Each user story is independently completable and testable at its checkpoint
- Verify tests fail before implementing them
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- Open security items (Decision 4, research.md "Security review items") are for humans. Implementation proceeds per the plan until they are decided

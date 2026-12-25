# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) and the Project Structure name unit tests (`services/servicedesk/*_test.go`), integration tests (`tests/integration/servicedesk_*_test.go`) and one e2e file (`tests/e2e/service-desk.test.ts`). SC-002 and SC-003 require automated tests.

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P3) so each story can be implemented and tested on its own. Phase 2 blocks all stories.

**Data constraints**: Each task that implements a constrained field cites it as `data-model.md` `Entity.field`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US8)
- Paths are repository-relative. `specs/001-service-desk/` is written in full where a document is named.

## Path Conventions

Gitea single repository. New code follows plan.md "Source Code". Existing packages are extended in place.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency and configuration skeleton that every later phase uses

- [X] T001 Add `github.com/JohannesKaufmann/html-to-markdown/v2` v2.5.3 with `go get`, then run `make tidy` (research.md §12, AGENTS.md go.mod rule)
- [X] T002 [P] Create `modules/setting/service_desk.go` with the `[service_desk]` section: `ENABLED` (default false), `PORTAL_LINK_LIFETIME` (168h), `MAX_REMOTE_IMAGES` (20), `MAX_REMOTE_IMAGE_SIZE` (5MB) per `contracts/http-and-api.md` "Instance settings", and load it from `modules/setting/setting.go` like the existing sections
- [X] T003 [P] Create the new package directories `models/servicedesk/` and `services/servicedesk/`, with `package` declarations only; new `.go` files carry the copyright header with year 2026 (AGENTS.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, unit type, permission rules, token and address code. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Confirm the verification items in `specs/001-service-desk/plan.md` "Risks" item 7 and `research.md` §7, §8, §10, §11, §14, §15 by reading the code: team unit combination in `models/organization/team_unit.go` and `models/perm/access/`, `UserTypeBot` handling in login and API paths, `ProhibitLogin` coverage in every sign-in method, synchronous behaviour of hooks in `services/notify/notify.go`, the local-address rule of `modules/egress` `NewSecurityPolicy`, cookie helpers in `services/context`, the captcha helper in `services/context/captcha.go`, and webhook payload types in `modules/structs`. Record each outcome in `specs/001-service-desk/research.md` under its section
- [X] T005 Create migration `modelmigration/v29/v370.go` that creates `service_desk_request`, `service_desk_participant`, `service_desk_portal_signin` and `service_desk_escalation`, and adds the `issue.is_service_desk_request` column, with every index in `specs/001-service-desk/data-model.md` "Indexes summary"
- [ ] T006 Register migration 370 in `modelmigration/migrations.go` after 369 and add its migration test following `docs/testing.md`
- [X] T007 [P] Create `models/servicedesk/request.go` with the `service_desk_request` struct and helpers. Constraints: `Request.issue_id` unique; `Request.source` is 0 (email) or 1 (web form); `Request.reporter_email` required and stored lowercased; `Request.reporter_user_id` nullable, with 0 meaning the desk bot (all per `data-model.md`)
- [X] T008 [P] Create `models/servicedesk/participant.go` with the `service_desk_participant` struct. Constraints per `data-model.md`: `Participant.email` lowercased; `Participant.role` is 0 (reporter) or 1 (CC) with exactly one reporter per request; `Participant.added_by` is 0 (intake), 1 (threading) or 2 (agent); `Participant.user_id` nullable; unique (`issue_id`, `email`) so the same address in `To` and `Cc` is one row
- [X] T009 [P] Create `models/servicedesk/portal_signin.go` with the `service_desk_portal_signin` struct and helpers. Constraints per `data-model.md`: `Portal Sign-in Link.email` lowercased; `Portal Sign-in Link.token_hash` unique SHA-256 of the secret, the secret itself is never stored; `Portal Sign-in Link.expires_unix` set from creation plus the lifetime; `Portal Sign-in Link.used_unix` is 0 until used and is set only by a conditional update (`WHERE used_unix = 0`)
- [X] T010 [P] Create `models/servicedesk/escalation.go` with the `service_desk_escalation` struct and helpers. Constraints per `data-model.md`: `Escalation Link.target_issue_id` unique; one escalation per request, so a second escalation for the same request is refused by the model helper
- [X] T011 Add `TypeServiceDesk` to `models/unit/unit.go` after `TypeActions` so existing values do not change. Add it to `AllRepoUnitTypes` but not to the default unit lists (research §7). Add `ServiceDeskConfig` with `AutoReply`, `WebFormEnabled` and `DownloadImages` (default true) stored in the existing `repo_unit.config` column, per `data-model.md` `Desk.auto_reply`, `Desk.web_form_enabled` and `Desk.download_images`. `Desk.auto_reply` empty means the built-in text
- [X] T012 Append an internal-note `CommentType` after the last value in `models/issues/comment.go` (research §5). No schema change, because the type is stored as an integer
- [X] T013 Add `IsServiceDeskRequest` (bool, indexed) to `models/issues/issue.go`, mapped to the `is_service_desk_request` column. Citation: `data-model.md` `Request.is_service_desk_request`
- [X] T014 Create `services/servicedesk/agent.go` with `IsAgent(ctx, repo, user)`: true for a user with write on the ServiceDesk unit through a team, or with write on issues in the desk repository (FR-033). Citation: `data-model.md` "Agent Team" and spec FR-033
- [X] T015 Change permission rules in `models/perm/access/` so the ServiceDesk unit grants read and write on that repository's issues and desk pages only, and never code, pull requests or other repositories (FR-032, SC-003, research §7). Add unit tests in `models/perm/access/` for the same-owner, no-code-access and no-team cases
- [X] T016 Update `models/issues/issue_search.go` so every viewer who is not an agent of that repository gets `is_service_desk_request = false` in the issue query (FR-034, research §6). Depends on T014 and T013
- [X] T017 Append audit actions to `models/audit/action.go` for desk enable and disable, agent team change and web form toggle (FR-037)
- [X] T018 Add `HookEventDeskRequest` (`desk_request`) to `modules/webhook/type.go` and to `AllEvents()`, and add its checkbox to `templates/repo/settings/webhook/` (contracts/webhook.md, FR-040)
- [X] T019 Create `services/servicedesk/token.go`: reply token version 2 with layout `version(1 byte) | repo_id | issue_index | hmac(10 bytes)`, base32 without padding, lowercase on the wire. HMAC-SHA256 keyed with `SECRET_KEY` over `"service-desk-reply" || repo_id || issue_index`. No expiry. Decoding is case-insensitive (contracts/email.md, research §2). Add `services/servicedesk/token_test.go` covering round trip, case, tampering, and rejection of user tokens (version byte differs)
- [X] T020 [P] Create `services/servicedesk/address.go` with desk address derivation (replace `%{token}` in `IncomingEmail.ReplyToAddress` with `desk.<owner>.<repo>`, lowercase), reply address derivation, and resolution of the plain desk local part by trying each dot as the owner/repo separator and checking that both exist (research §4, contracts/email.md "Addresses"). Add `services/servicedesk/address_test.go`
- [X] T021 Create `services/servicedesk/bot.go`: enabling a desk creates one desk bot per owner, idempotent. Bot is `UserTypeBot` with `ProhibitLogin = true` (`data-model.md` "Desk Bot"). For organization owners, add it to a hidden team with `IncludesAllRepositories = true` and issue write (FR-036). User owners get the lazy collaborator grant from US4 (research §8)

**Checkpoint**: Foundation ready. Schema, models, unit type, permission rules, token and address code exist. User stories can start.

---

## Phase 3: User Story 1 - Customer opens a request by email and gets an answer by email (Priority: P1) 🎯 MVP

**Goal**: An unknown sender's email to the desk address becomes a request. The reporter gets an acknowledgement, and later agent replies reach the reporter by email.

**Independent Test**: Send an email from an address with no Gitea account to `desk.<owner>.<repo>` at the instance's reply domain. Check that a request appears with the subject as title, the body as text, the desk bot as author and the sender as reporter. Check that an acknowledgement arrives with the request number and a `Reply-To` reply address. Send an automatic reply and confirm nothing is created.

### Tests for User Story 1

- [X] T022 [P] [US1] Extend the existing `isAutomaticReply` tests in `services/mailer/incoming/incoming_test.go` for `Auto-Submitted` other than `no` and out-of-office replies being dropped (contracts/email.md step 1)
- [ ] T023 [P] [US1] Create `tests/integration/servicedesk_intake_test.go` covering: unknown sender creates a request with subject title, body, bot author and reporter recorded; acknowledgement is sent; automatic reply creates neither request nor comment. Keep under 2 s

### Implementation for User Story 1

- [X] T024 [US1] Update the dispatch in `services/mailer/incoming/incoming.go` (contracts/email.md "Inbound dispatch") for steps 1, 3, 4 and 5: drop automatic replies; match the plain desk address before user-token decoding; otherwise try the user token; otherwise leave the message unseen. Gate the desk path on `[service_desk] ENABLED` (T002). Threading (step 2) is added in US3
- [X] T025 [US1] Create `services/servicedesk/intake.go` to create a request: an issue in the desk repository, subject as title (sender address when the subject is empty), body as text, `is_service_desk_request` set, desk bot as author. Write the `Request` row with `source` 0, `reporter_email` lowercased and required (`data-model.md` `Request.source`, `Request.reporter_email`), `reporter_user_id` 0 for the bot (`Request.reporter_user_id`), and `first_message_id`
- [X] T026 [US1] Store attachments in `services/servicedesk/intake.go` through `services/attachment` under the instance's limits. Refused attachments produce a notice to the sender through `outbound.go` (FR-003)
- [X] T027 [US1] Create `services/servicedesk/html.go`: convert HTML-only bodies to Markdown with `html-to-markdown/v2` (FR-005). Confirm the output passes the existing markup sanitization (plan Risks item 9)
- [X] T028 [US1] Create `services/servicedesk/outbound.go` with the acknowledgement mail, sent after creation to the reporter and each CC, one message per recipient. It states the request number, asks the reporter to reply to the email to add information, links to the portal, and sets `Reply-To` to the reply address, `Message-ID` `<reply-<token>.<unique>@AppDomain>`, and `Auto-Submitted: auto-generated` (contracts/email.md, research §9). Use `Desk.auto_reply` when non-empty, else the built-in text (`data-model.md` `Desk.auto_reply`). Send only for the first message of a request (spec Assumptions)
- [X] T029 [US1] Fire the `desk_request` webhook with action `created` on request creation in `services/servicedesk/intake.go` (contracts/webhook.md)
- [ ] T030 [US1] Log each intake event at debug level with desk, request number, sender address, and attachment and image counts (FR-038) in `services/servicedesk/intake.go`

**Checkpoint**: User Story 1 works on its own. Email creates a request and receives an acknowledgement.

---

## Phase 4: User Story 2 - Agent works the desk queue without code access (Priority: P1)

**Goal**: Agents work the requests in the Desk tab, post internal notes, and use quick actions. Agents with only the ServiceDesk unit have no code access.

**Independent Test**: Create a team with write on the Service Desk unit of the desk repository only. As a member, open the Desk tab, act on a request (reply, note, assign, label, close) and confirm that code, pull requests and other repositories return access denied.

### Tests for User Story 2

- [ ] T031 [P] [US2] Create `tests/integration/servicedesk_permissions_test.go` as the permission matrix (SC-003): a team with only the ServiceDesk unit can use queue, reply, note, assign, label and close, and gets denied for code, pull requests and other repositories. A user with issue write but no team is an agent. A non-agent who opens a desk request URL gets the same not-found response as a missing issue (FR-034). Keep under 2 s

### Implementation for User Story 2

- [X] T032 [US2] Create `routers/web/repo/desk.go` with the desk settings page at `/{owner}/{repo}/settings/desk` (GET and POST, register in `routers/web/web.go`). It enables and disables the desk: adds or removes the unit, requires the issues unit (`data-model.md` "Validation"), and creates the desk bot (T021). It edits the auto-reply (`Desk.auto_reply`), the web form toggle (`Desk.web_form_enabled`), agent teams (teams with write on the unit) and the image setting (`Desk.download_images`, default true). Desk admin only (FR-031). Each change is audited (T017, FR-037). Template in `templates/repo/desk/settings.tmpl`
- [X] T033 [US2] Add the desk queue at `GET /{owner}/{repo}/desk` in `routers/web/repo/desk.go` for agents only. It lists open requests with reporter, last activity, assignee and labels, with filters for unassigned, mine, waiting on customer and escalated. Decisions: "waiting on customer" means open with the last public comment by an agent; "escalated" means an `Escalation Link` exists. Template in `templates/repo/desk/queue.tmpl`
- [X] T034 [US2] Add a Desk tab to `templates/repo/header.tmpl` for repositories with the ServiceDesk unit, visible to agents only
- [ ] T035 [US2] Extend the issue view in `routers/web/repo/issue.go` and `templates/repo/issue/view_content/` with a desk sidebar showing reporter and participants, for agents only (FR-015)
- [X] T036 [US2] Add the internal-note checkbox to the comment form on `POST /{owner}/{repo}/issues/{index}/comments` in `routers/web/repo/issue.go`. Checked sets the internal `CommentType` (T012, FR-013). Internal notes render for agents only, with styling via `tw-*` utilities
- [X] T037 [US2] Exclude internal notes from the web issue view and from `GET /repos/{owner}/{repo}/issues/{index}/comments` for non-agents (research §5, FR-013)
- [X] T038 [US2] Create `services/servicedesk/quickaction.go`: parse `/close`, `/reopen`, `/label <name>` and `/assign @user` on their own line in a comment. Only agent authors count. Lines in quoted text are ignored. Actions run after save, and the comment is kept as written (FR-014). Leave the `/escalate` apply to US4 (T060). Add `services/servicedesk/quickaction_test.go`
- [X] T039 [US2] Call the quick-action step after the comment is saved in the web comment path in `routers/web/repo/issue.go`
- [ ] T040 [US2] Verify that agents can assign, label, close and reopen through the existing issue endpoints in `routers/web/repo/issue.go` (FR-015). Fix the permission check only if it fails; no new endpoint is added. Verify that agents receive normal notifications for new requests and replies (FR-026)
- [ ] T041 [US2] Add `GET /repos/{owner}/{repo}/service-desk/requests` in `routers/api/v1/repo/servicedesk.go` and register it in `routers/api/v1/api.go`. Query: `state`, `assigned`, `waiting_on_customer`, `escalated`, `page`, `limit`. Same permissions as the web interface (FR-041)
- [ ] T042 [US2] Add `GET` and `PATCH /repos/{owner}/{repo}/service-desk/config` in `routers/api/v1/repo/servicedesk.go` for `auto_reply`, `web_form_enabled` and `download_images`. Desk admin only (FR-041). The counters are added in the Polish phase

**Checkpoint**: User Story 2 works on its own. The queue, notes, quick actions and access rules pass the permission matrix.

---

## Phase 5: User Story 3 - Customer replies stay in the thread, including forwarded colleagues (Priority: P2)

**Goal**: Replies to the reply address or that reference a Gitea-sent message join the same request. Public replies go to every participant, with quoting that excludes internal notes.

**Independent Test**: Create a request by email. Forward the acknowledgement to a second address, which replies. Confirm the reply joins the original request, the second address becomes a CC, and the next public reply reaches it.

### Tests for User Story 3

- [ ] T043 [P] [US3] Extend `services/mailer/incoming/incoming_test.go` so `searchTokenInHeaders` returns all candidates. A desk token in `References` is not hidden by a user token in `To` (research §3)
- [ ] T044 [P] [US3] Create `tests/integration/servicedesk_threading_test.go` covering: a message to the reply address joins the request; a plain-address message with a desk reference joins it; an unknown sender is added as CC; a quoted-only message without a reference creates a new request; `To` and `Cc` addresses become CCs and get the acknowledgement; no duplicate requests (SC-004). Keep under 2 s
- [ ] T045 [P] [US3] Create `tests/integration/servicedesk_outbound_test.go` for the email channel (SC-002): each public reply is one message per recipient, `Reply-To` is the reply address, quoted text holds only the previous public message, and no internal note text appears

### Implementation for User Story 3

- [X] T046 [US3] Refactor `searchTokenInHeaders` in `services/mailer/incoming/incoming.go` to return all candidate tokens, updating its callers (research §3). Existing tests stay green
- [X] T047 [US3] Create `services/servicedesk/threading.go`: collect desk tokens from `To`, `Delivered-To`, `References` and `In-Reply-To`, and verify each with the T019 decoder. For a valid token with an existing request, add a public comment (FR-008, FR-009). If the sender is not a participant, add them as CC with `Participant.added_by` 1 (threading) (FR-010). For a token whose request was deleted or moved, create a new request at the desk address recorded for that repository, or drop the message if the desk no longer exists (contracts/email.md)
- [X] T048 [US3] Add threading as step 2 of the dispatch in `services/mailer/incoming/incoming.go`, before desk address creation (contracts/email.md)
- [X] T049 [US3] Add participants at intake in `services/servicedesk/intake.go`: `From` is the reporter, and `To` and `Cc` addresses other than the desk address become CCs (FR-006). The same address in `To` and `Cc` is one row. `Participant.email` lowercased and unique per request, `Participant.role` 0 for the reporter and exactly one per request, 1 for CC, `Participant.added_by` 0 (intake) (`data-model.md` `Participant.email`, `Participant.role`, `Participant.added_by`)
- [X] T050 [US3] A customer reply to a closed request reopens it, increments `Request.reopened_by_customer_count`, and notifies agent watchers. Automatic processes never close a request (`data-model.md` "State transitions", spec edge cases)
- [X] T051 [US3] Apply the email reply path in `services/servicedesk/threading.go`: `extractReply` gives the new part, and quick actions run only from that part and only for agent senders. Customer quick actions stay as text (FR-014, spec edge cases)
- [X] T052 [US3] Create the per-recipient public reply in `services/servicedesk/outbound.go` for the reporter and each CC. Headers follow contracts/email.md: `Reply-To` is the reply address, `In-Reply-To` and `References` carry the thread, and `Auto-Submitted` is not set. The quoted text is the previous public message only, and internal notes are excluded (FR-024, FR-025, research §9). On the first public agent reply, set `Request.first_public_reply_unix` (`data-model.md` `Request.first_public_reply_unix`)
- [X] T053 [US3] Send close and reopen notices per recipient from `services/servicedesk/outbound.go` with `Auto-Submitted: auto-generated` (FR-024, contracts/email.md)
- [X] T054 [US3] Call the outbound public reply from the agent comment save path in `routers/web/repo/issue.go` for public comments only (FR-013)
- [X] T055 [US3] Fire the `desk_request` webhook with action `replied` for public replies (contracts/webhook.md, FR-040)
- [ ] T056 [US3] Create `routers/api/v1/repo/servicedesk.go` endpoints for participants: `GET` and `POST /repos/{owner}/{repo}/service-desk/requests/{index}/participants`. POST adds a CC with `Participant.added_by` 2 (agent). Register in `routers/api/v1/api.go` (contracts/http-and-api.md, FR-041)

**Checkpoint**: User Story 3 works on its own. Threaded replies join the same request, and the email outbound channel excludes internal notes (SC-002, SC-004).

---

## Phase 6: User Story 4 - Escalate a bug to an engineering repository without granting access (Priority: P2)

**Goal**: An agent escalates a request to a repository of the same owner. Engineers' comments and close events come back to the request as internal notes.

**Independent Test**: As an agent without access to a private engineering repository, escalate a request there. Check that the issue appears with title, summary, labels and back-link. Comment and close it as an engineer, and confirm both appear on the request as internal notes.

### Tests for User Story 4

- [ ] T057 [P] [US4] Create `tests/integration/servicedesk_escalation_test.go` covering: escalation to a same-owner repository the agent cannot access creates the issue with title, summary, labels (created in the target when missing) and back-link; a missing target is refused with no issue created; re-escalation is refused; an agent who may not act on the request is refused. Engineer comments and close appear on the request as internal notes labelled with the display name, and not sent to the reporter. Keep under 2 s
- [ ] T058 [P] [US4] Create `services/servicedesk/notifier_test.go` for the notifier: returns early when no escalation link exists, copies engineer comments as internal notes, and posts a note on close

### Implementation for User Story 4

- [X] T059 [US4] Create `services/servicedesk/escalation.go` to open the target issue as the desk bot (T021): request title, agent summary, labels (created in the target when missing), and a link back. Record `Escalation Link` with `target_issue_id` unique (`data-model.md` `Escalation Link.target_issue_id`). Refuse with a clear message when the target does not exist under the owner or the agent cannot act on the request, and create nothing. Refuse re-escalation (`data-model.md` "Escalation Link", research §8). For user owners, add the bot as a collaborator on the target the first time it is needed (research §8)
- [X] T060 [US4] Apply `/escalate <owner>/<repo>` in `services/servicedesk/quickaction.go`. It runs from the web and from email replies (FR-014, US4 scenario 5)
- [X] T061 [US4] Add `POST /{owner}/{repo}/issues/{index}/escalate` in `routers/web/repo/desk.go` (register in `routers/web/web.go`). Add the escalation panel in `templates/repo/issue/view_content/` showing the escalated issue reference, title, state and link (FR-017)
- [X] T062 [US4] Create `services/servicedesk/notifier.go`. For each notifier event on an escalated issue, look up the escalation link by target issue ID and return early when none exists. Copy engineer comments to the request as internal notes labelled with the commenter's display name. Post an internal note on the request when the escalated issue closes. Never email the reporter or CC (FR-017, research §10). Verify synchronous behaviour per T004
- [X] T063 [US4] Register the desk notifier in `services/notify/notify.go` (the notifier registration point)
- [X] T064 [US4] Fire the `desk_request` webhook with action `escalated` and the escalation payload (contracts/webhook.md, FR-040)

**Checkpoint**: User Story 4 works on its own. Escalation and the engineer round trip reach the request within a minute (SC-005).

---

## Phase 7: User Story 5 - Customer follows requests in a portal (Priority: P2)

**Goal**: A customer with no account gets a sign-in link by email, sees every request on which their address is reporter or CC, and can reply and upload from the portal.

**Independent Test**: Create two requests from one address on two desks and one from a different address. Sign in with the emailed link. Confirm only the two requests are listed, with public replies only. Upload a reply from the portal and confirm it appears on the request.

### Tests for User Story 5

- [X] T065 [P] [US5] Create `services/servicedesk/portal_test.go` for the sign-in link: 32 random bytes, only the SHA-256 hash stored, expiry from `PORTAL_LINK_LIFETIME`, and single-use by conditional update
- [X] T066 [P] [US5] Create `tests/integration/servicedesk_portal_test.go` covering: the address form gives the same "check your email" response for known and unknown addresses; a valid link lists requests across both desks for that address only; a reused or expired link is refused with an offer of a new link; a portal reply or upload is added as a public comment from the address. Keep under 2 s

### Implementation for User Story 5

- [X] T067 [US5] Create `services/servicedesk/portal.go`: generate the sign-in link (32 random bytes), store `Portal Sign-in Link.token_hash` (SHA-256), set `Portal Sign-in Link.expires_unix` from `PORTAL_LINK_LIFETIME` (default 168h), and send the link by email through `services/servicedesk/outbound.go`. Consume with a conditional update on `Portal Sign-in Link.used_unix` (`WHERE used_unix = 0`) and refuse if `expires_unix` has passed (`data-model.md` "Portal Sign-in Link")
- [X] T068 [US5] In `services/servicedesk/portal.go`, set a session cookie signed with `SECRET_KEY`, holding the address and an expiry equal to the link lifetime (research §14, helpers verified in T004)
- [X] T069 [US5] In `services/servicedesk/portal.go`, list requests where the session address is a participant, across all desks, with public replies and attachments only (FR-020). Use the `Participant.email` index (`data-model.md` indexes)
- [X] T070 [US5] Create `routers/web/servicedesk/` for the portal under `/-/desk/portal`: address form (GET, POST), `signin/{secret}` (GET), list (GET), `requests/{request_id}` (GET) and `requests/{request_id}/comments` (POST, with attachments). Register in `routers/web/web.go` (contracts/http-and-api.md)
- [X] T071 [US5] Post portal replies and uploads through the same comment path as email replies, as public comments from the session address (FR-021). Portal reporters cannot edit the title (spec Assumptions)
- [X] T072 [US5] Create templates in `templates/servicedesk/portal/`: address form, sign-in result, request list and request view
- [X] T073 [US5] Register a periodic cleanup of expired sign-in rows in `services/cron` (`data-model.md` "Portal Sign-in Link")
- [ ] T074 [US5] Extend `tests/integration/servicedesk_outbound_test.go` with portal list and view assertions that no internal note text appears (SC-002, portal channel)

**Checkpoint**: User Story 5 works on its own. The portal lists only the requests the signed-in address is on.

---

## Phase 8: User Story 6 - Customer uses the web form (Priority: P2)

**Goal**: A visitor submits the desk web form and gets the same request an email from that address would create.

**Independent Test**: Enable the web form, submit name, email, subject, description and one attachment, and confirm the request matches the equivalent email.

### Tests for User Story 6

- [ ] T075 [P] [US6] Create `tests/integration/servicedesk_webform_test.go` covering: a disabled form shows "not available"; a failed captcha creates no request and re-renders with input kept; a valid submission creates a request equal to the email path (title, body, reporter, CC, attachment) and sends the acknowledgement. Keep under 2 s

### Implementation for User Story 6

- [X] T076 [US6] Add `GET` and `POST /{owner}/{repo}/desk/new` in `routers/web/repo/desk.go` (register in `routers/web/web.go`). Serve only when `Desk.web_form_enabled` is set, and otherwise show "not available" (`data-model.md` `Desk.web_form_enabled`)
- [X] T077 [US6] Verify the captcha with the existing helper in `services/context/captcha.go` and the instance captcha settings in `modules/setting/service.go`. A failed check re-renders the form with input kept
- [X] T078 [US6] Pass a valid submission to `services/servicedesk/intake.go` with `Request.source` 1 (web form) and `reporter_email` lowercased (`data-model.md` `Request.source`, `Request.reporter_email`). Name, email, subject, description and attachments follow the same rules as email
- [X] T079 [US6] Create `templates/repo/desk/new.tmpl` with name, email, subject, description, attachments and the captcha. Use `tw-*` utilities

**Checkpoint**: User Story 6 works on its own. The web form and email create equivalent requests.

---

## Phase 9: User Story 7 - Registered customers see their requests in their account (Priority: P3)

**Goal**: A sender whose address belongs to a Gitea account is attributed to that account and sees the request under **My requests**.

**Independent Test**: Create a Gitea account with a verified primary address. Send an email from that address and confirm the request is attributed to the account and listed under **My requests**.

### Tests for User Story 7

- [ ] T080 [P] [US7] Create `tests/integration/servicedesk_account_test.go` covering: a primary or activated secondary address is attributed to the account; a non-activated secondary address is not; a threaded message from such an address is posted as the account; an unknown address is attributed to the bot. Keep under 2 s

### Implementation for User Story 7

- [X] T081 [US7] In `services/servicedesk/intake.go`, resolve the sender with `models/user/email_address.go` (primary or activated secondary). Set `Request.reporter_user_id` to the account, or 0 for the bot (`data-model.md` `Request.reporter_user_id`), per FR-004
- [X] T082 [US7] In `services/servicedesk/threading.go`, post a threaded message as the sender's account when it matches (FR-011). Set `Participant.user_id` for the linked account (`data-model.md` `Participant.user_id`)
- [ ] T083 [US7] Add the **My requests** tab in `routers/web/user/home.go` and `templates/user/dashboard/`. It lists requests where `Request.reporter_user_id` is the user (FR-022)

**Checkpoint**: User Story 7 works on its own. Account-owned requests appear on the dashboard.

---

## Phase 10: User Story 8 - Images in customer emails are kept with the request (Priority: P3)

**Goal**: Inline and remote images are stored with the request. Failed images leave a placeholder that explains why.

**Independent Test**: Send an HTML email with one inline image, one working remote image and one remote URL that errors. Confirm the working images are stored, and the failing one has a placeholder with URL, status and start of response.

### Tests for User Story 8

- [X] T084 [P] [US8] Create `services/servicedesk/images_test.go` for the image policy, with an injected transport (no real loopback fetch): count limit, size limit, private and loopback refusal, placeholder content (URL, status, first 2 KB), and body links rewritten to stored copies
- [X] T085 [P] [US8] Create `tests/integration/servicedesk_images_test.go` covering: an inline image is stored and the body points to it; with `Desk.download_images` off, no remote fetch happens and the original links are kept (SC-007). Keep under 2 s

### Implementation for User Story 8

- [X] T086 [US8] Create `services/servicedesk/images.go`: store inline MIME image parts as request attachments and rewrite the Markdown to the stored copies (FR-028)
- [X] T087 [US8] In `services/servicedesk/images.go`, fetch remote images through `egress.NewSecurityPolicy("service-desk-image")` with the proxy settings, a 10 s timeout, `MAX_REMOTE_IMAGES` per message and `MAX_REMOTE_IMAGE_SIZE` per image. Refuse private, loopback and link-local addresses (FR-029, research §11)
- [X] T088 [US8] In `services/servicedesk/images.go`, store a placeholder attachment when a remote image fails or is not an image, recording URL, HTTP status and first 2 KB. Link the body to the placeholder (FR-030)
- [X] T089 [US8] Honour `Desk.download_images` (default true) in `services/servicedesk/images.go`. When off, do not fetch and keep the original links (FR-028, `data-model.md` `Desk.download_images`)
- [X] T090 [US8] Wire `images.go` into the body pipeline in `services/servicedesk/html.go` and `services/servicedesk/intake.go`

**Checkpoint**: User Story 8 works on its own. Every image is stored or has a visible placeholder.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, API spec, end-to-end coverage, and the quickstart checks

- [ ] T091 [P] Create `services/servicedesk/metrics.go` with the FR-042 counters per desk, derived from `service_desk_request` and `service_desk_escalation` (research §13): requests by source, median time to first public reply, escalations, customer reopens. Add a unit test for the median
- [ ] T092 Show the FR-042 counters on the desk settings page (`routers/web/repo/desk.go`) and in the `GET /repos/{owner}/{repo}/service-desk/config` response (`routers/api/v1/repo/servicedesk.go`)
- [ ] T093 Run `make generate-swagger` after the API changes in T041, T042 and T056, and commit the generated spec
- [ ] T094 [P] Create `tests/e2e/service-desk.test.ts` for the Desk queue (agent) and portal sign-in flows, with semantic locators and under 4 s per test (AGENTS.md)
- [ ] T095 [P] If the internal-note toggle needs client code, add it under `web_src/js/` with Vitest coverage. Otherwise skip (plan Project Structure)
- [ ] T096 Run `make fmt`, `make lint-go`, `make lint-templates`, and `make lint-js` and `make lint-css` if TS or CSS changed. Fix causes; do not disable linters
- [ ] T097 Verify the FR-037 audit rows for enable, disable, agent-team and web-form changes (quickstart "Done when")
- [ ] T098 Run the quickstart scenarios S1 to S12 in `specs/001-service-desk/quickstart.md` against a built instance and record the results
- [X] T099 Verify that every new `.go` file has the 2026 copyright header (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phase 3 to 10)**: All depend on Foundational. Ordered by priority: US1 and US2 (P1) first, then US3 to US6 (P2), then US7 and US8 (P3)
- **Polish (Final Phase)**: Depends on the stories it covers (T091 and T092 need US2 and US3 data, T094 needs US2 and US5)

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependency. MVP
- **US2 (P1)**: After Foundational. Independent of US1 at the code level. Its tests may create requests directly through models
- **US3 (P2)**: Needs US1 (acknowledgement and intake) and US2 (quick actions and agent permissions)
- **US4 (P2)**: Needs US2 (agent actions and `/escalate` context) and US3 (internal notes flow through outbound and threading)
- **US5 (P2)**: Needs US3 (portal replies use the comment and threading path) and US1 (sign-in emails use outbound)
- **US6 (P2)**: Needs US1 (web form reuses intake)
- **US7 (P3)**: Needs US1 (sender resolution in intake) and US3 (threaded attribution)
- **US8 (P3)**: Needs US1 (intake body pipeline)

### Within Each User Story

- Tests are written before implementation and must fail first
- Models before services, services before routers, routers before templates
- Core implementation before integration (webhook, API, notifier)

### Parallel Opportunities

- Setup: T002 and T003 in parallel
- Foundational: T007, T008, T009, T010 in parallel (separate model files). T020 runs alongside them
- US1 tests (T022, T023) in parallel
- Each story's test files in parallel
- After Foundational, US1 and US2 can start in parallel, and US6 and US8 can start once US1 is done
- Polish: T091, T094, T095 in parallel

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Extend isAutomaticReply tests in services/mailer/incoming/incoming_test.go"
Task: "Create tests/integration/servicedesk_intake_test.go"

# Once tests exist, implementation runs in order:
Task: "Update dispatch in services/mailer/incoming/incoming.go" (T024)
Task: "Create services/servicedesk/intake.go" (T025)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories; the permission rules in T015 are the riskiest change)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run the US1 independent test and quickstart S1 to S3
5. Deploy or demo if ready

### Incremental Delivery

1. Setup and Foundational give the base
2. Add US1 (email intake and acknowledgement), then validate
3. Add US2 (agent queue and access rules), then validate the permission matrix
4. Add US3 to US6 in priority order, validating each
5. Add US7 and US8, then Polish

Each slice can merge behind `[service_desk] ENABLED` (plan Implementation slices).

---

## Decisions taken without review

These choices were made because nobody was available to answer. Each one can be changed in review.

1. **"Waiting on customer" filter**: an open request whose last public comment is by an agent. The spec does not define it (T033).
2. **Agent helper location**: `IsAgent` lives in `services/servicedesk/desk.go` next to the desk checks, not in a separate `agent.go` (T014). The plan names no file for this helper.
3. **Remote image tests**: unit tests use an injected transport, and no integration test fetches from loopback. The egress policy blocks loopback, so a real local server would fail (T084, T085).
4. **Notifier registration**: `services/servicedesk` registers its notifier from `routers/init.go` through `servicedesk.Init()`, not from `services/notify/notify.go`. The notify package cannot import the desk package without a cycle (T063).
5. **Webhook events**: the three `desk_request` actions are placed in the stories that create them (created in US1, replied in US3, escalated in US4), so no cross-cutting phase is needed.
6. **API participants and config**: the participant endpoints are in US3 and the config endpoints in US2, because the user stories that use them are US3 and US2.
7. **No documentation tasks**: the admin guide is a delivery item outside this repository (spec Assumptions).
8. **Re-escalation**: refused, as data-model.md decides. Flagged there for review.
9. **Config location**: `ServiceDeskConfig` lives in `models/repo/repo_unit.go` beside the other unit configs, not in `models/unit` (T013).
10. **Desk bot**: named `desk-<ownerID>`. It is a bot account with login prohibited. For an organization it joins a hidden team `service-desk-bot` that includes all repositories. For a user owner it is a write collaborator on the desk repository and on escalation targets.
11. **Agents**: a user with write on the Issues or ServiceDesk unit of a desk. Repository admins have write on every unit, so they are agents too.
12. **Desk requests hidden by default**: `IssuesOptions.IncludeServiceDeskRequests` is opt-in, so dashboards and search exclude desk requests unless a caller sets it. Callers that should list requests must set it. Known gap: the notification and dashboard paths are not yet reviewed for it.
13. **Queue filters**: "waiting on customer" and "escalated" are computed in memory over the 1000 most recent open matches. Desks with more open requests than that see a partial list for these two filters.
14. **Reply threading**: replies are matched by `In-Reply-To` and `References` to a request reference `<reply-TOKEN@AppDomain>`. Each public reply to a participant is a separate message, and `In-Reply-To` is always the request reference.
15. **Body source**: a new request uses the HTML part converted to Markdown when present, so images are kept. A threaded reply uses the quote-stripped text part, so inline images in replies are not kept (known gap).
16. **Desk webhooks**: a webhook failure is logged and does not fail intake, a reply or an escalation.
17. **Portal**: the sign-in link is created and mailed only for an address that is already a participant. The response is the same either way, so the portal does not reveal who is a customer.
18. **Tests not written**: several integration tests in the task list are not written (permission matrix, threading, outbound, escalation, webform, account, notifier unit test, and the migration test T006). Not run: the e2e test (T094) and the swagger API endpoints (T041, T042, T056). See the final report.

---

## Notes

- `[P]` tasks touch different files and have no dependencies on incomplete tasks
- `[Story]` labels map each task to its user story for traceability
- Each user story is completed and tested independently
- Verify tests fail before implementing
- Commit after each task or logical group, using Conventional Commits and the `Assisted-by` trailer (AGENTS.md)

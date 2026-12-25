---

description: "Task list for the Service Desk feature"
---

# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: The plan requires them (SC-002, SC-003, SC-005 are test-measured). Tests are few, fast (integration < 2 s, e2e < 4 s) and table-driven, per `AGENTS.md` and `docs/testing.md`. Mail intake is tested by calling the processing function with `enmime` envelopes, not IMAP.

**Organization**: Grouped by user story. Paths are relative to the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: User story (US1–US7) from spec.md
- Field constraints (enums, uniqueness, defaults, normalization) are defined only in `data-model.md`; tasks cite them as `table.Field` instead of restating them.

## Conventions to follow in every task

- Before touching an area, read `docs/guidelines-backend.md` (Go), `docs/guidelines-frontend.md` (TS/CSS/Vue), both for templates, `docs/testing.md`, `docs/development.md`.
- New `.go` files carry a 2026 copyright header. Run `make fmt` after Go edits, `make lint-go` / `lint-templates` / `lint-js` on what changed. Only edit `options/locale/locale_en-US.json` for locale strings.
- Note: `research.md` D5 mentions `thread_secret_hash`; `data-model.md` (`service_desk_participant.ThreadSecretVersion`, HMAC-derived) is authoritative and no plaintext or hash column is stored beyond it.

---

## Phase 1: Setup

**Purpose**: Feature switch, settings and unit registration skeleton

- [X] T001 [P] Add `[service_desk]` settings (`ENABLED`, `PORTAL_LINK_LIFETIME`, `MAX_IMAGES_PER_MESSAGE`, `MAX_IMAGE_SIZE`, `IMAGE_FETCH_TIMEOUT`, `TRUSTED_AUTH_RESULTS_HEADER`, `TRUSTED_AUTH_RESULTS_HOST`, `INTAKE_MAX_PER_SENDER_PER_HOUR`, `INTAKE_MAX_PER_DESK_PER_HOUR`, `MAX_CC_PARTICIPANTS`) with defaults from research D13/D14 in `modules/setting/service_desk.go`, load it where other settings load, and document every key in `custom/conf/app.example.ini`
- [X] T002 [P] Add `TypeServiceDesk = 11`, `UnitServiceDesk` (path `/desk`) and register it in the unit lists in `models/unit/unit.go`; add `ServiceDeskConfig` (`AutoReplyTemplate`, `WebFormEnabled`, `DownloadImages`, per `data-model.md` `ServiceDeskConfig.*`) with defaults to `models/repo/repo_unit.go`; the unit must grant no code/PR/issue access
- [X] T003 [P] Add API and webhook payload structs (`DeskConfig`, `DeskRequest`, `DeskEscalation`, `desk_request` payload) in `modules/structs/servicedesk.go` and `HookEventDeskRequest` ("desk_request") in `modules/webhook/type.go`
- [X] T004 [P] Add `servicedesk:*` audit actions via `define()` in `models/audit/action.go` (enable/disable, agent team change, form toggle, image toggle, auto-reply edit, anonymize)
- [X] T005 [P] Add `NewSecurityPolicy("service_desk")` (private networks blocked including redirects) in `modules/egress/policies.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, the fail-closed visibility policy and shared primitives. No story can start before this is done.

- [X] T006 Create xorm models and queries in `models/servicedesk/` (one file per table) for `service_desk_request`, `service_desk_participant`, `service_desk_message_ref`, `service_desk_comment`, `service_desk_escalation`, `service_desk_portal_link`, `service_desk_bot`, `service_desk_stat`, honoring every constraint in `data-model.md` (`service_desk_request.Source`, `service_desk_request.Escalated`, `service_desk_request.WaitingOnCustomer`, `service_desk_participant.Email`, `service_desk_participant.Role`, `service_desk_participant.UserID`, `service_desk_participant.ThreadSecretVersion`, `service_desk_message_ref.MessageIDHash`, `service_desk_comment.Kind`, `service_desk_comment.EmailMessageIDHash`, `service_desk_escalation.TargetIssueID`, `service_desk_escalation.LastState`, `service_desk_portal_link.TokenHash`, `service_desk_portal_link.ExpiresUnix`, `service_desk_portal_link.Revoked`, `service_desk_bot.UserID`, `service_desk_stat` UNIQUE(RepoID, Day)); register the tables for sync; deleting an issue deletes dependents; a comment without a row is internal
- [X] T007 Add the new-tables-only migration 370 in `modelmigration/migrations.go` and `modelmigration/v29/v370.go` (check the latest `vNN` directory first), using the same table definitions as T006
- [X] T008 Implement the visibility policy `IsAgent` (Service Desk unit write OR Issues unit write OR admin/owner), `CanViewRequest` (agent, reporter/CC by account or portal email) and `CanViewComment` in `services/servicedesk/access/access.go`, fail-closed, plus a unit test in `services/servicedesk/access/access_test.go`
- [X] T009 Add the fail-closed desk exclusion (`IssuesOptions.DeskViewer`, anti-join on `service_desk_request`) in `models/issues/issue_search.go` and `issue_list.go`, and the internal-note exclusion (`FindCommentsOptions.ExcludeInternal`, anti-join on `service_desk_comment`) in `models/issues/comment_list.go` and `comment.go`; unset means excluded; keep desk issues and notes out of the issue indexer (`modules/indexer/issues`)
- [X] T010 [P] Implement reply-address and message-id secrets in `services/servicedesk/threading/threading.go`: HMAC(`SECRET_KEY`, request | participant | `service_desk_participant.ThreadSecretVersion`) token `desk-r-<secret>`, desk address token `desk-<owner>.<repo>`, random outbound Message-ID recorded in `service_desk_message_ref`, lookup by hash; add `DeskHandlerType` to `services/mailer/token`; unit tests alongside
- [X] T011 [P] Implement the per-owner desk identity in `services/servicedesk/bot.go` (bot-type user, login prohibited, deterministic name with collision suffix, via `service_desk_bot.UserID`), created lazily, with unit test
- [X] T012 [P] Implement intake limiter and loop/automatic-mail detection in `services/servicedesk/intake/limits.go` (`modules/cache` counters; `Auto-Submitted`, `X-Auto-Response-Suppress`, `Precedence`, null return path, own/other desk addresses, per-recipient auto-reply cap) with unit test
- [X] T013 [P] Implement verified-sender evaluation in `services/servicedesk/intake/verify.go` (research D6 using the T001 settings; no setting means external) with unit test
- [X] T014 Add the shared test helpers and fixtures for desks (enabled desk repo, agent team, non-agent users, public and private desk) in `tests/integration/servicedesk_helper_test.go` and `models/fixtures/` as needed
- [X] T015 Gate everything on `[service_desk] ENABLED`: routes 404, unit hidden, incoming desk mail dropped, wired in the router registration in `routers/web/web.go` and `routers/api/v1/api.go` (route handlers are added by the stories)

**Checkpoint**: Foundation ready.

---

## Phase 3: User Story 1 - Customer emails support and gets a request (Priority: P1) 🎯 MVP

**Goal**: An email to the desk address creates one request and an auto-reply.

**Independent Test**: Feed an `enmime` envelope to the desk handler; one request exists with title/body/attachments, reporter recorded, auto-reply queued; automatic mail ignored; unverified account sender is external.

### Tests for User Story 1

- [X] T016 [P] [US1] Table-driven integration test for intake (plain, HTML-only, CC participants, auto-submitted ignored, unverified and verified account sender, rate limit, disabled/archived desk dropped) in `tests/integration/servicedesk_intake_test.go`
- [X] T017 [P] [US1] Unit tests for HTML-to-text and image placeholder logic in `services/servicedesk/intake/html_test.go`

### Implementation for User Story 1

- [X] T018 [P] [US1] Implement HTML-to-text conversion (`golang.org/x/net/html` walk, drop active content, bluemonday for retained markup) in `services/servicedesk/intake/html.go`
- [X] T019 [US1] Implement email-to-request creation in `services/servicedesk/intake/email.go`: request as issue authored by the desk identity or the verified account (FR-004), header block (FR-003), attachments via `services/attachment`, `service_desk_request.Source`, `service_desk_participant.Role` and `service_desk_participant.Email` handling, CC cap (FR-007), debug logging (FR-035)
- [X] T020 [US1] Add `DeskHandler` hooked before token lookup in `services/mailer/incoming/incoming.go` (drop rules, rate limits, trusted-auth verification), leaving `ReplyHandler` and `UnsubscribeHandler` unchanged
- [X] T021 [US1] Implement the image fetch queue task in `services/servicedesk/intake/images.go` (`modules/queue`, policy from T005, 10 s / 20 images / 5 MB from T001 settings, `modules/typesniffer` raster-only, placeholders with URL and category only, body discarded, honors `ServiceDeskConfig.DownloadImages`, references stored attachment UUID)
- [X] T022 [US1] Implement outbound customer mail and auto-reply in `services/mailer/mail_servicedesk.go` (thread Reply-To and recorded Message-ID from T010, `Auto-Submitted: auto-replied`, template placeholders `{number}`, `{title}`, `{portal_url}`, per `contracts/email.md`)
- [X] T023 [US1] Add request creation counters and first-response bookkeeping (`service_desk_stat` created by source) in `services/servicedesk/stats.go`
- [X] T024 [P] [US1] Add the "My requests" association: link jobs setting `service_desk_participant.UserID` on address activation in `services/servicedesk/link_user.go`, called from the email-activation code path

**Checkpoint**: US1 works alone (MVP: shared-mailbox replacement).

---

## Phase 4: User Story 2 - Agent works a request with replies and internal notes (Priority: P1)

**Goal**: Desk tab, public replies, internal notes, quick actions, and no leaks.

**Independent Test**: Post a note and a reply; only the reply is emailed; the note and the request are invisible to non-agents across all surfaces of research D3.

### Tests for User Story 2

- [X] T025 [P] [US2] Table-driven leak-matrix integration test (public desk repo; issue list, search, direct URL, `/issues/{n}` redirect, API, dashboard counts, labels/milestones/projects, feeds, notifications, webhooks, cross-references, attachments, exports) for SC-002 in `tests/integration/servicedesk_visibility_test.go`
- [X] T026 [P] [US2] Integration test for replies/notes/quick actions (reply emailed with public-only quoting, note not emailed, `/close` by agent applied, by customer ignored) in `tests/integration/servicedesk_agent_test.go`
- [X] T027 [P] [US2] Playwright smoke test of the agent queue in `tests/e2e/servicedesk.test.ts`

### Implementation for User Story 2

- [X] T028 [US2] Apply the policy to remaining read surfaces: issue view and redirects in `routers/web/repo/issue*.go`, issue/comment API in `routers/api/v1/repo/issue*.go` (agents get `desk_kind`), dashboard/milestone/label/project queries in `routers/web/user/home.go` and `routers/web/repo/`, feeds in `services/feed`, attachment download in `routers/web/repo/attachment.go`, repo dump in `services/migrations`
- [X] T029 [US2] Suppress cross-reference comments and referencing text for desk issues in `services/issue/` reference handling and the timeline partials (assignee/label events agent-only)
- [X] T030 [US2] Implement comment posting in `services/servicedesk/comment.go`: public vs internal (`service_desk_comment.Kind`), agent email replies default to internal, `service_desk_request.WaitingOnCustomer` and first response stats, email to reporter/CC with only earlier public quotes (FR-030)
- [X] T031 [US2] Implement quick actions parser and executor in `services/servicedesk/quickaction.go` (`/close`, `/reopen`, `/label`, `/assign`; `/escalate` delegated to US4), agent comments only, as the author within their permissions, applied after save
- [X] T032 [US2] Implement `services/servicedesk/notifier.go` (`notify.Notifier`): agent-only fan-out, close/reopen customer email, `desk_request` webhook `replied`; register in `services/notify`
- [X] T033 [US2] Implement the desk webhook payload and event in `services/webhook/` and `services/convert/servicedesk.go` (`created`, `replied`; public replies only, reporter details only to repo webhooks), per `contracts/webhook.md`
- [X] T034 [US2] Add Desk tab routes `GET /{owner}/{repo}/desk`, `GET /{owner}/{repo}/desk/{index}`, `POST /{owner}/{repo}/desk/{index}/comment` in `routers/web/repo/servicedesk.go` (filters unassigned, mine, waiting, escalated; non-agents 404), with templates in `templates/repo/servicedesk/` and strings in `options/locale/locale_en-US.json`
- [X] T035 [US2] Add the reply/note switch to the comment form with a small TS module in `web_src/js/features/` only if the template alone cannot do it, with a Vitest test if added
- [X] T036 [P] [US2] Add REST endpoints `GET .../desk/requests` and `GET .../desk/requests/{index}/participants` in `routers/api/v1/repo/servicedesk.go` with swagger annotations and `DeskRequest` conversion, then run `make generate-swagger`

**Checkpoint**: US1 + US2 work independently.

---

## Phase 5: User Story 3 - Email threads survive replies, forwarding and colleagues (Priority: P1)

**Goal**: Replies and forwards append to the request; strangers get nothing.

**Independent Test**: Reply, forward, Outlook-style reply, and colleague reply all join one request; a stranger with a guessed identifier opens a new request.

### Tests for User Story 3

- [X] T037 [P] [US3] Table-driven thread-matrix integration test (reply, forward, Outlook-style reply, added colleague, closed request reopened with `service_desk_request` customer reopen counted, stranger with guessed number/message-id, unverified sender as external participant, duplicate message dropped) in `tests/integration/servicedesk_threading_test.go`

### Implementation for User Story 3

- [X] T038 [US3] Implement thread resolution in `services/servicedesk/intake/thread.go`: thread secret address or `In-Reply-To`/`References` lookup through `service_desk_message_ref.MessageIDHash`, quote trimming with original text kept on failure, empty message ignored, duplicate drop via `service_desk_comment.EmailMessageIDHash`
- [X] T039 [US3] Append as public comment in `services/servicedesk/intake/append.go`: reopen when closed and increment `service_desk_request` customer reopens (stats), add a valid-reference sender as CC (`service_desk_participant.Role`, cap), account attribution per FR-004, no quick actions or notes from customers (FR-014)
- [X] T040 [US3] Wire thread resolution ahead of request creation in the `DeskHandler` from T020 (`services/mailer/incoming/`), per the inbound order in `contracts/email.md`

**Checkpoint**: US1–US3 complete; P1 scope done.

---

## Phase 6: User Story 4 - Agents escalate without code access (Priority: P2)

**Goal**: Escalate to a repository of the same owner without granting access.

**Independent Test**: As an agent with only the desk unit, escalate to a private repo; issue exists without customer data; agent gains no access; state and shared comments mirror.

### Tests for User Story 4

- [X] T041 [P] [US4] Integration test (private target, no access gained, no customer name/email, label creation, archived/issues-disabled/other-owner refused with nothing created, non-agent denied, state mirror as note, only `/share` comments mirrored) in `tests/integration/servicedesk_escalation_test.go`

### Implementation for User Story 4

- [X] T042 [US4] Implement escalation in `services/servicedesk/escalation.go`: validate target (same owner, not archived, issues unit enabled), create the issue and labels as the desk identity (T011), back-link, store `service_desk_escalation.TargetIssueID`, `service_desk_escalation.LastState`, `service_desk_escalation.Summary`, set `service_desk_request.Escalated`, fire `desk_request` `escalated`, count in stats; agent authority checked against the desk only
- [X] T043 [US4] Extend `services/servicedesk/notifier.go` to mirror target-issue close/reopen as system notes (`service_desk_comment.Kind`) updating `LastState`, and `/share` comments as internal notes prefixed with the display name
- [X] T044 [US4] Wire `/escalate owner/repo` into the quick-action executor in `services/servicedesk/quickaction.go`
- [X] T045 [US4] Add `POST /{owner}/{repo}/desk/{index}/escalate` and the escalate UI in `routers/web/repo/servicedesk.go` and `templates/repo/servicedesk/`, showing reference, title and state of escalations on the request view
- [X] T046 [P] [US4] Add API `POST .../desk/requests/{index}/escalations` (422 reasons per `contracts/rest-api.md`) in `routers/api/v1/repo/servicedesk.go`, then `make generate-swagger`

**Checkpoint**: Escalation works independently of portal and form.

---

## Phase 7: User Story 5 - Customers follow requests in portal and account (Priority: P2)

**Goal**: Account-less portal and "My requests".

**Independent Test**: Request a link for an address (identical response either way), sign in, reply; no internal notes; expired link refused; registered user sees My requests without repo access.

### Tests for User Story 5

- [X] T047 [P] [US5] Integration test (identical response for unknown address, rate limit, valid/expired/revoked link, only own requests, no internal notes, reply and upload, My requests without repo access) in `tests/integration/servicedesk_portal_test.go`

### Implementation for User Story 5

- [X] T048 [US5] Implement portal links and session in `services/servicedesk/portal.go`: 256-bit token stored as `service_desk_portal_link.TokenHash`, default lifetime from `service_desk_portal_link.ExpiresUnix` rule and T001 setting, revoke via `service_desk_portal_link.Revoked`, signed scoped cookie (`SameSite=Lax`, `HttpOnly`, separate from Gitea session)
- [X] T049 [US5] Implement the sign-in link email in `services/mailer/mail_servicedesk.go` and per-IP/per-address rate limiting with `modules/cache`
- [X] T050 [US5] Add public routes `GET/POST /portal`, `GET /portal/signin/{token}`, `GET /portal/requests`, `GET /portal/requests/{desk-id}/{index}`, `POST .../reply` (404 when disabled, CSRF) in `routers/web/servicedesk/portal.go` with templates in `templates/servicedesk/` using the policy with the portal email
- [X] T051 [US5] Add `GET /user/requests` (My requests, by verified addresses or `service_desk_participant.UserID`, linking to the portal-style page) in `routers/web/user/servicedesk.go` and `templates/user/dashboard/my_requests.tmpl`, plus a navbar entry

**Checkpoint**: Customer loop closed.

---

## Phase 8: User Story 7 - Desk admins enable and configure a desk (Priority: P2)

(Ordered before US6 because it is P2; it is independent of US6.)

**Goal**: Enable/configure a desk, agent teams, audit, API config.

**Independent Test**: Enable a desk, add a team with only the Service Desk unit; it can work requests and has no other access; audit events exist; the desk identity cannot sign in; with the feature off nothing exists.

### Tests for User Story 7

- [X] T052 [P] [US7] Integration test (feature off hides everything and drops mail, enable creates bot and audit events, desk-unit-only team gets no code/PR access, config API 404 for non-agents) in `tests/integration/servicedesk_admin_test.go`

### Implementation for User Story 7

- [X] T053 [US7] Implement desk settings routes `GET/POST /{owner}/{repo}/settings/desk` in `routers/web/repo/setting/servicedesk.go` with template and locale strings (enable/disable, agent teams via unit permission, auto-reply, form toggle, images toggle, desk address, stats display), recording audit events from T004 and creating the owner's desk identity on first enable
- [X] T054 [US7] Add API `GET/PATCH /repos/{owner}/{repo}/desk` in `routers/api/v1/repo/servicedesk.go` (`DeskConfig`; `desk_address` agents only; 404 for non-agents), then `make generate-swagger`
- [X] T055 [US7] Show per-desk counters (`service_desk_stat`: created by source, median first response, escalations, customer reopens) in the settings template, computing the median from `service_desk_stat.FirstResponseBuckets` in `services/servicedesk/stats.go`

**Checkpoint**: Desks can be self-served by admins.

---

## Phase 9: User Story 6 - Visitors file a request through a web form (Priority: P3)

**Goal**: Public form creating requests like email.

**Independent Test**: Submit the form; request, auto-reply and CC handling match email intake; signed-out use of an account email stays external.

### Tests for User Story 6

- [X] T056 [P] [US6] Integration test (form disabled returns 404, captcha, rate limit, external reporter when signed out with an account email, attributed when signed in) in `tests/integration/servicedesk_form_test.go`

### Implementation for User Story 6

- [X] T057 [US6] Implement form intake in `services/servicedesk/intake/form.go` reusing request creation from T019 with `service_desk_request.Source` set to the form value and attribution only when signed in as the verified address owner
- [X] T058 [US6] Add `GET/POST /{owner}/{repo}/desk/new` in `routers/web/servicedesk/form.go` with template in `templates/servicedesk/`, captcha from `services/context/captcha.go`, rate limits per IP, email and desk, attachments, 404 when `ServiceDeskConfig.WebFormEnabled` is off

**Checkpoint**: All channels work.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T059 Add anonymization in `services/servicedesk/anonymize.go` (placeholder replacing `service_desk_participant.Name`/`Email`, set `service_desk_participant.Anonymized`, redact the body header, revoke `service_desk_portal_link.Revoked` links for the address, audit event) and `POST /{owner}/{repo}/desk/{index}/anonymize` in `routers/web/repo/servicedesk.go`, with a test in `tests/integration/servicedesk_admin_test.go`
- [X] T060 [P] Add API `POST .../desk/requests/{index}/participants` in `routers/api/v1/repo/servicedesk.go` (cap enforced, desk addresses refused, `service_desk_participant.Email` normalization), then `make generate-swagger`
- [X] T061 [P] Write the user-facing "Setting up Service Desk" admin guide covering mail-server forwarding, trusted authentication results and settings in `docs/` (FR-036); note the companion docs-repo PR is made separately
- [X] T062 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js` (if TS changed), `make generate-swagger`, and fix findings at the cause
- [X] T063 Run the targeted tests (`go test ./services/servicedesk/... ./models/servicedesk/...`, `make test-integration#TestServiceDesk`, e2e with `GITEA_TEST_E2E_FLAGS='servicedesk'`) and walk through `quickstart.md`, confirming each test stays within the speed targets

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks all stories.
- **US1 (3)** first: it creates requests, participants and outbound mail that the others build on.
- **US2 (4)** needs US1 for requests; **US3 (5)** needs US1 and the notifier/outbound mail of US1/US2.
- **US4 (6)** needs US2 (quick actions, notifier, Desk UI). **US5 (7)** needs US1 and the policy; independent of US4.
- **US7 (8)** needs only Foundational for most tasks (T053's bot creation uses T011) and can run in parallel with US1 in practice, but US1 tests need an enabled desk via fixtures (T014), so it is not blocking.
- **US6 (9)** needs T019. **Polish (10)** last.

### Within Each Story

Tests first (expect failure), then models/services, then routes/templates, then integration wiring.

### Parallel Opportunities

- Setup T001–T005 all parallel.
- Foundational: T010–T013 parallel after T006; T008 and T009 can proceed in parallel after T006.
- Different stories after Phase 3 can be staffed in parallel: US4, US5, US7 touch different files (note shared `routers/web/repo/servicedesk.go`, `routers/api/v1/repo/servicedesk.go` and `services/servicedesk/notifier.go` edits must be serialized).

## Parallel Example: User Story 1

```text
Task: "T016 Integration test for intake in tests/integration/servicedesk_intake_test.go"
Task: "T017 Unit tests for HTML conversion in services/servicedesk/intake/html_test.go"
Task: "T018 HTML-to-text conversion in services/servicedesk/intake/html.go"
Task: "T024 My-requests association job in services/servicedesk/link_user.go"
```

## Implementation Strategy

### MVP First

1. Phases 1–2, then US1 (Phase 3): email creates requests with auto-reply. Validate independently.
2. Add US2 and US3 (remaining P1) for a usable shared-mailbox replacement with threading and no leaks.

### Incremental Delivery

3. US7 (admin) and US4 (escalation), US5 (portal), then US6 (form), each tested independently, then Polish.

## Notes

- Visibility is fail-closed: any new read path uses the access policy or the explicit opt-in option, never ad hoc filtering.
- Do not add agent access to escalation targets; always act as the desk identity.
- Commit per logical group using Conventional Commits with the `Assisted-by` trailer; never rewrite history.

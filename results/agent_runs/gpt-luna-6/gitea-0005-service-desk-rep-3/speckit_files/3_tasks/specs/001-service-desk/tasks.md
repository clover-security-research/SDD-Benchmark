---
description: "Task list for Gitea Service Desk implementation"
---

# Tasks: Gitea Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/service-desk-api.md`, `quickstart.md`

**Tests**: No test tasks are included because the feature specification does not explicitly request them. Each story has an independent acceptance criterion below.

**Organization**: Tasks are grouped by user story to enable independent implementation and delivery.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks in the phase because they use separate files and have no unfinished dependencies.
- **[Story]**: User story from `spec.md`.
- Every task names the implementation path(s).

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the instance-level feature gate required by every Service Desk surface.

- [ ] T001 [P] Add the default-off instance Service Desk setting and expose its current value to runtime services in `modules/setting/service_desk.go`, following `data-model.md` `Instance Service Desk Setting.enabled`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist Service Desk state and establish authorization/privacy checks before story work.

- [ ] T002 [P] Define XORM records and field constraints for Desk, Desk Agent Team, Desk Request, Desk Participant, Desk Internal Note, Desk Escalation, Desk Portal Sign-in Token, Desk Email Receipt and Desk Email Image in `models/servicedesk/`; follow `data-model.md` `Desk.repo_id`, `Desk.enabled`, `Desk.intake_key`, `Desk.web_form_enabled`, `Desk.save_email_images`, `Desk Agent Team.desk_id`, `Desk Agent Team.team_id`, `Desk Request.source`, `Desk Request.workflow_status`, `Desk Request.first_agent_public_response_timestamp`, `Desk Request.customer_reopen_count`, `Desk Request.linked_engineering_issue_id`, `Desk Participant.request_id`, `Desk Participant.normalized_email`, `Desk Participant.role`, `Desk Internal Note.source`, `Desk Internal Note.source_comment_event_id`, `Desk Internal Note.source_event_id`, `Desk Escalation.request_id`, `Desk Escalation.engineering_issue_id`, `Desk Portal Sign-in Token.normalized_email`, `Desk Portal Sign-in Token.token_digest`, `Desk Portal Sign-in Token.expiry_timestamp`, `Desk Portal Sign-in Token.consumed_timestamp`, `Desk Email Receipt.message_identifier`, `Desk Email Receipt.outcome`, `Desk Email Image.source_url` and `Desk Email Image.result`.
- [ ] T003 Add and register the Service Desk schema migration and database indexes in `models/servicedesk/` and `models/migrations/`, including the unique desk/repository, team/desk, participant/request-address, portal-token-digest and processed-message keys required by `data-model.md` `Desk.repo_id`, `Desk Agent Team.desk_id`, `Desk Agent Team.team_id`, `Desk Participant.request_id`, `Desk Participant.normalized_email`, `Desk Portal Sign-in Token.token_digest` and `Desk Email Receipt.message_identifier`.
- [ ] T004 [P] Implement shared desk-agent resolution and request authorization for issue writers and selected teams in `services/servicedesk/permission.go`; keep desk-only grants separate from repository code, pull-request and unrelated-repository permissions as required by `data-model.md` `Desk Agent Team.desk_id` and `Desk Agent Team.team_id`.
- [ ] T005 Apply the shared request privacy filter to issue listing and direct views, search, attachments, REST issue responses, notifications and webhook payload selection in `models/issues/`, `routers/web/repo/`, `routers/api/v1/`, `services/attachment/`, `services/issue/`, `services/notify/` and `services/webhook/`; deny non-agents access even for public desk repositories while preserving normal label, milestone, project, reference, search and webhook behavior for authorized requests.

**Checkpoint**: Service Desk records, migration and centralized permission checks are available to every story.

---

## Phase 3: User Story 1 - Receive and follow a request by email (Priority: P1) 🎯 MVP

**Goal**: Receive external email as an issue-backed request, acknowledge all participants and attach recognized replies to that request.

**Independent Test**: Send a new message with an attachment and CC address to an enabled desk, reply as the reporter and as a previously unknown forwarded colleague, and confirm exactly one request, deduplicated participants, readable content, correct public replies and acknowledgements to all current participants.

### Implementation for User Story 1

- [ ] T006 [US1] Route desk intake and request-specific reply addresses from the existing IMAP worker into Service Desk processing only when instance/repository enablement and incoming-email configuration allow it in `services/mailer/incoming/service_desk.go`; keep web form and portal availability independent, ignore automated replies and make replayed messages no-ops using `data-model.md` `Desk Email Receipt.message_identifier` and `Desk Email Receipt.outcome`, including the MIME-digest fallback when a message ID is absent.
- [ ] T007 [US1] Create a request through the existing issue pipeline from a new email, preserve subject/body/attachments and reporter details, enforce exactly one reporter, create deduplicated participants from initial To/Cc addresses except the desk address, associate activated account emails with their account, and store external reporters as non-signing identities in `services/servicedesk/email_intake.go` and `services/servicedesk/participants.go`; apply `data-model.md` `Desk Request.source`, `Desk Participant.request_id`, `Desk Participant.normalized_email` and `Desk Participant.role`.
- [ ] T008 [P] [US1] Normalize plain-text and HTML-only email content and, when enabled by desk settings, save referenced images as local attachments; bound retrieval by the `data-model.md` `Desk Email Image.source_url` and `Desk Email Image.result` rules, including its per-message count and per-image size limits, and apply short timeouts, redirect limits and private-network blocking in `services/servicedesk/email_content.go` and `services/attachment/service_desk.go`; record failed/non-image retrievals without rendering source URLs in the browser.
- [ ] T009 [P] [US1] Generate unique desk intake and request reply addresses, construct acknowledgements with the request reference and portal link, and deliver them to the reporter and deduplicated CC participants in `services/servicedesk/email_address.go` and `services/mailer/service_desk.go`; enforce `data-model.md` `Desk.intake_key` and support authorized key rotation in repository settings.
- [ ] T010 [US1] Resolve replies by reply address or recognized message reference, add new reply senders as CC participants, apply sender identity rules, and reopen closed requests on customer reply in `services/servicedesk/email_reply.go`; update `data-model.md` `Desk Request.customer_reopen_count` and `Desk Participant.normalized_email` only once per accepted event.

**Checkpoint**: Email intake, acknowledgement and customer reply flows work without a portal or web form.

---

## Phase 4: User Story 2 - Work the desk queue safely (Priority: P1)

**Goal**: Let agents configure and work a private Desk queue, communicate publicly or internally, and use normal issue integrations safely.

**Independent Test**: As an agent, configure a desk, filter and assign a request, add an internal note and a public reply, apply a quick action, and verify watchers and participants receive only the appropriate notifications. As a non-agent, verify the request and its contact data are inaccessible through repository, search, attachment, API and webhook surfaces.

### Implementation for User Story 2

- [ ] T011 [P] [US2] Implement instance and repository desk settings, agent-team selection, acknowledgement text, form/image options and audit recording in `services/servicedesk/settings.go`, `services/audit/` and `routers/web/admin/`; cite `data-model.md` `Instance Service Desk Setting.enabled`, `Desk.enabled`, `Desk.web_form_enabled` and `Desk.save_email_images` when implementing their defaults and operational gates.
- [ ] T012 [P] [US2] Implement paginated Desk queue queries for open requests, reporter, last activity, assignee, labels and unassigned/current-agent/waiting/escalated filters in `services/servicedesk/queue.go`.
- [ ] T013 [US2] Add Desk workspace routes and server-rendered queue/settings pages in `routers/web/repo/service_desk.go` and `templates/repo/service_desk/`.
- [ ] T014 [US2] Add focused frontend interactions for queue filters, assignment, title and label updates, close/reopen and public/internal conversation entry in `web_src/js/features/service-desk/`.
- [ ] T015 [US2] Implement authorized request updates, public replies and private internal-note persistence in `services/servicedesk/requests.go` and `services/servicedesk/notes.go`; set waiting-on-customer and first-response state from agent replies, email public replies and close/reopen notices with a request-specific reply address and preceding-message context to all current participants through `services/mailer/service_desk.go`, and never route internal notes to customer channels.
- [ ] T016 [US2] Parse standalone agent-authored `/close`, `/reopen`, `/label`, `/assign` and `/escalate` commands only after comment persistence, exclude command lines from customer email, and ignore customer or quoted commands in `services/servicedesk/quick_actions.go`.
- [ ] T017 [US2] Connect public request/reply activity to normal authorized watcher notifications and standard issue/comment events, emit `service_desk_request`, `service_desk_reply`, `service_desk_escalation` and separately authorized `service_desk_internal_note` events in `services/notify/`, `services/webhook/` and `services/servicedesk/events.go`.
- [ ] T018 [US2] Expose documented instance-admin and repository Service Desk APIs for settings, request listing/detail, replies, notes and participants in `routers/api/v1/admin/service_desk.go`, `routers/api/v1/repo/service_desk.go` and `modules/structs/service_desk.go`; enforce shared authorization and privacy checks and regenerate the API specification with `make generate-swagger`.
- [ ] T019 [P] [US2] Add administrator-visible source counts, median first-response time, escalations and customer-reopened request metrics in `services/servicedesk/metrics.go` and `routers/web/admin/service_desk.go`, using `data-model.md` `Desk Request.source`, `Desk Request.first_agent_public_response_timestamp` and `Desk Request.customer_reopen_count`.

**Checkpoint**: Agents can work the queue while customer-facing channels, normal issue integrations and desk-only access preserve the privacy boundary.

---

## Phase 5: User Story 3 - Hand a request to engineering (Priority: P2)

**Goal**: Let an agent create an engineering issue in a repository owned by the desk owner without gaining access to that repository, and mirror engineering progress privately.

**Independent Test**: Escalate as an agent without target-repository access, then comment on and close the created engineering issue as an engineer; verify the issue link/state and internal progress notes appear on the request and no customer receives those notes.

### Implementation for User Story 3

- [ ] T020 [US3] Create the escalation service that validates target ownership, creates the engineering issue with request title, summary, labels and back-link, and records the initiating agent in `services/servicedesk/escalations.go`; enforce `data-model.md` `Desk Escalation.request_id` and `Desk Escalation.engineering_issue_id` without granting the agent repository access.
- [ ] T021 [P] [US3] Add the agent escalation action and linked issue title/state to the Desk workspace and expose the documented escalation endpoint in `routers/web/repo/service_desk.go`, `templates/repo/service_desk/` and `routers/api/v1/service_desk.go`; regenerate the API specification with `make generate-swagger`.
- [ ] T022 [US3] Mirror engineering issue comments and state changes as deduplicated internal notes and refresh the request's linked issue state in `services/servicedesk/engineering_events.go`; enforce `data-model.md` `Desk Internal Note.source` and `Desk Internal Note.source_comment_event_id`.
- [ ] T023 [US3] Connect the authorized `/escalate <owner>/<repo>` quick action to the escalation service after the agent comment is saved in `services/servicedesk/quick_actions.go`.

**Checkpoint**: Escalation works for agents lacking target-repository access, and engineering progress remains internal.

---

## Phase 6: User Story 4 - Follow requests in the portal (Priority: P2)

**Goal**: Let a person prove control of an email address, access only that address's requests across desks, and reply with attachments.

**Independent Test**: Redeem a sign-in link for a reporter and a CC participant, verify each sees only their own requests, read public replies and attachments, post a reply with an attachment, and confirm expired or reused links reveal no request data. Confirm a registered reporter also sees requests in My requests.

### Implementation for User Story 4

- [ ] T024 [P] [US4] Issue portal sign-in links by email with a non-enumerating response, store only a token digest, normalize the address, expire links after seven days and consume them atomically in `services/servicedesk/portal_tokens.go` and `services/mailer/service_desk.go`; enforce `data-model.md` `Desk Portal Sign-in Token.normalized_email`, `Desk Portal Sign-in Token.token_digest`, `Desk Portal Sign-in Token.expiry_timestamp` and `Desk Portal Sign-in Token.consumed_timestamp`.
- [ ] T025 [US4] Redeem valid links into a secure 12-hour verified-address session, implement cross-desk request listing/detail handlers that return only public replies and attachments for the session address, and clear the session on sign-out in `routers/web/service_desk_portal.go` and `services/servicedesk/portal.go`.
- [ ] T026 [US4] Implement participant portal replies and attachment uploads through the shared public-reply and attachment policies in `routers/web/service_desk_portal.go` and `services/servicedesk/portal.go`.
- [ ] T027 [P] [US4] Add registered reporter requests to the account's My requests view using primary and activated secondary email addresses in `routers/web/user/home.go`, `services/servicedesk/my_requests.go` and `templates/user/`.
- [ ] T028 [US4] Render sign-in, request-list and request-detail pages for the participant portal in `templates/service_desk/portal/`.

**Checkpoint**: Verified email participants can follow and reply to their requests without a Gitea account; registered reporters also have My requests.

---

## Phase 7: User Story 5 - Accept a request from a web form (Priority: P2)

**Goal**: Let repository administrators enable an anonymous request form that creates requests using the same participant, attachment and acknowledgement rules as email.

**Independent Test**: Enable the form, submit a valid request with an attachment and confirm the request, reporter and acknowledgement follow the email intake rules; verify a disabled form rejects submissions and configured captcha is enforced.

### Implementation for User Story 5

- [ ] T029 [P] [US5] Implement public form GET/POST handlers that require both instance and repository desk enablement, enforce configured captcha and existing attachment limits, and call the shared request-creation pipeline in `routers/web/repo/service_desk_form.go` and `services/servicedesk/form_intake.go`; persist `data-model.md` `Desk Request.source` as `form` and observe `data-model.md` `Desk.web_form_enabled`.
- [ ] T030 [P] [US5] Render the public request form with name, email, subject, description and attachment inputs in `templates/service_desk/form/`.

**Checkpoint**: Enabled forms create normal Service Desk requests; disabled forms are unavailable.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Provide concise administrator and agent guidance for the delivered feature.

- [ ] T031 Document instance enablement, repository setup, agent access, email forwarding and public form configuration in `docs/service-desk.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes the default-off instance gate.
- **Foundational (Phase 2)**: Depends on T001; T002 precedes T003, and T004 precedes T005. This phase blocks all user stories.
- **User Stories (Phase 3+)**: US1 and US2 are both P1 and can begin after the foundation. US2 public reply delivery uses the mailer work in US1; its queue/settings work can proceed independently. US3 requires agent request handling from US2 and issue-backed requests from US1. US4 requires participant records from US1. US5 reuses the request-creation path from US1.
- **Polish (Phase 8)**: Depends on the user-facing setup and intake flows in US1, US2 and US5.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no other story dependency.
- **User Story 2 (P1)**: Queue and settings can start after Phase 2; public mail replies integrate with US1 email delivery. It can be implemented and exercised using an existing or seeded desk request.
- **User Story 3 (P2)**: Starts after US1 request records and US2 agent authorization/actions.
- **User Story 4 (P2)**: Starts after US1 participant records and shared public-reply handling.
- **User Story 5 (P2)**: Starts after US1 shared request creation and acknowledgement handling.

### Parallel Opportunities

- T001 and T002 can proceed in parallel; after T002, T004 can proceed alongside T003 because authorization logic and migration registration use separate files.
- After Phase 2, US1 email content/address work and US2 settings/queue/metrics work can proceed in parallel; T011, T012 and T019 use separate files.
- In US3, T020 escalation creation and T021 workspace/API wiring can proceed in parallel against the documented escalation contract; T022 consumes the created escalation link.
- In US4, T024 token delivery and T027 My requests can proceed in parallel; portal views in T025/T026 follow session handling.
- In US5, T029 form handlers and T030 templates can proceed in parallel once the shared request-creation contract is available.

## Parallel Examples

### User Story 1

- Implement T008 bounded email content/image handling in `services/servicedesk/email_content.go` and T009 desk/reply address generation in `services/servicedesk/email_address.go` in parallel after the intake service contract is defined.

### User Story 2

- Implement queue queries in `services/servicedesk/queue.go` while implementing settings audit behavior in `services/servicedesk/settings.go`.

### User Story 3

- Implement T020 escalation persistence and creation in `services/servicedesk/escalations.go` while implementing T021 escalation UI/API wiring in `routers/web/repo/service_desk.go` and `routers/api/v1/service_desk.go` against the documented service request/response contract.

### User Story 4

- Implement My requests integration in `routers/web/user/home.go` while building portal token delivery in `services/servicedesk/portal_tokens.go`.

### User Story 5

- Implement form rendering in `templates/service_desk/form/` while implementing form validation and request creation in `services/servicedesk/form_intake.go`.

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2 so the instance gate, persistence and privacy checks are ready.
2. Complete Phase 3 for email intake, acknowledgement and threaded replies.
3. Validate the independent US1 acceptance criterion before beginning later delivery slices.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Deliver US1 as the email-based MVP.
3. Add US2 agent queue and safe public/private work.
4. Add US3 engineering escalation, US4 participant portal and US5 web form as separate increments.
5. Complete cross-cutting user guidance after the user-facing flows are available.

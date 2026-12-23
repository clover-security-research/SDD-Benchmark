---

description: "Task list for Gitea Service Desk"
---

# Tasks: Gitea Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md, quickstart.md

**Tests**: No separate test tasks are included because the feature specification does not explicitly request test implementation. Each story retains its independent test criteria for validation.

**Organization**: Tasks are grouped by the four user stories in spec.md, ordered by priority.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it uses different files and has no unfinished prerequisite.
- **[Story]**: User story label from spec.md.
- Each task names its target file path(s).

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish package entry points for the Service Desk feature in the existing Gitea application.

- [ ] T001 Add Service Desk model and service package entry points in `models/servicedesk/servicedesk.go` and `services/servicedesk/servicedesk.go`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the shared persistence and access primitives required by all user stories.

**⚠️ CRITICAL**: Complete this phase before implementing any user story.

- [ ] T002 Define Desk and Request persistence in `models/servicedesk/desk.go` and `models/servicedesk/request.go`, following every field definition for Desk and Request in [data-model.md](data-model.md), including `Desk.id`, `Desk.repo_id`, `Desk.enabled`, `Desk.intake_key`, `Desk.acknowledgment`, `Desk.web_form_enabled`, `Desk.retain_email_images`, `Desk.created_unix`, `Desk.updated_unix`, `Request.issue_id`, `Request.is_service_desk`, `Request.reply_key`, `Request.desk_id`, `Request.source`, `Request.reporter_participant_id`, `Request.waiting_on_customer`, `Request.first_public_reply_unix`, `Request.customer_reopen_count`, `Request.created_unix`, and `Request.updated_unix`.
- [ ] T003 Define Participant persistence in `models/servicedesk/participant.go`, following every Participant field definition in [data-model.md](data-model.md), including `Participant.id`, `Participant.request_id`, `Participant.email_normalized`, `Participant.email_display`, `Participant.name`, `Participant.user_id`, `Participant.role`, `Participant.notifications_enabled`, and `Participant.created_unix`.
- [ ] T004 [P] Define portal token and session records in `models/servicedesk/portal.go`, following every field definition for Portal sign-in token and session in [data-model.md](data-model.md), including `PortalToken.id`, `PortalToken.email_normalized`, `PortalToken.token_digest`, `PortalToken.expires_unix`, `PortalToken.consumed_unix`, `PortalToken.created_unix`, `PortalSession.email_normalized`, and `PortalSession.expires_unix`.
- [ ] T005 [P] Define Escalation persistence in `models/servicedesk/escalation.go`, following every Escalation field definition in [data-model.md](data-model.md), including `Escalation.request_id`, `Escalation.target_issue_id`, `Escalation.summary`, `Escalation.created_by_id`, `Escalation.created_unix`, and `Escalation.updated_unix`.
- [ ] T006 Add the persisted Service Desk issue discriminator and comment visibility marker in `models/issues/issue.go` and `models/issues/comment.go`; ensure the marker is meaningful only for Service Desk requests as defined in [data-model.md](data-model.md).
- [ ] T007 Add the Service Desk repository unit and resolve desk-agent grants without granting code, pull request, or unrelated repository access in `models/unit/unit.go`, `models/repo/repo.go`, and `models/perm/access/repo_permission.go`.
- [ ] T008 Add shared Service Desk authorization and visibility helpers for request, comment, and attachment reads in `models/perm/access/repo_permission.go` and `models/issues/issue.go`.
- [ ] T009 Register all Service Desk model tables and add the schema migration for Desk, Request, Participant, PortalToken, Escalation, the issue discriminator, and comment visibility in `models/models.go`, `modelmigration/migrations.go`, and `modelmigration/v29/v370.go`.

**Checkpoint**: Service Desk records, issue/comment markers, migrations, and desk-only access primitives are ready for story work.

---

## Phase 3: User Story 1 - Receive and answer customer requests (Priority: P1) 🎯 MVP

**Goal**: Receive messages sent to a desk address, create and match requests, and support private agent notes and customer-visible email replies.

**Independent Test**: Email a new request, confirm it appears in the desk queue with sender and message, add an internal note and public reply, verify customers receive only the public reply, and reply by email to confirm it joins the same request.

### Implementation for User Story 1

- [ ] T010 [P] [US1] Parse inbound desk email headers, body alternatives, and supported attachments in `services/mailer/incoming/servicedesk.go`.
- [ ] T011 [US1] Route desk intake and request replies by opaque desk/request addresses and recognized message references, ignoring automatic replies and leaving unmatched references unattached, in `services/servicedesk/email.go`.
- [ ] T012 [US1] Match sender addresses against activated account emails and create or deduplicate reporter/CC participants in `services/servicedesk/participants.go`, following the identity and uniqueness definitions for `Request.reporter_participant_id`, `Participant.email_normalized`, `Participant.user_id`, and `Participant.role` in [data-model.md](data-model.md).
- [ ] T013 [US1] Create requests from accepted messages with the original subject, readable body, sender details, source, and supported attachments in `services/servicedesk/intake.go`, following the definitions for `Request.issue_id`, `Request.is_service_desk`, `Request.reply_key`, `Request.desk_id`, `Request.source`, and `Request.reporter_participant_id` in [data-model.md](data-model.md).
- [ ] T014 [US1] Retain referenced inline and remote email images only when desk settings permit, enforce the specified per-message limits, and render readable placeholders on failure in `services/servicedesk/email_content.go`, following `Desk.retain_email_images` in [data-model.md](data-model.md).
- [ ] T015 [P] [US1] Compose acknowledgements and customer-facing replies with the immediately preceding message quoted, and preserve existing account reply and unsubscribe behavior, in `services/mailer/servicedesk.go`.
- [ ] T016 [US1] Save public replies and internal notes with their visibility marker; update waiting-on-customer and first-response facts only for the appropriate public agent/customer transitions in `services/servicedesk/reply.go`, following `Request.waiting_on_customer` and `Request.first_public_reply_unix` in [data-model.md](data-model.md).
- [ ] T017 [US1] Deliver acknowledgements, public replies, and close/reopen notices once to the reporter and current CC participants, and send no internal-note content to participants, in `services/servicedesk/notifications.go`.
- [ ] T018 [US1] Connect desk message handling to the existing incoming-mail dispatch in `services/mailer/incoming/incoming.go`.
- [ ] T019 [P] [US1] Emit normal repository watcher notifications for new requests and public replies in `services/notify/servicedesk.go`.

**Checkpoint**: Email intake, replies, participant handling, and note privacy work for an enabled desk.

---

## Phase 4: User Story 2 - Submit and follow a request without an account (Priority: P1)

**Goal**: Let unregistered customers submit requests through an enabled web form and follow participating requests through a verified email portal.

**Independent Test**: Enable the form, submit as an unregistered address, request and use a portal sign-in link, reply to the request, and confirm the portal cannot show requests for another address.

### Implementation for User Story 2

- [ ] T020 [P] [US2] Add portal token/session lookup and atomic-consume persistence methods in `models/servicedesk/portal.go`, following the canonical definitions in [data-model.md](data-model.md) for `PortalToken.id`, `PortalToken.email_normalized`, `PortalToken.token_digest`, `PortalToken.expires_unix`, `PortalToken.consumed_unix`, `PortalToken.created_unix`, `PortalSession.email_normalized`, and `PortalSession.expires_unix`.
- [ ] T021 [US2] Implement one-use token issuance, atomic exchange, seven-day expiry, and portal-only session validation in `services/servicedesk/portal_auth.go`, following `PortalToken.token_digest`, `PortalToken.expires_unix`, and `PortalToken.consumed_unix`, `PortalSession.email_normalized`, and `PortalSession.expires_unix` in [data-model.md](data-model.md).
- [ ] T022 [P] [US2] Implement the public request form handler for name, email, subject, description, and optional attachments; create requests through the shared lifecycle with email-equivalent identity, participant, and notification behavior; apply enabled-desk checks, instance CAPTCHA behavior, field and attachment validation, and non-sensitive confirmation in `routers/web/servicedesk/form.go`.
- [ ] T023 [P] [US2] Render the public form and customer portal sign-in pages in `templates/servicedesk/form.tmpl` and `templates/servicedesk/sign_in.tmpl`, with user-facing strings in `options/locale/locale_en-US.json`.
- [ ] T024 [US2] Implement portal request list and detail handlers scoped to the verified email across desks, serializing public replies and attachments only, in `routers/web/servicedesk/requests.go`.
- [ ] T025 [US2] Implement portal replies and attachment uploads for current participants; clear waiting-on-customer, reopen a closed request on customer reply, and increment `Request.customer_reopen_count` as defined in [data-model.md](data-model.md), in `routers/web/servicedesk/replies.go` and `services/servicedesk/reply.go`.
- [ ] T026 [US2] Send portal sign-in links with indistinguishable responses for addresses with and without requests in `services/mailer/servicedesk.go` and `routers/web/servicedesk/sign_in.go`.
- [ ] T027 [US2] Add participating requests to the authenticated account's My requests view when an activated account email matches in `routers/web/user/issues.go`.

**Checkpoint**: A customer can submit, verify their email, and follow only requests associated with that email.

---

## Phase 5: User Story 3 - Work requests with appropriate access (Priority: P1)

**Goal**: Give support agents a focused request queue and actions through a Service Desk permission unit, while hiding requests and customer details from ordinary repository views.

**Independent Test**: Grant a team only the Service Desk unit, verify it can use the Desk queue and request actions, verify ordinary issue lists do not disclose desk requests, and confirm code and pull request access remains unavailable.

### Implementation for User Story 3

- [ ] T028 [P] [US3] Implement desk settings handlers for enablement, agent teams, acknowledgement, web form, and image retention in `routers/web/repo/servicedesk.go`; record enablement, team, and form changes through `services/audit/servicedesk.go`.
- [ ] T029 [P] [US3] Implement the agent queue with reporter, last activity, assignee, labels, and unassigned/assigned-to-me/waiting-on-customer/escalated filters; support assignment, labels, close/reopen, milestones, projects, search, references, and quick actions for close, reopen, label, assignment, and escalation applied only after comment save in `routers/web/repo/servicedesk_requests.go` and `services/servicedesk/actions.go`.
- [ ] T030 [US3] Render the Service Desk queue, filters, request detail, settings, participants, and agent-only internal notes in `templates/repo/servicedesk/queue.tmpl`, `templates/repo/servicedesk/request.tmpl`, and `templates/repo/servicedesk/settings.tmpl`.
- [ ] T031 [US3] Add desk workspace interactions for filters, quick actions, and request updates in `web_src/js/features/servicedesk.ts`.
- [ ] T032 [P] [US3] Hide Service Desk requests and reporter contact details from non-agents across ordinary issue lists, detail routes, search, project views, references, and attachment serving in `models/issues/issue.go`, `routers/web/repo/issue.go`, and `routers/web/repo/attachment.go`.
- [ ] T033 [P] [US3] Define Service Desk API request/response structs and Swagger schemas for settings, request lists/details, and participant management in `modules/structs/servicedesk.go` and `routers/api/v1/repo/servicedesk.go`.
- [ ] T034 [US3] Implement authenticated Service Desk settings, request, and participant API operations with pagination, total counts, and desk-agent/repository-admin authorization in `routers/api/v1/repo/servicedesk.go`.
- [ ] T035 [US3] Emit request creation and reply events while filtering internal notes and participant email addresses from integrations without desk-agent access in `services/servicedesk/events.go`.
- [ ] T036 [US3] Compute per-desk source counts, median first-response time, escalation totals, and customer reopen counts from request lifecycle facts in `services/servicedesk/metrics.go`.

**Checkpoint**: Desk-only agents can work requests and integrations without gaining access outside the Service Desk permission boundary.

---

## Phase 6: User Story 4 - Escalate a request to engineering (Priority: P2)

**Goal**: Let an agent create and follow a linked engineering issue in an eligible repository without adding target-repository access to the agent.

**Independent Test**: As a desk-only agent, escalate a request to a repository owned by the same owner; confirm the issue includes the summary and backlink, target updates become internal notes, and agent permissions remain unchanged.

### Implementation for User Story 4

- [ ] T037 [P] [US4] Add Escalation lookup and persistence methods in `models/servicedesk/escalation.go`, following the canonical definitions in [data-model.md](data-model.md) for `Escalation.request_id`, `Escalation.target_issue_id`, `Escalation.summary`, `Escalation.created_by_id`, `Escalation.created_unix`, and `Escalation.updated_unix`.
- [ ] T038 [US4] Create the engineering issue through the desk service identity, validate same-owner repository eligibility, apply applicable labels, add the request backlink, persist the escalation, and emit the escalation event in `services/servicedesk/escalation.go`, following `Escalation.request_id`, `Escalation.target_issue_id`, and `Escalation.summary` in [data-model.md](data-model.md).
- [ ] T039 [US4] Synchronize engineering issue comments and closure as internal request notes and expose the current target issue reference, title, and state to agents in `services/servicedesk/escalation_sync.go` and `routers/web/repo/servicedesk_requests.go`.
- [ ] T040 [P] [US4] Add the authenticated escalation API operation and Swagger contract in `modules/structs/servicedesk.go` and `routers/api/v1/repo/servicedesk.go`.
- [ ] T041 [US4] Display escalation details in the agent request view in `templates/repo/servicedesk/request.tmpl`.

**Checkpoint**: Desk agents can track engineering work without acquiring target-repository permissions.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Wire the completed handlers into Gitea's web and API routers.

- [ ] T042 Register the agent workspace, public form, customer portal, and repository-scoped integration routes in `routers/web/web.go` and `routers/api/v1/api.go`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; creates the package entry points.
- **Foundational (Phase 2)**: Depends on Setup and blocks every user story.
- **User Stories (Phases 3–6)**: Depend on the Foundational phase.
- **Polish (Phase 7)**: Depends on the story work whose routes and behavior it documents or registers.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on another story.
- **User Story 2 (P1)**: Starts after Phase 2; reuses the request lifecycle and reply service from US1, so complete the shared US1 services (T012–T016) first.
- **User Story 3 (P1)**: Starts after Phase 2; can proceed in parallel with US1 and US2 using persisted or seeded requests.
- **User Story 4 (P2)**: Starts after Phase 2 and depends on the agent authorization and request workspace from US3 (T028–T030); its API contract extends the Service Desk API structs from T033.

### Within Each User Story

- Complete persistence and shared service prerequisites before handlers and rendering.
- Keep public/customer serializers and notifications behind the visibility rules established in Phase 2.
- Complete each story's listed independent test criterion before considering that increment ready.

### Parallel Opportunities

- After Phase 2, US1 and US3 can proceed in parallel.
- In US1, inbound parsing (T010), customer message composition (T015), and watcher notifications (T019) can proceed in parallel after their shared package entry point exists; routing and lifecycle tasks consume those pieces.
- In US2, portal authentication (T020–T021) and public form rendering/handling (T022–T023) can proceed in parallel; request listing and replies depend on portal authentication.
- In US3, queue implementation (T029–T031) and API contracts/handlers (T033–T034) can proceed in parallel after Phase 2; issue privacy work (T032) can proceed independently.
- In US4, escalation persistence methods (T037) can proceed in parallel with the escalation API contract (T040) after US3 creates the shared API structs in T033; creation and synchronization depend on their prerequisites.

---

## Parallel Example: User Story 1

```text
After Phase 2 completes, work on separate files:
Task: T010 Parse inbound desk email in services/mailer/incoming/servicedesk.go
Task: T015 Compose customer-facing messages in services/mailer/servicedesk.go
Task: T019 Emit watcher notifications in services/notify/servicedesk.go

After the Phase 2 records are ready:
Task: T011 Route inbound messages in services/servicedesk/email.go
Task: T012 Resolve account identity and participants in services/servicedesk/participants.go
```

---

## Implementation Strategy

### MVP First

1. Complete Phase 1 and Phase 2.
2. Complete US1 to deliver email intake and customer conversation handling.
3. Validate US1 against its independent test criterion before expanding the MVP.

### Incremental Delivery

1. Complete the shared foundation.
2. Deliver US1 email intake and replies.
3. Deliver US2 web form and verified portal.
4. Deliver US3 agent workspace, access boundaries, and integrations.
5. Deliver US4 engineering escalation.

### Parallel Team Strategy

After the foundation, one contributor can implement US1 while another implements US3. US2 follows shared request lifecycle work from US1; US4 follows the agent workspace and authorization work from US3.

---

## Parallel Example: User Story 2

```text
After Phase 2 completes, work on separate files:
Task: T020 Add portal token/session persistence methods in models/servicedesk/portal.go
Task: T022 Implement the public form handler in routers/web/servicedesk/form.go
Task: T023 Render form and sign-in templates in templates/servicedesk/form.tmpl
```

---

## Parallel Example: User Story 3

```text
After Phase 2 completes, work on separate files:
Task: T028 Implement desk settings and audit handling in routers/web/repo/servicedesk.go
Task: T029 Implement the agent queue and actions in routers/web/repo/servicedesk_requests.go
Task: T032 Enforce ordinary issue privacy in routers/web/repo/issue.go
Task: T033 Define API structs and Swagger schemas in modules/structs/servicedesk.go
```

---

## Parallel Example: User Story 4

```text
After US3 creates the shared API structs in T033, work on separate files:
Task: T037 Add escalation lookup and persistence methods in models/servicedesk/escalation.go
Task: T040 Define the escalation API contract in modules/structs/servicedesk.go

After T037 completes:
Task: T038 Create and persist engineering escalations in services/servicedesk/escalation.go
```

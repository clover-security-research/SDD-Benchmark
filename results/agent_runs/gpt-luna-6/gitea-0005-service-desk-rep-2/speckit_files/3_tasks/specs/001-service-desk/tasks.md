---

description: "Task list for Gitea Service Desk"
---

# Tasks: Gitea Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/interfaces.md, quickstart.md

**Tests**: No test implementation tasks are included because the feature specification does not explicitly request them. Each story has an independent test criterion below.

**Organization**: Tasks are grouped by user story. Paths follow the existing Gitea Go, template, and Vue application structure; new Go files use the current-year copyright header.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the feature's persisted records and schema migration before implementing workflows.

- [ ] T001 Define Desk, ServiceDeskRequest, ServiceDeskParticipant, and internal-comment persistence in `models/issues/servicedesk.go` and `models/issues/comment.go`; follow `data-model.md` for Desk.RepoID, Desk.Enabled, Desk.AgentTeamIDs, Desk.ConfirmationMessage, Desk.WebFormEnabled, Desk.RetainEmailImages, Desk.EmailAddressKey, ServiceDeskRequest.IssueID, ServiceDeskRequest.RepoID, ServiceDeskRequest.Source, ServiceDeskRequest.ReporterName, ServiceDeskRequest.ReporterEmail, ServiceDeskRequest.ReporterUserID, ServiceDeskRequest.WaitingOnCustomer, ServiceDeskRequest.FirstPublicResponseUnix, ServiceDeskRequest.EscalationIssueID, ServiceDeskParticipant.IssueID, ServiceDeskParticipant.Email, ServiceDeskParticipant.NormalizedEmail, ServiceDeskParticipant.Name, ServiceDeskParticipant.UserID, ServiceDeskParticipant.Role, ServiceDeskParticipant.CreatedUnix, and Comment.IsInternal.
- [ ] T002 Define portal token, email route, and email message persistence in `models/issues/servicedesk.go`; follow `data-model.md` for ServiceDeskPortalToken.TokenHash, ServiceDeskPortalToken.NormalizedEmail, ServiceDeskPortalToken.ExpiresUnix, ServiceDeskPortalToken.RedeemedUnix, ServiceDeskPortalToken.CreatedUnix, ServiceDeskEmailRoute.TokenHash, ServiceDeskEmailRoute.RepoID, ServiceDeskEmailRoute.IssueID, ServiceDeskEmailRoute.Kind, ServiceDeskEmailRoute.CreatedUnix, ServiceDeskEmailRoute.RevokedUnix, ServiceDeskEmailMessage.MessageID, ServiceDeskEmailMessage.IssueID, ServiceDeskEmailMessage.Direction, ServiceDeskEmailMessage.InReplyTo, ServiceDeskEmailMessage.SenderEmail, and ServiceDeskEmailMessage.CreatedUnix.
- [ ] T003 Define escalation and lifecycle activity persistence in `models/issues/servicedesk.go`; follow `data-model.md` for ServiceDeskEscalation.RequestIssueID, ServiceDeskEscalation.EngineeringIssueID, ServiceDeskEscalation.CreatedByID, ServiceDeskEscalation.Summary, ServiceDeskEscalation.CreatedUnix, ServiceDeskEscalation.UpdatedUnix, ServiceDeskActivity.IssueID, ServiceDeskActivity.RepoID, ServiceDeskActivity.Kind, ServiceDeskActivity.ActorKind, and ServiceDeskActivity.CreatedUnix.
- [ ] T004 Add migration v370 for Service Desk tables, indexes, and `Comment.IsInternal` in `modelmigration/v29/v370.go`, then register it in `modelmigration/migrations.go`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide shared request operations and access boundaries required by every story.

- [ ] T005 Implement shared Service Desk request and participant operations in `services/servicedesk/request.go`, including transaction-safe request creation, normalized participant deduplication, and registered-account association using activated email addresses.
- [ ] T006 Implement the Service Desk permission policy in `services/servicedesk/permissions.go` for repository administrators, selected agent teams, and users with issue-write access, without granting repository code access.
- [ ] T007 Enforce agent-only visibility for desk requests and internal notes across web and API issue retrieval, lists, search, comments, notifications, and attachment downloads in `routers/web/repo/issue_view.go`, `routers/web/repo/issue_list.go`, `routers/web/repo/attachment.go`, `routers/web/repo/issue_comment.go`, `routers/api/v1/repo/issue.go`, `routers/api/v1/repo/issue_comment.go`, `routers/api/v1/repo/issue_attachment.go`, `routers/api/v1/repo/issue_comment_attachment.go`, `services/convert/issue.go`, `services/convert/issue_comment.go`, `services/mailer/notify.go`, and `routers/web/user/home.go`.

**Checkpoint**: Persistence, request primitives, and shared permission/privacy checks are ready for story work.

---

## Phase 3: User Story 1 - Receive and answer a customer request (Priority: P1) 🎯 MVP

**Goal**: Enable desk configuration, email intake, confirmations, customer replies, and agent-only notes.

**Independent Test**: Configure one desk, email it from an unregistered address, and verify that an agent can work the request while the customer receives replies and cannot see internal notes.

### Implementation for User Story 1

- [ ] T008 [US1] Implement desk settings operations and validation in `services/servicedesk/settings.go`, including repository issue enablement, owner-scoped agent teams, form and image-retention options, and disabling intake without deleting requests.
- [ ] T009 [US1] Add repository Service Desk settings handlers and routes in `routers/web/repo/servicedesk.go` and `routers/web/web.go`, enforcing repository-admin access for changes.
- [ ] T010 [P] [US1] Add the Service Desk settings form in `templates/repo/settings/servicedesk.tmpl` and connect it to repository settings navigation in `templates/repo/settings/navbar.tmpl`.
- [ ] T011 [US1] Integrate Service Desk routing with the existing IMAP/MIME intake dispatcher in `services/mailer/incoming/servicedesk.go`, using the configured reply-address token template and a separate Service Desk token namespace while preserving existing issue reply handling.
- [ ] T012 [US1] Implement inbound request/thread processing in `services/servicedesk/email.go`, using the sender as reporter and including automatic-response rejection, Message-ID idempotency with bounded digest fallback, request-token or In-Reply-To/References resolution, normalized participant deduplication excluding the desk address, and rejection of ambiguous messages without subject matching.
- [ ] T013 [P] [US1] Convert HTML-only messages to readable sanitized content and store supported files and retained remote images in `services/servicedesk/email_content.go`; limit remote images to 20 per message and 5 MB each, allow HTTP(S), enforce streaming timeouts/size limits, reject non-routable destinations, and preserve an unavailable-image indication on failure.
- [ ] T014 [US1] Implement public reply, internal note, close/reopen notification, first-public-response tracking, and customer-reply state transitions in `services/servicedesk/conversation.go`; internal notes must not be mailed or added to customer views.
- [ ] T015 [US1] Implement confirmation, public-reply, close/reopen, and portal-link email delivery in `services/mailer/servicedesk.go`, including prior conversation context in public replies and recording outbound Message-IDs for reliable thread correlation.
- [ ] T016 [P] [US1] Add customer confirmation, public reply, state-change, and portal-link templates in `templates/mail/servicedesk/confirmation.tmpl`, `templates/mail/servicedesk/reply.tmpl`, `templates/mail/servicedesk/state_change.tmpl`, and `templates/mail/servicedesk/portal_link.tmpl`.
- [ ] T017 [P] [US1] Add supported agent quick-action parsing for commands on their own line in web or email replies and apply them after save in `services/servicedesk/quick_action.go` for close, reopen, label, assignment, and escalation.
- [ ] T018 [US1] Add agent conversation handlers for public replies and internal notes in `routers/web/servicedesk/request.go` and register them in `routers/web/web.go`.

**Checkpoint**: Email requests can be received, acknowledged, replied to, and privately annotated without exposing notes to customers.

---

## Phase 4: User Story 2 - Triage and manage the desk queue (Priority: P1)

**Goal**: Give agents an operational queue, request controls, integrations, and desk reporting while retaining issue workflow compatibility.

**Independent Test**: Create requests with different assignees, labels, and states; verify a desk-only agent can filter and manage them without code access, and a non-agent cannot see them in the repository issue list.

### Implementation for User Story 2

- [ ] T019 [US2] Implement paginated queue queries and filters for unassigned, assigned-to-agent, waiting-on-customer, and escalated requests plus agent assignment, label, close, and reopen operations in `services/servicedesk/queue.go`.
- [ ] T020 [P] [US2] Add the agent queue handler in `routers/web/servicedesk/queue.go` and render request reporter, activity, assignee, labels, and state in `templates/servicedesk/queue.tmpl` and `templates/servicedesk/request.tmpl`.
- [ ] T021 [P] [US2] Implement the interactive queue and conversation controls in `web_src/js/features/service-desk.ts` and register the feature through `web_src/js/index.ts`.
- [ ] T022 [P] [US2] Add API request/response types and repository Service Desk settings, queue, request-detail/participant, reply, note, assignment, label, state-change, and reporting routes in `modules/structs/servicedesk.go`, `routers/api/v1/repo/servicedesk.go`, and `routers/api/v1/api.go`, applying the shared permission and privacy policy.
- [ ] T023 [US2] Document Service Desk API endpoints and schemas in `routers/api/v1/swagger/servicedesk.go`, then run `make generate-swagger` to update `templates/swagger/v1-swagger.generated.json` and `templates/swagger/v1-openapi3.generated.json`.
- [ ] T024 [P] [US2] Emit created, public-reply, and escalated Service Desk events through existing webhook delivery in `services/servicedesk/webhook.go`, including only integration-authorized participant data and excluding internal note contents and private engineering updates.
- [ ] T025 [P] [US2] Record lifecycle activity and implement per-desk source counts, median first-response time, escalation counts, and customer-initiated reopen reporting in `services/servicedesk/reporting.go`.
- [ ] T026 [US2] Preserve normal issue labels, milestones, projects, assignees, references, search, notifications, and integration behavior for authorized agents in `routers/web/repo/issue.go` and `services/servicedesk/issue_workflows.go`.

**Checkpoint**: Agents can triage and manage requests using the queue and API, and administrators can review the specified metrics.

---

## Phase 5: User Story 3 - Follow requests in a customer portal (Priority: P2)

**Goal**: Let verified customer addresses read and reply to their public request history across desks.

**Independent Test**: Request a portal link for a reporter and a CC address, then verify each address can see only its associated requests and can reply with attachments.

### Implementation for User Story 3

- [ ] T027 [US3] Implement seven-day, single-use portal token issuance, atomic redemption, and exact-address session scoping in `services/servicedesk/portal.go`.
- [ ] T028 [US3] Add portal sign-in, verification, request-list, request-detail, and reply handlers in `routers/web/servicedesk/portal.go` and register them in `routers/web/web.go`; use the same sign-in response whether requests exist and scope every query to the verified reporter or participant email.
- [ ] T029 [P] [US3] Render the portal sign-in, request list, and public conversation in `templates/servicedesk/portal_signin.tmpl`, `templates/servicedesk/portal_requests.tmpl`, and `templates/servicedesk/portal_request.tmpl`.
- [ ] T030 [US3] Add portal API request/response types and exact-address customer routes in `modules/structs/servicedesk_portal.go`, `routers/api/v1/user/servicedesk.go`, and `routers/api/v1/api.go`.
- [ ] T031 [P] [US3] Add registered reporter requests to the dashboard My requests view in `routers/web/user/home.go` and `templates/user/dashboard/issues.tmpl`, using activated account email addresses only.
- [ ] T032 [US3] Authorize portal attachment reads and uploads against request participation and public comment visibility in `services/servicedesk/attachments.go` and `routers/web/servicedesk/portal.go`, reusing the policy for request and comment attachment handlers in `routers/api/v1/repo/issue_attachment.go` and `routers/api/v1/repo/issue_comment_attachment.go`.

**Checkpoint**: Reporters and CC participants can access only their own public conversations and attachments through the portal.

---

## Phase 6: User Story 4 - Submit a request through a web form (Priority: P2)

**Goal**: Accept anonymous customer requests through an optional repository form using the same request and participant workflow as email.

**Independent Test**: Enable the form, submit it as an unregistered customer, and verify the request, reporter identity, attachments, and agent workflow; disable it and verify submission is unavailable.

### Implementation for User Story 4

- [ ] T033 [US4] Add public form GET/POST handlers and route registration in `routers/web/servicedesk/form.go` and `routers/web/web.go` for name, email, subject, description, and optional attachments; return not-found when disabled and apply the configured challenge and rate limiting before request creation.
- [ ] T034 [P] [US4] Render the public request form and generic acknowledgement in `templates/servicedesk/form.tmpl` and `templates/servicedesk/form_acknowledgement.tmpl`.
- [ ] T035 [P] [US4] Route form submissions through shared request creation, participant association, attachment storage, confirmation, and portal-link delivery in `services/servicedesk/form.go`.

**Checkpoint**: The optional form creates requests that use the same privacy, notification, and agent workflow as email intake.

---

## Phase 7: User Story 5 - Escalate a request to engineering (Priority: P2)

**Goal**: Let agents create a linked engineering issue without target-repository access and mirror engineering updates as internal notes.

**Independent Test**: Escalate as an agent without target-repository access, verify the linked issue and labels, then comment on and close the engineering issue and confirm updates remain internal to agents.

### Implementation for User Story 5

- [ ] T036 [US5] Implement constrained escalation creation in `services/servicedesk/escalation.go`, allowing only repositories owned by the desk owner and copying the request title, summary, labels, and return link.
- [ ] T037 [P] [US5] Add escalation web and API handlers in `routers/web/servicedesk/escalation.go` and `routers/api/v1/repo/servicedesk.go`, using the Service Desk permission policy without granting target-repository access.
- [ ] T038 [P] [US5] Mirror engineering issue comments and closure as internal request updates and expose linked issue reference, title, and state in `services/servicedesk/escalation_sync.go` and `templates/servicedesk/request.tmpl`.
- [ ] T039 [US5] Apply `/escalate <owner>/<repo>` quick actions only after the public reply has been saved in `services/servicedesk/quick_action.go`.

**Checkpoint**: Engineering work stays linked to the customer request while its comments and state changes remain private from customer views.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete user-facing localization for the delivered feature.

- [ ] T040 Add Service Desk settings, queue, portal, and form labels and validation messages to `options/locale/locale_en-US.json`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Defines persisted entities and schema; required before feature services.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories through shared request operations, permission checks, and privacy enforcement.
- **User Stories (Phases 3-7)**: Depend on Phase 2. User Story 1 provides the request conversation and notification services used by the later queue, portal, form, and escalation workflows. Stories 2-5 can proceed as separate workstreams after the shared contracts are agreed; User Story 5 also depends on the quick-action parser from User Story 1.
- **Polish (Phase 8)**: Depends on all user-facing story surfaces being identified so the complete string set can be localized.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; MVP foundation for email requests and agent responses.
- **User Story 2 (P1)**: Starts after Phase 2; uses request and conversation operations from User Story 1 for the queue and agent actions.
- **User Story 3 (P2)**: Starts after Phase 2; uses public conversation and notification operations from User Story 1.
- **User Story 4 (P2)**: Starts after Phase 2; uses shared request creation and notification operations from User Story 1.
- **User Story 5 (P2)**: Starts after Phase 2; uses request conversation and quick-action parsing from User Story 1.

### Parallel Opportunities

- Persistence entity definitions T001-T003 are sequential because they share `models/issues/servicedesk.go`; T004 migration follows all three.
- In User Story 1, T013 content conversion, T017 quick-action parsing, and T016 mail templates use separate files and can proceed independently after their contracts are agreed.
- In User Story 2, T020 web queue presentation, T021 frontend behavior, and T022 API routes use separate files after queue operations are defined; T024 webhook delivery and T025 reporting can proceed independently.
- In User Story 3, T031 dashboard integration can proceed separately from T029 portal templates after portal query scoping is defined.
- User Story 4 form templates (T034) can be built independently from handler and service work (T033, T035) against the published form contract.
- In User Story 5, T037 escalation handlers and T038 engineering update mirroring can proceed in parallel after T036 defines the escalation service contract.

---

## Parallel Example: User Story 1

```bash
# After Phase 2, work on independent email content and quick-action helpers:
Task: "Convert and retain supported email content in services/servicedesk/email_content.go"
Task: "Parse supported agent quick actions in services/servicedesk/quick_action.go"

# These helpers can be integrated after their interfaces are agreed:
Task: "Deliver customer-facing Service Desk mail in services/mailer/servicedesk.go"
Task: "Add Service Desk mail templates in templates/mail/servicedesk/"
```

## Parallel Example: User Story 2

```bash
# After the queue and shared request operations are defined:
Task: "Implement agent queue views in routers/web/servicedesk/queue.go and templates/servicedesk/"
Task: "Add repository Service Desk API routes in routers/api/v1/repo/servicedesk.go"
Task: "Emit Service Desk webhook events in services/servicedesk/webhook.go"
Task: "Implement desk reporting in services/servicedesk/reporting.go"
```

## Parallel Example: User Story 3

```bash
# After portal address scoping is defined, build the customer views separately:
Task: "Render portal pages in templates/servicedesk/portal_signin.tmpl and related templates"
Task: "Add registered reporter requests in routers/web/user/home.go and templates/user/dashboard/issues.tmpl"
```

## Parallel Example: User Story 4

```bash
# Implement the form surface and shared intake path against the same contract:
Task: "Render the public form in templates/servicedesk/form.tmpl"
Task: "Route web-form submissions in services/servicedesk/form.go"
```

## Parallel Example: User Story 5

```bash
# After escalation creation is defined, implement the two independent integration surfaces:
Task: "Add escalation handlers in routers/web/servicedesk/escalation.go and routers/api/v1/repo/servicedesk.go"
Task: "Mirror engineering updates in services/servicedesk/escalation_sync.go"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete User Story 1 to deliver desk settings, email intake, confirmations, public replies, and internal notes.
3. Validate User Story 1 independently using its test criterion and the matching email scenarios in `quickstart.md`.

### Incremental Delivery

1. Add User Story 2 for queue management, API access, integrations, and reporting.
2. Add User Story 3 for customer portal access and registered reporter dashboard history.
3. Add User Story 4 for anonymous web-form intake.
4. Add User Story 5 for engineering escalation and mirrored updates.
5. Complete localization after the user-facing surfaces are in place.

### Parallel Team Strategy

Complete Setup and Foundational together. After User Story 1 defines the shared request and conversation operations, separate contributors can implement the queue/API/reporting surfaces, portal, web form, and escalation in parallel, coordinating against the contracts in `contracts/interfaces.md`.

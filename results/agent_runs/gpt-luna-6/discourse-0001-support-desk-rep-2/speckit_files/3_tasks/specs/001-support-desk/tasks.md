---
description: "Task list for the Support Desk feature"
---

# Tasks: Support Desk

**Input**: Design documents from `specs/001-support-desk/`

**Prerequisites**: `specs/001-support-desk/plan.md`, `specs/001-support-desk/spec.md`, `specs/001-support-desk/research.md`, `specs/001-support-desk/data-model.md`, `specs/001-support-desk/contracts/http-api.md`

**Tests**: No test tasks are included because the feature specification does not explicitly request test implementation. Story-level independent test criteria below are derived from its acceptance scenarios.

**Organization**: Tasks are grouped by user story for incremental delivery. Shared persistence and authorization prerequisites are in Phase 2.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because the tasks use different files and have no dependency on incomplete work.
- **[Story]**: User story label for story-phase tasks.
- Every task names its implementation file path. Where a field has a canonical constraint, the implementing task cites `data-model.md` and the exact `Entity.field`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the disabled-by-default feature switch used by all Support Desk entry points.

- [ ] T001 Add the disabled-by-default `support_desk_enabled` site setting in `config/site_settings.yml`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Create shared ticket persistence, domain models, and staff authorization before implementing story workflows.

- [ ] T002 Create the core desk, ticket, participant, note, and event tables with their foreign keys, unique constraints, and lookup indexes in `db/migrate/20261222000000_create_support_desk_core_tables.rb`.
- [ ] T003 [P] Implement `SupportDesk::Desk` and `SupportDesk::Ticket` associations, validations, and defaults in `app/models/support_desk/desk.rb` and `app/models/support_desk/ticket.rb`; use `data-model.md` as canonical for `Desk.group_id`, `Desk.lead_group_id`, `Desk.trusted_hosts`, `Desk.ticket_prefix`, `Desk.auto_close_days`, `Desk.first_response_target_hours`, `Desk.resolution_target_hours`, `Ticket.topic_id`, `Ticket.desk_id`, `Ticket.number`, `Ticket.reference_prefix`, `Ticket.reference`, `Ticket.requester_id`, `Ticket.assignee_id`, `Ticket.status`, `Ticket.priority`, `Ticket.first_response_due_at`, `Ticket.first_responded_at`, `Ticket.resolution_due_at`, `Ticket.solved_at`, `Ticket.closed_at`, and `Ticket.reopens_ticket_id`.
- [ ] T004 [P] Implement `SupportDesk::TicketParticipant`, `SupportDesk::Note`, and `SupportDesk::TicketEvent` in `app/models/support_desk/ticket_participant.rb`, `app/models/support_desk/note.rb`, and `app/models/support_desk/ticket_event.rb`; use `data-model.md` as canonical for `TicketParticipant.normalized_email`, `TicketParticipant.added_by_user_id`, `TicketParticipant.added_at`, `TicketParticipant.removed_at`, `Note.raw`, `Note.cooked`, `Note.author_id`, `TicketEvent.actor_type`, `TicketEvent.event_type`, and `TicketEvent.details`.
- [ ] T005 Implement shared staff role checks and topic access guards for desk agents, leads, and site administrators in `app/models/guardian.rb`.
- [ ] T006 Implement the shared ticket event recorder, storing actor identity and structured before/after details without message bodies or credentials, in `app/services/support_desk/record_event.rb`; follow `data-model.md` for `TicketEvent.actor_user_id`, `TicketEvent.actor_type`, `TicketEvent.event_type`, and `TicketEvent.details`.

**Checkpoint**: Shared persistence and staff access rules are ready for story implementation.

---

## Phase 3: User Story 1 - Handle a customer conversation as a ticket (Priority: P1) 🎯 MVP

**Goal**: Route customer email to stable, numbered tickets represented by group conversations, and let staff manage and convert those conversations.

**Independent Test**: Send a new customer email, reply using a case-insensitive subject reference without reply headers, then reply as an agent and update the ticket. Confirm one conversation retains its reference and reflects the latest status, priority, and assignee. Convert selected existing conversations and confirm unselected conversations remain unchanged.

- [ ] T007 [P] [US1] Implement locked, non-reusing per-desk number allocation and immutable rendered references in `app/services/support_desk/allocate_ticket_reference.rb`; follow `data-model.md` for `Desk.next_ticket_number`, `Ticket.number`, `Ticket.reference_prefix`, and `Ticket.reference`.
- [ ] T008 [P] [US1] Implement inbound header-first and subject-reference ticket resolution scoped to the addressed desk in `app/services/support_desk/route_inbound_email.rb`; parse bracketed, unbracketed, and space-separated references case-insensitively, and use `data-model.md` `Ticket.reference` as the stored canonical reference.
- [ ] T009 [US1] Integrate Support Desk resolution before generic group reply fallback in `lib/email/receiver.rb`, preserving existing email validation, staged-user resolution, unknown-sender behavior for valid desk references, and Message-ID idempotency.
- [ ] T010 [US1] Implement ticket creation and group private-message topic linkage in `app/services/support_desk/create_ticket.rb`; persist `Ticket.topic_id`, `Ticket.requester_id`, `Ticket.status`, and `Ticket.priority` using `data-model.md` as canonical.
- [ ] T011 [US1] Implement staff ticket status, priority, assignee, topic-tag, and service-due updates with event recording in `app/services/support_desk/update_ticket.rb`; follow `data-model.md` for `Ticket.status`, `Ticket.priority`, `Ticket.assignee_id`, `Ticket.first_response_due_at`, `Ticket.first_responded_at`, and `Ticket.resolution_due_at`.
- [ ] T012 [P] [US1] Add staff queue and ticket detail controllers and serializers that expose the immutable reference and workflow fields in `app/controllers/support_desk/tickets_controller.rb`, `app/serializers/support_desk/ticket_serializer.rb`, and `config/routes.rb`.
- [ ] T013 [P] [US1] Send requester acknowledgements and public ticket notifications (including public attachment links) to requesters, current participants, and agents at their own email addresses, with the ticket reference in the subject using `app/mailers/support_desk/ticket_mailer.rb` and `app/views/support_desk/ticket_mailer/`; exclude internal notes from all customer messages.
- [ ] T014 [US1] Implement lead-authorized selected-conversation conversion in creation order, creating a reference only for selected group conversations, in `app/services/support_desk/convert_conversations.rb` and `app/controllers/support_desk/conversation_conversions_controller.rb`.
- [ ] T015 [US1] Build the staff queue and ticket detail experience showing reference, status, priority, requester, assignee, and service due state in `frontend/discourse/app/routes/support-desk.js`, `frontend/discourse/app/routes/support-desk/tickets/show.js`, and `frontend/discourse/app/components/support-desk/ticket-queue.gjs`.

**Checkpoint**: A desk can receive, thread, identify, notify, update, and selectively convert tickets.

---

## Phase 4: User Story 2 - Let requesters manage their requests without a forum account (Priority: P1)

**Goal**: Give requesters and current participants isolated portal access to their public ticket history and actions.

**Independent Test**: Request a portal link for an address with tickets and one without; compare responses and confirm only the eligible address receives a link. Use the eligible link to list, open, reply to, and solve a ticket. Verify removed or unrelated addresses cannot access it, internal notes are absent, and forum sign-in remains inactive.

- [ ] T016 [US2] Add portal token and session tables with indexes for normalized-email lookup and token/session expiry in `db/migrate/20261222000001_create_support_desk_portal_credentials.rb`.
- [ ] T017 [US2] Implement portal token and portal session models in `app/models/support_desk/portal_token.rb` and `app/models/support_desk/portal_session.rb`; follow `data-model.md` for `PortalToken.normalized_email`, `PortalToken.token_digest`, `PortalToken.expires_at`, `PortalToken.used_at`, `PortalSession.normalized_email`, `PortalSession.session_digest`, `PortalSession.expires_at`, `PortalSession.revoked_at`, and `PortalSession.last_used_at`.
- [ ] T018 [P] [US2] Implement rate-limited, generic sign-in-link requests and single-use token exchange that sends mail only for an email with a current ticket relationship; render a confirmation GET that does not consume tokens so mail scanners cannot use them in `app/services/support_desk/request_portal_link.rb`, `app/services/support_desk/exchange_portal_token.rb`, and `app/controllers/support_desk/portal/sign_in_links_controller.rb`.
- [ ] T019 [P] [US2] Add portal session authentication using a separate secure, HttpOnly, SameSite cookie without setting or refreshing the Discourse forum session in `app/controllers/support_desk/portal/base_controller.rb` and `app/controllers/support_desk/portal/sessions_controller.rb`; check `PortalSession.expires_at`, `PortalSession.revoked_at`, and current requester/participant relationships on each request per `data-model.md`.
- [ ] T020 [US2] Implement portal ticket listing newest-first with 30 tickets per page (including closed tickets), detail, public reply, solve, and attachment authorization scoped to current requester or participant relationships in `app/controllers/support_desk/portal/tickets_controller.rb`, `app/serializers/support_desk/portal_ticket_serializer.rb`, and `app/services/support_desk/portal_ticket_access.rb`; never serialize `Note` records or staff-only fields.
- [ ] T021 [US2] Add portal routes with CSRF protection for mutations, participant removal, and the documented response codes in `config/routes.rb`.
- [ ] T022 [US2] Build requester sign-in, ticket list, ticket detail, reply, solve, and participant-removal controls in `frontend/discourse/app/routes/support-desk/portal/`, `frontend/discourse/app/components/support-desk/portal/`, and `frontend/discourse/app/templates/support-desk/portal/`.

**Checkpoint**: A requester can use the portal without a forum session and can only access current requester/participant tickets and public content.

---

## Phase 5: User Story 3 - Work tickets from an email client (Priority: P1)

**Goal**: Attribute agent email actions correctly and support ticket commands without exposing command text in public replies.

**Independent Test**: Reply as an agent using each supported command, then confirm the ticket change and public reply text. Send unknown commands and confirm they appear only in an internal note. Repeat with a non-agent and confirm command-like lines remain ordinary customer text. Send a bounce and automatic reply and confirm status does not change.

- [ ] T023 [US3] Add macro and ordered macro-action tables for shared email/UI/API/service-rule execution in `db/migrate/20261222000002_create_support_desk_macros.rb`.
- [ ] T024 [US3] Implement shared macro and action models in `app/models/support_desk/macro.rb` and `app/models/support_desk/macro_action.rb`; follow `data-model.md` for `Macro.desk_id`, `Macro.name`, `Macro.reply_template`, `Macro.created_by_id`, `Macro.last_editor_id`, `MacroAction.macro_id`, `MacroAction.position`, `MacroAction.action_type`, and `MacroAction.configuration`.
- [ ] T025 [P] [US3] Implement one ordered macro application service for placeholder substitution, one public reply maximum, status/priority/tag/assignee/group-membership/internal-note actions, and source/actor events in `app/services/support_desk/apply_macro.rb`; follow `data-model.md` for `MacroAction.position`, `MacroAction.action_type`, `MacroAction.configuration`, `TicketEvent.actor_user_id`, and `TicketEvent.details`.
- [ ] T026 [P] [US3] Parse only first-line agent commands `#note`, `#status`, `#priority`, `#assign`, and `#macro` into typed actions in `app/services/support_desk/parse_agent_email_commands.rb`; leave command-like content untouched for senders outside the agent and lead groups.
- [ ] T027 [US3] Apply recognized email commands and remove them from public reply text; record unknown commands as staff-only notes in `app/services/support_desk/process_agent_email.rb`, following `data-model.md` for `Note.raw`, `Note.cooked`, and `Note.author_id`.
- [ ] T028 [US3] Connect agent identity resolution, ticket updates, macro invocation, and command-stripped replies to the inbound email flow in `lib/email/receiver.rb` and `app/services/support_desk/route_inbound_email.rb`; record automatic replies and bounces without changing `Ticket.status` per `data-model.md`.

**Checkpoint**: Staff can complete supported ticket work by email while customer email remains ordinary message content and internal command diagnostics stay private.

---

## Phase 6: User Story 4 - Use shared macros and service rules (Priority: P2)

**Goal**: Let desk teams manage shared macros and apply them consistently from staff UI, email, integrations, and elapsed-time service rules.

**Independent Test**: Create a macro with reply placeholders and ordered actions, then apply it from staff UI, email, and the authorized integration. Configure a status-duration rule and confirm it invokes the same macro once after its condition is met, with recorded system attribution.

- [ ] T029 [US4] Add service-rule and execution tables, including the idempotency constraint, in `db/migrate/20261222000003_create_support_desk_service_rules.rb`.
- [ ] T030 [US4] Implement service-rule and execution models in `app/models/support_desk/service_rule.rb` and `app/models/support_desk/rule_execution.rb`; follow `data-model.md` for `ServiceRule.name`, `ServiceRule.enabled`, `ServiceRule.condition_type`, `ServiceRule.condition_configuration`, `RuleExecution.condition_started_at`, `RuleExecution.executed_at`, and `RuleExecution.outcome`.
- [ ] T031 [P] [US4] Add staff-authorized macro create, edit, delete, shared list, and last-editor endpoints in `app/controllers/support_desk/macros_controller.rb` and `app/serializers/support_desk/macro_serializer.rb`; validate supported placeholders and action references using `data-model.md` `Macro.name`, `Macro.reply_template`, `Macro.last_editor_id`, `MacroAction.action_type`, and `MacroAction.configuration`.
- [ ] T032 [US4] Build shared macro management, ordered action editing, and ticket-detail macro application UI in `frontend/discourse/app/routes/support-desk/macros.js`, `frontend/discourse/app/components/support-desk/macro-editor.gjs`, `frontend/discourse/app/routes/support-desk/tickets/show.js`, and `frontend/discourse/app/templates/support-desk/macros.hbs`.
- [ ] T033 [P] [US4] Add lead-authorized service-rule CRUD and validation for same-desk macros, supported ticket statuses, and positive elapsed durations in `app/controllers/support_desk/service_rules_controller.rb` and `app/services/support_desk/validate_service_rule.rb`; follow `data-model.md` for `ServiceRule.desk_id`, `ServiceRule.macro_id`, `ServiceRule.condition_type`, and `ServiceRule.condition_configuration`.
- [ ] T034 [US4] Implement scheduled elapsed-time rule evaluation with locked state rechecks, idempotent execution records, and system actor attribution in `app/jobs/regular/support_desk/service_rule_tracker.rb` and `app/services/support_desk/evaluate_service_rule.rb`; follow `data-model.md` for `RuleExecution.service_rule_id`, `RuleExecution.ticket_id`, `RuleExecution.condition_started_at`, and `RuleExecution.outcome`.
- [ ] T035 [US4] Implement versioned, API-key-authenticated integration endpoints for ticket read/update, internal-note creation, and macro application in `app/controllers/support_desk/api/v1/tickets_controller.rb`, `app/controllers/support_desk/api/v1/internal_notes_controller.rb`, `app/controllers/support_desk/api/v1/macros_controller.rb`, and `config/routes.rb`; apply shared services and desk-role authorization.
- [ ] T036 [US4] Build lead-facing service-rule configuration pages in `frontend/discourse/app/routes/support-desk/service-rules.js`, `frontend/discourse/app/components/support-desk/service-rule-editor.gjs`, and `frontend/discourse/app/templates/support-desk/service-rules.hbs`.

**Checkpoint**: A shared macro produces equivalent outcomes across its supported entry points, and service rules apply it idempotently.

---

## Phase 7: User Story 5 - Include colleagues and safely receive customer files (Priority: P2)

**Goal**: Manage ticket participants from customer email and retrieve eligible linked files safely for staff and customers.

**Independent Test**: Send a ticket reply copying a new colleague and containing a trusted-host file link. Confirm one participant notification with public history and portal access, then remove the participant and confirm access and delivery stop. Confirm safe eligible files attach, original links remain, and failed retrieval diagnostics are staff-only after the specified retries.

- [ ] T037 [P] [US5] Implement participant discovery from eligible From/To/CC addresses while excluding desk/site reply addresses, agents, and current participants in `app/services/support_desk/sync_ticket_participants.rb`; follow `data-model.md` for `TicketParticipant.ticket_id`, `TicketParticipant.user_id`, `TicketParticipant.normalized_email`, and active `(ticket_id, user_id)` uniqueness.
- [ ] T038 [US5] Send each newly added participant one notification containing oldest-first public history, attachment links, and a portal sign-in link in `app/mailers/support_desk/participant_mailer.rb` and `app/views/support_desk/participant_mailer/`.
- [ ] T039 [US5] Add requester/agent participant removal with soft removal, event recording, and immediate portal/mail revocation in `app/services/support_desk/remove_ticket_participant.rb`, `app/controllers/support_desk/participants_controller.rb`, and `app/controllers/support_desk/portal/participants_controller.rb`; follow `data-model.md` for `TicketParticipant.removed_at` and `TicketParticipant.removed_by_user_id`.
- [ ] T040 [P] [US5] Add lead controls to normalize, add, and remove desk trusted hosts in `app/services/support_desk/update_trusted_hosts.rb` and `app/controllers/support_desk/trusted_hosts_controller.rb`; follow `data-model.md` `Desk.trusted_hosts` and its hostname-only normalization rule.
- [ ] T041 [US5] Implement asynchronous trusted-link retrieval through `FinalDestination`, validating redirect destinations, enforcing the 250 MB streamed limit, attaching successful files, preserving original links, and scheduling retries after 5 and 30 minutes in `app/jobs/regular/support_desk/retrieve_linked_file.rb` and `app/services/support_desk/retrieve_linked_file.rb`.
- [ ] T042 [US5] Record exhausted retrieval failures as staff-only notes containing the sanitized URL and reason in `app/services/support_desk/record_file_retrieval_failure.rb`; follow `data-model.md` for `Note.ticket_id`, `Note.author_id`, `Note.raw`, and `Note.cooked`, and keep diagnostics out of portal/mail serializers.

**Checkpoint**: Current participants receive public ticket updates, removed participants lose participant-derived access, and only approved files are fetched and attached.

---

## Phase 8: User Story 6 - Configure and oversee a desk (Priority: P2)

**Goal**: Let administrators and leads configure desks and oversee workflows, service performance, satisfaction, and transcripts.

**Independent Test**: Create a desk from an eligible group, change lead settings, review role-specific metrics, solve a ticket, submit a one-click rating, and export an agent transcript. Confirm customer PDFs contain public replies only, agent exports include notes, and only leads/admins can view identifiable satisfaction feedback.

- [ ] T043 [P] [US6] Add site-admin desk create/list/update/delete actions with group eligibility checks, FR-024 launch trusted-host defaults, and desk-creation/role-group audit events in `app/controllers/support_desk/desks_controller.rb` and `app/services/support_desk/manage_desk.rb`; follow `data-model.md` for `Desk.group_id`, `Desk.lead_group_id`, `TicketEvent.event_type`, and `TicketEvent.details`.
- [ ] T044 [US6] Build administrator desk setup and feature availability UI in `frontend/discourse/admin/routes/support-desk.js`, `frontend/discourse/admin/components/support-desk/desk-form.gjs`, and `frontend/discourse/admin/templates/support-desk.hbs`, using `config/site_settings.yml` setting `support_desk_enabled`.
- [ ] T045 [US6] Implement lead updates for service targets, portal title/logo, ticket prefix, trusted hosts, and auto-close preference with actor events in `app/services/support_desk/update_desk_settings.rb` and `app/controllers/support_desk/settings_controller.rb`; follow `data-model.md` for `Desk.first_response_target_hours`, `Desk.resolution_target_hours`, `Desk.portal_title`, `Desk.portal_logo_upload_id`, `Desk.ticket_prefix`, `Desk.trusted_hosts`, and `Desk.auto_close_days`.
- [ ] T046 [P] [US6] Add satisfaction token and response tables with one-response-per-ticket and token lookup constraints in `db/migrate/20261222000004_create_support_desk_satisfaction.rb`.
- [ ] T047 [US6] Implement satisfaction token and response models in `app/models/support_desk/satisfaction_token.rb` and `app/models/support_desk/satisfaction_response.rb`; follow `data-model.md` for `SatisfactionToken.ticket_id`, `SatisfactionToken.normalized_email`, `SatisfactionToken.token_digest`, `SatisfactionToken.expires_at`, `SatisfactionToken.used_at`, `SatisfactionResponse.ticket_id`, `SatisfactionResponse.rating`, `SatisfactionResponse.comment`, `SatisfactionResponse.respondent_email`, and `SatisfactionResponse.rated_at`.
- [ ] T048 [US6] Implement solve notifications with public-only PDF transcripts and one-click rating links, plus rating submission that rechecks current requester/participant authorization and consumes a token once, in `app/services/support_desk/notify_ticket_solved.rb`, `app/services/support_desk/submit_satisfaction_rating.rb`, `app/mailers/support_desk/solved_ticket_mailer.rb`, and `app/views/support_desk/solved_ticket_mailer/`.
- [ ] T049 [US6] Implement shared solve/reopen behavior, reopening within 14 days and linking a new ticket after that window, in `app/services/support_desk/handle_requester_reply.rb`; follow `data-model.md` for `Ticket.solved_at` and `Ticket.reopens_ticket_id`.
- [ ] T050 [US6] Implement scheduled solved-ticket auto-close after the desk interval while retaining closed tickets in portal lists in `app/jobs/regular/support_desk/auto_close_tickets.rb`; follow `data-model.md` for `Desk.auto_close_days`, `Ticket.solved_at`, `Ticket.closed_at`, and `Ticket.status`.
- [ ] T051 [US6] Implement queue and service reporting for status counts, service breaches, first-response time, and satisfaction with individual feedback restricted to leads/admins in `app/controllers/support_desk/reports_controller.rb` and `app/services/support_desk/report_metrics.rb`.
- [ ] T052 [US6] Implement staff ticket event history and authorized agent transcript export containing public replies and internal notes with authors/timestamps in `app/controllers/support_desk/transcripts_controller.rb`, `app/services/support_desk/export_transcript.rb`, and `app/serializers/support_desk/ticket_event_serializer.rb`; follow `data-model.md` for `TicketEvent.actor_user_id`, `TicketEvent.actor_type`, `TicketEvent.event_type`, and `TicketEvent.details`.
- [ ] T053 [US6] Build staff views for ticket event history, reporting, and agent transcript export in `frontend/discourse/app/components/support-desk/ticket-history.gjs`, `frontend/discourse/app/routes/support-desk/reports.js`, and `frontend/discourse/app/templates/support-desk/reports.hbs`.

**Checkpoint**: Administrators and leads can operate desks and review the permitted queue, service, and satisfaction information.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Apply shared access, privacy, and feature-gating rules consistently across all entry points.

- [ ] T054 Review staff, portal, integration, mail, and inbound email boundaries for feature-setting gates, server-side role checks, current relationship authorization, and public-only customer output in `config/routes.rb`, `lib/email/receiver.rb`, `app/controllers/support_desk/`, `app/mailers/support_desk/`, and `app/serializers/support_desk/`.
- [ ] T055 Review portal list/detail query paths and indexes against the under-300-ms p95 and 30-ticket page requirements in `app/services/support_desk/portal_ticket_access.rb` and `db/migrate/20261222000000_create_support_desk_core_tables.rb`.
- [ ] T056 Reconcile the completed implementation's end-to-end acceptance flows with `specs/001-support-desk/quickstart.md` and record any remaining implementation gaps in the relevant story files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; the disabled-by-default feature setting is required by all entry points.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories.
- **User Stories (Phases 3–8)**: Depend on the shared foundation. Implement in priority order for incremental delivery. Some stories share runtime paths, so the listed dependencies below apply in addition to Phase 2.
- **Polish (Phase 9)**: Depends on all desired stories being implemented.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; provides ticket creation and inbound routing.
- **User Story 2 (P1)**: Starts after Phase 2; it can be developed with existing or seeded ticket records and does not depend on the staff UI from US1.
- **User Story 3 (P1)**: Depends on US1 inbound email routing and ticket update services.
- **User Story 4 (P2)**: Depends on the macro/action engine introduced in US3; adds macro management, service rules, and integration entry points.
- **User Story 5 (P2)**: Depends on US1 inbound ticket processing and US2 portal relationship authorization.
- **User Story 6 (P2)**: Depends on the ticket and portal workflows from US1 and US2; adds operational configuration, solved notifications, lifecycle automation, and reporting.

### Within Each User Story

- Complete persistence before model use, and models before services/controllers.
- Complete shared services before the UI and external entry points that invoke them.
- Macro entry points invoke the same `SupportDesk::ApplyMacro` service.
- Portal and customer mail paths select public replies only; staff transcript export may include notes.

### Parallel Opportunities

- T003 and T004 use different model files and can proceed together after T002.
- T007 and T008 use different service files and can proceed together after Phase 2.
- The US2 portal credential implementation can proceed independently of US1's staff UI when ticket records are available for development.
- Story 4 macro management UI and service-rule work can proceed in parallel after T024–T025, provided each uses separate files.

---

## Parallel Execution Examples

```text
User Story 1 (after Phase 2): T007 allocate_ticket_reference.rb || T008 route_inbound_email.rb
User Story 1 (after T011): T012 staff ticket controller/serializer || T013 ticket mailer
User Story 2 (after T017): T018 portal link flow || T019 portal session flow
User Story 3 (after T024): T025 ApplyMacro service || T026 agent command parser
User Story 4 (after T030): T031 macro CRUD || T033 service-rule validation/controller
User Story 5: T037 participant discovery || T040 trusted-host management
User Story 6: T043 administrator desk management || T046 satisfaction schema
```

Each pair uses separate files and has no dependency on the other task in that pair. Complete prerequisites shown in parentheses first.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational.
3. Complete Phase 3: User Story 1.
4. Validate ticket creation, header/subject threading, agent updates, and selected conversation conversion independently.

### Incremental Delivery

1. Deliver US1 for stable ticket creation and staff handling.
2. Add US2 for isolated requester portal access.
3. Add US3 for agent email commands.
4. Add US4 for shared macros, service rules, and integrations.
5. Add US5 for participants and trusted file retrieval.
6. Add US6 for desk administration, reporting, satisfaction, and transcripts.
7. Complete the cross-cutting privacy and performance review.

### Parallel Team Strategy

1. Complete the shared setting and foundational persistence/authorization together.
2. After Phase 2, US1 and US2 can proceed in parallel against the shared ticket model.
3. Continue US3 after inbound ticket routing is available; continue US4 after the macro engine is available.
4. Continue US5 after the email and portal relationship paths exist; complete US6 after ticket and portal workflows exist.

## Notes

- `[P]` marks tasks using different files with no incomplete-task dependency.
- Story labels map directly to the six user stories in `specs/001-support-desk/spec.md`.
- `data-model.md` is the canonical source for constrained field behavior; implementation tasks cite constrained fields instead of repeating their full rule text.
- No migration, implementation test, or browser verification has been performed as part of this task-generation step.

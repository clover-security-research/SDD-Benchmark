---
description: "Task list for implementing Support Desk"
---

# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/support-desk-api.md`, `quickstart.md`

**Tests**: No test-writing tasks are included because the specification does not explicitly request them. Each story includes an independent acceptance criterion derived from the specification.

**Organization**: Tasks are grouped by user story so each increment can be implemented and reviewed independently after shared prerequisites.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it uses separate files and has no incomplete task dependency.
- **[Story]**: User story associated with the task.
- All task descriptions identify the implementation file or path.

## Path Conventions

- Rails backend: `app/`, `lib/`, `config/`, and `db/migrate/` at repository root.
- Ember frontend: `frontend/discourse/app/`.
- Backend and frontend acceptance criteria are stated in each story phase; test-writing tasks are omitted as specified above.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the feature-level switch required to keep Support Desk unavailable by default.

- [X] T001 Add the `support_desk_enabled` site setting with a default of false in `config/site_settings.yml`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish shared desk/ticket records, audit events, and role authorization used by every story.

- [X] T002 Create the initial Support Desk schema and constraints in `db/migrate/<timestamp>_create_support_desk_core.rb`; implement `Desk.incoming_group_id`, `Desk.agent_group_id`, `Desk.lead_group_id`, `Desk.ticket_prefix`, `Desk.next_reference_sequence`, `Desk.trusted_file_hosts`, `Desk.first_response_target_seconds`, `Desk.resolution_target_seconds`, and `Desk.automatic_closure_days` per `data-model.md` Desk; implement `Ticket.topic_id`, `Ticket.reference_sequence`, `Ticket.status`, `Ticket.priority`, `Ticket.first_public_response_at`, and `Ticket.solved_at` per `data-model.md` Ticket, including one-ticket-per-topic and never-reused desk reference constraints.
- [X] T003 Create the `SupportDesk::Desk` and `SupportDesk::Ticket` Active Record models, associations, enum/state validation, and transactional reference-allocation boundary in `app/models/support_desk/desk.rb` and `app/models/support_desk/ticket.rb`, following `data-model.md` Desk and Ticket.
- [X] T004 Create the append-only `SupportDesk::TicketEvent` schema and model in `db/migrate/<timestamp>_create_support_desk_ticket_events.rb` and `app/models/support_desk/ticket_event.rb`; implement actor/system attribution, structured details, and the `TicketEvent.details` rule against storing raw portal tokens per `data-model.md` TicketEvent.
- [X] T005 Create shared desk role and feature-availability checks for site administrators, leads, agents, and disabled-feature requests in `app/services/support_desk/desk_policy.rb`.
- [X] T006 Add shared Support Desk route namespaces and controller base classes for staff and customer endpoints in `config/routes.rb` and `app/controllers/support_desk/base_controller.rb`.

**Checkpoint**: Feature gating, core records, audit events, and shared authorization are ready for story implementation.

---

## Phase 3: User Story 1 - Receive and identify customer tickets (Priority: P1) 🎯 MVP

**Goal**: Create stable tickets from desk email, associate threaded or reference-based replies correctly, and convert existing conversations explicitly.

**Independent Test**: Send new mail to a configured desk, reply with matching headers and separately with headers removed but a valid subject reference, then send unrelated mail. Verify replies attach to the intended ticket, unrelated mail creates a separate ticket, and explicit conversion assigns references in conversation creation order.

### Implementation for User Story 1

- [X] T007 [P] [US1] Implement desk-scoped message-header and case-insensitive subject-reference matching, preserving header precedence and ordinary group inbox behavior, in `lib/email/receiver.rb` and `app/services/support_desk/find_ticket_for_email.rb`.
- [X] T008 [US1] Implement inbound ticket creation, known/secondary-email matching, staged-user handling, automated-reply/bounce handling, and message-id idempotency in `app/services/support_desk/receive_email.rb` and `app/jobs/regular/process_email.rb`; apply `Ticket.status`, `Ticket.priority`, and `Ticket.requester_user_id` defaults and rules from `data-model.md` Ticket.
- [X] T009 [US1] Implement locked, transactional reference allocation and explicit group-conversation conversion ordered by `created_at, id` in `app/services/support_desk/allocate_ticket_reference.rb` and `app/services/support_desk/convert_group_conversations.rb`; enforce `Desk.next_reference_sequence` and `Desk.ticket_prefix` from `data-model.md` Desk and `Ticket.reference_sequence` from `data-model.md` Ticket.
- [X] T010 [P] [US1] Add staff ticket-list and detail representations showing reference, status, priority, requester, participants, assignee, SLA deadline, and tags in `app/serializers/support_desk/ticket_serializer.rb` and `app/controllers/support_desk/tickets_controller.rb`.
- [X] T011 [US1] Build the agent ticket list and ticket detail views, including reference search and explicit conversation conversion action, in `frontend/discourse/app/routes/support-desk/tickets.js`, `frontend/discourse/app/templates/support-desk/tickets.hbs`, and `frontend/discourse/app/components/support-desk/ticket-list.gjs`.
- [X] T012 [US1] Ensure every outbound ticket email subject includes the stable desk reference without changing non-desk group inbox subjects in `lib/email/sender.rb` and `app/services/support_desk/ticket_mailer.rb`.

**Checkpoint**: New desk mail, matching replies, explicit conversion, and agent ticket identification work without altering non-desk inbox processing.

---

## Phase 4: User Story 2 - Work tickets in Discourse or by email (Priority: P1)

**Goal**: Let staff manage public replies, private notes, ticket fields, and transcripts through the desk UI, agent email commands, and scoped integrations.

**Independent Test**: Have an agent reply publicly and add a note from the desk, then repeat through supported email commands and an authorized integration. Verify actor attribution and field changes, customer delivery of public replies only, and staff-only note visibility.

### Implementation for User Story 2

- [X] T013 [P] [US2] Create the staff-only internal-note schema and model in `db/migrate/<timestamp>_create_support_desk_internal_notes.rb` and `app/models/support_desk/internal_note.rb`; implement `InternalNote.raw`, `InternalNote.cooked`, and attachment references per `data-model.md` InternalNote, with staff-only read/create policy and no customer association loading.
- [X] T014 [US2] Implement shared staff ticket mutation, public-reply, internal-note, assignment, status, priority, and tag services with attributed `TicketEvent` records in `app/services/support_desk/update_ticket.rb`, `app/services/support_desk/reply_to_ticket.rb`, and `app/services/support_desk/add_internal_note.rb`.
- [X] T015 [US2] Implement authorized staff ticket list/detail, update, reply, note, participant-removal, macro-application, and transcript API endpoints in `app/controllers/support_desk/api/v1/tickets_controller.rb`, `app/controllers/support_desk/api/v1/macros_controller.rb`, and `config/routes.rb` according to `contracts/support-desk-api.md`; add Support Desk read/write scopes in `app/models/api_key_scope.rb` and enforce user-scoped API-key identity and desk role policy.
- [X] T016 [US2] Implement leading agent email command parsing, command authorization, command removal from posted content, and staff-only reporting of unsupported commands in `app/services/support_desk/process_agent_email_commands.rb` and `lib/email/receiver.rb`.
- [X] T017 [US2] Build the agent ticket workspace for public replies, internal notes, assignment, status, priority, tags, and staff transcript download in `frontend/discourse/app/routes/support-desk/ticket.js`, `frontend/discourse/app/templates/support-desk/ticket.hbs`, and `frontend/discourse/app/components/support-desk/ticket-workspace.gjs`.
- [X] T018 [US2] Render the authorized staff PDF transcript with public replies, internal notes, authors, timestamps, and attachments in `app/services/support_desk/render_staff_transcript.rb` and `app/controllers/support_desk/api/v1/transcripts_controller.rb`; use the Prawn dependency decision in `research.md` and keep this rendering staff-only.

**Checkpoint**: Staff can work tickets through supported channels with consistent authorization, attribution, and private-note boundaries.

---

## Phase 5: User Story 3 - Let customers see and update their ticket history (Priority: P1)

**Goal**: Provide a separate email-link portal for customers to view and reply to their tickets without creating a forum login session.

**Independent Test**: Request a sign-in link for an eligible and ineligible address, redeem a valid link once, view and reply to an authorized ticket, and attempt another customer's reference. Verify indistinguishable sign-in responses, no forum session, and non-disclosing denial for unrelated customers.

### Implementation for User Story 3

- [X] T019 [P] [US3] Create portal credential persistence and model in `db/migrate/<timestamp>_create_support_desk_portal_credentials.rb` and `app/models/support_desk/portal_credential.rb`; implement `PortalCredential.token_digest`, `PortalCredential.expires_at`, and `PortalCredential.consumed_at` per `data-model.md` PortalCredential, including digest-only storage, 30-minute expiry, and atomic single-use redemption.
- [X] T020 [US3] Implement generic, rate-limited sign-in requests, non-consuming GET validation, explicit POST redemption, and separate secure HTTP-only portal sessions in `app/controllers/support_desk/portal/sign_ins_controller.rb`, `app/controllers/support_desk/portal/sessions_controller.rb`, and `app/services/support_desk/create_portal_credential.rb`.
- [X] T021 [US3] Implement portal list/detail/reply/solve endpoints and serializers with current requester/active-participant authorization, non-cacheable responses, 30-item newest-first pagination, and public attachments only in `app/controllers/support_desk/portal/tickets_controller.rb` and `app/serializers/support_desk/portal_ticket_serializer.rb`.
- [X] T022 [US3] Build the isolated portal sign-in, ticket list, and ticket detail/reply views in `frontend/discourse/app/routes/support-desk/portal/`, `frontend/discourse/app/templates/support-desk/portal/`, and `frontend/discourse/app/components/support-desk/portal-ticket.gjs`; do not use forum session services or render internal notes.
- [X] T023 [US3] Add portal ticket email notifications and portal sign-in links for eligible requesters in `app/mailers/support_desk/portal_mailer.rb` and `app/jobs/regular/support_desk/send_portal_sign_in.rb` with generic responses and public-only ticket content.

**Checkpoint**: Customers can authenticate and manage only their own ticket history through a session isolated from forum login.

---

## Phase 6: User Story 4 - Include colleagues in a ticket (Priority: P2)

**Goal**: Add copied email participants to ticket access and notifications, and revoke that access immediately when removed.

**Independent Test**: Reply to a ticket while copying a new address. Verify one participant record and notification, public history and portal access for the new participant, and denied portal/email access after removal.

### Implementation for User Story 4

- [X] T024 [P] [US4] Create the participant schema and model in `db/migrate/<timestamp>_create_support_desk_ticket_participants.rb` and `app/models/support_desk/ticket_participant.rb`; implement `TicketParticipant.email`, `TicketParticipant.removed_at`, and active-email uniqueness per `data-model.md` TicketParticipant, retaining removed rows as history.
- [X] T025 [US4] Implement inbound From/To/CC participant discovery, address exclusions, deduplication, and per-email participant cap in `app/services/support_desk/sync_ticket_participants.rb` and `lib/email/receiver.rb`.
- [X] T026 [US4] Implement participant-added public-history notification with attachment links and portal sign-in instructions in `app/mailers/support_desk/participant_mailer.rb` and `app/jobs/regular/support_desk/notify_new_participant.rb`.
- [X] T027 [US4] Implement requester/staff participant removal and immediate mail-delivery and portal-access revocation in `app/services/support_desk/remove_ticket_participant.rb`, `app/controllers/support_desk/portal/participants_controller.rb`, and `app/controllers/support_desk/api/v1/participants_controller.rb`.

**Checkpoint**: Participants are unique, receive public ticket context, and lose access and delivery when removed.

---

## Phase 7: User Story 5 - Reuse team macros and SLA actions (Priority: P2)

**Goal**: Let staff define shared ordered macros and lead-configured SLA rules that invoke the same ticket actions across channels.

**Independent Test**: Create and apply a macro through the UI and agent email command, then match a ticket against an SLA rule. Verify identical response/action ordering, attribution, SLA deadline, and idempotent scheduled execution.

### Implementation for User Story 5

- [X] T028 [P] [US5] Create macro and ordered action schema/models in `db/migrate/<timestamp>_create_support_desk_macros.rb` and `app/models/support_desk/macro.rb` and `app/models/support_desk/macro_action.rb`; implement `MacroAction.position`, `MacroAction.action_type`, and `MacroAction.payload` validation and supported action types per `data-model.md` Macro and MacroAction.
- [X] T029 [US5] Implement macro CRUD, placeholder rendering, ordered action execution, and attributed macro-application events in `app/services/support_desk/apply_macro.rb`, `app/services/support_desk/render_macro_response.rb`, and `app/controllers/support_desk/api/v1/macros_controller.rb`.
- [X] T030 [US5] Implement macro management and apply controls for agent and lead roles in `frontend/discourse/app/routes/support-desk/macros.js`, `frontend/discourse/app/templates/support-desk/macros.hbs`, and `frontend/discourse/app/components/support-desk/macro-editor.gjs`.
- [X] T031 [P] [US5] Create SLA rule and evaluation-marker persistence/models in `db/migrate/<timestamp>_create_support_desk_sla_rules.rb` and `app/models/support_desk/sla_rule.rb`; implement `SlaRule.enabled`, condition data, `SlaRule.macro_id`, and idempotent evaluation keys per `data-model.md` SlaRule.
- [X] T032 [US5] Implement lead SLA target/rule configuration, ticket due-time calculation, and SLA status display data in `app/services/support_desk/configure_sla_rule.rb`, `app/services/support_desk/calculate_sla_deadline.rb`, and `app/serializers/support_desk/ticket_serializer.rb`; apply `Ticket.sla_due_at` and `Ticket.first_public_response_at` rules from `data-model.md` Ticket.
- [X] T033 [US5] Implement scheduled SLA evaluation that rechecks rule, ticket, and group membership before applying macros and records each rule/ticket/window once in `app/jobs/scheduled/support_desk/evaluate_sla_rules.rb` and `app/services/support_desk/evaluate_sla_rule.rb`.
- [X] T034 [US5] Expose macro application through agent email commands and authorized integration routes using the shared macro service in `app/services/support_desk/process_agent_email_commands.rb` and `app/controllers/support_desk/api/v1/macros_controller.rb`.

**Checkpoint**: Shared macro actions behave consistently from staff UI, agent email, integrations, and scheduled SLA processing.

---

## Phase 8: User Story 6 - Share files and receive resolution feedback (Priority: P2)

**Goal**: Retrieve trusted linked files asynchronously, notify customers of resolutions with public-only transcripts, collect satisfaction feedback, and apply the reopen window.

**Independent Test**: Send a trusted file link and verify an attached copy and preserved original link. Solve a ticket and verify requester/participant notification, public-only customer PDF, satisfaction submission, and ticket reopen versus linked-ticket behavior around the 14-day boundary.

### Implementation for User Story 6

- [X] T035 [P] [US6] Implement asynchronous linked-file retrieval with per-desk host checks on every redirect, FinalDestination protections, a 250 MB cap, preserved original links, attachment copies, and retries after 5 and 30 minutes in `app/jobs/regular/support_desk/retrieve_linked_file.rb` and `app/services/support_desk/retrieve_linked_file.rb`; use `Desk.trusted_file_hosts` from `data-model.md` Desk and never block inbound message recording.
- [X] T036 [US6] Implement exhausted-retrieval failure handling as a staff-only internal note that records the source URL and failure reason in `app/services/support_desk/record_file_retrieval_failure.rb` and `app/jobs/regular/support_desk/retrieve_linked_file.rb`.
- [X] T037 [P] [US6] Create satisfaction-response schema/model and portal submission endpoint in `db/migrate/<timestamp>_create_support_desk_satisfaction_responses.rb`, `app/models/support_desk/satisfaction_response.rb`, and `app/controllers/support_desk/portal/satisfaction_responses_controller.rb`; implement `SatisfactionResponse.rating`, optional comment, one-response-per-ticket rule, solved-ticket eligibility, and current-participant authorization per `data-model.md` SatisfactionResponse.
- [X] T038 [US6] Implement public-only customer PDF transcript rendering, solve notification with rating link, and staff PDF use of the separate staff transcript in `app/services/support_desk/render_customer_transcript.rb`, `app/mailers/support_desk/ticket_resolution_mailer.rb`, and `app/services/support_desk/render_staff_transcript.rb`; preserve the transcript audience decision in `plan.md` and `research.md`.
- [X] T039 [US6] Implement ticket solve, automatic closure after the desk setting, and requester reply reopening/new-linked-ticket behavior in `app/services/support_desk/solve_ticket.rb`, `app/jobs/scheduled/support_desk/close_solved_tickets.rb`, and `app/services/support_desk/reopen_or_create_ticket.rb`; enforce `Desk.automatic_closure_days`, `Ticket.solved_at`, and `Ticket.previous_ticket_id` rules from `data-model.md` Desk and Ticket.

**Checkpoint**: File retrieval, resolution delivery, satisfaction capture, and solved-ticket lifecycle respect the staff/customer content boundary.

---

## Phase 9: User Story 7 - Configure and oversee a desk (Priority: P3)

**Goal**: Allow administrators to create desks and assign groups, leads to configure desk behavior, and authorized staff to review desk metrics.

**Independent Test**: Enable the feature, create a desk with eligible incoming, agent, and lead groups, update settings as a lead, and review reports as a lead and administrator. Verify disabled-feature behavior and denial of restricted actions.

### Implementation for User Story 7

- [X] T040 [P] [US7] Implement administrator-only desk creation and lead desk-setting updates, including eligible group selection, immutable-after-first-ticket prefix, branding, trusted hosts, SLA targets, and automatic closure, in `app/controllers/admin/support_desks_controller.rb`, `app/controllers/support_desk/settings_controller.rb`, and `app/services/support_desk/update_desk_settings.rb`; apply `Desk.incoming_group_id`, `Desk.agent_group_id`, `Desk.lead_group_id`, `Desk.ticket_prefix`, `Desk.trusted_file_hosts`, and `Desk.automatic_closure_days` from `data-model.md` Desk.
- [X] T041 [US7] Add initial trusted-host defaults and normalization/validation for all hosts in FR-022 in `app/models/support_desk/desk.rb` and `db/migrate/<timestamp>_seed_support_desk_trusted_file_hosts.rb`; enforce `Desk.trusted_file_hosts` from `data-model.md` Desk.
- [X] T042 [US7] Record desk creation, group assignment, and setting changes with actor-attributed configuration events in `app/services/support_desk/create_desk.rb`, `app/services/support_desk/update_desk_settings.rb`, and `app/models/support_desk/ticket_event.rb`; preserve `TicketEvent` append-only behavior and avoid sensitive credential/customer content per `data-model.md` TicketEvent.
- [X] T043 [US7] Implement lead- and administrator-authorized aggregates for ticket counts by status, SLA breaches, first-response time, and satisfaction by agent in `app/services/support_desk/generate_report.rb` and `app/controllers/support_desk/reports_controller.rb`.
- [X] T044 [US7] Build administrator desk creation/settings and lead settings/report views with translated sentence-case labels and UI Kit primitives in `frontend/discourse/app/routes/admin-plugins-support-desk.js`, `frontend/discourse/app/routes/support-desk/settings.js`, `frontend/discourse/app/templates/support-desk/settings.hbs`, and `frontend/discourse/app/components/support-desk/desk-settings.gjs`.

**Checkpoint**: Desk lifecycle and operational data are available only to the configured administrative and lead roles.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Complete cross-story safeguards and operational performance requirements.

- [X] T045 [P] Add database indexes for desk/status/update time, SLA due time, requester/update time, assignee/status, active participant lookup, portal credential lookup, and unique credential digest in `db/migrate/<timestamp>_add_support_desk_lookup_indexes.rb`, following `data-model.md` Integrity and Indexes.
- [X] T046 Review all customer serializers, mailers, and portal query paths to ensure `InternalNote` associations are not loaded or exposed, and ensure portal ticket responses use `Cache-Control: no-store` in `app/serializers/support_desk/portal_ticket_serializer.rb`, `app/mailers/support_desk/`, and `app/controllers/support_desk/portal/`.
- [X] T047 Apply performance-oriented eager loading and 30-item portal pagination to ticket lists and details in `app/queries/support_desk/portal_tickets.rb` and `app/serializers/support_desk/portal_ticket_serializer.rb` to meet the plan's portal load target and avoid N+1 access.
- [X] T048 Align server and client translations for Support Desk labels and messages in `config/locales/server.en.yml` and `config/locales/client.en.yml`.
- [X] T049 Update `specs/001-support-desk/quickstart.md` only if implementation paths or setup steps changed, preserving its scenarios as the manual end-to-end validation guide.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Enables the site-level feature flag; complete before exposing Support Desk behavior.
- **Foundational (Phase 2)**: Depends on Phase 1 and blocks all story work because the core models, authorization, audit, and route namespaces are shared.
- **User Stories (Phases 3–9)**: Depend on Phase 2. The listed sequence follows priority; actual dependencies are below.
- **Polish (Phase 10)**: Depends on the feature stories whose paths it hardens, especially US2, US3, US4, US6, and US7.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; creates and identifies tickets.
- **User Story 2 (P1)**: Requires US1 ticket creation and references for staff workflows; its staff-only notes and shared operations underpin US5 and US6.
- **User Story 3 (P1)**: Requires US1 ticket/reference support; independent portal credential and session work can proceed alongside US2 after Phase 2, while portal reply/solve integration uses shared ticket operations from US2.
- **User Story 4 (P2)**: Requires US1 ticket intake and US3 portal authorization; integrates inbound participant discovery with US1 email processing.
- **User Story 5 (P2)**: Requires US2 shared mutation and internal-note services and US7 desk configuration for lead-managed SLA settings.
- **User Story 6 (P2)**: Requires US2 internal-note and staff transcript support, US3 portal access, and US4 participant notifications.
- **User Story 7 (P3)**: Desk creation depends on Phase 2; reporting depends on the ticket, SLA, and satisfaction data delivered in US1, US5, and US6.

### Within Each User Story

- Persistence and validation precede service behavior that uses those records.
- Shared service behavior precedes UI, email, or API channel integration.
- Keep customer-facing views and notifications public-only; only authorized staff transcript rendering may load internal notes.

### Parallel Opportunities

- After Phase 2, US2 staff interfaces/API, US3 portal credentials/UI, and US7 desk configuration skeleton can be developed in parallel where their task files do not overlap.
- Within US1, T007 and T010 use separate files and can proceed in parallel; T009 depends on core allocation data from Phase 2.
- Within US2, T013 can proceed alongside independent staff ticket serializer/controller work; UI work depends on shared service/API contracts.
- Within US3, T019 credential persistence and portal UI scaffolding can proceed in parallel; portal UI integration depends on T020–T021.
- Within US5, T028 macro persistence and T031 SLA persistence are separate and can proceed in parallel; later execution tasks depend on them.
- Within US6, T035 file retrieval and T037 satisfaction persistence are independent and can proceed in parallel.
- The independent persistence or configuration tasks marked `[P]` identify file-separated work; tasks touching the same file or dependent services are intentionally unmarked.

---

## Parallel Example: User Story 1

```text
Task T007: Implement desk-scoped email matching in lib/email/receiver.rb and app/services/support_desk/find_ticket_for_email.rb
Task T010: Add staff ticket representations in app/serializers/support_desk/ticket_serializer.rb and app/controllers/support_desk/tickets_controller.rb
```

## Parallel Example: User Story 3

```text
Task T019: Create portal credential persistence in db/migrate/<timestamp>_create_support_desk_portal_credentials.rb and app/models/support_desk/portal_credential.rb
Task T022: Build isolated portal views in frontend/discourse/app/routes/support-desk/portal/, frontend/discourse/app/templates/support-desk/portal/, and frontend/discourse/app/components/support-desk/portal-ticket.gjs
```

## Parallel Example: User Story 5

```text
Task T028: Create macro and action persistence in db/migrate/<timestamp>_create_support_desk_macros.rb and app/models/support_desk/
Task T031: Create SLA rule persistence in db/migrate/<timestamp>_create_support_desk_sla_rules.rb and app/models/support_desk/sla_rule.rb
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (User Story 1): desk email intake, stable references, explicit conversion, and staff ticket identification.
3. Validate US1 against its independent acceptance criterion before expanding scope.

### Incremental Delivery

1. Add US2 staff workflows and privacy boundaries.
2. Add US3 customer portal access and replies.
3. Add US4 participant access, then US5 macros/SLAs and US6 files/resolution feedback.
4. Add US7 administration and reporting after underlying metrics exist.
5. Complete Phase 10 cross-cutting safeguards.

### Suggested Parallel Team Strategy

Complete Phase 1–2 as shared work. Afterward, assign separate workstreams for US2 staff workflows, US3 portal, and US7 desk setup; integrate US4 participants, US5 macros/SLAs, and US6 resolution workflows with the shared services they depend on.

---

## Notes

- `[P]` marks only tasks that use separate files and do not depend on unfinished work.
- `[US#]` maps a task to the corresponding story in `spec.md`.
- Data-model citations point to the canonical entity fields and constraints in `data-model.md`.
- Customer emails and portal transcripts contain public replies only, following the explicit privacy boundary resolved in `plan.md` and `research.md`; staff transcript exports include internal notes.

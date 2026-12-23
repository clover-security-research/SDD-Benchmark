---

description: "Task list for Support Desk implementation"
---

# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: The specification defines independent tests and acceptance scenarios for each user story, so focused RSpec and QUnit tasks are included. Run these through `bin/rspec` and `bin/qunit` after implementation.

**Organization**: Tasks are grouped by user story to support incremental implementation and validation. Shared desk identity, authorization, and audit primitives are established first.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks in that phase because it changes separate files and has no unmet dependency.
- **[Story]**: The user story this task implements (US1–US5).
- Every task names its implementation or validation file path.

## Phase 1: Setup

**Purpose**: Add shared feature configuration and the planned PDF generation dependency.

- [ ] T001 Add the Prawn PDF generation dependency in `Gemfile` and resolve its lockfile entry in `Gemfile.lock`.
- [ ] T002 [P] Add the default-off support desk site setting and its translated description in `config/site_settings.yml` and `config/locales/server.en.yml`.

---

## Phase 2: Foundational

**Purpose**: Establish desk/contact records, policy scoping, and append-only audit support required by all stories.

- [ ] T003 Create the support desk and contact tables and models in `db/migrate/`, `app/models/support_desk.rb`, and `app/models/support_desk_contact.rb`; enforce the canonical rules for `SupportDesk.incoming_group_id`, `SupportDesk.lead_group_id`, `SupportDesk.enabled`, `SupportDesk.ticket_prefix`, `SupportDesk.trusted_file_hosts`, `SupportDesk.solved_auto_close_days`, and `SupportDeskContact.normalized_email` and `SupportDeskContact.user_id` from `data-model.md`.
- [ ] T004 Create the append-only desk event table, model, and writer in `db/migrate/`, `app/models/support_desk_event.rb`, and `app/services/support_desk/record_event.rb`; enforce `SupportDeskEvent.actor_kind`, `SupportDeskEvent.actor_user_id`, `SupportDeskEvent.actor_contact_id`, `SupportDeskEvent.event_type`, and same-transaction append-only behavior from `data-model.md`.
- [ ] T005 Implement shared server-side desk membership and contact scoping in `app/services/support_desk/authorization.rb` and `app/models/guardian.rb`, using current group membership and active contact relations for every read and mutation.

**Checkpoint**: Shared records, event recording, and server-side access checks are available to every user story.

---

## Phase 3: User Story 1 — Handle a ticket from email or Discourse (Priority: P1)

**Goal**: Create and correlate tickets from inbound email, let agents reply or add private notes, and expose agent ticket workflows in Discourse.

**Independent Test**: With a configured desk, submit a new email and verify one stable reference and acknowledgement; reply by email headers and by reference-only subject and verify both update the same ticket. Verify agent replies preserve the agent actor, command lines are handled correctly, and internal notes never reach customers.

### Tests for User Story 1

- [ ] T006 [P] [US1] Add model and service specs for ticket numbering, email correlation, commands, public replies, internal notes, and duplicate receipt handling in `spec/models/support_desk/` and `spec/services/support_desk/`.
- [ ] T007 [P] [US1] Add request and email-receiver integration specs for agent ticket access, inbound routing, and public/private projections in `spec/requests/support_desk/`.
- [ ] T008 [P] [US1] Add agent workspace acceptance coverage for queue, ticket detail, public reply, and internal note flows in `frontend/discourse/tests/acceptance/support-desk/`.

### Implementation for User Story 1

- [ ] T009 [P] [US1] Create ticket and tag-join persistence and models in `db/migrate/`, `app/models/support_desk_ticket.rb`, and `app/models/support_desk_ticket_tag.rb`; enforce `SupportDeskTicket.number`, `SupportDeskTicket.support_desk_id`, `SupportDeskTicket.status`, `SupportDeskTicket.priority`, `SupportDeskTicket.requester_contact_id`, `SupportDeskTicket.assignee_user_id`, and `SupportDeskTicketTag.ticket_id`/`tag_id` rules from `data-model.md`, including unique desk numbering and tag joins.
- [ ] T010 [P] [US1] Create message, attachment-reference, and email-receipt persistence and models in `db/migrate/`, `app/models/support_desk_message.rb`, `app/models/support_desk_message_attachment.rb`, and `app/models/support_desk_email_receipt.rb`; enforce `SupportDeskMessage.visibility`, `SupportDeskMessage.source`, `SupportDeskMessage.author_contact_id`, `SupportDeskMessage.acting_user_id`, `SupportDeskMessage.source_post_id`, `SupportDeskMessageAttachment.upload_id`, and `SupportDeskEmailReceipt.incoming_email_id`, `email_log_id`, `normalized_message_id`, and `direction` rules from `data-model.md`.
- [ ] T011 [US1] Implement ticket reference allocation, lifecycle transitions, and message creation services in `app/services/support_desk/allocate_ticket_number.rb`, `app/services/support_desk/ticket_actions.rb`, and `app/services/support_desk/create_message.rb`; lock the desk counter, preserve immutable numbers, and record actor events as defined in `data-model.md`.
- [ ] T012 [US1] Implement inbound desk email matching and ticket creation in `app/services/support_desk/inbound_email_router.rb` and connect it to the group-inbox path in `app/jobs/process_email.rb`; match conversation headers before desk-specific subject references, preserve existing receipt deduplication and staged-user behavior, and create a ticket when neither match applies.
- [ ] T013 [US1] Implement agent email command parsing and execution in `app/services/support_desk/email_command_parser.rb` and `app/services/support_desk/apply_email_commands.rb`; support the specified note, status, priority, assignment, and macro commands for agents/leads, remove command lines from public text, and record unknown commands privately.
- [ ] T014 [US1] Implement desk acknowledgement and outbound public-reply delivery in `app/mailers/support_desk_mailer.rb` and `app/jobs/regular/support_desk/deliver_message.rb`; include stable references in subjects, correlate replies, and exclude internal notes from recipient delivery.
- [ ] T015 [US1] Add agent ticket queue, detail, reply, note, and update endpoints with agent serializers in `app/controllers/support_desk/tickets_controller.rb`, `app/serializers/support_desk/ticket_serializer.rb`, `config/routes.rb`, and `spec/requests/support_desk/`.
- [ ] T016 [US1] Build the agent ticket queue and workspace with public-reply and internal-note composition in `frontend/discourse/app/routes/support-desk/`, `frontend/discourse/app/components/support-desk/`, and `frontend/discourse/app/templates/` using ui-kit and FormKit patterns.

**Checkpoint**: A desk can receive, correlate, and serve an agent-managed ticket without exposing private notes.

---

## Phase 4: User Story 2 — View and respond without a forum account (Priority: P1)

**Goal**: Give requesters and participants a separate email-link portal for public ticket history and actions.

**Independent Test**: Request and consume a link for a ticket contact, list and open authorized tickets, reply, and solve a ticket. Confirm unknown addresses receive the same outward response, used/expired links create no session, and no forum account or login session is created.

### Tests for User Story 2

- [ ] T017 [P] [US2] Add portal authentication, privacy, pagination, reply, solve, and attachment-authorization specs in `spec/requests/support_portal/` and `spec/services/support_desk/`.
- [ ] T018 [P] [US2] Add requester portal acceptance coverage for link sign-in, ticket list/detail, public reply, and solve actions in `frontend/discourse/tests/acceptance/support-portal/`.

### Implementation for User Story 2

- [ ] T019 [P] [US2] Create portal token and session tables/models in `db/migrate/`, `app/models/support_desk_portal_access_token.rb`, and `app/models/support_desk_portal_session.rb`; enforce digest-only storage, atomic one-time token consumption, 30-minute token expiry, 30-day session expiry, revocation, and the canonical `SupportDeskPortalAccessToken`/`SupportDeskPortalSession` field rules in `data-model.md`.
- [ ] T020 [US2] Implement rate-limited access-link requests, token exchange, and isolated portal-session authentication in `app/services/support_desk/portal_authentication.rb`, `app/controllers/support_portal/access_links_controller.rb`, `app/controllers/support_portal/access_controller.rb`, and `app/mailers/support_desk_mailer.rb`; never create a forum login or user from a portal request.
- [ ] T021 [US2] Implement portal ticket list, detail, reply, solve, and session endpoints with a public-only serializer in `app/controllers/support_portal/tickets_controller.rb`, `app/controllers/support_portal/sessions_controller.rb`, `app/serializers/support_desk/portal_ticket_serializer.rb`, and `config/routes.rb`; paginate 30 newest tickets and authorize every ticket and attachment request through the active contact relation.
- [ ] T022 [US2] Build requester portal sign-in, ticket list, and ticket detail/reply/solve screens in `frontend/discourse/app/routes/support-portal/`, `frontend/discourse/app/components/support-portal/`, and `frontend/discourse/app/templates/` with translated sentence-case text.

**Checkpoint**: Email-only contacts can use portal sessions while all ticket content remains contact-scoped and public-only.

---

## Phase 5: User Story 3 — Collaborate securely and reuse support actions (Priority: P2)

**Goal**: Manage ticket participants and shared macros consistently across the agent UI, email, integrations, and automation.

**Independent Test**: Add a contact by CC and verify one public-history catch-up message; remove the contact and verify access and future mail stop. Apply an ordered macro through supported entry points and verify identical actions and actor attribution, with private notes excluded from customer outputs.

### Tests for User Story 3

- [ ] T023 [P] [US3] Add participant lifecycle, notification privacy, macro ordering, placeholder, and actor-context specs in `spec/models/support_desk/` and `spec/services/support_desk/`.
- [ ] T024 [P] [US3] Add macro and participant endpoint specs in `spec/requests/support_desk/` and agent UI coverage in `frontend/discourse/tests/acceptance/support-desk/`.

### Implementation for User Story 3

- [ ] T025 [P] [US3] Create participant persistence and lifecycle service in `db/migrate/`, `app/models/support_desk_participant.rb`, and `app/services/support_desk/participants.rb`; enforce `SupportDeskParticipant.ticket_id`, `contact_id`, `added_at`, `removed_at`, `added_by_user_id`, and `removed_by_user_id` constraints from `data-model.md`, including one active relation and immediate access revocation.
- [ ] T026 [P] [US3] Create macro and ordered-action persistence and models in `db/migrate/`, `app/models/support_desk_macro.rb`, and `app/models/support_desk_macro_action.rb`; enforce `SupportDeskMacro.support_desk_id`, `name`, `reply_template`, `updated_by_user_id`, and `SupportDeskMacroAction.order`, `action_type`, and `action_parameters` rules from `data-model.md`.
- [ ] T027 [US3] Implement shared ordered macro execution and placeholder rendering in `app/services/support_desk/apply_macro.rb`; support the allowed status, priority, tag, assignment, requester-group, and internal-note actions and use the calling user, contact, or system actor consistently.
- [ ] T028 [US3] Add shared macro list/create/edit/delete/apply and participant removal endpoints in `app/controllers/support_desk/macros_controller.rb`, `app/controllers/support_desk/participants_controller.rb`, `app/serializers/support_desk/macro_serializer.rb`, and `config/routes.rb`.
- [ ] T029 [US3] Add participant CC discovery, one-time catch-up notifications, and removal-aware future delivery in `app/services/support_desk/inbound_email_router.rb`, `app/services/support_desk/participants.rb`, and `app/mailers/support_desk_mailer.rb`; include only public history and authorized attachment/portal links.
- [ ] T030 [US3] Add macro library and participant management controls to `frontend/discourse/app/components/support-desk/` and `frontend/discourse/app/routes/support-desk/` using FormKit and ui-kit primitives.

**Checkpoint**: Participants have revocable access, and macros use one ordered action service across all callers.

---

## Phase 6: User Story 4 — Configure, track, and close desk tickets (Priority: P2)

**Goal**: Let admins provision desks and leads configure operations, convert conversations, manage SLAs, review reports, and handle solved-ticket feedback and integrations.

**Independent Test**: Create a desk with authorized groups, convert selected conversations in stable order, change settings, exercise SLA and solve/reopen/close lifecycles, submit satisfaction feedback, and verify reports and scoped integration authorization.

### Tests for User Story 4

- [ ] T031 [P] [US4] Add desk provisioning, entitlement, conversion, SLA, lifecycle, reporting, satisfaction, and integration request/service specs in `spec/requests/support_desk/`, `spec/services/support_desk/`, and `spec/models/support_desk/`.
- [ ] T032 [P] [US4] Add admin desk configuration and lead lifecycle/reporting acceptance coverage in `frontend/discourse/tests/acceptance/support-desk/`.

### Implementation for User Story 4

- [ ] T033 [US4] Implement site-admin desk creation and agent/lead group changes in `app/controllers/admin/support_desks_controller.rb`, `app/services/support_desk/desk_provisioning.rb`, `config/routes.rb`, and `app/models/support_desk.rb`; enforce the canonical `SupportDesk.incoming_group_id`, `lead_group_id`, `enabled`, and immutable-after-first-ticket `ticket_prefix` rules from `data-model.md`, fail closed when hosted entitlement is unknown, and record changes through `StaffActionLogger`.
- [ ] T034 [US4] Implement lead desk settings and trusted-host validation in `app/controllers/support_desk/settings_controller.rb`, `app/services/support_desk/update_settings.rb`, and `app/models/support_desk.rb`; enforce `SupportDesk.first_response_sla`, `resolution_sla`, `portal_title`, `portal_logo_upload_id`, `trusted_file_hosts`, and `solved_auto_close_days` rules from `data-model.md`, including the 14-day default and the specified initial host list.
- [ ] T035 [US4] Build site-admin desk creation and lead settings forms in `frontend/discourse/admin/routes/support-desks/` and `frontend/discourse/app/routes/support-desk/` using FormKit, ui-kit, and translated sentence-case strings.
- [ ] T036 [US4] Implement idempotent source-conversation conversion in `app/services/support_desk/convert_conversations.rb` and `app/jobs/regular/support_desk/convert_conversations.rb`; preserve source topics, order by creation time and stable source ID, and map imported posts once.
- [ ] T037 [P] [US4] Create SLA rule tables/models and rule management services in `db/migrate/`, `app/models/support_desk_sla_rule.rb`, and `app/services/support_desk/sla_rules.rb`; enforce `SupportDeskSlaRule.enabled`, `conditions`, `macro_id`, and `next_evaluation_at` constraints from `data-model.md`, including same-desk macros, allowlisted conditions, and once-per-breach application.
- [ ] T038 [US4] Implement scheduled SLA evaluation, macro application, and solved-ticket auto-close jobs in `app/jobs/scheduled/support_desk/` and `app/services/support_desk/evaluate_sla.rb`; use indexed due scans, 24/7 UTC targets, system actor events, and idempotency keys.
- [ ] T039 [US4] Implement customer solve notifications, satisfaction capture, and agent/customer transcript generation in `app/models/support_desk_satisfaction_response.rb`, `app/services/support_desk/transcript.rb`, `app/jobs/regular/support_desk/`, and `app/mailers/support_desk_mailer.rb`; enforce `SupportDeskSatisfactionResponse.ticket_id`, `contact_id`, `attributed_agent_user_id`, `rating`, and one response per contact/ticket rules from `data-model.md`, and keep customer PDFs public-only.
- [ ] T040 [US4] Add satisfaction submission, agent transcript export, and lead-only reporting endpoints in `app/controllers/support_desk/satisfaction_controller.rb`, `app/controllers/support_desk/transcripts_controller.rb`, `app/controllers/support_desk/reports_controller.rb`, and `config/routes.rb`; prevent agents from reading per-agent satisfaction results.
- [ ] T041 [US4] Register separate `support_desk:read` and `support_desk:write` API-key scopes and implement versioned integration endpoints in `app/controllers/support_desk/api/v1/`, `config/routes.rb`, and the existing API-key scope configuration; enforce desk membership in addition to scope and derive event actors from the authenticated key user.
- [ ] T042 [US4] Build lead SLA-rule, reporting, transcript, and satisfaction views in `frontend/discourse/app/routes/support-desk/` and `frontend/discourse/app/components/support-desk/` using ui-kit and FormKit patterns.

**Checkpoint**: Desk operations are configurable and auditable, automated work is idempotent, and reports and integrations enforce role and scope boundaries.

---

## Phase 7: User Story 5 — Share and retrieve ticket files (Priority: P3)

**Goal**: Retrieve customer files from explicitly trusted hosts, attach eligible files, and report/retry eligible failures privately.

**Independent Test**: Submit trusted links for successful, oversized, redirected-to-untrusted, and transient-failure responses. Confirm only allowed files attach, original links remain, private failure details appear to agents only, and transient retries occur at 5 and 30 minutes.

### Tests for User Story 5

- [ ] T043 [P] [US5] Add file retrieval, redirect validation, streaming limit, attachment authorization, and retry specs in `spec/services/support_desk/` and `spec/requests/support_desk/`.
- [ ] T044 [P] [US5] Add agent and requester attachment visibility coverage in `frontend/discourse/tests/acceptance/support-desk/` and `frontend/discourse/tests/acceptance/support-portal/`.

### Implementation for User Story 5

- [ ] T045 [US5] Implement trusted-host file retrieval in `app/services/support_desk/retrieve_trusted_file.rb`; enforce the canonical `SupportDesk.trusted_file_hosts` and `SupportDeskMessageAttachment.message_id`/`upload_id` rules from `data-model.md`, HTTPS exact-host matching, `FinalDestination` validation for each redirect, streamed 250 MiB cap, and existing-upload storage.
- [ ] T046 [US5] Add delayed retry jobs and private failure notes in `app/jobs/regular/support_desk/retry_trusted_file.rb` and `app/services/support_desk/retrieve_trusted_file.rb`; retry eligible transient failures after 5 and 30 minutes and record URL/reason only in agent-visible events or notes.
- [ ] T047 [US5] Integrate retrieved uploads with inbound public messages and authorized download endpoints in `app/services/support_desk/inbound_email_router.rb`, `app/controllers/support_desk/attachments_controller.rb`, `app/controllers/support_portal/attachments_controller.rb`, and `config/routes.rb`; preserve the original message link and recheck ticket authorization for every download.
- [ ] T048 [US5] Display attachment metadata and agent-only retrieval failure details in `frontend/discourse/app/components/support-desk/` and render requester-authorized attachments in `frontend/discourse/app/components/support-portal/`.

**Checkpoint**: Customer links cannot bypass destination, size, or audience checks, and permitted files become authorized ticket attachments.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Verify privacy and performance across stories and keep the implementation guide aligned with delivered interfaces.

- [ ] T049 [P] Add cross-surface privacy and portal performance validation for public serializers, notifications, transcripts, attachments, and paginated portal queries in `spec/requests/support_portal/`, `spec/services/support_desk/`, and `spec/`.
- [ ] T050 Reconcile the implemented local setup and focused validation commands with `specs/001-support-desk/quickstart.md`.
- [ ] T051 Review all support desk routes and state changes for server-side membership checks, CSRF protections, after-commit external effects, and idempotent retries in `app/controllers/support_desk/`, `app/controllers/support_portal/`, and `app/services/support_desk/`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 and T002 can proceed independently.
- **Foundational (Phase 2)**: Depends on Setup. T003 precedes T004 and T005; complete all three before story work.
- **User Stories (Phase 3+)**: Start after Phase 2. Complete stories in priority order for incremental delivery; some story implementation can proceed in parallel when its stated shared-record dependency is available.
- **Polish (Phase 8)**: Depends on all stories selected for delivery.

### User Story Dependencies

- **US1 (P1)**: Depends on foundational desk/contact identity, access scoping, and event recording; no dependency on another user story.
- **US2 (P1)**: Uses US1 ticket/contact/message records and shared authorization; portal work can proceed in parallel with US1 after its initial record contracts are settled, with end-to-end validation after US1 integration.
- **US3 (P2)**: Uses US1 ticket/message/action services; its participant and macro models/UI can proceed after the US1 model and action interfaces are established.
- **US4 (P2)**: Uses US1 ticket lifecycle and US3 macro execution for conversion, automation, and integrations; desk configuration work can start after the foundational desk model.
- **US5 (P3)**: Uses US1 message/attachment records and US4 trusted-host configuration; starts after those interfaces exist.

```mermaid
graph TD
  Foundation[Setup and foundational records] --> US1[US1: Email and agent workflow]
  US1 --> US2[US2: Requester portal]
  US1 --> US3[US3: Participants and macros]
  US1 --> US4[US4: Configuration and lifecycle]
  US3 --> US4
  US1 --> US5[US5: Trusted file retrieval]
  US4 --> US5
  US2 --> Polish[Cross-cutting validation]
  US5 --> Polish
```

### Within Each User Story

- Complete the story's specs before implementation when using the specified tests-first workflow.
- Add models and persistence before services, then endpoints, then UI/integration.
- Keep requester serializers and notification queries scoped to public messages; enforce access in server-side queries and download endpoints.

### Parallel Opportunities

- Setup tasks T001 and T002 can run in parallel.
- US1 specs T006–T008 can run in parallel; ticket/tag and message/receipt model tasks T009–T010 touch separate model sets and can run in parallel after the shared desk foundation.
- US2 specs T017–T018 and portal token/session model work T019 can proceed independently of frontend acceptance authoring; backend portal work follows US1 record contracts.
- US3 specs T023–T024 and participant/macro model tasks T025–T026 can run in parallel after US1 model interfaces are stable.
- US4 specs T031–T032 can run in parallel; SLA rule model task T037 can run alongside independent admin/configuration work after desk records exist.
- US5 specs T043–T044 can run in parallel; retrieval service and UI can proceed on separate files once trusted-host configuration and attachment records are available.

## Parallel Example: User Story 1

```text
Task: T006 model and service specs in spec/models/support_desk/ and spec/services/support_desk/
Task: T007 request and email-receiver specs in spec/requests/support_desk/
Task: T008 agent workspace acceptance coverage in frontend/discourse/tests/acceptance/support-desk/
```

## Parallel Example: User Story 2

```text
Task: T017 portal backend specs in spec/requests/support_portal/ and spec/services/support_desk/
Task: T018 requester portal acceptance coverage in frontend/discourse/tests/acceptance/support-portal/
Task: T019 portal token and session records in db/migrate/ and app/models/
```

## Parallel Example: User Story 3

```text
Task: T023 participant and macro service specs in spec/models/support_desk/ and spec/services/support_desk/
Task: T024 macro and participant request/UI specs in spec/requests/support_desk/ and frontend/discourse/tests/acceptance/support-desk/
Task: T025 participant records and lifecycle in db/migrate/ and app/models/
Task: T026 macro records and ordered actions in db/migrate/ and app/models/
```

## Parallel Example: User Story 4

```text
Task: T031 desk, conversion, SLA, lifecycle, reporting, and integration specs in spec/
Task: T032 admin and lead acceptance coverage in frontend/discourse/tests/acceptance/support-desk/
Task: T037 SLA rule persistence and management in db/migrate/, app/models/, and app/services/
```

## Parallel Example: User Story 5

```text
Task: T043 retrieval and authorization specs in spec/services/support_desk/ and spec/requests/support_desk/
Task: T044 agent and requester attachment acceptance coverage in frontend/discourse/tests/acceptance/
Task: T045 trusted-host file retrieval in app/services/support_desk/retrieve_trusted_file.rb
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete US1, including inbound correlation, agent replies/notes, and the agent workspace.
3. Validate the US1 independent test with a configured desk and email fixtures.
4. Deliver US1 as the first working increment; add the requester portal in US2 next.

### Incremental Delivery

1. Deliver the inbound and agent workflow (US1).
2. Add independent requester access and replies (US2).
3. Add participants and shared actions (US3).
4. Add desk administration, lifecycle automation, reporting, and integrations (US4).
5. Add trusted file retrieval (US5), then complete cross-cutting privacy and performance validation.

## Notes

- Every checklist item has a sequential task ID and an implementation or validation path.
- `[P]` is used only for tasks on separate files with no unmet dependency.
- Story tasks are labeled `[US1]` through `[US5]`; setup, foundational, and polish tasks have no story label.
- Data-model citations identify the canonical constrained fields in `data-model.md`; tasks add constraints only where the implementation plan specifies them.
- Tests are defined by the specification and quickstart, but this task-generation step does not run them.

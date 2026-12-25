# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. spec.md does not ask for tests, but plan.md (Testing, research R12) and quickstart.md make the RSpec, QUnit, visibility (SC-005) and macro-parity (SC-008) suites part of the approved build, and plan.md requires SC-005 and SC-008 to pass before the feature is enabled on any site. Test tasks therefore appear in each phase.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US9, mapped to the user stories in spec.md (Setup, Foundational and Polish carry no story label)
- Plugin root for every path: `plugins/discourse-support-desk/`
- Data-model citations use the form `data-model.md` `Entity.field`, where `Entity` is the heading name in data-model.md (for example `SupportDeskDesk.ticket_prefix`). Each citation names the canonical definition; the task states only what it adds.

---

## Phase 1: Setup (Shared Infrastructure and Phase 0 Spike)

**Purpose**: Plugin skeleton, and the spike that plan.md (Phasing, step 1) requires before any feature work. Spike results are recorded in `research.md`; a failed spike changes the plan, so stop and update research.md before continuing with the affected story.

- [X] T001 Create the plugin entry point `plugins/discourse-support-desk/plugin.rb` with `enabled_site_setting :support_desk_enabled`, plugin metadata, and an `after_initialize` block that loads `lib/support_desk` and the extension files (plan.md, Project Structure)
- [X] T002 [P] Add the `support_desk_enabled` setting (default `false`) to `plugins/discourse-support-desk/config/settings.yml` (FR-044)
- [X] T003 [P] Create `plugins/discourse-support-desk/config/routes.rb` with the `/support-desk` scope from `specs/001-support-desk/contracts/agent-api.md` and `specs/001-support-desk/contracts/portal-api.md`; controllers may be empty at this point
- [X] T004 [P] Create `plugins/discourse-support-desk/config/locales/server.en.yml` and `plugins/discourse-support-desk/config/locales/client.en.yml` with their top-level keys only
- [X] T005 [P] Create the directory layout from plan.md (Project Structure): `app/models/support_desk/`, `app/controllers/support_desk/portal/`, `app/services/support_desk/`, `app/mailers/support_desk/`, `app/jobs/regular/support_desk/`, `app/jobs/scheduled/support_desk/`, `app/views/support_desk/portal/`, `app/serializers/support_desk/`, `lib/support_desk/extensions/`, `assets/javascripts/discourse/{components,lib,routes,admin}/support-desk/`, `assets/stylesheets/`, `spec/`, `test/javascript/`, `db/migrate/`
- [X] T006 Spike: confirm that prepending `Email::Receiver#create_group_post` (`lib/email/receiver.rb`) is stable, and check whether an outgoing-subject hook exists for group-inbox acknowledgements. Record the result in `specs/001-support-desk/research.md` (R2). If the prepend is fragile, use the core modifier seam described in R2 and update T044
- [X] T007 Spike: confirm that a plugin controller can skip the forum layout and active-user tracking without core changes (R7, R8). Record the result in `specs/001-support-desk/research.md` (R7). If not, record the minimal core option and stop for a decision before T104
- [X] T008 Spike: confirm that the topic search indexing hook accepts extra reference text (R13). Record the result in `specs/001-support-desk/research.md` (R13)
- [ ] T009 Spike: obtain the security review of the `FinalDestination` private-host option and the per-hop redirect rule (R6). Record the reviewer's decision in `specs/001-support-desk/research.md` (R6). Blocks the merge of T136 and T137, not their implementation
- [ ] T010 Spike: obtain dependency-owner approval for the `prawn` gem (R5). Record the decision in `specs/001-support-desk/research.md` (R5). Blocks the merge of any task that declares the gem (T064, T126)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, shared services and the permission and visibility seams. Every user story depends on this phase.

**CRITICAL**: No user story work can begin until this phase is complete.

### Migrations (follow `.skills/discourse-migration`)

- [X] T011 Create the migration `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_desks.rb` for `support_desk_desks`. Columns from `data-model.md` `SupportDeskDesk`: `group_id` (unique FK to `groups`), `agent_group_id` and `lead_group_id` (FK, not null), `ticket_prefix` (default `SD`), `portal_slug` (unique, not null), `next_ticket_number` (default 1), `trusted_file_hosts` (text array, default to the 11 hosts in FR-024), `sla_policy` (jsonb, defaults Low 72, Normal 24, High 8, Urgent 4 hours per research R10), `auto_close_hours` (default 336), `portal_title`, `portal_logo_upload_id` (FK to `uploads`, nullable), `created_by_id` (FK to `users`), timestamps. Also add `conversion_progress` (jsonb, nullable) for the bulk-conversion status in T151; add this field to the `SupportDeskDesk` table in `data-model.md`. Cites in data-model.md: `SupportDeskDesk.group_id`, `SupportDeskDesk.agent_group_id`, `SupportDeskDesk.lead_group_id`, `SupportDeskDesk.ticket_prefix`, `SupportDeskDesk.portal_slug`, `SupportDeskDesk.next_ticket_number`, `SupportDeskDesk.trusted_file_hosts`, `SupportDeskDesk.sla_policy`, `SupportDeskDesk.auto_close_hours`, `SupportDeskDesk.portal_logo_upload_id`
- [X] T012 Create the migration `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_tickets.rb` for `support_desk_tickets` (after T011). Include the unique indexes `(desk_id, number)` and `(topic_id)`, the index `(desk_id, status)`, the index on `requester_id`, and the partial index on `sla_due_at` where status is not solved or closed. Cites in data-model.md: `SupportDeskTicket.number`, `SupportDeskTicket.topic_id`, `SupportDeskTicket.status`, `SupportDeskTicket.priority`, `SupportDeskTicket.assignee_id`, `SupportDeskTicket.requester_id`, `SupportDeskTicket.sla_due_at`, `SupportDeskTicket.solved_at`, `SupportDeskTicket.satisfaction_rating`, `SupportDeskTicket.satisfaction_comment`, `SupportDeskTicket.previous_ticket_id`
- [X] T013 [P] Create the migration `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_participants.rb` for `support_desk_participants`, with the partial unique index on `(ticket_id, user_id) WHERE removed_at IS NULL`. Cites in data-model.md: `SupportDeskParticipant.added_via`, `SupportDeskParticipant.removed_at`, `SupportDeskParticipant.welcomed_at`
- [X] T014 [P] Create the migration `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_ticket_events.rb` for `support_desk_ticket_events`, with an index on `(ticket_id, created_at)`. Cites in data-model.md: `SupportDeskTicketEvent.actor_kind`, `SupportDeskTicketEvent.event_type`, `SupportDeskTicketEvent.details`
- [X] T015 [P] Create the migration `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_macros.rb` for `support_desk_macros`, with a unique index on `(desk_id, name)`. Cites in data-model.md: `SupportDeskMacro.name`, `SupportDeskMacro.reply_text`, `SupportDeskMacro.actions`, `SupportDeskMacro.created_by_id`, `SupportDeskMacro.last_edited_by_id`
- [X] T016 [P] Create the migration `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_linked_files.rb` for `support_desk_linked_files`. Cites in data-model.md: `SupportDeskLinkedFile.status`, `SupportDeskLinkedFile.attempts`, `SupportDeskLinkedFile.next_attempt_at`, `SupportDeskLinkedFile.source_url`, `SupportDeskLinkedFile.upload_id`, `SupportDeskLinkedFile.last_error`
- [X] T017 [P] Create the migration `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_portal_tokens.rb` for `support_desk_portal_tokens`, with a unique index on `token_hash` and an index on `user_id`. Cites in data-model.md: `SupportDeskPortalToken.token_hash`, `SupportDeskPortalToken.expires_at`, `SupportDeskPortalToken.consumed_at`
- [X] T018 [P] Create the migration `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_portal_sessions.rb` for `support_desk_portal_sessions`, with a unique index on `token_hash`. Cites in data-model.md: `SupportDeskPortalSession.token_hash`, `SupportDeskPortalSession.expires_at`

### Models

- [X] T019 Create `plugins/discourse-support-desk/app/models/support_desk/desk.rb` (`SupportDesk::Desk`). Validate that the group has `incoming_email` (FR-001), that the agent and lead groups differ, that `ticket_prefix` is locked once any ticket exists (FR-006), that `auto_close_hours` is between 24 and 8760, and that `trusted_file_hosts` entries are lowercase hostnames without scheme or path. Also validate `portal_slug` as 3 to 40 lowercase characters, as `specs/001-support-desk/contracts/portal-api.md` requires. Cites in data-model.md: `SupportDeskDesk.group_id`, `SupportDeskDesk.lead_group_id`, `SupportDeskDesk.ticket_prefix`, `SupportDeskDesk.portal_slug`, `SupportDeskDesk.auto_close_hours`, `SupportDeskDesk.trusted_file_hosts`
- [X] T020 [P] Create `plugins/discourse-support-desk/app/models/support_desk/ticket.rb` (`SupportDesk::Ticket`) with enums for status and priority, associations to desk, topic, requester, assignee and previous ticket, and a `satisfaction_comment` limit of 2,000 characters (the data-model says only "max length set in the model"; this task sets the value). Validate that the assignee is an agent or lead of the desk. Cites in data-model.md: `SupportDeskTicket.status`, `SupportDeskTicket.priority`, `SupportDeskTicket.assignee_id`, `SupportDeskTicket.satisfaction_rating`, `SupportDeskTicket.satisfaction_comment`, `SupportDeskTicket.previous_ticket_id`
- [X] T021 [P] Create `plugins/discourse-support-desk/app/models/support_desk/participant.rb` (`SupportDesk::Participant`) with the `added_via` enum and an `active` scope (`removed_at IS NULL`). Cites in data-model.md: `SupportDeskParticipant.user_id`, `SupportDeskParticipant.added_via`, `SupportDeskParticipant.removed_at`
- [X] T022 [P] Create `plugins/discourse-support-desk/app/models/support_desk/ticket_event.rb` (`SupportDesk::TicketEvent`), append-only: raise on update and destroy. Restrict `event_type` to the list in data-model.md and require `actor_user_id` to be null when `actor_kind` is `system`. Cites in data-model.md: `SupportDeskTicketEvent.event_type`, `SupportDeskTicketEvent.actor_kind`, `SupportDeskTicketEvent.details`
- [X] T023 [P] Create `plugins/discourse-support-desk/app/models/support_desk/macro.rb` (`SupportDesk::Macro`). Validate name uniqueness per desk, that at least one of `reply_text` or `actions` is present, and that each action type is one of the six in FR-018. Cites in data-model.md: `SupportDeskMacro.name`, `SupportDeskMacro.reply_text`, `SupportDeskMacro.actions`, `SupportDeskMacro.last_edited_by_id`
- [X] T024 [P] Create `plugins/discourse-support-desk/app/models/support_desk/linked_file.rb` (`SupportDesk::LinkedFile`) with the `status` enum. Cites in data-model.md: `SupportDeskLinkedFile.status`, `SupportDeskLinkedFile.attempts`
- [X] T025 [P] Create `plugins/discourse-support-desk/app/models/support_desk/portal_token.rb` (`SupportDesk::PortalToken`). Cites in data-model.md: `SupportDeskPortalToken.token_hash`, `SupportDeskPortalToken.expires_at`, `SupportDeskPortalToken.consumed_at`
- [X] T026 [P] Create `plugins/discourse-support-desk/app/models/support_desk/portal_session.rb` (`SupportDesk::PortalSession`). Cites in data-model.md: `SupportDeskPortalSession.token_hash`, `SupportDeskPortalSession.expires_at`

### Shared libraries and services

- [X] T027 [P] Create `plugins/discourse-support-desk/lib/support_desk/reference.rb` with formatting (`"#{prefix}-#{number}"`, FR-002) and parsing helpers used by the subject matcher (T042) and the search hook (T046)
- [X] T028 [P] Create `plugins/discourse-support-desk/lib/support_desk/sla.rb` that computes `sla_due_at` from the desk's `sla_policy` due hours per priority (research R10, FR-040). Used on ticket creation (T029) and on priority change (T059)
- [X] T029 Create `plugins/discourse-support-desk/app/services/support_desk/create_ticket.rb` (`SupportDesk::CreateTicket`, Service::Base, per `.skills/discourse-service-authoring`). In one transaction, take the next number with `UPDATE support_desk_desks SET next_ticket_number = next_ticket_number + 1 WHERE id = ? RETURNING next_ticket_number - 1` (research R3), then create the ticket with status `new` and priority `normal` (FR-005), set `sla_due_at`, and write a `ticket_created` event. Cites in data-model.md: `SupportDeskTicket.number`, `SupportDeskTicket.status`, `SupportDeskTicket.priority`
- [X] T030 Create `plugins/discourse-support-desk/app/services/support_desk/create_desk.rb` (`SupportDesk::CreateDesk`, Service::Base). Only site admins may run it (FR-001). Refuse a group without `incoming_email` with a clear message (US9 #2). Set the prefix to `SD` by default (FR-001). Log to the staff action log (FR-044, T031 type). Do not generate `portal_slug` here; T111 adds it
- [X] T031 Register in `plugins/discourse-support-desk/plugin.rb`: the staff action custom types for desk creation and agent or lead group changes (FR-044, research R13); the post custom field type `support_desk_internal_note` (research R4); and the API key scope mappings for read and write, through `register_api_key_scope_mapping` (FR-043, research R9)
- [X] T032 [P] Create `plugins/discourse-support-desk/app/services/support_desk/reopen_or_link_ticket.rb` (`SupportDesk::ReopenOrLinkTicket`). It implements FR-038 for customer replies and is shared by email and the portal. A reply within 14 days of `solved_at` reopens the ticket to `open` and writes a `reopened` event. A reply after 14 days, or to a closed ticket, returns a new ticket created through CreateTicket with `previous_ticket_id` set. The new ticket's first message carries the old reference. The service returns the target ticket and does not post the reply itself
- [X] T033 [P] Create `plugins/discourse-support-desk/lib/support_desk/extensions/guardian_extension.rb` and prepend it to `Guardian` in a `reloadable_patch` in `plugin.rb`. Define the desk permissions from the spec's Access & Roles table: Discourse ticket view for agent, lead and site admin only (requesters and participants are denied even though their `topic_allowed_users` row exists); settings for lead and site admin; desk creation for site admin; macros and transcript export for agent, lead and site admin
- [X] T034 [P] Create `plugins/discourse-support-desk/lib/support_desk/extensions/topic_visibility_extension.rb` and prepend it to the post visibility check. Internal notes (whisper posts with `support_desk_internal_note`) are visible only to agent, lead and site admin of that desk, on desk topics only. Non-desk whispers are unchanged (research R4, FR-016)
- [X] T035 [P] Create the fabricators `plugins/discourse-support-desk/spec/fabricators/support_desk_fabricator.rb` for group with incoming email, desk, ticket, participant, macro and ticket event, following `.skills/discourse-writing-rspec-tests`
- [X] T036 Create `plugins/discourse-support-desk/app/controllers/support_desk/desks_controller.rb` with `create` (`POST /support-desk/desks.json`, `201`) and `show` (`GET`, `200`, agent, lead and admin only), and `plugins/discourse-support-desk/app/serializers/support_desk/desk_serializer.rb`. Follow `contracts/agent-api.md` (Desks) and CLAUDE.md HTTP response rules
- [X] T037 [P] Create `plugins/discourse-support-desk/spec/services/support_desk/create_desk_spec.rb` and `plugins/discourse-support-desk/spec/services/support_desk/create_ticket_spec.rb`. Cover refusal for a group without `incoming_email`, non-admin refusal, staff log entry, sequential numbers from 1, and no number reuse after a rolled-back transaction
- [X] T038 [P] Create `plugins/discourse-support-desk/spec/visibility/internal_note_visibility_spec.rb` (table-driven). It checks internal-note visibility for requester, participant, agent, lead, site admin, and a non-desk whisperer on the topic view, the post serializer and `can_see_post?` (SC-005, research R4). Extended to every read path in T156

**Checkpoint**: Foundation ready. User story implementation can begin. Migrations are reviewed (T161 for the final pass), and the note-visibility spec passes.

---

## Phase 3: User Story 1 - Customer email becomes a referenced ticket (Priority: P1) 🎯 MVP

**Goal**: A new email to a desk address opens a ticket with a reference. A reply that carries the reference in its subject joins that ticket, even when reply headers are missing.

**Independent Test**: Send a new email to a desk address and confirm a ticket `SD-1` with status New, acknowledged with `[SD-1] <subject>`. Send a reply with no threading headers and `Re: [SD-1] …` as the subject, and confirm it joins `SD-1`.

### Tests for User Story 1

- [X] T039 [P] [US1] Create `plugins/discourse-support-desk/spec/lib/support_desk/subject_reference_matcher_spec.rb`. Cover `SD-1042`, `SD 1042` and `sd1042` (case-insensitive), `[OPS-12]` never matching an `SD` desk, the first reference winning when two appear, and no match on a left-hand letter or digit
- [X] T040 [P] [US1] Create the raw email fixtures in `plugins/discourse-support-desk/spec/fixtures/emails/` for US1: new unknown sender with subject `Firmware update fails at 87%`; reply `Re: [SD-1] …` with no `In-Reply-To` or `References`; subject `sd 1 still broken`; subject `SD-9999 question`; subject `[OPS-12] status`
- [X] T041 [P] [US1] Create `plugins/discourse-support-desk/spec/lib/support_desk/email_receiver_extension_spec.rb` covering US1 #1 to #5. Also cover: subject matching works with "allow unknown sender replies" off (US1 #4); a desk-less group passes through to `super`; and the feature setting off passes through to the group-inbox path

### Implementation for User Story 1

- [X] T042 [US1] Create `plugins/discourse-support-desk/lib/support_desk/subject_reference_matcher.rb` implementing the regex and rules in `specs/001-support-desk/contracts/email-interface.md` section 1, step 1 (first match, this desk's prefix only)
- [X] T043 [US1] Create `plugins/discourse-support-desk/app/services/support_desk/route_inbound_email.rb` (`SupportDesk::RouteInboundEmail`, Service::Base). Apply the precedence in research R2 and `contracts/email-interface.md` section 1: subject match, then reply-header match against `IncomingEmail` and `EmailLog` restricted to this desk's topics, then a new ticket through CreateTicket. When adding to an existing ticket, lock the ticket row (contract section 8). Return the output shape in section 1. Record `ticket_created` or `ticket_linked` events (FR-041)
- [X] T044 [US1] Create `plugins/discourse-support-desk/lib/support_desk/extensions/email_receiver_extension.rb`, prepended to `Email::Receiver` in `plugin.rb`. Override `create_group_post`: if the destination group has a desk, delegate to RouteInboundEmail; otherwise call `super`. New tickets take the requester returned by the existing `find_or_create_user` lookup, which creates a staged account for unknown senders (FR-007)
- [X] T045 [US1] Set the outgoing subject for every email sent for a desk ticket to `[SD-1042] <subject>` using `lib/support_desk/reference.rb`, through the outgoing-subject hook confirmed in T006 (FR-002, SC-003). Do not change core subject logic
- [X] T046 [US1] Add the ticket reference to the topic's search text by appending it to the indexed body of its posts through the `post_search_index_text` modifier confirmed in T008 (FR-002, research R13), registered in `plugin.rb`. Call `SearchIndexer.queue_post_reindex(topic_id)` when the reference is assigned
- [X] T047 [P] [US1] Create `plugins/discourse-support-desk/app/services/support_desk/post_customer_reply.rb` (`SupportDesk::PostCustomerReply`). It posts an email reply under the sender, records automated mail (auto-reply, out-of-office, bounce) without changing status (FR-010), and routes through ReopenOrLinkTicket (T032) for a solved or closed ticket

**Checkpoint**: US1 works. Reference-based matching, the acknowledgement subject and search all pass T039 to T041.

---

## Phase 4: User Story 2 - Agent works a ticket in Discourse (Priority: P1)

**Goal**: An agent opens a ticket, sees its sidebar, replies to the customer, adds an internal note, changes status, priority and assignee, and exports the transcript.

**Independent Test**: As an agent, open a desk ticket, post a public reply and an internal note, set status to Pending and assignee to self, then export the transcript and confirm it contains both the reply and the note, with authors and timestamps.

### Tests for User Story 2

- [X] T048 [P] [US2] Create `plugins/discourse-support-desk/spec/requests/tickets_controller_spec.rb`. Agent and lead get `200`. A requester or participant gets `404` for the desk ticket, and a non-agent gets the same `404` as a missing ticket. Cover the list filters (`status`, `priority`, `assignee_id`, `requester_id`, `q`)
- [X] T049 [P] [US2] Create `plugins/discourse-support-desk/spec/services/support_desk/post_agent_reply_spec.rb`. Cover delivery to requester and participants, `last_agent_work_at` updated (FR-012), the agent not added as a participant (FR-009), and `new` to `open` on the first agent reply
- [X] T050 [P] [US2] Create `plugins/discourse-support-desk/spec/services/support_desk/post_internal_note_spec.rb`. Cover a whisper post, no mail enqueued, not counted for SLA (FR-017), and not visible to the requester
- [X] T051 [P] [US2] Create `plugins/discourse-support-desk/spec/services/support_desk/change_ticket_status_spec.rb`. Cover the event with actor, no event for an unchanged status (spec Edge Case), and the solved route through SolveTicket
- [X] T052 [P] [US2] Create `plugins/discourse-support-desk/spec/services/support_desk/change_ticket_priority_spec.rb` and `plugins/discourse-support-desk/spec/services/support_desk/assign_ticket_spec.rb`. Cover `sla_due_at` recalculated on priority change, the assignee restricted to agent or lead, and the events
- [X] T053 [P] [US2] Create `plugins/discourse-support-desk/spec/lib/support_desk/transcript_pdf_spec.rb` for the agent variant: every public reply and every internal note, with author and timestamp (FR-036)

### Implementation for User Story 2

- [X] T054 [US2] Create `plugins/discourse-support-desk/app/serializers/support_desk/ticket_serializer.rb` (reference, status, priority, assignee, requester, participants, `sla_due_at`, `solved_at`, rating, tags, timeline) and `plugins/discourse-support-desk/app/serializers/support_desk/ticket_event_serializer.rb`. The timeline is for agent views only (FR-041, FR-034)
- [X] T055 [US2] Create `plugins/discourse-support-desk/app/services/support_desk/post_agent_reply.rb` (`SupportDesk::PostAgentReply`). It posts a public reply as the caller, delivers it as a normal group reply, updates `last_agent_work_at`, and moves `new` to `open` (data-model decision). Cites in data-model.md: `SupportDeskTicket.last_agent_work_at`
- [X] T056 [P] [US2] Create `plugins/discourse-support-desk/app/services/support_desk/post_internal_note.rb` (`SupportDesk::PostInternalNote`). It creates a whisper post with `support_desk_internal_note`, sends no mail, and does not count as a public reply (FR-016, FR-017)
- [X] T057 [US2] Create `plugins/discourse-support-desk/app/services/support_desk/change_ticket_status.rb` (`SupportDesk::ChangeTicketStatus`). Accept only the status values in `SupportDeskTicket.status`. Write one `status_changed` event with the agent as actor, and write none if the status is unchanged. Route `solved` through SolveTicket
- [X] T058 [US2] Create `plugins/discourse-support-desk/app/services/support_desk/solve_ticket.rb` (`SupportDesk::SolveTicket`), the single path to Solved for every route. Set `solved_at` and enqueue the solved notice; T127 supplies the job. Cites in data-model.md: `SupportDeskTicket.solved_at`
- [X] T059 [P] [US2] Create `plugins/discourse-support-desk/app/services/support_desk/change_ticket_priority.rb` (`SupportDesk::ChangeTicketPriority`). Use the `SupportDeskTicket.priority` enum, recalculate `sla_due_at` through `lib/support_desk/sla.rb`, and write a `priority_changed` event
- [X] T060 [P] [US2] Create `plugins/discourse-support-desk/app/services/support_desk/assign_ticket.rb` (`SupportDesk::AssignTicket`). The assignee must be an agent or lead. Write an `assigned` event with the agent as actor
- [X] T061 [US2] Create `plugins/discourse-support-desk/app/controllers/support_desk/tickets_controller.rb` with `index` (`GET .../tickets.json`, filters from `contracts/agent-api.md`, newest first, preloaded to avoid N+1), `show` (`GET`), and `update` (`PUT`, `200`, status, priority, assignee and tags). Return `404` for tickets the caller cannot see
- [X] T062 [P] [US2] Create `plugins/discourse-support-desk/app/controllers/support_desk/replies_controller.rb` (`POST /support-desk/tickets/:id/replies.json`, `201`), calling PostAgentReply
- [X] T063 [P] [US2] Create `plugins/discourse-support-desk/app/controllers/support_desk/notes_controller.rb` (`POST /support-desk/tickets/:id/notes.json`, `201`), calling PostInternalNote
- [X] T064 [US2] Create `plugins/discourse-support-desk/lib/support_desk/transcript_pdf.rb` with the one shared layout (headings, author and timestamp lines, escaped text, links) and the agent content rule. Use the `prawn` gem, but only after T010 approves it. The customer content rule is added in T126
- [X] T065 [US2] Create `plugins/discourse-support-desk/app/controllers/support_desk/transcripts_controller.rb` (`GET .../transcript.pdf`, `application/pdf`, filename `SD-1042-transcript.pdf`, agent, lead and admin only)
- [X] T066 [P] [US2] Create `plugins/discourse-support-desk/assets/javascripts/discourse/lib/support-desk-api.js` with the plugin-level API helpers for ticket read and update, reply, note and transcript
- [X] T067 [P] [US2] Create `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/ticket-sidebar.gjs`. It shows status, priority, assignee, requester, participants, SLA due time and linked files, built from ui-kit `d-*` components and FormKit for the status, priority and assignee controls (CLAUDE.md, ui-kit)
- [X] T068 [P] [US2] Create `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/note-toggle.gjs`, the composer control that switches between a public reply and an internal note
- [X] T069 [P] [US2] Create `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/ticket-timeline.gjs`, showing timeline events to agent views only
- [X] T070 [US2] Create `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk-topic.js` to attach the sidebar, timeline and note toggle to desk topics for agents, lead and admin only
- [X] T071 [P] [US2] Create `plugins/discourse-support-desk/test/javascript/components/support-desk/ticket-sidebar-test.js` following `.skills/discourse-writing-js-tests`

**Checkpoint**: US2 works in Discourse. An agent can work a ticket end to end, and a requester cannot open the desk ticket in Discourse.

---

## Phase 5: User Story 3 - Agent works a ticket from their mailbox, including from a phone (Priority: P1)

**Goal**: Replies from an agent's own address are posted as that agent. Command lines at the top of the reply change the ticket.

**Independent Test**: From an agent address, reply to a desk notification with `#status solved` as the first line and a short message. Confirm the reply is posted under the agent's name, the command line is gone from the post, the ticket is Solved, and the requester gets the solved email.

### Tests for User Story 3

- [X] T072 [P] [US3] Create `plugins/discourse-support-desk/spec/lib/support_desk/command_parser_spec.rb` covering the grammar in `contracts/email-interface.md` section 3: one command per line, the first non-command line ends the block, `#note` first makes a note, unknown commands are ignored and listed, `#status`, `#priority`, `#assign me` and `#assign @user` parse, and `#` lines after the block are text
- [X] T073 [P] [US3] Create the email fixtures in `plugins/discourse-support-desk/spec/fixtures/emails/` for US3: agent `#status solved` with text; agent `#note`; agent `#priority urgent` then `#assign me`; agent `#frobnicate`; customer `#status solved`; agent forwarding a customer message to the desk address; agent reply with a quoted block containing a command
- [X] T074 [P] [US3] Create `plugins/discourse-support-desk/spec/lib/support_desk/agent_email_spec.rb` covering US3 #1 to #6, FR-009 (no participant added), an empty body after commands (no empty post, contract section 7), and commands ignored inside quoted content (spec Edge Case)

### Implementation for User Story 3

- [X] T075 [US3] Create `plugins/discourse-support-desk/lib/support_desk/command_parser.rb` implementing the grammar in `contracts/email-interface.md` section 3. It returns the commands in order, the unknown commands, and the remaining reply text
- [X] T076 [US3] Edit `plugins/discourse-support-desk/app/services/support_desk/route_inbound_email.rb`: branch on sender classification from `contracts/email-interface.md` section 2. For an agent or lead (`User#in_any_groups?`), apply commands and post as that agent. For a customer, post the command lines as ordinary text. A forwarded agent email is treated as an agent reply to the ticket named in the subject (US3 #2)
- [X] T077 [US3] Create `plugins/discourse-support-desk/app/services/support_desk/apply_agent_commands.rb`. It applies the commands in the order written, then posts the reply text through PostAgentReply. A `#note` first line makes the whole email an internal note through PostInternalNote. Remove command lines from the posted text. Write nothing if the body is empty after commands
- [X] T078 [US3] In `apply_agent_commands.rb`, handle unknown commands: write an `unknown_command` event and an agent-only note with the text `Unknown command ignored: #frobnicate` (contract section 4, FR-011)

**Checkpoint**: US3 works from email. Command handling passes T072 to T074, and customer command-looking lines stay as text.

---

## Phase 6: User Story 4 - Macros do the repetitive work in one step (Priority: P2)

**Goal**: One macro applies reply text and actions, and gives the same result from the composer, an email `#macro` command, the API, and an SLA rule.

**Independent Test**: Create a macro with reply text, status Pending, tag `beta` and "add requester to group `beta-testers`". Apply it from the composer, then by `#macro` email, then by API, then by an SLA rule. Each run must produce the same reply, status, tag and group membership.

### Tests for User Story 4

- [X] T079 [P] [US4] Create `plugins/discourse-support-desk/spec/services/support_desk/apply_macro_spec.rb`. Cover actions running in order, reply posted as the applying agent or as `system` for SLA, an unknown placeholder left as typed with an agent note, a no-op group add without error, an unchanged status with no event while the reply and other actions still run, a stale group refused at apply time, and a macro still running after its creator leaves (FR-022)
- [X] T080 [P] [US4] Create `plugins/discourse-support-desk/spec/macros/macro_parity_spec.rb` (SC-008). Run one macro through the composer endpoint, the `#macro` email path, the macro applications API and the SLA sweep, and assert identical ticket state, tags, group membership, notes and events. Extended to every action type in T087
- [X] T081 [P] [US4] Create `plugins/discourse-support-desk/spec/requests/macros_controller_spec.rb`: create `201`, update `200` with last-editor shown, delete `204`, `422` for a refused group or an unknown action type, and visibility to every agent of the desk (FR-019)
- [X] T082 [P] [US4] Create `plugins/discourse-support-desk/spec/lib/support_desk/group_picker_filter_spec.rb`. Cover exclusion of automatic groups (`Group::AUTO_GROUP_IDS`) and of groups where `Group#staff?` is true (FR-020, research R11)

### Implementation for User Story 4

- [X] T083 [US4] Create `plugins/discourse-support-desk/lib/support_desk/placeholders.rb`, rendering `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}` (FR-018). It leaves unknown placeholders as typed and returns them so the caller can add an agent note
- [X] T084 [US4] Create `plugins/discourse-support-desk/lib/support_desk/group_picker_filter.rb`, returning the groups allowed for `add_requester_to_group` (FR-020)
- [X] T085 [US4] Create `plugins/discourse-support-desk/app/services/support_desk/save_macro.rb` (`SupportDesk::SaveMacro`). Validate on write: at least one of reply text or actions, known action types, and the group picker filter for `group_id`. Set `last_edited_by_id` to the saving agent. Cites in data-model.md: `SupportDeskMacro.actions`, `SupportDeskMacro.last_edited_by_id`
- [X] T086 [US4] Create `plugins/discourse-support-desk/app/services/support_desk/apply_macro.rb` (`SupportDesk::ApplyMacro`, the one applier used by all four callers). Post the reply text as the applying agent, or as `system` for SLA. Run the actions in listed order, re-checking the group picker filter at apply time. Write one `macro_applied` event with the macro id, actor and actions run. Return `{ ticket, actions_run, reply_post_id }`
- [X] T087 [P] [US4] Create the action handlers under `plugins/discourse-support-desk/app/services/support_desk/macro_actions/`: `set_status.rb`, `set_priority.rb`, `add_tags.rb`, `assign.rb` (applying agent or named agent), `add_requester_to_group.rb` (no-op when already a member, records the membership change in the group's history, FR-020, US4 #6), and `add_internal_note.rb`. Each delegates to the existing service in its story (ChangeTicketStatus, ChangeTicketPriority, AssignTicket, PostInternalNote)
- [X] T088 [US4] Create `plugins/discourse-support-desk/app/controllers/support_desk/macros_controller.rb` with index, create, update and destroy (`contracts/agent-api.md`, Macros)
- [X] T089 [US4] Create `plugins/discourse-support-desk/app/controllers/support_desk/macro_applications_controller.rb` (`POST .../tickets/:id/macro_applications.json`, `200`), calling ApplyMacro
- [X] T090 [US4] Edit `plugins/discourse-support-desk/app/services/support_desk/apply_agent_commands.rb`: the `#macro <name>` branch matches the macro by exact name and calls ApplyMacro with the agent as actor. An unknown name writes an agent-only note
- [X] T091 [US4] Create `plugins/discourse-support-desk/app/jobs/scheduled/support_desk/sweep.rb` with `every 10.minutes` (FR-040, research R10). Evaluate the SLA rules stored in `SupportDeskDesk.sla_policy` under a `rules` key (a data-model gap, recorded in the Decisions section). A rule applies its macro with the `system` actor. Lock each ticket with `FOR UPDATE SKIP LOCKED` and recheck state before changing it. Iterate with `find_each`
- [X] T092 [P] [US4] Create `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/macro-picker.gjs`, the composer control that inserts reply text and calls the macro applications endpoint, built from ui-kit `d-*` components
- [X] T093 [P] [US4] Create `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/macro-form.gjs`: name, reply text, an ordered action list, a group picker using the site group chooser, and the last editor shown. Use FormKit
- [X] T094 [P] [US4] Create `plugins/discourse-support-desk/test/javascript/components/support-desk/macro-picker-test.js` and `macro-form-test.js`

**Checkpoint**: US4 works. ApplyMacro is the only path that changes ticket state for macros, and T080 passes.

---

## Phase 7: User Story 5 - Requester checks their tickets in the portal without a forum account (Priority: P2)

**Goal**: A customer with no forum account requests a sign-in link, opens it, and sees and replies to their tickets. The forum never sees them as signed in.

**Independent Test**: As a requester with one ticket and no forum account, request a sign-in link, follow it within 30 minutes, see the ticket list, open the ticket, post a reply and mark it solved. Confirm no forum session or account is created and the forum shows the visitor as anonymous.

### Tests for User Story 5

- [X] T095 [P] [US5] Create `plugins/discourse-support-desk/spec/requests/portal/sign_ins_controller_spec.rb`: the same confirmation for a known and an unknown address (FR-028), no email for an unknown address, a `GET` on the token page does not consume it, `POST` consumes it once, `410` for used or expired links, and `429` over the rate limit
- [X] T096 [P] [US5] Create `plugins/discourse-support-desk/spec/requests/portal/tickets_controller_spec.rb`: the list shows only tickets where the visitor is requester or active participant, newest first, 30 per page (FR-029); a ticket the visitor is not on returns the same `404` as a missing one (FR-033); no internal notes shown (FR-034); a reply is posted as the visitor; "mark as solved" works; the JSON form matches the HTML data (FR-031)
- [X] T097 [P] [US5] Create `plugins/discourse-support-desk/spec/requests/portal/session_separation_spec.rb`: no forum session set (`current_user` is nil), no user created, no visit or active-user record, and no forum layout rendered (US5 #8, FR-032)
- [X] T098 [P] [US5] Create `plugins/discourse-support-desk/spec/services/support_desk/portal_sign_in_spec.rb`: a link is valid once from any device within 30 minutes, a new link does not invalidate earlier unused links, and the token is stored only as a SHA-256 hash

### Implementation for User Story 5

- [X] T099 [US5] Create `plugins/discourse-support-desk/lib/support_desk/portal_session.rb`: token issue and verify with 32 random bytes stored as SHA-256 (research R7), session lifetime 30 days (FR-032)
- [X] T100 [P] [US5] Create `plugins/discourse-support-desk/app/services/support_desk/issue_portal_sign_in_link.rb` (`SupportDesk::IssuePortalSignInLink`). Send a link only when the address is requester or active participant on at least one desk ticket. Always return the same response. Rate-limit per email and per IP through `RateLimiter` (contract, Sign-in). Cites in data-model.md: `SupportDeskPortalToken.user_id`, `SupportDeskPortalToken.expires_at`
- [X] T101 [P] [US5] Create `plugins/discourse-support-desk/app/services/support_desk/consume_portal_sign_in_link.rb` (`SupportDesk::ConsumePortalSignInLink`). Consume with `UPDATE ... WHERE consumed_at IS NULL AND expires_at > now() RETURNING`, then create the portal session. Cites in data-model.md: `SupportDeskPortalToken.consumed_at`
- [X] T102 [P] [US5] Create `plugins/discourse-support-desk/app/services/support_desk/end_portal_session.rb` (`SupportDesk::EndPortalSession`)
- [X] T103 [US5] Create `plugins/discourse-support-desk/app/mailers/support_desk/ticket_mailer.rb` with the `portal_sign_in` method. The link is valid for 30 minutes (FR-028)
- [X] T104 [US5] Create `plugins/discourse-support-desk/app/controllers/support_desk/portal/base_controller.rb`. It resolves the desk by `portal_slug`, skips forum session handling, does not call `current_user`, creates no `UserVisit`, and sets the cookie `_support_desk_portal` as HttpOnly, Secure and SameSite=Lax (contract, Sign-in; research R7). Depends on the T007 spike result
- [X] T105 [US5] Create `plugins/discourse-support-desk/app/controllers/support_desk/portal/sign_ins_controller.rb`: `GET` form; `POST` always `200` with the same confirmation; `GET` on a token shows a confirmation page without consuming; `POST` on a token consumes, sets the cookie and redirects to the list, or returns the `410` page; sign-out `POST`
- [X] T106 [US5] Create `plugins/discourse-support-desk/app/controllers/support_desk/portal/tickets_controller.rb`: `list` (requester or active participant, newest first, 30 per page, Closed labelled), `show` (`404` identical for not-on-ticket and missing), `reply` (through PostCustomerReply, so reopen rules apply), `solve` (through SolveTicket), and `files/:upload_id`, checked against ticket visibility
- [X] T107 [US5] Create `plugins/discourse-support-desk/app/serializers/support_desk/portal_ticket_serializer.rb` and `portal_ticket_list_serializer.rb`. They include public replies and attachments only (FR-034) and drive both the HTML and the JSON (FR-031, research R8)
- [X] T108 [US5] Create the ERB pages in `plugins/discourse-support-desk/app/views/support_desk/portal/`: sign-in form, sign-in confirmation, link confirmation, ticket list, ticket, `404` and link-expired pages. They render without the forum layout and without JavaScript (plan, Target Platform)
- [X] T109 [P] [US5] Create `plugins/discourse-support-desk/assets/stylesheets/portal.scss` using BEM with standalone modifiers (CLAUDE.md, CSS guidelines), scoped to portal pages
- [X] T110 [P] [US5] Add the portal strings (sign-in confirmation, link expired, labels, Closed, buttons) to `plugins/discourse-support-desk/config/locales/server.en.yml`, in sentence case
- [X] T111 [US5] Edit `plugins/discourse-support-desk/app/services/support_desk/create_desk.rb`: generate `portal_slug` from the group name, lowercase, 3 to 40 characters, unique (`SupportDeskDesk.portal_slug`), and make it editable by leads only while no ticket exists

**Checkpoint**: US5 works without a forum account. The session separation spec (T097) passes.

---

## Phase 8: User Story 6 - Colleagues are looped in by CC (Priority: P2)

**Goal**: Addresses on an email to a ticket become participants, receive one "You've been added" email, and lose access when removed.

**Independent Test**: On an existing ticket, send an email from the requester with a new address in Cc. Confirm the new address becomes a participant, receives exactly one "You've been added to SD-42" email with the earlier public replies and a portal link, and appears on the ticket. Remove them, then confirm they receive no more ticket emails and cannot see the ticket in the portal.

### Tests for User Story 6

- [X] T112 [P] [US6] Create `plugins/discourse-support-desk/spec/services/support_desk/add_participant_spec.rb`: `added_via` set for cc, sender, agent and portal; `topic_allowed_users` kept in sync; exactly one welcome email (`welcomed_at` set); desk addresses and site reply addresses skipped; the `maximum_staged_users_per_email` limit applied (US6 #4, FR-013)
- [X] T113 [P] [US6] Create `plugins/discourse-support-desk/spec/services/support_desk/remove_participant_spec.rb`: `removed_at` set, topic access removed, no further ticket emails, portal access lost, and past posts kept (FR-015, US6 #5)
- [X] T114 [P] [US6] Create `plugins/discourse-support-desk/spec/requests/participants_controller_spec.rb`: agent and lead can add (`201`) and remove (`204`); requester can remove; a participant cannot remove others (contract, Tickets)

### Implementation for User Story 6

- [X] T115 [US6] Create `plugins/discourse-support-desk/app/services/support_desk/add_participant.rb` (`SupportDesk::AddParticipant`). It creates a staged account where needed, skips the requester, agents, desk addresses and site reply addresses, sets `added_via`, adds the topic access, writes `participant_added`, and enqueues the welcome. Cites in data-model.md: `SupportDeskParticipant.added_via`, `SupportDeskParticipant.welcomed_at`
- [X] T116 [P] [US6] Create `plugins/discourse-support-desk/app/services/support_desk/remove_participant.rb` (`SupportDesk::RemoveParticipant`). It sets `removed_at`, removes topic access, and writes `participant_removed`. Past posts stay. Cites in data-model.md: `SupportDeskParticipant.removed_at`
- [X] T117 [US6] Edit `plugins/discourse-support-desk/app/services/support_desk/route_inbound_email.rb`: add every To, Cc and From address that is not requester, participant or agent to the ticket through AddParticipant, subject to the per-email staged-user limit (FR-013)
- [X] T118 [US6] Create `plugins/discourse-support-desk/app/jobs/regular/support_desk/send_participant_added.rb`. It sends one "You've been added" email with public replies oldest first, attachments as links, and a portal sign-in link. It sets `welcomed_at` to prevent duplicates (FR-014)
- [X] T119 [US6] Edit `plugins/discourse-support-desk/app/mailers/support_desk/ticket_mailer.rb`: add the `added` method used by T118
- [X] T120 [US6] Create `plugins/discourse-support-desk/app/controllers/support_desk/participants_controller.rb` with `POST .../participants.json` (`201`) and `DELETE .../participants/:user_id.json` (`204`), per `contracts/agent-api.md`

**Checkpoint**: US6 works. A removed participant receives no further emails and loses portal access.

---

## Phase 9: User Story 7 - Customer receives a solved notice with transcript and rates the outcome (Priority: P2)

**Goal**: A solved ticket notifies the requester and participants with a customer transcript and a Good or Bad rating. Replies reopen a ticket within 14 days, and the sweep closes solved tickets after the auto-close period.

**Independent Test**: Solve a ticket with two public replies and one internal note. Confirm the solved email reaches the requester, carries `SD-1042-transcript.pdf` with the two replies and not the note, and includes Good and Bad links. Click Bad with a comment and confirm the rating is recorded. Reply within 14 days and confirm the ticket reopens.

### Tests for User Story 7

- [X] T121 [P] [US7] Create `plugins/discourse-support-desk/spec/jobs/support_desk/send_solved_notice_spec.rb`: one email each to requester and active participants, the PDF named `SD-1042-transcript.pdf`, only public replies in it, Good and Bad links present (FR-035, FR-037)
- [X] T122 [P] [US7] Create `plugins/discourse-support-desk/spec/lib/support_desk/transcript_pdf_customer_spec.rb`: the customer variant includes public replies and attachments with author and timestamp, and no internal notes (FR-036, SC-005)
- [X] T123 [P] [US7] Create `plugins/discourse-support-desk/spec/services/support_desk/reopen_or_link_ticket_spec.rb`: reopen at 13 days; a new linked ticket at 15 days with `previous_ticket_id` set; a new linked ticket for a closed ticket; the old reference in the first message (FR-038, US7 #4 and #5)
- [X] T124 [P] [US7] Create `plugins/discourse-support-desk/spec/requests/ratings_controller_spec.rb`: `GET` records nothing (scanner-safe); `POST` records the rating and comment; the latest rating replaces the earlier one; an expired (60-day) or wrong-purpose token is refused; a `rating_recorded` event is written
- [X] T125 [P] [US7] Create `plugins/discourse-support-desk/spec/jobs/support_desk/sweep_auto_close_spec.rb`: a ticket solved for `auto_close_hours` moves to closed (FR-039); a ticket reopened during the sweep is not closed; the row is rechecked under lock

### Implementation for User Story 7

- [X] T126 [US7] Edit `plugins/discourse-support-desk/lib/support_desk/transcript_pdf.rb`: add the customer content rule (public replies and attachments only), with the same layout as the agent variant (FR-036)
- [X] T127 [US7] Create `plugins/discourse-support-desk/app/jobs/regular/support_desk/send_solved_notice.rb`. It emails the requester and active participants with the customer transcript attached and Good and Bad links. Wire SolveTicket (T058) to enqueue it on every route to Solved (FR-035)
- [X] T128 [P] [US7] Create `plugins/discourse-support-desk/lib/support_desk/rating_token.rb`: a signed token for ticket, recipient and purpose `support_desk_rating`, valid 60 days (`contracts/portal-api.md`, Satisfaction rating)
- [X] T129 [P] [US7] Create `plugins/discourse-support-desk/app/services/support_desk/record_rating.rb` (`SupportDesk::RecordRating`). The latest rating from any recipient replaces the earlier one. It sets `satisfaction_rating`, `satisfaction_comment`, `rated_at` and `rated_by_user_id`, and writes `rating_recorded`. Cites in data-model.md: `SupportDeskTicket.satisfaction_rating`, `SupportDeskTicket.satisfaction_comment`, `SupportDeskTicket.rated_by_user_id`
- [X] T130 [US7] Create `plugins/discourse-support-desk/app/controllers/support_desk/ratings_controller.rb`: `GET /support-desk/rate/:token` shows the page and records nothing; `POST` calls RecordRating and returns `200`
- [X] T131 [US7] Edit `plugins/discourse-support-desk/app/mailers/support_desk/ticket_mailer.rb`: add the `solved` method with the `SD-1042` subject reference (T045)
- [X] T132 [US7] Edit `plugins/discourse-support-desk/app/services/support_desk/post_customer_reply.rb` and `route_inbound_email.rb`: a customer reply to a solved or closed ticket goes through ReopenOrLinkTicket (FR-038, research R2)
- [X] T133 [US7] Edit `plugins/discourse-support-desk/app/jobs/scheduled/support_desk/sweep.rb`: move solved tickets to closed after `auto_close_hours` (FR-039). Write `auto_closed` with the system actor. Lock with `FOR UPDATE SKIP LOCKED`, recheck status, and skip tickets reopened in the same run

**Checkpoint**: US7 works. Solved notices carry only the customer transcript, and the rating and reopen rules behave as in FR-038.

---

## Phase 10: User Story 8 - Customer's big files are fetched and attached (Priority: P3)

**Goal**: Links from a desk's trusted hosts are fetched (up to 250 MB) and attached to the reply, and failures are retried and noted.

**Independent Test**: Configure a trusted host, send a requester email with a link to a 20 MB file on that host, and confirm the file is attached to that reply in the ticket and the portal, with the original link still visible.

### Tests for User Story 8

- [X] T134 [P] [US8] Create `plugins/discourse-support-desk/spec/lib/support_desk/linked_file_fetcher_spec.rb` with stubbed HTTP. Cover a trusted fetch of 20 MB; an untrusted host fetches nothing (FR-027); a redirect to a public CDN is followed and each hop validated; a redirect to a private address is refused unless its host is on the desk's trusted list; the 250 MB cap enforced while streaming (`abandoned` with an agent note); TLS verification never disabled
- [X] T135 [P] [US8] Create `plugins/discourse-support-desk/spec/jobs/support_desk/fetch_linked_file_spec.rb`: retries at +5 and +30 minutes (FR-026), an agent-only note with URL and reason on failure, the file attached to the reply with the original link kept (FR-023), and a `linked_file_failed` event

### Implementation for User Story 8

- [X] T136 [US8] Edit `lib/final_destination.rb` (core): add an opt-in keyword argument that allows private addresses for one call. The default behaviour does not change. Blocked from merge until T009 records the security review. Describe the option by mechanism in comments, not by feature name (CLAUDE.md, Comments)
- [X] T137 [US8] Create `plugins/discourse-support-desk/lib/support_desk/linked_file_fetcher.rb`: a manual redirect loop. Each hop calls `FinalDestination.new(url).validate_uri` and then connects through `FinalDestination::HTTP`. The private-address allowance is used only for a host on the desk's `SupportDeskDesk.trusted_file_hosts`. A private redirect target not on that list is refused. Set timeouts and TLS options before connecting. Enforce the 250 MB cap while streaming
- [X] T138 [P] [US8] Create `plugins/discourse-support-desk/app/services/support_desk/queue_linked_file_fetch.rb` (`SupportDesk::QueueLinkedFileFetch`). On a requester or participant email, find links whose host is on the desk's trusted list, record a `SupportDeskLinkedFile` with `source_url` and status `pending`, and enqueue the fetch. Untrusted links are not recorded for fetch (FR-027). Cites in data-model.md: `SupportDeskLinkedFile.source_url`, `SupportDeskLinkedFile.status`
- [X] T139 [US8] Create `plugins/discourse-support-desk/app/services/support_desk/fetch_linked_file.rb` (`SupportDesk::FetchLinkedFile`), which calls LinkedFileFetcher, stores the upload in `upload_id` on success, and records `last_error` and `attempts` on failure. After retries end, the row becomes `abandoned`. Cites in data-model.md: `SupportDeskLinkedFile.upload_id`, `SupportDeskLinkedFile.last_error`, `SupportDeskLinkedFile.attempts`, `SupportDeskLinkedFile.next_attempt_at`
- [X] T140 [US8] Create `plugins/discourse-support-desk/app/jobs/regular/support_desk/fetch_linked_file.rb`. On failure it sets `next_attempt_at` at +5 and then +30 minutes, writes the agent-only note through PostInternalNote, and writes a `linked_file_failed` event (FR-026)
- [X] T141 [US8] Edit `plugins/discourse-support-desk/app/services/support_desk/route_inbound_email.rb`: after the reply is posted, call QueueLinkedFileFetch (`contracts/email-interface.md`, section 3)
- [X] T142 [US8] Edit `plugins/discourse-support-desk/app/serializers/support_desk/ticket_serializer.rb` and `portal_ticket_serializer.rb`: list the attached files on the reply they came from (US8 #6)

**Checkpoint**: US8 works. Fetches stay inside the trusted-host rules, and failures are visible to agents.

---

## Phase 11: User Story 9 - Admins set up desks and leads run them (Priority: P3)

**Goal**: Admins create desks; leads change desk settings and convert existing conversations in bulk.

**Independent Test**: As a site admin, create a desk from a group with an incoming address, choosing agent and lead groups. As a lead, change the ticket prefix before any ticket exists, add a trusted host, and convert three existing conversations, confirming they receive `SD-1`, `SD-2`, `SD-3` in order.

### Tests for User Story 9

- [X] T143 [P] [US9] Create `plugins/discourse-support-desk/spec/services/support_desk/update_desk_spec.rb`: the prefix refused once a ticket exists, with the message from the contract (`422`); allowed before; leads and admins may change settings; only admins change agent and lead groups (FR-001); group changes logged to the staff action log (FR-044); `settings_changed` event with the lead as actor; an agent who is not a lead is refused (US9 #7)
- [X] T144 [P] [US9] Create `plugins/discourse-support-desk/spec/services/support_desk/convert_conversations_spec.rb`: references in creation order with no gaps or duplicates across 1,000 conversations (SC-011); a repeat run skips converted topics; zero customer emails sent (FR-004)
- [X] T145 [P] [US9] Create `plugins/discourse-support-desk/spec/requests/conversions_controller_spec.rb`: `POST` returns `202` with a job reference, `GET` returns progress, and only lead and admin may call either
- [X] T146 [P] [US9] Create `plugins/discourse-support-desk/spec/system/support_desk_admin_spec.rb`: an admin creates a desk from a group with an incoming address, and the refusal for a group without one is shown

### Implementation for User Story 9

- [X] T147 [US9] Create `plugins/discourse-support-desk/app/services/support_desk/update_desk.rb` (`SupportDesk::UpdateDesk`). Enforce the prefix lock and the permission split. Write `settings_changed` for each save. Cites in data-model.md: `SupportDeskDesk.ticket_prefix`, `SupportDeskDesk.sla_policy`, `SupportDeskDesk.trusted_file_hosts`, `SupportDeskDesk.auto_close_hours`, `SupportDeskDesk.portal_logo_upload_id`
- [X] T148 [US9] Edit `plugins/discourse-support-desk/app/controllers/support_desk/desks_controller.rb`: add `update` (`PUT`, `200`), returning `403` for a visible desk the caller may not change and `422` for a locked prefix
- [X] T149 [US9] Create `plugins/discourse-support-desk/app/services/support_desk/convert_conversations.rb` (`SupportDesk::ConvertConversations`). Walk the group's private-message topics in `created_at` order, in batches of 100, one transaction per batch, calling CreateTicket for each unconverted topic. Send no mail. Write progress to `SupportDeskDesk.conversion_progress`
- [X] T150 [US9] Create `plugins/discourse-support-desk/app/jobs/regular/support_desk/convert_conversations_batch.rb`, which runs one batch and updates progress
- [X] T151 [US9] Create `plugins/discourse-support-desk/app/controllers/support_desk/conversions_controller.rb` with `POST .../conversions.json` (`202`, job reference) and `GET .../conversions/:job_id.json` (`200`, `queued`, `running`, `done`, counts), per `contracts/agent-api.md`
- [X] T152 [P] [US9] Create the admin desk creation page under `plugins/discourse-support-desk/assets/javascripts/discourse/admin/`, following `.skills/discourse-admin-ui` and built with FormKit and ui-kit
- [X] T153 [P] [US9] Create `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/desk-settings.gjs`: the lead settings form for prefix, SLA policy, portal title and logo, trusted hosts and auto-close, with FormKit
- [X] T154 [P] [US9] Create `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/convert-conversations.gjs`, which starts a conversion and shows progress
- [X] T155 [P] [US9] Create `plugins/discourse-support-desk/test/javascript/components/support-desk/desk-settings-test.js`

**Checkpoint**: US9 works. Admins and leads can set up a desk, and bulk conversion gives sequential references without emailing customers.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Release gates and checks that span stories.

- [ ] T156 Extend `plugins/discourse-support-desk/spec/visibility/internal_note_visibility_spec.rb` (SC-005) to every read path: topic view, post JSON, search, agent transcript, portal pages and JSON, solved email, participant email, customer transcript, and notifications. Zero internal notes must appear in any non-agent path. This spec must pass before the feature is enabled on any site
- [X] T157 [P] Create system specs `plugins/discourse-support-desk/spec/system/agent_sidebar_spec.rb` and `plugins/discourse-support-desk/spec/system/portal_flow_spec.rb` for the agent sidebar and the end-to-end portal flow in quickstart.md section 7
- [X] T158 [P] Create `plugins/discourse-support-desk/spec/lib/support_desk/feature_disabled_spec.rb`: with the setting off, email follows the group-inbox path, existing tickets are kept, and the portal is unavailable (Edge Case, quickstart Rollback)
- [X] T159 [P] Create `plugins/discourse-support-desk/README.md` with the plugin's conventions (CLAUDE.md, Knowledge Sharing; plan.md Constitution Check)
- [X] T160 Audit every user-facing string in `config/locales/server.en.yml` and `client.en.yml` for translation keys, placeholders instead of split strings, and sentence case (CLAUDE.md)
- [X] T161 Review every migration from T011 to T018 against `.skills/discourse-migration`
- [ ] T162 Record in `specs/001-support-desk/research.md` the outcome of the security review of the FinalDestination change and the redirect rule (R6), and confirm the private-address allowance is limited to desk trusted hosts
- [ ] T163 Run the portal load check for SC-004 (1,400 solved notices within an hour; p95 under 300 ms) and record the result in `specs/001-support-desk/research.md`
- [ ] T164 Run `bin/lint --fix --recent` on all changed files (CLAUDE.md, Commands), and `bin/rspec plugins/discourse-support-desk/spec` and `bin/qunit plugins/discourse-support-desk/test`
- [ ] T165 Walk through `specs/001-support-desk/quickstart.md` sections 1 to 12 and record each result in `specs/001-support-desk/research.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T006 to T010 are spike tasks; a failure stops the affected story.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User stories (Phase 3 to 11)**: Depend on Foundational. Priority order is P1 (US1, US2, US3), then P2 (US4 to US7), then P3 (US8, US9). Later stories may reuse services from earlier ones; no story depends on a later one.
- **Polish (Phase 12)**: Depends on the stories it checks. T156 depends on US1 to US9.

### Cross-story service use

- ReopenOrLinkTicket, CreateTicket and SolveTicket are in the earliest phase that needs them (Foundational for the first two; US2 for SolveTicket). Portal reply and solve (US5) use them as already built.
- The sweep is created in US4 (T091) and extended in US7 (T133).
- The `#macro` command is wired in US4 (T090), after the command parser (US3).

### Within each user story

- Tests are written first and must fail before their implementation.
- Models before services, services before controllers, controllers before frontend.
- A story is complete when its checkpoint passes before the next priority starts.

### Parallel Opportunities

- Phase 1: T002 to T005 in parallel.
- Phase 2: migrations T013 to T018 in parallel after T011 and T012; models T020 to T026 in parallel; T027, T028, T033, T034, T035, T037, T038 in parallel.
- US1: T039 to T041 in parallel; T047 alongside T042.
- US2: tests T048 to T053 in parallel; services T056, T059, T060 in parallel; controllers T062 and T063 in parallel; frontend T066 to T069 and T071 in parallel.
- US4: tests T079 to T082 in parallel; frontend T092 to T094 in parallel.
- US5: tests T095 to T098 in parallel; services T100 to T102 in parallel; T109 and T110 in parallel.
- US7 and US8: test files in parallel within each phase.
- US9: tests T143 to T146 in parallel; frontend T152 to T155 in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "T039 subject_reference_matcher_spec.rb"
Task: "T040 raw email fixtures"
Task: "T041 email_receiver_extension_spec.rb"

# Implementation: after T042 is done, PostCustomerReply can run alongside
Task: "T047 post_customer_reply.rb"
```

## Parallel Example: User Story 2

```bash
Task: "T048 tickets_controller_spec.rb"
Task: "T049 post_agent_reply_spec.rb"
Task: "T050 post_internal_note_spec.rb"
Task: "T051 change_ticket_status_spec.rb"
Task: "T056 post_internal_note.rb"
Task: "T059 change_ticket_priority.rb"
Task: "T060 assign_ticket.rb"
```

---

## Implementation Strategy

### MVP scope

- **Minimum (US1)**: Phases 1 and 2 plus Phase 3. This proves the core promise: a customer email becomes a referenced ticket and a reply that quotes the reference joins it. On its own it gives agents no workflow.
- **Recommended first release**: US1, US2 and US3 (all P1). Agents can work tickets in Discourse and from their phones, which is what makes the ticket queue usable.

### Incremental Delivery

1. Setup and Foundational: the foundation is in place.
2. US1: referenced tickets from email (MVP).
3. US2 and US3: agent workflow in Discourse and by email.
4. US4: macros, which drive the clicks-per-ticket goal.
5. US5, US6, US7: portal, participants, solved notice, rating, reopen and close.
6. US8 and US9: linked files, admin setup and bulk conversion.
7. Polish: visibility, parity, lint and quickstart gates before enabling on any site.

---

## Notes

- `[P]` tasks touch different files and have no dependency on an incomplete task.
- Core changes are limited to the seams in plan.md: `lib/final_destination.rb` (T136) and the prepends and modifiers in `plugin.rb`. Each needs review before merge.
- Do not merge without the T009 security review, the T010 dependency approval, and the T156 visibility gate.
- Commit after each task or logical group.

---

## Decisions recorded (made without a clarification round)

1. **Tests included**: spec.md does not ask for them, but plan.md (Testing, R12), quickstart.md and the SC-005 and SC-008 gates require them.
2. **Shared services placed early**: CreateTicket and ReopenOrLinkTicket are in Foundational, and SolveTicket is in US2, so every story that needs them builds on earlier phases and no story depends on a later one.
3. **SLA rules have no table in data-model.md**: the spec's "SLA rule" entity is stored as a `rules` array inside `SupportDeskDesk.sla_policy`. This keeps the canonical due-hours meaning and adds a key. The data-model owner should confirm this (T091).
4. **Conversion progress has no table in data-model.md**: a nullable `conversion_progress` jsonb column is added to `support_desk_desks` (T011, T149), because plan.md allows Redis only for rate limiting. Record the addition in data-model.md.
5. **Satisfaction comment limit**: 2,000 characters (T020). data-model.md says only "max length set in the model".
6. **Portal slug minimum**: 3 characters, taken from `contracts/portal-api.md`, not data-model.md (T019, T111).
7. **Portal ordering**: the portal reply and solve (US5) reuse PostCustomerReply (US1), ReopenOrLinkTicket (Foundational) and SolveTicket (US2), so US5 follows US1 and US2 in priority order.

---

description: "Task list for Support Desk — run customer support from a group inbox"
---

# Tasks: Support Desk — run customer support from a group inbox

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec makes security acceptance tests part of its success criteria (SC-006, SC-007), and the plan and quickstart define a mandatory security suite (D-1…D-6), email fixtures, system specs and QUnit tests. Test tasks are written with the repo skills: `.skills/discourse-writing-rspec-tests`, `.skills/discourse-writing-js-tests` and `.skills/discourse-workflow-nodes`.

**Organization**: Tasks are grouped by user story so each story can be built and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1…US9)
- Paths are relative to the repository root. `PLUGIN/` means `plugins/support-desk/`.

## Decisions made while generating tasks (nobody was available to confirm)

1. **Tests are included.** SC-006/SC-007 are measured by "security acceptance tests", and plan.md and quickstart.md define the suite.
2. **Shared building blocks are foundational.** Several stories need the Desk, Ticket, Participant, Note, TicketEvent and OutboundMessage tables, the status state machine (`Ticket::Update`), `Ticket::RecordPublicPost`, `Participant::Add/Remove`, `Note::Create`, `Desk::Create`, the mailer transport and the subject decorator. They all go in Phase 2. Tables that only one story needs are created in that story's phase.
3. **Hand-offs between stories go through DiscourseEvents, not direct calls.** For example, the solved email (US7) subscribes to `:support_desk_ticket_solved`, and SLA rules (US9) subscribe to `:support_desk_macro_destroyed`. Each story can then ship without the later ones.
4. **US1 already holds unauthenticated agent mail (D-5).** Without this, US1 would ship a window in which forged agent mail is posted. US1's resolver holds desk-member mail that fails authentication and posts authenticated agent mail as a plain reply. US4 adds commands, `#note`, and the full D-5 suite.
5. **Agent UI controllers.** The plan's list includes a `notes_controller.rb`, but notes are created through the Kit endpoint (contracts/agent-api.md). The timeline and participant endpoints from contracts/agent-ui-endpoints.md therefore live in `PLUGIN/app/controllers/support_desk/tickets_controller.rb`, and no `notes_controller.rb` is created.
6. **Macro management UI** lives at `/desk/:slug/macros`. Macro CRUD needs only `can_work_desk?`, while `/desk/:slug/settings` is for leads.
7. **Participant add/remove** (sidebar and portal) belongs to US6. US2's ticket panel lists participants read-only.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, configuration and the core Gemfile change

- [X] T001 Create the plugin skeleton in `plugins/support-desk/plugin.rb` (metadata, `enabled_site_setting :support_desk_enabled`, `module ::SupportDesk` with `PLUGIN_NAME`, `after_initialize` block) and `plugins/support-desk/lib/support_desk/engine.rb`, following the layout of `plugins/boards` (plan.md Structure Decision)
- [X] T002 [P] Add the site settings listed in data-model.md §Settings to `plugins/support-desk/config/settings.yml` (use the `discourse-site-settings` skill; `support_desk_enabled` is client-visible, the rest are hidden)
- [X] T003 [P] Create locale skeletons `plugins/support-desk/config/locales/client.en.yml` and `plugins/support-desk/config/locales/server.en.yml` with the setting descriptions and a `support_desk` namespace (sentence case, placeholders not split strings)
- [X] T004 [P] Add `gem "prawn", require: false` under a `# for support-desk` comment in `Gemfile` and update `Gemfile.lock` with `bundle lock` (research R-12, plan Complexity Tracking #2)
- [X] T005 [P] Vendor Noto Sans Regular and Bold with the OFL licence text in `plugins/support-desk/vendor/fonts/` (research R-12)
- [X] T006 [P] Create `plugins/support-desk/config/routes.rb` with the three route groups `/support` (portal), `/support-desk` (agent JSON) and `/api/support-desk` (Kit), each with `constraints: lambda { SiteSetting.support_desk_enabled }` so that disabled sites return 404 (research R-22, contracts/portal-http.md)
- [X] T007 [P] Write admin setup notes in `plugins/support-desk/README.md`: `email_in_authserv_id` must be set or agent mail is held (R-2), the discourse-assign dependency (R-14), `allowed_internal_hosts` approval for internal file hosts (R-11, D-6), and the CJK font limitation (R-12)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The core inbound hook, the shared tables and models, the ticket state machine, Guardian and the mail transport. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core inbound hook (core change, no plugin names in core code or comments)

- [X] T008 Create the `Email::Receiver::GroupPostTarget` value object with the four actions `:reply`, `:create_topic`, `:enqueue_for_review` and `:handled` and their fields, in `lib/email/receiver/group_post_target.rb` (contracts/core-inbound-hook.md §Return value)
- [X] T009 Add `Email::Receiver::GroupPostContext` (read-only fields per contracts/core-inbound-hook.md §Context), a public `authentication_verdict` reader that wraps `Email::AuthenticationResults#verdict`, and a public `find_or_create_user(email, display_name)` wrapper that respects `enable_staged_users`, all in `lib/email/receiver.rb`
- [X] T010 Apply `DiscoursePluginRegistry.apply_modifier(:email_receiver_group_post_target, nil, context)` in `create_group_post` (after core's header match, before any topic or post is created) and in the `PostReplyKey` branch of `process_destination` (group PM topics only, with `reply_key_user` set). Implement each returned action, including `skip_add_other_addresses` and `NewPostManager#enqueue` with `reason: :email_auth_res_enqueue`, in `lib/email/receiver.rb` (depends on T008, T009; research R-1)
- [X] T011 Add hook contract specs for guarantees 1–5 of contracts/core-inbound-hook.md (no modifier → unchanged behaviour; `:reply` to a topic the group is not allowed on raises `InvalidPostAction`; `skip_add_other_addresses`; `:enqueue_for_review` creates no Post and stores the raw email; hook exceptions clean up staged users) in `spec/lib/email/receiver_spec.rb`

### Shared tables (pre-deploy migrations; load `.skills/discourse-migration` first)

- [X] T012 [P] Create the `support_desks` table with columns, defaults, FKs and unique indexes per data-model.md Desk.id, Desk.group_id, Desk.lead_group_id, Desk.name, Desk.slug, Desk.prefix (unique index on `lower(prefix)`), Desk.last_ticket_number, Desk.trusted_file_hosts (default = FR-033 list), Desk.sla_first_response_minutes, Desk.sla_next_response_minutes, Desk.reopen_window_days, Desk.auto_close_days, Desk.portal_title, Desk.portal_logo_upload_id and Desk.created_by_id, in `plugins/support-desk/db/migrate/20261212000001_create_support_desks.rb`
- [X] T013 [P] Create the `support_desk_tickets` table per data-model.md Ticket.desk_id, Ticket.topic_id, Ticket.number, Ticket.requester_id, Ticket.status, Ticket.priority, Ticket.status_changed_at, Ticket.sla_due_at, Ticket.first_response_at, Ticket.last_public_activity_at, Ticket.solved_at, Ticket.closed_at, Ticket.solve_count, Ticket.rating, Ticket.rating_comment, Ticket.mentioned_ticket_id, Ticket.previous_ticket_id and Ticket.deleted_at, including the four indexes listed under Ticket §Indexes, in `plugins/support-desk/db/migrate/20261212000002_create_support_desk_tickets.rb`
- [X] T014 [P] Create the `support_desk_participants` table per data-model.md Participant.ticket_id, Participant.user_id, Participant.added_via, Participant.added_by_id, Participant.removed_at and Participant.removed_by_id, with both partial indexes, in `plugins/support-desk/db/migrate/20261212000003_create_support_desk_participants.rb`
- [X] T015 [P] Create the `support_desk_notes` table per data-model.md Note.ticket_id, Note.user_id, Note.kind, Note.raw, Note.cooked and Note.source, with index `(ticket_id, created_at)`, in `plugins/support-desk/db/migrate/20261212000004_create_support_desk_notes.rb`
- [X] T016 [P] Create the `support_desk_ticket_events` table per data-model.md TicketEvent.desk_id, TicketEvent.ticket_id, TicketEvent.kind, TicketEvent.actor_kind, TicketEvent.actor_id, TicketEvent.sla_rule_id and TicketEvent.data, with both indexes, in `plugins/support-desk/db/migrate/20261212000005_create_support_desk_ticket_events.rb`
- [X] T017 [P] Create the `support_desk_outbound_messages` table per data-model.md OutboundMessage.ticket_id, OutboundMessage.user_id, OutboundMessage.message_id (indexed) and OutboundMessage.kind, in `plugins/support-desk/db/migrate/20261212000006_create_support_desk_outbound_messages.rb`

### Shared models

- [X] T018 [P] Create `SupportDesk::Desk` in `plugins/support-desk/app/models/support_desk/desk.rb`. It covers associations and the validations for data-model.md Desk.group_id (not automatic, `incoming_email` present, one desk per group), Desk.lead_group_id (not automatic), Desk.name, Desk.slug, Desk.prefix (format, case-insensitive uniqueness, immutable once Desk.last_ticket_number > 0), Desk.trusted_file_hosts (hostnames only), Desk.reopen_window_days, Desk.auto_close_days and Desk.portal_title. It also adds `allocate_numbers!(count = 1)`, which uses the atomic `UPDATE … RETURNING` from research R-4, and `reference_regex` from research R-5.
- [X] T019 [P] Create `SupportDesk::Ticket` in `plugins/support-desk/app/models/support_desk/ticket.rb`. It covers enums for data-model.md Ticket.status, Ticket.priority and Ticket.rating; validations for Ticket.number (unique per desk), Ticket.topic_id (unique) and Ticket.rating_comment; the `mentioned_ticket`/`previous_ticket` associations (Ticket.mentioned_ticket_id, Ticket.previous_ticket_id); a soft-delete scope on Ticket.deleted_at; `reference`; `assignee` (discourse-assign `Assignment`, nil if assign is disabled); and a computed `needs_reassignment?` (research R-14).
- [X] T020 [P] Create `SupportDesk::Participant` in `plugins/support-desk/app/models/support_desk/participant.rb`. It covers the enum for data-model.md Participant.added_via, an `active` scope on Participant.removed_at, and a validation that Participant.user_id is not the requester or a desk agent or lead when added.
- [X] T021 [P] Create `SupportDesk::Note` in `plugins/support-desk/app/models/support_desk/note.rb`. It covers enums for data-model.md Note.kind and Note.source; Note.raw presence and its length limit; Note.cooked through `PrettyText.cook`; and `has_many :upload_references, as: :target`.
- [X] T022 [P] Create `SupportDesk::TicketEvent` in `plugins/support-desk/app/models/support_desk/ticket_event.rb`. It covers enums for data-model.md TicketEvent.kind and TicketEvent.actor_kind; TicketEvent.ticket_id may be nil for desk-level events; and rows are append-only (`readonly?` after create, FR-007). Add a `record!(desk:, ticket:, kind:, actor:, data:, sla_rule: nil)` helper that writes TicketEvent.actor_id, TicketEvent.sla_rule_id and TicketEvent.data.
- [X] T023 [P] Create `SupportDesk::OutboundMessage` with the data-model.md OutboundMessage.kind enum in `plugins/support-desk/app/models/support_desk/outbound_message.rb`
- [X] T024 Add fabricators for desk, ticket (which creates a group PM topic with the desk group allowed), participant, note, ticket event and outbound message in `plugins/support-desk/spec/fabricators/support_desk_fabricator.rb` (depends on T018–T023)

### Shared authorization, scopes and services

- [X] T025 [P] Implement `SupportDesk::GuardianExtensions` (`can_work_desk?`, `can_lead_desk?`, `can_admin_support_desks?`, `can_see_ticket_notes?`, `can_export_ticket_transcript?`, `can_approve_grantable_group?` per contracts/agent-ui-endpoints.md) in `plugins/support-desk/lib/support_desk/guardian_extensions.rb`, and prepend it to `Guardian` in `plugins/support-desk/plugin.rb`
- [X] T026 [P] Implement `SupportDesk::VisiblePosts.for_customer(ticket)` (regular posts only, no whispers or small actions, not deleted or hidden, oldest first, users and uploads preloaded) in `plugins/support-desk/lib/support_desk/visible_posts.rb`. This is the only customer-visible scope, and the portal, welcome email and customer transcript all use it (research R-12, contracts/outbound-email.md).
- [X] T027 [P] Implement `SupportDesk::SlaCalculator.due_at(ticket, event:)` per research R-18 (first and next response by priority, nil for Pending, On hold, Solved and Closed; notes never count), reading data-model.md Desk.sla_first_response_minutes and Desk.sla_next_response_minutes, in `plugins/support-desk/lib/support_desk/sla_calculator.rb`
- [X] T028 Implement the `SupportDesk::Ticket::Create` service (Service::Base, use the `discourse-service-authoring` skill) in `plugins/support-desk/app/services/support_desk/ticket/create.rb`. It allocates Ticket.number with `Desk#allocate_numbers!`, creates the row with defaults for data-model.md Ticket.status and Ticket.priority, sets Ticket.sla_due_at and Ticket.last_public_activity_at, adds the lead group to `topic_allowed_groups` when it differs (R-15), writes a `created` TicketEvent, reindexes the first post, and fires `:support_desk_ticket_created` after commit (contracts/events.md).
- [X] T029 Implement the `SupportDesk::Ticket::Update` service in `plugins/support-desk/app/services/support_desk/ticket/update.rb`. It applies the status state machine in data-model.md §Status state machine to Ticket.status (Closed cannot be set directly; there is an internal `close!` path for the auto-close job), updates Ticket.priority, and on every change sets Ticket.status_changed_at, recomputes Ticket.sla_due_at, and sets Ticket.solved_at, Ticket.closed_at and Ticket.solve_count on transitions. It checks the policy `can_work_desk?` for a user actor and accepts a system actor plus `sla_rule`. It writes `status_changed`/`priority_changed`/`solved` TicketEvents and fires `:support_desk_ticket_status_changed` and `:support_desk_ticket_solved` after commit.
- [X] T030 Implement the `SupportDesk::Ticket::RecordPublicPost` service in `plugins/support-desk/app/services/support_desk/ticket/record_public_post.rb` and call it from a `:post_created` handler in `plugins/support-desk/plugin.rb` for regular posts on ticket topics. It applies the R-21 rules: the first agent public reply sets New to Open and records Ticket.first_response_at; a requester or participant reply sets Pending or On hold to Open; a reply to New stays New; auto-generated posts change nothing (FR-017). In every case it updates Ticket.last_public_activity_at and Ticket.sla_due_at.
- [X] T031 [P] Implement the `SupportDesk::Note::Create` service (author, Note.kind and Note.source per data-model.md, links uploads through `UploadReference`, policy `can_see_ticket_notes?` for agent notes, system notes allowed for `Discourse.system_user`) in `plugins/support-desk/app/services/support_desk/note/create.rb`
- [X] T032 [P] Implement the `SupportDesk::Participant::Add` and `SupportDesk::Participant::Remove` services in `plugins/support-desk/app/services/support_desk/participant/add.rb` and `plugins/support-desk/app/services/support_desk/participant/remove.rb`. They create or delete the core `topic_allowed_users` row in the same transaction (R-16), set data-model.md Participant.added_via, Participant.added_by_id, Participant.removed_at and Participant.removed_by_id, write `participant_added`/`participant_removed` TicketEvents, and fire `:support_desk_participant_added`/`_removed` after commit.
- [X] T033 Implement the `SupportDesk::Desk::Create` service (validates the data-model.md Desk rules, writes `StaffActionLogger#log_custom("support_desk_created")`, appends the agent and lead groups to `assign_allowed_on_groups` and logs that change) in `plugins/support-desk/app/services/support_desk/desk/create.rb` (research R-14)
- [X] T034 Implement the `SupportDesk::TicketMailer` transport in `plugins/support-desk/app/mailers/support_desk/ticket_mailer.rb`. It uses the group's SMTP delivery options and `smtp_from_address` when `group.smtp_enabled` and `enable_smtp` are on, and otherwise the site mailer with `Reply-To` set to the group's `incoming_email`. It builds `[<reference>] <subject>` subjects. An `:after_email_send` handler in `plugins/support-desk/plugin.rb` records each Message-ID as a data-model.md OutboundMessage.message_id with OutboundMessage.kind (contracts/outbound-email.md §Transport, research R-6).
- [X] T035 [P] Implement `SupportDesk::Outbound::SubjectDecorator` for the `:message_builder_subject` modifier (prefix `[SD-n] ` when `opts[:topic_id]` is a ticket topic and the reference is missing; no-op when the plugin is disabled) in `plugins/support-desk/lib/support_desk/outbound/subject_decorator.rb`, registered in `plugins/support-desk/plugin.rb` (FR-003, research R-6)

### Foundational tests

- [X] T036 [P] Write model specs for desk prefix rules and immutability, `allocate_numbers!` under concurrent threads (distinct numbers, never reused after soft delete), ticket enums, participant partial uniqueness and append-only ticket events in `plugins/support-desk/spec/models/support_desk/`
- [X] T037 [P] Write service specs for `Ticket::Create`, `Ticket::Update` (each state machine transition, solve_count, events fired), `Ticket::RecordPublicPost`, `Participant::Add/Remove` (topic_allowed_users kept in sync) and `Desk::Create` (staff log, assign groups) in `plugins/support-desk/spec/services/support_desk/`
- [X] T038 [P] Write Guardian extension specs (agent, lead, admin and outsider for every method) in `plugins/support-desk/spec/lib/support_desk/guardian_extensions_spec.rb`, and `SubjectDecorator` specs in `plugins/support-desk/spec/lib/support_desk/outbound/subject_decorator_spec.rb`

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Every customer email becomes a referenced ticket that threads reliably (Priority: P1) 🎯 MVP

**Goal**: Inbound desk mail creates tickets with references and acknowledgements, and threads replies by headers or by subject reference (D-1).

**Independent Test**: Fabricate a desk on a group that has an incoming address. Process `new_ticket.eml`, then a reply with no threading headers and `sd 1` in the subject. Check the ticket, the reference, the ack subject and the threading. Then process `stranger_subject_ref.eml` and check that a new flagged ticket is created and the referenced ticket is untouched.

### Tests for User Story 1

- [X] T039 [P] [US1] Add fixtures `new_ticket.eml`, `reply_no_headers_subject_ref.eml`, `reply_in_reply_to.eml`, `stranger_subject_ref.eml`, `auto_reply.eml` and `bounce.eml` in `plugins/support-desk/spec/fixtures/emails/` (contracts/inbound-email.md §Fixture coverage)
- [X] T040 [P] [US1] Write `ReferenceMatcher` specs (`[SD-1042]`, `SD-1042`, `sd 1042`, other desk prefixes ignored, several references, digit and letter boundaries) in `plugins/support-desk/spec/lib/support_desk/inbound/reference_matcher_spec.rb`
- [X] T041 [P] [US1] Write the receiver end-to-end spec for US1 scenarios 1–6 (new ticket SD-1042 after SD-1041, subject-reference reply, In-Reply-To match against OutboundMessage, auto-reply and bounce leave the status unchanged, reopen within the window, new linked ticket after the window or after closing) in `plugins/support-desk/spec/integration/email/ticket_threading_spec.rb`
- [X] T042 [P] [US1] Write the D-1 security spec in `plugins/support-desk/spec/integration/security/d1_subject_reference_spec.rb`. A stranger emailing `SD-1042` gets a new ticket with `mentioned_ticket_id`, and SD-1042's allowed users, participants and posts are unchanged. The stranger receives no SD-1042 content. The result is the same with `allow_unknown_sender_topic_replies` on and off. Unauthenticated agent `From` mail is held, not posted.

### Implementation for User Story 1

- [X] T043 [P] [US1] Implement `SupportDesk::Inbound::ReferenceMatcher` (per-desk regex from research R-5, returns this desk's ticket candidates in subject order) in `plugins/support-desk/lib/support_desk/inbound/reference_matcher.rb`
- [X] T044 [P] [US1] Implement `SupportDesk::Inbound::SenderClassifier` (`desk_member?`, `agent_authenticated?` = member and (`verdict == :pass` or `reply_key_user == user`), `on_ticket?(ticket)` = requester, active participant or desk member) in `plugins/support-desk/lib/support_desk/inbound/sender_classifier.rb` (research R-2)
- [X] T045 [P] [US1] Implement the `SupportDesk::Ticket::Reopen` service (Solved to Open while `solved_at` is within data-model.md Desk.reopen_window_days, through `Ticket::Update`, `reopened` TicketEvent) in `plugins/support-desk/app/services/support_desk/ticket/reopen.rb`
- [X] T046 [US1] Implement the `SupportDesk::Ticket::CreateFromEmail` service in `plugins/support-desk/app/services/support_desk/ticket/create_from_email.rb`. It builds the `:create_topic` target, and a post-create callback calls `Ticket::Create` and sets data-model.md Ticket.requester_id, Ticket.mentioned_ticket_id (writing a `merged_mention` TicketEvent) and Ticket.previous_ticket_id. Core CC handling for the new ticket is recorded as `email_cc` participants (R-16). It enqueues the acknowledgement.
- [X] T047 [US1] Implement the `SupportDesk::Ticket::AttachEmail` service (`:reply` target with `skip_add_other_addresses: true`, reopen through `Ticket::Reopen`, auto-generated and bounce mail recorded with no status change, R-21 customer status rules through `RecordPublicPost`) in `plugins/support-desk/app/services/support_desk/ticket/attach_email.rb`
- [X] T048 [US1] Implement `SupportDesk::Inbound::TargetResolver.call(context)` in `plugins/support-desk/lib/support_desk/inbound/target_resolver.rb`. It covers steps 0, 1, 2a–2d and 4 of contracts/inbound-email.md §Decision procedure: header match through `header_matched_post` or OutboundMessage, then subject match only when the sender is on the ticket, otherwise mention. Step 3 is reduced to this: unauthenticated desk member → `:enqueue_for_review` reviewable by the desk group; authenticated desk member with a ticket match → `:reply` as the agent with `skip_add_other_addresses: true`; no match → `nil` (depends on T043–T047)
- [X] T049 [US1] Register `register_modifier(:email_receiver_group_post_target)`, which returns `nil` when `support_desk_enabled` is off, in `plugins/support-desk/plugin.rb` (contracts/core-inbound-hook.md §Registration)
- [X] T050 [US1] Add the `ack` message (reference, subject, `/support` link) to `plugins/support-desk/app/mailers/support_desk/ticket_mailer.rb` and `Jobs::SupportDesk::SendAcknowledgement` in `plugins/support-desk/app/jobs/regular/support_desk/send_acknowledgement.rb`
- [X] T051 [P] [US1] Implement reference search (a `:post_search_index_text` modifier that appends `"<PREFIX>-<n> <PREFIX><n>"` to the ticket's first post, and `register_search_advanced_filter(/\Aticket:…/)` for exact lookup) in `plugins/support-desk/lib/support_desk/search.rb`, wired in `plugins/support-desk/plugin.rb` (research R-19)
- [X] T052 [US1] Add the acknowledgement mail strings and the "mentions SD-n" flag label to `plugins/support-desk/config/locales/server.en.yml` and `plugins/support-desk/config/locales/client.en.yml`

**Checkpoint**: Customer email creates and threads tickets. MVP increment.

---

## Phase 4: User Story 2 - Agents work tickets in Discourse with internal notes (Priority: P1)

**Goal**: A ticket panel on the topic page with status, priority and assignee, internal notes that only desk agents and leads see, a timeline, the agent transcript export, the desk queue, and the agent API.

**Independent Test**: As an agent, open a ticket, post a reply and an internal note, change status, priority and assignee, and export the transcript. Check that the requester gets only the reply email (with `[SD-n]`), that the note is absent from all of their channels, and that assigning to a non-agent is rejected.

### Tests for User Story 2

- [X] T053 [P] [US2] Write `Ticket::Assign` service specs (desk agent or lead accepted, outsider rejected with 422 (US2-6), system actor, discourse-assign disabled) in `plugins/support-desk/spec/services/support_desk/ticket/assign_spec.rb`
- [X] T054 [P] [US2] Write `TranscriptRenderer` specs that use `pdf-reader` (agent audience = posts plus notes oldest first, with author, UTC timestamp and attachment names; file name `<reference>-transcript.pdf`) in `plugins/support-desk/spec/lib/support_desk/transcript_renderer_spec.rb`
- [X] T055 [P] [US2] Write request specs for `/api/support-desk/tickets` (index filters and sorts, show, PATCH status/priority/assignee-id, 404 for a ticket on another desk, scope enforcement for `read_tickets`/`write_tickets`), `POST …/notes` (201), `GET /support-desk/tickets/:id/timeline` and `GET /support-desk/tickets/:id/transcript.pdf` (agents only, rate-limited) in `plugins/support-desk/spec/requests/support_desk/`
- [X] T056 [P] [US2] Write the US2-3 security spec (agents outside `whispers_allowed_groups` read and write notes on their desk's tickets, still cannot see whispers elsewhere, and `whispers_allowed_groups` is unchanged) in `plugins/support-desk/spec/integration/security/note_visibility_spec.rb`
- [X] T057 [P] [US2] Write the agent system spec with page objects (open a ticket, reply, add a note, change fields, check the timeline, export) in `plugins/support-desk/spec/system/agent_ticket_spec.rb` and `plugins/support-desk/spec/system/page_objects/components/ticket_panel.rb`

### Implementation for User Story 2

- [X] T058 [P] [US2] Implement the `SupportDesk::Ticket::Assign` service in `plugins/support-desk/app/services/support_desk/ticket/assign.rb`. The assignee must currently be in the desk's agent or lead group. It calls `Assigner` with `skip_small_action_post: true` as the acting agent or `Discourse.system_user`, writes `assigned`/`unassigned` TicketEvents, and fires `:support_desk_ticket_assigned` (research R-14).
- [X] T059 [P] [US2] Implement `SupportDesk::TranscriptRenderer.new(ticket, audience: :agent | :customer, recipient: nil).render` with Prawn and the vendored fonts in `plugins/support-desk/lib/support_desk/transcript_renderer.rb`. Customer entries come only from `VisiblePosts.for_customer`. Agent entries are agent-visible posts merged with notes by `created_at`. Cooked HTML is converted to plain text with Nokogiri (research R-12, contracts/outbound-email.md §Transcript PDF).
- [X] T060 [US2] Implement the `SupportDesk::Ticket::ExportTranscript` service (policy `can_export_ticket_transcript?`, per-user rate limit) in `plugins/support-desk/app/services/support_desk/ticket/export_transcript.rb` and `SupportDesk::TranscriptsController#show`, which returns `application/pdf` with `Content-Disposition: attachment`, in `plugins/support-desk/app/controllers/support_desk/transcripts_controller.rb`
- [X] T061 [P] [US2] Implement the JSON:API Kit resources `SupportDesk::TicketResource` (attributes, relationships, filters, sorts and paging per contracts/agent-api.md) and `SupportDesk::NoteResource` in `plugins/support-desk/app/resources/support_desk/ticket_resource.rb` and `plugins/support-desk/app/resources/support_desk/note_resource.rb`. Use only the existing Kit API. If the Kit lacks something, stop and tell the engineer to contact `@discourse/dev-xp` (CLAUDE.md).
- [X] T062 [US2] Implement `SupportDesk::Api::TicketsController` (index, show, update through `Ticket::Update`/`Ticket::Assign`, 404 when not `can_work_desk?`) and `SupportDesk::Api::TicketNotesController#create` (through `Note::Create`) in `plugins/support-desk/app/controllers/support_desk/api/`. Register `add_api_key_scope(:support_desk, read_tickets:/write_tickets:)` in `plugins/support-desk/plugin.rb` and add the routes in `plugins/support-desk/config/routes.rb`.
- [X] T063 [US2] Implement `SupportDesk::DesksController#index/#show` (filtered by `can_work_desk?`) in `plugins/support-desk/app/controllers/support_desk/desks_controller.rb`, `SupportDesk::TicketsController#timeline` (events and notes merged by time) in `plugins/support-desk/app/controllers/support_desk/tickets_controller.rb`, and their serializers in `plugins/support-desk/app/serializers/support_desk/`. Add a ticket-data serializer extension for ticket topics, gated on `can_work_desk?`.
- [X] T064 [US2] Publish new notes and ticket field changes on MessageBus channel `/support-desk/ticket/:id`, restricted to the desk's agent and lead group ids, from `plugins/support-desk/app/services/support_desk/note/create.rb` and `plugins/support-desk/app/services/support_desk/ticket/update.rb` (research R-3)
- [X] T065 [P] [US2] Implement the frontend service `support-desk` (load the ticket, update fields through the Kit endpoint, create notes, subscribe to MessageBus) in `plugins/support-desk/assets/javascripts/discourse/services/support-desk.js`
- [X] T066 [P] [US2] Build the `TicketPanel` component (status, priority and assignee controls from ui-kit; requester; read-only participants; SLA due; the "mentions SD-n" flag; Export transcript) in `plugins/support-desk/assets/javascripts/discourse/components/ticket-panel.gjs` (use `.skills/discourse-frontend-conventions`)
- [X] T067 [P] [US2] Build the `TicketTimeline` component (events with actor and time, notes visually marked as internal) in `plugins/support-desk/assets/javascripts/discourse/components/ticket-timeline.gjs`
- [X] T068 [P] [US2] Build the `NoteComposer` component and the composer "Internal note" mode toggle that posts to the notes endpoint instead of `/posts`, in `plugins/support-desk/assets/javascripts/discourse/components/note-composer.gjs`
- [X] T069 [US2] Wire the topic-page outlet connector (shown only for ticket topics when `can_work_desk`) and the composer connector in `plugins/support-desk/assets/javascripts/discourse/connectors/`, and the initializer in `plugins/support-desk/assets/javascripts/discourse/initializers/support-desk.js`
- [X] T070 [US2] Add the desk queue at `/desk/:slug` (reference, subject, status, priority, assignee, SLA due, filters, and a reference jump box) in `plugins/support-desk/assets/javascripts/discourse/support-desk-route-map.js`, `plugins/support-desk/assets/javascripts/discourse/routes/desk.js` and `plugins/support-desk/assets/javascripts/discourse/templates/desk.gjs`, using a ui-kit table
- [X] T071 [P] [US2] Add BEM styles for the panel, timeline, note composer and queue in `plugins/support-desk/assets/stylesheets/support-desk.scss`, registered in `plugins/support-desk/plugin.rb`
- [X] T072 [P] [US2] Write QUnit component tests for the ticket panel, timeline and note composer in `plugins/support-desk/test/javascripts/components/`
- [X] T073 [US2] Add the agent UI strings to `plugins/support-desk/config/locales/client.en.yml`, and the transcript and API error strings to `plugins/support-desk/config/locales/server.en.yml`

**Checkpoint**: Agents can work tickets in Discourse. US1 and US2 together form a usable desk.

---

## Phase 5: User Story 3 - Requesters see their tickets in a portal without a forum account (Priority: P1)

**Goal**: A server-rendered `/support` portal with magic-link sign-in, an isolated portal session, the ticket list and ticket page (HTML and JSON), reply and mark solved. No shared caching (D-3).

**Independent Test**: Request a link for an address with one ticket, follow it, list tickets, open the ticket, reply, and mark it solved. Check that a second requester's tickets, nearby references and internal notes can never be reached, and that the forum session is untouched.

### Tests for User Story 3

- [X] T074 [P] [US3] Write the D-3 security spec (anonymous cache on, `anon_cache_store_threshold = 1`, requesters A and B alternate GET `/support/my` and `/support/my.json` ten times, each body holds only their own references, and every response has `Cache-Control: private, no-store` and `Vary: Cookie`) in `plugins/support-desk/spec/integration/security/d3_portal_caching_spec.rb`
- [X] T075 [P] [US3] Write portal session request specs in `plugins/support-desk/spec/requests/portal/sessions_spec.rb`: the response is identical for known, unknown and rate-limited addresses; the 3/15 min per address and 10/hour per IP limits; GET does not consume the token; POST consumes it once; reuse or a token older than 30 minutes returns 410; the cookie attributes are correct; and sign-out works.
- [X] T076 [P] [US3] Write portal ticket request specs in `plugins/support-desk/spec/requests/portal/tickets_spec.rb`: the list contains requester and active-participant tickets, newest first, 30 per page; the 404 is identical for missing, foreign, deleted and moved tickets; the JSON matches the HTML content; the JSON key denylist from contracts/portal-http.md; no note text, author or count; reply and solve work; and no `_t` cookie is set, `last_seen_at` and `UserVisit` are unchanged, and `/` stays anonymous (US3-7).
- [X] T077 [P] [US3] Write the portal attachment request spec (a customer-visible post upload is served; a note upload and another ticket's upload return 404; a forum agent session is allowed) in `plugins/support-desk/spec/requests/portal/attachments_spec.rb`
- [X] T078 [P] [US3] Write the SC-003 query-count spec (1,000 tickets for one requester, a bounded number of queries with `track_sql_queries` on `/support/my.json` and the ticket page) in `plugins/support-desk/spec/requests/portal/tickets_performance_spec.rb`
- [X] T079 [P] [US3] Write the portal system spec (sign in from the mail link, list, open, reply, mark solved) in `plugins/support-desk/spec/system/portal_spec.rb` with page objects in `plugins/support-desk/spec/system/page_objects/pages/portal.rb`

### Implementation for User Story 3

- [X] T080 [P] [US3] Create the `support_desk_portal_tokens` table per data-model.md PortalToken.user_id, PortalToken.token_hash, PortalToken.desk_id, PortalToken.expires_at and PortalToken.consumed_at in `plugins/support-desk/db/migrate/20261212000007_create_support_desk_portal_tokens.rb`
- [X] T081 [P] [US3] Create the `support_desk_portal_sessions` table per data-model.md PortalSession.user_id, PortalSession.token_hash, PortalSession.desk_id, PortalSession.expires_at, PortalSession.last_seen_at and PortalSession.revoked_at in `plugins/support-desk/db/migrate/20261212000008_create_support_desk_portal_sessions.rb`
- [X] T082 [P] [US3] Create `SupportDesk::PortalToken` with `issue!(user, desk)` (returns the raw token; stores only data-model.md PortalToken.token_hash; sets PortalToken.expires_at) and `consume!(raw)` (the atomic conditional update on PortalToken.consumed_at from research R-7) in `plugins/support-desk/app/models/support_desk/portal_token.rb`
- [X] T083 [P] [US3] Create `SupportDesk::PortalSession` with `start!(user, desk)`, `find_active(raw)` (checks data-model.md PortalSession.expires_at and PortalSession.revoked_at) and `revoke!`, in `plugins/support-desk/app/models/support_desk/portal_session.rb`. Only data-model.md PortalSession.token_hash is stored, never the raw token.
- [X] T084 [US3] Implement `SupportDesk::Portal::Session` (read and write the signed `_sd_portal` cookie: httponly, secure when `force_https`, SameSite=Lax, path `/support`; lifetime from `support_desk_portal_session_days`) in `plugins/support-desk/lib/support_desk/portal/session.rb`
- [X] T085 [P] [US3] Implement `SupportDesk::Portal::Access.can_view?(user, ticket)` and `visible_tickets(user)` (one indexed query, requester UNION active participants, excluding deleted topics and topics without the desk group) in `plugins/support-desk/lib/support_desk/portal/access.rb` (contracts/portal-http.md §Access check, research R-8)
- [X] T086 [US3] Implement the `SupportDesk::Portal::RequestSignIn` service (rate limits from settings, issue a token and enqueue mail only if the address has a visible ticket, same result either way) and the `SupportDesk::Portal::ConsumeSignIn` service in `plugins/support-desk/app/services/support_desk/portal/request_sign_in.rb` and `plugins/support-desk/app/services/support_desk/portal/consume_sign_in.rb`
- [X] T087 [US3] Implement the `SupportDesk::Portal::Reply` service (`PostCreator` as the portal user, `skip_validations` as for email, custom field `support_desk_via: portal`) and the `SupportDesk::Portal::MarkSolved` service (through `Ticket::Update` with the portal user as actor) in `plugins/support-desk/app/services/support_desk/portal/reply.rb` and `plugins/support-desk/app/services/support_desk/portal/mark_solved.rb`
- [X] T088 [US3] Add the `sign_in` message to `plugins/support-desk/app/mailers/support_desk/ticket_mailer.rb` and `Jobs::SupportDesk::SendPortalSignIn` in `plugins/support-desk/app/jobs/regular/support_desk/send_portal_sign_in.rb`
- [X] T089 [US3] Implement `SupportDesk::Portal::BaseController` in `plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb`. It sets the portal identity only from `Portal::Session` and never uses `current_user` or `log_on_user`. It has the skip list from research R-8, never calls `discourse_expires_in`, and its `after_action` sets `Cache-Control: private, no-store`, `Vary: Cookie` and `X-Robots-Tag: noindex`. Unauthenticated HTML requests redirect, JSON returns 401, and it uses the layout `support_desk_portal`.
- [X] T090 [US3] Implement `SupportDesk::Portal::SessionsController` (GET and POST sign-in, GET and POST `sign-in/:token`, DELETE session) in `plugins/support-desk/app/controllers/support_desk/portal/sessions_controller.rb`, and add its routes to `plugins/support-desk/config/routes.rb`
- [X] T091 [US3] Implement `SupportDesk::Portal::TicketsController` (`my`, `show`, `replies`, `solve`; the same presenter for HTML and `.json`; the identical 404 path) with presenters in `plugins/support-desk/lib/support_desk/portal/presenters/` that emit only the keys in contracts/portal-http.md §JSON shapes, in `plugins/support-desk/app/controllers/support_desk/portal/tickets_controller.rb`
- [X] T092 [US3] Implement `SupportDesk::Portal::AttachmentsController#show` (the upload must be referenced by a post in `VisiblePosts.for_customer` of that ticket, or the caller has a forum session with `can_work_desk?`; `send_file` or a signed store URL) in `plugins/support-desk/app/controllers/support_desk/portal/attachments_controller.rb` (FR-044)
- [X] T093 [US3] Create the ERB layout `plugins/support-desk/app/views/layouts/support_desk_portal.html.erb` (desk branding from data-model.md Desk.portal_title and Desk.portal_logo_upload_id) and the views for sign-in, check-your-email, continue, link-expired, ticket list and ticket page in `plugins/support-desk/app/views/support_desk/portal/`. Use escaped `<%= %>` only, and show core-sanitised `cooked` for posts.
- [X] T094 [P] [US3] Add BEM portal styles in `plugins/support-desk/public/stylesheets/support-desk-portal.css` (served only by the portal layout; see implementation notes), compiled as a separate plugin stylesheet that only the portal layout links
- [X] T095 [P] [US3] Add the daily `Jobs::SupportDesk::CleanupPortalTokens` (deletes tokens more than 7 days past data-model.md PortalToken.expires_at, plus expired sessions) in `plugins/support-desk/app/jobs/scheduled/support_desk/cleanup_portal_tokens.rb`
- [X] T096 [US3] Add the portal and sign-in mail strings to `plugins/support-desk/config/locales/server.en.yml`

**Checkpoint**: All P1 stories work. Customers, agents and the portal form a complete desk.

---

## Phase 6: User Story 4 - Agents work tickets from their mailbox with commands (Priority: P2)

**Goal**: Authenticated agent emails post as the agent and run `#note`, `#status`, `#priority` and `#assign` commands. Forged or unverifiable agent mail is held and runs nothing (D-5).

**Independent Test**: Process `agent_commands_pass.eml` and check the reply author, status, priority and participants. Process `agent_forged_fail.eml` and `agent_no_auth_results.eml` and check that a reviewable was created and nothing changed.

**Depends on**: US2 (`Ticket::Assign`).

### Tests for User Story 4

- [X] T097 [P] [US4] Add fixtures `agent_commands_pass.eml`, `agent_note.eml`, `agent_unknown_command.eml`, `agent_forged_fail.eml`, `agent_no_auth_results.eml`, `customer_commands.eml` and `agent_forward_with_commands_in_quote.eml` in `plugins/support-desk/spec/fixtures/emails/`
- [X] T098 [P] [US4] Write `CommandParser` specs (leading blank lines, stop at the first non-command, case-insensitive matching, forwarded blocks ignored, invalid arguments rejected, command lines stripped) in `plugins/support-desk/spec/lib/support_desk/inbound/command_parser_spec.rb`
- [X] T099 [P] [US4] Write the receiver end-to-end spec for US4 scenarios 1–4, 6 and 7 (posted as the agent without the command lines, agent not added as a participant, `#note` → note and no post or mail, `#assign me`/`@username`, one note for unknown commands, customer command lines posted verbatim, commands inside forwarded content ignored, reply-key address counts as authenticated) in `plugins/support-desk/spec/integration/email/agent_commands_spec.rb`
- [X] T100 [P] [US4] Write the D-5 security spec (`dmarc=fail` and missing `Authentication-Results` each create a `ReviewableQueuedPost` reviewable by the desk group; no post; status, priority and assignment unchanged; approving the reviewable posts the command lines as plain text) in `plugins/support-desk/spec/integration/security/d5_agent_authentication_spec.rb`

### Implementation for User Story 4

- [X] T101 [P] [US4] Implement `SupportDesk::Inbound::CommandParser` (returns parsed commands, rejected lines and the stripped body; reads only from `context.body`) in `plugins/support-desk/lib/support_desk/inbound/command_parser.rb` (contracts/inbound-email.md §Commands)
- [X] T102 [US4] Implement `SupportDesk::Inbound::CommandRunner` in `plugins/support-desk/lib/support_desk/inbound/command_runner.rb`. It runs commands after the reply post in this order: status, priority, assign, macro. It goes through `Ticket::Update` and `Ticket::Assign` with the agent as actor. `#macro` is a registry entry that is treated as unknown until US5 registers it. Unknown, invalid or failed commands go into one system Note and one `command_rejected` TicketEvent. `#assign` becomes invalid when discourse-assign is disabled.
- [X] T103 [US4] Extend step 3 of `SupportDesk::Inbound::TargetResolver` in `plugins/support-desk/lib/support_desk/inbound/target_resolver.rb`. `#note` creates a Note through `Note::Create` (source `email`, attachments as note uploads per R-21) and returns `:handled`. Other mail returns `:reply` as the agent with the stripped raw text, and `CommandRunner` runs after create. A non-agent sender never reaches the parser (FR-016).
- [X] T104 [US4] Add the strings for the unknown/invalid command note and the held-mail reason to `plugins/support-desk/config/locales/server.en.yml`

**Checkpoint**: Agents can take a ticket from New to Solved by email (SC-005).

---

## Phase 7: User Story 5 - Macros: canned replies that also act (Priority: P2)

**Goal**: A desk-shared macro library with safe placeholders and re-authorised actions, including adding the requester to a grantable group (D-2). Results are the same from the composer, email, the API and SLA rules.

**Independent Test**: An admin approves `beta-testers` and a lead enables it. An agent creates "Grant beta access" and applies it from the composer, by `#macro` email and through the API. Compare the three tickets. Saving with a non-grantable group returns 422, and revoking the group later skips that action with a note.

**Depends on**: US2 (assign, API controllers). The `#macro` email path also needs US4.

### Tests for User Story 5

- [X] T105 [P] [US5] Write `PlaceholderRenderer` specs (single pass, `{{agent.name}}` inside a value is not expanded, Markdown and HTML in names are escaped, unknown placeholders left literal) in `plugins/support-desk/spec/lib/support_desk/placeholder_renderer_spec.rb`
- [X] T106 [P] [US5] Write `Macro::Apply` service specs in `plugins/support-desk/spec/services/support_desk/macro/apply_spec.rb`: the reply is posted before the actions; each action type works; the composer, email, API and system actor give the same end state; the SLA reply author is `Discourse.system_user` with `actor_kind: system`; a former-agent assignee is skipped with a note; a macro whose author left still works; a Closed ticket is refused; a `macro_applied` TicketEvent records the skipped actions.
- [X] T107 [P] [US5] Write the D-2 security spec in `plugins/support-desk/spec/integration/security/d2_macro_authorization_spec.rb`: saving with a group that is not grantable returns 422; groups that are automatic, in the whisper audience, or the agent or lead group of any desk cannot be approved; a group revoked after the save leaves the requester out, adds a note and still runs the other actions; `group_histories` holds the subject with desk, macro and trigger.
- [X] T108 [P] [US5] Write request specs for macro CRUD, the grantable-group lead toggle, admin approve and revoke, and `POST /api/support-desk/tickets/:id/macro-applications` (200 with `meta.skipped_actions`, 422 for Closed or another desk) in `plugins/support-desk/spec/requests/support_desk/macros_spec.rb`
- [X] T109 [P] [US5] Add a `#macro` case to `plugins/support-desk/spec/integration/email/agent_commands_spec.rb` (US4-3, `#macro Grant beta access`)

### Implementation for User Story 5

- [X] T110 [P] [US5] Create the `support_desk_macros` table per data-model.md Macro.desk_id, Macro.name (unique index on `(desk_id, lower(name))`), Macro.reply_raw, Macro.actions, Macro.created_by_id, Macro.last_edited_by_id and Macro.deleted_at in `plugins/support-desk/db/migrate/20261212000009_create_support_desk_macros.rb`
- [X] T111 [P] [US5] Create the `support_desk_grantable_groups` table per data-model.md GrantableGroup.desk_id, GrantableGroup.group_id (unique with desk), GrantableGroup.approved_by_id, GrantableGroup.approved_at, GrantableGroup.enabled and GrantableGroup.enabled_by_id in `plugins/support-desk/db/migrate/20261212000010_create_support_desk_grantable_groups.rb`
- [X] T112 [P] [US5] Create `SupportDesk::Macro` in `plugins/support-desk/app/models/support_desk/macro.rb`. It validates data-model.md Macro.name (case-insensitive uniqueness per desk) and Macro.actions (the action schema and the entry limit under §support_desk_macros), checks that Macro.reply_raw allows only the four placeholders as placeholders, and adds a soft-delete scope on Macro.deleted_at.
- [X] T113 [P] [US5] Create `SupportDesk::GrantableGroup` with the eligibility rules for data-model.md GrantableGroup.group_id and GrantableGroup.approved_by_id (must be an admin), and an `enabled` scope on GrantableGroup.enabled, in `plugins/support-desk/app/models/support_desk/grantable_group.rb`. Expose `eligible?(group)` so it can be re-checked at apply time.
- [X] T114 [P] [US5] Implement `SupportDesk::PlaceholderRenderer` (single-pass `gsub` with HTML and Markdown escaping per research R-9) in `plugins/support-desk/lib/support_desk/placeholder_renderer.rb`
- [X] T115 [US5] Implement the `SupportDesk::Macro::Create`, `Macro::Update` and `Macro::Destroy` services (policy `can_work_desk?`; `add_to_group` must name an enabled GrantableGroup of the same desk (FR-027); sets data-model.md Macro.last_edited_by_id; Destroy soft-deletes Macro.deleted_at and fires `:support_desk_macro_destroyed`) in `plugins/support-desk/app/services/support_desk/macro/`
- [X] T116 [US5] Implement the `SupportDesk::Desk::ApproveGrantableGroup` and `Desk::RevokeGrantableGroup` services (policy `can_approve_grantable_group?`, staff action log) in `plugins/support-desk/app/services/support_desk/desk/approve_grantable_group.rb` and `plugins/support-desk/app/services/support_desk/desk/revoke_grantable_group.rb`, plus a lead toggle service `Desk::ToggleGrantableGroup` (approved rows only, sets data-model.md GrantableGroup.enabled_by_id) in `plugins/support-desk/app/services/support_desk/desk/toggle_grantable_group.rb`
- [X] T117 [US5] Implement the `SupportDesk::Macro::Apply` service with `Actor::User`/`Actor::System(desk, sla_rule)` in `plugins/support-desk/app/services/support_desk/macro/apply.rb`. It refuses Closed tickets and posts the rendered reply first (as the agent, or `Discourse.system_user`). Each action is then re-authorised at apply time per research R-10. Actions run through `Ticket::Update`, `Ticket::Assign`, tags and `Note::Create`, and `group.add` + `GroupActionLogger#log_add_user_to_group` with the R-10 subject. Skipped actions go into one agent-only note. It writes `macro_applied` with `{macro_id, macro_name, skipped}` and returns the skipped actions.
- [X] T118 [US5] Implement `SupportDesk::MacrosController` (CRUD, 200/201/204) and `SupportDesk::GrantableGroupsController` (index for agents shows enabled rows only, for leads all approved; PUT toggle returns 204) in `plugins/support-desk/app/controllers/support_desk/`, plus the admin approve and revoke actions in `plugins/support-desk/app/controllers/support_desk/admin/grantable_groups_controller.rb`, with routes in `plugins/support-desk/config/routes.rb`
- [X] T119 [US5] Implement `SupportDesk::Api::TicketMacroApplicationsController#create` (a plain action calling `Macro::Apply` and rendering the ticket through `render_document` with `meta.skipped_actions`) in `plugins/support-desk/app/controllers/support_desk/api/ticket_macro_applications_controller.rb`, and add it to the `write_tickets` scope in `plugins/support-desk/plugin.rb` (research R-17)
- [X] T120 [US5] Register `#macro <name>` in `plugins/support-desk/lib/support_desk/inbound/command_runner.rb` (case-insensitive name lookup within the desk, `Macro::Apply` with the agent actor) (depends on T102)
- [X] T121 [P] [US5] Build the composer `MacroPicker` component (calls `macro-applications` and shows skipped actions) in `plugins/support-desk/assets/javascripts/discourse/components/macro-picker.gjs`, wired through the composer connector
- [X] T122 [P] [US5] Build the macro library route `/desk/:slug/macros` with a FormKit macro editor (ordered actions; the group picker lists only enabled grantable groups; shows the last editor) in `plugins/support-desk/assets/javascripts/discourse/components/macro-editor.gjs`, `plugins/support-desk/assets/javascripts/discourse/routes/desk-macros.js` and `plugins/support-desk/assets/javascripts/discourse/templates/desk-macros.gjs`
- [X] T123 [P] [US5] Write QUnit tests for the macro picker and the editor's group picker in `plugins/support-desk/test/javascripts/components/macro-picker-test.gjs` and `plugins/support-desk/test/javascripts/components/macro-editor-test.gjs`
- [X] T124 [US5] Add the macro UI, skipped-action note and validation strings to `plugins/support-desk/config/locales/client.en.yml` and `plugins/support-desk/config/locales/server.en.yml`

**Checkpoint**: Macros work from the composer, email and the API with identical results. The SLA-rule path is completed in US9.

---

## Phase 8: User Story 6 - Customers loop in colleagues by CC (Priority: P2)

**Goal**: CC'd colleagues on attached mail from people already on the ticket become participants and receive one welcome email. Agents and requesters can remove participants.

**Independent Test**: Process `requester_cc_colleague.eml` and check the participant row and the single welcome mail. Remove the participant and check that the portal returns 404. A stranger's subject-reference mail adds nobody.

**Depends on**: US1 (resolver). The welcome sign-in link and portal removal also need US3.

### Tests for User Story 6

- [X] T125 [P] [US6] Add fixtures `requester_cc_colleague.eml`, `cc_desk_addresses.eml`, `cc_over_limit.eml` and `agent_cc_colleague.eml` in `plugins/support-desk/spec/fixtures/emails/`
- [X] T126 [P] [US6] Write the receiver end-to-end spec for US6 scenarios 1–4 and 6 (CC added as `email_cc`; desk, other-desk, reply and notification addresses skipped; `maximum_staged_users_per_email` respected; agent not added but colleague added) in `plugins/support-desk/spec/integration/email/participants_spec.rb`, and add the US6-2 case (stranger with a subject reference adds nobody) to `plugins/support-desk/spec/integration/security/d1_subject_reference_spec.rb`
- [X] T127 [P] [US6] Write the welcome mail spec (exactly one per addition, public posts oldest first, attachments as `/support/attachments` links, sign-in link, no note text, author or count; re-adding sends a new welcome) in `plugins/support-desk/spec/mailers/support_desk/welcome_mail_spec.rb`
- [X] T128 [P] [US6] Write request specs for agent `POST`/`DELETE /support-desk/tickets/:id/participants` and requester-only portal `DELETE /support/tickets/:reference/participants/:user_id` (immediate loss of portal access, timeline entry) in `plugins/support-desk/spec/requests/support_desk/participants_spec.rb`

### Implementation for User Story 6

- [X] T129 [US6] Implement `SupportDesk::Inbound::ParticipantCollector` in `plugins/support-desk/lib/support_desk/inbound/participant_collector.rb`. It runs only for `:headers`/`:subject` matches from the requester, an active participant or an authenticated agent. It applies the candidate exclusions in contracts/inbound-email.md §Participant collection, stages users with `context.receiver.find_or_create_user`, honours the staged-user limit, and adds participants through `Participant::Add` with data-model.md Participant.added_via set to `email_cc` or `email_from`.
- [X] T130 [US6] Call `ParticipantCollector` from the customer branch and the authenticated-agent branch of `plugins/support-desk/lib/support_desk/inbound/target_resolver.rb`, never for auto-generated mail, bounces or mention-only mail (FR-017, FR-011)
- [X] T131 [US6] Add the `welcome` message (body built from `VisiblePosts.for_customer`, attachment links, a fresh PortalToken sign-in link) to `plugins/support-desk/app/mailers/support_desk/ticket_mailer.rb`, and add `Jobs::SupportDesk::SendParticipantWelcome`, enqueued from a `:support_desk_participant_added` handler in `plugins/support-desk/plugin.rb`, in `plugins/support-desk/app/jobs/regular/support_desk/send_participant_welcome.rb`
- [X] T132 [US6] Add the `participants` create and destroy actions (through `Participant::Add` with `added_via: agent`, and `Participant::Remove`) to `plugins/support-desk/app/controllers/support_desk/tickets_controller.rb`, with routes in `plugins/support-desk/config/routes.rb`
- [X] T133 [US6] Implement the `SupportDesk::Portal::RemoveParticipant` service (requester only) in `plugins/support-desk/app/services/support_desk/portal/remove_participant.rb`, add a `participants#destroy` action to `plugins/support-desk/app/controllers/support_desk/portal/tickets_controller.rb`, and add the remove buttons (form POST with `_method=delete` and an authenticity token) to the portal ticket view in `plugins/support-desk/app/views/support_desk/portal/`
- [X] T134 [US6] Add participant add and remove controls to the ticket panel in `plugins/support-desk/assets/javascripts/discourse/components/ticket-participants.gjs`, used by `plugins/support-desk/assets/javascripts/discourse/components/ticket-panel.gjs`
- [X] T135 [US6] Add the welcome mail and participant UI strings to `plugins/support-desk/config/locales/server.en.yml` and `plugins/support-desk/config/locales/client.en.yml`

**Checkpoint**: Participants are managed by email, by agents and in the portal.

---

## Phase 9: User Story 7 - Solved email with customer transcript and satisfaction rating (Priority: P2)

**Goal**: Every transition to Solved sends one email per recipient with the customer-audience PDF and Good/Bad rating links that need a confirmation step (D-4).

**Independent Test**: Solve a ticket with 4 public replies and 2 notes. The PDF contains exactly the 4 replies. Opening the rating link records nothing, and confirming records the rating. Solve again and the latest rating wins.

**Depends on**: The renderer from US2 (T059). The rating pages use the portal base controller from US3.

### Tests for User Story 7

- [X] T136 [P] [US7] Write the D-4 security spec (`pdf-reader` text of the solved attachment has the 4 public replies and none of the 2 notes' text or authors; the agent export has all 6) in `plugins/support-desk/spec/integration/security/d4_customer_transcript_spec.rb`
- [X] T137 [P] [US7] Write solved mail and job specs (fired by every route: agent, command, macro, SLA system actor and portal; one mail per requester and active participant; `<reference>-transcript.pdf` attached; the reply is included when the macro solves; a new mail on each re-solve) in `plugins/support-desk/spec/jobs/support_desk/send_solved_email_spec.rb`
- [X] T138 [P] [US7] Write rating request specs (GET records nothing and shows no ticket content; POST records; the token is per recipient and per solve; it grants no portal session; an expired or invalid token returns 410; a later rating replaces the earlier one) in `plugins/support-desk/spec/requests/portal/ratings_spec.rb`

### Implementation for User Story 7

- [X] T139 [P] [US7] Create the `support_desk_rating_tokens` table per data-model.md RatingToken.token_hash (unique), RatingToken.ticket_id, RatingToken.user_id, RatingToken.solve_number, RatingToken.expires_at and RatingToken.used_at in `plugins/support-desk/db/migrate/20261212000011_create_support_desk_rating_tokens.rb`
- [X] T140 [P] [US7] Create the `support_desk_ratings` table per data-model.md Rating.ticket_id, Rating.user_id, Rating.solve_number, Rating.score, Rating.comment and Rating.agent_id, with the unique index on `(ticket_id, solve_number, user_id)`, in `plugins/support-desk/db/migrate/20261212000012_create_support_desk_ratings.rb`
- [X] T141 [P] [US7] Create `SupportDesk::RatingToken` with `issue!(ticket, user)` (stores only data-model.md RatingToken.token_hash, uses Ticket.solve_count for RatingToken.solve_number, sets RatingToken.expires_at) and `find_valid(raw)` in `plugins/support-desk/app/models/support_desk/rating_token.rb`
- [X] T142 [P] [US7] Create `SupportDesk::Rating` with the data-model.md Rating.score enum and the Rating.comment length validation in `plugins/support-desk/app/models/support_desk/rating.rb`
- [X] T143 [US7] Add the `solved` message ("Your request SD-n has been solved", Good/Bad buttons linking to `/support/rate/:token?score=…`, an attachment from `TranscriptRenderer(audience: :customer)`) to `plugins/support-desk/app/mailers/support_desk/ticket_mailer.rb`. The mailer must never reference `SupportDesk::Note`.
- [X] T144 [US7] Implement `Jobs::SupportDesk::SendSolvedEmail` (one mail and one RatingToken per requester and active participant) in `plugins/support-desk/app/jobs/regular/support_desk/send_solved_email.rb`, enqueued from a `:support_desk_ticket_solved` handler in `plugins/support-desk/plugin.rb`
- [X] T145 [US7] Implement the `SupportDesk::Rating::Record` service (upsert on the unique key, set data-model.md Rating.agent_id to the assignee at solve time, update Ticket.rating and Ticket.rating_comment to the latest values, a `rated` TicketEvent) in `plugins/support-desk/app/services/support_desk/rating/record.rb`
- [X] T146 [US7] Implement `SupportDesk::Portal::RatingsController` (GET confirmation form, POST record and "Thanks", no session) in `plugins/support-desk/app/controllers/support_desk/portal/ratings_controller.rb`, with views in `plugins/support-desk/app/views/support_desk/portal/ratings/` and routes in `plugins/support-desk/config/routes.rb`
- [X] T147 [US7] Implement `GET /support-desk/desks/:slug/csat` (leads see every agent, agents see only their own) in `plugins/support-desk/app/controllers/support_desk/desks_controller.rb`, and a CSAT summary component in `plugins/support-desk/assets/javascripts/discourse/components/desk-csat.gjs` shown on the desk queue page
- [X] T148 [US7] Add the solved mail, rating page and CSAT strings to `plugins/support-desk/config/locales/server.en.yml` and `plugins/support-desk/config/locales/client.en.yml`

**Checkpoint**: The solve flow, the customer transcript and CSAT are complete.

---

## Phase 10: User Story 8 - Trusted file links are fetched and attached (Priority: P3)

**Goal**: Links on trusted hosts in requester or participant mail are downloaded through the SSRF-safe path (every hop validated) and attached to the post. Leads cannot open internal-network access (D-6).

**Independent Test**: Process `requester_trusted_link.eml` with WebMock and check that the upload is attached to that post, owned by the sender, with the link kept. A trusted host that resolves to `10.0.0.5` makes no request, and a public host that redirects to `127.0.0.1` is refused.

**Depends on**: US1 (attached posts). The settings warning surface is completed in US9.

### Tests for User Story 8

- [X] T149 [P] [US8] Add fixture `requester_trusted_link.eml` in `plugins/support-desk/spec/fixtures/emails/`
- [X] T150 [P] [US8] Write the D-6 security spec in `plugins/support-desk/spec/integration/security/d6_linked_files_spec.rb`: a lead-added host that resolves to a private address gets no request (stubbed DNS, WebMock sees nothing), a note is added, and a settings warning is shown; with the host in `allowed_internal_hosts` the fetch succeeds; a public trusted host that redirects to `127.0.0.1` is refused; trusted hosts never change `allowed_internal_hosts`.
- [X] T151 [P] [US8] Write `LinkFetcher` specs (exact host match, Dropbox and Google Drive normalisation, extension check against `authorized_extensions`, 250 MB cap, HTML landing page rejected) in `plugins/support-desk/spec/lib/support_desk/link_fetcher_spec.rb`
- [X] T152 [P] [US8] Write `FetchLinkedFile` job specs (attached and owned by the sender, link kept; agent and auto-generated posts skipped; untrusted hosts skipped; transient failures retried after 5 and 30 minutes with a final note; permanent failures not retried; the same link in one post fetched once) in `plugins/support-desk/spec/jobs/support_desk/fetch_linked_file_spec.rb`

### Implementation for User Story 8

- [X] T153 [P] [US8] Create the `support_desk_file_fetches` table per data-model.md FileFetch.ticket_id, FileFetch.post_id, FileFetch.url, FileFetch.status, FileFetch.attempts, FileFetch.last_error and FileFetch.upload_id, with the unique index on `(post_id, md5(url))`, in `plugins/support-desk/db/migrate/20261212000013_create_support_desk_file_fetches.rb`
- [X] T154 [P] [US8] Create `SupportDesk::FileFetch` with the data-model.md FileFetch.status enum in `plugins/support-desk/app/models/support_desk/file_fetch.rb`
- [X] T155 [P] [US8] Implement `SupportDesk::LinkFetcher` in `plugins/support-desk/lib/support_desk/link_fetcher.rb`. It extracts links from `post.cooked` that match data-model.md Desk.trusted_file_hosts exactly, normalises share links, and downloads with `FileHelper.download(…, max_file_size: SiteSetting.support_desk_linked_file_max_mb.megabytes, follow_redirect: true, validate_uri: true)`. It checks the extension before `UploadCreator(skip_validations: true, for_private_message: true)` and classifies failures as transient or permanent (research R-11). It never passes trusted hosts to `allowed_internal_hosts`.
- [X] T156 [P] [US8] Implement `SupportDesk::TrustedHostInspector.needs_admin_approval?(host)` with `FinalDestination::SSRFDetector.lookup_and_filter_ips` and `allowed_internal_hosts` in `plugins/support-desk/lib/support_desk/trusted_host_inspector.rb` (FR-035)
- [X] T157 [US8] Implement `Jobs::SupportDesk::FetchLinkedFile` in `plugins/support-desk/app/jobs/regular/support_desk/fetch_linked_file.rb`. It records data-model.md FileFetch.status, FileFetch.attempts and FileFetch.last_error, appends the upload markdown through `PostRevisor` as a system edit, writes a `file_attached` TicketEvent, adds one system Note per failure, and retries after 5 and then 30 minutes for transient failures only.
- [X] T158 [US8] Enqueue `FetchLinkedFile` from `plugins/support-desk/app/services/support_desk/ticket/record_public_post.rb` for posts by the requester or an active participant only (not agents, not auto-generated or bounce mail), including portal replies
- [X] T159 [US8] Show fetched files in the ticket panel in `plugins/support-desk/assets/javascripts/discourse/components/ticket-linked-files.gjs`, and add the failure note strings to `plugins/support-desk/config/locales/server.en.yml`

**Checkpoint**: Trusted links are attached safely.

---

## Phase 11: User Story 9 - Desk setup, lead settings, bulk conversion and SLA rules (Priority: P3)

**Goal**: Admin desk creation and group management, lead settings with history, bulk conversion with consecutive references, SLA rules that apply macros once per qualifying period, and auto-close.

**Independent Test**: As an admin, create a desk. As a lead, change each setting and check the history, convert 50 conversations and check that the references are consecutive, try to change the prefix and check it is refused, and add a Pending-5-days rule and check it is applied once. A plain agent gets 403.

**Depends on**: US5 (`Macro::Apply` with the system actor) for SLA rules. US8 (`TrustedHostInspector`) for the trusted-host warnings.

### Tests for User Story 9

- [X] T160 [P] [US9] Write service specs for `Desk::UpdateSettings` (a `settings_changed` event per field with old and new values, prefix refused once there are tickets, agent refused), `Desk::UpdateGroups` (staff log, lead `topic_allowed_groups` re-sync) and admin `Desk::Create` edge cases (no incoming email, second desk on a group) in `plugins/support-desk/spec/services/support_desk/desk/`
- [X] T161 [P] [US9] Write the `Ticket::ConvertConversations` spec (50 PMs get consecutive references in creation order; topics of other groups and topics that are already tickets are refused; more than 50 runs as a job and returns 202) in `plugins/support-desk/spec/services/support_desk/ticket/convert_conversations_spec.rb`
- [X] T162 [P] [US9] Write `EvaluateSlaRules` job specs (applies within the cycle, at most once per qualifying period across runs, a new period after a status change applies again, disabled rules skipped, a deleted macro disables the rule with a reason) and `AutoCloseSolved` specs in `plugins/support-desk/spec/jobs/support_desk/`
- [X] T163 [P] [US9] Write request specs for the admin desk endpoints, desk settings and history (lead 200, agent 403), SLA rules CRUD and conversions in `plugins/support-desk/spec/requests/support_desk/desk_settings_spec.rb`
- [X] T164 [P] [US9] Write admin and lead system specs (create a desk at `/admin/plugins/support-desk`, edit settings at `/desk/:slug/settings`) in `plugins/support-desk/spec/system/desk_setup_spec.rb`

### Implementation for User Story 9

- [X] T165 [P] [US9] Create the `support_desk_sla_rules` table per data-model.md SlaRule.desk_id, SlaRule.status, SlaRule.duration_minutes, SlaRule.macro_id, SlaRule.enabled and SlaRule.disabled_reason in `plugins/support-desk/db/migrate/20261212000014_create_support_desk_sla_rules.rb`
- [X] T166 [P] [US9] Create the `support_desk_sla_rule_applications` table per data-model.md SlaRuleApplication.sla_rule_id, SlaRuleApplication.ticket_id and SlaRuleApplication.status_changed_at, with the unique index on all three, in `plugins/support-desk/db/migrate/20261212000015_create_support_desk_sla_rule_applications.rb`
- [X] T167 [P] [US9] Create `SupportDesk::SlaRule`, validating data-model.md SlaRule.status (allowed subset) and SlaRule.duration_minutes (range) with a macro of the same desk for SlaRule.macro_id, in `plugins/support-desk/app/models/support_desk/sla_rule.rb`
- [X] T168 [P] [US9] Create `SupportDesk::SlaRuleApplication` in `plugins/support-desk/app/models/support_desk/sla_rule_application.rb`
- [X] T169 [US9] Implement the `SupportDesk::Desk::UpdateSettings` service in `plugins/support-desk/app/services/support_desk/desk/update_settings.rb`. Its policy is `can_lead_desk?`. It updates data-model.md Desk.prefix (refused once Desk.last_ticket_number > 0), Desk.sla_first_response_minutes, Desk.sla_next_response_minutes, Desk.reopen_window_days, Desk.auto_close_days, Desk.portal_title, Desk.portal_logo_upload_id (through `UploadReference`) and Desk.trusted_file_hosts. It writes one desk-level `settings_changed` TicketEvent per changed field and returns `trusted_host_warnings` from `TrustedHostInspector`.
- [X] T170 [US9] Implement the `SupportDesk::Desk::UpdateGroups` service (admin only, staff log `support_desk_groups_changed`, updates `assign_allowed_on_groups`) in `plugins/support-desk/app/services/support_desk/desk/update_groups.rb`, plus `Jobs::SupportDesk::SyncLeadGroupAccess` (re-syncs the lead `topic_allowed_groups` on desk tickets, R-15) in `plugins/support-desk/app/jobs/regular/support_desk/sync_lead_group_access.rb`
- [X] T171 [US9] Implement the `SupportDesk::Ticket::ConvertConversations` service (policy `can_lead_desk?`; each topic is a PM of the desk group with no ticket; numbers reserved with `allocate_numbers!(n)` in `topics.created_at, topics.id` order; `converted` TicketEvents) in `plugins/support-desk/app/services/support_desk/ticket/convert_conversations.rb`, and `Jobs::SupportDesk::ConvertConversations` for more than 50 topics in `plugins/support-desk/app/jobs/regular/support_desk/convert_conversations.rb`
- [X] T172 [US9] Implement the `SupportDesk::SlaRule::Create/Update/Destroy` services in `plugins/support-desk/app/services/support_desk/sla_rule/`, and a `:support_desk_macro_destroyed` handler in `plugins/support-desk/plugin.rb` that sets data-model.md SlaRule.enabled to false and SlaRule.disabled_reason to `macro_deleted`
- [X] T173 [US9] Implement `Jobs::SupportDesk::EvaluateSlaRules` (`every 10.minutes`, returns early when disabled, batches of 500, `INSERT … ON CONFLICT DO NOTHING` into SlaRuleApplication, then `Macro::Apply` with `Actor::System(desk, sla_rule)` only when the insert succeeded) in `plugins/support-desk/app/jobs/scheduled/support_desk/evaluate_sla_rules.rb` (research R-18)
- [X] T174 [P] [US9] Implement the hourly `Jobs::SupportDesk::AutoCloseSolved` (closes Solved tickets older than data-model.md Desk.auto_close_days through the `Ticket::Update` close path, with a system actor) in `plugins/support-desk/app/jobs/scheduled/support_desk/auto_close_solved.rb`
- [X] T175 [P] [US9] Implement `Jobs::SupportDesk::RefreshSlaDue` (recomputes `sla_due_at` for open tickets of desks whose SLA targets changed, in batches) in `plugins/support-desk/app/jobs/regular/support_desk/refresh_sla_due.rb` (enqueued, so it is a regular job)
- [X] T176 [US9] Implement `SupportDesk::Admin::DesksController` (index, create through `Desk::Create`, `groups` through `Desk::UpdateGroups`) in `plugins/support-desk/app/controllers/support_desk/admin/desks_controller.rb`, and register `add_admin_route` in `plugins/support-desk/plugin.rb` and the routes in `plugins/support-desk/config/routes.rb`
- [X] T177 [US9] Add `update` and `history` to `plugins/support-desk/app/controllers/support_desk/desks_controller.rb`, and implement `SupportDesk::SlaRulesController` and `SupportDesk::ConversionsController` (202 with `job_id` or 200 with `converted`) in `plugins/support-desk/app/controllers/support_desk/`
- [X] T178 [US9] Build the admin UI (DPageHeader, a FormKit desk form with group pickers and prefix, a desk list, grantable-group approval) in `plugins/support-desk/admin/assets/javascripts/discourse/` (use the `discourse-admin-ui` skill)
- [X] T179 [US9] Build `/desk/:slug/settings` with FormKit components in `plugins/support-desk/assets/javascripts/discourse/components/desk-settings/`. It covers the prefix (locked once there are tickets), SLA targets, reopen and auto-close periods, portal branding, trusted hosts with internal-host warnings, enabling grantable groups, SLA rules with disabled-rule warnings, conversion, history, and a warning when `email_in_authserv_id` is blank (R-2).
- [X] T180 [P] [US9] Write QUnit tests for the desk settings forms in `plugins/support-desk/test/javascripts/components/desk-settings-test.gjs`
- [X] T181 [US9] Add the admin, settings, SLA rule and conversion strings to `plugins/support-desk/config/locales/client.en.yml` and `plugins/support-desk/config/locales/server.en.yml`, including the staff action log labels

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Workflow events, cross-cutting security guarantees, disable behaviour and final validation

- [X] T182 [P] Implement the workflow trigger nodes `trigger:support_desk_ticket_created`, `_status_changed`, `_assigned`, `_solved`, `_participant_added` and `_participant_removed` in `plugins/support-desk/lib/discourse_workflows/nodes/ticket_*/v1.rb` (output contracts in contracts/events.md, no note content), registered only `if respond_to?(:register_discourse_workflows_node)` in `plugins/support-desk/plugin.rb`, with node specs in `plugins/support-desk/spec/lib/discourse_workflows/nodes/` (use the `discourse-workflow-nodes` skill) (FR-052)
- [X] T183 [P] Write the SC-006 cross-channel spec in `plugins/support-desk/spec/integration/security/sc006_internal_notes_spec.rb`. For a ticket with notes, check that every plugin mail (ack, welcome, solved, sign-in), core reply notifications, portal HTML and JSON, and the customer PDF contain no note text, author or count. Also scan the source of `ticket_mailer.rb`, the portal presenters and `visible_posts.rb` and check that none reference `SupportDesk::Note`.
- [X] T184 [P] Write the SC-007 spec (no macro, email command or download grants a group, performs an action or reaches an address the trigger is not authorised for, across agent, former agent, forged sender and SLA actor) in `plugins/support-desk/spec/integration/security/sc007_authorization_spec.rb`
- [X] T185 [P] Write the FR-051 disable spec (with `support_desk_enabled = false`, `new_ticket.eml` becomes a plain group PM with no ticket row and an unchanged subject; `/support/my` and `/api/support-desk/tickets` return 404; scheduled jobs do nothing; no events fire) in `plugins/support-desk/spec/integration/disabled_plugin_spec.rb`
- [X] T186 Review every new string in `plugins/support-desk/config/locales/client.en.yml` and `plugins/support-desk/config/locales/server.en.yml` for sentence case and placeholders (FR-053)
- [X] T187 Update `plugins/support-desk/README.md` with the final settings, API key scopes and the known limitations from research (notes appear in the timeline only; CJK fonts)
- [X] T188 Run `bin/lint --fix` on all changed files (`plugins/support-desk/`, `lib/email/receiver.rb`, `lib/email/receiver/group_post_target.rb`, `spec/lib/email/receiver_spec.rb`, `Gemfile`) and fix any remaining offences
- [X] T189 Run the automated and manual validation in `specs/001-support-desk/quickstart.md` (core hook with and without plugins, full plugin suite, security suite 100% green, QUnit, smoke scenarios 1–9, performance and disable checks)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories. The core hook (T008–T011) can proceed in parallel with the plugin tables and models (T012–T024).
- **User stories (Phases 3–11)**: All depend on Foundational. The dependencies between stories are listed below.
- **Polish (Phase 12)**: Depends on the stories being shipped. T183–T185 need US1, US2, US3 and US7 at minimum.

### User Story Dependencies

| Story | Priority | Hard dependencies | Soft or integration points |
|---|---|---|---|
| US1 Tickets and threading | P1 | Foundational | — |
| US2 Agent work and notes | P1 | Foundational | Reply email subject comes from the Phase 2 decorator; testing is easier with US1 email tickets, but fabricated tickets work |
| US3 Portal | P1 | Foundational | — |
| US4 Email commands | P2 | US1 (resolver), US2 (`Ticket::Assign`) | `#macro` added by US5 |
| US5 Macros | P2 | US2 (assign, API controllers) | `#macro` email (T120) needs US4; SLA path finished by US9 |
| US6 CC participants | P2 | US1 (resolver) | Welcome sign-in link and portal removal need US3 |
| US7 Solved email and CSAT | P2 | US2 (`TranscriptRenderer`), US3 (portal base controller for rating pages) | Triggered through `:support_desk_ticket_solved` from any route |
| US8 Linked files | P3 | US1 (attached posts) | Settings warnings shown by US9 |
| US9 Setup and SLA rules | P3 | US5 (`Macro::Apply` system actor) | `TrustedHostInspector` from US8 |

Completion order (priority order respecting dependencies): **US1 → US2 → US3 → US4 → US5 → US6 → US7 → US8 → US9 → Polish**

### Within Each User Story

- Write the tests first and make sure they fail before implementing
- Migrations → models → lib helpers → services → controllers and jobs → UI → locales
- Services are written with `.skills/discourse-service-authoring`. Controllers stay thin.

### Parallel Opportunities

- Phase 1: T002–T007 run in parallel after T001.
- Phase 2: all migrations (T012–T017) in parallel; all models (T018–T023) in parallel; T025–T027, T031, T032 and T035 in parallel; the three spec tasks (T036–T038) in parallel.
- After Phase 2: US1 and US3 can run fully in parallel, and US2 can start at once using fabricated tickets.
- After US1 and US2: US4, US5 (except T120), US6 and US8 can proceed in parallel. After US3, so can US7.
- Within each story, every task marked [P] (test files, migrations, models, independent lib files, frontend components) can run together.

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "T039 Add US1 email fixtures in plugins/support-desk/spec/fixtures/emails/"
Task: "T040 ReferenceMatcher specs in plugins/support-desk/spec/lib/support_desk/inbound/reference_matcher_spec.rb"
Task: "T041 Receiver end-to-end spec in plugins/support-desk/spec/integration/email/ticket_threading_spec.rb"
Task: "T042 D-1 security spec in plugins/support-desk/spec/integration/security/d1_subject_reference_spec.rb"

# Independent building blocks, together:
Task: "T043 ReferenceMatcher in plugins/support-desk/lib/support_desk/inbound/reference_matcher.rb"
Task: "T044 SenderClassifier in plugins/support-desk/lib/support_desk/inbound/sender_classifier.rb"
Task: "T045 Ticket::Reopen in plugins/support-desk/app/services/support_desk/ticket/reopen.rb"
Task: "T051 Reference search in plugins/support-desk/lib/support_desk/search.rb"
```

## Parallel Example: User Story 3

```bash
Task: "T080 portal tokens migration"
Task: "T081 portal sessions migration"
Task: "T082 PortalToken model"
Task: "T083 PortalSession model"
Task: "T085 Portal::Access in plugins/support-desk/lib/support_desk/portal/access.rb"
Task: "T094 Portal SCSS in plugins/support-desk/assets/stylesheets/support-desk-portal.scss"
```

## Parallel Example: User Story 5

```bash
Task: "T110 macros migration"
Task: "T111 grantable groups migration"
Task: "T112 Macro model"
Task: "T113 GrantableGroup model"
Task: "T114 PlaceholderRenderer in plugins/support-desk/lib/support_desk/placeholder_renderer.rb"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational, including the core hook, which goes to core review early).
2. Complete Phase 3 (US1).
3. **Stop and validate**: run `LOAD_PLUGINS=1 bin/rspec plugins/support-desk/spec/integration/email plugins/support-desk/spec/integration/security/d1_subject_reference_spec.rb` and quickstart scenario 1.
4. The MVP fixes quotable references and duplicate tickets (G1, SC-001). Agents work tickets in the existing group inbox UI until US2 lands.

### Incremental Delivery

1. Setup + Foundational → foundation ready (core hook reviewed).
2. US1 → email tickets (MVP).
3. US2 → agent panel, notes, API. US3 → portal. **P1 complete: beta candidate.**
4. US4 → email commands. US5 → macros. US6 → CC participants. US7 → solved email and CSAT. **P2 complete.**
5. US8 → linked files. US9 → setup UI, conversion and SLA rules. **P3 complete: GA candidate.**
6. Polish → workflow nodes, cross-cutting security suite, lint and quickstart.

### Parallel Team Strategy

1. The team completes Setup and Foundational together. One developer owns the core hook (T008–T011) and its core review.
2. Then: Developer A takes US1 → US4 → US6 (the email pipeline). Developer B takes US2 → US5 → US9 (the agent tools). Developer C takes US3 → US7 → US8 (the customer-facing side).

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- The [Story] label maps each task to a user story for traceability
- Each security deviation D-1…D-6 has a dedicated spec in `plugins/support-desk/spec/integration/security/` (T042, T107, T074, T136, T100, T150), and SC-006/SC-007 are covered by T183 and T184
- If the JSON:API Kit cannot do something a task needs, stop and coordinate with `@discourse/dev-xp`. Do not change `lib/json_api_kit` (CLAUDE.md).
- Core code (T008–T011) must not name the plugin in code or comments
- Commit after each task or logical group, and stop at any checkpoint to validate the story on its own

## Implementation notes

Decisions taken during `/speckit-implement` where the plan left a choice open or the codebase forced a change:

- **No database foreign keys**: the plugin tables use indexed id columns without FK constraints, as other bundled plugins do. Soft deletion and cleanup jobs keep rows consistent.
- **Held agent mail is staff-reviewable only**: core reviewables cannot be scoped to a group (the `reviewable_by_group_id` column is ignored), so unauthenticated agent mail goes to the staff review queue with the ticket topic set. D-1 and D-5 specs assert this.
- **JSON:API Kit gaps, with no Kit changes**. These should be raised with `@discourse/dev-xp`:
  - Filter blocks do not receive the guardian, so the controller rewrites `filter[assignee]=me` to the caller's username.
  - Relationships must be real associations, so the computed assignee is exposed as the `assigneeId`, `assigneeUsername` and `assigneeAvatarTemplate` attributes.
  - Documents cannot carry top-level `meta`, and an action cannot accept another resource type. The macro-applications endpoint therefore merges `meta.skippedActions` into the rendered document and parses its own body.
- **Event payloads**: every DiscourseEvent passes the actor as `acting_user:`, following the workflow-nodes convention. Workflow trigger names follow contracts/events.md (`trigger:support_desk_participant_added`/`_removed`).
- **CC on new tickets**: addresses CC'd on a new ticket become participants through `Participant::Add`, which also sends the welcome mail.
- **Forwarded mail**: when the plain-text part starts with a forward marker, commands in it are ignored.
- **Linked files**:
  - A redirect to an internal address is refused by `FinalDestination` and recorded as a transient `download_failed`.
  - HTML landing pages are refused permanently even when the URL ends in an allowed extension.
- **Portal**:
  - The portal stylesheet is plain CSS under `public/`, linked only by the portal layout, so it is not bundled into forum CSS.
  - Errors travel as an allowlisted `?error=` value, so the portal never writes the forum session.
  - Portal replies are limited to 20 per hour per user.
- **Ratings**:
  - A rating token may be reused until it expires, and the latest answer wins.
  - The cleanup job also removes rating tokens a week after they expire.
- **Macros and SLA rules**:
  - The macro lookup method is `Macro.lookup(name)`.
  - SLA-rule replies are posted by the system user, with `{{agent.name}}` set to the desk name.
  - A rule whose macro is deleted is disabled and cannot be re-enabled until it points at another macro.
- **Locales**: the server strings written in parallel were merged into `server.en.yml`. "Private message" was replaced with "personal message" to satisfy i18n lint.
- **Lint**: `bin/lint` treats an untracked plugin as external, so the repo-root `stree`, `rubocop`, `prettier`, `eslint`, `stylelint` and `script/i18n_lint.rb` were run directly on the plugin.
- **Known limitations**, also documented in the plugin README:
  - Notes appear in the timeline and the agent transcript only.
  - Transcript fonts have no CJK glyphs.
  - The `allow_unknown_sender_topic_replies` setting referenced by FR-010 does not exist in this core, so D-1 is checked with staged and registered strangers.

---

description: "Task list for the Support Desk feature"
---

# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec requires a dedicated abuse suite before beta (SC-008) and zero-leak verification "in testing" (SC-006, SC-007, SC-010); plan.md names three gating suites (`abuse/`, `leakage/`, `macro_parity/`) plus core specs for C1 and C2 (research R26). Within each story the test tasks come first and must fail before the implementation tasks start.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Plugin**: everything under `plugins/discourse-support-desk/` (Rails engine `DiscourseSupportDesk`, Ember code in `assets/javascripts/discourse/`, admin pages in `admin/assets/javascripts/discourse/`, specs in `spec/`, QUnit in `test/javascripts/`).
- **Core**: only `lib/email/receiver.rb`, `lib/final_destination/ssrf_detector.rb`, their specs, `Gemfile` and `Gemfile.lock` (changes C1–C3 in `contracts/core-extension-points.md`). No other core file is edited by any task.
- **Migrations**: `plugins/discourse-support-desk/db/migrate/<timestamp>_<name>.rb`; `<timestamp>` is generated when the task is done.
- **Shared files**: `plugin.rb`, `config/routes.rb` and `config/locales/{server,client}.en.yml` are edited only by the "Wire" task of each phase (and the setup tasks). Tasks marked [P] never touch them; they list the strings, routes and hooks they need in their own files and the phase's Wire task registers them.
- **Field constraints**: `data-model.md` is the only source for column types, nullability, lengths, enum values, defaults, uniqueness and indexes. Tasks cite it as `data-model.md` + `Entity.field` and do not repeat the rule.

## Rules that apply to every task

- Repository skills (`CLAUDE.md`): `.skills/discourse-migration` before any migration; `.skills/discourse-service-authoring` for every `Service::Base` class; `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests` for tests; `.skills/discourse-frontend-conventions` for `.gjs`/`.js`; `.skills/discourse-site-settings` for settings; `.skills/discourse-admin-ui` for admin pages.
- Every route, event handler, modifier and job returns early (404 for routes) when `support_desk_enabled` is off (FR-001, research R1).
- **Out of bounds**: no task changes the JSON:API Kit (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/api_changes/` and the other paths in the **JSON:API Kit** section of `CODEOWNERS`) or the service framework (`lib/service.rb`, `lib/service/`). The plan needs neither (gate G1, research R21). If a task turns out to need one, stop that task, tell the engineer what is missing, and ask them to contact `@discourse/dev-xp` to coordinate with the owner; do not make the change.
- Core code (C1, C2) never names this plugin (gate G8).
- Notes are never read from customer-facing code: portal controllers and views, `TicketMailer`, `PortalMailer`, the `:customer` transcript branch and lifecycle payloads contain no reference to `DiscourseSupportDesk::Note` (gate G10).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the empty, disabled plugin so that everything after it has a place to live

- [X] T001 Create the plugin skeleton modelled on `plugins/discourse-solved`: `plugins/discourse-support-desk/plugin.rb` (metadata, `enabled_site_setting :support_desk_enabled`, engine require, empty `after_initialize`), `plugins/discourse-support-desk/about.json`, `plugins/discourse-support-desk/package.json`, `plugins/discourse-support-desk/tsconfig.json` and `plugins/discourse-support-desk/lib/discourse_support_desk/engine.rb` (isolated engine, `PLUGIN_NAME`)
- [X] T002 [P] Add the six site settings from the "Site settings" table of `data-model.md` (names and defaults as listed there; `support_desk_enabled` is the only client-exposed one) to `plugins/discourse-support-desk/config/settings.yml`, with their descriptions in `plugins/discourse-support-desk/config/locales/server.en.yml`
- [X] T003 [P] Create `plugins/discourse-support-desk/config/routes.rb` (engine mounted at `/support-desk`, admin namespace at `/admin/plugins/discourse-support-desk`, no routes yet) and `plugins/discourse-support-desk/config/locales/client.en.yml` with the empty `support_desk` key tree
- [X] T004 [P] Create spec scaffolding: `plugins/discourse-support-desk/spec/plugin_helper.rb`, empty `plugins/discourse-support-desk/spec/fabricators/support_desk_fabricator.rb`, the directories `spec/{models,services,requests,jobs,lib,system,abuse,leakage,macro_parity}` and `plugins/discourse-support-desk/spec/support/inbound_email_helper.rb` (builds raw mails with chosen From/To/CC, subject, threading headers, `Authentication-Results`, `Auto-Submitted`, and feeds them to `Email::Receiver`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The three core changes, the desk and ticket records, reference allocation, permissions, and the minimum of US9 (an admin can create a desk) that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core changes (contracts/core-extension-points.md)

- [X] T005 [P] Write core specs for C1 in `spec/lib/email/receiver_spec.rb`: behaviour unchanged with nothing registered; each of the three extension points receives the documented arguments; the "handled" marker creates no post and enqueues no notification jobs but links the incoming email; the other-address opt-out adds nobody; an exception in an extension rejects and logs the email; the read-only facts (authentication verdict, From substitution, matched destination and reply-key user, auto-generated/bounce) are exposed
- [X] T006 [P] Write core specs for C2 in `spec/lib/final_destination/ssrf_detector_spec.rb` covering every invariant of contract C2: allowed host + private address kept; same address under another hostname refused; loopback, link-local/metadata, unspecified and `blocked_ip_blocks` refused even when allowed; allowance gone after the block and after an exception; no cross-thread leak; nesting; the block reports whether the allowance was used
- [X] T007 Implement C1 in `lib/email/receiver.rb`: the group-target-post, before-post-creation and other-address extension points through `DiscoursePluginRegistry.apply_modifier`, and the public read-only readers, exactly as contract C1 specifies; generic names, no behaviour change when nothing is registered
- [X] T008 [P] Implement C2 in `lib/final_destination/ssrf_detector.rb`: thread-scoped `with_private_host_allowance(hostnames)` following the `FinalDestination.with_url_policy` pattern, evaluated in `lookup_and_filter_ips` per contract C2
- [X] T009 [P] Implement C3: add `gem "prawn", require: false` next to `pdf-reader` in `Gemfile` and update `Gemfile.lock` with `bundle install`; record the licence check result (Ruby licence / GPL vs. project GPLv2) in the commit message

### Records

- [X] T010 [P] Create the `support_desk_desks` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_desks.rb` and the model `plugins/discourse-support-desk/app/models/discourse_support_desk/desk.rb`, with columns, defaults, unique indexes and validations taken from `data-model.md` for `Desk.agent_group_id`, `Desk.lead_group_id`, `Desk.prefix`, `Desk.slug`, `Desk.last_ticket_number`, `Desk.sla_policy`, `Desk.reopen_window_days`, `Desk.portal_title`, `Desk.portal_logo_upload_id`, `Desk.trusted_file_hosts`, `Desk.grantable_group_ids` and `Desk.accepting_mail`; include `agent?(user)`, `lead?(user)` (current group membership, no caching) and the constants listing admin-only and lead-editable attributes from the same section
- [X] T011 [P] Create the `support_desk_tickets` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_tickets.rb` and the model `plugins/discourse-support-desk/app/models/discourse_support_desk/ticket.rb`, with columns, enums, indexes and validations taken from `data-model.md` for `Ticket.desk_id`, `Ticket.number`, `Ticket.topic_id`, `Ticket.requester_id`, `Ticket.status`, `Ticket.priority`, `Ticket.assignee_id`, `Ticket.status_changed_at`, `Ticket.first_response_due_at`, `Ticket.resolution_due_at`, `Ticket.first_responded_at`, `Ticket.sla_paused_at`, `Ticket.solved_at`, `Ticket.closed_at`, `Ticket.satisfaction_rating`, `Ticket.satisfaction_comment`, `Ticket.satisfaction_rated_at`, `Ticket.rating_token_digest`, `Ticket.predecessor_id`, `Ticket.possible_follow_up_of_id`, `Ticket.last_activity_at` and `Ticket.deleted_at`; include the derived `reference` and `sla_due_at` and a soft-delete default scope that keeps the number taken
- [X] T012 [P] Create the `support_desk_ticket_events` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_ticket_events.rb` and the append-only model `plugins/discourse-support-desk/app/models/discourse_support_desk/ticket_event.rb` per `data-model.md` `TicketEvent.ticket_id`, `TicketEvent.event_type`, `TicketEvent.actor_id` and `TicketEvent.details`
- [X] T013 [P] Create the `support_desk_desk_changes` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_desk_changes.rb` and the append-only model `plugins/discourse-support-desk/app/models/discourse_support_desk/desk_change.rb` per `data-model.md` `DeskChange.desk_id`, `DeskChange.user_id`, `DeskChange.field`, `DeskChange.previous_value` and `DeskChange.new_value`
- [X] T014 Add fabricators for desk (with agent group that has an `incoming_email`, and a lead group), ticket (with its private-message topic allowed for the agent group) and ticket event to `plugins/discourse-support-desk/spec/fabricators/support_desk_fabricator.rb`

### Reference, permissions, creation

- [X] T015 [P] Write specs in `plugins/discourse-support-desk/spec/lib/reference_spec.rb` (formatting; whole-token matching of `[SD-1042]`, `SD-1042`, `sd 1042`; no match for `ISD-10423`, `SD-1042x`, other prefixes; several references returned in order), `plugins/discourse-support-desk/spec/lib/guardian_extension_spec.rb` (agent, lead outside the agent group, admin, outsider, user who just left the group) and `plugins/discourse-support-desk/spec/services/tickets/create_spec.rb` (idempotent on topic; 20 concurrent creations get 20 distinct consecutive numbers; a soft-deleted ticket's number is not reused; lead group added to the topic's allowed groups)
- [X] T016 [P] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/reference.rb`: `format(desk, number)` and `scan(subject, desk)` using the pattern in research R6 step 2
- [X] T017 [P] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/guardian_extension.rb` with `can_see_support_desk?`, `can_work_support_desk_ticket?`, `can_manage_support_desk?` and `can_administer_support_desks?` as defined in research R20 (membership checked at call time)
- [X] T018 Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/create.rb`: requester selection per research R4, number allocation by the single `UPDATE … RETURNING` of research R3 in the same transaction as the insert (`data-model.md` `Desk.last_ticket_number`, `Ticket.number`), status and priority defaults from `data-model.md` `Ticket.status` and `Ticket.priority`, a `created` event, the desk's lead group added to `topic_allowed_groups` (research R20, plan P4), an `email_suppressed` option for later use by conversion
- [X] T019 Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/desks/create.rb` (admin only; rules of `data-model.md` `Desk.agent_group_id` and `Desk.prefix`; `slug` per `Desk.slug`; `trusted_file_hosts` pre-filled with the FR-039 list; default `sla_policy`; `StaffActionLogger#log_custom`; a `DeskChange` row) with its spec `plugins/discourse-support-desk/spec/services/desks/create_spec.rb` (no incoming email, group already has a desk, invalid or taken prefix, non-admin)
- [X] T020 [P] Implement the shared JSON base controller `plugins/discourse-support-desk/app/controllers/discourse_support_desk/base_controller.rb` (login or API key required, 404 when disabled, `find_desk!`/`find_ticket!` that accept id or reference and raise 404 — not 403 — when the caller cannot see it, per the common rules of `contracts/agent-api.md`) and `plugins/discourse-support-desk/app/serializers/discourse_support_desk/desk_serializer.rb`
- [X] T021 Implement `POST /admin/plugins/discourse-support-desk/desks` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/desks_controller.rb` (201 with the desk, 422 with reasons) and its request spec `plugins/discourse-support-desk/spec/requests/admin/desks_controller_spec.rb`
- [X] T022 [P] Build the admin desk list and "Create desk" form (FormKit: agent group, lead group, prefix) in `plugins/discourse-support-desk/admin/assets/javascripts/discourse/routes/admin-plugins-show-discourse-support-desk-desks.js`, `plugins/discourse-support-desk/admin/assets/javascripts/discourse/templates/admin-plugins-show-discourse-support-desk-desks.gjs` and `plugins/discourse-support-desk/admin/assets/javascripts/discourse/components/support-desk-admin-desk-form.gjs`
- [X] T023 Wire the foundation: register the Guardian extension, `register_asset` stylesheets and the admin plugin route in `plugins/discourse-support-desk/plugin.rb`; add the admin desk routes to `plugins/discourse-support-desk/config/routes.rb`; add the strings used so far to `plugins/discourse-support-desk/config/locales/server.en.yml` and `plugins/discourse-support-desk/config/locales/client.en.yml`

**Checkpoint**: `bin/rspec spec/lib/email/receiver_spec.rb spec/lib/final_destination/ssrf_detector_spec.rb plugins/discourse-support-desk/spec` is green; an admin can create a desk (quickstart scenario 2); with the setting off nothing changes (quickstart scenario 1)

---

## Phase 3: User Story 1 - Every customer conversation is one ticket with a reference (Priority: P1) 🎯 MVP

**Goal**: Mail to a desk address becomes a numbered ticket, every outbound subject carries `[PREFIX-N]`, and replies thread by headers or — for people already on the ticket — by the reference in the subject

**Independent Test**: Email a desk address, confirm a ticket with a reference is created and acknowledged, then reply from the same address with the threading headers stripped and confirm the reply lands on the same ticket (quickstart scenario 3)

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T024 [P] [US1] Write `plugins/discourse-support-desk/spec/lib/inbound/router_spec.rb` for the five rules of `contracts/inbound-email.md` §2 (reply key, headers, subject with sender on ticket regardless of `allow_unknown_sender_topic_replies`, subject with sender not on ticket → new ticket flagged, everything else) and the edge cases: several references, another desk's prefix, unknown number
- [X] T025 [P] [US1] Write `plugins/discourse-support-desk/spec/requests/inbound_email_spec.rb` driving raw mails through `Email::Receiver` for acceptance scenarios 1–4 and 7 of US1: ticket fields, acknowledgement subject `[SD-N] <subject>`, the token not duplicated on later mail, auto-reply/bounce recorded with status, SLA fields and participants unchanged and no acknowledgement
- [X] T026 [P] [US1] Write `plugins/discourse-support-desk/spec/abuse/guessed_reference_spec.rb` (SC-008, FR-013): an outsider sending `SD-N` in the subject gets a new ticket, is not in `topic_allowed_users` of the referenced ticket, receives no mail from it, and the new ticket has `possible_follow_up_of` set
- [X] T027 [P] [US1] Write `plugins/discourse-support-desk/spec/services/tickets/merge_spec.rb` and `plugins/discourse-support-desk/spec/lib/subject_prefixer_spec.rb`

### Implementation for User Story 1

- [X] T028 [P] [US1] Create the `support_desk_participants` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_participants.rb` and the model `plugins/discourse-support-desk/app/models/discourse_support_desk/participant.rb` per `data-model.md` `Participant.ticket_id`, `Participant.user_id`, `Participant.source`, `Participant.added_by_id`, `Participant.added_email_sent_at`, `Participant.removed_at` and `Participant.removed_by_id`, with an `active` scope; add `Ticket#on_ticket?(user)` (requester, active participant, or desk agent/lead) to `plugins/discourse-support-desk/app/models/discourse_support_desk/ticket.rb` and a participant fabricator
- [X] T029 [P] [US1] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/subject_prefixer.rb`: the `:message_builder_subject` handler of research R5 (prefix once when `opts[:topic_id]` is a ticket)
- [X] T030 [P] [US1] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/context.rb`: a per-email value object (desk, matched ticket, `arrival` of `reply_key`/`headers`/`subject`, sender class, auto-generated flag, flagged follow-up) built from the C1 read-only facts; not persisted
- [X] T031 [US1] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/router.rb` as the C1 group-target-post extension: rules 1–5 of `contracts/inbound-email.md` §2 using `Reference.scan` and `Ticket#on_ticket?`; returns the target post, or `nil` for a new topic while remembering `possible_follow_up_of_id` (`data-model.md` `Ticket.possible_follow_up_of_id`) in the context
- [X] T032 [P] [US1] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/record_customer_reply.rb`: called after a customer post is created by email (and later by the portal); updates `last_activity_at`, applies the `pending → open` and `on_hold` rows of the status-transition diagram in `data-model.md`, does nothing for auto-generated mail
- [X] T033 [P] [US1] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/record_auto_reply.rb`: writes an `auto_reply_received` event (`data-model.md` `TicketEvent.event_type`) and nothing else (FR-020)
- [X] T034 [P] [US1] Implement the acknowledgement: `plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb` (`acknowledgement`), `plugins/discourse-support-desk/app/views/discourse_support_desk/ticket_mailer/acknowledgement.html.erb` and `.text.erb`, and `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_acknowledgement.rb` (skipped for auto-generated mail, bounces and suppressed creations)
- [X] T035 [P] [US1] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/merge.rb` (same desk only; moves posts into the target topic, closes the source, `merged` event on both, FR-013) and `POST /support-desk/tickets/:id/merge` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/tickets_controller.rb`
- [X] T036 [US1] Wire US1 in `plugins/discourse-support-desk/plugin.rb`: `topic_created` → `Tickets::Create` for private messages whose allowed groups include a desk's agent group (carrying the context's follow-up hint, enqueueing the acknowledgement for customer mail); `post_created` from an incoming email by a non-agent → `RecordCustomerReply` or `RecordAutoReply`; register the router on the C1 modifier and the subject prefixer on `:message_builder_subject`; add the merge route to `plugins/discourse-support-desk/config/routes.rb` and the acknowledgement strings to `plugins/discourse-support-desk/config/locales/server.en.yml`

**Checkpoint**: Quickstart scenario 3 passes end to end; `spec/abuse/guessed_reference_spec.rb` is green

---

## Phase 4: User Story 2 - An agent works a ticket inside Discourse (Priority: P1)

**Goal**: Agents and leads list tickets, open one on the normal message page with a ticket panel, reply, write internal notes that never leave the desk, and change status, priority and assignee with a timeline and SLA clock

**Independent Test**: As an agent outside the site's whisper group, open a ticket, post a reply and an internal note, change status, priority and assignee, and confirm the customer receives only the reply (quickstart scenario 4)

### Tests for User Story 2 ⚠️

- [X] T037 [P] [US2] Write service specs `plugins/discourse-support-desk/spec/services/tickets/change_status_spec.rb` (every arrow of the status-transition diagram in `data-model.md`, refused transitions, `closed` not settable by hand, SLA pause and shift), `plugins/discourse-support-desk/spec/services/tickets/change_priority_spec.rb`, `plugins/discourse-support-desk/spec/services/tickets/assign_spec.rb` (assignee must be a current agent or lead) and `plugins/discourse-support-desk/spec/lib/sla/clock_spec.rb`
- [X] T038 [P] [US2] Write `plugins/discourse-support-desk/spec/services/notes/create_spec.rb`, `plugins/discourse-support-desk/spec/requests/notes_controller_spec.rb` and `plugins/discourse-support-desk/spec/requests/tickets_controller_spec.rb`: list filters and paging, detail by id and by reference, update, timeline; outsiders get 404 on list, ticket and timeline (US2 scenario 5); a lead outside the agent group has full access; a member who has just left the group loses it
- [X] T039 [P] [US2] Write `plugins/discourse-support-desk/spec/leakage/notes_in_customer_mail_spec.rb` (SC-006): with a marker note on a ticket, an agent reply produces customer mail (notification and group SMTP) without the marker; creating the note enqueues no mail to requester or participants; a note does not set `first_responded_at` while a public reply does (US2 scenario 6); the agent gains no whisper ability on other topics (US2 scenario 3)
- [X] T040 [P] [US2] Write the system spec `plugins/discourse-support-desk/spec/system/agent_ticket_spec.rb` with page objects in `plugins/discourse-support-desk/spec/system/page_objects/pages/support_desk_ticket.rb` and `plugins/discourse-support-desk/spec/system/page_objects/pages/support_desk_ticket_list.rb`, and QUnit tests `plugins/discourse-support-desk/test/javascripts/integration/components/support-desk-ticket-sidebar-test.gjs` and `plugins/discourse-support-desk/test/javascripts/integration/components/support-desk-notes-panel-test.gjs`

### Implementation for User Story 2

- [X] T041 [P] [US2] Create the `support_desk_notes` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_notes.rb` and the model `plugins/discourse-support-desk/app/models/discourse_support_desk/note.rb` per `data-model.md` `Note.ticket_id`, `Note.user_id`, `Note.kind`, `Note.raw`, `Note.cooked`, `Note.incoming_email_id`, `Note.deleted_at` and `Note.deleted_by_id`; attachments through core `UploadReference`; add a note fabricator
- [X] T042 [P] [US2] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/sla/policy.rb` (reads `data-model.md` `Desk.sla_policy`, returns targets for a priority) and `plugins/discourse-support-desk/lib/discourse_support_desk/sla/clock.rb` (sets `Ticket.first_response_due_at` and `Ticket.resolution_due_at`, pauses and shifts through `Ticket.sla_paused_at`, research R16); call the clock from `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/create.rb`
- [X] T043 [US2] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/change_status.rb` as the single transition service (research R19): policy `can_work_support_desk_ticket?` (or requester/participant for `→ solved` only), the transitions and SLA pause rule of the status-transition section of `data-model.md`, `Ticket.status_changed_at`, a `status_changed` or `reopened` event in the same transaction, MessageBus publish to the agent and lead groups only
- [X] T044 [P] [US2] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/change_priority.rb` (recomputes due times, `priority_changed` event) and `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/assign.rb` (rule of `data-model.md` `Ticket.assignee_id`, `new → open` on assignment, `assigned` event)
- [X] T045 [P] [US2] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/record_agent_reply.rb`: on a regular post by an agent or lead on a ticket topic, set `Ticket.first_responded_at` once, move `new → open`, update `last_activity_at`
- [X] T046 [P] [US2] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/notes/create.rb`, `update.rb` and `destroy.rb` in `plugins/discourse-support-desk/app/services/discourse_support_desk/notes/` (cook `raw`, length rule of `data-model.md` `Note.raw`, upload references, `@mention` notifications to desk agents only, edit by author, delete by author or lead; never touches SLA fields; system notes take a `kind` from `data-model.md` `Note.kind` and the system user)
- [X] T047 [P] [US2] Implement serializers `ticket_list_serializer.rb`, `ticket_serializer.rb`, `note_serializer.rb` and `ticket_event_serializer.rb` in `plugins/discourse-support-desk/app/serializers/discourse_support_desk/` matching the Representations section of `contracts/agent-api.md` (including `assignee_left_desk`, `sla_breached`, `raw` only for author or lead)
- [X] T048 [US2] Extend `plugins/discourse-support-desk/app/controllers/discourse_support_desk/tickets_controller.rb` with `index` (filters, `q` by reference or subject, order, 30 per page, no N+1), `show`, `update` (dispatching to the three change services) and `timeline` per the Tickets table of `contracts/agent-api.md`
- [X] T049 [P] [US2] Implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/notes_controller.rb` (create 201, update, destroy 204) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/desks_controller.rb` (`index`, `show`) per `contracts/agent-api.md`
- [X] T050 [P] [US2] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/topic_view_serializer_extension.rb` (adds `support_desk_ticket` — id, reference, desk slug — only when the viewer `can_work_support_desk_ticket?`) and `plugins/discourse-support-desk/lib/discourse_support_desk/search_filter.rb` (the `ticket:SD-1042` advanced filter of research R5, agents' desks only, FR-005)
- [X] T051 [P] [US2] Build the desk routes and ticket list: `plugins/discourse-support-desk/assets/javascripts/discourse/support-desk-route-map.js`, `plugins/discourse-support-desk/assets/javascripts/discourse/routes/support-desk-tickets.js`, `plugins/discourse-support-desk/assets/javascripts/discourse/templates/support-desk-tickets.gjs`, `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-list.gjs` (ui-kit `d-*` table and filters, reference search box, SLA due and breach display) and the request helpers in `plugins/discourse-support-desk/assets/javascripts/discourse/lib/support-desk-api.js`
- [X] T052 [P] [US2] Build the ticket panel on the message page: connector `plugins/discourse-support-desk/assets/javascripts/discourse/connectors/topic-above-post-stream/support-desk-ticket-panel.gjs` (rendered only when the topic carries `support_desk_ticket`; switch outlet if UI work shows a better one of the candidates in research R11) and `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-sidebar.gjs` (status, priority, assignee, SLA due, requester, possible-follow-up banner with Merge, "assignee left the desk" flag)
- [X] T053 [P] [US2] Build `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-notes-panel.gjs` (notes and timeline merged oldest first, live updates over MessageBus) and `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-note-editor.gjs` (FormKit, uploads), with BEM styles in `plugins/discourse-support-desk/assets/stylesheets/common/support-desk.scss`
- [X] T054 [US2] Wire US2: in `plugins/discourse-support-desk/plugin.rb` register the `post_created` → `RecordAgentReply` handler, the topic view serializer extension and the search filter; add desk, ticket, timeline and note routes to `plugins/discourse-support-desk/config/routes.rb`; add all US2 strings (statuses, priorities, panel labels, event descriptions) to `plugins/discourse-support-desk/config/locales/client.en.yml` and `plugins/discourse-support-desk/config/locales/server.en.yml`

**Checkpoint**: Quickstart scenario 4 passes; US1 and US2 together are a usable desk for agents working in Discourse

---

## Phase 5: User Story 3 - An agent works a ticket from their mailbox (Priority: P2)

**Goal**: A verified agent's email reply is posted as that agent and its leading `#commands` run; anything merely claiming an agent's address is held, not trusted

**Independent Test**: As an agent, reply by email to a ticket notification with `#status solved` on the first line and confirm the reply is posted under the agent's name, the command line is removed and the ticket is Solved (quickstart scenario 5)

### Tests for User Story 3 ⚠️

- [X] T055 [P] [US3] Write `plugins/discourse-support-desk/spec/lib/inbound/command_parser_spec.rb` (each command and argument of `contracts/inbound-email.md` §3; stops at the first non-command line; `# Title` with a space is not a command; `#noet` and `#status done` are malformed; commands inside quoted text are ignored) and `plugins/discourse-support-desk/spec/lib/inbound/sender_verification_spec.rb` (reply key issued to the same user; `pass` with `email_in_authserv_id` set; `gray`, `fail`, substituted From and no authserv id are unverified)
- [X] T056 [P] [US3] Write `plugins/discourse-support-desk/spec/requests/agent_email_spec.rb` for US3 scenarios 1–6 and 8 and the "verified agent" columns of the ticket-state table in `contracts/inbound-email.md` §2 (including the Closed-ticket feedback mail and "not applicable" commands)
- [X] T057 [P] [US3] Write `plugins/discourse-support-desk/spec/abuse/forged_agent_spec.rb` (SC-008, US3 scenario 7): a forged agent From with `#status solved`, `#assign` and `#note` posts nothing, changes nothing, sends nothing to requester or participants and creates one held email; and `plugins/discourse-support-desk/spec/requests/held_emails_controller_spec.rb` (release posts the body with commands not executed; discard; outsiders 404)

### Implementation for User Story 3

- [X] T058 [P] [US3] Create the `support_desk_held_emails` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_held_emails.rb` and the model `plugins/discourse-support-desk/app/models/discourse_support_desk/held_email.rb` per `data-model.md` `HeldEmail.desk_id`, `HeldEmail.ticket_id`, `HeldEmail.incoming_email_id`, `HeldEmail.claimed_user_id`, `HeldEmail.reason`, `HeldEmail.resolution` and `HeldEmail.resolved_by_id`; add a fabricator
- [X] T059 [P] [US3] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/sender_verification.rb`: classifies the sender as verified agent, unverified agent claim or customer per `contracts/inbound-email.md` §1 and research R7, using only the C1 read-only facts
- [X] T060 [P] [US3] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/command_parser.rb` per research R8: returns recognised commands in order, the remaining body, and the first unrecognised or malformed line if any
- [X] T061 [P] [US3] Implement `plugins/discourse-support-desk/app/mailers/discourse_support_desk/agent_mailer.rb` (`command_feedback`: unknown line, not-applied commands, ticket closed) with views `plugins/discourse-support-desk/app/views/discourse_support_desk/agent_mailer/command_feedback.html.erb` and `.text.erb`
- [X] T062 [US3] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/agent_email_handler.rb` as the C1 before-post-creation extension, following `contracts/inbound-email.md` §3: unverified claim → `HeldEmail` (plus an `unverified_sender` system note when a ticket matched) and the "handled" marker; verified agent → parse, on a malformed line keep the whole mail as an `unknown_command` note, apply nothing, send feedback and return "handled"; `#note` → `Notes::Create` and "handled"; otherwise strip command lines from `raw`, let core post the rest (or return "handled" when nothing remains) and apply the commands in order as that agent through `ChangeStatus`, `ChangePriority` and `Assign`, reporting not-applicable ones by feedback mail and system note; never adds the agent to `topic_allowed_users`; agent mail with no matched ticket follows the last rule of §3 "Verified agent"; customers' mail is returned untouched (FR-019). `#macro` is parsed here and reported as not applicable until US6 connects it
- [X] T063 [P] [US3] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/held_emails/release.rb` (posts the body as the claimed agent on the ticket or opens a ticket; command lines left as text and not executed) and `plugins/discourse-support-desk/app/services/discourse_support_desk/held_emails/discard.rb`, with `plugins/discourse-support-desk/app/controllers/discourse_support_desk/held_emails_controller.rb` and `plugins/discourse-support-desk/app/serializers/discourse_support_desk/held_email_serializer.rb` per the Held emails table of `contracts/agent-api.md`
- [X] T064 [P] [US3] Build `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-held-emails.gjs` (list with "Unverified sender" label, Release and Discard; used in the ticket panel and in a desk-level tab at `plugins/discourse-support-desk/assets/javascripts/discourse/routes/support-desk-held-emails.js` with template `plugins/discourse-support-desk/assets/javascripts/discourse/templates/support-desk-held-emails.gjs`)
- [X] T065 [US3] Wire US3: register the agent email handler on the C1 before-post-creation modifier in `plugins/discourse-support-desk/plugin.rb` (running before `RecordCustomerReply` classification so agent posts by email go through `RecordAgentReply`); add held-email routes to `plugins/discourse-support-desk/config/routes.rb` and to `plugins/discourse-support-desk/assets/javascripts/discourse/support-desk-route-map.js`; add `held_emails` to the ticket detail in `plugins/discourse-support-desk/app/serializers/discourse_support_desk/ticket_serializer.rb`; add the feedback-mail and held-email strings to both locale files under `plugins/discourse-support-desk/config/locales/`

**Checkpoint**: Quickstart scenario 5 passes; `spec/abuse/forged_agent_spec.rb` is green

---

## Phase 6: User Story 4 - A requester sees their tickets in the portal without a forum account (Priority: P2)

**Goal**: A server-rendered, per-person portal with magic-link sign-in and its own session, showing only public replies of the person's own tickets, with reply and "Mark as solved"

**Independent Test**: With an email that has a ticket, request a sign-in link, follow it, see the ticket list, open a ticket, reply and mark it solved; then visit the forum and confirm the visitor is still logged out (quickstart scenario 7)

### Tests for User Story 4 ⚠️

- [X] T066 [P] [US4] Write `plugins/discourse-support-desk/spec/requests/portal/sign_ins_controller_spec.rb`: identical status, body and headers for an address with tickets, without tickets, malformed, screened and rate limited; mail only in the first case; `GET` of the token link consumes nothing; `POST` is atomic and single use; expiry at 30 minutes; a suspended user cannot sign in; works with `login_required` on
- [X] T067 [P] [US4] Write `plugins/discourse-support-desk/spec/requests/portal/tickets_controller_spec.rb`: list order, 30 per page, Closed included; ticket page and both `.json` shapes exactly as in `contracts/portal.md`; byte-identical 404 for someone else's ticket and an unknown reference; a participant with `removed_at` set is refused at the next request; 401 JSON / redirect HTML without a session; reply (Pending → Open, 422 on Closed, 429 over the limit); solve; POST without authenticity token → 403; 503 with `Retry-After` under forced-anonymous load shedding
- [X] T068 [P] [US4] Write `plugins/discourse-support-desk/spec/leakage/portal_isolation_spec.rb` (SC-006, SC-007): with the anonymous cache enabled, two sessions requesting lists and tickets alternately never see each other's references and no response has `X-Discourse-Cached`; every session-dependent response has `Cache-Control: no-store`; a marker note, assignee name, SLA data and timeline events are absent from portal HTML and JSON; the cookie is `HttpOnly`, path-scoped and not sent to forum URLs; the forum `current_user` stays nil and `last_seen_at` is untouched
- [X] T069 [P] [US4] Write `plugins/discourse-support-desk/spec/abuse/portal_token_spec.rb` (SC-008): reused, expired and guessed sign-in tokens; a session token from one user never resolves another; and `plugins/discourse-support-desk/spec/system/portal_spec.rb` covering the sign-in → list → ticket → reply → solve → sign-out journey with JavaScript disabled

### Implementation for User Story 4

- [X] T070 [P] [US4] Create the `support_desk_portal_sign_in_tokens` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_portal_sign_in_tokens.rb` and the model `plugins/discourse-support-desk/app/models/discourse_support_desk/portal_sign_in_token.rb` per `data-model.md` `PortalSignInToken.user_id`, `PortalSignInToken.desk_id`, `PortalSignInToken.token_digest`, `PortalSignInToken.expires_at`, `PortalSignInToken.consumed_at` and `PortalSignInToken.purpose`; class methods `issue!` (returns the raw token once) and `consume!` (the atomic `UPDATE … WHERE consumed_at IS NULL RETURNING` of research R13)
- [X] T071 [P] [US4] Create the `support_desk_portal_sessions` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_portal_sessions.rb` and the model `plugins/discourse-support-desk/app/models/discourse_support_desk/portal_session.rb` per `data-model.md` `PortalSession.user_id`, `PortalSession.token_digest`, `PortalSession.expires_at` and `PortalSession.last_seen_at`
- [X] T072 [P] [US4] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/portal/session_cookie.rb` (cookie `_sd_portal` with the attributes in the Common rules of `contracts/portal.md`) and `plugins/discourse-support-desk/lib/discourse_support_desk/portal/current_portal_user.rb` (digest lookup, expiry, suspended and screened users rejected, hourly `last_seen_at` touch on the session row only)
- [X] T073 [US4] Add the scope `visible_to_portal_user(user)` (requester or active participant, research R13) to `plugins/discourse-support-desk/app/models/discourse_support_desk/ticket.rb` and implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb`: skips `check_xhr`, `preload_json` and `redirect_to_login_if_required`; never reads or sets the forum `current_user`; never opts in to the anonymous cache; `Cache-Control: no-store`; one shared 404 renderer; 503 "busy" when the request was forced anonymous; CSRF on every POST; layout `plugins/discourse-support-desk/app/views/layouts/discourse_support_desk/portal.html.erb` with the desk's `portal_title` and logo and no forum assets
- [X] T074 [P] [US4] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/portal/request_sign_in.rb` (`RateLimiter` per address using `support_desk_portal_sign_in_requests_per_hour` and per IP, limit errors swallowed, always succeeds visibly, enqueues the job), `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_portal_sign_in_link.rb` (looks up requester/participant of a ticket in this desk, issues the token, mails it) and `plugins/discourse-support-desk/app/mailers/discourse_support_desk/portal_mailer.rb` with views `plugins/discourse-support-desk/app/views/discourse_support_desk/portal_mailer/sign_in.html.erb` and `.text.erb`
- [X] T075 [P] [US4] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/portal/sign_in.rb` (consume token, create session) and `plugins/discourse-support-desk/app/services/discourse_support_desk/portal/sign_out.rb`, with controllers `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/sign_ins_controller.rb` and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/sessions_controller.rb` and views under `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/sign_ins/` (`new`, `sent`, `confirm`, `invalid`) per the Sign-in table of `contracts/portal.md`
- [X] T076 [P] [US4] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/portal/ticket_presenter.rb`: the single view model for HTML and JSON (list item and detail shapes of `contracts/portal.md`; `replies` from regular, visible, non-deleted posts only; opaque participant ids; `received_files` empty until US8)
- [X] T077 [US4] Implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/tickets_controller.rb` (`index`, `show`, `solve` → `Tickets::ChangeStatus`) with ERB and JSON views under `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/tickets/`, two indexed queries per page (SC-005)
- [X] T078 [P] [US4] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/portal/post_reply.rb` (`PostCreator` as the portal user, then `Tickets::RecordCustomerReply`; refused on Closed; rate limited with `support_desk_portal_replies_per_10_minutes`) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/replies_controller.rb`
- [X] T079 [P] [US4] Implement `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/clean_up_portal_records.rb` (expired sessions and tokens) and `plugins/discourse-support-desk/assets/stylesheets/portal.scss` (BEM, standalone, loaded only by the portal layout)
- [X] T080 [US4] Wire US4: portal routes (including `.json` formats) in `plugins/discourse-support-desk/config/routes.rb`; in `plugins/discourse-support-desk/plugin.rb` delete a user's portal sessions on `user_suspended` and register the portal stylesheet; all portal and sign-in mail strings in `plugins/discourse-support-desk/config/locales/server.en.yml`

**Checkpoint**: Quickstart scenario 7 (steps 1–6 and 8) passes; `spec/leakage/portal_isolation_spec.rb` and `spec/abuse/portal_token_spec.rb` are green

---

## Phase 7: User Story 5 - A customer loops in a colleague (Priority: P2)

**Goal**: People CC'd by someone already on the ticket become participants, get exactly one "You've been added" email and portal access; unverified or previously removed addresses become suggestions; participants can be removed

**Independent Test**: As the requester, reply to a ticket with a new address in CC and confirm that address receives the "You've been added" email, later ticket emails, and portal access to that ticket only (quickstart scenario 6)

### Tests for User Story 5 ⚠️

- [X] T081 [P] [US5] Write `plugins/discourse-support-desk/spec/lib/inbound/participant_collector_spec.rb` with one example per row of the table in `contracts/inbound-email.md` §4 (skipped addresses, screened, per-message cap with agent-only note, previously removed → suggestion, subject arrival without `pass` → suggestions, added)
- [X] T082 [P] [US5] Write `plugins/discourse-support-desk/spec/services/participants/add_spec.rb`, `plugins/discourse-support-desk/spec/services/participants/remove_spec.rb` and `plugins/discourse-support-desk/spec/requests/participants_controller_spec.rb` (agent add by email, 422 for screened address, requester not removable, accept and dismiss suggestions, portal removal by requester only with 403 for participants, removed participant gets 404 in a still-open portal session)
- [X] T083 [P] [US5] Write `plugins/discourse-support-desk/spec/abuse/cc_injection_spec.rb` (SC-008: a forged requester address with only a subject match cannot add a third party; no "added" mail leaves) and `plugins/discourse-support-desk/spec/leakage/added_email_spec.rb` (the "You've been added" mail holds the public replies oldest first, attachments as links, a sign-in link, no marker note; sent once per person per ticket even under concurrent jobs; never in response to an auto-reply)

### Implementation for User Story 5

- [X] T084 [P] [US5] Create the `support_desk_suggested_participants` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_suggested_participants.rb` and the model `plugins/discourse-support-desk/app/models/discourse_support_desk/suggested_participant.rb` per `data-model.md` `SuggestedParticipant.ticket_id`, `SuggestedParticipant.email`, `SuggestedParticipant.display_name`, `SuggestedParticipant.incoming_email_id`, `SuggestedParticipant.reason`, `SuggestedParticipant.resolution` and `SuggestedParticipant.resolved_by_id`
- [X] T085 [P] [US5] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/participants/add.rb`: finds or creates the email-only user under the site's screened-email rules, creates the row with a value of `data-model.md` `Participant.source`, mirrors into `topic_allowed_users`, writes a `participant_added` event, enqueues the "added" email unless `email_suppressed`; a row with `Participant.removed_at` set is only revived when the actor is an agent
- [X] T086 [P] [US5] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/participants/remove.rb` (requester or agent; stamps `Participant.removed_at` and `Participant.removed_by_id` and deletes the `topic_allowed_users` row in one transaction; `participant_removed` event; the requester cannot be removed) and `plugins/discourse-support-desk/app/services/discourse_support_desk/participants/resolve_suggestion.rb` (accept → `Add` with source `agent`; dismiss)
- [X] T087 [US5] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/participant_collector.rb` per research R14 and `contracts/inbound-email.md` §4, taking over from core through the C1 other-address opt-out for desk tickets; uses the context's `arrival` and authentication verdict; writes a `limit_reached` system note when the cap cuts addresses
- [X] T088 [P] [US5] Implement the "added" email: `added` in `plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb`, views `plugins/discourse-support-desk/app/views/discourse_support_desk/ticket_mailer/added.html.erb` and `.text.erb` (posts only, never notes), and `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_added_email.rb` (claims `data-model.md` `Participant.added_email_sent_at` atomically before sending; issues a sign-in token with `PortalSignInToken.purpose` `added_to_ticket`)
- [X] T089 [P] [US5] Implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/participants_controller.rb` (add, remove, accept and dismiss suggestion per the Participants table of `contracts/agent-api.md`) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/participants_controller.rb` (`remove`, requester only) with the participant list and remove form added to `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/tickets/show.html.erb`
- [X] T090 [P] [US5] Build `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-participants.gjs` (participants with source, remove, add by email with FormKit, suggestions with Accept and Dismiss) and render it from `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-sidebar.gjs`
- [X] T091 [US5] Wire US5: register the participant collector on the C1 other-address modifier in `plugins/discourse-support-desk/plugin.rb`; add participant and suggestion routes (agent and portal) to `plugins/discourse-support-desk/config/routes.rb`; add `participants` and `suggested_participants` to `plugins/discourse-support-desk/app/serializers/discourse_support_desk/ticket_serializer.rb`; add strings to both locale files under `plugins/discourse-support-desk/config/locales/`

**Checkpoint**: Quickstart scenario 6 and scenario 7 step 7 pass; `spec/abuse/cc_injection_spec.rb` and `spec/leakage/added_email_spec.rb` are green

---

## Phase 8: User Story 6 - Macros answer and act in one step (Priority: P3)

**Goal**: A shared macro library whose reply text and actions give the same result from the composer, `#macro` in email, the API and SLA rules, with every action checked against the desk's current configuration when it runs

**Independent Test**: Create a macro with reply text and three actions, apply it to a ticket from the composer, and confirm the reply and all three actions; repeat by email, by API and by an SLA rule and compare results (quickstart scenario 8)

### Tests for User Story 6 ⚠️

- [X] T092 [P] [US6] Write `plugins/discourse-support-desk/spec/lib/macros/placeholder_renderer_spec.rb` (the four placeholders of FR-032; a requester name of `@admin **x** <b>` and a subject containing a URL and Markdown come out as inert plain text; unknown placeholders left as typed) and `plugins/discourse-support-desk/spec/lib/macros/actions_spec.rb` (each action type: performed, idempotent on repeat, skipped with reason when the desk's current configuration forbids it)
- [X] T093 [P] [US6] Write `plugins/discourse-support-desk/spec/services/macros/apply_spec.rb` for the four Apply guarantees of `contracts/agent-api.md` (actor check, order and skip-and-continue with one agent-only note, concurrent double application ends in the same state with one group addition, timeline and group history) and `plugins/discourse-support-desk/spec/requests/macros_controller_spec.rb` (CRUD, `last_edited_by`, 422 for a non-grantable group, delete refused while an SLA rule uses it, render without side effects, outsiders 404/403)
- [X] T094 [P] [US6] Write the parity suite `plugins/discourse-support-desk/spec/macro_parity/four_paths_spec.rb` (SC-010): a matrix of macro fixtures in `plugins/discourse-support-desk/spec/macro_parity/fixtures.rb` applied through composer, `#macro` email, API and SLA rule to equivalent tickets, comparing the resulting ticket state (status, priority, assignee, tags, group membership, events' performed/skipped lists)
- [X] T095 [P] [US6] Write `plugins/discourse-support-desk/spec/abuse/macro_group_escalation_spec.rb` (SC-008, decision D4): an agent who is the requester of a ticket cannot join `staff`, `admins`, a trust-level group, any desk's agent or lead group, or a group removed from the grantable list, by any of the four paths; a non-agent cannot apply a macro by any path; and `plugins/discourse-support-desk/spec/jobs/apply_sla_rules_spec.rb` (applied once per entry into the status, as system, US6 scenario 8)

### Implementation for User Story 6

- [X] T096 [P] [US6] Create the `support_desk_macros` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_macros.rb` and the model `plugins/discourse-support-desk/app/models/discourse_support_desk/macro.rb` per `data-model.md` `Macro.desk_id`, `Macro.name`, `Macro.reply_raw`, `Macro.actions`, `Macro.created_by_id` and `Macro.last_edited_by_id`, validating action shapes against the "Action shapes" list in the same section
- [X] T097 [P] [US6] Create the `support_desk_sla_rules` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_sla_rules.rb` and the model `plugins/discourse-support-desk/app/models/discourse_support_desk/sla_rule.rb` per `data-model.md` `SlaRule.desk_id`, `SlaRule.macro_id`, `SlaRule.status`, `SlaRule.after_days` and `SlaRule.enabled`
- [X] T098 [P] [US6] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/macros/placeholder_renderer.rb`: fixed lookup, no template engine, values escaped and neutralised as in research R12
- [X] T099 [P] [US6] Implement the action classes `set_status.rb`, `set_priority.rb`, `add_tags.rb`, `assign.rb`, `add_requester_to_group.rb` and `add_note.rb` under `plugins/discourse-support-desk/lib/discourse_support_desk/macros/actions/` with a common `base.rb`: each re-validates against the desk's current configuration, is idempotent, delegates to the existing ticket and note services, and returns performed or skipped-with-reason; `add_requester_to_group` enforces the rule of `data-model.md` `Desk.grantable_group_ids` at run time and logs through `GroupActionLogger` as the actor
- [X] T100 [US6] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/macros/apply.rb` as the only way to apply a macro (research R12): inputs ticket, macro, actor or system, origin, optional `post_id`; per-ticket `DistributedMutex`; policy `can_work_support_desk_ticket?` with system allowed only for origin `sla_rule`; renders and posts the reply unless a post was supplied; runs the actions in order; one `macro_action_skipped` system note; one `macro_applied` (or `sla_rule_applied`) event with performed and skipped lists
- [X] T101 [P] [US6] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/macros/save.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/macros/destroy.rb` (any agent or lead of the desk; sets `Macro.last_edited_by_id`; rejects a non-grantable group on save; refuses deletion while an SLA rule uses it) and `plugins/discourse-support-desk/app/services/discourse_support_desk/sla_rules/save.rb` and `destroy.rb` (lead only)
- [X] T102 [P] [US6] Implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/macros_controller.rb` (CRUD, `grantable_groups`, `render_reply`, `apply`), `plugins/discourse-support-desk/app/controllers/discourse_support_desk/sla_rules_controller.rb` and `plugins/discourse-support-desk/app/serializers/discourse_support_desk/macro_serializer.rb` per the Macros and SLA rules table of `contracts/agent-api.md`
- [X] T103 [P] [US6] Implement `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/apply_sla_rules.rb` (every 5 minutes; tickets found through the `(status, status_changed_at)` index; skipped when a `sla_rule_applied` event for the rule exists since the ticket entered the status; calls `Macros::Apply` as system)
- [X] T104 [P] [US6] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/desks/admin_update.rb` (admin only; the admin-only attributes of the Desk section of `data-model.md`, with the rules of `Desk.prefix` and `Desk.grantable_group_ids`; `StaffActionLogger#log_custom` and a `DeskChange` row per field) and `PUT /admin/plugins/discourse-support-desk/desks/:desk_id` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/desks_controller.rb`, with the grantable-groups picker added to `plugins/discourse-support-desk/admin/assets/javascripts/discourse/components/support-desk-admin-desk-form.gjs`
- [X] T105 [P] [US6] Build the macro library: `plugins/discourse-support-desk/assets/javascripts/discourse/routes/support-desk-macros.js`, `plugins/discourse-support-desk/assets/javascripts/discourse/templates/support-desk-macros.gjs`, `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-macro-form.gjs` (FormKit; ordered action list; group picker fed only by the grantable-groups endpoint; shows who last edited) and `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-sla-rules.gjs` (leads only)
- [X] T106 [P] [US6] Build the composer macro picker `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-macro-picker.gjs` and its registration in `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk-composer.js` (shown only when replying on a ticket; fetches the rendered reply into the composer; serialises `support_desk_macro_id` with the post)
- [X] T107 [US6] Wire US6: in `plugins/discourse-support-desk/plugin.rb` call `add_permitted_post_create_param(:support_desk_macro_id)` and run `Macros::Apply` with origin `composer` and the new `post_id` after post creation; connect `#macro <name>` (case-insensitive name lookup, origin `email`) in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/agent_email_handler.rb`; add macro, SLA-rule and admin update routes to `plugins/discourse-support-desk/config/routes.rb` and `plugins/discourse-support-desk/assets/javascripts/discourse/support-desk-route-map.js`; add strings to both locale files under `plugins/discourse-support-desk/config/locales/`

**Checkpoint**: Quickstart scenario 8 passes; `spec/macro_parity` and `spec/abuse/macro_group_escalation_spec.rb` are green

---

## Phase 9: User Story 7 - Solving a ticket: confirmation, transcript and satisfaction (Priority: P3)

**Goal**: Every solve sends each customer one solved email with a notes-free PDF transcript; agents can export the full internal transcript; the requester can rate; replies reopen inside the window and open a linked ticket after it

**Independent Test**: Solve a ticket that has both public replies and internal notes; confirm the customer's attachment contains every public reply and no internal note, and the agent export contains both (quickstart scenario 9)

### Tests for User Story 7 ⚠️

- [X] T108 [P] [US7] Write `plugins/discourse-support-desk/spec/lib/transcripts/document_spec.rb` (audience defaults to `:customer`; the customer branch issues no query on the notes table; public entries are identical in both audiences; with no notes the two documents have identical conversation content; the internal document carries the banner) and `plugins/discourse-support-desk/spec/leakage/transcript_spec.rb` (SC-006: text extracted with `pdf-reader` from the solved-email attachment contains every public reply with author and timestamp and no marker note, note author or note count)
- [X] T109 [P] [US7] Write `plugins/discourse-support-desk/spec/jobs/send_solved_email_spec.rb` (one mail per recipient per solve for each of the four solve routes; file name `<reference>-transcript.pdf`; rating links only in the requester's copy; oversize attachment omitted with the portal pointer; Solved → reopened → Solved sends again with a fresh transcript; nothing sent for auto-generated triggers) and `plugins/discourse-support-desk/spec/requests/ratings_controller_spec.rb` (GET records nothing; POST records; latest wins; a token from an earlier solve is refused with the generic page; comment limit)
- [X] T110 [P] [US7] Write `plugins/discourse-support-desk/spec/requests/transcripts_controller_spec.rb` (agents, leads and admins download; requesters, participants, portal sessions and outsiders cannot reach it by any route; `no-store`) and `plugins/discourse-support-desk/spec/requests/reopen_spec.rb` (customer reply inside the window reopens; past the window or on Closed opens a new ticket with `predecessor`; the auto-close job closes after `reopen_window_days`; Closed is final)

### Implementation for User Story 7

- [X] T111 [P] [US7] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/transcripts/document.rb`: `build(ticket, audience: :customer)` returning a value object (header, entries, attachment list) as in research R18; public entries from one shared method; only the `:internal` branch loads notes and sets the "Internal — do not share" banner
- [X] T112 [P] [US7] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/transcripts/pdf_renderer.rb` (lazy `require "prawn"`, text and links only, attachments listed by name and URL) with a bundled Unicode font under `plugins/discourse-support-desk/lib/discourse_support_desk/transcripts/fonts/` and its licence file; verify CJK and RTL glyph coverage and add a fallback font if needed (research R18 "Verify in implementation")
- [X] T113 [US7] Extend `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/change_status.rb` for entering Solved: stamp `data-model.md` `Ticket.solved_at`, rotate `Ticket.rating_token_digest` (raw token handed only to the mail job), enqueue one solved-email job per requester and active participant keyed by ticket and `solved_at`; skip the mails when the trigger was auto-generated
- [X] T114 [P] [US7] Implement the solved email: `solved` in `plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb`, views `plugins/discourse-support-desk/app/views/discourse_support_desk/ticket_mailer/solved.html.erb` and `.text.erb`, and `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_solved_email.rb` (builds the customer document and PDF in Sidekiq, attaches it unless it exceeds `email_total_attachment_size_limit_kb`, Good / Bad links for the requester only)
- [X] T115 [P] [US7] Implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/transcripts_controller.rb`: `GET /support-desk/tickets/:id/transcript.pdf` with `audience: :internal`, behind `can_work_support_desk_ticket?`, `Content-Disposition: attachment`, `Cache-Control: no-store` (FR-059)
- [X] T116 [P] [US7] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/record_rating.rb` (digest comparison against `data-model.md` `Ticket.rating_token_digest`; writes `Ticket.satisfaction_rating`, `Ticket.satisfaction_comment` and `Ticket.satisfaction_rated_at`; `rating_recorded` event) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/ratings_controller.rb` with views `plugins/discourse-support-desk/app/views/discourse_support_desk/ratings/show.html.erb`, `recorded.html.erb` and `invalid.html.erb` rendered in the portal layout, per the Satisfaction rating table of `contracts/portal.md`
- [X] T117 [US7] Implement reopen and continuation: the `solved → open` customer-reply row in `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/record_customer_reply.rb`; in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/router.rb` route a customer match on a ticket Solved past the window or Closed to a new ticket carrying `data-model.md` `Ticket.predecessor_id` (research R6 step 4), and set it in `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/create.rb`
- [X] T118 [P] [US7] Implement `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/auto_close_solved_tickets.rb`: closes tickets Solved for longer than `data-model.md` `Desk.reopen_window_days`, stamping `Ticket.closed_at`, through `ChangeStatus` as system
- [X] T119 [P] [US7] Add "Export transcript", the satisfaction result and the predecessor link to `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-sidebar.gjs`
- [X] T120 [US7] Wire US7: rating and transcript routes in `plugins/discourse-support-desk/config/routes.rb`; solved-mail, rating-page and transcript strings in `plugins/discourse-support-desk/config/locales/server.en.yml` and sidebar strings in `plugins/discourse-support-desk/config/locales/client.en.yml`

**Checkpoint**: Quickstart scenario 9 passes; `spec/leakage/transcript_spec.rb` is green

---

## Phase 10: User Story 8 - A customer shares a large file by link (Priority: P3)

**Goal**: Links on a desk's trusted file hosts in mail from people on the ticket are fetched and attached; private-network hosts need a per-desk admin approval and their copies stay with agents

**Independent Test**: As a requester, email a link on a trusted host and confirm the file is attached to that reply; email a link on an untrusted host and confirm nothing is fetched (quickstart scenario 10)

### Tests for User Story 8 ⚠️

- [X] T121 [P] [US8] Write `plugins/discourse-support-desk/spec/lib/linked_files/host_matcher_spec.rb` (exact, case-insensitive host equality; no subdomain or suffix match; non-http(s) schemes and non-standard ports rejected) and `plugins/discourse-support-desk/spec/services/linked_files/enqueue_spec.rb` (only requester or active participant mail; never agents, outsiders or auto-replies; 5 per email and 20 per requester per day with the excess in one agent-only note)
- [X] T122 [P] [US8] Write `plugins/discourse-support-desk/spec/jobs/fetch_linked_file_spec.rb` with stubbed DNS and HTTP: public fetch attaches to the post and keeps the link; HTML page, disallowed extension, over-size and network failure each write an agent-only note with link and reason; retries at +5 and +30 minutes then `gave_up`; private host without approval → `awaiting_approval`, nothing connected; approved private host → `private_network` copy not appended to the post
- [X] T123 [P] [US8] Write `plugins/discourse-support-desk/spec/abuse/linked_file_ssrf_spec.rb` (SC-008, decision D5): trusted public host redirecting to an unapproved private address stops; loopback, link-local and metadata addresses never contacted even for an approved host; a host that resolves public then private is judged on the connected address; an approval for one desk does not apply to another desk or to any other download; and `plugins/discourse-support-desk/spec/leakage/private_copy_spec.rb` (the portal page and JSON show a receipt without URL; the copy is in no customer mail; the agent download endpoint refuses portal sessions and outsiders)

### Implementation for User Story 8

- [X] T124 [P] [US8] Create the `support_desk_linked_files` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_linked_files.rb` and the model `plugins/discourse-support-desk/app/models/discourse_support_desk/linked_file.rb` per `data-model.md` `LinkedFile.ticket_id`, `LinkedFile.post_id`, `LinkedFile.requested_by_id`, `LinkedFile.source_url`, `LinkedFile.source_host`, `LinkedFile.state`, `LinkedFile.origin_class`, `LinkedFile.attempts`, `LinkedFile.failure_reason`, `LinkedFile.upload_id`, `LinkedFile.filename` and `LinkedFile.filesize`
- [X] T125 [P] [US8] Create the `support_desk_file_host_approvals` migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_file_host_approvals.rb` and the model `plugins/discourse-support-desk/app/models/discourse_support_desk/file_host_approval.rb` per `data-model.md` `FileHostApproval.desk_id`, `FileHostApproval.host` and `FileHostApproval.approved_by_id`
- [X] T126 [P] [US8] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/linked_files/host_matcher.rb` (extracts links from a post's raw whose host exactly equals an entry of `data-model.md` `Desk.trusted_file_hosts`) and `plugins/discourse-support-desk/lib/discourse_support_desk/linked_files/fetch_policy.rb` (the `FinalDestination.with_url_policy` block: http/https, standard ports, no credentials; plus the desk's approved hostnames for the C2 allowance)
- [X] T127 [P] [US8] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/linked_files/enqueue.rb`: creates `LinkedFile` rows for matching links in a customer post, applies `support_desk_max_fetches_per_email` and `support_desk_max_fetches_per_requester_per_day`, marks the excess `skipped_limit` with one `limit_reached` system note, enqueues the fetch job
- [X] T128 [US8] Implement `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/fetch_linked_file.rb` per research R17: `FileHelper.download` (follow redirects, `support_desk_linked_file_max_size_mb`) inside the fetch policy and `SSRFDetector.with_private_host_allowance`; `origin_class` from the block's "allowance used" report; public → `UploadCreator` and a system edit appending the upload to the post without revision or notification; private → keep the row only, upload marked secure where supported; rejections by content type, `authorized_extensions` and size; `fetch_failed` system note; re-enqueue at +5 and +30 minutes up to `data-model.md` `LinkedFile.attempts`; `linked_file_fetched` event. Resolve the two "Verify in implementation" items of research R17 (system upload size limit, download timeouts) and apply the named fallback if needed
- [X] T129 [P] [US8] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/linked_files/approve_host.rb` and `revoke_host.rb` (admin only, `StaffActionLogger#log_custom`, pending `awaiting_approval` files re-enqueued on approval) with `POST` and `DELETE /admin/plugins/discourse-support-desk/desks/:desk_id/file-host-approvals` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/file_host_approvals_controller.rb`
- [X] T130 [P] [US8] Implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/linked_files_controller.rb` (`download`: streams the copy, including private-network copies, behind `can_work_support_desk_ticket?`) and add `linked_files` to `plugins/discourse-support-desk/app/serializers/discourse_support_desk/ticket_serializer.rb` and `file_host_approvals` plus hosts `awaiting_approval` to `plugins/discourse-support-desk/app/serializers/discourse_support_desk/desk_serializer.rb`
- [X] T131 [P] [US8] Fill `received_files` (name and size only) in `plugins/discourse-support-desk/lib/discourse_support_desk/portal/ticket_presenter.rb` from `private_network` linked files and show the receipts in `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/tickets/show.html.erb` (FR-043)
- [X] T132 [P] [US8] Build `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-linked-files.gjs` (state, origin, failure reason, agent download) rendered from the ticket sidebar, and the admin approvals list `plugins/discourse-support-desk/admin/assets/javascripts/discourse/components/support-desk-admin-file-host-approvals.gjs`
- [X] T133 [US8] Wire US8: call `LinkedFiles::Enqueue` after `RecordCustomerReply` for email posts in `plugins/discourse-support-desk/plugin.rb`; add download and approval routes to `plugins/discourse-support-desk/config/routes.rb`; add strings (failure reasons, receipt, approval labels) to both locale files under `plugins/discourse-support-desk/config/locales/`

**Checkpoint**: Quickstart scenario 10 passes (steps 3–4 with the trusted list edited in the console until US9); `spec/abuse/linked_file_ssrf_spec.rb` and `spec/leakage/private_copy_spec.rb` are green

---

## Phase 11: User Story 9 - Setting up and running a desk (Priority: P3)

**Goal**: The rest of desk administration beyond creation (done in Phase 2): lead-editable settings with change history, admin-only fields refused for leads, bulk conversion, dashboard, lifecycle events and API key scopes

**Independent Test**: As an admin, enable the feature and create a desk; as a lead, change an SLA target and convert ten existing conversations; confirm references are assigned in creation order (quickstart scenarios 1, 2 and 11)

### Tests for User Story 9 ⚠️

- [X] T134 [P] [US9] Write `plugins/discourse-support-desk/spec/requests/desks_controller_spec.rb`: lead updates each lead-editable field and a `DeskChange` row records who; an agent who is not a lead gets 403; any admin-only key in a lead's body gets 403 and changes nothing (US9 scenario 6); change history endpoint; hostname validation of trusted hosts; a privately resolving host shows as awaiting approval
- [X] T135 [P] [US9] Write `plugins/discourse-support-desk/spec/jobs/convert_topics_spec.rb` (references in `topics.created_at` order under the desk mutex, status Open, author as requester, other non-agent allowed users as participants with source `conversion`, zero mail enqueued to customers, topics that already have a ticket skipped) and `plugins/discourse-support-desk/spec/requests/dashboards_controller_spec.rb` (aggregates; `satisfaction_by_agent` for leads and admins, own row only for agents)
- [X] T136 [P] [US9] Write `plugins/discourse-support-desk/spec/requests/feature_disabled_spec.rb` (with the setting off: every `/support-desk` route 404s, group-inbox mail creates no ticket and gets no subject prefix, no job does work — FR-001), `plugins/discourse-support-desk/spec/requests/api_scopes_spec.rb` (`support_desk:read` allows GETs only; `support_desk:write` the rest; keys limited to the key user's desks — FR-064) and `plugins/discourse-support-desk/spec/leakage/lifecycle_events_spec.rb` (the four events fire with the payload of `contracts/agent-api.md` and carry no note text, author or count)

### Implementation for User Story 9

- [X] T137 [P] [US9] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/desks/update.rb` (lead or admin; only the lead-editable attributes of the Desk section of `data-model.md`, validated per `Desk.sla_policy`, `Desk.reopen_window_days`, `Desk.portal_title`, `Desk.portal_logo_upload_id` and `Desk.trusted_file_hosts`; one `DeskChange` row per changed field) and add `update` (403 on any admin-only key) and `changes` to `plugins/discourse-support-desk/app/controllers/discourse_support_desk/desks_controller.rb`
- [X] T138 [P] [US9] Implement `plugins/discourse-support-desk/app/services/discourse_support_desk/desks/request_conversion.rb` (lead; validates up to 500 `topic_ids` as group-inbox messages of the agent group without a ticket; 202) with `plugins/discourse-support-desk/app/controllers/discourse_support_desk/conversions_controller.rb`, and `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/convert_topics.rb` per research R25 (desk `DistributedMutex`, `Tickets::Create` and `Participants::Add` with `email_suppressed`, `converted` event)
- [X] T139 [P] [US9] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/dashboard_query.rb` (SQL aggregates of research R24) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/dashboards_controller.rb` with the visibility rule of FR-067
- [X] T140 [P] [US9] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/lifecycle_events.rb` (builds the payload of `contracts/agent-api.md` from ticket fields only and calls `DiscourseEvent.trigger` for created, status changed, assigned and solved) and `plugins/discourse-support-desk/lib/discourse_support_desk/discourse_automation/entry_point.rb` (triggerables registered only when the automation plugin is present, as `plugins/discourse-solved` does)
- [X] T141 [US9] Call `LifecycleEvents` from `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/create.rb`, `change_status.rb` and `assign.rb` in the same directory, after the transaction commits
- [X] T142 [P] [US9] Implement `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/backfill_lead_group.rb` (adds a changed lead group to every ticket topic's allowed groups, enqueued by `Desks::AdminUpdate`; research R20) and `plugins/discourse-support-desk/lib/discourse_support_desk/desk_health.rb` (on group update or destroy, sets `data-model.md` `Desk.accepting_mail` false when the agent group loses its incoming address or is deleted, and surfaces an admin dashboard problem; tickets stay readable)
- [X] T143 [P] [US9] Build the desk settings page: `plugins/discourse-support-desk/assets/javascripts/discourse/routes/support-desk-settings.js`, `plugins/discourse-support-desk/assets/javascripts/discourse/templates/support-desk-settings.gjs` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-settings-form.gjs` (FormKit: SLA targets per priority, reopen window, portal title and logo, trusted file hosts with "awaiting admin approval" state, read-only admin-managed fields, change history)
- [X] T144 [P] [US9] Build the dashboard (`plugins/discourse-support-desk/assets/javascripts/discourse/routes/support-desk-dashboard.js`, `plugins/discourse-support-desk/assets/javascripts/discourse/templates/support-desk-dashboard.gjs`, `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-dashboard.gjs`) and the bulk conversion picker `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-conversion.gjs` (leads only)
- [X] T145 [P] [US9] Complete the admin desk page in `plugins/discourse-support-desk/admin/assets/javascripts/discourse/components/support-desk-admin-desk-form.gjs` and `plugins/discourse-support-desk/admin/assets/javascripts/discourse/templates/admin-plugins-show-discourse-support-desk-desks.gjs`: edit agent group, lead group and prefix (prefix locked once the desk has a ticket), with the approvals list from US8
- [X] T146 [US9] Wire US9: in `plugins/discourse-support-desk/plugin.rb` add `add_api_key_scope(:support_desk, …)` with `read` and `write` covering every action in `contracts/agent-api.md`, the group update and destroy handlers for desk health, and the automation entry point; add settings, changes, dashboard and conversion routes to `plugins/discourse-support-desk/config/routes.rb` and `plugins/discourse-support-desk/assets/javascripts/discourse/support-desk-route-map.js`; add strings to both locale files under `plugins/discourse-support-desk/config/locales/`

**Checkpoint**: Quickstart scenarios 1, 2 and 11 pass; all user stories are independently functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Gates for the beta and checks that span stories

- [X] T147 [P] Add `plugins/discourse-support-desk/spec/leakage/marker_sweep_spec.rb`: seed one ticket with marker notes of every `Note.kind` and assert the marker is absent from every mailer output, portal HTML and JSON, the customer PDF and lifecycle payloads in a single sweep (SC-006), so a mail or page added later is covered without a new spec
- [X] T148 [P] Add `plugins/discourse-support-desk/spec/requests/permissions_matrix_spec.rb`: one example per cell of the FR-063 access table for requester, participant, agent, lead and admin
- [X] T149 [P] Add `plugins/discourse-support-desk/spec/requests/query_count_spec.rb`: no N+1 on the agent ticket list, timeline, portal list and portal ticket page as rows grow
- [X] T150 [P] Write `plugins/discourse-support-desk/README.md`: what the plugin does, the three core extension points it relies on, the decisions D1–D7 and P1–P9 that still need sign-off, and how to run the three gating suites
- [X] T151 Review every string in `plugins/discourse-support-desk/config/locales/server.en.yml` and `plugins/discourse-support-desk/config/locales/client.en.yml` for sentence case, placeholders instead of split strings, and unused keys; review `plugins/discourse-support-desk/assets/stylesheets/common/support-desk.scss` and `plugins/discourse-support-desk/assets/stylesheets/portal.scss` against the BEM guideline
- [X] T152 Run the automated checks of `specs/001-support-desk/quickstart.md` (plugin specs, the `abuse`, `leakage` and `macro_parity` suites, the two core spec files, `bin/qunit plugins/discourse-support-desk/test/javascripts`) and fix failures; then run `bin/lint --fix` once on all changed files
- [ ] T153 Walk through manual scenarios 1–11 of `specs/001-support-desk/quickstart.md` in a development site and record deviations as new tasks at the end of this file
- [ ] T154 Run the load check of `specs/001-support-desk/quickstart.md` (SC-005); if p95 exceeds 300 ms add per-session fragment caching keyed by session id and ticket `updated_at` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/tickets_controller.rb` — never a shared key (research R13)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories. C1 blocks US1, US3 and US5; C2 blocks only US8 and C3 only US7, but both are started here because core review has lead time
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
- **Polish (Phase 12)**: Depends on all user stories being complete

### User Story Dependencies

```text
Setup → Foundational ─┬─▶ US1 ─┬─▶ US2 ─┬─▶ US3 ───────────────┐
                      │        │        ├─▶ US4 ─▶ US5         ├─▶ US6 ─▶ US9
                      │        │        ├─▶ US7 (after US4)    │
                      │        │        └─▶ US8 (after US4)    │
                      └────────┴────────────────────────────────┘
```

- **US1 (P1)**: Foundational only. Owns the `Participant` record because routing needs it
- **US2 (P1)**: US1 (tickets must exist; the Merge banner uses US1's service). Owns `ChangeStatus`, notes and the SLA clock that every later story calls
- **US3 (P2)**: US2 (commands call its services). `#macro` stays "not applicable" until US6
- **US4 (P2)**: US2 (`ChangeStatus` for "Mark as solved") and US1 (`RecordCustomerReply`)
- **US5 (P2)**: US4 (sign-in tokens for the "added" email, portal page for removal) and US1
- **US6 (P3)**: US2; the email path of the parity suite needs US3
- **US7 (P3)**: US2 and US4 (rating pages use the portal layout; the oversize fallback points to the portal)
- **US8 (P3)**: US1 and US2 (system notes); the receipt needs US4's presenter
- **US9 (P3)**: its minimum is in Foundational; the remainder needs US2, `Participants::Add` from US5 for conversion and `Desks::AdminUpdate` from US6 for the lead-group backfill

### Within Each User Story

- Tests are written first and fail before implementation
- Migration and model before services; services before controllers and jobs; backend before UI
- The phase's Wire task comes last: it is the only one that edits `plugin.rb`, `config/routes.rb` and the locale files
- Story complete (checkpoint green) before moving to the next priority

### Parallel Opportunities

- Phase 1: the three tasks after the skeleton
- Phase 2: the two core spec tasks together; C2 and C3 while C1 is written; the four record tasks; reference, Guardian extension and base controller
- Every story: all test tasks together; then all tasks marked [P] in the implementation list, which touch disjoint files
- After US2: US3, US4 and US8's backend can be staffed in parallel; after US4: US5 and US7

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Write plugins/discourse-support-desk/spec/lib/inbound/router_spec.rb"
Task: "Write plugins/discourse-support-desk/spec/requests/inbound_email_spec.rb"
Task: "Write plugins/discourse-support-desk/spec/abuse/guessed_reference_spec.rb"
Task: "Write plugins/discourse-support-desk/spec/services/tickets/merge_spec.rb and spec/lib/subject_prefixer_spec.rb"

# Then the independent pieces together:
Task: "Create the support_desk_participants migration and Participant model"
Task: "Implement lib/discourse_support_desk/subject_prefixer.rb"
Task: "Implement lib/discourse_support_desk/inbound/context.rb"
Task: "Implement services tickets/record_customer_reply.rb and tickets/record_auto_reply.rb"
Task: "Implement the acknowledgement mailer, views and job"
```

## Parallel Example: User Story 2

```bash
Task: "Create the support_desk_notes migration and Note model"
Task: "Implement lib/discourse_support_desk/sla/policy.rb and sla/clock.rb"
Task: "Implement serializers for ticket list, ticket, note and event"
Task: "Build the ticket list route and component"
Task: "Build the ticket panel connector and sidebar component"
```

## Parallel Example: User Story 4

```bash
Task: "Create the portal sign-in token migration and model"
Task: "Create the portal session migration and model"
Task: "Implement lib/discourse_support_desk/portal/session_cookie.rb and current_portal_user.rb"
Task: "Implement lib/discourse_support_desk/portal/ticket_presenter.rb"
```

## Parallel Example: User Story 6

```bash
Task: "Create the support_desk_macros migration and Macro model"
Task: "Create the support_desk_sla_rules migration and SlaRule model"
Task: "Implement lib/discourse_support_desk/macros/placeholder_renderer.rb"
Task: "Implement the six action classes under lib/discourse_support_desk/macros/actions/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart scenarios 1–3; the guessed-reference abuse spec is green
5. Demo: mail in, numbered ticket, threaded replies. A desk agents can actually work needs US2 as well, so the first deployable increment for design partners is US1 + US2 (both P1)

### Incremental Delivery

1. Setup + Foundational → an admin can create a desk
2. US1 → tickets and references (MVP)
3. US2 → agents work tickets in Discourse (first increment worth a design-partner trial)
4. US3 → work by email
5. US4 → portal; US5 → participants
6. US6 → macros; US7 → solve flow; US8 → linked files; US9 → settings, conversion, dashboard
7. Polish → the three gating suites green before the 1 Feb 2027 beta (SC-011)

### Parallel Team Strategy

1. Whole team: Setup + Foundational, with one developer driving the core changes through review
2. After US1 and US2 (sequential, shared services): Developer A US3, Developer B US4 then US5, Developer C US8 backend
3. Then: Developer A US6, Developer B US7, Developer C US9

---

## Decisions made without a reviewer

Nobody was available while these tasks were generated. Each choice below should be confirmed together with spec decisions D1–D7 and plan decisions P1–P9.

| # | Decision | Reason |
|---|----------|--------|
| T1 | Test tasks are included and placed first in each story | SC-008 requires a dedicated abuse suite; plan.md and research R26 name three gating suites and core specs; `CLAUDE.md` has a Testing section |
| T2 | Stories are ordered as in spec.md (US4 before US5), not as in plan.md's delivery order (US5 before US4) | Both are P2; the "added" email needs the portal sign-in token and portal removal needs the portal page, so US4 first leaves no forward reference. The portal's "remove participant" action is delivered with US5 |
| T3 | Core changes C2 and C3 stay in the Foundational phase as plan.md says, although they block only US8 and US7 | Core review lead time; a team that wants a faster MVP may defer them without affecting US1–US6 |
| T4 | Desk creation (the minimum of US9) is in Foundational; the admin update of group, prefix and grantable groups is delivered with US6 because US6's independent test needs grantable groups; its UI is finished in US9 | Follows plan.md's "US9 minimum" and keeps US6 testable on its own |
| T5 | The `Participant` record is created in US1 rather than US5 | Subject-reference routing (FR-012) must know who is on a ticket |
| T6 | `.specify/memory/constitution.md` is still the unfilled template; the gates used are G1–G11 from plan.md | `/speckit-constitution` is a separate step and was not run |
| T7 | No task touches the JSON:API Kit or the service framework; a task that would need to must stop and go through `@discourse/dev-xp` | `CLAUDE.md` rule; plan gate G1 |
| T8 | Core changes C1 and C2 are tasks here although nobody has yet reviewed them; their paths have no `CODEOWNERS` entry | They are required by the spec's Dependencies section; they still need normal core review before merge, and C2 a security review |
| I1 | Registered the plugin as a bundled plugin: `.gitignore`, `tsconfig.json`, `config/official_plugins.json`, `.github/labeler.yml`, `translator.yml`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`; added `prawn` to `Gemfile` | Every bundled plugin has these entries; without them the plugin is ignored by git, the type check and the JS workspace |
| I2 | T153 is left unchecked. Scenarios 1–11 are exercised by request, job, mailer and browser (system) specs, but nobody clicked through them in a development site | A manual walkthrough needs a person and a site with working mail; automated coverage is not the same thing |
| I3 | T154 is left unchecked. Only a test-environment proxy was run (240 portal views over 40 sessions: median 17 ms, p95 28 ms, no foreign references, no cached responses). No fragment caching was added | The task asks for a production-like environment with the anonymous cache and ~5,200 views over 20 minutes, which was not available |
| I4 | T015: the "20 concurrent creations" case is tested as 20 sequential allocations; allocation is a single `UPDATE … RETURNING` statement | Transactional specs cannot share fixtures across connections; atomicity comes from the single statement |
| I5 | Portal and rating controllers inherit `ActionController::Base`, not `ApplicationController`, and gate on the plugin through a local `requires_plugin` concern (`lib/discourse_support_desk/portal/plugin_gate.rb`); portal CSS is inlined in the layout | Portal pages must not load the forum session, the app shell or the anonymous cache path (FR isolation, research R13) |
| I6 | Staff controllers use `before_action :ensure_logged_in` in the base controller | `requires_login` is not inherited by subclasses, which left anonymous requests unguarded |
| I7 | Anonymous or non-JSON requests to staff endpoints and the transcript download answer 404, and those controllers skip `check_xhr` | Otherwise the app shell is served instead of the PDF or the error |
| I8 | Transcript PDF uses bundled DejaVu fonts; CJK text needs a fallback font and RTL text is not shaped | Prawn's built-in fonts cannot render non-Latin text; full shaping is out of scope for the beta |
| I9 | The transcript is attached up to 5 MB when `email_total_attachment_size_limit_kb` is 0; above the limit the mail carries the download link only | The site default of 0 would otherwise mean no transcript is ever attached |
| I10 | The solved mail's parts are regrouped into multipart/mixed around multipart/alternative in a `before_email_send` handler | Core's sender expects a flat alternative and failed on a pre-nested message |
| I11 | Macro action `add_tags` only applies tags that already exist; `add_note` is idempotent on identical text; SLA-rule macros reply as the system user; merge moves posts as the system user | Keeps the four application paths identical and avoids agents creating tags or duplicate notes through macros |
| I12 | Macro placeholders are replaced as plain text, but emoji shortcodes inside a value still render | Escaping covers Markdown, mentions and HTML; emoji are harmless |
| I13 | Search filter `ticket:SD-n` works in personal-message search only | Tickets are personal messages; the filter has no meaning elsewhere |
| I14 | Held-email reasons include `no_requester`; mail failing DMARC is rejected by core before the plugin sees it rather than held | Core's existing check runs first and changing it would be a wider core change |
| I15 | Admin desk list is served at `/admin/plugins/discourse-support-desk/desks.json`, with HTML routes pointing at `admin/plugins#index`; admin Ember files follow the `admin-plugins/show/…` layout used by other bundled plugins rather than the file names in the tasks | Needed for page reloads on admin routes; matches repository convention |
| I16 | Added `conversions#index` (list of convertible conversations); conversion answers 202 with a JSON body | The conversion UI needs the list; the client's ajax layer fails on an empty 202 |
| I17 | Hosts awaiting admin approval are found with a cached DNS lookup; the fetch policy resolves DNS and validates on every redirect hop; linked files are capped at the site attachment limit with a 30 s read timeout | A redirect to a host resolving to a private address must be refused before connecting (FR linked files, CLAUDE.md SSRF rule) |
| I18 | SLA rules are shown to leads only; the note editor is a FormKit textarea, not the composer; the assignee is picked with the user chooser | The SLA rule endpoints are lead-only; a separate editor keeps notes out of the customer-reply path |
| I19 | Files beyond the task list: `support-desk-nav`, `support-desk-macros`, `lib/support-desk-options.js`, `model-types.ts`, three initializers, `spec/system/desk_pages_spec.rb`, page objects, `README.md` | Needed to wire the UI and to type the serializer field added to topics (CLAUDE.md "model types follow the server") |
| I20 | A missing inbound address is reported through a problem check, not an ad-hoc dashboard message | Problem checks are the current mechanism for admin dashboard warnings |
| I21 | `bin/lint` was not usable because it skips plugins not yet committed; rubocop, syntax_tree, prettier, eslint, stylelint, yaml and i18n lint were run directly on the changed files. Table-driven specs carry an inline `Discourse/NoIterationOverRSpecDefinitions` disable | Same linters as `bin/lint`; the inline disable is the pattern other bundled plugins use for example tables |

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence

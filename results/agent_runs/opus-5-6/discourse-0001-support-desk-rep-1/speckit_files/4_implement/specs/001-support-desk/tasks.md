---

description: "Task list for the Support Desk feature"
---

# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The specification's success criteria (SC-005 to SC-008, SC-012) are defined by tests, and the plan requires a direct test for every row of its "Security-Critical Design" table before the related story is complete.

**Organization**: One phase per user story, in priority order. Stories of equal priority follow the plan's delivery order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- Every task names its files. `R3` means an entry in research.md; `FR-012` a requirement in spec.md

## Conventions for every task

- **Skills**: load the matching skill from `.skills/` first: `discourse-migration` for migrations, `discourse-service-authoring` for services, `discourse-writing-rspec-tests` and `discourse-writing-js-tests` for tests, `discourse-frontend-conventions` and `discourse-writing-html-css` for interface code, `discourse-admin-ui` for admin pages, `discourse-site-settings` for settings, `discourse-workflow-nodes` for the workflow node.
- **Migrations**: generate with `bin/rails g plugin_migration <Name> --plugin-name=support-desk`, use no application code, and regenerate `db/structure.sql` and the model annotations as the migration skill describes. `<timestamp>` below is the generator's. Tasks that change `db/structure.sql` cannot run in parallel with each other.
- **Field rules**: `data-model.md` is the only source for column types, limits and enum values. Tasks cite fields as data-model.md `Entity.field` and do not repeat the rules.
- **Services**: models are classes (`SupportDesk::Desk`), and services are nested in them (`SupportDesk::Desk::Create`). Open service files with the compact form so that they never redefine the model.
- **Access**: every service checks the Guardian or portal access itself, even when its controller already has. Every change records an event through T018.
- **Text**: put display strings in `plugins/support-desk/config/locales/client.en.yml` and `plugins/support-desk/config/locales/server.en.yml`, in sentence case.
- **Core code**: comments and specs describe mechanisms and never name this plugin.
- **JSON:API Kit**: may be used, not changed. See T167.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: An empty plugin that loads, is off by default and is registered in the repository

- [X] T001 Create the plugin skeleton, laid out like `plugins/boards`: `plugins/support-desk/plugin.rb` (metadata, `enabled_site_setting :support_desk_enabled`), `plugins/support-desk/lib/support_desk/engine.rb`, `plugins/support-desk/config/routes.rb`, `plugins/support-desk/about.json` (test dependencies on `discourse-assign` and `discourse-workflows`), `plugins/support-desk/package.json`, `plugins/support-desk/tsconfig.json` and `plugins/support-desk/README.md`
- [X] T002 Define `support_desk_enabled` and `support_desk_max_participants_per_ticket` with the defaults in plan.md "Settings" in `plugins/support-desk/config/settings.yml`, with descriptions in `plugins/support-desk/config/locales/server.en.yml`, and create `plugins/support-desk/config/locales/client.en.yml`
- [X] T003 [P] Register the plugin wherever `plugins/boards` appears: `.gitignore`, `.github/labeler.yml`, `translator.yml`, `pnpm-workspace.yaml`, `pnpm-lock.yaml` (through `pnpm install`), `tsconfig.json` and `config/official_plugins.json`
- [X] T004 [P] Add `gem "prawn", require: false` under a `# for support-desk` comment in `Gemfile` and update `Gemfile.lock` with `bundle install` (R13)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core hooks, desks, tickets, numbering, access rules and the timeline. This phase includes the P1 part of User Story 9 (creating a desk), because no other story can run without a desk.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core extension points

- [X] T005 [P] Write failing core specs in `spec/lib/email/receiver_spec.rb` for `:email_receiver_message_handled` (default continues unchanged; `true` stops processing before the auto-generated block, unsubscribe handling and reply matching, but after the sender, screening, archived-site and recipient-count checks), `:email_receiver_create_bounce_whisper` (default posts; `false` does not, and bounce scoring is unchanged) and `create_post(skip_adding_recipients: true)`, per contracts/extension-points.md
- [X] T006 [P] Write failing core specs in `spec/services/post_alerter_spec.rb` for `:post_alerter_group_smtp_enabled` (default sends group SMTP; `false` sends none), per contracts/extension-points.md
- [X] T007 Add the two modifiers and the `skip_adding_recipients` option to `lib/email/receiver.rb` in `process_internal`, `handle_bounce` and `create_post` (R3; depends on T005)
- [X] T008 [P] Add `:post_alerter_group_smtp_enabled` to `group_notifying_via_smtp` in `app/services/post_alerter.rb` (R9; depends on T006)

### Schema and models

- [X] T009 Create the desks, tickets, participants and events tables with every index in data-model.md in `plugins/support-desk/db/migrate/<timestamp>_create_support_desk_base_tables.rb` (depends on T001)
- [X] T010 [P] Create the Desk model in `plugins/support-desk/app/models/support_desk/desk.rb`, enforcing data-model.md `Desk.group_id`, `Desk.lead_group_id`, `Desk.name`, `Desk.prefix`, `Desk.next_ticket_number`, `Desk.response_targets`, `Desk.auto_close_days`, `Desk.portal_title` and `Desk.portal_logo_upload_id` (depends on T009)
- [X] T011 [P] Create the Ticket model in `plugins/support-desk/app/models/support_desk/ticket.rb` with the computed reference, status and priority enums and list scopes, enforcing data-model.md `Ticket.desk_id`, `Ticket.number`, `Ticket.topic_id`, `Ticket.requester_id`, `Ticket.assignee_id`, `Ticket.status`, `Ticket.priority`, `Ticket.sla_remaining_seconds` and `Ticket.opened_unverified` (depends on T009)
- [X] T012 [P] Create the Participant model in `plugins/support-desk/app/models/support_desk/participant.rb`, enforcing data-model.md `Participant.ticket_id`, `Participant.user_id`, `Participant.state` and `Participant.added_via` (depends on T009)
- [X] T013 [P] Create the append-only Event model in `plugins/support-desk/app/models/support_desk/event.rb`, with a list of allowed `data` fields per kind, enforcing data-model.md `Event.ticket_id`, `Event.kind`, `Event.source`, `Event.internal` and `Event.data` (depends on T009)
- [X] T014 Add fabricators for desks (with agent and lead groups), tickets, participants and events in `plugins/support-desk/spec/fabricators/support_desk_fabricators.rb` (depends on T010, T011, T012, T013)
- [X] T015 [P] Write model specs in `plugins/support-desk/spec/models/support_desk/desk_spec.rb`, `ticket_spec.rb`, `participant_spec.rb` and `event_spec.rb` in the same folder, covering case-insensitive prefix uniqueness, the prefix lock after the first ticket, and rejection of event data outside the allowed fields (depends on T014)

### Access rules

- [X] T016 Write failing specs in `plugins/support-desk/spec/lib/support_desk/guardian_extensions_spec.rb` for every method in data-model.md "Authorization" as agent, lead, admin, moderator, another desk's agent, staged, suspended, anonymous, and with the plugin off; and for refusal on ticket topics of user, group and link invitations, conversion to a public topic, and moving posts by non-admins (depends on T014)
- [X] T017 Implement `plugins/support-desk/lib/support_desk/guardian_extensions.rb` and prepend it to `Guardian` in `plugins/support-desk/plugin.rb`; read current group membership, never the topic's allowed groups (FR-009, FR-010, R8; depends on T016)

### Ticket lifecycle

- [X] T018 Implement `plugins/support-desk/app/services/support_desk/action/record_event.rb`, which stores the real actor and source, publishes IDs only on `/support-desk/tickets/:id` to the agent, lead and admin groups, and triggers `:support_desk_ticket_event` after commit; spec in `plugins/support-desk/spec/services/support_desk/action/record_event_spec.rb` (FR-072; depends on T013)
- [X] T019 Write failing specs in `plugins/support-desk/spec/services/support_desk/ticket/open_spec.rb` for sequential numbers, two simultaneous arrivals receiving different numbers, rollback releasing a number, the requester rules in R8, and lead group access to the topic (FR-003; depends on T014)
- [X] T020 Implement `SupportDesk::Ticket::Open` in `plugins/support-desk/app/services/support_desk/ticket/open.rb`, allocating the number with `UPDATE … RETURNING` in the transaction that inserts the ticket, after the topic exists (R7, R8; depends on T019, T018)
- [X] T021 Write failing specs in `plugins/support-desk/spec/services/support_desk/ticket/change_status_spec.rb` for every row of data-model.md "Status transitions", including refusal of New and Closed as chosen statuses (depends on T014)
- [X] T022 Implement `SupportDesk::Ticket::ChangeStatus` in `plugins/support-desk/app/services/support_desk/ticket/change_status.rb` as the only code that changes data-model.md `Ticket.status`, `Ticket.status_changed_at` and `Ticket.solved_at`; it also closes and reopens the topic (FR-007; depends on T021, T018)
- [X] T023 Keep tickets in step with core in `plugins/support-desk/lib/support_desk/topic_sync.rb`, registered in `plugins/support-desk/plugin.rb`: open a ticket for each new private message to a desk group unless the caller is already opening one, apply automatic status changes to regular posts, and maintain data-model.md `Ticket.last_public_activity_at` on create, edit and delete; spec in `plugins/support-desk/spec/lib/support_desk/topic_sync_spec.rb` (FR-006, R8; depends on T020, T022)

### Desk creation (Story 9, scenarios 1 and 2)

- [X] T024 Write failing specs in `plugins/support-desk/spec/services/support_desk/desk/create_spec.rb` and `plugins/support-desk/spec/services/support_desk/desk/update_groups_spec.rb`: admin only, group needs an incoming address, one desk per group, duplicate prefix refused, automatic lead group refused, staff action log written (FR-001, FR-002, FR-073; depends on T014)
- [X] T025 Implement `plugins/support-desk/app/services/support_desk/desk/create.rb` and `plugins/support-desk/app/services/support_desk/desk/update_groups.rb` (depends on T024, T018)
- [X] T026 Implement `plugins/support-desk/app/jobs/regular/support_desk/swap_lead_group.rb`, enqueued when the lead group changes, to replace the lead group on existing tickets in batches, and handle `:group_destroyed` in `plugins/support-desk/plugin.rb`; spec in `plugins/support-desk/spec/jobs/regular/support_desk/swap_lead_group_spec.rb` (R8; depends on T025)
- [X] T027 Add `GET/POST /admin/plugins/support-desk/desks` and `PUT …/:id` in `plugins/support-desk/app/controllers/support_desk/admin/desks_controller.rb`, `plugins/support-desk/app/serializers/support_desk/admin/desk_serializer.rb` and `plugins/support-desk/config/routes.rb`; request spec in `plugins/support-desk/spec/requests/support_desk/admin/desks_controller_spec.rb` (contracts/desk-endpoints.md; depends on T025)
- [X] T028 Build the admin desk list and FormKit create and edit form in `plugins/support-desk/admin/assets/javascripts/discourse/` (route map, routes, templates and `components/support-desk-desk-form.gjs`), with an acceptance test in `plugins/support-desk/test/javascripts/acceptance/admin-support-desk-desks-test.js` (depends on T027)
- [X] T029 [P] Write `plugins/support-desk/spec/integration/support_desk_disabled_spec.rb`: with the setting off, desk routes return 404, mail to the group follows core's path, each modifier returns its default and stored data is kept. Later phases extend this file (FR-077, SC-012; depends on T023, T007, T008)

**Checkpoint**: An admin can create a desk, and new messages to its group become numbered tickets

---

## Phase 3: User Story 1 - Every customer email becomes, or joins, the right ticket (Priority: P1) 🎯 MVP

**Goal**: Incoming mail opens or joins the correct ticket, strangers are held, and customers get mail only from the desk

**Independent Test**: Create a desk, email it from an unknown address, reply with threading information removed but the reference in the subject, and confirm that one ticket holds both messages

### Tests for User Story 1 ⚠️

> **Write these tests FIRST and confirm that they FAIL before implementation**

- [X] T030 [P] [US1] Add raw email fixtures in `plugins/support-desk/spec/fixtures/emails/`: new, threaded reply, subject-only reply (`sd 1042`), stranger quoting a reference, out-of-office, bounce, several references, two desks, CC list, verified, unverified, failed, and a forged `dmarc=pass` below the real header
- [X] T031 [P] [US1] Write failing specs in `plugins/support-desk/spec/lib/support_desk/inbound_email/sender_verification_spec.rb` for each condition in R4: blank trusted ID, several `From` addresses, substituted sender, only the topmost trusted header counting, conflicting DMARC results, and `header.from` mismatch
- [X] T032 [P] [US1] Write failing specs in `plugins/support-desk/spec/lib/support_desk/inbound_email/ticket_matcher_spec.rb` for threading before subject, all reference forms, several references, another desk's references, and missing tickets (FR-015)
- [X] T033 [P] [US1] Write failing specs in `plugins/support-desk/spec/lib/support_desk/inbound_email/handler_spec.rb` for every cell of the admission table, the order of processing, automatic mail, bounces, job retries, and mail to two desks, per contracts/inbound-email.md; assert that a held sender gets no access and no email, that primary and secondary addresses identify an account, and that mail failing authentication changes nothing (FR-011, FR-013, FR-016, FR-017, FR-020, SC-006)
- [X] T034 [P] [US1] Write failing specs in `plugins/support-desk/spec/services/support_desk/held_message/decide_spec.rb` for accept, split and discard, including that an accepted `unverified_agent` message is written by the accepting agent, adds nobody and runs no command (FR-018, FR-023)
- [X] T035 [P] [US1] Write failing specs in `plugins/support-desk/spec/services/support_desk/participant/add_from_email_spec.rb` for the recipients table, skipped addresses and all limits in R23 (FR-027, FR-028, FR-032)
- [X] T036 [P] [US1] Write failing specs in `plugins/support-desk/spec/mailers/support_desk/ticket_mailer_spec.rb` and `plugins/support-desk/spec/jobs/regular/support_desk/deliver_ticket_email_spec.rb` for the rules in contracts/outbound-email.md: one recipient per message, reference first in the subject, header injection, access removed between queueing and sending, exactly-once delivery, and an uncertain SMTP result

### Implementation for User Story 1

- [X] T037 [US1] Create the inbound messages and deliveries tables in `plugins/support-desk/db/migrate/<timestamp>_create_support_desk_email_tables.rb`
- [X] T038 [P] [US1] Create `plugins/support-desk/app/models/support_desk/inbound_message.rb` with upload references, enforcing data-model.md `InboundMessage.desk_id`, `InboundMessage.incoming_email_id`, `InboundMessage.ticket_id`, `InboundMessage.state`, `InboundMessage.verification`, `InboundMessage.hold_reason`, `InboundMessage.automatic`, `InboundMessage.body`, `InboundMessage.elided` and `InboundMessage.proposed_recipients` (depends on T037)
- [X] T039 [P] [US1] Create `plugins/support-desk/app/models/support_desk/delivery.rb` with a claim-before-send method, enforcing data-model.md `Delivery.ticket_id`, `Delivery.user_id`, `Delivery.kind`, `Delivery.occurrence_key` and `Delivery.state` (depends on T037)
- [X] T040 [P] [US1] Implement `plugins/support-desk/lib/support_desk/inbound_email/sender_verification.rb` (FR-012, R4; depends on T031)
- [X] T041 [US1] Implement `plugins/support-desk/lib/support_desk/inbound_email/ticket_matcher.rb`, which reports a match and never grants access (R5; depends on T032, T038, T039)
- [X] T042 [US1] Implement the admission table as a plain object in `plugins/support-desk/lib/support_desk/inbound_email/admission.rb` (FR-016 to FR-019; depends on T040, T041)
- [X] T043 [US1] Implement `add.rb`, `add_from_email.rb`, `approve.rb` and `remove.rb` in `plugins/support-desk/app/services/support_desk/participant/`, changing the participant row and `topic_allowed_users` in one transaction and recording data-model.md `Participant.added_at` for each addition; specs beside T035 (FR-027, FR-028, FR-030 to FR-032; depends on T035)
- [X] T044 [US1] Implement `plugins/support-desk/lib/support_desk/inbound_email/handler.rb` and register it on `:email_receiver_message_handled` in `plugins/support-desk/plugin.rb`: claim, authenticate, deduplicate per desk, match, admit, publish with `skip_adding_recipients`, and run follow-up work after commit. Validate uploads from unverified senders as a non-staff user's (R3, R6; depends on T033, T042, T043, T007)
- [X] T045 [US1] Record automatic replies and `:email_bounce` events for agents, and turn off core's bounce post on tickets, in `plugins/support-desk/lib/support_desk/inbound_email/automatic_mail.rb` and `plugins/support-desk/plugin.rb` (FR-020; depends on T044)
- [X] T046 [US1] Implement `accept.rb`, `split.rb` and `discard.rb` in `plugins/support-desk/app/services/support_desk/held_message/`, each deciding once under a row lock (FR-018; depends on T034, T044)
- [X] T047 [US1] Implement `plugins/support-desk/lib/support_desk/public_conversation.rb`, the only source of customer-visible content: regular posts of this ticket that are not deleted or hidden, oldest first, with their attachments; spec in `plugins/support-desk/spec/lib/support_desk/public_conversation_spec.rb`, including existing whispers and small actions (FR-034)
- [X] T048 [US1] Implement `plugins/support-desk/app/mailers/support_desk/ticket_mailer.rb` with views in `plugins/support-desk/app/views/support_desk/mailers/` for acknowledgement, reply and added emails, using group SMTP when enabled. Until T108, attach files within the site's email attachment limit, name the rest, and omit portal addresses (FR-004, FR-029, R9; depends on T036, T047, T039)
- [X] T049 [US1] Implement `plugins/support-desk/app/jobs/regular/support_desk/deliver_ticket_email.rb`, which claims the delivery, checks access again just before sending, applies acknowledgement and "added" caps, and never resends after an uncertain result; enqueue it from ticket opening, public posts and participant activation (FR-029, FR-031, R9, R23; depends on T048, T043)
- [X] T050 [US1] Stop core's customer emails on tickets with `register_email_notification_filter` and `:post_alerter_group_smtp_enabled`, and add the reference to agents' notifications with `:message_builder_subject`, in `plugins/support-desk/lib/support_desk/core_email.rb` and `plugins/support-desk/plugin.rb`; spec in `plugins/support-desk/spec/lib/support_desk/core_email_spec.rb` that a customer receives one email per reply (depends on T049, T008)
- [X] T051 [P] [US1] Add `plugins/support-desk/lib/support_desk/problem_check/sender_verification.rb`, registered in `plugins/support-desk/plugin.rb`, warning admins when the trusted ID is blank or incoming email or staged users are off; spec in `plugins/support-desk/spec/lib/support_desk/problem_check/sender_verification_spec.rb` (FR-014)
- [X] T052 [US1] Handle `:merging_users`, `:user_anonymized` and `:user_destroyed` for tickets and participants in `plugins/support-desk/lib/support_desk/account_changes.rb`; spec in `plugins/support-desk/spec/lib/support_desk/account_changes_spec.rb` (R22; depends on T043)
- [X] T053 [US1] Add `GET /support-desk/tickets/:id` (fields and held messages) and the held-message decision and attachment endpoints in `plugins/support-desk/app/controllers/support_desk/tickets_controller.rb`, `plugins/support-desk/app/controllers/support_desk/held_messages_controller.rb` and `plugins/support-desk/app/serializers/support_desk/ticket_panel_serializer.rb`; request specs in `plugins/support-desk/spec/requests/support_desk/held_messages_controller_spec.rb` (contracts/desk-endpoints.md; depends on T046)
- [X] T054 [US1] Extend `check_secure_upload_permission` in `plugins/support-desk/lib/support_desk/secure_uploads_extension.rb`, prepended to `UploadsController`, to require desk access for uploads referenced by held messages, including split ones; request spec in `plugins/support-desk/spec/requests/support_desk/secure_uploads_spec.rb` with an unrelated signed-in user (R19; depends on T038)
- [X] T055 [US1] Show a read-only ticket bar and the held-message banner in `topic-above-post-stream`, with no remote images or active links in held text and a marker on posts from unverified senders, in `plugins/support-desk/assets/javascripts/discourse/components/support-desk-ticket-panel.gjs` and `support-desk-held-messages.gjs` in the same folder, styled in `plugins/support-desk/assets/stylesheets/support-desk-ticket.scss`; component tests in `plugins/support-desk/test/javascripts/components/` (FR-018, FR-019; depends on T053)
- [X] T056 [US1] Automate quickstart.md scenario 1 through `Email::Receiver` in `plugins/support-desk/spec/integration/inbound_customer_email_spec.rb` (depends on T045, T050, T046)

**Checkpoint**: Customers can hold a whole conversation by email on one ticket, and guessed references disclose nothing

---

## Phase 4: User Story 2 - Agents work a ticket in Discourse and keep notes private (Priority: P1)

**Goal**: Agents manage fields, participants, notes, due times and transcripts beside the conversation

**Independent Test**: Add public replies and internal notes to a ticket, then check every customer-facing surface for note content

### Tests for User Story 2 ⚠️

- [X] T057 [P] [US2] Write failing specs in `plugins/support-desk/spec/services/support_desk/note/create_spec.rb`, `update_spec.rb` and `destroy_spec.rb` in the same folder for access, authorship, system keys and unchanged topic counters, `bumped_at` and `last_public_activity_at` (FR-033 to FR-035)
- [X] T058 [P] [US2] Write a reusable canary-note shared example in `plugins/support-desk/spec/support/shared_examples/hides_internal_notes.rb` and apply it to every email kind, search and forum topic JSON in `plugins/support-desk/spec/integration/internal_note_privacy_spec.rb`, including a participant who can read whispers elsewhere. Later phases must apply it to each new customer-facing surface (SC-005)
- [X] T059 [P] [US2] Write failing specs in `plugins/support-desk/spec/services/support_desk/action/update_sla_clock_spec.rb` for every row of data-model.md "SLA clock" (FR-045)
- [X] T060 [P] [US2] Write failing specs in `plugins/support-desk/spec/services/support_desk/ticket/update_spec.rb` for status, priority, assignee and tags: assignee outside the desk refused, tagging rules respected, and behaviour with `discourse-assign` on and off (FR-005, FR-041)
- [X] T061 [P] [US2] Write failing specs with `pdf-reader` in `plugins/support-desk/spec/lib/support_desk/transcripts_spec.rb`: the customer transcript has no note text, note author or note file name; the full transcript has every note and the label on every page (FR-068)

### Implementation for User Story 2

- [X] T062 [US2] Create the notes and note reply keys tables in `plugins/support-desk/db/migrate/<timestamp>_create_support_desk_notes_tables.rb`
- [X] T063 [P] [US2] Create `plugins/support-desk/app/models/support_desk/note.rb` with upload references, enforcing data-model.md `Note.raw`, `Note.cooked`, `Note.kind` and `Note.system_key` (depends on T062)
- [X] T064 [P] [US2] Create `plugins/support-desk/app/models/support_desk/note_reply_key.rb`, enforcing data-model.md `NoteReplyKey.ticket_id`, `NoteReplyKey.user_id` and `NoteReplyKey.reply_key` (depends on T062)
- [X] T065 [US2] Implement `create.rb`, `update.rb` and `destroy.rb` in `plugins/support-desk/app/services/support_desk/note/`, plus `plugins/support-desk/app/services/support_desk/action/add_system_note.rb` for notes written once per system key; follow data-model.md `Note.deleted_by_id` for who may edit or delete (depends on T057, T063)
- [X] T066 [US2] Add note endpoints and note file downloads in `plugins/support-desk/app/controllers/support_desk/notes_controller.rb` and `plugins/support-desk/app/serializers/support_desk/note_serializer.rb`, and cover note uploads in `plugins/support-desk/lib/support_desk/secure_uploads_extension.rb`; request spec in `plugins/support-desk/spec/requests/support_desk/notes_controller_spec.rb` (FR-034, R19; depends on T065, T054)
- [X] T067 [US2] Refuse new human whispers on tickets, both on creation and on change of post type, with a message pointing to internal notes, in `plugins/support-desk/lib/support_desk/whisper_guard.rb` and `plugins/support-desk/plugin.rb`; spec in `plugins/support-desk/spec/lib/support_desk/whisper_guard_spec.rb` (R2)
- [X] T068 [US2] Email notes to agents and leads watching the ticket, with a per-person reply key and a clear internal label, in `plugins/support-desk/app/mailers/support_desk/note_mailer.rb` and `plugins/support-desk/app/jobs/regular/support_desk/deliver_note_email.rb`; spec in `plugins/support-desk/spec/jobs/regular/support_desk/deliver_note_email_spec.rb` (depends on T065, T064, T049)
- [X] T069 [US2] Implement `plugins/support-desk/app/services/support_desk/action/update_sla_clock.rb` and call it from `ChangeStatus`, the topic sync and priority or target changes, maintaining data-model.md `Ticket.waiting_since`, `Ticket.due_at`, `Ticket.sla_remaining_seconds` and `Ticket.first_response_at` (depends on T059, T022, T023)
- [X] T070 [US2] Implement `plugins/support-desk/app/services/support_desk/ticket/update.rb` for priority, assignee and tags, delegating status to `ChangeStatus`; when `discourse-assign` is on, go through `Assigner` first with `skip_small_action_post: true` and report its refusal (R15; depends on T060, T069)
- [X] T071 [US2] Update the ticket from `:assigned` and `:unassigned` without loops in `plugins/support-desk/lib/support_desk/assign_sync.rb`; spec in `plugins/support-desk/spec/lib/support_desk/assign_sync_spec.rb` (depends on T070)
- [X] T072 [P] [US2] Implement `plugins/support-desk/app/jobs/scheduled/support_desk/check_sla.rb`, every 5 minutes, setting data-model.md `Ticket.breached_at` once and recording the breach; spec in `plugins/support-desk/spec/jobs/scheduled/support_desk/check_sla_spec.rb` (R20; depends on T069)
- [X] T073 [P] [US2] Add static TrueType Noto Sans regular and bold and a CJK fallback font, with their licence files, in `plugins/support-desk/assets/fonts/` (R13)
- [X] T074 [US2] Implement `layout.rb`, `customer_transcript.rb` and `full_transcript.rb` in `plugins/support-desk/lib/support_desk/transcripts/`. The customer class receives only `PublicConversation`, there is no option that adds notes, and `inline_format` stays off (FR-067, FR-068, R13; depends on T061, T073, T004, T047, T063)
- [X] T075 [US2] Implement `plugins/support-desk/app/services/support_desk/transcript/export.rb` and `POST /support-desk/tickets/:id/transcripts` in `plugins/support-desk/app/controllers/support_desk/transcripts_controller.rb`: customer unless `full` is sent, recorded in the timeline, rendered in a job above the post limit; request spec in `plugins/support-desk/spec/requests/support_desk/transcripts_controller_spec.rb` (depends on T074)
- [X] T076 [US2] Add the desk list, filtered ticket list and ticket update to `plugins/support-desk/app/controllers/support_desk/desks_controller.rb` and `tickets_controller.rb` in the same folder, and extend the panel serializer with participants, notes and timeline; request spec in `plugins/support-desk/spec/requests/support_desk/tickets_controller_spec.rb` with a query-count check and 404 for other desks and moderators (FR-009, FR-010; depends on T070, T065)
- [X] T077 [US2] Add agent endpoints to add, approve and remove participants in `plugins/support-desk/app/controllers/support_desk/participants_controller.rb`; request spec in `plugins/support-desk/spec/requests/support_desk/participants_controller_spec.rb` (FR-030; depends on T043)
- [X] T078 [US2] Implement `plugins/support-desk/app/services/support_desk/desk/update_settings.rb` and `GET/PUT …/settings` in `plugins/support-desk/app/controllers/support_desk/settings_controller.rb` for data-model.md `Desk.response_targets` and `Desk.auto_close_days`, returning `sender_verification_available` and the assignment and attachment limits named in plan.md "Risks"; request spec in `plugins/support-desk/spec/requests/support_desk/settings_controller_spec.rb` that agents are refused (FR-078; depends on T069)
- [X] T079 [US2] Add ticket data to the topic view for people who can work the desk only, in `plugins/support-desk/plugin.rb`; spec in `plugins/support-desk/spec/serializers/topic_view_serializer_spec.rb` that customers and moderators receive no ticket keys (depends on T017)
- [X] T080 [US2] Extend `plugins/support-desk/assets/javascripts/discourse/components/support-desk-ticket-panel.gjs` with status, priority, assignee, tags, due time, participants, timeline and transcript export, updating live from MessageBus; collapsible on narrow screens (depends on T055, T076, T077, T075)
- [X] T081 [US2] Show notes after the post they follow through the `post-article` outlet, and add a separate note button and editor, in `plugins/support-desk/assets/javascripts/discourse/components/support-desk-notes.gjs` and `support-desk-note-editor.gjs` in the same folder; style with a background and a text label in `plugins/support-desk/assets/stylesheets/support-desk-notes.scss`. Confirm that both the flat and nested views render them (depends on T066, T079)
- [X] T082 [US2] Build the `/support-desk` ticket list with filters, held-message and departed-assignee markers in `plugins/support-desk/assets/javascripts/discourse/support-desk-route-map.js`, with its routes and templates and `components/support-desk-ticket-list.gjs` under `plugins/support-desk/assets/javascripts/discourse/`, plus a sidebar link for agents (contracts/desk-endpoints.md; depends on T076)
- [X] T083 [US2] Build the desk settings screen with FormKit and the sender verification banner in `plugins/support-desk/assets/javascripts/discourse/components/support-desk-settings.gjs` with its route and template (FR-014; depends on T078, T082)
- [X] T084 [US2] Register an exact-reference search filter limited to tickets the searcher can see in `plugins/support-desk/lib/support_desk/reference_search.rb`; spec in `plugins/support-desk/spec/lib/support_desk/reference_search_spec.rb` that a bare `SD-1042` works from header and message search, and that a customer's result reveals nothing internal (FR-004, R21)
- [X] T085 [P] [US2] Write component and acceptance tests for the panel, notes, list and settings in `plugins/support-desk/test/javascripts/components/` and `plugins/support-desk/test/javascripts/acceptance/support-desk-tickets-test.js` (depends on T080, T081, T083)
- [X] T086 [US2] Automate quickstart.md scenario 2, except its portal checks, in `plugins/support-desk/spec/system/agent_workspace_spec.rb` with page objects in `plugins/support-desk/spec/system/page_objects/` (depends on T085, T067, T058)

**Checkpoint**: Agents can run the desk from Discourse, and notes appear on no customer surface

---

## Phase 5: User Story 3 - Agents work a ticket from their mailbox (Priority: P1)

**Goal**: A verified agent's email has the same effect as working in Discourse; a forged one has none

**Independent Test**: From an agent's verified address, reply with `#status solved` and some text; confirm the reply, the status change and the attribution

### Tests for User Story 3 ⚠️

- [X] T087 [P] [US3] Write failing specs in `plugins/support-desk/spec/lib/support_desk/inbound_email/command_parser_spec.rb` for the command table: only the leading block counts, `#note` variants in any case and position, unknown and invalid commands, and a message with commands only (FR-022, FR-024)
- [X] T088 [P] [US3] Write failing specs in `plugins/support-desk/spec/lib/support_desk/inbound_email/agent_message_spec.rb` for attribution, note replies by reply key and by threading, note winning over public reply, quoted and forwarded text, forged and unverified agents, a former agent, another desk's agent, and a customer sending `#status solved` (FR-021 to FR-026, SC-006)

### Implementation for User Story 3

- [X] T089 [US3] Implement `plugins/support-desk/lib/support_desk/inbound_email/command_parser.rb`, which parses the whole block and changes nothing (depends on T087)
- [X] T090 [US3] Implement `plugins/support-desk/lib/support_desk/inbound_email/agent_message.rb` and call it from the handler: decide between note and public reply before publishing, run commands through the same services as the web, let an explicit `#status` win, reopen Closed tickets on an agent's public reply, and list ignored commands in a system note. Report `#macro` as unavailable until T140 (depends on T088, T089, T044, T070, T065)
- [X] T091 [US3] Recognise note reply keys and note deliveries when claiming and matching mail in `plugins/support-desk/lib/support_desk/inbound_email/handler.rb` and `ticket_matcher.rb` in the same folder; hold unverified senders (FR-025; depends on T090, T068)
- [X] T092 [US3] Keep trimmed quotes and forwarded originals on the inbound message for agents only, and show them in `plugins/support-desk/assets/javascripts/discourse/components/support-desk-ticket-panel.gjs` (FR-026; depends on T090, T080)
- [X] T093 [US3] Automate quickstart.md scenario 3 and a New-to-Solved ticket worked only by email in `plugins/support-desk/spec/integration/agent_email_spec.rb` (SC-009; depends on T091)

**Checkpoint**: First releasable version (plan.md "Delivery Order", steps 1 to 4)

---

## Phase 6: User Story 4 - Customers see their own tickets in a portal (Priority: P2)

**Goal**: Customers sign in with an emailed link and read, answer and solve their own tickets

**Independent Test**: Request a link for a customer with tickets, sign in, view, reply and solve; confirm the forum still treats the browser as signed out

### Tests for User Story 4 ⚠️

- [X] T094 [P] [US4] Write failing request specs in `plugins/support-desk/spec/requests/support_desk/portal/sign_in_controller_spec.rb`: identical response and enqueued work for known, unknown, invalid, suspended and rate-limited addresses; GET never uses a link; single use, expiry and simultaneous confirmation (FR-055, FR-056)
- [X] T095 [P] [US4] Write failing specs in `plugins/support-desk/spec/lib/support_desk/portal/access_spec.rb` for expiry, revocation, suspension, deactivation, a changed address, and that portal access and Guardian never satisfy each other (FR-057, FR-058)
- [X] T096 [P] [US4] Write failing request specs in `plugins/support-desk/spec/requests/support_desk/portal/tickets_controller_spec.rb`: exact JSON keys, identical 404s, the internal-notes shared example, CSRF on HTML and JSON, API keys refused, attachment access, and a forum login without a portal session (FR-059 to FR-065)
- [X] T097 [P] [US4] Write failing specs in `plugins/support-desk/spec/requests/support_desk/portal/caching_spec.rb`: `private, no-store` on every response, two customers alternating with anonymous caching at threshold 1, no stored key for `/support`, and 503 when cookies are stripped (FR-062, SC-004)

### Implementation for User Story 4

- [X] T098 [US4] Create the portal sign-in links and sessions tables in `plugins/support-desk/db/migrate/<timestamp>_create_support_desk_portal_tables.rb`
- [X] T099 [US4] Create `plugins/support-desk/app/models/support_desk/portal_login_link.rb` and `portal_session.rb` in the same folder, storing digests only, enforcing data-model.md `PortalLoginLink.token_digest`, `PortalLoginLink.expires_at`, `PortalLoginLink.used_at`, `PortalSession.token_digest` and `PortalSession.expires_at` (depends on T098)
- [X] T100 [US4] Implement `plugins/support-desk/lib/support_desk/portal/access.rb` and `session_cookie.rb` in the same folder with the cookie attributes in R10 (depends on T095, T099)
- [X] T101 [US4] Implement `plugins/support-desk/app/controllers/support_desk/portal/base_controller.rb`: `no_ember` layout, response headers, 503 for stripped cookies, CSRF for every format, API keys refused, no use of `current_user`, and login-required redirect skipped here only; add the `/support` routes to `plugins/support-desk/config/routes.rb` (contracts/portal.md; depends on T097, T100)
- [X] T102 [US4] Implement `request_link.rb`, `sign_in.rb` and `sign_out.rb` in `plugins/support-desk/app/services/support_desk/portal/`, `plugins/support-desk/app/jobs/regular/support_desk/send_portal_link.rb`, and `plugins/support-desk/app/mailers/support_desk/portal_mailer.rb`, which always uses the site's transport. The job, not the controller, decides whether to send (FR-055, FR-074, R12; depends on T094, T099)
- [X] T103 [US4] Build the sign-in, confirmation and sign-out pages in `plugins/support-desk/app/controllers/support_desk/portal/sign_in_controller.rb` and `plugins/support-desk/app/views/support_desk/portal/sign_in/`, with `plugins/support-desk/public/javascripts/portal-token.js` moving the fragment token into the form under the site's content security policy, a field for pasting the code, and rate limits in the controller (depends on T102, T101)
- [X] T104 [US4] Implement the ticket list and ticket page as HTML and JSON in `plugins/support-desk/app/controllers/support_desk/portal/tickets_controller.rb`, `plugins/support-desk/app/serializers/support_desk/portal/` and `plugins/support-desk/app/views/support_desk/portal/tickets/`, built only from `PublicConversation`, with preloading and the page sizes in contracts/portal.md (depends on T096, T101)
- [X] T105 [US4] Implement `plugins/support-desk/app/services/support_desk/portal/reply.rb` and `solve.rb` in the same folder, with the same effect as an email reply, and their POST actions (FR-060; depends on T104, T022)
- [X] T106 [US4] Implement attachment and customer transcript downloads in `plugins/support-desk/app/controllers/support_desk/portal/attachments_controller.rb` and `transcripts_controller.rb` in the same folder; serve only uploads on a visible public post, as downloads (FR-065, R19; depends on T104, T074)
- [X] T107 [US4] Add data-model.md `Desk.portal_title` and `Desk.portal_logo_upload_id` to `plugins/support-desk/app/services/support_desk/desk/update_settings.rb`, the settings screen and the ticket page, with neutral branding on the list; styles in `plugins/support-desk/assets/stylesheets/support-desk-portal.scss` (FR-078; depends on T104, T083)
- [X] T108 [US4] Replace attached files with portal links and add the portal address to acknowledgement, reply and added emails in `plugins/support-desk/app/mailers/support_desk/ticket_mailer.rb` and `plugins/support-desk/app/views/support_desk/mailers/` (contracts/outbound-email.md; depends on T106)
- [X] T109 [P] [US4] Add daily deletion of old links and sessions in `plugins/support-desk/app/jobs/scheduled/support_desk/clean_up_portal_access.rb`, and revoke both on merge, anonymization and deletion in `plugins/support-desk/lib/support_desk/account_changes.rb`; specs in `plugins/support-desk/spec/jobs/scheduled/support_desk/clean_up_portal_access_spec.rb` (R22; depends on T099)
- [X] T110 [US4] Automate quickstart.md scenario 4 in `plugins/support-desk/spec/system/portal_spec.rb`, including the forum staying signed out, `last_seen_at` unchanged and reading without JavaScript (SC-010; depends on T103, T105, T108)

**Checkpoint**: Customers can follow their tickets without a forum account

---

## Phase 7: User Story 7 - Customers bring colleagues in (Priority: P2)

**Goal**: Colleagues join by CC or through the portal, and removal ends their access everywhere

**Independent Test**: Reply from a verified requester address with a CC and confirm the colleague's email and portal access; repeat from an unverified sender and confirm that nothing is disclosed

The rules for incoming CCs and the agent controls already exist (T043, T077).

### Tests for User Story 7 ⚠️

- [X] T111 [P] [US7] Write failing request specs in `plugins/support-desk/spec/requests/support_desk/portal/participants_controller_spec.rb`: requester only, requester cannot be removed, limits apply, agents and leads cannot be added, and other people's email addresses are never returned (FR-030, FR-032)
- [X] T112 [P] [US7] Write `plugins/support-desk/spec/integration/participant_removal_spec.rb`: removal while an email is queued, then portal page, JSON, attachment, transcript and forum access all end, and a new email from that person is held (FR-031)

### Implementation for User Story 7

- [X] T113 [US7] Add participant add and remove actions in `plugins/support-desk/app/controllers/support_desk/portal/participants_controller.rb` and controls on `plugins/support-desk/app/views/support_desk/portal/tickets/show.html.erb`, using the services from T043 with source `portal` (depends on T111, T104)
- [X] T114 [US7] Complete the "added" email in `plugins/support-desk/app/views/support_desk/mailers/`: public conversation oldest first, attachment links and portal sign-in address; extend `plugins/support-desk/spec/mailers/support_desk/ticket_mailer_spec.rb`, with the internal-notes shared example and one email per activation (FR-029; depends on T108)
- [X] T115 [US7] Automate quickstart.md scenario 7 in `plugins/support-desk/spec/integration/participants_spec.rb` (depends on T113, T114, T112)

**Checkpoint**: Colleagues can be brought in and removed safely

---

## Phase 8: User Story 6 - Solving a ticket closes the loop (Priority: P2)

**Goal**: Solving sends one email per person with a transcript and rating; late replies open a linked ticket

**Independent Test**: Solve a ticket containing public replies and internal notes; inspect the email and its attachment, rate it, then reply to reopen it

### Tests for User Story 6 ⚠️

- [X] T116 [P] [US6] Write failing specs in `plugins/support-desk/spec/jobs/regular/support_desk/deliver_solved_email_spec.rb`: one email per person per solve by every route, a customer transcript only, unique links, oversized transcripts linked, and links absent from `EmailLog` (FR-066, FR-067, FR-074)
- [X] T117 [P] [US6] Write failing request specs in `plugins/support-desk/spec/requests/support_desk/portal/ratings_controller_spec.rb`: GET records nothing, the latest rating wins, both stay in the timeline, and expired links and removed people are refused (FR-070)
- [X] T118 [P] [US6] Write failing specs in `plugins/support-desk/spec/jobs/scheduled/support_desk/close_solved_tickets_spec.rb` and `plugins/support-desk/spec/integration/reopen_window_spec.rb` for reopening on day 5, closing after the window, and a linked new ticket by email and by portal (FR-069)

### Implementation for User Story 6

- [X] T119 [US6] Create the ratings and rating links tables in `plugins/support-desk/db/migrate/<timestamp>_create_support_desk_rating_tables.rb`
- [X] T120 [US6] Create `plugins/support-desk/app/models/support_desk/rating.rb` and `rating_link.rb` in the same folder, enforcing data-model.md `Rating.ticket_id`, `Rating.value`, `Rating.comment`, `RatingLink.token_digest` and `RatingLink.expires_at` (depends on T119)
- [X] T121 [US6] Implement `plugins/support-desk/app/mailers/support_desk/solved_mailer.rb` and `plugins/support-desk/app/jobs/regular/support_desk/deliver_solved_email.rb`, enqueued by `ChangeStatus` after commit and always using the site's transport (contracts/outbound-email.md; depends on T116, T120, T074, T102)
- [X] T122 [US6] Implement `plugins/support-desk/app/services/support_desk/rating/submit.rb`, `plugins/support-desk/app/controllers/support_desk/portal/ratings_controller.rb` and `plugins/support-desk/app/views/support_desk/portal/ratings/`, reusing the fragment-token script (depends on T117, T120, T101)
- [X] T123 [US6] Implement hourly closing in `plugins/support-desk/app/jobs/scheduled/support_desk/close_solved_tickets.rb` (R20; depends on T118)
- [X] T124 [US6] Open a new linked ticket when a customer replies to a Closed one, setting data-model.md `Ticket.previous_ticket_id`, in `plugins/support-desk/lib/support_desk/inbound_email/handler.rb` and `plugins/support-desk/app/services/support_desk/portal/reply.rb`, and show the link to agents only (depends on T123, T105)
- [X] T125 [US6] Show the rating and the earlier ticket in `plugins/support-desk/assets/javascripts/discourse/components/support-desk-ticket-panel.gjs`, using `can_see_support_desk_agent_ratings?` on the server (depends on T122, T124)
- [X] T126 [US6] Automate quickstart.md scenario 6 in `plugins/support-desk/spec/integration/solving_spec.rb`, including the internal-notes shared example on the email and PDF (depends on T121, T122, T124)

**Checkpoint**: Solved tickets produce an audit record and a rating

---

## Phase 9: User Story 5 - Macros answer and act in one step (Priority: P2)

**Goal**: A shared macro library with one behaviour on every path, limited to admin-approved groups

**Independent Test**: Approve one group for the desk, build a macro that uses it, and apply it from the composer, by email, through the API and from an SLA rule; compare the results. The API path is completed in Phase 11 (T170)

### Tests for User Story 5 ⚠️

- [X] T127 [P] [US5] Write failing specs in `plugins/support-desk/spec/models/support_desk/grantable_group_spec.rb` for every refused group type in R16, and for a group that gains powers after approval (FR-038)
- [X] T128 [P] [US5] Write failing specs in `plugins/support-desk/spec/services/support_desk/macro/save_spec.rb` for action validation, unapproved groups refused, versions with the editor, and soft deletion (FR-036, FR-037, FR-039)
- [X] T129 [P] [US5] Write failing specs in `plugins/support-desk/spec/services/support_desk/macro/apply_spec.rb` for each action, a macro of another desk, an author who left, approval withdrawn, one failing action, repeated and retried application, and placeholder values containing Markdown, mentions and placeholders (FR-040 to FR-043, SC-007)
- [X] T130 [P] [US5] Write failing specs in `plugins/support-desk/spec/jobs/scheduled/support_desk/apply_sla_rules_spec.rb` for firing once per period, a new period, disabled rules, and a public reply by a rule not counting as an agent response (FR-044)

### Implementation for User Story 5

- [X] T131 [US5] Create the macros, macro versions, macro applications, SLA rules, rule firings and grantable groups tables in `plugins/support-desk/db/migrate/<timestamp>_create_support_desk_macro_tables.rb`
- [X] T132 [P] [US5] Create `plugins/support-desk/app/models/support_desk/grantable_group.rb` with the eligibility rule, enforcing data-model.md `GrantableGroup.desk_id` and `GrantableGroup.group_id` (depends on T131, T127)
- [X] T133 [P] [US5] Create `macro.rb`, `macro_version.rb` and `macro_application.rb` in `plugins/support-desk/app/models/support_desk/`, enforcing data-model.md `Macro.desk_id`, `Macro.name`, `Macro.reply_template`, `Macro.actions`, `MacroVersion.change`, `MacroApplication.source`, `MacroApplication.state`, `MacroApplication.ticket_id` and `MacroApplication.idempotency_key` (depends on T131)
- [X] T134 [P] [US5] Create `sla_rule.rb` and `sla_rule_firing.rb` in `plugins/support-desk/app/models/support_desk/`, enforcing data-model.md `SlaRule.status`, `SlaRule.after_minutes`, `SlaRule.macro_id`, `SlaRuleFiring.sla_rule_id`, `SlaRuleFiring.ticket_id` and `SlaRuleFiring.status_changed_at` (depends on T131)
- [X] T135 [US5] Implement `plugins/support-desk/app/services/support_desk/desk/update_grantable_groups.rb`, `PUT …/:id/grantable-groups` in `plugins/support-desk/app/controllers/support_desk/admin/grantable_groups_controller.rb` and the picker in `plugins/support-desk/admin/assets/javascripts/discourse/components/support-desk-grantable-groups.gjs`, with staff action logging; request spec in `plugins/support-desk/spec/requests/support_desk/admin/grantable_groups_controller_spec.rb` (FR-038, FR-073; depends on T132)
- [X] T136 [US5] Implement `create.rb`, `update.rb` and `destroy.rb` in `plugins/support-desk/app/services/support_desk/macro/`; deleting a macro disables its rules (depends on T128, T133, T132, T134)
- [X] T137 [P] [US5] Implement single-pass, escaped placeholder expansion in `plugins/support-desk/lib/support_desk/macro_template.rb`; spec in `plugins/support-desk/spec/lib/support_desk/macro_template_spec.rb` (R16)
- [X] T138 [US5] Implement `plugins/support-desk/app/services/support_desk/macro/apply.rb`: lock the ticket, claim the application, run each action through the existing services, record each result, check group approval again, log the real actor with `GroupActionLogger`, and add a system note for skipped actions (depends on T129, T136, T137, T070, T065)
- [X] T139 [US5] Add macro and macro application endpoints in `plugins/support-desk/app/controllers/support_desk/macros_controller.rb` and `macro_applications_controller.rb` in the same folder, offering approved groups only; request specs in `plugins/support-desk/spec/requests/support_desk/macros_controller_spec.rb` (contracts/desk-endpoints.md; depends on T138)
- [X] T140 [US5] Connect `#macro <name>` to `Macro::Apply` in `plugins/support-desk/lib/support_desk/inbound_email/agent_message.rb`, using the inbound message as the idempotency key; an explicit `#status` still wins (depends on T138, T090)
- [X] T141 [US5] Implement SLA rule services in `plugins/support-desk/app/services/support_desk/sla_rule/`, lead endpoints in `plugins/support-desk/app/controllers/support_desk/sla_rules_controller.rb`, and `plugins/support-desk/app/jobs/scheduled/support_desk/apply_sla_rules.rb` every 5 minutes. When a macro or group is deleted, disable the rule and message the lead group (FR-044; depends on T130, T138)
- [X] T142 [US5] Build the macro library with history in `plugins/support-desk/assets/javascripts/discourse/components/support-desk-macro-form.gjs` and its route, and a composer picker that inserts the editable reply and sends one idempotency key, in `support-desk-macro-picker.gjs` in the same folder (depends on T139)
- [X] T143 [US5] Add SLA rules to `plugins/support-desk/assets/javascripts/discourse/components/support-desk-settings.gjs`, showing why a rule was disabled (depends on T141, T083)
- [X] T144 [US5] Automate quickstart.md scenario 5 for composer, email and SLA rule in `plugins/support-desk/spec/integration/macro_parity_spec.rb`, comparing ticket fields and membership, and test the picker in `plugins/support-desk/test/javascripts/components/support-desk-macro-picker-test.gjs` (depends on T142, T140, T141)

**Checkpoint**: Macros behave the same from the composer, email and rules

---

## Phase 10: User Story 8 - Large files shared by link arrive on the ticket (Priority: P3)

**Goal**: Linked files are attached to the reply, without letting the server reach unapproved internal systems

**Independent Test**: Send links to a trusted public host, an approved internal host, an unapproved internal host and an untrusted host; confirm which are retrieved

### Tests for User Story 8 ⚠️

- [X] T145 [P] [US8] Write failing specs in `plugins/support-desk/spec/lib/support_desk/linked_files/address_policy_spec.rb` for every row of the R14 address table, IPv4-mapped addresses, names with mixed public and private addresses, and `blocked_ip_blocks` on an approved host (FR-049, FR-050)
- [X] T146 [P] [US8] Write failing specs in `plugins/support-desk/spec/lib/support_desk/linked_files/fetcher_spec.rb` for redirects to unapproved and approved internal hosts, DNS changing after the check, false `Content-Length`, HTTPS to HTTP, credentials and ports in URLs, HTML responses, and TLS verification staying on (FR-051 to FR-053, SC-008)
- [X] T147 [P] [US8] Write failing specs in `plugins/support-desk/spec/jobs/regular/support_desk/retrieve_linked_file_spec.rb` for retries after 5 and 30 minutes, no retry of refusals, one note, count and size limits, the reply still public at the time of attaching, and no retrieval for held or automatic mail (FR-046, FR-054)

### Implementation for User Story 8

- [X] T148 [US8] Create the trusted hosts and linked files tables in `plugins/support-desk/db/migrate/<timestamp>_create_support_desk_linked_file_tables.rb`
- [X] T149 [US8] Create `trusted_host.rb` and `linked_file.rb` in `plugins/support-desk/app/models/support_desk/`, enforcing data-model.md `TrustedHost.desk_id`, `TrustedHost.host`, `TrustedHost.internal_detected_at`, `TrustedHost.internal_approved_by_id`, `TrustedHost.internal_approved_at`, `LinkedFile.post_id`, `LinkedFile.url_digest`, `LinkedFile.state` and `LinkedFile.attempts` (depends on T148)
- [X] T150 [US8] Give new desks the FR-047 hosts in `plugins/support-desk/app/services/support_desk/desk/create.rb`, and existing desks the same hosts in `plugins/support-desk/db/migrate/<timestamp>_add_default_support_desk_trusted_hosts.rb`; extend `plugins/support-desk/spec/services/support_desk/desk/create_spec.rb` (depends on T149)
- [X] T151 [US8] Implement `plugins/support-desk/lib/support_desk/linked_files/address_policy.rb` without consulting the site-wide allowed hosts (R14; depends on T145)
- [X] T152 [P] [US8] Implement Dropbox and Google Drive download links in `plugins/support-desk/lib/support_desk/linked_files/provider_links.rb`; spec in `plugins/support-desk/spec/lib/support_desk/linked_files/provider_links_spec.rb` (R14)
- [X] T153 [US8] Implement `plugins/support-desk/lib/support_desk/linked_files/fetcher.rb` with its own redirect loop over `FinalDestination::HTTP`, checking every resolved address and pinning a checked one on each hop, and streaming with a hard size limit (R14; depends on T146, T151, T152, T149)
- [X] T154 [US8] Implement `plugins/support-desk/app/jobs/regular/support_desk/retrieve_linked_file.rb`: validate with `UploadValidator` before `UploadCreator`, attach with `PostRevisor` without bump or notification, and write the agent-only note; enqueue it after publishing, accepting or splitting a customer email (FR-052 to FR-054; depends on T147, T153, T065, T046)
- [X] T155 [US8] Implement `add.rb`, `remove.rb`, `approve_internal.rb` and `revoke_internal.rb` in `plugins/support-desk/app/services/support_desk/trusted_host/`, detecting internal names without contacting them, admin only for approval, with staff action logging; specs in `plugins/support-desk/spec/services/support_desk/trusted_host/` (FR-048, FR-049, FR-073; depends on T149, T151)
- [X] T156 [US8] Add lead endpoints in `plugins/support-desk/app/controllers/support_desk/trusted_hosts_controller.rb` and admin approval in `plugins/support-desk/app/controllers/support_desk/admin/trusted_host_approvals_controller.rb`; request specs in `plugins/support-desk/spec/requests/support_desk/trusted_hosts_controller_spec.rb` (depends on T155)
- [X] T157 [US8] Add trusted hosts with "Awaiting admin approval" to `plugins/support-desk/assets/javascripts/discourse/components/support-desk-settings.gjs`, and approval to `plugins/support-desk/admin/assets/javascripts/discourse/components/support-desk-internal-hosts.gjs` (depends on T156, T083)
- [X] T158 [US8] Automate quickstart.md scenario 8 with local servers and stubbed DNS in `plugins/support-desk/spec/integration/linked_files_spec.rb` (depends on T154, T156)

**Checkpoint**: Trusted files arrive on tickets, and no unapproved internal address is contacted

---

## Phase 11: User Story 9 - Admins and leads set up and run a desk (Priority: P1 for creation, done in Phase 2; P3 for the rest)

**Goal**: Leads convert old conversations and watch performance; integrations use the API and workflows

**Independent Test**: Create a desk, change settings as a lead, attempt the same as an agent, convert existing conversations, and check the dashboard counts

### Tests for User Story 9 ⚠️

- [X] T159 [P] [US9] Write failing specs in `plugins/support-desk/spec/services/support_desk/desk/convert_existing_spec.rb` for creation order, resulting status and people, no email, a second run, an interrupted run, new mail during conversion, and other groups' conversations untouched (FR-008)
- [X] T160 [P] [US9] Write failing request specs in `plugins/support-desk/spec/requests/support_desk/dashboard_controller_spec.rb` for counts, breaches, first response and rating visibility as agent, lead and admin (FR-075)
- [X] T161 [P] [US9] Write failing request specs in `plugins/support-desk/spec/requests/api/support_desk/tickets_spec.rb`, `macros_spec.rb`, `macro_applications_spec.rb` and `notes_spec.rb` in the same folder for contracts/agent-api.md: attributes, filters, sorts, every status code, read and write key scopes, and a key never exceeding its user (FR-071)
- [X] T162 [P] [US9] Write failing specs in `plugins/support-desk/spec/lib/discourse_workflows/nodes/support_desk_ticket_event/v1_spec.rb` for the output schema, internal events excluded by default, and a null actor (FR-076)

### Implementation for User Story 9

- [X] T163 [US9] Implement `plugins/support-desk/app/services/support_desk/desk/convert_existing.rb` and `plugins/support-desk/app/jobs/regular/support_desk/convert_desk_conversations.rb`, in batches of 100 under a per-desk lock, following data-model.md "Conversion" and sending nothing (depends on T159)
- [X] T164 [US9] Add conversion endpoints in `plugins/support-desk/app/controllers/support_desk/conversions_controller.rb` and a start button with progress to `plugins/support-desk/assets/javascripts/discourse/components/support-desk-settings.gjs`; request spec in `plugins/support-desk/spec/requests/support_desk/conversions_controller_spec.rb` that agents are refused (depends on T163, T083)
- [X] T165 [US9] Implement `plugins/support-desk/lib/support_desk/dashboard_query.rb` and `plugins/support-desk/app/controllers/support_desk/dashboard_controller.rb`, filtering ratings on the server (depends on T160, T120)
- [X] T166 [US9] Build the dashboard in `plugins/support-desk/assets/javascripts/discourse/components/support-desk-dashboard.gjs` with its route and template; component test in `plugins/support-desk/test/javascripts/components/support-desk-dashboard-test.gjs` (depends on T165)
- [X] T167 [US9] Read the "JSON:API Kit" section of `CODEOWNERS` and confirm against `plugins/discourse-data-explorer/app/resources/discourse_data_explorer/query_resource.rb` that contracts/agent-api.md needs only existing features. If anything needs a change to a file listed there, do not make it: stop the API tasks, record the gap in `specs/001-support-desk/research.md` under R17, and tell the engineer what the Kit cannot do, how it affects the task, and to contact `@discourse/dev-xp`
- [X] T168 [US9] Create `ticket_resource.rb`, `macro_resource.rb`, `macro_application_resource.rb` and `note_resource.rb` in `plugins/support-desk/app/resources/support_desk/` with `namespace "support-desk"`, a Guardian-based scope with preloading, and a per-record rule for `rating`. Declare `type "macro-applications"` so that the Kit's generated `Location` matches the contract's path, because `RecordUrl` uses the type unchanged (depends on T161, T167)
- [X] T169 [US9] Create the tickets, macros and notes controllers in `plugins/support-desk/app/controllers/support_desk/api/` on `JsonApiKit::BaseController`, calling the same services as the web, with routes outside the engine under `/api/support-desk` in `plugins/support-desk/config/routes.rb`. A `null` assignee clears the field and an absent one leaves it unchanged (depends on T168, T070, T065)
- [X] T170 [US9] Create `plugins/support-desk/app/controllers/support_desk/api/macro_applications_controller.rb` with idempotent creation, and add the API as the fourth path in `plugins/support-desk/spec/integration/macro_parity_spec.rb` (SC-007; depends on T168, T138)
- [X] T171 [US9] Register the read and write scopes with `add_api_key_scope` in `plugins/support-desk/plugin.rb`, with their labels in `plugins/support-desk/config/locales/client.en.yml` (FR-071; depends on T169, T170)
- [X] T172 [US9] Implement `plugins/support-desk/lib/discourse_workflows/nodes/support_desk_ticket_event/v1.rb`, register it in `plugins/support-desk/plugin.rb` only when `register_discourse_workflows_node` is available, and add its admin labels (contracts/extension-points.md; depends on T162)
- [X] T173 [US9] Automate quickstart.md scenario 9 in `plugins/support-desk/spec/system/desk_setup_spec.rb`, from desk creation to conversion (depends on T164, T166)

**Checkpoint**: All user stories work

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, documentation and release readiness

- [X] T174 [P] Test every desk, admin, portal and API route against every role in spec.md "Permissions" in `plugins/support-desk/spec/requests/support_desk/permissions_spec.rb`; fail when a new route is not listed (FR-009, FR-010)
- [X] T175 [P] Test that sign-in tokens, rating tokens, session values and reply keys appear in no Rails log, `EmailLog`, `IncomingEmail`, event, transcript or export in `plugins/support-desk/spec/integration/secrets_spec.rb` (FR-074)
- [X] T176 [P] Confirm that `plugins/support-desk/spec/integration/internal_note_privacy_spec.rb` covers every email kind, portal page, portal JSON, customer transcript and other customer-facing surface added since Phase 4 (SC-005)
- [X] T177 [P] Extend `plugins/support-desk/spec/integration/support_desk_disabled_spec.rb` to portal, API, macros, commands and every job (FR-077, SC-012)
- [X] T178 [P] Check query counts and `EXPLAIN` plans for the ticket list, portal list, SLA jobs and dashboard with 10,000 tickets; add any missing index with a new generated migration in `plugins/support-desk/db/migrate/` (SC-003)
- [X] T179 Run the quickstart.md "Load check" on a production-like build and record the result in `plugins/support-desk/README.md` (SC-003, SC-004)
- [X] T180 [P] Check keyboard use, labels, contrast and narrow screens for desk and portal pages, and fix `plugins/support-desk/assets/stylesheets/` and the affected components
- [X] T181 [P] Document setup in `plugins/support-desk/README.md`: trusted authentication ID, sender verification limits (R4), assignment and attachment limits, internal host approval, transcript script limits, and the settings in quickstart.md
- [X] T182 Match each row of plan.md "Security-Critical Design" to a passing spec and list the spec files in `plugins/support-desk/README.md` (depends on T174, T175, T176)
- [X] T183 Run all of `specs/001-support-desk/quickstart.md`, including its automated checks and the core specs with the plugin loaded and off
- [X] T184 Run `bin/lint --fix` on the changed files and `pnpm lint:types`, and confirm that `git diff --name-only` lists no file from the "JSON:API Kit" section of `CODEOWNERS`

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup (1) → Foundational (2) → US1 (3) → US2 (4) → US3 (5) → first release

After the first release:
  US4 (6) → US7 (7)
  US4 (6) → US6 (8)
  US5 (9)
  US8 (10)
  US9 (11), after US5 and US6
  Polish (12), last
```

### User story dependencies

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | — |
| US2 (P1) | US1 | shares the ticket panel, participant services and public conversation |
| US3 (P1) | US1, US2 | email handler; notes and field changes |
| US4 (P2) | US1, US2 | public conversation; customer transcript |
| US7 (P2) | US4 | colleagues need portal access |
| US6 (P2) | US2, US4 | transcript; portal sign-in and confirmation pages |
| US5 (P2) | US2; US3 for `#macro` | notes and field changes |
| US8 (P3) | US1, US2 | published emails; agent-only notes |
| US9 rest (P3) | US2; US5 for API macros; US6 for ratings | conversion alone needs only US2 |

The stories are not all independent to build, but each can be tested on its own once its phase is complete.

### Within each user story

- Tests are written first and must fail
- Migration, then models, services, endpoints, interface, and end-to-end check

### Parallel opportunities

- **Setup**: T003 and T004
- **Foundational**: the two core hooks; then the four models
- **Each story**: all of its test tasks, then its models
- **After US3**: US4, US5 and US8 by different people. They meet in `plugins/support-desk/plugin.rb`, `plugins/support-desk/config/routes.rb`, the locale files, `support-desk-settings.gjs` and `db/structure.sql`, so merge those changes one at a time
- **After US4**: US6 and US7

---

## Parallel Examples

```text
US1: T031, T032, T033, T034, T035, T036
     then T038, T039, T040
US2: T057, T058, T059, T060, T061
     then T063, T064, T073
US3: T087, T088
US4: T094, T095, T096, T097
US7: T111, T112
US6: T116, T117, T118
US5: T127, T128, T129, T130
     then T132, T133, T134, T137
US8: T145, T146, T147, T152
US9: T159, T160, T161, T162
```

---

## Implementation Strategy

### MVP first

1. Complete Setup, Foundational and User Story 1
2. **Stop and validate** with quickstart.md scenario 1
3. This is enough to demonstrate and to measure duplicate tickets, but not to release: agents cannot yet edit fields or write notes

### First release

User Stories 1, 2 and 3 (plan.md steps 1 to 4). Before release, run the Phase 12 checks that apply: T174, T175, T176 and T177.

### Incremental delivery

Add US4, US7, US6, US5, US8, then the rest of US9. Validate each at its checkpoint before starting the next.

---

## Notes

### Decisions made while generating these tasks

1. **Creating a desk is foundational.** Story 9 is P1 for this part only. Its remaining work is Phase 11.
2. **P2 stories follow the plan's order** (4, 7, 6, 5), because colleagues and solved emails need the portal.
3. **Participant services ship with US1 and the agent controls with US2.** Unverified CCs wait for approval from US1 onwards, so the first release needs a way to approve and remove people.
4. **Reply emails attach files until the portal exists.** The contract sends attachments as portal links, but the first release has no portal and customers would lose access to files. T108 switches to links.
5. **A reply to a Solved ticket reopens it from Phase 2 onwards.** It is part of the status rules, and without it the first release would leave customer replies on Solved tickets unnoticed. Automatic closing and linked follow-up tickets arrive with US6.
6. **The API resource type is `macro-applications`.** The Kit builds the `Location` address from the type without changing it, so the default `macro_applications` would not match the contract. Declaring a type is an existing Kit feature.
7. **The constitution is an unfilled template**, so `CLAUDE.md` and `CODEOWNERS` supply the rules, as in the plan.

### Needs a person

- The PM and engineering lead need to confirm the eight PRD changes listed in spec.md. The plan asks for this before US1 starts.
- Beta sites need `email_in_authserv_id` configured, or every agent email will be held.

### Measured after launch

SC-001 (duplicate tickets), SC-002 (clicks per ticket) and SC-011 (rating response) depend on real use, so no task tests them. The timeline and ratings record the data for SC-001 and SC-011.

### Working practice

- Commit after each task or logical group
- Stop at any checkpoint to validate the story

---

description: "Task list for the Support Desk feature"
---

# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan and quickstart require automated specs, including leak, forgery, permission, address and concurrency suites.

**Organization**: One phase per user story, in priority order. Within P2, Story 7 comes first because agent email (Story 4) uses its participant rules; this is the plan's order of work.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and nothing it needs is still incomplete when its group is reached
- **[Story]**: The user story the task belongs to
- `Entity.field` names refer to [data-model.md](data-model.md), which is the only source for field rules. Tasks cite them and do not repeat them.
- "R4" and similar refer to sections of [research.md](research.md); "FR-n" and "SC-n" refer to [spec.md](spec.md).

## Path Conventions

- The plugin is `plugins/discourse-support-desk`. Core paths are relative to the repository root.
- `<timestamp>` in a migration path is produced by `bin/rails g plugin_migration <Name> --plugin-name=discourse-support-desk`. Never write it by hand.

## Rules for every task

1. **Skills**: load the matching one first: `discourse-migration`, `discourse-service-authoring`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-admin-ui`, `discourse-site-settings`.
2. **Business logic** goes in a `Service::Base` service whose policies ask Guardian when the action runs. Failed desk-membership policies become `Discourse::NotFound`, never `InvalidAccess`. Jobs, MessageBus and other side effects run after commit.
3. **Off switch**: controllers call `requires_plugin`; jobs and patched core methods check `SiteSetting.support_desk_enabled`.
4. **Notes and held messages** never become posts and never appear in notification data, MessageBus payloads, logs or event details. Any new customer-side output is added to the leak suite (T021) in the same change.
5. **Secrets**: tokens are stored only as SHA-256 digests and are never job arguments or log content.
6. **Strings** go in `plugins/discourse-support-desk/config/locales/client.en.yml` or `plugins/discourse-support-desk/config/locales/server.en.yml`, in sentence case. These two files are shared by many tasks, so `[P]` ignores them; each task adds only its own keys.
7. **Owned code**: do not change the JSON:API Kit, service framework, UI kit, ACL code or `plugin-api.gjs` (see `CODEOWNERS`). If the Kit cannot do something, stop that task, record the gap and its effect, and ask the engineer to contact `@discourse/dev-xp`.
8. **Core changes** are limited to [contracts/core-extension-points.md](contracts/core-extension-points.md) and must not name the plugin.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: An empty bundled plugin that loads and is off by default

- [X] T001 Create the plugin skeleton: `plugins/discourse-support-desk/plugin.rb` (`enabled_site_setting :support_desk_enabled`, `PLUGIN_NAME`), `plugins/discourse-support-desk/lib/discourse_support_desk/engine.rb`, `plugins/discourse-support-desk/config/routes.rb`, `plugins/discourse-support-desk/config/settings.yml` (`support_desk_enabled`, default `false`), `plugins/discourse-support-desk/config/locales/client.en.yml`, `plugins/discourse-support-desk/config/locales/server.en.yml`, `plugins/discourse-support-desk/package.json`, `plugins/discourse-support-desk/tsconfig.json` and `plugins/discourse-support-desk/README.md`, following `plugins/boards`
- [X] T002 Register the bundled plugin (core change 7) in `.gitignore`, `pnpm-workspace.yaml`, `tsconfig.json`, `config/official_plugins.json`, `translator.yml` and `.github/labeler.yml`, next to the `boards` entries, then run `pnpm install` to update `pnpm-lock.yaml`
- [X] T003 Create `plugins/discourse-support-desk/spec/plugin_helper.rb`, loading `plugins/discourse-support-desk/spec/support/**/*.rb`, and `plugins/discourse-support-desk/spec/support/support_desk_helpers.rb` with helpers to enable the plugin, build a desk with an agent, a lead and a customer, and build raw emails with a chosen `Authentication-Results` header (confirmed, unconfirmed or failed)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core extension points, shared tables, permissions and the ticket state machine

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core extension points

- [X] T004 [P] Add specs for the `incoming_email_handlers` register in `spec/lib/plugin/instance_spec.rb`, and in a new `spec/lib/email/receiver_incoming_email_handlers_spec.rb` for: position in the pipeline, `true` stops processing, `false` changes nothing, exceptions follow the existing failure path, and disabled plugins are ignored. Leave `spec/lib/email/receiver_spec.rb` unmodified
- [X] T005 [P] Add specs for the `:post_alerter_notify_via_group_smtp` modifier in `spec/services/post_alerter_spec.rb` and for `Group#smtp_delivery_options` in `spec/models/group_spec.rb`
- [X] T006 Add the filtered register `incoming_email_handlers` in `lib/discourse_plugin_registry.rb` and `register_incoming_email_handler(&block)` in `lib/plugin/instance.rb` (core change 1)
- [X] T007 Call the handlers in `Email::Receiver#process_internal`, after the empty-body check and before the auto-generated check, and add readers for `from_user`, `from_display_name` and `from_email_substituted`, in `lib/email/receiver.rb` (core change 2, depends on T006)
- [X] T008 [P] Apply the modifier `:post_alerter_notify_via_group_smtp`, passing `post`, to the result of `group_notifying_via_smtp` in `app/services/post_alerter.rb` (core change 3)
- [X] T009 [P] Move the inline SMTP options from `app/mailers/group_smtp_mailer.rb` to `Group#smtp_delivery_options` in `app/models/group.rb` with no behaviour change (core change 4); `spec/mailers/group_smtp_mailer_spec.rb` must pass unmodified

### Shared tables and models

- [X] T010 Generate migrations for desks, tickets and participants, with the unique, partial and composite indexes listed in data-model.md, in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_desks.rb`, `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_tickets.rb` and `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_participants.rb`
- [X] T011 Generate migrations for notes, private files and events in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_notes.rb`, `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_private_files.rb` and `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_events.rb`
- [X] T012 [P] Create the Desk model in `plugins/discourse-support-desk/app/models/discourse_support_desk/desk.rb`, inactive when its group no longer exists, with fields per data-model.md `Desk.group_id`, data-model.md `Desk.lead_group_id`, data-model.md `Desk.prefix`, data-model.md `Desk.next_ticket_number`, data-model.md `Desk.auto_close_days`, data-model.md `Desk.portal_title`, data-model.md `Desk.portal_logo_upload_id` and data-model.md `Desk.linked_file_extensions`
- [X] T013 [P] Create the Ticket model in `plugins/discourse-support-desk/app/models/discourse_support_desk/ticket.rb`, with derived `reference` and default access scopes that exclude deleted topics, with fields per data-model.md `Ticket.desk_id`, data-model.md `Ticket.topic_id`, data-model.md `Ticket.number`, data-model.md `Ticket.status`, data-model.md `Ticket.priority`, data-model.md `Ticket.assignee_id`, data-model.md `Ticket.status_period`, data-model.md `Ticket.solve_sequence`, data-model.md `Ticket.solved_at`, data-model.md `Ticket.sla_paused_at` and data-model.md `Ticket.related_ticket_id`
- [X] T014 [P] Create the Participant model in `plugins/discourse-support-desk/app/models/discourse_support_desk/participant.rb` with the access-rule scope "active row", with fields per data-model.md `Participant.ticket_id`, data-model.md `Participant.user_id`, data-model.md `Participant.email`, data-model.md `Participant.role`, data-model.md `Participant.state` and data-model.md `Participant.added_via`
- [X] T015 [P] Create the Note model in `plugins/discourse-support-desk/app/models/discourse_support_desk/note.rb`, with its own cooking and rebake version, with fields per data-model.md `Note.kind` and data-model.md `Note.after_post_number`
- [X] T016 [P] Create the PrivateFile model in `plugins/discourse-support-desk/app/models/discourse_support_desk/private_file.rb`, never exposing the storage key, with fields per data-model.md `PrivateFile.owner_type`, data-model.md `PrivateFile.storage_key` and data-model.md `PrivateFile.store`
- [X] T017 [P] Create the append-only Event model in `plugins/discourse-support-desk/app/models/discourse_support_desk/event.rb` with a `record!` helper that rejects token, address and message-text keys, with fields per data-model.md `Event.ticket_id`, data-model.md `Event.actor_type` and data-model.md `Event.details`
- [X] T018 Add fabricators for the six foundational models in `plugins/discourse-support-desk/spec/fabricators/support_desk_fabricators.rb`

### Shared behaviour

- [X] T019 [P] Write Guardian specs in `plugins/discourse-support-desk/spec/lib/guardian_extensions_spec.rb`: agent, lead, admin, moderator, other desk's agent, whisperer, requester, participant and anonymous against each rule in T022
- [X] T020 [P] Write specs in `plugins/discourse-support-desk/spec/lib/status_change_spec.rb` for every row of the "Status transitions" table in data-model.md, SLA pause and resume, and two simultaneous solves incrementing `solve_sequence` once
- [X] T021 [P] Create the leak suite as a shared example in `plugins/discourse-support-desk/spec/support/shared_examples/no_internal_content.rb`: plant unique strings in a note, its author name, a held message and a private file name, then assert that they and any count of them are absent from a given output, with the plugin on and off (SC-005)
- [X] T022 Add `can_work_on_desk?`, `can_lead_desk?` and `can_administer_desks?`, reading membership on every call, and the four ticket-topic overrides from contracts/core-extension-points.md (`can_invite_to?`, `can_remove_allowed_users?`, `can_convert_topic?`, `can_view_raw_email?`) in `plugins/discourse-support-desk/lib/discourse_support_desk/guardian_extensions.rb`, prepended through `reloadable_patch` in `plugins/discourse-support-desk/plugin.rb`
- [X] T023 [P] Implement pausing, resuming and moving unmet due times by the paused duration in `plugins/discourse-support-desk/lib/discourse_support_desk/sla_clock.rb`; due times stay null until SLA targets exist (Story 9)
- [X] T024 Implement the one place that changes a ticket's status in `plugins/discourse-support-desk/lib/discourse_support_desk/status_change.rb`: lock the row, compare the old value, apply the transition table in data-model.md, update `status_period`, `solve_sequence` and the SLA clock, record an event, and trigger `:support_desk_ticket_status_changed` after commit (depends on T023, T020)
- [X] T025 [P] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/participant_writer.rb`, the only code that changes participant state. It applies the transitions in data-model.md, updates `topic_allowed_users` in the same transaction, and on removal clears that topic's notifications and publishes `remove_allowed_user` to that user. It must not call `Topic#invite` or `Topic#remove_allowed_user` (R3). Cover it in `plugins/discourse-support-desk/spec/lib/participant_writer_spec.rb`
- [X] T026 [P] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/private_file_store.rb` for local and S3 storage as described in R10: random key, no extension, never an `Upload`, 60-second presigned S3 URLs, and forced-download headers. Cover it in `plugins/discourse-support-desk/spec/lib/private_file_store_spec.rb`
- [X] T027 [P] Implement `Note::CreateSystem` in `plugins/discourse-support-desk/app/services/discourse_support_desk/note/create_system.rb` for FR-034 content, with a spec in `plugins/discourse-support-desk/spec/services/note/create_system_spec.rb`
- [X] T028 Redirect whispers on ticket topics to system notes in `plugins/discourse-support-desk/lib/discourse_support_desk/post_creator_extension.rb`, returning `nil`. Prove in `plugins/discourse-support-desk/spec/lib/post_creator_extension_spec.rb` that `Email::Receiver#handle_bounce`, `Email::Sender#create_failed_email_whisper` and `Assigner#add_small_action_post` tolerate `nil` (the **Verify** item in R2) (depends on T027)
- [X] T029 Create the agent base controller with `requires_plugin`, login and 404-for-non-members handling in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/base_controller.rb`, and mount the engine at `/support-desk` in `plugins/discourse-support-desk/config/routes.rb` (depends on T022)

**Checkpoint**: Migrations run, core email specs pass unchanged, and permissions and the state machine are proven. User stories can begin.

---

## Phase 3: User Story 1 - Every customer email becomes one trackable ticket (Priority: P1) 🎯 MVP

**Goal**: A site admin creates a desk; each customer email opens or continues exactly one ticket; strangers' messages are held; customers get an acknowledgement and replies with the reference.

**Independent Test**: Create a desk, email it, then reply with threading headers removed and `sd 1` in the subject. One ticket exists with both messages and one acknowledgement was sent (quickstart scenarios 1 and 2).

**Interim behaviour**: until Story 4, any matched or unmatched email from an agent's address is held as `unverified_agent` and can only be discarded.

### Tests for User Story 1

> Write these first and confirm they fail.

- [X] T030 [P] [US1] Request spec for desk creation, duplicate and invalid prefixes, prefix lock, non-admin 404 and staff action log in `plugins/discourse-support-desk/spec/requests/admin/desks_controller_spec.rb`
- [X] T031 [P] [US1] Spec for `SenderCheck` in `plugins/discourse-support-desk/spec/lib/inbound/sender_check_spec.rb`: every rule in R5, including a sender's own `dmarc=pass` header below a trusted `dmarc=none`, several `From` addresses, a substituted address and no configured authserv ID
- [X] T032 [P] [US1] Spec for `TicketMatcher` in `plugins/discourse-support-desk/spec/lib/inbound/ticket_matcher_spec.rb`: each step in section 2 of contracts/inbound-email.md, and the threading edge cases in spec.md
- [X] T033 [P] [US1] Create the forgery suite in `plugins/discourse-support-desk/spec/integration/inbound_forgery_spec.rb`: every row of section 3 of contracts/inbound-email.md for confirmed, unconfirmed and failed senders, with guessed references and message IDs (SC-006). Mark verified-agent rows pending until Story 4
- [X] T034 [P] [US1] Integration spec through `Email::Receiver` in `plugins/discourse-support-desk/spec/integration/inbound_email_spec.rb`: new ticket, threaded reply, reference-only reply, duplicate delivery, two desks, auto-reply, bounce, suspended sender, and simultaneous arrivals getting unique numbers
- [X] T035 [P] [US1] Service and request specs for held messages in `plugins/discourse-support-desk/spec/services/held_message/held_message_services_spec.rb` and `plugins/discourse-support-desk/spec/requests/held_messages_controller_spec.rb`: accept, open as new ticket, discard, repeated decisions, and 404 for other desks
- [X] T036 [P] [US1] Specs for the outbox in `plugins/discourse-support-desk/spec/jobs/send_delivery_spec.rb`: dedupe keys, membership re-check when sending, one recipient per message, transport choice, loop headers, acknowledgement limit, no core email to the customer side, and the leak suite on every email body

### Implementation for User Story 1

- [X] T037 [US1] Generate migrations for held messages and deliveries in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_held_messages.rb` and `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_deliveries.rb`
- [X] T038 [P] [US1] Create the HeldMessage model in `plugins/discourse-support-desk/app/models/discourse_support_desk/held_message.rb`, and its fabricator, with fields per data-model.md `HeldMessage.desk_id`, data-model.md `HeldMessage.ticket_id`, data-model.md `HeldMessage.message_id`, data-model.md `HeldMessage.claimed_user_id`, data-model.md `HeldMessage.reason` and data-model.md `HeldMessage.state`
- [X] T039 [P] [US1] Create the Delivery model in `plugins/discourse-support-desk/app/models/discourse_support_desk/delivery.rb`, and its fabricator, with fields per data-model.md `Delivery.kind`, data-model.md `Delivery.dedupe_key` and data-model.md `Delivery.state`
- [X] T040 [P] [US1] Implement `Desk::Create` in `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/create.rb`: site admins only, a group with an incoming address, a lead group and prefix per data-model.md `Desk.prefix`, an event and a staff action log entry
- [X] T041 [P] [US1] Implement `Desk::UpdatePrefix` in `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/update_prefix.rb` for leads and admins, refusing with an explanation once a ticket exists (FR-002)
- [X] T042 [US1] Add admin endpoints to list and create desks, returning the sender-confirmation status of FR-023, in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/desks_controller.rb`, with `AdminConstraint` routes under `/admin/plugins/support-desk` in `plugins/discourse-support-desk/config/routes.rb` (depends on T040)
- [X] T043 [US1] Build the admin desk list and FormKit creation page, with the sender-confirmation explanation, in `plugins/discourse-support-desk/admin/assets/javascripts/discourse/components/support-desk-admin-desks.gjs`, its route map `plugins/discourse-support-desk/assets/javascripts/discourse/support-desk-admin-route-map.js` and route files, and register it with `add_admin_route` (`use_new_show_route: true`) in `plugins/discourse-support-desk/plugin.rb` (depends on T042)
- [X] T044 [US1] Implement `Ticket::Open` in `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/open.rb`: allocate the number with the atomic update in R16, create the private-message topic with both desk groups allowed, stage an unknown sender, add the requester through T025, record the event, and queue an acknowledgement unless told not to
- [X] T045 [US1] Implement `Ticket::RecordReply` in `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/record_reply.rb`, called from a `:post_created` listener in `plugins/discourse-support-desk/plugin.rb` for public replies on ticket topics from any route: status through T024, `first_responded_at`, `last_public_activity_at`, and one `reply` delivery per active customer-side person except the author
- [X] T046 [P] [US1] Implement `SenderCheck` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/sender_check.rb` exactly as R5 defines confirmed, failed and unconfirmed, trusting only the topmost trusted header
- [X] T047 [P] [US1] Implement `TicketMatcher` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/ticket_matcher.rb`: claim rules (section 1) and match steps 2 to 6 (section 2) of contracts/inbound-email.md; private reply addresses come in Story 4
- [X] T048 [P] [US1] Implement `HeldMessage::Hold` in `plugins/discourse-support-desk/app/services/discourse_support_desk/held_message/hold.rb`: store body, claimed sender, other recipients and reason, save attachments through T026, trigger `:support_desk_message_held` after commit, and create no user, participant, status change or email to the sender
- [X] T049 [US1] Implement `Inbound::Handler` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb` and register it with `register_incoming_email_handler` in `plugins/discourse-support-desk/plugin.rb`: apply the decision table in section 3 of contracts/inbound-email.md, record auto-replies as system notes, and raise `AuthenticationFailedError` for failed unmatched mail (depends on T044, T045, T046, T047, T048)
- [X] T050 [US1] Record bounces and rejected deliveries as system notes from an `:email_bounce` listener in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/bounce_recorder.rb`, registered in `plugins/discourse-support-desk/plugin.rb` (FR-014, FR-034)
- [X] T051 [US1] Implement `HeldMessage::Accept`, `HeldMessage::OpenAsTicket` and `HeldMessage::Discard` in `plugins/discourse-support-desk/app/services/discourse_support_desk/held_message/accept.rb`, `plugins/discourse-support-desk/app/services/discourse_support_desk/held_message/open_as_ticket.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/held_message/discard.rb`: lock the row, refuse a second decision, turn private files into normal attachments of the resulting post, and refuse to release agent-only reasons (depends on T048, T044)
- [X] T052 [US1] Add `POST /held-messages/:id/accept`, `/open-as-ticket` and `/discard`, plus `GET /desks/:id/held-messages` for messages with no ticket, in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/held_messages_controller.rb` and `plugins/discourse-support-desk/config/routes.rb` (depends on T051)
- [X] T053 [US1] Suppress core email to the customer side of ticket topics with `register_email_notification_filter` and the `:post_alerter_notify_via_group_smtp` modifier in `plugins/discourse-support-desk/plugin.rb` (R7)
- [X] T054 [US1] Implement the acknowledgement and reply emails in `plugins/discourse-support-desk/app/mailers/discourse_support_desk/customer_mailer.rb` and `plugins/discourse-support-desk/app/views/discourse_support_desk/customer_mailer/`: `[SD-1042]` subjects, `Reply-To`, post and topic headers for threading, attachments as portal links, loop headers on automatic mail, and `Group#smtp_delivery_options` where contracts/outbound-email.md allows it
- [X] T055 [US1] Implement the outbox job in `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_delivery.rb`: claim the row, re-check that the person is active, send, mark `sent`, `skipped` or `failed`, add a system note on rejection, and limit acknowledgements to 5 per sender per hour (depends on T054, T039)
- [X] T056 [US1] Notify the desk team of held messages, from the `:support_desk_message_held` event, in Discourse and by email in `plugins/discourse-support-desk/lib/discourse_support_desk/agent_notifier.rb`, `plugins/discourse-support-desk/app/mailers/discourse_support_desk/agent_mailer.rb` and `plugins/discourse-support-desk/app/views/discourse_support_desk/agent_mailer/`, with no message text in stored notification data and no private `Reply-To` yet

**Checkpoint**: Email in, one ticket, one acknowledgement. T030 to T036 pass, and `bin/rspec spec/lib/email/receiver_spec.rb` passes unmodified.

---

## Phase 4: User Story 2 - Agents work a ticket in Discourse (Priority: P1)

**Goal**: Agents see and change ticket fields, reply, write private notes, handle held messages and find tickets by reference.

**Independent Test**: As an agent, change each field, send a reply and write a note. Only the reply appears in anything the customer side can reach (quickstart scenarios 3, 16 and 17).

### Tests for User Story 2

> Write these first and confirm they fail.

- [X] T057 [P] [US2] Request specs for tickets, notes, files, participants and events in `plugins/discourse-support-desk/spec/requests/tickets_controller_spec.rb`, `plugins/discourse-support-desk/spec/requests/notes_controller_spec.rb`, `plugins/discourse-support-desk/spec/requests/private_files_controller_spec.rb` and `plugins/discourse-support-desk/spec/requests/participants_controller_spec.rb`, including identical 404s for another desk's ticket and an unknown one
- [X] T058 [P] [US2] Create the permission matrix in `plugins/discourse-support-desk/spec/integration/permission_matrix_spec.rb`: a table-driven spec of FR-074 with a route dimension (UI, email, portal, API). Fill in the UI rows that exist now; later stories add theirs
- [X] T059 [P] [US2] Run the leak suite against core outputs in `plugins/discourse-support-desk/spec/integration/note_isolation_spec.rb`: topic JSON, search, notifications, MessageBus, digests, topic lists and counts, as requester, participant, moderator and whisperer, with the plugin on and off, and with whisper settings unchanged (FR-030 to FR-032, FR-075)
- [X] T060 [P] [US2] QUnit component tests in `plugins/discourse-support-desk/test/javascripts/components/support-ticket-sidebar-test.gjs`, `plugins/discourse-support-desk/test/javascripts/components/support-notes-test.gjs` and `plugins/discourse-support-desk/test/javascripts/components/support-held-message-test.gjs`
- [X] T061 [P] [US2] System spec for the agent journey in `plugins/discourse-support-desk/spec/system/agent_works_ticket_spec.rb`, with page objects in `plugins/discourse-support-desk/spec/system/page_objects/pages/support_ticket.rb`

### Implementation for User Story 2

- [X] T062 [P] [US2] Implement `Ticket::Update` in `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/update.rb` for status, priority and assignee, using T024, recording events, and validating per data-model.md `Ticket.assignee_id` and data-model.md `Ticket.priority`; New and Closed cannot be chosen
- [X] T063 [P] [US2] Implement `Note::Create`, `Note::Update` and `Note::Trash` in `plugins/discourse-support-desk/app/services/discourse_support_desk/note/create.rb`, `plugins/discourse-support-desk/app/services/discourse_support_desk/note/update.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/note/trash.rb`: only the author, a lead or an admin may change a note; mentions notify desk team members only
- [X] T064 [P] [US2] Implement `Participant::Add` and `Participant::Remove` for the desk team in `plugins/discourse-support-desk/app/services/discourse_support_desk/participant/add.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/participant/remove.rb` through T025, refusing to remove the requester. The email rules and "added" email come in Story 7
- [X] T065 [P] [US2] Implement private file upload for notes in `plugins/discourse-support-desk/app/services/discourse_support_desk/note/attach_file.rb` and daily removal of unowned files in `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/purge_private_files.rb`
- [X] T066 [US2] Create agent serializers for tickets, notes, held messages, participants and events in `plugins/discourse-support-desk/app/serializers/discourse_support_desk/agent/`, flagging assignees who have left as "Needs reassignment"
- [X] T067 [US2] Add ticket list (filters and note search), show, update and events endpoints, and `GET /desks`, in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/tickets_controller.rb` and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/desks_controller.rb`, with routes in `plugins/discourse-support-desk/config/routes.rb` and no per-row queries (depends on T062, T066)
- [X] T068 [US2] Add note, participant and private file endpoints in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/notes_controller.rb`, `plugins/discourse-support-desk/app/controllers/discourse_support_desk/participants_controller.rb` and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/private_files_controller.rb`, with routes in `plugins/discourse-support-desk/config/routes.rb` (depends on T063, T064, T065, T066)
- [X] T069 [P] [US2] Add the desk file location using `X-Accel-Redirect`, without public cache headers, to `config/nginx.sample.conf` (core change 5), and cover it in `spec/integration/nginx_sample_proxy_spec.rb`
- [X] T070 [US2] Add `topic_view.support_ticket`, `topic_list_item.support_ticket`, the search result fields and `current_user.support_desk_ids`, for the desk team only and preloaded, in `plugins/discourse-support-desk/plugin.rb`
- [X] T071 [US2] Register the `ticket:SD-1042` advanced search filter, limited to the searcher's desks, in `plugins/discourse-support-desk/plugin.rb`, with a spec in `plugins/discourse-support-desk/spec/lib/ticket_search_spec.rb`
- [X] T072 [US2] Add the reference to agents' core notification subjects with the `user_notification_email_options` modifier in `plugins/discourse-support-desk/plugin.rb`, with a spec in `plugins/discourse-support-desk/spec/integration/agent_notification_subject_spec.rb` (FR-004)
- [X] T073 [US2] Publish `changed` messages to `/support-desk/tickets/:id` for the desk groups and admins only, with no content, in `plugins/discourse-support-desk/lib/discourse_support_desk/publisher.rb`, called after commit by the ticket, note, held-message and participant services
- [X] T074 [US2] Notify watching, assigned and mentioned desk team members of new notes in `plugins/discourse-support-desk/lib/discourse_support_desk/agent_notifier.rb` and `plugins/discourse-support-desk/app/mailers/discourse_support_desk/agent_mailer.rb`, with no private `Reply-To` until Story 4
- [X] T075 [P] [US2] Mirror the assignee to and from discourse-assign, when present, in `plugins/discourse-support-desk/lib/discourse_support_desk/assign_sync.rb`, with a loop guard, as described in R3; cover it in `plugins/discourse-support-desk/spec/integration/assign_sync_spec.rb`
- [X] T076 [US2] Create the ticket service that loads, updates and subscribes to one ticket in `plugins/discourse-support-desk/assets/javascripts/discourse/services/support-ticket.js`
- [X] T077 [US2] Build the ticket sidebar (fields, due time, people, timeline, collapsible on mobile) in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-ticket-sidebar.gjs`, connected to the `topic-navigation` outlet by `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk.gjs` (depends on T076)
- [X] T078 [US2] Build the notes display, separate note editor and held-message cards with their actions in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-notes.gjs`, `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-note-editor.gjs` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-held-message.gjs`, connected to the `post-article` outlet in `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk.gjs` (depends on T077)
- [X] T079 [US2] Build the `/support-desk` ticket list and the page for held messages with no ticket in `plugins/discourse-support-desk/assets/javascripts/discourse/support-desk-route-map.js`, `plugins/discourse-support-desk/assets/javascripts/discourse/routes/`, `plugins/discourse-support-desk/assets/javascripts/discourse/templates/` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-ticket-list.gjs`
- [X] T080 [US2] Style the agent UI with BEM classes in `plugins/discourse-support-desk/assets/stylesheets/support-desk.scss`, registered in `plugins/discourse-support-desk/plugin.rb`

**Checkpoint**: Agents can run a ticket from Discourse, and the leak suite passes for every core route.

---

## Phase 5: User Story 3 - Customers follow their tickets in the portal (Priority: P1)

**Goal**: Customers sign in with an emailed link, see their tickets, reply and mark them solved, without a forum account.

**Independent Test**: As someone who has only emailed the desk, sign in, view tickets, reply and solve one. The forum still treats the browser as logged out (quickstart scenarios 7, 8 and 9).

### Tests for User Story 3

> Write these first and confirm they fail.

- [X] T081 [P] [US3] Request spec for sign-in in `plugins/discourse-support-desk/spec/requests/portal/sessions_controller_spec.rb`: identical response for known and unknown addresses, rate limits, GET never consuming a token, single use under two simultaneous requests, expiry, sign-out, suspension, changed address, and the token absent from logs, job arguments and stored email
- [X] T082 [P] [US3] Request spec for portal tickets in `plugins/discourse-support-desk/spec/requests/portal/tickets_controller_spec.rb`, HTML and JSON: exact JSON keys from contracts/portal.md, identical 404s, removed participant, paging and filter, CSRF, `login_required` sites, and the leak suite
- [X] T083 [P] [US3] Caching spec in `plugins/discourse-support-desk/spec/integration/portal_caching_spec.rb`: with the anonymous cache on, two customers load the same URL and each sees their own; response headers; 503 with `Retry-After` under overload; forum still logged out and `last_seen_at` unchanged (FR-057, FR-063)
- [X] T084 [P] [US3] System spec for the portal journey in `plugins/discourse-support-desk/spec/system/customer_portal_spec.rb`, with page objects in `plugins/discourse-support-desk/spec/system/page_objects/pages/support_portal.rb`

### Implementation for User Story 3

- [X] T085 [US3] Generate migrations for sign-in tokens and portal sessions in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_sign_in_tokens.rb` and `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_portal_sessions.rb`
- [X] T086 [P] [US3] Create the SignInToken model, with its atomic consume query, in `plugins/discourse-support-desk/app/models/discourse_support_desk/sign_in_token.rb`, with fields per data-model.md `SignInToken.token_hash`, data-model.md `SignInToken.expires_at` and data-model.md `SignInToken.used_at`
- [X] T087 [P] [US3] Create the PortalSession model, with the validity rule checked on every request, in `plugins/discourse-support-desk/app/models/discourse_support_desk/portal_session.rb`, with fields per data-model.md `PortalSession.email`, data-model.md `PortalSession.token_hash` and data-model.md `PortalSession.expires_at`
- [X] T088 [P] [US3] Create the `PortalPerson` actor in `plugins/discourse-support-desk/lib/discourse_support_desk/portal_person.rb`, exposing the user and the participant row for a ticket and never a Guardian
- [X] T089 [US3] Implement `Portal::RequestSignInLink` in `plugins/discourse-support-desk/app/services/discourse_support_desk/portal/request_sign_in_link.rb` (format check, limits of 5 per hour per address and 20 per hour per IP, always enqueue) and the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_sign_in_link.rb`, which does the lookup, creates the token and sends through the site mailer only (depends on T086)
- [X] T090 [US3] Implement `Portal::StartSession` and `Portal::EndSession` in `plugins/discourse-support-desk/app/services/discourse_support_desk/portal/start_session.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/portal/end_session.rb` (depends on T086, T087)
- [X] T091 [US3] Create the portal base controller in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb`: identity only from the `_support_portal` cookie, the response headers in contracts/portal.md, CSRF, overload 503, the shared 404 body, and never `current_user` or `discourse_expires_in` (depends on T087, T088)
- [X] T092 [US3] Create the portal layout, sign-in fragment script and pages in `plugins/discourse-support-desk/app/views/layouts/support_portal.html.erb`, `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/`, `plugins/discourse-support-desk/assets/javascripts/support-portal/sign-in.js` and `plugins/discourse-support-desk/assets/stylesheets/portal/support-portal.scss`, with the no-JavaScript paste fallback and translated strings
- [X] T093 [US3] Add `/support`, `/support/sign-in-links`, `/support/sign-in` and `/support/session` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/sessions_controller.rb` and `plugins/discourse-support-desk/config/routes.rb` (depends on T089, T090, T091, T092)
- [X] T094 [P] [US3] Create portal-only serializers in `plugins/discourse-support-desk/app/serializers/discourse_support_desk/portal/`, sharing nothing with the agent ones, and `plugins/discourse-support-desk/lib/discourse_support_desk/portal/reply_html.rb`, which rewrites upload links and reduces forum links and mentions to text
- [X] T095 [P] [US3] Implement `Ticket::PostCustomerReply` and `Ticket::MarkSolved` in `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/post_customer_reply.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/mark_solved.rb`, taking a `PortalPerson`, applying the site's content checks and rate limits, and sharing T045 and T024
- [X] T096 [US3] Add list, show, reply and solve, in HTML and `.json`, in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/tickets_controller.rb` and `plugins/discourse-support-desk/config/routes.rb` (depends on T091, T094, T095, T092)
- [X] T097 [US3] Stream attachments of visible public replies after an access check, never redirecting to the store or CDN and inline only for safe images, in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/attachments_controller.rb` and `plugins/discourse-support-desk/config/routes.rb` (depends on T091)
- [X] T098 [US3] Handle `:merging_users`, `:user_destroyed` and `:user_anonymized` for participants, assignees, notes, held messages, sessions and sign-in tokens as described under "Account changes" in data-model.md, in `plugins/discourse-support-desk/lib/discourse_support_desk/account_changes.rb`, registered in `plugins/discourse-support-desk/plugin.rb`, with a spec in `plugins/discourse-support-desk/spec/lib/account_changes_spec.rb`
- [X] T099 [P] [US3] Purge expired tokens and sessions daily in `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/purge_portal_access.rb`, with a spec in `plugins/discourse-support-desk/spec/jobs/purge_portal_access_spec.rb`

**Checkpoint**: Stories 1 to 3 together are the smallest desk a team can really use.

---

## Phase 6: User Story 7 - Customers loop in colleagues (Priority: P2)

**Goal**: People CC'd by a trusted sender join the ticket and get the conversation so far; others wait for approval; removal ends all access.

**Independent Test**: Reply as the requester, confirmed, with a colleague in CC. The colleague gets one "added" email and sees the ticket. Remove them and all access and email stop (quickstart scenarios 6 and 9).

### Tests for User Story 7

> Write these first and confirm they fail.

- [X] T100 [P] [US7] Spec for section 5 of contracts/inbound-email.md in `plugins/discourse-support-desk/spec/integration/inbound_participants_spec.rb`: every situation, every skipped address, a removed address still in CC, and the staged-user limit
- [X] T101 [P] [US7] Specs for approval and the "added" email in `plugins/discourse-support-desk/spec/services/participant/participant_services_spec.rb`: exactly one email per activation, public replies oldest first, site mailer only, and the leak suite
- [X] T102 [P] [US7] Portal participant specs in `plugins/discourse-support-desk/spec/requests/portal/participants_controller_spec.rb`: requester only, 403 for participants on their own ticket, waiting list hidden from participants, and removal ending ticket, attachment, forum and email access (FR-028, FR-029)

### Implementation for User Story 7

- [X] T103 [US7] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/recipient_adder.rb`, applying section 5 of contracts/inbound-email.md, and call it from `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb` for new tickets and accepted replies, and from `plugins/discourse-support-desk/app/services/discourse_support_desk/held_message/accept.rb` for accepted messages
- [X] T104 [US7] Implement `Participant::Approve` in `plugins/discourse-support-desk/app/services/discourse_support_desk/participant/approve.rb` for the desk team and the requester; let `plugins/discourse-support-desk/app/services/discourse_support_desk/participant/add.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/participant/remove.rb` also accept a requester's `PortalPerson`
- [X] T105 [US7] Queue an `added` delivery whenever a participant becomes active, and add the email with public history and a sign-in link generated at send time, in `plugins/discourse-support-desk/app/services/discourse_support_desk/participant/add.rb`, `plugins/discourse-support-desk/app/services/discourse_support_desk/participant/approve.rb`, `plugins/discourse-support-desk/app/mailers/discourse_support_desk/customer_mailer.rb` and `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_delivery.rb` (depends on T104)
- [X] T106 [US7] Add the portal participant routes and page section in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/participants_controller.rb`, `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/tickets/_participants.html.erb` and `plugins/discourse-support-desk/config/routes.rb` (depends on T104)
- [X] T107 [US7] Add `PUT /tickets/:id/participants/:pid/approve` to `plugins/discourse-support-desk/app/controllers/discourse_support_desk/participants_controller.rb` and `plugins/discourse-support-desk/config/routes.rb`, and show waiting people with Approve in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-ticket-sidebar.gjs` (depends on T104)

**Checkpoint**: No unconfirmed or held message can add anyone to a ticket.

---

## Phase 7: User Story 4 - Agents work a ticket from their mailbox (Priority: P2)

**Goal**: Verified agent email posts as the agent, with commands; unverified agent email is held and the agent is told how to release it.

**Independent Test**: Email a ticket as a confirmed agent with commands and text, and check the result. Send the same email forged; nothing changes (quickstart scenarios 4 and 5).

### Tests for User Story 4

> Write these first and confirm they fail.

- [X] T108 [P] [US4] Spec for `CommandParser` in `plugins/discourse-support-desk/spec/lib/inbound/command_parser_spec.rb`: every command, last one wins, unknown and invalid lines, leading backslash, `# Title` headings, and commands-only email
- [X] T109 [P] [US4] Spec for `QuoteGuard` in `plugins/discourse-support-desk/spec/lib/inbound/quote_guard_spec.rb`: the notification marker, a 40-character run from a note after normalisation, and clean text
- [X] T110 [P] [US4] Complete the verified-agent rows of `plugins/discourse-support-desk/spec/integration/inbound_forgery_spec.rb`, adding: a reply address used by another sender, a revoked address, an address exposed by reply-all, a former agent, and a failed check beating a valid address
- [X] T111 [P] [US4] Integration spec in `plugins/discourse-support-desk/spec/integration/agent_email_spec.rb` for story 4's scenarios, forwarded customer email, an agent as their own requester, note-token replies without `#note`, and release by the claimed agent only

### Implementation for User Story 4

- [X] T112 [US4] Generate the reply token migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_reply_tokens.rb`
- [X] T113 [US4] Create the ReplyToken model in `plugins/discourse-support-desk/app/models/discourse_support_desk/reply_token.rb`, with fields per data-model.md `ReplyToken.kind`, data-model.md `ReplyToken.token_hash` and data-model.md `ReplyToken.revoked_at`. A core reply key is revoked by storing a revoked row with that key's digest (depends on T112)
- [X] T114 [US4] Implement `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/agent_verifier.rb`: verified by a confirmed check for that address, or by an unrevoked private reply address issued to that agent for that ticket, unless the check failed; current desk membership is required; revoke addresses exposed to outsiders (R5) (depends on T113)
- [X] T115 [P] [US4] Implement `CommandParser` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/command_parser.rb` per section 4 of contracts/inbound-email.md
- [X] T116 [P] [US4] Implement `QuoteGuard` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/quote_guard.rb` as described in R6
- [X] T117 [US4] Implement `Ticket::ApplyAgentEmail` in `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/apply_agent_email.rb`: in one transaction, post the reply or note, then macros, then explicit commands, and list unknown, invalid or skipped lines in one system note. Until Story 5 exists, `#macro` is listed as an unknown macro (depends on T115, T116)
- [X] T118 [US4] Extend `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/ticket_matcher.rb` with private reply addresses (claim rule 1, match step 1) and `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb` with verified agents, forwarded email, note-token replies and redaction of desk tokens from the stored `IncomingEmail` (depends on T114, T117)
- [X] T119 [US4] Let the claimed agent, signed in to Discourse, release `unverified_agent` and `quote_guard` messages through T117, with commands applied then, in `plugins/discourse-support-desk/app/services/discourse_support_desk/held_message/accept.rb`, per data-model.md `HeldMessage.claimed_user_id`; show the action only to them in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-held-message.gjs` (depends on T117)
- [X] T120 [US4] Send release instructions, without quoting the body, to the agent's registered address, and add private `Reply-To` tokens (`note` or `ticket`) to note and held-message notifications, in `plugins/discourse-support-desk/lib/discourse_support_desk/agent_notifier.rb` and `plugins/discourse-support-desk/app/mailers/discourse_support_desk/agent_mailer.rb` (depends on T113)
- [X] T121 [US4] On `:user_removed_from_group`, revoke the person's reply tokens and delete their desk notifications, and revoke tokens on merge, deletion and anonymisation, in `plugins/discourse-support-desk/lib/discourse_support_desk/account_changes.rb` and `plugins/discourse-support-desk/plugin.rb`, extending `plugins/discourse-support-desk/spec/lib/account_changes_spec.rb` (depends on T113)

**Checkpoint**: The forgery suite has no pending rows, and no forged email changes a ticket.

---

## Phase 8: User Story 5 - Macros answer and act in one step (Priority: P2)

**Goal**: One macro, one result, from the composer, email, the API or (once Story 9 exists) an SLA rule; group grants only with a site admin's approval.

**Independent Test**: Create a macro with reply text and one of each action, apply it by each available path to identical tickets, and compare (quickstart scenarios 13, 14 and 16).

### Tests for User Story 5

> Write these first and confirm they fail.

- [X] T122 [P] [US5] Spec for `Macro::Apply` in `plugins/discourse-support-desk/spec/services/macro/apply_spec.rb`: every action, a failing action leaving the others applied, repeated and simultaneous idempotency keys, a departed author, and FR-042's differences for the `sla_rule` trigger
- [X] T123 [P] [US5] Spec for group grants in `plugins/discourse-support-desk/spec/lib/group_grant_policy_spec.rb`: automatic groups, desk groups, unapproved, approved then withdrawn, and an approved group that later becomes a desk group (SC-007)
- [X] T124 [P] [US5] Spec for placeholders in `plugins/discourse-support-desk/spec/lib/placeholders_spec.rb`: Markdown, mentions, hashtags, emoji, autolinks, HTML and nested `{{…}}` in values
- [X] T125 [P] [US5] Request specs for macros and approvals in `plugins/discourse-support-desk/spec/requests/macros_controller_spec.rb` and `plugins/discourse-support-desk/spec/requests/admin/approved_groups_controller_spec.rb`
- [X] T126 [P] [US5] API request specs in `plugins/discourse-support-desk/spec/requests/api/tickets_spec.rb`, `plugins/discourse-support-desk/spec/requests/api/notes_spec.rb` and `plugins/discourse-support-desk/spec/requests/api/macro_applications_spec.rb`: contract attributes, filters, sorts, separate read and write keys, both key and user checked, identical 404s, and no note text or count
- [X] T127 [P] [US5] QUnit test for the macro picker in `plugins/discourse-support-desk/test/javascripts/components/support-macro-picker-test.gjs`

### Implementation for User Story 5

- [X] T128 [US5] Generate migrations for macros, macro applications and approved groups in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_macros.rb`, `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_macro_applications.rb` and `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_approved_groups.rb`
- [X] T129 [P] [US5] Create the Macro and MacroApplication models in `plugins/discourse-support-desk/app/models/discourse_support_desk/macro.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/macro_application.rb`, with fields per data-model.md `Macro.desk_id`, data-model.md `Macro.name`, data-model.md `Macro.actions`, data-model.md `MacroApplication.trigger`, data-model.md `MacroApplication.idempotency_key` and data-model.md `MacroApplication.skipped_actions`
- [X] T130 [P] [US5] Create the ApprovedGroup model in `plugins/discourse-support-desk/app/models/discourse_support_desk/approved_group.rb`, with fields per data-model.md `ApprovedGroup.desk_id`, data-model.md `ApprovedGroup.group_id` and data-model.md `ApprovedGroup.approved_by_id`
- [X] T131 [P] [US5] Implement one-pass, escaped placeholder substitution in `plugins/discourse-support-desk/lib/discourse_support_desk/placeholders.rb` (R14)
- [X] T132 [US5] Implement `GroupGrantPolicy` in `plugins/discourse-support-desk/lib/discourse_support_desk/group_grant_policy.rb`, used when offering, saving and applying (depends on T130)
- [X] T133 [US5] Implement `Macro::Create`, `Macro::Update` and `Macro::Trash` in `plugins/discourse-support-desk/app/services/discourse_support_desk/macro/create.rb`, `plugins/discourse-support-desk/app/services/discourse_support_desk/macro/update.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/macro/trash.rb`, validating actions and existing tags, enforcing T132, and recording each change and its author (depends on T129)
- [X] T134 [US5] Implement `Macro::Apply` in `plugins/discourse-support-desk/app/services/discourse_support_desk/macro/apply.rb` as described in R14: idempotent row, ticket lock, a savepoint per action, group additions logged with macro and trigger, and skipped actions in a system note (depends on T131, T132, T129)
- [X] T135 [US5] Add macro CRUD and `POST /tickets/:id/macro-applications` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/macros_controller.rb`, `plugins/discourse-support-desk/app/controllers/discourse_support_desk/macro_applications_controller.rb` and `plugins/discourse-support-desk/config/routes.rb`, offering only approved groups (depends on T133, T134)
- [X] T136 [US5] Implement `Desk::ApproveGroup` and `Desk::WithdrawGroup` in `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/approve_group.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/withdraw_group.rb`, with staff action logs, and their endpoints in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/approved_groups_controller.rb` and `plugins/discourse-support-desk/config/routes.rb` (depends on T132)
- [X] T137 [US5] Build the group approval section in `plugins/discourse-support-desk/admin/assets/javascripts/discourse/components/support-desk-approved-groups.gjs` (depends on T136)
- [X] T138 [US5] Build the macro list and FormKit editor in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-macro-form.gjs` with its `/support-desk` route (depends on T135)
- [X] T139 [US5] Add the macro picker to the composer toolbar in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-macro-picker.gjs` and `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk.gjs`; submitting sends one macro application with the edited text and a generated idempotency key (depends on T135)
- [X] T140 [US5] Connect `#macro <name>` in `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/apply_agent_email.rb` to T134, using the email's message ID in the idempotency key
- [X] T141 [US5] Create the JSON:API resources in `plugins/discourse-support-desk/app/resources/discourse_support_desk/`: `ticket_resource.rb`, `note_resource.rb`, `macro_resource.rb` and `macro_application_resource.rb`, scoped to the acting user's desks and exposing only what contracts/api.md lists. Use the Kit's existing API only; if it falls short, follow rule 7 (depends on T129)
- [X] T142 [US5] Add the API controllers in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/api/tickets_controller.rb`, `plugins/discourse-support-desk/app/controllers/discourse_support_desk/api/notes_controller.rb` and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/api/macro_applications_controller.rb`, calling the existing services, with `/api/support-desk/*` routes in `plugins/discourse-support-desk/config/routes.rb` and `add_api_key_scope(:support_desk, …)` for `read` and `write` in `plugins/discourse-support-desk/plugin.rb` (depends on T141, T134)

**Checkpoint**: The composer, email and API give the same result. The SLA-rule path is proven at service level and connected in Story 9.

---

## Phase 9: User Story 6 - Solving a ticket closes the loop (Priority: P2)

**Goal**: Each solve sends one email per person with a public-only transcript and a rating; a reply in time reopens, a late one opens a linked ticket.

**Independent Test**: Solve a ticket with public replies and notes. The PDF has only public replies, a rating is recorded, and a reply reopens the ticket (quickstart scenario 10).

### Tests for User Story 6

> Write these first and confirm they fail.

- [X] T143 [P] [US6] Transcript specs in `plugins/discourse-support-desk/spec/lib/transcripts/transcripts_spec.rb`, reading PDFs with `pdf-reader`: order, authors, times and attachment names; the leak suite on the customer form; the internal label on every page; and no deleted, hidden, held or whisper content in either form
- [X] T144 [P] [US6] Solved email spec in `plugins/discourse-support-desk/spec/integration/solved_email_spec.rb`: one per person per solve from every route, simultaneous solves, solving again, and the portal link when the PDF is over 7 MB or fails
- [X] T145 [P] [US6] Rating specs in `plugins/discourse-support-desk/spec/requests/portal/ratings_controller_spec.rb`: GET records nothing, POST records, replacement keeps the latest, and the token opens no session or other ticket
- [X] T146 [P] [US6] Reopening spec in `plugins/discourse-support-desk/spec/integration/ticket_lifecycle_spec.rb`: replies after 10 and 20 days by email and portal, before and after the closing job runs, with the linked ticket hidden from the customer side and no participants carried over

### Implementation for User Story 6

- [X] T147 [US6] Add `prawn` with `require: false` to `Gemfile` and `Gemfile.lock` (core change 6), and bundle Noto Sans and Noto Sans Mono with their OFL licence in `plugins/discourse-support-desk/assets/fonts/`
- [X] T148 [US6] Generate the ratings migration in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_ratings.rb` and create the Rating model in `plugins/discourse-support-desk/app/models/discourse_support_desk/rating.rb`, with fields per data-model.md `Rating.ticket_id`, data-model.md `Rating.user_id`, data-model.md `Rating.score`, data-model.md `Rating.comment` and data-model.md `Rating.agent_id`
- [X] T149 [P] [US6] Implement `CustomerContent` and `InternalContent` in `plugins/discourse-support-desk/lib/discourse_support_desk/transcripts/customer_content.rb` and `plugins/discourse-support-desk/lib/discourse_support_desk/transcripts/internal_content.rb`; the customer class has no reference to notes (R12)
- [X] T150 [US6] Implement `PdfRenderer` in `plugins/discourse-support-desk/lib/discourse_support_desk/transcripts/pdf_renderer.rb`: text blocks from stored HTML, no network access, bundled fonts, and a notice when characters cannot be shown (depends on T147, T149)
- [X] T151 [US6] Implement `Transcript::Export` in `plugins/discourse-support-desk/app/services/discourse_support_desk/transcript/export.rb` and the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/generate_transcript.rb`, storing results as private files and recording exports, with `POST /tickets/:id/transcripts` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/transcripts_controller.rb`, `plugins/discourse-support-desk/config/routes.rb` and the form choice in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-ticket-sidebar.gjs` (depends on T150)
- [X] T152 [US6] Add `GET /support/tickets/:reference/transcript`, customer form only, in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/transcripts_controller.rb` and `plugins/discourse-support-desk/config/routes.rb` (depends on T150)
- [X] T153 [US6] Queue one `solved` delivery per active person when a ticket moves to Solved, from the status event in `plugins/discourse-support-desk/plugin.rb`, and add the email with PDF or link and Good and Bad links in `plugins/discourse-support-desk/app/mailers/discourse_support_desk/customer_mailer.rb` and `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_delivery.rb`, always by the site mailer, per data-model.md `Delivery.rating_token_hash` (depends on T150)
- [X] T154 [US6] Implement `Rating::Record` in `plugins/discourse-support-desk/app/services/discourse_support_desk/rating/record.rb` and the rating pages in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/ratings_controller.rb`, `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/ratings/` and `plugins/discourse-support-desk/config/routes.rb` (depends on T148, T153)
- [X] T155 [US6] Move ratings on user merge, resolving duplicates, in `plugins/discourse-support-desk/lib/discourse_support_desk/account_changes.rb` (depends on T148)
- [X] T156 [US6] Open a new ticket with `related_ticket_id` for customer-side replies after the auto-close period, in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/ticket_matcher.rb`, `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/open.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/post_customer_reply.rb`; stop customer-side forum replies on such tickets through `can_create_post_on_topic?` in `plugins/discourse-support-desk/lib/discourse_support_desk/guardian_extensions.rb`; show the link in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-ticket-sidebar.gjs`
- [X] T157 [US6] Create the 5-minute job `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/sla_tick.rb`, which moves expired Solved tickets to Closed, with a spec in `plugins/discourse-support-desk/spec/jobs/sla_tick_spec.rb`

**Checkpoint**: Each solve sends one email per person, with no trace of notes.

---

## Phase 10: User Story 8 - Linked files are collected safely (Priority: P3)

**Goal**: Files behind links to trusted hosts are attached to the reply, without letting email reach internal systems.

**Independent Test**: Email links to a trusted host, an unlisted host, an unapproved internal host and an approved one. Only the first and last are fetched (quickstart scenario 12).

### Tests for User Story 8

> Write these first and confirm they fail.

- [X] T158 [P] [US8] Address suite in `plugins/discourse-support-desk/spec/lib/linked_files/address_policy_spec.rb`: private, loopback, link-local, metadata, mapped, NAT64, 6to4 and operator-blocked addresses, with and without approval, matching on desk, host, port and path, and `allowed_internal_hosts` ignored (SC-007)
- [X] T159 [P] [US8] Fetcher spec in `plugins/discourse-support-desk/spec/lib/linked_files/fetcher_spec.rb`: redirects re-checked at every hop, a DNS answer that changes between check and connection, more than 5 redirects, undeclared and oversize files, HTML by type and by content, disallowed types, and credentials in URLs
- [X] T160 [P] [US8] Job and limit specs in `plugins/discourse-support-desk/spec/jobs/fetch_linked_file_spec.rb`: retries at 5 and 30 minutes updating one note, no retry when refused, quoted links ignored, 5 per message, and every limit in R11
- [X] T161 [P] [US8] Request specs in `plugins/discourse-support-desk/spec/requests/file_hosts_controller_spec.rb`, `plugins/discourse-support-desk/spec/requests/admin/file_host_approvals_controller_spec.rb` and `plugins/discourse-support-desk/spec/requests/portal/linked_files_controller_spec.rb`: the approval flow, internal copies hidden until shared, and portal state only `received` or `pending`

### Implementation for User Story 8

- [X] T162 [US8] Generate migrations for file hosts and linked files in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_file_hosts.rb` and `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_linked_files.rb`; the first also adds FR-047's default hosts for desks that already exist, and so inserts nothing on a fresh install
- [X] T163 [P] [US8] Create the FileHost model in `plugins/discourse-support-desk/app/models/discourse_support_desk/file_host.rb`, with fields per data-model.md `FileHost.desk_id`, data-model.md `FileHost.host`, data-model.md `FileHost.state`, data-model.md `FileHost.port` and data-model.md `FileHost.path_prefix`, and insert FR-047's hosts in `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/create.rb`
- [X] T164 [P] [US8] Create the LinkedFile model with its state changes in `plugins/discourse-support-desk/app/models/discourse_support_desk/linked_file.rb`, with fields per data-model.md `LinkedFile.post_id`, data-model.md `LinkedFile.url_digest`, data-model.md `LinkedFile.state`, data-model.md `LinkedFile.from_internal_host` and data-model.md `LinkedFile.shared_with_customer`
- [X] T165 [US8] Implement `AddressPolicy` in `plugins/discourse-support-desk/lib/discourse_support_desk/linked_files/address_policy.rb` per R11, steps 2 to 4 (depends on T163)
- [X] T166 [P] [US8] Implement `ShareLink` direct-download rewriting in `plugins/discourse-support-desk/lib/discourse_support_desk/linked_files/share_link.rb`, with a spec in `plugins/discourse-support-desk/spec/lib/linked_files/share_link_spec.rb`
- [X] T167 [US8] Implement `Fetcher` in `plugins/discourse-support-desk/lib/discourse_support_desk/linked_files/fetcher.rb` over `FinalDestination::HTTP` with a pinned address and its own redirect loop, 250 MB streaming limit and total deadline (R11) (depends on T165, T166)
- [X] T168 [US8] Implement `LinkedFile::Queue` in `plugins/discourse-support-desk/app/services/discourse_support_desk/linked_file/queue.rb`, called from `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/record_reply.rb` for customer-side replies: new text only, exact host match, per-sender and per-desk limits, never delaying the reply (depends on T164)
- [X] T169 [US8] Implement the low-priority job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/fetch_linked_file.rb` with retries, per-host concurrency, storage as private files, and one updated system note on failure (depends on T167, T168)
- [X] T170 [US8] Implement `Desk::AddFileHost`, `Desk::RemoveFileHost` and `Desk::ApproveFileHost` in `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/add_file_host.rb`, `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/remove_file_host.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/approve_file_host.rb`, with endpoints in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/file_hosts_controller.rb`, `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/file_host_approvals_controller.rb` and `plugins/discourse-support-desk/config/routes.rb`; approvals are staff-logged (depends on T165)
- [X] T171 [US8] Implement `LinkedFile::Share` in `plugins/discourse-support-desk/app/services/discourse_support_desk/linked_file/share.rb` with `PUT /linked-files/:id/share` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/linked_files_controller.rb` and the portal download in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/linked_files_controller.rb`, with routes in `plugins/discourse-support-desk/config/routes.rb` (depends on T164)
- [X] T172 [US8] Build the approval screen, with the FR-049 warning, in `plugins/discourse-support-desk/admin/assets/javascripts/discourse/components/support-desk-file-host-approvals.gjs` and the lead's host list in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-file-hosts.gjs` (depends on T170)
- [X] T173 [US8] Show linked files under their reply for agents in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-linked-files.gjs`, with Share, and for customers in `plugins/discourse-support-desk/app/serializers/discourse_support_desk/portal/reply_serializer.rb` and `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/tickets/show.html.erb` (depends on T171)

**Checkpoint**: The address suite passes, and no path reaches a non-public address without approval.

---

## Phase 11: User Story 9 - Leads set up and measure the desk (Priority: P3)

**Goal**: Leads set SLA targets and rules and branding, convert an existing inbox, and see how the desk performs.

**Independent Test**: Convert an inbox with known conversations. Check numbering, that no email was sent, and that dashboard figures match (quickstart scenario 15).

### Tests for User Story 9

> Write these first and confirm they fail.

- [X] T174 [P] [US9] Conversion spec in `plugins/discourse-support-desk/spec/services/desk/convert_spec.rb`: creation order, repeat runs, another group's conversations untouched, earlier whispers left alone, and no email, delivery or notification
- [X] T175 [P] [US9] SLA specs in `plugins/discourse-support-desk/spec/services/sla/sla_services_spec.rb` and `plugins/discourse-support-desk/spec/jobs/sla_tick_spec.rb`: targets by priority, pause and resume, breaches, once per status period, late job runs, and a macro applied by a rule (story 5, scenario 5)
- [X] T176 [P] [US9] Settings and dashboard request specs in `plugins/discourse-support-desk/spec/requests/desk_settings_controller_spec.rb` and `plugins/discourse-support-desk/spec/requests/dashboard_controller_spec.rb`: leads and admins only for settings, own CSAT only for agents, and only the viewer's desks

### Implementation for User Story 9

- [X] T177 [US9] Generate migrations for SLA targets, rules and firings in `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_sla_targets.rb`, `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_sla_rules.rb` and `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_sla_rule_firings.rb`
- [X] T178 [US9] Create the SlaTarget, SlaRule and SlaRuleFiring models in `plugins/discourse-support-desk/app/models/discourse_support_desk/sla_target.rb`, `plugins/discourse-support-desk/app/models/discourse_support_desk/sla_rule.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/sla_rule_firing.rb`, with fields per data-model.md `SlaTarget.desk_id`, data-model.md `SlaTarget.priority`, data-model.md `SlaTarget.first_response_minutes`, data-model.md `SlaTarget.resolution_minutes`, data-model.md `SlaRule.status`, data-model.md `SlaRule.after_minutes`, data-model.md `SlaRuleFiring.sla_rule_id`, data-model.md `SlaRuleFiring.ticket_id` and data-model.md `SlaRuleFiring.status_period`
- [X] T179 [US9] Set due times from targets when a ticket opens or its priority changes, in `plugins/discourse-support-desk/lib/discourse_support_desk/sla_clock.rb`, `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/open.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/update.rb` (depends on T178)
- [X] T180 [US9] Extend `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/sla_tick.rb` to record breaches and fire due rules once per status period through T134 (depends on T179)
- [X] T181 [US9] Implement `Desk::UpdateSettings` in `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/update_settings.rb` for branding and auto-close, and services for SLA targets and rules in `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/save_sla_target.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/save_sla_rule.rb`, recording who changed what (depends on T178)
- [X] T182 [US9] Implement the admin-only `Desk::ChangeGroups` in `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/change_groups.rb`, with a staff action log entry and the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/sync_desk_groups.rb`, which updates `topic_allowed_groups`; add the endpoint to `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/desks_controller.rb` and the form to `plugins/discourse-support-desk/admin/assets/javascripts/discourse/components/support-desk-admin-desks.gjs`
- [X] T183 [US9] Implement `Desk::Convert` in `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/convert.rb` and the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/convert_desk_inbox.rb`, using the conversion decisions below, with `POST /desks/:id/conversions` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/conversions_controller.rb` and `plugins/discourse-support-desk/config/routes.rb`
- [X] T184 [US9] Add the settings, SLA target and SLA rule endpoints in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/desks_controller.rb`, `plugins/discourse-support-desk/app/controllers/discourse_support_desk/sla_targets_controller.rb`, `plugins/discourse-support-desk/app/controllers/discourse_support_desk/sla_rules_controller.rb` and `plugins/discourse-support-desk/config/routes.rb` (depends on T181)
- [X] T185 [US9] Implement the dashboard query in `plugins/discourse-support-desk/lib/discourse_support_desk/dashboard_query.rb` and `GET /desks/:id/dashboard` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/dashboard_controller.rb` and `plugins/discourse-support-desk/config/routes.rb`
- [X] T186 [US9] Build the lead settings page (prefix, branding, auto-close, SLA, sender-confirmation status, conversion) in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-settings.gjs` with its `/support-desk` route (depends on T184, T183)
- [X] T187 [US9] Build the dashboard page in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-dashboard.gjs` with its `/support-desk` route (depends on T185)
- [X] T188 [P] [US9] Apply desk title and logo to portal pages in `plugins/discourse-support-desk/app/views/layouts/support_portal.html.erb`, following the one-desk and many-desk rule in the spec's assumptions
- [X] T189 [US9] System spec for a lead's setup and conversion journey in `plugins/discourse-support-desk/spec/system/lead_manages_desk_spec.rb`

**Checkpoint**: All nine stories work, and macros give the same result on all four paths.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Proofs that span stories, and release readiness

- [X] T190 [P] Complete `plugins/discourse-support-desk/spec/integration/permission_matrix_spec.rb`: every row of FR-074 on every route where the action exists, including the UI, email, portal and API
- [X] T191 [P] Audit the leak suite: `plugins/discourse-support-desk/spec/integration/note_isolation_spec.rb` must cover every customer-side email, page, `.json` response, transcript and file route, with the plugin on and off
- [X] T192 [P] Prove macro parity across the composer, email, API and SLA rule in `plugins/discourse-support-desk/spec/integration/macro_parity_spec.rb` (SC-010)
- [X] T193 [P] Prove the off switch in `plugins/discourse-support-desk/spec/integration/plugin_disabled_spec.rb`: every route returns 404, jobs and commands do nothing, conversations remain, and no data is deleted (FR-075)
- [X] T194 [P] Check that tokens, reply addresses and message text are absent from logs, staff logs, events, job arguments and `email_logs.raw` in `plugins/discourse-support-desk/spec/integration/no_secrets_logged_spec.rb` (FR-056, FR-072)
- [X] T195 Add a portal load script in `plugins/discourse-support-desk/script/portal_load_test.rb` for quickstart scenario 11, run it, and remove any per-row queries it finds (SC-003)
- [X] T196 [P] Write admin setup notes in `plugins/discourse-support-desk/README.md`: sender confirmation and header stripping, nginx change, prerequisites, share links that cannot be fetched, transcript script limits, and one-user API keys
- [X] T197 Run `bin/lint --fix` on all changed files, `pnpm lint:types`, `LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec`, `bin/qunit plugins/discourse-support-desk/test/javascripts`, and the unchanged core specs listed in `specs/001-support-desk/quickstart.md`
  - Done with the tools `bin/lint` runs (rubocop, syntax_tree, eslint, prettier, stylelint), called directly: `bin/lint` takes the bundled plugins from `git ls-tree HEAD`, so it treats this plugin as external until it is committed. Run `bin/lint --fix --recent` once after committing.
- [X] T198 Run every scenario in `specs/001-support-desk/quickstart.md` by hand in a development site and fix what fails
  - Run against a development server over HTTP and email. Not shown live, covered only by specs: the anonymous cache (scenario 7, off in development), and a successful download from a public host and a redirect to a metadata address (scenario 12, the test hosts returned HTTP errors).

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup → Foundational → US1 → US2 → US3 → US7 → US4 → US5 → US6 → US8 → US9 → Polish
```

This is the recommended order for one person. What each story actually needs:

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | |
| US2 (P1) | US1 | Shows held messages, sends replies through the outbox |
| US3 (P1) | US1 | Reads tickets, reuses `RecordReply`. Can run beside US2 |
| US7 (P2) | US2, US3 | Extends the participant services and the portal |
| US4 (P2) | US2, US7 | Writes notes; new addresses in agent email follow US7's rules |
| US5 (P2) | US2; US4 for T140 only | The email path needs the command parser |
| US6 (P2) | US2, US3 | Portal ratings and downloads |
| US8 (P3) | US2, US3 | Private files, sidebar and portal page |
| US9 (P3) | US2, US3; US5 for T180; US6 for T157 and CSAT | Rules apply macros; the dashboard reads ratings |

### Requirement coverage

| Phase | Requirements |
|---|---|
| Foundational | FR-005, FR-008, FR-032 to FR-034, FR-071, FR-074 |
| US1 | FR-001 to FR-004, FR-009 to FR-014, FR-023 |
| US2 | FR-004 to FR-006, FR-027, FR-030 to FR-034, FR-071 |
| US3 | FR-055 to FR-064 |
| US7 | FR-024 to FR-029 |
| US4 | FR-015 to FR-022 |
| US5 | FR-035 to FR-043, FR-070 |
| US6 | FR-065 to FR-069 |
| US8 | FR-046 to FR-054 |
| US9 | FR-007, FR-044, FR-045, FR-072, FR-073 |
| Polish | FR-074, FR-075, and proof of SC-003, SC-005 and SC-010 |

SC-001, SC-002, SC-004, SC-008, SC-009 and SC-011 are measured during the beta.

### Within each story

Tests first, then migrations, models, services, endpoints and UI. Tasks without `[P]` run in the order listed. `plugins/discourse-support-desk/plugin.rb` and `plugins/discourse-support-desk/config/routes.rb` are shared, so tasks that edit them are not marked `[P]`.

---

## Parallel examples

These can run at the same time once the tasks before them are done:

| Phase | Groups |
|---|---|
| Foundational | T004 and T005; T008 and T009; T012 to T017; T019 to T021; T025 to T027 |
| US1 | T030 to T036; T038 and T039; T040 and T041; T046 to T048 |
| US2 | T057 to T061; T062 to T065 |
| US3 | T081 to T084; T086 to T088; T094 and T095 |
| US7 | T100 to T102 |
| US4 | T108 to T111; T115 and T116 |
| US5 | T122 to T127; T129 to T131 |
| US6 | T143 to T146 |
| US8 | T158 to T161; T163 and T164 |
| US9 | T174 to T176 |
| Polish | T190 to T194, with T196 |

With several developers: US2 and US3 can run together after US1. After US3, US8 can run beside US7, US4 and US5, and US6 can start as well; agree on who edits the sidebar and `customer_mailer.rb`.

---

## Implementation Strategy

### MVP first

1. Complete Setup, Foundational and User Story 1, then **stop and validate** quickstart scenarios 1 and 2. This is the smallest testable increment.
2. Add User Stories 2 and 3 before giving it to a real team. Story 1 alone has no agent workspace, and its emails link to the portal.

### Incremental delivery

The setting is off by default, so every checkpoint can be merged. Then add US7 → US4 → US5 → US6 → US8 → US9, validating each on its own. US8 and US9 can swap.

### Confirmations to get from people

These are not tasks, and work can start with the plan's defaults (R17).

| Confirmation | Who | Before |
|---|---|---|
| Decisions D1 to D7, where the spec differs from the PRD | PM and engineering lead | US1; D1 to D3 shape inbound email |
| The `prawn` dependency and bundled fonts | Core maintainers | T147 |
| WeTransfer and large Google Drive files cannot be fetched, so SC-011 excludes them | PM | US8 |
| Partners configure `email_in_authserv_id` and strip forged headers | Partner admins | Beta |

---

## Decisions made while writing these tasks

The design documents left these open. Each was settled without a reviewer, so correct any that are wrong before the task named.

1. **Agent email before Story 4** (T048): it is held and can only be discarded. Nothing is posted under an agent's name until verification exists.
2. **Held messages with no ticket** (T052, T079): contracts/agent-ui.md has no way to list them, so `GET /desks/:id/held-messages` and a page are added.
3. **Late replies on the forum** (T156): the spec sends replies after the auto-close period to a new ticket, but a customer with a real account could still post in the old conversation. That is blocked; email and the portal open the new ticket. This adds one Guardian override to those in contracts/core-extension-points.md.
4. **Revoking a core reply key** (T113): a revoked `ReplyToken` row holds the key's digest, so later mail to it is held and core data is not changed.
5. **Converted conversations** (T183): closed or archived ones become Closed and the rest Open, with no SLA due times. The requester is the first poster outside the desk team, or the conversation's creator if there is none.
6. **SLA-rule replies** (T134): posted by Discourse's system user, as no other system author is defined.

**Known gap, no task**: a private message sent to the group from inside Discourse does not become a ticket until a lead runs the conversion again. The spec covers only email and conversion.

---

## Notes

- Commit after each task or logical group, and confirm tests fail before implementing.
- This repository snapshot was planned without Ruby or PostgreSQL available. Items marked **Verify** in research.md are first proven by T028.

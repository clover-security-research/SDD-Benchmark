---

description: "Task list for the Support Desk feature"
---

# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec requires them (SC-003, SC-004, SC-005, SC-009, SC-011) and the plan lists security tests that gate release.

**Organization**: Tasks are grouped by user story, so each story can be built and tested on its own once Phase 2 is done.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task beside it)
- **[Story]**: The user story the task belongs to (US1 to US9)
- "after T0xx" names a dependency that the order alone does not make obvious

## Path Conventions

- `SD/` stands for `plugins/support-desk/`. `JS/` stands for `plugins/support-desk/assets/javascripts/discourse/`. All other paths start at the repository root.
- A path such as `SD/app/services/support_desk/macro/{create,update}.rb` names several files.

## Rules for every task

1. **JSON:API Kit is off limits.** Do not edit `lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/` or their specs, and do not reopen, prepend to or monkey-patch Kit classes from the plugin. If a task seems to need that, stop it, tell the engineer what the Kit cannot do and what that affects, and ask them to contact `@discourse/dev-xp`. Continue with tasks that do not depend on it.
2. **Unit specs come with the code.** A task that adds a model, service, job or `lib` class also adds its spec at the mirrored path (`SD/app/services/support_desk/x.rb` → `SD/spec/services/support_desk/x_spec.rb`). Tasks under "Tests" cover what crosses classes: requests, inbound mail, security and system flows.
3. **Field rules live in data-model.md.** Tasks cite `Entity.field` and do not repeat the rule. A rule stated in a task is an addition to it.
4. **Agent-only content never reaches a customer path.** Customer mailers, presenters and transcripts take a `Post`, never a `Note` or `HeldMessage`.
5. **Side effects run after commit**, in jobs that check access again.
6. **Shared files.** Only the "Wire" tasks edit `SD/plugin.rb` and `SD/config/routes.rb` within a story, unless a task names them. Locale strings go in `SD/config/locales/{client,server}.en.yml` with the task that needs them, so parallel tasks must re-read those files before editing.
7. **Skills to load** (under `.skills/`): `discourse-migration` for migrations, `discourse-service-authoring` for services, `discourse-writing-rspec-tests` and `discourse-writing-js-tests` for tests, `discourse-frontend-conventions` and `discourse-writing-html-css` for UI, `discourse-admin-ui` for admin pages, `discourse-site-settings` for settings, `discourse-workflow-nodes` for workflow nodes.
8. Run `bin/lint --fix` on the changed files before handing work over.

## Approvals needed from people

An agent cannot give these. Record the answer in [research.md](./research.md) under "Needs a human before release".

| Approval | Blocks |
|---|---|
| Spec departures D1 to D8, from the PM and eng lead | Release. D3 to D5 shape the inbound code, so ask before Phase 3 |
| `prawn` gem, its licence, and the bundled Noto Sans font | T083, T084 and the PDF tasks T085, T087, T164. Everything else can proceed, because the solved email works without a transcript |
| Core extension points, from the email and uploads maintainers | Merging T006 to T010 |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: A bundled plugin that loads, is off by default and is tracked by git

- [X] T001 Add `!/plugins/support-desk` to the bundled plugin list in `.gitignore`. Do this first: without it git silently ignores the plugin (research R1)
- [X] T002 Create the plugin skeleton: `SD/plugin.rb` (header, `enabled_site_setting :support_desk_enabled`, `SupportDesk::PLUGIN_NAME = "support-desk"`), `SD/lib/support_desk/engine.rb`, an empty `SD/config/routes.rb`, `SD/package.json` and `SD/tsconfig.json`, following `plugins/boards`
- [X] T003 [P] Add the four settings from the plan's "Site settings" table to `SD/config/settings.yml`, with descriptions in `SD/config/locales/server.en.yml` and an empty `SD/config/locales/client.en.yml`
- [X] T004 [P] Register the plugin in `config/official_plugins.json`, `translator.yml`, `.github/labeler.yml`, `tsconfig.json` and `pnpm-workspace.yaml`, next to the `boards` entries, then run `pnpm install` so `pnpm-lock.yaml` is updated
- [X] T005 [P] Add an inbound mail builder in `SD/spec/support/support_desk_email_helper.rb` that builds raw messages (sender, To/CC, subject, threading headers, `Authentication-Results`, auto-reply headers, attachments, a new `Message-ID` each time) and passes them to `Email::Receiver`. Keep whole-message samples in `SD/spec/fixtures/emails/`

**Checkpoint**: `LOAD_PLUGINS=1 bin/rspec plugins/support-desk/spec` runs, and `git status` lists the plugin files

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core extension points, tables, access rules, private attachments and the single publishing path

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core extension points ([contracts/core-extension-points.md](./contracts/core-extension-points.md))

Each is generic, names no plugin, does nothing when unused, and has its own core spec. Existing examples in the specs named here must pass unmodified.

- [X] T006 [P] X1: add `register_inbound_email_handler` in `lib/discourse_plugin_registry.rb` and `lib/plugin/instance.rb`, call it in `Email::Receiver#process_internal` in `lib/email/receiver.rb` after the recipient-count check and before the auto-generated check, and add readers for `from_user` and `from_email_substituted`. Cover claiming, order, a disabled plugin, the return value and exceptions in `spec/lib/email/receiver_spec.rb`
- [X] T007 [P] X2: apply the `:post_alerter_group_for_smtp` modifier to the result of `group_notifying_via_smtp` in `app/services/post_alerter.rb`, with examples in `spec/services/post_alerter_spec.rb`
- [X] T008 [P] X3: add the `unguessable: true` option in `lib/upload_creator.rb`, using the `generate_fake_sha1_hash` branch and skipping the duplicate lookup, with examples in `spec/lib/upload_creator_spec.rb` for `secure_uploads` on and off
- [X] T009 [P] X4: apply the `:unused_staged_users_scope` modifier in `app/jobs/scheduled/clean_up_unused_staged_users.rb`, with an example in `spec/jobs/clean_up_unused_staged_users_spec.rb`
- [X] T010 [P] X5: apply the `:assign_create_small_action_post` modifier around every small action or whisper post (assign, unassign, details change) in `plugins/discourse-assign/lib/assigner.rb`, with examples in `plugins/discourse-assign/spec/lib/assigner_spec.rb`

### Tables

Generate each with `bin/rails g plugin_migration … --plugin-name=support-desk`, one after another so that timestamps differ. Follow [data-model.md](./data-model.md) for columns, unique keys and indexes. Write no rows and call no application code.

- [X] T011 Create the migration for `support_desk_desks`, `support_desk_macro_groups`, `support_desk_trusted_hosts`, `support_desk_sla_targets`, `support_desk_macros`, `support_desk_sla_rules`, `support_desk_sla_rule_firings` and `support_desk_change_logs` in `SD/db/migrate/`
- [X] T012 Create the migration for `support_desk_tickets` (with all five indexes), `support_desk_participants`, `support_desk_participant_proposals`, `support_desk_messages`, `support_desk_held_messages`, `support_desk_notes` and `support_desk_ticket_events` in `SD/db/migrate/`. Add a nullable `idempotency_key` to `support_desk_notes`, unique with `ticket_id` where not null (see "Decisions", item 1)
- [X] T013 Create the migration for `support_desk_attachments`, `support_desk_file_fetches`, `support_desk_macro_applications` and `support_desk_deliveries` in `SD/db/migrate/`
- [X] T014 Create the migration for `support_desk_portal_links`, `support_desk_portal_sessions`, `support_desk_rating_links` and `support_desk_ratings` in `SD/db/migrate/`. Migrate development and test databases and check that the plugin adds exactly 23 tables and no rows

### Shared models

- [X] T015 [P] Create `SupportDesk::Desk` in `SD/app/models/support_desk/desk.rb` with a `staff_group_ids` helper, a prefix lock and refusal to delete a group that a desk uses. Field rules in `data-model.md`: `Desk.group_id`, `Desk.lead_group_id`, `Desk.name`, `Desk.prefix`, `Desk.last_ticket_number`, `Desk.auto_close_days`, `Desk.portal_title`, `Desk.portal_logo_upload_id`, `Desk.active`
- [X] T016 [P] Create `SupportDesk::Ticket` in `SD/app/models/support_desk/ticket.rb` with `reference`, `find_by_reference`, `on_ticket(user)` and `for_staff(guardian)` scopes. Every scope hides tickets whose topic is deleted. Name the users-through-participants association `participants` and the join rows `participations`, because the API relationship needs an association of that name. Field rules in `data-model.md`: `Ticket.desk_id`, `Ticket.number`, `Ticket.topic_id`, `Ticket.requester_id`, `Ticket.status`, `Ticket.priority`, `Ticket.assignee_id`, `Ticket.status_changed_at`, `Ticket.status_period`, `Ticket.sla_kind`, `Ticket.sla_started_at`, `Ticket.sla_paused_at`, `Ticket.sla_paused_seconds`, `Ticket.sla_due_at`, `Ticket.sla_breached_at`, `Ticket.first_responded_at`, `Ticket.solved_at`, `Ticket.last_public_at`, `Ticket.previous_ticket_id`, `Ticket.converted_at`
- [X] T017 [P] Create `SupportDesk::Participant` in `SD/app/models/support_desk/participant.rb`. Field rules in `data-model.md`: `Participant.ticket_id`, `Participant.user_id`, `Participant.added_by_id`, `Participant.source`
- [X] T018 [P] Create `SupportDesk::Message` in `SD/app/models/support_desk/message.rb`. Field rules in `data-model.md`: `Message.ticket_id`, `Message.post_id`, `Message.source`, `Message.sender_kind`, `Message.verification`, `Message.incoming_email_id`, `Message.elided`
- [X] T019 [P] Create `SupportDesk::Note` in `SD/app/models/support_desk/note.rb`, readable only through `visible_to(guardian)`, with a `record_system!` helper for automatic entries. Field rules in `data-model.md`: `Note.ticket_id`, `Note.user_id`, `Note.kind`, `Note.raw`, `Note.cooked`, `Note.after_post_number`, `Note.macro_application_id`
- [X] T020 [P] Create `SupportDesk::HeldMessage` in `SD/app/models/support_desk/held_message.rb`. Field rules in `data-model.md`: `HeldMessage.ticket_id`, `HeldMessage.incoming_email_id`, `HeldMessage.from_email`, `HeldMessage.from_name`, `HeldMessage.sender_id`, `HeldMessage.reason`, `HeldMessage.subject`, `HeldMessage.body`, `HeldMessage.elided`, `HeldMessage.state`, `HeldMessage.decided_by_id`, `HeldMessage.decided_at`, `HeldMessage.result_post_id`, `HeldMessage.result_ticket_id`
- [X] T021 [P] Create `SupportDesk::Attachment` in `SD/app/models/support_desk/attachment.rb`, holding an `UploadReference` to its private copy. Field rules in `data-model.md`: `Attachment.public_id`, `Attachment.ticket_id`, `Attachment.upload_id`, `Attachment.owner_type`, `Attachment.owner_id`, `Attachment.filename`, `Attachment.filesize`, `Attachment.content_type`, `Attachment.source`
- [X] T022 [P] Create `SupportDesk::Delivery` in `SD/app/models/support_desk/delivery.rb` with an atomic claim from `pending` to `sending`. Field rules in `data-model.md`: `Delivery.ticket_id`, `Delivery.user_id`, `Delivery.kind`, `Delivery.dedup_key`, `Delivery.post_id`, `Delivery.state`, `Delivery.sent_at`, `Delivery.skip_reason`
- [X] T023 [P] Create append-only `SupportDesk::TicketEvent` in `SD/app/models/support_desk/ticket_event.rb`. Field rules in `data-model.md`: `TicketEvent.ticket_id`, `TicketEvent.actor_id`, `TicketEvent.kind`, `TicketEvent.data`, `TicketEvent.macro_application_id`, `TicketEvent.sla_rule_id`, `TicketEvent.created_at`
- [X] T024 [P] Create `SupportDesk::ChangeLog` in `SD/app/models/support_desk/change_log.rb` with a `record!` helper taking old and new values. Field rules in `data-model.md`: `ChangeLog.desk_id`, `ChangeLog.actor_id`, `ChangeLog.subject_type`, `ChangeLog.subject_id`, `ChangeLog.action`, `ChangeLog.changes`
- [X] T025 Add fabricators for the shared models in `SD/spec/fabricators/`: a desk with its groups, a ticket with its private message topic, a participant, a note, a held message and an attachment. Later model tasks add their own

### Access

- [X] T026 Implement `SupportDesk::GuardianExtensions` in `SD/lib/support_desk/guardian_extensions.rb`: `can_access_support_ticket?`, `can_manage_support_desk?` (leads and site admins), `can_administer_support_desks?` (site admins only) and helpers for "on the ticket". Read current memberships and cache nothing. On ticket topics refuse making the topic public, moving posts, inviting groups, and inviting users except through the desk (research R2)
- [X] T027 Implement `SupportDesk::ParticipantSync` in `SD/lib/support_desk/participant_sync.rb`: `Participant` and `TopicAllowedUser` change in one transaction, a `TopicAllowedUser` callback removes rows for desk staff and creates participants for others, and a loop guard is in place
- [X] T028 Refuse whispers in ticket topics with a `Post` `before_create` callback in `SD/lib/support_desk/post_extensions.rb` (research R3)
- [X] T029 [P] Add `SD/app/jobs/regular/support_desk/sync_desk_groups.rb`, which updates `topic_allowed_groups` on all of a desk's tickets after its groups change

### Private attachments (research R10)

- [X] T030 Implement `SupportDesk::Attachments::Claimer` in `SD/lib/support_desk/attachments/claimer.rb`: copy each `upload://` file to an unguessable upload (after T008), create the `Attachment`, and replace the reference with a `/support/files/…` link. Register it as a `before_save` callback on `Post` with `prepend: true`, and call it from notes and held messages
- [X] T031 Implement `SupportDesk::Attachments::Streamer` in `SD/lib/support_desk/attachments/streamer.rb`: local files are streamed; S3 files are streamed, or redirected to a short-lived signed URL only when the upload is `secure?`. Set `private, no-store`, `nosniff`, CSP `sandbox` and `Content-Disposition` (inline only for raster images)
- [X] T032 Implement `GET /support/files/:public_id/:filename` in `SD/app/controllers/support_desk/files_controller.rb`: access follows the attachment's owner, every failure is the same 404, and forum sessions are accepted. T109 adds portal sessions

### One publishing path

- [X] T033 Implement `SupportDesk::RecordEvent` in `SD/lib/support_desk/record_event.rb`: write the `TicketEvent` in the caller's transaction, then after commit trigger the matching `DiscourseEvent` from [contracts/events.md](./contracts/events.md) with a trailing `acting_user:` and `sla_rule:` where one applies
- [X] T034 Implement `SupportDesk::ChangeStatus` in `SD/lib/support_desk/change_status.rb` from the "Status transitions" table in data-model.md: lock the row, set `status_changed_at`, increase `status_period`, keep or clear `solved_at`, and record the event. Every status change in the plugin uses it
- [X] T035 Implement `SupportDesk::Reply::Publish` in `SD/app/services/support_desk/reply/publish.rb`, the only way the plugin makes a public post: claim attachments, create the post with `skip_staff_author_pm_membership_sync: true`, record the `Message`, set `last_public_at`, and move the status (first agent reply and customer reply, FR-007). Posts from core's composer run the same later steps from `post_created`
- [X] T036 Implement `SupportDesk::CustomerMailer` in `SD/app/mailers/support_desk/customer_mailer.rb` with shared parts for every kind: `[SD-1042] ` subject prefix, personal `Reply-To`, group SMTP server and address when configured, attachments and images as links, and bodies built from posts only ([contracts/email.md](./contracts/email.md) "Outbound")
- [X] T037 Implement `SupportDesk::Deliver` in `SD/lib/support_desk/deliver.rb` and `SD/app/jobs/regular/support_desk/send_delivery.rb`: insert one `Delivery` per person, ignore duplicates, claim before sending, check again that the person is on the ticket, send through `Email::Sender`, and on failure write a system note
- [X] T038 Stop core's customer mail on ticket topics in `SD/lib/support_desk/core_mail.rb`: return `nil` from `:post_alerter_group_for_smtp`, use `register_email_notification_filter` for customers on the ticket, and add the reference to agents' notification subjects with `message_builder_subject`
- [X] T039 [P] Exclude the requester and participants of any ticket in a `:unused_staged_users_scope` handler in `SD/lib/support_desk/staged_users.rb`
- [X] T040 Wire Phase 2 in `SD/plugin.rb` and `SD/config/routes.rb`: Guardian extension, callbacks, modifiers and the files route

### Tests for the foundation

- [X] T041 [P] Add the shared example "support desk access" in `SD/spec/support/access_matrix.rb`, which runs one endpoint as every role in the spec's permissions summary, plus another desk's staff, a removed participant and someone who left the agent group. Every later request spec uses it
- [X] T042 [P] Add the shared example "hides agent-only content" in `SD/spec/support/leak_matrix.rb`: a ticket with a uniquely marked note, held message and note attachment, and an assertion that no mark appears in a given output. Apply it in `SD/spec/integration/leak_matrix_spec.rb` to `/t/:id.json`, `/raw`, search, notifications, digests, MessageBus messages, post number sequence and `last_public_at`, for a participant who can whisper elsewhere
- [X] T043 [P] Add `SD/spec/requests/files_controller_spec.rb`: access per owner type, identical 404 responses, headers, and no storage URL in any response, cooked post or serializer
- [X] T044 [P] Add `SD/spec/integration/plugin_disabled_spec.rb`: with the plugin loaded but disabled, group mail, staged-user cleanup, uploads and assignment behave as in core, and plugin routes give 404 (FR-068, SC-011)

**Checkpoint**: Foundation ready. Tickets can be fabricated, replies published once, and agent-only content is absent from every core channel

---

## Phase 3: User Story 1 - Every customer email becomes a ticket with a reference (Priority: P1) 🎯 MVP

**Goal**: An admin creates a desk. Customer mail opens numbered tickets, replies land on the right ticket, and strangers' messages are held.

**Independent Test**: Create a desk from a group with an incoming address, email it, then reply without threading headers but with the reference in the subject. One ticket exists and holds both messages.

### Tests for User Story 1

> Write these first and see them fail

- [X] T045 [P] [US1] Inbound spec in `SD/spec/integration/inbound_customer_spec.rb`: acceptance scenarios 1 to 6, headers against subject, several references, `SD-10` inside `SD-1042` and `WSD-10`, both values of "allow unknown sender replies", simultaneous arrivals, and automatic mail
- [X] T046 [P] [US1] Forgery spec in `SD/spec/integration/inbound_forgery_spec.rb`: rows 1, 4, 8, 10 and 11 of the inbound table in [contracts/email.md](./contracts/email.md) with verified, unverified and failed senders, including an injected `dmarc=pass` beside a genuine `dmarc=none`, several `From` addresses, substituted senders and another person's reply key (SC-005)
- [X] T047 [P] [US1] Request specs in `SD/spec/requests/admin/desks_controller_spec.rb` and `SD/spec/requests/held_messages_controller_spec.rb`, using T041
- [X] T048 [P] [US1] System spec in `SD/spec/system/desk_setup_spec.rb` (with page objects in `SD/spec/system/page_objects/`): an admin creates a desk, sees the sender-check warning, and an agent approves a held message

### Desks

- [X] T049 [P] [US1] Create `SupportDesk::TrustedHost` in `SD/app/models/support_desk/trusted_host.rb` with a fabricator. It is needed now because a new desk starts with the default hosts; US8 adds everything else about it. Field rules in `data-model.md`: `TrustedHost.desk_id`, `TrustedHost.host`, `TrustedHost.internal`, `TrustedHost.added_by_id`, `TrustedHost.approved_by_id`, `TrustedHost.approved_at`
- [X] T050 [US1] Implement `SupportDesk::Desk::Create` in `SD/app/services/support_desk/desk/create.rb`: site admins only, adding the FR-042 default hosts, with staff log and change log entries (FR-065) (after T049)
- [X] T051 [P] [US1] Implement `SupportDesk::SetupCheck` in `SD/lib/support_desk/setup_check.rb` and a problem check in `SD/app/services/problem_check/support_desk_sender_verification.rb`, reporting blank `email_in_authserv_id`, `reply_by_email_enabled` or `email_in` off, and the capabilities each one limits (FR-022)
- [X] T052 [US1] Implement `SD/app/controllers/support_desk/admin/desks_controller.rb` (list, create) with a serializer that includes the setup warnings (after T050, T051)
- [X] T053 [US1] Build the admin desks page at `/admin/plugins/support-desk/desks` in `SD/admin/assets/javascripts/discourse/`: list, FormKit create form, advice to use prefixes of three or more letters, and the warnings

### Inbound mail

- [X] T054 [P] [US1] Implement `SupportDesk::Inbound::SenderVerification` in `SD/lib/support_desk/inbound/sender_verification.rb`, exactly as research R6 defines it. Parse errors give `:unverified`
- [X] T055 [P] [US1] Implement `SupportDesk::Inbound::TicketMatcher` in `SD/lib/support_desk/inbound/ticket_matcher.rb`: reply key, threading headers, then subject pattern, limited to the desk (research R7)
- [X] T056 [US1] Implement `SupportDesk::Ticket::Create` in `SD/app/services/support_desk/ticket/create.rb`: store attachments first, then in one transaction take the number with `UPDATE … RETURNING`, create the topic and first post, and create the ticket (research R17)
- [X] T057 [US1] Implement `SupportDesk::HeldMessage::Create` in `SD/app/services/support_desk/held_message/create.rb`: quarantine attachments, stage no user, fetch no link, keep status and `last_public_at` unchanged, and record a `held` event
- [X] T058 [US1] Implement `SupportDesk::Inbound::Handler` in `SD/lib/support_desk/inbound/handler.rb` for rows 1 to 4, 7, 8, 10 and 11 of the inbound table. Until T116 lands, store a verified agent's matched email (row 6) as an internal note, so nothing reaches customers. Until T167 lands, treat row 9 as row 8. Keep quoted text in `Message.elided`
- [X] T059 [US1] Record bounces on the matching ticket as agent-only entries from the `email_bounce` event in `SD/lib/support_desk/inbound/bounces.rb` (FR-021)

### Held messages and mail

- [X] T060 [US1] Implement `SupportDesk::HeldMessage::{Approve,PublishOnly,Move,Dismiss}` in `SD/app/services/support_desk/held_message/`: a row lock makes decisions final, publishing goes through `Reply::Publish`, attachments move to the new post, and `unverified_agent` messages are never published under the agent's name
- [X] T061 [US1] Implement `SD/app/controllers/support_desk/held_messages_controller.rb` with approve, publish, move and dismiss ([contracts/agent-ui.md](./contracts/agent-ui.md))
- [X] T062 [US1] Add the `acknowledgement` kind to the mailer in `SD/app/mailers/support_desk/customer_mailer.rb` and send it for new tickets by email: never for automatic mail or agents, at most 5 per address per hour
- [X] T063 [US1] Add the `agent_notice` kind to the mailer in `SD/app/mailers/support_desk/customer_mailer.rb`, without message content: to an agent whose address was used unverified (FR-016), and for a held message to the assignee, or to every current agent and lead when nobody is assigned (FR-013)

### Finding and showing tickets

- [X] T064 [P] [US1] Make references searchable with the `post_search_index_text` modifier on the first post, in `SD/lib/support_desk/search.rb` (FR-004)
- [X] T065 [US1] Add `support_desk_ticket` to `TopicViewSerializer` through `SD/app/serializers/support_desk/ticket_sidebar_serializer.rb`, included only for desk staff, with reference, status and pending held messages
- [X] T066 [US1] Build the held message panel in `JS/components/support-desk-held-messages.gjs` and show it in the `topic-above-post-stream` outlet from `JS/initializers/support-desk-topic.js`, with the four decisions and the sender's verification state
- [X] T067 [US1] Wire US1 in `SD/plugin.rb` and `SD/config/routes.rb`: inbound handler, bounce event, problem check, modifiers, and admin and held-message routes
- [X] T068 [US1] Extend `SD/spec/integration/leak_matrix_spec.rb` to the raw acknowledgement and agent notice emails

**Checkpoint**: Quickstart scenario 1 passes. This is the MVP

---

## Phase 4: User Story 2 - Agents work a ticket in Discourse (Priority: P1)

**Goal**: Agents see and change ticket properties in a sidebar, reply to customers, and write notes customers never see.

**Independent Test**: As an agent, reply, add an internal note, and change status, priority and assignee. Confirm that the customer received only the reply.

### Tests for User Story 2

- [ ] T069 [P] [US2] Request specs in `SD/spec/requests/tickets_controller_spec.rb`, `SD/spec/requests/notes_controller_spec.rb` and `SD/spec/requests/transcripts_controller_spec.rb`, using T041. **Partly done: the ticket and note specs exist. `transcripts_controller_spec.rb` waits for T087**
- [X] T070 [P] [US2] Extend `SD/spec/integration/leak_matrix_spec.rb` to `reply` emails, with their raw form and quoted history, and check that creating a desk changes nobody's whisper access (acceptance scenarios 2 to 4)
- [X] T071 [P] [US2] System spec in `SD/spec/system/agent_ticket_spec.rb`: reply, note, status, priority, assignee and the export warning, on desktop and mobile widths
- [X] T072 [P] [US2] Component tests for the sidebar and note composer in `SD/test/javascripts/integration/components/`

### Replies, properties and notes

- [X] T073 [US2] Add the `reply` kind to the mailer in `SD/app/mailers/support_desk/customer_mailer.rb` and send it after each public post: to the requester and participants, except the author and anyone in the To or CC of the email that made the post
- [X] T074 [US2] Implement `SupportDesk::Ticket::Update` in `SD/app/services/support_desk/ticket/update.rb` for status, priority, assignee and tags, with an event for each change. Tell an omitted assignee from an explicit null, use `DiscourseTagging` with the actor's guardian, and accept only a current agent or lead as assignee
- [X] T075 [US2] Mirror assignment with `discourse-assign`, when it is enabled, in `SD/lib/support_desk/assign_mirror.rb`: both directions, a loop guard, `skip_small_action_post: true`, and `false` from `:assign_create_small_action_post` on tickets. A refused mirror is logged and the desk assignment stands (research R12)
- [X] T076 [US2] Unassign a person's tickets when they are in neither the agent nor the lead group any more, from `user_removed_from_group`, in `SD/lib/support_desk/membership_changes.rb`
- [X] T077 [US2] Implement `SupportDesk::Note::Create` in `SD/app/services/support_desk/note/create.rb`: cook the text, claim attachments, honour an optional idempotency key, and notify mentioned people only if they are desk staff
- [X] T078 [US2] Implement `SupportDesk::Ticket::{List,Show}` in `SD/app/services/support_desk/ticket/{list,show}.rb` with serializers in `SD/app/serializers/support_desk/`: filters, reference lookup, tags, people, notes, held messages and timeline, without N+1 queries

### SLA clock

- [X] T079 [P] [US2] Create `SupportDesk::SlaTarget` in `SD/app/models/support_desk/sla_target.rb` with a fabricator. Field rules in `data-model.md`: `SlaTarget.desk_id`, `SlaTarget.priority`, `SlaTarget.first_response_minutes`, `SlaTarget.next_response_minutes`
- [X] T080 [US2] Implement `SupportDesk::Sla::Clock` in `SD/lib/support_desk/sla/clock.rb` from "SLA clock" in data-model.md, and call it from `Reply::Publish`, `ChangeStatus` and priority changes. Notes, held messages and automatic mail never affect it
- [X] T081 [US2] Record breaches once per clock in the minutely job `SD/app/jobs/scheduled/support_desk/check_sla.rb`
- [X] T082 [US2] Implement `SupportDesk::Desk::UpdateSlaTargets` in `SD/app/services/support_desk/desk/update_sla_targets.rb` for leads: recompute due times of open tickets and write the change log. Expose it in `SD/app/controllers/support_desk/desk_settings_controller.rb`

### Internal transcript

- [ ] T083 [US2] X6: add `prawn` with `require: false` to `Gemfile` and update `Gemfile.lock` with `bundle install`. **Needs approval first**; without it, skip this task and those that depend on it, and say so. **Skipped: nobody has approved the gem**
- [ ] T084 [P] [US2] Add Noto Sans regular and bold TTF files with their OFL licence text in `SD/assets/fonts/`. **Needs approval first**. **Skipped: nobody has approved the font**
- [ ] T085 [US2] Implement `SupportDesk::Transcript::PdfRenderer` in `SD/lib/support_desk/transcript/pdf_renderer.rb`: authors, timestamps and attachment names, oldest first, and a placeholder box plus a report for characters the font lacks (after T083, T084). **Skipped: needs T083 and T084**
- [X] T086 [P] [US2] Implement `SupportDesk::Transcript::InternalContent` in `SD/lib/support_desk/transcript/internal_content.rb` with replies and labelled notes
- [ ] T087 [US2] Implement `SupportDesk::Transcript::Export` in `SD/app/services/support_desk/transcript/export.rb` and `SD/app/controllers/support_desk/transcripts_controller.rb`: desk staff only, with a `transcript_exported` event (after T085, T086). **Skipped: needs T085**

### Endpoints and interface

- [X] T088 [US2] Implement `SD/app/controllers/support_desk/tickets_controller.rb` (index, show, update) and `SD/app/controllers/support_desk/notes_controller.rb` (create)
- [X] T089 [US2] Publish `/support-desk/tickets/:id` from `SD/lib/support_desk/live_updates.rb` to the agent group, lead group and admins only, carrying the ticket id and the kind of change, never content
- [X] T090 [US2] Build the ticket sidebar in `JS/components/support-desk-sidebar.gjs` with a store service in `JS/services/support-desk-ticket.js` and styles in `SD/assets/stylesheets/support-desk-ticket.scss`: status, priority, assignee, SLA due time, people, tags, timeline and export with its warning. Use the `topic-navigation` outlet, and a collapsed panel in `topic-above-post-stream` on narrow screens
- [X] T091 [US2] Build `JS/components/support-desk-notes.gjs`, shown between posts with `renderAfterWrapperOutlet("post-article", …)`, and the composer `JS/components/support-desk-note-composer.gjs`. On tickets, hide the whisper option and offer "Internal note"
- [X] T092 [US2] Build the ticket list at `/support-desk` in `JS/support-desk-route-map.js`, `JS/routes/support-desk-index.js` and `JS/templates/support-desk-index.gjs`, with filters and reference search across the person's desks
- [X] T093 [US2] Build the lead settings page at `/support-desk/:desk_id/settings` in `JS/routes/support-desk-settings.js` and `JS/templates/support-desk-settings.gjs`, with an SLA targets section. Later stories add sections to it
- [X] T094 [US2] Wire US2 in `SD/plugin.rb` and `SD/config/routes.rb`: assets, group and assignment events, modifiers and routes

**Checkpoint**: Quickstart scenario 2 passes

---

## Phase 5: User Story 3 - Requesters follow their tickets in the portal (Priority: P1)

**Goal**: Customers sign in by email link, then see their tickets, reply and mark them solved without a forum account.

**Independent Test**: As a customer known only by email, request a link, sign in, view the list and one ticket, reply, and mark it solved. The forum still treats the visitor as signed out.

All behaviour is in [contracts/portal.md](./contracts/portal.md).

### Tests for User Story 3

- [X] T095 [P] [US3] Request spec in `SD/spec/requests/portal/sessions_controller_spec.rb`: identical responses for known and unknown addresses with no lookup in the request, GET not using the link up, single use under two simultaneous POSTs, expiry, limits, sign-out, and sessions ending when the user is suspended, deleted or loses the address
- [X] T096 [P] [US3] Cache spec in `SD/spec/requests/portal/caching_spec.rb` with the anonymous cache on: two sessions on one URL each see their own tickets, `private, no-store` on every response, and 503 with `Retry-After` on the forced-anonymous path (SC-004)
- [X] T097 [P] [US3] Request spec in `SD/spec/requests/portal/tickets_controller_spec.rb`: list order and paging, the same 404 for "not on it" and "does not exist", a removed participant, replies, solving, CSRF, `login_required` sites, and no change to `last_seen_at` or forum sessions
- [X] T098 [P] [US3] Extend `SD/spec/integration/leak_matrix_spec.rb` to the portal list, the ticket page and attachment links
- [X] T099 [P] [US3] System spec in `SD/spec/system/portal_spec.rb` for the independent test above, with JavaScript off where the driver allows it

### Implementation for User Story 3

- [X] T100 [P] [US3] Create `SupportDesk::PortalLink` and `SupportDesk::PortalSession` in `SD/app/models/support_desk/{portal_link,portal_session}.rb`, storing only hashes and using links up with one conditional `UPDATE`. Field rules in `data-model.md`: `PortalLink.user_id`, `PortalLink.email`, `PortalLink.token_hash`, `PortalLink.ticket_id`, `PortalLink.expires_at`, `PortalLink.used_at`, `PortalSession.user_id`, `PortalSession.email`, `PortalSession.token_hash`, `PortalSession.expires_at`, `PortalSession.last_used_at`, `PortalSession.revoked_at`
- [X] T101 [US3] Implement `SupportDesk::Portal::SessionCookie` in `SD/lib/support_desk/portal/session_cookie.rb` for `_support_portal`, checking validity on each request (research R14)
- [X] T102 [US3] Implement `SD/app/controllers/support_desk/portal/base_controller.rb` and the layout `SD/app/views/layouts/support_desk_portal.html.erb`: the "Rules for every response", never calling `log_on_user`, `current_user` or `discourse_expires_in`
- [X] T103 [US3] Implement `SD/app/controllers/support_desk/portal/sessions_controller.rb`, its views in `SD/app/views/support_desk/portal/sessions/`, and `SD/app/jobs/regular/support_desk/send_portal_link.rb`, which does the address lookup
- [X] T104 [US3] Add the `portal_link` kind to the mailer in `SD/app/mailers/support_desk/customer_mailer.rb`, always through the site mailer, and remove portal tokens from `EmailLog.raw` before saving in `SD/lib/support_desk/email_log_redaction.rb`
- [X] T105 [US3] Implement `SupportDesk::Portal::TicketPresenter` in `SD/lib/support_desk/portal/ticket_presenter.rb`, with no access to notes or held messages, posts counted from 1, and addresses shown only as the contract allows
- [X] T106 [US3] Implement the list and ticket page in `SD/app/controllers/support_desk/portal/tickets_controller.rb` and `SD/app/views/support_desk/portal/tickets/`: only through `Ticket.on_ticket`, 30 per page by last public update, Closed labelled, desk branding on ticket pages and site branding on the list
- [X] T107 [US3] Implement `SupportDesk::Portal::Reply` in `SD/app/services/support_desk/portal/reply.rb`, using `Reply::Publish` with source `portal`, attachments under the site's file rules, and a rate limit per person
- [X] T108 [US3] Implement `SupportDesk::Ticket::Solve` in `SD/app/services/support_desk/ticket/solve.rb` for people on the ticket, and use it for "Mark solved"
- [X] T109 [US3] Accept portal sessions in `SD/app/controllers/support_desk/files_controller.rb`, and redirect visitors without any session to sign-in without saying whether the file exists
- [X] T110 [P] [US3] Style the portal in `SD/assets/stylesheets/support-desk-portal.scss`: mobile first, accessible focus and labels, served without loading the Ember app
- [X] T111 [P] [US3] Purge expired links and sessions daily in `SD/app/jobs/scheduled/support_desk/purge_expired_tokens.rb`
- [X] T112 [US3] Wire US3 in `SD/plugin.rb` and `SD/config/routes.rb`: portal routes, stylesheet and the email log callback

**Checkpoint**: Quickstart scenario 3 passes. Phases 1 to 5 are the usable minimum for the beta

---

## Phase 6: User Story 4 - Agents work tickets from their mailbox (Priority: P2)

**Goal**: A verified agent email posts as the agent and runs its leading commands. Unverified mail does neither.

**Independent Test**: From an agent's mailbox, reply to a notification with `#status solved` and a line of text. The ticket is solved, the text is posted under the agent's name and the command line is absent.

### Tests for User Story 4

- [X] T113 [P] [US4] Inbound spec in `SD/spec/integration/inbound_agent_spec.rb`: acceptance scenarios 1 to 6, commands only, `#note` in any position, blank lines first, unknown words, a former agent, forwards, and a repeated `Message-ID`
- [X] T114 [P] [US4] Extend `SD/spec/integration/inbound_forgery_spec.rb` to rows 5 to 7: no unverified or failed email runs a command, posts under an agent's name or reaches a customer

### Implementation for User Story 4

- [X] T115 [P] [US4] Implement `SupportDesk::Inbound::CommandParser` in `SD/lib/support_desk/inbound/command_parser.rb` from "Commands" in [contracts/email.md](./contracts/email.md). It is pure: text in, commands, invalid lines and remaining text out
- [X] T116 [US4] Implement `SupportDesk::Inbound::AgentEmail` in `SD/lib/support_desk/inbound/agent_email.rb` and use it for row 6 in `SD/lib/support_desk/inbound/handler.rb`, replacing the interim note: publish the text or note, then apply status, priority and assignee through `Ticket::Update`, and list invalid commands in a system note. Until T137 lands, `#macro` counts as an invalid command
- [X] T117 [US4] Implement row 5 in `SD/lib/support_desk/inbound/agent_forward.rb`: the opening post is by the agent and quotes the email, the stated author becomes requester and is never treated as verified, and the agent's own text becomes a note with a `forwarded` event (FR-017)
- [X] T118 [US4] Make core notification mail to agents on tickets carry their personal reply address, and a short list of commands, in `SD/lib/support_desk/core_mail.rb`

**Checkpoint**: Quickstart scenario 4 passes

---

## Phase 7: User Story 5 - Macros answer and act in one step (Priority: P2)

**Goal**: A shared macro library whose result is the same from the composer, email, API and SLA rules, with group grants limited to an admin's list. Also delivers the public API (FR-063).

**Independent Test**: An admin allows `beta-testers` for macro use. An agent creates "Grant beta access" and applies it by each of the four routes, with identical outcomes.

### Tests for User Story 5

- [X] T119 [P] [US5] Equivalence spec in `SD/spec/integration/macro_equivalence_spec.rb`: one shared example run through all four routes for every action type, allowing only the FR-036 differences (SC-009)
- [X] T120 [P] [US5] Group grant spec in `SD/spec/integration/macro_group_grants_spec.rb`: refused on save and on apply through every route, a group that later becomes ineligible, an author who left, and no response that reveals a group that is not allowed
- [X] T121 [P] [US5] Request specs in `SD/spec/requests/macros_controller_spec.rb` and `SD/spec/requests/sla_rules_controller_spec.rb`, using T041
- [X] T122 [P] [US5] API read specs in `SD/spec/requests/api/{tickets,ticket_relationships,notes,macros,macro_applications,desks}_spec.rb` against [contracts/json-api.md](./contracts/json-api.md): filters, sorts, paging, includes limited to the reader's desks, 403 for non-agents, 404 for other desks' records and while the plugin is off, and pinned `type` values
- [X] T123 [P] [US5] API write specs in `SD/spec/requests/api/writes_spec.rb`: update, null assignee, notes, macros, repeated idempotency keys, 422 pointers, and changing a macro's `desk` refused
- [X] T124 [P] [US5] Key scope spec in `SD/spec/integration/api_key_scopes_spec.rb`: every routed API action is in exactly one of `read` and `write`, and write does not allow reading
- [X] T125 [P] [US5] System spec in `SD/spec/system/macros_spec.rb`: create a macro and apply it from a ticket, where a double click applies it once

### Macro library

- [X] T126 [P] [US5] Create `SupportDesk::Macro` and `SupportDesk::MacroGroup` in `SD/app/models/support_desk/{macro,macro_group}.rb` with fabricators. Field rules in `data-model.md`: `Macro.desk_id`, `Macro.name`, `Macro.reply_text`, `Macro.actions`, `Macro.created_by_id`, `Macro.last_edited_by_id`, `MacroGroup.desk_id`, `MacroGroup.group_id`, `MacroGroup.allowed_by_id`
- [X] T127 [P] [US5] Create `SupportDesk::MacroApplication` in `SD/app/models/support_desk/macro_application.rb` with a fabricator. Field rules in `data-model.md`: `MacroApplication.ticket_id`, `MacroApplication.macro_id`, `MacroApplication.macro_name`, `MacroApplication.applied_by_id`, `MacroApplication.sla_rule_id`, `MacroApplication.route`, `MacroApplication.idempotency_key`, `MacroApplication.state`, `MacroApplication.steps`, `MacroApplication.post_id`
- [X] T128 [P] [US5] Create `SupportDesk::SlaRule` and `SupportDesk::SlaRuleFiring` in `SD/app/models/support_desk/{sla_rule,sla_rule_firing}.rb` with fabricators. Field rules in `data-model.md`: `SlaRule.desk_id`, `SlaRule.name`, `SlaRule.status`, `SlaRule.after_minutes`, `SlaRule.macro_id`, `SlaRule.enabled`, `SlaRuleFiring.sla_rule_id`, `SlaRuleFiring.ticket_id`, `SlaRuleFiring.status_period`, `SlaRuleFiring.macro_application_id`
- [X] T129 [P] [US5] Implement `SupportDesk::Macros::GroupEligibility` in `SD/lib/support_desk/macros/group_eligibility.rb`: allowed for the desk, and not automatic, staff-conferring, category moderation, or any desk's agent or lead group. Recompute it every time (FR-033)
- [X] T130 [P] [US5] Implement `SupportDesk::Macros::Placeholders` in `SD/lib/support_desk/macros/placeholders.rb`: one pass, values escaped, mentions and hashtags neutralised, never scanned again
- [X] T131 [US5] Implement `SupportDesk::Desk::AllowMacroGroups` in `SD/app/services/support_desk/desk/allow_macro_groups.rb`, `PUT …/macro-groups` in `SD/app/controllers/support_desk/admin/desks_controller.rb`, and the picker on the admin desk page. Site admins only, with a staff log entry
- [X] T132 [US5] Implement `SupportDesk::Macro::{Create,Update,Destroy}` in `SD/app/services/support_desk/macro/`: validate each action as the data-model.md table says, record the editor and changes, and refuse deletion while a rule uses the macro, naming the rule
- [X] T133 [US5] Implement `SD/app/controllers/support_desk/macros_controller.rb` and its serializer, listing only allowed groups to the picker

### Applying macros

- [X] T134 [US5] Implement one step class per action type in `SD/lib/support_desk/macros/steps/`, each checking permission again and returning `done`, `skipped` or `refused` with a reason. The group step uses `Group#add` and `GroupActionLogger`, naming the macro
- [X] T135 [US5] Implement `SupportDesk::Macro::Apply` in `SD/app/services/support_desk/macro/apply.rb`: claim the application row, publish the reply, run the steps in order, save each result so that a retry resumes, and list unfinished steps in a system note (after T134, T130)
- [X] T136 [US5] Add the composer route: `SD/app/controllers/support_desk/macro_applications_controller.rb` and `JS/components/support-desk-macro-menu.gjs`, with the idempotency key made when the menu opens
- [X] T137 [US5] Add the email route: `#macro <name>` in `SD/lib/support_desk/inbound/agent_email.rb`, keyed by `Message-ID` and position, applied after the other commands. With `#note`, skip and note a macro that would reply (after T116)
- [X] T138 [US5] Implement `SupportDesk::SlaRule::{Create,Update,Destroy}` in `SD/app/services/support_desk/sla_rule/` and `SD/app/controllers/support_desk/sla_rules_controller.rb` for leads
- [X] T139 [US5] Add the rule route: find due rules in `SD/app/jobs/scheduled/support_desk/check_sla.rb`, claim a firing row, and apply the macro as the desk's system identity with the FR-036 differences
- [X] T140 [P] [US5] Build the macro library at `/support-desk/:desk_id/macros` in `JS/routes/support-desk-macros.js`, `JS/templates/support-desk-macros.gjs` and `JS/components/support-desk-macro-form.gjs` with FormKit, showing who last edited each macro
- [X] T141 [P] [US5] Add the SLA rules section to `JS/components/support-desk-sla-rules.gjs` and the settings page

### Public API on the existing Kit

Follow `plugins/discourse-data-explorer`. Rule 1 above applies to all of these.

- [X] T142 [US5] Create read-only `SD/app/resources/support_desk/{ticket,note,macro,macro_application,desk}_resource.rb` with `namespace "support-desk"`, a `scope` limited to the guardian's desks, filters, sorts and paging. Point `requester`, `assignee`, `participants`, `last_edited_by` and `applied_by` at `resource: :users`, and `previous_ticket` at `resource: :tickets`. Each relationship name must be a model association
- [X] T143 [US5] Create `SD/app/controllers/support_desk/api/` base concern and controllers for reads, relationships and related resources. Refuse non-agents with `Discourse::InvalidAccess`. Relationship paths use the Kit's dashed names (`macro-applications`, `previous-ticket`), and collection paths use its `type` (`macro_applications`). Add their routes to `SD/config/routes.rb`, then run T122 now, before any write work: this is the check that the Kit is enough (after T142)
- [X] T144 [US5] Add writes in `SD/app/controllers/support_desk/api/` with the same services as the interface: ticket update and assignee, note, macro and macro application. The Kit has no "create only" fields, so `Macro::Update` must refuse a changed `desk`
- [X] T145 [US5] Declare `add_api_key_scope(:support_desk, …)` with explicit `READ_ACTIONS` and `WRITE_ACTIONS` in `SD/lib/support_desk/api_key_scopes.rb`, and the scope descriptions in `SD/config/locales/client.en.yml`
- [X] T146 [US5] Wire US5 in `SD/plugin.rb` and `SD/config/routes.rb`: agent, admin and API write routes, and API key scopes

**Checkpoint**: Quickstart scenario 5 passes by all four routes, and `git diff --stat` shows no JSON:API Kit file

---

## Phase 8: User Story 6 - Colleagues are looped in by CC (Priority: P2)

**Goal**: People copied on verified mail join the ticket. Others are only proposed to agents.

**Independent Test**: Reply as a verified requester with a new CC address. The colleague gets one "added" email with public replies only, and can open the ticket in the portal.

### Tests for User Story 6

- [X] T147 [P] [US6] Inbound spec in `SD/spec/integration/inbound_participants_spec.rb`: acceptance scenarios 1 to 5, the exclusion list, BCC ignored, the staged-user cap with its note, and no user staged by a proposal
- [X] T148 [P] [US6] Request specs in `SD/spec/requests/participants_controller_spec.rb`, `SD/spec/requests/proposals_controller_spec.rb` and `SD/spec/requests/portal/participants_controller_spec.rb`, including access to attachments after removal
- [X] T149 [P] [US6] Extend `SD/spec/integration/leak_matrix_spec.rb` to the `added` email and its raw form

### Implementation for User Story 6

- [X] T150 [P] [US6] Create `SupportDesk::ParticipantProposal` in `SD/app/models/support_desk/participant_proposal.rb` with a fabricator. Field rules in `data-model.md`: `ParticipantProposal.ticket_id`, `ParticipantProposal.email`, `ParticipantProposal.display_name`, `ParticipantProposal.message_id`, `ParticipantProposal.held_message_id`, `ParticipantProposal.state`, `ParticipantProposal.decided_by_id`
- [X] T151 [US6] Implement `SupportDesk::Participant::{Add,Remove,AcceptProposal,DismissProposal}` in `SD/app/services/support_desk/participant/`, staging a user only on add or accept, and make `HeldMessage::Approve` use `Add`
- [X] T152 [US6] Add the `added` kind to the mailer in `SD/app/mailers/support_desk/customer_mailer.rb`: public replies oldest first, attachments as links, a personal sign-in link, once per person per addition
- [X] T153 [US6] Implement `SupportDesk::Inbound::Recipients` in `SD/lib/support_desk/inbound/recipients.rb` from the "People in To and CC" table, and call it in `SD/lib/support_desk/inbound/handler.rb` and `SD/lib/support_desk/inbound/agent_email.rb`
- [X] T154 [US6] Implement `SD/app/controllers/support_desk/participants_controller.rb` and `SD/app/controllers/support_desk/proposals_controller.rb`
- [X] T155 [US6] Implement `SD/app/controllers/support_desk/portal/participants_controller.rb` and the people section of `SD/app/views/support_desk/portal/tickets/show.html.erb`. Only the requester may add or remove, and adding is rate limited
- [X] T156 [US6] Add people and proposals to the sidebar in `JS/components/support-desk-people.gjs`: add, remove, and confirm in one step
- [X] T157 [US6] Wire US6 routes in `SD/config/routes.rb`

**Checkpoint**: Quickstart scenario 6 passes

---

## Phase 9: User Story 7 - Solving a ticket sends a record and asks for a rating (Priority: P2)

**Goal**: Each move to Solved sends every customer one email with a public-only transcript and a rating link.

**Independent Test**: Solve a ticket containing replies and notes. The attached transcript contains every public reply and none of the notes, and rating it records the score.

### Tests for User Story 7

- [X] T158 [P] [US7] Integration spec in `SD/spec/integration/solving_spec.rb`: one email per customer for each move to Solved by every route, solving again, reopening after 13 days (also when Closed), a new linked ticket after 15 days without old participants, and auto-close without email
- [X] T159 [P] [US7] Request spec in `SD/spec/requests/portal/ratings_controller_spec.rb`: GET records nothing, POST records, latest wins, and the link opens neither the ticket nor the portal
- [ ] T160 [P] [US7] Extend `SD/spec/integration/leak_matrix_spec.rb` to the `solved` email, its raw form and the customer transcript, read back with `pdf-reader`. **Partly done: the email, its raw form and the transcript's content are covered. Reading back a PDF waits for T164**

### Implementation for User Story 7

- [X] T161 [P] [US7] Create `SupportDesk::RatingLink` and `SupportDesk::Rating` in `SD/app/models/support_desk/{rating_link,rating}.rb` with fabricators. Field rules in `data-model.md`: `RatingLink.ticket_id`, `RatingLink.user_id`, `RatingLink.token_hash`, `RatingLink.expires_at`, `Rating.ticket_id`, `Rating.user_id`, `Rating.score`, `Rating.comment`, `Rating.agent_id`
- [X] T162 [P] [US7] Implement `SupportDesk::Transcript::CustomerContent` in `SD/lib/support_desk/transcript/customer_content.rb`. It reads public posts only, has no reference to `Note` or `HeldMessage`, and has no option to include them
- [X] T163 [US7] Add the `solved` kind to the mailer in `SD/app/mailers/support_desk/customer_mailer.rb`, sent on every move to Solved with `status_period` in its dedup key, a personal sign-in link and Good and Bad links. Extend `SD/lib/support_desk/email_log_redaction.rb` to rating tokens
- [ ] T164 [US7] Attach `SD-1042-transcript.pdf` in `SD/app/jobs/regular/support_desk/send_delivery.rb`. If it cannot be made, send without it and write a system note. Never fall back to the internal transcript (after T085, T162). **Skipped: needs T085. The solved email is sent without a transcript**
- [X] T165 [US7] Implement `SupportDesk::Rating::Record` in `SD/app/services/support_desk/rating/record.rb`, crediting the assignee when the ticket was solved
- [X] T166 [US7] Implement `SD/app/controllers/support_desk/portal/ratings_controller.rb` and `SD/app/views/support_desk/portal/ratings/`, with the choice preselected and one confirmation
- [X] T167 [US7] Implement the 14-day rule (row 9) in `SD/lib/support_desk/inbound/handler.rb` and `SD/app/services/support_desk/portal/reply.rb`: a later reply opens a new ticket with `previous_ticket_id`
- [X] T168 [P] [US7] Close solved tickets after `Desk.auto_close_days` in `SD/app/jobs/scheduled/support_desk/auto_close_tickets.rb`, without email
- [X] T169 [US7] Purge expired rating links in `SD/app/jobs/scheduled/support_desk/purge_expired_tokens.rb`
- [X] T170 [US7] Wire US7 rating routes in `SD/config/routes.rb`

**Checkpoint**: Quickstart scenario 7 passes

---

## Phase 10: User Story 8 - Shared files are fetched onto the ticket (Priority: P3)

**Goal**: Links to trusted hosts are downloaded onto the reply, without giving outsiders a way into the internal network.

**Independent Test**: Email a link to a file on a trusted host. The file appears on the reply in Discourse and the portal, and the original link is still there.

### Tests for User Story 8

- [X] T171 [P] [US8] SSRF spec in `SD/spec/lib/linked_files/ssrf_spec.rb`: every refused range, DNS answers that change between hops, redirects, IPv4-mapped and NAT64 addresses, an approved host resolving to loopback or metadata, and `allowed_internal_hosts` not consulted
- [X] T172 [P] [US8] Integration spec in `SD/spec/integration/linked_files_spec.rb`: acceptance scenarios 1 to 6, limits, held messages, retries at 5 and 30 minutes, no retry after a refusal, and no remote content in failure notes
- [X] T173 [P] [US8] Request spec in `SD/spec/requests/trusted_hosts_controller_spec.rb`: a lead cannot approve, approval covers one desk only, and removal ends it

### Implementation for User Story 8

- [X] T174 [P] [US8] Create `SupportDesk::FileFetch` in `SD/app/models/support_desk/file_fetch.rb` with a fabricator. Field rules in `data-model.md`: `FileFetch.ticket_id`, `FileFetch.post_id`, `FileFetch.url`, `FileFetch.host`, `FileFetch.state`, `FileFetch.attempts`, `FileFetch.next_attempt_at`, `FileFetch.failure_reason`, `FileFetch.bytes`, `FileFetch.attachment_id`
- [X] T175 [P] [US8] Implement `SupportDesk::LinkedFiles::AddressPolicy` in `SD/lib/support_desk/linked_files/address_policy.rb` from research R11
- [X] T176 [P] [US8] Implement `SupportDesk::LinkedFiles::DirectLink` in `SD/lib/support_desk/linked_files/direct_link.rb` for the known Drive, Dropbox, OneDrive and Box forms
- [X] T177 [US8] Implement `SupportDesk::LinkedFiles::Downloader` in `SD/lib/support_desk/linked_files/downloader.rb`: the four checks of research R11 on every hop, `FinalDestination::HTTP` with `ipaddr` pinned to the checked address, TLS options passed to `start`, the stated bounds, web pages refused, and allowed file types enforced
- [X] T178 [US8] Implement `SD/app/jobs/regular/support_desk/fetch_linked_file.rb` with Sidekiq retry off, driven by the `FileFetch` row and its result table. Failures write a system note with the URL and a plain reason
- [X] T179 [US8] Queue fetches after commit for public posts by requesters and participants in `SD/lib/support_desk/linked_files/enqueue.rb`, called from `Reply::Publish`: exact host match, and the per-message, per-ticket and per-desk limits
- [X] T180 [US8] Implement `SupportDesk::TrustedHost::{Add,Remove,Approve}` in `SD/app/services/support_desk/trusted_host/` with `SD/app/controllers/support_desk/trusted_hosts_controller.rb` and `SD/app/controllers/support_desk/admin/hosts_controller.rb`. Approval is for site admins and is staff-logged
- [X] T181 [US8] Add the trusted hosts section in `JS/components/support-desk-trusted-hosts.gjs` with "awaiting approval" and which kinds of share link work, and approval on the admin desk page in `SD/admin/assets/javascripts/discourse/`
- [X] T182 [US8] Wire US8 routes in `SD/config/routes.rb`

**Checkpoint**: Quickstart scenario 8 passes

---

## Phase 11: User Story 9 - Admins and leads set up and oversee a desk (Priority: P3)

**Goal**: The remaining settings, bulk conversion, dashboards and workflow triggers.

**Independent Test**: Create a desk, change settings as a lead, convert a batch of conversations, and compare the dashboard with the known tickets.

### Tests for User Story 9

- [X] T183 [P] [US9] Request specs in `SD/spec/requests/desk_settings_controller_spec.rb`, `SD/spec/requests/dashboards_controller_spec.rb` and `SD/spec/requests/conversions_controller_spec.rb`: 403, not silent dropping, for a field above the person's role, and agents seeing only the desk's CSAT and their own
- [X] T184 [P] [US9] Integration spec in `SD/spec/integration/conversion_spec.rb`: 200 conversations numbered in creation order, no `EmailLog` rows, whispers turned into notes, no SLA rule firing because of age, existing tickets skipped, and a second run changing nothing
- [X] T185 [P] [US9] Workflow node specs in `SD/spec/lib/discourse_workflows/nodes/` with `match_node_output_schema`, and a check with T042 that no payload carries agent-only content

### Implementation for User Story 9

- [X] T186 [US9] Implement `SupportDesk::Desk::UpdateSettings` in `SD/app/services/support_desk/desk/update_settings.rb` for leads: prefix before the first ticket, portal title and logo, and auto-close period, with change log entries. Add it to `SD/app/controllers/support_desk/desk_settings_controller.rb`
- [X] T187 [US9] Implement `SupportDesk::Desk::UpdateGroups` in `SD/app/services/support_desk/desk/update_groups.rb` and the update action in `SD/app/controllers/support_desk/admin/desks_controller.rb`: site admins only, staff-logged, queueing T029
- [X] T188 [US9] Implement `SupportDesk::Desk::ConvertConversations` in `SD/app/services/support_desk/desk/convert_conversations.rb` and the batched job `SD/app/jobs/regular/support_desk/convert_conversations.rb`: requester, participants and status as the spec's "Other decisions" say, attachments claimed, whispers moved to notes, no mail and no clock start
- [X] T189 [US9] Implement `SupportDesk::Dashboard::Show` in `SD/app/services/support_desk/dashboard/show.rb` and `SD/app/controllers/support_desk/dashboards_controller.rb`: tickets per status, SLA breaches, first-response time and CSAT, computed in SQL
- [X] T190 [US9] Implement `SD/app/controllers/support_desk/conversions_controller.rb` for leads
- [X] T191 [US9] Add branding, prefix, auto-close and conversion sections to `JS/templates/support-desk-settings.gjs`, and group changes to the admin desk page in `SD/admin/assets/javascripts/discourse/`
- [X] T192 [P] [US9] Build the dashboard at `/support-desk/:desk_id/dashboard` in `JS/routes/support-desk-dashboard.js` and `JS/templates/support-desk-dashboard.gjs`
- [X] T193 [P] [US9] Implement the six trigger nodes of [contracts/events.md](./contracts/events.md) in `SD/lib/discourse_workflows/nodes/support_ticket_{created,status_changed,assigned,replied,sla_breached,rated}/v1.rb`
- [X] T194 [US9] Wire US9 in `SD/plugin.rb` and `SD/config/routes.rb`: routes, and `register_discourse_workflows_node` behind `respond_to?`

**Checkpoint**: Quickstart scenario 9 passes. All stories work on their own

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: What spans stories, and release checks

- [X] T195 Handle `merging_users` in `SD/lib/support_desk/user_merge.rb`: move requester, participants, ratings and authorship, drop duplicates and delete portal sessions. Remove participant rows when a user is deleted. Wire both in `SD/plugin.rb`, with specs in `SD/spec/lib/user_merge_spec.rb`
- [X] T196 [P] Add query-count specs for the agent ticket list, topic view, portal list and API ticket list in `SD/spec/requests/query_counts_spec.rb`
- [X] T197 [P] Write the SC-006 load check in `SD/script/portal_load_check.rb` (seeds 20,000 tickets, then the views and solves in quickstart "Load check"), run it, and record the result in [quickstart.md](./quickstart.md). If the target is missed, report the figures
- [X] T198 [P] Check every page with a keyboard, at mobile width, in dark mode and right-to-left, and fix what is found in `SD/assets/stylesheets/` and `JS/components/`
- [X] T199 [P] Check that all display text is translatable, in Sentence case and built with placeholders in `SD/config/locales/{client,server}.en.yml`, with `ruby script/i18n_lint.rb`
- [X] T200 [P] Write `SD/README.md`: setup, sender verification for design partners, supported share links, transcript languages and API scopes
- [X] T201 Run the existing core and `discourse-assign` specs in quickstart "Automated checks" with the plugin loaded but disabled, and confirm that no existing example was changed (SC-011)
- [X] T202 Confirm with `git diff --stat` against the base commit that no path listed under JSON:API Kit or Ruby service framework in `CODEOWNERS` was changed
- [X] T203 Run all nine scenarios in [quickstart.md](./quickstart.md), the full plugin specs and QUnit tests, then `bin/lint --fix` on the changed files

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─► Foundational ─┬─► US1 (P1, MVP) ─┬─► US4 (P2) ─► US5 email route only
                       │                  ├─► US6 (P2)
                       │                  └─► US8 (P3)
                       ├─► US2 (P1) ──┬─► US7 (P2) PDF renderer
                       │              ├─► US5 (P2) Ticket::Update, notes, SLA job
                       │              └─► US9 (P3) settings page
                       └─► US3 (P1) ──┬─► US6 sign-in link, portal people
                                      └─► US7 rating pages, sign-in link
US7 ─► US9 CSAT figure and rated trigger
All chosen stories ─► Polish
```

- **Foundational** blocks every story.
- **US1, US2 and US3** need only the foundation. Their specs use fabricated tickets, so they can be built side by side.
- **US4** needs US1's handler and US2's `Ticket::Update`.
- **US5** needs US2. Only T137 needs US4.
- **US6** needs US1's handler and US3's portal. Its call from T116 needs US4.
- **US7** needs US2's renderer and US3's portal. Row 9 changes US1's handler.
- **US8** needs the foundation and US2's settings page. Testing by email needs US1.
- **US9** needs US2's settings page and US7's ratings, for the CSAT figure and the rated trigger.

### Within each story

Tests first, then models, services, controllers, interface, and the "Wire" task last. Migrations T011 to T014 run in order.

### Files that several stories change

`SD/app/mailers/support_desk/customer_mailer.rb`, `SD/lib/support_desk/inbound/handler.rb`, `SD/app/jobs/scheduled/support_desk/check_sla.rb`, `SD/app/controllers/support_desk/admin/desks_controller.rb`, `SD/spec/integration/leak_matrix_spec.rb`, `JS/templates/support-desk-settings.gjs`, `SD/plugin.rb` and `SD/config/routes.rb`. People working on different stories at once must agree on the order of merging these.

---

## Parallel Examples

```text
# Foundational: five independent core changes, then the shared models
T006 T007 T008 T009 T010
T015 T016 T017 T018 T019 T020 T021 T022 T023 T024

# US1
T045 T046 T047 T048
T049 T051 T054 T055 T064

# US2
T069 T070 T071 T072
T079 T084 T086

# US3
T095 T096 T097 T098 T099
T100 T110 T111

# US4
T113 T114 T115

# US5
T119 T120 T121 T122 T123 T124 T125
T126 T127 T128 T129 T130
T140 T141

# US6
T147 T148 T149 T150

# US7
T158 T159 T160 T161 T162 T168

# US8
T171 T172 T173 T174 T175 T176

# US9
T183 T184 T185 T192 T193
```

---

## Implementation Strategy

### MVP first

1. Complete Phases 1 and 2.
2. Complete Phase 3 (US1), then **stop and validate** with quickstart scenario 1.
3. US1 alone shows tickets, references and held messages. It is a demonstration, not yet a help desk: the smallest usable release is US1 to US3.

### Incremental delivery

| Step | Adds | Usable for |
|---|---|---|
| Phases 1 to 3 | US1 | Demo |
| Phases 4 and 5 | US2, US3 | Beta minimum |
| Phases 6 and 8 | US4, US6 | Beta with Tallis and Fernhill |
| Phases 7 and 9 | US5, US7 | Full P2 scope |
| Phases 10 to 12 | US8, US9, polish | General availability |

Phase order follows the spec's priorities. The plan's delivery order takes US6 with US4 and before US5; the dependencies above allow that.

### Parallel work

After Phase 2, up to three people can take US1, US2 and US3. After those, US4 with US6, US5, and US7 with US8 make three further tracks.

---

## Decisions made while generating these tasks

Nobody was available to ask, so these were decided here.

1. **`Note.idempotency_key`**: the API contract lets a client send `idempotencyKey` for a note, but data-model.md has no column for it. T012 adds one. data-model.md should be updated to match.
2. **Gaps between stories stay safe.** Until US4, a verified agent's email becomes an internal note, so command lines cannot reach a customer. Until US7, late replies reopen the ticket.
3. **SLA targets have their settings screen in US2**, because the clock is useless without them. The other settings follow the story that uses them, and US9 has the rest.
4. **All tables are created in Phase 2**, as the plan says, although some are used only by later stories.
5. **The public API is in US5**, because it is one of the four macro routes. Its read side is built and tested first, so that a gap in the JSON:API Kit shows early.
6. **Who is told about a held message**: the assignee, or every current agent and lead when nobody is assigned. FR-013 does not say.
7. **Default trusted hosts are added at desk creation, in US1**, although nothing is fetched before US8. Adding them later would mean writing rows in a migration, or bringing back hosts a lead had removed.

## Decisions made while implementing

Nobody was available to ask, so these were decided here. Rules about behaviour are in [research.md](./research.md) under R21, and columns in [data-model.md](./data-model.md).

1. **Transcripts**: T083 and T084 need an approval that an agent cannot give, so they and what depends on them were skipped. The content classes of T086 and T162 exist and are tested. Solved emails go out without a transcript, and there is no export button.
2. **Fixtures (T005)**: emails are built by `SD/spec/support/support_desk_email_helper.rb`, because headers, dates and ids differ in every example. There is no `SD/spec/fixtures/emails/`.
3. **File names**: `JS/initializers/support-desk-topic.gjs` has a template, so it is not a `.js` file.
4. **Unit specs (rule 2)**: models, `lib` classes and services with rules of their own have specs at the mirrored path. The four decisions on held messages share one file. Services that only save settings (desk, macro, rule and host changes) are covered by their request specs.
5. **Load check (T197)**: the pages are viewed by a separate process, `SD/script/portal_load_client.rb`. Garbage collection in a Rails process stops all threads for long enough to be mistaken for a slow server.

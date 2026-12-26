---

description: "Task list for the Support Desk feature"
---

# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan names the specs that carry the release-blocking guarantees (plan.md "Where each guarantee is enforced", quickstart.md "Automated checks") and contracts/core-extension-points.md lists required core tests. Test tasks cover those suites; they are written before the implementation they verify and must fail first.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Plugin**: everything under `plugins/discourse-support-desk/` unless a path starts at the repository root. Paths below that begin with `app/`, `lib/`, `config/`, `db/`, `assets/`, `admin/`, `spec/`, `test/` or `vendor/` and are written with the `plugins/discourse-support-desk/` prefix are plugin paths.
- **Core**: paths written without that prefix (`lib/email/receiver.rb`, `lib/file_helper.rb`, `Gemfile`, `db/structure.sql`, `frontend/discourse/…`) are repository-root paths.
- Ruby module `DiscourseSupportDesk`; models, services, controllers and serializers live in a `discourse_support_desk/` directory under their `app/` folder, as plan.md "Project Structure" shows.

## Standing rules for every task

- Read `CLAUDE.md` first. Use the named skills: `.skills/discourse-migration` for migrations, `.skills/discourse-service-authoring` for services, `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests` for tests, `.skills/discourse-frontend-conventions` and `.skills/discourse-writing-html-css` for frontend, `.skills/discourse-admin-ui` for admin pages, `.skills/discourse-site-settings` for settings, `.skills/discourse-workflow-nodes` for workflow nodes.
- Every controller action delegates to a `Service::Base` service; every controller has `requires_plugin`; authorisation goes through the guardian extensions (agent interface) or the portal authoriser (portal).
- **The JSON:API Kit is not used and not changed** (research R17). No task below touches any path in the **JSON:API Kit** section of `CODEOWNERS`. If a task appears to need a Kit change, stop, tell the engineer what the Kit cannot do, and ask them to contact `@discourse/dev-xp`.
- Field rules (types, nullability, lengths, enum values, uniqueness, ranges) are defined once in `data-model.md`. Tasks cite fields as `data-model.md` `Entity.field` and do not restate the rules.
- Tasks marked **⚠ needs agreement** change core or add a dependency. They can be implemented on the branch, but must not be merged until the people named in research.md "Decisions needing confirmation" have agreed. Nobody has agreed yet.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton and bundled-plugin registration (research R1)

- [X] T001 Create the plugin skeleton modelled on `plugins/boards`: `plugins/discourse-support-desk/plugin.rb` (metadata, `enabled_site_setting :support_desk_enabled`, engine require, empty `after_initialize`), `plugins/discourse-support-desk/lib/discourse_support_desk/engine.rb`, `plugins/discourse-support-desk/package.json`, `plugins/discourse-support-desk/tsconfig.json`, `plugins/discourse-support-desk/README.md`
- [X] T002 [P] Add all site settings from contracts/events.md "Site settings" (names, defaults, maxima, `support_desk_enabled` client-visible and default `false`) in `plugins/discourse-support-desk/config/settings.yml`
- [X] T003 [P] Create locale files with the plugin's key roots and the site-setting descriptions in `plugins/discourse-support-desk/config/locales/server.en.yml` and `plugins/discourse-support-desk/config/locales/client.en.yml` (sentence case, placeholders instead of split strings)
- [X] T004 [P] Register the bundled plugin next to each existing `boards` entry in `.gitignore`, `config/official_plugins.json`, `pnpm-workspace.yaml`, `tsconfig.json`, `translator.yml` and `.github/labeler.yml`
- [X] T005 Create `plugins/discourse-support-desk/config/routes.rb` with the engine mounted at `/support-desk`, an empty portal scope at `/support`, and an empty admin scope at `/admin/plugins/discourse-support-desk`; load it from `plugins/discourse-support-desk/plugin.rb`
- [X] T006 [P] Create the spec scaffolding: `plugins/discourse-support-desk/spec/plugin_helper.rb` (enables `support_desk_enabled`), empty `plugins/discourse-support-desk/spec/fabricators/` and `plugins/discourse-support-desk/spec/fixtures/emails/` with a `.gitkeep` each, and `plugins/discourse-support-desk/test/javascripts/.gitkeep`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The core mail extension point, the tables every story shares, permissions, and desk creation by an admin

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core extension point: group inbox email handlers (⚠ needs agreement: core email maintainers, research confirmation #1)

- [X] T007 [P] Add the core specs listed in contracts/core-extension-points.md "Required core tests" for group inbox email handlers to `spec/lib/email/receiver_spec.rb`, using a test handler registered through the plugin registry; confirm they fail
- [X] T008 Add the filtered registry `group_inbox_email_handlers` to `lib/discourse_plugin_registry.rb` and the plugin API method `register_group_inbox_email_handler(handler)` to `lib/plugin/instance.rb` (contracts/core-extension-points.md "Registration"); comments describe the mechanism and name no plugin
- [X] T009 Implement the handler interface, the read-only context object and the "Core behaviour when a handler owns the message" rules in `lib/email/receiver.rb` exactly as contracts/core-extension-points.md section 1 specifies (hooks: `handles_group?`, `handles_topic?`, `accept_auto_generated?`, `resolve_reply_target`, `before_create_post`, `after_create_post`; group destination path and reply-key path); behaviour with no owning handler must be unchanged and the whole existing `spec/lib/email/receiver_spec.rb` must still pass

### Shared tables and models

- [X] T010 [P] Create the migration and model for desks: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_desks.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/desk.rb`, with columns, validations, normalisation and indexes as defined in data-model.md for `Desk.group_id`, `Desk.lead_group_id`, `Desk.prefix`, `Desk.last_ticket_number`, `Desk.trusted_file_hosts`, `Desk.sla_targets`, `Desk.auto_close_days`, `Desk.reopen_window_days`, `Desk.portal_title` and `Desk.portal_logo_upload_id`; seed `Desk.trusted_file_hosts` with the list in spec FR-037 and `Desk.sla_targets` with the defaults in research R11; add `Desk#slug` (data-model.md "Slug") and `Desk#agent?(user)` / `Desk#lead?(user)` reading current group membership
- [X] T011 [P] Create the migration and model for grantable groups: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_grantable_groups.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/grantable_group.rb`, per data-model.md `GrantableGroup.desk_id` and `GrantableGroup.group_id` (including the uniqueness and the refusal of automatic groups and of the desk's own agent and lead groups)
- [X] T012 [P] Create the migration and model for tickets: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_tickets.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/ticket.rb`, per data-model.md `Ticket.desk_id`, `Ticket.topic_id`, `Ticket.number`, `Ticket.status`, `Ticket.priority`, `Ticket.requester_id`, `Ticket.assignee_id`, `Ticket.subject`, `Ticket.previous_ticket_id`, `Ticket.quoted_reference`, `Ticket.status_changed_at`, `Ticket.first_response_due_at`, `Ticket.first_responded_at`, `Ticket.resolution_due_at`, `Ticket.sla_due_at`, `Ticket.sla_breached_at`, `Ticket.solved_at`, `Ticket.closed_at`, `Ticket.last_customer_reply_at`, `Ticket.last_public_reply_at` and `Ticket.detached_at`, with every index in the data-model.md Ticket section; add the derived `Ticket#reference` and scopes `attached` (not detached) and `for_party(user)` (requester or active participant)
- [X] T013 [P] Create the migration and model for participants: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_participants.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/participant.rb`, per data-model.md `Participant.ticket_id`, `Participant.user_id`, `Participant.state`, `Participant.source`, `Participant.proposed_by_id`, `Participant.incoming_email_id`, `Participant.approved_by_id`, `Participant.removed_by_id`, `Participant.added_at`, `Participant.removed_at` and `Participant.welcomed_at`, with its indexes
- [X] T014 [P] Create the migration and model for notes and notices: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_notes.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/note.rb`, per data-model.md `Note.ticket_id`, `Note.kind`, `Note.user_id`, `Note.raw`, `Note.cooked`, `Note.via`, `Note.notice_code`, `Note.details`, `Note.incoming_email_id`, `Note.after_post_number`, `Note.deleted_at` and `Note.deleted_by_id`; cook `raw` with the standard pipeline on save; add `Note.notice!(ticket, code, details)` as the single way the desk writes an agent-only notice
- [X] T015 [P] Create the migration and model for events: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_events.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/event.rb`, per data-model.md `Event.desk_id`, `Event.ticket_id`, `Event.kind`, `Event.actor_id`, `Event.actor_kind`, `Event.via`, `Event.details` and `Event.created_at`; the model is append-only (no update or destroy)
- [X] T016 Run `bin/rails db:migrate` and commit the six new `support_desk_*` tables in `db/structure.sql`
- [X] T017 [P] Add fabricators for desk, grantable group, ticket (with its private-message topic allowed to the agent group), participant, note and event in `plugins/discourse-support-desk/spec/fabricators/support_desk_fabricators.rb`
- [X] T018 [P] Add model specs for Desk (prefix rules, trusted host normalisation, range checks), GrantableGroup (refused groups), Ticket (reference, scopes) and Event (append-only) in `plugins/discourse-support-desk/spec/models/discourse_support_desk/` (one file per model)

### Shared library and permissions

- [X] T019 [P] Implement `DiscourseSupportDesk::Reference` (format `PREFIX-N`; parse a single reference case-insensitively; find a ticket by reference among attached tickets) in `plugins/discourse-support-desk/lib/discourse_support_desk/reference.rb` with `plugins/discourse-support-desk/spec/lib/discourse_support_desk/reference_spec.rb`
- [X] T020 [P] Implement the guardian extensions `can_work_support_desk?(desk)`, `can_work_support_desk_ticket?(ticket)`, `can_lead_support_desk?(desk)` and `can_administer_support_desks?` in `plugins/discourse-support-desk/lib/discourse_support_desk/guardian_extensions.rb` following the roles in contracts/agent-api.md "Authorisation" (always from current group membership), with `plugins/discourse-support-desk/spec/lib/discourse_support_desk/guardian_extensions_spec.rb` covering spec FR-060's table for agent, lead, admin and outsider
- [X] T021 Implement the ticket status machine in `plugins/discourse-support-desk/app/models/discourse_support_desk/ticket.rb`: `Ticket#transition_to!(status, actor:, actor_kind:, via:)` allowing only the rows of data-model.md "Status transitions", setting `Ticket.status_changed_at`, `Ticket.solved_at` and `Ticket.closed_at` (data-model.md), writing an Event, and after commit firing the lifecycle events of contracts/events.md "Lifecycle events"; cover every allowed and refused transition in `plugins/discourse-support-desk/spec/models/discourse_support_desk/ticket_transitions_spec.rb`

### Desk creation (site admin)

- [X] T022 [P] Add service specs for `Desks::Create` and `Desks::UpdateGroups` (admin only; group needs an incoming email address; one desk per group; prefix uniqueness; grantable-group refusals; staff action log entries) in `plugins/discourse-support-desk/spec/services/discourse_support_desk/desks/create_spec.rb` and `plugins/discourse-support-desk/spec/services/discourse_support_desk/desks/update_groups_spec.rb`
- [X] T023 Implement `DiscourseSupportDesk::Desks::Create` in `plugins/discourse-support-desk/app/services/discourse_support_desk/desks/create.rb`: contract for `group_id`, `lead_group_id`, `prefix`, `grantable_group_ids` validated against data-model.md `Desk.group_id`, `Desk.lead_group_id`, `Desk.prefix` and `GrantableGroup.group_id`; admin policy; logs `support_desk_desk_created` with `StaffActionLogger#log_custom` (contracts/events.md "Staff action log entries")
- [X] T024 Implement `DiscourseSupportDesk::Desks::UpdateGroups` in `plugins/discourse-support-desk/app/services/discourse_support_desk/desks/update_groups.rb`: admin-only change of `Desk.lead_group_id` and the grantable groups (data-model.md `GrantableGroup.group_id`), logging `support_desk_groups_changed` with old and new values; the agent group cannot be changed (contracts/agent-api.md "Admin")
- [X] T025 Implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/base_controller.rb` (`requires_plugin`, login required, helper that resolves `:desk` by slug and `:reference` by reference and renders `404` when the caller may not work it, per contracts/agent-api.md "Not found versus forbidden") and `plugins/discourse-support-desk/app/serializers/discourse_support_desk/desk_serializer.rb` (settings fields only for leads)
- [X] T026 Implement the admin endpoints `GET`/`POST /admin/plugins/discourse-support-desk/desks.json` and `PUT /admin/plugins/discourse-support-desk/desks/:id.json` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/desks_controller.rb` with routes in `plugins/discourse-support-desk/config/routes.rb` (the list includes whether `email_in_authserv_id` is set), and a request spec in `plugins/discourse-support-desk/spec/requests/discourse_support_desk/admin/desks_spec.rb` including `404` for every route when the feature is off
- [X] T027 Build the admin desk page (list, create form with group, lead group, prefix and grantable-group pickers; a plain warning when inbound sender verification is not configured, research R3) with FormKit and ui-kit primitives in `plugins/discourse-support-desk/admin/assets/javascripts/discourse/` (route, template and components), registered with `add_admin_route … use_new_show_route: true` in `plugins/discourse-support-desk/plugin.rb`
- [X] T028 Wire shared hooks in `plugins/discourse-support-desk/plugin.rb`: prepend the guardian extensions, and on `:group_destroyed` remove that group's GrantableGroup rows (data-model.md GrantableGroup)

**Checkpoint**: A site admin can create a desk; core mail offers the handler hooks; user story work can begin

---

## Phase 3: User Story 1 - A customer email becomes a ticket that stays in one thread (Priority: P1) 🎯 MVP

**Goal**: Mail to a desk address becomes a numbered ticket; the acknowledgement and every later email carry `[PREFIX-N]`; replies thread by header or by subject reference when the sender is a party; auto-replies are recorded without effect

**Independent Test**: quickstart.md scenario 1: create a desk, inject an email, confirm ticket `SD-1` and its acknowledgement subject; reply with headers stripped and confirm it lands on `SD-1`; a stranger quoting `SD-1` gets `SD-2` with an agent-only notice; an auto-reply changes nothing

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T029 [P] [US1] Add raw email fixtures for: new customer mail, reply with and without threading headers, the three subject-reference forms, a stranger quoting a reference, two references in one subject, another desk's prefix, an out-of-office auto-reply and a bounce, each in verified (`Authentication-Results … dmarc=pass`) and unverified variants where relevant, in `plugins/discourse-support-desk/spec/fixtures/emails/`
- [X] T030 [P] [US1] Spec for `Tickets::Create` (starts New and Normal, consecutive numbers under concurrent creation using threads, no reuse after rollback or detach, SLA due times set) in `plugins/discourse-support-desk/spec/services/discourse_support_desk/tickets/create_spec.rb`
- [X] T031 [P] [US1] Spec for the reference matcher (three forms, case-insensitive, word boundaries, only this desk's prefix, first qualifying reference wins, party check for requester, active participant, agent and lead; pending and removed participants do not qualify) in `plugins/discourse-support-desk/spec/lib/discourse_support_desk/inbound/reference_matcher_spec.rb`
- [X] T032 [P] [US1] Spec for the inbound handler driven through `Email::Receiver.new(raw).process!` covering spec User Story 1 scenarios 1, 2, 3 and 5 and the edge cases "headers win over subject" and "feature off behaves as an ordinary group inbox", in `plugins/discourse-support-desk/spec/lib/discourse_support_desk/inbound/handler_spec.rb`
- [X] T033 [P] [US1] Spec for the subject rule and search text (prefix inserted at the start or after `Re: `, not duplicated, not applied to detached tickets or non-ticket topics; a search for `SD-1042` and `SD 1042` finds the ticket for a permitted user and not for others, which settles the open tokenisation check in research R6) in `plugins/discourse-support-desk/spec/lib/discourse_support_desk/subject_prefixer_spec.rb` and `plugins/discourse-support-desk/spec/lib/discourse_support_desk/search_text_spec.rb`
- [X] T034 [P] [US1] Create the leak invariant spec in `plugins/discourse-support-desk/spec/integration/customer_output_leak_spec.rb` (research R20): a shared helper seeds a ticket with a uniquely marked note, notice and auto-reply record, and a registry of customer-facing outputs asserts the marker appears in none; register the acknowledgement mail as the first output

### Implementation for User Story 1

- [X] T035 [P] [US1] Implement `DiscourseSupportDesk::Sla::Policy` in `plugins/discourse-support-desk/lib/discourse_support_desk/sla/policy.rb`: from data-model.md `Desk.sla_targets` and the ticket's priority compute data-model.md `Ticket.first_response_due_at`, `Ticket.resolution_due_at` and `Ticket.sla_due_at` (24/7 clock; null `sla_due_at` when Solved or Closed), with `plugins/discourse-support-desk/spec/lib/discourse_support_desk/sla/policy_spec.rb`
- [X] T036 [US1] Implement `DiscourseSupportDesk::Tickets::Create` in `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/create.rb`: inside one transaction allocate data-model.md `Ticket.number` with the `UPDATE … RETURNING` statement on data-model.md `Desk.last_ticket_number` (research R8), insert the ticket with data-model.md `Ticket.requester_id`, `Ticket.subject`, `Ticket.previous_ticket_id` and `Ticket.quoted_reference`, apply `Sla::Policy`, add the lead group to the topic's allowed groups when it differs from the agent group (research R5), write a `ticket_created` Event and fire `:support_desk_ticket_created`
- [X] T037 [P] [US1] Implement `DiscourseSupportDesk::Inbound::ReferenceMatcher` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/reference_matcher.rb` per contracts/email-commands.md "Finding the ticket" step 2, returning the qualifying ticket or the first non-qualifying quoted reference
- [X] T038 [P] [US1] Implement `DiscourseSupportDesk::Inbound::Classifier` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/classifier.rb` returning the six classes of contracts/email-commands.md "Classification" from the handler context (membership read at processing time; verified means verdict `:pass` and sender not substituted, research R3), with `plugins/discourse-support-desk/spec/lib/discourse_support_desk/inbound/classifier_spec.rb`
- [X] T039 [US1] Implement `DiscourseSupportDesk::Inbound::Handler` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb` against the interface in contracts/core-extension-points.md: `handles_group?` (group has a desk), `handles_topic?` (topic has an attached ticket), `resolve_reply_target` (headers win; else the reference matcher; else `:new_topic`), `after_create_post` (new topic: call `Tickets::Create`, storing a non-qualifying reference in data-model.md `Ticket.quoted_reference` and writing a `quoted_reference` notice; reply from a customer class: set data-model.md `Ticket.last_customer_reply_at` and `Ticket.last_public_reply_at` and apply the New/Pending/On hold → Open rows of data-model.md "Status transitions"). In this story the two agent classes continue with core's ordinary behaviour and CC addresses are not added (core's `add_other_addresses` is skipped for owned messages); Stories 4 and 6 replace both
- [X] T040 [US1] Record automatic mail in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb`: `accept_auto_generated?` true only when the message matches a ticket; `before_create_post` returns `:handled` for class 1 after writing a Note with data-model.md `Note.kind` `auto_reply` and `Note.incoming_email_id` and linking the incoming email; also record bounces from the `:email_bounce` event in `plugins/discourse-support-desk/plugin.rb`; no post, transition, SLA change, participant or outgoing mail (spec FR-013)
- [X] T041 [P] [US1] Implement the subject rule of contracts/events.md "Subject rule" in `plugins/discourse-support-desk/lib/discourse_support_desk/subject_prefixer.rb` and the search index text (append `PREFIX-N` and `PREFIX N` to ticket posts, research R6) in `plugins/discourse-support-desk/lib/discourse_support_desk/search_text.rb`
- [X] T042 [P] [US1] Implement `DiscourseSupportDesk::TicketMailer#acknowledgement` with its HTML and text views in `plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb` and `plugins/discourse-support-desk/app/views/discourse_support_desk/ticket_mailer/`, built with `build_email` and `post_id`/`topic_id` so an `EmailLog` row exists (research R7; content per contracts/events.md "Outgoing mail sent by the plugin"), plus the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_ticket_email.rb` that sends a named ticket mail to one recipient through `Email::Sender`
- [X] T043 [US1] Register in `plugins/discourse-support-desk/plugin.rb`: the inbound handler with `register_group_inbox_email_handler`, the `:message_builder_subject` and `:post_search_index_text` modifiers, a search reindex of the ticket's posts when a ticket is created, and the acknowledgement mail on `:support_desk_ticket_created` for tickets opened by class 4 or 5 mail (never in response to automatic mail)
- [X] T044 [P] [US1] Implement `DiscourseSupportDesk::Tickets::Detach` in `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/detach.rb` (sets or clears data-model.md `Ticket.detached_at`, writes a `ticket_detached` Event) and call it from `:topic_trashed`, `:topic_destroyed`, `:post_edited` with a topic archetype change, and `:topic_recovered` in `plugins/discourse-support-desk/plugin.rb` (research R18), with `plugins/discourse-support-desk/spec/services/discourse_support_desk/tickets/detach_spec.rb`
- [X] T045 [P] [US1] Create the scheduled job `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/run_sla.rb` (every 5 minutes, `cluster_concurrency 1`, research R11) whose first step sets data-model.md `Ticket.sla_breached_at` once for attached tickets past data-model.md `Ticket.sla_due_at` and writes an `sla_breached` Event, with `plugins/discourse-support-desk/spec/jobs/scheduled/discourse_support_desk/run_sla_spec.rb`
- [X] T046 [US1] Add the acknowledgement, notice and auto-reply strings to `plugins/discourse-support-desk/config/locales/server.en.yml`

**Checkpoint**: User Story 1 is functional: quickstart.md scenario 1 passes and the handler, matcher, numbering, subject and leak specs are green

---

## Phase 4: User Story 2 - An agent works a ticket inside Discourse (Priority: P1)

**Goal**: Agents see a ticket panel on the conversation, reply, write internal notes, change status, priority and assignee, list a desk's tickets, and export the agent transcript as PDF

**Independent Test**: quickstart.md scenario 2: as an agent who is not a site whisperer, open the ticket, reply, add a note containing `NOTE-MARKER`, change status and assignee, export the PDF; the requester received only the reply; an outsider gets `404` everywhere

### Tests for User Story 2 ⚠️

- [X] T047 [P] [US2] Request spec for the ticket endpoints in contracts/agent-api.md "Tickets" (list with filters, sort and 30 per page; show payload shape; update of status, priority, assignee and tags; `404` for outsiders and for other desks; `403`/`404` rules; feature off) in `plugins/discourse-support-desk/spec/requests/discourse_support_desk/tickets_spec.rb`
- [X] T048 [P] [US2] Request and service specs for notes (agent who is not in `whispers_allowed_groups` can create and read; nobody else can; author or lead deletes; no email is sent; whisper visibility on other topics unchanged, spec User Story 2 scenarios 2 and 3) in `plugins/discourse-support-desk/spec/requests/discourse_support_desk/notes_spec.rb`
- [X] T049 [P] [US2] Spec for transcript selection and rendering (agent transcript has every public reply and every note and notice, oldest first, with authors and timestamps; text extracted with `pdf-reader`; no network request is made while rendering; no request parameter changes the content, spec FR-057) in `plugins/discourse-support-desk/spec/lib/discourse_support_desk/transcript_spec.rb` and `plugins/discourse-support-desk/spec/requests/discourse_support_desk/transcripts_spec.rb`
- [X] T050 [P] [US2] Service specs for `Tickets::Update`, `Tickets::Solve` and `Tickets::Close` (permissions, assignee must be a current agent or lead, events with actor and `via`, SLA recalculation on priority change, assign-plugin mirror on and off) in `plugins/discourse-support-desk/spec/services/discourse_support_desk/tickets/`

### Implementation for User Story 2

- [X] T051 [P] [US2] Implement `DiscourseSupportDesk::Tickets::Update` in `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/update.rb`: contract for status, priority, assignee and tags; policy `can_work_support_desk_ticket?`; data-model.md `Ticket.status` through `transition_to!`, data-model.md `Ticket.priority` with `Sla::Policy` recalculation and a `priority_changed` Event, data-model.md `Ticket.assignee_id` with an `assignee_changed` Event, tags through `DiscourseTagging` under the actor's guardian; fires `:support_desk_ticket_updated` with `changes`, `actor` and `via`
- [X] T052 [P] [US2] Implement `DiscourseSupportDesk::Tickets::Solve` and `DiscourseSupportDesk::Tickets::Close` in `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/solve.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/close.rb` (actor may be an agent, a customer party or the system; both call `transition_to!` and clear data-model.md `Ticket.sla_due_at`); `Tickets::Update` delegates to them for those two statuses
- [X] T053 [US2] Mirror the assignee to the assign plugin in `plugins/discourse-support-desk/lib/discourse_support_desk/assign_mirror.rb` (research R9): when `assign_enabled`, call `Assigner` as the acting user and record an `assign_mirror_refused` notice on refusal without undoing data-model.md `Ticket.assignee_id`; on `:assigned`/`:unassigned` for a ticket topic update the ticket when the assignee is a desk agent or lead, otherwise write a notice; wire both in `plugins/discourse-support-desk/plugin.rb`
- [X] T054 [P] [US2] Implement `DiscourseSupportDesk::Notes::Create` and `DiscourseSupportDesk::Notes::Destroy` in `plugins/discourse-support-desk/app/services/discourse_support_desk/notes/create.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/notes/destroy.rb`: policy `can_work_support_desk_ticket?`; data-model.md `Note.raw`, `Note.kind` `note`, `Note.user_id`, `Note.via` and `Note.after_post_number` (the topic's highest post number at creation); attachments as `UploadReference` rows targeting the Note; soft delete with data-model.md `Note.deleted_at` and `Note.deleted_by_id` by the author or a lead
- [X] T055 [US2] Track agent replies in `plugins/discourse-support-desk/plugin.rb` on `:post_created`: a regular post on a ticket topic by a current agent, lead or admin sets data-model.md `Ticket.first_responded_at` (first time only) and `Ticket.last_public_reply_at`, applies New → Open, and recomputes data-model.md `Ticket.sla_due_at` through `Sla::Policy`; notes never count (spec FR-025, FR-033)
- [X] T056 [P] [US2] Implement the agent serializers `ticket_serializer.rb`, `ticket_list_item_serializer.rb`, `note_serializer.rb`, `event_serializer.rb` and `participant_serializer.rb` in `plugins/discourse-support-desk/app/serializers/discourse_support_desk/` producing the "Ticket payload (agent view)" of contracts/agent-api.md
- [X] T057 [US2] Implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/tickets_controller.rb` (`index` under a desk, `show`, `update`) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/notes_controller.rb` (`create` 201, `destroy` 204), a list query in `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/list.rb` using the `(desk_id, status, status_changed_at)` and `(desk_id, sla_due_at)` indexes, `GET /support-desk/desks.json` and `GET /support-desk/desks/:desk.json` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/desks_controller.rb`, and their routes in `plugins/discourse-support-desk/config/routes.rb`
- [X] T058 [US2] ⚠ needs agreement (maintainers, dependency and licence review, research confirmation #3): add `gem "prawn", require: false` under a `# for discourse-support-desk` comment in `Gemfile`, regenerate `Gemfile.lock` with `bundle`, and add `NotoSans-Regular.ttf`, `NotoSans-Bold.ttf` and `OFL.txt` to `plugins/discourse-support-desk/vendor/fonts/`
- [X] T059 [US2] Implement transcript selection in `plugins/discourse-support-desk/lib/discourse_support_desk/transcript/entries.rb`: `Transcript.for_customer(ticket)` (public, non-deleted, non-hidden regular posts only; the default) and `Transcript.for_agents(ticket, guardian)` (the same posts merged with notes and notices by time; raises unless `guardian.can_work_support_desk_ticket?`), per research R12
- [X] T060 [US2] Implement the single renderer in `plugins/discourse-support-desk/lib/discourse_support_desk/transcript/renderer.rb`: takes an already selected entry list and draws reference, subject, and per entry the author, timestamp, plain-text reduction of the cooked HTML and attachment file names with Prawn and the bundled fonts; never parses HTML into layout and never fetches a URL (spec FR-044)
- [X] T061 [US2] Implement `DiscourseSupportDesk::Transcripts::ExportForAgents` in `plugins/discourse-support-desk/app/services/discourse_support_desk/transcripts/export_for_agents.rb` and `GET /support-desk/tickets/:reference/transcript.pdf` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/transcripts_controller.rb` (attachment disposition; no parameter affects content)
- [X] T062 [US2] Add `support_desk_ticket_reference` to the topic view through `add_to_serializer(:topic_view, …)` in `plugins/discourse-support-desk/plugin.rb`, included only when `guardian.can_work_support_desk_ticket?`, and in the same change add the optional field to the topic `Fields` interface in `frontend/discourse/app/models/topic.ts` and its type test `frontend/discourse/type-tests/models/topic-test.ts` (CLAUDE.md "Model types follow the server"; the comment describes the mechanism and names no plugin)
- [X] T063 [P] [US2] Add the route map and the agent routes `/support-desk` (desk list) and `/support-desk/:desk_slug/tickets` (filterable, sortable ticket list with reference, subject, status, priority, assignee and SLA due time) in `plugins/discourse-support-desk/assets/javascripts/discourse/support-desk-route-map.js`, `plugins/discourse-support-desk/assets/javascripts/discourse/routes/` and `plugins/discourse-support-desk/assets/javascripts/discourse/templates/`, with a small API wrapper in `plugins/discourse-support-desk/assets/javascripts/discourse/lib/support-desk-api.js`
- [X] T064 [US2] Build the ticket panel component (status, priority and assignee controls; SLA due time; requester; participants; placeholders for linked files and held mail; "Export transcript" button) in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-panel.gjs` and render it through the `above-timeline` outlet, with `topic-above-post-stream` on narrow viewports, in `plugins/discourse-support-desk/assets/javascripts/discourse/connectors/` only when the topic has `support_desk_ticket_reference` (research R16)
- [X] T065 [US2] Render notes, notices and events merged into the post stream by `after_post_number` in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-timeline-entries.gjs`, and add the composer option "Add internal note" with `api.addComposerToolbarPopupMenuOption` in `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk-composer.js` (posts to the notes endpoint, never creates a post)
- [X] T066 [P] [US2] Add BEM styles for the panel, timeline entries and ticket list in `plugins/discourse-support-desk/assets/stylesheets/support-desk.scss` (registered in `plugins/discourse-support-desk/plugin.rb`) and the client strings in `plugins/discourse-support-desk/config/locales/client.en.yml`
- [X] T067 [P] [US2] QUnit component tests for the ticket panel and timeline entries in `plugins/discourse-support-desk/test/javascripts/components/support-desk-ticket-panel-test.gjs` and `plugins/discourse-support-desk/test/javascripts/components/support-desk-timeline-entries-test.gjs`
- [X] T068 [US2] System spec with page objects for the agent flow (open ticket, reply, add note, change status and assignee, export) in `plugins/discourse-support-desk/spec/system/agent_works_ticket_spec.rb` and `plugins/discourse-support-desk/spec/system/page_objects/pages/support_desk_ticket.rb`

**Checkpoint**: User Stories 1 and 2 work together: a desk can receive mail and agents can work tickets in Discourse

---

## Phase 5: User Story 3 - A requester sees their tickets in the portal without a forum account (Priority: P2)

**Goal**: Sign-in by emailed link, ticket list, ticket page with public replies and attachments, reply, mark solved, JSON twins; no forum session; no shared caching; one not-found

**Independent Test**: quickstart.md scenario 3: request a link, follow and confirm it, see only own tickets, read `SD-1` without `NOTE-MARKER`, get byte-identical `404`s for `SD-2` and `SD-999`, remain logged out on the forum, reply and mark solved

### Tests for User Story 3 ⚠️

- [X] T069 [P] [US3] Session request spec (quickstart "session_spec"): same page and status for known and unknown addresses and no mail for unknown; `GET` of the link does not consume it; `POST` consumes once under two concurrent submissions; 30-minute expiry; cookie attributes of contracts/portal.md "Cookie"; no forum `current_user`, no `last_seen_at` update; sign out revokes; rate limits with `RateLimiter.enable`; CSRF enforced with `allow_forgery_protection` on, in `plugins/discourse-support-desk/spec/requests/discourse_support_desk/portal/session_spec.rb`
- [X] T070 [P] [US3] Isolation request spec (SC-005, spec FR-051, FR-053): with the logged-out cache middleware enabled and two portal sessions, each receives only its own data in HTML and JSON; `ANON_CACHE_DURATION` is never set; every response has `Cache-Control: no-store, private` and `Vary: Cookie`; all not-found cases of contracts/portal.md rule 3 are identical in status, body and headers; a removed participant with a valid session gets that `404`; a forum session alone gives no portal access, in `plugins/discourse-support-desk/spec/requests/discourse_support_desk/portal/isolation_spec.rb`
- [X] T071 [P] [US3] Request spec for the list, ticket page, reply, solve and attachments (30 per page newest first; included and never-included content per contracts/portal.md; HTML and JSON carry the same data; attachment authorisation order and headers; signed-out redirect versus JSON `401`; feature off `404`) in `plugins/discourse-support-desk/spec/requests/discourse_support_desk/portal/tickets_spec.rb` and `plugins/discourse-support-desk/spec/requests/discourse_support_desk/portal/attachments_spec.rb`
- [X] T072 [US3] Extend `plugins/discourse-support-desk/spec/integration/customer_output_leak_spec.rb` with every portal page and JSON response and the sign-in mail as registered outputs

### Implementation for User Story 3

- [X] T073 [P] [US3] Create the migration and model for sign-in links: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_portal_login_tokens.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/portal_login_token.rb`, per data-model.md `PortalLoginToken.user_id`, `PortalLoginToken.token_hash`, `PortalLoginToken.expires_at` and `PortalLoginToken.consumed_at` (creating a token invalidates the user's earlier unconsumed ones; consumption is one conditional `UPDATE`)
- [X] T074 [P] [US3] Create the migration and model for portal sessions: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_portal_sessions.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/portal_session.rb`, per data-model.md `PortalSession.user_id`, `PortalSession.token_hash`, `PortalSession.expires_at`, `PortalSession.revoked_at` and `PortalSession.last_used_at`
- [X] T075 [US3] Run `bin/rails db:migrate` and commit the two portal tables in `db/structure.sql`; add their fabricators to `plugins/discourse-support-desk/spec/fabricators/support_desk_fabricators.rb`
- [X] T076 [P] [US3] Implement `DiscourseSupportDesk::Portal::SessionStore` in `plugins/discourse-support-desk/lib/discourse_support_desk/portal/session_store.rb`: create, look up by the `_sd_portal` cookie's SHA-256 hash, revoke, and set or clear the cookie with the attributes of contracts/portal.md "Cookie"; lifetime from `support_desk_portal_session_days` bounded by data-model.md `PortalSession.expires_at`
- [X] T077 [P] [US3] Implement `DiscourseSupportDesk::Portal::Authorizer` in `plugins/discourse-support-desk/lib/discourse_support_desk/portal/authorizer.rb`: per request, from current rows only, whether the person is the requester or has a data-model.md `Participant.state` `active` row on an attached ticket; `can_reply?`, `can_solve?`, `can_remove_participants?`; never reads the forum `current_user`
- [X] T078 [P] [US3] Implement `DiscourseSupportDesk::Portal::HtmlRenderer` in `plugins/discourse-support-desk/lib/discourse_support_desk/portal/html_renderer.rb`: sanitised cooked HTML with upload URLs rewritten to the portal attachment address and mentions, quote avatars and forum links reduced to plain text or plain links (research R14, contracts/portal.md), with `plugins/discourse-support-desk/spec/lib/discourse_support_desk/portal/html_renderer_spec.rb`
- [X] T079 [US3] Implement the sign-in services in `plugins/discourse-support-desk/app/services/discourse_support_desk/portal/`: `request_login.rb` (always enqueues one job with the normalised address and returns the same result), `confirm_login.rb` (atomic consumption, session creation) and `sign_out.rb`; and the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_portal_login_link.rb` that does the eligibility lookup of contracts/portal.md "Signing in", the silent per-address limit, token creation and send
- [X] T080 [US3] Add `TicketMailer#portal_login` with views in `plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb` and `plugins/discourse-support-desk/app/views/discourse_support_desk/ticket_mailer/` (contracts/events.md "Portal sign-in")
- [X] T081 [US3] Implement the ticket services in `plugins/discourse-support-desk/app/services/discourse_support_desk/portal/`: `list_tickets.rb` (one indexed query over requester and active participant rows, 30 per page, newest first), `show_ticket.rb` (included content only), `reply.rb` (posts as the person with `PostCreator` under their guardian and applies the same status effects as a customer email reply; refused on Closed) and `download_attachment.rb` (authorisation order and delivery of research R14); solving calls `Tickets::Solve` with the customer actor and `via: portal`
- [X] T082 [P] [US3] Implement the portal serializers `ticket_list_item_serializer.rb`, `ticket_serializer.rb` and `reply_serializer.rb` in `plugins/discourse-support-desk/app/serializers/discourse_support_desk/portal/` producing exactly the "JSON shapes" of contracts/portal.md (customer-facing status labels; opaque attachment ids; `participants` only for the requester); they share no base class with the agent serializers
- [X] T083 [US3] Implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb`: inherits `::ApplicationController`, `requires_plugin`, skips `check_xhr`, `preload_json`, `redirect_to_login_if_required` and `redirect_to_profile_if_required`, takes identity only from `SessionStore`, sets the headers of contracts/portal.md rules 4 and 7 in an unconditional `after_action`, never calls `discourse_expires_in`, `immutable_for` or `expires_in`, renders the single not-found for HTML and JSON, applies the per-session page limit, and renders HTML and JSON from the same serialized object
- [X] T084 [US3] Implement `sessions_controller.rb`, `tickets_controller.rb`, `replies_controller.rb` and `attachments_controller.rb` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/` and the portal routes of contracts/portal.md "Signing in" and "Tickets" (each with a `.json` twin) in `plugins/discourse-support-desk/config/routes.rb`, with the rate limits of contracts/portal.md "Rate limits"
- [X] T085 [US3] Create the portal layout `plugins/discourse-support-desk/app/views/layouts/support_desk_portal.html.erb` (data-model.md `Desk.portal_title` as plain text and the `Desk.portal_logo_upload_id` image, sign-out button, no forum chrome, no preloaded forum data) and the pages sign-in, link-sent, confirm, unusable-link, list, ticket and not-found in `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/`, all strings translated, all forms carrying the CSRF token, working without JavaScript
- [X] T086 [P] [US3] Add the portal stylesheet `plugins/discourse-support-desk/assets/stylesheets/support-desk-portal.scss` (BEM, self-contained) and serve it to the portal layout only
- [X] T087 [US3] Extend `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/run_sla.rb` to purge expired sign-in links and expired or revoked sessions, and in `plugins/discourse-support-desk/plugin.rb` revoke a user's portal sessions and sign-in links when the user is deleted, anonymised, suspended or merged (data-model.md PortalSession)
- [X] T088 [US3] System spec for the portal flow without JavaScript-dependent steps (request link, confirm, list, ticket, reply, solve, sign out; forum home shows logged out) in `plugins/discourse-support-desk/spec/system/portal_spec.rb` with `plugins/discourse-support-desk/spec/system/page_objects/pages/support_desk_portal.rb`

**Checkpoint**: The portal works for requesters; isolation, session and leak specs are green

---

## Phase 6: User Story 4 - An agent works a ticket from their mailbox (Priority: P2)

**Goal**: Verified agent mail is posted as the agent with commands applied and stripped; unverified agent mail is held; commands from anyone else are plain text

**Independent Test**: quickstart.md scenario 4: a verified agent reply starting `#status pending` posts without that line and sets Pending; `#noet` keeps the body as a note and emails the agent; the same mail without `Authentication-Results` is held; a customer's `#status solved` is ordinary text

### Tests for User Story 4 ⚠️

- [X] T089 [P] [US4] Spec for the command parser (block detection, `# Heading` ends the block, ten-line limit, case and whitespace, each keyword's arguments, duplicates, unknown keyword) in `plugins/discourse-support-desk/spec/lib/discourse_support_desk/inbound/command_parser_spec.rb`
- [X] T090 [P] [US4] Add agent email fixtures (verified and unverified, reply-key and desk-address, each command, mixed valid and invalid, `#note`, substituted sender, `dmarc=fail`) to `plugins/discourse-support-desk/spec/fixtures/emails/` and extend `plugins/discourse-support-desk/spec/lib/discourse_support_desk/inbound/handler_spec.rb` with spec User Story 4 scenarios 1 to 6, asserting for unverified agent mail that no post, event or customer mail exists under the agent's name (SC-010) and that an ex-agent's mail is classed as customer mail
- [X] T091 [P] [US4] Request spec for held mail (list, release as reply or note posts as the releasing agent and never runs commands, discard `204`, outsiders `404`) in `plugins/discourse-support-desk/spec/requests/discourse_support_desk/held_emails_spec.rb`

### Implementation for User Story 4

- [X] T092 [P] [US4] Create the migration and model for held mail: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_held_emails.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/held_email.rb`, per data-model.md `HeldEmail.desk_id`, `HeldEmail.ticket_id`, `HeldEmail.incoming_email_id`, `HeldEmail.claimed_user_id`, `HeldEmail.reason`, `HeldEmail.state`, `HeldEmail.resolved_by_id` and `HeldEmail.resolved_at`; then run `bin/rails db:migrate`, commit the table in `db/structure.sql` and add its fabricator to `plugins/discourse-support-desk/spec/fabricators/support_desk_fabricators.rb`
- [X] T093 [P] [US4] Implement `DiscourseSupportDesk::Inbound::CommandParser` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/command_parser.rb` per contracts/email-commands.md "Grammar": returns the parsed lines (valid or not understood, with the original text) and the body with the whole block removed
- [X] T094 [US4] Implement `DiscourseSupportDesk::Inbound::CommandRunner` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/command_runner.rb` per contracts/email-commands.md "Processing": applies valid commands in order as the agent through `Tickets::Update` / `Tickets::Solve` with `via: email`, resolves `#assign me` and `#assign @username` against current agents and leads, treats `#macro` as not understood until Story 5 wires it, and returns the disposition of the remaining text (public reply, internal note, nothing) plus the lines not understood
- [X] T095 [US4] Add the verified-agent path to `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb`: in `before_create_post` parse and run commands, replace `options[:raw]` with the stripped text and return `:continue` for a public reply, or create a Note (`via` email) and return `:handled` for `#note`, any not-understood line, an empty remainder, or a Closed ticket (with a notice); never add the agent as a participant; subject references resolve for agents as parties; applies to both the desk-address and reply-key paths (research R3)
- [X] T096 [US4] Add the unverified-agent path to `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb`: create a HeldEmail with the matching data-model.md `HeldEmail.reason`, link the incoming email, return `:handled`; no post, no command, nothing to customers; intervene before core's `:fail` rejection only when the From address resolves to a desk agent or lead (research R3)
- [X] T097 [P] [US4] Add `TicketMailer#command_feedback` and `TicketMailer#mail_held` with views in `plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb` and `plugins/discourse-support-desk/app/views/discourse_support_desk/ticket_mailer/` (contracts/events.md); send the held notice only for a `:gray` verdict and at most once per hour per address (contracts/email-commands.md "Outgoing mail produced by inbound mail"); cover both in `plugins/discourse-support-desk/spec/mailers/discourse_support_desk/ticket_mailer_spec.rb`
- [X] T098 [P] [US4] Implement `DiscourseSupportDesk::HeldEmails::Release` and `DiscourseSupportDesk::HeldEmails::Discard` in `plugins/discourse-support-desk/app/services/discourse_support_desk/held_emails/release.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/held_emails/discard.rb` (release posts the body as a reply or a note by the releasing agent on the held ticket or the given reference; commands are shown and never executed; sets data-model.md `HeldEmail.state`, `HeldEmail.resolved_by_id` and `HeldEmail.resolved_at`)
- [X] T099 [US4] Implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/held_emails_controller.rb`, `plugins/discourse-support-desk/app/serializers/discourse_support_desk/held_email_serializer.rb` and the three held-mail routes of contracts/agent-api.md "Desks" in `plugins/discourse-support-desk/config/routes.rb`; include a ticket's held mail in the agent ticket payload
- [X] T100 [US4] Add the held-mail page `/support-desk/:desk_slug/held` (list, release as reply or note, discard) in `plugins/discourse-support-desk/assets/javascripts/discourse/routes/` and `plugins/discourse-support-desk/assets/javascripts/discourse/templates/`, the held-mail section of `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-panel.gjs`, and strings in `plugins/discourse-support-desk/config/locales/client.en.yml` and `plugins/discourse-support-desk/config/locales/server.en.yml`
- [X] T101 [US4] Extend `plugins/discourse-support-desk/spec/integration/customer_output_leak_spec.rb`: a `#note` mail and a mail with a not-understood command produce no customer mail and no portal content

**Checkpoint**: Agents can work by email on sites with sender verification configured; forged agent mail is held

---

## Phase 7: User Story 5 - An agent applies a macro that replies and acts (Priority: P2)

**Goal**: A shared macro library; one engine behind the composer, `#macro`, the API and SLA rules; group grants limited to admin-chosen groups

**Independent Test**: quickstart.md scenario 5: create "Grant beta", apply it by all four paths on equivalent tickets and compare state and timeline; remove the group from the grantable list and see the action skipped with a notice

### Tests for User Story 5 ⚠️

- [X] T102 [P] [US5] Parametrised spec for `Macros::Apply` (SC-008, spec FR-028 to FR-032): the same macro applied with `via` web, email, api and sla yields identical status, priority, tags, assignee, notes and group membership; each writes `macro_applied` with actor and `via`; group grant is in the group's history; a no-longer-grantable group and a departed assignee are skipped with notices while the rest run; a non-agent actor and a macro of another desk are refused; empty reply text sends nothing; placeholder values are escaped plain text, in `plugins/discourse-support-desk/spec/services/discourse_support_desk/macros/apply_spec.rb`
- [X] T103 [P] [US5] Request spec for macros, preview, application, grantable groups and SLA rules (roles per contracts/agent-api.md; `422` for a group outside the grantable list; `422` on deleting a macro used by a rule; `updated_by` shown; a macro still works after its author leaves the agent group) in `plugins/discourse-support-desk/spec/requests/discourse_support_desk/macros_spec.rb` and `plugins/discourse-support-desk/spec/requests/discourse_support_desk/sla_rules_spec.rb`
- [X] T104 [P] [US5] API key scope spec: a `support_desk` `read` key can only call the `GET` endpoints except the transcript; a `write` key the rest; a key never adds authority beyond its user's desks (spec FR-061) in `plugins/discourse-support-desk/spec/requests/discourse_support_desk/api_scopes_spec.rb`
- [X] T105 [P] [US5] Extend `plugins/discourse-support-desk/spec/jobs/scheduled/discourse_support_desk/run_sla_spec.rb`: a rule fires once per stay in a status even when two runs overlap, is recorded as performed by the system, and a ticket Pending for the rule's period is handled on the next run (spec User Story 9 scenario 5)

### Implementation for User Story 5

- [X] T106 [P] [US5] Create the migration and model for macros: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_macros.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/macro.rb`, per data-model.md `Macro.desk_id`, `Macro.name`, `Macro.reply_raw`, `Macro.actions`, `Macro.created_by_id` and `Macro.updated_by_id`, with the unique index and the refusal to delete a macro used by an SLA rule
- [X] T107 [P] [US5] Create the migrations and models for SLA rules and their runs: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_sla_rules.rb`, `plugins/discourse-support-desk/db/migrate/*_create_support_desk_sla_rule_runs.rb`, `plugins/discourse-support-desk/app/models/discourse_support_desk/sla_rule.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/sla_rule_run.rb`, per data-model.md `SlaRule.desk_id`, `SlaRule.status`, `SlaRule.after_days`, `SlaRule.macro_id`, `SlaRule.enabled`, `SlaRule.position`, `SlaRuleRun.sla_rule_id`, `SlaRuleRun.ticket_id` and `SlaRuleRun.status_changed_at`
- [X] T108 [US5] Run `bin/rails db:migrate`, commit the three tables in `db/structure.sql` and add fabricators to `plugins/discourse-support-desk/spec/fabricators/support_desk_fabricators.rb`
- [X] T109 [P] [US5] Implement `DiscourseSupportDesk::Macros::PlaceholderRenderer` in `plugins/discourse-support-desk/lib/discourse_support_desk/macros/placeholder_renderer.rb` (the four placeholders of data-model.md `Macro.reply_raw`, values Markdown-escaped as plain text, unknown placeholders left as written) with `plugins/discourse-support-desk/spec/lib/discourse_support_desk/macros/placeholder_renderer_spec.rb`
- [X] T110 [US5] Implement `DiscourseSupportDesk::Macros::ActionRunner` in `plugins/discourse-support-desk/lib/discourse_support_desk/macros/action_runner.rb`: runs data-model.md `Macro.actions` in order with the per-action rules of research R10 (status and priority through the ticket services; tags through `DiscourseTagging`; assign only to a current agent or lead; `add_requester_to_group` only when the group is still a GrantableGroup, using `Group#add`, `GroupActionLogger#log_add_user_to_group` and a `group_granted` Event; `add_note` through `Notes::Create` with `via` macro); a refused action is skipped with a `macro_action_skipped` notice and returned in the skipped list
- [X] T111 [US5] Implement `DiscourseSupportDesk::Macros::Apply` in `plugins/discourse-support-desk/app/services/discourse_support_desk/macros/apply.rb` as the only code that runs a macro, called with `(ticket, macro, actor, via)`: re-checks at application time that the actor is a current agent, lead or admin of the ticket's desk (skipped for the system actor with its rule) and that macro and ticket share a desk; posts the rendered reply as the actor when data-model.md `Macro.reply_raw` is present; runs the actions; writes one `macro_applied` Event with the skipped actions
- [X] T112 [P] [US5] Implement `Macros::Create`, `Macros::Update`, `Macros::Destroy` and `Macros::Preview` in `plugins/discourse-support-desk/app/services/discourse_support_desk/macros/` with a contract validating data-model.md `Macro.name` and each action shape in the data-model.md Macro "Action shapes" table at save time (including data-model.md `GrantableGroup.group_id` membership for `add_requester_to_group`); `Update` sets data-model.md `Macro.updated_by_id`; `Preview` returns the rendered reply and the actions that would be skipped
- [X] T113 [US5] Implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/macros_controller.rb` (library, create, update, destroy, grantable groups), `plugins/discourse-support-desk/app/controllers/discourse_support_desk/macro_applications_controller.rb` (apply `201` with skipped actions; preview), `plugins/discourse-support-desk/app/serializers/discourse_support_desk/macro_serializer.rb` and the routes of contracts/agent-api.md "Macros and SLA rules" in `plugins/discourse-support-desk/config/routes.rb`
- [X] T114 [US5] Wire `#macro <name>` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/command_runner.rb` to `Macros::Apply` with `via: email` (exact name, case-insensitive; missing or ambiguous is not understood) and extend `plugins/discourse-support-desk/spec/lib/discourse_support_desk/inbound/handler_spec.rb` for it
- [X] T115 [P] [US5] Implement `SlaRules::Create`, `SlaRules::Update` and `SlaRules::Destroy` in `plugins/discourse-support-desk/app/services/discourse_support_desk/sla_rules/` (lead policy; data-model.md `SlaRule.status`, `SlaRule.after_days`, `SlaRule.macro_id` same desk, `SlaRule.position`) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/sla_rules_controller.rb` with `plugins/discourse-support-desk/app/serializers/discourse_support_desk/sla_rule_serializer.rb`
- [X] T116 [US5] Implement `DiscourseSupportDesk::Sla::RuleEvaluator` in `plugins/discourse-support-desk/lib/discourse_support_desk/sla/rule_evaluator.rb` and call it from `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/run_sla.rb`: for each enabled rule in data-model.md `SlaRule.position` order, find attached tickets in the watched status since at least `SlaRule.after_days`, insert the SlaRuleRun row first (its unique index makes the firing idempotent), then call `Macros::Apply` with the system actor and `via: sla`, and write an `sla_rule_applied` Event
- [X] T117 [US5] Register the API key scopes `read` and `write` with `add_api_key_scope(:support_desk, …)` in `plugins/discourse-support-desk/plugin.rb`, mapped to the actions listed in contracts/agent-api.md "API key scopes" (admin endpoints excluded), with scope names and descriptions in `plugins/discourse-support-desk/config/locales/client.en.yml`
- [X] T118 [P] [US5] Build the macro library page `/support-desk/:desk_slug/macros` (list with last editor; FormKit editor for name, reply text and an ordered action list whose group picker loads only `grantable-groups.json`) in `plugins/discourse-support-desk/assets/javascripts/discourse/routes/`, `plugins/discourse-support-desk/assets/javascripts/discourse/templates/` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-macro-form.gjs`
- [X] T119 [US5] Add the composer option "Apply macro" in `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk-composer.js` opening `plugins/discourse-support-desk/assets/javascripts/discourse/components/modal/support-desk-apply-macro.gjs` (macro picker, server-rendered preview, apply through the same endpoint; the rendered reply is not editable, research R10), and show `macro_applied` events with their trigger in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-timeline-entries.gjs`
- [X] T120 [P] [US5] QUnit tests for the macro form (picker offers only grantable groups; action ordering) and the apply-macro modal in `plugins/discourse-support-desk/test/javascripts/components/support-desk-macro-form-test.gjs` and `plugins/discourse-support-desk/test/javascripts/components/support-desk-apply-macro-test.gjs`

**Checkpoint**: Macros behave identically on all four paths; SLA rules run within 10 minutes

---

## Phase 8: User Story 6 - A customer loops in a colleague (Priority: P3)

**Goal**: CC'd addresses become participants (automatically for verified mail, pending otherwise), get one catch-up email, see the ticket in the portal, and can be removed

**Independent Test**: quickstart.md scenario 6: a verified requester reply CCs Sam, who becomes active and gets exactly one catch-up email without note text; an unverified reply CCs Eve, who is pending until approved; the requester removes Sam in the portal and Sam's next request is the common `404`

### Tests for User Story 6 ⚠️

- [X] T121 [P] [US6] Spec for the participant proposer and services (candidates and exclusions of contracts/email-commands.md "Participants proposed by mail"; staged-user cap with a notice; class 2 and 4 add as active, class 5 as pending; exactly one welcome under repeated CCs; removed participants are not re-added by a later CC; the `topic_allowed_users` invariant in every transition; events on the timeline) in `plugins/discourse-support-desk/spec/lib/discourse_support_desk/inbound/participant_proposer_spec.rb` and `plugins/discourse-support-desk/spec/services/discourse_support_desk/participants/`
- [X] T122 [P] [US6] Request specs for agent participant endpoints and the portal removal (`POST`/`PUT` per contracts/agent-api.md; portal `DELETE` requester only; a participant cannot remove) in `plugins/discourse-support-desk/spec/requests/discourse_support_desk/participants_spec.rb` and `plugins/discourse-support-desk/spec/requests/discourse_support_desk/portal/participants_spec.rb`
- [X] T123 [US6] Extend `plugins/discourse-support-desk/spec/integration/customer_output_leak_spec.rb` with the "you've been added" mail, and assert that pending and removed participants receive no mail of any kind and that an auto-reply to the mail triggers nothing

### Implementation for User Story 6

- [X] T124 [P] [US6] Implement `Participants::Propose`, `Participants::Add`, `Participants::Approve` and `Participants::Remove` in `plugins/discourse-support-desk/app/services/discourse_support_desk/participants/`, following the data-model.md Participant transition table and setting data-model.md `Participant.state`, `Participant.source`, `Participant.proposed_by_id`, `Participant.incoming_email_id`, `Participant.approved_by_id`, `Participant.removed_by_id`, `Participant.added_at` and `Participant.removed_at`; the `topic_allowed_users` row is created or deleted in the same transaction as the state change; each change writes its Event and fires `:support_desk_ticket_updated`
- [X] T125 [US6] Implement `DiscourseSupportDesk::Inbound::ParticipantProposer` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/participant_proposer.rb` and call it from `after_create_post` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb` for the opening email and for later mail from the requester, an active participant or a verified agent, using the context's `other_addresses` and `find_or_stage_user` (which enforces data-model.md Participant's `maximum_staged_users_per_email` cap) and writing one notice for addresses dropped at the cap
- [X] T126 [US6] Add `TicketMailer#added` with views in `plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb` and `plugins/discourse-support-desk/app/views/discourse_support_desk/ticket_mailer/` (public replies from `Transcript.for_customer`, oldest first; attachments as portal links; link to the portal sign-in page with no credential; contracts/events.md "You've been added"), sent when a participant becomes active, guarded by a conditional update of data-model.md `Participant.welcomed_at` so it is sent exactly once, and rate-limited per proposing sender by `support_desk_added_emails_per_sender_per_hour`
- [X] T127 [US6] Implement `plugins/discourse-support-desk/app/controllers/discourse_support_desk/participants_controller.rb` (add by email as active with `source` agent; approve; reject or remove) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/participants_controller.rb` (`DELETE`, requester only), with routes in `plugins/discourse-support-desk/config/routes.rb`
- [X] T128 [US6] Add participants, pending approvals and removal to `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-panel.gjs`, and the participant list with remove buttons (requester only) to `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/ticket.html.erb`

**Checkpoint**: Participants work end to end, with pending approval for unverified mail

---

## Phase 9: User Story 7 - Solving a ticket closes the loop with the customer (Priority: P3)

**Goal**: Solved email with the customer transcript and rating links; reopen within the window; a later reply opens a linked ticket; auto-close

**Independent Test**: quickstart.md scenario 7: solve a ticket with a note; the PDF attached to the solved email has no `NOTE-MARKER` while the agent export has it; rate through link plus button; reply within the window reopens; reply after Closed opens a linked ticket and the old rating link stops working

### Tests for User Story 7 ⚠️

- [X] T129 [P] [US7] Mailer spec for the solved mail: one per requester and active participant per entry into Solved by each of the four routes (agent, email command, macro, portal); subject per contracts/events.md; attachment named `SD-N-transcript.pdf`; delivered MIME structure after `Email::Sender` (research R7); the extracted PDF text has public replies only, in `plugins/discourse-support-desk/spec/mailers/discourse_support_desk/solved_mail_spec.rb`
- [X] T130 [P] [US7] Extend `plugins/discourse-support-desk/spec/lib/discourse_support_desk/transcript_spec.rb` (customer selection excludes notes, notices, auto-reply records, whispers, small actions, hidden and deleted posts; both audiences use the same renderer class) and `plugins/discourse-support-desk/spec/integration/customer_output_leak_spec.rb` (solved mail body and attached PDF text)
- [X] T131 [P] [US7] Request spec for ratings (`GET` records nothing; `POST` records or replaces; token is single-purpose and shows only the reference; refused once Closed; comment length; rate limit) in `plugins/discourse-support-desk/spec/requests/discourse_support_desk/portal/ratings_spec.rb`
- [X] T132 [P] [US7] Extend `plugins/discourse-support-desk/spec/lib/discourse_support_desk/inbound/handler_spec.rb` and `plugins/discourse-support-desk/spec/jobs/scheduled/discourse_support_desk/run_sla_spec.rb`: customer reply to Solved inside the window reopens; after the window or to Closed opens a new ticket with the link; an auto-reply does neither; Solved becomes Closed after the auto-close period without a customer reply

### Implementation for User Story 7

- [X] T133 [US7] Create the migration and model for ratings: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_ratings.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/rating.rb`, per data-model.md `Rating.ticket_id`, `Rating.user_id`, `Rating.token_hash`, `Rating.score`, `Rating.comment`, `Rating.agent_id` and `Rating.rated_at`; run `bin/rails db:migrate`, commit the table in `db/structure.sql` and add its fabricator to `plugins/discourse-support-desk/spec/fabricators/support_desk_fabricators.rb`
- [X] T134 [US7] Add `TicketMailer#solved` with views in `plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb` and `plugins/discourse-support-desk/app/views/discourse_support_desk/ticket_mailer/`: short text, Good and Bad links to `/support/rate/:token?score=`, and `attachments["#{reference}-transcript.pdf"]` rendered from `Transcript.for_customer` only (the mailer has no way to select the agent audience)
- [X] T135 [US7] On `:support_desk_ticket_solved` in `plugins/discourse-support-desk/plugin.rb`, for the requester and each active participant create or refresh the Rating row (fresh data-model.md `Rating.token_hash`, data-model.md `Rating.agent_id` from the assignee) and enqueue one solved mail per recipient per entry into Solved (data-model.md "Status transitions"); revoke rating tokens for removed users
- [X] T136 [P] [US7] Implement `DiscourseSupportDesk::Ratings::Record` in `plugins/discourse-support-desk/app/services/discourse_support_desk/ratings/record.rb` (token lookup by hash; refused when the ticket is Closed; sets data-model.md `Rating.score`, `Rating.comment` and `Rating.rated_at`; writes a `rating_recorded` Event) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/ratings_controller.rb` with the pages `rate` and `rated` in `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/` and routes per contracts/portal.md "Satisfaction rating"
- [X] T137 [US7] Implement `DiscourseSupportDesk::Tickets::Reopen` in `plugins/discourse-support-desk/app/services/discourse_support_desk/tickets/reopen.rb` and extend `resolve_reply_target` and `after_create_post` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb` with the status table of contracts/email-commands.md "Finding the ticket": Solved within data-model.md `Desk.reopen_window_days` reopens; Solved after the window, Closed, or detached returns `:new_topic` and creates the ticket with data-model.md `Ticket.previous_ticket_id`; the portal reply service follows the same rule for Solved and refuses Closed
- [X] T138 [US7] Extend `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/run_sla.rb` to close Solved tickets whose data-model.md `Ticket.solved_at` is older than data-model.md `Desk.auto_close_days` with no later data-model.md `Ticket.last_customer_reply_at`, through `Tickets::Close` with the system actor
- [X] T139 [P] [US7] Show the rating and the previous and following ticket links in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-panel.gjs` and add `rating` and `previous_reference` to `plugins/discourse-support-desk/app/serializers/discourse_support_desk/ticket_serializer.rb`

**Checkpoint**: The ticket lifecycle is complete from New to Closed

---

## Phase 10: User Story 8 - A customer shares a large file by link (Priority: P3)

**Goal**: Links on trusted hosts in customer mail are fetched and attached to that reply under host, hop, size and volume limits; internal hosts need site-admin approval and yield agent-only files

**Independent Test**: quickstart.md scenario 8: a trusted link is fetched and shown on the reply while an unlisted one is untouched; a redirect to a private address is refused with a notice and two retries; agent mail fetches nothing; eight links yield five fetches and a notice

### Tests for User Story 8 ⚠️

- [X] T140 [P] [US8] Core spec for `FileHelper.download(total_timeout:)` (a trickling response past the limit returns `nil`; default path unchanged) in `spec/lib/file_helper_spec.rb`; confirm it fails
- [X] T141 [P] [US8] Job spec (quickstart "fetch_linked_file_spec") with stubbed DNS and HTTP: exact host match only, `https` and default port only; every hop checked; a hop to a private address refused with the "site admin must allow" notice; a hop through a host on `allowed_internal_hosts` that is also trusted yields an agent-only file; size limit; disallowed extension; retries at 5 and 30 minutes then stop, with a notice per failure; once per reply per link, in `plugins/discourse-support-desk/spec/jobs/regular/discourse_support_desk/fetch_linked_file_spec.rb`
- [X] T142 [P] [US8] Specs for the link extractor, fetch policy and limits (per email, per sender per day, per desk per day, by count and by volume; excess listed in one notice; never for class 1, 2 or 3 mail) in `plugins/discourse-support-desk/spec/lib/discourse_support_desk/linked_files/`
- [X] T143 [US8] Extend `plugins/discourse-support-desk/spec/requests/discourse_support_desk/portal/attachments_spec.rb` and `plugins/discourse-support-desk/spec/integration/customer_output_leak_spec.rb`: a linked file with `customer_visible` false shows as received with no URL in page, JSON and mail and cannot be downloaded through the portal; agents can download it

### Implementation for User Story 8

- [X] T144 [US8] ⚠ needs agreement (core maintainers, research confirmation #2): add the optional `total_timeout:` keyword to `FileHelper.download` in `lib/file_helper.rb`, passed through to `FinalDestination`, per contracts/core-extension-points.md section 2
- [X] T145 [US8] Create the migration and model for linked files: `plugins/discourse-support-desk/db/migrate/*_create_support_desk_linked_files.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/linked_file.rb`, per data-model.md `LinkedFile.ticket_id`, `LinkedFile.post_id`, `LinkedFile.user_id`, `LinkedFile.url`, `LinkedFile.host`, `LinkedFile.state`, `LinkedFile.attempts`, `LinkedFile.failure_reason`, `LinkedFile.hops`, `LinkedFile.upload_id`, `LinkedFile.filesize`, `LinkedFile.customer_visible` and `LinkedFile.fetched_at`; run `bin/rails db:migrate`, commit the table in `db/structure.sql` and add its fabricator to `plugins/discourse-support-desk/spec/fabricators/support_desk_fabricators.rb`
- [X] T146 [P] [US8] Implement `DiscourseSupportDesk::LinkedFiles::LinkExtractor` in `plugins/discourse-support-desk/lib/discourse_support_desk/linked_files/link_extractor.rb` (links in the posted body whose scheme is `https`, port default and host exactly equal, case-insensitively, to an entry of data-model.md `Desk.trusted_file_hosts`; de-duplicated per reply)
- [X] T147 [P] [US8] Implement `DiscourseSupportDesk::LinkedFiles::FetchPolicy` in `plugins/discourse-support-desk/lib/discourse_support_desk/linked_files/fetch_policy.rb` for use with `FinalDestination.with_url_policy` (research R15): records every hop into data-model.md `LinkedFile.hops`, requires `https`, refuses a hop whose host is on `SiteSetting.allowed_internal_hosts` unless it is also on the desk's trusted list, and reports whether any hop touched an internal allow-listed host
- [X] T148 [P] [US8] Implement `DiscourseSupportDesk::LinkedFiles::Limits` in `plugins/discourse-support-desk/lib/discourse_support_desk/linked_files/limits.rb` from the six `support_desk_linked_file*` settings, counting LinkedFile rows by sender and by desk over the last day
- [X] T149 [US8] Implement the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/fetch_linked_file.rb` (Sidekiq retry off): download with `FileHelper.download` inside `with_url_policy`, `max_file_size` from `support_desk_linked_file_max_size_mb`, `total_timeout` from `support_desk_linked_file_total_timeout_seconds`; create the upload with extension validation on and an `UploadReference` targeting the LinkedFile; set data-model.md `LinkedFile.state`, `LinkedFile.attempts`, `LinkedFile.failure_reason`, `LinkedFile.upload_id`, `LinkedFile.filesize`, `LinkedFile.fetched_at`, and `LinkedFile.customer_visible` true only when no hop touched an internal allow-listed host; on failure write a `file_fetch_failed` or `internal_host_not_allowed` notice with URL and reason and re-enqueue with `Jobs.enqueue_in` at 5 then 30 minutes. First settle the open check in research R15: which `UploadCreator` option substitutes the plugin's size limit while keeping extension validation; if none exists, cap at the site attachment limit, say so in the desk settings help text and record in the PR that spec FR-036's 250 MB is not met on default settings
- [X] T150 [US8] Enqueue fetches from `after_create_post` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/handler.rb` for class 4 and 5 mail only: create a `queued` LinkedFile per extracted link within `Limits`, mark the rest `skipped_limit` and list them in one `file_fetch_limit` notice
- [X] T151 [US8] Implement `GET /support-desk/tickets/:reference/linked-files/:id` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/linked_files_controller.rb` (agent only; attachment disposition, `nosniff`, sandbox CSP), add `plugins/discourse-support-desk/app/serializers/discourse_support_desk/linked_file_serializer.rb` to the agent ticket payload, and add linked-file entries to `plugins/discourse-support-desk/app/serializers/discourse_support_desk/portal/reply_serializer.rb` and to `plugins/discourse-support-desk/app/services/discourse_support_desk/portal/download_attachment.rb` (a URL and a download only when data-model.md `LinkedFile.customer_visible`)
- [X] T152 [US8] Show linked files with state and download on the reply and in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-panel.gjs`, and "file received" entries in `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/ticket.html.erb`

**Checkpoint**: Linked files are fetched safely; no fetch reaches an internal address without site-admin approval

---

## Phase 11: User Story 9 - Admins and leads set up and run the desk (Priority: P3)

**Goal**: Lead-managed desk settings with audit, bulk conversion of the inbox, dashboards, and lifecycle triggers for the site's automation tools

**Independent Test**: quickstart.md scenario 9: an agent's settings change is `403`; a lead cannot change groups or a used prefix; a lead's change appears with old and new values for admins; bulk conversion numbers conversations in creation order; the lead sees desk-wide figures and an agent only their own satisfaction

### Tests for User Story 9 ⚠️

- [X] T153 [P] [US9] Service and request specs for desk settings (lead only; `group_id`, `lead_group_id` and `grantable_group_ids` rejected with `403` whoever sends them; prefix refused once the desk has tickets; trusted host entry rules; each change writes a desk-level Event and a `support_desk_setting_changed` staff action log entry with old and new values; admin audit endpoint) in `plugins/discourse-support-desk/spec/services/discourse_support_desk/desks/update_spec.rb` and `plugins/discourse-support-desk/spec/requests/discourse_support_desk/desks_spec.rb`
- [X] T154 [P] [US9] Spec for bulk conversion (only private messages allowed to the desk's agent group; numbered in order of topic creation; already converted topics skipped; safe to re-run; no message outside the inbox touched; no acknowledgement or other customer mail sent) in `plugins/discourse-support-desk/spec/services/discourse_support_desk/desks/convert_inbox_spec.rb`
- [X] T155 [P] [US9] Request spec for the dashboard (lead: tickets per status, SLA breaches, first-response time, satisfaction by agent for their desk only; plain agent: own satisfaction only) in `plugins/discourse-support-desk/spec/requests/discourse_support_desk/dashboards_spec.rb`

### Implementation for User Story 9

- [X] T156 [US9] Implement `DiscourseSupportDesk::Desks::Update` in `plugins/discourse-support-desk/app/services/discourse_support_desk/desks/update.rb`: lead policy; contract validated against data-model.md `Desk.prefix` (immutable once data-model.md `Desk.last_ticket_number` is above zero), `Desk.trusted_file_hosts`, `Desk.sla_targets`, `Desk.auto_close_days`, `Desk.reopen_window_days`, `Desk.portal_title` and `Desk.portal_logo_upload_id`; one `desk_setting_changed` Event and one `StaffActionLogger#log_custom` entry per changed setting with old and new values; and `PUT /support-desk/desks/:desk.json` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/desks_controller.rb`
- [X] T157 [P] [US9] Implement `GET /admin/plugins/discourse-support-desk/desks/:id/audit.json` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/desks_controller.rb` and show the audit list and the lead-group and grantable-group edit form on the admin desk page in `plugins/discourse-support-desk/admin/assets/javascripts/discourse/`
- [X] T158 [P] [US9] Implement `DiscourseSupportDesk::Desks::ConvertInbox` in `plugins/discourse-support-desk/app/services/discourse_support_desk/desks/convert_inbox.rb` (lead policy; enqueues) and the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/convert_inbox.rb` (`find_each` over the group's unconverted private-message topics ordered by creation; `Tickets::Create` with the topic's first poster as requester and a flag that suppresses the acknowledgement; search reindex; progress over MessageBus to the desk's leads), with `POST /support-desk/desks/:desk/conversions.json` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/desks_controller.rb`
- [X] T159 [P] [US9] Implement the dashboard query in `plugins/discourse-support-desk/app/services/discourse_support_desk/dashboards/show.rb` (grouped SQL over tickets and ratings for one desk; satisfaction by data-model.md `Rating.agent_id`; scope reduced to the caller's own ratings for non-leads) and `GET /support-desk/desks/:desk/dashboard.json` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/dashboards_controller.rb`
- [X] T160 [US9] Build the lead pages `/support-desk/:desk_slug/settings` (FormKit: SLA targets per priority, SLA rules, trusted file hosts, auto-close and reopen periods, portal title and logo, prefix disabled once tickets exist, bulk conversion with progress, the sender-verification prerequisite notice) and `/support-desk/:desk_slug/dashboard` in `plugins/discourse-support-desk/assets/javascripts/discourse/routes/`, `plugins/discourse-support-desk/assets/javascripts/discourse/templates/` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/`, with strings in `plugins/discourse-support-desk/config/locales/client.en.yml`
- [X] T161 [P] [US9] Register automation triggerables for the four lifecycle events, with the placeholders and desk field of contracts/events.md "Automation tools", only when the automation plugin is loaded, in `plugins/discourse-support-desk/lib/discourse_support_desk/automation_triggers.rb` required from `plugins/discourse-support-desk/plugin.rb`
- [X] T162 [P] [US9] Add the four workflow trigger nodes with output contracts under `plugins/discourse-support-desk/lib/discourse_workflows/nodes/`, registered only when the workflows plugin is present, following `.skills/discourse-workflow-nodes`, with node specs in `plugins/discourse-support-desk/spec/lib/discourse_workflows/nodes/`
- [X] T163 [US9] System spec for the lead flow (change a setting, see it in the admin audit, run a conversion, open the dashboard; agent refused) in `plugins/discourse-support-desk/spec/system/lead_manages_desk_spec.rb`

**Checkpoint**: All nine user stories are functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Guarantees that span stories, the items data-model.md left to this step, and final validation

- [X] T164 Handle removal of a ticket's requester (data-model.md "Data retention and removal", decided here, see Decisions): on user destroy in `plugins/discourse-support-desk/plugin.rb`, before the user row goes, detach each of their tickets through `Tickets::Detach`, set data-model.md `Ticket.requester_id` to the system user so the row and its number persist, delete their Participant, Rating, PortalSession and PortalLoginToken rows, and null data-model.md `Ticket.assignee_id` where it was them; on anonymisation keep tickets as they are and only revoke sessions and tokens; cover both in `plugins/discourse-support-desk/spec/integration/user_removal_spec.rb`
- [X] T165 [P] Add `plugins/discourse-support-desk/spec/integration/feature_off_spec.rb` (quickstart.md scenario 10): with `support_desk_enabled` off every `/support`, `/support-desk` and admin route is `404`, mail to the desk address creates an ordinary group inbox conversation with no acknowledgement, the scheduled job does nothing, and data remains
- [X] T166 [P] Add `plugins/discourse-support-desk/spec/integration/permissions_matrix_spec.rb` walking spec FR-060's table across requester, participant, agent, lead, admin and outsider for every route family (pages, JSON, API key, email)
- [X] T167 Review `plugins/discourse-support-desk/spec/integration/customer_output_leak_spec.rb` against the full list in contracts/events.md "Never mailed to customers" and contracts/portal.md "never contains", adding any customer output a story introduced without registering it
- [X] T168 [P] Check N+1 queries and index use on the portal list and ticket page and the agent ticket list (`includes`/`preload`, `explain`) and add query-count assertions to `plugins/discourse-support-desk/spec/requests/discourse_support_desk/portal/tickets_spec.rb` and `plugins/discourse-support-desk/spec/requests/discourse_support_desk/tickets_spec.rb` (SC-003)
- [X] T169 [P] Write `plugins/discourse-support-desk/README.md`: set-up, the `email_in_authserv_id` prerequisite for agents working by email, internal file hosts needing `allowed_internal_hosts`, the PDF glyph limitation (research R12), and where the design lives (`specs/001-support-desk/`)
- [ ] T170 Run every manual scenario and the SC-003 load check in `specs/001-support-desk/quickstart.md` against a development site, correct any command or path in that file that differs from what was built, and record the number of portal requests answered as signed-out under load (plan.md Open Items 4)
- [X] T171 Run `bin/rspec plugins/discourse-support-desk/spec spec/lib/email/receiver_spec.rb spec/lib/file_helper_spec.rb`, `bin/qunit plugins/discourse-support-desk/test/javascripts` and `pnpm lint:types`, then `bin/lint --fix --recent` once, and fix what they report
- [ ] T172 Before any merge, take the confirmation list (spec.md "Assumptions", research.md "Decisions needing confirmation", and "Decisions made while generating tasks" below) to the people named there and record each answer in `specs/001-support-desk/research.md`; tasks marked ⚠ stay unmerged until agreed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **User Stories (Phases 3 to 11)**: all depend on Foundational; see the story graph below
- **Polish (Phase 12)**: depends on the stories being delivered

### User Story Dependencies

```text
Foundational
   └── US1 (P1) ticket from mail, threading
         ├── US2 (P1) agent view, notes, status services, transcript renderer
         │     ├── US3 (P2) portal            (uses Tickets::Solve from US2)
         │     ├── US4 (P2) agent by email    (uses Tickets::Update, Notes::Create)
         │     │     └── US5 (P2) macros      (wires #macro into US4's runner; needs US2)
         │     ├── US7 (P3) solved email      (uses the renderer; rating pages sit in US3's portal)
         │     └── US9 (P3) settings, conversion, dashboard (dashboard reads US7 ratings; SLA rules UI needs US5)
         ├── US6 (P3) participants           (portal removal needs US3; agent CC needs US4)
         └── US8 (P3) linked files           (portal display needs US3; agent panel needs US2)
```

- **US1**: needs only Foundational. It is the MVP.
- **US2**: needs US1 (tickets must exist).
- **US3**: needs US1; mark-solved needs US2's `Tickets::Solve`. The rest of the portal can be built in parallel with US2.
- **US4**: needs US1 and US2.
- **US5**: needs US2; its `#macro` task needs US4; its other three paths do not.
- **US6**: needs US1; its portal task needs US3 and its panel task needs US2.
- **US7**: needs US2 and US3 (rating pages use the portal base controller).
- **US8**: needs US1; display tasks need US2 and US3.
- **US9**: needs US2; the SLA rules section needs US5 and the satisfaction figures need US7.

### Within Each User Story

- Tests are written first and must fail before implementation
- Migrations and models before services; services before controllers; controllers before frontend
- A `db/structure.sql` task follows the migrations of its phase and is never parallel
- Tasks that edit `plugin.rb`, `config/routes.rb`, `inbound/handler.rb`, `ticket_mailer.rb`, `run_sla.rb`, the ticket panel component or the leak spec are sequential with each other within and across phases

### Parallel Opportunities

- Setup: settings, locales, registration and spec scaffolding
- Foundational: the core handler work alongside the six migration and model tasks; `Reference` and the guardian extensions
- After US2: US3, US4 and the non-email parts of US5 can be staffed in parallel; after US3, US6, US7 and US8
- Inside a story, tasks marked [P] touch different files

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, together:
Task: "Add raw email fixtures in plugins/discourse-support-desk/spec/fixtures/emails/"
Task: "Spec for Tickets::Create in plugins/discourse-support-desk/spec/services/discourse_support_desk/tickets/create_spec.rb"
Task: "Spec for the reference matcher in plugins/discourse-support-desk/spec/lib/discourse_support_desk/inbound/reference_matcher_spec.rb"
Task: "Spec for the subject rule and search text in plugins/discourse-support-desk/spec/lib/discourse_support_desk/"

# Independent implementation files, together:
Task: "Implement Sla::Policy in plugins/discourse-support-desk/lib/discourse_support_desk/sla/policy.rb"
Task: "Implement Inbound::ReferenceMatcher in plugins/discourse-support-desk/lib/discourse_support_desk/inbound/reference_matcher.rb"
Task: "Implement Inbound::Classifier in plugins/discourse-support-desk/lib/discourse_support_desk/inbound/classifier.rb"
Task: "Implement the subject rule and search text in plugins/discourse-support-desk/lib/discourse_support_desk/"
Task: "Implement TicketMailer#acknowledgement in plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb"
```

## Parallel Example: User Story 3

```bash
Task: "Migration and model for sign-in links (portal_login_token.rb)"
Task: "Migration and model for portal sessions (portal_session.rb)"
Task: "Implement Portal::SessionStore in lib/discourse_support_desk/portal/session_store.rb"
Task: "Implement Portal::Authorizer in lib/discourse_support_desk/portal/authorizer.rb"
Task: "Implement Portal::HtmlRenderer in lib/discourse_support_desk/portal/html_renderer.rb"
```

## Parallel Example: User Story 5

```bash
Task: "Migration and model for macros (macro.rb)"
Task: "Migrations and models for SLA rules and runs (sla_rule.rb, sla_rule_run.rb)"
Task: "Implement Macros::PlaceholderRenderer in lib/discourse_support_desk/macros/placeholder_renderer.rb"
Task: "Build the macro library page in assets/javascripts/discourse/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories; includes the core mail extension point, which needs maintainer agreement before merge)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1 and the US1 specs
5. Demo on a development or staging site

**Limits of the MVP to state when demoing it**: until User Story 4 lands, mail from a desk agent's address is handled as an ordinary group inbox handles it today (posted as that user, unverified or not), so the guarantee in SC-010 is not yet in force; until User Story 6 lands, CC'd addresses are not added to tickets. The feature is off by default; do not switch it on for a production desk before User Stories 1, 2 and 4 are in.

### Incremental Delivery

1. Setup + Foundational → an admin can create a desk
2. US1 → mail becomes tickets with references (MVP)
3. US2 → agents work tickets in Discourse; first increment a support team can use
4. US3 → requester portal
5. US4 → agents by email, with held mail
6. US5 → macros, API scopes, SLA rules
7. US6, US7 → participants; solved email, rating, reopen, auto-close
8. US8 → linked files
9. US9 → lead settings, conversion, dashboard, automation triggers
10. Polish → cross-story guarantees, quickstart validation, confirmations

The leak invariant spec starts in US1 and is extended in US3, US4, US6, US7 and US8; the portal isolation spec starts in US3. No customer-facing output ships without being registered in the leak spec.

### Parallel Team Strategy

1. Everyone: Setup and Foundational (one person on the core receiver change, the rest on tables, permissions and desk creation)
2. US1, then US2, in sequence (they share the handler and the ticket services)
3. Then in parallel: Developer A on US3 (portal), Developer B on US4 then US5 (email, macros), Developer C on the US2 frontend follow-ups and US9
4. Then: US6, US7 and US8 by whoever is free; they meet only in `inbound/handler.rb`, the ticket panel and the leak spec, which must be edited in sequence

---

## Decisions made while generating tasks

Nobody was available to answer questions. These were decided here and need the same confirmation as the items in research.md.

| # | Decision | Why | Who should confirm |
|---|---|---|---|
| T-1 | Test tasks are included | plan.md and quickstart.md name the specs that verify each guarantee, and the core contract lists required tests | Eng lead |
| T-2 | Tasks that change core (`lib/email/receiver.rb`, `lib/discourse_plugin_registry.rb`, `lib/plugin/instance.rb`, `lib/file_helper.rb`) or add the `prawn` gem are generated and marked ⚠, not dropped | The plan depends on them and records that they are unapproved; tasks.md cannot grant that approval | Core maintainers (research confirmations 1 to 3) |
| T-3 | No task touches the JSON:API Kit | CLAUDE.md forbids changing it without its owner's approval; the plan's plain JSON API needs nothing from it (research R17) | None needed unless a Kit-based API is wanted: then `@discourse/dev-xp` and the owner in `CODEOWNERS` |
| T-4 | When a requester's user is destroyed, their tickets are detached and `requester_id` is pointed at the system user; anonymisation keeps the tickets and only revokes sessions and tokens | data-model.md left this "to be settled in tasks". Detaching hides the ticket from the portal and lists, keeps the number allocated and avoids a dangling non-null reference; an anonymised user has no email address left to sign in with | PM, eng lead |
| T-5 | Participant, Note and Event tables are created in Foundational although their features arrive in later stories | US1 needs them for the party check, auto-reply records, notices and the timeline | Eng lead |
| T-6 | In US1 the handler leaves agent-class mail to core's ordinary behaviour and does not add CC addresses; US4 and US6 replace both | Keeps US1 an independently testable increment; the limits are stated under "MVP First" | PM |
| T-7 | Lifecycle `DiscourseEvent`s fire from the status machine in Foundational; the automation and workflow triggers that consume them are in US9 | data-model.md requires every transition to announce itself; plan.md's build order puts the automation triggers last | Eng lead |
| T-8 | The scheduled job is created in US1 for breach flagging and extended in US3 (token purge), US5 (rules) and US7 (auto-close) | Each story adds only the step it owns | Eng lead |
| T-9 | API key scopes are registered in US5, following plan.md's build order, although the ticket endpoints they cover exist from US2 | Until then the endpoints work with a session or an unscoped key | Eng lead |

## Implementation record

Written by the implement step. 170 of 172 tasks are done; T170 and T172 are left open on purpose.

**Left open**

- T170: the manual scenarios and the SC-003 load check were not run. There was no development site with a browser session and no production-mode instance to load. What was done instead: the commands and paths in quickstart.md were checked against what was built and notes added there, and every scenario has an automated counterpart (`spec/integration/*`, `spec/system/*`). The number of portal requests answered as signed-out under load is still unmeasured.
- T172: needs the people named in research.md. Nobody was available, so no confirmation was recorded and every ⚠ task remains unapproved: the core changes (T007 to T009, T144) and the `prawn` gem (T058) are in the working tree and must not be merged before agreement.

**What was run** (development container, Ruby 4.0, PostgreSQL 18)

- `LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec --exclude-pattern "**/system/**/*_spec.rb" spec/lib/email/receiver_spec.rb spec/lib/file_helper_spec.rb`: 1427 examples, 0 failures. The integration specs were re-run after a last formatting pass (55 examples, 0 failures).
- `LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec/system`: 11 examples, 0 failures.
- Without plugins loaded, `bin/rspec spec/lib/email/receiver_spec.rb spec/lib/file_helper_spec.rb spec/lib/discourse_plugin_registry_spec.rb spec/lib/plugin/instance_spec.rb`: 481 examples, 0 failures.
- `bin/qunit --standalone plugins/discourse-support-desk/test/javascripts`: 13 tests, 13 pass. `pnpm lint:types`: passes.
- `bin/lint --fix --recent` could not be used as written (see quickstart.md): the same linters were run from the repository root on the plugin's files and the changed core files, all clean.
- Not run: the rest of the core suite, and `db:check_structure_dump` (it only sees the plugin once the plugin is committed; `db/structure.sql` was regenerated with the plugin forced into the bundled list).

**Deviations from the task text**

| Task | What was built instead | Why |
|---|---|---|
| T062 | The topic field is typed from the plugin (`assets/javascripts/discourse/model-types.ts`, type test `type-tests/topic.ts`); core `topic.ts` is unchanged | The "Model types follow the server" rule keeps plugin fields out of core types |
| T042 | Ticket mail carries `topic_id` but no `post_id`; reply-to and threading headers are set by the mailer | With `post_id` the sender reuses the post's message id, attaches its uploads and adds forum list headers and links |
| T146 to T148 | A fetched file is capped at the smallest of the plugin setting, the site's own upload limit and the day's remaining volume, so FR-036's 250 MB is only reached when the site limits allow it | `UploadCreator` has no option to replace the size limit while keeping extension checks (the assigned implementation check) |
| T030 | The numbering concurrency spec uses two connections, not many | The test database pool has two |
| T164 | Destroying a requester together with their posts records the detach reason `deleted`, not `requester_deleted` | The conversation is deleted first, which already detaches the ticket |
| T166, T076 | A signed-out request to an unknown portal address redirects to sign-in; the common `404` applies to signed-in sessions | The catch-all route requires a session like every other portal page |
| T165 | The agent pages needed a fix found by this spec: they answered with the application shell when the feature was off | Core's XHR check ran before the plugin check |

**Decisions made during implementation** (same confirmation as T-1 to T-9)

| # | Decision | Who should confirm |
|---|---|---|
| I-1 | Services take an `actor:` (agent, customer, system or SLA rule, with the route used); events store the actor's user id for customers too, where data-model.md says "null unless `user`" | Eng lead |
| I-2 | The status table is enforced strictly everywhere: a macro action that asks for a transition the table forbids is a skipped action with a notice | PM |
| I-3 | Reply effects on status and first-response time live in one place, on `:post_created`; the mail handler and portal do not repeat them | Eng lead |
| I-4 | Prefixes `DESKS` and `TICKETS` are reserved | PM |
| I-5 | Threading headers only count for the requester, an active participant or an agent. Anyone else gets a new ticket with a notice, even with matching headers | PM, security |
| I-6 | Verified agent mail matching no ticket opens a ticket with the agent as requester, without acknowledgement or commands; agent mail to a Closed ticket becomes a note and runs no commands | PM |
| I-7 | Releasing held mail posts the text without its command block as the releasing agent and never runs the commands; mail with nothing but commands cannot be released | PM |
| I-8 | The held-mail warning to an agent is sent at most once an hour per address, and only when verification was inconclusive | PM |
| I-9 | Approving also brings back a removed participant; removing a participant revokes their rating link | PM |
| I-10 | Portal rate limits are constants in the controllers, not site settings; reply ids in portal JSON are post numbers; API keys and forum sessions open nothing in the portal | Eng lead, security |
| I-11 | "Internal host" for linked files uses core's own bypass list, which also covers the site's own and CDN hosts; hops to an IP literal are refused | Security |
| I-12 | Placeholder values in macros are escaped so that they cannot produce mentions, hashtags, emoji or links | Security |
| I-13 | A tag change is skipped with a notice when the acting agent may not tag the conversation (through the plain update endpoint it is ignored without an error) | PM |
| I-14 | Migration timestamps were written by hand (`20261225223901` to `…14`) | Eng lead |

**Known gaps for follow-up** (no task covered them)

- No sidebar or header link leads to `/support-desk`; it is reached by address or from the ticket panel.
- Held mail that matches no ticket can only be discarded in the UI; SLA rules cannot be edited in place or reordered.
- Timeline events are placed between posts by time, so in a partly loaded conversation earlier entries gather on the first loaded post.
- No tests for: conversion progress messages, the dashboard page, the admin audit list, the SLA rule form, releasing held mail in the browser, external-store (S3) redirects for downloads, the user-merge path of session revocation, two truly parallel SLA rule runs or held-mail releases.
- `SendTicketEmail` retries are not deduplicated; a retry after a partial failure could send a mail twice.
- With secure uploads on, the portal logo may not load for a signed-out browser (untested).

## Open items carried from the plan

- The spec's nine deviations from the PRD and the plan's twelve decisions are still unconfirmed (plan.md "Open Items" 1 to 3). The tasks implement the spec and plan as written.
- Known gap: under heavy request queueing core strips cookies from `GET` requests, so a portal user can be shown the sign-in page (plan.md Open Items 4). No task fixes it; the load check in Polish measures it.
- Two implementation checks are assigned: search tokenisation of references (the US1 subject and search spec) and the upload size-limit option (the US8 fetch job).
- Deleting a desk is out of scope for v1 and has no task.
- Nothing in this file was executed: the environment that produced it has no Ruby runtime, so paths for new files follow plan.md's structure and existing paths were checked only for existence.

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Verify tests fail before implementing
- Run `bin/lint --fix` once on the changed files when a story is complete, not after every edit
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
- Use `bin/rspec`, `bin/qunit`, `bin/lint`, `bin/rails`; `pnpm` for JavaScript and `bundle` for Ruby

---

description: "Task list for Support Desk — run customer support from a group inbox"
---

# Tasks: Support Desk — run customer support from a group inbox

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD in so many words, but its success criteria SC-005, SC-006, SC-007 and SC-009 require verification "in testing" (forged-sender tests, redirect-chain security tests, zero-leak checks). quickstart.md also names the automated spec for every scenario, and plan gate G11 (CLAUDE.md) requires RSpec/QUnit coverage. *Decision made without a reviewer*: write each story's test tasks first and make sure they fail before implementing. Follow `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US9)
- Field constraints are cited as `data-model.md Entity.field`. Entity names: `Desk`, `GrantableGroup`, `SlaTarget`, `Ticket`, `Participant`, `Macro`, `SlaRule`, `SlaRuleApplication`, `PortalSignInToken`, `PortalSession`, `Event`, `HeldEmail`, `FileFetch` (the `support_desk_*` tables in data-model.md). Each citation means the column definition, constraints, enum values and validation rules given there.

## Path Conventions

- Plugin root: `plugins/discourse-support-desk/` (Ruby module `DiscourseSupportDesk`), with the layout from plan.md "Project Structure".
- Core changes: `lib/`, `app/`, `spec/` at the repository root. They must be generic, with no plugin names in code or comments (plan gate G6).
- Run plugin specs with `LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec/...`, core specs with `bin/rspec spec/...`, and JS tests with `bin/qunit plugins/discourse-support-desk/test/javascripts`.
- Before writing a migration, load `.skills/discourse-migration`. Before writing a service, load `.skills/discourse-service-authoring`. Before touching JS/GJS, load `.skills/discourse-frontend-conventions`.

## Recorded decisions (made during task generation, nobody available to ask)

- **D1 – Held-email table is foundational.** `HeldEmail` is listed under US4 in research R4, but the US1 router also needs it (unauthenticated agent senders and unmatched auto-replies must never be posted, FR-012/FR-014). Following the rule for entities that serve several stories, its migration and model go in Phase 2. The review UI and the release and discard services stay in US4.
- **D2 – Desk settings services are foundational.** `Desk::Create`, `Desk::UpdateSettings` and `Desk::UpdateAdminSettings` (base fields) are in Phase 2, because every story needs a desk, and US3 (portal title), US7 (`auto_close_days`) and US8 (trusted hosts) need its settings. US5 and US8 extend `Desk::UpdateAdminSettings` with grantable groups and internal hosts. US9 adds the lead and admin UI, SLA rules, conversion and dashboard.
- **D3 – Post-creation hook file.** plan.md has no file for the `:post_created`/`:topic_created` handlers that finish routed emails and composer posts. They go in `plugins/discourse-support-desk/lib/discourse_support_desk/post_created_handler.rb`, which calls services only.
- **D4 – The `#macro` email command is wired in US5.** It needs `Macro::Apply`. Until then, US4 reports `#macro` lines as "macro library unavailable" in the ignored-commands note, so US4 can still be tested on its own.
- **D5 – The ticket timeline uses the agent API.** The sidebar timeline (US2) reads `GET /support-desk/api/ticket-events?filter[ticket]=`. So the read and write `tickets`, `notes` and `ticket-events` JSON:API resources are built in US2, and the `macros` and `macro-applications` resources in US5.
- **D6 – The transcript renderer is built once, in US2, with both audiences.** FR-039 requires one renderer. US7 only adds the customer-audience attachment to the solved email.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, setting, gem and routing scaffolding

- [X] T001 Create the plugin skeleton modelled on `plugins/discourse-solved`: `plugins/discourse-support-desk/plugin.rb` (name, about, version, `module ::DiscourseSupportDesk; PLUGIN_NAME = "discourse-support-desk"`, `enabled_site_setting :support_desk_enabled`, `register_asset "stylesheets/support-desk.scss"`, empty `after_initialize`), `plugins/discourse-support-desk/about.json`, `plugins/discourse-support-desk/package.json`, `plugins/discourse-support-desk/tsconfig.json` and `plugins/discourse-support-desk/README.md` (research R1)
- [X] T002 [P] Add site settings in `plugins/discourse-support-desk/config/settings.yml`: `support_desk_enabled` (default `false`, `client: true`), and hidden `support_desk_portal_email_rate_limit` (3 per 15 minutes), `support_desk_portal_ip_rate_limit` (20 per hour) and `support_desk_linked_file_max_size_mb` (250). Add their descriptions to `plugins/discourse-support-desk/config/locales/server.en.yml`. Follow `.skills/discourse-site-settings` (FR-048, research R11)
- [X] T003 [P] Create locale skeletons `plugins/discourse-support-desk/config/locales/server.en.yml` (namespaces `discourse_support_desk.emails`, `.notes`, `.errors`, `.portal`, `.statuses`, `.priorities`, `.staff_action_logs`) and `plugins/discourse-support-desk/config/locales/client.en.yml` (`js.support_desk.*`, `admin_js.admin.support_desk.*`). Use sentence-case strings with placeholders (FR-049)
- [X] T004 [P] Add `gem "prawn", require: false` under a `# for discourse-support-desk` comment to `Gemfile`, run `bundle install` to update `Gemfile.lock`, and record the GPL-compatibility check in the PR notes (contracts/core-extension-points.md §4, research R14). Leave out `prawn-table` unless the US2 TranscriptRenderer task needs it
- [X] T005 Create `plugins/discourse-support-desk/lib/discourse_support_desk/engine.rb` (isolated engine) and `plugins/discourse-support-desk/config/routes.rb` mounting it at `/support-desk`. Wire `require_relative` and `Discourse::Application.routes.append { mount ::DiscourseSupportDesk::Engine, at: "/support-desk" }` in `plugins/discourse-support-desk/plugin.rb`, and add `requires_plugin PLUGIN_NAME` to a shared `plugins/discourse-support-desk/app/controllers/discourse_support_desk/application_controller.rb` (FR-048)
- [X] T006 [P] Create empty BEM stylesheet roots `plugins/discourse-support-desk/assets/stylesheets/support-desk.scss` and `plugins/discourse-support-desk/assets/stylesheets/portal.scss`, plus the Ember route map stub `plugins/discourse-support-desk/assets/javascripts/discourse/support-desk-route-map.js` (route `supportDesk` at `/support-desk/:desk_id` with children `tickets`, `macros`, `settings`, `held`, `dashboard`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core extension points, the shared data model, permissions, the status machine and desk creation. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation (write first, make sure they fail)

- [X] T007 [P] Core spec for the inbound routing hook in `spec/lib/email/receiver_spec.rb` (context "route modifier"): with no modifier the behaviour is unchanged; `Route.reply` and `Route.create_topic` post to the given topic and user; `skip_other_addresses` prevents invites; `Route.handled` creates no post and does not mark the incoming email rejected; `auth_verdict` is `:gray` with a blank `email_in_authserv_id`, `:pass` on a passing header, and `:fail` when the sender was substituted; `via_reply_key?` is true only for the matching key user; `:email_receiver_allow_auto_generated` returning true lets an auto-generated email through (contracts/core-extension-points.md §1)
- [X] T008 [P] Core spec for topic-scoped whispers in `spec/lib/guardian/topic_guardian_spec.rb` and `spec/lib/topic_view_spec.rb`: with no modifier, results are identical to today. With a modifier that returns true for topic X only, a non-whisperer sees and creates whispers on X but not on Y, and `Topic.visible_post_types(user, topic: X)` includes whisper (contracts/core-extension-points.md §3)
- [X] T009 [P] Model specs `plugins/discourse-support-desk/spec/models/desk_spec.rb`: prefix format, upper-casing and case-insensitive uniqueness; the prefix is immutable once any ticket exists, including soft-deleted ones; host normalisation and limits; automatic groups are refused; `allocate_ticket_number!` gives 20 distinct consecutive numbers under 20 threads and never reuses a number after a soft delete (spec US1 scenario 6, quickstart §2.5)
- [X] T010 [P] Model specs `plugins/discourse-support-desk/spec/models/ticket_spec.rb` (enum values, `reference`, `csat_comment` length, assignee must be a desk agent) and `plugins/discourse-support-desk/spec/lib/status_machine_spec.rb`: transitions from the data-model.md diagram; agents cannot set `new`; customers can only set `solved`; entering `solved` sets `solved_at`/`solved_assignee_id` and enqueues exactly one solved-email job after commit; leaving `solved` clears `solved_at`; every transition writes an `Event`
- [X] T011 [P] Guardian spec `plugins/discourse-support-desk/spec/lib/guardian_extension_spec.rb`: the roles from contracts/agent-api.md (agent, lead, admin, others); the `:guardian_can_see_topic_whispers` modifier is true only for a non-deleted desk ticket and a member of that desk's agent or lead group; a desk agent outside `whispers_allowed_groups` still cannot see whispers on a non-desk topic (spec US2 scenario 2)
- [X] T012 [P] Service and request specs `plugins/discourse-support-desk/spec/services/desk/create_spec.rb`, `plugins/discourse-support-desk/spec/services/desk/update_settings_spec.rb` (`prefix_locked`, desk timeline event with the lead as actor) and `plugins/discourse-support-desk/spec/requests/admin/desks_controller_spec.rb` (admin only; staff action log `support_desk_create`; 422 when the group has no `incoming_email`; duplicate `nw` refused; 404 when the plugin is off)

### Core extension points

- [X] T013 [P] Create the frozen value object `lib/email/receiver/routing_context.rb` (`Email::Receiver::RoutingContext`) with the readers in contracts/core-extension-points.md §1a: `destination`, `user`, `from_email`, `from_display_name`, `subject`, downcased `to_addresses`/`cc_addresses`, `message_ids` (max 5), `body`, `elided`, `mail`, `incoming_email`, `auto_generated?`, `bounce?`, `forwarded?`, `embedded_email`, `via_reply_key?`, `reply_key_post`, `auth_verdict`, `find_or_create_user`, `staged_users_count`
- [X] T014 [P] Create the value object `lib/email/receiver/route.rb` (`Email::Receiver::Route`) with the constructors `reply(topic:, reply_to_post:, user:, raw:, post_type:, skip_other_addresses:, metadata:)`, `create_topic(group:, user:, title:, raw:, skip_other_addresses:, metadata:)` and `handled` (contracts/core-extension-points.md §1a)
- [X] T015 Change `lib/email/receiver.rb`: make `DiscoursePluginRegistry.apply_modifier(:email_receiver_route, nil, routing_context)` the first statement of `process_destination` for `Group` and `PostReplyKey` destinations; add `execute_route` (runs core `create_reply`/`create_topic` with the route's arguments, `skip_validations: true`, and skips `add_other_addresses` when `skip_other_addresses`); pass `metadata` into the `create_post` opts as `email_route_metadata`; keep the `:enqueue` authentication guard for non-`handled` routes; and add `:email_receiver_allow_auto_generated` next to the `block_auto_generated_emails` check. Comments describe the mechanism only (depends on the RoutingContext and Route tasks above)
- [X] T016 Change `lib/guardian/topic_guardian.rb` so `can_see_whispers?(topic = nil)` and `can_create_whisper?(topic = nil)` consult `apply_modifier(:guardian_can_see_topic_whispers, false, self, topic)` for non-whisperers, and add the `topic:` keyword to `Topic.visible_post_types` in `app/models/topic.rb` (contracts/core-extension-points.md §3)
- [X] T017 Pass the topic at the single-topic whisper call sites: `lib/topic_view.rb` (`filter_post_types` and the other `Topic.visible_post_types(@user)` calls), `lib/guardian/post_guardian.rb` (`can_see_post?` via `post.topic`, memoised per topic), `app/controllers/posts_controller.rb` (`can_create_whisper?(topic)`) and `lib/post_creator.rb` (whisper inheritance). Leave `Post#publish_message!`, search, `TopicsFilter`, `PostsFilter` and `TopicQuery` unchanged

### Plugin schema (load `.skills/discourse-migration`; use ascending timestamps in this order)

- [X] T018 Create migration `plugins/discourse-support-desk/db/migrate/20261212000001_create_support_desk_desks.rb` with columns per data-model.md `Desk.id`, `Desk.group_id` (unique, FK), `Desk.lead_group_id`, `Desk.prefix` (unique index on `lower(prefix)`), `Desk.last_ticket_number`, `Desk.trusted_file_hosts` (default = the FR-027 list), `Desk.internal_file_hosts`, `Desk.auto_close_days`, `Desk.portal_title`, `Desk.portal_logo_upload_id`, `Desk.created_by_id`, `Desk.created_at`, `Desk.updated_at`
- [X] T019 Create migration `plugins/discourse-support-desk/db/migrate/20261212000002_create_support_desk_sla_targets.rb` with columns per data-model.md `SlaTarget.desk_id`, `SlaTarget.priority` (unique `(desk_id, priority)`), `SlaTarget.first_response_minutes`, `SlaTarget.next_response_minutes`
- [X] T020 Create migration `plugins/discourse-support-desk/db/migrate/20261212000003_create_support_desk_tickets.rb` with columns per data-model.md `Ticket.id`, `Ticket.desk_id`, `Ticket.topic_id` (unique), `Ticket.number` (unique `(desk_id, number)`), `Ticket.requester_id`, `Ticket.status`, `Ticket.priority`, `Ticket.assignee_id`, `Ticket.status_changed_at`, `Ticket.first_response_at`, `Ticket.last_customer_reply_at`, `Ticket.last_agent_reply_at`, `Ticket.sla_due_at`, `Ticket.sla_breached_at`, `Ticket.solved_at`, `Ticket.closed_at`, `Ticket.solved_assignee_id`, `Ticket.csat_rating`, `Ticket.csat_comment`, `Ticket.csat_rated_by_id`, `Ticket.csat_rated_at`, `Ticket.previous_ticket_id`, `Ticket.mentioned_ticket_id`, `Ticket.deleted_at`, `Ticket.created_at`, `Ticket.updated_at`, plus all six indexes in the data-model.md Ticket "Indexes" paragraph
- [X] T021 [P] Create migration `plugins/discourse-support-desk/db/migrate/20261212000004_create_support_desk_participants.rb` with columns per data-model.md `Participant.id`, `Participant.ticket_id`, `Participant.user_id` (unique `(ticket_id, user_id)`, plus an index on `user_id`), `Participant.added_via`, `Participant.added_by_id`, `Participant.incoming_email_id`, `Participant.welcomed_at`, `Participant.created_at`
- [X] T022 [P] Create migration `plugins/discourse-support-desk/db/migrate/20261212000005_create_support_desk_events.rb` with columns per data-model.md `Event.id`, `Event.desk_id`, `Event.ticket_id`, `Event.actor_id`, `Event.kind`, `Event.details`, `Event.created_at`, plus indexes `(ticket_id, created_at)` and `(desk_id, created_at) WHERE ticket_id IS NULL`
- [X] T023 [P] Create migration `plugins/discourse-support-desk/db/migrate/20261212000006_create_support_desk_held_emails.rb` (decision D1) with columns per data-model.md `HeldEmail.id`, `HeldEmail.desk_id`, `HeldEmail.incoming_email_id` (unique), `HeldEmail.claimed_user_id`, `HeldEmail.matched_ticket_id`, `HeldEmail.reason`, `HeldEmail.state`, `HeldEmail.reviewed_by_id`, `HeldEmail.reviewed_at`, `HeldEmail.created_at`

### Plugin models and shared libraries

- [X] T024 Create `plugins/discourse-support-desk/app/models/discourse_support_desk/desk.rb` (`self.table_name = "support_desk_desks"`): relationships per data-model.md; validations for data-model.md `Desk.prefix` (format, stored upper-case, case-insensitive uniqueness, immutable once any ticket row exists), `Desk.group_id` and `Desk.lead_group_id` (not automatic; `group.incoming_email` present on create), `Desk.trusted_file_hosts` and `Desk.internal_file_hosts` (normalisation and limits), `Desk.auto_close_days` (range) and `Desk.portal_title` (length); `allocate_ticket_number!` using the atomic `UPDATE … RETURNING` on data-model.md `Desk.last_ticket_number` (research R8); `agent?(user)`/`lead?(user)` helpers; `after_create` seeding of the default `SlaTarget` rows (Urgent 60/120, High 240/480, Normal 480/1440, Low 1440/2880)
- [X] T025 [P] Create `plugins/discourse-support-desk/app/models/discourse_support_desk/sla_target.rb` validating data-model.md `SlaTarget.priority` (a `Ticket.priority` value, unique per desk), `SlaTarget.first_response_minutes` and `SlaTarget.next_response_minutes` (nullable, > 0)
- [X] T026 Create `plugins/discourse-support-desk/app/models/discourse_support_desk/ticket.rb` with the integer enums data-model.md `Ticket.status`, `Ticket.priority` and `Ticket.csat_rating` (explicit values, never reordered); validation of `Ticket.csat_comment` (≤ 2000) and `Ticket.assignee_id` (must be a desk agent when set); `reference` (`"#{desk.prefix}-#{number}"`); scopes `active` (`deleted_at IS NULL`, non-deleted topic) and `visible_to_customer(user)` (requester or participant, the only portal query path from contracts/portal.md); and `soft_delete!` that sets `Ticket.deleted_at` without renumbering
- [X] T027 [P] Create `plugins/discourse-support-desk/app/models/discourse_support_desk/participant.rb` with the enum data-model.md `Participant.added_via` and validations from the data-model.md Participant "Rules" (never the requester, never a member of the agent or lead group; unique data-model.md `Participant.user_id` per ticket)
- [X] T028 [P] Create `plugins/discourse-support-desk/app/models/discourse_support_desk/event.rb` with the enum data-model.md `Event.kind`, required `Event.desk_id` and `Event.actor_id`, nullable `Event.ticket_id` for desk-level events, and a `details` writer that rejects note or post text keys (data-model.md `Event.details`)
- [X] T029 [P] Create `plugins/discourse-support-desk/app/models/discourse_support_desk/held_email.rb` with the enum data-model.md `HeldEmail.state` and an inclusion validation for data-model.md `HeldEmail.reason` (`unauthenticated_agent_sender`, `auto_generated_unmatched`)
- [X] T030 Create `plugins/discourse-support-desk/lib/discourse_support_desk/topic_extension.rb` (`has_one :support_desk_ticket`) and apply it through `reloadable_patch` in `plugins/discourse-support-desk/plugin.rb`
- [X] T031 Create `plugins/discourse-support-desk/lib/discourse_support_desk/guardian_extension.rb` with `can_work_desk?`, `can_lead_desk?`, `can_work_ticket?`, `can_export_transcript?` and `can_manage_desks?` (contracts/agent-api.md "Roles"). Register it, and the `:guardian_can_see_topic_whispers` modifier (true only for a non-deleted desk ticket's topic and a user in that desk's agent or lead group, research R5), in `plugins/discourse-support-desk/plugin.rb`
- [X] T032 [P] Create `plugins/discourse-support-desk/lib/discourse_support_desk/events.rb`: one method per lifecycle event in contracts/outbound-email-and-events.md "Lifecycle events" (`DiscourseEvent.trigger` with id and enum payloads only, never text), plus `publish_ticket_update(ticket)`, which sends MessageBus `/support-desk/ticket/:topic_id` with `group_ids: [desk.group_id, desk.lead_group_id]` and an ids-only payload (research R6)
- [X] T033 [P] Create `plugins/discourse-support-desk/lib/discourse_support_desk/sla_clock.rb`: computes data-model.md `Ticket.sla_due_at` from the desk's `SlaTarget` rows on a 24/7 clock, using the rules in research R18 (first response, then nil until the next customer reply, nil while pending, on_hold, solved or closed, recomputed on a priority change)
- [X] T034 Create `plugins/discourse-support-desk/lib/discourse_support_desk/status_machine.rb`: `transition!(ticket, to:, actor:, via:)` under `ticket.lock!` implementing the data-model.md state diagram and rules for `Ticket.status`, `Ticket.status_changed_at`, `Ticket.solved_at`, `Ticket.solved_assignee_id` and `Ticket.closed_at`. It writes `status_changed`/`reopened` events, triggers `support_desk_ticket_solved`/`_reopened`/`_closed`, calls `SlaClock`, and enqueues `Jobs::DiscourseSupportDesk::SendSolvedEmail` after commit only when the previous status was not `solved` (the job class itself is built in US7; guard with `defined?`/`const_defined?` until then) (depends on Ticket, Event, events.rb, sla_clock.rb)
- [X] T035 [P] Create fabricators in `plugins/discourse-support-desk/spec/fabricators/support_desk_fabricator.rb` for desk (group with `incoming_email`, lead group), ticket (group PM topic plus ticket row), participant, event and held email
- [X] T036 Create the services `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/create.rb` (admin policy; contract for data-model.md `Desk.group_id`, `Desk.lead_group_id`, `Desk.prefix`; staff action log `support_desk_create`), `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/update_settings.rb` (lead policy; data-model.md `Desk.trusted_file_hosts`, `Desk.auto_close_days`, `Desk.portal_title`, `Desk.portal_logo_upload_id`, `Desk.prefix` with the `prefix_locked` error; one `desk_settings_changed` event per changed field, with the lead as actor) and `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/update_admin_settings.rb` (admin policy; data-model.md `Desk.group_id` and `Desk.lead_group_id`; `support_desk_change_*` staff action log entries). Use `Service::Base` (decision D2, FR-001, FR-006, FR-046)
- [X] T037 Create `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/desks_controller.rb` (`index`, `create`, `update`, `ensure_admin`, calling the desk services, under `/admin/plugins/discourse-support-desk/desks`) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/desks_controller.rb` (`index`, `show`, `update` → `Desk::UpdateSettings`), with `plugins/discourse-support-desk/app/serializers/discourse_support_desk/desk_serializer.rb` (internal hosts and grantable groups read-only unless admin). Add the routes in `plugins/discourse-support-desk/config/routes.rb` and `plugins/discourse-support-desk/plugin.rb` (contracts/agent-api.md §2 and Admin endpoints)

**Checkpoint**: Foundation ready. Core hooks pass their specs, a desk can be created through the admin endpoint, and user story implementation can begin.

---

## Phase 3: User Story 1 - Every customer email conversation becomes a referenced ticket (Priority: P1) 🎯 MVP

**Goal**: Inbound mail to a desk address creates numbered tickets. Replies thread by headers, or by subject reference only when the sender is already on the ticket. Every outbound subject carries `[REF]`.

**Independent Test**: Configure one desk, email it from an unknown address, then reply without threading headers but with the reference in the subject. One ticket holds both messages, the acknowledgement and every outbound subject carry `[SD-n]`, and the next new email gets the next number (spec US1, quickstart §2).

### Tests for User Story 1 ⚠️

- [X] T038 [P] [US1] Spec `plugins/discourse-support-desk/spec/lib/reference_parser_spec.rb`: `[SD-1042]`, `SD-1042`, `sd 1042` and references inside bridge-rewritten subjects match; `XSD-1042` and `SD-10420x` do not; references with another desk's prefix are ignored; matches come back in subject order (research R7)
- [X] T039 [P] [US1] Spec `plugins/discourse-support-desk/spec/lib/sender_classifier_spec.rb`: `authenticated_agent` via a matching reply key on this desk's ticket or `auth_verdict == :pass`; `unauthenticated_agent` on `:gray`/`:fail`; `customer` otherwise, including a lead of another desk (contracts/inbound-email.md Step 1, research R3)
- [X] T040 [P] [US1] Spec `plugins/discourse-support-desk/spec/lib/email_router_spec.rb`: rule order H → T → S → N; subject matching accepts only the requester, participants or authenticated agents; a stranger quoting `[SD-1042]` gets a new ticket with `mentioned_ticket_id` set and is not added to SD-1042; another desk's reference opens a new ticket; an unauthenticated agent `From` creates a `HeldEmail` and returns `Route.handled`; an unmatched auto-reply is held as `auto_generated_unmatched`; returns `nil` when the plugin is disabled or the destination is not a desk (contracts/inbound-email.md)
- [X] T041 [P] [US1] Integration spec `plugins/discourse-support-desk/spec/integration/inbound_threading_spec.rb` through `Email::Processor.process!` covering spec US1 acceptance scenarios 1–6 and quickstart §2.1–2.5, including the subject `[SD-1042] <original subject>` on the acknowledgement and no core CC invites on desk mail
- [X] T042 [P] [US1] Spec `plugins/discourse-support-desk/spec/services/ticket/create_from_email_spec.rb`: number allocation, requester, status `new`, priority `normal`, `sla_due_at`, a `created` event, the `support_desk_ticket_created` payload, the acknowledgement enqueued and none for auto-generated mail
- [X] T043 [P] [US1] Spec `plugins/discourse-support-desk/spec/lib/subject_decorator_spec.rb`: prefixes `[REF] ` only for desk-ticket topics and never twice; leaves non-desk mail untouched (contracts/outbound-email-and-events.md "Subject rule")

### Implementation for User Story 1

- [X] T044 [P] [US1] Create `plugins/discourse-support-desk/lib/discourse_support_desk/reference_parser.rb`: a per-desk regex `/(?<![A-Za-z0-9])(PREFIX)[\s\-]?(\d{1,9})(?![0-9])/i` built from the escaped data-model.md `Desk.prefix`, returning ordered ticket numbers (research R7)
- [X] T045 [P] [US1] Create `plugins/discourse-support-desk/lib/discourse_support_desk/sender_classifier.rb`, implementing contracts/inbound-email.md Step 1 from a `RoutingContext` and a desk (`:gray` is never authenticated)
- [X] T046 [US1] Create `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/create_from_email.rb`: in one transaction, allocate the number via `Desk#allocate_ticket_number!`, insert the ticket with data-model.md `Ticket.requester_id`, `Ticket.status` (`new`), `Ticket.priority` (`normal`), `Ticket.status_changed_at`, `Ticket.sla_due_at` and `Ticket.mentioned_ticket_id`; write a `created` event; trigger `support_desk_ticket_created` (`source: "email"`); enqueue `SendAcknowledgement` unless auto-generated. It also accepts `previous_ticket_id`/`source` for US7 follow-ups
- [X] T047 [US1] Create `plugins/discourse-support-desk/lib/discourse_support_desk/email_router.rb` (`.route(context)`): implements contracts/inbound-email.md Step 2 rules H, T (honouring `allow_unknown_sender_topic_replies`), S and N, and the Step 3 routes for customers on an existing or new ticket (always `skip_other_addresses: true`, `metadata` carrying desk id, ticket id, sender class and mentioned ticket id). Unauthenticated agents and unmatched auto-generated mail create a `HeldEmail` (data-model.md `HeldEmail.reason`, `HeldEmail.claimed_user_id`, `HeldEmail.matched_ticket_id`) plus an agent-only whisper on the matched ticket, then return `Route.handled`. Matched bounces and auto-replies route as a system whisper with `I18n "auto_reply_recorded"` (FR-014). Leave clear extension points for the agent branch (US4), participants (US6), reopen and closed follow-ups (US7) and file fetches (US8)
- [X] T048 [US1] Register the router on `:email_receiver_route` and return true from `:email_receiver_allow_auto_generated` for desk group addresses, both only when `SiteSetting.support_desk_enabled`, in `plugins/discourse-support-desk/plugin.rb` (FR-048)
- [X] T049 [US1] Create `plugins/discourse-support-desk/lib/discourse_support_desk/post_created_handler.rb` (decision D3) and register `:topic_created` and `:post_created` in `plugins/discourse-support-desk/plugin.rb`. On `email_route_metadata` for a new topic it calls `Ticket::CreateFromEmail`. For a customer reply it sets data-model.md `Ticket.last_customer_reply_at`, moves `pending`/`on_hold` to `open` through `StatusMachine`, and recomputes SLA. It skips auto-generated mail
- [X] T050 [P] [US1] Create `plugins/discourse-support-desk/lib/discourse_support_desk/subject_decorator.rb` and register it on the core `:message_builder_subject` modifier in `plugins/discourse-support-desk/plugin.rb` (research R15, FR-003)
- [X] T051 [US1] Create `plugins/discourse-support-desk/app/mailers/discourse_support_desk/desk_mailer.rb` with `acknowledgement(ticket)` (From and Reply-To per contracts/outbound-email-and-events.md; skipped for suspended or anonymised users and users with `email_level` `never`) and the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_acknowledgement.rb`. Add the `discourse_support_desk.emails.acknowledgement.*` strings to `plugins/discourse-support-desk/config/locales/server.en.yml` (FR-049)

**Checkpoint**: User Story 1 works on its own. Mail creates and threads tickets with references.

---

## Phase 4: User Story 2 - Agents work tickets in Discourse with internal notes that stay internal (Priority: P1)

**Goal**: An agent sidebar with status, priority, assignee, SLA, requester, participants and linked files. Internal notes are whispers visible only to the desk's agents and leads and to admins. There is also a ticket timeline, an agent transcript export, ticket lists, search and the read/write agent API.

**Independent Test**: As an agent who is not a whisperer, change status, priority and assignee, post a public reply and an internal note. Only the reply reaches the requester's mail, a forum user cannot open the ticket, and the export PDF contains both posts (spec US2, quickstart §3).

### Tests for User Story 2 ⚠️

- [X] T052 [P] [US2] Spec `plugins/discourse-support-desk/spec/services/ticket/update_fields_spec.rb`: status, priority and assignee changes write events with the agent as actor; an assignee who is not an agent is refused (FR-025); a priority change recomputes SLA; concurrent solve and customer reply end consistent with at most one solved-email job (edge case "Concurrent status changes")
- [X] T053 [P] [US2] Specs `plugins/discourse-support-desk/spec/services/ticket/add_note_spec.rb` and `plugins/discourse-support-desk/spec/services/ticket/post_reply_spec.rb`: a note is a whisper by the agent, is not emailed to the requester or participants (assert `ActionMailer::Base.deliveries` and group SMTP), and leaves `first_response_at`/`sla_due_at` unchanged; a public reply sets `first_response_at`, moves `new` to `open` and clears `sla_due_at`
- [X] T054 [P] [US2] Spec `plugins/discourse-support-desk/spec/lib/transcript_renderer_spec.rb` (using `pdf-reader`): the agent audience includes replies and notes oldest first, with author, UTC timestamp and attachment names, and notes labelled "Internal note"; the customer audience contains no whisper text; non-Latin text renders
- [X] T055 [P] [US2] Request specs `plugins/discourse-support-desk/spec/requests/tickets_controller_spec.rb` and `plugins/discourse-support-desk/spec/requests/transcripts_controller_spec.rb`: agent 200; non-agent forum user 404 on the ticket, transcript and `/t/:id.json`; PDF headers `Content-Disposition` with `SD-n-transcript.pdf` and `Cache-Control: no-store, private` (spec US2 scenario 5)
- [X] T056 [P] [US2] Request specs `plugins/discourse-support-desk/spec/requests/api/tickets_spec.rb`, `plugins/discourse-support-desk/spec/requests/api/notes_spec.rb` and `plugins/discourse-support-desk/spec/requests/api/ticket_events_spec.rb`: JSON:API documents, `support_desk:read`/`support_desk:write` scope enforcement, a 201 on note create, 404 for non-agents, `new`/`closed` not writable (contracts/agent-api.md §1)
- [X] T057 [P] [US2] Serializer spec `plugins/discourse-support-desk/spec/serializers/topic_view_serializer_spec.rb`: `support_desk_ticket` and `support_desk_reference` are present only for that desk's agents and leads or admins, absent for the requester and other users
- [X] T058 [P] [US2] System spec `plugins/discourse-support-desk/spec/system/agent_ticket_spec.rb` with page object `plugins/discourse-support-desk/spec/system/page_objects/components/ticket_sidebar.rb`: change fields, post a reply and an internal note from the composer, see the timeline update, export a transcript
- [X] T059 [P] [US2] QUnit component test `plugins/discourse-support-desk/test/javascripts/components/ticket-sidebar-test.gjs` (renders fields, SLA badge, the "mentions SD-n" flag and the previous-ticket link)

### Implementation for User Story 2

- [X] T060 [US2] Create `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/update_fields.rb`: policy `can_work_ticket?`, or a customer actor for `solved` only; contract for data-model.md `Ticket.status`, `Ticket.priority` and `Ticket.assignee_id` (agents of the desk only); locks the ticket; status goes through `StatusMachine`; `priority_changed`/`assignee_changed` events; `support_desk_ticket_updated`; `Events.publish_ticket_update`; accepts `via:` (`ui`/`email`/`macro`/`sla_rule`/`portal`/`api`)
- [X] T061 [P] [US2] Create `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/add_note.rb`: creates a whisper post through `PostCreator` as the actor (`post_type: whisper`), writes a `note_added` event (data-model.md `Event.details` without text), triggers `support_desk_note_added` (ids only) and never touches SLA (FR-018, FR-019). It also provides `add_system_note(ticket, key, params)` for agent-only system notes posted as `Discourse.system_user`
- [X] T062 [P] [US2] Create `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/post_reply.rb`: a public agent reply that sets data-model.md `Ticket.first_response_at` and `Ticket.last_agent_reply_at`, moves `new` to `open`, and recomputes `Ticket.sla_due_at` (FR-042). The email, macro and API paths call it
- [X] T063 [US2] Extend `plugins/discourse-support-desk/lib/discourse_support_desk/post_created_handler.rb` for composer posts on desk tickets (core `POST /posts`): a whisper by an agent records `note_added`; a regular post by an agent applies the `Ticket::PostReply` side effects. Posts by customers fall through to the US1 customer branch
- [X] T064 [US2] Create `plugins/discourse-support-desk/lib/discourse_support_desk/transcript_renderer.rb` (decision D6): Prawn with a bundled Noto Sans TTF in `plugins/discourse-support-desk/assets/fonts/` and the layout in contracts/outbound-email-and-events.md "Transcript renderer". `audience: :customer` selects only regular, non-deleted, non-hidden posts; `:agent` adds whispers. Returns PDF bytes
- [X] T065 [US2] Create `plugins/discourse-support-desk/app/controllers/discourse_support_desk/transcripts_controller.rb` (`GET /support-desk/tickets/:ticket_id/transcript.pdf`, `can_export_transcript?`, agent audience, no-store headers) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/tickets_controller.rb` (`PUT /support-desk/tickets/:ticket_id.json` → `Ticket::UpdateFields` returning 200, and `GET /support-desk/desks/:desk_id/tickets.json` filtered by status, priority, assignee and `q` with a bare reference, 30 per page, using `includes` to avoid N+1). Add the routes to `plugins/discourse-support-desk/config/routes.rb`
- [X] T066 [P] [US2] Create `plugins/discourse-support-desk/app/serializers/discourse_support_desk/ticket_sidebar_serializer.rb` with the payload in contracts/agent-api.md §3. Register `add_to_serializer(:topic_view, :support_desk_ticket)` and `add_to_serializer(:topic_list_item, :support_desk_reference)` with `include_condition` (agent or lead of that desk, or admin) in `plugins/discourse-support-desk/plugin.rb`, preloading tickets for topic lists
- [X] T067 [US2] Update the topic model types for the new serializer fields, following "Model types follow the server" in `.skills/discourse-writing-typescript`: add the optional `support_desk_ticket`/`support_desk_reference` fields where the skill places plugin-added fields (the `TopicFields` interface in `frontend/discourse/app/models/topic.ts` or a plugin-side declaration-merging type) and update the type test in `frontend/discourse/type-tests/models/` in the same change (plan gate G10)
- [X] T068 [P] [US2] Register the search advanced filter `ticket:<prefix>-<n>` (`register_search_advanced_filter`, resolving only tickets the searcher can work) in `plugins/discourse-support-desk/plugin.rb` (research R16, FR-003)
- [X] T069 [US2] Create the JSON:API agent API with the **existing Kit API only** (pattern `plugins/discourse-data-explorer`): resources `plugins/discourse-support-desk/app/resources/discourse_support_desk/ticket_resource.rb`, `note_resource.rb` and `ticket_event_resource.rb`, and controllers `plugins/discourse-support-desk/app/controllers/discourse_support_desk/api/tickets_controller.rb`, `notes_controller.rb` and `ticket_events_controller.rb` calling `Ticket::UpdateFields` and `Ticket::AddNote`. Mount them under `/support-desk/api` and register `add_api_key_scope(:support_desk, …)` in `plugins/discourse-support-desk/plugin.rb` (contracts/agent-api.md §1, decision D5). If the Kit cannot express something, stop and raise it with `@discourse/dev-xp`. Do not change the Kit
- [X] T070 [P] [US2] Create the Glimmer components `plugins/discourse-support-desk/assets/javascripts/discourse/components/ticket-sidebar.gjs`, `ticket-field-status.gjs`, `ticket-field-priority.gjs`, `ticket-field-assignee.gjs` and `ticket-timeline.gjs` from ui-kit `d-*` primitives, saving through `PUT /support-desk/tickets/:id.json` and loading the timeline from the ticket-events API. Use BEM classes in `plugins/discourse-support-desk/assets/stylesheets/support-desk.scss`
- [X] T071 [US2] Create connectors `plugins/discourse-support-desk/assets/javascripts/discourse/connectors/topic-above-post-stream/support-desk-sidebar.gjs` (rendered when `topic.support_desk_ticket` is present) and the initializer `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk.js`: the composer "Internal note" toggle that sets `whisper: true` on desk tickets, and a MessageBus subscription to `/support-desk/ticket/:topic_id` that refreshes the post stream and sidebar
- [X] T072 [P] [US2] Create the ticket list route `plugins/discourse-support-desk/assets/javascripts/discourse/routes/support-desk-tickets.js` and template `plugins/discourse-support-desk/assets/javascripts/discourse/templates/support-desk/tickets.gjs` (filters for status, priority and assignee, a reference search box, the reference column), plus the parent route `routes/support-desk.js` that loads `GET /support-desk/desks/:desk_id.json`
- [X] T073 [US2] Add every new UI string to `plugins/discourse-support-desk/config/locales/client.en.yml` (statuses, priorities, sidebar labels, "Internal note", "Export transcript", "Mentions %{reference}") and the transcript labels to `plugins/discourse-support-desk/config/locales/server.en.yml`

**Checkpoint**: User Stories 1 and 2 both work. Agents can fully work email tickets in Discourse.

---

## Phase 5: User Story 3 - Requester portal without a forum account (Priority: P1)

**Goal**: `/support` magic-link sign-in, a separate portal session, and own-tickets-only list and view with reply and solve. It is never cached across people and never creates a forum session.

**Independent Test**: Two requesters sign in through magic links in separate browsers. Each sees only their own ticket in HTML and JSON, even when they load the same URL in the same minute. Neither has a forum session (spec US3, quickstart §4).

### Tests for User Story 3 ⚠️

- [X] T074 [P] [US3] Request spec `plugins/discourse-support-desk/spec/requests/portal/sign_in_requests_spec.rb`: identical status and body for an address with tickets, one without and a rate-limited one; mail is enqueued only for an eligible address; per-email and per-IP limits; no mail for suspended or anonymised users (FR-031)
- [X] T075 [P] [US3] Request spec `plugins/discourse-support-desk/spec/requests/portal/sessions_spec.rb`: GET does not consume the token; POST consumes it once; a second use and a token older than 30 minutes (`freeze_time`) are refused; cookie attributes (`HttpOnly`, `SameSite=Lax`, `Path=/support`, `_bypass_cache`); no `_t` cookie; `users.last_seen_at` unchanged; a staged user stays staged; sign-out revokes the session (FR-032)
- [X] T076 [P] [US3] Request spec `plugins/discourse-support-desk/spec/requests/portal/tickets_spec.rb`: the list is newest first, 30 per page, closed tickets labelled; the show view lists only regular posts and attachments; byte-identical 404s for another person's reference, a guessed reference, a malformed reference and a deleted ticket; `Cache-Control: no-store, private` and `Vary: Cookie` on every response; the session is refused after suspension or anonymisation (FR-033, FR-034, FR-037)
- [X] T077 [P] [US3] Cache-isolation spec `plugins/discourse-support-desk/spec/requests/portal/cache_isolation_spec.rb`: with the anonymous cache enabled and `GlobalSetting.anon_cache_store_threshold = 1`, A then B load `/support/my` and `/support/my.json`; each gets their own data and there is no `X-Discourse-Cached` header (FR-036, spec US3 scenario 4)
- [X] T078 [P] [US3] Request specs `plugins/discourse-support-desk/spec/requests/portal/replies_spec.rb` and `plugins/discourse-support-desk/spec/requests/portal/attachments_spec.rb`: a reply needs the portal CSRF token (403 without it) and posts as the user like an email reply; solve sets `solved`; attachments only from regular posts of visible tickets, otherwise 404 (FR-035)
- [X] T079 [P] [US3] Performance budget spec `plugins/discourse-support-desk/spec/requests/portal/performance_spec.rb`: `/support/my.json` runs ≤ 6 SQL queries with 30 tickets (no N+1) (quickstart "Performance check", SC-003)
- [X] T080 [P] [US3] System spec `plugins/discourse-support-desk/spec/system/portal_spec.rb` with page object `plugins/discourse-support-desk/spec/system/page_objects/pages/support_portal.rb`: request a link, follow it, list, open, reply, solve, sign out, then visit `/latest` as anonymous

### Implementation for User Story 3

- [X] T081 [P] [US3] Create migration `plugins/discourse-support-desk/db/migrate/20261212000101_create_support_desk_portal_sign_in_tokens.rb` with columns per data-model.md `PortalSignInToken.id`, `PortalSignInToken.user_id`, `PortalSignInToken.token_hash` (unique), `PortalSignInToken.expires_at`, `PortalSignInToken.used_at`, `PortalSignInToken.requested_ip`, `PortalSignInToken.created_at`
- [X] T082 [P] [US3] Create migration `plugins/discourse-support-desk/db/migrate/20261212000102_create_support_desk_portal_sessions.rb` with columns per data-model.md `PortalSession.id`, `PortalSession.user_id`, `PortalSession.secret_hash` (unique), `PortalSession.csrf_token_hash`, `PortalSession.expires_at`, `PortalSession.revoked_at`, `PortalSession.last_seen_at`, `PortalSession.client_ip`, `PortalSession.user_agent`, `PortalSession.created_at`
- [X] T083 [P] [US3] Create `plugins/discourse-support-desk/app/models/discourse_support_desk/portal_sign_in_token.rb`: `issue!(user, ip)` returns the raw token and stores only SHA256 in data-model.md `PortalSignInToken.token_hash`, sets `PortalSignInToken.expires_at`, and `consume!(raw)` uses the atomic `UPDATE … WHERE used_at IS NULL AND expires_at > now() RETURNING` on data-model.md `PortalSignInToken.used_at`
- [X] T084 [P] [US3] Create `plugins/discourse-support-desk/app/models/discourse_support_desk/portal_session.rb` with `valid_for_request?` (data-model.md `PortalSession.expires_at`, `PortalSession.revoked_at`, plus the user checks from the data-model.md "Validity check"), a throttled `touch_last_seen!` on data-model.md `PortalSession.last_seen_at` (never `users.last_seen_at`), and `revoke!`. Truncate `PortalSession.user_agent` to its column limit
- [X] T085 [US3] Create `plugins/discourse-support-desk/lib/discourse_support_desk/portal_session_store.rb` (the encrypted `_sd_portal` cookie `{sid, secret}`, constant-time `secret_hash` comparison, setting and clearing `_sd_portal` and `_bypass_cache` with the attributes in contracts/portal.md "Cookies") and `plugins/discourse-support-desk/lib/discourse_support_desk/portal_csrf.rb` (a per-session token checked in constant time against data-model.md `PortalSession.csrf_token_hash`, from the form field `authenticity_token` or header `X-Support-Portal-CSRF`)
- [X] T086 [US3] Create the services `plugins/discourse-support-desk/app/services/discourse_support_desk/portal/request_sign_in.rb` (normalise the email; per-email and per-IP `RateLimiter` from the hidden settings; resolve primary or secondary email; eligible only when non-suspended, non-anonymised and on at least one active ticket; enqueue the job; always succeed with the same outcome), `portal/sign_in.rb` (consume the token, create the `PortalSession`, never `log_on_user`/`UserAuthToken`/activation) and `portal/sign_out.rb` under `plugins/discourse-support-desk/app/services/discourse_support_desk/`
- [X] T087 [US3] Create `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/post_customer_reply.rb`: policy "user is the requester or a current participant"; text only, `min_post_length`..`max_post_length`; posts a regular reply as the user through `PostCreator` with the same side effects as an accepted email reply (`last_customer_reply_at`, pending/on_hold → open, SLA). US7 adds reopening from solved
- [X] T088 [US3] Add `portal_sign_in(user, token)` to `plugins/discourse-support-desk/app/mailers/discourse_support_desk/desk_mailer.rb` (link `/support/sign-in/:token`, states the 30-minute validity, no ticket details) and the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_portal_sign_in_link.rb`, with strings under `discourse_support_desk.emails.portal_sign_in` in `plugins/discourse-support-desk/config/locales/server.en.yml`
- [X] T089 [US3] Create `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/base_controller.rb` (`< ::ApplicationController`; `requires_plugin`; skip `check_xhr`, `redirect_to_login_if_required` and `verify_authenticity_token`; never read `current_user`; never call `discourse_expires_in`; set `Cache-Control: no-store, private` and `Vary: Cookie` on every response; `require_portal_session` and `verify_portal_csrf` filters; the shared `render_not_found`; layout `support_portal`) (contracts/portal.md "Global response rules", research R11)
- [X] T090 [US3] Create `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/home_controller.rb` (`GET /support`, `POST /support/sign-in-requests`) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/sessions_controller.rb` (`GET`/`POST /support/sign-in/:token`, `POST /support/sign-out`, 303 redirects), calling the Portal services
- [X] T091 [US3] Create `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/tickets_controller.rb` (`GET /support/my(.json)` and `/support/my/:reference(.json)`, resolved **only** through `Ticket.visible_to_customer(user)`), `portal/replies_controller.rb` (`POST /support/my/:reference/replies` → `Ticket::PostCustomerReply`; `POST /support/my/:reference/solve` → `Ticket::UpdateFields(status: solved, via: "portal")`) and `portal/attachments_controller.rb` (regular-post uploads only; a signed short-lived URL for secure uploads) under `plugins/discourse-support-desk/app/controllers/discourse_support_desk/`
- [X] T092 [P] [US3] Create the plain serializers `plugins/discourse-support-desk/app/serializers/discourse_support_desk/portal_ticket_list_serializer.rb` and `portal_ticket_serializer.rb` with the JSON shapes in contracts/portal.md. Posts come from an explicit `where(post_type: Post.types[:regular])`, never `TopicView`; authors are exposed as display names only; ticket rows are preloaded
- [X] T093 [P] [US3] Create the ERB layout `plugins/discourse-support-desk/app/views/layouts/support_portal.html.erb` (modelled on `app/views/layouts/no_ember.html.erb`, no Ember boot, no preload, portal title and logo from the desk) and the views `home`, `check_inbox`, `sign_in`, `my`, `ticket` and `not_found` `.html.erb` in `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/`. Use escaped output only, BEM classes in `plugins/discourse-support-desk/assets/stylesheets/portal.scss`, and strings from `discourse_support_desk.portal.*` in `server.en.yml`
- [X] T094 [US3] Append the portal routes (contracts/portal.md "Routes") with `Discourse::Application.routes.append`, and add the handlers for `DiscourseEvent :user_anonymized` and `:user_destroyed` that revoke portal sessions and outstanding sign-in tokens, in `plugins/discourse-support-desk/plugin.rb` (FR-037)
- [X] T095 [P] [US3] Create the scheduled job `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/cleanup_portal_tokens.rb` (daily; deletes `PortalSignInToken` rows older than 7 days and expired or revoked sessions)

**Checkpoint**: All P1 stories (US1–US3) work. This is the beta MVP.

---

## Phase 6: User Story 4 - Agents work tickets from their mailbox (Priority: P2)

**Goal**: Authenticated agent emails post as the agent, honour `#note`/`#status`/`#priority`/`#assign` (and `#macro`, after US5), never add the agent as a participant, and forged agent mail is held for review.

**Independent Test**: Reply as an agent through the reply-key address with `#status solved` and `#note`. The result is an internal note by the agent and status Solved, with no command text and no new participant. A forged `From` without authentication is held and nothing is applied (spec US4, quickstart §5).

### Tests for User Story 4 ⚠️

- [X] T096 [P] [US4] Spec `plugins/discourse-support-desk/spec/lib/command_parser_spec.rb`: the grammar in contracts/inbound-email.md Step 4; case-insensitive; parsing stops at the first blank or non-command line; unknown and invalid lines are reported and removed; body remainder returned
- [X] T097 [P] [US4] Integration spec `plugins/discourse-support-desk/spec/integration/agent_email_spec.rb`: spec US4 scenarios 1–8 and quickstart §5, including `dmarc=fail`, no `Authentication-Results`, `:gray` (no `email_in_authserv_id`) and `dmarc=pass`; 100% of forged-sender commands rejected (SC-009); a customer's `#status solved` posted verbatim; an agent forward attached as the agent, who is not added as a participant
- [X] T098 [P] [US4] Specs `plugins/discourse-support-desk/spec/services/held_email/release_spec.rb`, `plugins/discourse-support-desk/spec/services/held_email/discard_spec.rb` and `plugins/discourse-support-desk/spec/requests/held_emails_controller_spec.rb`: a release posts an agent-only quoted note attributed to the claimed address and runs no commands; discard marks the email reviewed; desk agents only

### Implementation for User Story 4

- [X] T099 [P] [US4] Create `plugins/discourse-support-desk/lib/discourse_support_desk/command_parser.rb` (research R9) returning `{commands:, ignored: [{line:, reason:}], body:}`
- [X] T100 [US4] Extend `plugins/discourse-support-desk/lib/discourse_support_desk/email_router.rb` with the authenticated-agent branch (contracts/inbound-email.md Step 3): parse commands, route `reply` as the agent with `post_type` whisper on `#note`, otherwise regular, with the stripped body; handle forwarded emails (match via the embedded email's headers or subject under the agent's authority; for a new ticket the embedded sender is the requester); put the parsed commands in `metadata`. The agent is never a participant
- [X] T101 [US4] Extend `plugins/discourse-support-desk/lib/discourse_support_desk/post_created_handler.rb` to apply the agent commands after the post exists, in order, as the agent: `#status`/`#priority`/`#assign` (`me`/`@username`) through `Ticket::UpdateFields(via: "email")`; a public agent reply goes through `Ticket::PostReply`. Report each ignored line (unknown, invalid value, non-agent assignee, and `#macro` until US5 wires it, decision D4) in **one** agent-only note via `Ticket::AddNote.add_system_note` (FR-013)
- [X] T102 [P] [US4] Create the services `plugins/discourse-support-desk/app/services/discourse_support_desk/held_email/release.rb` (agent policy; target `ticket_id`; posts an agent-only quoted note attributed to the claimed address; sets data-model.md `HeldEmail.state`, `HeldEmail.reviewed_by_id` and `HeldEmail.reviewed_at`; writes a `held_email` event) and `plugins/discourse-support-desk/app/services/discourse_support_desk/held_email/discard.rb`
- [X] T103 [US4] Create `plugins/discourse-support-desk/app/controllers/discourse_support_desk/held_emails_controller.rb` (`GET /support-desk/desks/:desk_id/held-emails.json`; `PUT …/:id/release.json` and `…/:id/discard.json` returning 204), the serializer `plugins/discourse-support-desk/app/serializers/discourse_support_desk/held_email_serializer.rb`, and the routes in `plugins/discourse-support-desk/config/routes.rb`
- [X] T104 [P] [US4] Create `plugins/discourse-support-desk/assets/javascripts/discourse/components/held-email-list.gjs`, route `plugins/discourse-support-desk/assets/javascripts/discourse/routes/support-desk-held.js` and template `plugins/discourse-support-desk/assets/javascripts/discourse/templates/support-desk/held.gjs` (release to a chosen ticket, discard; ui-kit primitives), with strings in `client.en.yml`
- [X] T105 [US4] Add the agent-only note strings (`discourse_support_desk.notes.ignored_commands`, `.held_email_pointer`, `.held_email_released`) to `plugins/discourse-support-desk/config/locales/server.en.yml`

**Checkpoint**: Agents can work tickets from mail. Forged senders are held.

---

## Phase 7: User Story 5 - Macros: canned replies that also act (Priority: P2)

**Goal**: A desk-shared macro library with reply text and ordered actions, applied the same way from the composer, email, the API and SLA rules. Group grants are limited to admin-approved grantable groups.

**Independent Test**: Create a macro (reply text, Pending, tag `beta`, grant `beta-testers`). Apply it on all four paths and get identical outcomes. Configuring a staff or non-approved group is refused (spec US5, quickstart §6).

### Tests for User Story 5 ⚠️

- [X] T106 [P] [US5] Model and service specs `plugins/discourse-support-desk/spec/models/macro_spec.rb`, `plugins/discourse-support-desk/spec/services/macro/create_spec.rb`, `update_spec.rb` and `destroy_spec.rb`: case-insensitive name uniqueness per desk; the action schema and limits; a group action accepted only for grantable groups; `last_editor_id` updated; any agent of the desk can edit
- [X] T107 [P] [US5] Spec `plugins/discourse-support-desk/spec/services/macro/apply_spec.rb`: four-path parity (composer endpoint, `#macro`, API, SLA-rule caller) giving identical status, priority, tags, assignee, membership and notes; actions run in order; placeholders filled and unknown ones left as-is; an action failing partway does not stop later actions and produces one agent-only note; a group removed from the grantable list is skipped; an author who left the agent group grants nothing; `GroupHistory` acting user is the applier or system (FR-020–FR-025, SC-007)
- [X] T108 [P] [US5] Request specs `plugins/discourse-support-desk/spec/requests/macros_controller_spec.rb`, `plugins/discourse-support-desk/spec/requests/api/macro_applications_spec.rb` (201 with `results`, `support_desk:write` scope) and `plugins/discourse-support-desk/spec/requests/admin/grantable_groups_spec.rb` (admin-only edit; `staff`, `trust_level_2`, `admins`, `moderators` → 422; the agent picker endpoint lists only grantable groups)
- [X] T109 [P] [US5] QUnit test `plugins/discourse-support-desk/test/javascripts/components/macro-form-test.gjs` (FormKit validation, the group picker offers only grantable groups, action reordering)

### Implementation for User Story 5

- [X] T110 [P] [US5] Create migration `plugins/discourse-support-desk/db/migrate/20261212000201_create_support_desk_macros.rb` with columns per data-model.md `Macro.id`, `Macro.desk_id`, `Macro.name` (unique index `(desk_id, lower(name))`), `Macro.reply_text`, `Macro.actions`, `Macro.created_by_id`, `Macro.last_editor_id`, `Macro.created_at`, `Macro.updated_at`
- [X] T111 [P] [US5] Create migration `plugins/discourse-support-desk/db/migrate/20261212000202_create_support_desk_grantable_groups.rb` with columns per data-model.md `GrantableGroup.id`, `GrantableGroup.desk_id`, `GrantableGroup.group_id` (unique `(desk_id, group_id)`), `GrantableGroup.created_by_id`, `GrantableGroup.created_at`
- [X] T112 [P] [US5] Create `plugins/discourse-support-desk/app/models/discourse_support_desk/macro.rb` validating data-model.md `Macro.name` (length, case-insensitive uniqueness per desk), `Macro.reply_text` (≤ `max_post_length`), `Macro.actions` (≤ 20 entries; the element schema in data-model.md "`actions` element schema", including the `add_tags` limit of 10 names) and `Macro.last_editor_id` (required). `Macro.created_by_id` is informational only
- [X] T113 [P] [US5] Create `plugins/discourse-support-desk/app/models/discourse_support_desk/grantable_group.rb` validating data-model.md `GrantableGroup.group_id` (`!group.automatic` and not in `Group::AUTO_GROUPS.values`) and exposing `GrantableGroup.grantable?(desk, group)`, which re-checks the row and both conditions
- [X] T114 [P] [US5] Create `plugins/discourse-support-desk/lib/discourse_support_desk/placeholder_renderer.rb`: whitelist substitution of `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}` with no template engine; unknown placeholders are left unchanged
- [X] T115 [US5] Create `plugins/discourse-support-desk/lib/discourse_support_desk/macro_runner.rb`: runs data-model.md `Macro.actions` in order, each in its own `begin/rescue`, with the applier's authority. `set_status`/`set_priority`/`assign` go through `Ticket::UpdateFields(via:)`; `add_tags` uses `DiscourseTagging.tag_topic_by_names(topic, actor.guardian, names, append: true)`; `add_requester_to_group` re-checks `GrantableGroup.grantable?`, then `group.add` and `GroupActionLogger#log_add_user_to_group` with the applier or `Discourse.system_user` as actor; `add_note` uses `Ticket::AddNote`. Returns `[{type, status, reason?}]` (research R13)
- [X] T116 [US5] Create the services `plugins/discourse-support-desk/app/services/discourse_support_desk/macro/create.rb`, `macro/update.rb` and `macro/destroy.rb` (agent or lead of the desk; contract for data-model.md `Macro.name`, `Macro.reply_text`, `Macro.actions`; group ids must be grantable when saved; set `Macro.last_editor_id`) and `macro/apply.rb` (agent policy or system actor for SLA rules; posts rendered reply text through `Ticket::PostReply` as the applier or system; calls `MacroRunner`; writes `macro_applied` and `macro_action_failed` events; one agent-only failure/skip note; triggers `support_desk_macro_applied`) under `plugins/discourse-support-desk/app/services/discourse_support_desk/`
- [X] T117 [US5] Extend `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/update_admin_settings.rb` with `grantable_group_ids[]` (admin only; rejects automatic and `AUTO_GROUPS` groups with 422; staff action log `support_desk_change_grantable_groups`), and expose it in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/desks_controller.rb`
- [X] T118 [US5] Create `plugins/discourse-support-desk/app/controllers/discourse_support_desk/macros_controller.rb` (CRUD, 201/200/204), the endpoint `GET /support-desk/desks/:desk_id/grantable-groups.json`, `POST /support-desk/tickets/:ticket_id/macro-applications.json` (201 `{results}`) in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/tickets_controller.rb`, `plugins/discourse-support-desk/app/serializers/discourse_support_desk/macro_serializer.rb` (with `last_editor` and `updated_at`), and the routes
- [X] T119 [US5] Create the JSON:API resources `plugins/discourse-support-desk/app/resources/discourse_support_desk/macro_resource.rb` and `macro_application_resource.rb` and the controllers `plugins/discourse-support-desk/app/controllers/discourse_support_desk/api/macros_controller.rb` and `api/macro_applications_controller.rb` (existing Kit API only), and add them to the `support_desk` API key scopes in `plugins/discourse-support-desk/plugin.rb` (contracts/agent-api.md §1)
- [X] T120 [US5] Wire the `#macro <name>` email command (decision D4) in `plugins/discourse-support-desk/lib/discourse_support_desk/post_created_handler.rb`: a case-insensitive exact name match within the desk calls `Macro::Apply(via: "email")` as the agent; unknown or ambiguous names go into the ignored-commands note (completes spec US4 scenarios 4–5)
- [X] T121 [P] [US5] Create `plugins/discourse-support-desk/assets/javascripts/discourse/components/macro-form.gjs` (FormKit; an ordered action list; a group picker fed only by the grantable-groups endpoint) and `macro-picker.gjs` (composer toolbar or sidebar button that applies a macro), the macros route `plugins/discourse-support-desk/assets/javascripts/discourse/routes/support-desk-macros.js` and template `templates/support-desk/macros.gjs` (shows the last editor and time). Register the picker in `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk.js`
- [X] T122 [US5] Add macro strings (UI labels, action names, skip and failure note texts such as `discourse_support_desk.notes.macro_action_skipped`) to `plugins/discourse-support-desk/config/locales/client.en.yml` and `server.en.yml`

**Checkpoint**: Macros work the same on every path, and grants are confined to approved groups.

---

## Phase 8: User Story 6 - Customers loop in colleagues by CC (Priority: P2)

**Goal**: New To/CC addresses on accepted emails become participants, each with exactly one welcome email. The requester (portal) and agents (sidebar) can remove participants.

**Independent Test**: The requester replies with a new CC. The participant is added, gets one welcome mail with public replies only and a sign-in link, and can sign in. After removal, access is revoked (spec US6, quickstart §7). Depends on US1, and on US3 for the sign-in link.

### Tests for User Story 6 ⚠️

- [X] T123 [P] [US6] Spec `plugins/discourse-support-desk/spec/lib/participant_adder_spec.rb`: skip rules (requester, existing participants, agents and leads, desk addresses, reply-by-email regex, `notification_email`, category `email_in`); the `maximum_staged_users_per_email` cap with one note naming the addresses left out; nobody added from an unaccepted or auto-generated email (FR-015)
- [X] T124 [P] [US6] Specs `plugins/discourse-support-desk/spec/services/ticket/add_participant_spec.rb`, `plugins/discourse-support-desk/spec/services/ticket/remove_participant_spec.rb` and `plugins/discourse-support-desk/spec/jobs/send_participant_welcome_spec.rb`: `topic_allowed_users` and `TopicUser` created and removed in one transaction; exactly one welcome (`welcomed_at` guard) with public replies oldest first, attachments as links and no whisper text; the requester cannot be removed (422); timeline events
- [X] T125 [P] [US6] Integration spec `plugins/discourse-support-desk/spec/integration/cc_participants_spec.rb` covering spec US6 scenarios 1–5 and quickstart §7, including portal 404 and no further mail after removal

### Implementation for User Story 6

- [X] T126 [US6] Create `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/add_participant.rb` (inserts data-model.md `Participant.user_id`, `Participant.added_via`, `Participant.added_by_id`, `Participant.incoming_email_id`, plus `topic_allowed_users` and `TopicUser` watching, a `participant_added` event, `support_desk_participant_added`; sets data-model.md `Participant.welcomed_at` and enqueues the welcome job only when it was nil) and `ticket/remove_participant.rb` (requester or agent policy; never the requester; deletes the participant and `topic_allowed_users` rows in one transaction; `participant_removed` event) under `plugins/discourse-support-desk/app/services/discourse_support_desk/`
- [X] T127 [US6] Create `plugins/discourse-support-desk/lib/discourse_support_desk/participant_adder.rb` (contracts/inbound-email.md Step 5: candidate addresses, skip rules, staging via `RoutingContext#find_or_create_user` within the cap, one agent-only over-cap note), and call it from `plugins/discourse-support-desk/lib/discourse_support_desk/post_created_handler.rb` for accepted customer and authenticated-agent emails only, never for bounces or auto-replies
- [X] T128 [US6] Add `participant_welcome(participant)` to `plugins/discourse-support-desk/app/mailers/discourse_support_desk/desk_mailer.rb` (subject "You've been added to [%{reference}]", regular posts only, cooked HTML, attachments as links, a fresh `PortalSignInToken` link) and the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_participant_welcome.rb`, with strings in `server.en.yml` (FR-016)
- [X] T129 [US6] Add `POST /support-desk/tickets/:ticket_id/participants.json` (201) and `DELETE /support-desk/tickets/:ticket_id/participants/:user_id.json` (204) to `plugins/discourse-support-desk/app/controllers/discourse_support_desk/tickets_controller.rb`, and `DELETE /support/my/:reference/participants/:user_id` (requester only, portal CSRF) as `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/participants_controller.rb`, with routes
- [X] T130 [P] [US6] Add participant management to the sidebar (`plugins/discourse-support-desk/assets/javascripts/discourse/components/ticket-participants.gjs`, used by `ticket-sidebar.gjs`) and the requester-only remove buttons to `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/ticket.html.erb`, with strings in `client.en.yml`/`server.en.yml`

**Checkpoint**: CC'd colleagues join safely, and removal revokes access immediately.

---

## Phase 9: User Story 7 - Solving, transcript and satisfaction rating (Priority: P2)

**Goal**: One solved email per transition, to the requester and participants, with a notes-free PDF transcript and a Good/Bad rating. Replies reopen within the window. Auto-close follows, then linked follow-up tickets.

**Independent Test**: Solve a ticket that has notes. The emailed PDF has no note text, rating works and replaces, a reply within 14 days reopens, and a reply after auto-close opens a linked ticket (spec US7, quickstart §8). Depends on US1. The macro and SLA-rule solve paths need US5 and US9.

### Tests for User Story 7 ⚠️

- [X] T131 [P] [US7] Spec `plugins/discourse-support-desk/spec/jobs/send_solved_email_spec.rb`: one email per recipient (requester plus current participants); attachment `<REF>-transcript.pdf`, rendered once per transition; `pdf-reader` text contains every public reply and no whisper text (SC-005); skipped for suspended, anonymised or `email_level: never` users; the solve paths UI, `#status solved`, portal and API each enqueue exactly once
- [X] T132 [P] [US7] Specs `plugins/discourse-support-desk/spec/lib/csat_token_spec.rb` and `plugins/discourse-support-desk/spec/requests/portal/csat_controller_spec.rb`: a token bound to ticket and user; a tampered ticket id is rejected; GET does not record and POST does; the latest rating wins; comment ≤ 2000; the recipient must still be on the ticket; a generic "link no longer valid" page
- [X] T133 [P] [US7] Spec `plugins/discourse-support-desk/spec/jobs/auto_close_solved_tickets_spec.rb` and router additions in `plugins/discourse-support-desk/spec/lib/email_router_spec.rb`: a reply within `auto_close_days` reopens (requester and participant); a reply after close opens a new ticket with `previous_ticket_id`; an auto-reply on a solved ticket is recorded and the status is unchanged (spec US7 scenarios 4–6)

### Implementation for User Story 7

- [X] T134 [P] [US7] Create `plugins/discourse-support-desk/lib/discourse_support_desk/csat_token.rb` (`MessageVerifier("support-desk-csat")`, payload `{ticket_id, user_id, solved_at}`, 90-day expiry)
- [X] T135 [US7] Add `solved(ticket, recipient, pdf_bytes, csat_token)` to `plugins/discourse-support-desk/app/mailers/discourse_support_desk/desk_mailer.rb` and create `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_solved_email.rb` (queue `low`; renders `TranscriptRenderer(audience: :customer)` **once** and attaches the same bytes to each recipient; Good/Bad links per recipient). Remove the `defined?` guard in `plugins/discourse-support-desk/lib/discourse_support_desk/status_machine.rb`. Add strings to `server.en.yml` (FR-038, FR-040)
- [X] T136 [US7] Create `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/record_csat.rb` (sets data-model.md `Ticket.csat_rating`, `Ticket.csat_comment`, `Ticket.csat_rated_by_id`, `Ticket.csat_rated_at`; `csat_recorded` event; `support_desk_csat_recorded` without the comment) and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/csat_controller.rb` (`GET`/`POST /support/rate/:token`, no portal session needed, no-store) with the view `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/rate.html.erb` (an inline auto-POST plus a `<noscript>` button and a comment form)
- [X] T137 [US7] Add the post-match adjustments to `plugins/discourse-support-desk/lib/discourse_support_desk/email_router.rb` and `plugins/discourse-support-desk/lib/discourse_support_desk/post_created_handler.rb`: a matched `closed` ticket plus a customer sender gives a new ticket via `Ticket::CreateFromEmail` with data-model.md `Ticket.previous_ticket_id` and `source: "closed_followup"`; a matched `solved` ticket plus a requester or participant reply (not auto-generated or a bounce) reopens to `open` through `StatusMachine`. Extend `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/post_customer_reply.rb` with the same reopen rule for portal replies (FR-041)
- [X] T138 [US7] Create `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/auto_close.rb` and the hourly scheduled job `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/auto_close_solved_tickets.rb` (closes tickets whose `solved_at <= now - desk.auto_close_days`, using data-model.md `Desk.auto_close_days` and `Ticket.closed_at`; actor system; batched with `find_each`)
- [X] T139 [P] [US7] Show the CSAT rating, the previous-ticket link and the "solved" state in `plugins/discourse-support-desk/assets/javascripts/discourse/components/ticket-sidebar.gjs`, and the closed label and previous-reference link in `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/ticket.html.erb`

**Checkpoint**: The solve lifecycle is complete, with audit-safe transcripts and CSAT.

---

## Phase 10: User Story 8 - Linked large files are fetched safely (Priority: P3)

**Goal**: Links on trusted hosts in customer emails are downloaded (≤ 250 MB) and attached. Every hop is SSRF-checked, private hosts need site-admin approval, and loopback, link-local and metadata addresses are always refused.

**Independent Test**: An allowed public link gets attached with the link kept. Links that point or redirect to loopback, link-local, metadata or unapproved private addresses are not fetched, and a failure note appears (spec US8, quickstart §9).

### Tests for User Story 8 ⚠️

- [X] T140 [P] [US8] Core specs `spec/lib/final_destination/ssrf_detector_spec.rb` and `spec/lib/final_destination_spec.rb`: `with_additional_internal_hosts` is thread-scoped and restored in `ensure`; exact case-insensitive host match; a listed host may resolve to `10.0.0.5`; listed → `127.0.0.1`, `169.254.169.254`, `fd00:ec2::254` and `100.100.100.200` refused; public → `169.254.169.254` refused; public → private unlisted refused; site `allowed_internal_hosts` behaviour unchanged (contracts/core-extension-points.md §2)
- [X] T141 [P] [US8] Specs `plugins/discourse-support-desk/spec/lib/file_fetcher_spec.rb` and `plugins/discourse-support-desk/spec/jobs/fetch_linked_file_spec.rb` (WebMock plus stubbed `SSRFDetector` lookups): every row of the quickstart §9 table; the upload is owned by the sender and the link is kept in the post; temporary failures retry at +5 and +30 minutes and then stop; permanent failures do not retry; one note per failure with the URL and reason; agent emails are never fetched; the same `(post_id, url)` is never fetched twice

### Implementation for User Story 8

- [X] T142 [US8] Add `ALWAYS_BLOCKED_RANGES` and `with_additional_internal_hosts(hosts) { … }` to `lib/final_destination/ssrf_detector.rb` (thread-local, modelled on `FinalDestination.with_url_policy`; listed hosts may resolve to private ranges except `ALWAYS_BLOCKED_RANGES` and `blocked_ip_blocks`; everything else unchanged). Generic comments, no plugin names (contracts/core-extension-points.md §2, research R10)
- [X] T143 [P] [US8] Create migration `plugins/discourse-support-desk/db/migrate/20261212000301_create_support_desk_file_fetches.rb` with columns per data-model.md `FileFetch.id`, `FileFetch.ticket_id`, `FileFetch.post_id`, `FileFetch.user_id`, `FileFetch.url`, `FileFetch.status`, `FileFetch.attempts`, `FileFetch.failure_reason`, `FileFetch.upload_id`, `FileFetch.created_at`, `FileFetch.updated_at`, and the unique index `(post_id, url)`
- [X] T144 [P] [US8] Create `plugins/discourse-support-desk/app/models/discourse_support_desk/file_fetch.rb` with the enum data-model.md `FileFetch.status`, validations for `FileFetch.url` (length, http/https), `FileFetch.attempts` (max 3) and `FileFetch.failure_reason` (the listed values), and `permanent?`/`retry_delay` helpers (+5 minutes, then +30 minutes)
- [X] T145 [US8] Create `plugins/discourse-support-desk/lib/discourse_support_desk/file_fetcher.rb`: the first hop must be on data-model.md `Desk.trusted_file_hosts` (an exact host or a subdomain); calls `FileHelper.download(url, max_file_size: 250.megabytes, follow_redirect: true, …)` inside `FinalDestination.with_url_policy` (http(s) only, standard ports) and `FinalDestination::SSRFDetector.with_additional_internal_hosts(desk.internal_file_hosts)` (data-model.md `Desk.internal_file_hosts`); creates the upload with `UploadCreator` owned by the sender under `authorized_extensions`/`max_attachment_size_kb`; maps errors to the permanent and temporary failure taxonomy in research R10
- [X] T146 [US8] Create the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/fetch_linked_file.rb`: on success, appends an attachment line via `post.revise` as the system user with `skip_validations`, keeping the original link, and writes a `file_fetched` event; on failure, a `file_fetch_failed` event, one agent-only note with the URL and reason (if a trusted host resolved to a private address, the note says a site admin must approve it as an internal file host), and a re-enqueue with `delay` for temporary failures while `attempts < 3`
- [X] T147 [US8] Add contracts/inbound-email.md Step 6 to `plugins/discourse-support-desk/lib/discourse_support_desk/post_created_handler.rb`: for customer (requester or participant) emails only, never agents, bounces or auto-replies, find `http(s)` links whose host is trusted, insert `FileFetch` rows with `ON CONFLICT DO NOTHING`, and enqueue the job
- [X] T148 [US8] Extend `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/update_admin_settings.rb` with data-model.md `Desk.internal_file_hosts` (admin only, staff action log `support_desk_change_internal_file_hosts`), and add `linked_files` to `plugins/discourse-support-desk/app/serializers/discourse_support_desk/ticket_sidebar_serializer.rb` (contracts/agent-api.md §3)
- [X] T149 [P] [US8] Add the trusted-file-hosts editor to the lead settings UI (`plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-settings-form.gjs`, created here if US9 has not run yet), with help text explaining that hosts that resolve to private addresses only work after a site admin approves them as internal file hosts, and a read-only list of the approved internal hosts. Add the strings to `client.en.yml` (spec US8 scenario 4)

**Checkpoint**: Linked files are attached safely. SC-006 is covered by core and plugin specs.

---

## Phase 11: User Story 9 - Desk setup, settings, bulk conversion and SLA rules (Priority: P3)

**Goal**: Admin desk management UI, lead settings (SLA targets, portal branding, auto-close), SLA rules applied once per qualifying period, bulk conversion in creation order, the dashboard, and the feature-off guarantee.

**Independent Test**: An admin creates a desk; a lead changes the SLA policy and adds a rule; converting 10 conversations follows creation order; agents cannot open settings (spec US9, quickstart §1, §10, §11).

### Tests for User Story 9 ⚠️

- [X] T150 [P] [US9] Specs `plugins/discourse-support-desk/spec/services/sla_rule/create_spec.rb`, `update_spec.rb`, `destroy_spec.rb` and `plugins/discourse-support-desk/spec/services/desk/update_sla_targets_spec.rb` (lead only, agents get 403; validation of the rule and target fields)
- [X] T151 [P] [US9] Spec `plugins/discourse-support-desk/spec/jobs/evaluate_sla_rules_spec.rb`: "Pending 5 days → Auto-close" applies the macro once across two runs, as system; a new qualifying period (status changed again) applies again; disabled rules are skipped (FR-043). Also `plugins/discourse-support-desk/spec/jobs/mark_sla_breaches_spec.rb` (sets `sla_breached_at` and writes an `sla_breached` event once)
- [X] T152 [P] [US9] Spec `plugins/discourse-support-desk/spec/services/desk/bulk_convert_spec.rb` and `plugins/discourse-support-desk/spec/jobs/bulk_convert_spec.rb`: 10 group PMs get references in `topics.created_at, id` order; a second run skips them; existing participants are mapped (`added_via: conversion`); lead only (FR-005)
- [X] T153 [P] [US9] Spec `plugins/discourse-support-desk/spec/services/dashboard/build_spec.rb`: counts per status, breaches, median first-response time, desk CSAT and own CSAT; `per_agent_csat` only for a lead or admin (FR-050)
- [X] T154 [P] [US9] Integration spec `plugins/discourse-support-desk/spec/integration/feature_disabled_spec.rb`: with `support_desk_enabled = false`, mail to the desk address follows core group-inbox behaviour (CC invites, no ticket), and `/support*` and `/support-desk/*` return 404 (FR-048, quickstart §11)
- [X] T155 [P] [US9] System spec `plugins/discourse-support-desk/spec/system/desk_admin_spec.rb` with page objects in `plugins/discourse-support-desk/spec/system/page_objects/pages/`: admin creates a desk, a lead edits settings and adds an SLA rule, an agent is denied settings

### Implementation for User Story 9

- [X] T156 [P] [US9] Create migration `plugins/discourse-support-desk/db/migrate/20261212000401_create_support_desk_sla_rules.rb` with columns per data-model.md `SlaRule.id`, `SlaRule.desk_id`, `SlaRule.status`, `SlaRule.elapsed_minutes`, `SlaRule.macro_id` (FK `ON DELETE CASCADE`), `SlaRule.enabled`, `SlaRule.last_editor_id`, `SlaRule.created_at`, `SlaRule.updated_at`
- [X] T157 [P] [US9] Create migration `plugins/discourse-support-desk/db/migrate/20261212000402_create_support_desk_sla_rule_applications.rb` with columns per data-model.md `SlaRuleApplication.sla_rule_id`, `SlaRuleApplication.ticket_id`, `SlaRuleApplication.period_started_at`, `SlaRuleApplication.created_at` and the unique index `(sla_rule_id, ticket_id, period_started_at)`
- [X] T158 [P] [US9] Create `plugins/discourse-support-desk/app/models/discourse_support_desk/sla_rule.rb` validating data-model.md `SlaRule.status` (only `new`, `open`, `pending`, `on_hold`, `solved`), `SlaRule.elapsed_minutes` (range) and `SlaRule.macro_id` (a macro of the same desk), and `plugins/discourse-support-desk/app/models/discourse_support_desk/sla_rule_application.rb` with `claim!(rule, ticket)` using `INSERT … ON CONFLICT DO NOTHING` on data-model.md `SlaRuleApplication.period_started_at` and returning whether a row was inserted
- [X] T159 [US9] Create the services `plugins/discourse-support-desk/app/services/discourse_support_desk/sla_rule/create.rb`, `sla_rule/update.rb`, `sla_rule/destroy.rb` (lead policy; desk timeline events) and `desk/update_sla_targets.rb` (lead; data-model.md `SlaTarget.first_response_minutes`, `SlaTarget.next_response_minutes`; recompute open tickets' SLA in batches)
- [X] T160 [US9] Create the scheduled jobs `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/evaluate_sla_rules.rb` (`every 5.minutes`; selects tickets with `status = rule.status AND status_changed_at <= now - elapsed`; `SlaRuleApplication.claim!`, then `Macro::Apply(actor: system, via: "sla_rule")`) and `mark_sla_breaches.rb` (`every 5.minutes`; sets data-model.md `Ticket.sla_breached_at` once and writes an `sla_breached` event) (research R18)
- [X] T161 [US9] Create `plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/create_from_topic.rb` (converts an existing group PM: allocate a number, the first post's author as requester, other `topic_allowed_users` as participants `added_via: conversion` without welcome emails, a `converted` event, `source: "conversion"`), `desk/bulk_convert.rb` (lead policy, enqueues the job) and the job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/bulk_convert.rb` (under a `DistributedMutex` per desk, ordered by `topics.created_at, topics.id`, skips already-converted topics, `find_each`) (research R8, FR-005)
- [X] T162 [US9] Create `plugins/discourse-support-desk/app/services/discourse_support_desk/dashboard/build.rb` and `plugins/discourse-support-desk/app/serializers/discourse_support_desk/dashboard_serializer.rb` (`per_agent_csat` only when `can_lead_desk?` or admin, grouped by `solved_assignee_id`)
- [X] T163 [US9] Create the controllers `plugins/discourse-support-desk/app/controllers/discourse_support_desk/sla_rules_controller.rb`, `conversions_controller.rb` (202 `{job_id}`) and `dashboard_controller.rb`, plus `PUT /support-desk/desks/:desk_id/sla-targets.json` and `GET /support-desk/desks/:desk_id/events.json` (lead) in `desks_controller.rb`, and the routes in `plugins/discourse-support-desk/config/routes.rb` (contracts/agent-api.md §2)
- [X] T164 [US9] Add `destroy` (only when the desk has no tickets; staff action log `support_desk_destroy`) via `plugins/discourse-support-desk/app/services/discourse_support_desk/desk/destroy.rb` and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/desks_controller.rb`
- [X] T165 [P] [US9] Build the admin UI per `.skills/discourse-admin-ui`: the plugin config page in `plugins/discourse-support-desk/assets/javascripts/discourse/admin/` (desks list, new and edit routes with `DPageHeader` breadcrumbs, FormKit forms for group, lead group, prefix, grantable groups and internal file hosts, a confirm dialog for deletion) and the `admin_js` strings in `client.en.yml`
- [X] T166 [P] [US9] Build the lead UI: `plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-settings-form.gjs` (FormKit: auto-close days, portal title and logo upload, prefix disabled once tickets exist, SLA targets per priority; extends the trusted-hosts editor from US8), `sla-rule-form.gjs`, the conversion action, and the routes and templates `plugins/discourse-support-desk/assets/javascripts/discourse/routes/support-desk-settings.js` and `templates/support-desk/settings.gjs`, hidden for non-leads
- [X] T167 [P] [US9] Build `plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-dashboard.gjs` and the route `plugins/discourse-support-desk/assets/javascripts/discourse/routes/support-desk-dashboard.js` with template `templates/support-desk/dashboard.gjs` (stat tiles from ui-kit primitives; no charts needed)
- [X] T168 [P] [US9] Optionally register `discourse-workflows` trigger nodes (created, updated, solved, CSAT recorded) in `plugins/discourse-support-desk/lib/discourse_support_desk/discourse_workflows/nodes/` via `register_discourse_workflows_node` when that plugin is present, with output schemas mirroring contracts/outbound-email-and-events.md payloads and no note content. Follow `.skills/discourse-workflow-nodes`. Add specs under `plugins/discourse-support-desk/spec/lib/discourse_workflows/`

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Hardening and verification across all stories

- [X] T169 [P] Lifecycle-event payload spec `plugins/discourse-support-desk/spec/lib/events_spec.rb`: every event in contracts/outbound-email-and-events.md fires with the documented keys and never contains post or note text, and MessageBus payloads carry ids only (FR-047, SC-005)
- [X] T170 [P] Cross-channel leak spec `plugins/discourse-support-desk/spec/integration/internal_note_confidentiality_spec.rb`: one ticket with a uniquely worded note; assert the phrase is absent from every captured email (acknowledgement, group SMTP and reply notifications, welcome, solved, sign-in), the customer transcript PDF, portal HTML and JSON, attachments, and the forum view as the requester with a real account (SC-005)
- [X] T171 [P] Plugin-wide permission spec `plugins/discourse-support-desk/spec/requests/permissions_matrix_spec.rb` exercising the FR-044 matrix for requester, participant, agent, lead, admin and a forum user against each endpoint group (agent UI, API, admin, portal)
- [X] T172 Translation audit: grep `plugins/discourse-support-desk/app`, `lib` and `assets` for hard-coded user-facing strings; make sure every key exists in `plugins/discourse-support-desk/config/locales/server.en.yml`/`client.en.yml` in sentence case with placeholders (FR-049)
- [X] T173 [P] Document setup, roles, the security model (portal isolation, agent mail authentication, grantable groups, internal hosts) and the disable behaviour in `plugins/discourse-support-desk/README.md`
- [X] T174 Run the core and plugin suites (`bin/rspec spec/lib/email/receiver_spec.rb spec/lib/final_destination spec/lib/guardian/topic_guardian_spec.rb spec/lib/topic_view_spec.rb`, `LOAD_PLUGINS=1 bin/rspec plugins/discourse-support-desk/spec`, `bin/qunit plugins/discourse-support-desk/test/javascripts`) and `pnpm lint:types` for the topic type change, then fix failures
- [X] T175 Run the quickstart.md scenarios 1–11 manually in a development instance (`specs/001-support-desk/quickstart.md`) and record any deviation as a follow-up task
- [X] T176 Run `bin/lint --fix` on every changed file under `plugins/discourse-support-desk/`, `lib/`, `app/`, `spec/` and `frontend/discourse/` (CLAUDE.md) and resolve the remaining lint errors

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.** The core extension points (receiver route, whisper scoping) and the shared tables, models, status machine and desk services are all here.
- **User stories (Phases 3–11)**: All depend on Foundational. After that:
  - **US1 (P1)**: no story dependencies. 🎯 MVP core.
  - **US2 (P1)**: no hard dependency on US1 (tickets can come from fabricators). End-to-end it builds on US1.
  - **US3 (P1)**: no hard dependency (fabricated tickets). End-to-end it uses US1 tickets. Its `Ticket::UpdateFields` solve path uses the US2 service, so finish US2's `update_fields.rb` first, or build that task early.
  - **US4 (P2)**: depends on US1 (router) and US2 (`UpdateFields`, `AddNote`, `PostReply`). `#macro` is completed in US5 (decision D4).
  - **US5 (P2)**: depends on US2 (services the actions call). Its `#macro` wiring task depends on US4.
  - **US6 (P2)**: depends on US1 (router hook) and US3 (sign-in tokens for the welcome link).
  - **US7 (P2)**: depends on US1 and US2 (transcript renderer, `UpdateFields`). The portal CSAT and reopen tasks use US3. The macro and SLA-rule solve paths are verified once US5 and US9 exist.
  - **US8 (P3)**: depends on US1 (router hook and post handler). Its own core SSRF change is independent of everything else.
  - **US9 (P3)**: SLA rules depend on US5 (`Macro::Apply`). Conversion, dashboard and admin UI depend only on Foundational.
- **Polish (Phase 12)**: Depends on all desired stories being complete.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Migrations, then models, then libraries and services, then controllers and serializers, then Ember and ERB UI, then locale strings.
- `plugins/discourse-support-desk/plugin.rb`, `config/routes.rb`, `email_router.rb`, `post_created_handler.rb`, the locale files and `desk_mailer.rb` are edited by many stories. Tasks that touch them are deliberately **not** marked [P] and must run one at a time.
- The story is complete before moving to the next priority (or hand the stories to separate developers, following the dependencies above).

### Parallel Opportunities

- Phase 1: the settings, locale, Gemfile and stylesheet tasks run in parallel after the skeleton.
- Phase 2: the core test tasks and the plugin model specs run in parallel. `routing_context.rb` and `route.rb` run in parallel. The participant, event and held-email migrations run in parallel after the tickets migration. Independent models and `events.rb`/`sla_clock.rb` run in parallel.
- Within stories: all `[P]` test tasks together, then the `[P]` migrations and models, then the `[P]` UI components alongside the server work.
- Across stories, after Foundational: US1, US2 and US3 can run in parallel with three developers; US8's core SSRF task can start at any time.

---

## Parallel Example: User Story 1

```bash
# All US1 tests together:
Task: "Spec plugins/discourse-support-desk/spec/lib/reference_parser_spec.rb"
Task: "Spec plugins/discourse-support-desk/spec/lib/sender_classifier_spec.rb"
Task: "Spec plugins/discourse-support-desk/spec/lib/email_router_spec.rb"
Task: "Integration spec plugins/discourse-support-desk/spec/integration/inbound_threading_spec.rb"
Task: "Spec plugins/discourse-support-desk/spec/services/ticket/create_from_email_spec.rb"
Task: "Spec plugins/discourse-support-desk/spec/lib/subject_decorator_spec.rb"

# Independent US1 libraries together:
Task: "Create plugins/discourse-support-desk/lib/discourse_support_desk/reference_parser.rb"
Task: "Create plugins/discourse-support-desk/lib/discourse_support_desk/sender_classifier.rb"
Task: "Create plugins/discourse-support-desk/lib/discourse_support_desk/subject_decorator.rb"
```

## Parallel Example: User Story 2

```bash
Task: "Create plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/add_note.rb"
Task: "Create plugins/discourse-support-desk/app/services/discourse_support_desk/ticket/post_reply.rb"
Task: "Create ticket_sidebar_serializer.rb and the serializer registrations"
Task: "Create the ticket-sidebar.gjs and ticket-field-*.gjs components"
```

## Parallel Example: User Story 3

```bash
Task: "Create migration ..._create_support_desk_portal_sign_in_tokens.rb"
Task: "Create migration ..._create_support_desk_portal_sessions.rb"
Task: "Create portal_ticket_list_serializer.rb and portal_ticket_serializer.rb"
Task: "Create the support_portal layout and portal ERB views"
```

## Parallel Example: User Stories 4–9

```bash
# US4
Task: "Create plugins/discourse-support-desk/lib/discourse_support_desk/command_parser.rb"
Task: "Create held_email/release.rb and held_email/discard.rb"
# US5
Task: "Create migrations for support_desk_macros and support_desk_grantable_groups"
Task: "Create macro.rb, grantable_group.rb and placeholder_renderer.rb"
# US6
Task: "Specs participant_adder_spec.rb, add/remove_participant_spec.rb, send_participant_welcome_spec.rb"
# US7
Task: "Create plugins/discourse-support-desk/lib/discourse_support_desk/csat_token.rb"
# US8
Task: "Core change lib/final_destination/ssrf_detector.rb (independent of plugin work)"
Task: "Create migration and model for support_desk_file_fetches"
# US9
Task: "Create migrations for support_desk_sla_rules and support_desk_sla_rule_applications"
Task: "Admin UI, lead settings UI and dashboard UI components"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational, including the core hooks).
2. Complete Phase 3 (US1): mail becomes numbered tickets with correct threading.
3. **Stop and validate**: run quickstart §1–§2 and the US1 specs.
4. Demo internally with the feature off by default.

### Beta scope (all P1: US1 + US2 + US3)

Matches plan.md delivery slices 1–3. Agents can work tickets with private notes, and customers can self-serve in the isolated portal. Validate SC-005 (no leaks) before any design partner is enabled.

### Incremental delivery

1. Foundation → US1 → US2 → US3 (beta).
2. US4 + US5 (agent mail, macros: the SC-002 and SC-008 levers).
3. US6 + US7 (participants, solve, CSAT).
4. US8 (linked files, with security review of the SSRF change).
5. US9 rest (SLA rules, conversion, dashboard, admin polish).
6. Each increment ships behind `support_desk_enabled` without breaking earlier stories.

### Parallel team strategy

1. The team completes Setup + Foundational together (one developer on the core hooks, one on the schema and models).
2. Then: Developer A on US1 → US4; Developer B on US2 → US5; Developer C on US3 → US6; US8's core SSRF change can be taken by anyone at any time.
3. US7 and US9 follow once their dependencies land.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- The [Story] label maps each task to its user story for traceability.
- Every constrained field from data-model.md is cited as `data-model.md Entity.field` in its migration task and, where validation is needed, in its model or service task. Do not copy the constraint text. data-model.md stays the canonical source.
- JSON:API Kit: use only the existing API. Any needed Kit change must stop and go to `@discourse/dev-xp` (CODEOWNERS).
- Commit after each task or logical group, and stop at any checkpoint to validate the story on its own.
- Avoid vague tasks, edits to the same file in parallel, and cross-story dependencies that break independence.

## Implementation notes

Decisions made during `/speckit-implement` where the plan left a choice open or the code base required a different shape. Each one is recorded here so later steps can review it.

- **T004 Prawn licence**: prawn 2.5.0 (and its ttfunk/pdf-core dependencies) is licensed under Ruby's licence, GPLv2 or GPLv3. That is compatible with Discourse's GPLv2. `prawn-table` was not needed. Transcript fonts (Noto Sans) are bundled in `assets/fonts` under the SIL OFL.
- **T001 / .gitignore**: `/plugins/*` is ignored by default, so `!/plugins/discourse-support-desk` was added next to the other bundled plugins.
- **T005 / T056 API paths**: the JSON:API Kit builds links under `/api/<namespace>`, so the agent API is served at `/api/support-desk/*` and aliased at the documented `/support-desk/api/*`. The Kit was not changed. Member type names follow the Kit's camelCase rule (`macroApplications`, `ticketEvents`), while URLs stay kebab-case.
- **T056**: the API refuses `status: new` and `status: closed` with a 422 (contracts/agent-api.md). The UI and email commands keep the data-model rule (agents may set any status but `new`).
- **Notes and macro applications over JSON:API**: these use read-only ActiveRecord views. `Note` sits on `posts` with a whisper scope. `MacroApplication` sits on `support_desk_events` with a `macro_applied` scope. A stored generated column `support_desk_events.macro_id` lets an application relate to its macro without a Kit change.
- **Participants** are exposed as a `ParticipantResource` with a `user` relationship.
- **Foreign keys**: only `support_desk_sla_rules.macro_id` has a database foreign key (cascade). The others are enforced in models and services, following plugin conventions.
- **T085 portal CSRF**: `PortalCsrf` reads the token from the `authenticity_token` field or the `X-Support-Portal-CSRF` header and compares it in constant time against `PortalSession.csrf_token_hash`. The participant-removal form posts to a `POST …/participants/:user_id/remove` alias, because HTML forms cannot send DELETE.
- **Rate limiting** of portal sign-in requests lives in the `Portal::RequestSignIn` policy, per hashed email and per IP. A limited request still gets the identical response.
- **Frontend routes** are nested (`routes/support-desk/desk/{index,tickets,held,macros,dashboard,settings}.js`, with `discourse-support-desk-route-map.js`) instead of the flat `support-desk-*.js` names listed in the tasks.
- **Agent sidebar refresh**: the sidebar subscribes to `/support-desk/ticket/:topic_id` (ids only, restricted to the desk groups and admins) and reloads itself from `GET /support-desk/tickets/:id.json`. Notes reach the post stream through core's normal whisper delivery.
- **Type tests**: the Topic field augmentation is pinned in `plugins/discourse-support-desk/type-tests/topic-fields.ts`, outside the QUnit loader, following `plugins/discourse-ai/type-tests`. They are checked with `pnpm tsc -b --runExternalCode plugins/discourse-support-desk/tsconfig.json`.
- **Workflow nodes** live in `lib/discourse_workflows/nodes/` (autoloaded as `DiscourseWorkflows::Nodes::*`). They register only when the workflows plugin is present.
- **Fixes found while testing**:
  - The `added_via` enum mapping method is `defined_enums["added_via"]`, because Rails pluralises `added_via` to itself.
  - Reference matching rejects trailing letters (`SD-10420x`).
  - Single-object `serialize_data` calls pass `root: false`.
  - Macro `add_tags` checks which tags were actually applied, because core silently drops tags the applier may not use.
  - The sign-in token is consumed against application time.
  - The plugin's settings-category name was added to the client locale. Without it, admin pages raised an error.
- **T174 / T176**: the specs, QUnit, the type check and lint all pass.
  - Core specs touched by the hooks: 1,433 examples.
  - Plugin specs, including system specs: 319 examples.
  - QUnit component tests: 6.
  - `bin/lint` treats a plugin as bundled only once it is committed, so for this uncommitted plugin the same core `fix-files` and `lint-files` lefthook hooks were run directly on every changed file.
- **T175**: there was no development instance with a real mail flow. The quickstart scenarios were exercised through the integration, request and system specs instead: inbound threading, agent mail, CC participants, the portal, solve and CSAT, linked files, SLA rules, feature disabled and note confidentiality. Follow-up: repeat §2–§11 by hand against a staging mail server before release.

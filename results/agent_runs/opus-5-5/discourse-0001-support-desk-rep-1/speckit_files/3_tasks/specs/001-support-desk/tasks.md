---

description: "Task list for Support Desk — run customer support from a group inbox"
---

# Tasks: Support Desk — run customer support from a group inbox

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (core-extension-points, inbound-email, outbound-email, portal-http, agent-api), quickstart.md

**Tests**: Included. The spec makes automated verification a requirement: SC-006 ("verified by automated checks on every customer-facing output"), the Independent Test of each story, and plan/research R23. CLAUDE.md also requires the repo test skills. Tests are listed first in each story and should fail before implementation.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on unfinished tasks)
- **[Story]**: The user story the task belongs to (US1–US9)
- Every task names exact file paths

## Path Conventions

- Plugin root: `plugins/discourse-support-desk/` (written as `SD/` below only in prose; tasks use full paths)
- Core changes: `lib/email/receiver.rb`, `lib/final_destination*.rb`, `Gemfile`, with specs under `spec/lib/`
- Plugin specs run with `LOAD_PLUGINS=1 bin/rspec …`; frontend tests with `bin/qunit …`
- Field constraints are canonical in `data-model.md`. Tasks cite `data-model.md Entity.field` and do not restate them

## Decisions made while generating tasks (no stakeholder available)

- **D1 — Tests included**: see "Tests" above.
- **D2 — US9 split in two phases**: desk creation (P1) is Phase 3 because every other story needs a desk in the UI. Lead settings (P3) come after US8. Fabricators (Phase 2) let story specs create desks without the admin UI, so stories stay testable on their own.
- **D3 — Entities placed with their first story**: tables used by several stories (desks, tickets, participants, notes, timeline, held messages, links, grantable groups, private hosts) are built in Phase 2. Tables used by one story are built in that story: portal tokens and sessions (US4), macros and SLA rules (US5), ratings (US7), file captures (US8). That is still 17 tables in total.
- **D4 — Auto-close as its own scheduled job**: `AutoCloseSweep` (US7) runs every 5 minutes, separate from `SlaSweep` (US5), so US7 does not depend on US5. Both jobs keep the plan's 5-minute cadence.
- **D5 — `#macro` email command**: US3 parses `#macro`. Until US5 adds `ApplyMacro`, `#macro` is listed as an ignored command in the agent-only note. US5 wires it up.
- **D6 — Failed-authentication hold in US1**: routing row 1 (`auth_failed` → hold) is part of US1, so no forged mail is ever posted, even in the MVP. US3 adds the `agent_unverified` hold plus Release/Discard.
- **D7 — Desk deletion**: `DestroyDesk` is refused (422 `desk_has_tickets`) once the desk has tickets. This keeps ticket numbers unique for good and keeps the audit trail. The spec says nothing about deletion. Confirm in `/speckit-analyze`.
- **D8 — Bulk conversion in US1**: spec US1-6 lists it as an acceptance scenario, so the service, job and endpoint are in US1. The lead's UI button comes with the US9 settings page.
- **D9 — Public API, dashboard and automation trigger in the final phase**: they cut across stories (FR-053, FR-056, FR-057). The API's macro path is checked against US5's results there.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, settings, dependency and asset scaffolding

- [ ] T001 Create plugin entry point `plugins/discourse-support-desk/plugin.rb` (name, about, version, `enabled_site_setting :support_desk_enabled`, `module ::DiscourseSupportDesk; PLUGIN_NAME = "discourse-support-desk"`, require engine, empty `after_initialize` block, `register_asset` for stylesheets), following the `plugins/boards/plugin.rb` layout (research R1)
- [ ] T002 [P] Create Rails engine with `isolate_namespace DiscourseSupportDesk` in `plugins/discourse-support-desk/lib/discourse_support_desk/engine.rb`
- [ ] T003 [P] Create `plugins/discourse-support-desk/config/settings.yml`: category `support_desk`, `support_desk_enabled` (default false, client true), plus hidden tuning settings `support_desk_sign_in_limit_per_email` (3 per 15 min), `support_desk_sign_in_limit_per_ip` (20 per hour), `support_desk_max_links_per_email` (10), `support_desk_max_capture_size_mb` (250). Use the `.skills/discourse-site-settings` skill (research R1, R14, R15)
- [ ] T004 [P] Create locale skeletons `plugins/discourse-support-desk/config/locales/server.en.yml` and `plugins/discourse-support-desk/config/locales/client.en.yml`, including site setting descriptions (sentence case, FR-059)
- [ ] T005 [P] Create `plugins/discourse-support-desk/config/routes.rb` with empty route groups for the engine (`/support-desk`), the portal (`/support`), the public API (`/api/support-desk`) and admin (`/admin/plugins/discourse-support-desk`), and mount them from `plugins/discourse-support-desk/plugin.rb`
- [ ] T006 [P] Add `gem "prawn", require: false` under a `# for discourse-support-desk` comment to `Gemfile` and update `Gemfile.lock` with `bundle lock` (contracts/core-extension-points.md §3)
- [ ] T007 [P] Add Noto Sans Regular/Bold TTF files and their OFL licence to `plugins/discourse-support-desk/vendor/fonts/` (research R16)
- [ ] T008 [P] Create frontend scaffolding: `plugins/discourse-support-desk/assets/javascripts/discourse/support-desk-route-map.js` (empty group-tab map), `plugins/discourse-support-desk/assets/stylesheets/common/support-desk.scss`, and `plugins/discourse-support-desk/package.json`/`tsconfig.json` mirroring `plugins/boards`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core receiver extension point, shared tables and models, authorisation, timeline and notes infrastructure, fabricators

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core receiver extension point (contracts/core-extension-points.md §1, research R4)

- [ ] T009 Write specs in `spec/lib/email/receiver_spec.rb`: with no modifier registered, or one that returns `nil`, behaviour is unchanged. A registered handler that returns an object gets `process!(body:, elided:)` called and core group/reply-key processing is skipped. The newly public helpers (`authentication_verdict`, `create_post_from_email`) behave as today
- [ ] T010 Pure refactor in `lib/email/receiver.rb`: make the helpers listed in contracts/core-extension-points.md §1 public. Extract `create_post_from_email(user:, topic_id: | new_topic_opts:, raw:, elided:, post_type:)` from `create_reply`/`create_topic`, keeping the `IncomingEmail` linkage and `via_email: true` and leaving out `add_other_addresses`. Then run the full `bin/rspec spec/lib/email` suite and keep it green
- [ ] T011 Add the `:email_receiver_destination_handler` modifier as the first statement of `Email::Receiver#process_destination`, and add the `authentication_verdict` reader (wraps `Email::AuthenticationResults#verdict`, honours forced `:enqueue`) in `lib/email/receiver.rb`. Core comments describe the mechanism only, without naming the plugin (depends on T010)

### Migrations (follow `.skills/discourse-migration`; generate with `bin/rails g plugin_migration … --plugin-name=discourse-support-desk`; run in this order because of FKs)

- [ ] T012 Create migrations for `support_desk_desks`, `support_desk_desk_events`, `support_desk_grantable_groups` and `support_desk_private_file_hosts` in `plugins/discourse-support-desk/db/migrate/`. Columns, defaults, NOT NULL, unique indexes and FKs follow data-model.md `Desk.group_id`, `Desk.lead_group_id`, `Desk.slug`, `Desk.ticket_prefix`, `Desk.last_ticket_number`, `Desk.trusted_file_hosts` (column default is the FR-034 list), `Desk.sla_policy`, `Desk.auto_close_days`, `Desk.portal_title`, `Desk.portal_logo_upload_id`, `Desk.created_by_id`, `DeskEvent.kind`, `DeskEvent.details`, `GrantableGroup.group_id` (unique `(desk_id, group_id)`), `PrivateFileHost.host` (unique `(desk_id, host)`)
- [ ] T013 Create migrations for `support_desk_tickets`, `support_desk_ticket_links` and `support_desk_ticket_events` in `plugins/discourse-support-desk/db/migrate/`, following data-model.md `Ticket.topic_id`, `Ticket.number`, `Ticket.requester_id`, `Ticket.status`, `Ticket.status_changed_at`, `Ticket.priority`, `Ticket.assignee_id`, `Ticket.sla_due_at`, `Ticket.sla_breached_at`, `Ticket.first_response_at`, `Ticket.last_customer_reply_at`, `Ticket.solved_at`, `Ticket.solve_cycle`, `Ticket.solved_assignee_id`, `Ticket.closed_at` (including all Ticket indexes listed there), `TicketLink.kind` (unique `(ticket_id, linked_ticket_id, kind)`), `TicketEvent.kind`, `TicketEvent.actor_id`, `TicketEvent.sla_rule_id` (`sla_rule_id` has no FK yet; US5 adds it), `TicketEvent.details` (depends on T012)
- [ ] T014 Create migrations for `support_desk_participants`, `support_desk_notes` and `support_desk_held_messages` in `plugins/discourse-support-desk/db/migrate/`, following data-model.md `Participant.source`, `Participant.removed_at`, `Participant.added_email_sent_at` (with the partial unique index `(ticket_id, user_id) WHERE removed_at IS NULL` and the `(user_id)` partial index), `Note.kind`, `Note.user_id`, `Note.raw`, `Note.data`, `Note.incoming_email_id`, `HeldMessage.incoming_email_id`, `HeldMessage.reason`, `HeldMessage.resolution`, `HeldMessage.ticket_id` (depends on T013)

### Models (Zeitwerk under `app/models/discourse_support_desk/`, explicit `self.table_name`)

- [ ] T015 [P] Create `DiscourseSupportDesk::Desk` in `plugins/discourse-support-desk/app/models/discourse_support_desk/desk.rb`. Validations follow data-model.md `Desk.group_id`, `Desk.lead_group_id`, `Desk.slug`, `Desk.ticket_prefix` (including immutability once `Desk.last_ticket_number > 0`), `Desk.trusted_file_hosts`, `Desk.sla_policy`, `Desk.auto_close_days`, `Desk.portal_title`, `Desk.portal_logo_upload_id`, plus the Desk validation block (group needs `incoming_email`, no automatic groups). Add associations, `UploadReference` for the logo, and a per-request cached `Desk.for_group_id` lookup
- [ ] T016 [P] Create `DeskEvent`, `GrantableGroup` and `PrivateFileHost` models in `plugins/discourse-support-desk/app/models/discourse_support_desk/{desk_event,grantable_group,private_file_host}.rb`. Validations follow data-model.md `DeskEvent.kind`, `GrantableGroup.group_id` (its validation rules: not automatic, not any desk's agent/lead group, not a category moderation group) and `PrivateFileHost.host` (lower-case exact hostname)
- [ ] T017 [P] Create `DiscourseSupportDesk::Ticket` and `TicketLink` in `plugins/discourse-support-desk/app/models/discourse_support_desk/{ticket,ticket_link}.rb`. Use enums per data-model.md `Ticket.status` (TicketStatus), `Ticket.priority` (TicketPriority) and `TicketLink.kind` (TicketLinkKind). Add a derived `reference`, a `visible` scope joining `topics` with `deleted_at IS NULL` (data-model.md Ticket lifecycle), and associations to desk, topic, requester, participants, notes, events and links
- [ ] T018 [P] Create `DiscourseSupportDesk::Participant` in `plugins/discourse-support-desk/app/models/discourse_support_desk/participant.rb` with enum data-model.md `Participant.source`, an `active` scope (`Participant.removed_at` null), and the Participant invariants (requester and agents are never participants)
- [ ] T019 [P] Create `Note` and `TicketEvent` models in `plugins/discourse-support-desk/app/models/discourse_support_desk/{note,ticket_event}.rb`. Validations follow data-model.md `Note.kind`, `Note.raw`, `Note.user_id` (null only for system notes), `TicketEvent.kind` and the `TicketEvent.actor_id`/`TicketEvent.sla_rule_id` invariant. Note cooking uses `PrettyText.cook` and uploads use `UploadReference`
- [ ] T020 [P] Create `DiscourseSupportDesk::HeldMessage` in `plugins/discourse-support-desk/app/models/discourse_support_desk/held_message.rb` with enums data-model.md `HeldMessage.reason` (HeldReason) and `HeldMessage.resolution`, and an `unresolved` scope

### Authorisation, shared helpers, wiring

- [ ] T021 [P] Write `plugins/discourse-support-desk/spec/lib/desk_guardian_spec.rb` covering `can_work_desk?`, `can_lead_desk?`, `can_administer_desks?` and `can_work_ticket?` for an admin, an agent, a lead, a member of both, a moderator, a member of another group and anonymous (contracts/agent-api.md authorisation table, US2-3)
- [ ] T022 Implement `DiscourseSupportDesk::DeskGuardian` in `plugins/discourse-support-desk/lib/discourse_support_desk/desk_guardian.rb` and prepend it to `Guardian` with `reloadable_patch` in `plugins/discourse-support-desk/plugin.rb` (depends on T021)
- [ ] T023 [P] Implement the timeline recorder `DiscourseSupportDesk::Timeline.record(ticket, kind:, actor:, details:)` in `plugins/discourse-support-desk/lib/discourse_support_desk/timeline.rb`. Actor may be a user, an SLA rule or `:auto_close`, following data-model.md `TicketEvent.kind`, `TicketEvent.actor_id`, `TicketEvent.sla_rule_id`, `TicketEvent.details`. Add a matching `DeskTimeline.record` for data-model.md `DeskEvent.kind`, `DeskEvent.details`
- [ ] T024 [P] Implement `DiscourseSupportDesk::SystemNote.create(ticket, reason:, data:)` in `plugins/discourse-support-desk/lib/discourse_support_desk/system_note.rb`. It writes data-model.md `Note.kind` = system, `Note.data`, null `Note.user_id`, and renders the raw text from translatable strings in `server.en.yml`
- [ ] T025 [P] Implement lifecycle event helper `DiscourseSupportDesk::LifecycleEvents.trigger(kind, ticket, actor:, changes:)` that fires `DiscourseEvent.trigger(:support_desk_ticket_created|_updated|_solved|_closed, …)` in `plugins/discourse-support-desk/lib/discourse_support_desk/lifecycle_events.rb` (FR-056, research R20)
- [ ] T026 [P] Implement `DiscourseSupportDesk.enabled_for_group?(group)` / `ticket_for_topic_id(topic_id)` (per-request cached) in `plugins/discourse-support-desk/lib/discourse_support_desk.rb`. Every hook uses these to return early when `support_desk_enabled` is off or the group/topic is not a desk (FR-001, research R1)
- [ ] T027 [P] Create fabricators `plugins/discourse-support-desk/spec/fabricators/{desk,ticket,participant,note,ticket_event,held_message}_fabricator.rb`. The desk fabricator builds a group with `incoming_email`, a lead group and the related records
- [ ] T028 [P] Write model specs `plugins/discourse-support-desk/spec/models/discourse_support_desk/{desk,ticket,participant,note,ticket_event,grantable_group}_spec.rb` asserting the data-model.md validations cited in T015–T020 (for example, `Desk.ticket_prefix` locked once tickets exist and the partial unique index on `Participant`)

**Checkpoint**: Foundation ready. Core receiver hook exists and is a no-op; the shared tables, models, guardian and helpers exist.

---

## Phase 3: User Story 9 (part 1) — Admins create desks (Priority: P1)

**Goal**: A site admin can create, edit and delete (while it has no tickets) a desk on a group that has an incoming email address, choosing the lead group, ticket prefix, grantable groups and approved private file hosts, with staff-log auditing.

**Independent Test**: As admin, create a desk on a group with incoming email (staff log entry appears); try a group without incoming email (refused with explanation); as non-admin, call the admin endpoints (403). quickstart.md scenario 10 (first and last steps).

### Tests for User Story 9 (part 1)

- [ ] T029 [P] [US9] Service specs `plugins/discourse-support-desk/spec/services/discourse_support_desk/{create_desk,update_desk,destroy_desk}_spec.rb`: group without incoming email refused (US9-2), one desk per group, automatic or invalid grantable groups refused, prefix change refused with `ticket_prefix_locked` once tickets exist (US9-5), destroy refused with `desk_has_tickets` (D7), staff action log entries (US9-3)
- [ ] T030 [P] [US9] Request spec `plugins/discourse-support-desk/spec/requests/admin/desks_controller_spec.rb` for `GET/POST/PUT/DELETE /admin/plugins/discourse-support-desk/desks[/:id]` (admin only, 201/200/204/422/403) per contracts/agent-api.md admin rows
- [ ] T031 [P] [US9] System spec `plugins/discourse-support-desk/spec/system/admin_desks_spec.rb` with page object `plugins/discourse-support-desk/spec/system/page_objects/pages/admin_desks.rb` (create desk, see it listed, see configuration warnings)

### Implementation for User Story 9 (part 1)

- [ ] T032 [US9] Implement `CreateDesk` service (`Service::Base`; use `.skills/discourse-service-authoring`) in `plugins/discourse-support-desk/app/services/discourse_support_desk/create_desk.rb`. Contract fields cite data-model.md `Desk.group_id`, `Desk.lead_group_id`, `Desk.slug` (defaults from the group name), `Desk.ticket_prefix`, `GrantableGroup.group_id`, `PrivateFileHost.host`. Record `Desk.created_by_id`. Log with `StaffActionLogger#log_custom("support_desk_desk_created", …)` (FR-002, research R21)
- [ ] T033 [US9] Implement `UpdateDesk` (admin fields: lead group, prefix, slug, grantable groups, private hosts) in `plugins/discourse-support-desk/app/services/discourse_support_desk/update_desk.rb`. Refuse a `Desk.ticket_prefix` change with `ticket_prefix_locked` when `Desk.last_ticket_number > 0` (data-model.md; FR-008). Staff-log each change to groups or private hosts
- [ ] T034 [US9] Implement `DestroyDesk` in `plugins/discourse-support-desk/app/services/discourse_support_desk/destroy_desk.rb` (refused when the desk has tickets, D7; staff-logged)
- [ ] T035 [US9] Create `Admin::DesksController` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/desks_controller.rb` and `DeskSerializer` in `plugins/discourse-support-desk/app/serializers/discourse_support_desk/admin_desk_serializer.rb`. Add the admin routes in `plugins/discourse-support-desk/config/routes.rb`. The serializer includes warnings for blank `email_in_authserv_id`, missing `reply_by_email_address` with `%{reply_key}`, and an agent group not in `assign_allowed_on_groups` (research R6, R12)
- [ ] T036 [US9] Build the admin UI per `.skills/discourse-admin-ui`: `addAdminPluginConfigurationNav` in `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk-admin.js`; routes and templates `plugins/discourse-support-desk/admin/assets/javascripts/discourse/{routes,templates}/admin-plugins/show/discourse-support-desk-desks*.{js,gjs}`; a FormKit desk form component `plugins/discourse-support-desk/admin/assets/javascripts/discourse/components/support-desk-desk-form.gjs` (group, lead group, prefix, slug, grantable groups, private hosts, warnings) using ui-kit primitives and `DPageHeader`
- [ ] T037 [P] [US9] Add admin strings (labels, errors `ticket_prefix_locked`, `desk_has_tickets`, `group_missing_incoming_email`, warnings) to `plugins/discourse-support-desk/config/locales/{server,client}.en.yml`

**Checkpoint**: Desks can be created by admins; no ticket behaviour yet.

---

## Phase 4: User Story 1 — Every customer conversation becomes a referenced ticket (Priority: P1) 🎯 MVP

**Goal**: Inbound mail to a desk becomes a numbered ticket (`SD-n`, New/Normal, SLA due time). Replies thread by headers or by a membership-gated subject reference, outbound subjects carry `[REF]`, and existing conversations can be bulk-converted.

**Independent Test**: quickstart.md scenarios 1, 2 and 11. Create a desk, send a new email, then send a reply with no threading headers but `SD 1` in the subject. One ticket has both messages and the acknowledgement subject starts with `[SD-1]`. The same reply from a stranger creates `SD-2` linked "mentions SD-1". When the feature is disabled, behaviour matches core.

### Tests for User Story 1

- [ ] T038 [P] [US1] Add `.eml` fixtures for new mail, a reply with headers, a reference-only reply (`[SD-n]`, `SD-n`, `SD n`, lower-case), a stranger quoting a reference, several references, another desk's reference, an auto-reply, a bounce, and a DMARC-fail (`Authentication-Results` header) in `plugins/discourse-support-desk/spec/fixtures/emails/`, plus helper `plugins/discourse-support-desk/spec/support/desk_email_helper.rb`
- [ ] T039 [P] [US1] Unit spec `plugins/discourse-support-desk/spec/lib/inbound/reference_matcher_spec.rb` (pattern from contracts/inbound-email.md, escaped prefix, ordering, no match on other prefixes or embedded alphanumerics)
- [ ] T040 [P] [US1] Unit spec `plugins/discourse-support-desk/spec/lib/inbound/classifier_spec.rb` for every derived flag in contracts/inbound-email.md Classification
- [ ] T041 [P] [US1] Service spec `plugins/discourse-support-desk/spec/services/discourse_support_desk/create_ticket_spec.rb`: New/Normal defaults, requester, `sla_due_at` set, `created` event, lifecycle event, and distinct consecutive numbers under concurrent creation (two threads), never reused after the topic is deleted (US1-5)
- [ ] T042 [P] [US1] Unit spec `plugins/discourse-support-desk/spec/lib/sla_calculator_spec.rb` for the R18 rules (first-response vs resolution target, null while pending/on hold/solved/closed)
- [ ] T043 [P] [US1] Integration spec `plugins/discourse-support-desk/spec/integration/inbound_email_spec.rb` for US1-1 to US1-4, routing rows 1, 3, 5, 6, 7 and 9, edge cases (other desk's or non-existent reference, several references, requester's other address, auto-reply recorded but no status change), no access for the sender who only quoted a reference (SC-007), and `support_desk_enabled = false` leaving core behaviour unchanged (FR-001)
- [ ] T044 [P] [US1] Spec `plugins/discourse-support-desk/spec/lib/subject_prefixer_spec.rb`: `[REF] ` added once (case-insensitive check) for desk topics through group SMTP and site mail, and non-desk topics unchanged (FR-004)
- [ ] T045 [P] [US1] Specs `plugins/discourse-support-desk/spec/services/discourse_support_desk/convert_conversations_spec.rb` and `plugins/discourse-support-desk/spec/requests/conversions_controller_spec.rb`: numbering follows topic creation order (US1-6), lead only (202), already-converted topics skipped
- [ ] T046 [P] [US1] Spec `plugins/discourse-support-desk/spec/lib/search_filter_spec.rb` for `ticket:SD-1042` advanced search (visible only to users who can see the topic)

### Implementation for User Story 1

- [ ] T047 [P] [US1] Implement `DiscourseSupportDesk::Inbound::ReferenceMatcher` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/reference_matcher.rb` (prefix from data-model.md `Desk.ticket_prefix`, regex-escaped; returns candidate numbers in order of appearance)
- [ ] T048 [P] [US1] Implement `DiscourseSupportDesk::Inbound::Classifier` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/classifier.rb` computing `automated`, `auth_failed`, `auth_aligned`, `agent_sender`, `reply_key`, `verified_agent` from the receiver helpers (contracts/inbound-email.md; research R6)
- [ ] T049 [P] [US1] Implement `DiscourseSupportDesk::SlaCalculator` in `plugins/discourse-support-desk/lib/discourse_support_desk/sla_calculator.rb` using data-model.md `Desk.sla_policy` to set `Ticket.sla_due_at` from `Ticket.priority`, `Ticket.first_response_at` and `Ticket.last_customer_reply_at` (FR-058, research R18)
- [ ] T050 [US1] Implement `CreateTicket` service in `plugins/discourse-support-desk/app/services/discourse_support_desk/create_ticket.rb`. Allocate the number with `UPDATE … RETURNING` on data-model.md `Desk.last_ticket_number`, in the same transaction that inserts the row (research R3). Set `Ticket.number`, `Ticket.requester_id`, `Ticket.status`, `Ticket.priority`, `Ticket.status_changed_at`, `Ticket.sla_due_at` (via SlaCalculator). Optionally create a `TicketLink.kind` link (`mentions`/`follow_up_of`). Record the `created` timeline event and lifecycle event (depends on T049)
- [ ] T051 [US1] Implement `CreateCustomerReply` service in `plugins/discourse-support-desk/app/services/discourse_support_desk/create_customer_reply.rb`. Email path posts via `receiver.create_post_from_email`; the `raw` path uses `PostCreator` (used by the portal in US4). Afterwards update data-model.md `Ticket.last_customer_reply_at`, apply the pending/on_hold → open transition from the data-model.md status transitions, and recompute SLA (FR-005, FR-058)
- [ ] T052 [US1] Implement `DiscourseSupportDesk::Inbound::Router` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/router.rb` with `process!(body:, elided:)`. It implements contracts/inbound-email.md routing rows 1 (hold `auth_failed`: `HeldMessage` row per data-model.md `HeldMessage.reason`/`HeldMessage.incoming_email_id`, plus a system note), 3 (automated: `auto_reply_recorded` event and system note, else drop as core), 4, 5 (header threading limited to this desk), 6 (membership-gated reference), 7 (new ticket with `mentions` link and flag) and 9 (new ticket, sender staged via `stage_from_user`). Rows 2 and 8 and the agent posting path are added in US3/US7 (depends on T047, T048, T050, T051)
- [ ] T053 [US1] Register the `:email_receiver_destination_handler` modifier in `plugins/discourse-support-desk/plugin.rb`. It returns a Router only when `support_desk_enabled` is on and the destination is a desk group, or a `PostReplyKey` whose post is in a desk ticket; otherwise it returns `nil` (FR-001)
- [ ] T054 [P] [US1] Implement `DiscourseSupportDesk::SubjectPrefixer` in `plugins/discourse-support-desk/lib/discourse_support_desk/subject_prefixer.rb` and register the `:message_builder_subject` modifier in `plugins/discourse-support-desk/plugin.rb` (contracts/outbound-email.md rules, research R10)
- [ ] T055 [P] [US1] Register `register_search_advanced_filter(/^ticket:(.+)$/i)` resolving a reference to its topic in `plugins/discourse-support-desk/lib/discourse_support_desk/search_filter.rb`, and wire it in `plugins/discourse-support-desk/plugin.rb` (FR-004, research R22)
- [ ] T056 [US1] Implement `ConvertConversations` service in `plugins/discourse-support-desk/app/services/discourse_support_desk/convert_conversations.rb` and job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/convert_conversations.rb`. Order by `topics.created_at, topics.id` and allocate via the CreateTicket numbering (data-model.md `Desk.last_ticket_number`). Requester = topic's first non-agent user; other non-agent allowed users become participants with data-model.md `Participant.source` = conversion; `converted` desk event (FR-007)
- [ ] T057 [US1] Add `ConversionsController` (`POST /support-desk/desks/:desk_id/conversions`, lead only, 202) in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/conversions_controller.rb` and its route in `plugins/discourse-support-desk/config/routes.rb`
- [ ] T058 [P] [US1] Add US1 strings (system note texts for held mail and auto-replies, the "mentions" flag) to `plugins/discourse-support-desk/config/locales/server.en.yml`

**Checkpoint**: Desk mail creates referenced tickets and threads correctly (MVP).

---

## Phase 5: User Story 2 — Agents work tickets inside Discourse with internal notes (Priority: P1)

**Goal**: Ticket sidebar, activity panel (notes and timeline), desk ticket list, status/priority/assignee/tag changes, internal notes visible only to the desk, and agent transcript export.

**Independent Test**: quickstart.md scenario 3. As an agent, post a reply and an internal note, then set status Pending. The requester's email contains only the reply. The note is visible only to desk agents, leads and admins. A non-desk user gets 404.

### Tests for User Story 2

- [ ] T059 [P] [US2] Service specs `plugins/discourse-support-desk/spec/services/discourse_support_desk/{update_ticket,update_ticket_status,assign_ticket,create_note}_spec.rb`: allowed transitions only (data-model.md status transitions), solved bookkeeping, assignee must be a current agent, timeline event with actor (US2-5), note never creates a post or email (US2-2)
- [ ] T060 [P] [US2] Request specs `plugins/discourse-support-desk/spec/requests/{tickets_controller,notes_controller}_spec.rb`: index/show/activity/update/transcript/notes per contracts/agent-api.md; 404 for members of other groups and moderators (US2-3)
- [ ] T061 [P] [US2] Spec `plugins/discourse-support-desk/spec/lib/transcript_renderer_spec.rb`: the agent audience includes public replies and notes in chronological order with authors, timestamps and an "Internal note" label (US2-4). The customer audience excludes a sentinel note (FR-049). Parse the output with `pdf-reader`
- [ ] T062 [P] [US2] Spec `plugins/discourse-support-desk/spec/lib/post_bookkeeping_spec.rb`: an in-app public agent reply sets `first_response_at`, moves new → open and recomputes SLA; whispers and notes do not count (FR-058)
- [ ] T063 [P] [US2] System spec `plugins/discourse-support-desk/spec/system/agent_workspace_spec.rb` with page objects `plugins/discourse-support-desk/spec/system/page_objects/components/{ticket_sidebar,activity_panel}.rb`
- [ ] T064 [P] [US2] QUnit component tests `plugins/discourse-support-desk/test/javascripts/components/{ticket-sidebar,activity-panel}-test.gjs` (use `.skills/discourse-writing-js-tests`)

### Implementation for User Story 2

- [ ] T065 [US2] Implement `UpdateTicketStatus`, the only writer of status, in `plugins/discourse-support-desk/app/services/discourse_support_desk/update_ticket_status.rb`. Follow the data-model.md status transitions and set `Ticket.status`, `Ticket.status_changed_at`, `Ticket.solved_at`, `Ticket.solve_cycle`, `Ticket.solved_assignee_id`, `Ticket.closed_at`. Record the `status_changed` event and lifecycle events (`updated`/`solved`/`closed`), and recompute SLA. The actor may be an agent, a portal user, an SLA rule or auto-close (research R17)
- [ ] T066 [US2] Implement `AssignTicket` in `plugins/discourse-support-desk/app/services/discourse_support_desk/assign_ticket.rb` via discourse-assign `Assigner` (fall back to local storage when assign is disabled). Add `on(:assigned)`/`on(:unassigned)` listeners in `plugins/discourse-support-desk/lib/discourse_support_desk/assignment_mirror.rb` that mirror data-model.md `Ticket.assignee_id` and revert non-agent assignees with a system note (research R12)
- [ ] T067 [US2] Implement `UpdateTicket` (status, priority, assignee, tags; tags via `DiscourseTagging`; `priority_changed`/`tags_changed` events) in `plugins/discourse-support-desk/app/services/discourse_support_desk/update_ticket.rb`, delegating to `UpdateTicketStatus` and `AssignTicket` (FR-005, FR-055; depends on T065, T066)
- [ ] T068 [P] [US2] Implement `CreateNote` in `plugins/discourse-support-desk/app/services/discourse_support_desk/create_note.rb`. Respect data-model.md `Note.raw` and `Note.kind` = internal, and the optional `Note.incoming_email_id`. Uploads are created `for_private_message` and linked with `UploadReference`. Notify desk agents with `Notification.types[:custom]` and record the `note_added` event (FR-023, FR-024, research R9)
- [ ] T069 [P] [US2] Implement `ListTickets` (filters `status[]`, `priority[]`, `assignee`, `q` matching reference/subject/note text, `sla=breached`; keyset pagination 50; preloads) in `plugins/discourse-support-desk/app/services/discourse_support_desk/list_tickets.rb` per contracts/agent-api.md
- [ ] T070 [P] [US2] Implement `DiscourseSupportDesk::TranscriptRenderer.new(ticket, audience: :customer | :agent)` with lazy `require "prawn"` and fonts from `vendor/fonts` in `plugins/discourse-support-desk/lib/discourse_support_desk/transcript_renderer.rb`. The `:customer` audience reads only regular, visible posts and has no code path to notes or events (FR-049, research R16)
- [ ] T071 [P] [US2] Implement the `on(:post_created)` bookkeeping in `plugins/discourse-support-desk/lib/discourse_support_desk/post_bookkeeping.rb`. A public agent reply sets data-model.md `Ticket.first_response_at` and moves new → open unless the same action set a status. Recompute SLA. Wire it in `plugin.rb`
- [ ] T072 [US2] Create serializers `plugins/discourse-support-desk/app/serializers/discourse_support_desk/{ticket,ticket_list_item,note,ticket_event,activity_item}_serializer.rb`. Add `add_to_serializer(:topic_view, :support_desk_ticket, include_condition: can_work_ticket?)` and the reference on topic list items with `TopicList.on_preload` in `plugins/discourse-support-desk/plugin.rb` (FR-004)
- [ ] T073 [US2] Create `TicketsController` (index per desk, show, activity, update, `transcript.pdf` rate-limited per user) and `NotesController` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/{tickets,notes}_controller.rb`, with routes in `plugins/discourse-support-desk/config/routes.rb` (contracts/agent-api.md; depends on T067–T072)
- [ ] T074 [US2] Build the group tab `/g/:name/desk/tickets`: route map in `plugins/discourse-support-desk/assets/javascripts/discourse/support-desk-route-map.js`, route `plugins/discourse-support-desk/assets/javascripts/discourse/routes/group-desk-tickets.js`, template `plugins/discourse-support-desk/assets/javascripts/discourse/templates/group-desk-tickets.gjs`, and component `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-list.gjs` (reference, subject, status, priority, assignee, SLA due; filters) using ui-kit
- [ ] T075 [P] [US2] Build `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-sidebar.gjs` (status, priority, assignee, tags, SLA due, requester, participants, links, "mentions" flag, Export transcript) and connect it to a topic plugin outlet in `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk-topic.js`
- [ ] T076 [P] [US2] Build `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-activity-panel.gjs` (notes and timeline merged chronologically, note composer). Add a composer "Internal note" toggle that posts to the notes endpoint instead of creating a post, in `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk-composer.js`
- [ ] T077 [P] [US2] Add BEM styles (`.support-desk-sidebar__…`, `.support-desk-activity__…`, `.support-desk-ticket-list__…`) to `plugins/discourse-support-desk/assets/stylesheets/common/support-desk.scss`, and US2 strings to `plugins/discourse-support-desk/config/locales/{server,client}.en.yml`

**Checkpoint**: Agents can work tickets in Discourse; notes never leave the desk.

---

## Phase 6: User Story 3 — Agents work tickets entirely from their mailbox (Priority: P1)

**Goal**: Verified agent email posts as the agent (never as a participant), with `#note`, `#status`, `#priority`, `#assign` (and `#macro` once US5 lands). Unverified agent mail is held for review with Release/Discard.

**Independent Test**: quickstart.md scenario 4. Reply on the reply-key address with `#status pending` and `#priority high`: posted without the command lines, both fields change, and the agent is not a participant. `#frobnicate` → "Ignored commands" note. A forged agent mail to the shared address → held with a note.

### Tests for User Story 3

- [ ] T078 [P] [US3] Unit spec `plugins/discourse-support-desk/spec/lib/inbound/command_parser_spec.rb` (grammar in contracts/inbound-email.md: leading block only, case-insensitive, `#note` anywhere in the block, invalid arguments, `on hold`/`on-hold`, stripping, empty remainder)
- [ ] T079 [P] [US3] Add `.eml` fixtures (agent reply via reply key, agent DMARC pass to shared address, agent DMARC fail/gray to shared address, agent forward of customer mail, agent new mail without reference) in `plugins/discourse-support-desk/spec/fixtures/emails/` and extend `plugins/discourse-support-desk/spec/integration/inbound_email_spec.rb` with US3-1 to US3-7, the "agent without reference opens ticket as requester" edge case, and SC-005 (agent never a participant)
- [ ] T080 [P] [US3] Specs `plugins/discourse-support-desk/spec/services/discourse_support_desk/{release_held_message,discard_held_message}_spec.rb` and `plugins/discourse-support-desk/spec/requests/held_messages_controller_spec.rb` (release posts through the non-agent path with commands disabled; both create timeline events)

### Implementation for User Story 3

- [ ] T081 [P] [US3] Implement `DiscourseSupportDesk::Inbound::CommandParser` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/command_parser.rb`, returning `{ commands:, unknown:, note:, body: }`
- [ ] T082 [US3] Implement `DiscourseSupportDesk::Inbound::CommandDispatcher` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/command_dispatcher.rb`. Apply `#status`, `#priority` and `#assign` in order through `UpdateTicket` with the agent's guardian. Collect unknown or invalid commands (including `#macro` until US5, D5) into one `SystemNote` "Ignored commands: …" (FR-016, FR-017; depends on T081)
- [ ] T083 [US3] Extend `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/router.rb`. Add routing row 2 (hold `agent_unverified` with an explanatory system note, FR-018) and the verified-agent path: `#note` → `CreateNote` with data-model.md `Note.incoming_email_id`; otherwise post the stripped body as the agent via `create_post_from_email`, never adding a participant. Dispatch commands afterwards. Handle forwarded customer mail from a verified agent (US3-7) and verified agent mail without a reference (new ticket, agent as requester). Non-agent command-like lines stay as text (FR-019) (depends on T082)
- [ ] T084 [P] [US3] Implement `ReleaseHeldMessage` and `DiscardHeldMessage` in `plugins/discourse-support-desk/app/services/discourse_support_desk/{release_held_message,discard_held_message}.rb`. Set data-model.md `HeldMessage.resolution`, `resolved_at` and `resolved_by_id`. Release re-runs the router's non-agent path with commands disabled. Record `held_released`/`held_discarded` events (research R8)
- [ ] T085 [US3] Create `HeldMessagesController` (`GET …/held-messages`, `POST …/:id/release`, `POST …/:id/discard`, work desk) in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/held_messages_controller.rb` with serializer `plugins/discourse-support-desk/app/serializers/discourse_support_desk/held_message_serializer.rb` and routes
- [ ] T086 [P] [US3] Build the held messages tab `plugins/discourse-support-desk/assets/javascripts/discourse/{routes/group-desk-held.js,templates/group-desk-held.gjs,components/support-desk-held-message-list.gjs}`, show a held count badge in the ticket sidebar, and add strings to `plugins/discourse-support-desk/config/locales/{server,client}.en.yml`

**Checkpoint**: SC-008 is reachable for reply, status, priority, assign and note from email alone.

---

## Phase 7: User Story 4 — Requesters see their tickets in a portal without a forum account (Priority: P2)

**Goal**: Magic-link sign-in to a portal-only session, a scoped ticket list and ticket page (public posts only), reply and mark solved, no shared caching, no forum login.

**Independent Test**: quickstart.md scenario 5. Request a link, follow it and continue. The list shows only own tickets. Another person's ticket and a non-existent ticket return the same 404. The forum still shows logged out. A reused link is refused. Responses carry `Cache-Control: private, no-store`.

### Tests for User Story 4

- [ ] T087 [P] [US4] Request spec `plugins/discourse-support-desk/spec/requests/portal_sessions_controller_spec.rb`: identical response for known and unknown addresses (US4-1), rate limits per address and per IP returning the same 429, GET on the link does not consume the token, POST consumes it once, expired or used → "request a new link" (US4-2), cookie attributes, sign-out revokes the session
- [ ] T088 [P] [US4] Request spec `plugins/discourse-support-desk/spec/requests/portal_controller_spec.rb`: list scoped to requester or current participant, 30 per page, newest first, Closed labelled (US4-3). Identical 404 for not-on and non-existent tickets (US4-4). Public posts only (US4-5). `Cache-Control: private, no-store`, `Vary: Cookie`, nothing in the anonymous cache, and two users in the same minute each see their own data (US4-6). Reply and solve posted as the portal user with CSRF enforced (US4-7). `current_user` never set, no `user_visits`/`last_seen_at` update (US4-8). Removed participant refused immediately (US4-9). Upload proxy access check. JSON variants
- [ ] T089 [P] [US4] Job spec `plugins/discourse-support-desk/spec/jobs/regular/send_portal_sign_in_link_spec.rb` (sends only if the address has ≥1 ticket on the desk; hashed token stored) and `plugins/discourse-support-desk/spec/jobs/scheduled/cleanup_portal_tokens_spec.rb`
- [ ] T090 [P] [US4] System spec `plugins/discourse-support-desk/spec/system/portal_spec.rb` with page object `plugins/discourse-support-desk/spec/system/page_objects/pages/support_portal.rb`, covering sign-in through reply and solve

### Implementation for User Story 4

- [ ] T091 [US4] Create migrations for `support_desk_portal_login_tokens` and `support_desk_portal_sessions` in `plugins/discourse-support-desk/db/migrate/`, following data-model.md `PortalLoginToken.token_hash`, `PortalLoginToken.expires_at`, `PortalLoginToken.used_at`, `PortalSession.token_hash`, `PortalSession.expires_at`, `PortalSession.revoked_at`, `PortalSession.client_ip`, `PortalSession.user_agent`
- [ ] T092 [P] [US4] Create models `plugins/discourse-support-desk/app/models/discourse_support_desk/{portal_login_token,portal_session}.rb`. Store only the SHA-256 hash (data-model.md `PortalLoginToken.token_hash`, `PortalSession.token_hash`; FR-040). Add an atomic `consume!` (`UPDATE … WHERE used_at IS NULL AND expires_at > now RETURNING`) per contracts/portal-http.md (depends on T091)
- [ ] T093 [P] [US4] Implement `IssuePortalLoginToken` (also used by US6) and `RequestPortalSignIn` in `plugins/discourse-support-desk/app/services/discourse_support_desk/{issue_portal_login_token,request_portal_sign_in}.rb`. Apply `RateLimiter` before any lookup (keys: SHA-256 of the normalised email, and the IP; limits from the `config/settings.yml` hidden settings) and enqueue the job without looking anything up (FR-039)
- [ ] T094 [US4] Create `DiscourseSupportDesk::DeskMailer` in `plugins/discourse-support-desk/app/mailers/discourse_support_desk/desk_mailer.rb`. It uses group SMTP delivery options when `group.smtp_enabled`, otherwise site mail, and sets `[REF]` subjects. Add the `portal_sign_in` email and template `plugins/discourse-support-desk/app/views/discourse_support_desk/desk_mailer/portal_sign_in.{html,text}.erb` (contracts/outbound-email.md)
- [ ] T095 [US4] Implement job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_portal_sign_in_link.rb` (looks up requester or current participant of ≥1 ticket of the desk; sends only when found) and scheduled job `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/cleanup_portal_tokens.rb` (depends on T093, T094)
- [ ] T096 [US4] Implement the portal identity concern `plugins/discourse-support-desk/app/controllers/concerns/discourse_support_desk/portal_authentication.rb`. The encrypted `_sd_portal` cookie (attributes per contracts/portal-http.md) maps to an active `PortalSession`. Reload the user on every request (must exist, not suspended). Never set `current_user` or call `log_on_user`. Set the no-store, `Vary: Cookie` and `X-Robots-Tag` headers (FR-041, FR-046)
- [ ] T097 [P] [US4] Implement `DiscourseSupportDesk::PortalAccess` in `plugins/discourse-support-desk/lib/discourse_support_desk/portal_access.rb`: per-request ticket access (desk slug, topic not deleted, requester or active `Participant` per data-model.md `Participant.removed_at`); inaccessible and non-existent both raise the same `Discourse::NotFound` (FR-044)
- [ ] T098 [P] [US4] Implement `ListPortalTickets` (30 per page, newest activity first, Closed labelled, preloaded) and `PortalTicketView` (regular, non-deleted, non-hidden posts with attachments only) in `plugins/discourse-support-desk/app/services/discourse_support_desk/{list_portal_tickets,portal_ticket_view}.rb` (FR-042, FR-043)
- [ ] T099 [US4] Create `PortalSessionsController` (`GET /support/:slug`, `POST sign-in`, `GET/POST sign-in/:token`, `POST sign-out`) in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_sessions_controller.rb`. It inherits `::ApplicationController` with `requires_plugin` and `skip_before_action :redirect_to_login_if_required, :check_xhr, :preload_json`. Only the sign-in page may use `discourse_expires_in 1.minute` (depends on T093, T096)
- [ ] T100 [US4] Create `PortalController` (tickets list, ticket page, `replies` via `CreateCustomerReply` raw path, `solve` via `UpdateTicketStatus` with the portal user as actor and refused when closed, upload proxy `GET uploads/:sha1`) with `.json` variants in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb`, and add the portal routes to `plugins/discourse-support-desk/config/routes.rb` (contracts/portal-http.md; depends on T096–T098)
- [ ] T101 [P] [US4] Create the portal layout `plugins/discourse-support-desk/app/views/layouts/support_desk_portal.html.erb` (branding from data-model.md `Desk.portal_title`/`Desk.portal_logo_upload_id` with the group full name as fallback, FR-047; CSRF meta tag; no forum UI) and pages `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/{sign_in,check_email,continue,link_invalid,tickets,ticket,not_found}.html.erb`. Follow the precedent of `plugins/blog/app/controllers/blog/review_reader_controller.rb`
- [ ] T102 [P] [US4] Add the BEM portal stylesheet `plugins/discourse-support-desk/assets/stylesheets/portal.scss` and link it from the portal layout. Register `register_anonymous_cache_key(:sd_portal)` in `plugins/discourse-support-desk/plugin.rb` as defence in depth (research R15)
- [ ] T103 [P] [US4] Add portal strings (`discourse_support_desk.portal.*`, sign-in email) to `plugins/discourse-support-desk/config/locales/server.en.yml`

**Checkpoint**: Requesters can self-serve via the portal; no personal page is shared-cached.

---

## Phase 8: User Story 5 — Macros answer and act in one step (Priority: P2)

**Goal**: Desk macro library (CRUD, last editor), one `ApplyMacro` service for composer, `#macro` email (and API, final phase) and SLA rules, desk-scoped authorisation, grantable groups only, SLA sweep with rules and breach detection.

**Independent Test**: quickstart.md scenario 6. Create "Grant beta access" and apply it from the composer and with `#macro`. Outcomes are identical, `beta-testers` membership and group history appear, and the timeline names the agent. A requester display name containing markup is rendered literally. Removing the grantable group causes a skipped action with a note.

### Tests for User Story 5

- [ ] T104 [P] [US5] Spec `plugins/discourse-support-desk/spec/lib/placeholder_spec.rb`: the four placeholders only, Markdown and HTML escaping of substituted values (FR-026, US5-2)
- [ ] T105 [P] [US5] Service specs `plugins/discourse-support-desk/spec/services/discourse_support_desk/{create_macro,update_macro,destroy_macro}_spec.rb`: action schema validation, unknown keys rejected, `last_edited_by` updated (US5-1), grantable check at save, deletion marks SLA rules broken
- [ ] T106 [P] [US5] Service spec `plugins/discourse-support-desk/spec/services/discourse_support_desk/apply_macro_spec.rb`: every action type in order. Per-path parity: composer endpoint, `#macro`, SLA rule actor (US5-3). Skipped actions for a non-grantable group (US5-5), a departed assignee (US5-6) and an applying user who is no longer an agent, each with a system note while the other actions run. Idempotency and concurrency (edge case). Group history entry. Timeline actor is the agent or the SLA rule
- [ ] T107 [P] [US5] Job spec `plugins/discourse-support-desk/spec/jobs/scheduled/sla_sweep_spec.rb`: Pending for 5 days → macro applied once per qualifying state (US5-7); a rule with a deleted macro is skipped silently; breaches set `sla_breached_at`; batches are bounded
- [ ] T108 [P] [US5] Request specs `plugins/discourse-support-desk/spec/requests/{macros_controller,macro_applications_controller,grantable_groups_controller,sla_rules_controller}_spec.rb` (work desk vs lead permissions; grantable list only, US5-4)
- [ ] T109 [P] [US5] QUnit test `plugins/discourse-support-desk/test/javascripts/components/macro-form-test.gjs` and system spec `plugins/discourse-support-desk/spec/system/macros_spec.rb` (create macro, apply from composer)

### Implementation for User Story 5

- [ ] T110 [US5] Create migrations for `support_desk_macros`, `support_desk_sla_rules` and `support_desk_sla_rule_runs` in `plugins/discourse-support-desk/db/migrate/`, following data-model.md `Macro.name` (unique `(desk_id, lower(name))`), `Macro.reply_raw`, `Macro.actions`, `Macro.last_edited_by_id`, `SlaRule.name`, `SlaRule.condition`, `SlaRule.macro_id` (`ON DELETE SET NULL`), `SlaRule.enabled`, `SlaRule.broken_at`, `SlaRuleRun.state_started_at` (unique `(sla_rule_id, ticket_id, state_started_at)`). Add the FK from `support_desk_ticket_events.sla_rule_id` to `support_desk_sla_rules`
- [ ] T111 [P] [US5] Create models `plugins/discourse-support-desk/app/models/discourse_support_desk/{macro,sla_rule,sla_rule_run}.rb`. Validations follow data-model.md `Macro.name`, `Macro.reply_raw` (allowed placeholders only), `Macro.actions` (action schema, item limit), `SlaRule.condition` (condition schema), `SlaRule.name`. Add a `before_destroy`/callback on Macro that sets `SlaRule.broken_at` on dependent rules (depends on T110)
- [ ] T112 [P] [US5] Implement `DiscourseSupportDesk::Placeholder.render(text, ticket:, agent:)` in `plugins/discourse-support-desk/lib/discourse_support_desk/placeholder.rb` (FR-025, FR-026, research R13)
- [ ] T113 [P] [US5] Implement `DiscourseSupportDesk::Actor` (`Actor::Agent(user)`, `Actor::SlaRule(rule)`) in `plugins/discourse-support-desk/lib/discourse_support_desk/actor.rb`; its checks never use system-user powers (FR-029)
- [ ] T114 [P] [US5] Implement macro action executors `plugins/discourse-support-desk/lib/discourse_support_desk/macro_actions/{set_status,set_priority,add_tags,assign,add_requester_to_group,add_note}.rb`, one per data-model.md `Macro.actions` type. Each authorises at apply time against the current desk (applying agent still an agent, assignee still an agent, group still a data-model.md `GrantableGroup.group_id` of the desk and not automatic). Group add uses `group.add` plus `GroupActionLogger#log_add_user_to_group`. Each executor returns applied or skipped with a reason (FR-028, FR-029, FR-031)
- [ ] T115 [US5] Implement `ApplyMacro` in `plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb`. Use `ticket.with_lock`. Post reply text (`Placeholder.render`) as the agent, or as `Discourse.system_user` for SLA rules. Run the executors in order and record `macro_applied` plus `macro_action_applied`/`macro_action_skipped` events. Create one system note listing skipped actions. Return `{ applied:, skipped:, post_id: }` (FR-030, FR-031; depends on T112–T114)
- [ ] T116 [P] [US5] Implement `CreateMacro`, `UpdateMacro` and `DestroyMacro` in `plugins/discourse-support-desk/app/services/discourse_support_desk/{create_macro,update_macro,destroy_macro}.rb`. They set data-model.md `Macro.last_edited_by_id` and `Macro.created_by_id`, validate group targets against the grantable list at save time, and record a `macro_changed` desk event per data-model.md `DeskEvent.kind` (FR-027)
- [ ] T117 [P] [US5] Implement `CreateSlaRule`, `UpdateSlaRule` and `DestroySlaRule` (lead only; clear `SlaRule.broken_at` when a macro is re-selected; `sla_rule_changed` desk event) in `plugins/discourse-support-desk/app/services/discourse_support_desk/{create_sla_rule,update_sla_rule,destroy_sla_rule}.rb`
- [ ] T118 [US5] Implement scheduled job `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/sla_sweep.rb` (`every 5.minutes`, bounded `find_each`). Set data-model.md `Ticket.sla_breached_at` for overdue new/open tickets. For each enabled, non-broken rule, insert a data-model.md `SlaRuleRun.state_started_at` row (skip on conflict), then call `ApplyMacro` with `Actor::SlaRule` (FR-032; depends on T115)
- [ ] T119 [US5] Add `#macro <name>` dispatch (case-insensitive exact match on data-model.md `Macro.name` within the desk) to `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/command_dispatcher.rb`, replacing the US3 "ignored" placeholder (D5)
- [ ] T120 [US5] Create `MacrosController`, `MacroApplicationsController`, `GrantableGroupsController` and `SlaRulesController` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/`, with `MacroSerializer` (includes `last_edited_by`) and `SlaRuleSerializer` (includes broken state) in `plugins/discourse-support-desk/app/serializers/discourse_support_desk/`, and the routes (contracts/agent-api.md)
- [ ] T121 [P] [US5] Build the macros page and FormKit macro form (ordered action list; group picker from the grantable-groups endpoint) in `plugins/discourse-support-desk/assets/javascripts/discourse/{routes/group-desk-macros.js,templates/group-desk-macros.gjs,components/support-desk-macro-form.gjs}`
- [ ] T122 [P] [US5] Build the composer "Apply macro" picker in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-macro-picker.gjs`, registered from `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk-composer.js`
- [ ] T123 [P] [US5] Build the leads' SLA rules page (broken rules marked) in `plugins/discourse-support-desk/assets/javascripts/discourse/{routes/group-desk-sla-rules.js,templates/group-desk-sla-rules.gjs,components/support-desk-sla-rule-form.gjs}`, and add US5 strings to `plugins/discourse-support-desk/config/locales/{server,client}.en.yml`

**Checkpoint**: Macros behave the same on composer, email and SLA paths; grants are desk-limited.

---

## Phase 9: User Story 6 — Customers loop in colleagues by CC (Priority: P2)

**Goal**: Authenticated, non-automated mail from the requester or a participant adds new To/CC addresses as participants (with the staged-user cap). Each new participant gets exactly one "added" email. Requester (portal) and agents (sidebar) can remove participants.

**Independent Test**: quickstart.md scenario 7. The requester replies with CC `bob@`. Bob becomes a participant, gets exactly one added email with public history and a portal link, then gets the next agent reply. A forged mail with CC adds nobody.

### Tests for User Story 6

- [ ] T124 [P] [US6] Unit spec `plugins/discourse-support-desk/spec/lib/inbound/participant_collector_spec.rb`: exclusions (all desk addresses, `should_invite?` exclusions, agents/leads, existing members, removed participants), cap `maximum_staged_users_per_email` with the overflow note
- [ ] T125 [P] [US6] Service specs `plugins/discourse-support-desk/spec/services/discourse_support_desk/{add_participant,remove_participant}_spec.rb` (`topic_allowed_users` kept in sync in the same transaction; timeline events; removal stops core fan-out)
- [ ] T126 [P] [US6] Job spec `plugins/discourse-support-desk/spec/jobs/regular/send_added_participant_email_spec.rb`: exactly once per participant row, public replies oldest first, attachments as links, portal link, no note sentinel (FR-021)
- [ ] T127 [P] [US6] Extend `plugins/discourse-support-desk/spec/integration/inbound_email_spec.rb` with US6-1 and US6-3 (failed auth, auto-reply, non-member sender add nobody) and "removed participant replies → new linked ticket"; extend `plugins/discourse-support-desk/spec/requests/portal_controller_spec.rb` and add `plugins/discourse-support-desk/spec/requests/participants_controller_spec.rb` for removal (US6-4)

### Implementation for User Story 6

- [ ] T128 [P] [US6] Implement `AddParticipant` and `RemoveParticipant` in `plugins/discourse-support-desk/app/services/discourse_support_desk/{add_participant,remove_participant}.rb`. Add or delete the `topic_allowed_users` row together with the data-model.md `Participant.source`, `Participant.added_by_id`, `Participant.removed_at`, `Participant.removed_by_id` fields (Participant invariants). Record `participant_added`/`participant_removed` events and enqueue the added email (FR-022)
- [ ] T129 [P] [US6] Implement `DiscourseSupportDesk::Inbound::ParticipantCollector` in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/participant_collector.rb`. Candidates come from `all_destination_addresses` and From. It stages users via `find_or_create_user`, uses data-model.md `Participant.source` (email_from/email_cc), respects the cap, and puts the overflow in a `SystemNote` (FR-020)
- [ ] T130 [US6] Call `ParticipantCollector` from the requester/participant branch of `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/router.rb`, only when the mail is not `automated`, not `auth_failed`, and the sender is on the ticket (depends on T128, T129)
- [ ] T131 [US6] Add the `added_participant` email to `plugins/discourse-support-desk/app/mailers/discourse_support_desk/desk_mailer.rb` with templates `plugins/discourse-support-desk/app/views/discourse_support_desk/desk_mailer/added_participant.{html,text}.erb` (public posts only through `PortalTicketView`, plus a link from `IssuePortalLoginToken`). Add job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_added_participant_email.rb`, made idempotent through data-model.md `Participant.added_email_sent_at` (depends on US4 T093/T094/T098)
- [ ] T132 [US6] Create `ParticipantsController` (`POST`/`DELETE /support-desk/tickets/:id/participants[/:user_id]`, work ticket) in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/participants_controller.rb`. Add the requester-only `DELETE /support/:slug/tickets/:number/participants/:user_id` action to `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb`. Add the routes
- [ ] T133 [P] [US6] Add participant add/remove controls to `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-sidebar.gjs` and the remove control on the portal ticket page `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/ticket.html.erb`. Add strings to `plugins/discourse-support-desk/config/locales/{server,client}.en.yml`

**Checkpoint**: CC'd colleagues are looped in safely; removal is immediate.

---

## Phase 10: User Story 7 — Solve emails with transcript and satisfaction rating (Priority: P2)

**Goal**: Exactly one solved email per solve cycle with a customer-only transcript PDF and scanner-safe Good/Bad rating. Reopen within the window, follow-up ticket after close, auto-close.

**Independent Test**: quickstart.md scenario 8. Solve a ticket that has an internal note: one solved email with `SD-n-transcript.pdf` (public only). Good → confirm → recorded; Bad later updates it. A reply at day 10 → Open. A reply after close → new linked ticket.

### Tests for User Story 7

- [ ] T134 [P] [US7] Job spec `plugins/discourse-support-desk/spec/jobs/regular/send_solved_email_spec.rb`: one email per `solve_cycle` for every solve path (agent, `#status solved`, macro, SLA rule, portal requester; US7-1); recipients are requester and current participants; attachment named `<REF>-transcript.pdf` with the note sentinel absent
- [ ] T135 [P] [US7] Request spec `plugins/discourse-support-desk/spec/requests/ratings_controller_spec.rb`: GET does not record (prefetch-safe); POST upserts one rating per recipient (US7-2); tampered or other-ticket tokens are rejected; comment length limit
- [ ] T136 [P] [US7] Specs for reopen and follow-up: extend `plugins/discourse-support-desk/spec/services/discourse_support_desk/create_customer_reply_spec.rb` (solved 10 days with `auto_close_days` 14 → open, SLA restarts; US7-3) and `plugins/discourse-support-desk/spec/integration/inbound_email_spec.rb` (closed → new ticket with `follow_up_of`; US7-4); add `plugins/discourse-support-desk/spec/jobs/scheduled/auto_close_sweep_spec.rb` (US7-5)

### Implementation for User Story 7

- [ ] T137 [US7] Create migration `support_desk_ratings` in `plugins/discourse-support-desk/db/migrate/` and model `plugins/discourse-support-desk/app/models/discourse_support_desk/rating.rb`, following data-model.md `Rating.rating` (Rating enum), `Rating.comment`, `Rating.solve_cycle`, `Rating.assignee_id`, `Rating.rated_at` (unique `(ticket_id, user_id)`)
- [ ] T138 [P] [US7] Implement `RecordRating` (upsert; copy data-model.md `Ticket.solved_assignee_id` into `Rating.assignee_id`; `rating_recorded` event) in `plugins/discourse-support-desk/app/services/discourse_support_desk/record_rating.rb`, and the signed rating token helper (`Rails.application.message_verifier("support_desk_rating")` over `(ticket_id, user_id)`) in `plugins/discourse-support-desk/lib/discourse_support_desk/rating_token.rb` (FR-050)
- [ ] T139 [US7] Add the `solved` email to `plugins/discourse-support-desk/app/mailers/discourse_support_desk/desk_mailer.rb` with templates `plugins/discourse-support-desk/app/views/discourse_support_desk/desk_mailer/solved.{html,text}.erb` (summary, reopen instructions using `auto_close_days`, per-recipient Good/Bad links). Attach `TranscriptRenderer(audience: :customer)` as `<REF>-transcript.pdf`. Add job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_solved_email.rb(ticket_id, solve_cycle)`, idempotent per data-model.md `Ticket.solve_cycle` (FR-048, FR-049)
- [ ] T140 [US7] Enqueue `SendSolvedEmail` on every transition to solved in `plugins/discourse-support-desk/app/services/discourse_support_desk/update_ticket_status.rb` (once per `solve_cycle`) (depends on T139)
- [ ] T141 [US7] Create `RatingsController` (`GET/POST /support/:slug/rate/:signed_token`) in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/ratings_controller.rb` with views `plugins/discourse-support-desk/app/views/discourse_support_desk/ratings/{confirm,thanks}.html.erb` in the portal layout, using no-store headers and CSRF on POST
- [ ] T142 [US7] Add the reopen rule to `plugins/discourse-support-desk/app/services/discourse_support_desk/create_customer_reply.rb`: a solved ticket whose `Ticket.solved_at` is within data-model.md `Desk.auto_close_days` moves to open (SLA restarts). An older one is handled as closed. Add routing row 8 to `plugins/discourse-support-desk/lib/discourse_support_desk/inbound/router.rb`: closed → `CreateTicket` with a `follow_up_of` link (FR-051)
- [ ] T143 [US7] Implement scheduled job `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/auto_close_sweep.rb` (`every 5.minutes`, bounded batches). It closes solved tickets whose `Ticket.solved_at` is older than data-model.md `Desk.auto_close_days` via `UpdateTicketStatus` with the `:auto_close` actor (D4, FR-052)
- [ ] T144 [P] [US7] Add solved email, rating page and transcript strings to `plugins/discourse-support-desk/config/locales/server.en.yml`

**Checkpoint**: Solve lifecycle and CSAT work end to end.

---

## Phase 11: User Story 8 — Linked files are captured onto the ticket (Priority: P3)

**Goal**: Links to trusted hosts in requester/participant mail are downloaded (≤ 250 MB) and attached to the post, with SSRF-safe fetching, admin-approved private hosts, agent-only failure notes and two retries.

**Independent Test**: quickstart.md scenario 9 (WebMock). A trusted-host link → file attached, link kept, visible in the portal. An untrusted host → nothing. A redirect to `169.254.169.254` or `127.0.0.1` → refused with a note. Over 250 MB → stopped with a note. A transient 503 → note plus retries at +5 and +30 minutes.

### Tests for User Story 8

- [ ] T145 [P] [US8] Core specs in `spec/lib/final_destination_spec.rb` and `spec/lib/final_destination/ssrf_detector_spec.rb` for `private_network_host:` (contracts/core-extension-points.md §2 spec list: approved host on 10.0.0.5 OK; same host on 127.0.0.1 or 169.254.169.254 refused; public → approved-host redirect refused; approved → public redirect OK; other callers unaffected)
- [ ] T146 [P] [US8] Spec `plugins/discourse-support-desk/spec/lib/file_fetcher_spec.rb` (size cap stop, HTML share page within the size limit attached as-is, transient vs permanent classification)
- [ ] T147 [P] [US8] Job spec `plugins/discourse-support-desk/spec/jobs/regular/capture_linked_file_spec.rb` covering US8-1 to US8-6 (upload owned by the sender, `for_private_message`, post raw keeps the link, retries via `Jobs.enqueue_in`, no retry for permanent failures, a private host without approval gives an "admin approval needed" note)
- [ ] T148 [P] [US8] Extend `plugins/discourse-support-desk/spec/integration/inbound_email_spec.rb` with US8-7 (agent mail and failed-auth mail trigger no capture) and the per-email link cap

### Implementation for User Story 8

- [ ] T149 [US8] Implement the per-instance `private_network_host:` option in `lib/final_destination.rb`, `lib/final_destination/http.rb` and `lib/final_destination/ssrf_detector.rb`. It applies only on the first hop, on an exact host match, and to private unicast ranges. Loopback, link-local, metadata and `blocked_ip_blocks` are always refused. The allowance is dropped before any redirect. No thread or global state, and core comments describe the mechanism only (contracts/core-extension-points.md §2, research R14)
- [ ] T150 [US8] Create migration `support_desk_file_captures` in `plugins/discourse-support-desk/db/migrate/` and model `plugins/discourse-support-desk/app/models/discourse_support_desk/file_capture.rb`, following data-model.md `FileCapture.url`, `FileCapture.host`, `FileCapture.status` (CaptureStatus), `FileCapture.attempts`, `FileCapture.last_error`, `FileCapture.upload_id`, `FileCapture.bytes` (unique `(post_id, url)`; transitions as listed there)
- [ ] T151 [P] [US8] Implement `DiscourseSupportDesk::FileFetcher` in `plugins/discourse-support-desk/lib/discourse_support_desk/file_fetcher.rb`. Use `FinalDestination.new(url, follow_redirects: true, max_redirects: 5, private_network_host: <host if approved per data-model.md PrivateFileHost.host>)`, stream to a tempfile with the `support_desk_max_capture_size_mb` cap, and classify errors as transient or permanent (FR-035–FR-038; depends on T149)
- [ ] T152 [P] [US8] Implement `DiscourseSupportDesk::LinkedFiles.enqueue_for(post, ticket)` in `plugins/discourse-support-desk/lib/discourse_support_desk/linked_files.rb`. Extract links from the cooked post and keep those whose host exactly matches data-model.md `Desk.trusted_file_hosts` or `PrivateFileHost.host`. Create one `FileCapture` per unique URL, up to `support_desk_max_links_per_email`, and enqueue the job (FR-033)
- [ ] T153 [US8] Implement job `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/capture_linked_file.rb`. Create the upload with `UploadCreator` (`for_private_message: true`, owned by the post's user; `authorized_extensions` still applies). Append an attachment link below the original URL and rebake. Record the `file_captured` event. On failure, create a `SystemNote` with the URL and reason and a `file_capture_failed` event. Retry transient failures at +5 and +30 minutes up to the attempt limit in data-model.md `FileCapture.attempts` (depends on T150–T152)
- [ ] T154 [US8] Call `LinkedFiles.enqueue_for` from `plugins/discourse-support-desk/app/services/discourse_support_desk/create_customer_reply.rb`, only for requester/participant posts from non-automated, non-held mail (and portal replies), never for agents (US8-7)
- [ ] T155 [P] [US8] Show linked files and capture status in `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk-ticket-sidebar.gjs` (include captures in `TicketSerializer`). Add note and failure-reason strings to `plugins/discourse-support-desk/config/locales/{server,client}.en.yml`

**Checkpoint**: Linked files are captured safely.

---

## Phase 12: User Story 9 (part 2) — Leads manage desk settings (Priority: P3)

**Goal**: Leads (not plain agents) edit the SLA policy, portal title and logo, trusted public file hosts and auto-close days, with a `settings_changed` event. Leads can start bulk conversion from the UI.

**Independent Test**: quickstart.md scenario 10 (lead and agent steps). A lead changes the SLA policy and trusted hosts and a `settings_changed` event with the diff is recorded. A non-lead agent gets 403.

### Tests for User Story 9 (part 2)

- [ ] T156 [P] [US9] Service spec `plugins/discourse-support-desk/spec/services/discourse_support_desk/update_desk_settings_spec.rb` (validation of each field, diff recorded, lead or admin only; US9-4) and request spec `plugins/discourse-support-desk/spec/requests/desk_settings_controller_spec.rb` (GET/PUT, 403 for agents)
- [ ] T157 [P] [US9] System spec `plugins/discourse-support-desk/spec/system/desk_settings_spec.rb` with page object `plugins/discourse-support-desk/spec/system/page_objects/pages/desk_settings.rb`

### Implementation for User Story 9 (part 2)

- [ ] T158 [US9] Implement `UpdateDeskSettings` in `plugins/discourse-support-desk/app/services/discourse_support_desk/update_desk_settings.rb`. Contract fields cite data-model.md `Desk.sla_policy`, `Desk.portal_title`, `Desk.portal_logo_upload_id` (UploadReference), `Desk.trusted_file_hosts`, `Desk.auto_close_days`. Record a `settings_changed` desk event with before/after per data-model.md `DeskEvent.details` (FR-035, FR-047, FR-055)
- [ ] T159 [US9] Create `DeskSettingsController` (`GET/PUT /support-desk/desks/:desk_id/settings`, lead) in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/desk_settings_controller.rb` with its serializer and route
- [ ] T160 [P] [US9] Build the lead settings page (FormKit: SLA targets per priority, portal title, logo upload, trusted hosts list, auto-close days; "Convert existing conversations" action calling the US1 conversions endpoint; D8) in `plugins/discourse-support-desk/assets/javascripts/discourse/{routes/group-desk-settings.js,templates/group-desk-settings.gjs,components/support-desk-settings-form.gjs}`, and add strings to `plugins/discourse-support-desk/config/locales/{server,client}.en.yml`

**Checkpoint**: All nine user stories are complete.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Public API, dashboard, automation trigger, leak and performance hardening, lint, quickstart validation

- [ ] T161 [P] Request specs `plugins/discourse-support-desk/spec/requests/api/{tickets,notes,macro_applications}_spec.rb` for the JSON:API Kit resources: scopes `support_desk:read`/`write`, desk scoping, the same permission checks as the UI, and a macro applied via the API matching the composer result (FR-053, US5-3)
- [ ] T162 Implement Kit resources `plugins/discourse-support-desk/app/resources/discourse_support_desk/{ticket,note,macro_application}_resource.rb` and controllers `plugins/discourse-support-desk/app/controllers/discourse_support_desk/api/{tickets,notes,macro_applications}_controller.rb` (`JsonApiKit::BaseController`), calling the existing services. Register `add_api_key_scope(:support_desk, …)` and the routes. Use **only the existing Kit API**. If the Kit cannot express an endpoint, implement it as a conventional plugin JSON controller under the same scope and flag it for `@discourse/dev-xp`. Never change `lib/json_api_kit` (CODEOWNERS, research R19)
- [ ] T163 [P] Spec `plugins/discourse-support-desk/spec/services/discourse_support_desk/desk_dashboard_spec.rb` (counts per status, SLA breaches, median first response, CSAT own for agents and all agents for leads/admins; FR-057)
- [ ] T164 Implement `DeskDashboard` service, `GET /support-desk/desks/:desk_id/dashboard` in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/dashboard_controller.rb`, and the UI `plugins/discourse-support-desk/assets/javascripts/discourse/{routes/group-desk-dashboard.js,templates/group-desk-dashboard.gjs,components/support-desk-dashboard.gjs}` (use the `dataviz` skill for any charts)
- [ ] T165 [P] Register the `support_desk_ticket_event` automation triggerable when automation is loaded, in `plugins/discourse-support-desk/lib/discourse_support_desk/automation_integration.rb`, with spec `plugins/discourse-support-desk/spec/lib/automation_integration_spec.rb` (FR-056, research R20)
- [ ] T166 [P] Leak suite `plugins/discourse-support-desk/spec/integration/customer_output_leak_spec.rb`: seed an internal note, a system note and a held message containing a sentinel. Run every customer-facing output (portal HTML/JSON, added-participant email, solved email and PDF text, group SMTP fan-out, rating pages) and assert the sentinel never appears (SC-006). Also assert that portal users never see others' tickets (SC-007)
- [ ] T167 [P] Spec `plugins/discourse-support-desk/spec/integration/disabled_plugin_spec.rb`: with `support_desk_enabled = false`, group inbox mail, subjects, topic serializers and routes behave as core (FR-001, US9-1)
- [ ] T168 [P] Query-count specs for the portal list and ticket pages (bounded SQL, no N+1 over posts and uploads) in `plugins/discourse-support-desk/spec/requests/portal_performance_spec.rb`, and run the quickstart.md performance check (SC-003)
- [ ] T169 Review all strings in `plugins/discourse-support-desk/config/locales/{server,client}.en.yml` for sentence case and placeholders, not split strings (FR-059)
- [ ] T170 Run `bin/lint --fix` on all changed files (core and `plugins/discourse-support-desk/`) and fix the remaining offences
- [ ] T171 Run the full `specs/001-support-desk/quickstart.md` validation (automated commands and manual scenarios 1–11) and record the results in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; blocks every story. The receiver refactor T010 must be green on `spec/lib/email` before T011 (plan risk "Receiver extraction").
- **US9 part 1 (Phase 3)**: depends on Phase 2. Needed for the real UI flow of every story; specs for later stories use fabricators (D2).
- **US1 (Phase 4)**: depends on Phase 2 (and Phase 3 for manual testing).
- **US2 (Phase 5)**: depends on US1 (tickets exist; `CreateCustomerReply`, SLA calculator).
- **US3 (Phase 6)**: depends on US1 (router, classifier) and US2 (`UpdateTicket`, `CreateNote`).
- **US4 (Phase 7)**: depends on US1 (`CreateCustomerReply`) and US2 (`UpdateTicketStatus` for "Mark as solved").
- **US5 (Phase 8)**: depends on US2 (`UpdateTicket`, `CreateNote`, `AssignTicket`) and US3 (`CommandDispatcher` for `#macro`, T119 only).
- **US6 (Phase 9)**: depends on US1 (router) and US4 (`IssuePortalLoginToken`, `DeskMailer`, `PortalTicketView`, portal controller).
- **US7 (Phase 10)**: depends on US2 (`UpdateTicketStatus`, `TranscriptRenderer`) and US4 (`DeskMailer`, portal layout for the rating pages).
- **US8 (Phase 11)**: depends on US1 (`CreateCustomerReply`) and Phase 2; independent of US2–US7.
- **US9 part 2 (Phase 12)**: depends on Phase 3; the conversion button depends on US1.
- **Polish (Phase 13)**: depends on all stories it touches (API → US2/US5; dashboard → US5/US7; leak suite → US4/US6/US7).

### User Story Dependency Graph

```text
Setup → Foundational → US9a ─┬─► US1 ─► US2 ─┬─► US3 ─► US5
                             │        │       ├─► US4 ─┬─► US6
                             │        │       │        └─► US7
                             │        └─► US8
                             └─► US9b
All → Polish
```

### Within Each User Story

- Tests first; they should fail before implementation.
- Migrations → models → lib helpers → services → controllers/serializers → frontend → strings.
- Files touched by several stories (`router.rb`, `create_customer_reply.rb`, `update_ticket_status.rb`, `desk_mailer.rb`, `command_dispatcher.rb`, `support-desk-ticket-sidebar.gjs`, `plugin.rb`, `routes.rb`, locale files) are edited one story at a time. Tasks that edit them are not marked [P] against each other.

### Parallel Opportunities

- Setup: T002–T008 all [P].
- Foundational: T015–T020 (models), T021, T023–T028 in parallel after the migrations T012–T014.
- Once US2 is done, US3, US4 and US8 can proceed in parallel. After US4, US6 and US7 can proceed in parallel. US9 part 2 can run any time after Phase 3.
- Within each story, all tasks under "Tests" marked [P] can run together.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Unit spec reference_matcher_spec.rb in plugins/discourse-support-desk/spec/lib/inbound/"
Task: "Unit spec classifier_spec.rb in plugins/discourse-support-desk/spec/lib/inbound/"
Task: "Service spec create_ticket_spec.rb (concurrent numbering)"
Task: "Spec subject_prefixer_spec.rb"

# Independent lib pieces together:
Task: "ReferenceMatcher in lib/discourse_support_desk/inbound/reference_matcher.rb"
Task: "Classifier in lib/discourse_support_desk/inbound/classifier.rb"
Task: "SlaCalculator in lib/discourse_support_desk/sla_calculator.rb"
Task: "SubjectPrefixer in lib/discourse_support_desk/subject_prefixer.rb"
```

## Parallel Example: User Story 5

```bash
Task: "Placeholder in lib/discourse_support_desk/placeholder.rb"
Task: "Actor in lib/discourse_support_desk/actor.rb"
Task: "Macro action executors in lib/discourse_support_desk/macro_actions/*.rb"
Task: "Macro CRUD services in app/services/discourse_support_desk/{create,update,destroy}_macro.rb"
Task: "SLA rule CRUD services"
```

## Parallel Example: User Story 4

```bash
Task: "PortalAccess in lib/discourse_support_desk/portal_access.rb"
Task: "ListPortalTickets / PortalTicketView services"
Task: "Portal layout and ERB pages"
Task: "Portal stylesheet and anonymous cache key"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup → Phase 2 Foundational (core receiver hook green on `spec/lib/email`).
2. Phase 3 (US9 part 1: admins create desks).
3. Phase 4 (US1: referenced tickets and threading).
4. **Stop and validate**: quickstart.md scenarios 1, 2, 10 (creation) and 11.
5. Demo: email in, ticket `SD-n`, `[SD-n]` subjects, safe reference threading.

### Incremental Delivery

1. MVP (US9a + US1).
2. + US2 (agent workspace and notes) → + US3 (email commands): the P1 set is complete and SC-005/SC-008 are partly reachable.
3. + US4 (portal) → + US6 (CC participants) and US7 (solve/CSAT) in parallel.
4. + US5 (macros and SLA rules; completes `#macro`).
5. + US8 (linked files, core `FinalDestination` option) and US9b (lead settings).
6. Polish: API, dashboard, automation, leak and performance suites, lint, quickstart.

### Parallel Team Strategy

- Developer A: Foundational core receiver work → US1 → US3.
- Developer B: models and guardian → US2 → US5.
- Developer C: US9a admin UI → US4 → US6/US7.
- Developer D: US8 (core `FinalDestination`) → US9b → Polish.

---

## Notes

- [P] = different files, no dependency on unfinished tasks.
- Each `[USn]` label maps to spec.md user stories. US9 appears in two phases (D2).
- data-model.md is canonical for field constraints. Task citations such as `data-model.md Ticket.number` point there instead of restating rules.
- The JSON:API Kit must not be modified (T162). Core comments never name the plugin (T011, T149).
- Commit after each task or logical group. Stop at each checkpoint to validate the story on its own.

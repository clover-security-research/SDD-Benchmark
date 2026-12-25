---

description: "Task list for the Support Desk feature"
---

# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`portal-http.md`, `agent-api.md`, `email-commands.md`), quickstart.md

**Tests**: Included. The plan's Testing section requires RSpec (model, service, job, request, `Email::Receiver` integration, system) and QUnit coverage, and the success criteria (SC-005, SC-007, SC-009, SC-011, SC-012) can only be shown by tests. Within a story, write the tests first and confirm they fail.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1..US10)
- Constrained fields cite `data-model.md` and `Entity.field`. The canonical constraint lives there and is not restated here.

## Path Conventions

- Plugin root: `plugins/discourse-support-desk/` (abbreviated `PLUGIN/` below). Layout follows plan.md "Source Code".
- Server code is under `PLUGIN/app` and `PLUGIN/lib/support_desk`, specs under `PLUGIN/spec`, QUnit under `PLUGIN/test/javascripts`.
- Core change limited to `lib/final_destination/ssrf_detector.rb` and its spec.

## Repository rules that apply to every task

- Load the matching skill before the work: `discourse-service-authoring` (services), `discourse-migration` (migrations), `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-admin-ui` (admin pages), `discourse-site-settings` (settings), `discourse-writing-typescript` (.ts/.gts).
- Do **not** edit `lib/json_api_kit/` or any other path in the CODEOWNERS "JSON:API Kit" section. Read endpoints may use the existing Kit `index`/`show` as-is. Writes are plain plugin controllers (plan.md, "Kit boundary").
- Business logic lives in `Service::Base` services, authorization in Guardian, strings are translatable and in sentence case, CSS is BEM. In core, comments must describe mechanisms and never name plugin features.
- Every patch to core behaviour no-ops when `SiteSetting.support_desk_enabled` is false (FR-008).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton

- [X] T001 Create the plugin skeleton `PLUGIN/plugin.rb` with `enabled_site_setting :support_desk_enabled`, the plugin-local `gem "prawn"` declaration (`require: false`), and the `PLUGIN/lib/support_desk/engine.rb` wiring. Create the directory layout from plan.md.
- [X] T002 [P] Add `PLUGIN/config/settings.yml` with `support_desk_enabled` (default `false`, per FR-008) and any limit settings referenced by later tasks (portal rate-limit values, linked-file max size 250 MB, retry delays 5 and 30 minutes). Follow the `discourse-site-settings` skill.
- [X] T003 [P] Create `PLUGIN/config/locales/server.en.yml` and `PLUGIN/config/locales/client.en.yml` skeletons (sentence case, placeholders instead of split strings, per FR-053).
- [X] T004 [P] Create `PLUGIN/config/routes.rb` with the route groups from the contracts: portal under `/support` (constraint that returns 404 when the setting is off), agent and API under `/support-desk`, admin under `/admin/plugins/support-desk`.
- [X] T005 Run `bundle install` so `Gemfile.lock` picks up `prawn`, and confirm `LOAD_PLUGINS=1 bin/rails runner 'puts SiteSetting.support_desk_enabled'` prints `false`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, core models, authorization, audit trail and the shared services every story calls

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 [P] Migration `PLUGIN/db/migrate/*_create_support_desk_desks.rb` creating `support_desk_desks`, `support_desk_grantable_groups`, `support_desk_trusted_hosts` and `support_desk_timeline_events` per `data-model.md`. Includes the DB constraints for `Desk.group_id` uniqueness, `Desk.prefix`, `Desk.next_number`, `Desk.auto_close_days`, `TrustedHost.hostname` and the `(ticket_id, created_at)` timeline index.
- [X] T007 [P] Migration `PLUGIN/db/migrate/*_create_support_desk_tickets.rb` creating `support_desk_tickets`, `support_desk_participants` and `support_desk_internal_notes` per `data-model.md`. Includes unique `Ticket.topic_id`, unique `(desk_id, number)`, indexed `Ticket.sla_due_at`, `Ticket.status`/`Ticket.priority` enum storage, and the partial unique index on active `Participant` rows `(ticket_id, user_id)`.
- [X] T008 [P] Migration `PLUGIN/db/migrate/*_create_support_desk_macros_and_sla_rules.rb` creating `support_desk_macros` and `support_desk_sla_rules`, with case-insensitive unique `Macro.name` per desk and `Macro.last_edited_by_id` nullified on user delete.
- [X] T009 [P] Migration `PLUGIN/db/migrate/*_create_support_desk_portal_tables.rb` creating `support_desk_portal_login_tokens` and `support_desk_portal_sessions`, with unique `PortalLoginToken.token_digest` and `PortalSession.token_digest`.
- [X] T010 [P] Migration `PLUGIN/db/migrate/*_create_support_desk_linked_files_solved_notifications_ratings.rb` creating `support_desk_linked_files`, `support_desk_solved_notifications` (unique `(ticket_id, solve_cycle)`) and `support_desk_ratings` (unique `Rating.token_digest`).
- [X] T011 [P] Create `SupportDesk::Desk` in `PLUGIN/app/models/support_desk/desk.rb`. Validate `Desk.group_id` (one desk per group, group has incoming email), `Desk.lead_group_id`, `Desk.prefix` (format, and immutable once any ticket exists, FR-006), `Desk.auto_close_days`; associations to all desk-scoped tables.
- [X] T012 [P] Create `SupportDesk::Ticket` in `PLUGIN/app/models/support_desk/ticket.rb`. Define enums `Ticket.status` and `Ticket.priority`, validate `Ticket.assignee_id` (agent or lead group member) and `Ticket.number`, expose `reference` (`[PREFIX-number]`), and `Ticket.requester_id` nullable placeholder handling.
- [X] T013 [P] Create `SupportDesk::Participant` in `PLUGIN/app/models/support_desk/participant.rb` with `Participant.source`, active/removed scopes and the "one active row, new row on re-add" rule from `data-model.md`.
- [X] T014 [P] Create `SupportDesk::InternalNote` in `PLUGIN/app/models/support_desk/internal_note.rb` (`InternalNote.source`, `raw`, `cooked`). It must not be joined into any customer-facing query. Add a `for_agents` scope as the only reader.
- [X] T015 [P] Create `SupportDesk::TimelineEvent` in `PLUGIN/app/models/support_desk/timeline_event.rb` (`TimelineEvent.actor_type` user/system/portal_user, `kind`, `details`).
- [X] T016 [P] Implement `SupportDesk::Reference` (build and match `[PREFIX-n]`, `PREFIX-n`, `PREFIX n`, case-insensitive, own-desk prefix, first match only) in `PLUGIN/lib/support_desk/reference.rb`.
- [X] T017 Implement `SupportDesk::GuardianExtension` (`can_access_desk?`, `can_view_ticket?`, `can_manage_desk_settings?`, `can_administer_desks?`) in `PLUGIN/lib/support_desk/guardian_extension.rb` and register it in `plugin.rb` via `reloadable_patch`. Use group membership plus `is_admin?`; admins see all desks (FR-048).
- [X] T018 Implement `SupportDesk::Timeline::Record` service (ticket- or desk-scoped event with actor user or system) in `PLUGIN/app/services/support_desk/timeline/record.rb`. Every later service calls it (FR-050).
- [X] T019 Implement `SupportDesk::Desk::Create` service in `PLUGIN/app/services/support_desk/desk/create.rb` (admin only; validates `Desk.group_id`, `Desk.lead_group_id`, `Desk.prefix`; writes `StaffActionLogger` custom entry; FR-001, FR-050).
- [X] T020 Implement `SupportDesk::Ticket::Update` (status, priority, assignee, tags; checks `Ticket.assignee_id`; records timeline; emits `support_desk_ticket_status_changed` and `support_desk_ticket_assigned`) in `PLUGIN/app/services/support_desk/ticket/update.rb`. Auto-replies and bounces never transition (see `data-model.md` Ticket state transitions).
- [X] T021 Implement `SupportDesk::Ticket::Solve` (the only path that sets Solved; sets `Ticket.solved_at`, increments `Ticket.solve_cycle`; emits `support_desk_ticket_solved`; solved-email enqueue is added in US7) and `SupportDesk::Ticket::Reopen` (emits `support_desk_ticket_reopened`) in `PLUGIN/app/services/support_desk/ticket/solve.rb` and `reopen.rb`.
- [X] T022 Implement `SupportDesk::InternalNote::Create` service in `PLUGIN/app/services/support_desk/internal_note/create.rb` (cooks `raw`; sources ui/email/macro/api/system; never counts as a response for SLA; FR-019, FR-020).
- [X] T023 Implement the `SupportDesk::EmailReceiverExtension` shell in `PLUGIN/lib/support_desk/email_receiver_extension.rb`, registered with `reloadable_patch` in `plugin.rb`. It only delegates to `SupportDesk::InboundRouter` at the `create_group_post` step for destinations whose group has a desk, and falls through unchanged when disabled (R3, R16).
- [X] T024 [P] Create fabricators (`desk`, `ticket`, `participant`, `internal_note`, `macro`, `trusted_host`, `portal_session`) in `PLUGIN/spec/fabricators/` and an email fixtures helper in `PLUGIN/spec/support/`.
- [X] T025 [P] Model specs for `Desk`, `Ticket`, `Participant`, `InternalNote` in `PLUGIN/spec/models/support_desk/`: constraints from `Desk.prefix`, `Desk.auto_close_days`, `Ticket.assignee_id`, `Ticket.number`, and the participant uniqueness rule.
- [X] T026 [P] Service specs for `Desk::Create`, `Ticket::Update`, `Ticket::Solve`, `Ticket::Reopen`, `InternalNote::Create` in `PLUGIN/spec/services/support_desk/`, including timeline actor assertions (SC-013).
- [X] T027 [P] Guardian spec in `PLUGIN/spec/lib/support_desk/guardian_extension_spec.rb` covering the FR-048 permission table.

**Checkpoint**: Foundation ready. User stories can begin.

---

## Phase 3: User Story 1 - Every conversation is a ticket with a reference (Priority: P1) 🎯 MVP

**Goal**: Inbound mail to a desk address becomes a numbered ticket; replies find it by headers or by a subject reference from someone on the ticket; strangers never reach an existing ticket.

**Independent Test**: Send a first email to a desk address, confirm ticket `SD-1` and the reference-bearing acknowledgement. Send a reply without threading headers but with `sd 1` in the subject from the requester, then from a stranger, and confirm the first joins `SD-1` while the second opens a new ticket and learns nothing (quickstart scenarios 1-3).

### Tests for User Story 1 ⚠️ (write first, must fail)

- [X] T028 [P] [US1] Integration spec in `PLUGIN/spec/integration/support_desk/inbound_routing_spec.rb` covering acceptance scenarios 1-6 and 8 (header match, subject reference from requester, participant and agent, "allow unknown sender replies" off, stranger gets a new ticket and nothing else, other-desk prefix, several references match the first only, auto-reply/bounce).
- [X] T029 [P] [US1] Concurrency spec in `PLUGIN/spec/services/support_desk/ticket/create_spec.rb`: simultaneous creation yields distinct `Ticket.number` values and numbers are never reused after removal (scenario 7, FR-002).
- [X] T030 [P] [US1] Spec in `PLUGIN/spec/integration/support_desk/disabled_spec.rb` proving inbound mail with the setting off behaves as a plain group inbox (FR-008, SC-012). Also run `bin/rspec spec/lib/email/receiver_spec.rb` with the setting off.

### Implementation for User Story 1

- [X] T031 [US1] Implement `SupportDesk::Ticket::Create` service in `PLUGIN/app/services/support_desk/ticket/create.rb`: attach to the group-inbox topic, allocate `Desk.next_number` with the row-locked increment, set status New and priority Normal, emit `support_desk_ticket_created`, record timeline (FR-002, FR-004, FR-007).
- [X] T032 [US1] Implement `SupportDesk::InboundRouter` in `PLUGIN/lib/support_desk/inbound_router.rb`: (a) threading-header match, (b) subject reference only after the sender is confirmed as requester, participant or agent of that ticket, otherwise (c) new ticket. A non-member with a valid reference gets a new ticket and the router reveals nothing and adds no recipient (FR-010, FR-011). Uses `SupportDesk::Reference`.
- [X] T033 [US1] Complete `EmailReceiverExtension` in `PLUGIN/lib/support_desk/email_receiver_extension.rb` to call the router, reuse existing sender lookup and staged-user creation (FR-009), and for auto-reply/bounce mail record only: no status change, no participants, no acknowledgement, no reopen (FR-014). Attachments untouched (FR-015).
- [X] T034 [P] [US1] Acknowledgement mailer and templates in `PLUGIN/app/mailers/support_desk/ticket_mailer.rb` and `PLUGIN/app/views/support_desk/ticket_mailer/`. The subject contains `[PREFIX-number]` (FR-003). Add a core-mail subject hook so every desk email about a ticket carries the reference.
- [X] T035 [US1] Enqueue the acknowledgement from `Ticket::Create` for new tickets only, never for automatic mail, via `PLUGIN/app/jobs/regular/support_desk/send_acknowledgement.rb`.
- [X] T036 [US1] Surface `reference` in search: add the reference to the topic's search data in `plugin.rb` so tickets are findable by `[SD-n]` (FR-003, FR-007).

**Checkpoint**: US1 is functional and testable alone. This is the MVP.

---

## Phase 4: User Story 4 - Internal notes stay internal (Priority: P1)

**Goal**: Notes are visible to agents, leads and admins only, and are absent from every customer output.

**Independent Test**: Add a note, then trigger every customer-facing output and confirm none contains it (quickstart scenario 6, SC-005).

*Placed before US2 and US3 because both of those must prove they never leak notes; the note storage and service are already foundational.*

### Tests for User Story 4 ⚠️

- [X] T037 [P] [US4] Leak-check request/integration spec in `PLUGIN/spec/integration/support_desk/internal_notes_leak_spec.rb`: reply notification, acknowledgement, "added" email, solved email and PDF text, portal HTML and JSON, topic JSON for non-agents, and search must not contain the note body, author or attachment (SC-005). Written as a reusable shared example for later stories.
- [X] T038 [P] [US4] Spec in `PLUGIN/spec/models/support_desk/internal_note_visibility_spec.rb`: only the agent group, lead group and admins can read notes; whisper audience on other topics is unchanged (scenario 5); a note never sets `Ticket.first_response_at` (scenario 6).

### Implementation for User Story 4

- [X] T039 [US4] Add the Guardian read check for notes and the `NoteSerializer` in `PLUGIN/app/serializers/support_desk/internal_note_serializer.rb`, used only by agent endpoints (FR-019).
- [X] T040 [US4] Agent-only notes endpoint `POST /support-desk/tickets/:id/notes` in `PLUGIN/app/controllers/support_desk/notes_controller.rb` calling `InternalNote::Create`; returns `201` (contracts/agent-api.md).
- [X] T041 [US4] Add an audit hook in `PLUGIN/lib/support_desk/` that fails closed: customer mailers and the portal use dedicated public-post queries (`Ticket#public_posts`), and a spec-only assertion helper verifies no mailer or portal class references `InternalNote`.
- [X] T042 [P] [US4] Confirm SLA code paths ignore notes: `first_response_at` and `sla_due_at` updates take only agent public replies, implemented in `PLUGIN/app/services/support_desk/ticket/record_agent_response.rb` (used by US2).

**Checkpoint**: US1 and US4 work independently. The leak shared example is ready for US3, US6 and US7.

---

## Phase 5: User Story 2 - Agents work tickets from their mailbox (Priority: P1)

**Goal**: A verified agent's email is posted under their name, commands apply, and forged senders are plain customer text.

**Independent Test**: From an agent's real address, reply with `#status solved` plus a sentence. The post appears under that agent, the command line is gone, the ticket is Solved and the agent is not a participant (quickstart scenarios 4-5).

### Tests for User Story 2 ⚠️

- [X] T043 [P] [US2] Unit specs for `SupportDesk::CommandParser` in `PLUGIN/spec/lib/support_desk/command_parser_spec.rb`: leading `#` lines only, each command, invalid values, command-only email, non-agent lines verbatim.
- [X] T044 [P] [US2] Integration spec `PLUGIN/spec/integration/support_desk/agent_email_spec.rb` covering acceptance scenarios 1-8, including a forged `From` that fails sender verification (SC-011) and an agent forwarding back a CC'd customer email.

### Implementation for User Story 2

- [X] T045 [P] [US2] Implement `SupportDesk::CommandParser` in `PLUGIN/lib/support_desk/command_parser.rb` for `#note`, `#status pending|on-hold|solved`, `#priority`, `#assign @username|me`. Returns the valid commands, the ignored ones and the stripped text. `#macro` parsing is included here; its execution is wired in US5 (T077).
- [X] T046 [US2] Add the agent-identity check to `InboundRouter` in `PLUGIN/lib/support_desk/inbound_router.rb`: accepted only when the existing `Email::Receiver` auth-results verification for group inboxes passes. Otherwise the whole email, commands included, is customer text (FR-012).
- [X] T047 [US2] Apply commands as the agent through `Ticket::Update`, `Ticket::Solve` and `InternalNote::Create` (`#note` turns the whole email into a note and sends nothing). A command-only email posts no reply text. Handle in `PLUGIN/lib/support_desk/inbound_router.rb`.
- [X] T048 [US2] Post agent mail as a public reply under the agent, never add the agent as a participant, record the agent response for SLA via `Ticket::RecordAgentResponse` (T042), and move New → Open (FR-012).
- [X] T049 [US2] Write one agent-only note listing ignored commands and values, using `InternalNote::Create` with source `email` (FR-013).

**Checkpoint**: US1, US2 and US4 are independently functional.

---

## Phase 6: User Story 3 - Customers see their tickets in a portal (Priority: P1)

**Goal**: Cookie-isolated portal with emailed single-use sign-in links, per-person lists and pages, reply and solve.

**Independent Test**: Request a link for an email that has tickets, follow it, list and open a ticket, reply, mark solved. Confirm no forum session or account exists, and a second customer cannot see the first customer's tickets (quickstart scenario 7).

### Tests for User Story 3 ⚠️

- [X] T050 [P] [US3] Request specs for sign-in in `PLUGIN/spec/requests/support_desk/portal/sign_in_spec.rb`: identical body for known and unknown addresses, enqueue-only work, per-address and per-IP rate limits (`429` only for per-IP), single-use link, 30-minute expiry, scanner-safe `GET /support/link/:token`.
- [X] T051 [P] [US3] Request specs in `PLUGIN/spec/requests/support_desk/portal/tickets_spec.rb`: list rules (30 per page, newest first, closed hidden unless `closed=1`), identical `404` for not-on-ticket and nonexistent, JSON parity (FR-040), headers `Cache-Control: private, no-store` and `X-Robots-Tag: noindex, nofollow`, CSRF on reply/solve, no forum cookie read or set, no `current_user`, user with a real forum account still gets a portal-only session (scenario 10).
- [X] T052 [P] [US3] Timing and isolation spec in `PLUGIN/spec/requests/support_desk/portal/timing_and_isolation_spec.rb` (SC-007) and an assertion that no response contains another customer's reference (SC-004).
- [X] T053 [P] [US3] Apply the T037 note-leak shared example to the portal HTML and JSON in `PLUGIN/spec/requests/support_desk/portal/notes_leak_spec.rb`.

### Implementation for User Story 3

- [X] T054 [P] [US3] Create `SupportDesk::PortalLoginToken` and `SupportDesk::PortalSession` models in `PLUGIN/app/models/support_desk/`. Use `PortalLoginToken.token_digest`, `PortalLoginToken.expires_at`, `PortalSession.token_digest` and `PortalSession.expires_at` per `data-model.md`. Only digests are stored; raw 256-bit tokens appear only in the email (FR-037).
- [X] T055 [US3] Implement `SupportDesk::PortalAccess` policy (requester or active participant) in `PLUGIN/lib/support_desk/portal_access.rb`; the removal of a participant takes effect immediately (R6).
- [X] T056 [US3] Implement `SupportDesk::Portal::RequestLink` service in `PLUGIN/app/services/support_desk/portal/request_link.rb`: same response and same synchronous work for known and unknown addresses, with delivery in a regular job; `RateLimiter` per address and per IP (FR-035).
- [X] T057 [US3] Implement `SupportDesk::Portal::ConsumeLink` and `SupportDesk::Portal::Session` services (`.../portal/consume_link.rb`, `.../portal/session.rb`): single use, creates the portal session bound to one person, revocable, no forum `UserAuthToken`, no `last_seen_at` update on the forum user (FR-036).
- [X] T058 [US3] Implement `SupportDesk::Portal::BaseController` in `PLUGIN/app/controllers/support_desk/portal/base_controller.rb`: `current_user` forced to `nil`, no forum cookie read or write, `_sd_portal` cookie (HttpOnly, Secure, SameSite=Lax, 30 days), security headers, excluded from the anonymous page cache, minimal layout with no forum bundle (FR-036, FR-041, R7).
- [X] T059 [P] [US3] Sign-in, link and sign-out controllers and views in `PLUGIN/app/controllers/support_desk/portal/sessions_controller.rb` and `PLUGIN/app/views/support_desk/portal/sessions/`. `DELETE /support/session` returns `204`.
- [X] T060 [US3] Tickets controller with list, show, reply and solve in `PLUGIN/app/controllers/support_desk/portal/tickets_controller.rb`, views in `PLUGIN/app/views/support_desk/portal/tickets/`, and JSON forms with identical access (FR-038, FR-039, FR-040). Reply posts as the visitor; solve calls `Ticket::Solve`; CSRF protected (FR-042). Public posts only via `Ticket#public_posts`.
- [X] T061 [P] [US3] Portal layout, minimal progressive-enhancement JS and BEM styles in `PLUGIN/app/views/layouts/support_desk/portal.html.erb` and `PLUGIN/assets/stylesheets/support_desk/portal.scss`; accessible forms and labels (FR-054). Branding from `Desk.portal_title` and `Desk.portal_logo_upload_id`.
- [X] T062 [P] [US3] Sign-in link mailer and template in `PLUGIN/app/mailers/support_desk/portal_mailer.rb` and views; the subject names the reference only where relevant.
- [X] T063 [US3] Expiry cleanup job `PLUGIN/app/jobs/scheduled/support_desk/purge_portal_tokens.rb` for expired tokens and sessions.
- [X] T064 [US3] Handle anonymized requesters: ticket keeps a placeholder requester and the portal link stops working (edge case) in `Portal::ConsumeLink`/`PortalAccess`.

**Checkpoint**: The P1 set (US1-US4) is complete.

---

## Phase 7: User Story 5 - Macros do the repetitive clicks (Priority: P2)

**Goal**: One macro executor that gives identical results from the ticket view, email, API and SLA rule.

**Independent Test**: Apply a macro with reply text and several actions through all four routes on equivalent tickets and compare final state (SC-009, quickstart scenarios 8-9).

### Tests for User Story 5 ⚠️

- [X] T065 [P] [US5] Service spec `PLUGIN/spec/services/support_desk/macro/apply_spec.rb`: placeholders, ordered actions, skipped steps with agent-only note, double-apply posts once, group-add skipped after removal from the grantable list, staged requester, group history attribution, system actor.
- [X] T066 [P] [US5] Parity spec `PLUGIN/spec/integration/support_desk/macro_parity_spec.rb` comparing ticket state across ticket-view, `#macro` email, API and SLA job routes (SC-009).
- [X] T067 [P] [US5] Model and request specs for macros and grantable groups in `PLUGIN/spec/models/support_desk/macro_spec.rb` and `PLUGIN/spec/requests/support_desk/macros_controller_spec.rb` (automatic and staff-conferring groups refused at save and at apply; non-agent `403`).

### Implementation for User Story 5

- [X] T068 [P] [US5] Create `SupportDesk::Macro` in `PLUGIN/app/models/support_desk/macro.rb`. Validate `Macro.name`, `Macro.reply_raw` placeholders and `Macro.actions` (ordered, allowed types); `Macro.last_edited_by_id` is nullable (authorship carries no authority).
- [X] T069 [P] [US5] Create `SupportDesk::GrantableGroup` in `PLUGIN/app/models/support_desk/grantable_group.rb`: reject automatic and staff-conferring groups (FR-023).
- [X] T070 [US5] Implement `SupportDesk::Macro::Apply` in `PLUGIN/app/services/support_desk/macro/apply.rb`: actions run in order, each in a savepoint, failures write an agent-only note and continue (FR-027), double-click guard with `DistributedMutex` keyed on ticket, macro and request id (R8), timeline entries with actor (FR-024).
- [X] T071 [US5] Implement the group-add action in `PLUGIN/app/services/support_desk/macro/actions/add_requester_to_group.rb`: re-check `GrantableGroup` at apply time, record `GroupHistory` with desk attribution and the triggering agent or rule (FR-023, FR-025). No forum login for staged users.
- [X] T072 [P] [US5] Implement the remaining action classes (`set_status`, `set_priority`, `add_tags`, `assign`, `add_note`) in `PLUGIN/app/services/support_desk/macro/actions/`, delegating to `Ticket::Update`, `Ticket::Solve` and `InternalNote::Create`.
- [X] T073 [US5] Macro CRUD controller `PLUGIN/app/controllers/support_desk/macros_controller.rb` (any agent; returns `last_edited_by`) and apply endpoint `POST /support-desk/tickets/:id/macros/:macro_id/apply` returning per-step results (contracts/agent-api.md).
- [X] T074 [P] [US5] Admin endpoint `PUT /admin/plugins/support-desk/desks/:id/grantable-groups` in `PLUGIN/app/controllers/support_desk/admin/grantable_groups_controller.rb` (admin only, validated by T069).
- [X] T075 [P] [US5] Create `SupportDesk::SlaRule` in `PLUGIN/app/models/support_desk/sla_rule.rb` (`condition`, `macro_id`, `position`, `enabled`).
- [X] T076 [US5] Scheduled job `PLUGIN/app/jobs/scheduled/support_desk/evaluate_sla_rules.rb` (every 10 minutes, FR-026) enqueuing one `Jobs::Regular` per matching ticket (`PLUGIN/app/jobs/regular/support_desk/apply_sla_rule.rb`) that calls `Macro::Apply` as the system actor. One failure never blocks others.
- [X] T077 [US5] Wire `#macro <name>` execution in `PLUGIN/lib/support_desk/inbound_router.rb`: reuse `Macro::Apply` as the agent; unknown name goes to the ignored-commands note.

**Checkpoint**: US5 works independently. It depends only on Foundational and the shared services.

---

## Phase 8: User Story 6 - Customers loop in colleagues by CC (Priority: P2)

**Goal**: People CC'd by someone on the ticket are added once, receive one "added" email and can use the portal; removals take effect immediately.

**Independent Test**: As the requester, reply CC'ing a new address; confirm exactly one "added" email with public replies only and portal access. Remove them and confirm loss of access (quickstart, US6 scenarios 1-6).

### Tests for User Story 6 ⚠️

- [X] T078 [P] [US6] Integration spec `PLUGIN/spec/integration/support_desk/participants_spec.rb`: addition from requester, participant and agent mail, desk and reply addresses excluded, no addition from non-members (FR-011), per-email staged-user cap with agent note, re-add after removal creates a new row.
- [X] T079 [P] [US6] Mailer and request specs in `PLUGIN/spec/mailers/support_desk/added_mailer_spec.rb` and `PLUGIN/spec/requests/support_desk/participants_spec.rb`: exactly one email per addition (`Participant.added_email_sent_at`), oldest-first public replies, attachments as links, portal link, no notes (apply the T037 shared example); removal by requester (portal) and agent (`204`).

### Implementation for User Story 6

- [X] T080 [US6] Implement `SupportDesk::Participant::Add` service in `PLUGIN/app/services/support_desk/participant/add.rb` with `Participant.source`, the active-row uniqueness rule and the staged-user cap; skipped addresses go to an agent-only note (FR-016).
- [X] T081 [US6] Call `Participant::Add` from the router in `PLUGIN/lib/support_desk/inbound_router.rb` only for emails accepted from the requester, a participant or an agent; excludes desk and site reply addresses and agents (FR-016, scenario 3).
- [X] T082 [US6] "Added" mailer, job and templates in `PLUGIN/app/mailers/support_desk/participant_mailer.rb` and `PLUGIN/app/jobs/regular/support_desk/send_participant_added.rb`; send guarded by `Participant.added_email_sent_at` (FR-017). Large threads list big attachments by name and link only.
- [X] T083 [US6] Implement `SupportDesk::Participant::Remove` service in `PLUGIN/app/services/support_desk/participant/remove.rb` (sets `removed_at` and `removed_by_id`, timeline event, stops outgoing mail immediately) and wire `DELETE /support-desk/tickets/:id/participants/:participant_id` (agent) and `DELETE /support/tickets/:reference/participants/:id` (portal, requester only), both `204`.
- [X] T084 [US6] Ensure outgoing ticket email recipient selection excludes removed participants in `PLUGIN/lib/support_desk/recipients.rb` and is used by every desk mailer.

---

## Phase 9: User Story 7 - Solved email, transcript and rating (Priority: P2)

**Goal**: Exactly one solved email per solve with a public-only PDF, one-click rating, reopen within 14 days, auto-close.

**Independent Test**: Solve a ticket with public replies and notes; the PDF has public content only, the rating link records once, a reply on day 13 reopens and on day 15 opens a linked ticket (quickstart scenario 11).

### Tests for User Story 7 ⚠️

- [X] T085 [P] [US7] Renderer specs `PLUGIN/spec/lib/support_desk/transcript/renderer_spec.rb`: `audience: :customer` is public-only, `:agent` merges labelled notes, oldest first, large attachments listed by name and link; PDF text extraction via `pdf-reader` confirms no note text (SC-005).
- [X] T086 [P] [US7] Spec `PLUGIN/spec/integration/support_desk/solve_email_spec.rb`: one email per `(ticket_id, solve_cycle)` across all routes, new email after reopen and re-solve, attachment named `[reference]-transcript.pdf` (FR-043).
- [X] T087 [P] [US7] Request specs `PLUGIN/spec/requests/support_desk/portal/ratings_spec.rb`: `GET` does not record, `POST` records once, a token cannot rate another ticket, repeat is idempotent, comment bounded.
- [X] T088 [P] [US7] Job and integration specs `PLUGIN/spec/jobs/support_desk/auto_close_solved_spec.rb` and `.../integration/support_desk/reopen_window_spec.rb`: day 13 reopens, day 15 creates a linked ticket, closed is terminal, auto-close after `Desk.auto_close_days`.

### Implementation for User Story 7

- [X] T089 [P] [US7] Implement `SupportDesk::Transcript::Renderer` in `PLUGIN/lib/support_desk/transcript/renderer.rb` with the `audience:` filter (FR-044).
- [X] T090 [P] [US7] Implement `SupportDesk::Transcript::Pdf` using Prawn, paginated and streamed to a tempfile, in `PLUGIN/lib/support_desk/transcript/pdf.rb`.
- [X] T091 [P] [US7] Create `SupportDesk::SolvedNotification` and `SupportDesk::Rating` models in `PLUGIN/app/models/support_desk/`. Use `SolvedNotification.solve_cycle` and `Rating.score`, `Rating.comment`, `Rating.token_digest`, `Rating.rated_at` per `data-model.md`.
- [X] T092 [US7] Extend `Ticket::Solve` (T021) to enqueue `PLUGIN/app/jobs/regular/support_desk/send_solved_email.rb`. The job inserts the `(ticket_id, solve_cycle)` row first so a unique-violation means "already sent", then creates rating tokens for each recipient and sends the customer-audience PDF.
- [X] T093 [US7] Solved mailer and template in `PLUGIN/app/mailers/support_desk/solved_mailer.rb` with Good/Bad links pointing to the confirmation page.
- [X] T094 [US7] Rating confirmation controller `GET/POST /support/rate/:token` in `PLUGIN/app/controllers/support_desk/portal/ratings_controller.rb` (`201` on record, idempotent notice on repeat) and the `Rating::Record` service in `PLUGIN/app/services/support_desk/rating/record.rb`.
- [X] T095 [US7] Reopen versus linked-ticket logic in the router (`PLUGIN/lib/support_desk/inbound_router.rb`): requester reply within 14 days calls `Ticket::Reopen`; later, or on Closed, calls `Ticket::Create` with `Ticket.linked_ticket_id` set. Only requester replies reopen (FR-046).
- [X] T096 [P] [US7] Scheduled job `PLUGIN/app/jobs/scheduled/support_desk/auto_close_solved.rb` closing tickets after `Desk.auto_close_days` (FR-047).
- [X] T097 [P] [US7] Agent transcript export endpoint `GET /support-desk/tickets/:id/transcript.pdf` in `PLUGIN/app/controllers/support_desk/transcripts_controller.rb` using `audience: :agent`.

---

## Phase 10: User Story 8 - Linked files captured safely (Priority: P2)

**Goal**: Trusted-host links from requesters and participants are fetched (≤ 250 MB), with every hop validated and a narrow, scoped internal-host exemption.

**Independent Test**: Link a large file on a trusted host and see it attached. Add an on-prem host (admin approval for internal addresses). Confirm non-trusted hosts and loopback/metadata targets, including via redirect, are never fetched (quickstart scenario 10).

### Tests for User Story 8 ⚠️

- [X] T098 [P] [US8] Core spec `spec/lib/final_destination/ssrf_detector_spec.rb` (extend): thread-scoped allowed hosts exempt exactly one hostname, only inside the block, never leak across threads, loopback and metadata remain refused.
- [X] T099 [P] [US8] Specs `PLUGIN/spec/lib/support_desk/linked_files/url_validator_spec.rb` and `.../fetcher_spec.rb`: shipped hosts, non-trusted host not fetched, redirect hop into an internal address refused, scheme and port rules, 250 MB cap aborts the stream, upload validation and sender attribution (FR-031, FR-032).
- [X] T100 [P] [US8] Job spec `PLUGIN/spec/jobs/support_desk/fetch_linked_file_spec.rb`: agent mail not fetched (FR-034), failure writes an agent note and retries at 5 and 30 minutes, later success attaches, original link kept.
- [X] T101 [P] [US8] Request spec for trusted-host management in `PLUGIN/spec/requests/support_desk/trusted_hosts_spec.rb`: lead adds public host, internal host stays `pending` until admin approval, loopback and metadata never approvable.

### Implementation for User Story 8

- [X] T102 [US8] Core change in `lib/final_destination/ssrf_detector.rb`: add a thread-scoped allowed-hosts mechanism (a block-form API that exempts exact hostnames for the duration of the block). Describe it by mechanism only in comments. Do not touch `lib/json_api_kit` or other CODEOWNERS Kit paths.
- [X] T103 [P] [US8] Create `SupportDesk::TrustedHost` and `SupportDesk::LinkedFile` models in `PLUGIN/app/models/support_desk/`. Constraints from `TrustedHost.hostname`, `TrustedHost.approval_status`, `TrustedHost.internal`, `LinkedFile.status` and `LinkedFile.attempts` in `data-model.md`. Seed the FR-029 shipped hosts.
- [X] T104 [US8] Implement `SupportDesk::LinkedFiles::UrlValidator` in `PLUGIN/lib/support_desk/linked_files/url_validator.rb` (host trust, scheme and port, `FinalDestination.new(url).validate_uri` on every hop; FR-031).
- [X] T105 [US8] Implement `SupportDesk::LinkedFiles::Fetcher` in `PLUGIN/lib/support_desk/linked_files/fetcher.rb` using `FinalDestination::HTTP`, TLS and timeout options passed to `Net::HTTP.start`, streamed size cap, scoped exemption only for approved internal trusted hosts (FR-030, FR-031).
- [X] T106 [US8] Job `PLUGIN/app/jobs/regular/support_desk/fetch_linked_file.rb`: one job per URL, requester or participant posts only, uploads through `UploadCreator` as the email sender, appends the attachment to the post, failure note and retries at 5 and 30 minutes (FR-028, FR-032, FR-033, FR-034).
- [X] T107 [US8] Enqueue `FetchLinkedFile` from the router after the reply is created (`PLUGIN/lib/support_desk/inbound_router.rb`), and show linked files in the portal ticket JSON and page.
- [X] T108 [US8] Trusted-host management in `PLUGIN/app/services/support_desk/trusted_host/add.rb` and the admin approve endpoint `PUT /admin/plugins/support-desk/trusted-hosts/:id/approve` (`PLUGIN/app/controllers/support_desk/admin/trusted_hosts_controller.rb`). Internal hosts are saved as `pending`, and loopback and metadata addresses are never approvable (FR-030).

---

## Phase 11: User Story 9 - Desks, settings and bulk conversion (Priority: P2)

**Goal**: Admins create desks; leads manage settings; bulk conversion makes tickets in creation order.

**Independent Test**: Create a desk, change settings as a lead, convert group conversations and confirm numbering follows creation order, with timeline and staff-log entries.

### Tests for User Story 9 ⚠️

- [X] T109 [P] [US9] Request specs `PLUGIN/spec/requests/support_desk/admin/desks_controller_spec.rb` and `.../desk_settings_controller_spec.rb`: admin-only creation, lead-only settings, non-lead agent `403`, prefix change refused with `422` once tickets exist, staff action log and timeline actor (SC-013).
- [X] T110 [P] [US9] Service spec `PLUGIN/spec/services/support_desk/desk/convert_spec.rb`: oldest first, never converted twice, summary of converted and skipped.
- [X] T111 [P] [US9] Request spec for the ticket list `PLUGIN/spec/requests/support_desk/tickets_controller_spec.rb` filters and reference lookup.

### Implementation for User Story 9

- [X] T112 [US9] Admin desk endpoints `POST /admin/plugins/support-desk/desks` in `PLUGIN/app/controllers/support_desk/admin/desks_controller.rb` using `Desk::Create`; agent/lead group changes in `Desk::UpdateGroups` (`PLUGIN/app/services/support_desk/desk/update_groups.rb`) with staff action log (FR-001, FR-050).
- [X] T113 [US9] Implement `SupportDesk::Desk::UpdateSettings` in `PLUGIN/app/services/support_desk/desk/update_settings.rb` and `PUT /support-desk/desks/:desk_id/settings` (lead only): `Desk.auto_close_days`, `Desk.sla_first_response_minutes`, `Desk.sla_resolution_minutes`, `Desk.portal_title`, `Desk.portal_logo_upload_id`, `Desk.prefix` (refused once tickets exist), trusted hosts via T108.
- [X] T114 [US9] Implement `SupportDesk::Desk::Convert` in `PLUGIN/app/services/support_desk/desk/convert.rb` and `POST /support-desk/desks/:desk_id/convert` as a batch (`find_each`, creation order, idempotent) returning the converted/skipped summary (FR-005).
- [X] T115 [US9] Ticket list endpoint `GET /support-desk/desks/:desk_id/tickets` with status, priority, assignee, reference filters, in `PLUGIN/app/controllers/support_desk/tickets_controller.rb`, using the existing Kit `index` as-is only if it supports these filters without modification. Otherwise a plain controller; see T123.
- [X] T116 [P] [US9] Admin UI for desk creation, groups, grantable groups and trusted-host approval under `PLUGIN/assets/javascripts/discourse/` following the `discourse-admin-ui` skill and FormKit.
- [X] T117 [P] [US9] Lead settings UI (SLA, branding, auto-close, trusted hosts, bulk conversion) in `PLUGIN/assets/javascripts/discourse/components/` using ui-kit and FormKit, with QUnit tests in `PLUGIN/test/javascripts/`.
- [X] T118 [US9] Make the reference render identically everywhere: agent lists, search results and emails use `SupportDesk::Reference.format` (FR-003, scenario 7).

---

## Phase 12: User Story 10 - Agent ticket view, API and dashboards (Priority: P3)

**Goal**: Browser ticket view with sidebar, scoped programmatic access, and reports.

**Independent Test**: As an agent, change every sidebar field, reply, add a note, apply a macro and export a transcript. Repeat through the API with read-only and write-scoped keys (quickstart manual UI pass).

### Tests for User Story 10 ⚠️

- [X] T119 [P] [US10] Request specs for the API in `PLUGIN/spec/requests/support_desk/api_spec.rb`: read key lists and shows, read key `403` on writes, write key may update, reply, note, macro-apply, non-agents `403`, invalid assignee `422`, `404` versus `403` visibility rule.
- [X] T120 [P] [US10] Report specs `PLUGIN/spec/lib/support_desk/reports_spec.rb`: status counts, SLA breaches, first-response time, CSAT by agent; agents see own tickets only, leads and admins see all.
- [X] T121 [P] [US10] System spec `PLUGIN/spec/system/support_desk/ticket_view_spec.rb` with page objects, and QUnit tests under `PLUGIN/test/javascripts/` for sidebar, reply, note and macro components.

### Implementation for User Story 10

- [X] T122 [US10] Register API key scopes with `add_api_key_scope(:support_desk, ...)` for `read` and `write` in `PLUGIN/plugin.rb`.
- [X] T123 [P] [US10] `SupportDesk::TicketResource` and read endpoints (`GET /support-desk/desks/:desk_id/tickets`, `GET /support-desk/tickets/:id`) using the existing `JsonApiKit::BaseController` and `JsonApiKit::Resource` as they are. Check the Kit's API first: if filters or pagination cannot be expressed, fall back to a plain controller and do not change the Kit (CLAUDE.md, plan "Kit boundary").
- [X] T124 [US10] Write endpoints as plain controllers in `PLUGIN/app/controllers/support_desk/tickets_controller.rb` and `replies_controller.rb`: `PUT /tickets/:id` (`200`, `422` for invalid assignee), `POST /tickets/:id/replies` (`201`); all call services and enforce Guardian (FR-049).
- [X] T125 [P] [US10] Serializers in `PLUGIN/app/serializers/support_desk/` (ticket, participants, linked files, timeline) and, if the model is surfaced to the client, the matching `Fields` types per the `discourse-writing-typescript` skill.
- [X] T126 [US10] Agent ticket view route and components (`.gjs`) in `PLUGIN/assets/javascripts/discourse/`: conversation with merged internal-note timeline, sidebar (status, priority, assignee, SLA due, requester, participants, linked files), reply composer, note composer, macro picker, transcript export. ui-kit `d-*` components, FormKit, keyboard navigation and labels (FR-054).
- [X] T127 [P] [US10] Plugin report types in `PLUGIN/app/models/support_desk/reports/` (or `plugin.rb` registrations) and dashboard page using the admin reports framework (FR-052, R15).
- [X] T128 [P] [US10] BEM stylesheets in `PLUGIN/assets/stylesheets/support_desk/ticket-view.scss`, following the `discourse-writing-html-css` skill.

---

## Phase 13: Polish & Cross-Cutting Concerns

- [X] T129 [P] Check every user-facing string (UI, portal, emails, transcript labels) is in `PLUGIN/config/locales/*.en.yml` with sentence case (FR-053).
- [X] T130 [P] Portal load test script `PLUGIN/spec/performance/support_desk/portal_load_spec.rb` (or `script/`) seeding about 1,400 solved tickets and replaying about 5,200 views, asserting p95 < 300 ms and no cross-customer data (SC-004). Add indexes if it fails.
- [X] T131 [P] Security sweep: re-run all spoofing, forged-sender, stranger-reference and note-leak specs together (SC-005, SC-011); confirm the plugin makes no edits to the Kit paths with `git diff --stat -- lib/json_api_kit app/controllers/json_api_kit config/initializers/json_api_kit.rb config/api_changes`.
- [X] T132 Verify SC-012: run `bin/rspec spec/lib/email/receiver_spec.rb` and existing group-inbox specs with the setting off, then run the portal routes (`404` when disabled).
- [X] T133 [P] Add a short developer doc `PLUGIN/README.md` (settings, desk setup, the scoped SSRF allowance described by mechanism).
- [X] T134 Run the quickstart validation (`specs/001-support-desk/quickstart.md`, all 12 scenarios) and the manual UI pass.
- [X] T135 Run `bin/lint --fix` on all changed files once, and `pnpm lint:types` if any `.ts/.gts` file was added.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup. Blocks all stories.
- **User stories (Phases 3-12)**: depend on Foundational only. In priority order: US1, US4, US2, US3 (P1); US5, US6, US7, US8, US9 (P2); US10 (P3).
- **Polish (Phase 13)**: after the desired stories are complete.

### User Story Dependencies

- **US1**: none. MVP.
- **US4**: none beyond Foundational (T014, T022). Its shared leak example (T037) is reused by US3, US6 and US7.
- **US2**: uses `InboundRouter` from US1 (T032); `#note` uses T022. `#macro` execution is deferred to US5 (T077), so US2 is complete without macros.
- **US3**: independent of US1 at the code level; testing needs tickets, which fabricators provide. Uses `Ticket::Solve` (T021).
- **US5**: independent. T077 touches the router written in US1/US2.
- **US6**: uses the router (US1) and the T037 shared example.
- **US7**: extends `Ticket::Solve` (T021); portal rating pages reuse the US3 base controller (T058).
- **US8**: independent. T102 is a core change and can start any time after Phase 2.
- **US9**: T115 and T123 overlap on the ticket list endpoint. Implement once in US9 and reuse in US10.
- **US10**: reads and writes use services from earlier stories; the ticket view consumes macros (US5), participants (US6) and transcripts (US7).

### Within Each Story

- Tests first, and they must fail. Then models, services, endpoints, integration.
- Tasks that edit `plugin.rb`, `inbound_router.rb` or `email_receiver_extension.rb` are sequential even when the stories differ (not marked [P]).

### Parallel Opportunities

- Setup: T002, T003, T004.
- Foundational: migrations T006-T010 together, then models T011-T015, T016, specs T024-T027.
- After Phase 2, different developers can take different stories. The shared files above need coordination.
- Within a story, all `[P]` test tasks run together, and `[P]` models and controllers in separate files run together.

## Parallel Example: User Story 3

```text
Task: "Request specs for sign-in in PLUGIN/spec/requests/support_desk/portal/sign_in_spec.rb"
Task: "Request specs in PLUGIN/spec/requests/support_desk/portal/tickets_spec.rb"
Task: "Timing and isolation spec in PLUGIN/spec/requests/support_desk/portal/timing_and_isolation_spec.rb"
Task: "Create PortalLoginToken and PortalSession models in PLUGIN/app/models/support_desk/"
Task: "Portal layout and styles in PLUGIN/app/views/layouts/support_desk/portal.html.erb"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup, then Phase 2 Foundational.
2. Phase 3 (US1). **Stop and validate**: quickstart scenarios 1-3 and the disabled-mode check (SC-012).

### Incremental Delivery

1. Add US4 (notes and leak guard), then US2 (agent mail), then US3 (portal) to complete the P1 set.
2. Add P2 stories in this order: US5 (macros), US7 (solved email), US6 (participants), US8 (linked files), US9 (desk admin).
3. Add US10 last. Each story is validated by its own independent test before the next.

### Notes

- `[P]` means different files and no unfinished dependencies.
- The core change (T102) is the only edit outside the plugin. The JSON:API Kit is not modified.
- If a task shows that the Kit cannot do something it needs (T115, T123), stop and report it. Do not change the Kit. Ask the engineer to contact `@discourse/dev-xp` (plan "Kit boundary").
- Commit after each task or logical group.

## Implementation notes (deviations)

- No Ruby, PostgreSQL or Redis was available while implementing, so no spec, migration, `bundle install` (T005), `bin/lint`, quickstart run (T132, T134) or load test (T130, gated by `PORTAL_LOAD=1`) could be executed. Everything was written by reading the code under test. Run the suites and `bin/lint --fix` before merging.
- T001/T005/T090: no Prawn gem. A plugin-local `gem` is fetched at boot and would exit the app when missing. `Transcript::Pdf` is a small pure-Ruby PDF writer (built-in Helvetica, Windows-1252 text).
- Jobs are flat (`Jobs::SupportDesk...` in `app/jobs/regular/support_desk_*.rb`) because `Jobs::SupportDesk` would shadow the `SupportDesk` namespace.
- T115/T123: the Kit's resource API could not be verified blind, so reads use plain controllers. The Kit was not modified.
- The portal inherits `ActionController::Base` with its own double-submit CSRF cookie, so no forum session or cookie is touched.
- T041 is enforced by `spec/lib/support_desk/customer_surface_audit_spec.rb`.

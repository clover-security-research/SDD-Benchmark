---

description: "Task list for Support Desk"
---

# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (agent-api.md, portal.md, email-commands.md), quickstart.md

**Tests**: Included. plan.md (Testing) and quickstart.md require RSpec and QUnit coverage, and several success criteria (SC-005..SC-008) are defined as "in testing" outcomes. Within a story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story (spec.md) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1..US9)
- `data-model.md` citations use the form `table.field` (for example `tickets.status`); the canonical constraint is in that file and is not restated here.

## Path Conventions

All plugin code lives under `plugins/discourse-support-desk/` (abbreviated `PLUGIN/` below). Core is touched only in the two files named in T009. **Nothing under the CODEOWNERS "JSON:API Kit" paths (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/`, Kit specs/fixtures/matchers) may be changed.** If a task cannot be done with the Kit as shipped, stop and report to the engineer to contact `@discourse/dev-xp` (research D-3); do not work around it by editing the Kit.

Before writing code, load the repo skills named in CLAUDE.md that apply: `discourse-migration`, `discourse-site-settings`, `discourse-service-authoring`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-admin-ui`, `discourse-frontend-conventions`, `discourse-writing-html-css`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, off by default (FR-006)

- [X] T001 Create plugin skeleton `PLUGIN/plugin.rb`, `PLUGIN/about.json` (`requiredPlugins: discourse-assign`), directories per plan.md Project Structure, and register `enabled_site_setting :support_desk_enabled` (research D-1)
- [X] T002 [P] Add `PLUGIN/config/settings.yml` with `support_desk_enabled` (default false) and `support_desk_max_linked_files_per_email` (bounded integer), following the `discourse-site-settings` skill
- [X] T003 [P] Create `PLUGIN/config/locales/server.en.yml` and `PLUGIN/config/locales/client.en.yml` with setting descriptions and a `support_desk` namespace; all later user-visible strings are added here (FR-045)
- [X] T004 [P] Create `PLUGIN/config/routes.rb` mounting empty `/support-desk/api`, `/support-desk/portal` and admin route scopes, all gated on the enabled setting
- [X] T005 [P] Create spec support: `PLUGIN/spec/fabricators/` (desk, ticket, participant, macro), `PLUGIN/spec/support/` helpers (fixture inbound-email builder, Authentication-Results header helper), and `PLUGIN/test/javascripts/` scaffold

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, core email extension points, guardian and event plumbing that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Write migration `PLUGIN/db/migrate/*_create_support_desk_desks.rb` for `desks` (`desks.group_id` unique, `desks.prefix`, `desks.next_number`, `desks.auto_close_days`, `desks.sla_policy`, `desks.system_author_user_id`, `desks.portal_logo_upload_id`), per `discourse-migration` skill
- [X] T007 Write migration `PLUGIN/db/migrate/*_create_support_desk_tickets_participants_events.rb` for `tickets` (`tickets.topic_id` unique, `tickets.number`, `tickets.status`, `tickets.priority`, `tickets.previous_ticket_id`, `tickets.related_ticket_id`, plus the indexes listed in data-model.md), `participants` (`participants.added_via`, unique `(ticket_id, user_id)`, `participants.welcome_sent_at`, `participants.removed_at`) and `ticket_events` (`ticket_events.kind`, `ticket_events.actor_kind`, `ticket_events.details`) (depends on T006)
- [X] T008 [P] Create models `Desk`, `Ticket`, `Participant`, `TicketEvent` in `PLUGIN/app/models/discourse_support_desk/` with validations/enums for `desks.prefix`, `tickets.status`, `tickets.priority`, `participants.added_via`, `ticket_events.kind`, `ticket_events.actor_kind` (depends on T007); status transition table lives on `Ticket` (data-model.md Transitions)
- [X] T009 Add generic, mechanism-only extension points to `lib/email/receiver.rb` and `lib/plugin/instance.rb` / `lib/discourse_plugin_registry.rb`: (1) before-destination-routing resolver of target topic, (2) sender-trust query, (3) after-post-create callback; no plugin feature names in core comments or docs (research D-2). Keep in its own commit
- [X] T010 [P] Core spec for the T009 hooks (registered callback runs, no callback means unchanged behaviour for non-desk groups) in `spec/lib/email/receiver_spec.rb`
- [X] T011 [P] Implement `PLUGIN/lib/discourse_support_desk/guardian_extensions.rb`: desk-scoped note (whisper) visibility for agent/lead groups and admins on desk topics only, desk/ticket view and agent-API checks per the FR-039 permission table; leave `whispers_allowed_groups` untouched (research D-6); use `user.guardian` shorthand
- [X] T012 [P] Implement the single `public_replies` scope (regular posts only, allowlist not denylist) in `PLUGIN/app/models/discourse_support_desk/ticket.rb` and `PLUGIN/lib/discourse_support_desk/public_replies.rb` (data-model.md Visibility invariant)
- [X] T013 [P] Implement `PLUGIN/lib/discourse_support_desk/sender_authentication.rb`: agent treatment requires group membership AND `auth_res_action != :enqueue` AND configured `email_in_authserv_id` (research D-2, FR-010)
- [X] T014 [P] Implement `RecordTicketEvent` service in `PLUGIN/app/services/discourse_support_desk/record_ticket_event.rb` (actor user / `sla_rule` / `email_agent`) used by every story (FR-041)
- [X] T015 Implement `ChangeStatus` service in `PLUGIN/app/services/discourse_support_desk/change_status.rb` enforcing the `tickets.status` transition table, updating `tickets.status_changed_at`/`tickets.solved_at`, recording an event and triggering `DiscourseEvent` `:support_desk_ticket_status_changed` (FR-042, research D-14) (depends on T008, T014)
- [X] T016 [P] Model/service specs for T008, T012, T013, T015 in `PLUGIN/spec/models/` and `PLUGIN/spec/services/`, including the transition table and an assertion that `public_replies` excludes whispers and small actions
- [X] T017 Wire guardian extensions, plugin registration of the T009 hooks and `DiscourseEvent` names in `PLUGIN/plugin.rb` (depends on T009, T011, T013)

**Checkpoint**: Foundation ready; user stories can begin

---

## Phase 3: User Story 1 - Every email conversation becomes one referenced ticket (Priority: P1) 🎯 MVP

**Goal**: Each inbound email conversation becomes one ticket with a reference; replies match by headers or subject reference; strangers never join.

**Independent Test**: Create a desk on a group with an incoming address, process a fixture email, then a reply with no threading headers and `[SD-1]` in the subject: one ticket, two replies. A stranger quoting `SD-1` gets a new ticket and no disclosure (quickstart scenario 1).

### Tests for User Story 1

- [X] T018 [P] [US1] Service spec for `CreateDesk` (one desk per group, `desks.group_id`, `desks.prefix` default and format, admin-only, staff action log entry) in `PLUGIN/spec/services/create_desk_spec.rb`
- [X] T019 [P] [US1] Concurrency spec for ticket number allocation (no reuse, no skips, `tickets.number`, `desks.next_number`) in `PLUGIN/spec/services/allocate_ticket_number_spec.rb`
- [X] T020 [P] [US1] Email routing specs covering header match, subject forms `[SD-1042]`/`SD-1042`/`sd 1042`, other-desk prefix mismatch, stranger gets new ticket plus agent-only `tickets.related_ticket_id`, "allow unknown sender replies" off, auto-reply/bounce recorded without status change, duplicate `message_id` idempotency in `PLUGIN/spec/lib/email_routing_spec.rb`
- [X] T021 [P] [US1] Request spec that outbound subjects contain `[PREFIX-n]` and acknowledgement is sent for a new ticket in `PLUGIN/spec/mailers/ticket_mailer_spec.rb`

### Implementation for User Story 1

- [X] T022 [US1] Implement `CreateDesk` service (admin-only, one per group, agent/lead groups, prefix; staff action log for creation) in `PLUGIN/app/services/discourse_support_desk/create_desk.rb`, honouring `desks.group_id`, `desks.prefix`, `desks.next_number`
- [X] T023 [US1] Implement `AllocateTicketNumber` / `CreateTicket` service: `UPDATE ... RETURNING` row lock on `desks.next_number` inside the ticket-creating transaction, unique `(desk_id, tickets.number)`, `tickets.topic_id` one-to-one, default status New and priority Normal, triggers `:support_desk_ticket_created` (FR-002, FR-042, research D-4) in `PLUGIN/app/services/discourse_support_desk/create_ticket.rb`
- [X] T024 [US1] Implement reference matcher with regex anchored to the receiving desk's prefix only (research D-5) in `PLUGIN/lib/discourse_support_desk/email_routing.rb`
- [X] T025 [US1] Implement `RouteInboundEmail` service: resolve sender (FR-007), header match then subject reference, authorise sender (requester/participant/authenticated agent) before join, otherwise new ticket with agent-only link and no disclosure, bypass `allow_unknown_sender_topic_replies` only for authorised senders, record-only for auto-replies/bounces (FR-008, FR-009, FR-012) in `PLUGIN/app/services/discourse_support_desk/route_inbound_email.rb` (depends on T023, T024)
- [X] T026 [US1] Register `RouteInboundEmail` on the T009 hooks in `PLUGIN/plugin.rb`, active only for desk groups so non-desk inboxes are untouched
- [X] T027 [P] [US1] Implement `TicketMailer` ensuring `[PREFIX-n]` in every outbound subject and the new-ticket acknowledgement, using `public_replies` only, suppressed for auto-replies, in `PLUGIN/app/mailers/discourse_support_desk/ticket_mailer.rb` (FR-002, FR-012)
- [X] T028 [P] [US1] Add `Ticket` serializer fields and reference display to topic serialization (`PLUGIN/app/serializers/discourse_support_desk/ticket_serializer.rb`) so the reference appears in agent lists and search (FR-002)
- [X] T029 [US1] Handle the feature-off case: with `support_desk_enabled` false the routing hooks, mailer and portal routes are inert and ordinary group PM behaviour is preserved (FR-006) in `PLUGIN/plugin.rb`, with a spec in `PLUGIN/spec/lib/disabled_spec.rb`

**Checkpoint**: US1 works alone. MVP.

---

## Phase 4: User Story 2 - Agents work a ticket entirely from their mailbox (Priority: P1)

**Goal**: Authenticated agent email posts as the agent and applies leading `#` commands.

**Independent Test**: Authenticated agent email with `#status solved` and reply text: posted under the agent, commands stripped, ticket Solved. Failing authentication: no commands run (SC-007).

### Tests for User Story 2

- [X] T030 [P] [US2] Command parser unit spec (each command, case, one per line, stripping, unknown commands listed) in `PLUGIN/spec/lib/command_parser_spec.rb`
- [X] T031 [P] [US2] Integration spec for agent email: authenticated vs failed Authentication-Results vs non-agent sender, `#note`, `#priority`, `#assign me`/`@username`, agent not added as participant, counts for first agent reply, forwarded customer mail not treated as requester, forged sender yields no status change/note/macro/group change in `PLUGIN/spec/lib/agent_email_spec.rb`

### Implementation for User Story 2

- [X] T032 [US2] Implement `PLUGIN/lib/discourse_support_desk/command_parser.rb` for `#note`, `#status pending|on-hold|solved`, `#priority`, `#assign`, `#macro` per contracts/email-commands.md; commands stripped from posted text, unknown ones collected
- [X] T033 [US2] Implement `ApplyEmailCommands` service in `PLUGIN/app/services/discourse_support_desk/apply_email_commands.rb`: runs only when `SenderAuthentication` passes, posts as the agent, sets `tickets.first_agent_reply_at` for public replies, never adds the agent as a participant, calls `ChangeStatus`, priority and assignment (via `discourse-assign`), records each as a ticket event with actor `email_agent` and the real agent, writes agent-only note for unknown commands (FR-010, FR-011); `#macro` calls `ApplyMacro` once US5 exists (depends on T015, T025, T032)
- [X] T034 [US2] Hook `ApplyEmailCommands` into the after-post-create/pre-routing path in `PLUGIN/plugin.rb` and handle the "agent lost membership" case as external sender

**Checkpoint**: US1 and US2 independently testable

---

## Phase 5: User Story 3 - Internal notes never reach customers (Priority: P1)

**Goal**: Notes are visible only to agents/leads/admins on desk tickets and absent from every customer output.

**Independent Test**: Add notes via composer, `#note`, macro and API; inspect every customer-visible output (SC-005).

### Tests for User Story 3

- [X] T035 [P] [US3] Guardian spec: note visibility for agent, lead, admin, requester, participant, and non-desk whisper behaviour unchanged, in `PLUGIN/spec/lib/guardian_extensions_spec.rb`
- [X] T036 [P] [US3] Leak-matrix spec iterating every customer output (mailers, welcome/solved emails, portal HTML and JSON, customer transcript, history email) with notes created by each route, in `PLUGIN/spec/lib/note_leak_matrix_spec.rb`

### Implementation for User Story 3

- [X] T037 [US3] Implement `AddInternalNote` service (whisper post with desk-scoped visibility; excluded from SLA first-response; used by composer, `#note`, macro, API) in `PLUGIN/app/services/discourse_support_desk/add_internal_note.rb` (FR-016, FR-017)
- [X] T038 [US3] Ensure core post-alerter/notification and mail-building paths for desk topics never send whispers to non-agents, via the plugin's registered hooks in `PLUGIN/plugin.rb`; verify the leak matrix (T036) covers them
- [X] T039 [US3] Implement agent-only system notes (unknown commands, failed downloads) through `AddInternalNote` with a system-note flag; add composer "internal note" toggle in `PLUGIN/assets/javascripts/discourse/` using ui-kit/FormKit primitives
- [X] T040 [P] [US3] QUnit test for the composer note toggle in `PLUGIN/test/javascripts/`

**Checkpoint**: P1 stories complete

---

## Phase 6: User Story 4 - Requester portal without a forum account (Priority: P2)

**Goal**: Email-only requesters sign in by single-use link and use an isolated portal session.

**Independent Test**: Email-only customer with two tickets: request link, follow, list, open, reply, mark solved (quickstart scenario 4).

### Tests for User Story 4

- [X] T041 [P] [US4] Request specs for sign-in: identical response and rate limiting per email and IP, link only when a ticket exists, GET confirmation does not consume, POST consumes once, expired/used message, in `PLUGIN/spec/requests/portal_sign_in_spec.rb`
- [X] T042 [P] [US4] Request specs for isolation: `Cache-Control: private, no-store`, `Vary: Cookie`, no forum auth cookie or `current_user`, another user's ticket and missing ticket yield identical 404, internal notes absent from HTML and `.json`, Closed filter, 30 per page, participant-who-is-real-user case in `PLUGIN/spec/requests/portal_tickets_spec.rb`
- [X] T043 [P] [US4] Performance check script for ~5,200 portal views in 20 min (SC-003) in `PLUGIN/spec/performance/portal_load_spec.rb` (skipped by default, run manually)

### Implementation for User Story 4

- [X] T044 [US4] Write migration `PLUGIN/db/migrate/*_create_support_desk_portal_tables.rb` for `portal_login_tokens` (`portal_login_tokens.token_digest` unique, `portal_login_tokens.expires_at`, `portal_login_tokens.consumed_at`) and `portal_sessions` (`portal_sessions.session_digest` unique, `portal_sessions.expires_at`, `portal_sessions.revoked_at`)
- [X] T045 [P] [US4] Create `PortalLoginToken` and `PortalSession` models in `PLUGIN/app/models/discourse_support_desk/` (depends on T044)
- [X] T046 [US4] Implement `RequestPortalLink` service (identical response, timing-padded, `RateLimiter` per email and IP) and `ConsumePortalLink` service (256-bit token stored hashed, single use, 30 min, creates 30-day session) in `PLUGIN/app/services/discourse_support_desk/` (research D-9)
- [X] T047 [US4] Implement isolated `PortalBaseController` (no `current_user`, own signed `HttpOnly` `SameSite=Lax` cookie, `no-store`, `Vary: Cookie`, no anonymous-cache participation) in `PLUGIN/app/controllers/discourse_support_desk/portal/base_controller.rb`
- [X] T048 [US4] Implement portal controllers and routes per contracts/portal.md (`sign-in`, `link/:token` GET/POST, `tickets`, `tickets/:ref`, `replies`, `solve`, `participants/:id` DELETE, `sign-out`) with `.json` equivalents, in `PLUGIN/app/controllers/discourse_support_desk/portal/` and `PLUGIN/config/routes.rb`; ticket access via a membership query so non-members get the same 404
- [X] T049 [P] [US4] Implement portal ERB views with minimal BEM CSS (no Ember, no forum chrome), translatable strings, in `PLUGIN/app/views/discourse_support_desk/portal/` and `PLUGIN/assets/stylesheets/portal.scss`
- [X] T050 [US4] Implement portal reply and solve actions via services (`PostReply` as the user, `ChangeStatus`), using `public_replies` for all rendered content, in `PLUGIN/app/services/discourse_support_desk/portal_reply.rb`
- [X] T051 [US4] Add scheduled job to purge expired/consumed tokens and expired sessions in `PLUGIN/app/jobs/scheduled/purge_portal_credentials.rb`

**Checkpoint**: US4 independently testable

---

## Phase 7: User Story 5 - Macros that reply and act (Priority: P2)

**Goal**: One `ApplyMacro` service gives identical results from composer, `#macro`, API and SLA rule.

**Independent Test**: Macro with reply text and three actions applied by all four routes; timelines match (quickstart scenario 5).

### Tests for User Story 5

- [X] T052 [P] [US5] Service spec for `ApplyMacro`: placeholders, ordered actions, skipped-and-recorded actions (deleted agent/group/tag/macro, no applying agent), real actor attribution, author departed, `GroupHistory` entry, allowlist re-check at apply, in `PLUGIN/spec/services/apply_macro_spec.rb`
- [X] T053 [P] [US5] Spec for macro and allowlist permissions: non-lead refused for group action, admin-only allowlist writes, automatic/staff/admin-privilege groups rejected, SC-008 across all four routes, in `PLUGIN/spec/services/macro_permissions_spec.rb`

### Implementation for User Story 5

- [X] T054 [US5] Write migration `PLUGIN/db/migrate/*_create_support_desk_macros.rb` for `macros` (`macros.name` case-insensitive unique per desk, `macros.reply_text`, `macros.actions`, `macros.has_group_action` indexed, `macros.last_edited_by_user_id`) and `macro_group_allowlist_entries` (unique `(desk_id, group_id)`)
- [X] T055 [P] [US5] Create `Macro` and `MacroGroupAllowlistEntry` models with validations for `macros.name`, `macros.actions` (action types per FR-018) and derived `macros.has_group_action` in `PLUGIN/app/models/discourse_support_desk/` (depends on T054)
- [X] T056 [P] [US5] Implement `PLUGIN/lib/discourse_support_desk/placeholders.rb` limited to requester name, ticket reference, agent name, ticket subject (FR-018)
- [X] T057 [US5] Implement `ApplyMacro` service with ordered action executor, `actor` as user or `:sla_rule`, allowlist and admin-level-group denylist re-check at execution, `group.add` with `GroupHistory`, per-action results in `ticket_events` (`ticket_events.kind` macro_action_result), skip-and-continue (FR-018..FR-023, research D-7) in `PLUGIN/app/services/discourse_support_desk/apply_macro.rb`
- [X] T058 [US5] Implement `SaveMacro` / `DeleteMacro` and `ManageMacroAllowlist` services (lead/admin for group actions, admin-only allowlist, staff-logged changes recorded as `allowlist_changed`) in `PLUGIN/app/services/discourse_support_desk/`
- [X] T059 [US5] Wire `#macro <name>` in `ApplyEmailCommands` (T033) to `ApplyMacro` with the email agent as actor
- [X] T060 [P] [US5] Frontend: composer macro picker and macro management UI using FormKit and ui-kit in `PLUGIN/assets/javascripts/discourse/components/`, group picker listing only allowlisted groups; admin allowlist editor page per `discourse-admin-ui`
- [X] T061 [P] [US5] QUnit tests for the macro picker and group-action field visibility in `PLUGIN/test/javascripts/`

**Checkpoint**: Macros usable from composer and email; API and SLA routes join in US9 and agent API tasks

---

## Phase 8: User Story 6 - Colleagues and partners join by CC (Priority: P2)

**Goal**: CC'd addresses become participants with exactly one safe welcome email.

**Independent Test**: Requester reply with a new CC: participant created, one welcome email, no internal content.

### Tests for User Story 6

- [X] T062 [P] [US6] Service spec for `AddParticipant`: authorised sender only, dedupe To/CC/requester, excludes desk/reply addresses and agents, staged-user cap, `participants.added_via`, unique `(ticket_id, user_id)` in `PLUGIN/spec/services/add_participant_spec.rb`
- [X] T063 [P] [US6] Mailer spec for the welcome email: sent once (`participants.welcome_sent_at`), public replies oldest first, no notes, portal link, no loop on auto-responder/no-reply/list addresses, in `PLUGIN/spec/mailers/welcome_mailer_spec.rb`
- [X] T064 [P] [US6] Request spec for participant removal by requester/agent ending portal and email access (`participants.removed_at`) in `PLUGIN/spec/requests/participant_removal_spec.rb`

### Implementation for User Story 6

- [X] T065 [US6] Implement `AddParticipant` service enforcing sender authorisation and staged-user cap (FR-013, research D-10) in `PLUGIN/app/services/discourse_support_desk/add_participant.rb`; call it from `RouteInboundEmail` (T025)
- [X] T066 [US6] Implement `WelcomeMailer` and `SendParticipantWelcome` service (unique per participant, `public_replies` only, attachments as links, portal sign-in link) in `PLUGIN/app/mailers/discourse_support_desk/welcome_mailer.rb`
- [X] T067 [US6] Implement `RemoveParticipant` service setting `participants.removed_at`, recording the event, and excluding removed participants from outbound mail and portal membership queries, in `PLUGIN/app/services/discourse_support_desk/remove_participant.rb`
- [X] T068 [P] [US6] Frontend: ticket sidebar participants list with remove action in `PLUGIN/assets/javascripts/discourse/components/`, plus QUnit test in `PLUGIN/test/javascripts/`

**Checkpoint**: US6 independently testable

---

## Phase 9: User Story 7 - Solve, transcript and satisfaction rating (Priority: P2)

**Goal**: Solved emails carry a public-only PDF and a one-click rating; reopen and auto-close rules apply.

**Independent Test**: Solve by each route; check email, attachment, rating and reopen window (quickstart scenario 6).

### Tests for User Story 7

- [X] T069 [P] [US7] Transcript spec: customer form has public replies only with author, timestamp, attachments; agent form labels notes; `include_internal:` hard-coded false for customer, in `PLUGIN/spec/lib/transcript_spec.rb`
- [X] T070 [P] [US7] Spec for solved email sent for each solve route (agent, `#status solved`, macro, portal) with `SD-n-transcript.pdf` attached, in `PLUGIN/spec/mailers/solved_mailer_spec.rb`
- [X] T071 [P] [US7] Request/service specs for ratings: GET records nothing, POST records `csat_ratings.rating` and comment, one row per `(ticket_id, user_id)` updated on later clicks, token cannot read ticket data, individual rows visible to lead/admin only, in `PLUGIN/spec/requests/ratings_spec.rb`
- [X] T072 [P] [US7] Spec for reopen within 14 days, new linked ticket (`tickets.previous_ticket_id`) after, and auto-close job honouring `desks.auto_close_days`, in `PLUGIN/spec/services/reopen_and_close_spec.rb`

### Implementation for User Story 7

- [X] T073 [US7] Check the bundle for an existing pure-Ruby PDF library; if none, add the smallest well-maintained gem to the plugin `Gemfile` (research D-12) and record the choice in `specs/001-support-desk/research.md` D-12
- [X] T074 [US7] Write migration `PLUGIN/db/migrate/*_create_support_desk_csat_ratings.rb` for `csat_ratings` (`csat_ratings.rating`, unique `(ticket_id, user_id)`, `csat_ratings.comment`)
- [X] T075 [P] [US7] Create `CsatRating` model in `PLUGIN/app/models/discourse_support_desk/csat_rating.rb` (depends on T074)
- [X] T076 [US7] Implement `PLUGIN/lib/discourse_support_desk/transcript.rb` builder with `include_internal:` flag and two PDF renderers (customer, agent) per research D-12
- [X] T077 [US7] Implement `ExportTranscript` service (agent/lead/admin only) and its agent endpoint in `PLUGIN/app/services/discourse_support_desk/export_transcript.rb`
- [X] T078 [US7] Implement `SolvedMailer` (transcript attachment, Good/Bad rating links, recipients requester and participants, `public_replies` only) and trigger it from the `:support_desk_ticket_status_changed` solved transition in `PLUGIN/app/mailers/discourse_support_desk/solved_mailer.rb` and `PLUGIN/plugin.rb`
- [X] T079 [US7] Implement `RecordRating` service and portal rating routes `/portal/ratings/:token` GET (buttons) / POST (records) with recipient-and-ticket-bound tokens in `PLUGIN/app/services/discourse_support_desk/record_rating.rb` and `PLUGIN/app/controllers/discourse_support_desk/portal/ratings_controller.rb`
- [X] T080 [US7] Implement reopen-within-14-days and new-linked-ticket logic in `RouteInboundEmail` and portal reply; implement scheduled job `AutoCloseSolvedTickets` in `PLUGIN/app/jobs/scheduled/auto_close_solved_tickets.rb`
- [X] T081 [P] [US7] Frontend: "Export transcript" action in the agent ticket sidebar in `PLUGIN/assets/javascripts/discourse/`

**Checkpoint**: US7 independently testable

---

## Phase 10: User Story 8 - Customer files shared as links are captured (Priority: P3)

**Goal**: Linked files on trusted hosts are fetched safely and attached.

**Independent Test**: Email linking a file on a shipped host and one on an admin-approved internal host: attached; private-IP host and redirect refused (quickstart scenario 6).

### Tests for User Story 8

- [X] T082 [P] [US8] Host policy spec: exact-host match, every redirect hop re-validated, loopback/link-local/metadata always refused, internal host allowed only for the initial request of an admin-approved exact host, in `PLUGIN/spec/lib/host_policy_spec.rb`
- [X] T083 [P] [US8] Job spec for `FetchLinkedFile`: success, over 250 MB abort, failure note and retries at ~5 and ~30 min, only requester/participant senders, links per email limit, upload rules via `UploadCreator`, owner is the email sender, in `PLUGIN/spec/jobs/fetch_linked_file_spec.rb`
- [X] T084 [P] [US8] Service spec for trusted host management: lead adds/removes public hosts, internal host needs admin approval (`trusted_hosts.approved_by_user_id`), change events recorded, eleven shipped hosts seeded on new desk, in `PLUGIN/spec/services/manage_trusted_hosts_spec.rb`

### Implementation for User Story 8

- [X] T085 [US8] Write migration `PLUGIN/db/migrate/*_create_support_desk_trusted_hosts_and_linked_files.rb` for `trusted_hosts` (`trusted_hosts.host` unique per desk, `trusted_hosts.internal`, `trusted_hosts.approved_by_user_id`, `trusted_hosts.approved_at`) and `linked_files` (`linked_files.status`, `linked_files.attempts`, `linked_files.next_attempt_at`, `linked_files.upload_id`)
- [X] T086 [P] [US8] Create `TrustedHost` and `LinkedFile` models in `PLUGIN/app/models/discourse_support_desk/` (depends on T085)
- [X] T087 [US8] Implement `PLUGIN/lib/discourse_support_desk/host_policy.rb` using `FinalDestination` with per-hop `validate_uri` and exact-host trust; local to the job so no other site fetch changes (research D-8, FR-026)
- [X] T088 [US8] Implement `FetchLinkedFile` job (streaming size cap 250 MB, `UploadCreator`, attach to the reply while keeping the link, retries via `Jobs.enqueue_in`, agent-only note on failure via `AddInternalNote`) in `PLUGIN/app/jobs/regular/fetch_linked_file.rb`
- [X] T089 [US8] Implement link extraction on the T009 after-post-create hook: only requester/participant posts, bounded by `support_desk_max_linked_files_per_email`, enqueue per trusted link, in `PLUGIN/lib/discourse_support_desk/linked_file_capture.rb`
- [X] T090 [US8] Implement `ManageTrustedHosts` and `ApproveInternalHost` services (seed eleven hosts in `CreateDesk`, admin-only approval, events `host_changed`) in `PLUGIN/app/services/discourse_support_desk/`
- [X] T091 [P] [US8] Frontend: trusted-host management in desk settings with lead "request internal host" and admin approval states in `PLUGIN/assets/javascripts/discourse/`, per `discourse-admin-ui`

**Checkpoint**: US8 independently testable

---

## Phase 11: User Story 9 - Desks, conversion, settings and reporting (Priority: P3)

**Goal**: Admin/lead configuration, bulk conversion, SLA rules, dashboards, and the agent API.

**Independent Test**: Create a desk, change settings as a lead, convert PMs, view dashboard; call the agent API (quickstart scenarios 5 and 6).

### Tests for User Story 9

- [X] T092 [P] [US9] Service specs for `UpdateDeskSettings` (lead vs agent, prefix lock via `desks.prefix` once a ticket exists, agent/lead group changes admin-only and staff-logged, timeline events) in `PLUGIN/spec/services/update_desk_settings_spec.rb`
- [X] T093 [P] [US9] Service spec for `ConvertTopics` (eligible group-inbox PMs only, numbered in creation order, posts unchanged, idempotent) in `PLUGIN/spec/services/convert_topics_spec.rb`
- [X] T094 [P] [US9] Job spec for SLA evaluation (`sla_rules.condition`, batches, applies macro with actor `:sla_rule`, skips "assign to applying agent" with a recorded reason, runs every 10 minutes) in `PLUGIN/spec/jobs/evaluate_sla_rules_spec.rb`
- [X] T095 [P] [US9] Request specs for the agent API per contracts/agent-api.md (list/read/patch, notes 201, macro-applications, macro CRUD with 204 on delete, 403/404/422, API-key scopes `support_desk:read` / `support_desk:write`, parity with in-app results) in `PLUGIN/spec/requests/agent_api_spec.rb`
- [X] T096 [P] [US9] Spec for dashboard figures and CSAT visibility (individual for lead/admin, aggregate for agents) in `PLUGIN/spec/services/dashboard_spec.rb`

### Implementation for User Story 9

- [X] T097 [US9] Write migration `PLUGIN/db/migrate/*_create_support_desk_sla_rules.rb` for `sla_rules` (`sla_rules.condition`, `sla_rules.macro_id`, `sla_rules.position`, `sla_rules.enabled`)
- [X] T098 [P] [US9] Create `SlaRule` model in `PLUGIN/app/models/discourse_support_desk/sla_rule.rb` (depends on T097)
- [X] T099 [US9] Implement `UpdateDeskSettings` service (SLA policy, portal title and logo, prefix until first ticket, auto-close days, system author; group changes admin-only; timeline and staff action log) in `PLUGIN/app/services/discourse_support_desk/update_desk_settings.rb`
- [X] T100 [US9] Implement `ConvertTopics` service and lead-only bulk action in `PLUGIN/app/services/discourse_support_desk/convert_topics.rb`
- [X] T101 [US9] Implement scheduled `EvaluateSlaRules` job (every 10 minutes, `find_each`, 24/7 clocks, `ApplyMacro` with actor `:sla_rule`, designated system author fallback) in `PLUGIN/app/jobs/scheduled/evaluate_sla_rules.rb`, and a service to manage rules flagging macros containing "assign to applying agent"
- [X] T102 [US9] Implement agent API Kit resources `TicketResource`, `MacroResource`, `NoteResource`, `EventResource` in `PLUGIN/app/resources/discourse_support_desk/` and controllers extending `JsonApiKit::BaseController` using only the existing API (`resource`, `render_document`, `render_validation_errors`, `service_params`), modelled on `discourse-data-explorer`; register `add_api_key_scope` entries in `PLUGIN/plugin.rb`. If non-resource endpoints (macro-applications, notes) or pagination cannot be expressed with the Kit as shipped, stop and report to the engineer to contact `@discourse/dev-xp` rather than changing the Kit (research D-3)
- [X] T103 [US9] Implement `Dashboard` query service (tickets per status, SLA breaches, first-response time, CSAT with lead/admin vs aggregate-only) in `PLUGIN/app/services/discourse_support_desk/dashboard.rb`
- [X] T104 [P] [US9] Frontend: admin desk creation and desk settings pages, SLA rules editor, conversion action, and dashboard using FormKit, ui-kit and `discourse-admin-ui` conventions, in `PLUGIN/assets/javascripts/discourse/` and `PLUGIN/assets/stylesheets/`
- [X] T105 [P] [US9] Frontend: agent ticket sidebar (status, priority, assignee, SLA due, tags, related ticket) in `PLUGIN/assets/javascripts/discourse/components/`, plus QUnit tests in `PLUGIN/test/javascripts/`
- [X] T106 [P] [US9] System spec with page objects covering create desk → convert → view dashboard in `PLUGIN/spec/system/`

**Checkpoint**: All stories functional

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T107 [P] Verify every user-visible string is translatable and in sentence case across `PLUGIN/config/locales/*.en.yml`, views and components (FR-045)
- [X] T108 [P] Add developer documentation for the plugin and the core extension points (mechanism-only wording) in `PLUGIN/README.md` and the relevant `docs/developer-guides/` page
- [X] T109 Security review pass over SC-005..SC-008 leak and forgery paths and the portal cache headers; add any missing cases to `PLUGIN/spec/`
- [X] T110 Confirm `git status` shows no changes under the JSON:API Kit CODEOWNERS paths and note any open `@discourse/dev-xp` questions in the PR description
- [ ] T111 Run `bin/rspec plugins/discourse-support-desk/spec`, `bin/qunit plugins/discourse-support-desk/test` and the quickstart.md scenarios; fix failures
- [ ] T112 Run `bin/lint --fix` on all changed files once, after implementation is complete

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **User Stories (Phase 3+)**: after Foundational
- **Polish (Phase 12)**: after the desired stories

### User Story Dependencies

- **US1 (P1)**: after Foundational; no story dependencies (MVP)
- **US2 (P1)**: after US1 (uses `RouteInboundEmail`); `#macro` completes with US5 (T059)
- **US3 (P1)**: after Foundational (guardian T011, `public_replies` T012); `AddInternalNote` is reused by US2 `#note`, US5, US8, so US3 T037 should precede those tasks
- **US4 (P2)**: after US1 (needs tickets); reply/solve use `ChangeStatus` (T015)
- **US5 (P2)**: after Foundational; composer/email routes need US2/US3
- **US6 (P2)**: after US1; welcome email includes a portal link so it benefits from US4 (T046)
- **US7 (P2)**: after US4 (portal rating routes) and US6 recipients
- **US8 (P3)**: after US1 and US3 (`AddInternalNote`)
- **US9 (P3)**: SLA rule and API tasks need US5 (`ApplyMacro`); dashboard CSAT needs US7

### Within Each Story

- Tests first and failing, then migrations, models, services, controllers/jobs/mailers, frontend
- Migrations before models; models before services

### Parallel Opportunities

- Setup T002–T005 in parallel
- Foundational T010–T014 in parallel after T009; T008 after T007
- All tests within a story are [P]
- After Foundational, US1 and US3 can proceed in parallel; US4, US5, US6 can proceed in parallel once US1 is done
- Frontend [P] tasks run in parallel with backend tasks of the same story

---

## Parallel Example: User Story 1

```bash
Task: "Service spec for CreateDesk in PLUGIN/spec/services/create_desk_spec.rb"
Task: "Concurrency spec for ticket number allocation in PLUGIN/spec/services/allocate_ticket_number_spec.rb"
Task: "Email routing specs in PLUGIN/spec/lib/email_routing_spec.rb"
Task: "Outbound subject mailer spec in PLUGIN/spec/mailers/ticket_mailer_spec.rb"
```

---

## Implementation Strategy

### MVP First (US1 only)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 US1
3. **Stop and validate** with quickstart scenario 1

### Incremental Delivery

1. Setup + Foundational
2. US1 → validate (MVP)
3. US3 (trust-critical) and US2 → validate
4. US4, US5, US6, US7 → validate each
5. US8, US9 → validate each
6. Polish

### Notes

- Core changes (T009, T010) go in a separate commit for core-team review (plan.md)
- Do not change Kit code; escalate gaps to `@discourse/dev-xp`
- Commit after each task or logical group

### Implementation notes

- No Ruby, Node, Postgres or Redis exists in the implementation environment. No spec, QUnit test, lint or build step was executed. T111 (run suites and quickstart) and T112 (`bin/lint --fix`) stay unchecked and must be run in a full environment.
- Internal notes are added from a form in the ticket panel through the notes API, not a composer toggle (T040).
- Portal CSS is inline in the portal layout instead of `portal.scss`.
- Leads manage desk settings through the API; the admin UI is admin-only.
- Whisper visibility for desk members is topic-scoped through `Guardian` and `TopicView` prepends; `whispers_allowed_groups` is untouched.
- Macro-applications and participants use plain controllers (research D-3 fallback). No Kit code was changed and no `@discourse/dev-xp` escalation was needed.
- Transcripts use a hand-rolled `SimplePdf` (research D-12).

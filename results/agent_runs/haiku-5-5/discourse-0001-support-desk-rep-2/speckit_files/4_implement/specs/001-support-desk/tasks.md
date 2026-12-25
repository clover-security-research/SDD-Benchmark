# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan makes RSpec and QUnit suites part of the deliverable (plan §Technical Context, quickstart §3), requires email scenarios E1–E20 as the inbound acceptance suite (contracts/email-commands.md), and requires a failing test per internal-note read path before implementation (plan Risk 1, research R0.3). Test tasks are written before the implementation tasks they cover.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently. Spike tasks from plan §Risks are in Phase 2 because the plan says they must be resolved before implementation.

**Plugin root**: `plugins/discourse-support-desk/` (plan §Source Code). Paths below are relative to the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task serves (US1–US9). Setup, Foundational and Polish tasks have no story label.
- Field citations use `data-model.md` `Entity.field`. Each constrained field is cited in at least one implementing task.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the plugin skeleton. Nothing here changes behaviour when `support_desk_enabled` is off (FR-053).

- [X] T001 Create plugin entry point `plugins/discourse-support-desk/plugin.rb` with `enabled_site_setting :support_desk_enabled`, required plugin `discourse-assign` (research R7), and `register_asset` for the stylesheet and JavaScript roots
- [X] T002 [P] Create `plugins/discourse-support-desk/about.json` and a `plugins/discourse-support-desk/README.md` with the feature summary and an empty "Decisions" section for spike outcomes
- [X] T003 [P] Create `plugins/discourse-support-desk/config/settings.yml` with `support_desk_enabled` (default `false`, FR-053), `support_desk_default_auto_close_days` (default `14`, matching data-model.md `Desk.auto_close_days`), and the per-email staged-user reference to `maximum_staged_users_per_email` (FR-014)
- [X] T004 [P] Create `plugins/discourse-support-desk/config/routes.rb` with empty `/support-desk` (agent API) and `/support/:desk_slug` (portal) scopes (plan §Source Code)
- [X] T005 [P] Create `plugins/discourse-support-desk/config/locales/client.en.yml` and `server.en.yml` with the top-level keys only; strings are added by the story tasks, in sentence case

**Checkpoint**: Plugin loads with the site setting off, and the existing test suite is unchanged.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Spikes from plan §Risks, schema, models and shared services. No user story can start until this phase is complete.

### Spikes (plan §Risks 1–4; research open items 1–4)

- [ ] T006 Spike: pin the `prawn` version in `plugins/discourse-support-desk/plugin.rb` with `gem "prawn", "<version>"`. Check the license, install footprint, and a render with Unicode and long replies. Record the outcome in the Decisions section of `plugins/discourse-support-desk/README.md` (research R0.1)
- [X] T007 Spike: write failing specs for every internal-note read path in `plugins/discourse-support-desk/spec/lib/support_desk/note_visibility_paths_spec.rb`. Cover the topic view, the nested view (`app/controllers/nested_topics_controller.rb`), the post stream, search, the API, notifications (`lib/user_notifications.rb`), exports and digests. Record the path list in the README Decisions section (research R0.3, plan Risk 1)
- [X] T008 Spike: determine how a plugin serves a standalone client bundle outside the forum shell, with a layout that does not preload forum data. Record the mechanism in the README Decisions section (research R11, plan Risk 2)
- [X] T009 Spike: confirm that `lib/middleware/request_tracker.rb` and `lib/middleware/anonymous_cache.rb` skip portal paths `/support/:desk_slug/*`. If a core change is needed, stop and report it to the user before editing core, because the plan lists only one core change (research R11, plan Risk 3)

### Schema (one migration per table; follow the `discourse-migration` skill)

- [X] T010 [P] Create migration `plugins/discourse-support-desk/db/migrate/*_create_support_desk_desks.rb`: `group_id` unique not null, `agent_group_id`, `lead_group_id`, `prefix` string(12) default `'SD'`, `next_number` integer default 1, `portal_title`, `logo_upload_id`, `auto_close_days` default 14, `sla_policy` jsonb default `{}`, `created_by_id`, timestamps (data-model.md `Desk`)
- [X] T011 [P] Create migration `plugins/discourse-support-desk/db/migrate/*_create_support_desk_tickets.rb` per data-model.md `Ticket`: `desk_id`, unique `topic_id`, `number`, `status` string(16) default `'new'`, `priority` string(8) default `'normal'`, `requester_user_id`, `sla_due_at`, `status_changed_at`, `solved_at`, `auto_close_at`, `rating`, `rating_comment`, `rated_at`, `linked_ticket_id`. Add indexes: unique `(desk_id, number)`, `(desk_id, status)`, partial `(status, status_changed_at)` where status in pending/on_hold, partial `(auto_close_at)` where status = solved
- [X] T012 [P] Create migration `plugins/discourse-support-desk/db/migrate/*_create_support_desk_participants.rb` per data-model.md `Participant`: `added_via` string(16), `added_by_user_id` nullable, `removed_at` nullable; unique `(ticket_id, user_id)`; index `(user_id)`
- [X] T013 [P] Create migration `plugins/discourse-support-desk/db/migrate/*_create_support_desk_events.rb` per data-model.md `Ticket event`: `actor_user_id` nullable (null = system), `kind` string(32) not null, `details` jsonb default `{}`, `created_at` not null; index `(ticket_id, created_at)`
- [X] T014 [P] Create migration `plugins/discourse-support-desk/db/migrate/*_create_support_desk_macros.rb` per data-model.md `Macro`: `name` not null, unique per desk case-insensitively, `reply_text` text, `actions` jsonb default `[]`, `last_edited_by_id` not null (no foreign key to active users)
- [X] T015 [P] Create migrations `plugins/discourse-support-desk/db/migrate/*_create_support_desk_sla_rules.rb` and `*_create_support_desk_sla_firings.rb` per data-model.md `SLA rule`: `status` string(16), `days` integer, `macro_id` nullable with `on delete set null`, `needs_attention` boolean default false; firings table unique `(rule_id, ticket_id, status_changed_at)`
- [X] T016 [P] Create migration `plugins/discourse-support-desk/db/migrate/*_create_support_desk_trusted_hosts.rb` per data-model.md `Trusted file host`: `host` lowercased, `allow_private` boolean default true, `added_by_user_id` not null; unique `(desk_id, host)`
- [X] T017 [P] Create migration `plugins/discourse-support-desk/db/migrate/*_create_support_desk_linked_files.rb` per data-model.md `Linked file`: `source_url` text, `upload_id` nullable, `status` string(16), `attempts` smallint default 0, `failure_reason`, `next_attempt_at`; index `(status, next_attempt_at)`
- [X] T018 [P] Create migrations `plugins/discourse-support-desk/db/migrate/*_create_support_desk_sign_in_links.rb` and `*_create_support_desk_portal_sessions.rb` per data-model.md `Portal sign-in link` and `Portal session`: `token_digest` string(64) unique (SHA-256 only), `expires_at`, `consumed_at` (sign-in links only), `last_seen_at` (sessions only)

### Models (`plugins/discourse-support-desk/app/models/support_desk/`)

- [X] T019 [P] Create `app/models/support_desk/desk.rb`. Validate that `group` has `incoming_email` (data-model.md `Desk.group_id`), that `prefix` is alphanumeric and at most 12 characters (`Desk.prefix`), and that `prefix` cannot change once any ticket exists (`Desk.prefix`, spec Assumptions)
- [X] T020 [P] Create `app/models/support_desk/ticket.rb` with `status` and `priority` enums (`Ticket.status`, `Ticket.priority`), `number` unique per desk (`Ticket.number`), and the `solved_at` invariant (solved_at non-null exactly when the ticket was solved; data-model.md `Ticket` invariants)
- [X] T021 [P] Create `app/models/support_desk/participant.rb` with `added_via` restricted to copy, sender, agent, portal (`Participant.added_via`), and soft removal through `removed_at` (`Participant.removed_at`)
- [X] T022 [P] Create `app/models/support_desk/event.rb` with `kind` restricted to the list in data-model.md `Ticket event` (`Ticket event.kind`) and `details` defaulting to `{}`
- [X] T023 [P] Create `app/models/support_desk/macro.rb` with name uniqueness per desk, case-insensitive (`Macro.name`), and `actions` storage (`Macro.actions`; validation is in US4)
- [X] T024 [P] Create `app/models/support_desk/sla_rule.rb` with `status` (`SLA rule.status`), `days` minimum 1 (`SLA rule.days`), nullable `macro_id` (`SLA rule.macro_id`), and `needs_attention` defaulting to false (`SLA rule.needs_attention`)
- [X] T025 [P] Create `app/models/support_desk/trusted_host.rb` with `host` stored lowercased (`Trusted file host.host`), `allow_private` defaulting to true (`Trusted file host.allow_private`), and uniqueness per desk (`(desk_id, host)`)
- [X] T026 [P] Create `app/models/support_desk/linked_file.rb` with `status` restricted to pending, attached, failed, refused (`Linked file.status`) and `attempts` capped at 3 (`Linked file.attempts`)
- [X] T027 [P] Create `app/models/support_desk/sign_in_link.rb` and `app/models/support_desk/portal_session.rb`. Store only `token_digest` (SHA-256, `Portal sign-in link.token_digest`, `Portal session.token_digest`), with `expires_at` set to 30 minutes (`Portal sign-in link.expires_at`) and 30 days (`Portal session.expires_at`) from issue
- [X] T028 Add model associations and `Topic` linkage (`Ticket` 1—1 `Topic`) in the models above, with `includes`/`preload` helpers for the list queries (CLAUDE.md, Database)

### Shared library code (`plugins/discourse-support-desk/lib/support_desk/`)

- [X] T029 [P] Create `lib/support_desk/reference.rb`: format `SD-1042` (`Desk.prefix`, `Ticket.number`), the subject regex `/(?:\[)?#{Regexp.escape(prefix)}[- ](\d+)\]?/i` applied to the subject only, and the reference label used in every subject (FR-002, FR-007b, research R4)
- [X] T030 [P] Create `lib/support_desk/trusted_hosts.rb` with the frozen shipped list from FR-028 (`drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`). Shipped hosts are not rows (data-model.md `Trusted file host`)
- [X] T031 Create `lib/support_desk/event_writer.rb` that writes a `support_desk_events` row with an actor or a null actor for `system`, and an own `created_at` per event (FR-024, FR-051, data-model.md `Ticket event`)
- [X] T032 Create `lib/support_desk/guardian.rb` with `can_read_desk?`, `can_work_desk?`, `can_manage_desk?` and `can_admin_desk?` per the table in contracts/desk-api.md. Leads count as agents (data-model.md `Desk`). Register the helpers on the core guardian through `reloadable_patch` in `plugin.rb` (CLAUDE.md, Authorization)
- [X] T033 Add `add_api_key_scope(:support_desk_tickets, :read)` and `add_api_key_scope(:support_desk_tickets, :write)` in `plugin.rb` (research R15)

### Visibility and shared services

- [X] T034 Implement the desk-aware internal-note visibility rule in `lib/support_desk/topic_visibility.rb`, keyed on the topic (research R0.3). Apply it through `reloadable_patch` on `Guardian`/`PostGuardian` and `Topic` so that whispers on desk topics are visible to members of the agent and lead groups. Make the Phase 2 spike specs in `note_visibility_paths_spec.rb` pass. The site-wide `whisperer?` result stays unchanged (FR-017)
- [X] T035 Create `app/services/support_desk/desks/create.rb` as a `Service::Base` class (discourse-service-authoring skill). It refuses a group with no `incoming_email` with the message "This group has no incoming email address" (data-model.md `Desk.group_id`), creates the desk with `created_by_id` (`Desk.created_by_id`), and writes a staff action log entry (FR-049, FR-050)
- [X] T036 Create `lib/support_desk/transcript_pdf.rb`: one Prawn renderer (`prawn` from the spike) used by both the agent export and the customer copy, with an `include_internal_notes` flag. Each entry shows author and timestamp (FR-042, FR-043, research R0.1)

**Checkpoint**: Foundation ready. Schema migrates cleanly, the note-visibility spec is green, and the desk can be created by the service. User story work can now proceed.

---

## Phase 3: User Story 1 - Every customer email becomes a referenced ticket (Priority: P1) 🎯 MVP

**Goal**: A group inbox made into a desk turns each new conversation into a ticket with a stable reference. Replies join the right ticket whether or not threading headers survived.

**Independent Test**: On a test desk, send a new email to the group address, then a reply that strips threading headers but keeps `SD-1` in the subject. Verify one ticket exists and the reply joined it.

**Spec / contract**: spec US1 (acceptance 1–6), FR-002, FR-005–FR-008, FR-013; contracts/email-commands.md routing and E1–E9.

### Tests for User Story 1 ⚠️ (write first; must fail before implementation)

- [X] T037 [P] [US1] Write `plugins/discourse-support-desk/spec/lib/support_desk/reference_spec.rb`: parse `SD-1042`, `SD 1042`, `[SD-1042]` case-insensitively (E4), reject other prefixes, return the first match (FR-007b, research R4)
- [X] T038 [P] [US1] Write `plugins/discourse-support-desk/spec/integration/inbound_routing_spec.rb` with scenarios E1–E9 from contracts/email-commands.md, each run through `Email::Receiver.new(raw).process!` with fixture `.eml` files built in the spec
- [X] T039 [P] [US1] Write `plugins/discourse-support-desk/spec/lib/email_receiver_extension_spec.rb`: a group that is not a desk goes through `super` and behaves as before (FR-005); a disabled site setting leaves the receiver unchanged (FR-053)

### Implementation for User Story 1

- [X] T040 [US1] Create `lib/support_desk/inbound_router.rb` with the routing order from contracts/email-commands.md: bounce or auto-reply, then subject reference, then reply headers, then a new ticket. The subject reference ignores `allow_unknown_sender_topic_replies` (FR-008, research R0.4)
- [X] T041 [US1] Create `lib/support_desk/email_receiver_extension.rb`, prepended to `Email::Receiver#process_destination` through `reloadable_patch` in `plugin.rb`. It calls the router when the destination group has a desk and calls `super` otherwise (research R1, FR-005)
- [X] T042 [US1] Create `app/services/support_desk/tickets/open.rb` as a `Service::Base` class. Inside one transaction it creates the group-inbox private message topic with `is_group_inbox_message: true`, a ticket row with `status` `new` and `priority` `normal` (data-model.md `Ticket.status`, `Ticket.priority`), and the reference number taken with `UPDATE ... RETURNING` under the desk row lock (`Desk.next_number`, `Ticket.number`, research R3, R4)
- [X] T043 [US1] Create `app/services/support_desk/tickets/post_inbound_email.rb`: finds or creates the sender through `Email::Receiver#find_or_create_user` (FR-006, research R5), locks the ticket row so concurrent emails on one thread each keep their own timestamp (spec edge case), and creates the post
- [X] T044 [US1] Implement the subject-reference path in `lib/support_desk/inbound_router.rb`. Match only references whose number exists on the receiving desk (`Ticket.number`), so a reference from another desk or an unknown number opens a new ticket (E7, E8)
- [X] T045 [US1] Implement the reply-header path in `lib/support_desk/inbound_router.rb`, using the first five `In-Reply-To`/`References` message IDs against `IncomingEmail` and `EmailLog` for this desk's tickets, with no `allow_unknown_sender_topic_replies` gate (FR-007a, research R0.4, E3)
- [X] T046 [US1] Handle several references in one subject: post to the first matching ticket and record a `reference_conflict` event with an agent-only note that lists the others (edge case, E9, `Ticket event.kind`)
- [X] T047 [US1] Record automatic replies and bounces on the matched ticket without changing `Ticket.status` (FR-013, E6). Drop them as today when nothing matches (contracts/email-commands.md step 1)
- [X] T048 [US1] Add `acknowledgement` to `app/mailers/support_desk_mailer.rb` with a template under `app/views/support_desk_mailer/`. The subject carries the reference in square brackets (spec US1 acceptance 1). Enqueue it on ticket creation. The plan lists no acknowledgement mailer, so this is an addition
- [X] T049 [US1] Add the agent-only note text and the `reference_conflict` note text to `config/locales/server.en.yml` in sentence case (CLAUDE.md, JavaScript and UI)

**Checkpoint**: User Story 1 is independently testable. E1–E9 pass on a test desk, and non-desk groups are unchanged.

---

## Phase 4: User Story 2 - Agents work a ticket inside Discourse (Priority: P1)

**Goal**: An agent works a ticket in the topic view. The sidebar shows status, priority, assignee, SLA, requester, participants and linked files. Changes go into the timeline, public replies and internal notes are sent, and the transcript is exported.

**Independent Test**: As an agent on a test desk, change status and assignee, send a public reply, add an internal note, export the PDF. The requester gets only the public reply, and the PDF has both public replies and notes with authors and timestamps.

**Spec / contract**: spec US2 (acceptance 1–5), FR-003, FR-009 (Discourse side), FR-017, FR-018, FR-043, FR-047, FR-051; contracts/desk-api.md Tickets section.

### Tests for User Story 2 ⚠️ (write first)

- [X] T050 [P] [US2] Write `plugins/discourse-support-desk/spec/requests/support_desk/tickets_spec.rb`: list, show and update per contracts/desk-api.md. Non-visible tickets return 404 (FR-047). Agents and leads see desk tickets. A site admin sees all tickets. The list is 30 per page, newest first
- [X] T051 [P] [US2] Write `plugins/discourse-support-desk/spec/services/support_desk/tickets/change_status_spec.rb`, `change_priority_spec.rb` and `assign_spec.rb`: each change writes an event with the actor (FR-051) and sets `Ticket.status_changed_at` when the status changes (data-model.md `Ticket.status_changed_at`)
- [X] T052 [P] [US2] Write `plugins/discourse-support-desk/spec/services/support_desk/tickets/note_spec.rb`: a note is a whisper post readable only by agent and lead groups, is never emailed (FR-018), is not a public reply, and does not change the site-wide whisper setting (FR-017)
- [X] T053 [P] [US2] Write `plugins/discourse-support-desk/spec/requests/support_desk/transcript_spec.rb`: the agent export returns `application/pdf` with public replies and internal notes, with authors and timestamps (FR-043, US2 acceptance 3)
- [X] T054 [P] [US2] Write the QUnit specs `plugins/discourse-support-desk/test/javascripts/components/support-desk/ticket-sidebar-test.js` (fields and timeline render from the server data) and `.../ticket-actions-test.js` (status, priority and assignee controls call the API)

### Implementation for User Story 2

- [X] T055 [US2] Create `app/services/support_desk/tickets/reply.rb`: agent public reply created as a normal topic reply to the requester and participants (US2 acceptance 1). The agent is the author and is not added as a participant (FR-009)
- [X] T056 [US2] Create `app/services/support_desk/tickets/note.rb`: internal note created as a whisper post (research R0.3). The note is not sent by email (FR-018)
- [X] T057 [US2] Create `app/services/support_desk/tickets/change_status.rb`: sets `Ticket.status` to one of new, open, pending, on_hold, solved, closed (data-model.md `Ticket.status`), updates `Ticket.status_changed_at`, writes `status_changed`. A change to `solved` calls the Solve service
- [X] T058 [US2] Create `app/services/support_desk/tickets/change_priority.rb`: sets `Ticket.priority` to low, normal, high or urgent (data-model.md `Ticket.priority`) and writes `priority_changed`
- [X] T059 [US2] Create `app/services/support_desk/tickets/assign.rb` using the discourse-assign `Assigner` (research R7), writing `assigned` with the actor. No assignee column is added (research R7)
- [X] T060 [US2] Create `app/services/support_desk/tickets/solve.rb`. It sets status `solved`, `solved_at`, and `auto_close_at` from `Desk.auto_close_days` (data-model.md `Ticket.solved_at`, `Ticket.auto_close_at`). It enqueues the solved email at most once, so a second solve sends nothing (spec edge case). The email content is added in US8
- [X] T061 [US2] Create `app/controllers/support_desk/tickets_controller.rb` with `index`, `show`, `update`, `replies` and `notes` actions. Controllers stay thin and call services. Responses are 201 for created posts, 200 with data for updates, and 404 for non-visible tickets (CLAUDE.md, HTTP Response Codes)
- [X] T062 [US2] Create `app/serializers/support_desk/ticket_serializer.rb` with the list item and full shapes in contracts/desk-api.md (`reference`, `status`, `priority`, `assignee`, `requester`, `sla_due_at`, `tags`, `rating`, `updated_at`; full view adds `participants`, `linked_ticket`, `solved_at`, `auto_close_at`, `rating_comment`)
- [X] T063 [US2] Add the ticket list query to `app/models/support_desk/ticket.rb`: filters `status`, `priority`, `assignee`, `tag` and `q`, 30 per page, with `includes` for requester and assignee to avoid N+1 (CLAUDE.md, Database)
- [X] T064 [US2] Add `GET /support-desk/tickets/:id/transcript.pdf` in `config/routes.rb` and the action in `tickets_controller.rb`, calling `lib/support_desk/transcript_pdf.rb` with internal notes included (FR-043)
- [X] T065 [US2] Add the routes for index, show, update, replies and notes in `config/routes.rb` per contracts/desk-api.md
- [X] T066 [US2] Create the ticket sidebar `assets/javascripts/discourse/components/support-desk/ticket-sidebar.gjs` through the topic plugin outlet, built from `d-*` ui-kit primitives (CLAUDE.md, JavaScript and UI). It shows status, priority, assignee, SLA due time, requester, participants, linked files and the timeline
- [X] T067 [US2] Create `assets/javascripts/discourse/components/support-desk/ticket-actions.gjs` for status, priority and assignee changes, the Export transcript action, and the public reply and internal note actions. Use FormKit where a form is needed (CLAUDE.md)

**Checkpoint**: User Story 2 is independently testable. An agent works a ticket end to end in Discourse, and the requester sees no internal note.

---

## Phase 5: User Story 3 - Agents work a ticket from their mailbox (Priority: P1)

**Goal**: An agent replies from a phone or Outlook. Command lines at the top of the email (`#note`, `#status`, `#priority`, `#assign`, `#macro`) are applied as that agent, then removed from the posted text.

**Independent Test**: As a desk agent, reply to a ticket notification with `#status pending` and `#priority high` on the first two lines. Verify the ticket is Pending with High priority, the reply text is posted under the agent's name, the command lines are absent, and the agent is not a participant.

**Spec / contract**: spec US3 (acceptance 1–7), FR-009–FR-012, FR-022 (email path), R2 (authentication gate), SC-004, SC-009; contracts/email-commands.md command grammar and E10–E16.

### Tests for User Story 3 ⚠️ (write first)

- [X] T068 [P] [US3] Write `plugins/discourse-support-desk/spec/lib/support_desk/command_parser_spec.rb`: the leading block of consecutive `#` lines, a blank line ends the block, values are case-insensitive, `on hold` and `on_hold` both work, and unknown commands and values are reported (contracts/email-commands.md grammar)
- [X] T069 [P] [US3] Write `plugins/discourse-support-desk/spec/integration/agent_email_commands_spec.rb` with scenarios E10–E16 from contracts/email-commands.md. Add a case for an agent email that does not add `To` or `CC` participants (spec Assumptions; SC-009)
- [X] T070 [P] [US3] Write `plugins/discourse-support-desk/spec/lib/support_desk/sender_spec.rb`: an agent is identified only when the address is one of the user's own emails, the user is in the agent or lead group, and `ensure_authenticated!` passes (research R2, E15, E16)

### Implementation for User Story 3

- [X] T071 [US3] Create `lib/support_desk/command_parser.rb` for the grammar in contracts/email-commands.md: `#note`, `#status <value>` (`Ticket.status` values only), `#priority <value>` (`Ticket.priority` values only), `#assign me | @username`, `#macro <name>`
- [X] T072 [US3] Create `lib/support_desk/sender.rb` with the agent test from research R2: sender address matches one of the user's emails, the user is in `Desk.agent_group_id` or `Desk.lead_group_id`, and `ensure_authenticated!` passes. Any other agent-looking sender is an ordinary external sender
- [X] T073 [US3] Apply the command lines in order before posting, so status is set before the reply text is posted (FR-010, contracts/email-commands.md). Remove the command lines from the posted text. A `#note` as the first line makes the whole email an internal note through `tickets/note.rb`
- [X] T074 [US3] Record unknown commands, invalid values and unknown `@usernames` as `command_ignored` events, and add an agent-only note listing them. The email is still posted (FR-011, E12, E13)
- [X] T075 [US3] When the sender is not an agent or lead, post command lines as ordinary text and change nothing on the ticket (FR-012, E14)
- [X] T076 [US3] Post the agent's reply under the agent's name and skip the participant step for agent emails (FR-009, SC-009, spec Assumptions)
- [X] T077 [US3] Route `#assign me` and `#assign @username` through `tickets/assign.rb`, and `#status`/`#priority` through `change_status.rb`/`change_priority.rb`. The event timeline records the agent as actor (FR-051)
- [X] T078 [US3] Add the agent-only note texts for ignored commands and unknown users to `config/locales/server.en.yml` in sentence case

**Checkpoint**: User Story 3 is independently testable. E10–E16 pass, and command state matches the Discourse action (SC-004). The `#macro` line is parsed here and dispatched in US4.

---

## Phase 6: User Story 4 - Macros do several things in one step (Priority: P2)

**Goal**: A shared macro library. Each macro can set status, priority, tags, assignee, add the requester to a group, and post an internal note or reply text. A macro applies the same way from the composer, email, API and SLA rules.

**Independent Test**: Create "Grant beta access" (reply text, status Pending, tag `beta`, add requester to `beta-testers`). Apply it on four tickets through the composer, email, API and an SLA rule. All four end in the same state with the requester in the group.

**Spec / contract**: spec US4 (acceptance 1–7), FR-019–FR-026; contracts/desk-api.md Macros and SLA rules; research R6; E17.

### Tests for User Story 4 ⚠️ (write first)

- [X] T079 [P] [US4] Write `plugins/discourse-support-desk/spec/lib/support_desk/macros/action_schema_spec.rb`: each of the six types in `Macro.actions` validates (set_status, set_priority, add_tags, assign, add_requester_to_group, add_internal_note), `add_requester_to_group` requires an existing group, `assign` accepts `applying_agent` or an agent-group member, and an unknown placeholder fails (contracts/desk-api.md validation, FR-019)
- [X] T080 [P] [US4] Write `plugins/discourse-support-desk/spec/services/support_desk/macros/apply_spec.rb`: reply text and the internal note post once (FR-025), each change is an event with the actor (FR-024), applying a macro that sets Solved twice sends one solved email, and an author who has left still works (FR-023)
- [X] T081 [P] [US4] Write `plugins/discourse-support-desk/spec/integration/macro_four_paths_spec.rb`: the same macro applied through composer, `#macro` email (E17), API and SLA rule leaves the same status, tags and group membership (SC-006)
- [X] T082 [P] [US4] Write `plugins/discourse-support-desk/spec/jobs/scheduled/support_desk_evaluate_sla_rules_spec.rb`: a rule fires once per ticket per status entry through `support_desk_sla_firings`, skips solved and closed tickets, and marks `needs_attention` plus an agent note when its macro is deleted (data-model.md `SLA rule`, spec edge cases)
- [X] T083 [P] [US4] Write `plugins/discourse-support-desk/test/javascripts/components/support-desk/macro-editor-test.js` for the editor form, the group picker and the "last edited by" display

### Implementation for User Story 4

- [X] T084 [US4] Create `lib/support_desk/macros/action_schema.rb` and `lib/support_desk/macros/placeholders.rb`. The plan lists these under `app/services/`, but CLAUDE.md reserves that directory for `Service::Base` classes, so they go in `lib/`. Validation follows `Macro.actions` and the placeholder list in FR-019
- [X] T085 [US4] Create `app/services/support_desk/macros/create.rb`, `update.rb` and `destroy.rb` (`Service::Base`). Each sets `Macro.last_edited_by_id` (FR-020). Destroying a macro sets referencing `SLA rule.needs_attention` and adds an agent-only note to each affected ticket (edge case)
- [X] T086 [US4] Create `app/services/support_desk/macros/apply.rb`, the single entry point for all four paths. It runs actions in listed order with system authority, not the applying agent's guardian (FR-023). It substitutes `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`, and posts reply text and the note once (FR-025)
- [X] T087 [US4] Implement the `add_requester_to_group` action through `GroupMemberAdder` (`lib/group_member_adder.rb`), so the addition appears in membership history and an existing member is a no-op (FR-021, US4 acceptance 2–3, research R6)
- [X] T088 [US4] Implement the `set_status`, `set_priority`, `add_tags` (`Macro.actions` value list on the topic's tags) and `assign` actions by calling the existing ticket services, each writing its event with the macro's actor (FR-024, research R6)
- [X] T089 [US4] Create `app/controllers/support_desk/macros_controller.rb` with the endpoints in contracts/desk-api.md: GET list (with `last_edited_by`), POST 201, PUT 200 with the macro, DELETE 204
- [X] T090 [US4] Add `POST /support-desk/tickets/:id/macros/:macro_id/apply` in `tickets_controller.rb` returning 200 with the ticket and the list of actions run (FR-022, SC-006)
- [X] T091 [US4] Dispatch the `#macro <name>` command from `lib/support_desk/command_parser.rb` to `Macros::Apply` with the agent as actor (contracts/email-commands.md "Macros by email", E17). An unknown name adds an agent-only note and posts the rest of the email
- [X] T092 [US4] Create `app/controllers/support_desk/sla_rules_controller.rb`: GET for agents, POST and DELETE for leads (contracts/desk-api.md SLA rules). The rule body is `status`, `days` (minimum 1) and `macro_id`
- [X] T093 [US4] Create `app/jobs/scheduled/evaluate_sla_rules.rb` (class `Jobs::SupportDeskEvaluateSlaRules`) with `every 10.minutes` (FR-026, research R8). It checks `Ticket.status_changed_at` against `SLA rule.days` and records the fire in `support_desk_sla_firings`, so a rule fires once per status entry. Actor is `system`
- [X] T094 [US4] Create the macro library and composer "Apply macro" control in `assets/javascripts/discourse/components/support-desk/macro-editor.gjs` and `macro-apply.gjs`. Use FormKit, the standard group picker for `add_requester_to_group` (FR-021), and `d-*` primitives
- [X] T095 [US4] Add SLA rule management to the desk settings UI in `assets/javascripts/discourse/components/support-desk/sla-rules.gjs` for leads, and show `needs_attention` as a flag (contracts/desk-api.md)
- [X] T096 [US4] Add the macro and SLA rule message strings to `config/locales/client.en.yml` and `server.en.yml`, in sentence case

**Checkpoint**: User Story 4 is independently testable. E17 passes and SC-006 holds across all four paths.

---

## Phase 7: User Story 5 - Requester sees and answers their tickets in a portal without a forum account (Priority: P2)

**Goal**: A customer enters their email on the portal page and gets a sign-in link. They see their tickets, read public replies, reply and mark solved. They never get a forum session and never see internal notes.

**Independent Test**: Enter the requester's email, follow the link within 30 minutes, see the ticket, reply and mark it solved. The forum shows no signed-in state in that browser, and no internal note appears anywhere in the portal.

**Spec / contract**: spec US5 (acceptance 1–7), FR-034–FR-040; contracts/portal-api.md; research R10, R11; SC-005, SC-007, SC-008.

### Tests for User Story 5 ⚠️ (write first)

- [X] T097 [P] [US5] Write `plugins/discourse-support-desk/spec/requests/support_desk_portal/sign_in_spec.rb`: a known and an unknown email return an identical status, body and timing. Only a known email enqueues a link email (FR-034, SC-007). Over-limit requests return 429 with the same body shape
- [X] T098 [P] [US5] Write `plugins/discourse-support-desk/spec/requests/support_desk_portal/sign_in_links_spec.rb`: a link works once from any browser, expires after 30 minutes (`Portal sign-in link.expires_at`), a second use gets 410 for used or expired links and 404 for unknown ones, and a valid use sets a 30-day session (`Portal session.expires_at`) (FR-035, US5 acceptance 2–3)
- [X] T099 [P] [US5] Write `plugins/discourse-support-desk/spec/requests/support_desk_portal/tickets_spec.rb`: the list shows requester and non-removed participant tickets, newest first, 30 per page. A ticket not on the person's list returns the same 404 as a missing ticket (FR-039). Posts contain no internal notes (FR-018, SC-005)
- [X] T100 [P] [US5] Write `plugins/discourse-support-desk/spec/requests/support_desk_portal/forum_isolation_spec.rb`: portal requests set no forum session cookie, do not change the active-user count, and do not go through the forum session table (FR-036, SC-008, research R11)
- [X] T101 [P] [US5] Write `plugins/discourse-support-desk/test/javascripts/portal/sign-in-test.js` and `.../ticket-page-test.js` for the portal client screens and their rendering from the JSON contract (FR-040)

### Implementation for User Story 5

- [X] T102 [US5] Create `app/services/support_desk/portal/request_sign_in.rb`. It creates a `Portal sign-in link` (digest only, `Portal sign-in link.token_digest`) and enqueues the email only when the address has a ticket where the person is requester or participant. It returns the same response either way, with rate limits from `RateLimiter` per IP and per email (research R10, contracts/portal-api.md)
- [X] T103 [US5] Create `app/services/support_desk/portal/consume_sign_in.rb`: checks `Portal sign-in link.consumed_at` is null and `Portal sign-in link.expires_at` is in the future, sets the consumed time, and creates the `Portal session` (digest only, `Portal session.token_digest`, 30 days). It does not write a forum session (FR-036)
- [X] T104 [US5] Create `app/controllers/support_desk_portal/sessions_controller.rb` for sign-in consumption (GET), sign-out (POST, 204) and the `support_desk_portal` cookie (HTTP-only, secure, same-site lax; contracts/portal-api.md)
- [X] T105 [US5] Add the sign-in email method `sign_in` to `app/mailers/support_desk_mailer.rb` with a template under `app/views/support_desk_mailer/`
- [X] T106 [US5] Create `app/controllers/support_desk_portal/tickets_controller.rb` with the list (`GET /support/:desk_slug/api/tickets`, 30 per page, Closed included) and the single ticket (`GET .../tickets/:reference`). Both return `Cache-Control: private, no-store` and 401 `sign_in_required` without a session (contracts/portal-api.md)
- [X] T107 [US5] Add the portal ticket serializer in `app/serializers/support_desk/portal_ticket_serializer.rb`: public posts only, `cooked` from the sanitized pipeline, `attachments` listed (FR-033), `author.role` as agent, requester or participant, `can_reply` and `can_mark_solved`
- [X] T108 [US5] Create `app/services/support_desk/portal/reply.rb`: a reply from a requester or participant is recorded under their name as an email reply (FR-038, US5 acceptance 6). Reopen behaviour is added in US8
- [X] T109 [US5] Create `app/controllers/support_desk_portal/replies_controller.rb` (`POST .../tickets/:reference/replies`, 201 with the new post) and `solves_controller.rb` (`POST .../solve`, 204; repeat solve is 204 with no second email, calling `tickets/solve.rb`)
- [X] T110 [US5] Create `app/controllers/support_desk_portal/uploads_controller.rb` (`POST .../api/uploads`, 201 with `{id, url}`) using `UploadCreator`, owned by the requester (FR-033, contracts/portal-api.md)
- [X] T111 [US5] Create `app/controllers/support_desk_portal/pages_controller.rb` for the standalone shell and sign-in page, using the plugin layout and client bundle from the Phase 2 spike. Shell and sign-in are cacheable for 60 seconds. Ticket JSON is not (research R11)
- [X] T112 [US5] Apply the Phase 2 spike result to the request tracker and anonymous cache middleware so portal paths are excluded from forum activity counts (research R11, SC-008)
- [X] T113 [US5] Create the portal client bundle under `assets/javascripts/portal/`. It renders every screen from the JSON, and `cooked` is only rendered through the sanitized path with no `innerHTML` and no `@html` on user content (CLAUDE.md, XSS)
- [X] T114 [US5] Add the portal strings to `config/locales/client.en.yml`, including the generic sign-in response text ("If this address has support requests, a sign-in link is on its way."), in sentence case

**Checkpoint**: User Story 5 is independently testable. The portal works without a forum account, sign-in responses are identical, and no internal note is reachable.

---

## Phase 8: User Story 6 - Colleagues are added by copy and sent the conversation so far (Priority: P2)

**Goal**: Addresses copied on a requester or participant email become participants. Each gets one "You've been added" email with the public conversation so far and a sign-in link. A requester or agent can remove a participant.

**Independent Test**: As a requester, reply and copy a new address. That address becomes a participant, gets exactly one "You've been added" email with earlier public replies, and can open the ticket in the portal. Remove it and verify it no longer gets ticket emails.

**Spec / contract**: spec US6 (acceptance 1–6), FR-014–FR-016, FR-015 content rule; contracts/desk-api.md participant endpoints; E18–E20.

### Tests for User Story 6 ⚠️ (write first)

- [X] T115 [P] [US6] Write `plugins/discourse-support-desk/spec/integration/participants_spec.rb` for E18, E19 and E20, plus: a requester, participant or agent is not added again, a duplicate in From and CC counts once, and a removed participant is re-added by clearing `Participant.removed_at` rather than inserting a row (data-model.md `Participant`)
- [X] T116 [P] [US6] Write `plugins/discourse-support-desk/spec/mailers/support_desk_mailer_added_spec.rb`: the "You've been added" email has public replies only, oldest first, attachments as links, and a sign-in link, and it contains no internal note (FR-015, SC-005)

### Implementation for User Story 6

- [X] T117 [US6] Create `app/services/support_desk/tickets/add_participant.rb` (`Service::Base`). It skips desk addresses, site reply addresses, the requester, existing participants and agents or leads (FR-014). It uses `Participant.added_via` (`copy`, `sender`, `agent`, `portal`) and `added_by_user_id` (null for system-added). It applies the per-email cap from `maximum_staged_users_per_email` and adds only up to the cap (E20, FR-014)
- [X] T118 [US6] Parse `To` and `CC` on requester and participant emails in `lib/support_desk/inbound_router.rb` and call `add_participant.rb` after the post is created. Agent emails do not add participants (spec Assumptions)
- [X] T119 [US6] Create `app/services/support_desk/tickets/remove_participant.rb`: sets `Participant.removed_at`, writes `participant_removed` with the actor, and revokes portal access for that ticket (FR-016)
- [X] T120 [US6] Create `app/jobs/regular/support_desk_add_participant_email.rb` that sends the "You've been added" email once per new participant, through `SupportDeskMailer` (FR-015)
- [X] T121 [US6] Add the participant endpoints to `tickets_controller.rb` and `config/routes.rb`: `POST /support-desk/tickets/:id/participants` (201, `added_via` agent) and `DELETE /support-desk/tickets/:id/participants/:user_id` (204) (contracts/desk-api.md)
- [X] T122 [US6] Add `DELETE /support/:desk_slug/api/tickets/:reference/participants/:user_id` for requesters, which `contracts/portal-api.md` does not define. FR-016 requires it, so update `contracts/portal-api.md` in the same change. Record the gap in the plugin README
- [X] T123 [US6] Add the participant UI to the ticket sidebar in `ticket-sidebar.gjs` (list, add, remove for agents and leads) with `d-*` primitives

**Checkpoint**: User Story 6 is independently testable. E18–E20 pass and removal stops email and portal access.

---

## Phase 9: User Story 7 - Large files arrive on the ticket (Priority: P2)

**Goal**: Links to trusted file hosts in requester or participant emails are downloaded (up to 250 MB), attached to the reply, and the original link kept. Failures leave an agent-only note and retry twice. Redirects to private addresses are refused.

**Independent Test**: Send a requester email with a link to a shipped trusted host and a link to a lead-added internal host. Both files attach, the links stay in the text, and an untrusted link is not fetched.

**Spec / contract**: spec US7 (acceptance 1–7), FR-027–FR-033, SC-010, SC-012; contracts/desk-api.md trusted hosts; research R0.2, R9.

### Tests for User Story 7 ⚠️ (write first)

- [X] T124 [P] [US7] Write `plugins/discourse-support-desk/spec/lib/final_destination/first_hop_exemption_spec.rb` in core specs: the exemption applies to the first hop only for that call, does not change `allowed_internal_hosts`, and redirect hops are still validated (research R0.2)
- [X] T125 [P] [US7] Write `plugins/discourse-support-desk/spec/jobs/regular/support_desk_fetch_linked_file_spec.rb`: a shipped host attaches; a lead-added host on a private address attaches; an untrusted host is not fetched; a file over 250 MB is refused with a note; an HTML login page is refused as a failed download; an interrupted download is discarded; retries run at 5 and 30 minutes; a redirect to a private address is refused even from a trusted first host (FR-027–FR-032, SC-012)
- [X] T126 [P] [US7] Write `plugins/discourse-support-desk/spec/requests/support_desk/trusted_hosts_spec.rb`: a lead can add (201) and remove (204) a host, a duplicate is 422, shipped hosts cannot be deleted, and an agent gets 403 (contracts/desk-api.md)

### Implementation for User Story 7

- [X] T127 [US7] Core change: add a per-request first-hop exemption to `lib/final_destination/` (`http.rb`, `ssrf_detector.rb` and/or `final_destination.rb`). The exemption is passed per call, applies only to the first hop's host, and leaves redirect hops checked. Do not write lead hosts into `allowed_internal_hosts` (research R0.2). Flag for security review before merge. Describe the mechanism in comments, not the plugin (CLAUDE.md, Comments)
- [X] T128 [US7] Create `lib/support_desk/linked_files.rb` to extract links from requester and participant emails. It matches host against `lib/support_desk/trusted_hosts.rb` plus the desk's `Trusted file host.host` rows (FR-028, FR-029) and creates `Linked file` rows with `status` `pending` (`Linked file.status`)
- [X] T129 [US7] Create `app/jobs/regular/support_desk_fetch_linked_file.rb`. It downloads through `FinalDestination::HTTP` with the first-hop exemption only when the host row has `Trusted file host.allow_private` set. Every redirect hop is checked with `FinalDestination.new(url).validate_uri` (CLAUDE.md, SSRF). It streams to a temporary file, caps at 250 MB, and checks content type and magic bytes. Attempts are capped at 3 (`Linked file.attempts`). Retries use `enqueue_in` at 5 and 30 minutes (FR-031, research R9)
- [X] T130 [US7] On success, create the upload with `UploadCreator` owned by the email's sender (FR-033) and attach it to the reply, keeping the original link in the post text. Set `Linked file.status` to `attached` and `upload_id`
- [X] T131 [US7] On failure, set `Linked file.status` to `failed` or `refused` with `failure_reason`, write `file_failed`, and add an agent-only note with the link and reason (FR-031, spec edge cases)
- [X] T132 [US7] Create `app/controllers/support_desk/trusted_hosts_controller.rb` with lead-only `POST /support-desk/desks/:id/trusted-hosts` (201, 422 on duplicate, `Trusted file host.host` lowercased) and `DELETE /support-desk/desks/:id/trusted-hosts/:host_id` (204, shipped hosts are not rows)
- [X] T133 [US7] Confirm the portal ticket JSON lists attached linked files with the reply (FR-033, US7 acceptance 7) and add a request spec for it in `spec/requests/support_desk_portal/tickets_spec.rb`

**Checkpoint**: User Story 7 is independently testable. Trusted hosts attach, untrusted hosts are never fetched, and private redirect targets are refused.

---

## Phase 10: User Story 8 - Customers get the solved email, a transcript and a rating (Priority: P3)

**Goal**: A solved ticket sends the requester and participants a solved email with a customer transcript PDF (no internal notes) and a rating link. A reply within 14 days reopens the ticket. Later replies open a linked new ticket. Solved tickets auto-close.

**Independent Test**: Solve a ticket with public replies and an internal note. The solved email goes to the requester and participants, the transcript has no note, and Good is recorded. Reply within 14 days and the ticket reopens. Reply after 14 days and a linked ticket is created.

**Spec / contract**: spec US8 (acceptance 1–6), FR-041–FR-046, SC-011; contracts/portal-api.md Rating; research R12, R13; data-model.md customer rating token.

### Tests for User Story 8 ⚠️ (write first)

- [X] T134 [P] [US8] Write `plugins/discourse-support-desk/spec/mailers/support_desk_mailer_solved_spec.rb`: subject `[REF]`, sent to requester and each participant, transcript named `[REF]-transcript.pdf` with no internal note (FR-041, FR-042, US8 acceptance 2). If the transcript exceeds the attachment limit, the email links to it instead (research R13)
- [X] T135 [P] [US8] Write `plugins/discourse-support-desk/spec/requests/support_desk_portal/ratings_spec.rb`: GET renders the landing page and records nothing. POST records `Ticket.rating` (`good`/`bad`), `rating_comment` and `rated_at`. A second POST replaces the first. An invalid or expired token returns 404 (FR-044, research R12, CLAUDE.md POST rule)
- [X] T136 [P] [US8] Write `plugins/discourse-support-desk/spec/services/support_desk/tickets/reopen_spec.rb`: a reply within 14 days sets status open and clears `auto_close_at` (`Ticket.auto_close_at`), a reply after 14 days creates a new ticket with `Ticket.linked_ticket_id`, and a reply to a closed ticket also creates a linked ticket (FR-045, spec edge cases)
- [X] T137 [P] [US8] Write `plugins/discourse-support-desk/spec/jobs/scheduled/support_desk_auto_close_spec.rb`: a solved ticket past `Ticket.auto_close_at` becomes closed with an `auto_closed` event and actor `system`. A reopened ticket is not closed (FR-046)

### Implementation for User Story 8

- [X] T138 [US8] Create `app/jobs/regular/support_desk_send_solved_email.rb` and the `solved` method in `support_desk_mailer.rb`. It sends to the requester and each participant, with `[REF]` in the subject and the customer transcript (from `transcript_pdf.rb` with notes excluded). It attaches the PDF when the total fits `email_total_attachment_size_limit_kb`, accounting for other attachments, and otherwise links to it (research R13)
- [X] T139 [US8] Create `lib/support_desk/rating_token.rb` using `ActiveSupport::MessageVerifier` with purpose `support_desk_rating`. The token binds ticket and requester and expires with the 14-day reopen window (data-model.md customer rating token)
- [X] T140 [US8] Create `app/controllers/support_desk_portal/ratings_controller.rb`: GET `/support/:desk_slug/rate/:token` renders Good and Bad buttons with an optional comment and records nothing. POST records `Ticket.rating`, `Ticket.rating_comment`, `Ticket.rated_at` and writes `rated` (FR-044, contracts/portal-api.md)
- [X] T141 [US8] Create `app/services/support_desk/tickets/reopen.rb`. It handles a requester reply on a solved ticket within 14 days by setting status `open`, clearing `Ticket.auto_close_at`, and writing `reopened` (FR-045). Wire it into the inbound router (`inbound_router.rb`) and the portal reply service
- [X] T142 [US8] Create the linked-ticket path for replies after 14 days or on a closed ticket. It calls `tickets/open.rb` with `Ticket.linked_ticket_id` set to the old ticket (FR-045, data-model.md `Ticket.linked_ticket_id`)
- [X] T143 [US8] Create `app/jobs/scheduled/auto_close.rb` (class `Jobs::SupportDeskAutoClose`) with `every 10.minutes`. It finds solved tickets with `Ticket.auto_close_at` in the past, using the partial index, in batches with `find_each`. It sets status `closed` and writes `auto_closed` with actor `system` (FR-046, research R8)
- [ ] T144 [US8] Show the rating and the per-ticket rating to agents who can see the ticket in `ticket-sidebar.gjs`. Show per-agent CSAT totals to leads and site admins only (spec Assumptions)
- [X] T145 [US8] Add the solved email, rating and reopen strings to `config/locales/server.en.yml` and `client.en.yml`, in sentence case

**Checkpoint**: User Story 8 is independently testable. Solved email, transcript, rating, reopen and auto-close all work, and no note is in the customer copy.

---

## Phase 11: User Story 9 - Admins and leads set up and maintain the desk (Priority: P3)

**Goal**: A site admin creates a desk from a group with an incoming address and sets its groups and prefix. Leads change settings and convert existing group conversations in bulk.

**Independent Test**: As an admin, create a desk and check its prefix. As a lead, change trusted hosts and auto-close days. As a lead, convert three conversations and confirm they get `SD-1`, `SD-2`, `SD-3` in creation order.

**Spec / contract**: spec US9 (acceptance 1–6), FR-001, FR-004, FR-048–FR-050; contracts/desk-api.md Desks and convert.

### Tests for User Story 9 ⚠️ (write first)

- [X] T146 [P] [US9] Write `plugins/discourse-support-desk/spec/requests/support_desk/desks_spec.rb`: create returns 201 and a staff log entry. A group without an incoming address returns 422 with the message in contracts/desk-api.md. A non-alphanumeric or over-12 `prefix` returns 422 (`Desk.prefix`). Changing `prefix` after any ticket exists returns 422 (`Desk.prefix`)
- [X] T147 [P] [US9] Write `plugins/discourse-support-desk/spec/requests/support_desk/desk_permissions_spec.rb`: an agent cannot change settings (FR-048, US9 acceptance 5). A lead can change `portal_title`, `auto_close_days` (min 1, `Desk.auto_close_days`) and `sla_policy`. Only a site admin can change `agent_group_id` or `lead_group_id`, and each such change writes a staff log entry (FR-049, FR-050)
- [X] T148 [P] [US9] Write `plugins/discourse-support-desk/spec/jobs/regular/support_desk_convert_conversations_spec.rb`: conversion gives references in creation order, skips conversations already converted, and returns 202 with `{job, count}` (FR-004, contracts/desk-api.md)
- [X] T149 [P] [US9] Write `plugins/discourse-support-desk/spec/jobs/regular/support_desk_apply_settings_change_events_spec.rb`: a desk settings change writes one `settings_changed` event per ticket, in batches (FR-051, contracts/desk-api.md note)

### Implementation for User Story 9

- [X] T150 [US9] Create `app/controllers/support_desk/desks_controller.rb`: GET list of readable desks (200), POST create for site admins (201, using `desks/create.rb`), and PATCH update for leads and site admins (contracts/desk-api.md)
- [X] T151 [US9] Create `app/services/support_desk/desks/update.rb` (`Service::Base`). It refuses a prefix change once any `Ticket` exists for the desk (`Desk.prefix`). It refuses `agent_group_id`/`lead_group_id` changes unless a site admin makes them, and writes a staff log entry for group changes (FR-049, FR-050). Other changes write the staff log and enqueue the settings-change fan-out
- [X] T152 [US9] Create `app/jobs/regular/support_desk_apply_settings_change_events.rb`. It writes a `settings_changed` event per ticket in `find_each` batches (FR-051, CLAUDE.md, Database)
- [X] T153 [US9] Create `app/services/support_desk/desks/convert_conversations.rb` and `app/jobs/regular/support_desk_convert_conversations.rb`. They convert existing group-inbox conversations in creation order, skip already converted ones, allocate references under the desk lock, and write `converted` events (FR-004, research R3, R4)
- [X] T154 [US9] Add `POST /support-desk/desks/:id/convert` (lead) to `desks_controller.rb`, returning 202 with `{job: "queued", count: n}` (contracts/desk-api.md)
- [X] T155 [US9] Create `app/serializers/support_desk/desk_serializer.rb` with the desk fields, and hide `created_by_id` from non-admins
- [X] T156 [US9] Create the desk admin page `assets/javascripts/admin/components/support-desk/desk-form.gjs` with FormKit for create and settings, using the group picker and the admin page patterns in `.skills/discourse-admin-ui`, and add the admin route
- [X] T157 [US9] Add desk admin and convert strings to `config/locales/client.en.yml` and `server.en.yml`, in sentence case

**Checkpoint**: User Story 9 is independently testable. Admin create, lead settings, convert and staff log all work.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story checks, review gates and the release-day checks.

- [ ] T158 [P] Run the full quickstart validation in `specs/001-support-desk/quickstart.md` sections 1–10 on a test site, and record the results in the plugin README
- [ ] T159 [P] Run the email acceptance suite E1–E20 end to end and confirm each case matches contracts/email-commands.md
- [ ] T160 [P] Re-run the internal-note read path spec from the Phase 2 spike and confirm every path is green. Confirm no note is reachable through the portal, email or customer transcript (FR-018, SC-005)
- [ ] T161 [P] Check SC-007: compare portal sign-in responses for a known and an unknown address across status, body, headers and timing
- [ ] T162 [P] Review every ticket and participant query for N+1 with `includes`/`preload`, and confirm the SLA and auto-close scans use the partial indexes (CLAUDE.md, Database; data-model.md indexes), with `explain` output recorded in the README
- [X] T163 [P] Add the release-day load script `plugins/discourse-support-desk/script/portal_burst.rb` for SC-003 (1,400 portal loads in 20 minutes with concurrent inbound email). Run it on staging, not a developer machine (quickstart §10)
- [ ] T164 Security review gate before merge: the core `FinalDestination` change (research R0.2), the command authentication gate (research R2), the sign-in enumeration equality (SC-007), the token digests and cookies, and the SSRF redirect handling (SC-012). Record the reviewer decisions in the plugin README
- [ ] T165 Confirm the feature is off by default and that non-desk groups behave as before with the setting on (FR-005, FR-053), with a regression run of the existing group inbox specs
- [ ] T166 Run `bin/lint --fix` on the changed files (CLAUDE.md) and the RSpec and QUnit suites: `bin/rspec plugins/discourse-support-desk/spec` and `bin/qunit plugins/discourse-support-desk/test/javascripts`
- [X] T167 Finish `plugins/discourse-support-desk/README.md` with the Decisions section: spike results, the contract gaps resolved, and open product items

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. Spikes in Phase 2 block the stories that depend on them: visibility spike blocks US2 and US3; portal client spike and middleware spike block US5; the `prawn` spike blocks US8 (transcript)
- **User Stories (Phase 3+)**: Depend on Foundational. Priorities:
  - **US1 (P1)**: starts after Foundational. No story dependency. MVP
  - **US2 (P1)**: starts after Foundational, uses the tickets created by US1 in its tests. Can run in parallel with US1 after Foundational
  - **US3 (P1)**: depends on US2 services (`reply.rb`, `note.rb`, `change_status.rb`) and US1 routing
  - **US4 (P2)**: depends on US2 and US3 (the `#macro` command is dispatched from the parser)
  - **US5 (P2)**: depends on US1 (tickets exist) and US2 (`tickets/solve.rb`). Independent of US3 and US4
  - **US6 (P2)**: depends on US1 routing and US5 for portal access revocation tests
  - **US7 (P2)**: depends on US1 routing and the Foundational `Trusted file host` model
  - **US8 (P3)**: depends on US2 (`solve.rb`), US5 (portal reply and rating landing page) and US7 (attachments in the solved email)
  - **US9 (P3)**: depends on Foundational `desks/create.rb`. Its convert job uses US1's `tickets/open.rb`
- **Polish (Final Phase)**: depends on all desired user stories

### User Story Dependencies

- Stories are independently testable once their listed dependencies are complete. Each story has a checkpoint.
- A story-to-story dependency is a shared service, not a shared table. Each story owns its tests.

### Within Each User Story

- Tests are written first and must fail before implementation (quickstart §3)
- Models and migrations before services
- Services before controllers
- Controllers before UI
- Story checkpoint before the next priority

### Parallel Opportunities

- Setup tasks marked [P] (`about.json`, `settings.yml`, `routes.rb`, locales) can run in parallel
- All Phase 2 migrations marked [P] can run in parallel. All Phase 2 models marked [P] can run in parallel after their migrations
- Test tasks marked [P] within a story can run in parallel
- Once Foundational is done, US1 and US2 can proceed in parallel, then US3 and US5, and US6, US7 can run in parallel after US1
- Different stories can be taken by different people once Foundational is complete

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together (write first, confirm they fail):
Task: "reference_spec.rb: parse SD-1042, SD 1042, [SD-1042] case-insensitively"
Task: "inbound_routing_spec.rb: scenarios E1–E9"
Task: "email_receiver_extension_spec.rb: non-desk groups unchanged"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (spikes, schema, models, visibility, desk create). Critical gate
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: E1–E9 pass, and a reply without threading headers joins its ticket
5. Demo on a test desk if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1 (MVP): tickets from email
3. US2 + US3: agents work in Discourse and by email. Both P1 and needed for a usable beta
4. US4 + US5 + US6: macros, portal and participants (P2)
5. US7: large files (P2)
6. US8 + US9: solve, transcript, rating and admin setup (P3)
7. Polish: release checks and review gates

### Parallel Team Strategy

With multiple developers, after Foundational:

- Developer A: US1, then US3
- Developer B: US2, then US4
- Developer C: US5, then US8 (portal and rating)
- Developer D: US6, US7, then US9

---

## Notes

- [P] tasks = different files, no dependency on an incomplete task
- [Story] label maps each task to its user story for traceability
- Every task names its file path under `plugins/discourse-support-desk/` unless it is a core file, which the task names in full
- Constrained fields cited from data-model.md: `Desk.group_id`, `Desk.prefix`, `Desk.next_number`, `Desk.auto_close_days`, `Desk.created_by_id`, `Ticket.number`, `Ticket.status`, `Ticket.priority`, `Ticket.solved_at`, `Ticket.auto_close_at`, `Ticket.status_changed_at`, `Ticket.linked_ticket_id`, `Ticket.rating`, `Ticket.rating_comment`, `Ticket.rated_at`, `Participant.added_via`, `Participant.removed_at`, `Ticket event.kind`, `Macro.name`, `Macro.actions`, `SLA rule.status`, `SLA rule.days`, `SLA rule.macro_id`, `SLA rule.needs_attention`, `Trusted file host.host`, `Trusted file host.allow_private`, `Linked file.status`, `Linked file.attempts`, `Portal sign-in link.token_digest`, `Portal sign-in link.expires_at`, `Portal session.token_digest`, `Portal session.expires_at`

### Decisions made without a reviewer (record these in the plugin README)

1. **Tests are included** because the plan requires RSpec and QUnit suites, E1–E20 as the acceptance suite, and a failing test per read path (plan Risk 1). They are not in the spec's requirements.
2. **`ActionSchema` and `Placeholders` live in `lib/support_desk/macros/`**, not `app/services/`, because CLAUDE.md reserves `app/services` for `Service::Base` classes. This departs from plan §Source Code.
3. **Auto-acknowledgement email** (US1 acceptance 1) is added to the mailer. The plan's mailer list does not include it.
4. **Portal participant removal route** is added (FR-016). `contracts/portal-api.md` does not define it, so the contract must be updated in the same change.
5. **Rating uses POST** for recording, with a GET landing page, per CLAUDE.md and research R12. The spec's "one-click" wording is a product question, not a blocker.
6. **Command processing requires `ensure_authenticated!`** (research R2). The reviewer confirms this in the security gate.
7. **Core changes are limited to the one in `lib/final_destination/`** (research R0.2). If the middleware spike (Phase 2) needs a core change, implementation stops for user review instead.

### Open product items (not blocking the tasks)

- Customer transcript omits internal notes (spec Assumptions). Product to confirm before beta
- Rating interaction is two clicks from the inbox (research R12). Product to confirm against the spec's "one-click" wording
- Ticket prefix is immutable after the first ticket (spec Assumptions, PRD open question 1)

---

## Completion Summary

- **Total tasks**: 167 (Setup 5, Foundational 31, US1 13, US2 18, US3 11, US4 18, US5 18, US6 9, US7 10, US8 12, US9 12, Polish 10)
- **Format**: every task is a checkbox with a sequential ID, a `[P]` marker where parallel, a `[US#]` label in story phases only, and a file path

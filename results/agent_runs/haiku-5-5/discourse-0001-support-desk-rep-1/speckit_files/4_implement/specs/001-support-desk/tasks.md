---

description: "Task list for Support Desk"

---

# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Not generated. The spec does not explicitly request tests and no TDD approach was requested. The test strategy in research.md R19 and the automated checks in quickstart.md still apply if tests are requested later. Each story's independent test criteria are listed below for manual or later automated verification.

**Organization**: Tasks are grouped by user story (spec.md order, priorities P1 → P3) so each story can be implemented, verified and delivered independently after the Foundational phase.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1–US9)
- Paths are relative to the repository root. Plugin code lives under `plugins/discourse-support-desk/`.
- `data-model.md` citations use `Entity.field`. Each constrained field is cited in at least one implementing task.

## Path Conventions

- Plugin root: `plugins/discourse-support-desk/`
- Models: `plugins/discourse-support-desk/app/models/support_desk/`
- Services: `plugins/discourse-support-desk/app/services/support_desk/`
- Controllers: `plugins/discourse-support-desk/app/controllers/support_desk/`
- Lib: `plugins/discourse-support-desk/lib/support_desk/`
- Jobs: `plugins/discourse-support-desk/app/jobs/`
- Agent UI: `plugins/discourse-support-desk/assets/javascripts/discourse/`
- Core seams (two files only): `lib/email/receiver.rb`, `lib/final_destination.rb`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton and the off-by-default gate. Nothing else may run until these exist.

- [X] T001 Create the plugin skeleton `plugins/discourse-support-desk/about.json` and `plugins/discourse-support-desk/plugin.rb`. In `plugin.rb`, declare `enabled_site_setting :support_desk_enabled`, `register_asset` entries and SVG icon registrations, per the Source Code section of plan.md. Every later hook and route in this plugin must be inert when the setting is off (FR-067, FR-068).
- [ ] T002 Declare the `prawn` gem for the plugin in `plugins/discourse-support-desk/plugin.rb` and update the lockfile with the repository's bundler workflow (`bundle`, not `bundle exec`). Record the licence check in the PR description. Research R13 lists this as a review item, so it must not be merged silently.
- [X] T003 [P] Create `plugins/discourse-support-desk/config/settings.yml` with `support_desk_enabled`, default `false`, exposed to the client (FR-067). Follow `.skills/discourse-site-settings`.
- [X] T004 [P] Create `plugins/discourse-support-desk/config/locales/server.en.yml` and `plugins/discourse-support-desk/config/locales/client.en.yml` with empty top-level keys for the feature. Strings must be sentence case and use placeholders, not split strings (CLAUDE.md).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the core receiver seam, desk creation and the Guardian base. Every user story depends on these. No user story work may begin until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Migrations (follow `.skills/discourse-migration`; explicit defaults on every column)

- [X] T005 Create the migration `plugins/discourse-support-desk/db/migrate/<timestamp>_create_support_desk_desks.rb` for `support_desk_desks` as defined in `specs/001-support-desk/data-model.md` `Desk`. Cite `Desk.group_id` (not null, unique, one desk per group, FR-002), `Desk.agent_group_id` and `Desk.lead_group_id` (not null), `Desk.ticket_prefix` (string(12), not null, default `SD`), `Desk.next_reference_number` (integer, not null, default 1), `Desk.first_response_target_minutes` (integer, not null, default 240), `Desk.resolution_target_minutes` (integer, nullable), `Desk.portal_title`, `Desk.portal_logo_upload_id` (nullable), `Desk.trusted_file_hosts` (array, not null), `Desk.auto_close_after_days` (integer, not null, default 14), `Desk.reopen_window_days` (integer, not null, default 14), `Desk.created_by_id`, and `archived_at` (from the Desk State section). Note: data-model.md says `first_response_target_minutes` is not null yet describes null as "no target". The column definition is canonical, so use not null and resolve the conflict with the spec owner (see Notes).
- [X] T006 Create the migration for `support_desk_tickets` after T005. Cite `Ticket.topic_id` (not null, unique), `Ticket.desk_id` (foreign key), `Ticket.reference_number` (not null, unique with `desk_id`, FR-003), `Ticket.status` (integer enum, not null, default `new`), `Ticket.priority` (integer enum, not null, default `normal`), `Ticket.assignee_id` (nullable, partial index where not null), `Ticket.requester_user_id` (not null), `Ticket.response_due_at`, `Ticket.first_response_at`, `Ticket.solved_at`, `Ticket.closed_at`, `Ticket.rating`, `Ticket.rating_comment`, `Ticket.rated_at`, and `Ticket.linked_ticket_id` (nullable self foreign key). Add the indexes from data-model.md: `(desk_id, status, updated_at)` and `(desk_id, status, solved_at)`.
- [X] T007 Create the migration for `support_desk_participants` after T006. Cite `Participant.added_via` (integer enum, not null), `Participant.added_by_id`, `Participant.added_at` (not null), `Participant.removed_at`, `Participant.removed_by_id`, and `Participant.removal_recorded` (boolean). Add the partial unique index on `(ticket_id, user_id)` where `removed_at` is null (data-model.md `Participant` validation rules).
- [X] T008 Create the migration for `support_desk_ticket_events` after T006. Cite `Ticket event.actor_kind` (integer enum, not null), `Ticket event.actor_user_id` (nullable), `Ticket event.kind` (string, not null), `Ticket event.details` (jsonb, not null, default `{}`), `Ticket event.visibility` (integer enum, not null, default `agents_only`), and `Ticket event.created_at`. Add the index `(ticket_id, created_at)`.
- [X] T009 Create the migration for `support_desk_macros` and `support_desk_sla_rules` after T005. For macros, cite `Macro.name` (not null, unique within desk), `Macro.reply_text` (nullable), `Macro.actions` (jsonb, not null, default `[]`), `Macro.last_edited_by_id` (not null), `Macro.last_edited_at` (not null), and `Macro.deleted_at` (nullable). For SLA rules, cite `SLA rule.macro_id`, `SLA rule.status` (integer enum, not null), `SLA rule.after_minutes` (integer, not null), `SLA rule.enabled` (boolean, not null, default true), and `SLA rule.last_run_at` (nullable).
- [X] T010 Create the migration for `support_desk_portal_links`, `support_desk_portal_sessions` and `support_desk_linked_files`, all after T005 and T006. For portal links, cite `Portal sign-in link.token_digest` (not null, unique, SHA-256), `Portal sign-in link.email` (normalised lowercase), `Portal sign-in link.expires_at` (not null), and `Portal sign-in link.used_at` (nullable). For portal sessions, cite `Portal session.token_digest` (not null, unique), `Portal session.expires_at` (not null), `Portal session.revoked_at` (nullable), and `Portal session.email`. For linked files, cite `Linked file.status` (integer enum, not null), `Linked file.attempts` (integer, not null, default 0), `Linked file.url`, `Linked file.post_id`, `Linked file.upload_id` (nullable), and `Linked file.last_error`.

### Models (each model cites its own constrained fields; these may run in parallel once their migration exists)

- [X] T011 [P] Create `plugins/discourse-support-desk/app/models/support_desk/desk.rb`. Enforce `Desk.group_id` must have an incoming email address (FR-001). Require `Desk.agent_group_id` and `Desk.lead_group_id`. Lock `Desk.ticket_prefix` once any ticket exists (FR-001, Assumptions open question 1). Validate `Desk.trusted_file_hosts` entries as lowercase hostnames with no scheme or path. Add desk membership predicates `agent?(user)`, `lead?(user)` and `member?(user)` for use by Guardian and services.
- [X] T012 [P] Create `plugins/discourse-support-desk/app/models/support_desk/ticket.rb`. Declare the `Ticket.status` enum (`new`, `open`, `pending`, `on_hold`, `solved`, `closed`) and `Ticket.priority` enum (`low`, `normal`, `high`, `urgent`) as in data-model.md. Declare `Ticket.rating` enum (`good`, `bad`). Associate the topic, desk, requester, assignee, linked ticket, participants, events and linked files. Add a helper that returns the display reference `"<prefix>-<number>"`.
- [X] T013 [P] Create `plugins/discourse-support-desk/app/models/support_desk/participant.rb`. Declare the `Participant.added_via` enum (`email_cc`, `email_from`, `agent`, `portal`). Scope active participants where `removed_at` is null. Validate that a requester is never a participant (data-model.md `Participant` validation rules).
- [X] T014 [P] Create `plugins/discourse-support-desk/app/models/support_desk/ticket_event.rb`. Declare the `Ticket event.actor_kind` enum (`person`, `system`) and `Ticket event.visibility` enum (`public`, `agents_only`, default `agents_only`). Validate `Ticket event.kind` against the kinds list in data-model.md. Add a class method `record!` that every service uses to write timeline entries (FR-008), so the actor and visibility rules live in one place.
- [X] T015 [P] Create `plugins/discourse-support-desk/app/models/support_desk/macro.rb`. Validate `Macro.name` as present and unique per desk among non-deleted macros. Scope to non-deleted rows through `Macro.deleted_at`. Belong to `Macro.last_edited_by_id`. Delegate `Macro.actions` validation to `SupportDesk::Macros::Validate` (T064).
- [X] T016 [P] Create `plugins/discourse-support-desk/app/models/support_desk/sla_rule.rb`. Belong to a desk and a macro. Declare `SLA rule.status` as the same status enum as `Ticket.status`. Scope to `SLA rule.enabled`.
- [X] T017 [P] Create `plugins/discourse-support-desk/app/models/support_desk/portal_link.rb`. Expose `Portal sign-in link.used_at`-aware scopes for usable links. A link is usable only when unused and before `Portal sign-in link.expires_at`. Store only `Portal sign-in link.token_digest`, never the raw token.
- [X] T018 [P] Create `plugins/discourse-support-desk/app/models/support_desk/portal_session.rb`. Expose a usable scope where `Portal session.revoked_at` is null and `Portal session.expires_at` is in the future. Store only `Portal session.token_digest`.
- [X] T019 [P] Create `plugins/discourse-support-desk/app/models/support_desk/linked_file.rb`. Declare the `Linked file.status` enum (`pending`, `attached`, `failed`, `gave_up`). Validate `Linked file.attempts` is at most 3 (initial attempt plus two retries, FR-041).

### Core seam and plugin wiring

- [X] T020 Add one generic, plugin-neutral hook call to `lib/email/receiver.rb`. Place it early in `process_internal`, after sender resolution and before group-inbox processing. The hook passes the receiver, the mail and the resolved user, and may claim the email. Implement it as a `DiscourseEvent` or `register_modifier` seam so core names no plugin (research R4). Core must not name this plugin in comments. Before merge, the core receiver owners must review this change (plan.md Dependencies). Do not touch the JSON:API Kit (CODEOWNERS).
- [X] T021 Create `plugins/discourse-support-desk/lib/support_desk/email/receiver_hook.rb` with the claim entry point. It returns "not claimed" for every group that is not a desk, so non-desk group behaviour is unchanged (FR-068). In `plugins/discourse-support-desk/plugin.rb`, register the hook from T020 behind `enabled_site_setting`.
- [X] T022 Create `plugins/discourse-support-desk/app/services/support_desk/desks/create.rb` as a `Service::Base` service with a contract. Restrict it to site admins (FR-064). Refuse a group without an incoming email address (FR-001) and refuse a group already used by a desk (FR-002). Require agent and lead groups. Default `Desk.ticket_prefix` to `SD`. Seed `Desk.trusted_file_hosts` with the FR-037 list (`drive.google.com`, `docs.google.com`, `dropbox.com`, `www.dropbox.com`, `dl.dropboxusercontent.com`, `1drv.ms`, `onedrive.live.com`, `we.tl`, `wetransfer.com`, `box.com`, `app.box.com`). Set `Desk.created_by_id`. Refuse a slug that collides with another desk (contract `portal-http.md`). Write a staff action log entry through `StaffActionLogger` (FR-001). Cite `Desk.group_id`, `Desk.agent_group_id`, `Desk.lead_group_id`, `Desk.ticket_prefix`, `Desk.trusted_file_hosts`.
- [X] T023 Create `plugins/discourse-support-desk/lib/support_desk/guardian_extension.rb` with desk-scoped predicates (`can_act_on_desk?`, `can_lead_desk?`, `can_administer_desks?`) for the Guardian. Register them in `plugins/discourse-support-desk/plugin.rb` with `add_to_class`. Every permission check in later phases uses these predicates or `user.guardian` (CLAUDE.md).

**Checkpoint**: Foundation ready. The plugin loads when the setting is off, migrations run, desks can be created by an admin, and the core seam claims nothing for non-desk groups. User story implementation can begin.

---

## Phase 3: User Story 1 - A customer email becomes a referenced ticket (Priority: P1) 🎯 MVP

**Goal**: An inbound email to a desk address opens one ticket with a sequential reference. Replies that carry the reference in the subject, or that continue the thread, join the same ticket.

**Independent Test**: Send a new email to a desk address. Confirm a ticket with the next reference exists in status New and priority Normal, and that the acknowledgement subject reads `[SD-1042] <original subject>`. Then send replies with (a) intact threading headers, (b) no headers but the reference in the subject, and (c) a different subject with the reference only in the body. Confirm (a) and (b) join the ticket and (c) opens a new one.

- [X] T024 [P] [US1] Create `plugins/discourse-support-desk/lib/support_desk/email/subject_reference.rb`. Match case-insensitively, with or without brackets, on the desk's prefix in the forms `SD-1042`, `SD 1042`, `[SD-1042]` and `sd 1042 - still broken` (FR-010). Return a reference only for the receiving desk's prefix, so `SD-9999` on a desk with no such ticket is returned as unmatched. Cite `Desk.ticket_prefix`.
- [X] T025 [P] [US1] Create `plugins/discourse-support-desk/app/services/support_desk/tickets/create_from_email.rb`. Allocate the reference inside the ticket-creation transaction with `UPDATE ... SET next_reference_number = next_reference_number + 1 RETURNING` on the desk row (research R3). Cite `Desk.next_reference_number` (never decremented) and `Ticket.reference_number` (unique with `Desk.id`). Create the group-inbox private-message topic through `PostCreator`, as the group inbox does today. Set the topic title to `[SD-1042] <subject>` so every outbound subject carries the reference (FR-004). Respect the site's maximum topic title length. Set `Ticket.status` to `new` and `Ticket.priority` to `normal` (FR-006). Set `Ticket.requester_user_id` to the sender (FR-009). Set `Ticket.response_due_at` from `Desk.first_response_target_minutes` (FR-059). Set `Ticket.topic_id`. Record a timeline entry through `Ticket event.record!`.
- [X] T026 [US1] Create `plugins/discourse-support-desk/app/services/support_desk/tickets/post_requester_reply.rb`. It posts a requester or participant reply as a public post under the sender's name through `PostCreator`. It is the single posting path for both the email route and the portal (FR-049). Cite `Ticket event.visibility` as `public` for the reply entry. Do not add a participant here. That is US6.
- [X] T027 [US1] Create `plugins/discourse-support-desk/app/services/support_desk/tickets/route_inbound.rb`. Order: (1) header match using `Email::Receiver.extract_reply_message_ids` (`In-Reply-To` and `References`, first 5 IDs), matched against `email_logs.message_id` and `incoming_emails.message_id` restricted to tickets of the receiving desk (research R5, FR-010). (2) Subject reference from T024, restricted to the receiving desk. (3) No match: create a new ticket through T025 (FR-013). When a header match and a subject match point to different tickets, the header match wins (FR-011). Routing must not depend on whether the group allows unknown sender replies (FR-012).
- [X] T028 [US1] Extend `plugins/discourse-support-desk/lib/support_desk/email/receiver_hook.rb` (from T021) so that inbound mail for a desk group is routed by T027. Resolve the sender with the group inbox's existing lookup. Create unknown senders as staged users through the receiver's `find_or_create_user` (FR-009). Post matched replies through T026. Do not change any group setting (FR-012).
- [X] T029 [US1] In `plugins/discourse-support-desk/lib/support_desk/email/receiver_hook.rb`, detect auto-replies and bounces using the existing auto-submitted and auto-reply markers and the existing bounce detection. Record an `auto_reply_recorded` timeline entry on the matched ticket, and do not change `Ticket.status` or `Ticket.response_due_at` (FR-014).

**Checkpoint**: User Story 1 is functional and testable independently. Email becomes a referenced ticket and routing works for header, subject and no-match cases.

---

## Phase 4: User Story 2 - Agents handle a ticket end-to-end in Discourse (Priority: P1)

**Goal**: An agent opens a ticket, replies to the requester, writes an internal note that only agents and leads see, changes status, priority and assignee, and exports the case as a PDF.

**Independent Test**: As an agent, open a ticket created by email. Post a reply, post an internal note, set status to Pending and assign to self, then export the transcript. Confirm the reply reaches the requester, the note reaches only agent and lead members, and the export contains both.

- [X] T030 [US2] Add desk-scoped whisper permissions in `plugins/discourse-support-desk/lib/support_desk/guardian_extension.rb` (extend T023). Via `add_to_class` on the topic guardian, let desk agents, leads and site admins create and see whispers on that desk's topics only (FR-024, FR-025). Do not change the site-wide `whispers_allowed_groups` setting. Guard the override with a desk check so it returns the core result for every other topic.
- [X] T031 [US2] Verify that core alerts and notification emails exclude whisper posts for desk topics (research R7, FR-026, SC-006). Read `PostAlerter` and `NotificationEmailer`. If core would leak a whisper to a requester or participant, add the exclusion from plugin code through an event and record the finding in the PR description.
- [X] T032 [P] [US2] Create `plugins/discourse-support-desk/app/services/support_desk/tickets/change_status.rb`. It handles status, priority and assignee changes as the acting user and applies them immediately (FR-005, FR-008). Cite `Ticket.status`, `Ticket.priority`, and `Ticket.assignee_id` (must be a desk agent or lead, FR-018). Record `status_changed`, `priority_changed` or `assignee_changed` with the actor. Ticket transitions follow data-model.md `Ticket` state: any agent action moves `new` to `open`. Solved transitions delegate to the solve service in T087 (US7).
- [X] T033 [P] [US2] Create `plugins/discourse-support-desk/app/services/support_desk/tickets/post_agent_reply.rb`. It posts a public reply as the agent through `PostCreator`. On the first public agent reply, set `Ticket.first_response_at`, which satisfies the response clock (FR-059). Internal notes and automated messages must not satisfy it. Move `Ticket.status` from `new` to `open`.
- [X] T034 [P] [US2] Create `plugins/discourse-support-desk/app/services/support_desk/tickets/add_internal_note.rb`. It writes a whisper post (`Post.types[:whisper]`) on the ticket topic (FR-026). It never counts as a public reply and never sets `Ticket.first_response_at` (FR-026, FR-059). Reuse this service from the API and macros (US5, Polish).
- [X] T035 [P] [US2] Create `plugins/discourse-support-desk/app/services/support_desk/transcripts/render.rb` using `prawn` (from T002). It builds one document with two audiences that share one layout (spec Assumptions, same-transcript conflict). The agent audience includes every public reply and internal note, each with author and timestamp, and lists attachments (FR-053, FR-054). The customer audience is built in US7 and omits internal notes. Escape all user text in the PDF (CLAUDE.md XSS rules).
- [X] T036 [US2] Create `plugins/discourse-support-desk/app/controllers/support_desk/agent_tickets_controller.rb` with `show`, `index` and the transcript export. Use `user.guardian` checks so only agents, leads and site admins can read tickets and export transcripts (FR-061, FR-062). Return the PDF from the export action with `send_data`.
- [X] T037 [US2] In `agent_tickets_controller.rb` (from T036), add state-change actions for status, priority and assignee (T032), public reply (T033) and internal note (T034). Use POST, PUT or DELETE for changes (CLAUDE.md). Return 200 with the updated ticket for updates and 201 for the created note (`contracts/api.md` response code rules).
- [X] T038 [US2] Register the agent routes in `plugins/discourse-support-desk/plugin.rb` with `Discourse::Application.routes.append`. Cover the ticket show, export, and the state-change endpoints from T036 and T037.
- [X] T039 [P] [US2] Create the ticket sidebar component `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/ticket-sidebar.gjs`. Show status, priority, assignee, response due time, requester, participants, tags and linked files (US2 scenario 5). Build it from ui-kit primitives (`d-*`) and FormKit where it has a form. Use no empty backing class for a template-only component (CLAUDE.md).
- [X] T040 [P] [US2] Create the timeline component `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/ticket-timeline.gjs`. Show ticket events with actor, kind and time. Show agent-only notes visibly distinct from public replies. Escape all output (`{{ }}`, never `{{{ }}}` or `innerHTML`).
- [X] T041 [P] [US2] Create the reply and internal-note composer `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/ticket-composer.gjs`. It submits the public reply and the internal note to the endpoints from T037. Use FormKit for the form (CLAUDE.md).
- [X] T042 [P] [US2] Create the export action in the agent ticket UI, a button that downloads the transcript from the export endpoint in T036. Use the ui-kit button primitive.
- [X] T043 [US2] Add the agent ticket route and the topic-page connector in `plugins/discourse-support-desk/assets/javascripts/discourse/` that shows the sidebar, timeline and composer for desk topics only (FR-068). Use the plugin outlet for topic pages, not a core template edit.
- [X] T044 [P] [US2] Create the stylesheet `plugins/discourse-support-desk/assets/stylesheets/support-desk-agent.scss` with BEM class names and a mobile variant (CLAUDE.md, `discourse-writing-html-css`).
- [X] T045 [P] [US2] Add the agent UI strings to `plugins/discourse-support-desk/config/locales/client.en.yml` (sentence case, placeholders).

**Checkpoint**: User Story 2 is functional and testable independently. An agent can handle a ticket end-to-end in Discourse.

---

## Phase 5: User Story 3 - Agents work tickets from their email client (Priority: P1)

**Goal**: An agent can reply to a ticket notification from a phone mail client. Command lines at the top of the email change the ticket, and the reply is posted as the agent.

**Independent Test**: From an agent's mail account, reply to a ticket notification with `#status solved` and `#priority urgent` on the first two lines, followed by reply text. Confirm the reply is posted under the agent's name, the status and priority change, the command lines are not in the posted text, and the sender is not a participant.

- [X] T046 [P] [US3] Create `plugins/discourse-support-desk/lib/support_desk/email/command_parser.rb`, a pure parser with no database access. It reads command lines only at the start of the email, one per line, before the reply text (FR-016, `contracts/email-commands.md`). It recognises `#note`, `#status pending|on-hold|solved`, `#priority low|normal|high|urgent`, `#assign @username`, `#assign me` and `#macro <macro name>`. It returns unknown `#word` lines separately so they can be reported (FR-017). It stops at the first non-command line, so quoted customer text is never parsed as a command (edge case). Map `on-hold` to `on_hold` and cite `Ticket.status`.
- [X] T047 [US3] Create `plugins/discourse-support-desk/app/services/support_desk/agent_email/apply_commands.rb`. Check that the sender is a member of the desk's agent or lead group (FR-015, FR-019). Apply `#status`, `#priority` and `#assign` as the sender through T032 (FR-018). `#assign` accepts only desk agents or leads (FR-018). Remove recognised command lines from the posted text (FR-017). For each unknown command, record an `unknown_command` timeline entry with `Ticket event.visibility` set to `agents_only`, so requesters never see it (FR-046).
- [X] T048 [US3] In `plugins/discourse-support-desk/lib/support_desk/email/receiver_hook.rb`, handle agent email. If the sender is an agent or lead: post the reply as the agent through T033 as a public reply, or as an internal note through T034 when the email starts with `#note` (store the whole email as the note). Do not add the agent as a participant (FR-015). Never start a linked-file download for an agent email (FR-036). If the sender is not an agent or lead, post command lines as ordinary text and change nothing (FR-019).

**Checkpoint**: User Story 3 is functional and testable independently. `#macro` is wired in US5 because it depends on the macro service.

---

## Phase 6: User Story 4 - Requesters see their tickets in a portal without a forum account (Priority: P2)

**Goal**: A customer who has only emailed the desk signs in with a one-time emailed link, sees their tickets, replies and marks tickets solved. No forum session is created and no forum active-user count changes.

**Independent Test**: Using an address that has a ticket, request a sign-in link on the portal start page, follow it, and confirm the ticket list shows the ticket. Open it, reply and mark it solved. Confirm the forum shows no signed-in state in the same browser, and that the link cannot be used a second time.

- [X] T049 [P] [US4] Create `plugins/discourse-support-desk/app/mailers/support_desk/support_desk_mailer.rb` with the `sign_in_link` method. Send through the desk group's outbound SMTP, falling back to the site default sender (research R11). Create the templates under `plugins/discourse-support-desk/app/views/support_desk/mailer/`. Use sentence-case translatable strings.
- [X] T050 [US4] Create `plugins/discourse-support-desk/app/services/support_desk/portal/request_link.rb`. Normalise the email to lowercase. Create a sign-in link only when the address has at least one ticket on this desk, counting requester and active participant roles (decision recorded in Notes). Generate a random raw token, store only its SHA-256 digest in `Portal sign-in link.token_digest`, set `Portal sign-in link.expires_at` to now plus 30 minutes, and leave `Portal sign-in link.used_at` null (FR-043, data-model.md Portal sign-in link). Return the same response whether or not the address has tickets (FR-042). Apply `RateLimiter` per IP and per address (contract `portal-http.md`, 429 with the uniform body). Send the email through T049 only when a link was created. Requesting a link must not invalidate an existing session (FR-043).
- [X] T051 [P] [US4] Create `plugins/discourse-support-desk/app/services/support_desk/portal/consume_link.rb`. Find the link by digest. Accept it only when `Portal sign-in link.used_at` is null and `Portal sign-in link.expires_at` is in the future (FR-043). On success, mark it used, create a `Portal session` with `Portal session.token_digest` and `Portal session.expires_at` set to now plus 30 days (FR-044), and set the cookie `support_desk_portal` as `HttpOnly`, `Secure`, `SameSite=Lax`, path `/support/{desk}` (contract `portal-http.md` Cookie). Never set or read the forum `_t` cookie (FR-044, FR-045). Invalid, used or expired links start no session and return the "request a new link" response.
- [X] T052 [P] [US4] Create `plugins/discourse-support-desk/app/services/support_desk/portal/sign_out.rb`. Set `Portal session.revoked_at` and clear the portal cookie (FR-051).
- [X] T053 [US4] Create `plugins/discourse-support-desk/app/services/support_desk/portal/resolve_session.rb`. It resolves the portal session from the cookie digest, rejects sessions where `Portal session.revoked_at` is set or `Portal session.expires_at` has passed, and returns the identity email. It allows a ticket only when the identity is the requester or an active participant, where active means `Participant.removed_at` is null (FR-046, data-model.md Portal session access rule). Portal users never see internal notes or other customers' tickets (FR-046).
- [X] T054 [US4] Create `plugins/discourse-support-desk/app/controllers/support_desk/portal_controller.rb` inheriting from `ActionController::Base`, not `ApplicationController`, so forum session loading, visit tracking and `current_user` are never used (research R11, FR-044). Implement the start page (GET, 200, shows portal title and logo), the sign-in request (POST, 200 with uniform body), link consumption (GET, 302 on success, 200 with "request a new link" otherwise), and sign-out (POST, 302). Return 404 for an unknown desk. Create the views under `plugins/discourse-support-desk/app/views/support_desk/portal/` with escaped output and no forum layout.
- [X] T055 [US4] Create `plugins/discourse-support-desk/app/controllers/support_desk/portal_tickets_controller.rb` inheriting from `ActionController::Base`. The list shows tickets where the identity is requester or participant, newest first, 30 per page, with `?page=N`, showing reference, subject, status and last update. Closed tickets are included (Assumptions, open question 3). The ticket page shows public replies and attachments, status and a reply box (FR-047, FR-048). Return 403 with no ticket content when there is no session or no ticket access (User Story 4 scenario 10). Redirect HTML requests to the start page. Set `Cache-Control: private` and a 60-second cache window (contract Caching, FR-070). Reply posts through T026 (FR-049).
- [X] T056 [US4] In `portal_tickets_controller.rb` (from T055), add the reply endpoint `POST /support/{desk}/tickets/{reference}/replies` returning 201, with the same identity check (FR-049). The reference lookup is case-insensitive (contract `portal-http.md`).
- [X] T057 [US4] Add JSON variants for every portal GET in `portal_controller.rb` and `portal_tickets_controller.rb`, with the same access rules and response shapes as `contracts/portal-http.md` (FR-050). Serve `tickets.json` and `tickets/{reference}.json`, where the ticket JSON includes `can_reply` and `can_mark_solved`.
- [X] T058 [US4] Create the portal layout `plugins/discourse-support-desk/app/views/layouts/support_desk_portal.html.erb` with no forum application shell (research R11). Add the portal stylesheet `plugins/discourse-support-desk/assets/stylesheets/support-desk-portal.scss` with BEM class names. Add the portal title and logo from `Desk.portal_title` and `Desk.portal_logo_upload_id`.
- [X] T059 [US4] Register the portal routes in `plugins/discourse-support-desk/plugin.rb` for `/support/:desk`, the sign-in endpoints, sign-out, the ticket list, ticket page and reply endpoint, each with its `.json` variant.

**Checkpoint**: User Story 4 is functional and testable independently. Portal visits create no forum session. Mark-as-solved is wired in US7 (T095).

---

## Phase 7: User Story 5 - Macros apply the same reply and actions from every path (Priority: P2)

**Goal**: A saved macro inserts a reply and performs actions. The same macro produces the same result from the composer, from `#macro`, from the API and from an SLA rule.

**Independent Test**: Create a macro that sets status Pending, adds tag `beta`, adds the requester to `beta-testers` and includes an internal note. Apply it once from the composer, once via `#macro`, once via the API and once via an SLA rule. Confirm each result is identical and that the timeline records each application.

- [X] T060 [P] [US5] Create `plugins/discourse-support-desk/app/services/support_desk/macros/validate.rb`. Validate `Macro.name` is present and unique per desk. Accept only the action types in data-model.md `Action types` (`set_status`, `set_priority`, `add_tags`, `assign`, `add_requester_to_group`, `add_internal_note`) and reject unknown ones (`Macro.actions`). For `assign` with target `named_agent`, reject at save time unless the user is a desk agent or lead, with a clear message (FR-018, User Story 5 scenario 8). For `add_requester_to_group`, the group must exist (FR-030).
- [X] T061 [P] [US5] Create `plugins/discourse-support-desk/app/services/support_desk/macros/apply.rb` as the single entry point for all four paths (FR-031, research R9). Run the actions in `Macro.actions` order with system authority, not the applying person's (FR-032). Render `Macro.reply_text` placeholders `{{requester.name}}`, `{{ticket.reference}}`, `{{agent.name}}` and `{{ticket.subject}}`, where a missing value renders as empty text (FR-028). Post the reply for the applying agent, or for `system` when there is no human actor. Route `set_status` through T032 (solved transitions go through US7). For `assign` with target `applying_agent` and no human actor, fall back to the desk's default assignee if one is configured, otherwise leave unassigned (Assumptions). data-model.md defines no column for the default assignee, so decide its storage with the spec owner (see Notes item 9). Until then, leave the ticket unassigned. For `add_requester_to_group`, use core's group membership path so history is recorded (FR-030). Use T034 for `add_internal_note`. Record each action as a `macro_applied` or `macro_action_failed` timeline entry. A failure does not undo earlier actions (FR-033). Cite `Macro.reply_text`. Do not wrap all actions in one transaction.
- [X] T062 [P] [US5] Create `plugins/discourse-support-desk/app/services/support_desk/macros/save.rb`. It creates or updates a macro through T060 and sets `Macro.last_edited_by_id` and `Macro.last_edited_at` on every save, so the library shows who last edited it and when (FR-029). Allow any agent or lead to create, edit and delete (FR-029).
- [X] T063 [P] [US5] Create `plugins/discourse-support-desk/app/services/support_desk/macros/delete.rb`. Soft-delete by setting `Macro.deleted_at` (data-model.md Macro rationale for audit). Disable every `SLA rule.enabled` that references the macro (FR-035). Return a warning listing the disabled rules so the deleting agent is told (FR-035, User Story 5 scenario 7). Record the deletion in the staff log where the actor is staff. This service is an addition to the plan's list, needed for FR-035.
- [X] T064 [US5] In `plugins/discourse-support-desk/lib/support_desk/email/command_parser.rb` consumers (T047), handle `#macro <name>` in `apply_commands.rb`. Look up the non-deleted macro by name in the desk library and apply it through T061 as the sending agent (FR-031, User Story 3 scenario 4). An unknown macro name is reported in an agent-only note, the same way as an unknown command (FR-017).
- [X] T065 [US5] Create `plugins/discourse-support-desk/app/controllers/support_desk/macros_controller.rb` for create (201), update (200 with the macro), delete (204) and list. Restrict to agents and leads through the Guardian predicates in T023 (FR-029, FR-062). Validate through T060 and save through T062.
- [X] T066 [US5] Create `plugins/discourse-support-desk/app/controllers/support_desk/api/tickets_controller.rb` with the macro apply endpoint `POST /support/api/{desk}/tickets/{reference}/macros/{macro_id}`. It returns the result shape in `contracts/api.md` (`applied`, `reply_posted`, per-action `result`). It uses the same service T061 as the other paths (FR-031, FR-066). Scope checks use `support_desk:write` (FR-065). The API scopes are registered in Polish (T110).
- [X] T067 [US5] Create the SLA rule job `plugins/discourse-support-desk/app/jobs/scheduled/support_desk/sla_rules.rb`, scheduled `every 10.minutes` (FR-034). For each enabled `SLA rule`, find tickets in `SLA rule.status` for at least `SLA rule.after_minutes`. Apply the macro through T061 as `system`. Use `SLA rule.last_run_at` so each rule fires at most once per ticket per status episode. A new status episode resets eligibility (data-model.md SLA rule Rule). Process tickets with `find_each` (CLAUDE.md batching).
- [X] T068 [US5] Create `plugins/discourse-support-desk/app/controllers/support_desk/sla_rules_controller.rb` for create, update, enable and delete. Reject a rule whose macro is deleted. Restrict to leads and admins (FR-062 scope for desk configuration).
- [X] T069 [P] [US5] Create the agent composer macro picker `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/macro-picker.gjs`. It applies a macro through the macro endpoint and shows any failed actions to the applying agent (FR-033). Build it from ui-kit primitives.
- [X] T070 [P] [US5] Create the macro library admin page under `plugins/discourse-support-desk/assets/javascripts/discourse/admin/` following `.skills/discourse-admin-ui`. Use FormKit for the actions editor. Use the standard group picker for the "add requester to group" action (FR-030). Display `Macro.last_edited_by_id` and `Macro.last_edited_at`. Warn before deleting a macro that has SLA rules (FR-035).
- [X] T071 [P] [US5] Create the SLA rule admin section in `plugins/discourse-support-desk/assets/javascripts/discourse/admin/`, using `.skills/discourse-admin-ui` and FormKit, for `SLA rule.status`, `SLA rule.after_minutes`, `SLA rule.macro_id` and `SLA rule.enabled`.
- [X] T072 [US5] Register the macro, SLA rule and API routes in `plugins/discourse-support-desk/plugin.rb`.

**Checkpoint**: User Story 5 is functional and testable independently. The same macro runs through all four paths.

---

## Phase 8: User Story 6 - Colleagues join the conversation without an agent's help (Priority: P2)

**Goal**: A customer who CCs a colleague adds that person as a participant. The new participant gets one welcome email with the conversation so far and a portal sign-in link. Removal stops emails and portal access.

**Independent Test**: From a requester's account, reply with a CC to a new address. Confirm it becomes a participant, receives one welcome email with the prior public replies, and can sign in to the portal to see the ticket. Remove them and confirm they stop receiving emails and lose portal access.

- [X] T073 [P] [US6] Create `plugins/discourse-support-desk/app/services/support_desk/participants/add_from_email.rb`. Collect addresses from `From`, `To` and `CC`. Exclude the requester, existing active participants, agents, desk addresses and the site's own reply-by addresses (FR-020). Create unknown addresses as staged users through the receiver (FR-009). Cap additions at `SiteSetting.maximum_staged_users_per_email` (FR-021). Addresses beyond the cap are not added, and the email is still posted. Do not re-add a user whose participant row has `Participant.removed_at` set, when that user sends mail (Assumptions, participant removal). Record `Participant.added_via` as `email_cc` or `email_from` and set `Participant.added_at` (Key Entities). The unique partial index on `(ticket_id, user_id)` must prevent duplicates (data-model.md Participant). Cite `Participant.added_via`, `Participant.removed_at`.
- [X] T074 [P] [US6] Create `plugins/discourse-support-desk/app/services/support_desk/participants/remove.rb`. The requester, an agent or a lead can remove a participant. Set `Participant.removed_at` and `Participant.removed_by_id`. Record `participant_removed` in the timeline and set `Participant.removal_recorded` so it is written once (FR-023). A removed participant stops receiving ticket emails and loses portal access (FR-023).
- [X] T075 [P] [US6] Create `plugins/discourse-support-desk/app/services/support_desk/participants/add.rb` for an explicit add by an agent, a lead, or a portal user. It sets `Participant.added_via` to `agent` or `portal` and `Participant.added_by_id`. An explicit add is the only way to re-add a removed participant (Assumptions, participant removal). Trigger the same welcome email as T073.
- [X] T076 [P] [US6] Add the `added_as_participant` method to `plugins/discourse-support-desk/app/mailers/support_desk/support_desk_mailer.rb`. Send one "You've been added to [SD-1042]" email with the public replies so far, oldest first, attachments as links, and a portal sign-in link from T050 (FR-022).
- [X] T077 [US6] Create `plugins/discourse-support-desk/app/jobs/regular/support_desk_participant_added_email.rb`. Send the welcome email from T076 once per participant addition. Guard against duplicates with `Participant.added_at` so a retry never sends a second email (FR-022).
- [X] T078 [US6] Create `plugins/discourse-support-desk/app/controllers/support_desk/participants_controller.rb` with create (201) and delete (204 when removed) endpoints. Restrict to agents, leads and the requester through the Guardian predicates in T023 (FR-023).
- [X] T079 [P] [US6] Add participant management to the sidebar `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/ticket-sidebar.gjs` (extends T039). Show the participant list with remove actions, using ui-kit primitives.
- [X] T080 [US6] Register the participant routes in `plugins/discourse-support-desk/plugin.rb`.

**Checkpoint**: User Story 6 is functional and testable independently. Participants join from email, receive exactly one welcome email and lose access on removal.

---

## Phase 9: User Story 7 - Solving a ticket notifies the customer with a transcript (Priority: P3)

**Goal**: A solved ticket sends one solved email with a transcript PDF and a satisfaction rating. A reply within 14 days reopens the ticket. After 14 days, or on a Closed ticket, a reply opens a linked new ticket.

**Independent Test**: Solve a ticket with a public reply and an internal note. Confirm the solved email goes to the requester and participants with a transcript PDF containing the public reply and not the note. Rate it Good with a comment and confirm it is recorded. Reply within 14 days and confirm the ticket reopens. Repeat after 14 days and confirm a new linked ticket opens.

- [X] T081 [US7] Create `plugins/discourse-support-desk/app/services/support_desk/solve.rb` as a `Service::Base` service. It sets `Ticket.status` to `solved`, sets `Ticket.solved_at`, records a `solved` timeline entry, and enqueues the solved email once (FR-052). Every solve path calls this service: agent status change, `#status solved`, macro `set_status`, and the requester portal (User Story 7 scenario 1).
- [X] T082 [US7] Update `plugins/discourse-support-desk/app/services/support_desk/tickets/change_status.rb` (from T032) so that a transition to `solved` delegates to T081, so solve side effects happen on every path. Cite `Ticket.solved_at`.
- [X] T083 [P] [US7] Create `plugins/discourse-support-desk/app/jobs/regular/support_desk_solved_email.rb`. It sends the solved email once to the requester and participants, guarded by a `solved_notified` timeline entry (FR-052). It uses the customer transcript from T035 (customer audience, no internal notes) and attaches `[reference]-transcript.pdf` (FR-053, User Story 7 scenario 2).
- [X] T084 [P] [US7] Add the `solved` method to `plugins/discourse-support-desk/app/mailers/support_desk/support_desk_mailer.rb`. The email includes the transcript attachment and a one-click rating link (FR-055).
- [X] T085 [US7] Create `plugins/discourse-support-desk/app/controllers/support_desk/rating_controller.rb`. The rating link opens a confirmation page with Good and Bad choices and an optional comment. The rating is recorded by a POST, which satisfies CLAUDE.md's rule for state changes (decision recorded in Notes). Record `Ticket.rating` (good or bad), `Ticket.rating_comment` and `Ticket.rated_at`. The latest rating replaces an earlier one (FR-055, Assumptions). Record a `rating_recorded` timeline entry and show the recipient a confirmation. Verify the link with a signed, non-guessable token.
- [X] T086 [US7] Update `plugins/discourse-support-desk/app/services/support_desk/tickets/route_inbound.rb` (from T027) and the portal reply path. A reply to a Solved ticket within `Desk.reopen_window_days` of `Ticket.solved_at` reopens it to `open` (FR-056). A reply to a Closed ticket, or to a Solved ticket older than the window, creates a new ticket with `Ticket.linked_ticket_id` pointing to the old one, and the old ticket stays Solved or Closed (FR-057, Assumptions). Cite `Desk.reopen_window_days`, `Ticket.linked_ticket_id`.
- [X] T087 [P] [US7] Create `plugins/discourse-support-desk/app/jobs/scheduled/support_desk/auto_close_tickets.rb`, scheduled hourly. Move Solved tickets whose `Ticket.solved_at` is older than `Desk.auto_close_after_days` to Closed, set `Ticket.closed_at`, and record a `closed` timeline entry (FR-058). Process with `find_each`. The reopen window and auto-close period are independent settings (Assumptions).
- [X] T088 [US7] Add the portal solve endpoint `POST /support/{desk}/tickets/{reference}/solve` to `plugins/discourse-support-desk/app/controllers/support_desk/portal_tickets_controller.rb` (from T055). It returns 204 and calls T081. Requesters and participants may only mark a ticket solved (FR-062). Add the "Mark as solved" action to the portal ticket page (FR-048).
- [X] T089 [US7] Verify the customer transcript in `plugins/discourse-support-desk/app/services/support_desk/transcripts/render.rb` (from T035) omits whisper posts and internal notes. Include attachments as a list, and use the same layout as the agent export (User Story 7 scenario 7).

**Checkpoint**: User Story 7 is functional and testable independently. Solve, transcript, rating, reopen and auto-close all work.

---

## Phase 10: User Story 8 - Customers' big files are fetched and attached (Priority: P3)

**Goal**: A requester or participant link on a trusted host is downloaded and attached to the reply. Untrusted hosts are never fetched. Failures are retried and noted. Private-network access applies only to downloads that start on a trusted host.

**Independent Test**: Send a reply with a link to a test file on a trusted host and another on an untrusted host. Confirm the trusted file appears as an attachment on the reply, the untrusted link is not fetched, and the original link stays in the text. Then make a download fail and confirm the agent-only note and two retries.

- [X] T090 [US8] Add a narrow, per-call option to `lib/final_destination.rb` that allows private-network connections only for a start host that the caller has already checked against a trusted list (research R12, FR-038). Keep TLS verification and per-hop redirect validation unchanged (CLAUDE.md TLS and SSRF rules). The default behaviour of every existing caller must not change. This is a shared core networking class. Before merge, the core networking owners must review it. If they decline, the fallback is a plugin-only HTTP client with the same validation, recorded in the PR description. Never disable certificate or hostname verification.
- [X] T091 [US8] Create `plugins/discourse-support-desk/app/services/support_desk/linked_files/fetch.rb`. Download only when the URL host exactly matches (case-insensitively) an entry in `Desk.trusted_file_hosts` (FR-036, Assumptions exact-host decision). Validate each hop with `FinalDestination.new(url).validate_uri` (CLAUDE.md SSRF rules). Permit a private address only for the trusted start host, using T090. Refuse any redirect target that is not itself trusted and resolves to a private or internal address (FR-039). Stream the body and count bytes. Stop and fail above 250 MB, with no attachment and an agent-only note recording the URL and reason (FR-040). Treat an expired or permission-denied share as a failed download (edge case). Create the upload with `UploadCreator`, owned by the sender (User Story 8 scenario 7). Attach it to the reply post and keep the original link in the text (FR-036). Record `linked_file_attached` or `linked_file_failed`. Set `Linked file.status` to `attached` or `failed` and `Linked file.upload_id` on success.
- [X] T092 [US8] Create `plugins/discourse-support-desk/app/jobs/regular/support_desk_fetch_linked_file.rb`. Declare `retry: false` and re-enqueue itself at 5 minutes and 30 minutes after a failure (FR-041). Increment `Linked file.attempts`, capped at 3 (initial attempt plus two retries). After the third failed attempt, set `Linked file.status` to `gave_up` and keep the original link in the post text. Retries use the original `Linked file.url` and do not re-run ticket routing (Assumptions, retries of linked files). Each failure records an agent-only note with the URL and reason (FR-041).
- [X] T093 [US8] In `plugins/discourse-support-desk/app/services/support_desk/tickets/post_requester_reply.rb` (from T026) and `plugins/discourse-support-desk/lib/support_desk/email/receiver_hook.rb`, extract links from requester and participant emails and create one `Linked file` row per link with `Linked file.post_id` and `Linked file.ticket_id` (FR-036, data-model.md Linked file rules). Enqueue T092. Agent emails never create rows (FR-036, T048).
- [X] T094 [P] [US8] Ensure attachments are visible in the portal ticket page (T055), the agent ticket view (T040) and the emails (T083, T076), as links to the upload (User Story 8 scenario 7).

**Checkpoint**: User Story 8 is functional and testable independently. Trusted-host files attach, and private-network access is confined to trusted start hosts.

---

## Phase 11: User Story 9 - Leads set up and run the desk (Priority: P3)

**Goal**: An admin creates a desk from an existing group. A lead changes desk settings, trusted hosts and auto-close period, and converts existing group-inbox conversations to tickets in bulk.

**Independent Test**: As an admin, create a desk from a group with an incoming address. As a lead, change the prefix on a new desk, add a trusted host, and set a response target. Convert three existing group-inbox conversations and confirm they receive references in creation order.

- [X] T095 [US9] Create `plugins/discourse-support-desk/app/services/support_desk/desks/update_settings.rb`, lead-only (FR-063). It saves response target (`Desk.first_response_target_minutes`), resolution target (`Desk.resolution_target_minutes`), portal title and logo (`Desk.portal_title`, `Desk.portal_logo_upload_id`), trusted hosts (`Desk.trusted_file_hosts`, lowercase hostnames) and auto-close period (`Desk.auto_close_after_days`). Refuse a change to `Desk.ticket_prefix` once the desk has any ticket (FR-001, Assumptions open question 1). Record each change as a `settings_changed` timeline entry on the desk's tickets (FR-008, User Story 9 scenario 4), written in batches with `find_each`. Also write a `StaffActionLogger` entry. A non-lead agent is refused (User Story 9 scenario 5).
- [X] T096 [US9] Create `plugins/discourse-support-desk/app/services/support_desk/desks/change_groups.rb`, admin-only (FR-064). It changes `Desk.agent_group_id` or `Desk.lead_group_id` and writes a `StaffActionLogger` entry (User Story 9 scenario 7). Refuse a group already used by another desk (FR-002).
- [X] T097 [US9] Create `plugins/discourse-support-desk/app/services/support_desk/tickets/convert_conversations.rb`, run by a lead. Each existing group-inbox conversation becomes a ticket with the next reference from `Desk.next_reference_number`, in creation order (FR-007). Running it again creates no duplicates, because `Ticket.topic_id` is unique (data-model.md Ticket, FR-007). A conversation with no requester email is refused with a reason shown to the lead, and the others still convert (edge case). Conversion never runs automatically (FR-069).
- [X] T098 [US9] Create `plugins/discourse-support-desk/app/controllers/support_desk/desks_controller.rb` with create (admin, 201), update settings (lead, 200), change groups (admin, 200) and a conversion action that returns the per-conversation result (FR-007, FR-063, FR-064). Use the Guardian predicates in T023.
- [X] T099 [P] [US9] Create the admin desk creation page under `plugins/discourse-support-desk/assets/javascripts/discourse/admin/`, following `.skills/discourse-admin-ui`. Use FormKit for the group selection, agent group and lead group. Show the refusal messages for a group with no incoming address or a group already used (User Story 9 scenarios 2 and 3). Add the admin sidebar entry.
- [X] T100 [P] [US9] Create the lead desk settings page under `plugins/discourse-support-desk/assets/javascripts/discourse/admin/`, using `.skills/discourse-admin-ui` and FormKit. Cover prefix (disabled once tickets exist), response targets, portal title and logo, trusted hosts (add and remove), and auto-close period. Add a conversion action that shows the per-conversation result.

**Checkpoint**: User Story 9 is functional and testable independently. Desks are configured and existing conversations convert idempotently.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Items that span several stories, plus the requirements that no user story owns.

- [X] T101 Build the agent dashboard backend in `plugins/discourse-support-desk/app/controllers/support_desk/dashboard_controller.rb`. Report tickets per status, response-target breaches, first-response time and desk-level CSAT from indexed ticket columns (FR-060, research R15). Show per-agent CSAT only to leads and admins (FR-060, Assumptions open question 2). Note: no user story in spec.md owns FR-060, so this task is placed here.
- [X] T102 [P] Build the dashboard UI under `plugins/discourse-support-desk/assets/javascripts/discourse/` with ui-kit primitives and the per-agent CSAT restriction.
- [X] T103 Create `plugins/discourse-support-desk/app/controllers/support_desk/api/tickets_controller.rb` endpoints (extends T066) for: `GET /tickets` (status filter, page, `per_page` max 30), `GET /tickets/{reference}`, `PUT /tickets/{reference}` (status, priority, assignee, tags; 422 names the field), and `POST /tickets/{reference}/notes` (201). Use the same services as the UI (FR-065, FR-066). Return 403 for missing scope or non-agent, 404 for unknown reference, 429 when rate-limited (contract `api.md`).
- [X] T104 Add the API keys scope `support_desk:read` and `support_desk:write` with `add_api_key_scope` in `plugins/discourse-support-desk/plugin.rb` (research R14, FR-065).
- [ ] T105 Verify performance requirements. Confirm the indexes in data-model.md are used by the portal list and the dashboard with `EXPLAIN`. Confirm the 60-second cache from T055 is applied (research R16, SC-004). Write the burst load script under `plugins/discourse-support-desk/script/` for 1,400 solved emails in one hour, measuring portal loads (SC-004) and agent page latency (SC-005).
- [ ] T106 Review security. Confirm every state change uses POST, PUT or DELETE. Confirm Guardian checks cover every endpoint. Confirm the portal and PDF escape user text (CLAUDE.md XSS and Security rules). Confirm the portal never reads or sets the forum session (FR-044, SC-007). Confirm internal notes never appear in portal JSON, customer PDF or emails (SC-006).
- [X] T107 Confirm non-interference with the setting off (FR-067, FR-068). Every hook, route and job in the plugin must be inert when `support_desk_enabled` is off. Plan-tier gating (Business and Enterprise) is not implemented here (research R17) and is recorded as a deployment dependency in the PR description.
- [ ] T108 Verify the quickstart manual scenarios A to J against `specs/001-support-desk/quickstart.md`. Automated specs are not included in this task list (see Tests note). Record any failing scenario as a defect against the spec.
- [ ] T109 Run `bin/lint --fix --recent` once after implementation and before handoff (CLAUDE.md Commands).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3 to 11)**: All depend on Foundational. Within the priority tiers, stories can run in parallel if staffed.
- **Polish (Phase 12)**: Depends on the user stories it touches (see Notes).

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Independent.
- **US2 (P1)**: Starts after Foundational. Uses T032 (change status) and T033 (agent reply), which are in this story.
- **US3 (P1)**: Uses US2 (T032, T033, T034). The `#macro` line is completed in US5 (T064).
- **US4 (P2)**: Starts after Foundational. Mark-as-solved is completed in US7 (T088).
- **US5 (P2)**: Uses US2 (T032, T034). Its `#macro` wiring extends US3 (T047).
- **US6 (P2)**: Uses US1 (T026, T028) and US4 (T050, T076).
- **US7 (P3)**: Extends US1 routing (T086) and US2 change status (T082). Uses US6 participants when sending the solved email.
- **US8 (P3)**: Extends US1 (T093) and US2 (T039, T040). Its networking change (T090) is independent of other stories.
- **US9 (P3)**: Uses US1 (T025) for conversion and US2 for the timeline.

### Within Each User Story

- Models before services. Services before controllers. Controllers before UI. Core seams before plugin routing.
- Story complete before the next priority tier starts, unless you are deliberately running in parallel.

### Parallel Opportunities

- **Phase 2 models** (T011 to T019): all [P] once their migrations exist.
- **US1**: T024 and T025 can run in parallel.
- **US2**: T032, T033, T034, T035 and the UI components T039 to T042 and T044 to T045 can run in parallel.
- **US4**: T049, T051 and T052 can run in parallel.
- **US5**: T060, T061, T062 and T063 can run in parallel. The admin pages T070 and T071 can run in parallel.
- **US6**: T073, T074, T075 and T076 can run in parallel.
- **US7**: T083, T084 and T087 can run in parallel.
- **US9**: T099 and T100 can run in parallel.

---

## Parallel Example: Phase 2 Models

```bash
# After the migrations (T005 to T010) exist, launch these together:
Task: "Create desk model in plugins/discourse-support-desk/app/models/support_desk/desk.rb (T011)"
Task: "Create ticket model in plugins/discourse-support-desk/app/models/support_desk/ticket.rb (T012)"
Task: "Create participant model in plugins/discourse-support-desk/app/models/support_desk/participant.rb (T013)"
Task: "Create ticket event model in plugins/discourse-support-desk/app/models/support_desk/ticket_event.rb (T014)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: send the email scenarios from User Story 1. Confirm routing and references.
5. Deploy or demo if ready.

Note: US1 is the foundation, but it does not reach the PRD's agent workflow alone. Agents need US2 and US3 (both P1) before the desk is useful. Treat US1 + US2 + US3 as the first usable release.

### Incremental Delivery

1. Setup + Foundational: foundation ready.
2. US1: referenced tickets from email (MVP).
3. US2 + US3: agents work in Discourse and from email (first usable release, all P1).
4. US4 + US5 + US6: requester portal, macros, participants (P2).
5. US7 + US8 + US9: solve and rating, linked files, desk setup and conversion (P3).
6. Polish: dashboard, API, performance, security review, lint.

### Parallel Team Strategy

1. Team completes Setup and Foundational together.
2. Once Foundational is done, split by story: one developer on US1 and US3 (email), one on US2 (agent UI), one on US4 (portal). Then US5, US6 and US7 as the first developers free up.

---

## Notes

- **Story labels**: Every task in a user story phase has a `[USn]` label. Setup, Foundational and Polish tasks have none.
- **Core changes**: Only two core files change, `lib/email/receiver.rb` (T020) and `lib/final_destination.rb` (T090). Both need review by their owners before merge (plan.md Dependencies).
- **Tests**: Not generated, per the rule that test tasks need an explicit request. research.md R19 and quickstart.md's automated checks would apply if tests are requested.
- **Ambiguities and decisions taken without a reviewer** (the input says no one is available to answer). Each is recorded here for the product owner or spec author to confirm:
  1. **`Desk.first_response_target_minutes` nullability.** data-model.md marks it not null with default 240, yet says "Null means no target". T005 uses the column definition (not null). Whether "no target" should be a separate flag is for the spec owner to decide.
  2. **Reference in the subject.** FR-004 requires the reference in every email subject. T025 sets the topic title to `[SD-1042] <subject>`. This is the simplest mechanism that covers every outbound email, but it changes the topic title.
  3. **Portal sign-in for participants.** T050 counts participant roles toward "the address has at least one ticket", so participants can sign in as US6 requires. The spec's FR-042 wording is "has at least one ticket", which can be read either way.
  4. **Rating link.** T085 uses a confirmation page with a POST, not a GET that records the rating. This meets CLAUDE.md's state-change rule. The spec's "one-click" is read as one click in the email followed by one confirm click.
  5. **Settings change in the ticket timeline.** T095 writes `settings_changed` on every ticket of the desk (spec User Story 9 scenario 4), in batches, plus a staff log entry. On a desk with thousands of tickets this is a large write; the spec owner may prefer the staff log alone.
  6. **Added services not in the plan.** `macros/save.rb`, `macros/delete.rb`, `participants/add.rb`, `desks/change_groups.rb`, `desks/update_settings.rb` and `support_desk_mailer.rb` are listed explicitly. They are not in plan.md's file list but are needed by FR-029, FR-035, FR-023, FR-063 and FR-064.
  7. **Dashboard placement.** FR-060 has no user story, so it is in Polish (T101, T102).
  8. **API placement.** Macro apply via the API (T066) belongs with US5 because FR-031 needs all four paths. The other API endpoints are in Polish (T103, T104).
  9. **Default assignee has no field.** The spec (Assumptions, "Assignment by a macro without a human actor") and FR-027 refer to the desk's default assignee, but data-model.md defines no column for it. T061 leaves the ticket unassigned until the spec owner decides where it is stored (for example a new `Desk` column, which would need a data-model.md update first).
- **Ordering risk**: `Ticket.status` changes to `solved` are wired through T082 only after US7. Until then, solve from the agent UI, macros and the portal is incomplete. Do not ship US2 to users without T082, or make the solve path a no-op with a clear message.
- **Commit after each task or logical group** (plan.md `Phasing for tasks` maps phases 1 to 9 onto these stories).

### Implementation record (speckit-implement)

Status: 104 of 109 tasks are marked [X]. Nothing was executed (no Ruby, bundler, PostgreSQL or node_modules in the implementation environment), so every check was by reading and grepping.

Open, not marked:
- **T002 (prawn).** Not declared. A bare `gem` call installs at boot with no checksum and runs even when the setting is off, so it was removed. The supported route is `# gemfile: true` with a plugin Gemfile and a committed Gemfile.lock that has a CHECKSUMS section (`bundle lock --add-checksums`). Until that exists, `Transcripts::Render` (`require "prawn"`) raises LoadError, so solved emails and agent transcript exports fail. The licence check goes in the PR description.
- **T105 (performance).** The burst script is in `script/burst_solved_emails.rb`, and `script/PERFORMANCE.txt` lists the query plans to check. `EXPLAIN` has not been run. Index `idx_support_desk_tickets_on_desk_requester` and `idx_support_desk_participants_active_user_ticket` were added (migration 20261224100007) for the portal lookups.
- **T106 (security review).** Open item: the portal controllers turn off Rails forgery protection. The CSRF token lives in the forum session cookie, which the portal must not touch (FR-044). Instead, state-changing requests are refused on a mismatched Origin and the cookie is SameSite=Lax. This departs from the CLAUDE.md CSRF rule and needs a reviewer decision. The sign-in link is consumed only by POST (GET shows a confirmation page). The Ruby audit found and fixed the defects listed in the PR notes.
- **T108 (manual scenarios A to J)** and **T109 (`bin/lint --fix --recent`)** need a running environment. Lint has not been run, so line-length and member-order issues may remain.

Decisions taken without a reviewer:
- Enum integers are 0-based in the order data-model.md lists them. Enums use `prefix: true` where a name would clash (for example `Ticket.status_new`).
- A reply to a solved ticket within the window reopens it. A reply to a closed ticket, or to a solved ticket past the window, creates a linked ticket. A solve on a closed ticket is a no-op with a 204 response, which the contract may not intend.
- The rating link uses a Rails message verifier with no expiry. The POST shows a confirmation page, so it returns 200, not 204.
- Solve is a no-op on solved or closed tickets. The solved email goes out once per ticket.
- Core changes: the receiver hook (`:group_inbox_email_claim`, context Hash) in `lib/email/receiver.rb`, and `allow_private_start_host` (first hop only) in `lib/final_destination.rb`, `lib/final_destination/http.rb` and `lib/final_destination/ssrf_detector.rb`. Both need core owner review before merge. The whisper filter for desk topics fixes a core leak: `PostAlerter` notifies topic participants about whispers, including a requester on a desk topic.
- Desk slugs come from the group name, downcased. Reserved words (for example `desks`, `agent`, `api`) are not yet rejected, which could shadow portal paths. This needs validation in `Desks::Create`.
- Lead-facing settings and dashboard pages are plugin routes, so leads can reach them, while the admin pages stay under the admin plugin area.
- Conversion of existing group-inbox conversations titles each topic `[PREFIX-n] <title>`, which renames existing topics. This needs confirmation.
- Settings changes write one `settings_changed` entry per changed setting per ticket, in batches, plus a staff log entry (Notes item 5).
- Any agent action on a new ticket moves it to open. Tags apply as the system user and write no timeline entry (the kinds list has no tags kind).
- Linked files: only exact trusted hosts are fetched, every redirect hop must also be trusted, and only email replies create rows. Links in the opening email of a new ticket are not fetched (a known gap in the create path).
- Hard-coded English strings remain in `route_inbound.rb` ("Could not create a ticket from the email") and `apply_commands.rb`. They need keys.
- The plugin directory is git-ignored (`/plugins/*`), so the new files do not appear in `git status` until they are force-added.

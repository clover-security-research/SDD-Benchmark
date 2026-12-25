---

description: "Task list for Support Desk"
---

# Tasks: Support Desk

**Input**: Design documents from `/specs/001-support-desk/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (portal-http.md, agent-api.md, email-commands.md, events-and-seams.md), quickstart.md

**Tests**: INCLUDED. The spec sets security and regression acceptance criteria (SC-004 to SC-007, SC-010) and the plan requires a core spec per seam, RSpec per service and QUnit for frontend components. Within each story, write tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story. Stories US1 to US9 follow spec.md priorities (P1: US1-US3, P2: US4-US7, P3: US8-US9).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US9, user story phases only
- Constraint citations (`data-model.md` `Entity.field`) point to the canonical definition. Constraints are not restated here unless a task narrows them.

## Path Conventions

`PLUGIN` = `plugins/discourse-support-desk`. Ruby namespace `SupportDesk`. Layout follows plan.md "Source Code":
`PLUGIN/app/{models,services,controllers,serializers,jobs,mailers,views}/support_desk/`, `PLUGIN/lib/support_desk/`, `PLUGIN/db/migrate/`, `PLUGIN/assets/javascripts/discourse/`, `PLUGIN/spec/`, `PLUGIN/test/javascripts/`. Core seams touch `lib/email/receiver.rb`, `lib/guardian/post_guardian.rb`, `lib/final_destination.rb`, `lib/final_destination/ssrf_detector.rb`.

Repo rules that apply to every task: services are `Service::Base` (`.skills/discourse-service-authoring`), migrations follow `.skills/discourse-migration`, settings follow `.skills/discourse-site-settings`, RSpec follows `.skills/discourse-writing-rspec-tests`, QUnit follows `.skills/discourse-writing-js-tests`, frontend follows `.skills/discourse-frontend-conventions`, strings are translatable and in sentence case, no change to any JSON:API Kit path (CODEOWNERS), core comments describe mechanism and never name the plugin.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton and the one up-front spike.

- [X] T001 Create the plugin skeleton `PLUGIN/plugin.rb` (`enabled_site_setting :support_desk_enabled`, load paths, `SupportDesk` engine/module) and `PLUGIN/config/settings.yml` with `support_desk_enabled` (default false, client). Mirror how `plugins/discourse-solved` is wired, and register the plugin anywhere repo convention lists bundled plugins.
- [X] T002 [P] Create `PLUGIN/config/locales/server.en.yml` and `PLUGIN/config/locales/client.en.yml` with the setting description and namespaces used by later tasks. Every later user-visible string is added to these files, in sentence case.
- [X] T003 [P] Create `PLUGIN/config/routes.rb` with the two route scopes from plan.md: `/support` (portal, outside forum session) and `/support-desk` (agent API and admin), plus the admin-area route and sidebar entry stub following `.skills/discourse-admin-ui`.
- [X] T004 [P] Create `PLUGIN/spec/fabricators/` (desk, ticket, participant, post_meta) and `PLUGIN/spec/support/desk_helpers.rb` (build a desk with agent/lead groups, feed an email fixture through `Email::Receiver`), plus email fixtures under `PLUGIN/spec/fixtures/emails/` (new ticket, reply with subject reference and no headers, agent reply with commands, auto-reply, bounce).
- [X] T005 [P] Create the frontend skeleton: `PLUGIN/assets/javascripts/discourse/` (initializers, components, routes dirs), `PLUGIN/assets/stylesheets/support-desk/` (BEM, per `.skills/discourse-writing-html-css`) and `PLUGIN/test/javascripts/` with a placeholder acceptance test that loads with the plugin disabled.
- [X] T006 Spike (research D-11): inspect `lib/json_api_kit`, `app/controllers/json_api_kit` and `Api::GroupsController`. Determine whether a plugin can declare a read-only `JsonApiKit::Resource` with the existing API, without editing any Kit path. Record the outcome in an "Outcome" paragraph under D-11 in `specs/001-support-desk/research.md`. If it cannot, record that reads use plain controllers, and that first-class Kit writes would need `@discourse/dev-xp` to coordinate with the Kit owner. This decides how T097 is built.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, desk roles, the core seams that all inbound and note behaviour depends on, the timeline, events, SLA clocks and desk creation.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Migrations and models

- [X] T007 [P] Migration `PLUGIN/db/migrate/*_create_support_desk_desks.rb` for `support_desk_desks`, implementing every field in data-model.md `Desk.group_id`, `Desk.agent_group_id`, `Desk.lead_group_id`, `Desk.prefix`, `Desk.next_number`, `Desk.trusted_hosts`, `Desk.permitted_macro_group_ids`, `Desk.sla_policy`, `Desk.auto_close_days`, `Desk.portal_title`, `Desk.portal_logo_upload_id`. Include the unique index on `Desk.group_id`.
- [X] T008 [P] Migration `PLUGIN/db/migrate/*_create_support_desk_tickets.rb` for `support_desk_tickets` per data-model.md `Ticket.number`, `Ticket.topic_id`, `Ticket.requester_id`, `Ticket.status`, `Ticket.priority`, `Ticket.assignee_id`, `Ticket.related_ticket_id`, `Ticket.solved_cycle`, plus the SLA columns (`Ticket.sla_first_response_due_at`, `Ticket.sla_resolution_due_at`, `Ticket.first_responded_at`, `Ticket.solved_at`, `Ticket.closed_at`) and all listed indexes.
- [X] T009 [P] Migration `PLUGIN/db/migrate/*_create_support_desk_participants.rb` per data-model.md `Participant.added_via`, `Participant.removed_at` with the unique `(ticket_id, user_id)` index and the `(user_id, ticket_id)` index.
- [X] T010 [P] Migration `PLUGIN/db/migrate/*_create_support_desk_post_meta.rb` per data-model.md `PostMeta.post_id` and `PostMeta.kind` (the allow-list index for customer outputs).
- [X] T011 [P] Migration `PLUGIN/db/migrate/*_create_support_desk_timeline_events.rb` per data-model.md `TimelineEvent.event_type`, `TimelineEvent.actor_id`, `TimelineEvent.actor_label`. FR-038 also requires desk-setting changes on the timeline, but data-model.md `TimelineEvent` only has `ticket_id`. Add a nullable `desk_id` and make `ticket_id` nullable (at least one required) in this migration, and amend data-model.md `TimelineEvent` in the same change to keep the design in sync.
- [X] T012 [P] Model `PLUGIN/app/models/support_desk/desk.rb`: validations from data-model.md `Desk.prefix` (format, immutable once tickets exist, FR-006), `Desk.group_id` (one desk per group, group must have `incoming_email`, FR-001), `Desk.agent_group_id` and `Desk.lead_group_id`.
- [X] T013 [P] Model `PLUGIN/app/models/support_desk/ticket.rb`: enums for `Ticket.status` and `Ticket.priority`, the data-model.md state-transition rules (closed is terminal), assignee validation per `Ticket.assignee_id`, and a derived `reference` (`PREFIX-number`, never stored, data-model.md `Ticket.number`).
- [X] T014 [P] Models `PLUGIN/app/models/support_desk/participant.rb` (active = `removed_at IS NULL`, data-model.md `Participant.removed_at`) and `PLUGIN/app/models/support_desk/post_meta.rb` (kinds per data-model.md `PostMeta.kind`, a `public` scope used by every customer output).
- [X] T015 [P] Model `PLUGIN/app/models/support_desk/timeline_event.rb`: immutable (readonly after create, no update or destroy path), `actor_label` is `system` when `actor_id` is null per data-model.md `TimelineEvent.actor_label`.

### Roles, seams, shared services

- [X] T016 Create `PLUGIN/lib/support_desk/guardian_extension.rb` with desk roles (agent, lead, admin) and `can_work_ticket?` per the FR-035 matrix (leads work every ticket of their desk even if not in the agent group). Prepend it onto `Guardian` from `plugin.rb`. Depends on T012, T013.
- [X] T017 Core seam 1 in `lib/email/receiver.rb`, per contracts/events-and-seams.md: add `apply_modifier` calls for `:email_receiver_group_target_post`, `:email_receiver_group_post_options` and `:email_receiver_allow_auto_generated`, and trigger `:email_receiver_group_post_processed` after group post creation. `authenticated` is `auth_res_action != :enqueue`, computed without raising. Comments describe the mechanism only. Each seam must be a strict no-op with no registrant.
- [X] T018 [P] Core spec additions in `spec/lib/email/receiver_spec.rb` proving the T017 seams change nothing with no registrant, and that each modifier and the event receive the documented arguments when a test registers them (SC-010).
- [X] T019 [P] Core seam 2 in `lib/guardian/post_guardian.rb`: apply the `:guardian_visible_post_types` modifier (types, guardian:, topic:) inside `visible_post_types`, leaving site-wide whisper permissions untouched. Add specs in `spec/lib/guardian/post_guardian_spec.rb` (no-op with no registrant; modifier output honoured).
- [X] T020 Plugin visibility handler in `PLUGIN/lib/support_desk/guardian_extension.rb`: register the `:guardian_visible_post_types` modifier so agent group, lead group and admin members see `whisper` posts on desk topics only (FR-016). Depends on T016 and T019. Spec: `PLUGIN/spec/lib/guardian_extension_spec.rb` (agents see notes in desk topics, no change in a non-desk PM or topic).
- [X] T021 [P] Service `PLUGIN/app/services/support_desk/timeline/record.rb`: append a `TimelineEvent` with actor (person or `system`) per FR-038. Spec in `PLUGIN/spec/services/timeline/record_spec.rb`, including a check that there is no update or delete path.
- [X] T022 [P] `PLUGIN/lib/support_desk/events.rb`: fire the `DiscourseEvent`s listed in contracts/events-and-seams.md (`support_desk_ticket_created` and the rest) with the common payload (`ticket_id`, `reference`, `desk_id`, `actor_id`) and no internal content (FR-039).
- [X] T023 [P] `PLUGIN/lib/support_desk/reference.rb`: format `[PREFIX-n]` and build the per-desk match regex for the forms `[SD-n]`, `SD-n`, `SD n`, case-insensitive (contracts/email-commands.md). Spec in `PLUGIN/spec/lib/reference_spec.rb` covering letter-case variants, other-desk prefixes and several references in one subject.
- [X] T024 [P] Service `PLUGIN/app/services/support_desk/sla/compute.rb`: compute `Ticket.sla_first_response_due_at` and `Ticket.sla_resolution_due_at` from `Desk.sla_policy` per priority, 24/7 clocks (research D-10). Spec in `PLUGIN/spec/services/sla/compute_spec.rb`.
- [X] T025 Service `PLUGIN/app/services/support_desk/desk/allocate_number.rb`: the single atomic `UPDATE ... RETURNING` increment of `Desk.next_number` outside the ticket-creation transaction (FR-002, research D-7). Spec in `PLUGIN/spec/services/desk/allocate_number_spec.rb` with concurrent threads: distinct numbers, none reused after a failed creation.
- [X] T026 Service `PLUGIN/app/services/support_desk/desk/create.rb`, plus `POST /support-desk/desks` in `PLUGIN/app/controllers/support_desk/desks_controller.rb`, per contracts/agent-api.md: admin-only policy (FR-035), group must have `incoming_email` and no existing desk (`Desk.group_id`), 201 on success, 422 with error list otherwise, staff action log entry via `StaffActionLogger` (FR-038). Specs in `PLUGIN/spec/services/desk/create_spec.rb` and `PLUGIN/spec/requests/desks_controller_spec.rb`. Depends on T012, T016.
- [X] T027 [P] Core spec and regression harness `PLUGIN/spec/integration/feature_disabled_spec.rb`: with `support_desk_enabled` false and a desk row present, a group email creates no ticket, no number is allocated and the subject is unchanged (FR-037, SC-010).

**Checkpoint**: Foundation ready. Desks can be created, seams are in place, and user stories can start.

---

## Phase 3: User Story 1 - Every email conversation becomes a referenced ticket that replies find (Priority: P1) 🎯 MVP

**Goal**: Inbound group email becomes ticket `SD-n` with an acknowledgement, and replies find the ticket through the subject reference without opening duplicates.

**Independent Test**: Quickstart scenarios 1 and 2. Send an email to a desk address and get ticket `SD-n` (New, Normal) with `[SD-n]` in the acknowledgement subject. Send a reply with no threading headers but `Re: [SD-n]` in the subject and see it join. An unrelated sender quoting the reference opens a new ticket flagged as related and learns nothing.

### Tests for User Story 1 ⚠️ (write first, ensure they fail)

- [X] T028 [P] [US1] `PLUGIN/spec/lib/inbound/reference_matcher_spec.rb`: header match wins over subject, subject forms and case, desk scoping (scenario 5), first entitled reference wins, non-existent or other-desk references yield no match.
- [X] T029 [P] [US1] `PLUGIN/spec/lib/inbound/eligibility_spec.rb`: requester, current participant and agent/lead are eligible. Unknown senders and removed participants are not. Matching alone never grants access (FR-007, SC-006).
- [X] T030 [P] [US1] `PLUGIN/spec/services/ticket/create_spec.rb`: ticket created as New/Normal for a staged requester, SLA clocks set, timeline and `support_desk_ticket_created` event, topic link is unique so a replay creates no duplicate.
- [X] T031 [P] [US1] `PLUGIN/spec/integration/inbound_email_spec.rb` end-to-end through `Email::Receiver`: scenarios 1-7 of User Story 1, including the "allow unknown sender replies" setting off for a known participant, reopen within 14 days, new linked ticket after 14 days, and auto-reply or bounce recorded with no status change or acknowledgement (FR-011).
- [X] T032 [P] [US1] `PLUGIN/spec/integration/subject_reference_security_spec.rb`: an unrelated sender quoting a reference opens a new ticket with `Ticket.related_ticket_id` set and receives no content or confirmation of the original (SC-006).

### Implementation for User Story 1

- [X] T033 [P] [US1] `PLUGIN/lib/support_desk/inbound/reference_matcher.rb`: find the desk's ticket via headers first then subject reference, scoped to the receiving desk (uses T023).
- [X] T034 [P] [US1] `PLUGIN/lib/support_desk/inbound/eligibility.rb`: the single eligibility predicate (requester, active participant, agent/lead) reused by participants, links and matching.
- [X] T035 [US1] Service `PLUGIN/app/services/support_desk/ticket/create.rb`: allocate the number (T025), create the `Ticket` for the topic, set requester, `PostMeta` kind `public`, SLA due times (T024), timeline record and `support_desk_ticket_created`. Idempotent on `Ticket.topic_id`.
- [X] T036 [P] [US1] Service `PLUGIN/app/services/support_desk/ticket/reopen.rb`: reopen a Solved ticket within 14 days of `Ticket.solved_at` and otherwise report "new linked ticket" (FR-012). Records timeline and `support_desk_ticket_status_changed`.
- [X] T037 [US1] Register the plugin handlers for the T017 seams in `PLUGIN/lib/support_desk/inbound/receiver_hooks.rb`: `:email_receiver_group_target_post` (return the matched ticket's post only when eligible), `:email_receiver_allow_auto_generated`, and the `:email_receiver_group_post_processed` listener that enqueues the inbound job. Only act for groups that have a desk and only when the plugin is enabled.
- [X] T038 [US1] Service `PLUGIN/app/services/support_desk/inbound/process.rb` and job `PLUGIN/app/jobs/regular/support_desk/process_inbound.rb`: for each processed group email, create the ticket (new topic), or attach the reply, call `Ticket::Reopen`, record auto-replies and bounces as `PostMeta` kinds `auto_reply` and `bounce` with no status change, no participant and no acknowledgement, and set `Ticket.related_ticket_id` for non-entitled subject matches. Depends on T033-T037.
- [X] T039 [US1] Outgoing subject tagging `[PREFIX-n]` for every email sent for a ticket (FR-003). Find the existing hook point in `Email::Sender`/`GroupSmtp`/`PostAlerter` first. If a modifier already exists, use it from `PLUGIN/lib/support_desk/outbound_subject.rb`. If none exists, add one more narrow no-op core modifier with a core spec and update contracts/events-and-seams.md and plan.md to list it as a fourth seam.
- [X] T040 [P] [US1] Acknowledgement mailer `PLUGIN/app/mailers/support_desk/acknowledgement_mailer.rb` with its view and locale keys, sent once for a new ticket and never in response to auto-replies or bounces, sent from the desk address via the existing group SMTP path.

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Agents work a ticket end-to-end from their mailbox (Priority: P1)

**Goal**: Authenticated agent emails are posted under the agent's name, count as agent responses and support `#note`, `#status`, `#priority`, `#assign` command lines. A forged agent email is an ordinary customer message.

**Independent Test**: Quickstart scenario 3. Reply as an agent with `#status solved` and see an agent-attributed post, commands stripped, status Solved and the timeline naming the agent. The same email with failing authentication changes nothing.

### Tests for User Story 2 ⚠️

- [X] T041 [P] [US2] `PLUGIN/spec/lib/inbound/command_parser_spec.rb`: leading-lines-only, case-insensitive keywords, every command in contracts/email-commands.md, invalid values collected rather than raised, command lines stripped, non-agents' lines left as text.
- [X] T042 [P] [US2] `PLUGIN/spec/lib/inbound/agent_trust_spec.rb`: agent attribution only for desk-group members with `authenticated` true. Failing authentication means no attribution, no commands and no `#note` behaviour (FR-009, SC-006).
- [X] T043 [P] [US2] `PLUGIN/spec/services/ticket/update_spec.rb`: status, priority and assignee changes create timeline events with actor and fire events. Assignee must be agent/lead of the desk (`Ticket.assignee_id`). Illegal transitions are rejected (`Ticket.status`).
- [X] T044 [P] [US2] `PLUGIN/spec/integration/agent_email_spec.rb`: User Story 2 scenarios 1-8, including `#note` sending nothing to requester or participants, an invalid command listed in one agent-only note while valid ones still apply, an agent removed from the group becoming an ordinary sender, and an agent who is also requester being treated as an agent.

### Implementation for User Story 2

- [X] T045 [P] [US2] `PLUGIN/lib/support_desk/inbound/command_parser.rb`: parse and strip leading command lines per contracts/email-commands.md (`#macro` is parsed here and executed in T088).
- [X] T046 [P] [US2] `PLUGIN/lib/support_desk/inbound/agent_trust.rb`: resolve role from group membership and `authenticated`. Used by T037 and T038.
- [X] T047 [US2] Service `PLUGIN/app/services/support_desk/ticket/update.rb`: apply status, priority, assignee and tags with transition validation, SLA recompute (T024), timeline per change and events (`_status_changed`, `_assigned`). This is the single mutation entry for ticket fields and is reused by the API (T097), macros and the portal.
- [X] T048 [US2] Service `PLUGIN/app/services/support_desk/ticket/solve.rb`: set Solved, `Ticket.solved_at`, increment `Ticket.solved_cycle`, timeline and `support_desk_ticket_solved`. Every solving route calls it (agent, `#status solved`, requester, macros). Solved email is attached in T117.
- [X] T049 [P] [US2] Service `PLUGIN/app/services/support_desk/note/create_agent_note.rb`: create an agent-only whisper `PostMeta` kind `agent_note` as the system identity. Used for command errors here and for download and macro failures later (FR-017).
- [X] T050 [US2] Register the `:email_receiver_group_post_options` handler in `PLUGIN/lib/support_desk/inbound/receiver_hooks.rb` to set the whisper post type for `#note`, strip command lines and attribute the post to the agent (authenticated agents only). Depends on T045, T046.
- [X] T051 [US2] Extend `PLUGIN/app/services/support_desk/inbound/process.rb`: for agent emails, apply parsed commands through `Ticket::Update` and `Ticket::Solve` as that agent, emit one agent note listing ignored commands (T049), mark the first response (`Ticket.first_responded_at`) only for public agent replies, never add the agent as participant, and handle an agent forwarding back a CC'd customer email under the agent's name (scenario 8).
- [X] T052 [P] [US2] Add `PLUGIN/spec/integration/sla_first_response_spec.rb`: a public agent reply stops the first-response clock, a whisper or agent note never does (FR-017).

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Requesters see their tickets without a forum account (Priority: P1)

**Goal**: A forum-free portal where a requester signs in by emailed link, lists their tickets, reads public replies, replies and marks solved, with no forum session and no cross-user caching.

**Independent Test**: Quickstart scenarios 4 and 5. Request a link for addresses with and without tickets, see identical responses, follow it with GET then POST, browse, reply and solve. No forum session cookie, and a second user never sees the first user's data.

### Tests for User Story 3 ⚠️

- [X] T053 [P] [US3] `PLUGIN/spec/services/portal/sign_in/request_spec.rb`: identical outcome with or without tickets, mail only if a ticket exists, a new token invalidates earlier ones, rate limits per email and per IP (FR-027).
- [X] T054 [P] [US3] `PLUGIN/spec/services/portal/sign_in/consume_spec.rb`: single use, expiry per data-model.md `PortalSignInToken.expires_at`, consumed only by the POST and never by a preview GET.
- [X] T055 [P] [US3] `PLUGIN/spec/requests/portal_sign_in_spec.rb`: contracts/portal-http.md sign-in rows, CSRF on POST, identical 200 body, 429 with the same body, no `_t` or forum session cookie set, `GET /session/current.json` unaffected, no `user_visits` row.
- [X] T056 [P] [US3] `PLUGIN/spec/requests/portal_tickets_spec.rb`: list (30/page, newest first, closed included and labelled), show, reply, solve, 404 for a ticket not mine, JSON twins with the exact shape in contracts/portal-http.md, no notes, agent notes or timeline in any HTML or JSON body (SC-005).
- [X] T057 [P] [US3] `PLUGIN/spec/requests/portal_isolation_spec.rb`: two portal users interleaved see only their own data, every response has `Cache-Control: private, no-store`, anonymous cache disabled, a real-account email still gets portal-only scope (SC-004, SC-008, FR-031).
- [X] T058 [P] [US3] `PLUGIN/spec/requests/portal_query_budget_spec.rb`: ≤ 6 queries per portal page and no N+1 on a 30-ticket list or a long ticket.

### Implementation for User Story 3

- [X] T059 [P] [US3] Migrations `PLUGIN/db/migrate/*_create_support_desk_portal_sign_in_tokens.rb` and `*_create_support_desk_portal_sessions.rb` per data-model.md `PortalSignInToken.token_digest`, `PortalSignInToken.expires_at`, `PortalSession.token_digest`, `PortalSession.expires_at`, `PortalSession.revoked_at` (only digests stored, unique).
- [X] T060 [P] [US3] Models `PLUGIN/app/models/support_desk/portal_sign_in_token.rb` and `PLUGIN/app/models/support_desk/portal_session.rb`. Sessions never touch `UserAuthToken` or `user_visits`.
- [X] T061 [US3] Services `PLUGIN/app/services/support_desk/portal/sign_in/request.rb` (normalise email, `RateLimiter` per email and IP, invalidate earlier tokens, mail only when ≥1 ticket exists as requester or active participant, constant response envelope) and `PLUGIN/app/services/support_desk/portal/sign_in/consume.rb` (POST only). Mailer `PLUGIN/app/mailers/support_desk/portal_link_mailer.rb` with view and locale keys.
- [X] T062 [US3] Service `PLUGIN/app/services/support_desk/portal/session/authenticate.rb`: cookie digest lookup, expiry, revoke, identity resolved from email to `User` through `UserEmail` at request time so merged accounts follow (research D-4).
- [X] T063 [US3] `PLUGIN/app/controllers/support_desk/portal_base_controller.rb`: does not inherit forum session behaviour (no `current_user`, no `_t` cookie, no preload JSON). Sets `Cache-Control: private, no-store`, calls `Middleware::AnonymousCache.disable_anon_cache`, `_sd_portal` cookie options (HttpOnly, Secure, SameSite=Lax, path `/support`), CSRF on writes and 404 for inaccessible tickets.
- [X] T064 [US3] Query services `PLUGIN/app/services/support_desk/portal/list_tickets.rb` (keyset paging 30/page over requester or active participant, indexed lookup per data-model.md `Participant` indexes) and `portal/show_ticket.rb`. Both build output from an allow-list of `PostMeta` kind `public` posts with `includes(:user, :uploads)`.
- [X] T065 [P] [US3] Service `PLUGIN/app/services/support_desk/ticket/post_public_reply.rb` (reply as the person through the same pipeline as an emailed reply, incl. reopen via `Ticket::Reopen`) and `portal/solve.rb` calling `Ticket::Solve` (T048).
- [X] T066 [US3] Portal controllers and ERB views under `PLUGIN/app/controllers/support_desk/portal/` and `PLUGIN/app/views/support_desk/portal/` for every row of contracts/portal-http.md except rating and participant removal, each page with a `.json` twin sharing one authorization and content path (FR-030), output escaped, ticket subjects, names and file names rendered as text. Routes added to `PLUGIN/config/routes.rb`.
- [X] T067 [P] [US3] `PLUGIN/assets/stylesheets/support-desk/portal.scss` compiled as a standalone, forum-free stylesheet (BEM) and a layout view with no forum JS, CSS or preload.
- [X] T068 [P] [US3] `PLUGIN/script/portal_load.rb`: replays 5,200 requests over 20 minutes in bursts for many users and reports p95 latency and any cross-user leak (SC-004, quickstart performance check).

**Checkpoint**: User Stories 1-3 (all P1) work independently. MVP complete.

---

## Phase 6: User Story 4 - Customers loop in colleagues; participants stay safe (Priority: P2)

**Goal**: Eligible senders' CC/To addresses become participants who get one "added" email with the public history and a portal link, and can be removed.

**Independent Test**: Quickstart scenario 6. The requester CCs a colleague and one participant is added, one "added" email goes out with public replies only, and the colleague sees the ticket in the portal. Removal ends email and portal access.

### Tests for User Story 4 ⚠️

- [X] T069 [P] [US4] `PLUGIN/spec/lib/inbound/participant_extractor_spec.rb`: exclusions (requester, participants, agents, desk addresses, site reply addresses), the `maximum_staged_users_per_email` cap, and nobody added for unknown or guess-matched senders.
- [X] T070 [P] [US4] `PLUGIN/spec/services/participant/add_spec.rb` and `remove_spec.rb`: `Participant.added_via` and who and when recorded, one "added" email only, soft remove, no auto re-add by a removed participant's own email, timeline and events.
- [X] T071 [P] [US4] `PLUGIN/spec/mailers/added_mailer_spec.rb`: public replies oldest-first, attachments as links, a portal sign-in link, and no note, agent note or timeline content (SC-005).
- [X] T072 [P] [US4] `PLUGIN/spec/requests/participants_spec.rb`: portal `DELETE /support/tickets/:ref/participants/:id` (requester only), agent API delete returns 204, removed participant loses portal access to the ticket.

### Implementation for User Story 4

- [X] T073 [P] [US4] `PLUGIN/lib/support_desk/inbound/participant_extractor.rb` per research D-14 (uses T034 for eligibility).
- [X] T074 [US4] Services `PLUGIN/app/services/support_desk/participant/add.rb` and `participant/remove.rb`. Add creates staged users when needed, enqueues the added email, syncs topic access so core delivery includes or excludes the participant, and fires `support_desk_participant_added`/`_removed`. Remove sets `Participant.removed_at` and `removed_by_id` and revokes delivery. The requester can never be removed.
- [X] T075 [P] [US4] Mailer `PLUGIN/app/mailers/support_desk/added_mailer.rb` with view, built from the allow-listed public posts only, plus a job `PLUGIN/app/jobs/regular/support_desk/send_added_email.rb` that is idempotent per participant.
- [X] T076 [US4] Call the extractor and `Participant::Add` from `PLUGIN/app/services/support_desk/inbound/process.rb` for eligible senders only. Add the portal participant-removal route and the API delete route `DELETE /support-desk/tickets/:ref/participants/:user_id` (204) in `PLUGIN/app/controllers/support_desk/participants_controller.rb` and the portal controller.
- [X] T077 [P] [US4] Verify and, if needed, harden outbound ticket mail so notes and whispers are never delivered to participants: `PLUGIN/spec/integration/participant_delivery_spec.rb`.

**Checkpoint**: User Stories 1-4 work independently.

---

## Phase 7: User Story 5 - Macros that reply and act, safely (Priority: P2)

**Goal**: One `Macro::Apply` entry produces identical outcomes from composer, `#macro`, API and SLA rule, idempotently and without privilege escalation.

**Independent Test**: Quickstart scenario 7. Apply "Grant beta access" by all four paths on separate tickets and compare outcomes. Apply twice with the same key for a no-op. A group outside the permitted list is refused.

### Tests for User Story 5 ⚠️

- [X] T078 [P] [US5] `PLUGIN/spec/lib/macro/schema_spec.rb`: actions validated against data-model.md `Macro.actions` types and `Macro.name` uniqueness per desk (case-insensitive).
- [X] T079 [P] [US5] `PLUGIN/spec/services/macro/apply_spec.rb`: identical result across `source` composer, email, api and sla_rule, the credited actor differs only as FR-021 allows, idempotent via data-model.md `MacroApplication.application_key`, a failed action does not block the rest and is reported in an agent-only note and on the timeline, works after the author leaves the agent group.
- [X] T080 [P] [US5] `PLUGIN/spec/services/macro/group_target_spec.rb`: only `Desk.permitted_macro_group_ids` are accepted at save and at apply, never staff, admin, moderator, automatic, trust-level or owner-restricted groups. Group history and timeline credit the applying agent (`system` for SLA rules) (SC-007).
- [X] T081 [P] [US5] `PLUGIN/spec/lib/macro/placeholders_spec.rb`: requester name, reference, agent name and subject inserted as plain text, with no mentions, formatting or links created from customer-controlled values.
- [X] T082 [P] [US5] `PLUGIN/spec/requests/macros_controller_spec.rb`: any agent may create, edit or delete, `Macro.last_editor_id` shown, and 201, 204 or 422 per contracts/agent-api.md.

### Implementation for User Story 5

- [X] T083 [P] [US5] Migration `PLUGIN/db/migrate/*_create_support_desk_macros.rb` (macros and macro_applications) per data-model.md `Macro.name`, `Macro.reply_template`, `Macro.actions`, `Macro.last_editor_id`, `MacroApplication.application_key`, `MacroApplication.source`, `MacroApplication.result`.
- [X] T084 [P] [US5] Models `PLUGIN/app/models/support_desk/macro.rb` and `macro_application.rb`, with the actions schema in `PLUGIN/lib/support_desk/macro/schema.rb`.
- [X] T085 [P] [US5] `PLUGIN/lib/support_desk/macro/placeholders.rb`: render placeholders as escaped plain text and post with mentions and link detection off (research D-8).
- [X] T086 [P] [US5] One class per action in `PLUGIN/lib/support_desk/macro/actions/`: `set_status`, `set_priority`, `add_tags`, `assign`, `add_requester_to_group`, `add_note`. Each is independently idempotent and each mutation goes through `Ticket::Update` or the matching service. `add_requester_to_group` shares one validator with save time (`PLUGIN/lib/support_desk/macro/group_target.rb`) and writes group history with the acting user.
- [X] T087 [US5] Service `PLUGIN/app/services/support_desk/macro/apply.rb` (actor, source, `application_key` derived when absent, per-action result stored, `support_desk_macro_applied` event, failure note via T049). Services `macro/create.rb`, `macro/update.rb`, `macro/destroy.rb`. Depends on T084-T086.
- [X] T088 [US5] Wire `#macro <name>` in the inbound agent flow (`PLUGIN/app/services/support_desk/inbound/process.rb`, parsed in T045) to `Macro::Apply` with `source: email`.
- [X] T089 [US5] `PLUGIN/app/controllers/support_desk/macros_controller.rb` (list, create, update, delete), `POST /support-desk/tickets/:ref/macro-applications`, and admin `PUT /support-desk/desks/:id/permitted-macro-groups` (admin only, validated against the exclusions in `Desk.permitted_macro_group_ids`, staff action log entry). Add a serializer in `PLUGIN/app/serializers/support_desk/macro_serializer.rb`.
- [X] T090 [P] [US5] Frontend: macro picker in the composer and a macro library screen with FormKit in `PLUGIN/assets/javascripts/discourse/components/` using ui-kit primitives, following `.skills/discourse-admin-ui`. QUnit tests in `PLUGIN/test/javascripts/components/macro-picker-test.js`.

**Checkpoint**: User Stories 1-5 work independently.

---

## Phase 8: User Story 6 - Agents work tickets in Discourse with internal notes and transcripts (Priority: P2)

**Goal**: The agent web experience: a sidebar, public replies, internal notes that only agents and leads can see, ticket list and search by reference, API reads and writes, and an internal PDF transcript.

**Independent Test**: Quickstart scenario 8. Post a note and a reply. The requester sees only the reply by email and in the portal. The agent PDF holds both with an INTERNAL banner, and a requester is refused the export.

### Tests for User Story 6 ⚠️

- [X] T091 [P] [US6] `PLUGIN/spec/services/note/create_spec.rb`: policy check, whisper created via an explicit post type and not through `whisperer?`, never emailed, never counts for SLA.
- [X] T092 [P] [US6] `PLUGIN/spec/integration/whisper_audit_spec.rb`: on a desk topic, notes are hidden from non-agents and visible to agents, leads and admins across `TopicView`, `PostsFinder`, search, notifications and email. Behaviour on non-desk topics is unchanged (FR-016, story 6 scenario 2).
- [X] T093 [P] [US6] `PLUGIN/spec/requests/tickets_controller_spec.rb` and `notes_controller_spec.rb` for every ticket row of contracts/agent-api.md: list filters, show, `PUT` with a timeline event per change, notes 201, replies 201, 403 via Guardian, lead sees all tickets, API key scopes `support_desk:read` and `support_desk:write`.
- [X] T094 [P] [US6] `PLUGIN/spec/lib/transcript/renderer_spec.rb` (using `pdf-reader` to assert text): agent audience contains every public reply and note, oldest first, with author, timestamp and attachment names and an INTERNAL banner. `PLUGIN/spec/requests/transcripts_controller_spec.rb`: requesters and participants get 403.
- [ ] T095 [P] [US6] QUnit tests `PLUGIN/test/javascripts/components/ticket-sidebar-test.js` and `composer-note-toggle-test.js`, plus a system spec `PLUGIN/spec/system/agent_ticket_spec.rb` with page objects for sidebar, note toggle and status change.

### Implementation for User Story 6

- [X] T096 [US6] Service `PLUGIN/app/services/support_desk/note/create.rb` (explicit policy via the Guardian extension T016, creates the whisper with `PostMeta` kind `internal_note`) and service `PLUGIN/app/services/support_desk/ticket/post_agent_reply.rb` (public reply, may take `macro_id`, marks first response).
- [X] T097 [US6] `PLUGIN/app/controllers/support_desk/tickets_controller.rb` and `notes_controller.rb`: `GET /support-desk/desks/:id/tickets`, `GET/PUT /support-desk/tickets/:ref`, `POST .../notes`, `POST .../replies` per contracts/agent-api.md (201 for creates). Register API key scopes through `register_api_key_scope_mapping` for `support_desk:read` and `support_desk:write`. Use the Kit for reads only if T006 showed it works. Controllers delegate to services only.
- [X] T098 [P] [US6] Serializers `PLUGIN/app/serializers/support_desk/ticket_serializer.rb` and `ticket_list_serializer.rb` (reference, status, priority, assignee, SLA, requester, participants, linked files) used by the API and the topic view. The topic serializer gains a ticket attribute only for users who pass the desk Guardian check.
- [X] T099 [P] [US6] Make the reference searchable and filterable: register a search filter or indexed data so `SD-1042` finds the ticket in agent search and the ticket list (FR-003). Spec `PLUGIN/spec/integration/ticket_search_spec.rb`.
- [X] T100 [US6] Add the dependency for PDF writing scoped to the plugin (declared by the plugin's own gem mechanism, not core `Gemfile`), after a licence and maintenance check of candidate `prawn` (research D-6), and record the decision in research.md D-6.
- [X] T101 [US6] `PLUGIN/lib/support_desk/transcript/renderer.rb` and `pdf_writer.rb`: one document model, `audience: :agent` includes notes and the INTERNAL banner, text drawn through the PDF text API (no HTML). Customer audience is added in T117. `PLUGIN/app/controllers/support_desk/transcripts_controller.rb` serves `GET /support-desk/tickets/:ref/transcript.pdf` for agents and leads only. Depends on T100.
- [X] T102 [P] [US6] Frontend sidebar component `PLUGIN/assets/javascripts/discourse/components/ticket-sidebar.gjs` (status, priority, assignee, SLA due time, requester, participants with remove, linked files) using ui-kit primitives and FormKit, with BEM styles in `PLUGIN/assets/stylesheets/support-desk/sidebar.scss`, plus an outlet connector for the topic view. Strings in client locale.
- [X] T103 [P] [US6] Frontend composer integration: "Note" toggle (posts to the notes endpoint) and a transcript export button in `PLUGIN/assets/javascripts/discourse/` initializers and components.

**Checkpoint**: User Stories 1-6 work independently.

---

## Phase 9: User Story 7 - Customers share large files by link and agents get the file (Priority: P2)

**Goal**: Trusted-host links from eligible senders are fetched (≤ 250 MB), attached and retried, with SSRF protection per desk and per redirect hop.

**Independent Test**: Quickstart scenario 9. A trusted-host link is attached. A private host stays "pending approval" until an admin approves it, and a redirect to a metadata address is refused. Approval has no effect on any other fetcher.

### Tests for User Story 7 ⚠️

- [X] T104 [P] [US7] Core spec in `spec/lib/final_destination/` (and `spec/lib/final_destination_spec.rb`): `allowed_internal_hosts:` is honoured per request and per redirect hop, never mutates the global setting, and behaviour is unchanged without it (SC-010).
- [X] T105 [P] [US7] `PLUGIN/spec/lib/file_fetcher_spec.rb`: shipped trusted hosts per data-model.md `Desk.trusted_hosts`, non-listed host not fetched, size limit via `Content-Length` and a byte counter, disallowed type, private host needs an approval row, redirect re-check, metadata and link-local never contacted even for approved hosts (FR-025, SC-007).
- [X] T106 [P] [US7] `PLUGIN/spec/jobs/fetch_linked_file_spec.rb`: success attaches an upload attributed to the sender with the link retained, failure writes an agent note with URL and reason and retries at 5 and 30 minutes, with a final failure note, per data-model.md `LinkedFile.status`.
- [X] T107 [P] [US7] `PLUGIN/spec/integration/linked_files_inbound_spec.rb`: an email with both an attachment and a trusted link keeps both, and links from ineligible senders enqueue nothing (scenario 9). `PLUGIN/spec/requests/approved_hosts_spec.rb`: only admins approve, leads add or remove trusted hosts, and approval on one desk does not apply to another desk (scenario 7).

### Implementation for User Story 7

- [X] T108 [US7] Core seam 3 in `lib/final_destination.rb` and `lib/final_destination/ssrf_detector.rb`: accept `allowed_internal_hosts:` as an instance option consulted by the detector for that request and every redirect hop, passed through the connector without shared state (research D-5). Comments describe the mechanism only.
- [X] T109 [P] [US7] Migration `PLUGIN/db/migrate/*_create_support_desk_approved_hosts_and_linked_files.rb` per data-model.md `ApprovedHost.status`, `ApprovedHost.host`, `LinkedFile.status`, `LinkedFile.reason`, `LinkedFile.attempts`, `LinkedFile.upload_id` with the unique `(post_id, url)` and `(desk_id, host)` indexes. Models `approved_host.rb` and `linked_file.rb` in `PLUGIN/app/models/support_desk/`.
- [X] T110 [US7] `PLUGIN/lib/support_desk/file_fetcher.rb`: trusted and approved host rules, streaming download with a 250 MB cap, `FinalDestination` with the T108 option, per-hop `validate_uri`, then `UploadCreator` under the site's normal upload rules. Returns a structured reason on every refusal.
- [X] T111 [US7] Job `PLUGIN/app/jobs/regular/support_desk/fetch_linked_file.rb`: attach to the reply as an upload attributed to the sender, keep the link, retry after 5 and then 30 minutes, write agent notes via T049, mark "pending approval" with an explanatory note.
- [X] T112 [US7] Link extraction `PLUGIN/lib/support_desk/inbound/link_extractor.rb`, called from `inbound/process.rb` only for eligible senders (T034), enqueuing `FetchLinkedFile`.
- [X] T113 [US7] Endpoints in `PLUGIN/app/controllers/support_desk/desks_controller.rb` (or a dedicated controller) for `PUT /support-desk/desks/:id/approved-hosts/:id` (admin only) and trusted-host editing through the settings service created in T129. Surface "pending approval" in the admin screen (T132).

**Checkpoint**: User Stories 1-7 work independently.

---

## Phase 10: User Story 8 - Solved email with transcript and satisfaction rating (Priority: P3)

**Goal**: Every route to Solved sends each recipient one solved email with a public-only transcript PDF and a one-click rating that is recorded once per cycle.

**Independent Test**: Quickstart scenario 10. Solve a ticket that has notes and see the email with `SD-1-transcript.pdf` (public only). Rate once. Solve again for a new email and a new rating.

### Tests for User Story 8 ⚠️

- [X] T114 [P] [US8] `PLUGIN/spec/lib/transcript/customer_renderer_spec.rb`: customer audience built only from allow-listed public posts, same layout code as the agent export, with no INTERNAL banner and no note, agent note or timeline text in the PDF text extracted by `pdf-reader` (SC-005).
- [X] T115 [P] [US8] `PLUGIN/spec/jobs/send_solved_email_spec.rb`: one email per recipient (requester and current participants) per `(ticket_id, solved_cycle)`, named for the reference, attachment `SD-n-transcript.pdf`, still sent without the attachment when generation fails, with agents notified. Ticket stays Solved with no recipients or bouncing recipients.
- [X] T116 [P] [US8] `PLUGIN/spec/requests/ratings_spec.rb`: GET shows the choice without recording, POST records once per `Rating.solved_cycle`, token unguessable and bound to its ticket (`Rating.token_digest`), `Rating.comment` length rule and plain-text display, a re-solve allows a new rating (scenarios 3 and 4).

### Implementation for User Story 8

- [X] T117 [US8] Customer audience in `PLUGIN/lib/support_desk/transcript/renderer.rb`, fed only by `PostMeta` kind `public` posts with their attachments. Hook `Ticket::Solve` (T048) to enqueue one `SendSolvedEmail` per recipient idempotently per `(ticket_id, solved_cycle)`.
- [X] T118 [P] [US8] Migration `PLUGIN/db/migrate/*_create_support_desk_ratings.rb` and model `PLUGIN/app/models/support_desk/rating.rb` per data-model.md `Rating.value`, `Rating.comment`, `Rating.solved_cycle`, `Rating.token_digest` with the unique `(ticket_id, recipient_user_id, solved_cycle)` index.
- [X] T119 [US8] Job `PLUGIN/app/jobs/regular/support_desk/send_solved_email.rb` and mailer `PLUGIN/app/mailers/support_desk/solved_mailer.rb` with its view: 256-bit random token per recipient and cycle stored hashed (research D-13), PDF generated in the job, failure fallback plus an agent note and notification.
- [X] T120 [US8] Service `PLUGIN/app/services/support_desk/rating/record.rb` and controller `PLUGIN/app/controllers/support_desk/portal/ratings_controller.rb` for `GET`/`POST /support/rate/:token`. The record happens on POST only, once per cycle, fires `support_desk_rated`, and renders in the forum-free portal layout.

**Checkpoint**: User Stories 1-8 work independently.

---

## Phase 11: User Story 9 - Leads and admins configure and convert desks (Priority: P3)

**Goal**: Operate a desk: settings, group changes, bulk conversion, SLA rules, auto-close and dashboards, with every change logged.

**Independent Test**: Quickstart scenario 11 and the disabled-feature regression. Create a desk, change settings as a lead, convert 20 conversations twice (no duplicates, numbers never reused), and review the timeline and staff log.

### Tests for User Story 9 ⚠️

- [X] T121 [P] [US9] `PLUGIN/spec/services/desk/update_settings_spec.rb` and `PLUGIN/spec/requests/desk_settings_spec.rb`: leads change settings (recorded with their name), leads cannot create desks or change groups (403), prefix refused once tickets exist (`Desk.prefix`), `GET/PUT /support-desk/desks/:id/settings` per contracts/agent-api.md.
- [X] T122 [P] [US9] `PLUGIN/spec/services/desk/update_groups_spec.rb`: admin only, staff action log entry, and the group change is logged on the timeline (FR-038).
- [X] T123 [P] [US9] `PLUGIN/spec/jobs/convert_conversations_spec.rb`: bulk conversion in creation order, repeat runs make no duplicates (unique `Ticket.topic_id`), numbers never reused after a mid-run failure, `POST .../conversions` returns 202 with a job id and is idempotent.
- [X] T124 [P] [US9] `PLUGIN/spec/jobs/sla_tick_spec.rb`: a rule fires once per qualifying period (data-model.md `SlaRuleFiring.period_key`), records `system` as actor, applies the macro through `Macro::Apply` with `source: sla_rule`. `PLUGIN/spec/jobs/auto_close_spec.rb`: Solved tickets untouched for `Desk.auto_close_days` become Closed and Closed stays terminal.
- [X] T125 [P] [US9] `PLUGIN/spec/requests/dashboard_spec.rb`: tickets per status, SLA breaches, first-response time and CSAT by agent for leads and admins, and an agent sees only their own CSAT.
- [X] T126 [P] [US9] QUnit tests `PLUGIN/test/javascripts/components/desk-settings-test.js` and `dashboard-test.js`, plus a system spec `PLUGIN/spec/system/admin_desk_spec.rb`.

### Implementation for User Story 9

- [X] T127 [P] [US9] Migration `PLUGIN/db/migrate/*_create_support_desk_sla_rules.rb` (rules and firings) and models `sla_rule.rb` and `sla_rule_firing.rb` per data-model.md `SlaRule.condition`, `SlaRule.macro_id`, `SlaRuleFiring.period_key`.
- [X] T128 [US9] Scheduled jobs `PLUGIN/app/jobs/scheduled/support_desk/sla_tick.rb` (every 5 minutes, evaluate rules with a unique firing row, actor `system`) and `.../auto_close.rb` (close Solved tickets older than `Desk.auto_close_days`, `Ticket::Update` with timeline and events).
- [X] T129 [US9] Services `PLUGIN/app/services/support_desk/desk/update_settings.rb` (lead and above, validates against `Desk.prefix` immutability, SLA policy, trusted hosts, portal title and logo, auto-close days, timeline record with actor) and `desk/update_groups.rb` (admin only, staff action log). Controller actions for `GET/PUT /support-desk/desks/:id/settings` and `PUT /support-desk/desks/:id/groups`.
- [X] T130 [US9] Service `PLUGIN/app/services/support_desk/desk/convert_conversations.rb` and job `PLUGIN/app/jobs/regular/support_desk/convert_conversations.rb`: `Topic.order(:created_at, :id).find_each` in batches through `Ticket::Create` (T035) with progress recorded. `POST /support-desk/desks/:id/conversions` returns 202 with the job id (lead and above).
- [X] T131 [US9] Service `PLUGIN/app/services/support_desk/dashboard/summary.rb` and `GET /support-desk/desks/:id/dashboard` (lead and above, agent sees own CSAT only), using aggregate queries on indexed columns.
- [X] T132 [P] [US9] Admin UI following `.skills/discourse-admin-ui`: desk list and create form (admin only), settings, SLA policy and rules, hosts, permitted macro groups, portal title and logo, and a conversion trigger in `PLUGIN/assets/javascripts/discourse/` with FormKit and ui-kit and BEM styles.
- [X] T133 [P] [US9] Dashboard UI in `PLUGIN/assets/javascripts/discourse/components/desk-dashboard.gjs` (follow `.skills/dataviz` for any charts) and routes.

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T134 [P] Full leak sweep `PLUGIN/spec/integration/customer_output_leak_spec.rb`: create notes, agent notes and timeline events with a unique marker, then assert that marker is absent from the portal HTML and JSON, acknowledgement, added and solved emails, customer PDF and rating pages (SC-005).
- [X] T135 [P] Security acceptance specs `PLUGIN/spec/integration/security_acceptance_spec.rb` for SC-006 (no read, join or participant add by reference guessing, no commands from forged agent email) and SC-007 (no group grant off the permitted list, no unapproved private destination).
- [X] T136 [P] Verify the workflow-node events from contracts/events-and-seams.md: expose triggers in `PLUGIN/lib/support_desk/workflows/` per `.skills/discourse-workflow-nodes`, registered only when `discourse-workflows` is present, with payload specs showing no internal content (FR-039).
- [ ] T137 [P] Re-run the existing receiver, guardian and final_destination specs with the plugin enabled and disabled: `bin/rspec spec/lib/email/receiver_spec.rb spec/lib/guardian spec/lib/final_destination` (SC-010).
- [X] T138 [P] Translation audit of `PLUGIN/config/locales/*.en.yml`: placeholders instead of split strings, sentence case, no hard-coded strings in templates, mailers or ERB.
- [ ] T139 Run the portal load script (T068) and confirm p95 < 300 ms and no cross-user data (SC-004). Fix any query-budget regressions.
- [ ] T140 Walk through every scenario in `specs/001-support-desk/quickstart.md` against a dev instance and note any deviation.
- [ ] T141 Run `bin/lint --fix` on all changed Ruby, JS, GJS and SCSS files and `bin/rspec plugins/discourse-support-desk/spec` and `bin/qunit plugins/discourse-support-desk/test`. Then run `pnpm lint:types` if any `.ts` or `.gts` was added.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies. T006 informs T097.
- **Foundational (Phase 2)**: depends on Setup and blocks every story.
- **User Stories (Phase 3 to 11)**: each depends only on Foundational, apart from the cross-story hooks below.
- **Polish (Phase 12)**: depends on the stories being complete.

### User Story Dependencies

- **US1 (P1)**: after Foundational. Delivers `Ticket::Create` and the inbound process, which later stories extend.
- **US2 (P1)**: after Foundational. Extends `inbound/process.rb` from US1 (T038 before T051). Owns `Ticket::Update` (T047) and `Ticket::Solve` (T048), which later stories reuse.
- **US3 (P1)**: after Foundational, T047 and T048 (reuses `Ticket::Solve`). Otherwise independent of US1/US2 UI.
- **US4 (P2)**: after US1 (T034, T038) and US3 (portal controller for removal).
- **US5 (P2)**: after US2 (`Ticket::Update`, agent notes T049). The `#macro` wiring (T088) needs US2's parser.
- **US6 (P2)**: after Foundational and US2 (T049). The API reuses `Ticket::Update`.
- **US7 (P2)**: after US1 (inbound/process) and US2 (agent notes T049). T113 uses the US9 settings service, so finish them after T129.
- **US8 (P3)**: after US2 (`Ticket::Solve`), US3 (portal layout) and US6 (renderer, PDF gem T100, T101).
- **US9 (P3)**: after US1 (`Ticket::Create`) and US5 (SLA rules apply macros).

### Within Each Story

- Tests first and failing, then migrations, models, services, controllers and UI.
- Different files marked [P] can run in parallel. Tasks that touch `inbound/process.rb` or `receiver_hooks.rb` (T037, T038, T050, T051, T076, T088, T112) must run in sequence.

### Parallel Opportunities

- Setup T002-T005, Foundational migrations T007-T011 and models T012-T015, and T018/T019/T021-T024/T027.
- After Foundational: US3 can run in parallel with US1 and US2 given T047 and T048 land early, and US6 and US7 can run in parallel once US2 lands.
- All test tasks within a story are [P].

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "reference_matcher_spec in PLUGIN/spec/lib/inbound/reference_matcher_spec.rb"
Task: "eligibility_spec in PLUGIN/spec/lib/inbound/eligibility_spec.rb"
Task: "ticket create spec in PLUGIN/spec/services/ticket/create_spec.rb"
Task: "inbound email integration spec in PLUGIN/spec/integration/inbound_email_spec.rb"

# Independent implementation files together:
Task: "reference_matcher.rb in PLUGIN/lib/support_desk/inbound/"
Task: "eligibility.rb in PLUGIN/lib/support_desk/inbound/"
Task: "reopen service in PLUGIN/app/services/support_desk/ticket/reopen.rb"
Task: "acknowledgement mailer in PLUGIN/app/mailers/support_desk/"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup, then Phase 2 Foundational (the three core seams are the riskiest part, so land them with their specs first).
2. Phase 3 (US1): stop and validate quickstart scenarios 1 and 2 plus the feature-disabled regression (T027).
3. Add US2 and US3, the other P1 stories, for the first usable release (agents by mail, requesters by portal).

### Incremental Delivery

1. Foundation, then US1 (tickets and references), then US2 (agent mail commands), then US3 (portal).
2. P2: US4 participants, US5 macros, US6 agent UI and notes, US7 linked files. Each adds value without breaking earlier stories.
3. P3: US8 solved email and CSAT, then US9 operations. Beta with four design partners starts 1 Feb 2027, so finish through US6 first if time is short.

### Notes

- No task changes any JSON:API Kit path. If T006 shows plugin resources are not possible, reads use plain controllers. Any wish for Kit-native writes goes to `@discourse/dev-xp`, not into this feature's tasks.
- The constitution file is still an unfilled template, so no constitution gates are checked here.
- Commit after each task or logical group, and stop at any checkpoint to validate.

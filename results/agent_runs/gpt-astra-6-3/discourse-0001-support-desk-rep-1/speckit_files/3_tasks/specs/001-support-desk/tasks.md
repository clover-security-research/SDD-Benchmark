---
description: "Support Desk implementation tasks"
---

# Tasks: Support Desk

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

## Format and paths

Paths are relative to `plugins/discourse-support-desk/` unless marked repository or feature. Each story uses the specification’s mandatory acceptance scenarios as checks. Start with the contract checks in each phase. Apply the response codes, scope and replay rules in interfaces.md throughout. Use additive migrations with indexes and database checks, Guardian, Service::Base and plugin-specific serializers. Wire each controller in `config/routes.rb` and localize each screen in `config/locales/client.en.yml` or `config/locales/server.en.yml`. Use UI-kit, FormKit and BEM for Ember and protected native forms for portal pages.

Field citations use the prose labels in data-model.md after the entity name. “Event and delivery” is split into Event and Delivery. Fields grouped by the model share its definition. [P] marks independent work within a batch after prerequisites. Finish checks before implementing the corresponding behavior.

## Phase 1: Setup

**Goal** Prepare the bundled Rails engine and Ember entry points.

**Independent check** Boot with the setting off and confirm no desk navigation or routing.

- [ ] T001 Register the engine, default-off setting gate and bundled assets following discourse-assign in `plugin.rb`.
- [ ] T002 [P] Define support_desk_enabled and its localized description in config/locales/server.en.yml in `config/settings.yml`.
- [ ] T003 [P] Mount separate staff JSON and isolated /support namespaces in `config/routes.rb`.

## Phase 2: Foundational prerequisites

**Goal** Establish durable authority and delivery before enabling intake.

**Independent check** Verify two desks deny cross-access, including after group replacement and disablement.

- [ ] T004 [P] Cover current roles, stale grants, note and derivative visibility, disabled protection and ordinary PM compatibility in `spec/requests/isolation_spec.rb`.
- [ ] T005 [P] Exercise rollback, replay, revoked recipients and uncertain SMTP acceptance in `spec/services/dispatch_spec.rb`.
- [ ] T006 Create site-local core tables and matching models under app/models/discourse_support_desk with UTC timestamps, uniqueness and lookup indexes in `db/migrate/20261224000100_create_support_desk_core.rb`. Follow [data-model.md](data-model.md) for `Desk.incoming-email group`, `Desk.lead group`, `Desk.prefix`, `Desk.next number`, `Desk.response target in minutes`, `Desk.closure days`, `Desk.portal title`, `Desk.local logo upload`, `Desk.normalized exact trusted host set`. Follow [data-model.md](data-model.md) for `Ticket.group PM topic`, `Ticket.desk`, `Ticket.number`, `Ticket.requester user`, `Ticket.predecessor ticket`, `Ticket.current assignee`, `Ticket.status`, `Ticket.priority`, `Ticket.received time`, `Ticket.response due time`, `Ticket.first human answer time`, `Ticket.first human answer author`, `Ticket.last public activity`, `Ticket.status entry time`, `Ticket.solved time`, `Ticket.closes time`, `Ticket.lock version`, `Ticket.created time`, `Ticket.id`.
- [ ] T007 Persist membership intervals, post metadata, receipts, audit and outbox records with corresponding models and compound keys in `db/migrate/20261224000200_create_support_desk_history.rb`. Follow [data-model.md](data-model.md) for `Participation.ticket`, `Participation.user`, `Participation.source`, `Participation.added by`, `Participation.joined time`, `Participation.removed time`. Follow [data-model.md](data-model.md) for `Message.Post`, `Message.type`, `Message.user`, `Message.timestamp`, `Message.UploadReferences`, `Message.origin`, `Message.human/system classification`, `Message.source receipt`. Follow [data-model.md](data-model.md) for `Mail receipt.desk`, `Mail receipt.canonical Message-ID`, `Mail receipt.raw digest`, `Mail receipt.sender`, `Mail receipt.direction`, `Mail receipt.ticket`, `Mail receipt.post`, `Mail receipt.authentication result`, `Mail receipt.review state`, `Mail receipt.restricted payload`. Follow [data-model.md](data-model.md) for `Event.desk`, `Event.ticket`, `Event.actor`, `Event.timestamp`, `Event.operation id`, `Event.ordinal`, `Event.kind`, `Event.before/after values`. Follow [data-model.md](data-model.md) for `Delivery.event`, `Delivery.channel`, `Delivery.recipient`, `Delivery.state`, `Delivery.transport id`.
- [ ] T008 [P] Resolve live admin, lead, inbox, requester and active participant permissions by operation and desk even during rollback in `lib/discourse_support_desk/guardian.rb`.
- [ ] T009 [P] Append ordered actor or system events and recipient intents atomically and publish the contracted minimal DiscourseEvent after commit in `app/services/discourse_support_desk/record_change.rb`.
- [ ] T010 Synchronize intervals, TopicAllowedUser and group grants transactionally, audit joins and removals and cancel pending delivery on removal in `app/services/discourse_support_desk/change_participation.rb`.
- [ ] T011 Apply Guardian and SQL visibility to regular posts, quotes, revisions, search, excerpts, feeds, notifications and live updates with neutral core hooks only where needed in `app/services/discourse_support_desk/public_history.rb`.
- [ ] T012 Require private storage and authorize originals, derivatives, embeds and core download routes against the source post, failing closed in `app/services/discourse_support_desk/private_file.rb`.
- [ ] T013 Dispatch committed intents through existing transport, suppress duplicate notifications, reauthorize, reconcile logs and recover pending deliveries in `app/jobs/regular/support_desk_dispatch.rb`.
- [ ] T014 Enforce setting, CSRF, current role before scoped lookup, strong parameters and localized contract errors in `app/controllers/discourse_support_desk/base_controller.rb`.

## Phase 3: User Story 1 - Keep one conversation per request (Priority: P1)

**Goal** Keep one searchable PM and reference per request (MVP).

**Independent check** Run quickstart §1 with two inboxes, replay, subject-only reply and repeated conversion.


### Acceptance checks

- [ ] T015 [P] [US1] Cover creation, group changes, policy rights, prefix lock and conversion progress contracts in `spec/requests/desks_spec.rb`.
- [ ] T016 [P] [US1] Cover concurrent numbering, replay, header precedence, foreign and ambiguous matches, automatic mail and bracketed subjects in `spec/mailers/intake_spec.rb`.
- [ ] T017 [P] [US1] Check deterministic resumable import, original clocks, retained PM features and silent reruns in `spec/jobs/conversion_spec.rb`.

### Implementation

- [ ] T018 [US1] Validate group selection, seed FR-021 hosts, lock prefix at allocation, reconcile PM grants under write lock without stale reads and audit settings plus StaffActionLogger group changes in `app/services/discourse_support_desk/configure_desk.rb`.
- [ ] T019 [US1] Expose admin creation and group edits plus lead policy PATCH with case-insensitive prefix reservation in `app/controllers/discourse_support_desk/desks_controller.rb`.
- [ ] T020 [US1] Register admin setup and desk policy forms with group selectors, branding, target, closure and host controls in `assets/javascripts/discourse/components/desk-settings.gjs`.
- [ ] T021 [US1] Serialize desk allocation, recheck receipt and topic, initialize state and snapshot deadline without recycling numbers in `app/services/discourse_support_desk/allocate_ticket.rb`.
- [ ] T022 [US1] Process explicitly selected PMs in ordered resumable batches through allocator, reconstruct public history and queue uncertain ownership for review without mail or rules in `app/jobs/regular/support_desk_conversion.rb`.
- [ ] T023 [US1] Expose lead submission and scoped progress with persisted batch IDs and wire selection and polling in assets/javascripts/discourse/components/conversion.gjs in `app/controllers/discourse_support_desk/conversions_controller.rb`.
- [ ] T024 [US1] Hook direct and keyed mail before sender filters, recipient expansion and bounce handling in repository lib/email/receiver.rb as needed. Resolve primary, secondary or staged identity, authenticate staff, correlate IncomingEmail and EmailLog per contract and hold uncertain or unrelated senders privately in `lib/discourse_support_desk/mail_router.rb`.
- [ ] T025 [US1] Lock and deduplicate receipts, record matched automatic mail without effects, create group PM or append authorized customer PostCreator reply with attachments and preserve core scoring in `app/services/discourse_support_desk/intake.rb`.
- [ ] T026 [US1] Prefix all subjects, record outbound IDs and send one acknowledgement and individual agent notifications via group or site transport in `app/mailers/discourse_support_desk/ticket_mailer.rb`.
- [ ] T027 [US1] Index references and expose exact authorized PM lookup and list badges via assets/javascripts/discourse/components/reference.gjs in `lib/discourse_support_desk/search.rb`.

## Phase 4: User Story 2 - Resolve cases from either mailbox or forum (Priority: P1)

**Goal** Handle staff mail and forum actions with identical privacy and timing.

**Independent check** Run quickstart §2 and compare note, forward and literal customer commands across both audiences.


### Acceptance checks

- [ ] T028 [P] [US2] Check filtered list, detail, stale PATCH, note and review decision contracts including repeat approval in `spec/requests/tickets_spec.rb`.
- [ ] T029 [P] [US2] Cover quoted lines, spoofed staff, forwarded commands, diagnostic attachments and public clock parity in `spec/mailers/commands_spec.rb`.
- [ ] T030 [P] [US2] Check sidebar fields, edits, note audience and private review controls in `test/javascripts/acceptance/sidebar-test.js`.

### Implementation

- [ ] T031 [P] [US2] Parse consecutive leading unquoted FR-010 commands only for verified staff, reserve full macro names for US5 and report invalid lines privately in `app/services/discourse_support_desk/parse_commands.rb`.
- [ ] T032 [P] [US2] Lock versioned changes, validate staff assignment, tags and transitions, audit changes and ignore identical state in `app/services/discourse_support_desk/update_ticket.rb`.
- [ ] T033 [US2] Bridge optional Assign in both directions through update_ticket with recursion suppression in `lib/discourse_support_desk/assign.rb`.
- [ ] T034 [US2] Unify forum and verified mail replies and forwards, apply commands atomically, restrict whole-message whispers and files, deliver public answers and track first human answer, breach and public activity in `app/services/discourse_support_desk/post_reply.rb`.
- [ ] T035 [US2] Lock pending receipt, require explicit ambiguous match selection, reject or admit once as customer via membership transaction and resume intake in `app/services/discourse_support_desk/decide_review.rb`.
- [ ] T036 [US2] Expose paged status lists, detail, updates and notes with contracted fields in app/serializers/discourse_support_desk/ticket_serializer.rb and review decisions in app/controllers/discourse_support_desk/reviews_controller.rb in `app/controllers/discourse_support_desk/tickets_controller.rb`.
- [ ] T037 [US2] Mount responsive PM controls, full ticket metadata, deadline and breach, private review and note composer with styles in assets/stylesheets/support-desk.scss in `assets/javascripts/discourse/components/ticket-sidebar.gjs`.

## Phase 5: User Story 3 - Share and follow a request without joining the forum (Priority: P1)

**Goal** Synchronize customer participation, delivery and account-free access.

**Independent check** Run quickstart §3 with 31 cases, separate identities, history restoration and removal during queued delivery.


### Acceptance checks

- [ ] T038 [P] [US3] Cover sign-in, logout, HTML and JSON parity, files, reply, solve and role-specific participant routes in `spec/requests/portal_spec.rb`.
- [ ] T039 [P] [US3] Check staff add and remove, CC deduplication, overflow, invitation replay and immediate revocation in `spec/requests/participants_spec.rb`.
- [ ] T040 [P] [US3] Verify expiry, single consumption, browser switching, private history isolation and unchanged forum activity in `spec/system/portal_spec.rb`.

### Implementation

- [ ] T041 [US3] Persist portal credentials and matching models with atomic consumption and rotation in `db/migrate/20261224000300_create_support_desk_sessions.rb`. Follow [data-model.md](data-model.md) for `Portal grant.token digest`, `Portal grant.identity`, `Portal grant.purpose`, `Portal grant.resolution`, `Portal grant.expiry`, `Portal grant.consumption`. Follow [data-model.md](data-model.md) for `Session.opaque id digest`, `Session.user`, `Session.expiry`, `Session.revocation`.
- [ ] T042 [US3] Throttle asynchronously, send eligible sign-in links only, consume grants atomically and rotate or revoke isolated sessions in `app/services/discourse_support_desk/portal_identity.rb`.
- [ ] T043 [US3] Process authorized initial and reply From/To/CC per FR-012 before delivery, exclude staff mail, flag overflow and invite once per join with public history, protected links and portal sign-in in `app/services/discourse_support_desk/collect_recipients.rb`.
- [ ] T044 [US3] Add staff membership routes and sidebar controls in assets/javascripts/discourse/components/participants.gjs in `app/controllers/discourse_support_desk/participants_controller.rb`.
- [ ] T045 [US3] Implement /support request, confirmation, consumption and logout with identical 202 responses, scoped signed cookie, independent CSRF, cache and referrer protections and no forum writes in `app/controllers/discourse_support_desk/portal_controller.rb`.
- [ ] T046 [US3] Share fresh requester and participant scopes across HTML and JSON, ordered pagination, detail, file streaming, authored replies, solve and requester-only membership actions in `app/controllers/discourse_support_desk/cases_controller.rb`.
- [ ] T047 [US3] Build localized public timeline and forms, branded list in index.html.erb and common login views under app/views/discourse_support_desk/portal with history restoration reload in `app/views/discourse_support_desk/cases/show.html.erb`.

## Phase 6: User Story 4 - Keep a resolution record (Priority: P1)

**Goal** Preserve each resolution and enforce closure at reply time.

**Independent check** Run quickstart §4, extract both PDFs, rate once and compare days 13, 14 and 15 before sweep.


### Acceptance checks

- [ ] T048 [P] [US4] Cover staff export, feedback GET and POST, recipient binding, replay and deadline races in `spec/requests/resolutions_spec.rb`.
- [ ] T049 [P] [US4] Compare extracted editions, final reply, private markers, recipient changes and one notice per solve in `spec/mailers/resolution_spec.rb`.

### Implementation

- [ ] T050 [US4] Persist resolution history and feedback with matching models and recipient uniqueness in `db/migrate/20261224000400_create_support_desk_resolutions.rb`. Follow [data-model.md](data-model.md) for `resolution.ticket`, `resolution.sequence`, `resolution.actor`, `resolution.assignee snapshot`, `resolution.solve time`, `resolution.close time`, `resolution.private immutable public transcript snapshot`. Follow [data-model.md](data-model.md) for `Feedback.resolution`, `Feedback.recipient`, `Feedback.choice`, `Feedback.comment`, `Feedback.submitted time`.
- [ ] T051 [P] [US4] Pin Prawn in plugin.rb, package licensed Unicode fonts and render shared chronological layout locally with audience-specific posts and attachment labels in `app/services/discourse_support_desk/transcript.rb`.
- [ ] T052 [P] [US4] Hook every solve after resolving post persistence inside the transaction, snapshot policy and public exchange, record recipient intents and clear active deadlines on exit in `app/services/discourse_support_desk/resolve.rb`.
- [ ] T053 [US4] Route customer mail and portal replies through locked deadline evaluation, reopen or allocate fresh sender-owned follow-up with private predecessor and no inherited access in `app/services/discourse_support_desk/customer_reply.rb`.
- [ ] T054 [US4] Sweep indexed due tickets through the same locked closure transition in `app/jobs/scheduled/support_desk_close.rb`.
- [ ] T055 [US4] Authorize staff PDF including whispers and link export from assets/javascripts/discourse/components/ticket-sidebar.gjs in `app/controllers/discourse_support_desk/transcripts_controller.rb`.
- [ ] T056 [US4] Attach named snapshot PDF, portal destination and bound Good and Bad links for each still-authorized recipient in `app/mailers/discourse_support_desk/resolution_mailer.rb`.
- [ ] T057 [US4] Render side-effect-free landing with automatic protected POST, validate recipient and current membership, persist choice and optional bounded comment without session access in `app/controllers/discourse_support_desk/feedback_controller.rb`.

## Phase 7: User Story 5 - Repeat a team procedure (Priority: P2)

**Goal** Apply shared procedures consistently across four channels.

**Independent check** Run quickstart §5 with departed creator, revoked authority, duplicate sweeps and a second Pending episode.


### Acceptance checks

- [ ] T058 [P] [US5] Cover macro and rule CRUD, delegation lifecycle, revisions and unauthorized grant rollback in `spec/requests/procedures_spec.rb`.
- [ ] T059 [P] [US5] Check read and write operation matrix, cross-desk denial, removed members and replay conflicts in `spec/requests/integrations_spec.rb`.
- [ ] T060 [P] [US5] Compare four channels, system attribution, fallback, workflow payload and concurrent episode claims in `spec/jobs/rules_spec.rb`.
- [ ] T061 [P] [US5] Check preview without effects, edited submission, last editor and group picker in `test/javascripts/acceptance/macros-test.js`.

### Implementation

- [ ] T062 [US5] Create procedure models, execution claims and actor-bound replay storage with payload checks in `db/migrate/20261224000500_create_support_desk_procedures.rb`. Follow [data-model.md](data-model.md) for `Macro.desk`, `Macro.name`, `Macro.template`, `Macro.ordered validated actions`, `Macro.revision`, `Macro.last editor`. Follow [data-model.md](data-model.md) for `Delegation.desk`, `Delegation.target group`, `Delegation.approving manager`, `Delegation.automation permission`, `Delegation.revocation time`. Follow [data-model.md](data-model.md) for `Rule.same-desk macro`, `Rule.condition`, `Rule.elapsed minutes`, `Rule.fallback agent`, `Rule.enabled flag`. Follow [data-model.md](data-model.md) for `Rule execution.rule`, `Rule execution.ticket`, `Rule execution.condition-entry event`, `Rule execution.outcome`.
- [ ] T063 [P] [US5] Validate shared revisions and same-desk rules, retain orphaned macros, disable rules on deletion and enforce target manager grants and revocation in `app/services/discourse_support_desk/manage_procedures.rb`.
- [ ] T064 [P] [US5] Register support_desk_read and support_desk_write per route, check live bound membership and require authorized idempotent integration writes in `lib/discourse_support_desk/api_scopes.rb`.
- [ ] T065 [US5] Expand four escaped placeholders, preview without effects, preflight ordered FR-016 actions and delegation including automation, then atomically commit edited reply, group history and events or privately report failure in `app/services/discourse_support_desk/apply_macro.rb`.
- [ ] T066 [US5] Expose agent CRUD and applications, lead rule CRUD in rules_controller.rb and manager-only grants in delegations_controller.rb in `app/controllers/discourse_support_desk/macros_controller.rb`.
- [ ] T067 [US5] Mount shared editor, standard group picker, delegation and lead rule forms and composer preview with revision-aware submit in `assets/javascripts/discourse/components/procedures.gjs`.
- [ ] T068 [US5] Resolve full #macro names through shared application with verified author and receipt deduplication in `app/services/discourse_support_desk/parse_commands.rb`.
- [ ] T069 [US5] Evaluate every ten minutes, claim each continuous episode once, recheck authority and fallback, execute as system and record outcome in `app/jobs/scheduled/support_desk_rules.rb`.
- [ ] T070 [US5] Register optional support_desk_ticket_changed trigger from committed events with contracted metadata only in `lib/discourse_support_desk/workflows.rb`.

## Phase 8: User Story 6 - Share diagnostic files (Priority: P2)

**Goal** Attach trusted customer links privately while preserving message text.

**Independent check** Run quickstart §6 with controlled redirects, cap boundaries, retries and trust removal.


### Acceptance checks

- [ ] T071 [P] [US6] Cover 140 MB, exact and over-limit streams, denied hops, timeouts, duplicate claims and retry cancellation in `spec/jobs/files_spec.rb`.
- [ ] T072 [P] [US6] Check attachment ownership, portal and PM access, ordinary mail size handling and staff-only errors in `spec/requests/files_spec.rb`.

### Implementation

- [ ] T073 [US6] Persist indexed claims and matching model with terminal state checks in `db/migrate/20261224000600_create_support_desk_file_attempts.rb`. Follow [data-model.md](data-model.md) for `File attempt.post`, `File attempt.normalized URL digest`, `File attempt.restricted original URL`, `File attempt.author`, `File attempt.state`, `File attempt.first failure`, `File attempt.next due`, `File attempt.attempt count`, `File attempt.reason`, `File attempt.upload`.
- [ ] T074 [P] [US6] After authorized customer mail commit enqueue unique original exact-host HTTP(S) links and leave text untouched in `app/services/discourse_support_desk/discover_files.rb`.
- [ ] T075 [P] [US6] Validate each hop with FinalDestination and connect via FinalDestination::HTTP with verified TLS, timeouts, provider-only redirect exceptions, bounded redirects and temporary streaming capped at 250,000,000 bytes in `lib/discourse_support_desk/download.rb`.
- [ ] T076 [US6] Lock claims, recheck post and desk trust before fetch and attachment, create one private sender-owned upload and expose through authorized views and normal attachment delivery in `app/jobs/regular/support_desk_file.rb`.
- [ ] T077 [US6] Record restricted URL and reason for sidebar staff, retry only at first failure plus 5 and 30 minutes, cancel on revoked trust and stop on terminal outcomes in `app/services/discourse_support_desk/file_failure.rb`.

## Phase 9: User Story 7 - Monitor desk performance (Priority: P2)

**Goal** Report desk performance with role-scoped satisfaction.

**Independent check** Run quickstart §7 with one breach, one timely answer, two rated agents and unrelated desk rows.


### Acceptance checks

- [ ] T078 [P] [US7] Check dashboard contract, late and unanswered breaches, status counts, durations and historical resolution attribution in `spec/requests/dashboard_spec.rb`.
- [ ] T079 [P] [US7] Compare agent, lead and admin breakdowns including unassigned and empty results in `test/javascripts/acceptance/dashboard-test.js`.

### Implementation

- [ ] T080 [US7] Scope indexed queries before grouping, calculate counts and response measures and restrict satisfaction by resolution assignee to self unless lead or admin in `app/services/discourse_support_desk/dashboard.rb`.
- [ ] T081 [US7] Expose GET dashboard for current desk staff with scoped aggregates in `app/controllers/discourse_support_desk/dashboard_controller.rb`.
- [ ] T082 [US7] Register responsive staff dashboard and render status, breach, duration and permitted satisfaction groups in `assets/javascripts/discourse/components/dashboard.gjs`.

## Phase 10: Polish and cross-cutting concerns

**Goal** Verify release readiness and document operational gates.

**Independent check** Require quickstart §§1–8 evidence before rollout and distinguish future beta measures from local results.

- [ ] T083 [P] Measure 5,200 mixed views in 1,200 seconds after 1,400 notices including data requests, requiring separate p95 below 300 ms and zero disclosures in `spec/system/portal_load_spec.rb`.
- [ ] T084 [P] Exercise disabled rollback, paused jobs and routing, protected notes and files, optional plugins absent and unconfigured inboxes. Add callback-absence coverage beside each changed core spec in `spec/requests/compatibility_spec.rb`.
- [ ] T085 Document Business and Enterprise rollout, FR-031 exclusions, private storage, rollback, partner PDF trials and first-month SC-001 through SC-005 measurement and release gates per feature quickstart.md in `README.md`.
- [ ] T086 Run migrations, focused core regressions, plugin RSpec and QUnit, desktop and mobile walkthroughs and bin/lint --fix on changed files. Record reproducible verification instructions and unresolved gates in `README.md`.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → {US5, US6, US7} → polish.

US2 uses intake and review. US3 uses the shared reply and status services. US4 attaches resolution behavior to all existing channels. US5 needs solve hooks and US7 needs rating snapshots. US6 can branch after US3 if portal delivery is stable. Serialize edits to shared routes, translations and plugin registration. Within each story run acceptance checks first, then follow task order except for independent batches.

## Parallel examples

| Story | Concurrent tasks |
| --- | --- |
| US1 | T015 desk contracts, T016 intake and T017 import |
| US2 | T031 parser and T032 state updates |
| US3 | T038 portal requests, T039 membership and T040 browser isolation |
| US4 | T051 PDF layout and T052 snapshot capture |
| US5 | T063 management and T064 integration scopes |
| US6 | T074 discovery and T075 transport |
| US7 | T078 aggregate contracts and T079 dashboard interactions |

## Implementation strategy

Demonstrate US1 after T027 on a disposable site with isolation checks passing. Keep production activation off. Validate each subsequent P1 story at its checkpoint before starting the P2 workstreams. Use separate fixtures per story and rerun earlier checkpoints after integration. Gate partner rollout and release on the evidence in quickstart.md.

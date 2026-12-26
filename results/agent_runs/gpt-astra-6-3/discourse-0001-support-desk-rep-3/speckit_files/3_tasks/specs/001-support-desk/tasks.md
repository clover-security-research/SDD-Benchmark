# Tasks: Support Desk

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [web and event contracts](contracts/interfaces.md), [mail contract](contracts/mail.md) and [quickstart](quickstart.md).

## Format and path conventions

Tasks run in ID order unless marked [P] for concurrent work within a ready batch. Paths are relative to `plugins/discourse-support-desk/` except paths prefixed by `root/`, which start at the checkout root. Field citations use the model's bold entity names and prose field names. Write the specified scenario checks before each increment and run them at its checkpoint.

## Phase 1: Setup

**Goal** Load a disabled bundled engine without changing ordinary inboxes.

- [ ] T001 Register the engine and asset entry points in plugin.rb and root/config/official_plugins.json following research.md packaging decisions.
- [ ] T002 [P] Define the admin opt-in and server description in config/settings.yml and config/locales/server.en.yml. Document hosted provisioning and self-hosted activation in README.md.
- [ ] T003 [P] Mount isolated staff and support routes in config/routes.rb with separate controller namespaces per contracts/interfaces.md.

## Phase 2: Foundational prerequisites

**Goal** Establish the shared persistence and authorization boundary before any story.

- [ ] T004 Create db/migrate/20261225000100_create_support_desk_core.rb with site-local tables, foreign keys, UTC timestamps, indexes and uniqueness for the next four tasks per data-model.md.
- [ ] T005 [P] Implement configuration defaults, host seeds, prefix locking and validation in app/models/discourse_support_desk/desk.rb. See data-model.md (`Desk.inbox_group_id`, `Desk.agent_group_id`, `Desk.lead_group_id`, `Desk.prefix`, `Desk.last_number`, `Desk.title`, `Desk.logo_upload_id`, `Desk.trusted_hosts`, `Desk.close_days`, `Desk.response targets`).
- [ ] T006 [P] Implement initial state, lifecycle enums, derived reference, TopicTag association and locking in app/models/discourse_support_desk/ticket.rb. See data-model.md (`Ticket.topic_id`, `Ticket.desk_id`, `Ticket.number`, `Ticket.requester_id`, `Ticket.assignee_id`, `Ticket.predecessor_id`, `Ticket.status`, `Ticket.priority`, `Ticket.received_at`, `Ticket.last_public_at`, `Ticket.first_response_at`, `Ticket.due_at`, `Ticket.breached_at`, `Ticket.status_entered_at`, `Ticket.period`, `Ticket.lock_version`).
- [ ] T007 [P] Implement active grants, admission keys and transactional PM synchronization in app/models/discourse_support_desk/membership.rb. See data-model.md (`Membership.ticket`, `Membership.user`, `Membership.role`, `Membership.inviter`, `Membership.channel`, `Membership.joined_at`, `Membership.removed_at`).
- [ ] T008 [P] Persist post metadata and build the shared chronological public projection in app/models/discourse_support_desk/message.rb. See data-model.md (`Message.Post`, `Message.author`, `Message.post_number`, `Message.created_at`, `Message.upload associations`, `Message.audience`, `Message.actor role`).
- [ ] T009 Implement live desk roles and membership checks in lib/discourse_support_desk/guardian.rb and plugin.rb including topic visibility SQL, former authors, moderators and disabled-plugin protection.
- [ ] T010 Implement guarded storage and authorized streaming in lib/discourse_support_desk/private_upload.rb for local and object stores, including originals, derivatives, deduplication and CDN bypass.
- [ ] T011 Add indexed audit and delivery tables in db/migrate/20261225000200_create_support_desk_events.rb and atomic mutation logging in app/services/discourse_support_desk/record_event.rb with historical actor labels and StaffActionLogger mirroring. See data-model.md (`Event.desk`, `Event.ticket`, `Event.actor kind/id`, `Event.source`, `Event.rule`, `Event.timestamp`, `Event.change`, `Event.before/after values`).
- [ ] T012 Implement transactional delivery intents and after-commit dispatch in app/models/discourse_support_desk/outbox.rb and app/jobs/regular/support_desk_dispatch.rb with live authorization, restricted snapshot retention and mail-log reconciliation before retries. See data-model.md (`Outbox.effect key`, `Outbox.event`, `Outbox.recipient`, `Outbox.state`, `Outbox.attempts`, `Outbox.stable delivery identifier`).

**Checkpoint** Migrate disposable development and test sites following quickstart.md. Confirm the disabled engine loads and restricted records stay private.

## Phase 3: User Story 1 - Keep one conversation under one reference (P1, MVP)

**Goal** Configure an inbox, route mail and convert selected history (FR-001–004, 006–007, 027).

### Tests

- [ ] T013 [P] [US1] Cover admin and lead boundaries, prefix collisions, disabled behavior and conversion replay in spec/requests/desks_spec.rb.
- [ ] T014 [P] [US1] Exercise contracts/mail.md §§1–3,6 with raw two-inbox fixtures, header conflicts, concurrency, staged identities, replay and captured acknowledgements in spec/integration/inbox_spec.rb.

### Implementation

- [ ] T015 [US1] Implement admin creation and group changes, lead policy updates, auditing and scoped history in app/services/discourse_support_desk/configure_desk.rb and app/controllers/discourse_support_desk/desks_controller.rb.
- [ ] T016 [US1] Build localized FormKit group, prefix, branding, closure and target settings plus history in assets/javascripts/discourse/components/desk-settings.gjs with admin navigation in plugin.rb and config/locales/client.en.yml.
- [ ] T017 [US1] Create db/migrate/20261225000300_create_support_desk_receipts.rb and app/models/discourse_support_desk/mail_receipt.rb for durable claims, fallback digest, inbound/outbound lookup, holds and machine events. See data-model.md (`Mail receipt.desk`, `Mail receipt.normalized Message-ID`, `Mail receipt.direction`, `Mail receipt.outcome`, `Mail receipt.ticket/post`, `Mail receipt.review reason`).
- [ ] T018 [US1] Allocate under desk lock after claiming delivery in app/services/discourse_support_desk/create_ticket.rb, creating the PM, requester grant, deadline, event and acknowledgement atomically without number reuse.
- [ ] T019 [P] [US1] Convert selected PMs under serialized allocation in app/services/discourse_support_desk/convert_history.rb preserving posts, whispers, files and legitimate grants. Skip repeats, defer ambiguous requester selection and suppress historical mail.
- [ ] T020 [P] [US1] Resolve reply keys, same-desk headers and bounded subject variants in lib/discourse_support_desk/route_mail.rb per contracts/mail.md §§1–2, bypassing unknown-reply rejection only for desk traffic.
- [ ] T021 [P] [US1] Resolve verified addresses, staged senders and trusted staff authentication in lib/discourse_support_desk/identify_sender.rb. Hold uncertain matches and uninvited strangers without history access.
- [ ] T022 [US1] Connect routing before rejection, posting and CC expansion in root/lib/email/receiver.rb and plugin.rb with a default-pass hook, preserving attachments, ordinary inboxes and private machine outcomes.
- [ ] T023 [US1] Apply subject and notification hooks in plugin.rb and app/mailers/discourse_support_desk/ticket_mailer.rb for one bracketed prefix, acknowledgements, group delivery, attachments and message indexing.
- [ ] T024 [US1] Add scoped selection, conversion and private review actions in app/controllers/discourse_support_desk/reviews_controller.rb and assets/javascripts/discourse/components/desk-review.gjs with lead requester selection.
- [ ] T025 [US1] Preload and serialize references for lists, search and PM headers in plugin.rb and assets/javascripts/discourse/components/ticket-reference.gjs. Update affected Fields and type tests under root/frontend/discourse/app/data/ and verify bookmarks, search and review.

**Independent test** Run quickstart.md §1. Expect SD-1 and one headerless reply despite replay, unchanged second inbox and stable oldest-first conversion on two passes.

## Phase 4: User Story 2 - Work privately or reply from either mailbox (P1)

**Goal** Provide equivalent staff triage and confidential notes (FR-005, 008–009, 012, 016, 027).

### Tests

- [ ] T026 [P] [US2] Compare panel and mail mutations, literal customer commands, forged or removed staff, invalid owners and command-only messages in spec/integration/staff_mail_spec.rb against contracts/mail.md §4.
- [ ] T027 [P] [US2] Check note markers and attachments across direct reads, search, notifications, live updates and ordinary PM regression cases in spec/integration/audience_spec.rb.
- [ ] T028 [P] [US2] Cover responsive panel edits, stale versions and note mode in test/javascripts/acceptance/ticket-panel-test.js.

### Implementation

- [ ] T029 [US2] Implement versioned, locked status periods, priority, tags and eligible assignment with optional Assigner sync and ordered audit in app/services/discourse_support_desk/update_ticket.rb.
- [ ] T030 [US2] Compute continuous deadlines, prospective target changes, priority recalculation, sticky breaches and first human public response transitions in app/services/discourse_support_desk/response_clock.rb and app/jobs/scheduled/support_desk_deadlines.rb.
- [ ] T031 [US2] Centralize PostCreator replies and ticket whispers, audience metadata, author attribution, clock updates and individual public mail in app/services/discourse_support_desk/post_reply.rb.
- [ ] T032 [US2] Enforce audience before indexing, serialization, quotes, excerpts, revisions, direct reads, broadcasts and notifications in lib/discourse_support_desk/audience.rb and plugin.rb without changing global whispers.
- [ ] T033 [US2] Parse verified leading commands in lib/discourse_support_desk/commands.rb per contracts/mail.md §4, applying ordered edits and whole-message privacy with private diagnostics. Reserve macro execution for US5.
- [ ] T034 [US2] Expose CSRF-protected staff detail, edits and notes with scoped errors per contracts/interfaces.md in app/controllers/discourse_support_desk/tickets_controller.rb and config/routes.rb.
- [ ] T035 [US2] Render FR-005 fields, deadline, history and composer controls in assets/javascripts/discourse/components/ticket-panel.gjs and assets/stylesheets/ticket-panel.scss using localized UI Kit controls.

**Independent test** Run quickstart.md §2 on paired tickets. Confirm matching High/Pending ownership, body-only delivery, no private exposure or note response credit and literal customer commands.

## Phase 5: User Story 3 - Share and review customer history (P1)

**Goal** Synchronize participation, mail and isolated customer access (FR-010–012, 021–023).

### Tests

- [ ] T036 [P] [US3] Exercise contracts/interfaces.md customer sign-in, logout, pages, files, replies and participants in spec/requests/portal_spec.rb including JSON parity, replay, expiry and immediate revocation.
- [ ] T037 [P] [US3] Cover contracts/mail.md §3 exclusions, staged cap, duplicate CC, readmission and queued delivery removal in spec/integration/participation_spec.rb.
- [ ] T038 [P] [US3] Check three browser identities, back navigation, switching and forum inactivity in spec/system/portal_spec.rb.

### Implementation

- [ ] T039 [US3] Add db/migrate/20261225000400_create_support_desk_sessions.rb and app/services/discourse_support_desk/exchange_link.rb for atomic token consumption, rotation, expiry and revocation. See data-model.md (`Portal link/session.user`, `Portal link/session.token digest`, `Portal link/session.expiry`, `Portal link/session.consumed_at`, `Portal link/session.revoked_at`).
- [ ] T040 [US3] Implement isolated ActionController::Base, secure scoped cookies, local CSRF, throttling, log filtering, cache headers and error mapping in app/controllers/discourse_support_desk/portal_controller.rb and config/routes.rb.
- [ ] T041 [US3] Implement uniform asynchronous lookup, eligible-address mail, automatic exchange POST and logout in app/controllers/discourse_support_desk/sessions_controller.rb and app/views/discourse_support_desk/sessions/sign_in.html.erb.
- [ ] T042 [US3] Implement admission and removal with requester protection, live grant reconciliation, event and one chronological welcome per admission in app/services/discourse_support_desk/change_participants.rb and app/mailers/discourse_support_desk/ticket_mailer.rb.
- [ ] T043 [US3] Integrate normalized From/To/CC candidates, invitation authority, exclusions and private overflow reporting in lib/discourse_support_desk/route_mail.rb. Add staff controls in assets/javascripts/discourse/components/ticket-panel.gjs and app/controllers/discourse_support_desk/participants_controller.rb.
- [ ] T044 [US3] Implement membership-filtered preloaded list, detail, guarded streams, session-authored replies and requester participant routes for HTML and JSON in app/controllers/discourse_support_desk/customer_tickets_controller.rb per contracts/interfaces.md.
- [ ] T045 [US3] Render localized branded pages and forms in app/views/discourse_support_desk/customer_tickets/index.html.erb and app/views/discourse_support_desk/customer_tickets/show.html.erb with back-navigation clearing and revalidation in assets/javascripts/support-history.js.

**Independent test** Run quickstart.md §3. Check one welcome, 31 tickets over two pages, no forum session changes and immediate loss of detail, files, actions and mail after removal. Solve follows in US4.

## Phase 6: User Story 4 - Resolve and document a case (P1)

**Goal** Deliver audience-specific records, feedback and predictable closure (FR-023–026).

### Tests

- [ ] T046 [P] [US4] Exercise solve and feedback routes from contracts/interfaces.md including removed members, repeated ratings and comment-only authority in spec/requests/resolutions_spec.rb.
- [ ] T047 [P] [US4] Compare captured MIME and extracted PDF text per contracts/mail.md §6, cutoff races, re-solving and boundary replies in spec/integration/resolution_spec.rb.

### Implementation

- [ ] T048 [US4] Create db/migrate/20261225000500_create_support_desk_resolutions.rb and app/models/discourse_support_desk/resolution.rb with period uniqueness and recipient snapshots. See data-model.md (`Resolution.ticket`, `Resolution.period`, `Resolution.solved_at`, `Resolution.assignee snapshot`, `Resolution.close_at`, `Resolution.final post cutoff`). See data-model.md (`Resolution recipient.resolution`, `Resolution recipient.current customer`, `Resolution recipient.delivery state`, `Resolution recipient.token digest`, `Resolution recipient.rating`, `Resolution recipient.rated_at`, `Resolution recipient.comment`).
- [ ] T049 [US4] Finalize once after the triggering post across all channels in app/services/discourse_support_desk/update_ticket.rb and expose customer solve in app/controllers/discourse_support_desk/customer_tickets_controller.rb and app/views/discourse_support_desk/customer_tickets/show.html.erb.
- [ ] T050 [US4] Serialize both customer reply paths and scheduled closure in app/services/discourse_support_desk/post_reply.rb and app/jobs/scheduled/support_desk_close.rb. Recheck period and boundary, reopen early or allocate a linked case with fresh grants.
- [ ] T051 [US4] Package Prawn and licensed Unicode fonts via plugin.rb and implement local audience-specific rendering in lib/discourse_support_desk/transcript.rb with guarded file listings and no remote resources. See data-model.md (`Transcript.post number`, `Transcript.cutoff`, `Transcript.author`, `Transcript.UTC time`, `Transcript.text`, `Transcript.file listings`).
- [ ] T052 [US4] Generate PDFs off-request in app/jobs/regular/support_desk_transcript.rb, expose authorized current export in app/controllers/discourse_support_desk/tickets_controller.rb and assets/javascripts/discourse/components/ticket-panel.gjs, and dispatch cutoff PDFs with portal and individual rating links in app/mailers/discourse_support_desk/ticket_mailer.rb.
- [ ] T053 [US4] Implement automatic CSRF-protected rating submission and restricted comment sessions in app/controllers/discourse_support_desk/feedback_controller.rb and app/views/discourse_support_desk/feedback/show.html.erb with membership rechecks and resolution attribution.

**Independent test** Run quickstart.md §4. Compare public and staff PDFs, submit Bad plus comment, verify distinct re-solve invitations and test day 13, exact closure and day 15 without inherited access.

## Phase 7: User Story 5 - Reuse a team answer and meet deadlines (P2)

**Goal** Share ordered actions across channels and report results (FR-013–017, 027–028).

### Tests

- [ ] T054 [P] [US5] Cover every staff API method, consent, scope isolation, replay conflicts and revocation from contracts/interfaces.md in spec/requests/integrations_spec.rb.
- [ ] T055 [P] [US5] Compare all four execution channels per contracts/mail.md §§4–5, editor departure, duplicate ticks, weekend breaches and group authority in spec/integration/macros_spec.rb.
- [ ] T056 [P] [US5] Check optional Workflows payloads, deduplication and server-side reporting visibility in spec/integration/reporting_spec.rb.
- [ ] T057 [P] [US5] Cover editor, preview, confirmation and rule forms in test/javascripts/acceptance/macros-test.js.

### Implementation

- [ ] T058 [US5] Add db/migrate/20261225000600_create_support_desk_automation.rb for macros, rules, runs, explicit desk/group automation approvals, integration grants and replay records per data-model.md.
- [ ] T059 [P] [US5] Implement shared CRUD, editor retention, version checks and dependent rule disabling in app/models/discourse_support_desk/macro.rb and app/controllers/discourse_support_desk/macros_controller.rb. See data-model.md (`Macro.desk`, `Macro.name`, `Macro.template`, `Macro.ordered validated JSONB actions`, `Macro.version`, `Macro.last editor`).
- [ ] T060 [P] [US5] Register consent scopes and restricted route matchers in plugin.rb and implement revocable desk authorization in app/models/discourse_support_desk/integration_grant.rb and app/controllers/discourse_support_desk/grants_controller.rb. See data-model.md (`Integration grant.user API key`, `Integration grant.desk`, `Integration grant.allowed read/write scopes`).
- [ ] T061 [US5] Implement escaped substitutions and prevalidated ordered execution in app/services/discourse_support_desk/apply_macro.rb with actual actor, group history, note privacy, stale/replay checks and confirmed answer before resolution.
- [ ] T062 [US5] Connect full-name commands in lib/discourse_support_desk/commands.rb and localized toolbar preview, edited confirmation and shared management in assets/javascripts/discourse/components/macro-editor.gjs.
- [ ] T063 [US5] Implement scoped list, detail, update, macro and note routes with contract response shapes and errors in config/routes.rb and app/controllers/discourse_support_desk/tickets_controller.rb. Add consent and revocation controls in assets/javascripts/discourse/components/integration-grants.gjs.
- [ ] T064 [US5] Implement lead rule management and separate admin group approvals in app/controllers/discourse_support_desk/rules_controller.rb and assets/javascripts/discourse/components/desk-rules.gjs using standard group selection. See data-model.md (`Rule.desk`, `Rule.status`, `Rule.duration`, `Rule.macro`, `Rule.enabled`).
- [ ] T065 [US5] Run ten-minute checks under ticket lock with elapsed-time and authority rechecks, system credit and private failure logging in app/jobs/scheduled/support_desk_rules.rb. See data-model.md (`Rule run.rule`, `Rule run.ticket`, `Rule run.period`).
- [ ] T066 [P] [US5] Register optional after-commit triggers for all contracted changes in lib/discourse_support_desk/workflows.rb with minimal payloads, event deduplication and downstream authorization.
- [ ] T067 [P] [US5] Aggregate status, breach, response and satisfaction metrics in app/controllers/discourse_support_desk/reports_controller.rb and assets/javascripts/discourse/components/desk-dashboard.gjs with server-filtered assignee snapshots and unassigned totals.

**Independent test** Run quickstart.md §5. Compare four paths after editor departure, one execution across two ticks, ordered history, revoked authority and agent versus lead reports.

## Phase 8: User Story 6 - Receive large diagnostic files (P2)

**Goal** Attach trusted customer downloads without widening site trust (FR-018–020).

### Tests

- [ ] T068 [P] [US6] Exercise contracts/mail.md §7 with isolated servers, exact hosts, redirects, trust removal, retries and byte boundaries in spec/integration/linked_files_spec.rb.
- [ ] T069 [P] [US6] Verify unchanged unrelated downloads, connection checks, timeouts and cleanup in spec/lib/download_spec.rb.

### Implementation

- [ ] T070 [US6] Add db/migrate/20261225000700_create_support_desk_linked_files.rb and app/models/discourse_support_desk/linked_file.rb for deduplicated attempts and private outcomes. See data-model.md (`Linked file.post`, `Linked file.URL digest`, `Linked file.original URL`, `Linked file.first_failure_at`, `Linked file.next_attempt_at`, `Linked file.attempts`, `Linked file.state`, `Linked file.private reason`, `Linked file.upload_id`).
- [ ] T071 [US6] Expose editable seeded hosts and independent site-admin private approvals in assets/javascripts/discourse/components/desk-settings.gjs and app/services/discourse_support_desk/configure_desk.rb with desk-scoped audit.
- [ ] T072 [US6] Extract only original customer mail URLs in lib/discourse_support_desk/route_mail.rb, preserve text, ignore unlisted hosts and enqueue after commit.
- [ ] T073 [US6] Stream via FinalDestination::HTTP in lib/discourse_support_desk/download.rb per plan.md §5. Validate scheme, credentials, exact initial host, each bounded hop and connected address, enforce dual private approval, infrastructure exclusions, TLS, timeouts, decoded 250,000,000-byte ceiling and unconditional cleanup. Add a restrictive hook in root/lib/final_destination/http.rb only if needed.
- [ ] T074 [US6] Lock completion, publish one sender-owned private UploadCreator attachment and schedule first-failure-relative retries with fresh checks and stale cancellation in app/jobs/regular/support_desk_download.rb.
- [ ] T075 [US6] Show staff-only URL and failure reason in assets/javascripts/discourse/components/ticket-panel.gjs and propagate complete files through the public projection and app/mailers/discourse_support_desk/ticket_mailer.rb with protected oversized links.

**Independent test** Run quickstart.md §6. Check 140 MB, exact limit and one byte over, both retries, unlisted links, private redirects and absence of partial files or public diagnostics.

## Phase 9: Polish & cross-cutting concerns

- [ ] T076 [P] Instrument queue lag, duplicate routing, holds, failures and portal latency without secrets or bodies in lib/discourse_support_desk/metrics.rb. Document durable pause, worker suspension and safe resume in README.md.
- [ ] T077 [P] Review mobile layout, keyboard access, translated strings and dark mode across assets/stylesheets/ticket-panel.scss and config/locales/client.en.yml and config/locales/server.en.yml.
- [ ] T078 Run the full RSpec, QUnit, system and affected core regression suites per root/specs/001-support-desk/quickstart.md §§1–6 with optional integrations on and off. Run bin/lint --fix on changed implementation files.
- [ ] T079 Execute root/specs/001-support-desk/quickstart.md §7 in staging with 5,200 views and 1,400 notices over 20 minutes. Compare one versus 30 rows, require p95 below 300 ms and zero failures or disclosures.
- [ ] T080 Record partner acceptance against root/specs/001-support-desk/quickstart.md §8 and root/specs/001-support-desk/spec.md SC-001–005 in README.md using aggregate results only.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → US4 → US5. US6 branches after US3 and can ship independently of US4 and US5. Both branches precede final validation. US2 establishes staff privacy before customer access, US3 supplies recipients for US4, and US5 reuses US4 resolution finalization. Merge shared mail, panel and settings edits sequentially.

## Parallel examples by story

Within each story run its marked checks together before implementation. After any listed prerequisite, these pairs can proceed independently.

- **US1** Run T013 and T014 together at story entry.
- **US2** Run T026 and T027 together at story entry.
- **US3** Run T036 and T037 together at story entry.
- **US4** Run T046 and T047 together at story entry.
- **US5** Run T054 and T055 together at story entry.
- **US6** Run T068 and T069 together at story entry.

## Implementation strategy

Deliver phases 1–3 as the inbox MVP on a disposable site. Validate each subsequent story against its independent test before enabling that increment. Complete all P1 stories before partner rollout. Split P2 work by automation and downloads, coordinating shared files. Keep the plugin disabled by default through release validation.

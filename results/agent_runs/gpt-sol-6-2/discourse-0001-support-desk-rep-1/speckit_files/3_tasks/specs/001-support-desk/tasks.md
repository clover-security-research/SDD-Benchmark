---
description: "Implementation tasks for the bundled Support Desk plugin"
---

# Tasks: Support Desk

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [quickstart](quickstart.md).

**Organization**: Story phases provide independently verifiable increments. `[P]` identifies independent work in separate files after listed prerequisites. Use the repository skills required by AGENTS.md when implementing. Acceptance checks use the quickstart scenarios.

## Phase 1 — Setup

**Purpose**: Establish the bundled plugin and local enablement.

- [ ] T001 Register the bundled engine, disabled-by-default setting, and hosting-managed availability seam in `plugins/discourse-support-desk/plugin.rb`, `plugins/discourse-support-desk/about.json`, and `plugins/discourse-support-desk/config/settings.yml`; follow the bundled Solved layout.

- [ ] T002 Establish engine routing, staff asset entry points, and locale namespaces in `plugins/discourse-support-desk/config/routes.rb`, `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/support-desk.js`, and `plugins/discourse-support-desk/config/locales/server.en.yml`.

## Phase 2 — Foundational

**Purpose**: Establish persistent ticket identity, shared authorization, audit, and public history before wiring entry points.

- [ ] T003 Create desk and ticket tables, indexes, and models in `plugins/discourse-support-desk/db/migrate/20261208000001_create_support_desk_core.rb`, `plugins/discourse-support-desk/app/models/support_desk/desk.rb`, and `plugins/discourse-support-desk/app/models/support_desk/ticket.rb`. Implement the fields and table invariants in [data-model.md](data-model.md) for `Desk.inbox group`, `Desk.address`, `Desk.agent_group`, `Desk.lead_group`, `Desk.prefix`, `Desk.next_number`, `Desk.enabled`, `Desk.portal_title`, `Desk.portal_logo`, `Desk.trusted_destinations`, `Desk.priority_sla_targets`, `Desk.auto_close_duration`, `Desk.automation_identity`, `Ticket.desk`, `Ticket.PM topic`, `Ticket.number`, `Ticket.reference`, `Ticket.status`, `Ticket.priority`, `Ticket.eligible assignee`, `Ticket.requester user`, `Ticket.predecessor`, `Ticket.opened time`, `Ticket.public update time`, `Ticket.due time`, `Ticket.first staff response time`, and `Ticket.current_solve_cycle`. Field citations use snake_case for the descriptive field names in the model table.

- [ ] T004 [P] Implement the tables, models, and transactional recording/claiming in `plugins/discourse-support-desk/db/migrate/20261208000002_create_support_desk_audit.rb`, `plugins/discourse-support-desk/app/models/support_desk/ticket_event.rb`, `plugins/discourse-support-desk/app/models/support_desk/delivery_intent.rb`, and `plugins/discourse-support-desk/app/jobs/regular/support_desk_dispatch_delivery.rb`. Apply [data-model.md](data-model.md) to `Ticket event.ticket`, `Ticket event.desk`, `Ticket event.actor_identity`, `Ticket event.actor_kind`, `Ticket event.origin`, `Ticket event.timestamp`, `Ticket event.event_type`, `Ticket event.changes`, `Ticket event.outcome`, `Ticket event.operation_key`, `Delivery intent.event`, `Delivery intent.cycle`, `Delivery intent.operation`, `Delivery intent.recipient`, `Delivery intent.job_key`, `Delivery intent.delivery_state`, and `Delivery intent.retry_metadata`. Schedule after commit, reconcile mail retries by stable Message-ID, and recheck delivery eligibility.

- [ ] T005 [P] Implement participant persistence and shared current desk/customer policies in `plugins/discourse-support-desk/db/migrate/20261208000003_create_support_desk_participants.rb`, `plugins/discourse-support-desk/app/models/support_desk/participant.rb`, and `plugins/discourse-support-desk/lib/support_desk/ticket_policy.rb`. Apply [data-model.md](data-model.md) to `Participant.ticket`, `Participant.canonical_user`, `Participant.added_by`, `Participant.source`, `Participant.joined_time`, and `Participant.removed_time`, including implicit requester access and transactional ticket-owned PM grants.

- [ ] T006 Implement an oldest-first public post and attachment projection in `plugins/discourse-support-desk/lib/support_desk/public_history.rb` for reuse by mail, portal, and transcripts, filtering source visibility and scoping file metadata to the recipient.

## Phase 3 — User Story 1 · Receive and work a support ticket (P1 · MVP)

**Goal**: Accept email into the existing group inbox with a stable reference and staff controls.

**Independent test**: Enable a desk, send and replay an email, reply by subject reference without headers, then send a public reply and internal note. Verify one ticket, reference-prefixed outgoing mail, and private notes.

### Implementation

- [ ] T007 [US1] Implement minimal admin desk creation and role/group audit in `plugins/discourse-support-desk/app/controllers/support_desk/admin/desks_controller.rb`, `plugins/discourse-support-desk/app/services/support_desk/save_desk.rb`, `plugins/discourse-support-desk/admin/assets/javascripts/discourse/templates/support-desk/desks.gjs`, and `plugins/discourse-support-desk/config/routes.rb`; support creating, enabling, and configuring the inbox, lead group and prefix.

- [ ] T008 [P] [US1] Implement desk-locked creation and shared allocation in `plugins/discourse-support-desk/app/services/support_desk/create_ticket.rb` and `plugins/discourse-support-desk/app/services/support_desk/allocate_reference.rb`; preserve the existing PM and make reprocessed intake idempotent.

- [ ] T009 [P] [US1] Implement shared staff field edits, public replies, notes, and first-response tracking in `plugins/discourse-support-desk/app/services/support_desk/update_ticket.rb` and `plugins/discourse-support-desk/app/services/support_desk/post_message.rb`. Emit attributed events and reuse existing assignment integration and PostCreator.

- [ ] T010 [US1] Wire same-desk reply and intake in `plugins/discourse-support-desk/lib/support_desk/inbound_mail.rb` and `lib/email/receiver.rb`, intercepting ticket routing before generic matching or unknown-sender grants. Apply the email contract for header precedence, ambiguity, canonical sender identity, and isolated fallback intake.

- [ ] T011 [P] [US1] Prefix ticket subjects while preserving transport and reply addressing in `plugins/discourse-support-desk/lib/support_desk/ticket_mail.rb` and `lib/email/sender.rb`; send the normal new-ticket acknowledgement with the allocated reference.

- [ ] T012 [US1] Apply topic-aware note authorization and reference lookup in `plugins/discourse-support-desk/lib/support_desk/staff_access.rb`, `lib/guardian.rb`, `lib/search.rb`, `app/serializers/post_serializer.rb`, and `app/models/post_alerter.rb` where existing plugin hooks are insufficient. Preserve authorized PM behavior and prevent disclosure through search, serializers, or notifications.

- [ ] T013 [US1] Expose staff actions and inbox metadata with permission checks in `plugins/discourse-support-desk/app/controllers/support_desk/staff/tickets_controller.rb`, `plugins/discourse-support-desk/config/routes.rb`, `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/ticket-controls.gjs`, `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/inbox-fields.gjs`, and `plugins/discourse-support-desk/config/locales/client.en.yml`. Include status, priority, assignee, SLA, requester, participants, tags, and linked-file integration points.

## Phase 4 — User Story 2 · Work a ticket from a mailbox (P1)

**Goal**: Apply verified staff email actions through the shared ticket services.

**Independent test**: Reply from a trusted authenticated agent secondary address with commands and public text, then send a note with an invalid command. Verify author, stripped lines, SLA, and private feedback.

### Implementation

- [ ] T014 [P] [US2] Implement trusted relay authentication and current-role checks in `plugins/discourse-support-desk/lib/support_desk/staff_mail_identity.rb`; resolve exact primary or secondary account email and keep general inbound acceptance separate.

- [ ] T015 [P] [US2] Implement leading-line parsing and private invalid-command feedback in `plugins/discourse-support-desk/lib/support_desk/mail_commands.rb`. Map status, priority, assignment, note and macro commands to shared actions, using the US4 executor when available.

- [ ] T016 [US2] Dispatch commands in order and preserve note privacy, including macro bodies, in `plugins/discourse-support-desk/lib/support_desk/inbound_mail.rb`; preserve external text and record matched automatic mail and bounces privately without commands, participant changes, lifecycle effects or acknowledgements.

## Phase 5 — User Story 3 · Follow a ticket without a forum login (P1)

**Goal**: Let current requesters and participants manage and follow ticket history in a private portal.

**Independent test**: CC a colleague twice, redeem the single invitation, compare two identities on shared URLs in HTML and JSON, then revoke access and verify the old session loses history, downloads, and delivery.

### Implementation

- [ ] T017 [P] [US3] Implement canonical From/To/CC membership, staged cap and exclusions, transactional PM reconciliation, audited staff and requester changes, and per-recipient invitations in `plugins/discourse-support-desk/app/services/support_desk/change_participants.rb`, `plugins/discourse-support-desk/lib/support_desk/participant_invitation.rb`, and `plugins/discourse-support-desk/lib/support_desk/inbound_mail.rb`. Use current eligibility on queued deliveries.

- [ ] T018 [P] [US3] Implement digest-backed challenge and session storage and atomic redemption in `plugins/discourse-support-desk/db/migrate/20261208000004_create_support_desk_portal_credentials.rb`, `plugins/discourse-support-desk/app/models/support_desk/portal_challenge.rb`, `plugins/discourse-support-desk/app/models/support_desk/portal_session.rb`, and `plugins/discourse-support-desk/app/services/support_desk/redeem_portal_challenge.rb`. Apply [data-model.md](data-model.md) to `Portal challenge/session.canonical_user`, `Portal challenge/session.verified_email_identity`, `Portal challenge/session.digest`, `Portal challenge/session.expiry`, `Portal challenge/session.consumed_time`, and `Portal challenge/session.revoked_time`, including pruning.

- [ ] T019 [US3] Implement generic rate-limited sign-in, link delivery, GET confirmation and CSRF-protected POST redemption in `plugins/discourse-support-desk/app/controllers/support_desk/portal/sessions_controller.rb`, `plugins/discourse-support-desk/app/views/support_desk/portal/sessions/new.html.erb`, `plugins/discourse-support-desk/app/views/support_desk/portal/sessions/redeem.html.erb`, and `plugins/discourse-support-desk/config/routes.rb`; apply cookie isolation and token-page headers from the contract.

- [ ] T020 [US3] Implement portal list/detail, replies, solve and participant actions in `plugins/discourse-support-desk/app/controllers/support_desk/portal/tickets_controller.rb`, `plugins/discourse-support-desk/app/controllers/support_desk/portal/participants_controller.rb`, `plugins/discourse-support-desk/app/views/support_desk/portal/tickets/index.html.erb`, `plugins/discourse-support-desk/app/views/support_desk/portal/tickets/show.html.erb`, and `plugins/discourse-support-desk/config/routes.rb`. Enforce current membership for HTML and JSON, deterministic cursor paging, no-store, branding, and locked mutation checks. Use shared ticket services and add the private download endpoint in US6.

## Phase 6 — User Story 4 · Reuse replies and actions (P2)

**Goal**: Run shared macro actions from composer, email, scoped API and scheduled SLA rules.

**Independent test**: Apply equivalent macros through all four entry points, compare effects and attribution, then exercise an undelegated group, wrong-desk key, and duplicate SLA execution.

### Implementation

- [ ] T021 [US4] Define macro, delegation, rule and execution tables/models in `plugins/discourse-support-desk/db/migrate/20261208000005_create_support_desk_automation.rb`, `plugins/discourse-support-desk/app/models/support_desk/macro.rb`, `plugins/discourse-support-desk/app/models/support_desk/group_delegation.rb`, `plugins/discourse-support-desk/app/models/support_desk/sla_rule.rb`, and `plugins/discourse-support-desk/app/models/support_desk/sla_execution.rb`. Apply [data-model.md](data-model.md) to `Macro.desk`, `Macro.name`, `Macro.last_editor`, `Macro.optional reply`, `Macro.ordered typed actions`, `Group delegation.desk`, `Group delegation.site_group`, `Group delegation.granting_admin`, `Group delegation.timestamp`, `SLA rule and execution.desk`, `SLA rule and execution.predicate`, `SLA rule and execution.macro`, `SLA rule and execution.enabled_state`, and execution fields `SLA rule and execution.ticket`, `SLA rule and execution.rule`, `SLA rule and execution.utc_bucket`, `SLA rule and execution.timestamp`, and `SLA rule and execution.outcome`.

- [ ] T022 [US4] Implement atomic macro application for all typed actions, escaped placeholders, attribution, current eligibility, group membership auditing and private failure records in `plugins/discourse-support-desk/app/services/support_desk/apply_macro.rb` and `plugins/discourse-support-desk/lib/support_desk/macro_variables.rb`.

- [ ] T023 [P] [US4] Schedule ten-minute predicate evaluation and persist claimed retryable executions in `plugins/discourse-support-desk/app/jobs/scheduled/support_desk_evaluate_sla.rb` and `plugins/discourse-support-desk/app/jobs/regular/support_desk_apply_sla_rule.rb` using T021 and T022.

- [ ] T024 [US4] Implement shared macro CRUD and composer preview/application, email executor binding, and lead SLA rule controls in `plugins/discourse-support-desk/app/controllers/support_desk/staff/macros_controller.rb`, `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/macro-editor.gjs`, `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/composer-macros.gjs`, `plugins/discourse-support-desk/app/controllers/support_desk/admin/sla_rules_controller.rb`, `plugins/discourse-support-desk/admin/assets/javascripts/discourse/templates/support-desk/sla-rules.gjs`, `plugins/discourse-support-desk/lib/support_desk/mail_commands.rb`, and `plugins/discourse-support-desk/config/routes.rb`. Show eligible group delegation in the group picker.

- [ ] T025 [US4] Register desk-bound read/write API scopes and the five contracted endpoints in `plugins/discourse-support-desk/plugin.rb`, `plugins/discourse-support-desk/config/routes.rb`, `plugins/discourse-support-desk/app/controllers/support_desk/api/tickets_controller.rb`, and `plugins/discourse-support-desk/app/serializers/support_desk/staff_ticket_serializer.rb`; enforce current permission, desk-scoped lookup, action validation, and persistent actor/operation idempotency with conflict detection.

## Phase 7 — User Story 5 · Solve a ticket and preserve its history (P2)

**Goal**: Deliver audience-scoped PDFs and ratings, and serialize lifecycle changes against replies.

**Independent test**: Compare customer and staff PDFs, re-save Solved, rate a cycle, and exercise replies before and at cutoff and after auto-close.

### Implementation

- [ ] T026 [US5] Persist cycles and ratings in `plugins/discourse-support-desk/db/migrate/20261208000006_create_support_desk_solve_cycles.rb`, `plugins/discourse-support-desk/app/models/support_desk/solve_cycle.rb`, and `plugins/discourse-support-desk/app/models/support_desk/rating.rb`. Apply [data-model.md](data-model.md) to `Solve cycle/rating.ticket`, `Solve cycle/rating.sequence`, `Solve cycle/rating.solve_time`, `Solve cycle/rating.assignee_snapshot`, `Solve cycle/rating.eligible_recipients`, `Solve cycle/rating.cycle`, `Solve cycle/rating.recipient`, `Solve cycle/rating.choice`, `Solve cycle/rating.comment`, and `Solve cycle/rating.timestamps`.

- [ ] T027 [US5] Implement locked solve/reopen/successor and expected-cycle auto-close in `plugins/discourse-support-desk/app/services/support_desk/transition_ticket.rb`, `plugins/discourse-support-desk/app/services/support_desk/accept_customer_reply.rb`, and `plugins/discourse-support-desk/app/jobs/regular/support_desk_auto_close.rb`. Route all status and customer reply entry points through these services, and create delivery intents once per committed solve cycle.

- [ ] T028 [P] [US5] Pin Prawn and package licensed fonts via `plugins/discourse-support-desk/plugin.rb` and `plugins/discourse-support-desk/public/fonts/LICENSE.txt`; implement audience-aware PDF rendering and cycle artifact storage in `plugins/discourse-support-desk/lib/support_desk/transcript_renderer.rb`, `plugins/discourse-support-desk/app/models/support_desk/transcript.rb`, and `plugins/discourse-support-desk/db/migrate/20261208000007_create_support_desk_transcripts.rb`. Apply the transcript rules for `Linked file/transcript.attachment_audience`, `Linked file/transcript.private_object_identifier`, and `Linked file/transcript.solve_cycle` in [data-model.md](data-model.md).

- [ ] T029 [US5] Deliver the named public PDF and recipient-specific rating links from `plugins/discourse-support-desk/app/jobs/regular/support_desk_deliver_solved.rb`; authorize live staff export in `plugins/discourse-support-desk/app/controllers/support_desk/staff/transcripts_controller.rb` and expose it through `plugins/discourse-support-desk/config/routes.rb` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/ticket-controls.gjs`.

- [ ] T030 [US5] Implement signed rating link confirmation, CSRF submission, current recipient eligibility and one current response per cycle/recipient in `plugins/discourse-support-desk/app/controllers/support_desk/portal/ratings_controller.rb`, `plugins/discourse-support-desk/app/views/support_desk/portal/ratings/show.html.erb`, and `plugins/discourse-support-desk/config/routes.rb`; expose comments and ratings to leads/admins on the staff ticket.

## Phase 8 — User Story 6 · Receive large linked files (P2)

**Goal**: Copy permitted links to private storage and make copies visible under ticket permissions.

**Independent test**: Send permitted, oversized, denied, and transiently failing links. Verify private access and revocation, retained URLs, private notes, and scheduled retries.

### Implementation

- [ ] T031 [US6] Persist uniquely claimed imports and sealed audience in `plugins/discourse-support-desk/db/migrate/20261208000008_create_support_desk_linked_files.rb` and `plugins/discourse-support-desk/app/models/support_desk/linked_file.rb`. Apply [data-model.md](data-model.md) to `Linked file/transcript.ticket`, `Linked file/transcript.source_post`, `Linked file/transcript.URL`, `Linked file/transcript.attachment_audience`, `Linked file/transcript.private_object_identifier`, `Linked file/transcript.metadata`, and `Linked file/transcript.attempt_state`.

- [ ] T032 [P] [US6] Seed contracted exact hosts and implement provider destination policy, per-hop validation, and bounded private streaming in `plugins/discourse-support-desk/lib/support_desk/download_policy.rb` and `plugins/discourse-support-desk/lib/support_desk/linked_file_download.rb`; follow AGENTS.md and reuse FinalDestination networking.

- [ ] T033 [US6] Enqueue eligible customer-email URLs after commit in `plugins/discourse-support-desk/lib/support_desk/inbound_mail.rb` and implement deduplicated copy publication, transient retry timing, terminal failures and private URL/reason notes in `plugins/discourse-support-desk/app/jobs/regular/support_desk_import_link.rb`.

- [ ] T034 [US6] Expose copied and original public attachment metadata and authorized streaming via `plugins/discourse-support-desk/lib/support_desk/public_history.rb`, `plugins/discourse-support-desk/app/controllers/support_desk/portal/attachments_controller.rb`, `plugins/discourse-support-desk/app/controllers/support_desk/staff/attachments_controller.rb`, and `plugins/discourse-support-desk/config/routes.rb`, rechecking membership and source visibility on each request.

## Phase 9 — User Story 7 · Configure and operate a desk (P2)

**Goal**: Complete role-scoped desk administration, ordered conversion and operational reporting.

**Independent test**: Convert selected historical PMs twice with tied timestamps, compare agent and lead dashboards, and inspect audit records for desk and group changes.

### Implementation

- [ ] T035 [P] [US7] Implement explicit ordered conversion with shared desk locking, contiguous allocation, retry safety and unchanged PM histories in `plugins/discourse-support-desk/app/services/support_desk/convert_conversations.rb` and `plugins/discourse-support-desk/app/controllers/support_desk/admin/conversions_controller.rb`.

- [ ] T036 [P] [US7] Implement role-scoped reporting and authorized timelines in `plugins/discourse-support-desk/app/queries/support_desk/desk_metrics.rb` and `plugins/discourse-support-desk/app/controllers/support_desk/staff/reports_controller.rb`. Include status counts, SLA breaches, first-response times and lead/admin-only CSAT by solve-cycle assignee.

- [ ] T037 [P] [US7] Publish committed events through the versioned existing Workflows extension point when available in `plugins/discourse-support-desk/lib/support_desk/workflow_events.rb` and `plugins/discourse-support-desk/app/jobs/regular/support_desk_publish_event.rb`; deduplicate by event ID, allowlist structured payload fields, and enforce current downstream permissions.

- [ ] T038 [US7] Complete admin navigation, role-gated policy and delegation forms, historical conversion selection and desk dashboard wiring in `plugins/discourse-support-desk/admin/assets/javascripts/discourse/templates/support-desk/desks.gjs`, `plugins/discourse-support-desk/assets/javascripts/discourse/components/support-desk/desk-dashboard.gjs`, `plugins/discourse-support-desk/app/services/support_desk/save_desk.rb`, `plugins/discourse-support-desk/config/routes.rb`, and `plugins/discourse-support-desk/config/locales/client.en.yml`. Apply desk changes through audited services and restrict group selection and delegation to admins.

## Phase 10 — Polish and cross-cutting validation

- [ ] T039 Run the acceptance matrix in `specs/001-support-desk/quickstart.md` against two desks and a disabled inbox. Check mail and permission regressions, API replay, privacy on every output, background retry behavior, and changed-file lint with `bin/lint --fix`.

- [ ] T040 Record release validation against SC-001–005 in `specs/001-support-desk/quickstart.md`, including the specified portal burst and isolation checks, beta duplicate rate and agent clicks, delivered-solve CSAT denominator, and hosted rollout entitlement and PDF deployment checks.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2
                         → US3
                US2 + US1 → US4
                US3 + US4 + US1 → US5
                US3 + US1 → US6
                US4 + US5 + US6 → US7
                      All stories → Validation
```

US1 supplies shared ticket state and basic provisioning. US2 delivers base mail commands with macro execution completed in US4. US3 can use seeded tickets and independently verify portal actions. US5 extends shared reply and status actions across staff, mail, portal and automation without duplicating the entry points. US6 adds the download contract consumed by portal history and invitations. US7 brings together configuration and reporting for the resulting data. Sequence changes to shared routes, mail adapters and plugin registration when branches overlap.

### Parallel work by story

| Story | Example |
| --- | --- |
| US1 | Build allocation and staff mutation services in parallel before wiring intake and inbox actions. |
| US2 | Implement trusted identity resolution and command parsing in separate files before binding mail dispatch. |
| US3 | Build participant operations alongside portal credential persistence. |
| US4 | After the automation models and executor exist, build scheduled evaluation alongside composer and configuration wiring. |
| US5 | Implement lifecycle transitions alongside the transcript renderer and storage, then connect delivery. |
| US6 | Build linked-file persistence and download policy independently before joining them in the import job. |
| US7 | Build conversion, reporting queries, and event publishing before the final UI and configuration wiring. |

## Implementation strategy

Start with setup, foundation and US1. Validate the email-to-inbox loop, including staff reply and note privacy, in a seeded desk. Add US2 and US3 for the remaining P1 workflows. Deliver the P2 increments in dependency order, verify each against its acceptance scenario, and run the cross-cutting release checks after integration.

### Planning decisions

The implementation plan specifies the plugin layout. Paths for new files within that layout are proposed implementation targets. Basic desk provisioning is in US1 so the MVP can be exercised through normal entry points. US7 completes administration and operations. The specification supplies acceptance scenarios, so verification uses those scenarios and the quickstart. The data-model table describes fields in prose. Citations use the descriptive names or their snake_case equivalents.

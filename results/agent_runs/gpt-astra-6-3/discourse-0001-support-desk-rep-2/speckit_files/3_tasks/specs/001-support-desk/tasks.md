# Tasks: Support Desk

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [mail](contracts/mail.md), [web](contracts/web.md) and [validation guide](quickstart.md).

## Format and paths

IDs indicate execution order. [P] marks independent work within a ready group. Paths are relative to `plugins/discourse-support-desk/` unless prefixed by `repo/` (repository root). Field names normalize prose in data-model.md to snake_case. Apply its common ID, foreign key, index and timestamp conventions throughout. Register each endpoint in config/routes.rb with its implementation. Localize each surface as built. Use the repository authoring skills for migrations, services, settings, UI and tests. Independent checks below use the specified acceptance scenarios.

## Phase 1: Setup

- [ ] T001 Register the bundled Rails engine, namespace, assets and disabled admin setting in plugin.rb, lib/discourse_support_desk/engine.rb, config/settings.yml and repo/config/official_plugins.json following discourse-assign. Keep hosted availability external.
- [ ] T002 [P] Add server and client translation roots in config/locales/server.en.yml and config/locales/client.en.yml.
- [ ] T003 [P] Mount isolated staff and portal route groups in config/routes.rb and initialize assets/stylesheets/support-desk.scss.

## Phase 2: Foundational prerequisites

- [ ] T004 Create desk schema and models in db/migrate/20261225000100_create_support_desks.rb and app/models/discourse_support_desk/desk.rb including FR-019 seeds and research defaults. Apply data-model.md definitions for `Desk.incoming_group_id.agent_group_id`, `Desk.incoming_group_id.lead_group_id`, `Desk.incoming_group_id.enabled`, `Desk.incoming_group_id.prefix`, `Desk.incoming_group_id.next_number`, `Desk.incoming_group_id.response_seconds`, `Desk.incoming_group_id.closure_days`, `Desk.incoming_group_id.portal_title`, `Desk.incoming_group_id.logo_upload_id`, `DeskHost.desk_id.host`, `Approval.desk_id.group_id`, `Approval.desk_id.approver_id`, `Approval.desk_id.revoked_at`.
- [ ] T005 Create indexed case schema in db/migrate/20261225000200_create_support_tickets.rb and state validations in app/models/discourse_support_desk/ticket.rb. Apply data-model.md definitions for `Ticket.topic_id.desk_id`, `Ticket.topic_id.number`, `Ticket.topic_id.requester_id`, `Ticket.topic_id.predecessor_id`, `Ticket.topic_id.status`, `Ticket.topic_id.priority`, `Ticket.topic_id.received_at`, `Ticket.topic_id.response_due_at`, `Ticket.topic_id.first_response_at`, `Ticket.topic_id.first_responder_id`, `Ticket.topic_id.breached_at`, `Ticket.topic_id.solved_at`, `Ticket.topic_id.close_due_at`, `Ticket.topic_id.closed_at`, `Ticket.topic_id.last_public_at`, `Participant.ticket_id.user_id`, `Participant.ticket_id.added_by`, `Participant.ticket_id.joined_at`, `Participant.ticket_id.removed_at`, `Message.post_id.channel`, `Message.post_id.classification`, `Message.post_id.source_occurrence`.
- [ ] T006 Persist audit and dispatch records in db/migrate/20261225000300_create_support_events.rb and app/models/discourse_support_desk/event.rb. Apply data-model.md definitions for `Event.desk_id.ticket_id`, `Event.desk_id.actor_id`, `Event.desk_id.time`, `Event.desk_id.kind`, `Event.desk_id.details`, `Event.desk_id.source`, `Event.desk_id.rule_version`, `Event.desk_id.macro_version`, `Event.desk_id.operation_key`, `Delivery.event_id.kind`, `Delivery.event_id.recipient_id`, `Delivery.event_id.state`, `Delivery.event_id.transport_id`.
- [ ] T007 [P] Implement live desk roles, customer scopes and retained protections when disabled in lib/discourse_support_desk/guardian_extension.rb. Separate inbox membership from authority.
- [ ] T008 [P] Implement transactional event append, actor/payload replay and conflict handling in app/services/discourse_support_desk/record_event.rb and after-commit dispatch with audience recheck, mail-log reconciliation and retry in app/jobs/regular/dispatch_support_delivery.rb.
- [ ] T009 Enforce scoped PM and whisper reads and creation in lib/discourse_support_desk/visibility.rb and plugin.rb across SQL, search, quotes, excerpts, review, notifications and live updates. Add generic fallback hooks only where necessary in repo/lib/guardian.rb and repo/app/models/post.rb.
- [ ] T010 Require current post visibility for private uploads and derivatives in lib/discourse_support_desk/file_access.rb and repo/app/controllers/uploads_controller.rb without permanent public URLs.
- [ ] T011 Implement contracts/web.md staff authentication, read/write scopes, nested lookup, idempotency, CSRF, input bounds and response codes in app/controllers/discourse_support_desk/staff_controller.rb and plugin.rb.

**Checkpoint** — Ordinary PM behavior survives and current permissions gate all ticket reads before writes are enabled.

## Phase 3: User Story 1 - Keep a conversation together (P1, MVP)

**Goal** — Preserve one reference and public history per group conversation.
**Independent check** — Follow quickstart.md steps 1–2 through welcome delivery. Confirm one SD-1 acknowledgement, alias threading, one CC welcome, silent ordered reconversion and an untouched second inbox.

### Contract and acceptance coverage

- [ ] T012 [P] [US1] Cover admin versus lead desk fields, conversion runs and held-mail decisions from contracts/web.md in spec/requests/desks_spec.rb.
- [ ] T013 [P] [US1] Cover contracts/mail.md §§1–3 including MIME replay, concurrent numbering, ambiguous subjects, sender verification, aliases, welcome filtering and disabled fallback in spec/mailers/intake_spec.rb.
- [ ] T014 [P] [US1] Exercise two-inbox setup, repeated conversion and reference search in spec/system/desk_setup_spec.rb.

### Implementation

- [ ] T015 [US1] Persist claims and both directions of message history in db/migrate/20261225000400_create_support_mail_receipts.rb and app/models/discourse_support_desk/mail_receipt.rb. Apply data-model.md definitions for `MailReceipt.desk_id.message_id`, `MailReceipt.desk_id.incoming_email_id`, `MailReceipt.desk_id.sender_id`, `MailReceipt.desk_id.classification`, `MailReceipt.desk_id.review_state`, `MailReceipt.desk_id.ticket_id`, `MailReceipt.desk_id.post_id`, `MessageMapping.message_id.ticket_id`, `MessageMapping.message_id.email_log_id`.
- [ ] T016 [US1] Store portal credentials for welcome links in db/migrate/20261225000500_create_support_credentials.rb and app/services/discourse_support_desk/portal_access.rb with atomic redemption and web contract lifetimes. Apply data-model.md definitions for `PortalGrant.token_digest.user_id`, `PortalGrant.token_digest.expires_at`, `PortalGrant.token_digest.consumed_at`, `PortalSession.token_digest.user_id`, `PortalSession.token_digest.expires_at`, `PortalSession.token_digest.revoked_at`.
- [ ] T017 [P] [US1] Implement desk create/update, dependency readiness, role-specific policy, approvals, prefix freeze and both audit logs in app/services/discourse_support_desk/save_desk.rb and app/controllers/discourse_support_desk/desks_controller.rb.
- [ ] T018 [P] [US1] Allocate and format durable references under desk lock with topic creation and response snapshot in app/services/discourse_support_desk/create_ticket.rb. Preserve counters across deletion and disablement.
- [ ] T019 [P] [US1] Implement isolated welcome confirmation, secure cookie and current-access landing page in app/controllers/discourse_support_desk/portal_controller.rb and app/views/discourse_support_desk/portal/my.html.erb per contracts/web.md.
- [ ] T020 [US1] Implement explicit conversion start/progress and serialized resumable high-water batches in app/controllers/discourse_support_desk/conversions_controller.rb and app/jobs/regular/convert_support_topics.rb. Preserve original handling, membership and public timing, flag ambiguity and suppress historical sends.
- [ ] T021 [US1] Resolve aliases and staged limits, synchronize TopicAllowedUser and track membership occurrences with mail exclusions and CC restrictions in app/services/discourse_support_desk/change_participants.rb.
- [ ] T022 [US1] Implement locked PostCreator mutation, classification, operation replay, event recording and public-only projections in app/services/discourse_support_desk/mutate_ticket.rb and app/serializers/discourse_support_desk/public_history_serializer.rb.
- [ ] T023 [US1] Add first-claim routing and early automated-mail observers per research.md in repo/lib/email/receiver.rb with unchanged fallback covered in repo/spec/components/email/receiver_spec.rb.
- [ ] T024 [US1] Implement desk resolution, claim before effects, header precedence, safe fallback, transport-authenticated staff attribution, inert bounce handling and review holds in lib/discourse_support_desk/mail_handler.rb and register in plugin.rb. Hold staff command mail until US2 parsing is active.
- [ ] T025 [US1] Implement staff review, rejection and single authorized resumption without elevating unverified senders in app/controllers/discourse_support_desk/reviews_controller.rb.
- [ ] T026 [US1] Deliver acknowledgements, occurrence welcomes with public history, files and grants, and subsequent replies in app/mailers/discourse_support_desk/ticket_mailer.rb. Map outbound IDs, prefix subjects once and suppress duplicate customer notifications while retaining staff and group delivery in lib/discourse_support_desk/notifications.rb.
- [ ] T027 [P] [US1] Build DPageHeader and FormKit admin setup, lead policy route, conversion progress and review controls in assets/javascripts/discourse/support-desk-route-map.js and assets/javascripts/discourse/components/desk-settings.gjs.
- [ ] T028 [P] [US1] Index canonical references for authorized PM search and connect list and both search title suffix outlets in lib/discourse_support_desk/reference_search.rb and assets/javascripts/discourse/initializers/ticket-references.js. Preserve bookmarks and review.

## Phase 4: User Story 2 - Work privately from the inbox or phone (P1)

**Goal** — Give agents consistent private and public handling across channels.
**Independent check** — Run quickstart.md step 2 with warm caches. An urgent assigned note and file stay private and leave first response outstanding. A forward reaches both customers and stops the clock. Customer commands remain literal.

### Contract and acceptance coverage

- [ ] T029 [P] [US2] Cover ticket, reply, note and participant routes, key scopes, replay, stale rights and private files in spec/requests/tickets_spec.rb.
- [ ] T030 [P] [US2] Cover contracts/mail.md §4, note precedence, invalid lines, attribution, quoted history and response timing in spec/services/staff_commands_spec.rb.
- [ ] T031 [P] [US2] Cover sidebar capabilities and revoked access in test/javascripts/acceptance/ticket-sidebar-test.js.

### Implementation

- [ ] T032 [P] [US2] Enforce current worker assignment on every path, clear departures and retain core tags and Assigner authority in lib/discourse_support_desk/assignment.rb.
- [ ] T033 [P] [US2] Parse leading staff commands, determine privacy before invitations, strip commands and report errors privately in lib/discourse_support_desk/staff_commands.rb. Reserve macro dispatch for US4.
- [ ] T034 [US2] Extend app/services/discourse_support_desk/mutate_ticket.rb with ordered updates, whisper files, first public response, explicit status precedence, late breach retention and status entry events. Route core composer and verified mail through it in plugin.rb and lib/discourse_support_desk/mail_handler.rb.
- [ ] T035 [US2] Implement filtered list, detail, updates, replies, notes and participant operations per web contract in app/controllers/discourse_support_desk/tickets_controller.rb and app/serializers/discourse_support_desk/ticket_serializer.rb including timeline, files, SLA and capabilities.
- [ ] T036 [US2] Bind topic-navigation to responsive UI-kit controls for all FR-005 fields, notes, participant changes and overdue indicators in assets/javascripts/discourse/components/ticket-sidebar.gjs and assets/stylesheets/support-desk.scss.

## Phase 5: User Story 3 - Review and resolve requests without a forum login (P1)

**Goal** — Provide isolated customer access and a durable resolution record.
**Independent check** — Run quickstart.md step 3 with two identities. Verify one redemption, private case separation, participant solve, audience-specific PDFs, ratings, immediate revocation and deadline behavior.

### Contract and acceptance coverage

- [ ] T037 [P] [US3] Cover all portal HTML, JSON, file, sign-in, logout and rating routes including concurrent redemption and expiry in spec/requests/portal_spec.rb.
- [ ] T038 [P] [US3] Cover staff transcript endpoint and extract both PDF audiences with pdf-reader, checking chronology, Unicode, files and exclusions in spec/mailers/resolution_spec.rb.
- [ ] T039 [P] [US3] Race scanner and customer replies around the deadline across channels in spec/jobs/close_tickets_spec.rb.

### Implementation

- [ ] T040 [US3] Store resolution cycles and delivery-linked invitations in db/migrate/20261225000600_create_support_resolutions.rb and app/models/discourse_support_desk/resolution.rb. Apply data-model.md definitions for `Resolution.ticket_id.transition_event`, `Resolution.ticket_id.solved_at`, `Resolution.ticket_id.assignee_id`, `Invitation.resolution_id.customer_id`, `Invitation.resolution_id.delivered_at`, `Invitation.resolution_id.rating_token_digest`, `Invitation.resolution_id.rating`, `Invitation.resolution_id.comment`, `Invitation.resolution_id.rated_at`.
- [ ] T041 [P] [US3] Extend app/controllers/discourse_support_desk/portal_controller.rb and app/views/layouts/support.html.erb with uniform asynchronous throttled 202 submissions, eligible-only links, session rotation/logout, no-store and no-referrer headers and no forum activity.
- [ ] T042 [P] [US3] Implement locked solve, reopen, terminal closure and isolated successor creation for all channels in app/services/discourse_support_desk/mutate_ticket.rb and indexed expiry scanning in app/jobs/scheduled/close_support_tickets.rb. Snapshot each resolution and expose predecessor only to staff.
- [ ] T043 [P] [US3] Register reviewed plugin-local Prawn in plugin.rb and build a sanitized text-only layout with licensed embedded Unicode fonts and prefiltered audience inputs in lib/discourse_support_desk/transcript.rb.
- [ ] T044 [US3] Implement preloaded current-access list and branded detail HTML/JSON, stable pagination, authorized file streaming, reply, solve and requester-only membership actions in app/controllers/discourse_support_desk/portal_controller.rb and app/views/discourse_support_desk/portal/show.html.erb. Expand app/views/discourse_support_desk/portal/my.html.erb and return successor references.
- [ ] T045 [US3] Serve staff export in app/controllers/discourse_support_desk/transcripts_controller.rb and queue isolated public PDF generation and named attachments per current customer and cycle in app/jobs/regular/send_support_resolution.rb. Track actual deliveries.
- [ ] T046 [US3] Implement recipient-bound rating links, safe GET, CSRF auto-POST and manual fallback, deduplication, membership checks and optional comment PATCH in app/controllers/discourse_support_desk/ratings_controller.rb and app/views/discourse_support_desk/ratings/show.html.erb.

## Phase 6: User Story 4 - Reuse answers and follow up on time (P2)

**Goal** — Apply the same ordered actions manually and on schedule.
**Independent check** — Run quickstart.md step 4. Compare all four channels, denied grants and repeated scans. Expect one system follow-up per continuous five-day Pending period.

### Contract and acceptance coverage

- [ ] T047 [P] [US4] Cover scoped macro and rule CRUD, applications, validation and conflicts in spec/requests/macros_spec.rb.
- [ ] T048 [P] [US4] Cover contracts/mail.md §§4–5 including note-mode macro privacy, denied targets, substitutions and single posting in spec/services/apply_macro_spec.rb.
- [ ] T049 [P] [US4] Cover concurrent scans, re-entry between scans and retained breaches in spec/jobs/evaluate_support_rules_spec.rb.
- [ ] T050 [P] [US4] Exercise editor, action order and composer application in test/javascripts/acceptance/macros-test.js.

### Implementation

- [ ] T051 [US4] Add durable definitions, retention, reference protection and occurrence keys in db/migrate/20261225000700_create_support_macros.rb and app/models/discourse_support_desk/macro.rb. Apply data-model.md definitions for `Macro.desk_id.name`, `Macro.desk_id.body`, `Macro.desk_id.actions`, `Macro.desk_id.version`, `Macro.desk_id.last_editor_id`, `Rule.desk_id.enabled`, `Rule.desk_id.status`, `Rule.desk_id.elapsed_threshold`, `Rule.desk_id.macro_id`, `RuleRun.rule_id.ticket_id`, `RuleRun.rule_id.entry_event_id`.
- [ ] T052 [US4] Implement escaped substitutions and all seven ordered actions through shared mutations in app/services/discourse_support_desk/apply_macro.rb. Reauthorize human grants and scheduled approvals, log group history, reject scheduled self-assignment and return private errors while combining text once.
- [ ] T053 [US4] Connect verified #macro commands in lib/discourse_support_desk/staff_commands.rb and expose agent CRUD and applications plus lead rule management in app/controllers/discourse_support_desk/macros_controller.rb and app/controllers/discourse_support_desk/rules_controller.rb.
- [ ] T054 [P] [US4] Schedule indexed ten-minute breach and rule batches in app/jobs/scheduled/evaluate_support_rules.rb. Lock, recheck and claim each continuous entry once, recording system actor and rule version.
- [ ] T055 [P] [US4] Build shared editor with last editor, site group picker and lead rule forms in assets/javascripts/discourse/components/macro-editor.gjs and register addComposerToolbarPopupMenuOption in assets/javascripts/discourse/initializers/macros.js.

## Phase 7: User Story 5 - Share large diagnostics and audit a case (P2)

**Goal** — Preserve linked evidence and expose scoped history and performance.
**Independent check** — Run quickstart.md steps 4–5. Both audiences see the 140 MB copy and original link. Only staff see private notes. Check resolution counts and assignee-scoped ratings.

### Contract and acceptance coverage

- [ ] T056 [P] [US5] Cover contracts/mail.md §6 including exact size boundary, unknown length, blocked redirects, policy changes and retry races in spec/jobs/retrieve_support_file_spec.rb.
- [ ] T057 [P] [US5] Cover report scope, unassigned results, history, workflow payloads and both transcript audiences in spec/requests/reports_spec.rb.

### Implementation

- [ ] T058 [US5] Persist indexed retrieval state in db/migrate/20261225000800_create_support_retrievals.rb and app/models/discourse_support_desk/retrieval.rb. Apply data-model.md definitions for `Retrieval.post_id.url_digest`, `Retrieval.post_id.original_url`, `Retrieval.post_id.attempts`, `Retrieval.post_id.first_failure`, `Retrieval.post_id.next_attempt`, `Retrieval.post_id.failure_reason`, `Retrieval.post_id.upload_id`.
- [ ] T059 [P] [US5] Extract only customer mail links, retain originals and queue exact trusted hosts in lib/discourse_support_desk/mail_handler.rb. Stream bounded downloads with per-hop FinalDestination checks, site authorization, TLS, timeouts and temporary cleanup in lib/discourse_support_desk/downloader.rb.
- [ ] T060 [P] [US5] Project desk and ticket history and publish scoped workflow triggers with stable IDs and no private bodies in lib/discourse_support_desk/workflow_events.rb and app/controllers/discourse_support_desk/history_controller.rb.
- [ ] T061 [P] [US5] Aggregate status, breaches, first-response durations and resolution-assignee satisfaction with role filtering in app/controllers/discourse_support_desk/reports_controller.rb.
- [ ] T062 [US5] Implement isolated workers, policy rechecks, private failure notes, absolute retry offsets and locked single attachment via UploadReferences in app/jobs/regular/retrieve_support_file.rb. Refresh authorized sidebar, portal and transcript file projections.
- [ ] T063 [US5] Display scoped history, report and full export link in assets/javascripts/discourse/components/desk-report.gjs and assets/javascripts/discourse/components/ticket-sidebar.gjs.

## Phase 8: Polish & cross-cutting concerns

- [ ] T064 Audit localized responsive controls, accessibility and identity switching in assets/stylesheets/support-desk.scss and spec/system/portal_spec.rb. Verify disabled protection and private content exclusion across every surface.
- [ ] T065 Run migrations, focused core regressions, plugin RSpec and QUnit per repo/specs/001-support-desk/quickstart.md, synchronize any changed core payload Fields and type tests, then run repo/bin/lint --fix on changed files.
- [ ] T066 Execute isolated browser replay per repo/specs/001-support-desk/quickstart.md step 6. Require separate list and detail p95 below 300 ms and zero disclosures.
- [ ] T067 Coordinate external Business and Enterprise availability and track partner trials and first-month SC-001–006 evidence per repo/specs/001-support-desk/quickstart.md step 7 before expansion.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → {US4, US5} → polish. US3 completes shared lifecycle semantics. US5 can use seeded events independently of US4. Serialize edits to shared routes, translations and plugin registration. Within each story establish contract coverage first, then persistence, services, endpoints and integration. Run the independent check before advancing.

## Parallel examples

- US1 can start T012 and T013 together in separate spec files.
- US2 can start T029 and T030 together in separate spec files.
- US3 can start T037 and T038 together in separate spec files.
- US4 can start T047 and T048 together in separate spec files.
- US5 can start T056 and T057 together in separate spec files.

## Implementation strategy

Demonstrate US1 first with controlled mail. Bring grant redemption forward for working welcomes. Complete US2 and US3 before beta, then deliver automation and diagnostics independently and repeat acceptance checks after integration.

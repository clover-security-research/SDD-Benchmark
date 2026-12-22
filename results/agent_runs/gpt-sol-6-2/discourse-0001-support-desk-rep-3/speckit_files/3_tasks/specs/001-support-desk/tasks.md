---
description: "Implementation tasks for the Support Desk feature"
---

# Tasks — Support Desk

**Input** — Design documents in `specs/001-support-desk/`  
**Prerequisites** — `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/` and `quickstart.md`

Tasks are grouped by story. `[P]` marks independent work once its stated prerequisites are complete. Brace notation lists concrete sibling paths. Data model citations use the record and field names in the canonical table. Use the independent acceptance checks and quickstart for verification. This checklist follows the specification's acceptance scenarios and adds no separate test-authoring tasks.

## Phase 1 — Setup

- [ ] T001 Bootstrap the bundled Rails plugin, loaders and conditional routes using existing Discourse conventions in plugins/discourse-support-desk/plugin.rb and plugins/discourse-support-desk/config/routes.rb.
- [ ] T002 [P] Add the disabled-by-default setting and its translated description in plugins/discourse-support-desk/config/settings.yml and plugins/discourse-support-desk/config/locales/server.en.yml.
## Phase 2 — Foundational

- [ ] T003 Create desk, ticket and customer identity tables and models in plugins/discourse-support-desk/db/migrate/20261209000000_create_support_desk_core.rb and plugins/discourse-support-desk/app/models/discourse_support_desk/{desk,ticket,customer_identity}.rb. Enforce and index the canonical fields in data-model.md: Desk.inbox group, Desk.lead group, Desk.system author, Desk.normalized prefix, Desk.next number, Desk.title/logo, Desk.auto-close interval, Desk.SLA targets, Desk.host list, Ticket.desk, Ticket.private topic, Ticket.number, Ticket.requester identity, Ticket.optional predecessor, Ticket.status, Ticket.priority, Ticket.assignment/tags via topic, Ticket.SLA due time, Ticket.first public staff response, Ticket.status entered at, Ticket.last public update, Customer identity.Normalized mailbox plus existing or staged user mapping. Handle referenced-record deletion without resetting sequence state.
- [ ] T004 Create membership and audit/outbox persistence in plugins/discourse-support-desk/db/migrate/20261209000100_create_support_desk_memberships_and_events.rb and plugins/discourse-support-desk/app/models/discourse_support_desk/{participant_membership,ticket_event,pending_effect}.rb using data-model.md: Participant membership.ticket, Participant membership.customer identity, Participant membership.source, Participant membership.added by/at, Participant membership.removed by/at, Ticket event and pending effect.desk/ticket, Ticket event and pending effect.kind, Ticket event and pending effect.actor, Ticket event and pending effect.trigger, Ticket event and pending effect.before/after metadata, Ticket event and pending effect.effect key and Ticket event and pending effect.delivery state.
- [ ] T005 Implement admin provisioning and group/routing validation, safe reassignment, system author, defaults and attributed configuration changes in plugins/discourse-support-desk/app/services/discourse_support_desk/provision_desk.rb. Expose an admin-only provisioning endpoint in plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/desks_controller.rb so subsequent stories can seed or provision a desk before US7.
- [ ] T006 Implement live staff role and customer relationship checks in plugins/discourse-support-desk/lib/discourse_support_desk/authorization.rb and audience-specific thread and attachment projection in plugins/discourse-support-desk/lib/discourse_support_desk/thread_projection.rb. Use the customer projection at every customer entry point.
- [ ] T007 Implement atomic topic-to-ticket allocation and shared ticket mutations in plugins/discourse-support-desk/app/services/discourse_support_desk/{allocate_ticket,update_ticket}.rb, including assignment eligibility, state timestamps, initial elapsed SLA deadline, public-reply effects, transactional audit and post-commit effects.
- [ ] T008 Implement recovery and deterministic dispatch of committed effects in plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/dispatch_effect.rb and plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/recover_effects.rb.
## Phase 3 — US1 Keep each support conversation together (P1, MVP)

**Independent test** — Send and concurrently redeliver new mail, reply using only each subject variant with unknown-sender replies disabled, and convert historical conversations twice. Verify one acknowledgement, correct precedence and review, and ordered stable references.

- [ ] T009 [P] [US1] Implement desk-scoped receipt reservation and threading persistence in plugins/discourse-support-desk/db/migrate/20261209000200_create_support_desk_mail_receipts.rb and plugins/discourse-support-desk/app/models/discourse_support_desk/mail_receipt.rb using data-model.md: Mail receipt and threading mapping.desk, Mail receipt and threading mapping.normalized message identifier, Mail receipt and threading mapping.direction, Mail receipt and threading mapping.ticket/post, Mail receipt and threading mapping.outcome and Mail receipt and threading mapping.timestamps.
- [ ] T010 [P] [US1] Implement resumable conversion ordered by creation time and topic ID with progress and skip counts in plugins/discourse-support-desk/app/services/discourse_support_desk/convert_inbox.rb and plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/convert_inbox.rb. Serialize allocations against intake and retain pending inbound work for the conversion window.
- [ ] T011 [US1] Implement destination resolution, header-first matching, subject variants, ambiguity review, alias/staging rules, requester authorization, bounce/auto-reply recording and ordinary intake in plugins/discourse-support-desk/lib/discourse_support_desk/inbound_mail.rb. Wire existing receipt processing through plugins/discourse-support-desk/plugin.rb and a generic seam in lib/email/receiver.rb if needed. Preserve other inbox behavior.
- [ ] T012 [US1] Send acknowledgements and public notifications through existing mail delivery with bracketed references, stable IDs and current audience checks in plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb and plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_ticket_mail.rb. Prevent duplicate generic customer sends.
- [ ] T013 [US1] Expose reference lookup and conversion controls for authorized staff in plugins/discourse-support-desk/lib/discourse_support_desk/ticket_search.rb and plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/conversions_controller.rb.
## Phase 4 — US2 Work tickets from Discourse or email (P1)

**Independent test** — On seeded tickets, compare composer and verified secondary-email replies, triage, assignment and notes. Verify author and SLA parity, and check that customer command lines remain literal.

- [ ] T014 [P] [US2] Implement topic-scoped whisper creation and visibility in plugins/discourse-support-desk/lib/discourse_support_desk/whisper_permissions.rb and generic Guardian hooks in lib/guardian/topic_guardian.rb. Apply equivalent checks to post creation, streams, search, revisions and uploads in lib/post_creator.rb, lib/posts_filter.rb, lib/search.rb and app/controllers/uploads_controller.rb.
- [ ] T015 [P] [US2] Implement trusted inbound verification and leading command parsing with diagnostics in plugins/discourse-support-desk/lib/discourse_support_desk/{agent_sender,mail_commands}.rb. Recognize status, priority, assignment and note flows. US5 wires macro execution into this dispatcher.
- [ ] T016 [US2] Integrate verified mail replies and private note bodies with shared mutation and author/SLA behavior in plugins/discourse-support-desk/lib/discourse_support_desk/inbound_mail.rb. Enforce equivalent permissions and audit for existing assignment/tag edit entry points via plugins/discourse-support-desk/lib/discourse_support_desk/topic_updates.rb.
- [ ] T017 [US2] Implement staff queue/sidebar actions, private composer and timeline in plugins/discourse-support-desk/app/controllers/discourse_support_desk/tickets_controller.rb and plugins/discourse-support-desk/assets/javascripts/discourse/components/{desk-queue,desk-ticket-sidebar}.gjs. Show reference, requester, participants, state, SLA and linked files using UI Kit, FormKit and translations in plugins/discourse-support-desk/config/locales/client.en.yml.
## Phase 5 — US3 Share and follow tickets without a forum account (P1)

**Independent test** — Invite a colleague twice by CC, redeem a link once, compare portal access across identities, reply and solve, then remove the colleague and repeat reads, writes, downloads and notification checks with their existing session.

- [ ] T018 [P] [US3] Implement participant add/remove, address eligibility, staged-user cap, historical audit and one welcome per addition in plugins/discourse-support-desk/app/services/discourse_support_desk/update_participants.rb. Wire authorized mail From/To/CC and staff controls in plugins/discourse-support-desk/lib/discourse_support_desk/inbound_mail.rb and plugins/discourse-support-desk/app/controllers/discourse_support_desk/participants_controller.rb.
- [ ] T019 [P] [US3] Persist and redeem credentials in plugins/discourse-support-desk/db/migrate/20261209000300_create_support_desk_portal_credentials.rb and plugins/discourse-support-desk/app/models/discourse_support_desk/portal_credential.rb using data-model.md: Portal credential.identity, Portal credential.token digest, Portal credential.purpose, Portal credential.expiry and Portal credential.redeemed at. Implement generic sign-in results, rate limits, scanner-safe confirmation and a signed portal-only session in plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_sessions_controller.rb and plugins/discourse-support-desk/app/views/discourse_support_desk/portal_sessions/{new,redeem}.html.erb.
- [ ] T020 [US3] Implement the customer contract in plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_tickets_controller.rb, plugins/discourse-support-desk/config/routes.rb and plugins/discourse-support-desk/app/views/discourse_support_desk/portal_tickets/{index,show}.html.erb. Include HTML/JSON pagination and ordering, current relationship checks, CSRF, cache isolation, branding, requester participant actions, reply and idempotent solve. Stream authorized public attachments from private storage after checking ticket and post linkage on every request.
- [ ] T021 [US3] Deliver oldest-first public welcome history, attachment paths and sign-in link once per membership incarnation using plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb and plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_ticket_mail.rb.
## Phase 6 — US4 Close and document a case (P1)

**Independent test** — Solve a seeded case with notes and uploads, compare both PDFs, rate and edit as the addressed recipient, and verify notification deduplication and replies on both sides of the 14-day boundary.

- [ ] T022 [P] [US4] Persist solution cycles and rating records in plugins/discourse-support-desk/db/migrate/20261209000400_create_support_desk_solutions.rb and plugins/discourse-support-desk/app/models/discourse_support_desk/{solution_cycle,rating}.rb using data-model.md: Solution cycle.ticket, Solution cycle.cycle number, Solution cycle.solved timestamp, Solution cycle.actor, Solution cycle.public history cutoff, Solution cycle.recipient delivery records, Rating.solution cycle, Rating.recipient identity, Rating.Good/Bad, Rating.optional comment and Rating.timestamps.
- [ ] T023 [P] [US4] Verify Prawn bundle compatibility and implement shared Unicode PDF formatting in @Gemfile and plugins/discourse-support-desk/lib/discourse_support_desk/transcript.rb. Render oldest-first author, timestamp and attachment information from the authorized projection.
- [ ] T024 [US4] Serialize solve, re-solve, stale auto-close jobs and customer replies through plugins/discourse-support-desk/app/services/discourse_support_desk/transition_ticket.rb and plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/auto_close_ticket.rb. Route existing mutation, portal and email reply paths through this lifecycle. Carry authorized customers into later linked follow-ups.
- [ ] T025 [US4] Generate and deliver reference-named public PDFs with recipient-bound rating links from plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_solution.rb, rechecking recipient eligibility and deduplicating per cycle. Add staff export, rating GET/POST and controls in plugins/discourse-support-desk/app/controllers/discourse_support_desk/{transcripts,ratings}_controller.rb, plugins/discourse-support-desk/app/views/discourse_support_desk/ratings/show.html.erb, plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-ticket-sidebar.gjs and plugins/discourse-support-desk/config/routes.rb.
## Phase 7 — US5 Standardize frequent work (P2)

**Independent test** — Apply the same macro to equivalent tickets through composer, verified email, scoped integration and a due SLA rule. Compare order, substitutions and attribution, and verify replay, author departure and revoked grants.

- [ ] T026 [P] [US5] Implement shared macro and grant storage in plugins/discourse-support-desk/db/migrate/20261209000500_create_support_desk_macros.rb and plugins/discourse-support-desk/app/models/discourse_support_desk/{macro,group_grant}.rb using data-model.md: Macro.desk, Macro.normalized name, Macro.optional reply text, Macro.ordered validated action payload, Macro.revision, Macro.last editor, Group grant.desk, Group grant.target group, Group grant.authorizer and Group grant.authorization and revocation times.
- [ ] T027 [P] [US5] Implement rule and execution persistence in plugins/discourse-support-desk/db/migrate/20261209000600_create_support_desk_sla_rules.rb and plugins/discourse-support-desk/app/models/discourse_support_desk/{sla_rule,sla_execution}.rb using data-model.md: SLA rule and execution.desk, SLA rule and execution.condition, SLA rule and execution.macro, SLA rule and execution.duration, SLA rule and execution.status interval identifier, SLA rule and execution.due time and SLA rule and execution.execution attribution.
- [ ] T028 [US5] Implement ordered macro invocation with durable revision/effect keys, input validation, substitutions, transactional effects, post-commit delivery and staff diagnostics in plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb. Recheck group authorization on execution and log membership changes; attribute human and scheduled replies to the correct author.
- [ ] T029 [P] [US5] Implement authorized macro CRUD, last-editor display, ordered action editor, standard site group picker and explicit grant/revoke controls in plugins/discourse-support-desk/app/controllers/discourse_support_desk/{macros,group_grants}_controller.rb and plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-macros.gjs.
- [ ] T030 [P] [US5] Implement attributable read/write API scopes and all five staff contract endpoints in plugins/discourse-support-desk/app/controllers/discourse_support_desk/api/tickets_controller.rb and plugins/discourse-support-desk/lib/discourse_support_desk/api_scopes.rb. Enforce live membership, safe errors, bounded filtering and idempotency for notes and macros.
- [ ] T031 [P] [US5] Connect composer and verified email macro triggers in plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-macro-picker.gjs and plugins/discourse-support-desk/lib/discourse_support_desk/mail_commands.rb. Keep a note email's body private independently of macro public reply effects.
- [ ] T032 [P] [US5] Evaluate due rules every ten minutes with once-per-status-interval execution and desk system attribution in plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/evaluate_sla_rules.rb.
- [ ] T033 [US5] Register macro UI integration, endpoints and API scopes in plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-ticket-sidebar.gjs, plugins/discourse-support-desk/plugin.rb and plugins/discourse-support-desk/config/routes.rb.
## Phase 8 — US6 Receive large files without opening shared links (P2)

**Independent test** — Submit an eligible link, an oversized file, a blocked redirect and a transient failure. Check original links, authorized uploads, private diagnostics and both scheduled retries.

- [ ] T034 [P] [US6] Persist retrieval state in plugins/discourse-support-desk/db/migrate/20261209000700_create_support_desk_linked_files.rb and plugins/discourse-support-desk/app/models/discourse_support_desk/linked_file_retrieval.rb using data-model.md: Linked file retrieval.ticket/post, Linked file retrieval.source URL, Linked file retrieval.sender, Linked file retrieval.attempt state, Linked file retrieval.upload, Linked file retrieval.timing and Linked file retrieval.diagnostic.
- [ ] T035 [P] [US6] Implement defaults from FR-016 and retrieval-only network policy via FinalDestination in plugins/discourse-support-desk/lib/discourse_support_desk/file_download.rb. Validate every hop, DNS/IP at connection, TLS, explicit desk-level admin authorization plus site approval for private destinations, provider handling and bounded streaming.
- [ ] T036 [US6] Enqueue one work item per eligible customer reply/link through plugins/discourse-support-desk/lib/discourse_support_desk/inbound_mail.rb and retrieve in plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/fetch_linked_file.rb. Recheck policy and authorization before processing each attempt, enforce 250 MB, save sender-associated private uploads, and persist staff-only reasons and retry schedule.
- [ ] T037 [US6] Show completed uploads and authorized metadata through plugins/discourse-support-desk/lib/discourse_support_desk/thread_projection.rb and plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-ticket-sidebar.gjs.
## Phase 9 — US7 Configure and monitor a desk (P2)

**Independent test** — Create a desk and leave another inbox unconfigured, update branding and policy as a lead, trigger a due rule twice in one interval and compare role-scoped dashboard and audit results.

- [ ] T038 [P] [US7] Implement audited settings mutations and role checks in plugins/discourse-support-desk/app/services/discourse_support_desk/update_desk.rb. Include branding, prefix, SLA targets/rules, host policy, admin-only private destinations, auto-close and admin-only group reassignment.
- [ ] T039 [P] [US7] Aggregate status counts, breaches, elapsed first response and CSAT by resolving agent with bounded queries in plugins/discourse-support-desk/app/services/discourse_support_desk/dashboard_metrics.rb.
- [ ] T040 [P] [US7] Publish committed, deduplicable ticket event metadata to optional Workflows via plugins/discourse-support-desk/lib/discourse_support_desk/workflows/ticket_event_trigger.rb and plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/dispatch_effect.rb. Limit payloads to fields in the staff contract.
- [ ] T041 [US7] Build admin provisioning and lead configuration UI, dashboard and attributed audit views in plugins/discourse-support-desk/app/controllers/discourse_support_desk/admin/desks_controller.rb, plugins/discourse-support-desk/assets/javascripts/discourse/admin/routes/support-desk.gjs and plugins/discourse-support-desk/assets/javascripts/discourse/components/{desk-settings,desk-dashboard}.gjs. Register navigation and translations via plugins/discourse-support-desk/plugin.rb, plugins/discourse-support-desk/config/routes.rb and plugins/discourse-support-desk/config/locales/client.en.yml.
## Phase 10 — Polish and cross-cutting verification

- [ ] T042 Run the acceptance matrix and compatibility, authorization and idempotency checks in specs/001-support-desk/quickstart.md. Include disabled and unconfigured inboxes, concurrent delivery, and private attachment revocation across surfaces.
- [ ] T043 Run the release workload and record portal p95 and identity-isolation results using specs/001-support-desk/quickstart.md. Verify all four HTML/JSON list/detail paths meet SC-003.
- [ ] T044 Run targeted bin/lint --fix on changed implementation files under plugins/discourse-support-desk/ and any touched core paths. Use specs/001-support-desk/quickstart.md for hosted rollout and post-release SC-001, SC-002 and SC-004 measurement handoff with the FR-028 entitlement and dates.

## Dependencies and execution order

- **Shared work** — Setup → foundation → story work. T004 and T005 follow T003. T006 follows T004. T007 follows T005 and T006. T008 follows T004 and is required before dispatching effects in story work.
- **US1** — T011 follows T009 and T010. T012 uses the outgoing mappings from T009 and the intake handoff from T011. T013 uses the conversion service and ticket allocation.
- **US2** — T014 and T015 can begin after foundation. T016 follows both and extends US1 inbound mail. T017 exposes US2 mutations and the US1 reference lookup.
- **US3** — T018 extends US2 inbound authorization. T020 follows T018 and T019 and uses US2 whisper visibility. T021 follows T018 and T019 and extends US1 mail delivery. The solve endpoint uses shared state changes until US4 adds solution-cycle effects.
- **US4** — T024 follows T022. T025 follows T023 and T024 and uses US3 portal credentials and US2 staff ticket controls.
- **US5** — T028 follows T026, T027 and the shared staff and lifecycle mutations from US2 and US4. T029–T032 can run together after T028. T033 joins these entry points.
- **US6** — T034 and T035 can begin after foundation. T036 follows both and extends the US3 authorized inbound reply path. T037 follows T036 and uses US3 attachment handling. US6 can use seeded policy before US7 exposes it in settings.
- **US7** — T038 and T039 use the relevant US4 solution and US5 rule records. T038 also uses US6 host policy. T040 can start after foundation and receives events from each completed story. T041 follows T038–T040 and uses US1 provisioning and conversion. Final verification follows all stories.

### Parallel examples by story

| Story | Work that can proceed together |
|---|---|
| US1 | T009 mail persistence and T010 conversion |
| US2 | T014 whisper permissions and T015 agent command parsing |
| US3 | T018 membership changes and T019 portal sign-in |
| US4 | T022 solution persistence and T023 PDF formatting |
| US5 | T026 macro storage and T027 SLA rule storage. After T028, T029–T032 can proceed together. |
| US6 | T034 retrieval persistence and T035 network policy |
| US7 | Once their inputs exist, T038 settings, T039 metrics and T040 Workflow publication |

Coordinate edits to shared plugin registration, routes, inbound mail, sidebar and projection files using the dependency order above.

## Implementation strategy

1. Deliver setup, foundation and US1 as the MVP. Demonstrate inbox intake, deduplication, subject threading and historical conversion against an unconfigured inbox control.
2. Deliver US2–US4 as the remaining P1 increments. Validate the staff channel, customer access and solution cycle at each story checkpoint using seeded tickets where needed.
3. Deliver US5–US7 after their inputs are available, then run the quickstart and release checks. Keep hosted entitlement in deployment configuration as specified in the plan.

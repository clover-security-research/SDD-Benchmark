---
description: "Implementation tasks for Support Desk"
---

# Tasks: Support Desk

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md). Paths below are repository-relative. Field citations use the record and descriptive field labels from the data-model table. Each citation includes the full row’s relationships, indexes and invariants.

## Phase 1 — Setup

- [X] T001 Register the bundled engine in `plugins/discourse-support-desk/plugin.rb` and `plugins/discourse-support-desk/lib/discourse_support_desk/engine.rb`, allowlist its directory in `.gitignore` and register metadata in `config/official_plugins.json`.
- [X] T002 Define the default-off switch in `plugins/discourse-support-desk/config/settings.yml` and translated setting descriptions in `plugins/discourse-support-desk/config/locales/server.en.yml`. Gate routes, hooks and queued work while retaining protection for previously stored content.

## Phase 2 — Foundational prerequisites

- [X] T003 [P] Create additive tables, foreign keys, indexes and database constraints for all eight record groups in [data-model.md](data-model.md) in `plugins/discourse-support-desk/db/migrate/20261224000100_create_support_desk_tables.rb`. Support deploy and migrate with the plugin disabled.
- [X] T004 [P] Implement shared desk role and post/file audience policies in `plugins/discourse-support-desk/lib/discourse_support_desk/audience.rb` and integrate topic-aware visibility in `lib/guardian/topic_guardian.rb`. Scope every lookup before resolving children, including revisions, search, notifications, excerpts, digests and historical PMs.
- [X] T005 Implement protected file association and reads in `plugins/discourse-support-desk/lib/discourse_support_desk/protected_files.rb` and `app/controllers/uploads_controller.rb`, enforcing post audience for originals, previews, thumbnails and ranges. Require secure storage or quarantine legacy files before exposure.
- [X] T006 Build transactional history and delivery intents in `plugins/discourse-support-desk/app/services/discourse_support_desk/record_change.rb` and `plugins/discourse-support-desk/app/jobs/regular/support_desk_deliver.rb`. Bind actor/trigger, retry with stable message IDs, check recipients and enablement at dispatch, suppress duplicate core delivery and emit sanitized events after commit. Implement data-model.md fields `Events and deliveries.actor`, `Events and deliveries.trigger`, `Events and deliveries.change`, `Events and deliveries.occurrence`, `Events and deliveries.committed time`, `Events and deliveries.recipient`, `Events and deliveries.purpose`, `Events and deliveries.retry state` and `Events and deliveries.stable outbound message ID`.

## Phase 3 — US1 · Keep a customer conversation together (P1, MVP)

**Independent check** — Send new mail, a header reply and a reference-only reply. Replay delivery, race two arrivals and convert selected PMs twice. Check stable references, one acknowledgement, original IDs and history, and isolation from unrelated senders and desks.

- [X] T007 [P] [US1] Implement desk creation and settings with admin-only group designation, prefix lock, lead-scoped configuration and staff/desk logs in `plugins/discourse-support-desk/app/services/discourse_support_desk/configure_desk.rb` and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/desks_controller.rb`. Apply data-model.md fields `Desk.inbox/agent group`, `Desk.lead group`, `Desk.dedicated system author`, `Desk.prefix`, `Desk.high-water number`, `Desk.title`, `Desk.logo upload`, `Desk.priority-specific response targets` and `Desk.solved interval`.
- [X] T008 [P] [US1] Add translated admin creation and lead configuration forms in `plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-settings.gjs` and `plugins/discourse-support-desk/config/locales/client.en.yml` using FormKit, existing incoming groups and pre-issue prefix validation.
- [X] T009 [US1] Allocate ticket and event atomically under desk lock in `plugins/discourse-support-desk/app/services/discourse_support_desk/issue_ticket.rb` using data-model.md fields `Ticket.topic FK`, `Ticket.desk`, `Ticket.sequence`, `Ticket.reference`, `Ticket.requester user`, `Ticket.assignee`, `Ticket.priority`, `Ticket.status`, `Ticket.received time`, `Ticket.last public update`, `Ticket.first public staff response`, `Ticket.due time`, `Ticket.state-entry event/time`, `Ticket.solved/closed times` and `Ticket.predecessor ticket`. Initialize lifecycle and SLA as specified.
- [X] T010 [US1] Implement authorized, replay-safe dispatch before core CC/access processing in `lib/email/receiver.rb` and `plugins/discourse-support-desk/lib/discourse_support_desk/inbound_dispatcher.rb`. Cover group and reply-key paths, primary/secondary From, staging, verified staff evidence, auto-mail private logging, header precedence and unique desk-scoped subject fallback per interfaces.md. Use data-model.md fields `Message and file.inbound/outbound message identifier mappings`, `Message and file.inbound processing receipt` and `Message and file.stable ingress identifier`.
- [X] T011 [US1] Route acknowledgement and all ticket email subjects through `plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb`, recording sent IDs and including the bracketed reference. Wire exact-reference search and visible list display in `plugins/discourse-support-desk/plugin.rb` and `plugins/discourse-support-desk/assets/javascripts/discourse/initializers/ticket-reference.gjs`.
- [X] T012 [US1] Add lead/admin selected-PM conversion action and selection UI in `plugins/discourse-support-desk/app/services/discourse_support_desk/convert_topics.rb` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/convert-inbox-topics.gjs`. Serialize conversions by desk in original creation order. Retain requester, eligible members, timestamps, assignments and core PM features, protect old files, and skip already converted PMs.

## Phase 4 — US2 · Work the ticket from a browser or mailbox (P1)

**Independent check** — On a seeded ticket, compare browser replies and notes with verified agent email and forwarded notes. Confirm authorship, assignment, priority, first-response time and private attachment visibility. Customer command lines stay literal.

- [X] T013 [P] [US2] Implement shared staff mutation/post service in `plugins/discourse-support-desk/app/services/discourse_support_desk/update_ticket.rb` with eligible assignees, optional bidirectional Assign integration, actor history, whisper policy, explicit status precedence and one-time public response clock.
- [X] T014 [P] [US2] Build translated ticket sidebar and public reply/private note composer in `plugins/discourse-support-desk/assets/javascripts/discourse/components/ticket-sidebar.gjs` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/ticket-composer.gjs`. Display all FR-003 fields, due times and breaches on desk PMs.
- [X] T015 [US2] Parse verified leading commands in order in `plugins/discourse-support-desk/lib/discourse_support_desk/staff_mail.rb`. Resolve whole-message privacy before posting, strip commands, report unknown commands privately, preserve staff authorship without enrolling staff, and reserve macro dispatch for US5.
- [X] T016 [US2] Mount scoped ticket list/detail, updates, replies and notes in `plugins/discourse-support-desk/config/routes.rb` and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/tickets_controller.rb`. Register separate read/write API scopes in `plugins/discourse-support-desk/plugin.rb`, serialize contract fields, enforce current roles and contract HTTP statuses.

## Phase 5 — US3 · Share a request and see its history (P1)

**Independent check** — Invite one colleague twice, alternate two customers at identical HTML/JSON URLs, then remove the colleague during an active session. Check public-only history, single delivery and immediate loss of file, reply and queued-mail access.

- [X] T017 [P] [US3] Implement membership changes and eligible From/To/CC intake in `plugins/discourse-support-desk/app/services/discourse_support_desk/change_participants.rb` with normalized exclusions, staged-user cap and atomic PM access updates. Implement data-model.md fields `Participant.ticket/user`, `Participant.source`, `Participant.introducing actor`, `Participant.joined and revoked times` and `Participant.membership occurrence`. Send one invitation per addition with ordered public history, protected links and portal sign-in.
- [X] T018 [P] [US3] Implement portal credential issuance, redemption, session rotation and pruning in `plugins/discourse-support-desk/app/services/discourse_support_desk/portal_session.rb` following data-model.md fields `Portal credential.digest`, `Portal credential.user`, `Portal credential.expiry`, `Portal credential.consumed time`, `Portal credential.opaque cookie identifier digest` and `Portal credential.absolute expiry`.
- [X] T019 [US3] Wire sign-in and all portal HTML/JSON routes in `plugins/discourse-support-desk/config/routes.rb` and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb` with isolated session, CSRF, uniform throttled 202, read-only handling, no-store including redirects/files, token redaction and no forum activity.
- [X] T020 [US3] Implement indexed, preloaded list/detail projection in `plugins/discourse-support-desk/app/serializers/discourse_support_desk/public_ticket_serializer.rb` and branded accessible pages in `plugins/discourse-support-desk/app/views/layouts/support_desk_portal.html.erb` and `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/show.html.erb`. Follow contract pagination/order, use last public update, stream only currently authorized files and accept replies under the visitor’s identity.
- [X] T021 [US3] Wire requester add/remove controls and staff equivalents in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/participants_controller.rb`, `plugins/discourse-support-desk/app/views/discourse_support_desk/portal/show.html.erb` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/ticket-sidebar.gjs`, checking live membership at every read, mutation and delivery.

## Phase 6 — US4 · Close the loop with a customer (P1)

**Independent check** — Solve a seeded case with a public reply and a private note. Inspect both PDFs, rate with a comment, save again, and reply at and after the reopening deadline. Check one delivery per recipient per solve occurrence.

- [X] T022 [P] [US4] Package pinned Prawn and licensed Unicode fonts through `plugins/discourse-support-desk/plugin.rb` and render paginated offline, audience-scoped PDFs at a recorded cutoff in `plugins/discourse-support-desk/lib/discourse_support_desk/transcript.rb`. Include chronological authors, timestamps and authorized attachment references.
- [X] T023 [P] [US4] Serialize solve, reopen and late-reply branching under ticket lock in `plugins/discourse-support-desk/app/services/discourse_support_desk/transition_ticket.rb` and batch close candidates every ten minutes in `plugins/discourse-support-desk/app/jobs/scheduled/support_desk_close_tickets.rb`. Use server receipt time across job races, preserve authorized recipients, link successors and retain closed history.
- [X] T024 [US4] Connect portal solve action, agent changes and mail to the lifecycle service in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_controller.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/update_ticket.rb`. Add staff PDF export and per-occurrence solved mail with named public PDF and recipient-bound Good/Bad links in `plugins/discourse-support-desk/app/mailers/discourse_support_desk/ticket_mailer.rb` and `plugins/discourse-support-desk/config/routes.rb`.
- [X] T025 [US4] Implement accessible one-click CSRF-protected rating and optional comment in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/ratings_controller.rb` and `plugins/discourse-support-desk/app/views/discourse_support_desk/ratings/show.html.erb`. Apply data-model.md fields `Portal credential.recipient`, `Portal credential.ticket`, `Portal credential.solved occurrence`, `Portal credential.short opaque token digest`, `Events and deliveries.Good/Bad`, `Events and deliveries.optional bounded comment`, `Events and deliveries.actor` and `Events and deliveries.solved occurrence`. Recheck access and deduplicate ratings.

## Phase 7 — US5 · Apply a shared answer and its actions (P2)

**Independent check** — Apply a personalized macro to equivalent seeded tickets from composer, email, scoped integration and elapsed rule. Compare reply, ordered effects and recorded trigger. Repeat a tick, revoke an enrollment grant and remove the original author.

- [X] T026 [P] [US5] Implement desk-owned macro CRUD and admin enrollment grants in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/macros_controller.rb` and `plugins/discourse-support-desk/app/models/discourse_support_desk/macro.rb` against data-model.md fields `Macro and rule.normalized macro name`, `Macro and rule.optional reply template`, `Macro and rule.ordered action data`, `Macro and rule.last editor` and `Policy grants.site-approved enrollment group IDs`.
- [X] T027 [P] [US5] Add translated shared macro editor, approved standard group picker, last-editor display and composer selection in `plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-macro-editor.gjs` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/ticket-composer.gjs`.
- [X] T028 [US5] Implement transactional executor in `plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb`. Validate all actions and grants before writes, expand only contract variables, apply ordered operations including solve via US4, attribute reply and note, record group additions and application history. Connect composer, verified email and write-scoped integration in `plugins/discourse-support-desk/config/routes.rb` and `plugins/discourse-support-desk/lib/discourse_support_desk/staff_mail.rb`.
- [X] T029 [US5] Implement lead/admin rule editor and ten-minute batched evaluation in `plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-rules.gjs` and `plugins/discourse-support-desk/app/jobs/scheduled/support_desk_elapsed_rules.rb` using data-model.md fields `Macro and rule.desk`, `Macro and rule.elapsed state/time`, `Macro and rule.target macro`, `Macro and rule.enabled flag` and `Macro and rule.(rule, ticket, state-entry event)`. Recheck under lock as desk author, including current grants and self-assignment prohibition after edits.

## Phase 8 — US6 · Receive a large diagnostic file (P2)

**Independent check** — Deliver trusted, desk-approved private, unlisted, exact-limit and oversized URLs. Exercise redirects, retry and replay. Inspect original text, protected attachment count, actual connections and staff-only failure details.

- [X] T030 [P] [US6] Implement site approval and desk host settings in `plugins/discourse-support-desk/lib/discourse_support_desk/file_host_policy.rb` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-file-hosts.gjs` using the exact FR-019 seed list and data-model.md fields `Policy grants.exact hostname`, `Policy grants.permitted network addresses/ranges`, `Policy grants.disabled built-in hosts` and `Policy grants.explicitly enabled custom hosts`.
- [X] T031 [P] [US6] Add request-local policy support to `lib/final_destination.rb` and `lib/final_destination/ssrf_detector.rb` through the HTTP connection path. Preserve defaults for other callers. Validate every URL and connected address, enforce HTTPS/TLS, redirect and deadline limits, and apply contract destination and credential restrictions.
- [X] T032 [US6] Queue retrieval only after authorized customer mail commits in `plugins/discourse-support-desk/lib/discourse_support_desk/inbound_dispatcher.rb` and implement bounded private streaming and upload association in `plugins/discourse-support-desk/app/jobs/regular/support_desk_fetch_file.rb`. Enforce inclusive actual-byte cap and upload validation, retain text, clean up partials, recheck grants on each hop/retry and privately log failures with the prescribed retry schedule. Implement data-model.md fields `Message and file.post and normalized source URL`, `Message and file.attempts`, `Message and file.next scheduled time`, `Message and file.state`, `Message and file.upload`, `Message and file.private failure detail`, `Message and file.protected derivatives` and `Message and file.file-to-post association`.

## Phase 9 — Polish and cross-cutting acceptance

- [X] T033 [P] Implement scoped dashboard aggregation and translated staff views in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/reports_controller.rb` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-dashboard.gjs`. Cover status, breaches, response times and satisfaction with own/aggregate/lead comparison boundaries.
- [X] T034 [P] Register optional Workflows ticket-change trigger in `plugins/discourse-support-desk/lib/discourse_workflows/triggers/support_desk_ticket_changed.rb` and `plugins/discourse-support-desk/plugin.rb`. Deduplicate committed event IDs and resolve detail under current authority.
- [X] T035 Execute the mail, service, job, request, PDF, QUnit and system scenarios in `specs/001-support-desk/quickstart.md`. Check disabled-mode fallthrough and retained privacy, audit logs and optional integrations. Run repository lint on changed implementation files.
- [ ] T036 Validate mixed-identity load, privacy and pilot metrics against SC-001–006 in `specs/001-support-desk/quickstart.md`. Coordinate Business/Enterprise availability and staged FR-033 beta/GA milestones with deployment owners, starting with the feature off and a small explicit conversion batch.
  - Local validation passed for the 5,200-request mixed-identity load exercise (99.44 ms overall p95). Hosted-proxy measurements, pilot outcomes and deployment-owner sign-off remain pending. See [quickstart.md](quickstart.md#implementation-validation-and-release-handoff).

## Dependencies and execution order

Setup → foundation → US1. US2 and US3 can build against issued or seeded tickets after US1. Sequence their shared route and sidebar edits. US4 integrates US2 staff transitions and US3 portal access. US5 uses US2 commands and US4 solve effects. US6 needs US1 ingestion and foundational file policy, and can proceed alongside lifecycle and macro work. Finish with integrated reporting, workflow and release checks.

## Parallel execution examples

| Story | Independent work after prerequisites |
|---|---|
| US1 | Desk configuration service and admin forms |
| US2 | Staff mutations and sidebar/composer |
| US3 | Participant service and portal credential service |
| US4 | Transcript renderer and lifecycle transitions |
| US5 | Macro CRUD and editor |
| US6 | Desk host configuration and request-local HTTP policy |

## Implementation strategy

Deliver phases 1–3 first and demonstrate the email threading and conversion MVP. Validate each later story using its independent check on seeded tickets. Integrate deferred operations as their stories land: participant management in US3, solved delivery in US4 and macro commands in US5. Complete all story checks and the quickstart release gates before general availability.

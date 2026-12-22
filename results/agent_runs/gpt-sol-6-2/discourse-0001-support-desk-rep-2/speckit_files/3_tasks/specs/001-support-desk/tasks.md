---
description: "Dependency-ordered implementation tasks for Support Desk"
---

# Tasks for Support Desk

Inputs are [spec.md](spec.md), [plan.md](plan.md), [data-model.md](data-model.md), [research.md](research.md), [interface contracts](contracts/interfaces.md), and [quickstart.md](quickstart.md). Paths are repository-relative. Migration directories identify new migrations whose timestamps are assigned during implementation. Proposed new filenames identify ownership. Each field list attached to a `data-model.md` citation uses the model's record and field names.

## Phase 1 · Setup

- [ ] T001 Register the bundled Rails engine and Ember plugin in `plugins/discourse-support-desk/plugin.rb` and `plugins/discourse-support-desk/lib/discourse_support_desk/engine.rb`, with a default-off feature setting in `plugins/discourse-support-desk/config/settings.yml` and an engine route entry point in `plugins/discourse-support-desk/config/routes.rb`.

## Phase 2 · Foundational prerequisites

- [ ] T002 Create desk configuration and transactional reference storage in `plugins/discourse-support-desk/db/migrate/` and `plugins/discourse-support-desk/app/models/discourse_support_desk/desk.rb`. Implement `data-model.md` fields `Desk.Inbox group`, `Desk.lead group`, `Desk.prefix`, `Desk.next number`, `Desk.portal title and logo upload`, `Desk.close interval`, `Desk.trusted hosts`, `Desk.system author`, and `Desk.SLA policy`, adding the SLA association when T029 lands.
- [ ] T003 Create ticket, status-entry, event and delivery persistence in `plugins/discourse-support-desk/db/migrate/` and `plugins/discourse-support-desk/app/models/discourse_support_desk/`. Implement `data-model.md` fields `Ticket.Desk`, `Ticket.topic`, `Ticket.immutable number/reference`, `Ticket.requester User`, `Ticket.predecessor Ticket`, `Ticket.status`, `Ticket.priority`, `Ticket.current status entry`, `Ticket.last public activity`, `Ticket.SLA due`, `Ticket.first public staff response`, and `Ticket.close deadline`. Implement `Ticket event / solve event.Ticket`, `Ticket event / solve event.event type`, `Ticket event / solve event.actor User or system`, `Ticket event / solve event.source`, `Ticket event / solve event.timestamp`, `Ticket event / solve event.typed details`, and `Ticket event / solve event.resulting status and solve-time assignee as applicable`. Implement `Delivery / file retrieval.Durable operation key`, `Delivery / file retrieval.event and recipient or source post and normalized URL`, `Delivery / file retrieval.attempt state`, `Delivery / file retrieval.scheduled time`, `Delivery / file retrieval.optional upload`, and `Delivery / file retrieval.last failure`, including inbound Message-ID reservation.
- [ ] T004 Define desk roles, topic eligibility and staff audit policy in `plugins/discourse-support-desk/lib/discourse_support_desk/desk_policy.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/update_desk.rb`. Restrict group selection to admins and scope lead permissions to their own desks.

## Phase 3 · US1 · Keep email conversations on one ticket (P1, first MVP)

**Goal** — Enable a desk, turn group conversations into tickets, and route eligible email replies to the original ticket.

**Independent test** — Enable one desk, exchange mail as a staged requester, reply with each reference form without headers, then convert dated conversations twice and compare references.

- [ ] T005 [P] [US1] Cover default-off behavior, desk isolation, eligible header precedence, subject variants, unknown-sender fallback, redelivery and concurrent allocation/conversion in `plugins/discourse-support-desk/spec/requests/intake_spec.rb`.
- [ ] T006 [US1] Build admin and lead desk configuration and opt-in bulk conversion controls in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/desks_controller.rb`, `plugins/discourse-support-desk/config/routes.rb`, and `plugins/discourse-support-desk/admin/assets/javascripts/`. Validate settings, log desk creation and edits, and expose the converted and already-converted references.
- [ ] T007 [US1] Allocate and persist references under the desk lock and convert eligible topics oldest first with topic ID as tie-breaker in `plugins/discourse-support-desk/app/services/discourse_support_desk/allocate_ticket.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/convert_topics.rb`. Preserve assigned references on replay and through archival.
- [ ] T008 [US1] Dispatch desk mail after screening and before generic reply handling in `lib/email/receiver.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/receive_mail.rb`. Reuse primary/secondary identity resolution, staged-user limits and mail bookkeeping. Reserve delivery identity, authorize same-desk eligible header matches before unambiguous subject fallback, and create a New, Normal ticket for unmatched ordinary mail. Record associated automated mail without invoking public mutations.
- [ ] T009 [P] [US1] Add a canonical bracketed reference and intake acknowledgement through `app/mailers/group_smtp_mailer.rb`, `app/mailers/user_notifications.rb`, and `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/acknowledge_ticket.rb` after T008. Reuse configured group or site delivery and durable operation keys.
- [ ] T010 [P] [US1] Add Guardian-scoped reference indexing and lookup in `lib/search.rb` and the desk ticket list in `plugins/discourse-support-desk/assets/javascripts/discourse/routes/support-desk.gjs` after T008. Preserve group search, bookmarks and moderation behavior.

## Phase 4 · US2 · Work tickets in Discourse or email (P1)

**Goal** — Give desk staff consistent ticket controls, public replies and private notes in both channels.

**Independent test** — Seed a ticket, reply from a verified secondary address with a priority directive, post a note from both channels, and check the sidebar, attribution and first-response credit.

- [ ] T011 [P] [US2] Cover staff identity, command handling, ordinary and desk whispers, notes and files across staff/customer audiences, automated mail, first-response credit and native assignment in `plugins/discourse-support-desk/spec/system/agent_ticket_spec.rb` and `plugins/discourse-support-desk/spec/services/staff_mail_spec.rb`.
- [ ] T012 [US2] Implement locked ticket updates and public reply handling with transactional actor/source events in `plugins/discourse-support-desk/app/services/discourse_support_desk/update_ticket.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/post_reply.rb`. Validate priority, status, tags and assignee, use shared Assign state and events through `plugins/discourse-assign/lib/assigner.rb`, and credit the first public staff reply with the specified New-to-Open behavior.
- [ ] T013 [US2] Apply ticket-specific staff whisper authorization to writes and reads, including topic scopes, search, excerpts, subscriptions, notifications and uploads, through `lib/guardian/post_guardian.rb`, `app/models/topic.rb`, `app/controllers/posts_controller.rb`, `app/controllers/uploads_controller.rb`, and `plugins/discourse-support-desk/lib/discourse_support_desk/public_conversation.rb`. Share the public projection and guard note-only attachments at download time.
- [ ] T014 [P] [US2] Parse recognized staff prologues in `plugins/discourse-support-desk/app/services/discourse_support_desk/process_staff_mail.rb` and wire them into `plugins/discourse-support-desk/app/services/discourse_support_desk/receive_mail.rb` after T012–T013. Support note, status, priority and assignment operations, preserve author and customer text, and report invalid commands privately. Connect macro execution in T032.
- [ ] T015 [P] [US2] Wire authorized ticket updates, public replies and staff notes into the topic experience via `plugins/discourse-support-desk/app/controllers/discourse_support_desk/agent_tickets_controller.rb` and `plugins/discourse-support-desk/assets/javascripts/discourse/components/ticket-sidebar.gjs` after T012–T013. Show reference, requester, participants, status, priority, tags, assignee, SLA due and linked files with translated UI Kit and FormKit controls.
- [ ] T016 [US2] Verify sidebar rendering and interactions with populated ticket fields and note permissions in `plugins/discourse-support-desk/test/javascripts/acceptance/agent-ticket-test.js`.

## Phase 5 · US3 · Share and manage a ticket through the portal (P1)

**Goal** — Let customers manage their public conversation using isolated email authentication and live membership.

**Independent test** — Seed unrelated tickets, invite a colleague by CC, sign in through a one-use link, reply, remove the colleague and verify denial on their existing session and direct file URL.

- [ ] T017 [P] [US3] Cover token replay and expiry, forum session/activity isolation, live removal, HTML/JSON parity, pagination, public replies, unauthorized files and private caching in `plugins/discourse-support-desk/spec/requests/portal_spec.rb`.
- [ ] T018 [US3] Persist and manage participant membership in `plugins/discourse-support-desk/db/migrate/`, `plugins/discourse-support-desk/app/models/discourse_support_desk/participant.rb`, and `plugins/discourse-support-desk/app/services/discourse_support_desk/manage_participants.rb`. Implement `data-model.md` fields `Participant.Ticket`, `Participant.User`, `Participant.active/removed status`, `Participant.activation generation`, and `Participant.adding/removing actor and times`, with attributable changes, staff/requester removal, and deliberate re-addition.
- [ ] T019 [P] [US3] Implement credential persistence and isolated authentication in `plugins/discourse-support-desk/db/migrate/`, `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_auth_controller.rb`, and `plugins/discourse-support-desk/app/services/discourse_support_desk/redeem_portal_token.rb`. Implement `data-model.md` fields `Portal token / session.User`, `Portal token / session.token digest`, `Portal token / session.expiry`, and `Portal token / session.consumed/revoked timestamp`. Use uniform sign-in responses, atomic redemption, clean redirects, credential redaction and the dedicated secure portal cookie.
- [ ] T020 [US3] Admit eligible From, To and CC addresses under the staged-user cap and queue one invitation per activation in `plugins/discourse-support-desk/app/services/discourse_support_desk/receive_mail.rb` and `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_invitation.rb` after T018–T019. Use oldest-first public history, protected file links and portal sign-in. Recheck membership in workers and outbound recipient selection. Wire sidebar participant management in `plugins/discourse-support-desk/assets/javascripts/discourse/components/ticket-sidebar.gjs`.
- [ ] T021 [US3] Implement landing, authorized ticket listing, detail, replies, requester removal and protected attachment routes in `plugins/discourse-support-desk/config/routes.rb`, `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_tickets_controller.rb`, and `plugins/discourse-support-desk/app/views/discourse_support_desk/portal_tickets/`. Share public data across HTML/JSON, list 30 tickets in stable activity order, use private no-store responses, enforce CSRF and current membership, and route replies through the shared mutation service. Add the solve action in T025.

## Phase 6 · US4 · Solve tickets and share the appropriate transcript (P1)

**Goal** — Support the solved lifecycle, audience-appropriate PDFs and recipient feedback.

**Independent test** — Seed a ticket with public replies, notes and files, export as staff, solve twice, verify one public notice per eligible recipient, rate and comment, then exercise replies before and after the close deadline.

- [ ] T022 [P] [US4] Cover transcript audiences, duplicate solves, recipient removal, one rating per solve, and replies on either side of the close deadline in `plugins/discourse-support-desk/spec/requests/lifecycle_spec.rb` and `plugins/discourse-support-desk/spec/jobs/solved_notice_spec.rb`.
- [ ] T023 [P] [US4] Evaluate Prawn with packaged fonts, Unicode, long URLs, pagination and large transcripts in `plugins/discourse-support-desk/spec/lib/transcript_renderer_spec.rb`; configure the validated dependency in `plugins/discourse-support-desk/plugin.rb`.
- [ ] T024 [US4] Implement the shared chronological renderer, staff export and public PDF in `plugins/discourse-support-desk/lib/discourse_support_desk/transcript_renderer.rb` and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/transcripts_controller.rb` after T023. Implement the `data-model.md` `Transcript.Derived ordered projection of posts, authors, timestamps and attachment references` with deterministic ordering and protected attachment references. Expose the authorized staff export in `plugins/discourse-support-desk/assets/javascripts/discourse/components/ticket-sidebar.gjs`.
- [ ] T025 [US4] Connect portal solve and native mutations to the same locked solve/reopen/close path in `plugins/discourse-support-desk/app/services/discourse_support_desk/update_ticket.rb`, `plugins/discourse-support-desk/app/services/discourse_support_desk/post_reply.rb`, `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal_tickets_controller.rb`, `plugins/discourse-support-desk/app/views/discourse_support_desk/portal_tickets/show.html.erb`, `plugins/discourse-support-desk/config/routes.rb`, and `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/close_tickets.rb`. Recheck the deadline under lock, create a same-desk successor for late eligible replies, and persist one solve event per transition with solve-time assignee.
- [ ] T026 [US4] Implement ratings and an idempotent, preview-safe recipient interaction in `plugins/discourse-support-desk/db/migrate/`, `plugins/discourse-support-desk/app/models/discourse_support_desk/rating.rb`, `plugins/discourse-support-desk/app/controllers/discourse_support_desk/ratings_controller.rb`, and `plugins/discourse-support-desk/config/routes.rb`. Implement `data-model.md` fields `Rating.Solve event`, `Rating.recipient`, `Rating.Good/Bad`, and `Rating.optional comment`, checking current access for submission.
- [ ] T027 [US4] Deliver reference-named public PDFs and recipient-bound rating links from `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/send_solved_notice.rb` and `plugins/discourse-support-desk/app/mailers/discourse_support_desk/solved_mailer.rb` after T024–T026. Deduplicate by solve event and recipient, recheck access at delivery, and reuse mail bookkeeping and stable delivery identity.

## Phase 7 · US5 · Apply shared macros (P2)

**Goal** — Apply shared replies and ordered actions with consistent authorization, authorship and audit through four entry points.

**Independent test** — Apply a macro to equivalent seeded tickets from composer, email, integration and SLA. Compare order and actor, revoke a group grant, and check that subsequent applications cannot grant membership.

- [ ] T028 [P] [US5] Cover shared macro behavior across entry points, editor departure, grant revocation, SLA deduplication and scope/idempotency contracts in `plugins/discourse-support-desk/spec/services/apply_macro_spec.rb` and `plugins/discourse-support-desk/spec/requests/integration_spec.rb`.
- [ ] T029 [US5] Create macro, group approval and SLA records in `plugins/discourse-support-desk/db/migrate/` and `plugins/discourse-support-desk/app/models/discourse_support_desk/`. Implement `data-model.md` fields `Macro.Desk`, `Macro.normalized name`, `Macro.reply template`, `Macro.ordered typed action payload`, `Macro.last editor`, `Group grant / private host grant.Desk`, `Group grant / private host grant.destination group or normalized exact hostname`, `Group grant / private host grant.approving admin`, `Group grant / private host grant.approval and revocation times` for group grants, and `SLA policy / rule / execution.Desk targets`, `SLA policy / rule / execution.rule status/elapsed duration/macro`, and `SLA policy / rule / execution.execution status-entry ID and rule ID`.
- [ ] T030 [US5] Implement shared macro CRUD and execution in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/macros_controller.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/apply_macro.rb`. Validate supported placeholders and actions, preflight ordered effects through shared services, record source and actor, reject automated self-assignment, and lock and recheck grants against revocation. Use GroupManager and GroupActionLogger, excluding staff-conferring groups.
- [ ] T031 [US5] Add macro editing, composer selection, SLA policy controls and admin group approval with the standard group picker in `plugins/discourse-support-desk/assets/javascripts/discourse/components/macro-library.gjs`, `plugins/discourse-support-desk/admin/assets/javascripts/`, and `plugins/discourse-support-desk/config/routes.rb`. Show eligibility and validate changes server-side.
- [ ] T032 [P] [US5] Connect the staff email macro directive to the shared executor in `plugins/discourse-support-desk/app/services/discourse_support_desk/process_staff_mail.rb` after T030, retaining the applying staff identity.
- [ ] T033 [P] [US5] Persist deadline and first-response measurements and run elapsed-status evaluation at least every ten minutes in `plugins/discourse-support-desk/app/services/discourse_support_desk/measure_sla.rb` and `plugins/discourse-support-desk/app/jobs/scheduled/discourse_support_desk/evaluate_sla.rb` after T030. Deduplicate execution per rule and status entry, use the desk system author, and wire measurement into `plugins/discourse-support-desk/app/services/discourse_support_desk/post_reply.rb` and `plugins/discourse-support-desk/app/services/discourse_support_desk/allocate_ticket.rb`.
- [ ] T034 [US5] Implement the scoped integration contract with user-bound keys and current desk authority in `plugins/discourse-support-desk/plugin.rb`, `plugins/discourse-support-desk/config/routes.rb`, and `plugins/discourse-support-desk/app/controllers/discourse_support_desk/integration_tickets_controller.rb`. Implement read/write separation, pagination, native response codes, shared mutations, and actor/desk/operation-scoped idempotency with payload mismatch rejection.
- [ ] T035 [US5] Publish committed events through versioned triggers in `plugins/discourse-support-desk/lib/discourse_workflows/support_desk_ticket_event.rb` and `plugins/discourse-support-desk/plugin.rb`. Use contract metadata and enforce desk authority on downstream operations.

## Phase 8 · US6 · Receive linked files (P2)

**Goal** — Copy approved customer file links into tickets while enforcing destination, size and audience rules.

**Independent test** — Send allowed, oversized and unapproved links plus a transient failure. Verify protected copies, preserved source links, staff notes and retry timing.

- [ ] T036 [P] [US6] Cover size boundaries, redirects, destination rejection, private grant revocation, sender attribution and retries in `plugins/discourse-support-desk/spec/jobs/retrieve_linked_file_spec.rb`.
- [ ] T037 [US6] Add shipped trusted hosts and desk-scoped private approval storage and controls in `plugins/discourse-support-desk/db/migrate/`, `plugins/discourse-support-desk/app/models/discourse_support_desk/private_host_grant.rb`, and `plugins/discourse-support-desk/admin/assets/javascripts/`. Implement `data-model.md` fields `Group grant / private host grant.Desk`, `Group grant / private host grant.destination group or normalized exact hostname`, `Group grant / private host grant.approving admin`, and `Group grant / private host grant.approval and revocation times` for private host grants.
- [ ] T038 [US6] Implement bounded streaming to protected uploads with verified TLS, FinalDestination validation per hop and scoped mediated egress in `plugins/discourse-support-desk/lib/discourse_support_desk/file_fetcher.rb`. Verify current grants on redirects and retries, enforce the inclusive 250 MB cap and require the deployment-managed service for private destinations.
- [ ] T039 [US6] Queue accepted customer-email links with durable deduplication and preserve original links in `plugins/discourse-support-desk/app/services/discourse_support_desk/receive_mail.rb`. Attach successful copies with sender attribution and inherited audience, and record private failure notes plus transient retries at five and thirty minutes from initial failure in `plugins/discourse-support-desk/app/jobs/regular/discourse_support_desk/retrieve_linked_file.rb`.

## Phase 9 · Polish and cross-cutting acceptance

- [ ] T040 Build the attributable ticket timeline and desk reports for status counts, breaches, first-response time and lead/admin agent-level CSAT in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/reports_controller.rb`, `plugins/discourse-support-desk/config/routes.rb`, and `plugins/discourse-support-desk/assets/javascripts/discourse/components/desk-reports.gjs`.
- [ ] T041 Run the release workload and access acceptance in `specs/001-support-desk/quickstart.md`, with concurrent delivery of 1,400 solved notices in one hour and 5,200 portal views in 20 minutes. Record HTML and JSON p95 separately against the 300 ms target and exercise session isolation, removal and zero customer-visible notes during load. Run the focused Ruby and QUnit suites and `bin/lint --fix` on changed implementation files.
- [ ] T042 Coordinate hosted Business and Enterprise entitlement, scoped private egress and its validation, February 1, 2027 beta enrollment for Northwind, Kestrel, Tallis and Fernhill, and March 16, 2027 GA with Discourse 3.7. Record hosted readiness and measure routing, solve clicks and rating uptake against SC-01, SC-02 and SC-04 in `specs/001-support-desk/quickstart.md`.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US3 → US4
                                US4 → US5
                                US3 → US6
                       US4 + US5 + US6 → Reports → Acceptance → Hosted rollout
```

Run story tests before implementation where applicable. US2 consumes US1 ticket and mail primitives. US3 consumes US2's public projection and shared reply path. US4 completes the portal solve contract. US5 uses the lifecycle, audit and visibility behavior through US4. US6 can develop retrieval independently once US3 defines protected file access. Serialize its final receiver integration with changes to the same file. Story tests can use seeded tickets and memberships even where production integration requires earlier phases.

## Parallel examples

- US1 · Draft T005 while implementing T006. After T008, T009 and T010 own separate mail and search/list paths.
- US2 · Draft T011 while implementing T012. After T012–T013, T014 and T015 own mail and sidebar paths respectively.
- US3 · Draft T017 while implementing T018. T019 may proceed alongside T018 with separate migrations.
- US4 · Draft T022 alongside the T023 renderer spike. After T023, T024 can proceed alongside the lifecycle mutation work in T025, coordinating the shared UI surface with earlier story work.
- US5 · Draft T028 while implementing T029. After T030 and the settings UI wiring, T032 and T033 can proceed alongside each other.
- US6 · Draft T036 while implementing T037. T038 and its scoped egress validation can proceed while US5 works on macros.

## Implementation strategy

Deliver US1 first using setup and foundation, then validate the mail intake and reference flow as the first operational slice. Add US2, US3 and US4 in sequence to complete the P1 workflow, followed by macros and file retrieval. Treat hosted entitlement and private egress as deployment dependencies. Track settings and UI translations with each surface and apply the repository's relevant authoring skills during implementation.

---
description: "Implementation tasks for Gitea Service Desk"
---

# Tasks: Gitea Service Desk

Use [the specification](spec.md), [plan](plan.md), [research decisions](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [acceptance runs](quickstart.md). Paths are relative to the Gitea checkout unless qualified. New desk-specific files are proposed implementation paths.

## Phase 1 — Setup

- [X] T001 Run the baseline personal reply/unsubscribe regression and prepare the disposable mail sink, IMAP inbox, two desks, private target, principals and hook receivers described in `specs/001-service-desk/quickstart.md`. Read the applicable guides in `docs/development.md`, `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/guidelines-refactoring.md` and `docs/testing.md` before editing.

## Phase 2 — Foundation and privacy gate

- [X] T002 [P] Load the four instance options and defaults from the plan in `modules/setting/service_desk.go` and document them in `custom/conf/app.example.ini`.
- [X] T003 [P] Append the non-default Service Desk unit in `models/unit/unit.go`, preserving existing numeric IDs and team defaults.
- [X] T004 [P] Register desk configuration, team grants, owner bot mappings, historical address allocation and destination approvals in `models/repo/desk.go`. Enforce the unique keys and relationships for [data-model.md](data-model.md) `Desk.Repository ID`, `Desk.enabled`, `Desk.display name`, `Desk.forwarding alias`, `Desk.acknowledgement template`, `Desk.form enabled`, `Desk.fetch images`; [data-model.md](data-model.md) `Desk team.Desk ID`, `Desk team.team ID`; [data-model.md](data-model.md) `Owner bot.Owner ID`, `Owner bot.bot user ID`; [data-model.md](data-model.md) `Mail route.Canonical address`, `Mail route.desk ID`, `Mail route.optional request ID`, `Mail route.active/historical`; [data-model.md](data-model.md) `Desk delivery authorization.Desk ID`, `Desk delivery authorization.webhook ID`.
- [X] T005 [P] Register request, contact, audience, invitation, receipt/outbox, proof, handoff and reporting records in `models/issues/desk.go` and the indexed issue marker in `models/issues/issue.go`. Implement indexes, relationships and constraints for [data-model.md](data-model.md) `Request.Issue ID`, `Request.desk ID`, `Request.source (email/form)`, `Request.reporter contact`, `Request.waiting flag`, `Request.first human public response time`; [data-model.md](data-model.md) `Participant.Request ID`, `Participant.normalized address`, `Participant.delivery spelling`, `Participant.name`, `Participant.reporter/CC`, `Participant.invitation status`, `Participant.optional confirmed account ID`; [data-model.md](data-model.md) `Message.Issue or comment ID`, `Message.request ID`, `Message.actor kind`, `Message.displayed contact`, `Message.audience (participant-visible/agent-only)`, `Message.timestamp`; [data-model.md](data-model.md) `Pending invitation.Request`, `Pending invitation.claimed address`, `Pending invitation.held message and files`, `Pending invitation.confirmer`, `Pending invitation.status`; [data-model.md](data-model.md) `Mail receipt and delivery.Desk`, `Mail receipt and delivery.inbound Message-ID or mailbox/UIDVALIDITY/UID fallback`, `Mail receipt and delivery.linked message`, `Mail receipt and delivery.Outbound event`, `Mail receipt and delivery.request`, `Mail receipt and delivery.recipient`, `Mail receipt and delivery.issued Message-ID`, `Mail receipt and delivery.delivery status`; [data-model.md](data-model.md) `Portal proof.Token digest`, `Portal proof.normalized address`, `Portal proof.expires`, `Portal proof.consumed time`; [data-model.md](data-model.md) `Escalation.Request ID`, `Escalation.target issue ID`, `Escalation.initiating agent`, `Escalation.time`, `Escalation.mirrored event key`; [data-model.md](data-model.md) `Desk event.Request`, `Desk event.stable event ID`, `Desk event.kind`, `Desk event.actor`, `Desk event.time`, `Desk event.source reference`.
- [X] T006 Register the additive version in `modelmigration/migrations.go`. Migrate existing issues as ordinary issues and preserve attachments and grants. Exercise the upgrade on existing fixtures via `modelmigration/migrations_test.go`.
- [X] T007 Implement admin-only transactional enable/update/disable in `services/desk/settings.go`. Validate configuration, same-owner teams and address collisions, create one reserved noninteractive owner bot even under concurrent enables, surface login conflicts and block bot credentials, tokens and recovery. Maintain historical routes on rename and recheck ownership on transfer.
- [X] T008 Centralize current issue-write, desk-write and selected-team authorization in `models/perm/access/desk.go`. Build separate agent and approved-participant projections in `services/desk/access.go`. Keep stored request guards active when intake is disabled.
- [X] T009 Enforce those guards on native issue/comment reads and mutations, references, project cards, activity, feeds and exports, starting at `models/issues/issue_list.go` and `services/issue/issue.go`. Apply eligibility before counting, sorting and paging across repository, global, dashboard and API queries. Keep shared search documents free of desk content, invalidate stale entries and merge authorized SQL results in `modules/indexer/issues/indexer.go`.
- [X] T010 Protect upload, preview, download and storage redirects through `routers/web/repo/attachment.go` and `services/attachment/desk.go`. Bind temporary files to session, desk and audience, validate limits and resolve owning message before access. Delete desk records and blobs during issue/repository cleanup and retain referenced bots.
- [X] T011 Gate post-commit notifications in `services/notify/notify.go` and webhook fanout in `services/webhook/deliver.go`. Restrict native and desk events, mentions, subscriptions, automation, UI and mail to current eligible watchers or individually approved destinations as appropriate. Recheck hook approval before enqueue, redelivery and send, invalidating it on destination or owner change.
- [X] T012 Verify the privacy gate on seeded marked issues using `specs/001-service-desk/quickstart.md` audience enforcement run, including direct IDs, page totals, files, ordinary watchers and hooks, both before and after disablement. Resolve leaks before connecting intake.

## Phase 3 — US1 · Ask for help by email (P1, MVP)

**Independent check.** Send one HTML report with a CC and files through a forwarding alias twice. Check one issue and one acknowledgement per participant, thread replies from two clients, and release a forwarded contribution only after confirmation.

- [X] T013 [P] [US1] Implement exact full-address resolution and desk-local issued-ID threading in `services/mailer/incoming/desk_route.go`. Reject automatic mail and ambiguous/conflicting destinations, preserve historical routes and treat foreign-only references on plain desk mail as new intake.
- [X] T014 [P] [US1] Convert enmime text, HTML-only content and CID parts to safe Markdown and validated files in `services/mailer/incoming/desk_mime.go`. Neutralize remote embeds and Markdown image URLs for all renderers, retaining inert placeholders when fetching is off.
- [X] T015 [US1] Implement shared atomic request creation and customer reply in `services/desk/request.go`. Use native issue numbering, validated files, normalized reporter and deduplicated To/Cc contacts, proven account attribution or owner bot, and durable inbound receipt, audience and outbox intent. Serialize replies, clear waiting, reopen once and capture previous public text. Hold an unknown sender's message/files until a verified existing participant confirms via a request-bound mailbox action; apply confirmation idempotently.
- [X] T016 [US1] Dispatch desk mail before personal token decoding in `services/mailer/incoming/incoming_handler.go`. Honor instance/desk availability, use Message-ID with mailbox/UIDVALIDITY/UID fallback and preserve ordinary reply and unsubscribe handling.
- [X] T017 [P] [US1] Implement post-commit image copying in `services/desk/images.go` using attachment storage and egress policy. Key jobs by message/resource, validate public HTTP(S) dial destinations on every redirect and proxy path, cap count, streamed bytes, image type and elapsed time. Attach audience-matched redacted image-unavailable.txt diagnostics per FR-004 while keeping intake readable.
- [X] T018 [P] [US1] Recover and deliver pending acknowledgement, public reply and status intents in `services/mailer/mail_desk.go`. Recheck membership, address each recipient individually, persist stable issued IDs, set desk display name, instance sender and request Reply-To. Render template with number, reply instructions and portal entry, quoting only the preceding public message for replies.

## Phase 4 — US2 · Work a request privately (P1)

**Independent check.** Seed an open request in a public repo. A desk-only agent can move it from Unassigned to Mine to Waiting, while a visitor sees no request and the customer receives only public messages and files.

- [X] T019 [P] [US2] Implement authorized queue and grouped reporter history queries in `models/issues/desk_queue.go` with the four filters, stable pagination, authorized totals and batched activity, contacts, labels and assignees.
- [X] T020 [P] [US2] Implement serialized agent replies, internal notes, close/reopen and first human public response tracking in `services/desk/conversation.go`. Classify every event and attachment, preserve state on notes and emit durable customer updates only for public replies and actual transitions.
- [X] T021 [US2] Wire the Desk tab, queue, agent-only native issue editing and explicit audience composer in `routers/web/web.go`, `routers/web/repo/desk.go`, `templates/repo/header.tmpl` and `templates/repo/desk/queue.tmpl`. Preserve native labels, projects, milestones, assignment and title edits.
- [X] T022 [US2] Handle authenticated personal replies in `services/mailer/incoming/reply.go` and post-save web/mail actions in `services/desk/commands.go`. Bind agent identity, From, request and action, default to internal and require explicit authenticated public intent. Execute authorized close/reopen/label/assign once per saved command position, excluding customer text, quotes, code and signatures. Report failures privately. Add escalation in T026.
- [X] T023 [US2] Register scoped queue and participant list/add endpoints in `routers/api/v1/api.go`, `routers/api/v1/repo/desk.go` and `modules/structs/desk.go`. Implement contract pagination, errors and idempotent agent invitations. Preserve agent access to native issue/comment endpoints, default native writes to internal and require explicit public intent.
- [X] T024 [US2] Emit stable audience-filtered created/replied desk_request and applicable native events through `services/webhook/desk.go`. Verify ordinary watchers/hooks receive no content and eligible watchers/approved hooks receive the authorized payloads.

## Phase 5 — US3 · Hand a bug to engineering (P2)

**Independent check.** A desk-only agent hands a seeded request to a new private same-owner target. Retry, then comment, close and reopen as the engineer. Verify one target, attributed internal updates, independent states and zero customer mail.

- [X] T025 [P] [US3] Implement scoped target enumeration and transactional handoff in `services/desk/escalation.go`. Revalidate both owners, internal Issues and agent eligibility, copy title, explicit summary and labels, create missing labels as needed and add a protected backlink without excerpts. Create as bot, deduplicate retries, reject conflicting targets and emit the escalated event after commit.
- [X] T026 [US3] Wire confirmation, picker and live reference/title/state in `templates/repo/desk/escalation.tmpl` and `routers/web/repo/desk.go`. Connect /escalate in `services/desk/commands.go` using only newly authored non-command prose. Expose the same operation in `routers/api/v1/repo/desk.go` with contract retry responses.
- [X] T027 [P] [US3] Consume committed engineering comment and state events in `services/desk/mirror.go`. Deduplicate by source event, attribute internal bot notes to the engineer, refresh target state and preserve request state and customer delivery boundaries.

## Phase 6 — US4 · Follow requests across desks (P2)

**Independent check.** Seed two memberships across desks and an unrelated request. Redeem a link, reply with a file, then compare access through a second browser and My requests. Check expired/reused links, unactivated addresses and internal files are denied.

- [X] T028 [P] [US4] Implement mailbox sign-in and independent session expiry in `services/desk/portal.go`. Return a uniform response, mail fresh proof, keep GET preview-safe, consume on explicit POST atomically, rotate session identity and redirect to a clean URL.
- [X] T029 [P] [US4] Build shared paginated public list/detail/file queries in `models/issues/desk_portal.go`. Resolve approved membership per read from the portal address or the signed-in primary and activated secondary addresses; omit agent metadata.
- [X] T030 [US4] Register portal routes outside repository middleware in `routers/web/web.go`, `routers/web/desk/portal.go` and `templates/desk/portal.tmpl`. Support proof, conversation, authorized file downloads, multipart replies and existing-participant confirmation of held contributions.
- [X] T031 [US4] Add My requests navigation and views in `routers/web/user/home.go` and `templates/user/dashboard/desk.tmpl`, reusing the same public projection and current verified addresses.

## Phase 7 — US5 · Submit from the project website (P2)

**Independent check.** With IMAP off and SMTP on, submit to a private support repo with captcha and a permitted file. Check receipt, acknowledgement and access boundaries; repeat with invalid captcha and with the form disabled.

- [X] T032 [P] [US5] Implement the localized public form and numbered receipt with portal entry in `templates/repo/desk/new.tmpl`, rendering only customer form data even for a private repository.
- [X] T033 [P] [US5] Implement guarded GET/POST and multipart validation in `routers/web/repo/desk_form.go`. Require instance, desk and form enablement, CSRF and configured captcha. Use the shared creation service with form source and verified attribution rules, independently of IMAP.
- [X] T034 [US5] Mount the public route in `routers/web/web.go` and connect the template fields, session-bound uploads, acknowledgements and receipt to the handler.

## Phase 8 — US6 · Operate a repository desk (P2)

**Independent check.** Configure one of two repos, change teams and disable intake. Verify immediate permission changes and audit history. With first human responses at two and six minutes and one unanswered request, expect a four-minute median alongside the known source, handoff and customer reopen totals.

- [X] T035 [P] [US6] Compute per-desk source counts, first-response median, escalations and customer reopens in `services/desk/metrics.go`. Exclude unanswered requests and test the empty sample and even-sized sample from the contract.
- [X] T036 [P] [US6] Record admin-restricted settings audit events and operator-only intake diagnostics in `services/desk/audit.go`, wiring configuration and intake commits to report the actor, changes or intake counts specified in the contract without message bodies or secrets.
- [X] T037 [US6] Add admin settings UI in `routers/web/repo/desk_settings.go` and `templates/repo/settings/desk.tmpl`. Wire enablement, teams, alias, display name, acknowledgement, image retrieval, form and per-hook approval/revocation; show address, effective availability and counters.
- [X] T038 [US6] Mount settings routes in `routers/web/web.go` and `routers/api/v1/api.go`. Implement GET/PATCH and DTOs in `routers/api/v1/repo/desk.go` and `modules/structs/desk.go` using admin authorization, repository write scope for mutations, partial updates and contract errors.

## Phase 9 — Polish and release validation

- [X] T039 Complete English strings for all views and email in `options/locale/locale_en-US.json`. Document all desk API types, examples and responses and run make generate-swagger to update `templates/swagger/v1-swagger.generated.json` and its generated companions.
- [X] T040 Prepare “Setting up Service Desk” and the companion versioned cheat-sheet update in the external Gitea documentation repository following `docs/development.md` and `custom/conf/app.example.ini`. Cover forwarding, SMTP/IMAP, dedicated and public repos and team setup.
- [X] T041 Run format and relevant Go, JS, CSS and template lint via `Makefile`. Execute focused routing/permissions/state/projection checks, migration CI across supported engines, mail regression, integration and separate-browser checks per `specs/001-service-desk/quickstart.md`. Verify SC-001–004, remote-image boundaries, retries and disabled-feature regressions. Schedule SC-005 follow-up over two releases against surveyed helpdesk admins and June 2027 partner migrations.

## Dependencies and parallel execution

Setup → foundation → US1 (email MVP). The shared creation and delivery services in US1 support US2, US4 and US5. US3 extends US2's agent workspace and command dispatch. US6 uses committed facts from all channels for its final checkpoint. Complete all six stories before release validation. Use seeded records at story checkpoints so each result can be checked without exercising earlier intake journeys.

| Story | Parallel example |
|---|---|
| US1 | T013 and T014 after the privacy gate; T017 and T018 after intake persistence. |
| US2 | T019 queue queries and T020 conversation transitions before router integration. |
| US3 | After T025, T026 UI/API and T027 event mirroring use distinct files. T025 can overlap independent US4 work. |
| US4 | T028 mailbox proof and T029 projection before portal wiring. |
| US5 | T032 template and T033 handler against the form contract before T034. |
| US6 | T035 metrics and T036 audit before settings integration. |

## Implementation strategy

Validate US1 with a desk provisioned through the foundation service and a mail sink. Its acknowledgement links to the contracted portal address; interactive portal access arrives with US4. Add US2 for the first agent-facing increment, then validate the handoff, customer views, form and admin operations against their independent checks. Serialize edits to shared route registries, locale and Swagger inputs across stories.

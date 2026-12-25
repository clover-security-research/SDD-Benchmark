---
description: "Implementation tasks for Gitea Service Desk"
---

# Tasks: Gitea Service Desk

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/service-desk.md) and [acceptance trials](quickstart.md). Paths below are repository-relative unless identified otherwise. Field citations use the entity and field labels from the data-model table.

## Phase 1: Setup

- [X] T001 Confirm the baseline with `make help`, the toolchains in `go.mod` and `package.json`, and the existing incoming-mail test in `tests/integration`. Read the applicable backend, frontend, development, refactoring and testing guides in `docs/` before changing their areas.

## Phase 2: Foundation and containment

Complete this phase before enabling any path that creates a request.

- [X] T002 [P] Load the global enable switch, portal lifetime, remote image bounds and operator source allowlist in `modules/setting/service_desk.go`; document contract defaults in `custom/conf/app.example.ini`. Make the reply pattern available with IMAP stopped.
- [X] T003 [P] Append the optional Desk unit in `models/unit/unit.go` and expose its independent team write grant without changing existing unit IDs, default units or code permissions.
- [X] T004 Define registered XORM records in `models/desk/desk.go` per data-model.md: `Desk configuration.Repository ID`, `Desk configuration.enabled`, `Desk configuration.form enabled`, `Desk configuration.instructions`, `Desk configuration.acknowledgement template`, `Desk configuration.download-images flag`, `Desk configuration.selected team IDs`, `Owner desk bot.Owner ID`, `Owner desk bot.persisted bot user ID`, `Desk alias.Canonical delivery token`, `Desk alias.desk ID`, `Desk alias.optional issue index`, `Desk alias.active/reserved status`.
- [X] T005 Mark desk issues durably in `models/issues/issue.go` and register request and participant records and indexes in `models/desk/request.go` per data-model.md: `Request.Issue ID`, `Request.repo ID`, `Request.reporter participant`, `Request.original contact name`, `Request.source`, `Request.waiting`, `Request.last activity`, `Request.nullable first public agent reply time`, `Participant.Request ID`, `Participant.normalized address`, `Participant.display address/name`, `Participant.reporter/CC`, `Participant.joined via From/To/Cc/forward/portal approval/agent`, `Participant.optional matched account ID`.
- [X] T006 Register message, file binding and event records in `models/desk/message.go` per data-model.md: `Message.Issue body or comment ID`, `Message.request ID`, `Message.author user/bot ID`, `Message.named external author`, `Message.channel`, `Message.public/internal audience`, `Message.customer/agent/engineering origin`, `Message.ordered event ID`, `File.Existing attachment UUID`, `File.issue/comment binding and inherited audience`, `File.Pending form upload bound to its submission/session`, `Request events.Request ID`, `Request events.kind`, `Request events.source`, `Request events.origin`, `Request events.time`, `Request events.causative message/change ID`.
- [X] T007 Add the additive migration in `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go`. Cover ordinary row defaults, uniqueness and history/queue indexes across supported databases. Extend this migration with each later story's tables before release.
- [X] T008 Implement live agent, participant and administrator checks and reusable audience predicates in `models/perm/access/desk.go`. Account reads use currently eligible addresses, portal reads use the session address. Fail closed on missing metadata and retain historical protection when disabled. Gate mutations on enablement.
- [X] T009 Apply predicates before reads, counts and pagination in `models/issues/issue_list.go` and related issue/comment queries. Enforce them on ordinary web/API detail, edits, revisions, reactions, projects, milestones, references, exports, feeds and dashboard activity. Enforce agent-only title edits and missing-object responses.
- [X] T010 Exclude desk text from shared indexes in `modules/indexer/issues/indexer.go` and merge scoped database hits for permitted messages before totals, snippets and pagination.
- [X] T011 Enforce live binding and audience on downloads, thumbnails and inline reads in `services/attachment/desk.go` and attachment handlers. Stream protected bytes without shared caching or storage redirects. Keep staged uploads private, validate normal limits, bind atomically and expire abandoned files.
- [X] T012 Suppress unsafe generic fan-out before side effects in `services/notify/notify.go`, `services/feed/notifier.go`, `services/actions/notifier.go` and webhook dispatch. Guard mentions, previews, stored notifications and delivery logs. Reserve authorized delivery for T022/T026.
- [X] T013 Implement admin configuration and audited updates in `services/desk/config.go`, including same-owner team checks, limited escaped template variables, forwarding aliases and integration authorization. Serialize first enable and bot provisioning, prohibit bot login/credentials and roll back identity or alias conflicts. Wire rename, transfer and deletion to alias reservation, revalidation and protected-data cleanup via `services/repository/delete.go` and lifecycle handlers.
- [X] T014 Wire the repository settings page in `routers/web/web.go` and `templates/repo/settings/service_desk.tmpl` and GET/PATCH config in `routers/api/v1/repo/desk.go`. Show generated address and expose all contract settings with CSRF or token scope checks, omitted-field preservation, audit and documented error responses.

## Phase 3: US1 — Ask for help by email (P1, MVP)

**Independent test.** Forward mail with a file and duplicate CCs. Verify one issue and one acknowledgement per participant. Direct, forwarded, fresh and header-threaded replies must all reach it. Check unknown senders, conflicting destinations, automatic replies, redelivery and legacy mail using quickstart trials 1–2.

- [X] T015 [P] [US1] Register receipt and delivery records in `models/desk/mail.go` and supply their migration definitions for T007 per data-model.md: `Mail receipt and delivery.Desk ID`, `Mail receipt and delivery.inbound Message-ID or mailbox UIDVALIDITY/UID`, `Mail receipt and delivery.request ID`, `Mail receipt and delivery.resulting event ID`, `Mail receipt and delivery.Outbound recipient`, `Mail receipt and delivery.opaque unique Message-ID`, `Mail receipt and delivery.request/event and status`.
- [X] T016 [P] [US1] Extend MIME extraction in `services/mailer/incoming/payload/desk.go` for authored plain text, sanitized HTML-to-Markdown, accepted files and CID images. Remove all live remote image references from renderable Markdown, HTML and mail quotations.
- [X] T017 [US1] Implement channel-independent transactional creation and append in `services/desk/conversation.go`. Allocate the ordinary issue number, persist marker, author, deduplicated participants, files, receipt, ordered event and delivery intents before notification. Match primary/activated secondary addresses, exclude synthetic addresses, use the owner bot for guests and exclude delivery aliases from CC. Guard concurrent changes and retries, capture previous public message, update activity/waiting/first response and reopen once on customer reply.
- [X] T018 [US1] Dispatch desk mail before legacy decoding in `services/mailer/incoming/incoming_handler.go`. Suppress automatic messages, resolve complete envelope addresses and trusted forwarding headers, prefer explicit request recipient, then same-desk In-Reply-To and References at a plain address. Reject unresolved explicit destinations or ambiguity, create on unmatched plain mail, preserve account reply/unsubscribe behavior.
- [X] T019 [US1] Implement forwarded participation and held-mail approval in `services/desk/invitation.go` with persisted fields per data-model.md: `Pending invitation.Request`, `Pending invitation.sender`, `Pending invitation.proposed CCs`, `Pending invitation.held text/files`, `Pending invitation.confirming participant`, `Pending invitation.expiry and decision`. Match public delivery proof to request, otherwise hold without disclosure. Implement participant-authorized, single-decision service and expiry cleanup; connect portal confirmation in T035.
- [X] T020 [US1] Queue post-commit image work in `services/desk/image.go` per data-model.md: `Image import.Message ID`, `Image import.ordinal`, `Image import.sanitized source reference`, `Image import.status`, `Image import.attachment ID or safe failure reason`. Apply operator and repo settings, public-only policy to redirects and resolved peers, compatible proxy, ten-second deadline, streaming limits and type validation. Persist protected local files or readable placeholders with agent-only sanitized URL/status diagnostics.
- [X] T021 [US1] Compose acknowledgement and participant mail in `services/mailer/desk.go` with configured desk name/template, instance sender, stable request Reply-To, instructions, portal link and loop suppression. Use opaque public references, exclude agent credentials, and quote only the immediate previous public message on replies.
- [X] T022 [US1] Dispatch committed intents in `services/desk/delivery.go` with retry keyed by event/recipient/channel, stored Message-ID and current participation checks. Record desk, index, sender, accepted file and image counts in operator-only intake diagnostics.

## Phase 4: US2 — Work a private support conversation (P1)

**Independent test.** Seed a request in a public repo. Claim and label it, add a note with a file and send a public reply. Compare agent, participant and unrelated watcher reads and deliveries. Verify waiting, reopening, public quotes and inert customer commands using quickstart trials 3–4.

- [X] T023 [P] [US2] Implement paginated open queue, filters, reporter, activity, assignees and labels in `models/desk/queue.go`, retaining ordinary issue search, references, milestones, projects and assignments within the authorized projection.
- [X] T024 [P] [US2] Implement post-save authenticated commands in `services/desk/commands.go` for close, reopen, label and assign. Parse only standalone lines in newly authored text, recheck authority and eligible operands, and track completion per comment/line. Bind personal agent mail credentials to request and verified sender in `services/mailer/incoming/reply.go`. Route ordinary desk mail as customer text.
- [X] T025 [US2] Wire Desk tab, queue filters, claim/label actions, reporter details and explicit public reply/internal note composer via `routers/web/repo/desk.go`, `templates/repo/desk/queue.tmpl` and `templates/repo/desk/request.tmpl`. Save authorized attachments and comments through T017, then run commands. Preserve waiting on notes and notify participants on public replies and close/reopen transitions.
- [X] T026 [US2] Deliver authorized watcher notifications and opted-in integration events in `services/notify/desk.go` and `services/webhook/desk.go`. Preserve issue/comment events, add created/replied events with contract metadata and audience-specific payloads. Recheck watcher, destination and approving admin on retry, suppress duplicates and restrict engineering/internal content to agents.
- [X] T027 [US2] Implement request list and participant list/add endpoints in `routers/api/v1/repo/desk.go` with DTOs in `modules/structs/desk.go` and route registration in `routers/api/v1/api.go`. Apply contract scopes, status codes, filtered totals, pagination and idempotent normalized CC addition.

## Phase 5: US3 — Hand a bug to engineering (P2)

**Independent test.** As a desk-only agent hand a seeded request to a private sibling twice. Verify one labeled issue, no additional grant and an access-checked back-link. Rename, comment and close as an engineer. Verify the snapshot and internal updates, unchanged support state and no customer delivery.

- [X] T028 [P] [US3] Implement escalation records and migration definitions in `models/desk/escalation.go` per data-model.md: `Escalation.Source issue`, `Escalation.target repo and issue IDs`, `Escalation.initiating agent`, `Escalation.summary`, `Escalation.target title/index/state snapshot`, `Escalation.created time`, `Escalation.Processed target event IDs`.
- [X] T029 [P] [US3] Build the agent handoff dialog in `templates/repo/desk/escalate.tmpl` to select an eligible target and confirm a summary; display the agent-only snapshot on the request.
- [X] T030 [US3] Implement the minimal same-owner target selector and atomic bot-authored handoff in `services/desk/escalation.go`. Recheck source grant, target owner and internal issue unit, copy title, confirmed summary and labels, create missing labels, and guard back-link previews. Return existing handoff on repeat and publish the authorized escalated event after commit.
- [X] T031 [US3] Connect dialog, REST escalation and authenticated /escalate command in `routers/web/repo/desk.go`, `routers/api/v1/repo/desk.go` and `services/desk/commands.go`. Use authored email prose as summary or privately request one before creating anything.
- [X] T032 [US3] Consume committed target events in `services/notify/desk_escalation.go`. Refresh title/state and mirror comment and state changes once as bot-authored internal notes naming the engineer, independent of support state.

## Phase 6: US4 — Follow requests across desks (P2)

**Independent test.** Seed two desks with one address as reporter and CC, plus an unrelated request. Redeem one emailed link, reply with a file, attempt unrelated access and retry used/expired links. Verify dashboard history across two activated addresses and revocation on later reads.

- [X] T033 [P] [US4] Implement grant persistence, mail issuance and atomic redemption in `services/desk/portal.go` and `models/desk/portal.go` per data-model.md: `Portal grant.Normalized address`, `Portal grant.random token digest`, `Portal grant.issue/expiry/redemption times`, `Portal grant.Address-bound server session with independent expiry`. Rotate session on POST, cap session expiry at grant expiry and keep tokens out of diagnostics.
- [X] T034 [P] [US4] Implement indexed, paginated history projections in `models/desk/history.go` for a single participating address, a signed-in customer's current eligible addresses and an agent's permitted desks.
- [X] T035 [US4] Register portal routes in `routers/web/web.go`, implement handlers in `routers/web/desk/portal.go` and views in `templates/desk/portal.tmpl`. Support neutral sign-in receipt, read-only GET confirmation, CSRF-checked redemption/approval, fresh links, public history, authorized downloads and reply/upload. Recheck current participation on each request; use T019 for held mail and T017 for replies.
- [X] T036 [US4] Add My requests to the signed-in dashboard and agent-scoped customer history to the workspace via `templates/user/dashboard/my_requests.tmpl`, `routers/web/web.go` and `routers/web/repo/desk.go`, using T034.

## Phase 7: US5 — Offer an account-free web form (P2)

**Independent test.** With IMAP off and SMTP enabled, publish instructions on a private desk and submit a guest report with a file. Verify one acknowledged form-sourced request. Failed captcha, invalid uploads and submissions after disabling the form must create none.

- [X] T037 [P] [US5] Define validated public submission fields in `services/forms/desk.go` for name, email, subject, description and optional files, using existing captcha and upload validation.
- [X] T038 [P] [US5] Build the anonymous multipart form and neutral receipt in `templates/repo/desk/new.tmpl` with admin instructions, instance captcha, CSRF and accessible form labels.
- [X] T039 [US5] Register GET/POST desk/new in `routers/web/web.go` and implement `routers/web/repo/desk_form.go`. Allow direct visits on private desks without repo browsing. Enforce current publication, captcha and file/session checks before writes, then call T017 with form source and send T021 acknowledgement independently of IMAP.

## Phase 8: Polish and cross-cutting acceptance

- [X] T040 [P] Implement agent-only desk reports in `models/desk/report.go` and `templates/repo/desk/report.tmpl`, wiring an authorized web handler. Use the data-model cohorts for source totals, median first public agent response, committed escalations and actual customer reopenings. Verify the four-minute median fixture and empty cohort in quickstart trial 7.
- [X] T041 [P] Write “Setting up Service Desk” in the external Gitea documentation repository following `docs/development.md`. Cover dedicated/public repos, SMTP, alias forwarding, form/portal-only operation and the versioned configuration cheat sheet matching `custom/conf/app.example.ini`.
- [X] T042 Complete English UI and mail strings in `options/locale/locale_en-US.json`. Annotate new REST endpoints in `routers/api/v1/repo/desk.go`, regenerate Swagger with `make generate-swagger` and run `make swagger-validate`.
- [X] T043 Run all eight trials in `specs/001-service-desk/quickstart.md` through normal entry points, including scoped API counts, revocation during queued delivery, direct files, integrations, upgrade and all four technical success criteria. Run focused Go, database-matrix, migration and browser checks from the plan, then fmt and applicable Go/template/JS/CSS lint. Track SC-005 after release.

## Dependencies and execution order

Setup → foundation → US1 conversation service. US2 builds on US1; US3 uses US2 commands and notifications. US4 and US5 use US1 independently of engineering handoff or each other. Run final acceptance after all five stories. Coordinate edits to the shared migration, route registries and locale file when merging increments.

## Parallel execution examples

| Story | Independent work once prerequisites are ready |
| --- | --- |
| US1 | T015 receipt persistence and T016 MIME extraction |
| US2 | T023 queue queries and T024 command parsing |
| US3 | T028 escalation persistence and T029 handoff template |
| US4 | T033 mailbox grants and T034 history queries |
| US5 | T037 submission validation and T038 form template |

## Implementation strategy

Validate US1 first as the email-intake MVP using captured SMTP and IMAP deliveries. The portal link can be checked in the acknowledgement at this checkpoint; US4 supplies the destination and held-mail approval UI. Add US2 for the operational P1 desk, then validate each P2 increment using seeded requests and its independent test. Use the final quickstart run to verify the complete customer and agent journeys together.

Implementation notes

- Form and portal uploads use a single multipart submission. Request-scoped temporary parts are discarded when the HTTP request ends. A successful conversation transaction publishes the attachment binding.
- Migration 370 is the next available version on this branch.
- Acceptance checks exercised SMTP delivery into an IMAP mailbox, four reply paths, duplicate handling, customer and agent access, engineering handoff, portal grant redemption, both registered addresses, and the four-minute reporting fixture. Remote image success used a controlled response fixture.
- The repository integration suite for Service Desk passed on SQLite, PostgreSQL, MySQL and SQL Server. The private form, agent queue and portal confirmation browser checks passed on Chromium, Firefox and WebKit. SC-005 remains a post-release measurement.

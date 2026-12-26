---
description: "Implementation tasks for Gitea Service Desk"
---

# Tasks: Gitea Service Desk

Use the [plan](plan.md), [five stories and acceptance criteria](spec.md), [research decisions](research.md), [data model](data-model.md), [interface contracts](contracts/service-desk.md) and [acceptance run](quickstart.md). Paths below are repository-relative. Model citations use the record and field descriptions from the design table. New filenames identify proposed implementation locations.

## Phase 1 — Setup

- [X] T001 Wire the four operator settings and their defaults and validation from the operator contract into startup in `modules/setting/service_desk.go` and `custom/conf/app.example.ini`. Validate the reply address template independently of IMAP polling.

## Phase 2 — Foundation and confidentiality

Complete this phase before enabling any request producer. Use the research decisions for query placement, transaction boundaries and permission checks.

- [X] T002 [P] Register desk configuration, bot mapping and the optional unit in `models/servicedesk/desk.go` and `models/unit/unit.go`. Implement [data-model.md](data-model.md) fields `Desk configuration.repository ID`, `Desk configuration.Enabled`, `Desk configuration.acknowledgement text`, `Desk configuration.web form enabled`, `Desk configuration.remote downloads enabled`, `Desk configuration.Selected team IDs`, `Desk configuration.authorized repository webhook IDs`, `Owner bot.owner ID` and `Owner bot.UserTypeBot ID`. Include forwarding alias exclusions.
- [X] T003 [P] Register the issue, comment and participant schema and indexes in `models/issues/issue.go`, `models/issues/comment.go` and `models/servicedesk/request.go`. Implement [data-model.md](data-model.md) fields `Request.immutable desk marker`, `Request.issue ID`, `Request.intake source`, `Request.reporter display name`, `Request.reporter mailbox`, `Request.waiting flag`, `Request.first public human agent reply timestamp`, `Request.customer reopen count`, `Participant.issue ID`, `Participant.normalized mailbox`, `Participant.role`, `Participant.display name`, `Participant.confirmation status`, `Participant.optional verified user association`, `Conversation.Issue`, `Conversation.visibility`, `Conversation.actor kind`, `Conversation.mailbox attribution` and `Conversation.attachment`. Preserve display addresses and native issue metadata.
- [X] T004 [P] Register workflow tables, uniqueness keys and recovery indexes in `models/servicedesk/workflow.go` per [data-model.md](data-model.md): `Credentials.digest`, `Credentials.purpose`, `Credentials.expiry`, `Credentials.redemption time`, `Credentials.mailbox`, `Credentials.request/submission/inviter binding`; `Submission and mail receipt.desk`, `Submission and mail receipt.mailbox`, `Submission and mail receipt.pending body`, `Submission and mail receipt.file references`, `Submission and mail receipt.inbound Message-ID`, `Submission and mail receipt.source mailbox`, `Submission and mail receipt.UIDVALIDITY`, `Submission and mail receipt.IMAP UID`, `Submission and mail receipt.outgoing Message-ID`; `Delivery and action records.logical event`, `Delivery and action records.audience`, `Delivery and action records.recipient/destination`, `Delivery and action records.status`, `Delivery and action records.stable Message-ID`, `Delivery and action records.previous public message ID`, `Delivery and action records.attempts`, `Delivery and action records.comment`, `Delivery and action records.authored line ordinal`, `Delivery and action records.private outcome`, and image job fields `Delivery and action records.message`, `Delivery and action records.reference`, `Delivery and action records.source URL`, `Delivery and action records.lifetime` and `Delivery and action records.safe status`.
- [X] T005 Register escalation and mirror records in `models/servicedesk/escalation.go` per [data-model.md](data-model.md): `Escalation.Source issue`, `Escalation.target repo/issue`, `Escalation.initiating agent`, `Escalation.timestamp`, `Escalation.source event ID` and `Escalation.link/event pair`. Register the upgrade for T002–T005 in `modelmigration/migrations.go` with ordinary/public legacy defaults and desks initially disabled.
- [X] T006 Implement live agent and repository-admin authorization in `models/perm/desk.go` using issue write or designated repository team desk write for agent access. Apply it before expansion, counts and pagination in `models/issues/issue_list.go` and ordinary web/API issue and comment reads and writes. Cover lists, direct links, references, cards, feeds, exports and activity. Combine authorized database desk search with general results before paging and exclude desk content from general indexes.
- [X] T007 Bind upload ownership and downloads to principal, parent and conversation visibility in `routers/web/repo/attachment.go` and the corresponding API paths. Preserve classification on edits, renames, disablement and generic move/transfer operations. Retain authorized historical reads and suspend disabled-desk intake and customer writes.
- [X] T008 Gate mentions, subscriptions, watcher mail, legacy reply tokens and issue/comment hooks in `services/notify/notify.go`, `services/mailer/incoming/reply.go`, `services/webhook/webhook.go` and `services/webhook/deliver.go`. Require explicit desk authorization for repository hooks and recheck before preview, queue delivery and redelivery.
- [X] T009 Implement admin-only desk settings UI and GET/PATCH settings contract in `routers/web/repo/setting/desk.go`, `templates/repo/settings/desk.tmpl` and `routers/api/v1/repo/desk_settings.go`; register routes, show intake address, validate all changes together and provision the scoped non-interactive owner bot transactionally. Reject login collisions. Audit [data-model.md](data-model.md) fields `Metrics and audit.actor`, `Metrics and audit.desk`, `Metrics and audit.time` and `Metrics and audit.changed enablement, team or form setting`.

## Phase 3 — US1: Get help by email (P1, MVP)

**Independent check.** Send a file through a forwarding alias with a CC. Inspect both acknowledgements, confirm a newcomer and follow direct and header-matched replies to one index. Replay a message and verify the comment count. Verify account attribution with each activated mailbox.

- [X] T010 [P] [US1] Resolve exact trusted desk recipients, including ambiguous hyphenated names and retained aliases, before legacy token handling in `services/mailer/incoming/incoming.go`. Preserve MIME parts and threading headers. Reject auto-replies, conflicting routes and missing numbered targets. Match plain-address references only within the desk.
- [X] T011 [P] [US1] Implement MIME text selection, sanitized HTML-to-Markdown, CID files and inert remote references for both Markdown and HTML in `services/servicedesk/media.go`. Apply upload limits and queue bounded image jobs after commit. Check proxy/egress on redirects, stream limits, actual type and deadline. Replace failures with safe diagnostics per the email contract.
- [X] T012 [US1] Implement normalized mailbox participants and verified primary/activated secondary attribution in `services/servicedesk/identity.go`. Implement invitation issuance/revocation, agent approval and single-use mailbox/submission challenges in `routers/web/desk/confirm.go`; show the authored action, atomically claim proof and recheck current rights. Keep newcomers pending until confirmed and invited or approved.
- [X] T013 [US1] Implement shared create/append transactions in `services/servicedesk/request.go`. Serialize per request, persist issue/comment visibility, reporter or scoped bot attribution, files, deduplicated To/Cc excluding routes and aliases, receipt and delivery intents together. Apply waiting, first human reply and customer reopen transitions once. Wire the incoming handler in `services/mailer/incoming/incoming_handler.go`.
- [X] T014 [US1] Implement recoverable after-commit dispatch and restricted intake diagnostics in `services/servicedesk/delivery.go`. Send individual numbered acknowledgements with portal URL and numbered Reply-To, public replies quoting the saved preceding public message, and close/reopen mail. Preserve outbound threading IDs, deduplicate overlapping recipients within audience, and log desk, index, sender and attachment/image counts only to operators.

## Phase 4 — US2: Work a private support queue (P1)

**Independent check.** Seed an open request. Claim it from Unassigned, reply around an internal note with a file, then compare the agent, participant and ordinary watcher across web, API, mail and hooks. Only authorized staff can retrieve the internal file.

- [X] T015 [P] [US2] Implement scoped open queue, filters, paging and request-list REST contract in `models/servicedesk/queue.go` and `routers/api/v1/repo/desk_requests.go`; wire the Desk tab and rows in `templates/repo/desk/queue.tmpl` and `routers/web/repo/desk.go`.
- [X] T016 [P] [US2] Implement agent request detail, verified-address customer history, participant management and GET/POST participants contract in `templates/repo/desk/request.tmpl`, `routers/web/repo/desk_request.go` and `routers/api/v1/repo/desk_participants.go`. Support claim, agent-only title editing, native metadata, public replies and internal notes/files via shared services. Make repeat CC additions return the existing participant.
- [X] T017 [US2] Route existing issue/comment integrations through the same desk write semantics in `routers/api/v1/repo/issue_comment.go`. In `services/servicedesk/commands.go` execute authenticated standalone close, reopen, label and assign commands after save, once per authored line, with private failures. Exclude code, quotes, forwarded history and customer input. Provide the escalation action entry point completed in US3.
- [X] T018 [US2] Emit authorized created/replied desk events alongside applicable issue events in `services/webhook/notifier.go` using contract payloads and visibility. Deliver ordinary authorized watcher notifications, preserving separation from customer mail. Implement agent-facing reporting in `models/servicedesk/metrics.go` and `templates/repo/desk/metrics.tmpl` per [data-model.md](data-model.md) fields `Metrics and audit.source`, `Metrics and audit.creation time`, `Metrics and audit.first public human reply`, `Metrics and audit.escalation` and `Metrics and audit.customer reopen transitions`; handle even and empty median samples.

## Phase 5 — US3: Hand a bug to engineering (P2)

**Independent check.** As a desk-only agent, escalate to a private same-owner target. As engineer, comment and close. Verify one link, internal updates, unchanged request state and separate permissions. An ineligible target leaves no partial handoff.

- [X] T019 [P] [US3] Build same-owner native-issue target discovery and confirmed bot handoff in `services/servicedesk/escalation.go`. Recheck eligibility at execution, create missing labels, engineering issue and link atomically, return existing handoff on repeat and emit escalated event after commit.
- [X] T020 [P] [US3] Implement mirror handling in `services/servicedesk/mirror.go` against persisted links. Revalidate ownership after transfers, deduplicate committed target events and create bot internal notes naming the engineer without changing support state or notifying customers.
- [X] T021 [US3] Connect reviewed web preview, confirmed email /escalate action and escalation REST contract in `routers/web/repo/desk_escalation.go`, `services/servicedesk/commands.go` and `routers/api/v1/repo/desk_escalation.go`. Use authored prose or title for email summary. Show restricted back-link on target and only target reference, current title and state on desk. Surface failures privately.

## Phase 6 — US4: Follow requests across desks (P2)

**Independent check.** Redeem a link for a mailbox participating on two desks. Read and reply with a file on both, deny direct access to an unrelated request, reject expired/reused links and verify the dashboard deduplicates verified addresses.

- [X] T022 [P] [US4] Implement uniform portal sign-in response, email delivery, scanner-safe GET and atomic redemption POST with session rotation in `routers/web/desk/portal_auth.go` and `templates/desk/signin.tmpl`. Use the configured lifetime and [data-model.md](data-model.md) field `Credentials.mailbox identity` for the dedicated portal session.
- [X] T023 [P] [US4] Implement public conversation/file projection and distinct cross-desk reporter/confirmed CC queries in `models/servicedesk/customer.go`. Resolve current verified account mailboxes for dashboard My requests and link to customer views from `templates/user/dashboard/navbar.tmpl`.
- [X] T024 [US4] Register the contract portal and request URLs and dashboard handler in `routers/web/web.go` and `routers/web/desk/portal.go`. Render list/detail in `templates/desk/portal.tmpl`; enforce membership on every read, file download and CSRF-protected multipart reply. Bind uploads to the session, including for participating agents.

## Phase 7 — US5: Offer a web intake form (P2)

**Independent check.** With IMAP off, submit a valid captcha and file without repository access. Check source, attribution, receipt and acknowledgement. Invalid captcha and posting a stale disabled form must leave the request count unchanged.

- [X] T025 [P] [US5] Build the multipart form and history-free receipt in `templates/repo/desk/new.tmpl` with the contract fields, instance captcha and upload controls.
- [X] T026 [P] [US5] Register public desk/new GET/POST in `routers/web/web.go` and implement `routers/web/repo/desk_new.go`. Recheck instance, desk and form settings on submission, validate captcha, fields and file ownership/limits, then call shared web-source creation with mailbox proof for account attribution. Send numbered Reply-To and portal instructions when incoming mail is disabled.

## Phase 8 — Polish and release validation

- [X] T027 Complete English strings in `options/locale/locale_en-US.json` and REST schemas in `modules/structs/servicedesk.go`. Check all desk endpoints against `specs/001-service-desk/contracts/service-desk.md` for token scopes, paging, concealment, validation and response codes. Run make generate-swagger and make swagger-validate.
- [X] T028 Prepare “Setting up Service Desk” and the configuration cheat-sheet update through the companion documentation process, using `custom/conf/app.example.ini` and `specs/001-service-desk/quickstart.md` for forwarding, preserved recipients, SMTP, IMAP, portal and form-only setup.
- [ ] T029 Validate the five story checkpoints and cross-channel checks in `specs/001-service-desk/quickstart.md`. Follow the plan's Go, real-database, migration and Playwright coverage, including retry/concurrency and legacy incoming mail, all supported databases and ordinary issues on upgrade. Run make fmt and applicable lint targets. Record staging evidence by February 22, 2027 and gate freeze and release on confidentiality and handoff results. Schedule the SC-005 survey and June migration confirmations with the release owner.


Local migration, database, browser and release-check results are recorded in [the validation record](quickstart.md#release-validation-record). T029 remains open for the external staging exercises, release-owner scheduling and customer confirmations.

## Dependencies and parallel execution

Setup → Foundation → US1 shared intake. Within the foundation, T002–T004 can run together; T005 joins their schemas. Complete T006–T009 before accepting submissions. US2, US4 and US5 depend on US1 services. US3 depends on US2's agent actions and events. All five stories feed final validation. Serialize route registration and shared template edits when integrating branches.

| Story | Parallel example |
|---|---|
| US1 | T010 routing and T011 MIME processing use separate files and the email contract. |
| US2 | T015 queue and T016 detail/participants share completed request services. |
| US3 | T019 handoff creation and T020 mirror consumption use the foundation's link schema. |
| US4 | T022 sign-in and T023 customer projection meet in T024. |
| US5 | T025 template and T026 handler can use the agreed multipart fields independently. |

## Implementation strategy

Use US1 after the privacy foundation as the email-intake MVP. Exercise it in isolation with captured mail and fixture requests. Pair US1 with US2 for the first operational agent pilot as the plan directs. The acknowledgement's portal destination and the dashboard acceptance check become end-to-end verifiable with US4. Add engineering handoff, cross-desk history and optional web intake incrementally, repeating earlier visibility checks after each integration.

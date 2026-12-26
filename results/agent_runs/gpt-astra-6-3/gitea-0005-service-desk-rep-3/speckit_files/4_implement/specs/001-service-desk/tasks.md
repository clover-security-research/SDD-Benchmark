---
description: "Implementation tasks for Gitea Service Desk"
---

# Tasks: Gitea Service Desk

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart.md](quickstart.md). Paths start at the repository root. [P] denotes parallel work within the groups below. Story numbers retain the specification IDs.

Field citations use the record name and the field wording in the model table, expanding grouped fields and omitting constraint adjectives. Related records described within a row use that row's name. Follow the cited uniqueness, lifecycle, indexing and transaction rules. Acceptance checks use the supplied quickstart. No separate test-authoring phase is assumed.

## Phase 1 — Setup

Prepare the existing application and keep intake off.

- [X] T001 [P] Check toolchain versions in `go.mod` and `package.json`, run `make help` and prepare the disposable mail and database environment in `specs/001-service-desk/quickstart.md`
- [X] T002 [P] Load and validate the four operator defaults from contracts/interfaces.md in `modules/setting/service_desk.go` and `modules/setting/setting.go`

## Phase 2 — Foundation

Block every story until marked issues stay confidential across all ordinary issue paths.

- [X] T003 [P] Append the opt-in unit outside public and default grants in `models/unit/unit.go` and resolve live issue-write or desk-write without broader access in `models/perm/access/repo_permission.go`
- [X] T004 [P] Add the marker in `models/issues/issue.go` and register the additive upgrade preserving ordinary issues in `modelmigration/migrations.go` and `modelmigration/v1_27/v343.go` per data-model.md `Issue.IsServiceDesk`
- [X] T005 [P] Register settings and separately owned team grants in `models/desk/desk.go` per data-model.md `Desk.repo ID`, `Desk.enabled`, `Desk.form enabled`, `Desk.copy remote images`, `Desk.display name`, `Desk.receipt template`, `Desk.timestamps`, `Desk.selected grants`
- [X] T006 [P] Register indexed request metadata linked to native issue fields in `models/desk/request.go` per data-model.md `Request.issue ID`, `Request.desk ID`, `Request.source`, `Request.reporter participant ID`, `Request.waiting flag`, `Request.last activity`, `Request.first public agent reply time`, `Request.customer reopen count`
- [X] T007 [P] Register membership and enforce reporter and address invariants in `models/desk/participant.go` per data-model.md `Participant.request ID`, `Participant.normalized address`, `Participant.name`, `Participant.role`, `Participant.origin`, `Participant.status`, `Participant.confirmer`, `Participant.time`, `Participant.user ID`
- [X] T008 [P] Register conversation records and file associations in `models/desk/message.go` per data-model.md `Message.request ID`, `Message.ordered ID`, `Message.issue body`, `Message.comment reference`, `Message.channel`, `Message.sender name`, `Message.sender address`, `Message.attributed user or bot`, `Message.actor kind`, `Message.visibility`, `Message.time`, `Message.attachments`, `Message.agent-only restriction`
- [X] T009 [P] Register bidirectional links and mirror deduplication in `models/desk/escalation.go` per data-model.md `Escalation.request`, `Escalation.initiating agent`, `Escalation.target repository`, `Escalation.target issue`, `Escalation.time`, `Escalation.originating action ID`, `Escalation.link`, `Escalation.source event ID`
- [X] T010 Implement fail-closed row and parent checks in `models/issues/issue.go`, `routers/web/repo/issue_view.go` and `routers/api/v1/repo/issue.go` for issue and comment reads and mutations including missing metadata, move and conversion
- [X] T011 [P] Apply actor predicates before counts and paging in `models/issues/issue_search.go`, `models/issues/issue_stats.go`, `models/issues/issue_project.go` and `models/issues/issue_xref.go` including labels, milestones, dashboard and previews
- [X] T012 [P] Exclude marked content on indexing and rebuild in `modules/indexer/issues/indexer.go` and merge authorized SQL hits by ID before ordering and paging in `services/issue/search.go`
- [X] T013 [P] Guard parent and file access before redirects in `routers/web/repo/attachment.go` and `services/attachment/desk.go` including API downloads, streaming privately without shared caching
- [X] T014 [P] Filter activity, feeds, mentions and exports in `services/notify/desk.go`, `routers/web/feed/desk.go` and `services/migrations/desk.go`, preserving protection through export and restore
- [X] T015 [P] Require explicit desk subscription and live authorized destination principals for sensitive normal and desk events at enqueue and dispatch in `services/webhook/desk.go` and `models/webhook/webhook.go`
- [X] T016 Wire independent desk route guards in `routers/web/web.go` and `routers/api/v1/api.go` with CSRF, hidden-resource responses, live rights, REST token scopes and contract errors without requiring ordinary issue access

## Phase 3 — US6 Configure and supervise a desk (P1)

Enable controlled administration. Independently toggle a public desk, revoke a team in an existing session, inspect audit and verify retained protection. Check receipt text with US1.

- [X] T017 [P] [US6] Register the owner identity in `models/desk/bot.go` and provision under lock on first enable with collision rejection, no login, tokens or ordinary grants in `services/desk/bot.go` per data-model.md `DeskBot.owner ID`, `DeskBot.bot user ID`
- [X] T018 [P] [US6] Register restricted change history in `models/desk/audit.go` per data-model.md `Audit.desk`, `Audit.actor`, `Audit.operation`, `Audit.time`, `Audit.changed settings`, `Audit.team IDs`
- [X] T019 [US6] Implement admin-only changes, audit writes, grant reconciliation preserving independent rights, cache invalidation and instance/repository intake gates retaining historical access in `services/desk/settings.go`
- [X] T020 [P] [US6] Expose GET/PATCH config with omitted-field preservation in `modules/structs/desk_config.go` and `routers/api/v1/repo/desk_config.go`
- [X] T021 [P] [US6] Build GET/POST settings, team selection, receipt, display name, image and form controls, forwarding address and admin audit view in `routers/web/repo/setting/desk.go` and `templates/repo/settings/desk.tmpl`

## Phase 4 — US1 Open and continue a request by email (P1)

Accept and thread mail exactly once. Forward a photo and two recipients, replay it, change subject, use references and confirm a new sender. Check one ordered thread and individual receipts.

- [X] T022 [P] [US1] Register inbound claims and outgoing lookup records in `models/desk/mail.go` per data-model.md `MailReceipt.desk ID`, `MailReceipt.inbound Message-ID`, `MailReceipt.stable raw-message digest`, `MailReceipt.message ID`, `MailReceipt.processing counts`, `MailReceipt.outbound RFC Message-IDs`, `MailReceipt.desk`, `MailReceipt.request`, `MailReceipt.delivery references`
- [X] T023 [P] [US1] Register durable retries in `models/desk/delivery.go` per data-model.md `Delivery.event`, `Delivery.destination`, `Delivery.kind`, `Delivery.stable outbound ID`, `Delivery.state`, `Delivery.attempts`, `Delivery.retry time`
- [X] T024 [P] [US1] Register deferred copies in `models/desk/image.go` per data-model.md `Delivery.message`, `Delivery.occurrence`, `Delivery.protected source URL`, `Delivery.result file`, `Delivery.placeholder`
- [X] T025 [P] [US1] Resolve envelope aliases and all valid splits against real desks in `services/mailer/incoming/desk.go` and branch after auto-response detection in `services/mailer/incoming/incoming.go`, preserving personal and unsubscribe tokens
- [X] T026 [P] [US1] Normalize eligible primary and activated secondary identities for attribution only, retain sender or owner bot and deduplicate To/Cc excluding sender and aliases in `services/desk/identity.go`
- [X] T027 [P] [US1] Prefer plain text, convert HTML via x/net/html to escaped Markdown, bind CID files and report omitted upload names under existing limits in `services/desk/content.go`
- [X] T028 [US1] Rewrite remote images before any rendering across channels in `services/desk/images.go` and enqueue bounded asynchronous copies via `modules/queue/desk.go` with disabled and excess placeholders
- [X] T029 [US1] Enforce proxy, redirect and resolved destination policy, credential exclusion, timeout, byte and MIME checks and sanitized agent-only failure files per contract in `services/desk/image_worker.go`
- [X] T030 [US1] Resolve direct and referenced replies, reject ambiguous, foreign, missing or conflicting targets and claim receipt within the write transaction in `services/desk/thread.go`
- [X] T031 [US1] Create marked numbered issues before side effects or append serialized public comments in `services/desk/intake.go` and `services/issue/desk.go`, committing files, membership, jobs and event intents atomically, cleaning staged failures and suppressing attributed account privileges
- [X] T032 [US1] Apply active customer transitions and defer new threaded CC rights and state until confirmation with latest-message check in `services/desk/participants.go`
- [X] T033 [P] [US1] Send customized individual receipts, portal instructions, indexed Reply-To when configured, public-only quotes and status mail in `services/desk/mail.go` and `templates/mail/desk.tmpl`, persisting outgoing IDs first and retrying independently after live membership checks
- [X] T034 [P] [US1] Emit created and public replied payloads alongside authorized issue/comment events and recheck watcher rights at dispatch in `services/notify/desk_events.go` and `services/webhook/desk_events.go`
- [X] T035 [P] [US1] Record restricted per-message desk, index, sender and file/image counts in `services/desk/debug.go`

## Phase 5 — US2 Work privately and answer customers (P1)

Triage and reply safely. Seed a public request, take and label it, add a note with a file, reply and close by authenticated mail. Compare agent, watcher and participant views and raw mail.

- [X] T036 [P] [US2] Implement paginated queue predicates, all four filters and REST state options in `models/desk/queue.go`
- [X] T037 [P] [US2] Implement take, assignment, labels, title, milestones, projects, close/reopen and participant add, confirm and removal with immediate read and queued mail revocation in `services/desk/triage.go`
- [X] T038 [US2] Require explicit visibility on web and API comments, bind files, update activity, waiting and first response, emit status only on change and isolate notes in `services/desk/reply.go` and `services/issue/comments.go`
- [X] T039 [US2] Authenticate agent mail with personal credential, eligible sender and current rights in `services/mailer/incoming/reply.go` and route to public reply while treating shared intake as customer text
- [X] T040 [US2] Execute standalone unquoted non-code close, reopen, label and assign actions after web or mail comment commit in `services/desk/actions.go` with live checks, ordinal retry keys and private failures
- [X] T041 [P] [US2] Expose request list, participant GET/POST with idempotent results, issue marker and comment visibility per contract in `routers/api/v1/repo/desk.go`, `modules/structs/desk.go` and `modules/structs/issue.go`
- [X] T042 [P] [US2] Build agent-only Desk tab, open queue, filters and conversation with sender, CC, source, files, triage controls, private errors and audience selector in `routers/web/repo/desk.go`, `templates/repo/desk/list.tmpl` and `templates/repo/desk/view.tmpl`

## Phase 6 — US3 Submit through a website (P1)

Allow account-free intake. With incoming mail off, submit a file signed out and verify web origin and receipt. Disabled form and failed captcha must leave no writes or mail.

- [X] T043 [P] [US3] Validate multipart fields, instance captcha, intake and form gates before shared web intake in `routers/web/repo/desk_new.go`
- [X] T044 [P] [US3] Create name, email, subject, description, upload and captcha controls plus generic acknowledgement in `templates/repo/desk/new.tmpl`
- [X] T045 [US3] Register public GET/POST desk/new independently of repository browsing in `routers/web/web.go` and verify portal-only receipt instructions in `services/desk/mail.go`

## Phase 7 — US4 Find personal requests across desks (P2)

Recover participant history. Seed two desks, compare email and linked-account views, post a file, replace expired or spent links and deny unrelated, removed and private content even for dual-role users.

- [X] T046 [P] [US4] Register invitation and address session storage in `models/desk/portal.go` per data-model.md `PortalInvitation.token digest`, `PortalInvitation.normalized address`, `PortalInvitation.issued`, `PortalInvitation.expires`, `PortalInvitation.consumed`, `PortalInvitation.session`, `PortalInvitation.address`, `PortalInvitation.expiry`, `PortalInvitation.revocation`
- [X] T047 [P] [US4] Query paginated open and closed active memberships by current eligible addresses and restrict grouped agent history to authorized desks in `models/desk/history.go`
- [X] T048 [US4] Implement rate-limited uniform link requests, digest-only storage, scanner-safe GET and atomic confirmation POST, replacement and bounded secure HTTP-only sessions without token logging in `services/desk/portal.go` and `templates/mail/desk_login.tmpl`
- [X] T049 [US4] Project public messages only and recheck active membership, file ownership and visibility on each detail, download, upload, reply and CC confirmation in `services/desk/customer.go`
- [X] T050 [P] [US4] Wire portal and child routes from contracts/interfaces.md with address sessions and signed-in customer access in `routers/web/desk/portal.go`, `routers/web/web.go` and `templates/desk/portal.tmpl`
- [X] T051 [P] [US4] Add My requests dashboard entry and list using the same customer projection in `routers/web/user/desk.go` and `templates/user/dashboard/desk.tmpl`
- [X] T052 [P] [US4] Show permitted customer history in `routers/web/repo/desk.go` and `templates/repo/desk/view.tmpl`

## Phase 8 — US5 Hand a bug to engineering (P2)

Share a reviewed summary without granting repository access. Use a new private same-owner target, inspect matching labels and backlink, comment and close there. Verify private mirrors, unchanged request state and rollback on failure.

- [X] T053 [P] [US5] List current same-owner issue destinations including private repositories without membership in `services/desk/destinations.go`, rejecting foreign owners before lookup
- [X] T054 [US5] Recheck owner and agent, atomically create bot issue, matching missing labels, guarded backlink, link and escalated event in `services/desk/escalate.go`, transferring only reviewed title, summary and labels and preserving comments on failure
- [X] T055 [P] [US5] Add destination picker, confirmation, failure feedback and live reference, title and state in `routers/web/repo/desk.go` and `templates/repo/desk/view.tmpl`
- [X] T056 [P] [US5] Implement scoped POST escalations and populate request list references in `routers/api/v1/repo/desk.go` and `modules/structs/desk.go`
- [X] T057 [P] [US5] Connect /escalate to ordered processing with unquoted prose or title fallback in `services/desk/actions.go`
- [X] T058 [P] [US5] Mirror committed engineering comments and state events once as engineer-attributed internal bot notes without recursion or customer effects in `services/notify/desk_mirror.go` and `services/desk/mirror.go`

## Phase 9 — Polish and cross-cutting concerns

Complete operator support and release verification.

- [X] T059 [P] Expose source totals, distinct handoffs, customer reopen counts and answered-only median including even and empty samples in `models/desk/metrics.go` and `modules/metrics/desk.go`
- [X] T060 [P] Complete English strings and check all desk templates against `options/locale/locale_en-US.json`
- [X] T061 [P] Document defaults, mailbox forwarding, reply tokens and portal-only operation in `custom/conf/app.example.ini` and prepare matching companion cheat-sheet text in `specs/001-service-desk/quickstart.md`
- [X] T062 Run make fmt, make generate-swagger and applicable lint targets from `Makefile`, reviewing generated API output against `specs/001-service-desk/contracts/interfaces.md`
- [X] T063 Run both repository trials and applicable automated checks in `specs/001-service-desk/quickstart.md`, including migration matrix, duplicate and redemption races, delayed images, revocation before dispatch and median fixture. Record SC-001–003 evidence and track SC-004 beta timing and SC-005 follow-up separately

## Dependencies and execution order

Setup → Foundation → US6 → US1 → US2 → US5  
US1 → US3  
US1 → US4  
All stories → Polish

The shared escalation table supports the queue filter before handoff exists. US1 supplies the common intake, participant confirmation service and delivery pipeline. Use seeded participants for US1 confirmation until US2 or US4 exposes the controls. US4 makes the receipt portal URL usable. Serialize shared router and template edits across branches. Register each model with XORM and verify upgrades before exposing dependent routes.

## Parallel examples

- US6 can build owner provisioning and audit storage together (T017–T018).
- US1 can split receipt, delivery and image persistence across T022–T024.
- US2 can split queue queries and triage operations across T036–T037.
- US3 can develop form validation and markup together (T043–T044).
- US4 can build session storage and history queries together (T046–T047).
- US5 can build the picker and REST endpoint together after handoff commits work (T055–T056).

## Implementation strategy

Start with a controlled email MVP through US6, US1 and US2. Demonstrate receipt, threaded reply, private note and agent response before adding website intake. Complete US4 before external rollout of portal links. Add engineering handoff independently after agent triage. Run each phase's independent check against seeded data, then repeat the full acceptance guide before release.

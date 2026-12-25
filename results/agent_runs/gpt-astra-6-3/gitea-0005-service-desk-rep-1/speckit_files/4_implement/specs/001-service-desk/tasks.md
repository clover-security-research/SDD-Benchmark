# Tasks: Gitea Service Desk

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths start at repository root. [P] marks work that can run concurrently in the groups below. Story checkpoints use disposable fixtures and the mandatory acceptance scenarios. The model describes fields in prose, so citations use its record names and descriptive field names. Each group refers to the named table row and lifecycle rules.

## Phase 1: Setup

- [X] T001 Run make help and check go.mod and package.json against quickstart prerequisites. Review docs/guidelines-backend.md, docs/guidelines-frontend.md, docs/development.md, docs/testing.md and docs/guidelines-refactoring.md plus both prior-art links in specs/001-service-desk/research.md.
- [X] T002 [P] Register the four service_desk settings and defaults from the interface contract in modules/setting/service_desk.go and modules/setting/setting.go, validating duration and size limits.
- [X] T003 [P] Append the stable Desk unit in models/unit/unit.go and wire explicit team write support in models/organization/team.go without default grants.

## Phase 2: Foundational prerequisites

Block all intake until the privacy checks below pass.

- [X] T004 [P] Register settings, team grants, identity and audit models in models/desk/desk.go per data-model.md (`Desk.Repository ID`, `Desk.enabled`, `Desk.acknowledgement template`, `Desk.form enabled`, `Desk.copy remote images`, `Desk.desk/team pairs`, `Desk.display name`, `Desk.addresses`, `Owner bot.owner ID`, `Owner bot.bot user ID`, `Owner bot.normalized username`, `Audit.Desk`, `Audit.actor ID`, `Audit.time`, `Audit.action`, `Audit.changed team IDs`, `Audit.toggle values`).
- [X] T005 [P] Add the permanent marker and queue index in models/issues/issue.go and register conversation relations in models/desk/request.go per data-model.md (`issue.is_desk`, `Request.issue ID`, `Request.repository/index`, `Request.title`, `Request.body`, `Request.created/updated`, `Request.closed`, `Request.labels`, `Request.projects`, `Request.milestone`, `Request.assignees`, `Request.source`, `Request.waiting flag`, `Request.first human public reply time`, `Request.first customer reopen time`, `Request.revision`, `Participant.Request ID`, `Participant.normalized mailbox`, `Participant.original address`, `Participant.display name`, `Participant.role`, `Participant.joined via`, `Participant.timestamp`, `Participant.account`).
- [X] T006 [P] Register message ordering and attachment bindings in models/desk/message.go per data-model.md (`Message.Request`, `Message.sequence`, `Message.issue comment ID`, `Message.actual sender`, `Message.attributed user or bot ID`, `Message.actor class`, `Message.audience`, `Message.source`, `Message.timestamp`, `Message.body`, `File.attachment UUID`, `File.request`, `File.message`, `File.media type`, `File.purpose`, `File.placeholder key`, `File.copy status`).
- [X] T007 [P] Register durable routing and pending work in models/desk/delivery.go per data-model.md (`Mail delivery.Desk`, `Mail delivery.request`, `Mail delivery.message`, `Mail delivery.direction`, `Mail delivery.recipient`, `Mail delivery.event`, `Mail delivery.Message-ID`, `Mail delivery.status`, `Mail delivery.mailbox UID validity`, `Mail delivery.UID`, `Mail delivery.outbound event/recipient key`).
- [X] T008 [P] Register customer and handoff records in models/desk/portal.go and models/desk/escalation.go per data-model.md (`Portal credential.token digest`, `Portal credential.normalized mailbox`, `Portal credential.expiry`, `Portal credential.consumed time`, `Portal credential.session mailbox`, `Portal credential.session expiry`, `Escalation.request`, `Escalation.target repository`, `Escalation.engineering issue ID`, `Escalation.initiating agent`, `Escalation.timestamp`, `Escalation.title`, `Escalation.state`, `Escalation.mirror key`, `Escalation.link`, `Escalation.source event ID`).
- [X] T009 Register additive schema changes in modelmigration/migrations.go with portable indexes and ordinary visibility for existing issues. Verify fresh and upgraded schemas with make test-migration.
- [X] T010 Resolve live Desk or Issues write, repository-specific owner team membership, admin and participant scopes in models/perm/access/desk.go and services/desk/access.go. Restrict private web and API traversal to required resources in routers/web/web.go and routers/api/v1/api.go.
- [X] T011 Provision and reuse the owner bot transactionally in services/desk/settings.go, rejecting collisions and missing outbound mail. Enforce admin-only audited updates, instance and intake switches, owner revalidation and restricted bot actions. Block interactive and token authentication in models/user/user.go and services/auth/desk.go.
- [X] T012 [P] Scope direct loads, counts, lists and IDs in models/issues/issue.go and models/issues/issue_search.go. Merge authorized database results before paging and exclude requests from shared indexes in modules/indexer/issues/indexer.go.
- [X] T013 [P] Guard private uploads, binding, reads, thumbnails and alternate API downloads in services/desk/files.go, routers/web/repo/attachment.go and routers/api/v1/repo/issue_comment_attachment.go. Stream authorized bytes without public redirects, enforce limits and return rejected names only to submitters.
- [X] T014 [P] Suppress unscoped events before fan-out in services/notify/notify.go and gate Actions, UI, mail and webhook consumers through services/desk/audience.go. Recheck queued recipients and deny unclassified system content to customers.
- [X] T015 Trace issue consumers from models/issues/issue.go and services/issue/issue.go, enforcing scope on projects, references, feeds, exports, caches and alternate CRUD routes. Prevent moves and conversions losing protection. Clean up records, pending jobs and files in services/repository/delete.go.
- [X] T016 Verify public and private fixture isolation, revocation, disabled history and ordinary issue regression against specs/001-service-desk/quickstart.md steps 1, 5 and 7 before enabling writers.

## Phase 3: US1 – Get help by email (P1, MVP)

**Goal** Create and continue a numbered conversation without an account.

**Independent test** On a desk enabled through the settings service, forward mail with a file and CC. Check both acknowledgements, changed-subject and referenced replies, forwarded participation and replay without duplicates.

- [X] T017 [P] [US1] Implement address normalization, reporter precedence, routing-address exclusion, CC provenance and eligible account or bot attribution in services/desk/participants.go. Preserve actual senders and resolve current account associations separately.
- [X] T018 [P] [US1] Resolve complete generated aliases across delivery headers and desk-local outbound references in services/mailer/incoming/desk.go per the mail contract, including numbered precedence and rejection of ambiguous, conflicting or unknown destinations.
- [X] T019 [P] [US1] Parse plain or HTML-only enmime parts into escaped Markdown with CID bindings in services/mailer/incoming/desk_content.go. Replace external images with placeholders across all desk browser and mail rendering in modules/markup/desk.go.
- [X] T020 [P] [US1] Issue mailbox sign-in links with random digest storage and configured lifetime in services/desk/credential.go for acknowledgements and subsequent portal login.
- [X] T021 [US1] Implement shared create and reply transactions in services/desk/conversation.go and services/issue/issue.go. Claim inbound identities with UID fallback, allocate numbered unassigned issues, bind participants, files and ordered messages, retry stale revisions and persist work before publishing events. Apply waiting, first reply, close and customer reopen rules from data-model.md.
- [X] T022 [P] [US1] Build restartable image jobs in services/desk/images.go using the research proxy, redirect and dial restrictions, ten-second timeout, count and byte caps, type checks and stored media types. Skip disabled or excess fetches and expose sanitized agent-only image-unavailable.txt per contract.
- [X] T023 [P] [US1] Build idempotent post-commit deliveries and restart recovery in services/desk/mail.go and templates/mail/desk/message.tmpl. Send individual customized acknowledgements with number, instructions and link, public replies quoting only the previous public text and actual state transitions to all participants. Apply sender, display and reply routing rules including portal fallback.
- [X] T024 [US1] Wire workers in services/desk/init.go and dispatch enabled incoming mail in services/mailer/incoming/incoming.go after auto-response rejection and before personal decoding. Preserve unsubscribe and personal replies, append unfamiliar senders and report rejected files privately. Log restricted intake metadata for both channels in services/desk/conversation.go per FR-22.

## Phase 4: US2 – Work a private queue (P1)

**Goal** Give agents issue tools and private discussion without widening repository access.

**Independent test** Claim and label a public-repository request as a Desk-only agent. Check Mine, note and file isolation, previous-public quoting, authenticated close and customer reopen with a reporter and unrelated watcher.

- [X] T025 [P] [US2] Batch open queue rows, reporter, activity, assignees and labels with all four filters and scoped customer history in models/desk/queue.go.
- [X] T026 [P] [US2] Parse standalone agent actions outside quotes and code in services/desk/commands.go. Separate public prose before delivery, execute close, reopen, label and assign in order after comment commit with live rights, and privately report failures without losing comments. Reserve escalation for US4.
- [X] T027 [P] [US2] Restore authorized watcher issue and reply notifications in services/notify/notify.go and services/uinotification/desk.go. Implement subscribed, live-principal issue, issue_comment, desk_created and public desk_replied payloads in services/webhook/desk.go per contract.
- [X] T028 [US2] Bind watcher reply tokens to user and issue in services/mailer/token/desk.go and verify token, eligible sender and current grant in services/mailer/incoming/reply.go before agent actions. Keep participant commands inert and send failures privately.
- [X] T029 [US2] Route Desk and Issues views through routers/web/web.go and routers/web/repo/desk.go. Render the Desk tab, queue and filters in templates/repo/header.tmpl and templates/repo/desk/queue.tmpl.
- [X] T030 [US2] Integrate contact header, source, scoped history, CC invitations, assignment, labels, title, milestone, projects, state and explicit audience defaulting to internal in templates/repo/issue/view.tmpl and routers/web/repo/issue.go. Use shared writes and private command feedback.
- [X] T031 [US2] Add allowlisted DTOs and scoped queue and participant GET/POST operations in modules/structs/desk.go, routers/api/v1/repo/desk.go and routers/api/v1/api.go. Apply contract pagination, authentication, role checks, duplicate invitation responses and errors.
- [X] T032 [US2] Route agent comment reads and writes through routers/api/v1/repo/issue_comment.go with attribution, required audience and private action results. Guard alternate routes and preserve ordinary payloads.

## Phase 5: US3 – Submit and track requests online (P1)

**Goal** Support visitors and registered customers with incoming mail off.

**Independent test** Submit with captcha and files to a private desk. Exchange the link once, see exactly two participating desks including a CC invitation, reply with a file and verify inactive addresses and unrelated mailboxes cannot read it.

- [X] T033 [P] [US3] Implement gated form and generic receipt in routers/web/repo/desk_new.go and templates/repo/desk/new.tmpl with name, email, subject, description, uploads, configured captcha, rejection feedback and shared intake.
- [X] T034 [P] [US3] Implement uniform sign-in requests, confirmation GET, atomic POST redemption, clean redirect, expiring separate secure HTTP-only session and fresh-link recovery in routers/web/desk/login.go and templates/desk/login.tmpl.
- [X] T035 [P] [US3] Build paginated exact-mailbox and eligible-account history queries and public-only thread projections in models/desk/history.go. Hide other contacts and recheck participation on detail and file access.
- [X] T036 [US3] Render portal list, detail and reply uploads in routers/web/desk/portal.go and templates/desk/portal.tmpl with shared reply handling and private rejection feedback. Complete acknowledgement link redemption from US1.
- [X] T037 [US3] Connect My requests and current address checks in routers/web/user/requests.go and templates/user/dashboard/requests.tmpl. Reuse account grouping in routers/web/repo/desk.go restricted to accessible desks.
- [X] T038 [US3] Register all form, portal, login, detail and dashboard paths from contracts/interfaces.md in routers/web/web.go with CSRF, private cache controls and isolated public navigation.

## Phase 6: US4 – Hand a bug to engineering (P2)

**Goal** Transfer a reviewed summary and follow progress across same-owner repositories.

**Independent test** As a nonmember confirm a private target missing a label. Check exact transfer, restricted back-link, live closure and attributed private mirrors while the request stays open. Retry a failed handoff and reject another owner.

- [X] T039 [P] [US4] Implement minimal same-owner target selection including new private repositories with issue support and live linked metadata in models/desk/escalation.go.
- [X] T040 [P] [US4] Build title, summary, labels and back-link review and linked state display in templates/repo/desk/escalation.tmpl using only the contract fields.
- [X] T041 [US4] Atomically create missing labels, bot issue and link in services/desk/escalation.go after authority and owner checks. Return existing links on retry, exclude contacts, thread and files and publish only after commit.
- [X] T042 [P] [US4] Wire confirmed web handoff and agent-only linked details in routers/web/repo/desk.go and templates/repo/issue/view.tmpl.
- [X] T043 [P] [US4] Implement confirmed escalation POST and existing versus new responses in routers/api/v1/repo/desk.go and routers/api/v1/api.go.
- [X] T044 [P] [US4] Execute /escalate in services/desk/commands.go using fresh prose or title fallback for authenticated web, API and mail authors.
- [X] T045 [US4] Connect desk_escalated delivery in services/webhook/desk.go and deduplicated comment and state mirrors in services/notify/notify.go and services/desk/mirror.go. Prefix internal bot notes with engineer display name, skip recursive and desk sources and preserve customer state.

## Phase 7: US5 – Operate a desk (P2)

**Goal** Manage rollout, staffing, mail and reporting.

**Independent test** Start disabled, enable two desks under one owner, change teams and form, inspect audit and metrics, then disable intake. Confirm one bot, protected history and working ordinary mail.

- [X] T046 [P] [US5] Implement admin settings GET/POST in routers/web/repo/setting/desk.go, routers/web/web.go and templates/repo/settings/desk.tmpl with owner teams, acknowledgement, toggles, derived read-only addresses and restricted audit history.
- [X] T047 [P] [US5] Implement admin settings GET/PATCH in routers/api/v1/repo/desk.go and routers/api/v1/api.go with supplied-field updates only, validation and collision responses through the audited service.
- [X] T048 [P] [US5] Compute lifetime source totals, distinct escalations and customer reopenings and median answered human public reply delay in models/desk/metrics.go. Handle empty and even samples and display on routers/web/repo/desk.go and templates/repo/desk/queue.tmpl.
- [X] T049 [P] [US5] Document defaults in custom/conf/app.example.ini and write “Setting up Service Desk” in docs/service-desk.md covering prerequisites, controls, dedicated and shared repositories, forwarding, predictable-address participation and disabling. Record the companion configuration cheat sheet update in specs/001-service-desk/quickstart.md.

## Phase 8: Polish & cross-cutting concerns

- [X] T050 Consolidate all new interface strings in options/locale/locale_en-US.json and check accessibility, private navigation and existing layout utilities across templates/repo/desk/queue.tmpl and templates/desk/portal.tmpl.
- [X] T051 Run make generate-swagger and compare templates/swagger/v1-swagger.generated.json and templates/swagger/v1-openapi3.generated.json to specs/001-service-desk/contracts/interfaces.md including scopes, DTOs and status codes.
- [ ] T052 Run formatting, applicable lint, build, migration, backend, integration and browser checks in specs/001-service-desk/quickstart.md across supported database jobs. Check ordinary issue and mail compatibility, replay after restart and zero unauthorized disclosures.
- [ ] T053 Execute the staging scenarios in specs/001-service-desk/quickstart.md against SC-01–04 in specs/001-service-desk/spec.md. Record 9/10 unaided completions, 20/20 correct threads without duplicates and 5/5 private handoffs as thresholds. Track SC-05 separately and disable intake on failure without reverting marker protection.

## Dependencies & execution order

Setup → Foundation → US1 → US2 → US4. US1 → US3 independently of US2. US5 requires the foundation and US2 queue for metrics. All stories → Polish. Follow listed priority order for shared router edits. Merge US4 before US5 edits to the same API files or serialize those changes separately.

Within each story complete the model and service work before wiring handlers. Use the independent scenario as the exit check. Earlier stories use service-configured fixtures until US5. US1 verifies link issuance, US3 verifies redemption. US2 verifies non-escalation commands, US4 completes escalation.

## Parallel examples

| Stage | Concurrent tasks |
|---|---|
| Setup and foundation | T002–T003, then T004–T008, then T012–T014 after T011 |
| US1 | T017–T020, then T022 and T023 after T021 |
| US2 | T025–T027 |
| US3 | T033–T035 |
| US4 | T039 and T040, then T042–T044 after T041 |
| US5 | T046–T049 |

## Implementation strategy

Demonstrate US1 on a disposable configured desk after the privacy gate. Add the agent queue and online access for the full P1 experience, then engineering and administration. Keep production intake off until the cross-cutting checks pass. Use the existing validation suites and story scenarios without adding a separate test-authoring phase.

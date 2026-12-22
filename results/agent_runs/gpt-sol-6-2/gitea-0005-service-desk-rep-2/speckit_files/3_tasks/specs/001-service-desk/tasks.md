# Tasks for Gitea Service Desk

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/service-desk.md), and [validation guide](quickstart.md).

Paths are relative to the repository root. New feature files use the proposed paths below. [P] identifies work that can run alongside another task once its prerequisites are complete.

## Phase 1 — Setup

- [ ] T001 Prepare a disposable SQLite instance and SMTP/IMAP test mailboxes as described in `specs/001-service-desk/quickstart.md`. Read the relevant repository guides before editing code and use the GitHub and GitLab prior art already recorded in `specs/001-service-desk/research.md`.

## Phase 2 — Foundational

- [ ] T002 [P] Add default-off instance configuration, portal link lifetime and remote-image defaults in `modules/setting/service_desk.go` and `custom/conf/app.example.ini`.
- [ ] T003 [P] Add the Service Desk repository unit, team grant handling and agent role resolution in `models/unit/unit.go`, `models/organization/team.go` and `models/perm/access/service_desk.go`. Preserve independent code, pull request and other unit permissions.
- [ ] T004 [P] Add protected issue and comment markers and register shared records and constraints in `models/issues/service_desk.go`. Implement the `data-model.md` definitions for `Desk configuration.Repository ID`, `Desk configuration.enabled`, `Desk configuration.form enabled`, `Desk configuration.remote image enabled`, `Desk configuration.acknowledgement text`, `Desk configuration.current intake route`, `Desk configuration.forwarding alias`, `Request.Issue ID`, `Request.source`, `Request.actual reporter participant`, `Request.reporter display name`, `Request.latest public message actor/time`, `Request.first agent public reply time`, `Participant.Issue ID`, `Participant.normalized email`, `Participant.display address`, `Participant.optional matched user ID`, `Participant.reporter/CC role`, `Participant.join origin and time`, `Conversation.public/internal visibility`, `Conversation.actor class`, `Conversation.optional participant or agent ID` and `Conversation.referenced attachments`.
- [ ] T005 Register the portable upgrade in `modelmigration/migrations.go` and `modelmigration/v1_27/v343.go`. Preserve existing issue and comment behavior. Wire dependent desk record and attachment cleanup into repository deletion in `services/repository/delete.go`, extending the migration when later phases introduce their records.
- [ ] T006 Implement shared role and object policy plus agent and participant projections in `models/perm/access/service_desk.go` and `services/convert/service_desk.go`. Derive access from current grants or verified membership, strip other participants’ addresses from customer views and preserve privacy after intake is disabled.
- [ ] T007 [P] Enforce policy before queries, counts, pagination, rendering and mutation on existing issue, comment and attachment surfaces in `models/issues/issue_list.go`, `routers/web/repo/issue.go`, `routers/web/repo/attachment.go` and `routers/api/v1/repo/issue.go`. Gate references and previews, return missing-object responses to unauthorized callers and serve protected files privately without storage redirects.
- [ ] T008 [P] Apply protected scope to indexing, search, project cards and activity feeds in `modules/indexer/issues/indexer.go`, `services/projects/project.go` and `services/feed/feed.go`. Exclude protected text from generic indexes and provide scoped database search for agents.
- [ ] T009 [P] Gate protected issue and comment delivery in `services/mailer/notify.go` and `services/webhook/deliver.go` before opening intake. Preserve existing generic event behavior for ordinary issues and suppress protected events without an authorized recipient.

## Phase 3 — User Story 1 — Get help by email (P1, MVP)

**Goal** Receive and thread customer email with protected files and participant acknowledgements.

**Independent test** Send an HTML-only report with files and duplicate CCs, then reply directly, through desk-address references and from a forwarded thread. Verify one request and acknowledgement per eligible recipient, correct threading, local images and safe fallback. Replay delivery and exercise automatic mail, ambiguous routes and existing personal reply/unsubscribe dispatch.

- [ ] T010 [P] [US1] Add mail contract and integration tests in `services/mailer/incoming/service_desk_test.go` and `tests/integration/service_desk_mail_test.go` for Outlook, forwarding, retries, route conflicts and protected rendering per `specs/001-service-desk/contracts/service-desk.md`.
- [ ] T011 [P] [US1] Persist exact desk and request routes in `models/issues/service_desk_route.go` per `data-model.md` fields `Desk route.Canonical generated address`, `Desk route.desk repository ID`, `Desk route.optional issue ID` and `Desk route.active state`. Check collisions at configuration and index allocation, and revalidate on rename or reply-pattern changes via `services/repository/transfer.go` and `services/mailer/incoming/incoming.go`.
- [ ] T012 [P] [US1] Persist delivery claims, thread references and per-recipient mail intents in `models/issues/service_desk_mail.go`. Implement `data-model.md` fields `Inbound delivery.Inbound identity`, `Inbound delivery.route`, `Inbound delivery.issue or comment ID`, `Inbound delivery.processing outcome`, `Outbound mail intent and thread reference.Logical event ID`, `Outbound mail intent and thread reference.recipient`, `Outbound mail intent and thread reference.desk/request IDs`, `Outbound mail intent and thread reference.message ID`, `Outbound mail intent and thread reference.kind`, `Outbound mail intent and thread reference.delivery state` and `Outbound mail intent and thread reference.optional agent reply capability digest`.
- [ ] T013 [P] [US1] Implement sanitized HTML-to-Markdown and CID conversion, bounded image fetching through the configured proxy and destination policy, and safe local fallbacks in `services/servicedesk/images.go`. Stage restricted uploads with existing validators and clean abandoned objects through `services/attachment/service_desk.go`.
- [ ] T014 [P] [US1] Implement shared intake and attribution in `services/servicedesk/intake.go`, using `models/issues/service_desk_bot.go` for `data-model.md` fields `Desk bot.Owner ID` and `Desk bot.bot user ID`. Resolve primary or activated secondary accounts, retain actual reporter identity, canonicalize and deduplicate To/Cc, and stage uploads before creating an open issue and its mail intents atomically.
- [ ] T015 [US1] Extend dispatch in `services/mailer/incoming/incoming_handler.go` and `services/mailer/incoming/reply.go`. Ignore automatic mail, resolve exact routing recipients before thread headers, enforce same-request context for newly joining senders and reject missing or conflicting destinations. Claim each delivery in the mutation transaction and acknowledge IMAP after persistence.
- [ ] T016 [US1] Implement transactional public conversation updates in `services/servicedesk/conversation.go`. Store initial and subsequent public actor/activity, clear waiting on customer replies, reopen closed requests and record committed customer reopens atomically.
- [ ] T017 [US1] Implement after-commit mail delivery and retries in `services/mailer/service_desk.go`. Use stable per-recipient message IDs, recheck eligibility, send the request number, portal link and instructions, and use the instance sender, desk display name and request Reply-To. Deliver intake notifications only to eligible agent watchers.
- [ ] T018 [P] [US1] Implement shared admin settings validation and the repository settings panel in `services/servicedesk/settings.go`, `routers/web/repo/setting/service_desk.go` and `templates/repo/settings/service_desk.tmpl`. Include channel prerequisites, route collisions, forwarding alias, acknowledgement, team grants and intake toggles.
- [ ] T019 [US1] Implement the acknowledgement link landing flow in `models/issues/service_desk_portal.go`, `services/servicedesk/portal.go`, `routers/web/service_desk/portal.go` and `templates/service_desk/confirm.tmpl`. Implement `data-model.md` fields `Portal challenge and session.Token digest`, `Portal challenge and session.verified canonical mailbox`, `Portal challenge and session.expiration`, `Portal challenge and session.consumed timestamp` and `Portal challenge and session.scoped session identifier`. Confirm on CSRF-protected POST, issue the scoped session and provide a membership-checked public view of the linked request.
- [ ] T020 [US1] Register the settings and portal routes in `routers/web/web.go` and add strings in `options/locale/locale_en-US.json`. Verify the email workflow in `specs/001-service-desk/quickstart.md`.

## Phase 4 — User Story 2 — Work the desk queue (P1)

**Goal** Give authorized agents a queue, assignment, protected notes, public replies and quick actions.

**Independent test** Seed a public desk with varied queue states. Verify a Desk-only agent can filter, self-assign, manage permitted fields and reply, participants see only public content, and unrelated users cannot find or read the request or files.

- [ ] T021 [P] [US2] Add queue, API and disclosure tests in `tests/integration/service_desk_queue_test.go` across direct links, attachments, search, counts, project views, feeds, programmatic access and disabled intake.
- [ ] T022 [P] [US2] Add browser coverage for filters, self-assignment and public/internal conversation controls in `tests/e2e/service-desk.spec.ts`.
- [ ] T023 [P] [US2] Add scoped queue filtering and assignment/field mutations in `services/servicedesk/queue.go` and `routers/web/repo/service_desk.go`. Show reporter, last activity, assignee and labels. Preserve issue numbering, references, milestones, labels and projects under policy.
- [ ] T024 [P] [US2] Implement queue and conversation templates in `templates/repo/service_desk/queue.tmpl` and `templates/repo/service_desk/conversation.tmpl`, including restricted file actions and agent-only title editing.
- [ ] T025 [US2] Extend `services/servicedesk/conversation.go` and `services/mailer/service_desk.go` for agent replies and internal notes. Update waiting and first response time in the comment transaction, put the preceding public message below public replies, notify participants on state changes and send normal public-reply notifications to eligible agent watchers.
- [ ] T026 [US2] Implement post-save, idempotent command dispatch in `services/servicedesk/actions.go` and verified agent email proof in `services/mailer/incoming/reply.go`. Enable close, reopen, label and assignment. Keep quoted and customer text inert and saved comments available on failure. Wire escalation in US3.
- [ ] T027 [US2] Add agent request and participant APIs in `routers/api/v1/repo/service_desk.go` and `modules/structs/service_desk.go`. Enforce scopes and role policy, queue filters, counts and idempotent participant addition. Preserve authorized issue and comment projections through `services/convert/service_desk.go`.
- [ ] T028 [US2] Register queue, reply and API routes in `routers/web/web.go` and `routers/api/v1/api.go`, add the Desk tab in `templates/repo/header.tmpl` and add strings in `options/locale/locale_en-US.json`.

## Phase 5 — User Story 3 — Hand off a bug to engineering (P1)

**Goal** Create and track one same-owner engineering issue with explicitly approved content.

**Independent test** Escalate as a Desk-only agent to a newly created private repository of the same owner. Retry concurrently, then comment, close and reopen as an engineer. Verify one linked issue, a restricted backlink, mirrored internal notes and independent support state.

- [ ] T029 [P] [US3] Add escalation API and integration coverage in `tests/integration/service_desk_escalation_test.go` for private targets, owner and role checks, concurrent retries, approved contents, restricted backlink and event mirroring.
- [ ] T030 [P] [US3] Implement the link and mirror deduplication persistence in `models/issues/service_desk_escalation.go` per `data-model.md` fields `Escalation.Source issue ID`, `Escalation.target issue ID`, `Escalation.target repository ID`, `Escalation.initiating agent` and `Escalation.timestamp`.
- [ ] T031 [US3] Implement target selection, scoped delegated creation, approved title/summary/labels, protected backlink, atomic issue/link creation and retry semantics in `services/servicedesk/escalation.go`. Return a limited reference/title/state projection and publish after commit.
- [ ] T032 [P] [US3] Add the agent review and failure UI in `templates/repo/service_desk/escalation.tmpl` and `templates/repo/service_desk/conversation.tmpl` against the engineering contract.
- [ ] T033 [US3] Wire the web and API handoff and post-save escalation action in `routers/web/repo/service_desk.go`, `routers/api/v1/repo/service_desk.go`, `routers/api/v1/api.go`, `modules/structs/service_desk.go` and `services/servicedesk/actions.go`. For agent email, use unquoted non-command text for the summary and approved context for title and labels. Return the existing link on same-target retry and conflict for a different target.
- [ ] T034 [US3] Mirror engineering comments with author attribution and closure idempotently as internal notes, and reflect engineering reopen in the linked state via `services/issue/issue.go` and `services/servicedesk/escalation.go`.

## Phase 6 — User Story 4 — Follow requests in the portal (P2)

**Goal** Give verified mailboxes cross-desk public history and replies, and registered reporters a My requests view.

**Independent test** Seed two desks and an unrelated request. Verify matching public history, replies and restricted downloads with incoming mail off, expiry and one-use redemption, plus deduplicated reporter history for an account with activated secondary addresses.

- [ ] T035 [P] [US4] Add browser contract coverage in `tests/e2e/service-desk-portal.spec.ts` and membership, expiry and concurrent redemption coverage in `tests/integration/service_desk_portal_test.go`.
- [ ] T036 [US4] Extend the portal foundation in `services/servicedesk/portal.go`, `routers/web/service_desk/portal.go` and `routers/web/web.go` with uniform sign-in responses, cross-desk listing and policy-checked details, replies, uploads and downloads. Reuse the public conversation transaction for reopening and ensure the session works with SMTP alone.
- [ ] T037 [P] [US4] Implement My requests history in `routers/web/user/service_desk.go` and `templates/user/dashboard/service_desk.tmpl` using primary and activated secondary addresses, reporter matches and issue deduplication. Use current verified addresses for individual request access.
- [ ] T038 [US4] Add portal and dashboard entry points, templates and strings in `templates/service_desk/index.tmpl`, `templates/service_desk/request.tmpl`, `templates/user/dashboard/navbar.tmpl`, `routers/web/web.go` and `options/locale/locale_en-US.json`.

## Phase 7 — User Story 5 — Offer web intake (P2)

**Goal** Let visitors create protected requests through an opt-in form with outgoing mail only.

**Independent test** Disable incoming mail with SMTP active. Submit a valid report with a file and verify an issue and acknowledgement. Repeat with failing captcha and with the form disabled and verify no issue is created.

- [ ] T039 [P] [US5] Add form contract coverage for enabled and disabled routes, captcha, anonymous upload limits and cleanup in `tests/integration/service_desk_form_test.go` and `tests/e2e/service-desk-form.spec.ts`.
- [ ] T040 [P] [US5] Build the public form for name, email, subject, description and files in `templates/repo/service_desk/new.tmpl`, using existing captcha and upload UI.
- [ ] T041 [US5] Implement GET/POST intake with CSRF, captcha, restricted staging and the shared creation/acknowledgement path in `routers/web/repo/service_desk_form.go` and register it in `routers/web/web.go`. Enforce feature and form enablement on the server and allow SMTP-only operation.
- [ ] T042 [US5] Add the enabled entry point and form strings in `templates/repo/header.tmpl` and `options/locale/locale_en-US.json`.

## Phase 8 — Polish and cross-cutting requirements

- [ ] T043 [P] Add admin settings GET/PATCH and cover their contract in `routers/api/v1/repo/service_desk_settings.go`, `modules/structs/service_desk.go`, `routers/api/v1/api.go` and `tests/integration/service_desk_settings_test.go`. Reuse settings validation and atomically persist authorized updates.
- [ ] T044 [P] Publish created, replied and escalated events after commit through `services/webhook/service_desk.go` and `services/webhook/deliver.go`. Require a revocable authorized principal, recheck on delivery, restrict ordinary protected issue/comment event projections and keep internal notes out of integrations. Cover event contracts in `tests/integration/service_desk_webhook_test.go`.
- [ ] T045 [P] Implement protected settings audit, operator counters by source, committed escalations and customer reopens, median first public reply latency and safe debug metadata in `services/audit/service_desk.go`, `services/servicedesk/metrics.go` and `routers/web/admin/service_desk.go`. Implement `data-model.md` fields `Audit and metrics.Existing scoped audit records`, `Audit and metrics.intake source`, `Audit and metrics.first agent reply time`, `Audit and metrics.committed escalation` and `Audit and metrics.customer-triggered reopen events`.
- [ ] T046 [P] Document dedicated and existing repository setup, outgoing SMTP and support alias forwarding in the docs repository's `docs/usage/service-desk.md` and update the local configuration reference in `custom/conf/app.example.ini`.
- [ ] T047 Regenerate and validate `templates/swagger/v1-swagger.generated.json` with `make generate-swagger` and `make swagger-validate`. Follow `specs/001-service-desk/quickstart.md` for formatting, lint, focused suites and public-repository privacy validation. Verify upgrade behavior, concurrent uniqueness and supported database CI using `modelmigration/migrations_test.go` and the service desk integration suites.
- [ ] T048 Run the mail and design-partner staging trials in `specs/001-service-desk/quickstart.md`. Record results against SC-001 through SC-004 in `specs/001-service-desk/validation-results.md`. Track SC-005 separately on the post-release schedule in `specs/001-service-desk/spec.md`.

## Dependencies and execution order

- Setup → Foundation → US1. Complete policy and delivery guards before enabling intake. Run T002–T004 together, then run T007–T009 after T006.
- US1 → US2 (requests and conversation), US4 (portal link and public projection), and US5 (shared intake). US2 → US3 for command dispatch and the agent workspace. US4 and US5 can start after US1, with shared web routing, header and locale edits sequenced to avoid conflicts.
- Finish the applicable stories before their cross-cutting APIs, events, operations and docs. Complete T047 before release trials in T048. Use the story contract tests as implementation entry points and verify them at each story checkpoint.

## Parallel execution examples

| Story | Parallel work |
| --- | --- |
| US1 | After Foundation, run T010–T013 across test coverage, route records, mail persistence and rendering. T014 can start after shared records are available, with route allocation and mail persistence integrated before T015. |
| US2 | Start the integration and browser tests (T021–T022) together. Queue services (T023) and templates (T024) can proceed in parallel against the contract. |
| US3 | Start the integration tests and persistence (T029–T030) together. Build the review UI (T032) against the contract alongside delegated creation (T031). |
| US4 | Develop the portal contract tests (T035) and account history (T037) on separate files while portal routes and handlers are built (T036). |
| US5 | Develop contract tests (T039) and the form template (T040) together against the browser contract. |

## Implementation strategy

1. Complete Setup, Foundation and US1. Demo email intake, acknowledgements, threaded replies and protected images after the independent US1 check.
2. Deliver US2 and US3 next for agent workflow and engineering handoff. Independently validate with a Desk-only agent.
3. Deliver US4 and US5 as separate increments, verifying each with SMTP active and incoming mail disabled.
4. Finish operations and integration delivery, verify upgrade and disclosure controls, then run staging acceptance.

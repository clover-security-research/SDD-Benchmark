---
description: "Implementation checklist for Gitea Service Desk"
---

# Tasks for Gitea Service Desk

**Inputs** — spec.md, plan.md, research.md, data-model.md, contracts/interfaces.md and quickstart.md in `specs/001-service-desk/`.

**Format** — Sequential task IDs, optional [P] for independent work on separate files, and [US1]–[US5] for story tasks. Paths are relative to the repository root.

**Verification** — The specification requires visibility and acceptance testing, and the plan calls for focused automated coverage. Write each phase’s verification tests before its implementation and confirm the expected failure.

## Phase 1 — Setup

- [X] T001 Review `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/development.md` and `docs/testing.md`. Run `make help` and prepare the existing app, SQLite and local SMTP/IMAP fixtures per `specs/001-service-desk/quickstart.md`.
- [X] T002 Inventory issue visibility boundaries starting in `models/issues/issue.go`, `routers/web/web.go` and `routers/api/v1/api.go`. Trace list and ID queries, counts, project views, references, search, feeds, notifications, attachment reads and integrations against `specs/001-service-desk/contracts/interfaces.md`.

## Phase 2 — Foundation

- [X] T003 [P] Add public/private repository visibility cases in `tests/integration/desk_visibility_test.go` for hidden objects, counts before pagination, attachments, event payloads, agent access and ordinary issue behavior. Extend the matrix with participant and escalation paths as those stories land.
- [X] T004 [P] Add instance settings and example values in `modules/setting/desk.go` and `custom/conf/app.example.ini` for disabled-by-default operation, proof lifetime and image limits.
- [X] T005 Register the Desk repository unit and explicit team grants in `models/unit/unit.go` and `models/organization/team.go`. Implement the shared agent predicate in `services/desk/access.go` for admins, Issues writers and explicit Desk writers. Keep issue-only and Desk-only access bounded to their authorized resources.
- [X] T006 Add registered request and message metadata in `models/issues/desk.go`, the discriminator in `models/issues/issue.go` and registration in `models/init.go`. Add an additive migration in `models/migrations/desk.go` with normal version registration and compatibility coverage in `models/issues/desk_test.go`. Apply `data-model.md` definitions for `Desk.Repository ID`, `Desk.enabled flag`, `Desk.acknowledgement text`, `Desk.web intake flag`, `Desk.remote download flag`, `Desk.desk unit/team grants`, `Request.Issue ID`, `Request.desk/repository ID`, `Request.source`, `Request.waiting flag`, `Request.intake timestamp`, `Request.first public agent reply timestamp`, `Conversation entry.Issue body or comment ID`, `Conversation entry.public/internal classification`, `Conversation entry.author mailbox and display name where applicable`, `Conversation entry.verified-agent action status` and `Conversation entry.source engineering event ID for mirrors`.
- [X] T007 Apply agent authorization and ordinary-issue defaults to ID reads, mutation, lists, counts, projects, references and feeds through `services/desk/access.go`, `models/issues/issue.go`, `routers/web/repo/issue.go` and `routers/api/v1/api.go`, following the inventory from T002. Apply filtering before pagination and serialization.
- [X] T008 [P] Exclude protected documents from generic external indexing in `modules/indexer/issues/indexer.go` and implement permission-filtered Desk search in `services/desk/search.go`.
- [X] T009 [P] Implement owning-message authorization and staged upload binding in `services/attachment/desk.go` and `routers/web/repo/download.go`. Apply `data-model.md` definitions for `Attachment.Existing file UUID and owning issue/comment relationship` and `Attachment.desk scope for staged uploads`, including single association, cleanup and inherited visibility.
- [X] T010 [P] Enforce protected-content defaults and desk authorization on standard event dispatch and retry in `services/notify/desk.go` and `services/webhook/desk.go`. Implement the public and agent projections from the interface contract and keep inaccessible references, proof tokens and file URLs out of payloads.

## Phase 3 — US1 · Open and follow a request by email (P1)

**Goal** — Accept confidential email requests and keep follow-up in the same conversation.

**Independent test** — Send and reinject a report with attachments and To/Cc recipients. Verify one request and acknowledgement per eligible mailbox, then reply directly, by header reference and from a forwarded mailbox. Check automated and invalid deliveries and ordinary reply/unsubscribe compatibility.

- [X] T011 [P] [US1] Cover mail addressing, threading, deduplication, compatibility and HTML/image cases in `services/mailer/incoming/desk_test.go`.
- [X] T012 [P] [US1] Cover transaction rollback, participant rules, retry-stable mail and customer state transitions in `tests/integration/desk_mail_test.go`.
- [X] T013 [US1] Add desk persistence in `models/issues/desk_participant.go` and `models/issues/desk_mail.go` and include it in model registration and migrations. Apply `data-model.md` definitions for `Participant.Request ID`, `Participant.canonical mailbox`, `Participant.display name`, `Participant.reporter/CC role`, `Participant.optional matched user ID`, `Mail receipt and thread reference.Desk ID`, `Mail receipt and thread reference.inbound delivery identity`, `Mail receipt and thread reference.resulting request/comment IDs`, `Mail receipt and thread reference.Outbound Message-ID maps to request and delivery intent`, `Delivery intent.Event identifier`, `Delivery intent.request`, `Delivery intent.recipient mailbox`, `Delivery intent.type`, `Delivery intent.deterministic Message-ID` and `Delivery intent.state and attempt metadata`.
- [X] T014 [US1] Implement shared transactional intake and participant replies in `services/desk/intake.go` and `services/desk/conversation.go`. Reuse issue numbering and attachment policy, match current primary and activated secondary addresses for attribution, use the non-sign-in desk identity as needed, and commit request/reply, participant, receipt and delivery changes together. Enforce new-intake activation, customer waiting and reopen rules and repeat-delivery idempotency.
- [X] T015 [US1] Implement desk token resolution, reply/header selection and automated-message filtering in `services/mailer/incoming/desk.go`. Register with the existing dispatcher, resolve hyphenated and numeric names against repository identities, reject conflicts before writes and preserve ordinary handlers.
- [X] T016 [P] [US1] Implement the durable post-commit mail worker in `services/desk/delivery.go` with templates in `templates/mail/desk/acknowledgement.tmpl` and `templates/mail/desk/update.tmpl`. Use separate participant copies, correct From and Reply-To, acknowledgement number and portal instructions, previous public message quotes and stable Message-IDs on retry.
- [X] T017 [P] [US1] Add persisted image jobs in `models/issues/desk_image.go` with registration and migration wiring. Apply `data-model.md` definitions for `Image job.Entry and image placeholder ID`, `Image job.source URL` and `Image job.final attachment ID or failure`.
- [X] T018 [US1] Implement sanitized HTML-to-Markdown, MIME files and image slots in `services/mailer/incoming/desk_content.go`. Run remote jobs in `services/desk/images.go` through `modules/egress/policy` with redirect rechecks, configured limits, a 10-second deadline, stored copies or readable placeholders, and agent-only bounded URL/status diagnostics.
- [X] T019 [US1] Wire agent watcher notifications, scoped request-created/reply events and restricted intake debug logging in `services/notify/desk.go` and `services/desk/intake.go`. Roll out intake alongside the minimal agent activation and queue path in US2.

## Phase 4 — US2 · Work a private support queue (P1)

**Goal** — Let agents administer and work protected requests in repositories without granting unrelated access.

**Independent test** — As an admin, Issues writer and Desk-only agent, check settings and authorized queue access. Assign and label requests, post internal and public messages, verify waiting and close/reopen behavior, and confirm unauthorized viewers cannot see protected content.

- [X] T020 [P] [US2] Cover settings, queue filters, message modes, permissions, action order and verified mail authority in `tests/integration/desk_workspace_test.go`.
- [X] T021 [P] [US2] Cover the agent queue and reply/note interaction in `tests/e2e/desk-workspace.test.e2e.ts`.
- [X] T022 [P] [US2] Implement repository settings and audit recording in `routers/web/repo/setting/desk.go`, `templates/repo/settings/desk.tmpl` and `services/desk/settings.go`. Manage activation, explicit grants, acknowledgement, form and remote images, retaining historical access on disable. Apply `data-model.md` definition for `Audit and measurements.Existing audit event with desk, actor and changed settings`.
- [X] T023 [US2] Implement queue and agent operations in `services/desk/workspace.go` and `routers/web/repo/desk.go`. List with reporter, activity, assignments and labels, support Unassigned, Mine, Waiting and Escalated filters, and reuse title, labels, milestones, projects and assignment operations. Handle explicit public/internal modes, first public reply timing and actual close/reopen transitions and enqueue appropriate participant delivery.
- [X] T024 [P] [US2] Implement ordered standalone close, reopen, label and assign actions in `services/desk/actions.go`. Run after saved comments with per-action authorization and actionable errors. Reserve escalation dispatch for US3 and exclude quoted and customer input.
- [X] T025 [US2] Implement the separate command Reply-To proof in `services/desk/mail_command.go` and `routers/web/repo/desk.go`, with durable one-use proof storage in `models/issues/desk_mail_command.go`. Deliver to a verified mailbox, bind agent/mailbox/request, consume with the accepted comment, and recheck current authorization before each command.
- [X] T026 [US2] Integrate agent routes in `routers/web/web.go`, settings navigation in `templates/repo/settings/navbar.tmpl`, the Desk tab and workspace in `templates/repo/header.tmpl`, `templates/repo/desk/list.tmpl` and `templates/repo/desk/view.tmpl`, and labels in `options/locale/locale_en-US.json`. Show agent diagnostics and the command-address action in the protected view.
- [X] T027 [US2] Implement Desk request listing, participant listing/addition and admin settings contracts in `routers/api/v1/repo/desk.go` and `routers/api/v1/api.go`. Apply Desk permissions, explicit comment modes, idempotent CC addition, token scope and safe projections to those routes and existing issue/comment operations in `routers/api/v1/repo/issue.go` and `routers/api/v1/repo/issue_comment.go`.

## Phase 5 — US3 · Hand a bug to engineering (P2)

**Goal** — Give agents a reviewed, limited handoff and mirror engineering activity privately.

**Independent test** — Escalate as a Desk-only agent into a newly created private same-owner repository. Verify the reviewed payload, labels, guarded backlink, projection, retry behavior and internal comment/closure mirrors. Reopen the target and verify that only its projected state changes.

- [X] T028 [P] [US3] Cover web/API/mail handoff, duplicate concurrency, rollback, authorization and engineering event mirrors in `tests/integration/desk_escalation_test.go`.
- [X] T029 [P] [US3] Add the unique source/target link and migration in `models/issues/desk_escalation.go`. Apply `data-model.md` definitions for `Escalation.Request ID`, `Escalation.target issue ID`, `Escalation.initiating agent ID` and `Escalation.creation time`.
- [X] T030 [US3] Implement escalation in `services/desk/escalation.go`, using `services/issue` through its normal issue operations. Recheck current source authorization and target owner/Issues eligibility, then commit the desk-authored issue, mapped labels and link atomically. Publish after commit and project live target state behind a permission-checked reference.
- [X] T031 [P] [US3] Add engineering-payload preview in `templates/repo/desk/escalation.tmpl` and `web_src/js/features/repo-desk-escalation.ts` showing target, title, summary, label names and backlink before confirmation.
- [X] T032 [US3] Wire escalation into `routers/web/repo/desk.go`, `routers/api/v1/repo/desk.go` and `services/desk/actions.go`. Use the unquoted, non-command mail text for the summary and preserve the saved comment on failure.
- [X] T033 [US3] Consume committed engineering issue events in `services/notify/desk.go` and mirror via `services/desk/mirror.go`. Deduplicate comments and closure notes by source event, record engineer display names under the desk identity and refresh projected target state without customer delivery.

## Phase 6 — US4 · Follow requests in the portal (P2)

**Goal** — Provide mailbox-scoped access to public conversations across desks.

**Independent test** — Redeem a proof for a mailbox on two desks, use files and reply, and verify denied expired/replayed proofs, internal items and unrelated requests. Confirm My requests includes a current activated secondary address.

- [X] T034 [P] [US4] Cover proof prefetch, redemption and replay, current participant checks, public file access and secondary-address dashboard access in `tests/integration/desk_portal_test.go`.
- [X] T035 [P] [US4] Add the proof and session data in `models/issues/desk_portal.go`, with registration and migration after the parallel file work. Apply `data-model.md` definitions for `Portal proof and session.Random token digest`, `Portal proof and session.canonical address`, `Portal proof and session.expiry and redeemed timestamp` and `Portal proof and session.Session binds a verified address and expiry`.
- [X] T036 [P] [US4] Add portal sign-in, list, detail and reply templates in `templates/desk/portal/signin.tmpl`, `templates/desk/portal/list.tmpl` and `templates/desk/portal/view.tmpl`.
- [X] T037 [US4] Implement generic rate-limited sign-in, outgoing proof mail, atomic POST redemption, scoped rotated session and clean redirect in `services/desk/portal.go`, `routers/web/desk/portal.go` and `templates/mail/desk/signin.tmpl`. Apply CSRF and current participation to operations, including staged upload and direct download paths.
- [X] T038 [US4] Wire portal and dashboard routes in `routers/web/web.go` and `routers/web/user/desk.go`. Reuse the public projection and reply service for both principals and resolve My requests from current verified addresses. Add dashboard navigation in `templates/user/dashboard/navbar.tmpl` and user-facing strings in `options/locale/locale_en-US.json`.

## Phase 7 — US5 · Offer account-free web intake (P2)

**Goal** — Accept public form submissions using outgoing mail alone.

**Independent test** — With incoming mail disabled, submit a valid form with a file and verify one protected request and acknowledgement. Verify that disabled intake and failed captcha create no records.

- [X] T039 [P] [US5] Cover form gates, captcha, staged attachment ownership and acknowledgement with incoming mail disabled in `tests/integration/desk_form_test.go`.
- [X] T040 [P] [US5] Add the standalone form and generic confirmation in `templates/repo/desk/new.tmpl` and `templates/repo/desk/submitted.tmpl`, reusing captcha and upload controls.
- [X] T041 [US5] Implement input binding in `services/forms/desk.go` and public handlers in `routers/web/repo/desk_form.go`. Check instance/desk/form state, CSRF, configured captcha, rate limits and upload scope, then call shared intake with form source and no CC input. Wire `routers/web/web.go` and add strings to `options/locale/locale_en-US.json`.

## Phase 8 — Polish and cross-cutting verification

- [X] T042 [P] Implement per-desk counts by source, escalation and customer reopen, plus median first public agent reply, in `services/desk/metrics.go` and `routers/web/metrics.go`. Apply `data-model.md` definition for `Audit and measurements.Intake source, first public reply, escalation and customer-reopen events keyed by desk`. Count committed records or deduplicated events and keep mailbox values out of metric labels.
- [X] T043 [P] Document instance and desk setup, mail prerequisites, alias forwarding and dedicated or existing repositories in `docs/service-desk.md` and cross-reference `custom/conf/app.example.ini`.
- [X] T044 Generate and validate `templates/swagger/v1_json.tmpl` with `make generate-swagger` and `make swagger-validate`. Verify Desk scopes, pagination, comment modes and escalation response against `specs/001-service-desk/contracts/interfaces.md`.
- [ ] T045 Run formatting, applicable lint and focused tests via `Makefile`. Run the database matrix and old-data upgrade checks, and execute `specs/001-service-desk/quickstart.md` for cross-surface confidentiality, both intake channels, latency and usability. Record measured acceptance results and track SC-05 after release.

## Dependencies and execution order

- Setup → Foundation → US1 core intake → US2 workspace → US3 handoff.
- US4 and US5 reuse US1 transactions, participants, attachment access and outbound mail. US5 also uses the settings from US2. US4 and US3 can proceed concurrently after their dependencies, with router and locale edits scheduled separately.
- US1’s independent mail check uses a configured desk fixture. The first deployable MVP includes US1 and the US2 settings and minimal agent queue needed to activate and observe it. Full workspace work follows, then handoff, portal and form.
- The Escalated filter can be defined with the US2 queue. Positive results are verified after US3 links exist. The US1 acknowledgement can contain the planned portal URL, with successful redemption verified under US4.
- Within each story, write the tests first, then storage, services and entry points. Cross-cutting verification follows integration.

## Parallel examples

| Story | Parallel work |
|---|---|
| US1 | T011 and T012 in separate test files. After the shared mail/intake interfaces are established, T016 and T017 can proceed together. |
| US2 | T020 and T021 in separate test files. T022 and T024 can proceed together once the shared access and conversation interfaces exist. |
| US3 | T028 and T029 in separate files. T031 can proceed from the preview contract while the handoff service is implemented. |
| US4 | T034, T035 and T036 use separate test, model and template files. |
| US5 | T039 and T040 use separate test and template files. |

## Implementation strategy

Validate the foundation visibility matrix before exposing intake. Demonstrate mail threading and the minimal agent queue first. Validate each subsequent story with its independent scenario, then run the full quickstart for compatibility, confidentiality and staging acceptance.


## Implementation verification

- This checkout registers issue models in their model packages and runs migrations from `modelmigration/v29`. The compatibility test verifies that existing issue rows remain ordinary issues after the additive discriminator migration.
- The repository generates `templates/swagger/v1-swagger.generated.json` and `templates/swagger/v1-openapi3.generated.json`. Playwright discovers `tests/e2e/desk-workspace.test.ts` through the existing `.test.ts` convention.
- A disposable SQLite instance with incoming mail disabled accepted 20 public form submissions. The agent API returned all 20 after submission, with a median of 9 ms and a maximum of 67 ms from submission to visibility. The ordinary public issue list and direct issue lookup omitted those requests. This measures local latency with the dummy mailer.
- A local SMTP and IMAP fixture verified deduplication, an acknowledgement with a stable Message-ID and numbered reply address, and threading by In-Reply-To. The focused integration suite passed on SQLite, MySQL, PostgreSQL and SQL Server.
- The Playwright workspace flow passed in Chromium. Firefox and WebKit timed out in the container run.
- Authenticated metrics and the repository settings audit event passed focused integration checks. T045 remains open for staging latency and representative-customer and agent usability checks. SC-05 tracks adoption and the named pilot milestones after release.

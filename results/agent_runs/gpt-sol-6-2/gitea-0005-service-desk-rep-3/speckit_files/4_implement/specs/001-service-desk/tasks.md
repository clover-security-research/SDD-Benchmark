---
description: "Implementation tasks for Gitea Service Desk"
---

# Tasks for Gitea Service Desk

**Inputs** [Specification](spec.md), [implementation plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/interfaces.md), and [quickstart](quickstart.md).

Each checklist item has a sequential ID and a repository-relative path. [P] marks work that can run alongside the named peer once its prerequisites are complete. Story labels map to the specification. Verification tasks use the acceptance scenarios and release trials. The existing Go, XORM, mail, template, session, and test infrastructure serves this feature.

## Phase 1 — Setup

- [X] T001 Check the implementation and validation entry points in `Makefile`, `go.mod`, and `package.json` and read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, and `docs/development.md` before touching those areas. Use the prior-art decisions in `specs/001-service-desk/research.md`.
- [X] T002 Add the instance gate, portal link lifetime, and remote image limits from the operator contract in `modules/setting/service_desk.go` and `custom/conf/app.example.ini`. Reuse existing mail, proxy, CAPTCHA, and upload settings.

## Phase 2 — Foundational confidentiality and persistence

- [X] T003 [P] Add the repository Desk unit and issue-writer, desk-unit-write, and admin authorization predicates in `models/unit/unit.go` and `models/perm/access/service_desk.go`. Keep desk-only grants scoped to the Desk unit.
- [X] T004 [P] Implement the shared desk, owner bot, request, participant and message records and indexed lookups in `models/servicedesk/desk.go` and `models/servicedesk/request.go`. Apply the definitions in `data-model.md` for `Desk.Repository ID`, `Desk.enabled flag`, `Desk.display name derived from desk repository`, `Desk.acknowledgement template`, `Desk.form and remote-image toggles`, `Desk.excluded forwarding aliases`, `Owner bot.Owner ID`, `Owner bot.bot user ID`, `Request.Issue ID`, `Request.desk ID`, `Request.source`, `Request.reporter participant ID`, `Request.waiting flag`, `Request.last activity`, `Request.first public agent reply timestamp`, `Participant.Request ID`, `Participant.normalized address`, `Participant.claimed name`, `Participant.reporter or CC role`, `Participant.origin`, `Participant.verified account ID if known`, `Participant.verification and delivery status`, `Request message.Issue body or comment ID`, `Request message.request ID`, `Request message.source`, `Request message.claimed author`, `Request message.verified actor if available`, and `Request message.public or internal visibility`.
- [X] T005 Register the shared schema, persistent issue/comment markers, indexes and portable uniqueness in `modelmigration/v1_27/service_desk.go` and `modelmigration/migrations.go`. Preserve ordinary issue defaults in an upgraded database.
- [X] T006 Implement reusable desk request and comment visibility predicates and scoped queries in `models/issues/service_desk.go`, `models/issues/issue_list.go`, and `models/issues/comment_list.go`. Apply authorization before pagination, counts, or extraction of restricted content, including on disabled desks.
- [X] T007 [P] Apply the predicates to ordinary read/write routes, references, feeds, projects, search, exports and indexing in `routers/web/repo/`, `routers/web/feed/`, `routers/api/v1/repo/`, and `modules/indexer/issues/`. Exclude restricted data from unscoped discovery and outbound integrations.
- [X] T008 [P] Enforce principal-bound uploads and parent visibility on downloads and linking in `services/attachment/service_desk.go` and `routers/web/repo/attachment.go`, using `data-model.md` definitions for `Attachment.Existing attachment UUID and storage key`, `Attachment.issue or comment ownership`, and `Attachment.upload state`.
- [X] T009 [P] Gate ordinary watcher notifications, issue/comment hooks and queued deliveries in `services/notify/` and `services/webhook/`. Revalidate principal access at delivery and exclude unauthorized recipients and unscoped destinations.
- [X] T010 Implement shared transactional creation, verified-address attribution, non-login owner bot operations, participant normalization and public reply state transitions in `services/servicedesk/request.go` and `services/issue/`. Create the reporter and persistent request marker with the issue, clear waiting and reopen on accepted customer replies, and clean up desk records through issue/repository deletion. Require proof for account association and agent authority.

## Phase 3 — US1 Open and follow a request by email (P1)

**Goal** Customers can open a confidential request and continue the same conversation by email.

**Independent test** Send mail with To/Cc and an attachment, check one request and individual acknowledgements, and reply through both recipient formats. Verify the forwarded participant before subsequent delivery. Replay a Message-ID and exercise HTML-only mail with successful and failed image storage.

- [X] T011 [P] [US1] Implement exact routing and reserved rename aliases in `models/servicedesk/route.go` and `services/mailer/token/service_desk.go`, applying `data-model.md` to `Desk route.Normalized recipient token` and `Desk route.desk ID and current or historical status`. Reject token collisions and ambiguous envelopes across address shapes.
- [X] T012 [P] [US1] Add receipt, outbound thread and durable work models in `models/servicedesk/mail.go` and register their schema in `modelmigration/v1_27/service_desk_mail.go`. Apply `data-model.md` to `Inbound receipt.Desk ID`, `Inbound receipt.canonical Message-ID when present`, `Inbound receipt.resulting request or comment ID`, `Outbound message.Unique Message-ID`, `Outbound message.desk/request`, `Outbound message.recipient`, `Outbound message.public message reference`, `Outbound message.event`, `Outbound message.delivery state`, `Pending work.Stable event key`, `Pending work.owning desk/request`, `Pending work.resource reference`, `Pending work.kind`, and `Pending work.claim and result state`.
- [X] T013 [US1] Implement desk dispatch in `services/mailer/incoming/incoming_handler.go` and `services/servicedesk/incoming.go`. Resolve envelope recipients with direct-route precedence then same-desk In-Reply-To and References ordering. Ignore automatic responses, commit deduplication with intake, use mailbox UID and UIDVALIDITY for retry tracking when needed, preserve signed reply/unsubscribe flows, and stage unverified new senders for address proof.
- [X] T014 [US1] Implement post-commit mail and work processing in `services/servicedesk/delivery.go` and `templates/mail/service_desk/acknowledgement.tmpl`. Send minimal individual acknowledgements with references and the portal entry, keep stable Message-IDs, exclude routing addresses, and send eligible public updates with public-only quoted context. Retry committed work and log intake diagnostics on the restricted path.
- [X] T015 [US1] Implement HTML-only normalization and queued image localizing in `services/servicedesk/images.go` and `services/mailer/incoming/service_desk.go`. Store inline images through existing upload limits, enforce configured limits and public destinations through proxy resolution and redirects, and render local unavailable notices when storage or retrieval fails.
- [X] T016 [US1] Implement the minimal portal address sign-in and individual verification flow in `models/servicedesk/sign_in.go`, `modelmigration/v1_27/service_desk_sign_in.go`, `services/servicedesk/sign_in.go`, `routers/web/servicedesk/sign_in.go`, `routers/web/web.go`, and `templates/servicedesk/sign_in.tmpl`. Use generic responses, a confirmation GET and atomic redemption POST, and bind verification to the exact address. Apply `data-model.md` to `Sign-in link.Token digest`, `Sign-in link.normalized address`, `Sign-in link.issued/expiry timestamp`, `Sign-in link.consumed timestamp`, `Portal session.Session ID in existing session store`, and `Portal session.verified address and expiry`.
- [X] T017 [US1] Add repository-admin enablement, team grants, acknowledgement and remote image controls plus shared form and alias settings in `routers/web/repo/setting/service_desk.go`, `templates/repo/settings/service_desk.tmpl`, and `services/servicedesk/settings.go`. Check channel prerequisites, preserve authorized follow-up after disable, and expose authorized GET/PATCH settings with existing token scopes in `routers/api/v1/repo/service_desk_settings.go` and `routers/api/v1/api.go`.

## Phase 4 — US2 Work a confidential support queue (P1)

**Goal** Desk agents can triage requests and choose the visibility of each reply.

**Independent test** Using seeded requests in public and private desks, exercise the four queue filters and agent commands. Compare the agent, participant and ordinary repository reader views, including file URLs, email and integration delivery.

- [X] T018 [P] [US2] Implement the open queue and four filters with stable pagination in `models/servicedesk/queue.go`, `routers/web/servicedesk/queue.go`, and `templates/servicedesk/queue.tmpl`. Show reporter, activity, assignees and labels, and add the permission-gated repository Desk tab in `templates/repo/header.tmpl`.
- [X] T019 [P] [US2] Implement authorized agent detail, assignment, labels, state and waiting controls, and public reply/internal note composers in `routers/web/servicedesk/request.go` and `templates/servicedesk/request.tmpl`. Reuse issue workflow services and limit title editing to agents.
- [X] T020 [US2] Implement post-save standalone agent commands for close, reopen, label and assign in `services/servicedesk/commands.go` and wire web and email callers in `routers/web/servicedesk/request.go` and `services/servicedesk/incoming.go`. Strip quoted email history, bind authority to verified actors and persist per-comment command outcomes for retry and agent errors.
- [X] T021 [US2] Add scoped request listing and participant list/add with correct totals, status codes and address invitations in `routers/api/v1/repo/service_desk.go`, `routers/api/v1/api.go`, and `modules/structs/service_desk.go`. Reuse queue and participant authorization.
- [X] T022 [US2] Add explicit authorized subscriptions and projected creation/public-reply events in `services/webhook/service_desk.go` and `routers/web/repo/setting/webhook.go`. Use existing signing and retry and recheck authorization before delivery.

## Phase 5 — US3 Escalate without repository access (P2)

**Goal** Desk-only agents can hand off approved content to engineering and see internal progress.

**Independent test** Escalate to a newly created same-owner private target as a desk-only agent, retry, and have an engineer comment, close, and reopen it. Verify source and target access independently and check that engineering activity stays out of the customer thread.

- [X] T023 [P] [US3] Add linkage and event deduplication with a portable migration in `models/servicedesk/escalation.go` and `modelmigration/v1_27/service_desk_escalation.go`. Apply `data-model.md` to `Escalation.Source issue ID`, `Escalation.target issue ID`, `Escalation.initiating agent`, `Escalation.approval record`, and `Escalation.creation time`.
- [X] T024 [P] [US3] Build the target picker and exact title, summary and label approval form in `templates/servicedesk/escalation.tmpl`. Use the target and handoff fields from the interface contract.
- [X] T025 [US3] Implement live same-owner issue-enabled target selection and scoped bot creation with missing labels in `services/servicedesk/escalation.go` and `services/issue/`. Revalidate eligibility at execution, commit creation with the link, return the existing link on retry, and preserve source usability if the target is unavailable.
- [X] T026 [US3] Wire the web handoff, permission-checked back-link, and linked metadata in `routers/web/servicedesk/escalation.go`, `routers/web/web.go`, and `templates/servicedesk/request.tmpl`. Stage verified email escalation from the unquoted comment for explicit authenticated approval in `services/servicedesk/commands.go`.
- [X] T027 [US3] Mirror engineering comments and state transitions as deduplicated internal notes with engineering attribution, and resolve live target state or unavailability without changing the customer issue state in `services/servicedesk/escalation_events.go` and `services/issue/`.
- [X] T028 [US3] Expose the authorized API escalation operation and escalation summary and emit projected `desk_escalated` events in `routers/api/v1/repo/service_desk.go`, `routers/api/v1/api.go`, and `services/webhook/service_desk.go`.

## Phase 6 — US4 Follow requests in the portal or dashboard (P2)

**Goal** Address-authenticated customers and registered reporters can find and update their requests across desks.

**Independent test** Seed two addresses across multiple desks. Redeem one address link, retry it and try an expired link. Verify history, direct-link isolation, public replies and uploads, then check the registered reporter dashboard.

- [X] T029 [P] [US4] Implement address-scoped portal history, public conversation, reply and upload routes using the US1 session in `routers/web/servicedesk/portal.go` and `templates/servicedesk/portal.tmpl`. Recheck participation on each access, apply CSRF and shared upload authorization, and use the shared reply transition.
- [X] T030 [P] [US4] Implement dashboard My requests for currently verified addresses and agent customer history scoped to authorized desks in `routers/web/user/service_desk.go`, `routers/web/servicedesk/customer_history.go`, and `templates/user/dashboard/service_desk.tmpl`.
- [X] T031 [US4] Register portal and dashboard routes and link the customer history from authorized desk views in `routers/web/web.go` and `templates/servicedesk/request.tmpl`. Use the existing pagination and public content projections.

## Phase 7 — US5 Offer a web form (P2)

**Goal** Signed-out visitors can submit requests even when incoming mail is disabled.

**Independent test** Disable incoming mail, submit the enabled form with an allowed attachment as a signed-out visitor, and verify acknowledgement and portal follow-up. A disabled form and failed CAPTCHA create no request.

- [X] T032 [P] [US5] Build the signed-out multipart form, configured CAPTCHA and receipt templates in `templates/servicedesk/new.tmpl` and `templates/servicedesk/receipt.tmpl`.
- [X] T033 [P] [US5] Implement the GET and multipart POST handlers in `routers/web/servicedesk/new.go` and the shared intake adapter in `services/servicedesk/form.go`. Enforce enablement and CAPTCHA before creation, apply attachment limits, and verify address claims before account association unless the signed-in verified address matches.
- [X] T034 [US5] Wire the public form route and admin form control in `routers/web/web.go` and `templates/repo/settings/service_desk.tmpl`. Use outgoing mail for acknowledgement and portal follow-up while incoming mail is disabled.

## Phase 8 — Operations and release validation

- [X] T035 [P] Implement restricted per-desk metrics and audit persistence in `models/servicedesk/operations.go`, `modelmigration/v1_27/service_desk_operations.go`, `services/servicedesk/settings.go`, and `routers/web/admin/service_desk.go`. Apply `data-model.md` to `Desk audit and metrics.Actor`, `Desk audit and metrics.desk`, `Desk audit and metrics.event/time`, and `Desk audit and metrics.settings change or request transition`. Count creations by source, completed escalations and customer reopens, compute median first public agent reply time, and audit enablement, team and form changes.
- [X] T036 [P] Finish English UI strings in `options/locale/locale_en-US.json` and user-facing setup and forwarding documentation in `docs/service-desk.md`. Cover sender preservation, operator and repository settings, form and portal setup.
- [X] T037 [P] Regenerate Swagger from the desk API routes into `templates/swagger/v1-swagger.generated.json` and `templates/swagger/v1-openapi3.generated.json` with `make generate-swagger` and run `make swagger-validate`.
- [ ] T038 Run formatting and applicable lint targets in `Makefile`, then execute the upgrade, mail compatibility, scoped integrations, operations and public/private access matrix in `specs/001-service-desk/quickstart.md`. Verify disclosure cases through ordinary and desk surfaces, including attachments, pagination, exports and queued deliveries.
- [ ] T039 Record the SC-001 through SC-004 trial results in `specs/001-service-desk/quickstart.md` using the targets in `specs/001-service-desk/spec.md`. Record the SC-005 adoption follow-up for after rollout.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2 → US3 → Release validation. US4 and US5 can begin after US1, with their route registration serialized. US5 uses US4 for its full customer follow-up acceptance scenario. The escalated queue filter can be checked with a seeded link before live escalation is delivered. US2 participant visibility can be checked with a seeded address session and the shared customer projection before the full portal UI ships.

- Foundation: T003 and T004 can run together. After T006, run T007, T008 and T009 in parallel before T010.
- US1: Run T011 and T012 together, then route intake in T013. Complete T016 and T017 before the email checkpoint.
- US2: Run T018 and T019 together, then attach post-save commands in T020.
- US3: Run T023 and T024 together, then integrate the handoff with T025–T028.
- US4: Run T029 and T030 together, then register routes and links in T031.
- US5: Run T032 and T033 together, then connect the route and settings in T034.
- Release: T035–T037 can run together once the stories are complete. Run T038 and T039 afterward.

## Implementation strategy

Complete setup, foundation, and US1 for the first email intake and threading checkpoint, including the address verification entry referenced in acknowledgement mail. Add US2 for the shared agent workflow, then US3, US4 and US5 as separate acceptance increments. Before release, verify the upgrade and confidentiality boundary, run the quickstart and record release trial results.

The task split places minimal portal sign-in in US1 so acknowledgements can link to a working entry point. US4 adds the customer history, conversation and dashboard. Browser and release acceptance scenarios are verification criteria, with no separate test-first phase.

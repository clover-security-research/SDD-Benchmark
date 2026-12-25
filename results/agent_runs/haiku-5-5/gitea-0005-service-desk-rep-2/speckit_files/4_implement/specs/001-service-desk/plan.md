# Implementation Plan: Service Desk

**Branch**: `001-service-desk` (directory name; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Service Desk turns a repository into a support queue. A desk (a repository, owned by an organization or a user) receives customer email at a desk address and through a web form, and each conversation becomes an ordinary issue in that repository. Agents, who are members of teams granted a new Service Desk unit, work the queue in a Desk tab, answer publicly (emailed to the customer) or internally (agents only), and escalate bugs to engineering repositories of the same owner without needing access to them. Customers without accounts follow their requests in a portal behind a single-use, 7-day sign-in link.

Technical approach, grounded in the existing code:

- **Intake** extends the existing IMAP incoming-email pipeline (`services/mailer/incoming`). Today it drops any message without a reply token, and it already ignores automatic replies. Desk tokens are a new handler type that is not bound to a user, because the current token format requires a user (`services/mailer/token`).
- **Requests are issues.** A `desk_request` side table attaches desk data to an issue, so labels, milestones, search, notifications and webhooks keep working (FR-017).
- **Internal notes** are a new comment type. `CommentType` is an integer column, so no schema change is needed for them. Visibility is enforced where comments are loaded for non-agents, in email, in the portal and in the API.
- **Desk configuration** lives in the Service Desk repository unit's config, and team grants use the existing `TeamUnit` mechanism. Repository permission code only considers units that are granted (`finalProcessRepoUnitPermission`), so a Service Desk grant does not expose code or pull requests (FR-031, verified by test).
- **Escalation** is performed by a narrow service entry point that the desk bot calls after checking the agent's desk role and that the target repository belongs to the desk owner. The bot is not added to teams. This is a deliberate decision; see `research.md` R5.
- **Portal and web form** are anonymous routes. The portal uses single-use links and a session cookie. The web form reuses the instance's captcha settings.

Every open point that the spec left to implementation is decided in `research.md`. Decisions made without a human reviewer are recorded there (R-numbers) so they can be changed.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`: `go 1.27`, `toolchain go1.27.4`); TypeScript, CSS and Go HTML templates for the UI

**Primary Dependencies**: Existing Gitea stack only. XORM for persistence, Gitea's own routers (`routers/web`, `routers/api/v1`), `services/mailer` and the IMAP intake in `services/mailer/incoming` (`go-imap`, `enmime`), `services/attachment`, `services/audit`. No new third-party dependency is planned; any new dependency (for example an HTML-to-text converter) needs review first (see R11).

**Storage**: Relational database through XORM (SQLite by default; MySQL, PostgreSQL and MSSQL supported). Attachments use the existing attachment storage. Four new tables and one migration in `modelmigration/`.

**Testing**: `go test` for unit tests (`make test-backend`), integration tests against a real database (`make test-integration`, `tests/integration/`), end-to-end tests (`tests/e2e/`, run with `GITEA_TEST_E2E_FLAGS='<file>' make test-e2e`), Vitest for frontend units (`pnpm exec vitest`).

**Target Platform**: Linux server, the same as Gitea's other platforms; Gitea 1.27 release line.

**Project Type**: Web application (Go server with server-rendered templates and small TypeScript enhancements), plus inbound email and an outbound mailer.

**Performance Goals**: From the spec: acknowledgement within 2 minutes of sending (SC-001, 95% under normal load); an escalated issue visible in the engineering repository within 1 minute (SC-005); escalation close shown on the request within 1 minute. Image downloads time out after 10 seconds (spec assumptions). The spec sets no throughput target; intake is processed by the existing single IMAP polling loop, and this plan does not change that loop's concurrency.

**Constraints**:
- No third-party content loads in agents' browsers: remote images are stored as attachments, or shown as links when downloads are off (FR-004, spec assumptions).
- Internal notes never leave the instance through email, portal, web form or any non-agent API (FR-015, SC-003).
- Portal responses are identical whether or not an address has requests (FR-022, SC-007).
- Sign-in links are single-use and expire after 7 days (FR-022, FR-025).
- Attachment size and type limits are those of the web interface (FR-002).
- The desk bot's escalation rights must be reviewed by security before GA (spec assumptions).

**Scale/Scope**: Per-instance, many desks. The spec gives no request volume; no numeric target is set by this plan. Lookup keys (`desk_message.message_id`, `desk_participant.email`, `desk_portal_link.token_hash`) are indexed so that intake and portal lookups do not scan tables.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no binding principles, so there are no constitutional gates to evaluate. The spec states the same (Assumptions, "Constitution").

The repository's own rules in `AGENTS.md` and `docs/` apply and are followed in the design:

- Package dependency direction `cmd → routers → services → models → modules` (`docs/guidelines-backend.md`): models hold the tables and queries; services hold intake, threading, escalation and portal logic; routers only translate HTTP.
- Operations that must roll back together (for example creating a request, its first comment and its participants) run in `db.WithTx()`.
- Endpoints follow the API conventions in `docs/guidelines-backend.md` (status codes, `X-Total-Count`, swagger definitions in `modules/structs/`).
- New configuration options are added to `modules/setting` and `custom/conf/app.example.ini` (`docs/development.md`).
- Audit events for desk changes use the existing `services/audit` pattern (FR-033).
- Frontend follows `docs/guidelines-frontend.md` (Go templates, `tw-*` utilities, no inline `style`).

**Result**: PASS (no gates; no violations to justify).

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output: decisions R1–R18
├── data-model.md        # Phase 1 output: tables, states, validation
├── quickstart.md        # Phase 1 output: how to validate the feature end-to-end
├── contracts/           # Phase 1 output
│   ├── email-intake.md  # Inbound/outbound email rules
│   ├── http-api.md      # Web routes, portal, web form, REST API
│   └── audit-events.md  # Audit actions recorded by the feature
├── checklists/
│   └── requirements.md  # Spec quality checklist (from /speckit-specify)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Paths follow the existing layout. New files are listed; existing files that change are marked `(change)`.

```text
models/
├── unit/unit.go                      (change) TypeServiceDesk, its Units entry
├── repo/repo_unit.go                 (change) Service Desk unit config (enabled, auto-reply, web form, images)
├── organization/team_unit.go         (no change: grants use the existing TeamUnit rows)
├── issues/comment.go                 (change) CommentTypeDeskInternalNote
├── issues/comment_list.go            (change) visibility filter for non-agent loads
├── issues/issue_search.go            (change) option to exclude desk requests for non-agents
├── user/user_system.go               (change) desk bot system user (ID -6)
├── audit/action.go                   (change) desk audit actions
└── desk/                             (new) desk_request, desk_participant, desk_message,
                                             desk_escalation, desk_portal_link, desk_portal_session

modelmigration/
└── v29/v370.go                         (new) migration creating the desk tables (after v369)

modules/
├── setting/service_desk.go           (new) portal link lifetime, image count and size limits
├── structs/desk.go                   (new) API request and response structs
└── markup/… or modules/htmlutil      (change or new) HTML-to-text for email bodies (see research R11)

services/
├── desk/                             (new)
│   ├── intake.go                     create request from email or web form, dedupe, auto-reply, CC
│   ├── thread.go                     match In-Reply-To / References, post as account or participant
│   ├── reply.go                      public replies, internal notes, quoting for outbound mail
│   ├── quickactions.go               /close /reopen /label /assign /escalate, agents only
│   ├── escalation.go                 narrow bot-side issue creation, back-link, comment and state sync
│   ├── images.go                     image download with proxy, timeout and limits
│   ├── portal.go                     sign-in links, sessions, request listing
│   └── notify.go                     outbound notifications and watch notifications
├── mailer/incoming/
│   ├── incoming.go                   (change) desk token and plain-address routes; keep auto-reply skip
│   ├── incoming_handler.go           (change) DeskHandler and threaded-reply handler
│   └── payload/payload.go            (change) payload for desk reply tokens
├── mailer/token/token.go             (change) desk handler types; not user-bound variant
├── mailer/mail_desk.go               (new) outbound templates and headers for desk mail
├── audit/…                           (no change: uses services/audit.Record)
└── issue/…                           (change) hooks for escalated-issue comments and status changes

routers/
├── web/repo/desk.go                  (new) Desk tab, queue filters, request view, public reply, internal note
├── web/repo/desk_settings.go         (new) admin settings: enable, teams, auto-reply, web form, images
├── web/desk/                         (new) portal pages and sign-in, public web form
├── web/user/home.go                  (change) My requests on dashboard
├── web/web.go                        (change) route registration
└── api/v1/repo/desk.go               (new) desk requests, notes, escalations endpoints
    api/v1/repo/issue_comment.go      (change) hide internal notes from non-agents

templates/
├── repo/desk/                        (new) queue, request, settings, escalation partials
├── desk/                             (new) portal, sign-in, web form pages
├── mail/desk/                        (new) acknowledgement, reply, close and reopen emails
└── user/dashboard/…                  (change) My requests

web_src/js/…, web_src/css/…           (new, small) reply box and quick-action helpers, if needed

custom/conf/app.example.ini           (change) new options for portal link lifetime and image limits

tests/
├── integration/api_desk_test.go      (new) API contract and visibility rules
├── integration/desk_intake_test.go   (new) email intake, dedupe, threading, escalation
└── e2e/desk.test.ts                  (new) Desk tab workflow, semantic locators
```

**Structure Decision**: Extend the existing packages rather than introducing a parallel stack. Desk logic is a new service package `services/desk` that depends on `models/desk`, `models/issues` and `services/issue`. Email intake remains in `services/mailer/incoming` because it owns the IMAP loop and the token dispatch. Routers stay thin. No new top-level directory is created.

## Phasing and Delivery Order

The spec's user stories are independently testable, so the work ships in this order. Each phase is shippable behind the desk being disabled by default.

1. **Foundation**: unit type, desk config, desk tables and migration, desk bot user, audit actions, comment type, non-agent visibility filter, and the permission tests that prove code access is unchanged (SC-004).
2. **P1 intake and workspace** (US1, US2, US3): desk and web-form intake, reply-token and desk-address handling, Desk tab queue, public reply and internal note, outbound acknowledgement and replies, quick actions.
3. **P2 threading and escalation** (US4, US5): plain-address threading by `In-Reply-To` and `References`, participant addition, escalation service, copy-back and close/reopen notes, `/escalate` by email.
4. **P2 portal and accounts** (US6, US7): sign-in links, portal sessions, portal replies and uploads, My requests.
5. **P3 web form** (US8): form page, captcha, and reuse of the intake path.

Counters in the spec's Assumptions (requests by source, median first response, escalations, customer reopens) are recorded on `desk_request` and read by the desk settings page; no reporting UI beyond that is in scope.

## Re-evaluation after Phase 1 design

Constitution Check: still PASS. No gate exists and the design adds no complexity that needs justification. Two decisions warrant review by a human and are recorded for that reason: the narrow desk-bot escalation path (R5) and the requirement that email-based attribution is unverified (spec assumptions). Neither violates a rule in `AGENTS.md`.

## Complexity Tracking

Not applicable: the Constitution Check has no violations.

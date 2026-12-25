# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Design decisions are in [research.md](research.md); the data model is in [data-model.md](data-model.md); interface contracts are in [contracts/](contracts/); the validation guide is [quickstart.md](quickstart.md).

## Summary

Service Desk turns a Gitea repository into a support desk. Customer email to a desk address, or a web form submission, becomes an issue in that repository. Agents work the queue in a **Desk** tab with no code access, and can escalate to an engineering issue in the same owner's repositories without access to them. Customers reply by email to a reply address that works without an account, or follow requests in a portal.

Technical approach: extend the existing incoming-mail loop (`services/mailer/incoming`) and the existing issue, comment, notification, webhook, audit and egress code rather than adding parallel systems. The new parts are a `services/servicedesk` package (reply tokens, intake, threading, quick actions, outbound mail, escalation, portal, images), a `models/servicedesk` package for four new tables, a new repository unit type, and web, portal and API surfaces. The reply address uses a signed token that does not depend on a user account (research §2), which the existing user token cannot provide.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`, toolchain go1.27.4); TypeScript and Vue for any frontend change; Go HTML templates for pages.

**Primary Dependencies**: Existing: `enmime` (MIME parsing, used by `services/mailer/incoming`), `gomail` (outbound mail, `services/mailer/sender`), xorm (persistence), `modules/egress` (outbound transport policy), `services/attachment` (attachment storage), `services/notify` (issue event hooks). New: `github.com/JohannesKaufmann/html-to-markdown/v2` v2.5.3, MIT (research §12).

**Storage**: Existing database (MySQL, PostgreSQL, SQLite, MSSQL via xorm). Four new tables and one new issue column, added through a migration in `modelmigration/v29/` registered as migration 370 (research §1, data-model.md).

**Testing**: `go test` unit tests for `services/servicedesk` and `services/mailer/incoming` (`make test-backend#TestName`); integration tests in `tests/integration` (`make test-integration#TestName`, sub-2 s each); Vitest for any TS (`pnpm exec vitest`); Playwright e2e in `tests/e2e` (`GITEA_TEST_E2E_FLAGS='tests/e2e/service-desk.test.ts' make test-e2e`); migration tests per `docs/testing.md`.

**Target Platform**: Gitea server on the platforms Gitea supports today (Linux primary). Inbound mail through IMAP IDLE (existing). Outbound mail through the instance SMTP settings.

**Project Type**: Web service: server-rendered web application with a REST API and email integration.

**Performance Goals**: SC-001: an email reaches the queue within 5 minutes of arrival (IMAP IDLE gives seconds). SC-005: escalation events reach the request within 1 minute (synchronous notifier after save). Image downloads: 10 s timeout per image, 20 images per message, 5 MB per image (FR-029).

**Constraints**: No Gitea account required for reporters, CC participants or the reply address (FR-007). Internal notes never leave the agent audience: not in outbound mail, the portal, the web form, or the API for non-agents (SC-002). Agents with only the ServiceDesk unit get no code access (SC-003). Sign-in links single-use and expire after 7 days, with only their hash stored. Remote image fetches block private and loopback addresses (FR-029). Attachment limits are the instance's (FR-003).

**Scale/Scope**: Per instance. The spec does not give volumes. Design assumption: thousands of requests per desk and tens of desks per instance. The portal listing uses an indexed join on participant email (data-model.md). No volume is stated in the spec, so this is an assumption, listed under open points.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` still contains the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no ratified principles, so there are no constitutional gates to evaluate. In its place, the gates are the rules in `AGENTS.md` that apply to this change:

| Rule (AGENTS.md) | How this plan meets it | Status |
|---|---|---|
| Check prior art before designing | GitLab Service Desk reply-key and threading pattern checked (research §3). | Pass |
| Verify before claiming | Codebase facts checked against the repository; unverified items are marked **verify** in research.md and listed below. | Pass, with listed verifications |
| Fewest, fastest tests; unit tests where possible | Test plan puts logic in unit tests and keeps integration tests to the permission matrix, intake and threading, and outbound-channel coverage (SC-002, SC-003). | Pass |
| Migrations per `docs/development.md` | One migration (370) for new tables and the issue column. | Pass |
| No code for theoretical edge cases | Re-escalation is refused in 1.27 rather than supported (data-model.md); the reply-token rotation consequence is documented, not engineered around. | Pass |
| Copyright year on new `.go` files | Applies at implementation. | Noted |
| `Assisted-by` trailer, Conventional Commits, PR rules | Applies at implementation. | Noted |

**Gate result**: PASS (no constitutional violations; no unjustified complexity).

**Post-design re-check**: PASS. The Phase 1 design uses existing mechanisms for the interfaces that were checked (incoming loop, comment and notification hooks, egress policy, audit actions, webhook events). The only new dependency is research §12.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── spec.md              # Feature specification (/speckit-specify)
├── plan.md              # This file (/speckit-plan)
├── research.md          # Phase 0 decisions
├── data-model.md        # Phase 1 entities and schema
├── quickstart.md        # Phase 1 validation guide
├── contracts/
│   ├── email.md         # Addresses, headers, inbound dispatch
│   ├── http-and-api.md  # Web, portal, form, REST API, settings
│   └── webhook.md       # desk_request event
├── checklists/
│   └── requirements.md  # Spec quality checklist
└── tasks.md             # Created by /speckit-tasks (not by this command)
```

### Source Code (repository root)

Existing packages are extended. New code is grouped by concern, following the layout of `services/mailer`, `services/notify`, `routers/web/repo` and `routers/api/v1/repo`.

```text
modelmigration/
├── v29/v370.go                      # NEW: create service_desk_* tables, add issue.is_service_desk_request
└── migrations.go                    # register migration 370

models/
├── servicedesk/                     # NEW package
│   ├── request.go                   # service_desk_request
│   ├── participant.go               # service_desk_participant
│   ├── portal_signin.go             # service_desk_portal_signin
│   └── escalation.go                # service_desk_escalation
├── unit/unit.go                     # + TypeServiceDesk (appended after TypeActions), ServiceDeskConfig
├── issues/comment.go                # + internal-note CommentType (appended)
├── issues/issue.go                  # + IsServiceDeskRequest column
├── issues/issue_search.go           # hide desk requests from non-agents
├── perm/access/                     # ServiceDesk unit grants desk issue access only, never code
└── audit/action.go                  # + desk enable/disable, agent team, web form actions

services/servicedesk/                # NEW package
├── token.go                         # reply token v2 (HMAC, no account, no expiry)
├── address.go                       # desk and reply address derivation
├── intake.go                        # new request, threaded reply, reporter/CC rules
├── threading.go                     # reference lookup and CC addition
├── quickaction.go                   # /close /reopen /label /assign /escalate parsing and apply
├── outbound.go                      # per-recipient mail, quoting, acknowledgement
├── images.go                        # remote and inline image storage and placeholders
├── html.go                          # HTML to Markdown (html-to-markdown/v2)
├── escalation.go                    # target issue creation, labels, bot writes
├── notifier.go                      # escalated-issue comments and close events
├── portal.go                        # sign-in links, sessions, listing
├── bot.go                           # desk bot per owner, org team with all-repo access
└── metrics.go                       # FR-042 counters from stored data

services/mailer/incoming/
├── incoming.go                      # dispatch: automatic reply → desk token → desk address → user token
└── incoming_handler.go              # unchanged handlers for user tokens

services/mailer/token/               # unchanged (user tokens)

services/notify/                     # + registration of the servicedesk notifier
services/webhook/                    # + desk_request delivery
modules/webhook/type.go              # + HookEventDeskRequest, AllEvents
modules/setting/service_desk.go      # NEW: [service_desk] settings
modules/egress/                      # used, not changed (security policy for images)

routers/web/repo/desk.go             # NEW: Desk tab queue, desk settings, web form, escalate
routers/web/servicedesk/             # NEW: portal pages under /-/desk/portal
routers/web/user/home.go             # + My requests tab
routers/web/admin/                   # + Service Desk settings section
routers/web/web.go                   # routes
routers/api/v1/repo/servicedesk.go   # NEW: REST endpoints (FR-041)
routers/api/v1/api.go                # routes

templates/repo/desk/                 # NEW: queue, new-request form, settings
templates/servicedesk/portal/        # NEW: portal address form, sign-in result, request list, request view
templates/repo/issue/view_content/   # + desk sidebar, internal note styling, escalation panel
templates/user/dashboard/            # + My requests
templates/repo/settings/webhook/     # + desk_request event checkbox
templates/admin/                     # + settings section

web_src/js/                          # only if the internal-note toggle needs client code; otherwise none

tests/integration/servicedesk_*_test.go   # NEW: intake, threading, permission matrix, outbound channels, API
tests/e2e/service-desk.test.ts            # NEW: Desk queue and portal sign-in
services/servicedesk/*_test.go            # NEW: unit tests for tokens, addresses, quick actions, quoting, image policy
```

**Structure Decision**: Extend the existing mailer, issue, notify, webhook and egress packages, and put the desk-specific logic in two new packages (`services/servicedesk`, `models/servicedesk`) that follow the layout of the packages they extend. A new unit type carries the desk's configuration, so the existing per-repository unit system stores it and the existing team permission model decides who is an agent. No new service process, queue, or external dependency beyond the HTML-to-Markdown library.

## Implementation slices

The order below is the dependency order for the tasks. Each slice can be merged on its own behind `[service_desk] ENABLED`.

1. **Foundations**: settings, migration 370, models, `TypeServiceDesk` unit, audit actions, webhook event type, reply token and address code with unit tests.
2. **Permissions**: ServiceDesk unit access rules, agent rule (FR-033), issue search hiding (FR-034), permission-matrix integration test (SC-003). This is the riskiest slice and goes first among user-visible work.
3. **Intake**: dispatch in `incoming.go`, new requests, reporter and account attribution, CC rules, auto-reply drop, acknowledgement (US1, FR-001 to FR-006, FR-027).
4. **Threading and outbound**: reply address and reference threading, participant addition, per-recipient mail with quoting that excludes internal notes, close and reopen notices (US3, FR-007 to FR-011, FR-024, FR-025; SC-002, SC-004).
5. **Agent workspace**: Desk tab queue and filters, internal notes, quick actions after save, assignment, labels, close and reopen (US2, FR-012 to FR-015).
6. **Escalation**: bot, escalation writes, label creation, notifier for engineer comments and close events, quick action `/escalate` (US4, FR-016 to FR-018, FR-036; SC-005).
7. **Customer surfaces**: web form with captcha, portal sign-in and listing, portal replies and uploads, My requests (US5 to US7, FR-019 to FR-023).
8. **Images**: remote and inline image storage, placeholders, settings (US8, FR-028 to FR-030; SC-007).
9. **Integrations and metrics**: webhook event, REST API and swagger (FR-039 to FR-041), FR-042 counters on the desk settings page.
10. **Admin**: desk settings page, instance Service Desk settings section, bot creation on enable.

## Risks and open points for review

These do not block the plan. Each one is a decision made here, so a reviewer may want to change it.

1. **Permission model** (highest risk). The ServiceDesk unit must give issue access without code access (FR-032). Mistakes here expose code. Mitigation: slice 2 comes first, with the permission-matrix test as its acceptance test.
2. **Attribution by address** (spec assumption). Forged `From` headers can attribute requests to a real account. The spec defers this to planning. This plan keeps the spec's rule (trust `From`, FR-004) and adds no verification step in 1.27. A verification step would need a new round trip for customers and is a product decision, so it is listed for the product owner.
3. **User-owned desks.** FR-036 defines the bot for organization owners only. For user owners, this plan adds the bot as a collaborator on an escalation target when first needed. Confirm this is acceptable, or restrict desks to organizations.
4. **Re-escalation** is refused in 1.27 (data-model.md). Confirm.
5. **Desk address format** (`desk.<owner>.<repo>`) relies on owner and repo names resolving the local part; the lookup tries each dot as the separator. Confirm the address format before admins start forwarding mail.
6. **SECRET_KEY rotation** invalidates reply addresses (research §2). Document in the admin guide, which is a delivery item outside this repository.
7. **Verification items** that the implementation must confirm before relying on them: the team unit combination logic in `models/perm/access`; `UserTypeBot` handling in login and API paths; `ProhibitLogin` coverage of every sign-in method; whether `services/notify` hooks run synchronously; the local-address rule of `egress.NewSecurityPolicy` for image downloads; the cookie helpers for portal sessions; the captcha verification helper; the webhook payload types in `modules/structs`.
8. **Volume assumption**. The spec gives no volumes. Indexes are chosen for thousands of requests per desk.
9. **Html-to-markdown output** on hostile HTML. Sanitization of rendered Markdown follows the existing markup pipeline; verify in slice 3.

## Complexity Tracking

> Constitution Check has no violations. These are the deliberate departures from the simplest option, recorded so reviewers can see why.

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| New reply token version, not the existing user token | FR-007 needs reply addresses that work without an account and do not expire after a year | The existing token requires a valid user and expires after one year (research §2) |
| New `TypeServiceDesk` repository unit | Agent access is granted by team units (FR-032), which only work for unit types | A separate desk table with its own team links would duplicate the team permission model |
| New `service_desk_*` tables and an issue column | Participants, sign-in links and escalation links are many-to-one relations that issues cannot hold; the issue flag makes FR-034 a cheap filter | Storing participants in issue content or comment rows would make CC lookup and portal listing scan text |
| Internal note as a comment type | No schema change on the comment table | A boolean column on comments needs a migration on a large table |
| Per-recipient outbound mail | Keeps customer addresses private and the quote rule simple (FR-025) | One message to all participants exposes addresses to each other and makes quoting depend on the recipient |
| HTML-to-Markdown dependency | FR-005 requires Markdown; plain text does not meet it | Writing a converter is more code than the dependency and is harder to keep safe |

# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Service Desk lets a repository take requests from people without an account, by email and web form. Agents work them in a new Desk tab, customers follow by email or in a small portal, and bugs can be escalated to another repository of the same owner.

Requests are ordinary `issue` rows with a flag, so labels, assignees, milestones, projects and attachments keep working. Three choices carry the spec's privacy promises:

- **Requests are left out by default.** Functions that find issues from user input exclude requests unless the caller has checked that the person is an agent. Permission checks take the issue itself, so the compiler finds every Go caller.
- **Internal notes are a separate comment type**, and customers' pages and emails come from a query that names what is allowed.
- **No identity is taken from an email's `From` address** without confirmation by a trusted mail server. Threading and portal access rely on random secrets.

The incoming mail loop, outbound restrictions (`modules/egress`), captcha, queues, audit log and webhooks are reused. Decisions and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27, TypeScript, Go HTML templates

**Primary Dependencies**: chi, XORM, go-imap, enmime, go-mail and bluemonday (existing); Tailwind and Vue 3 for the frontend (existing). New: `github.com/emersion/go-msgauth` v0.7.2 (only `authres`) and `github.com/JohannesKaufmann/html-to-markdown/v2` v2.5.3, which also raises `golang.org/x/net` to v0.65.0. Both are MIT licensed.

**Storage**: SQLite, MySQL, PostgreSQL and MSSQL through XORM; attachments in the configured object storage. One migration, number 370.

**Testing**: Go unit tests, Go integration tests on all four databases, Vitest, Playwright

**Target Platform**: All platforms Gitea supports, including several instances sharing one database

**Project Type**: Web application, server-rendered, in one repository

**Performance Goals**: 95% of emails in the queue within 2 minutes (SC-001); escalation updates within 1 minute (SC-004); image downloads never delay a request

**Constraints**: No access to customer data for non-agents on any surface (SC-005); no outbound connection to disallowed addresses (SC-007); existing reply-by-email, issue pages, API and webhooks unchanged for ordinary issues; off by default; email local part at most 64 characters

**Scale/Scope**: 78 functional requirements, 7 user stories, 16 new tables, 11 API operations. Default limit of 100 new requests per desk and hour.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so there are no ratified principles to check. The rules in `AGENTS.md` and `docs/` are used as gates instead.

| Gate | Before research | After design |
|---|---|---|
| Follows the layers `routers → services → models → modules` | Pass | Pass: see Project Structure |
| Prior art in GitHub and GitLab checked | Open | Partly: GitLab checked, GitHub not (research, Prior art) |
| No code for theoretical edge cases; relevant ones decided by people | Pass | Pass with follow-up: nobody was available, so choices are listed in research under "Decisions to confirm" |
| Schema change through a migration; works on all four databases | Pass | Pass: migration 370, no database-specific SQL needed |
| New settings in `app.example.ini` and the documentation repository | Pass | Pass: [configuration.md](./contracts/configuration.md); the documentation change is a separate pull request |
| API types in `modules/structs`, Swagger generated, lists paginated with `X-Total-Count` | Pass | Pass: [api.md](./contracts/api.md) |
| Only `locale_en-US.json` edited | Pass | Pass |
| Few, fast tests, unit tests preferred | Pass | Pass: parsing, addresses, verification and limits as unit tests; one shared integration test covers the visibility surfaces |
| New dependencies justified | Pass | Pass: R16 and R18 |

No violations that need justification. The spec asks for its deviations from the PRD to be confirmed before planning is finalized. This plan follows the spec as written and stays provisional on that point.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── plan.md              # This file
├── research.md          # Decisions, reasons, alternatives
├── data-model.md        # Tables, rules, state transitions
├── quickstart.md        # Validation scenarios
├── contracts/
│   ├── visibility.md    # Who sees what on each surface
│   ├── web-routes.md    # Agent, settings, portal, form, My requests
│   ├── api.md
│   ├── email.md         # Addresses, incoming, outgoing, quick actions
│   ├── webhooks.md
│   └── configuration.md # app.ini settings and audit events
├── checklists/requirements.md
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

New files and directories are marked `+`; the others are changed.

```text
modelmigration/
├── migrations.go
└── v29/v370.go                         + with test
models/
├── servicedesk/                        + all desk tables
├── issues/                             # flag, note type, default exclusion in loaders, lists, counts, references
├── unit/unit.go
├── perm/access/repo_permission.go      # agent check, issue-based read and write checks
├── activities/, organization/, project/, repo/, repostats/, user/
├── webhook/webhook.go
└── audit/action.go
modules/
├── setting/service_desk.go             +
├── setting/incoming_email.go
├── structs/service_desk.go             +
├── markup/                             # option to drop external media, image placeholder
├── indexer/issues/
└── webhook/
services/
├── servicedesk/                        + intake, participants, notes, quick actions, escalation, images,
│                                         portal, limits, metrics, notifier
├── mailer/
│   ├── incoming/                       # address order, desk handler
│   └── mail_service_desk.go            +
├── notify/                             # opt-in for request events
├── issue/, projects/, uinotification/, webhook/, convert/
├── repository/                         # rename, transfer, delete, attachment access
├── user/, org/                         # rename; bot excluded from teams and credentials
└── cron/
routers/
├── web/web.go
├── web/repo/service_desk.go            + queue, request, escalation, metrics
├── web/repo/setting/service_desk.go    +
├── web/servicedesk/                    + portal and web form
├── web/user/requests.go                +
├── web/repo/                           # issue loader, attachments
└── api/v1/
    ├── api.go
    ├── repo/service_desk.go            +
    └── swagger/
templates/
├── repo/desk/                          +
├── repo/settings/service_desk.tmpl     +
├── repo/issue/                         # shared parts, header tab
├── servicedesk/                        + portal and form
├── user/requests/                      +
└── mail/servicedesk/                   +
web_src/
├── js/features/service-desk.ts         + composer, escalation dialog, sign-in page; with Vitest test
└── css/
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/
├── integration/service_desk_test.go    + includes the visibility test
└── e2e/service-desk.test.ts            +
```

**Structure Decision**: One new package per layer (`models/servicedesk`, `services/servicedesk`) holds everything specific to the desk. `models/servicedesk` may import `models/issues`, never the reverse; the issues package knows only the flag and the note type. Customer pages have their own route group outside the repository routes, because those apply sign-in and visibility rules that must not affect customers.

## Delivery Order

Input for `/speckit-tasks`. Each step can be reviewed and merged alone, and the instance switch stays off by default.

1. **Visibility foundation**: migration, flag, note type, unit, agent check, issue-based permission checks, default exclusion, notifier opt-in, attachment access and the visibility test. This comes first because no request may exist before it is protected. No visible change.
2. **Desk setup and agent workspace** (Stories 7 and 2): settings, bot, addresses, Desk tab, notes, quick actions except `/escalate`.
3. **Email** (Story 1): intake, verification, threading, customer mail, limits, images. With steps 1 and 2 this is the first usable release.
4. **Portal** (Story 4), then **web form** (Story 5) and **My requests** (Story 6), which use the same customer view.
5. **Escalation** (Story 3), needing only steps 1 and 2.
6. **API, webhooks, metrics** and the admin guide.

Confirmations link to the portal (FR-011), so steps 3 and 4 must ship in the same release.

## Requirement Coverage

| Requirements | Designed in |
|---|---|
| Intake, FR-001 to FR-014 | research R11, R13, R15 to R20; `contracts/email.md` |
| Threading, FR-015 to FR-020 | research R12 to R14, R17, R18; `contracts/email.md`; participant and reply key in `data-model.md` |
| Images, FR-021 to FR-026 | research R18, R21 to R23 |
| Agent workspace, FR-027 to FR-034 | research R4, R25, R26; `contracts/web-routes.md` |
| Visibility, FR-035 to FR-041 | research R1 to R10, R24, R31; `contracts/visibility.md`, `contracts/webhooks.md` |
| Administration, FR-042 to FR-050 | research R4 to R6, R27, R35; `contracts/web-routes.md`, `contracts/api.md`, `contracts/configuration.md` |
| Escalation, FR-051 to FR-060 | research R28, R29; `contracts/web-routes.md` |
| Portal and My requests, FR-061 to FR-067 | research R32, R33; `contracts/web-routes.md` |
| Web form, FR-068 to FR-071 | research R20, R33; `contracts/web-routes.md` |
| Notifications, FR-072 to FR-076 | research R7, R30; `contracts/email.md`; request states in `data-model.md` |
| Metrics and logging, FR-077 and FR-078 | research R34; `contracts/email.md` |

## Main Risks

| Risk | Mitigation |
|---|---|
| A surface showing requests was missed | Exclusion by default, changed function signatures, one test with a unique text across all surfaces. Templates and raw SQL joins need a manual search, listed in [visibility.md](./contracts/visibility.md) |
| Changing the permission methods touches many callers | Done alone in step 1, with no change in behavior for ordinary issues |
| Trusted mail server does not remove forged headers | Only the topmost header counts; admin guide and setting description state the requirement |
| Outbound proxy hides the final address of image downloads | Documented operator responsibility; linked images can be turned off per desk |
| Reply address forwarded to strangers | Accepted in the spec; additions are visible and removal replaces the address |

## Complexity Tracking

No constitution violations to justify.

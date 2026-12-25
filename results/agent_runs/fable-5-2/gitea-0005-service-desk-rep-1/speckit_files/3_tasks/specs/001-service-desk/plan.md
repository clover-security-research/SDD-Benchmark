# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Service Desk lets a repository take requests from people without a Gitea account, by mail and by a web form, lets agents answer them from a **Desk** tab, lets customers follow them in a portal, and lets agents escalate to engineering repositories they cannot open.

Technical approach, detailed in [research.md](research.md):

- A request is an issue with a new flag `is_desk_request` and a `desk_request` row; an internal note is a new comment type. Requests are excluded from every issue list by default and gated per issue wherever a single issue, comment or attachment is loaded.
- Agents are defined by a new repository unit, **Service Desk**: write access on it, or issue write access, makes a user an agent. Requests are worked under `/{owner}/{repo}/desk`, a route group of its own.
- Customer messages and escalated issues are written by a new system user that cannot sign in and holds no access. Senders are never mapped to accounts for authorship or rights.
- Mail intake extends the existing IMAP reader with two token kinds: a stored desk key and a random per-request reply token. Customer text is stored and rendered inert.
- The portal and **My requests** are one set of pages under `/-/desk`, opened by a single-use mailed link or by an address the account has proven.
- Escalation is authorised by an explicit target list per desk and mirrored back as internal notes.
- No new Go or JavaScript dependency. One migration.

## Technical Context

**Language/Version**: Go 1.27 (toolchain 1.27.4) for the backend; TypeScript 6.0 for the frontend

**Primary Dependencies**: chi v5 (routing), XORM (database), enmime v2 and go-imap (incoming mail), goldmark and bluemonday (rendering and sanitising), `golang.org/x/net/html` (HTML parsing); Go HTML templates, Fomantic-UI classes and Tailwind (`tw-`) utilities, plain TypeScript feature modules. No dependency is added.

**Storage**: The configured Gitea database (SQLite, MySQL, PostgreSQL, MSSQL) through XORM, with one new migration (370 in `modelmigration/v29`); attachment storage for files and images; the configured cache with `modules/globallock` for rate-limit counters; the web session for portal sessions; the issue indexers (bleve, elasticsearch, meilisearch, database) with one new field

**Testing**: Go unit tests next to the code, integration tests in `tests/integration` (SQLite locally, all databases in CI), migration test, Playwright e2e in `tests/e2e`, as described in `docs/testing.md`

**Target Platform**: Gitea server on every platform Gitea supports; no platform-specific code

**Project Type**: Web service with server-rendered pages and a REST API (existing monolith)

**Performance Goals**: Acknowledgment within 2 minutes of receipt (SC-001), with the image step bounded to 40 s by default; no added query on pages that do not involve the desk beyond one indexed condition on `issue`; integration tests under 2 s each and e2e tests under 4 s each (AGENTS.md)

**Constraints**: Requests, contact details and internal notes stay inside the desk on every surface (G3, G4); nothing an unauthenticated sender submits acts with an account's rights; remote image downloads never contact non-public addresses; schema changes are additive and work on all four databases; all filters stay in force when the feature is switched off

**Scale/Scope**: Eight user stories and 54 functional requirements. 8 new tables, 1 new column, 2 comment types, 1 unit type, 1 system user, 1 settings section, about 40 web routes and 12 API endpoints, 5 mail templates, 1 webhook event. Existing code is touched at about 40 read paths for confidentiality. Expected volume per desk is hundreds of requests per day at most; limits are operator settings.

Nothing is left as NEEDS CLARIFICATION. Choices made without a human are listed in [research.md](research.md#decisions-to-confirm).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template; no project principles have been ratified. The gates are therefore taken from the rules this repository does enforce: `AGENTS.md` and the guides in `docs/`. Filling in the constitution is a separate Spec Kit step and was not done here.

| Gate | Source | Before research | After design |
|---|---|---|---|
| Verify before claiming | AGENTS.md | PASS — code facts in research were read in this checkout | PASS |
| Prior art in GitHub and GitLab checked | AGENTS.md | PASS — research, "Prior art" | PASS |
| Dependency direction `cmd → routers → services → models → modules` | guidelines-backend.md | PASS | PASS — `models/desk` imports `models/issues`, not the reverse; `services/desk` imports `services/mailer`; `services/mailer/incoming` imports `services/desk` |
| No `go.mod` or `package.json` change without need | guidelines-backend.md, guidelines-frontend.md | PASS | PASS — none |
| Avoid migrations unless the alternative is a workaround | development.md | JUSTIFIED — see Complexity Tracking | JUSTIFIED |
| Partial table migration uses `SyncWithOptions` with ignore-drop options | guidelines-backend.md | n/a | PASS — planned for the `issue` column |
| Read-then-write guarded by conditional update or lock | guidelines-backend.md | n/a | PASS — token consumption by conditional update, counters under `globallock` |
| New settings documented in `app.example.ini` and the cheat sheet | development.md | n/a | PASS — [contracts/configuration.md](contracts/configuration.md) |
| API rules: structs in `modules/structs`, swagger, pagination, status codes | guidelines-backend.md | n/a | PASS — [contracts/rest-api.md](contracts/rest-api.md) |
| Templates get prepared data; Go templates for simple pages; Tailwind and `flex-*` helpers; no Vue with Fomantic | guidelines-backend.md, guidelines-frontend.md | n/a | PASS — all pages are Go templates with small TypeScript modules |
| Only `locale_en-US.json` edited | AGENTS.md | n/a | PASS |
| No code for theoretical edge cases; humans decide the ones that matter | AGENTS.md | n/a | PASS — realistic cases are handled (duplicate delivery, long names, removed participants); the rest is listed under "Decisions to confirm" |
| Fewest, fastest tests; unit tests where logic is isolated | AGENTS.md, testing.md | n/a | PASS — [quickstart.md](quickstart.md) |
| Docs concise and user-facing | AGENTS.md | n/a | PASS — admin guide planned for the documentation repository |

No gate fails. Two items need the justification given in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── web-routes.md
│   ├── rest-api.md
│   ├── email.md
│   ├── webhook.md
│   └── configuration.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files and directories are marked `+`; the others are existing files that change.

```text
modelmigration/
├── migrations.go                          # register 370
└── v29/v370.go, v370_test.go            + # desk tables, issue.is_desk_request

models/
├── desk/                                + # request, participant, message, address,
│                                          # escalation(+target), portal token, verified email
├── unit/unit.go                           # TypeServiceDesk, globally disabled when the feature is off
├── repo/repo_unit.go, repo.go             # ServiceDeskConfig
├── user/user_system.go, user.go           # Service Desk system user, reserved name
├── perm/access/repo_permission.go         # agent predicate
├── issues/
│   ├── issue.go, issue_access.go (+)      # IsDeskRequest, per-issue read/write predicate
│   ├── issue_search.go, issue_stats.go    # exclude requests by default
│   ├── issue_xref.go, issue_update.go     # no references or mentions from desk-identity content; counters
│   ├── comment.go                         # CommentTypeDeskNote, CommentTypeDeskEvent
│   └── issue_pin.go, tracked_time.go, …   # raw queries exclude requests
├── activities/                            # notification recipients, repository activity
├── repo/repo.go, issues/label.go, milestone.go   # counters without requests
└── audit/action.go                        # desk actions

modules/
├── setting/service_desk.go              + # [service_desk]
├── egress/policy/, egress/policies.go     # "public only" option, image policy
├── markup/render.go, html.go              # option to skip mention and reference processors
├── indexer/issues/                        # is_desk_request field, default exclusion, version bumps
├── structs/desk.go (+), issue.go, issue_comment.go, hook.go
└── webhook/type.go, events.go             # desk_request event, opt-in fields

services/
├── desk/                                + # intake, addresses, html conversion, images, participants,
│                                          # agent comments, quick actions, customer mail, escalation,
│                                          # portal tokens and sessions, rate limits, counters, notifier
├── mailer/incoming/incoming.go, incoming_handler.go   # route desk tokens, per-issue rule, note replies
├── mailer/mail_issue.go                   # recipients by per-issue rule
├── issue/                                 # FilterReadableComments, comment creation with kind, suggestions
├── feed/, actions/, webhook/, uinotification/, indexer/   # per-notifier behaviour (research R2)
├── webhook/*.go                           # payload convertors for the new event
├── repository/                            # delete and transfer clean-up, attachment link type
├── org/team.go                            # audit metadata for unit changes
├── convert/                               # desk structs, issue and comment fields
├── markup/renderhelper_issueicontitle.go  # per-issue rule
└── forms/                                 # desk settings, composer, portal and web forms, webhook form

routers/
├── web/web.go                             # /desk, /settings/desk, /-/desk groups
├── web/repo/desk.go                     + # queue, request view, composer, participants, escalation
├── web/repo/setting/desk.go             + # desk settings
├── web/desk/                            + # portal, web form, My requests
├── web/repo/issue*.go, attachment.go, projects.go, milestone.go, activity.go   # per-issue rule, redirects
├── web/auth/auth.go                       # record proven addresses, shared captcha data
├── api/v1/api.go, repo/desk.go (+), repo/issue*.go, utils/hook.go, swagger/
└── common/                                # issue filter helpers

templates/
├── repo/desk/                           + # list, view additions, escalate dialog, stats
├── repo/settings/desk.tmpl              + , navbar.tmpl, webhook/settings.tmpl
├── repo/header.tmpl, repo/issue/view_content*.tmpl   # Desk tab, note and event rendering, banner
├── desk/                                + # portal sign-in, confirm, list, request, web form
├── mail/desk/                           + # ack, reply, status, sign_in, verify (+ .devtest.yml)
├── base/head_navbar.tmpl                  # My requests
└── swagger/                               # generated

web_src/
├── js/features/repo-desk.ts             + # composer buttons, escalate dialog, participant actions
└── css/repo/desk.css                    + # internal note styling

options/locale/locale_en-US.json           # all new strings
custom/conf/app.example.ini                # [service_desk]

tests/
├── integration/desk_*_test.go           + # one file per user story plus confidentiality and images
└── e2e/desk.test.ts                     +
```

**Structure Decision**: The feature is built inside the existing monolith along its layers. Desk data and rules live in two new packages, `models/desk` and `services/desk`; web handlers for agents sit with the repository handlers, and the customer-facing pages get their own package `routers/web/desk` because they run without a repository context. Everything else is a change to existing files, most of them one condition or one predicate call to keep requests confidential.

## Design overview

The decisions are argued in [research.md](research.md); this section only connects them.

1. **Foundation** (blocks every story): settings section, unit type and agent predicate, system user, migration, `IsDeskRequest` with default exclusion in both condition builders, indexers and raw queries, per-issue predicate in the single-object helpers, per-notifier behaviour, comment types. After this step a request created in a test is invisible everywhere except to agents, before any intake exists.
2. **Intake by mail** (Story 1): address resolution, drop rules, request creation, participants, HTML conversion, inline and remote images, acknowledgment, rate limits, debug log.
3. **Agent workspace** (Story 2): Desk tab and queue, request view, composer with explicit kind, quick actions, customer mail for public replies and status changes, agent notifications, counters.
4. **Desk settings** (Story 3): settings page, enable and disable, audit actions, team permission in the team form.
5. **Threading** (Story 4): reply address, header threading, new participants, held messages, reopen, participant management.
6. **Escalation** (Story 5): targets, escalate dialog and quick action, mirror notifier, banner and back-link page, transfer clean-up.
7. **Portal** (Story 6): sign-in link, confirmation, session, list, request page, reply, attachments.
8. **Web form** (Story 7): form, captcha, limits.
9. **My requests** (Story 8): proven addresses, shared pages, navigation entry, linked account for agents.
10. **Integrations**: API, webhook event and opt-in, swagger, admin guide and cheat-sheet text for the documentation repository.

Stories 1 to 3 are the first usable increment; each later step is testable on its own with the tests named in [quickstart.md](quickstart.md).

## Requirement coverage

| Requirements | Where designed |
|---|---|
| FR-001 to FR-006 | research R3, R16; [contracts/configuration.md](contracts/configuration.md); data-model (unit configuration, audit actions) |
| FR-007 to FR-017 | research R5 to R8, R11; [contracts/email.md](contracts/email.md) |
| FR-018 to FR-024 | research R5, R6; data-model (`desk_request`, `desk_participant`, `desk_message`) |
| FR-025 to FR-030 | research R2, R9, R15; [contracts/web-routes.md](contracts/web-routes.md) |
| FR-031 to FR-035 | research R2, R10, R12, R13; data-model (access rules) |
| FR-036 to FR-040 | research R13; data-model (`desk_escalation_target`, `desk_escalation`) |
| FR-041 to FR-047 | research R12; data-model (`desk_portal_token`, `desk_verified_email`) |
| FR-048 | research R11; [contracts/web-routes.md](contracts/web-routes.md) |
| FR-049 to FR-052 | research R10, R14; [contracts/rest-api.md](contracts/rest-api.md), [contracts/webhook.md](contracts/webhook.md) |
| FR-053, FR-054 | research R15; [contracts/configuration.md](contracts/configuration.md) |
| SC-001 to SC-007 | [quickstart.md](quickstart.md) |
| SC-008 | adoption measure; outside the implementation |

## Risks

| Risk | Mitigation |
|---|---|
| A surface that lists or loads issues is missed and shows a request. | Lists exclude by default, so a missed list shows nothing. Single-object paths are enumerated in research (findings table and R2) and walked by `TestServiceDeskConfidentiality`. Code added later still has to use the predicate; the test is the guard. |
| Search indexes must be rebuilt after the upgrade because the document gains a field. | Version bumps trigger the existing automatic rebuild. Until an index is rebuilt it contains no request, since none existed before. |
| The image step delays mail processing, which is a single loop. | Bounded per message (40 s by default), limited per sender and per desk, and switchable per desk. |
| Rate-limit counters are per process when cache and lock are in memory on a multi-process installation. | Same property as existing cache-based limits; documented with the settings. |
| The route group `/desk` repeats part of the issue routes. | It lists handlers explicitly and shares the service functions; this is the fail-closed choice (research R3). |
| The plan relies on eleven decisions nobody confirmed. | Listed in research, "Decisions to confirm"; each is local to one area. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| A migration with eight tables and one column on `issue` (guides: avoid migrations unless the alternative is a workaround) | Participants, reply tokens, escalations, sign-in links and address proofs are new persistent facts; the column lets every issue query exclude requests with one indexed condition | Storing the data as JSON in repository or user settings cannot be queried by address or token. A join against a side table instead of the column would have to be added to two condition builders and about a dozen raw queries and is easier to forget. |
| A second route group for requests next to `/issues` | Agents who hold only the Service Desk permission must work requests without passing the Issues unit check | Admitting them to the `/issues` group and relying on each handler's own check would expose ordinary issues wherever one handler lacks the check. |

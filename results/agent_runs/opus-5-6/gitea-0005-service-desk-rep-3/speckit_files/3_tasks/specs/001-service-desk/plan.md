# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

## Summary

Repositories can accept requests by email and web form from people without an account. Agents answer in Gitea, customers follow by email and in a portal, and bugs are escalated to other repositories.

A request is an issue with a flag and side tables. The existing issue features are reused, and four choke points hide requests from everyone who is not an agent or participant: the per-issue check, issue queries, the notifier dispatch and the participant view. A new `Service Desk` unit defines agents. Incoming mail extends the existing IMAP reader; remote images are downloaded in a queue under the existing egress policy.

## Technical Context

**Language/Version**: Go 1.27 (toolchain 1.27.4); TypeScript and Go HTML templates

**Primary Dependencies**: Existing only: chi, XORM, go-imap, enmime, go-mail, goldmark, bluemonday, `golang.org/x/net/html`; Fomantic-UI and Tailwind. No new dependency

**Storage**: SQLite, PostgreSQL, MySQL, MSSQL through XORM: eight new tables, one new column on `issue`. Attachments in the configured storage. Issue indexes are rebuilt because their versions increase

**Testing**: `go test`, integration tests on all databases, migration test, Vitest, Playwright

**Target Platform**: Gitea server on its supported platforms

**Project Type**: Web application, single repository, server-rendered

**Performance Goals**: 95% of emailed requests in the queue within 1 minute (SC-001). No noticeable slowdown of issue lists

**Constraints**: No desk mail processing waits for the network beyond IMAP. Fail closed on visibility. Off by default. Existing reply-by-email unchanged

**Scale/Scope**: 62 requirements, 8 stories, 29 visibility surfaces, about 20 web routes and 8 API operations. Assumes up to hundreds of desks per instance and 300 requests per desk and hour

No open clarifications. Decisions are in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so it sets no gates. The rules in `AGENTS.md` and `docs/` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Dependencies flow `routers → services → models → modules` | Pass | Pass. `services/servicedesk` imports `services/issue`, never the reverse |
| Prior art checked in GitLab and GitHub | Pass | Pass, with GitLab only; see R22 |
| Migration only when needed | Pass | Pass. One migration; escalation permission reuses `user_setting` |
| No new dependency without reason | Pass | Pass. None |
| API rules: structs, swagger, pagination, optional PATCH fields | Pass | Pass, see [contracts/api.md](contracts/api.md) |
| New settings in `app.example.ini` and the documentation repository | Pass | Pass, planned in phase 9 |
| Only `locale_en-US.json` edited | Pass | Pass |
| Few, fast tests | Pass | Pass. One table-driven visibility test instead of one test per surface |
| No code for theoretical cases | Pass | Pass. Accepted cases are listed under Risks |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── visibility.md
│   ├── email.md
│   ├── web.md
│   ├── api.md
│   └── webhooks.md      # also settings and audit actions
├── checklists/
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
modelmigration/v29/v370.go              # tables and issue.is_service_desk
models/
├── servicedesk/                        # new: desk, request, participant, message,
│                                       #   escalation, sign-in token, inbound, rate limit
├── issues/                             # CanRead, CanWrite, query option, counters, references
├── perm/access/repo_permission.go      # IsServiceDeskAgent
├── unit/unit.go                        # TypeServiceDesk
├── user/user_system.go                 # desk bot
├── repostats/, activities/, project/, organization/
├── audit/action.go
└── renderhelper/service_desk.go        # new
modules/
├── setting/service_desk.go             # new; incoming_email.go
├── egress/policies.go                  # NewServiceDeskPolicy
├── indexer/issues/                     # new field in all engines
├── webhook/type.go
└── structs/service_desk.go             # new
services/
├── servicedesk/                        # new: intake, attribution, html, images, message,
│                                       #   quick actions, participants, escalation, sign-in,
│                                       #   limits, notifier, participant mail
├── mailer/incoming/                    # recipient routing, retry
├── mailer/                             # agent-only recipients, reply kind line
├── notify/                             # dispatch of request events
├── issue/, projects/, webhook/, uinotification/, convert/, forms/, repository/, cron/
routers/
├── web/servicedesk/                    # new: portal, form, My requests
├── web/repo/service_desk.go            # new: queue, request actions
├── web/repo/setting/service_desk.go    # new
├── web/shared/, web/org/, web/user/setting/   # escalation permission
├── web/web.go, web/repo/issue*.go, web/repo/attachment.go
└── api/v1/repo/service_desk.go         # new; api.go, issue*.go, swagger/
templates/
├── repo/desk/, servicedesk/            # new
├── repo/settings/service_desk.tmpl, org/settings/, user/settings/
├── repo/issue/view_content/            # reply or note choice, sidebar
└── mail/servicedesk/                   # new
web_src/js/features/service-desk.ts     # new: reply or note choice, escalation, sign-in
web_src/css/
options/locale/locale_en-US.json
custom/conf/app.example.ini
docs/service-desk.md                    # admin guide
tests/integration/service_desk*_test.go, tests/e2e/service-desk.test.ts
```

**Structure Decision**: Follow the existing layers. Desk logic lives in `models/servicedesk`, `services/servicedesk` and `routers/web/servicedesk`. Changes elsewhere are limited to checks and hooks.

## Implementation Order

Phases 1 and 2 come first: no phase that creates requests may be merged before requests are hidden.

| Phase | Content | Stories |
|---|---|---|
| 1. Foundation | Settings, unit, agent check, bot, migration, models, audit actions | - |
| 2. Visibility | Four choke points, all surfaces, counters, indexer, the visibility test using requests inserted directly | - |
| 3. Setup | Repository settings, agent teams, transfer and deletion handling | 8 |
| 4. Email intake | Routing, sender verification, text and attachments, duplicates, limits, confirmation, then remote images | 1 |
| 5. Agent work | Queue, request page, replies and notes, participant email, quick actions, reply by email | 2 |
| 6. Threads | Joining, removal, held messages, reopening, unsubscribe, replacing the address | 3 |
| 7. Escalation | Owner permission, dialog and quick action, copying | 4 |
| 8. Customer pages | Participant view, portal, form, My requests | 5, 6, 7 |
| 9. Integrations | API, webhook events, counters, admin guide, example settings, documentation pull request | all |

Phases 1 to 6 form the P1 release. Each phase carries its tests. After phase 2, 7 and 8 can run in parallel once 5 is done.

## Requirement Coverage

| Requirements | Design |
|---|---|
| FR-001 to FR-006 | R4 to R6, [web.md](contracts/web.md) |
| FR-007 to FR-018 | R7, R9 to R13, [email.md](contracts/email.md) |
| FR-019 to FR-024 | R7 to R9, R14, participant states in [data-model.md](data-model.md) |
| FR-025 to FR-030 | R14, R15, [web.md](contracts/web.md) |
| FR-031 to FR-035 | R3, R21, [visibility.md](contracts/visibility.md) |
| FR-036 to FR-042 | R16 |
| FR-043 to FR-050 | R17, [web.md](contracts/web.md) |
| FR-051 to FR-055 | R19, R20, [email.md](contracts/email.md), [webhooks.md](contracts/webhooks.md), [api.md](contracts/api.md) |
| FR-056 to FR-062 | R18, R23, [data-model.md](data-model.md), [webhooks.md](contracts/webhooks.md) |

FR-059: the median first-response time is calculated in Go over the requests of the last 90 days, because the four databases share no median function.

## Risks and Open Points

**Need a decision by the PM or engineering lead**

1. **Release**: this branch cannot ship in 1.27 (R1).
2. **PRD departures** in the spec are still unconfirmed. The plan builds on them.
3. **Desk bot**: one built-in "Service Desk" user instead of `<owner>-desk` accounts (R6).
4. **Requests are left out of the Issues tab and the existing issue lists of the API**, also for agents (R21).

**Risks**

| Risk | Mitigation |
|---|---|
| A new issue query or page leaks requests | Fail-closed defaults and the visibility test |
| Mail server passes on forged authentication results | Off by default, exact ID match, warning in the guide |
| Wrong sender or lost message during forwarding | Unverified messages are accepted; failed ones stay in the mailbox |
| Index rebuild on large instances after the upgrade | Normal for index version changes; mention in the release notes |
| Link rewriting drops the sign-in fragment | Test in beta |

**Accepted**

- Anyone holding a reply address can write to the request, as the spec intends.
- An agent's personal reply address works for whoever receives it, as today. It is accepted only as a recipient, not from `References`.
- After a repository is deleted, its desk address can be used by a new desk that produces the same name.

## Complexity Tracking

No violations to justify.

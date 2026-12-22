# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a Service Desk to Gitea: customers open requests by email or web form, requests are stored as issues (flagged `is_desk_request`) in a desk repository, and desk agents work them with public replies and internal notes, escalate them to configured engineering repositories, and customers follow them by email, in a passwordless portal or under **My requests**.

The technical approach extends existing subsystems instead of building a separate product:
- a new repository unit `TypeServiceDesk` that defines agents and is never granted to the public;
- one visibility rule for desk requests and internal notes, applied in the issue query builder, the indexer, single-issue access, cross-references, feeds and notifications;
- the existing IMAP pipeline and `%{token}` address, extended with desk addresses and unguessable per-request reply addresses;
- a new `services/servicedesk` package for intake, desk mail, quick actions, escalation mirroring, portal and the web form;
- a background queue that fetches remote images through the egress policy.

Decisions and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (toolchain go1.27.4, module `gitea.dev`); TypeScript, Vue 3 and Go HTML templates for UI

**Primary Dependencies**: chi web router, XORM, `emersion/go-imap` + `jhillyerd/enmime/v2` (incoming mail), `golang.org/x/net/html` (HTML→Markdown), `modules/egress` (outbound policy), `modules/queue`, `modules/typesniffer`, existing mailer `services/mailer/sender`, Prometheus client. No new dependencies.

**Storage**: SQL via XORM (SQLite, MySQL, PostgreSQL, MSSQL): 8 new tables, 2 new columns (`issue.is_desk_request`, `comment.is_internal`), one migration `modelmigration/v29/v370.go`; attachments in existing attachment storage

**Testing**: `go test` unit tests next to code, integration tests in `tests/integration` (`TestServiceDesk*`, building on `incoming_email_test.go`), one Playwright e2e file `tests/e2e/service-desk.test.ts`, migration test

**Target Platform**: Gitea server (Linux/macOS/Windows), all supported databases, single and multi-instance deployments

**Project Type**: Web service (monolith: Go backend + server-rendered templates with small TS/Vue enhancements)

**Performance Goals**: email to visible request and acknowledgement in < 2 min for 95% of messages (SC-001; dominated by IMAP IDLE plus the mail queue); remote images fetched asynchronously so intake is not blocked; visibility filters must use indexed columns (`issue.is_desk_request`, repo ID lists) and not add per-row subqueries to issue lists

**Constraints**:
- Requests and internal notes are invisible to non-agents on every surface (SC-003).
- No outbound fetch to forbidden addresses (SC-005).
- Reply addresses are unguessable (SC-006).
- Email `From` is never treated as identity.
- Existing reply and unsubscribe addresses keep working.
- Feature is off by default.

**Scale/Scope**: desks per instance in the hundreds, up to ~10k requests per desk; 8 user stories, 39 FRs; new UI: desk queue, request header/panels, desk settings, escalation modal, portal (4 pages), web form, My requests

No item is left as NEEDS CLARIFICATION; all were resolved in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The binding rules for this repository are `AGENTS.md` and the `docs/` guidelines, and they are used as the gates:

| Gate (source) | Status | How the design complies |
|---|---|---|
| Dependency direction `cmd → routers → services → models → modules` (guidelines-backend) | PASS | Tables in `models/servicedesk`, logic in `services/servicedesk`, handlers in `routers/web/servicedesk`, `routers/web/repo/setting`, `routers/api/v1/repo`; settings in `modules/setting`. |
| Transactions with `db.WithTx`, conditional `UPDATE` for read-then-write (guidelines-backend) | PASS | Intake creation, portal token consumption and rate limiting use transactions and conditional updates (R9, R10). |
| Avoid migrations unless necessary; declare indexes on models (development.md, guidelines-backend) | PASS (justified) | New persisted entities are required; one migration with indexes mirrored in the model structs. |
| New config options documented in `app.example.ini` and the docs repo (development.md) | PASS | `[service_desk]` section (contracts/webhooks-config.md); companion docs PR is a task. |
| API: structs in `modules/structs`, swagger, pagination, `X-Total-Count`, HTTP method semantics (guidelines-backend) | PASS | contracts/api.md. |
| Templates: logic in Go, struct data, no `"root" $` (guidelines-backend) | PASS | View models prepared in handlers. |
| Frontend: no Vue+Fomantic mix, `tw-*`, `fetch-action`, no `dataset` (guidelines-frontend) | PASS | Server-rendered pages with small TS features; Vue not needed. |
| Locale only in `locale_en-US.json` (AGENTS.md) | PASS | All new strings there. |
| Tests: fewest, fastest, unit-first; integration < 2s, e2e < 4s (testing.md, AGENTS.md) | PASS | Parsers and filters unit-tested; one integration test per story; one e2e file. |
| No code for theoretical edge cases (AGENTS.md) | PASS | Each handled edge case is listed in the spec. Collisions are refused instead of being worked around. |
| Check prior art in GitHub/GitLab (AGENTS.md) | PASS | research.md "Prior art". |
| Copyright year 2026 on new `.go` files; `make fmt`, `make lint-*`, `make generate-swagger` (AGENTS.md) | PASS (process) | Recorded for implementation. |

**Post-design re-check (after Phase 1)**: PASS. The design adds no new external dependency, no linter suppressions and no new top-level package outside the standard layers.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md
│   ├── email.md
│   ├── web-routes.md
│   └── webhooks-config.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── setting/service_desk.go             # [service_desk] section (new)
├── structs/service_desk.go             # API structs (new); issue.go / issue_comment.go / hook.go gain fields
├── webhook/type.go                     # HookEventServiceDeskRequest
├── markup/…                            # render option: external <img> → link (desk content)
├── indexer/issues/{internal,bleve,elasticsearch,meilisearch,db}/  # IsDeskRequest field + filter, version bumps
└── metrics/collector.go                # service desk gauges

models/
├── unit/unit.go                        # TypeServiceDesk = 11
├── perm/access/repo_permission.go      # no public/everyone/min floor for TypeServiceDesk
├── issues/{issue.go,comment.go,issue_search.go,comment_list.go}  # IsDeskRequest, IsInternal, visibility conds
├── audit/action.go                     # repo:service_desk:* actions
└── servicedesk/                        # new: desk, request, participant, message, escalation(+target), portal_token, rate_limit

modelmigration/
├── v29/v370.go                         # tables + columns
└── migrations.go                       # newMigration(370, …)

services/
├── servicedesk/                        # new
│   ├── desk.go                         # enable/disable, settings, agent teams, bot, audit
│   ├── address.go                      # desk/reply tokens, Message-IDs, resolution
│   ├── intake.go                       # create request / thread message from envelope or form
│   ├── htmltomd/                       # HTML → Markdown converter
│   ├── images.go                       # remote image queue + egress client
│   ├── mail.go                         # ack, reply, state, portal-link mails
│   ├── access.go                       # IsAgent, CanSeeIssue/Comment, agent repo IDs
│   ├── quickaction.go
│   ├── escalation.go                   # escalate + mirroring notifier
│   ├── portal.go                       # tokens, sessions, participant lookup
│   ├── ratelimit.go
│   └── notifier.go                     # webhook event, request state bookkeeping
├── mailer/incoming/                    # route desk tokens, Cc search, extended auto-reply detection
├── mailer/mail_issue.go                # agent-only recipients for desk requests
├── issue/comments.go                   # FilterReadableComments: desk refs + internal notes
├── feed/notifier.go                    # skip desk requests / internal notes
├── uinotification/ + models/activities/notification_list.go  # agent-only recipients
├── webhook/                            # new event payload in all convertors
└── convert/                            # is_desk_request, is_internal

routers/
├── web/web.go                          # routes (contracts/web-routes.md)
├── web/repo/servicedesk.go             # queue, participants, escalation, reporter history
├── web/repo/issue_*.go                 # desk access + public/internal comment form
├── web/repo/setting/service_desk.go    # settings page
├── web/servicedesk/{portal.go,form.go} # public portal + web form
├── web/user/requests.go                # My requests
└── api/v1/repo/service_desk.go (+ api.go routes, swagger/options.go, swagger/repo.go)

templates/
├── repo/servicedesk/{queue,request_header,participants,escalate_modal}.tmpl
├── repo/settings/service_desk.tmpl (+ navbar.tmpl entry)
├── servicedesk/{portal_login,portal_list,portal_view,form}.tmpl
├── user/dashboard/requests.tmpl
└── mail/servicedesk/{ack,reply,state,portal_link}.tmpl (+ .devtest.yml)

web_src/js/features/repo-service-desk.ts   # reply/note toggle, escalate modal
options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/
├── integration/service_desk_*_test.go
└── e2e/service-desk.test.ts
```

**Structure Decision**: Use Gitea's existing monolith layout. New code lives in one new model package (`models/servicedesk`) and one new service package (`services/servicedesk`). Everything else is a targeted extension of existing packages, because the visibility rule and mail threading must sit inside existing query and mail paths to be reliable.

## Implementation phases (guidance for /speckit-tasks)

1. **Foundation**: setting section, unit type and permission rule, migration and models, visibility helpers (models conds, `services/servicedesk/access.go`), indexer field. Story 8 settings page and audit.
2. **P1 stories**: intake (Story 1) → agent workspace with public/internal and desk mails (Story 2) → threading (Story 3). Visibility integration tests across all FR-024 surfaces gate this phase.
3. **P2 stories**: escalation and mirroring (Story 4), portal (Story 5), My requests and account linking (Story 6).
4. **P3 and integrations**: web form (Story 7), quick actions, webhooks event, API endpoints, metrics, docs PR.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New columns on hot tables `issue` and `comment` | Every issue/comment query must exclude desk requests and internal notes cheaply (FR-024) | Join/subquery on a side table in every query is slower and easy to miss on some surface |
| New unit type with special permission rule (no public floor) | FR-003 requires access to the desk without code access, and public repos must not expose the desk | Reusing Issues write gives code-adjacent access and the public floor would make all visitors readers |
| DB-backed rate limiter table | Gitea has no per-key limiter; cache has no atomic increment; must work multi-instance | In-memory limiter breaks with several instances; cache read-then-write races |
| Own HTML→Markdown converter | Needs image rewriting during conversion and keeping links/structure | enmime text loses structure and image positions; adding a dependency for this small piece is not justified |

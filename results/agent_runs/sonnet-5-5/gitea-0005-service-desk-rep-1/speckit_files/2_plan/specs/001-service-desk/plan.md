# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

## Summary

Any repository can be enabled as a desk. Customer email (existing IMAP incoming-mail pipeline) and a public web form create **requests**, which are ordinary Gitea issues flagged through a side table. A new repository unit type, **Service Desk**, defines agent teams. Internal notes and customer details are protected by one fail-closed visibility policy (`services/servicedesk/access`) that every issue and comment query, notifier, webhook and API path goes through. Threading uses unguessable per-thread secrets. A token-based portal gives customers an account-less view. Escalation creates an issue in another repository of the same owner as a per-owner non-login desk identity, so agents gain no access to it. Details are in [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`), TypeScript and Vue for the few UI pieces, Go HTML templates

**Primary Dependencies**: Existing only: xorm, chi-based `modules/web`, `enmime` and `go-imap` (incoming mail), the mailer in `services/mailer`, `modules/egress/policy` (SSRF-safe fetch), `services/audit`, `services/webhook`, `services/attachment`, `services/context` captcha. A tiny HTML-to-text/sanitizing step uses `golang.org/x/net/html` and `bluemonday`, both already in go.mod. No new modules are planned.

**Storage**: Gitea database via xorm. New tables (`service_desk`, `service_desk_request`, `service_desk_participant`, `service_desk_message_ref`, `service_desk_comment`, `service_desk_escalation`, `service_desk_portal_link`, `service_desk_stat`, `service_desk_bot`), created through the registered-table sync. One migration is needed in `modelmigration/` (v370, new tables only). No existing table is altered. Attachments go through existing attachment storage.

**Testing**: `go test` unit tests next to the code; integration tests in `tests/integration` (fixtures, sub-2s each) for intake, visibility, portal and escalation; Vitest only for new TS, Playwright e2e for one agent-queue smoke test. Mail intake is tested by calling the processing function with `enmime` envelopes, not IMAP.

**Target Platform**: Linux/Windows/macOS Gitea server, SQLite/MySQL/PostgreSQL/MSSQL

**Project Type**: Web service (Go backend with server-rendered templates)

**Performance Goals**: Request plus auto-reply within 1 minute of mailbox arrival (SC-001), which means IMAP idle plus queued image downloads; the desk queue paginates like the issue list.

**Constraints**: Fail-closed visibility; no new external dependencies; off by default; no impact on non-desk issue queries beyond one indexed anti-join; image fetches ≤10 s, ≤20 per message, ≤5 MB each.

**Scale/Scope**: About 10 packages touched; a typical instance has tens of desks and thousands of requests.

All NEEDS CLARIFICATION items are resolved in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified principles). The gates below are the repository's binding rules from `AGENTS.md` and `docs/guidelines-*.md`, `docs/testing.md` and `docs/development.md`.

| Gate | Status | Notes |
|---|---|---|
| Reuse existing structure/frameworks, no new dependencies | Pass | See Technical Context |
| Migrations only when unavoidable | Pass | One migration, new tables only (needed because they must exist on upgrade) |
| Config documented in `custom/conf/app.example.ini` | Planned | New `[service_desk]` section; the docs-repo companion PR is noted in the tasks |
| Audit events for admin changes (FR-032) | Pass | New actions registered via `define()` in `models/audit/action.go` |
| API changes → `make generate-swagger` | Planned | Swagger annotations on the new `/api/v1/repos/{owner}/{repo}/desk/...` endpoints |
| Locale only in `locale_en-US.json` | Planned | |
| Fewest, fastest tests | Planned | Leak-matrix integration test is table-driven in one file |
| Spec security tightenings kept | Pass | Secrets, verified-sender, SSRF policy, public-only quoting are in the design |

**Post-design re-check**: No violations; the Complexity Tracking table stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── web-routes.md
│   ├── email.md
│   └── webhook.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
models/
├── unit/unit.go                       # TypeServiceDesk (=11), UnitServiceDesk, registered in AllRepoUnitTypes/Units
├── servicedesk/                       # xorm models + queries (desk, request, participant, message ref, comment, escalation, portal link, stat, bot)
├── audit/action.go                    # servicedesk:* actions
├── issues/issue_search.go             # fail-closed desk exclusion option (anti-join on service_desk_request)
├── issues/comment_list.go, comment.go # internal-note exclusion option
└── repo/repo_unit.go                  # ServiceDeskConfig
modelmigration/
├── migrations.go                      # migration 370
└── v29/v370.go                        # service desk tables (check the latest vNN directory at implementation time)
modules/
├── setting/service_desk.go            # [service_desk] settings
├── structs/servicedesk.go             # API + webhook payload structs
└── webhook/type.go                    # HookEventDeskRequest "desk_request"
services/
├── servicedesk/                       # core: intake, threading, quick actions, escalation, portal, stats, anonymize
│   ├── access/                        # the visibility policy
│   ├── intake/                        # email → request; web form → request; html→text; image fetch task
│   ├── threading/                     # reply address and message-id secrets
│   └── notifier.go                    # notify.Notifier: agent-only fan-out, mirror engineering state, desk_request hooks
├── mailer/incoming/                   # new DeskHandler hooked in before token lookup; verified-sender gate
├── mailer/mail_servicedesk.go         # outbound customer mail, auto-reply
├── webhook/                           # desk_request payload + event
└── convert/servicedesk.go
routers/
├── web/repo/servicedesk.go            # Desk tab: queue, request view, reply/note, escalate
├── web/repo/setting/servicedesk.go    # desk settings
├── web/servicedesk/                   # public: portal, sign-in link, web form
├── web/user/servicedesk.go            # My requests
└── api/v1/repo/servicedesk.go
templates/repo/servicedesk/, templates/servicedesk/ (portal/form), templates/user/dashboard/my_requests.tmpl
options/locale/locale_en-US.json
custom/conf/app.example.ini
docs/ (Service Desk admin guide, FR-036)
tests/integration/servicedesk_*_test.go, tests/e2e/servicedesk.test.ts
```

**Structure Decision**: This is a single Go web application, so the feature follows Gitea's existing layering (`models` → `services` → `routers` plus templates). Desk logic lives in `services/servicedesk`, and the only cross-cutting edits are the choke points in `models/issues`, the notifier chain and the incoming-mail loop. Existing issue UI is reused for the request view where possible, with the Desk tab as a filtered list over the same data.

## Complexity Tracking

No constitution violations to justify.

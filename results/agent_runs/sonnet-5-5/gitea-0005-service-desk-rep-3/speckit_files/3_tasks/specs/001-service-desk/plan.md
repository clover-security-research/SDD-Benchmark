# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

## Summary

Service Desk turns a repository into a support desk. Email (via the existing IMAP incoming-mail loop) and a public web form create ordinary issues flagged as desk requests. Agents work them in a new **Desk** tab, reply publicly or write internal notes, and escalate to another repository of the same owner without code access. Customers follow requests by email, through a token-link portal, or under **My requests**.

Technical approach, details in [research.md](research.md):

- **Requests are issues.** Add `issue.is_service_desk` and `comment.is_internal`, plus a small set of `service_desk_*` tables (see [data-model.md](data-model.md)). Labels, milestones, projects, assignees, references and API keep working unchanged.
- **New repo unit `TypeServiceDesk`** carries the agent permission and desk configuration. A team with only this unit gets no code, PR or other-repo access.
- **Visibility is deny-by-default in one place.** A `services/servicedesk` check and a SQL condition helper are applied at every issue-surfacing choke point, listed in [contracts/visibility-surfaces.md](contracts/visibility-surfaces.md). Desk requests are excluded from the full-text indexer.
- **Mail intake extends `services/mailer/incoming`.** Desk and request addresses are routed before token decoding. Request addresses carry a per-request secret, and sent Message-IDs are stored for dedupe and header threading.
- **Service identity is a zero-privilege `UserTypeBot` user** (`<owner>-desk`, sign-in prohibited). Services author issues as it through internal calls, so it needs no team or token.
- **Remote images** are fetched by a queue worker behind a new egress policy that blocks private networks.
- **Portal** uses hashed single-use link tokens and its own signed 24h session cookie, separate from Gitea login.

## Technical Context

**Language/Version**: Go (version from `go.mod`), Go `html/template`; TypeScript + Vue for small frontend pieces (Desk filters, quick-action hint, participant list); Fomantic UI/Tailwind CSS

**Primary Dependencies**: existing: XORM, chi router, `enmime` + `go-imap` (incoming mail), `services/mailer`, `modules/queue`, `modules/egress` (SSRF policy), `modules/cache`, `services/audit`, `services/webhook`, captcha (`services/context/captcha.go`). A new HTML→text converter is needed (see research R6); prefer an already vendored one, else one new small dependency.

**Storage**: Gitea DB via XORM migrations in `modelmigration/v29` (next number v370); attachments through existing storage; SQLite/MySQL/Postgres/MSSQL all supported

**Testing**: `go test` unit tests next to code (mail parsing, threading, sender verification, quick actions, visibility conditions); integration tests in `tests/integration` (intake, threading, escalation, portal, visibility surfaces, API); one e2e Playwright test in `tests/e2e` for the Desk tab; migration test per `docs/testing.md`

**Target Platform**: Linux/macOS/Windows Gitea server, single binary

**Project Type**: web-service (monolith with server-rendered templates + Vue islands)

**Performance Goals**: SC-001 request visible and acknowledged within 2 minutes (IMAP IDLE is near-immediate; image fetching and auto-reply are asynchronous via queue); SC-010 per-sender flood bounded without slowing other senders

**Constraints**: no remote content loaded by browsers; image fetch 10s timeout, max 20 images / 5 MiB each (admin tunable); CC cap 20; internal notes never in any customer-bound or non-agent surface; Service Desk disabled instance-wide means no UI, routes, address handling or API

**Scale/Scope**: desks per instance in the tens to hundreds, requests per desk up to tens of thousands; counters computed by SQL on demand

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so there are no ratified project principles to gate against. The binding rules are the repository's `AGENTS.md` and `docs/guidelines-*.md`, used as gates:

| Gate | Status |
|------|--------|
| Read the backend/frontend/testing/development guides before coding | Plan follows them (package layout, model/service split, migrations in `modelmigration/`) |
| Check prior art in GitHub/GitLab | Done in research R12 (GitLab Service Desk, GitHub has none) |
| No code for theoretical edge cases | Edge cases kept are those named in the spec |
| Config options added to `custom/conf/app.example.ini` | Planned ([contracts/configuration.md](contracts/configuration.md)) |
| Locale only in `locale_en-US.json` | Planned |
| `make generate-swagger` after API changes | Planned |
| Fewest, fastest tests; prefer unit tests | See quickstart and test layout below |
| Migrations only when needed | Needed: new columns on `issue`/`comment` and new tables, no workaround exists |

Post-design re-check: no violations. No complexity-tracking entries.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── configuration.md
│   ├── mail-addresses.md
│   ├── rest-api.md
│   ├── web-routes.md
│   ├── webhook-desk-event.md
│   └── visibility-surfaces.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
models/
├── unit/unit.go                      # TypeServiceDesk (11), unit metadata, team-unit support
├── perm/access/repo_permission.go    # CanSeeDeskRequests / agent evaluation hooks
├── issues/                           # Issue.IsServiceDesk, Comment.IsInternal, visibility SQL cond helper
├── repo/repo_unit.go                 # ServiceDeskConfig (unit config JSON)
├── servicedesk/                      # NEW: request, participant, message, escalation, portal link, counters
├── user/user_system.go               # NewDeskUser helper (name <owner>-desk, UserTypeBot, prohibit login)
└── audit/action.go                   # desk audit actions
modelmigration/v29/v370.go            # columns + tables (+ v370_test.go)
modules/
├── setting/service_desk.go           # [service_desk] section
├── egress/policies.go                # NewServiceDeskImagePolicy
└── structs/service_desk.go           # API structs
services/
├── servicedesk/                      # NEW: intake, threading, verification, quick actions, escalation, images, portal, ratelimit, stats
├── mailer/incoming/                  # route desk/request addresses, Authentication-Results, Message-ID capture
├── mailer/mail_servicedesk.go        # auto-reply, public reply (quoting public history), close/reopen mail
├── webhook/                          # desk event + internal-note suppression
├── notify/ + mailer/notify.go + activities/   # agent-only recipients, no feed actions for desk
└── audit/                            # desk audit helpers
routers/
├── web/repo/servicedesk.go           # Desk tab, request view, settings, participants, escalate
├── web/servicedesk/                  # public form + portal (no Gitea login)
├── web/user/home.go                  # My requests
└── api/v1/repo/servicedesk.go        # REST endpoints
templates/repo/servicedesk/, templates/servicedesk/   # agent UI, form, portal
templates/swagger/v1_json.tmpl        # regenerated
options/locale/locale_en-US.json
web_src/js/features/servicedesk-*.ts  # only if Vue/TS interaction is needed
custom/conf/app.example.ini
docs/service-desk.md                  # admin guide "Setting up Service Desk"
tests/integration/servicedesk_*_test.go, tests/e2e/servicedesk.test.ts
```

**Structure Decision**: Follow Gitea's existing layering (models → services → routers, templates, Vue islands). All feature logic lives in new `models/servicedesk` and `services/servicedesk` packages. Existing packages get only narrow hooks: the unit type, visibility checks, mail routing, notifier filters, webhook event.

## Complexity Tracking

No constitution violations to justify.

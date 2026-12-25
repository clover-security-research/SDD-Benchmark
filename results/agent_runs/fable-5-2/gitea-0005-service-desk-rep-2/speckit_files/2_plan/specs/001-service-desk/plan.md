# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A repository can enable a service desk: mail to a desk address or a public web form creates a *request*, agents answer from a **Desk** tab with public replies and internal notes, customers follow by email and in a portal without an account, and agents escalate to engineering repositories they cannot access.

Technical approach, detailed in [research.md](research.md):

- A request is an `issue` row flagged `is_desk_request`; reporter, participants, message senders and the reply secret live in new `desk_*` tables. Internal notes and desk events are new comment types.
- The desk is a new repository unit, `TypeServiceDesk`. Agents hold write on it or on Issues. Its settings are the unit's JSON config.
- Visibility fails closed: list and search options exclude requests unless a caller asks for them, the issue loaders used by web and API routes reject requests outside the agent-only desk routes, and each notifier decides explicitly what a request may reach.
- Email intake extends the existing incoming-mail handler with two new token forms (desk and request reply) that cannot collide with the per-user tokens. Sender addresses never select an account; mail and form content is authored by a permissionless system user.
- Customer access is one "customer view" used by the portal (single-use, hashed sign-in links with a confirm step) and by **My requests** (verified account addresses).
- Remote images are fetched through the egress policy with a new public-only option, validated by content, and nothing else from the response is kept.

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`); TypeScript 6 for the small frontend parts

**Primary Dependencies**: chi router, XORM, `enmime` (mail parsing), `go-imap`, bluemonday and goldmark (rendering), `golang.org/x/net/html` (HTML conversion), Vite/Fomantic/Tailwind helpers on the frontend. No new Go or npm dependency.

**Storage**: The instance database (SQLite, MySQL, PostgreSQL, MSSQL) through XORM; one migration. Attachment storage as configured. Session store and cache as configured.

**Testing**: Go unit tests next to the code, integration tests in `tests/integration/`, one Playwright file in `tests/e2e/`, migration test. See [quickstart.md](quickstart.md).

**Target Platform**: Gitea server (Linux, macOS, Windows), all supported databases and issue-indexer backends (db, bleve, Elasticsearch, Meilisearch)

**Project Type**: Web service with server-rendered templates and a REST API

**Performance Goals**: Acknowledgement and public-reply mail queued within the request that created them (SC-001, SC-002 allow 2 minutes). Visibility filtering adds one indexed boolean condition to issue list queries and no extra query to single-issue loads. Integration tests under 2 s each, e2e under 4 s.

**Constraints**: No internal note, mirrored comment or customer detail on any surface outside the agent and customer views (SC-003, SC-004). No action attributed to an account from unauthenticated input (SC-007). No outbound request to a non-public address (SC-008). Existing per-user reply and unsubscribe addresses unchanged (FR-001). Dependency direction `routers → services → models → modules`.

**Scale/Scope**: About 8 tables/columns, 1 unit, 2 comment types, ~25 web routes, 10 API routes, 1 webhook event, 1 queue, 1 cron task, 4 mail templates, ~8 page templates, and edits at the roughly 60 existing issue entry points listed in the research inventory.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so it defines no principles and no gates. The repository's own rules (`AGENTS.md` and `docs/guidelines-*.md`, `docs/development.md`, `docs/testing.md`) were used as gates instead:

| Gate | Before research | After design |
|---|---|---|
| Existing languages, frameworks and layout; dependency direction respected | pass | pass — new code in `models/desk`, `services/desk`, `routers/*/desk`, `modules/setting` |
| Prior art checked in GitHub and GitLab | pass | pass — research "Prior art" |
| No new dependency without justification | pass | pass — none added |
| Migrations only when needed; indexes declared on models; partial syncs use `IgnoreDrop` | pass | pass — one migration, [data-model.md](data-model.md) |
| API: structs in `modules/structs`, swagger, pagination, status codes, GitHub compatibility | pass | pass — [contracts/api.md](contracts/api.md); no GitHub equivalent exists |
| New settings in `app.example.ini` plus documentation companion | pass | pass — [contracts/config.md](contracts/config.md) |
| Only `locale_en-US.json` edited | pass | pass |
| Fewest, fastest tests; unit tests where logic is isolated | pass | pass — [quickstart.md](quickstart.md) |
| No code for theoretical edge cases; humans decide the ones that matter | pass | pass with open items — research "Decisions needing sign-off" |

No violations; Complexity Tracking is empty.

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
│   ├── api.md
│   ├── email.md
│   ├── webhook.md
│   └── config.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── setting/service_desk.go            # [service_desk] section; disables the unit when off
├── egress/policy/policy.go            # WithPublicOnly option
├── egress/policies.go                 # NewServiceDeskPolicy
├── structs/desk.go                    # API structs; hook option and Issue.is_desk_request in existing files
├── webhook/type.go                    # desk_request event, desk_data option
├── markup/                            # render option: external media as links
└── indexer/issues/                    # desk flag in IndexerData/SearchOptions, all backends, version bumps

models/
├── unit/unit.go                       # TypeServiceDesk
├── repo/repo_unit.go                  # ServiceDeskConfig
├── user/user_system.go                # desk bot; email_address.is_verified in email_address.go
├── issues/                            # is_desk_request, comment types, desk mode in IssuesOptions,
│                                      # xref and mention rules, repository counters
├── desk/                              # request, participant, message, remote image,
│                                      # escalation target, escalation, portal link
└── audit/action.go                    # repository:desk:* actions

modelmigration/v29/v370.go             # schema change

services/
├── desk/
│   ├── address.go                     # desk and reply tokens
│   ├── intake.go                      # shared by mail and form
│   ├── html.go                        # HTML to Markdown
│   ├── images.go                      # inline images, download queue, validation
│   ├── message.go                     # public reply, internal note, customer message
│   ├── quickaction.go                 # parser and executor
│   ├── participant.go
│   ├── escalation.go                  # targets, escalate, mirroring
│   ├── portal.go                      # sign-in links, sessions, customer view
│   ├── mail.go                        # acknowledgement, reply, status, sign-in mails
│   ├── limit.go                       # rate limits
│   ├── stats.go                       # counters
│   └── notifier.go                    # registered with services/notify
├── issue/                             # CheckIssueVisible; deletion of desk rows
├── mailer/incoming/                   # token dispatch, bulk-mail detection, agent reply rules
├── mailer/, uinotification/           # agent-only recipients
├── webhook/, actions/, feed/, audit/, indexer/   # per-notifier rules for requests
├── attachment/, repository/           # attachment authorisation for requests
├── convert/desk.go                    # API conversion
├── context/                           # IsDeskAgent, desk route scope
└── cron/                              # cleanup_desk_portal_links

routers/
├── web/repo/desk/                     # queue, request view, compose, participants, escalate, form
├── web/repo/setting/desk.go           # desk settings
├── web/desk/                          # portal, sign-in, My requests, unsubscribe (/-/desk)
├── web/repo/issue*.go, web/user/      # loaders call CheckIssueVisible; dashboard link
├── web/web.go                         # route groups
└── api/v1/repo/desk.go, api/v1/api.go # desk API; existing issue loaders call CheckIssueVisible

templates/
├── repo/desk/                         # queue, view, compose, escalate dialog, form
├── repo/settings/desk.tmpl
├── desk/                              # portal entry, sign-in, list, request, unsubscribe
├── mail/desk/                         # ack, reply, status, signin
└── repo/header.tmpl, repo/issue/, user/dashboard/, org/team/   # tab, banner, link, unit row

web_src/js/features/desk.ts            # compose visibility toggle, sign-in fragment, escalate dialog
options/locale/locale_en-US.json
custom/conf/app.example.ini
docs/service-desk.md                   # "Setting up Service Desk"

tests/
├── integration/desk_*_test.go, api_desk_test.go
└── e2e/desk.test.ts
```

**Structure Decision**: The feature follows the repository's layered layout. Desk-specific logic is concentrated in two new packages, `models/desk` and `services/desk`, with thin routers in `routers/web/repo/desk`, `routers/web/desk` and `routers/api/v1/repo/desk.go`. Changes outside these packages are limited to registering the unit, the comment types and the event, and to the visibility rules at existing issue entry points.

## Design overview

Details and rationale are in [research.md](research.md); interfaces in [contracts/](contracts/).

### Access model

| Actor | How identified | Can do |
|---|---|---|
| Agent | Signed-in user or API token with write on the Service Desk or Issues unit; or their per-user mail reply token | Everything on requests of that desk; quick actions |
| Desk admin | Repository admin | Desk settings, escalation targets, agent teams |
| Customer (portal) | Portal session for one address, started by a sign-in link | Customer view of requests where the address participates |
| Customer (account) | Signed-in user; identity is the account's verified addresses | Same view; replies are attributed to the account |
| Mail or form sender | Not identified — the address is recorded, nothing more | Create a request; add a public message through a request's reply address |
| Desk bot | System user, no rights | Authors customer content and escalated issues |

### Enforcement points for request visibility

1. `IssuesOptions` / indexer `SearchOptions` desk mode, default "exclude".
2. `issue_service.CheckIssueVisible(ctx, doer, perm, issue)` in the web and API issue and comment loaders and at each direct load found in the research inventory.
3. Desk route group: agent required, loaders return requests only, Issues write granted for the request.
4. Attachment serving: agent check for files of a request; portal route for customers.
5. Notifiers: table in research D10.
6. Rendering of references, issue info popup and suggestions: requests are resolved for agents only.
7. Customer view: selects only the request body and `CommentTypeComment`.

A single integration test (`TestDeskVisibility`) walks the surfaces of FR-025 for each actor on a public and a private desk repository, so a surface added later without a rule fails there when it is added to the walk.

### Delivery order

Follows the spec's priorities; each step is testable on its own.

1. **Foundation**: setting, unit, desk bot, migration, models, visibility rules with the visibility test (fixture requests).
2. **P1**: email intake and acknowledgement; Desk tab, public replies and internal notes, quick actions, agent notifications; threading and agent mail replies.
3. **P2**: desk settings and audit; escalation and mirroring; portal; web form; remote images.
4. **P3**: verified addresses and **My requests**; per-person history.
5. **Integration**: API, webhooks, counters, cleanup, guide.

## Open items

- The spec's 15 departures from the PRD and the 10 planning decisions listed in research "Decisions needing sign-off" were made without stakeholder input and need confirmation from the PM and engineering lead.
- The configuration cheat sheet change belongs in the separate documentation repository and is not part of this branch.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.

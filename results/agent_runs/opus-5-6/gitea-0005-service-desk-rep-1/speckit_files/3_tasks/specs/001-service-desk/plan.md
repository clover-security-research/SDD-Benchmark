# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-service-desk/spec.md`

**Note**: This file was filled in by the `/speckit-plan` command. Tasks are created separately by `/speckit-tasks`.

## Summary

Service Desk turns email and web form messages from people without an account into requests that support staff answer in Gitea, customers follow by email and portal, and agents escalate to engineering repositories.

- **Requests are issues** with an `is_desk` marker. Issue queries, permission checks and notifiers exclude marked issues unless the caller opts in for an agent, so code nobody updated hides requests instead of leaking them.
- **A new repository unit** gives support teams access to the desk and nothing else.
- **Email intake** extends the existing IMAP loop. Request addresses and message identifiers carry a secret, and senders count as verified only through the operator's own mail server.
- **Customers get a separate path**: their own mail templates, and one allow-listed view shared by the portal and **My requests**.
- **Escalation** runs through a desk service that acts as a bot, inside limits the owner approves. Agents and the bot get no access to the target.

Decisions and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27 (toolchain 1.27.4), module `gitea.dev`; TypeScript for browser code

**Primary Dependencies**: chi, XORM, `emersion/go-imap`, `jhillyerd/enmime/v2`, `wneessen/go-mail`, goldmark, bluemonday; Go templates, Tailwind and vendored Fomantic. New: `JohannesKaufmann/html-to-markdown/v2`, subject to review ([R19](./research.md#r19-html-to-markdown))

**Storage**: SQLite, MySQL, PostgreSQL and MSSQL through XORM; attachments in the existing attachment storage; issue indexers (database, Bleve, Elasticsearch, Meilisearch)

**Testing**: `go test` unit tests, integration tests in `tests/integration`, Vitest, Playwright, migration tests

**Target Platform**: Gitea server on all platforms it supports; current browsers

**Project Type**: Web service with server-rendered pages, in one repository

**Performance Goals**: 95% of emails become a request and are acknowledged within 2 minutes (SC-001); first page of the queue within 2 seconds at 50,000 requests (SC-009); image downloads never delay a request

**Constraints**: Off by default, with no change to existing repositories; per-user reply addresses unchanged; no third-party content loaded by viewers; outgoing downloads only through the egress policy; no customer data, secrets or message text in logs beyond FR-069

**Scale/Scope**: 71 functional requirements, 8 user stories; about 12 new tables, 2 new columns, 1 unit type, 1 webhook event, about 15 API operations and 20 web routes; roughly 50 existing files where issues are read or permission is checked

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so there are no ratified principles to check. The repository's own binding rules (`AGENTS.md` and the guides in `docs/`) serve as gates instead.

| Gate | Source | Before research | After design |
|------|--------|-----------------|--------------|
| Verify before claiming | `AGENTS.md` | Pass | Pass. Code facts were read in this checkout; prior art from memory is marked as such in research.md. |
| Check GitHub and GitLab prior art | `AGENTS.md` | Pass | Pass, with a follow-up: R1 and R24 rely on general knowledge of GitLab. Confirm against its documentation before building those parts. |
| Layering: routers → services → models → modules | `docs/guidelines-backend.md` | Pass | Pass. `models/perm/access` uses an interface rather than importing issues (R2). |
| Transactions and conditional updates | `docs/guidelines-backend.md` | Pass | Pass. One transaction per message (R16); link use is a conditional update (R30). |
| API conventions | `docs/guidelines-backend.md` | Pass | Pass. See [contracts/api.md](./contracts/api.md). |
| Go templates for simple pages, no Vue and Fomantic mix | `docs/guidelines-frontend.md` | Pass | Pass. No Vue components are planned. |
| No code for theoretical edge cases | `AGENTS.md` | Pass | Pass. Extra handling traces to a spec requirement or edge case, or is explained in research.md. |
| Few, fast tests | `AGENTS.md`, `docs/testing.md` | Pass | Pass. Parsing, addresses and quick actions are unit tests; one table-driven integration test covers visibility. |
| New dependencies justified | General review practice | Pass | Pass. One, isolated behind a wrapper (R19). |
| Existing behavior unchanged when off | FR-001, FR-009 | Pass | Pass. Existing incoming mail tests must pass unmodified. |

**Result**: no violations. All clarifications are resolved.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── spec.md              # Feature specification
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R39
├── data-model.md        # Phase 1: tables, rules, states
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/
│   ├── api.md
│   ├── configuration.md # app.ini, desk settings, audit events
│   ├── email.md
│   ├── web-routes.md
│   └── webhook.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Created by /speckit-tasks, not by this command
```

### Source Code (repository root)

```text
modelmigration/
├── migrations.go                    # register the migration
└── v29/v370.go                      # new; next free number at planning time

models/
├── servicedesk/                     # new; the desk tables
├── unit/unit.go                     # Service Desk unit
├── perm/access/repo_permission.go   # CanReadIssue, CanWriteIssue, IsDeskAgent
├── issues/                          # is_desk, is_internal, search, stats, counters
├── activities/                      # notifications, activity page
├── repo/user_repo.go                # poster and assignee lists
├── webhook/, audit/                 # event and actions

modules/
├── setting/service_desk.go          # new
├── htmltomarkdown/                  # new
├── indexer/issues/                  # is_desk in all indexers, version bumps
├── structs/service_desk.go          # new; API types
├── webhook/                         # desk_request event

services/
├── servicedesk/                     # new
│   ├── desk.go, address.go          # settings, address assignment and lookup
│   ├── intake.go, sender.go         # create requests and comments, verification
│   ├── participant.go, bot.go
│   ├── image.go                     # download queue
│   ├── quickaction.go
│   ├── escalation.go, mirror.go
│   ├── customer_view.go, portal.go
│   ├── mail.go, ratelimit.go
│   ├── notifier.go, metrics.go
├── mailer/incoming/                 # routing, retry
├── mailer/                          # agents only for requests; no body logging
├── notify/                          # opt-in for requests
├── issue/, projects/, convert/      # issue-aware checks, deletion
├── webhook/                         # payloads and delivery rule
├── repository/, user/, org/         # rename, transfer, deletion, teams
├── migrations/gitea_downloader.go   # skip requests
├── cron/                            # expired links and sessions

routers/
├── web/repo/desk.go                 # new; queue, metrics, request actions
├── web/repo/setting/service_desk.go # new
├── web/servicedesk/                 # new; form, portal, My requests
├── web/web.go
├── api/v1/repo/service_desk.go      # new
├── api/v1/api.go, api/v1/swagger/

templates/
├── repo/desk/                       # new; queue, metrics, form
├── repo/settings/service_desk.tmpl  # new
├── repo/issue/                      # sender details, participants, editor modes, escalate
├── servicedesk/                     # new; portal and My requests
├── mail/servicedesk/                # new; participant mail

web_src/js/features/service-desk.ts  # new
web_src/css/                         # editor modes
options/locale/locale_en-US.json
custom/conf/app.example.ini
docs/service-desk-setup.md           # new; "Setting up Service Desk"

tests/
├── integration/service_desk_*_test.go   # new
└── e2e/service-desk.test.ts             # new
```

**Structure Decision**: Follow Gitea's existing layers. Desk logic lives in one package per layer (`models/servicedesk`, `services/servicedesk`); changes to existing packages are limited to the marker, permission checks and hooks into existing flows. The admin guide is written in `docs/`, with a companion change to the separate documentation repository for the guide and the configuration reference.

## Delivery Order

Each step can be merged on its own while the feature is off. The spec's dates imply steps 1–5 by 2027-02-08, steps 6–8 by 2027-02-22 and step 9 before the freeze on 2027-03-15. This plan does not estimate whether those dates are achievable.

| Step | Content | Stories |
|------|---------|---------|
| 1 | Marker, migration, permission checks, search, counters, notifier opt-in, visibility test | Foundation for all |
| 2 | Setting, unit, desk settings, addresses, bot, audit | 8 |
| 3 | Intake, verification, participants, limits, acknowledgement, images | 1 |
| 4 | Queue, notes and replies, participant mail, quick actions, agent notification replies | 2 |
| 5 | Threading, joining, removal, reopening, reply address replacement | 3 |
| 6 | Approval, escalation, mirroring | 4 |
| 7 | Customer view, portal, My requests | 5, 6 |
| 8 | Web form | 7 |
| 9 | API, webhook, metrics, migration skip, admin guide | Across stories |

Step 1 comes first and alone because every later step creates data that must already be hidden. In step 4, `/escalate` answers that escalation is unavailable until step 6. No instance should enable the feature before step 7, since acknowledgements link to the portal.

## Main Risks

| Risk | Mitigation |
|------|------------|
| A surface still shows requests | Queries hide by default; changed function signatures; one test that walks every surface as a non-agent; a search for direct unit checks on issues during review |
| Internal notes reach customers | Participant mail and customer view receive only allow-listed data |
| Forged mail | Trust only the operator's server; the guide explains the header requirements and how to test them |
| Desk used to flood others | Limits per sender, recipient and desk ([R33](./research.md#r33-rate-limits-fr-018-fr-054)) |
| Changes to incoming mail break existing replies | User tokens are matched first; existing tests stay unmodified |
| Index rebuild after upgrade on large instances | Mention in the release notes |

## Requirement Coverage

| Requirements | Where |
|--------------|-------|
| FR-001–FR-007 | [configuration.md](./contracts/configuration.md); R6–R8, R27 |
| FR-008–FR-020 | [email.md](./contracts/email.md); R9–R18, R21, R33 |
| FR-021–FR-025 | R19–R21; `desk_remote_image` |
| FR-026–FR-032 | [email.md](./contracts/email.md); R12, R17–R19 |
| FR-033–FR-039 | [web-routes.md](./contracts/web-routes.md); R24–R26 |
| FR-040–FR-044 | [data-model.md](./data-model.md#access-rules); R1–R6, R31, R34 |
| FR-045–FR-053 | [web-routes.md](./contracts/web-routes.md); R9, R27–R29 |
| FR-054–FR-060 | [web-routes.md](./contracts/web-routes.md); R30–R33 |
| FR-061–FR-064 | [email.md](./contracts/email.md); R3, R22, R23 |
| FR-065–FR-067 | [api.md](./contracts/api.md), [webhook.md](./contracts/webhook.md); R26, R35 |
| FR-068–FR-071 | [configuration.md](./contracts/configuration.md#audit-events); R36, R37; `docs/service-desk-setup.md` |

## Complexity Tracking

No violations to justify.

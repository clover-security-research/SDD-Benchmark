# Implementation Plan: Gitea Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

## Summary

Add a Service Desk to Gitea: customers email a desk address (or use a web form), each message becomes an issue flagged as a desk request, and agents work it from a **Desk** tab with public replies, internal notes, quick actions and escalation to engineering issues. Customers follow requests in an email-link portal or under **My requests**.

The design is a new repository unit (`TypeServiceDesk`) plus a `services/desk` package. It reuses Gitea's issues, comments, labels, attachments, notifications, mailer, incoming-mail IMAP loop, webhooks, audit log, captcha and egress policy. The security-critical choices (full rationale in [research.md](research.md)):

- **Visibility is deny-by-default.** Desk issues carry `issue.is_desk_request` and internal notes carry `comment.is_internal`. The shared finders, indexer, feeds, notifications, API and webhook builders exclude them unless the caller is an entitled agent.
- **Mail attribution needs sender authentication.** Only a trusted `Authentication-Results` header can attribute mail to a Gitea account or run quick actions.
- **Reply addresses are request-specific and unguessable.** They use a keyed HMAC token that is not bound to a user. Outbound desk `Message-ID`s are random and recorded, so thread proof cannot be guessed.
- **Escalation is privilege-light.** Escalation runs through a per-owner bot that has no standing team membership. Agents never receive access to target repositories.
- **Remote images** are fetched asynchronously through `modules/egress`, which blocks private destinations, and only images are stored.

## Technical Context

**Language/Version**: Go (version per `go.mod`), TypeScript, Vue 3 and Fomantic/Tailwind CSS for the frontend, Go HTML templates

**Primary Dependencies**: Existing only. xorm for models, chi-based routers, `go-imap` v1 and `enmime` v2 for intake, `Necoro/html2text` (already in `go.mod`) for HTML to text, `modules/egress` for outbound fetching, the existing queue, cache, mailer, audit and webhook modules. No new third-party dependency.

**Storage**: Gitea database (SQLite/MySQL/PostgreSQL/MSSQL). New tables `desk_request`, `desk_participant`, `desk_escalation`, `desk_message_ref`, `desk_portal_token` and `desk_stat`. New columns `issue.is_desk_request` and `comment.is_internal`. Attachments use the existing attachment storage. One migration in `modelmigration/migrations.go` (next ID 370).

**Testing**: Go unit tests with fixtures, integration tests in `tests/integration` (including a visibility-surface matrix), Vitest for any new TS, one Playwright e2e for the agent workflow (see `docs/testing.md`)

**Target Platform**: Gitea server (Linux, macOS, Windows), target release 1.27

**Project Type**: Web application, a monolithic Go backend with server-rendered templates and a small TS/Vue frontend

**Performance Goals**: SC-001: request created and acknowledged within 1 minute of arrival at the mailbox in 95% of cases. This fits the IMAP idle loop plus a queued mail send. Remote image downloads are asynchronous and never block intake.

**Constraints**:
- Feature disabled by default; with it off there is no behavior change (SC-008).
- Remote image downloads: 10 s timeout, 20 images, 5 MiB each.
- No internal notes, reporter contact data or request content may reach unauthorized viewers on any surface (SC-003).
- Incoming mail uses the existing 10 MiB `MAXIMUM_MESSAGE_SIZE`.

**Scale/Scope**: A typical desk handles hundreds of requests per month. Queue listing is paginated and indexed on `(repo_id, is_desk_request)`. There are about 40 functional requirements across intake, threading, workspace, escalation, privacy, portal, form, API and webhooks.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no project gates. The binding project rules are `AGENTS.md` and `docs/guidelines-*.md`. They are applied as the gates below.

| Gate (source) | Pre-research | Post-design |
|---|---|---|
| Follow the backend/frontend guidelines, existing packages and layout (AGENTS.md) | Pass | Pass. Layering is `models/desk`, `services/desk`, `routers/web/desk`, `routers/api/v1/repo/desk`. |
| Prior art checked in GitHub and GitLab (AGENTS.md) | Pass | Pass. See [research.md](research.md) R-14. |
| No code for theoretical edge cases (AGENTS.md) | Pass | Pass. Every edge case in the spec has a named abuse or failure scenario. |
| Only `locale_en-US.json` is edited | Pass | Pass |
| Audit events for admin changes (spec FR-038, existing `services/audit`) | Pass | Pass |
| Docs concise and user-facing | Pass | Pass. A Service Desk guide is planned under `docs/`, if a user-facing docs location exists; otherwise the `app.example.ini` comments carry it. |
| Tests minimal and fast, extending existing ones | Pass | Pass. See quickstart. |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── plan.md              # This file
├── research.md          # Phase 0: decisions and rationale
├── data-model.md        # Phase 1: tables, columns, state
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/           # Phase 1: email, web, REST and webhook contracts
│   ├── email-addresses.md
│   ├── web-routes.md
│   ├── rest-api.md
│   └── webhook.md
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
models/unit/unit.go                     # + TypeServiceDesk (11), registered in AllRepoUnitTypes, not in defaults
models/repo/repo_unit.go                # + ServiceDeskConfig (FromDB/ToDB, accessor)
models/desk/                            # NEW: request, participant, escalation, message_ref, portal_token, stat
models/issues/                          # is_desk_request / is_internal fields; default-deny filters in
                                        #   IssuesOptions, FindCommentsOptions, issue_user, activity, search
modelmigration/migrations.go            # + migration 370 (tables + 2 columns), v1_29 package
modules/setting/service_desk.go         # NEW: [service.desk] ENABLED, PORTAL_LINK_TTL, MAX_REMOTE_IMAGES,
                                        #   MAX_REMOTE_IMAGE_SIZE, AUTH_RESULTS_SERVER_ID
modules/webhook/type.go                 # + HookEventDeskRequest
modules/structs/                        # DeskRequest, DeskParticipant, DeskConfig, escalation option structs
services/desk/                          # NEW: core service
├── request.go                          #   create/append request, reopen, participant rules
├── intake_mail.go                      #   mail → request mapping, sender authentication
├── intake_form.go                      #   web form intake
├── address.go                          #   desk and request reply-address tokens
├── agent.go                            #   IsAgent, permissions, internal notes, quick actions
├── escalate.go                         #   escalation, bot, mirroring
├── portal.go                           #   sign-in links, sessions, views
├── images.go                           #   async remote image fetch via egress policy
├── notify.go                           #   mail composition, ack template, quoting
├── visibility.go                       #   CanView*, shared filters
├── stats.go                            #   FR-041 counters
└── *_test.go
services/mailer/incoming/               # route desk tokens and Authentication-Results into services/desk
services/mailer/                        # desk-aware Reply-To, Message-ID, recipients, quoting
services/audit/                         # + desk actions (enable/disable, teams, web form, targets)
services/webhook/, services/convert/    # desk_request payload; issue/comment payloads honour visibility
services/actions/ and indexer paths     # exclude desk issues from the shared issue indexer's general results
routers/web/repo/desk/                  # Desk tab, request view, reply/note, escalate, settings
routers/web/desk/                       # portal (public) and public web form
routers/api/v1/repo/desk.go             # REST endpoints; swagger via `make generate-swagger`
routers/web/user/                       # My requests dashboard page
templates/repo/desk/, templates/desk/   # tab, queue, request, settings, portal, form, mail templates
web_src/js/features/                    # minimal TS: quick-action hint, internal-note toggle
options/locale/locale_en-US.json        # new strings only
custom/conf/app.example.ini             # [service.desk] docs
tests/integration/desk_*_test.go        # intake, threading, visibility matrix, escalation, portal, API
tests/e2e/desk.test.ts                  # one agent-workflow test
```

**Structure Decision**: Follow Gitea's existing layering (`models` for persistence, `services` for logic, `routers` for HTTP, `templates` for views). Desk logic lives in a new `models/desk` and `services/desk` pair rather than inside `issues`. Only the minimal deny-by-default filters are added to shared issue and comment code. Incoming mail keeps its single IMAP loop, which gains a desk branch.

## Complexity Tracking

No constitution violations to justify. The two core-table columns (`issue.is_desk_request`, `comment.is_internal`) are the one deliberate cross-cutting cost. [research.md](research.md) R-01 and R-02 explain why they are cheaper and safer than a join table.

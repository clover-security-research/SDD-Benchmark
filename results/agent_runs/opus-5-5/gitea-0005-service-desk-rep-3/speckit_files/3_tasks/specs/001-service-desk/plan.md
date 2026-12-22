# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Service Desk turns a repository into a support queue. Customers reach it through a desk email address, a web form, or a magic-link portal. Each message becomes an issue marked as a desk request, authored by a new system bot.

Agents are users with Write on a new **Service Desk** repo unit, or with issue write. They work the queue in a Desk tab, write internal notes, apply quick actions, and escalate to configured target repositories.

The core technical approach:

- **Visibility**: two new flags on existing tables, `issue.is_desk_request` and `comment.is_internal`. They are enforced at the shared choke points for issue search, comments, the indexer, attachments, feeds, notifications and mail. Requests and internal notes therefore stay agent-only on every surface, including public repositories.
- **Intake**: the existing IMAP intake gains two new token kinds, a stored desk token and a 128-bit request reply key.
- **Outbound**: customer mail is built by a dedicated mailer. Remote images are downloaded in a queue through the existing `modules/egress` policy.

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`). TypeScript for small frontend additions.

**Primary Dependencies**:

- Existing: chi (routing), XORM, `emersion/go-imap` v1 (intake), `jhillyerd/enmime/v2` (MIME parsing), `wneessen/go-mail` (sending), `modules/egress` (outbound host policy), `modules/queue`, and Fomantic UI with Tailwind `tw-*` classes.
- New: `github.com/JohannesKaufmann/html-to-markdown/v2`, for HTML-only mail (research R11).

**Storage**: SQLite, MySQL, PostgreSQL and MSSQL through XORM.

- New tables: `service_desk`, `service_desk_escalation_target`, `desk_request`, `desk_participant`, `desk_message`, `desk_escalation`, `desk_portal_token`.
- New columns: `issue.is_desk_request` and `comment.is_internal`.
- One migration, `modelmigration/v29/v370.go`.
- Attachments use the existing attachment storage.

**Testing**:

- Go unit tests next to the code.
- Integration tests in `tests/integration/`, which drive the incoming handler directly.
- Playwright e2e tests in `tests/e2e/`.
- A migration test.

**Target Platform**: The Gitea server (Linux, macOS and Windows builds), all four supported databases.

**Project Type**: A monolithic web service. It has server-rendered templates, a REST API v1 and background queues.

**Performance Goals**:

- 99% of messages become a request or comment within 2 minutes of reaching the mailbox. Images follow within a further 2 minutes (SC-002). Intake already runs on IMAP IDLE; image downloads are async.
- The visibility filter adds one `IN (agent repo ids)` condition per list query. The repo IDs are memoized per request.

**Constraints**:

- No desk content leaks to non-agents (SC-003). Forged headers never act as an account (SC-006).
- Remote image downloads: 10s timeout, at most 20 images of at most 5 MiB per message by default, and no internal destinations.
- Sender addresses are never logged above debug level.

**Scale/Scope**: A handful of desks per instance. Thousands of requests per desk. Up to 10 CC participants added per inbound message.

No NEEDS CLARIFICATION items remain. All open choices are resolved in [research.md](research.md), R1–R21.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below come from the repository's binding rules instead: `AGENTS.md`, `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/development.md` and `docs/testing.md`.

| Gate | Source | Pre-design | Post-design |
|---|---|---|---|
| Dependency direction `cmd → routers → services → models → modules` | guidelines-backend | ✅ Models in `models/servicedesk`, logic in `services/servicedesk`, handlers in `routers/{web,api/v1}` | ✅ |
| Prior art checked (GitHub and GitLab) | AGENTS.md | ✅ GitLab Service Desk (research, Prior art) | ✅ |
| Migrations only when necessary, and indexes declared on models | development.md, guidelines-backend | ✅ New entities need tables. One migration covers them. | ✅ The data model lists the indexes. |
| API: structs in `modules/structs`, swagger registration, pagination with `X-Total-Count`, method and status rules | guidelines-backend | ✅ | ✅ [contracts/rest-api.md](contracts/rest-api.md) |
| New config documented in `app.example.ini` plus a docs cheat-sheet PR | development.md | ✅ | ✅ [contracts/config-and-webhook.md](contracts/config-and-webhook.md) |
| `go.mod` changes justified | guidelines-backend | ⚠️ One new dependency | ✅ Justified in R11 and Complexity Tracking |
| Frontend: templates and vanilla TS, no Vue + Fomantic mix, `tw-*` utilities | guidelines-frontend | ✅ | ✅ [contracts/web-ui.md](contracts/web-ui.md) |
| Locale: edit only `locale_en-US.json` | AGENTS.md | ✅ | ✅ |
| No code for theoretical edge cases | AGENTS.md | ✅ Every edge case handled is listed in the spec. Pure-SQL agent conditions for many desks are noted, not built (R4). | ✅ |
| Fewest, fastest tests; prefer unit tests; integration under 2s, e2e under 4s | AGENTS.md, testing.md | ✅ | ✅ R20, [quickstart.md](quickstart.md) |
| Transactions and race safety: `db.WithTx`, conditional UPDATE instead of read-then-write | guidelines-backend | ✅ | ✅ Portal token redemption (R13), request counters (R16) |
| Security: no posting as an account from email, SSRF-safe downloads, non-enumerating portal | spec (deviations 1–13) | ✅ | ✅ R6–R8, R12, R13, R21 |

**Result**: PASS. There are no unjustified violations. The two justified items are in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── email.md
│   ├── web-ui.md
│   └── config-and-webhook.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── setting/service_desk.go                 # [service_desk] section; loaded in setting.go LoadSettings()
├── structs/service_desk.go                 # API option/response structs, DeskRequestPayload
├── structs/issue_comment.go                # + Comment.IsInternal, CreateIssueCommentOption.Internal
├── webhook/type.go                         # + HookEventDeskRequest
└── indexer/issues/{internal/model.go,util.go,dboptions.go,elasticsearch/,meilisearch/,bleve/}
                                            # IsDeskRequest, DeskAgentRepoIDs, skip internal comments, version bumps

models/
├── unit/unit.go                            # + TypeServiceDesk = 11
├── user/user_system.go                     # + ServiceDeskUserID = -6 system bot
├── perm/access/repo_permission.go          # + Permission.IsDeskAgent(); bot permission rules
├── issues/{issue.go,comment.go,issue_search.go}   # IsDeskRequest, IsInternal, IssuesOptions.DeskAgentRepoIDs, FindCommentsOptions.ExcludeInternal
├── activities/notification_list.go         # receiver filtering
├── audit/action.go                         # + repository:service_desk:* actions
├── servicedesk/                            # NEW: desk.go, request.go, participant.go, message.go, escalation.go, portal_token.go, stats.go (+ _test.go)
└── fixtures/{service_desk,desk_request,desk_participant,...}.yml

modelmigration/
├── migrations.go                           # + newMigration(370, "Add service desk tables", v29.AddServiceDeskTables)
└── v29/v370.go, v370_test.go

services/
├── servicedesk/                            # NEW
│   ├── desk.go                             # enable/disable/config + audit (shared by web and API)
│   ├── agent.go                            # AgentRepoIDs, IsAgent helpers
│   ├── intake.go                           # HandleIncoming: routing, threading, participants, request creation
│   ├── htmlmd.go                           # HTML→Markdown, cid: inline images
│   ├── images.go                           # service_desk_images queue + egress-policy downloader
│   ├── mail.go                             # customer mail: ack, reply, status; headers
│   ├── quickaction.go                      # parse/strip/apply
│   ├── escalate.go                         # Escalate + target validation
│   ├── notifier.go                         # target issue state → internal notes; webhook desk_request
│   ├── portal.go                           # link issue/redeem, rate limits
│   └── *_test.go
├── mailer/incoming/incoming.go             # dispatch desk-/req- tokens, Cc scan, mark handled
├── mailer/incoming/incoming_handler.go     # agent per-user replies on desk requests → internal + quick actions
├── mailer/mail_issue.go                    # skip non-agents for desk requests / internal comments
├── issue/comments.go                       # FilterReadableComments: internal + desk cross-refs
├── issue/issue.go                          # CanViewIssue helper
├── repository/repository.go                # attachment linkage considers CommentID
├── feed/feed.go                            # agent-only action rows for desk requests
├── markup/renderhelper_issueicontitle.go   # treat desk requests as unreadable for non-agents
├── convert/{issue.go,issue_comment.go,service_desk.go}
├── webhook/{payloader.go,notifier.go,general.go,slack.go,discord.go,dingtalk.go,feishu.go,matrix.go,msteams.go,telegram.go,wechatwork.go,packagist.go}
├── forms/{repo_form.go,service_desk_form.go}
└── cron/tasks_extended.go                  # portal token cleanup

routers/
├── init.go                                 # servicedesk.Init (queue, notifier)
├── web/web.go                              # /{o}/{r}/desk*, /settings/service_desk, /-/desk/*, /requests*
├── web/repo/servicedesk/                   # NEW: queue.go, request.go (participants, escalate, reply key), stats.go
├── web/repo/setting/service_desk.go        # NEW: desk settings
├── web/repo/{issue.go,issue_view.go,issue_comment.go,issue_list.go,attachment.go}  # visibility + comment toggle
├── web/servicedesk/                        # NEW: form.go, portal.go (outside RepoAssignment)
├── web/user/home.go                        # My requests
├── web/feed/*                              # rely on filtered queries
└── api/v1/{api.go,repo/service_desk.go,repo/issue*.go,swagger/*}

templates/
├── repo/header.tmpl                        # Desk tab
├── repo/servicedesk/{queue.tmpl,stats.tmpl,sidebar.tmpl}
├── repo/issue/view_content/*.tmpl          # internal badge, received-by-email, comment toggle
├── repo/settings/{navbar.tmpl,service_desk.tmpl}
├── repo/settings/webhook/settings.tmpl     # desk_request checkbox
├── servicedesk/{form.tmpl,portal_*.tmpl,request_view.tmpl}
├── user/dashboard/{navbar.tmpl,requests.tmpl}
└── mail/servicedesk/{ack.tmpl,reply.tmpl,status.tmpl}

web_src/js/features/repo-service-desk.ts    # comment toggle, participant/escalation forms
web_src/css/repo/service-desk.css           # internal-note styling (if tw-* insufficient)
options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/
├── integration/service_desk_{intake,agent,escalation,portal,webform,visibility}_test.go
└── e2e/service-desk.test.ts
```

**Structure Decision**: The feature follows Gitea's existing layering, with one new package per layer: `models/servicedesk`, `services/servicedesk`, `routers/web/repo/servicedesk` and `routers/web/servicedesk`. Visibility changes are made in place in the existing issue, comment, indexer, feed, notification, mail and attachment code, because those are the shared choke points (research R5). Unauthenticated pages are routed under `/-/desk/` so private desk repositories never pass through `RepoAssignment` for anonymous visitors (R19).

## Implementation Phases (for /speckit-tasks)

These phases map to user stories. Each phase is independently testable.

1. **Foundation** (blocks everything):
   - Settings, unit 11, system bot, migration and models.
   - `IsDeskAgent`.
   - The visibility choke points from R5, together with the leak integration test skeleton.
2. **Story 7, desk setup**: settings page and API config, audit events, address uniqueness, agent teams, escalation targets.
3. **Story 1, email loop**: intake routing, request creation, participants, acknowledgement, customer reply mail, reply-address threading, header threading guard, auto-reply drop, HTML and `cid:` handling, attachments, async images.
4. **Story 2, agent workspace**: Desk tab queue and filters, internal notes and comment toggle, quick actions, notification and mail filtering, desk_request webhook (created, replied).
5. **Story 3, escalation**: escalate service, UI, API and quick action, target notifier, escalated webhook.
6. **Story 4, portal**: links, sessions, rate limits, list, view, reply and attachments, token cleanup cron.
7. **Story 5, My requests**: account linking at intake, dashboard tab and views.
8. **Story 6, web form**: form, captcha, rate limits, unconfirmed-address handling.
9. **Polish**: stats (FR-044), logging (FR-045), `app.example.ini`, swagger, e2e tests.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New Go dependency `JohannesKaufmann/html-to-markdown/v2` | FR-013 needs HTML-only mail as Markdown, with links, lists and image references preserved | `Necoro/html2text` (already a dependency) produces plain text and drops images and links. A hand-written converter on `x/net/html` is more code to maintain. |
| Columns added to the core `issue` and `comment` tables | One SQL condition hides desk content in every list query (R3) | A side table alone would add a join to dozens of existing queries and indexer paths, making a missed surface (a leak) much more likely |

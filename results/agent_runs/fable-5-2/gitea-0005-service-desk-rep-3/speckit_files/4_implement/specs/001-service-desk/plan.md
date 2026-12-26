# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Service Desk lets a repository take requests from people without accounts by email and web form, lets agents answer from Gitea, shows customers their requests in a portal, and escalates requests to engineering repositories.

Technical approach, decided in [research.md](research.md):

- A desk is a new **repository unit** `TypeServiceDesk`; its settings are the unit's config, team permissions on it define agents, and `[service_desk] ENABLED` switches it instance-wide.
- A request **is an issue** flagged `is_desk_request`. Visibility is enforced default-deny in three places: list queries and the issue indexer exclude requests unless a caller opts in after an agent check; a per-issue permission projection plus one route middleware gates every single-issue route; requests produce no feed rows and do not count in public counters.
- An internal note is a new **comment type** that the generic comment events never carry.
- Email intake extends the existing IMAP poller with two new address forms (`desk=…`, `req=…`) that cannot collide with existing reply tokens; threading uses a per-request random token.
- Senders are attributed to accounts only on the receiving mail server's `dmarc=pass`; otherwise content is authored by a virtual system user that holds no permissions.
- Remote images are fetched directly through a public-addresses-only egress policy and kept only if they decode as images.
- Portal and My requests share one handler set keyed by "the addresses this viewer has proven".

## Technical Context

**Language/Version**: Go 1.27 (backend, `go.mod`); TypeScript with Vue 3 and Tailwind utilities (frontend); Go HTML templates

**Primary Dependencies**: chi v5 (routing), XORM (database), `jhillyerd/enmime` and `emersion/go-imap` (incoming mail, already used), `golang.org/x/net/html` and `golang.org/x/image` (already present), `modules/egress` (outbound policy), `modules/cache`, `modules/queue`. **No new Go or npm dependencies.**

**Storage**: Existing relational database through XORM (SQLite, PostgreSQL, MySQL, MSSQL). One migration in `modelmigration/v1_27`: one column on `issue`, five new tables ([data-model.md](data-model.md)). Attachments and stored images use the existing attachment storage. Issue indexer documents gain one field (bleve, Elasticsearch, Meilisearch, DB backends; index versions bumped).

**Testing**: Go unit tests beside the code (`go test -run '^TestName$' ./path/`), integration tests in `tests/integration` (`make test-integration#TestName`), Vitest for TS, Playwright e2e in `tests/e2e`, migration test for the new migration

**Target Platform**: Gitea server (Linux, macOS, Windows), release 1.27

**Project Type**: Web service — monolithic Go backend with server-rendered templates and a TS/Vue frontend, in the existing repository layout

**Performance Goals**: Acknowledgement queued as soon as the existing poller sees the message (it waits on IMAP IDLE and re-checks one second after each update; SC-001 allows 2 minutes) and synchronously with web form submission (SC-001: 1 minute). Queue and portal lists answer with the same cost as the Issues list (indexed `is_desk_request`, `desk_participant.email`). Integration tests under 2 s, e2e under 4 s each (`AGENTS.md`).

**Constraints**: Requests and notes must be unobservable to non-agents on every surface (SC-003, SC-004); no fetch of non-public addresses and no proxy use for images (SC-008); forged senders gain nothing (SC-007); existing reply-by-email and unsubscribe unchanged (SC-012); image defaults 20 per message, 5 MB and 10 s each; portal link lifetime 7 days.

**Scale/Scope**: 51 functional requirements across 9 user stories. Touches models, migrations, settings, the mail pipeline, permission checks, issue listing and indexing, notifiers, web and API routers, templates and locale. Estimated at about 60 files changed and 40 added, from the source tree below.

No item remains NEEDS CLARIFICATION; all were resolved in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it names no principles, so it defines no gates and nothing can violate it. This is recorded rather than treated as a pass by omission; `/speckit-constitution` has not been run for this project.

The rules that do bind this work are the repository's `AGENTS.md` and `docs/` guides. They are used as the gates:

| Gate (source) | Pre-research | Post-design |
|---|---|---|
| Follow package layout and dependency direction `cmd → routers → services → models → modules` (`docs/guidelines-backend.md`) | Pass | Pass — per-issue permission lives in `models/perm/access` so models and services can both use it; `services/desk` depends on `services/issue`, never the reverse (quick actions and note creation are called from routers) |
| Avoid migrations unless the alternative is a workaround (`docs/development.md`) | Justified | Justified — new persistent entities; desk settings reuse `repo_unit.config` instead of a table; linked accounts are derived, not stored |
| `go.mod` changes only when needed (`docs/guidelines-backend.md`) | Pass | Pass — none |
| API modelled on GitHub where it has an equivalent; structs in `modules/structs`, swagger regenerated | Pass | Pass — GitHub has no equivalent, so new routes are allowed; method/status conventions followed in [contracts/rest-api.md](contracts/rest-api.md) |
| New config options also in `app.example.ini` and the cheat sheet | Pass | Pass — [contracts/configuration.md](contracts/configuration.md); companion docs PR noted |
| Check prior art in GitHub and GitLab before designing | Pass | Pass — research §0 |
| Only realistic edge cases; fewest, fastest tests | Pass | Pass — test approach in research §16; one table-driven visibility test instead of per-surface tests |
| Only `locale_en-US.json` edited; `tw-*` utilities; `make fmt` / lint targets | Pass | Pass — carried into tasks |

**Result**: no gate fails; Complexity Tracking lists the two places where the design is heavier than the simplest option.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── configuration.md
│   ├── email.md
│   ├── rest-api.md
│   ├── web-routes.md
│   └── webhook-events.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── setting/service_desk.go            # new: [service_desk] section; disables the unit when off
├── egress/policies.go                 # + NewServiceDeskImagePolicy
├── egress/policy/policy.go            # + WithPublicOnly option
├── structs/desk.go                    # new: API and webhook structs
├── structs/issue.go                   # + is_desk_request
├── webhook/type.go                    # + HookEventDesk
└── indexer/issues/                    # + is_desk_request in document, SearchOptions, all backends

models/
├── unit/unit.go                       # + TypeServiceDesk
├── repo/repo_unit.go                  # + ServiceDeskConfig
├── user/user_system.go, user.go       # + gitea-service-desk system user, reserved name
├── perm/access/repo_permission.go     # + IsDeskAgent, ForIssue (per-issue projection)
├── issues/issue.go, issue_search.go, issue_stats.go, issue_update.go,
│   comment.go, milestone.go, label.go, issue_xref.go
│                                      # + IsDeskRequest, list defaults, CommentTypeDeskNote, counters
├── activities/repo_activity.go, notification_list.go
├── repostats/repo.go
├── audit/action.go                    # + desk audit actions
└── desk/                              # new: request, participant, message, escalation, portal_token

modelmigration/v1_27/                  # new migration + test

services/
├── desk/                              # new
│   ├── desk.go                        #   enable/disable, settings, agent teams, figures
│   ├── address.go                     #   desk / reply address grammar, message references
│   ├── intake.go                      #   create request or append message (email, form, portal)
│   ├── sender.go                      #   Authentication-Results evaluation
│   ├── content.go, html2md.go         #   body selection, HTML → Markdown
│   ├── images.go                      #   download, validate, store, placeholder
│   ├── reply.go, quickaction.go       #   agent public reply, internal note, quick actions
│   ├── participant.go
│   ├── escalation.go
│   ├── portal.go                      #   sign-in links, viewer address set, public conversation
│   ├── ratelimit.go
│   └── notifier.go                    #   customer mail, desk webhook, escalation mirroring, request state
├── mailer/incoming/incoming.go        # route desk= / req= tokens to services/desk
├── mailer/mail_desk.go                # new: customer email composer
├── mailer/mail_issue.go               # recipient check per issue
├── notify/notify.go                   # drop desk notes from generic comment events
├── feed/notifier.go                   # no feed rows for requests
├── audit/                             # desk events; omit request titles
├── webhook/                           # desk event delivery
├── issue/, projects/, markup/, attachment handling, repository/transfer.go, repository/delete.go
├── convert/                           # desk structs, is_desk_request
└── cron/tasks_basic.go                # cleanup_desk_portal_tokens

routers/
├── web/web.go                         # routes; single-issue guard middleware
├── web/repo/desk.go                   # new: queue, participants, escalate
├── web/repo/desk_form.go              # new: public web form
├── web/repo/setting/desk.go           # new: desk settings
├── web/desk/portal.go                 # new: portal / My requests
├── web/repo/issue*.go, attachment.go, activity.go, projects.go, mention.go
├── api/v1/api.go                      # routes; guard middleware
├── api/v1/repo/desk.go                # new
└── api/v1/swagger/                    # register structs

templates/
├── repo/desk/                         # new: queue, form, sidebar, escalate dialog
├── repo/settings/desk.tmpl            # new
├── desk/portal/                       # new
├── mail/desk/                         # new: acknowledgement, reply, state, sign-in
├── repo/header.tmpl                   # Desk tab
├── repo/issue/view_content/           # note styling, reply/note choice, escalation banner
└── user/dashboard/                    # My requests link

web_src/js/features/repo-desk.ts       # new: reply/note choice, escalate dialog
web_src/css/repo/desk.css              # new: internal-note styling
options/locale/locale_en-US.json
custom/conf/app.example.ini
docs/service-desk.md                   # new: "Setting up Service Desk" (FR-051)

tests/
├── integration/desk_*_test.go         # intake, threading, visibility matrix, portal, escalation, API
└── e2e/desk.test.ts                   # reply/note choice
```

**Structure Decision**: The feature is built inside the existing monolith following its layering: persistent types in `models/desk`, all behaviour in a new `services/desk` package, thin handlers in `routers/web` and `routers/api/v1`, and small, default-deny changes at the existing chokepoints (issue list options, issue indexer, permission, notifier fan-out, feed, attachment serving). No new top-level directory, service or dependency.

## Design notes for task generation

Order that keeps every increment shippable and the P1 stories first:

1. **Foundation** — setting, unit, system user, migration and models, `is_desk_request` list defaults and indexer field, `CommentTypeDeskNote` with the notify guard, permission projection and route guards, feed/counter exclusions, attachment check. The visibility test matrix is written here against requests created directly in the database, before any intake exists.
2. **US1** — address grammar, poller routing, intake, attachments, HTML conversion, customer mail (acknowledgement, reply, state), reply threading, reopen.
3. **US2** — note creation and rendering, reply/note choice, quoting from the public conversation, recipient filtering.
4. **US3** — Desk tab and filters, quick actions, team unit permission and desk-only landing.
5. **US4** — join through thread, participant management.
6. **US5** — escalation, mirroring, banner, owner consent.
7. **US6 / US7** — portal, sign-in links, My requests, sender confirmation.
8. **US8** — web form, captcha, rate limits.
9. **US9** — settings page completeness, audit, API, desk webhook, figures, remote images, docs.

Remote images sit late because they are independent and carry the outbound-request risk; until then image references are replaced by the placeholder, which already satisfies "never loads third-party content".

## Open items for human review

None of these blocks implementation; each records a decision taken without a reviewer.

1. The spec's nine departures from the PRD were not confirmed by the PM and engineering lead (research §0).
2. The desk identity is one virtual system user for the instance rather than one account per owner (research §5).
3. Cross-repository issue lists, dependencies and pinning do not cover requests in 1.27, and public counters exclude them (research §3).
4. Instances that reach the internet only through a proxy store no remote images (research §8).
5. Email senders are never confirmed until the operator sets `TRUSTED_AUTHSERV_ID` (research §7).
6. Numeric defaults for the limits left open by the spec (research §9).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two deliberate complexities are recorded for reviewers:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Per-issue permission projection plus a route middleware, in addition to list filtering | Requests share routes, tables and numbering with issues, and agents may hold only the Service Desk unit (G5, FR-020) | Rewriting each unit check by hand (about 150 references to the Issues unit in `routers`, `services` and `models`) fails open wherever one is missed; a separate request UI breaks "requests are issues" (G2) |
| Migration with one column and five tables | Participants, message provenance, escalation links and sign-in links are new persistent facts | Encoding them in issue content or comments would put customer addresses into content, which FR-021 forbids |

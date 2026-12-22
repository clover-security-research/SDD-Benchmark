# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Any repository can enable a desk that turns emails and web-form submissions from people without accounts into **desk requests**. A desk request is an ordinary issue flagged `is_desk_request`, with side tables for participants, public messages, escalations and portal tokens. Agents work requests on the existing issue page with an explicit "Reply to customer" or "Add internal note" choice and quick actions. Customers get mail threaded by an unguessable per-request secret and a magic-link portal. A per-owner desk bot with no standing grants authors unauthenticated messages and escalated issues. Escalation goes only to admin-approved target repositories.

The riskiest part is visibility. Gitea has no per-issue access check today, so the design pairs fail-closed list filters (desk requests are excluded unless a caller explicitly asks for them) with one `CanDoerReadIssue` helper. That helper replaces the unit checks in every single-issue loader. Public-ness of a comment is an allow-list (`service_desk_message`), not a flag. See [research.md](./research.md) for all decisions.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`, toolchain go1.27.4) for the backend. TypeScript 6 with Vue 3.5 (pnpm 12) for the small frontend parts. Go HTML templates.

**Primary Dependencies**: Existing only, with no `go.mod` or `package.json` changes:

- chi routing and XORM;
- `github.com/emersion/go-imap` and `github.com/jhillyerd/enmime/v2` (incoming mail);
- `golang.org/x/net/html` (HTML → markdown);
- `modules/egress/policy` (SSRF guard);
- `modules/queue`, the mailer sender queue, `services/attachment`, `services/audit` and `services/context` captcha.

**Storage**: The SQL databases Gitea supports (SQLite, MySQL, PostgreSQL, MSSQL) through XORM, with migration `v343`. Attachments go to the existing attachment storage.

**Testing**: Go unit tests next to the code; integration tests in `tests/integration` (`TestServiceDesk*`, extending `incoming_email_test.go` patterns); one Playwright e2e `tests/e2e/service-desk.test.ts`; and `make test-migration`.

**Target Platform**: The Gitea server on Linux, macOS and Windows, single binary.

**Project Type**: Web service (server-rendered web app + REST API) inside an existing monorepo.

**Performance Goals**:

- The acknowledgement is sent within 2 min of the next IMAP poll (SC-001). Intake never waits on remote images.
- The request page shows the escalation state on the next view (≤1 min, SC-004).
- The queue lists 50 requests per page from indexed SQL.

**Constraints**:

- Zero leaks of desk content to non-agents on any surface (SC-003).
- No mail appended through guessed addresses or headers, and no From-spoof authority (SC-005).
- Remote images: 20 per message, 5 MB each, 10 s per download, public hosts only, even through a proxy (FR-010).
- No new third-party dependencies.

**Scale/Scope**:

- Design partners handle hundreds of requests per day per desk, on instances with up to roughly 10⁵ issues per repo.
- About 8 new tables/columns, about 15 web routes, 7 API endpoints, 1 webhook event, 4 mail templates and 8 audit actions.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, with no ratified principles. The binding rules are therefore the repository's `AGENTS.md` and its `docs/` guides, which serve as the gates:

| Gate (source) | Pre-research | Post-design |
|---|---|---|
| Dependency direction `cmd → routers → services → models → modules`; plural top-level and singular sub-packages (`guidelines-backend.md`) | Pass | Pass: `models/servicedesk`, `services/servicedesk`, `routers/web/repo/desk.go`, `routers/web/servicedesk/`, `routers/api/v1/repo/desk.go`, `modules/setting/service_desk.go`. `modules/egress` gets an option, not a desk import. |
| Multi-row changes in `db.WithTx`; read-then-write guarded by conditional UPDATE (`guidelines-backend.md`) | Pass | Pass: intake, escalation and the portal token use transactions, and the token is consumed with a conditional UPDATE. |
| Migrations only when needed; indexes declared on models (`development.md`, `guidelines-backend.md`) | Pass | Pass: one migration `v343` for a new feature. Indexes are on the structs. |
| API: structs in `modules/structs`, swagger registered, pagination with `X-Total-Count`, method/status conventions (`guidelines-backend.md`) | Pass | Pass: see [contracts/api.md](./contracts/api.md). |
| New config documented in `app.example.ini` + docs companion PR (`development.md`) | Pass | Pass: 2 options. |
| Templates render data only, struct data, no `"root" $` (`guidelines-backend.md`) | Pass | Pass. |
| Frontend: `tw-*`/`flex-*`, fetch-action, no Vue+Fomantic mix (`guidelines-frontend.md`, `AGENTS.md`) | Pass | Pass: Go templates + small vanilla TS. No new Vue app. |
| Only `locale_en-US.json` edited (`AGENTS.md`) | Pass | Pass. |
| No new deps unless justified (`guidelines-backend.md`) | Pass | Pass: none. |
| No code for theoretical edge cases (`AGENTS.md`) | Pass | Pass: every handled edge case comes from the spec. The proxy DNS-rebinding residual risk is documented, not coded around (R9). |
| Prior art in GitHub and GitLab checked (`AGENTS.md`) | Pass | Pass: research "Prior art". |
| Fewest, fastest tests; unit tests where isolatable (`testing.md`, `AGENTS.md`) | Pass | Pass: [quickstart.md](./quickstart.md). |

No violations, so Complexity Tracking is empty. Recommendation: ratify a constitution with `/speckit-constitution` so later features have explicit gates.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R14
├── data-model.md        # Phase 1: tables, rules, state transitions
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── api.md                  # REST API v1
│   ├── email.md                # addresses, routing, headers, mails
│   ├── web-routes.md           # web UI, portal, web form, quick actions
│   └── webhook-and-config.md   # webhook event, ini options, audit actions
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
modules/
├── setting/service_desk.go            # [service_desk] ENABLED, PORTAL_LINK_LIFETIME
├── structs/service_desk.go            # API + webhook structs; Issue.DeskRequest, Comment.Internal, CreateIssueCommentOption.Public
├── webhook/type.go                    # HookEventServiceDeskRequest
└── egress/{policies.go,policy/}       # NewServiceDeskPolicy, policy.WithDenyNonPublic
models/
├── unit/unit.go                       # TypeServiceDesk (11), UnitServiceDesk
├── issues/{issue.go,issue_search.go,issue_stats.go,issue_xref.go}  # is_desk_request, DeskRequestFilter
├── audit/action.go                    # repository:service_desk:* actions
└── servicedesk/                       # desk, bot, request, participant, message, escalation(+target), portal_token
modelmigration/v1_27/v343.go           # + entry in modelmigration/migrations.go
modules/indexer/issues/util.go         # skip desk requests in code-search indexers
services/
├── servicedesk/                       # enable/settings, bot, intake (mail + form), html→md, images queue, threading,
│                                      # replies/notify mail, quick actions, escalation + mirroring notifier, portal, stats
├── issue/{comments.go,...}            # CanDoerReadIssue helper
├── mailer/incoming/                   # token classification, envelope hand-off to servicedesk
├── mailer/mail_issue.go, uinotification, feed, actions, webhook, convert   # agent-only gating / skip / payload flags
└── markup/renderhelper_issueicontitle.go
routers/
├── web/repo/desk.go                   # queue, participants, escalate
├── web/repo/setting/desk.go           # settings page
├── web/servicedesk/                   # web form, portal, My requests
├── web/repo/{issue*.go,attachment.go} # CanDoerReadIssue in loaders, desk composer
├── web/web.go                         # routes + reqRepoIssuesReaderOrDeskAgent
└── api/v1/repo/desk.go (+ api.go, swagger/)
templates/
├── repo/desk/*.tmpl, repo/settings/desk.tmpl, repo/issue/view_content/* (desk sidebar/composer)
├── servicedesk/{form,portal_*,request}.tmpl, user/dashboard/requests.tmpl
└── mail/desk/{ack,reply,status,portal_login}.tmpl (+ .devtest.yml)
web_src/js/features/repo-desk.ts, web_src/css/repo/desk.css
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/integration/service_desk_*_test.go, tests/e2e/service-desk.test.ts
```

**Structure Decision**: The feature uses Gitea's existing layered monorepo. The new domain code is concentrated in `models/servicedesk` and `services/servicedesk`. Existing packages get only small, targeted hooks: visibility filters, notifier gating, token classification and payload flags. These hooks are the places named in research R3.

### Implementation order (for `/speckit-tasks`)

1. **Foundation**: the setting, unit type, migration v343, models, the `DeskRequestFilter` default exclusion, `CanDoerReadIssue` applied at every R3 loader, and the visibility integration test matrix. Visibility lands before any request can exist.
2. **US8**: desk settings, bot, address key, agent teams and audit.
3. **US1**: mail intake, HTML conversion, attachments, participants and the acknowledgement. Then the images queue and egress policy.
4. **US2**: queue tab, composer, message ledger, reply and status mails, quick actions.
5. **US3**: threading through `req-` addresses and secret Message-IDs, and auto-CC.
6. **US4**: escalation targets, escalation, mirroring and `/escalate`.
7. **US5/US6**: portal, tokens, rate limits, My requests and account linking.
8. **US7**: web form with captcha.
9. **Integrations**: API, webhook event, counters, swagger, docs and locale.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.

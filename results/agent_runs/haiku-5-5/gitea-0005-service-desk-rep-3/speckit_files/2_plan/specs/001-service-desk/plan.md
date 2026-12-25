# Implementation Plan: Service Desk

**Branch**: `001-service-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-desk/spec.md`

**Note**: This plan was filled in by the `/speckit-plan` command. Phase 0 decisions are in [research.md](research.md), entities in [data-model.md](data-model.md), external interfaces in [contracts/](contracts/), and the validation guide in [quickstart.md](quickstart.md).

## Summary

Add a Service Desk to Gitea repositories. A new repository unit (`TypeServiceDesk`) switches the desk on and grants agent access through existing team unit permissions. Each desk request is an issue in the repository, flagged in a new `desk_request` table. Intake reuses the existing IMAP incoming-mail loop and the web form uses the existing captcha; both create requests through one intake service. Replies are routed by a per-request secret in the reply address or by stored Message-IDs. Agents work requests in a Desk view, with internal notes, quick actions and escalation to another repository of the same owner. Customers follow requests through a passwordless portal with single-use sign-in links.

The approach keeps every new behavior behind the desk unit and the instance's `[service_desk]` switch, so repositories and instances that do not enable it see no change apart from a new unit type in the repository settings.

## Technical Context

**Language/Version**: Go (`go 1.27` in `go.mod`); Go html/template views; TypeScript only where a view needs client behavior (none is required by the spec)

**Primary Dependencies**: chi router, XORM (`models/db`), `github.com/jhillyerd/enmime/v2` v2.5.0 (already used for inbound mail), `github.com/emersion/go-imap` (existing IMAP loop), `modules/egress` (outbound policy), `modules/session`, `services/context` captcha helpers, `modules/queue`/mailer sender. New: `github.com/JohannesKaufmann/html-to-markdown/v2` for HTML-to-Markdown (see research.md R-004).

**Storage**: Relational database through XORM (SQLite default; MySQL, PostgreSQL, MSSQL supported) plus Gitea's existing attachment storage. New tables via migration 361 (see data-model.md).

**Testing**: `go test` unit tests next to the code; integration tests under `tests/integration/` (existing incoming-mail tests show the pattern); one e2e flow for the Desk view. Run with `make test-backend`, `make test-integration`, `GITEA_TEST_E2E_FLAGS='<file>' make test-e2e`.

**Target Platform**: Linux server running the Gitea binary; browsers for the web UI and portal; any SMTP/IMAP mail server.

**Project Type**: Web application with server-rendered pages, an API and background mail intake.

**Performance Goals**: A new email request is in the queue within 1 minute of delivery in 95% of tests (SC-001). Each remote image fetch is bounded by 10 seconds (FR-007). Queue and Desk view pages use paginated queries.

**Constraints**: Inbound mail is untrusted: no remote fetch may reach private, loopback or link-local addresses (FR-009); reply secrets must not be guessable (FR-011, SC-008); internal notes and customer contact details must never reach reporters or participants (FR-031, FR-032); escalation must not grant the desk bot repository access beyond the escalation write (spec Assumptions); the instance default is off (FR-036).

**Scale/Scope**: One IMAP mailbox per Gitea instance; desks are repositories with the unit enabled; requests are issues, so volume follows existing issue volume. Out of scope for 1.27: SLA timers, per-desk mail domains, participant removal, automatic triage.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has no ratified principles, so it cannot produce gates. The gates below are taken from the repository's own rules in `AGENTS.md` and `docs/`, which apply to every change.

| Gate | Status | Notes |
|------|--------|-------|
| Backend code placed by layer (`models` → `modules`, `services` above models, `routers` above services) | PASS | New desk logic lives in `models/desk`, `services/desk` and `routers/web/repo`; no reverse imports. |
| Persisted structs changed through migrations | PASS | Migration 361 adds the new tables (see data-model.md). |
| New dependency justified and verifiable | PASS with follow-up | HTML-to-Markdown is needed for FR-004; alternatives are in research.md R-004. Upstream license and commit check happens at PR time. |
| Fewest tests covering the behavior, prefer unit tests | PASS | See quickstart.md; intake and threading are unit-tested, integration only for end-to-end intake and permissions. |
| No code for theoretical edge cases | PASS | Two-part repository names and multi-escalation are handled by design choices, not extra code (research.md R-003, R-011). |
| Config options documented in `docs/development.md` conventions | PASS | New `[service_desk]` section and `DESK_ADDRESS` are listed in contracts/configuration.md. |

Initial gate result: **PASS**. No unresolved clarifications remain: the spec has no `[NEEDS CLARIFICATION]` markers, and every Technical Context entry is filled from the repository.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-desk/
├── spec.md              # Feature specification (input)
├── plan.md              # This file
├── research.md          # Phase 0 decisions
├── data-model.md        # Phase 1 entities, tables and migration
├── quickstart.md        # Phase 1 validation guide
├── contracts/
│   ├── configuration.md # [service_desk] and [email.incoming] additions
│   ├── inbound-mail.md  # Address, token and threading rules for intake
│   └── http.md          # Web form, Desk view, portal and API visibility
├── checklists/
│   └── requirements.md
└── tasks.md             # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
models/
├── unit/unit.go                    # TypeServiceDesk (value 11), added to AllRepoUnitTypes and Units
├── repo/repo_unit.go               # ServiceDeskConfig stored in the unit's config JSON
├── desk/                           # NEW: request, participant, message, escalation, portal link
│   ├── request.go
│   ├── participant.go
│   ├── message.go
│   ├── escalation.go
│   ├── portal.go
│   └── *_test.go
├── issues/comment.go               # NEW comment type for internal notes
├── issues/issue_search.go          # Exclude desk requests for non-agents
└── audit/action.go                 # repo:service_desk:* actions

modelmigration/v29/v361.go          # NEW: create desk tables (next free number after 360)
modelmigration/migrations.go        # Register migration 361

modules/setting/service_desk.go     # NEW: [service_desk] section
modules/setting/incoming_email.go   # DESK_ADDRESS placeholder and check
modules/egress/policies.go          # NewDeskImagePolicy (private and loopback denied)

services/mailer/token/token.go      # Desk reply token (version 2, no user HMAC)
services/mailer/incoming/incoming.go # Route desk addresses and threads; skip automatic replies first
services/mailer/incoming/desk.go    # NEW: maps a parsed message to desk intake or reply
services/mailer/mail_desk.go        # NEW: outbound desk mail with stored Message-IDs and reply address
templates/mail/desk/                # NEW: auto-reply, public reply, close/reopen, portal link

services/desk/                      # NEW: business logic
├── intake.go                       # One intake for email and web form
├── images.go                       # Remote image download, placeholders
├── reply.go                        # Customer and agent replies, reopen rule
├── quickactions.go                 # /close, /reopen, /label, /assign, /escalate
├── escalation.go                   # Target checks, bot issue creation, mirror notifier
├── portal.go                       # Sign-in link creation and redemption
└── *_test.go

services/audit/                     # Desk audit helpers via RecordScoped
services/issue/comments.go          # Hooks used by desk reply and internal notes
services/attachment/                # Existing upload path, reused

routers/web/repo/desk.go            # NEW: Desk view, request view actions, escalation form
routers/web/repo/desk_form.go       # NEW: web form at /{owner}/{repo}/desk/new
routers/web/desk/portal.go          # NEW: portal login, list, reply, upload
routers/web/org/teams.go            # Audit change of agent teams
routers/web/web.go                  # Route registration
routers/api/v1/repo/                # Internal notes filtered for non-agents

templates/repo/desk/                # NEW: Desk view and request pages
templates/desk/portal/              # NEW: portal pages

tests/integration/desk_*_test.go    # NEW: intake, threading, permissions
```

**Structure Decision**: The feature follows the existing layers. The data and rules that other code depends on (requests, participants, message IDs, escalations, portal links) sit in `models/desk`. Behavior that spans mail, web and API sits in `services/desk`, which is the only package the mail and router code call for desk work. Mail intake stays in `services/mailer/incoming` because the IMAP loop and token decoding already live there. The desk token is a new version of the existing token format, so the reply-address and threading code in `services/mailer` stays the single place that parses addresses.

## Phase 0 and Phase 1 Outputs

- **research.md**: decisions R-001 to R-013, each with rationale and the alternatives rejected. Covers the unit and config location, token format, desk address, threading IDs, intake transactions, remote images, escalation without a team grant, quick-action trust, portal links, metrics, dependency choice and prior art.
- **data-model.md**: the entities, the new `ServiceDeskConfig`, tables and indexes, migration 361, and the state transitions for request status and escalation state.
- **contracts/**: `configuration.md` (instance and per-desk settings), `inbound-mail.md` (addresses, token layout, header matching, automatic replies), `http.md` (web form, Desk view, portal, API comment visibility).
- **quickstart.md**: how to enable the desk and run the validation scenarios for intake, replies, escalation, portal and permissions.

## Post-Design Constitution Check

Re-checked after Phase 1. All gates still pass. Two items are flagged for the security review the spec asks for, and they stay open for humans (see research.md, "Security review items"):

1. FR-013 threading accepts a message with a matching Message-ID from an address that is not yet a participant. SC-008 says no append succeeds without the reply-address secret. The design satisfies the stated FR-013 rule and records the tension. Human decision needed.
2. Sender identity is taken from headers without SPF/DKIM (spec Assumptions). Unchanged by the design.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New Go dependency (`html-to-markdown/v2`) | FR-004 requires Markdown output from HTML-only mail; the existing `html2text` produces plain text | Plain text does not meet "readable Markdown" in the spec; writing an HTML converter would be more code than the dependency |
| New repository unit type | The spec requires "a Service Desk repository unit" whose team access grants agent status (FR-029) | Using an existing unit would grant agent access to issues or code, which FR-029 forbids |
| New `desk` package with five tables | Requests, participants, message IDs, escalations and portal links have their own lifecycles and lookups by token | Adding columns to `issue` would widen the hot issue table and couple portal and mail state to it |
| Cross-repository issue creation without a team grant | FR-020 requires escalation without agent access to the target | Adding the bot to the owner's Owners team (spec's option) gives it write access everywhere in the owner, which the spec flags; a service-layer write avoids that grant |

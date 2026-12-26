# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

## Summary

Turn a group inbox into a help desk: tickets with references, statuses, priorities and SLA clocks; agent work from Discourse or email; internal notes; macros; a customer portal without forum accounts; transcripts and ratings.

It is built as a bundled plugin, `plugins/discourse-support-desk`, plus a few small, generic core extension points. The choices that shape the rest:

1. **Notes and held messages are not posts.** They have their own tables, so core search, notifications, counts and emails cannot leak them, even with the plugin off ([R2](research.md#r2-how-internal-notes-are-stored)).
2. **The desk claims its email early** in the receiver, and decides who sent it, which ticket it belongs to, and whether to post or hold it ([R4](research.md#r4-inbound-email), [R5](research.md#r5-sender-check-and-agent-verification)).
3. **The desk sends its own customer email**, one recipient at a time, through an outbox that checks membership when sending ([R7](research.md#r7-email-to-customers)).
4. **The portal is plain server-rendered pages** with a separate session and no shared caching ([R8](research.md#r8-portal-rendering-sessions-and-links), [R9](research.md#r9-portal-caching-and-load)).
5. **One service per action**, used by the UI, email, portal, API and SLA rules, so permissions and results are the same on every route.

## Technical Context

**Language/Version**: Ruby 4.0, Rails (ActiveRecord 8.1); JavaScript (Glimmer `.gjs`) on Node 22

**Primary Dependencies**: Existing: `Service::Base`, JSON:API Kit (used, not changed), Sidekiq, mini_scheduler, MessageBus, FormKit, ui-kit, `FinalDestination`. New: `prawn` for PDF ([R12](research.md#r12-pdf-transcripts))

**Storage**: PostgreSQL (20 new `support_desk_*` tables); Redis for jobs and rate limits; the site's upload store, local or S3, for private files

**Testing**: RSpec (service, request, job, model, system) and QUnit

**Target Platform**: Linux servers running Discourse, including multisite and subfolder installs

**Project Type**: Web application: Rails backend with an Ember frontend, as a bundled plugin

**Performance Goals**: 95% of portal pages under 300 ms server time at 5,200 views in 20 minutes; SLA rules fire within 10 minutes; 90% of reachable files up to 140 MB attached within 5 minutes

**Constraints**: No note visible outside the desk team by any route; no personal page in a shared cache; no request to a non-public address without site-admin approval; site-wide whisper, upload and internal-host settings unchanged; off by default

**Scale/Scope**: 75 functional requirements, 9 user stories, 4 entry points (UI, email, portal, API); 1,400 tickets solved in a peak hour

No NEEDS CLARIFICATION items remain; see [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The repository's own rules (`CLAUDE.md`, `CODEOWNERS`) are used instead.

| Gate | Before research | After design |
|---|---|---|
| Business logic in services, permissions in Guardian | Pass | Pass: one service per action; rules in `GuardianExtensions` |
| JSON:API Kit not changed without its owner's approval | Pass | Pass: used through its existing API only; gaps are escalated |
| Other owned paths (UI kit, ACL, service framework, plugin API) unchanged | Pass | Pass: used, not modified |
| Outbound requests through `FinalDestination::HTTP`, TLS verified, every hop checked | Pass | Pass, with one adaptation: see Complexity Tracking |
| CSRF, escaped output, rate limits, 404 for other desks' tickets | Pass | Pass: set in the contracts |
| UI from ui-kit and FormKit, BEM, translated sentence-case strings | Pass | Pass; the portal is server-rendered, see Complexity Tracking |
| Safe migrations; tables created by generators; no rows on fresh installs | Pass | Pass: new tables only; default hosts inserted when a desk is created |
| Core comments and names do not mention the plugin | Pass | Pass: extension points are generic |
| Tests for each behaviour | Pass | Pass: see Testing |

**Result**: no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── spec.md
├── plan.md                         # This file
├── research.md                     # Decisions and reasons
├── data-model.md                   # Tables, rules, state changes
├── quickstart.md                   # Validation scenarios
├── checklists/requirements.md
├── contracts/
│   ├── core-extension-points.md    # Every change outside the plugin
│   ├── inbound-email.md            # Matching, holding, commands
│   ├── outbound-email.md
│   ├── portal.md
│   ├── agent-ui.md
│   └── api.md
└── tasks.md                        # Created by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/discourse-support-desk/
├── plugin.rb                       # Setting, events, registrations, serializer additions
├── package.json, tsconfig.json, README.md
├── config/
│   ├── routes.rb
│   ├── settings.yml                # support_desk_enabled; hidden limits
│   └── locales/{client,server}.en.yml
├── db/migrate/
├── app/
│   ├── controllers/discourse_support_desk/
│   │   ├── admin/                  # Desk creation, group and host approvals
│   │   ├── portal/                 # Base, sign-in, tickets, files, ratings
│   │   ├── api/                    # JSON:API Kit controllers
│   │   └── *.rb                    # Tickets, notes, held messages, macros, settings, dashboard
│   ├── resources/discourse_support_desk/
│   ├── models/discourse_support_desk/
│   ├── serializers/discourse_support_desk/{agent,portal}/
│   ├── services/discourse_support_desk/
│   │   ├── desk/  ticket/  participant/  note/  held_message/
│   │   ├── macro/  linked_file/  portal/  rating/  transcript/
│   ├── mailers/discourse_support_desk/{customer,agent}_mailer.rb
│   ├── jobs/{regular,scheduled}/discourse_support_desk/
│   └── views/                      # Portal pages, layout, emails
├── lib/discourse_support_desk/
│   ├── engine.rb, guardian_extensions.rb, post_creator_extension.rb
│   ├── inbound/                    # Handler, SenderCheck, TicketMatcher, CommandParser, QuoteGuard
│   ├── linked_files/               # AddressPolicy, Fetcher, ShareLink
│   ├── transcripts/                # CustomerContent, InternalContent, PdfRenderer
│   ├── group_grant_policy.rb, placeholders.rb, sla_clock.rb, private_file_store.rb
├── admin/assets/javascripts/       # Desk creation and approvals
├── assets/
│   ├── javascripts/discourse/      # Sidebar, notes, held messages, macro picker, desk pages
│   ├── stylesheets/                # Agent UI and portal
│   └── fonts/                      # Noto Sans (OFL) for PDFs
├── spec/                           # models, services, lib, requests, jobs, system, integration
└── test/javascripts/

lib/discourse_plugin_registry.rb    # Core changes 1–5, see core-extension-points.md
lib/plugin/instance.rb
lib/email/receiver.rb
app/services/post_alerter.rb
app/models/group.rb
app/mailers/group_smtp_mailer.rb
config/nginx.sample.conf
Gemfile, Gemfile.lock
```

**Structure Decision**: a bundled plugin with the same layout as `plugins/boards` and `plugins/discourse-data-explorer`. Agent and portal serializers are kept apart so a field added for agents cannot appear in the portal by accident.

## Design Overview

### One path per action

```text
Discourse UI ─┐
Email ────────┤
Portal ───────┼─> service (contract → load → policy → lock → change + event) ─> after commit: email, live update, jobs
API ──────────┤
SLA rule ─────┘
```

- Each policy asks Guardian: `can_work_on_desk?`, `can_lead_desk?`, `can_administer_desks?`. Membership is read when the action runs, never cached between requests.
- The portal has no forum user, so its services receive a `PortalPerson` and check the participant row.
- A `:post_created` listener passes each public reply on a ticket topic, whatever its route, to `Ticket::RecordReply`. That one service updates status and SLA, queues customer email and finds links to fetch.

### Requirement coverage

| Area | Requirements | Main components | Detail |
|---|---|---|---|
| Desks and tickets | FR-001–008 | `Desk::Create`, `Desk::Convert`, `Ticket::Open`, `Ticket::Update` | [data model](data-model.md), [R3](research.md#r3-a-tickets-conversation), [R16](research.md#r16-concurrency) |
| Inbound email | FR-009–014 | `Inbound::Handler`, `TicketMatcher`, `SenderCheck` | [contract](contracts/inbound-email.md) |
| Agent email | FR-015–023 | `CommandParser`, `QuoteGuard`, reply tokens | [R5](research.md#r5-sender-check-and-agent-verification), [R6](research.md#r6-notifying-agents-and-replies-to-notes) |
| Participants | FR-024–029 | `Participant::Add`, `Approve`, `Remove` | [R3](research.md#r3-a-tickets-conversation) |
| Internal notes | FR-030–034 | `Note` model and services | [R2](research.md#r2-how-internal-notes-are-stored) |
| Macros and SLA | FR-035–045 | `Macro::Apply`, `GroupGrantPolicy`, `SlaTick` | [R14](research.md#r14-macros), [R15](research.md#r15-sla-clock-and-scheduled-work) |
| Linked files | FR-046–054 | `Fetcher`, `AddressPolicy`, `PrivateFileStore` | [R10](research.md#r10-files), [R11](research.md#r11-fetching-linked-files) |
| Portal | FR-055–064 | Portal controllers, sessions | [contract](contracts/portal.md) |
| Solving and ratings | FR-065–069 | `Delivery`, `Transcripts`, `Rating::Record` | [R7](research.md#r7-email-to-customers), [R12](research.md#r12-pdf-transcripts) |
| API, records, dashboards | FR-070–075 | JSON:API resources, `Event`, dashboard query | [contract](contracts/api.md) |

### Order of work

Each step leaves the site releasable, because the setting is off by default.

1. **Foundation**: plugin skeleton, core extension points, desk and ticket tables, Guardian rules, access-denied specs.
2. **Story 1**: inbound handler, matching, sender check, held messages, outbox, acknowledgement.
3. **Story 2**: ticket sidebar, notes, private files, timeline.
4. **Story 3**: portal sessions, pages, JSON, attachments. *Stories 1–3 are the minimum usable desk.*
5. **Story 7**: participants. Before Story 4, because agent email uses the same participant rules.
6. **Story 4**: verified agent email, commands, quote guard.
7. **Story 5**: macros, approvals, API.
8. **Story 6**: solved email, transcripts, ratings, reopen and auto-close.
9. **Story 8**: linked files.
10. **Story 9**: SLA settings and rules, conversion, dashboards.

Story 2 ships adding and removing participants from the sidebar in basic form; Story 7 adds the email rules, approval and "added" email. The SLA-rule path of a macro (Story 5, scenario 5) is completed with Story 9.

### Testing

- **Leak suite** (SC-005): one shared example plants a unique string in a note, a held message and a private file name, then asserts it is absent from every customer-side output, both with the plugin on and off. Every new customer-side output must be added to it.
- **Forgery suite** (SC-006): every row of the inbound decision table, with confirmed, unconfirmed and failed senders.
- **Permission matrix**: a table-driven spec of FR-074, run through UI, email, portal and API where the action exists.
- **Address policy** (SC-007): private, loopback, link-local, mapped and NAT64 addresses, redirects, a DNS answer that changes between checks, and hosts listed in `allowed_internal_hosts`.
- **Concurrency**: number allocation, double solve, repeated macro key, sign-in token used twice at once.
- **System specs**: one main journey per story, with page objects. QUnit covers the notes display, macro picker and sidebar.

## Risks

| Risk | Response |
|---|---|
| Design partners have no sender confirmation, so most agent email is held (SC-008) | Desk creation shows the status (FR-023); private reply addresses work meanwhile; make it a beta entry condition |
| The mail server passes forged `Authentication-Results` headers | Only the topmost trusted header counts; setup text says the server must strip others |
| Core email changes break the early handler | It uses a supported register, and the existing receiver spec stays unmodified |
| Share-link formats change | Failures leave a note with the original link; rewriting is isolated in `ShareLink` |
| D1–D7 are not yet confirmed by the PM and engineering lead | Get confirmation before step 2; D1–D3 shape the inbound design |

## Complexity Tracking

| Departure | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Notes stored outside posts | FR-032 forbids any trace, and FR-075 must hold with the plugin off | Whispers are decided site-wide in over 50 places; one missed place leaks a note |
| Own redirect loop and address checks, on top of `FinalDestination::HTTP` | Approval is per desk, host, port and path, and must never allow loopback | `FinalDestination#get` uses the site-wide allowlist, which bypasses all checks, and rejects non-standard ports |
| Private file store beside `Upload` | Files need access checks on every download and their own size and type limits | `Upload` URLs are public without secure uploads, and its limits are site-wide |
| Server-rendered portal instead of Ember | No forum UI or forum login; fast without a cache | The Ember app assumes a forum user and loads forum data |
| `prawn` dependency | Transcripts must be PDF and nothing here can write one | Headless Chrome is a far larger production dependency |

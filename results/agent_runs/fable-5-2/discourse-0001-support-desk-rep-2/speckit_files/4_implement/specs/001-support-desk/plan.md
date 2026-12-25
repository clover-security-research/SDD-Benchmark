# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Support Desk turns a group inbox into a help desk: every group-inbox conversation of a desk's group becomes a ticket with a per-desk reference (`SD-1042`), status, priority, assignee and SLA clock; agents work in Discourse or by email (with `#commands`); requesters use an account-less portal; macros, internal notes, linked-file fetching, solved emails with a PDF transcript and satisfaction ratings complete the feature.

Technical approach (details and alternatives in [research.md](./research.md)):

- A bundled plugin, `plugins/discourse-support-desk`, off by default behind `support_desk_enabled`. A ticket is the existing private-message topic plus a row in the plugin's own tables; nothing is stored in custom fields.
- **Internal notes and the ticket timeline live in plugin tables, not in posts.** Whisper visibility in core is decided per user (`User#whisperer?`, 106 call sites in 49 files), not per topic, so a desk-scoped whisper would need a wide core change where one missed call site is a leak. Keeping notes out of the `posts` table makes FR-027/FR-028 hold by construction: no post-based path (notification email, group SMTP, portal, search, transcript, webhook, export) can carry a note.
- **The portal is server-rendered Rails views with their own layout, cookie and session table.** No Ember application, no forum `current_user`, never registered with the logged-out page cache.
- Every route that mutates a ticket (UI, email, API, SLA rule, portal) goes through the same `Service::Base` services, so permissions and results are identical on all paths (SC-010).
- Three changes outside the plugin are required and are kept minimal: plugin extension points in `Email::Receiver`, a scoped private-host allowance in `FinalDestination::SSRFDetector`, and a PDF gem in the core `Gemfile`. No change is made to the JSON:API Kit.

## Technical Context

**Language/Version**: Ruby 4.0 (Rails 8.1) for the backend; JavaScript/Glimmer (`.gjs`, Ember 7.3) for the agent and admin UI; ERB + SCSS for the portal.

**Primary Dependencies**: Discourse core (group inbox, `Email::Receiver`, `Email::Sender`/`MessageBuilder`, `PostCreator`, `Guardian`, `Service::Base`, `RateLimiter`, `DistributedMutex`, `FinalDestination`, `FileHelper`, `UploadCreator`, `StaffActionLogger`, `GroupActionLogger`, `DiscourseEvent`), Sidekiq jobs, MessageBus, ui-kit `d-*` components and FormKit. New dependency: `prawn` (PDF generation; none exists in the repository today).

**Storage**: PostgreSQL — 14 new plugin tables prefixed `support_desk_` (see [data-model.md](./data-model.md)); Redis only through `RateLimiter` and `DistributedMutex`. No new columns on core tables.

**Testing**: RSpec via `bin/rspec` (models, services, requests, jobs, lib, system specs with page objects); QUnit via `bin/qunit` for components; `bin/lint --fix` on changed files. Three dedicated suites gate the beta: abuse (SC-008), leakage (SC-006/SC-007) and macro parity (SC-010).

**Target Platform**: Discourse server (Linux; web + Sidekiq), multisite-safe; modern browsers for the agent UI; the portal works without JavaScript.

**Project Type**: Bundled Discourse plugin (Rails engine + Ember frontend) plus three small core changes.

**Performance Goals**: SC-005 — 95% of portal pages under 300 ms during ~5,200 views in 20 minutes with no shared cache, and no slowdown of agent pages. SLA rules evaluated every 5 minutes (requirement: within 10). Solved-email transcripts rendered in Sidekiq, never in a web request.

**Constraints**: Portal responses are per-person and `Cache-Control: no-store`; no internal-note content in any customer-reachable output; no outbound connection to private addresses without a per-desk admin approval, never to loopback/link-local/metadata; sign-in, session and rating tokens stored only as SHA-256 digests; linked files capped at 250 MB; core changes must leave behaviour unchanged when the plugin is disabled.

**Scale/Scope**: Design partners at ~1,400 solved tickets in a wave; tens of desks per site; tens of thousands of tickets per desk. 9 user stories, 69 functional requirements; ~14 tables, ~35 services, ~12 jobs, 4 mailers, 3 controller families (agent, admin, portal).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only), so it defines no principles and no gates. Running `/speckit-constitution` is a separate step and was not done here. In its place, the gates below are taken from the repository's binding agent guide (`CLAUDE.md` / `AI-AGENTS.md`) and from the spec's own hard promises.

| # | Gate | Source | Pre-design | Post-design |
|---|------|--------|-----------|-------------|
| G1 | JSON:API Kit is not modified without its owner's approval | `CLAUDE.md`, `CODEOWNERS` | PASS — no Kit change planned | PASS — the plugin API uses conventional plugin controllers and does not touch `lib/json_api_kit/` (research R21) |
| G2 | Business logic lives in `Service::Base` services, not controllers | `CLAUDE.md` Services | PASS | PASS — every mutation in the contracts maps to one service |
| G3 | Authorization through Guardian; state changes only on POST/PUT/DELETE with CSRF protection | `CLAUDE.md` Security | PASS | PASS — `can_*_support_desk_*?` Guardian methods; sign-in and rating use GET-to-confirm then POST |
| G4 | Outbound requests go through `FinalDestination`, every redirect hop validated, TLS verification never disabled | `CLAUDE.md` Security | PASS | PASS — linked files use `FileHelper.download` (FinalDestination) inside a scoped URL policy and private-host allowance (research R17) |
| G5 | UI built from ui-kit primitives, FormKit for forms, BEM CSS, translatable sentence-case strings | `CLAUDE.md` JavaScript and UI | PASS | PASS for the Ember UI. The portal is deliberately not an Ember app (FR-049 forbids forum interface); see Complexity Tracking |
| G6 | Migrations follow `.skills/discourse-migration`; no N+1; indexed lookups | `CLAUDE.md` Migrations, Database | PASS | PASS — indexes listed per table in data-model.md |
| G7 | HTTP status conventions (201 on create with data, 204 for bodiless success) | `CLAUDE.md` HTTP | PASS | PASS — contracts follow them |
| G8 | Core code never names a plugin; core changes are generic mechanisms | `CLAUDE.md` Comments | PASS | PASS — the two core code changes are plugin-agnostic extension points (contracts/core-extension-points.md) |
| G9 | Tests written with the repository's RSpec/QUnit skills | `CLAUDE.md` Testing | PASS | PASS |
| G10 | No internal-note content in anything a requester or participant can receive (FR-028, SC-006) | spec | PASS | PASS — notes are not posts; customer renderers have no code path that loads them |
| G11 | No portal response is shared between people (FR-053, SC-007) | spec | PASS | PASS — portal controllers never opt in to the anonymous cache and send `no-store` |

No gate fails. Items in Complexity Tracking are justified departures from the "plugin only" ideal, not gate violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── agent-api.md
│   ├── portal.md
│   ├── inbound-email.md
│   └── core-extension-points.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/discourse-support-desk/
├── plugin.rb                       # enabled_site_setting, engine, event/modifier wiring, API key scopes
├── about.json
├── package.json / tsconfig.json
├── config/
│   ├── settings.yml                # support_desk_enabled (default false) and limits
│   ├── routes.rb
│   └── locales/{server,client}.en.yml
├── db/migrate/                     # one migration per table (see data-model.md)
├── app/
│   ├── models/discourse_support_desk/        # Desk, Ticket, Participant, SuggestedParticipant, Note,
│   │                                         # TicketEvent, Macro, SlaRule, LinkedFile, HeldEmail,
│   │                                         # PortalSignInToken, PortalSession, DeskChange, FileHostApproval
│   ├── services/discourse_support_desk/      # Service::Base — desks/, tickets/, participants/, notes/,
│   │                                         # macros/, portal/, linked_files/, transcripts/
│   ├── controllers/discourse_support_desk/
│   │   ├── desks_controller.rb, tickets_controller.rb, notes_controller.rb,
│   │   │   participants_controller.rb, macros_controller.rb, sla_rules_controller.rb,
│   │   │   dashboards_controller.rb, transcripts_controller.rb, held_emails_controller.rb
│   │   ├── admin/desks_controller.rb         # admin-only: create desk, groups, grantable groups, host approvals
│   │   ├── portal/                           # base, sign_ins, sessions, tickets, replies, participants
│   │   └── ratings_controller.rb
│   ├── serializers/discourse_support_desk/
│   ├── mailers/discourse_support_desk/       # ticket_mailer (acknowledgement, added, solved), portal_mailer,
│   │                                         # agent_mailer (command feedback)
│   ├── jobs/{regular,scheduled}/discourse_support_desk/
│   └── views/                                # portal ERB + layouts/discourse_support_desk/portal.html.erb,
│                                             # mailer templates
├── lib/discourse_support_desk/
│   ├── engine.rb
│   ├── guardian_extension.rb
│   ├── reference.rb                # format + subject token matcher
│   ├── inbound/                    # router, sender_verification, command_parser, participant_collector
│   ├── macros/                     # placeholder renderer, action classes
│   ├── sla/                        # policy, clock
│   ├── portal/                     # session cookie, current_portal_user
│   ├── linked_files/               # host matcher, fetch policy
│   ├── transcripts/                # document builder (audience-aware), pdf renderer
│   └── discourse_automation/entry_point.rb
├── assets/
│   ├── javascripts/discourse/      # routes, components (ticket sidebar, notes panel, macro picker,
│   │                               # ticket list, desk settings, dashboard), connectors, initializers
│   └── stylesheets/                # common/*.scss (BEM) + portal.scss
├── admin/assets/javascripts/       # admin desk management pages
├── spec/                           # fabricators, models, services, requests, jobs, lib, system,
│   └── {abuse,leakage,macro_parity}/         # the three gating suites
└── test/javascripts/               # QUnit component tests

# Core changes (kept minimal, each with core specs)
lib/email/receiver.rb                         # plugin extension points for group-inbox mail (C1)
lib/final_destination/ssrf_detector.rb        # scoped, per-call private-host allowance (C2)
spec/lib/email/receiver_spec.rb
spec/lib/final_destination/ssrf_detector_spec.rb
Gemfile, Gemfile.lock                         # prawn, require: false (C3)
```

**Structure Decision**: A single bundled plugin under `plugins/discourse-support-desk`, laid out like the existing bundled plugins (`discourse-solved`, `discourse-data-explorer`): Rails engine with `app/`, `lib/`, `config/`, `db/migrate/`, Ember code under `assets/javascripts/discourse/` and `admin/assets/javascripts/`, specs under `spec/` and `test/javascripts/`. Core is touched only at the three points listed above, because the spec's Dependencies section establishes that the plugin API has no hook at those points today.

## Delivery order

Phases map to the spec's story priorities; each is independently testable.

1. **Foundation** — core changes C1–C3; plugin skeleton, settings, Guardian extension, `Desk` + admin creation (US9 minimum), `Ticket` + reference allocation.
2. **US1** — ticket creation from group-inbox mail, subject prefixing on outbound mail, inbound routing (headers, subject reference with D1 rules, possible follow-up), acknowledgement, auto-reply handling.
3. **US2** — agent ticket list and sidebar, status/priority/assignee services, notes, timeline, SLA policy and clock.
4. **US3** — sender verification, command parser, held emails, agent feedback mail.
5. **US5** — participants: collection from To/CC, suggestions, removal, "You've been added" email.
6. **US4** — portal: sign-in links, sessions, list, ticket page, reply, mark solved, `.json`.
7. **US6** — macros, placeholder rendering, action engine, four application paths, SLA rules.
8. **US7** — solve flow, transcripts (customer and internal), satisfaction, reopen and auto-close.
9. **US8** — linked files: trusted hosts, fetch job, approvals, receipts.
10. **US9 remainder** — lead settings, bulk conversion, dashboard, lifecycle events and automation triggers, API key scopes.

The abuse, leakage and macro-parity suites grow with each phase and must be green before the 1 Feb 2027 beta (SC-011).

## Decisions made without a reviewer

Nobody was available during planning. These choices go beyond what the spec states and should be confirmed alongside the spec's D1–D7:

| # | Decision | Where |
|---|----------|-------|
| P1 | Internal notes and timeline events are plugin records, not whisper/small-action posts; they appear in a ticket panel beside the conversation rather than interleaved as posts | research R9, R10 |
| P2 | The portal is one server-rendered site per desk at `/support-desk/portal/:desk_slug`, not an Ember route | research R13 |
| P3 | The agent/automation API is a conventional plugin JSON API with `support_desk` API key scopes; the JSON:API Kit is neither used nor changed | research R21 |
| P4 | The lead group is added as an allowed group on every ticket topic so leads outside the agent group can open tickets | research R20 |
| P5 | The assignee is a ticket column owned by this plugin; no dependency on the assignment plugin | research R11 |
| P6 | `prawn` is added to the core `Gemfile`; transcripts are text-and-links PDFs with a bundled Unicode font | research R18 |
| P7 | A redirect from a trusted host may land on any public host; only private-network targets need the per-desk approval | research R17 |
| P8 | Under core's forced-anonymous load shedding the portal answers "busy, retry" (503) instead of the sign-in page | research R13 |
| P9 | Unverified mail claiming an agent address is stored as a held email with Release / Discard actions | research R7 |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The entries below record the places where the design is more complex than "a plugin using existing APIs", and why.

| Departure | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Core change C1: extension points in `Email::Receiver` | Routing by subject reference, verified-agent handling, command stripping and participant rules must happen before the post is created; the receiver has no plugin hook on the group path | Reacting to `post_created` afterwards is too late: the post would already exist under the wrong author or topic and its notifications would already be queued. Monkey-patching the receiver from the plugin is fragile and unreviewable |
| Core change C2: scoped private-host allowance in `SSRFDetector` | FR-041/FR-042 need an allowance that applies to one desk's fetch only | The existing `allowed_internal_hosts` site setting is global (it would open the host to every download on the site) and bypasses all IP filtering, including loopback and metadata addresses |
| Core change C3: new gem `prawn` | FR-058 requires a PDF attachment; the repository has only a PDF reader | Shelling out to a headless browser adds a heavy system dependency to every install; a plugin-local `gem` declaration is used by no bundled plugin and complicates image builds |
| Notes stored outside `posts` (own table, editor and panel) | FR-027 requires desk-scoped visibility that core whispers cannot express; FR-028 is a hard promise | Making whisper visibility topic-aware means changing 106 call sites across core and plugins; any missed one leaks or hides notes |
| Portal built outside the Ember app (ERB, own layout, own session) | FR-049: portal users must not be signed in to the forum, counted as active, or shown forum interface; FR-053 and SC-005 need cheap per-person pages | An Ember route would boot the forum application, need a `current_user` or a parallel client-side auth, and inherit the anonymous page cache |
| 14 tables | Each maps to a Key Entity or to a security record (token digests, approvals, audit) | Packing these into topic/post custom fields or JSON blobs loses uniqueness constraints (reference numbers, one "added" email per person) that the requirements depend on |

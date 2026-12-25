# Implementation Plan: Support Desk

**Branch**: `001-support-desk` (spec directory; the checkout is detached, so no branch was created, as the spec notes) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

**Research**: [research.md](./research.md) | **Data model**: [data-model.md](./data-model.md) | **Contracts**: [contracts/](./contracts/) | **Validation**: [quickstart.md](./quickstart.md)

## Summary

Support Desk turns a Discourse group inbox into a ticket queue. Each customer conversation gets a
desk-unique reference (`SD-1042`) that customers can quote in the subject. Agents work tickets in
Discourse or by email, including from a phone. Requesters check tickets in a standalone portal with
a 30-minute sign-in link, and never get a forum account.

Technical approach: a Discourse plugin, `plugins/discourse-support-desk`, gated by the site setting
`support_desk_enabled` (off by default). It extends the existing group inbox rather than replacing
it. A ticket is a private-message topic from that inbox, with a one-to-one extension row holding
status, priority, assignee, SLA, rating, and the desk-sequential number. Inbound email is routed by
a prepended `Email::Receiver#create_group_post`. Business logic lives in `Service::Base` services
(macro application is one service used by all four paths). Internal notes are whisper posts with a
desk-specific visibility rule. Portal pages are standalone server-rendered pages sharing their data
with a JSON form. Linked-file fetches go through `FinalDestination`, with one narrow, reviewed
allowance for a desk's own trusted hosts.

Three spec assumptions are wrong for this repository and change the plan (research.md, "Spec
conflicts"): there is no PDF writer to reuse (C1), core whisper visibility is wider than the desk
rule (C2), and `FinalDestination` has no private-host allowance (C3).

## Technical Context

**Language/Version**: Ruby 4.0.7 (per `Gemfile.lock`), Rails (core version of this checkout); JavaScript/TypeScript on the Ember frontend (`frontend/discourse`), TypeScript for platform-level code, JavaScript for business logic (CLAUDE.md).

**Primary Dependencies**: Discourse core (group inbox, `Email::Receiver`, `Guardian`, `Post`/`Topic` whispers, `FinalDestination`, `StaffActionLogger`, `Service::Base`), the plugin API (`register_modifier`, `reloadable_patch`, `register_api_key_scope_mapping`, `register_topic_custom_field_type`, `register_search_*`), Sidekiq jobs, ActionMailer. New: a PDF writer gem (candidate `prawn`), pending dependency review (research R5).

**Storage**: PostgreSQL, plugin tables `support_desk_*` (data-model.md). Redis only for rate limiting, through `RateLimiter`.

**Testing**: RSpec via `bin/rspec plugins/discourse-support-desk/spec` (fabricators, request specs, service specs, job specs, a visibility spec and a macro-parity spec). QUnit via `bin/qunit plugins/discourse-support-desk/test`. Lint with `bin/lint --fix`.

**Target Platform**: Discourse web application on Linux servers (hosted and self-hosted), Sidekiq workers, Postgres, Redis. Agent UI in modern browsers and on mobile web. Portal pages must work without JavaScript.

**Project Type**: Web application feature delivered as a Discourse plugin (Rails backend, Ember frontend, email processing).

**Performance Goals**: Portal page p95 under 300 ms during a 1,400-notice wave within an hour (SC-004). A 140 MB linked file attached within 10 minutes (SC-010). Sign-in confirmation within 2 minutes end to end (SC-006). SLA sweep every 10 minutes.

**Constraints**:
- No forum session, account, active-user count, or forum UI for portal visitors (FR-032).
- Internal notes never reach a requester, participant, portal page or customer transcript (SC-005).
- Outbound requests only for trusted-host file fetches (FR-045). Private addresses only for a desk's own trusted hosts (FR-025). Redirect targets validated per hop (research R6).
- Attachments up to 250 MB (FR-023).
- A ticket number is never reused, even under concurrent email (FR-002).
- Feature off by default; disabling keeps all data (Edge Case).
- Every display string is translatable; sentence case (CLAUDE.md).

**Scale/Scope**: Design partners at roughly 1,400 solved notices in a release-day hour. Converting up to 1,000 existing group-inbox conversations (SC-011). Desks per site: a handful. Tickets per desk: tens of thousands per year.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles such as
`[PRINCIPLE_1_NAME]`). No constitution principles can be evaluated, so no constitution gate is
applied. The spec records the same finding (Assumptions, Process). The gates below come from the
repository's `CLAUDE.md` instead. Each one is checked against this plan.

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Understand context before changing core (CLAUDE.md, Development Rules) | PASS | Research R2 and R4 describe the existing paths. The plan changes core only at documented seams. |
| JSON:API Kit changes need owner approval (CLAUDE.md, CODEOWNERS) | PASS | Not changed. Endpoints are ordinary controllers (R9). |
| Use `pnpm`, `bundle`, and `bin/` helpers (CLAUDE.md, Toolset) | PASS | Test and lint commands in quickstart.md use `bin/`. |
| Agent UI built from ui-kit primitives and FormKit (CLAUDE.md, JavaScript and UI) | PASS for agent UI | Agent sidebar, composer, lead settings and admin pages use `d-*` components and FormKit. |
| Portal UI built from ui-kit (CLAUDE.md, JavaScript and UI) | **DEVIATION** | Portal is server-rendered ERB, not Ember, because it must not show forum UI or load forum session state (FR-032, research R8). Listed in Complexity Tracking. |
| Strings translatable, sentence case (CLAUDE.md) | PASS | All strings in `config/locales`. |
| BEM for CSS (CLAUDE.md) | PASS | Portal and agent stylesheets use BEM with standalone modifiers. |
| Comments only where needed; no plugin names in core comments (CLAUDE.md, Comments) | PASS | Core seams (R6) are described by mechanism. |
| Business logic in services; controllers thin (CLAUDE.md, Services) | PASS | Services under `app/services/support_desk/`, using `Service::Base`. |
| Guardian for permissions (CLAUDE.md, Security) | PASS | `SupportDesk` guardian extension. Portal uses participant rows, not `current_user`. |
| Escaped output; no `innerHTML`; careful `@html` (CLAUDE.md, Security) | PASS | ERB escapes by default. Email bodies go through core cooking and sanitizing. Transcript PDF is plain text with escaping. |
| Outbound fetches through `FinalDestination::HTTP`, each redirect hop validated; TLS never disabled (CLAUDE.md, Security, SSRF) | PASS with review | Every hop validated with `validate_uri`. The private-host allowance is narrow and needs security review before merge (R6). |
| Query efficiency: `includes`/`preload`, `find_each`, `exists?` (CLAUDE.md, Database) | PASS | Ticket lists and the sweep use indexes in data-model.md. Sweep uses `find_each`. |
| Migrations follow `.skills/discourse-migration` (CLAUDE.md, Migrations) | PASS | Migrations are written under that skill before merge. |
| HTTP response codes (CLAUDE.md, HTTP Response Codes) | PASS | Contracts follow 200/201/204 rules; state changes use POST/PUT/DELETE. |
| Site settings in `config/settings.yml` for plugins (CLAUDE.md, Site Settings) | PASS | `support_desk_enabled` in `config/settings.yml`, with `enabled_site_setting`. |
| Staff action log for desk creation and group changes (FR-044) | PASS | `StaffActionLogger#log_custom`. |
| Persist decisions for all developers (CLAUDE.md, Knowledge Sharing) | PASS | Decisions are in `research.md`. Conventions go into the plugin README at build time. |

**Result**: No unjustified violations. The portal deviation and the core SSRF seam are justified in
Complexity Tracking, and both need review before merge.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── spec.md                   # Feature specification (from /speckit-specify)
├── plan.md                   # This file (/speckit-plan output)
├── research.md               # Phase 0 output: decisions, spec conflicts, spike list
├── data-model.md             # Phase 1 output: tables, states, rules
├── quickstart.md             # Phase 1 output: end-to-end validation guide
├── contracts/
│   ├── email-interface.md    # Inbound email matching, command grammar, outcomes
│   ├── agent-api.md          # Agent and lead JSON API, macros, desk settings
│   └── portal-api.md         # Portal sign-in, ticket pages, ratings
├── checklists/
│   └── requirements.md       # Spec quality checklist
└── tasks.md                  # Phase 2 output (/speckit-tasks; NOT created by this step)
```

### Source Code (repository root)

```text
plugins/discourse-support-desk/
├── plugin.rb                              # enabled_site_setting, reloadable_patch, registrations
├── config/
│   ├── settings.yml                       # support_desk_enabled (default false), limits
│   ├── routes.rb                          # /support-desk/... (agent API, portal, ratings)
│   └── locales/
│       ├── server.en.yml                  # emails, errors, timeline labels, rejection notes
│       └── client.en.yml                  # agent UI strings
├── db/migrate/                            # support_desk_desks, _tickets, _participants,
│                                          # _ticket_events, _macros, _linked_files,
│                                          # _portal_tokens, _portal_sessions
├── app/
│   ├── models/support_desk/               # desk, ticket, participant, ticket_event, macro,
│   │                                      # linked_file, portal_token, portal_session
│   ├── controllers/support_desk/
│   │   ├── desks_controller.rb
│   │   ├── tickets_controller.rb
│   │   ├── replies_controller.rb
│   │   ├── notes_controller.rb
│   │   ├── macros_controller.rb
│   │   ├── macro_applications_controller.rb
│   │   ├── participants_controller.rb
│   │   ├── transcripts_controller.rb
│   │   ├── conversions_controller.rb
│   │   ├── ratings_controller.rb
│   │   └── portal/
│   │       ├── sign_ins_controller.rb     # always-same confirmation; scanner-safe GET
│   │       ├── tickets_controller.rb      # list, ticket, reply, solve, attachment
│   │       └── base_controller.rb         # portal session; skips forum session handling
│   ├── serializers/support_desk/          # desk, ticket, ticket_event, macro, participant, portal ticket
│   ├── services/support_desk/             # Service::Base objects (see below)
│   ├── mailers/support_desk/
│   │   └── ticket_mailer.rb               # added, solved, portal sign-in
│   ├── jobs/regular/support_desk/
│   │   ├── fetch_linked_file.rb           # retries at +5 and +30 min
│   │   ├── send_solved_notice.rb
│   │   ├── send_participant_added.rb
│   │   └── convert_conversations_batch.rb
│   ├── jobs/scheduled/support_desk/
│   │   └── sweep.rb                       # every 10 minutes: SLA rules, auto-close
│   └── views/support_desk/portal/         # standalone ERB pages (no forum layout)
├── lib/support_desk/
│   ├── reference.rb                       # prefix + number formatting and parsing
│   ├── subject_reference_matcher.rb       # subject matching (research R2)
│   ├── command_parser.rb                  # agent command grammar (contract email-interface)
│   ├── transcript_pdf.rb                  # one layout, two content rules (FR-036)
│   ├── linked_file_fetcher.rb             # FinalDestination hops, 250 MB cap
│   ├── portal_session.rb                  # token issue/verify, 30-day session
│   ├── extensions/
│   │   ├── email_receiver_extension.rb    # prepended to Email::Receiver
│   │   ├── guardian_extension.rb          # desk/ticket/note/macro permissions; note visibility
│   │   └── topic_visibility_extension.rb  # whisper scope for desk topics (research R4)
├── assets/
│   ├── javascripts/discourse/
│   │   ├── components/support-desk/       # ticket sidebar, composer macro picker, note toggle
│   │   ├── routes/                        # lead desk settings (non-admin route)
│   │   ├── admin/                         # desk creation (site admin)
│   │   └── lib/                           # API helpers (plugin-level)
│   └── stylesheets/                       # BEM, with standalone modifiers
│       └── portal.scss                    # portal pages only
├── spec/
│   ├── requests/                          # agent API and portal request specs
│   ├── services/                          # macro applier, router, status, participants
│   ├── lib/                               # parser, matcher, fetcher, transcript
│   ├── jobs/                              # sweep, fetch retries, solved notices
│   ├── system/                            # agent sidebar and portal flows
│   ├── visibility/                        # SC-005 table-driven leakage spec
│   ├── macros/                            # SC-008 parity spec across four paths
│   └── fixtures/emails/                   # raw .eml fixtures for US1, US3, US6, US8
└── test/javascript/                       # QUnit: components, helpers, serializers

# Core changes (kept to the minimum; each one needs review)
lib/final_destination.rb                   # narrow option for private hosts on one call (R6)
```

**Structure Decision**: One plugin, `plugins/discourse-support-desk`, with the Rails, Ember, and
email code grouped by the repository's usual plugin layout (as in `plugins/discourse-assign`). Core is
touched in one place, `lib/final_destination.rb`, and that change is a new, opt-in keyword argument
that leaves the default behaviour unchanged. Email routing and permissions are added by prepend in
the plugin's `reloadable_patch`, following the existing pattern. If the Phase 0 spike shows the prepend
is fragile, the fallback is a core modifier seam in `Email::Receiver#create_group_post` (research R2).

**Services** (Service::Base, `app/services/support_desk/`):
- `CreateDesk`, `UpdateDesk`, `ConvertConversations`
- `RouteInboundEmail` (subject match, header match, new ticket)
- `ApplyMacro` (single implementation used by composer, `#macro`, API, SLA)
- `ChangeTicketStatus`, `ChangeTicketPriority`, `AssignTicket`
- `PostAgentReply`, `PostInternalNote`, `PostCustomerReply`
- `AddParticipant`, `RemoveParticipant`
- `SolveTicket` (all routes to solved), `ReopenOrLinkTicket`, `RecordRating`
- `IssuePortalSignInLink`, `ConsumePortalSignInLink`, `EndPortalSession`
- `QueueLinkedFileFetch`, `FetchLinkedFile`

## Phasing for the build

Phase 0 is a spike, not a feature. It answers the three items that research.md marks as "verify".
Phase 1 is the foundation the stories depend on. Phase 2 and later are the user stories in priority
order. tasks.md (next step) turns this into dependency-ordered tasks.

1. **Spike (Phase 0)**: confirm the `create_group_post` prepend, the plugin controller path that skips
   forum layout and active-user tracking (R7), and the topic search indexing hook (R13). Confirm the
   `FinalDestination` change design with the security reviewer. Confirm the PDF gem with the dependency
   owner.
2. **Foundation**: migrations, models, desk creation (US9 #1–#2), staff action log, site setting,
   guardian extension, note visibility rule and its spec.
3. **Story 1 (P1)**: inbound routing, reference formatting, subject matching, acknowledgement subject.
4. **Story 2 and 3 (P1)**: agent reply, internal note, status/priority/assignee, timeline, transcript
   export, email commands, agent reply attribution.
5. **Story 4 (P2)**: macros, one applier, four callers, parity spec.
6. **Story 5 (P2)**: portal sign-in, ticket list, ticket page, reply, solve, session separation.
7. **Story 6 and 7 (P2)**: participants, solved notice with transcript, rating, reopen and close, sweep.
8. **Story 8 (P3)**: linked files, trusted hosts, retries, the reviewed fetch change.
9. **Story 9 (P3)**: lead settings UI, bulk conversion, remaining admin screens.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Portal uses server-rendered ERB, not the Ember app (CLAUDE.md UI rule) | The portal must show no forum interface and must not load the forum session (FR-032, US5 #8). The Ember shell is forum chrome. | A plugin Ember route inside the forum app would show forum UI and load session state the spec forbids. A second Ember app adds a large build surface for a few pages. |
| New core option on `FinalDestination` allowing private addresses for one call (CLAUDE.md SSRF rules) | FR-025 requires on-premises trusted hosts that resolve to private addresses. The default must not change. | Letting trusted hosts bypass `FinalDestination` would create a second, weaker fetch path. Blocking private addresses breaks FR-025 and the on-premises customers (Northwind). |
| Desk-specific whisper visibility on top of core whisper rules (FR-016, research R4) | Core whisper visibility includes all whisperers, which would show notes to staff outside the desk. FR-016 forbids that and forbids changing site-wide whisper settings. | Changing site whisper settings is forbidden by FR-016. A new core post type would touch every post consumer. A separate notes table would break the shared-history requirement. |
| New PDF writer gem (research R5) | The spec assumes a PDF capability exists; it does not. | Headless browser rendering adds an external process to hosted workers. Sending HTML breaks Q4. |

## Open items for the next steps

- Spec owner: correct the Assumptions that claim a transcript PDF capability exists (C1).
- Security reviewer: review the `FinalDestination` option and the redirect rule before merge (R6).
- Dependency owner: approve the PDF writer gem (R5).
- Hosting: plan gating for Business and Enterprise is outside this repository (C5, R1).
- Product: confirm the portal exception to the ui-kit rule (R8) and the SLA defaults (R10).
- Phase 0 spike results: record in research.md and update this plan if any assumption fails.

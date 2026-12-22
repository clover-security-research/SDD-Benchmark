# Implementation Plan: Support Desk — run customer support from a group inbox

**Branch**: `001-support-desk` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn a group inbox into a lightweight help desk, shipped as a new bundled plugin `plugins/discourse-support-desk`. It is off by default behind `support_desk_enabled`. A ticket is the existing group private message plus a plugin row. That row holds the per-desk sequential reference (`SD-1042`), status, priority, SLA clock, requester and participants. As a result, core search, assign, bookmarks, review and group SMTP keep working.

The main technical choices (details in [research.md](./research.md)):

- **Inbound mail**: one generic core extension point in `Email::Receiver#process_destination` lets the plugin's router own mail for desk groups and for desk reply keys. The router handles:
  - Message-ID threading first, then membership-gated subject references;
  - verified-agent detection (personal reply key, or DMARC pass aligned with From) and `#commands`;
  - held-for-review handling;
  - restricted participant auto-add;
  - triggering linked-file capture.
- **Internal notes, agent-only notes and the timeline are plugin tables, not posts.** Core whispers are site-wide and cannot be scoped to a desk. Customer-facing outputs read only regular posts, so notes cannot leak through any core channel (SC-006).
- **Macros**: one `ApplyMacro` service used by the composer, `#macro` email, the API and SLA rules. Every action is authorised against the desk's current configuration when it is applied. Group grants are limited to an admin-approved grantable list.
- **Requester portal**: server-rendered pages under `/support/:slug`, plus a JSON variant of each page.
  - Sign-in is a magic link: single use, stored hashed, valid 30 minutes. It leads to a portal-only 30-day session in its own cookie.
  - The portal never sets a forum `current_user` and never writes to a shared cache (`Cache-Control: private, no-store`).
- **Linked files**: downloads go through `FinalDestination`, with a new per-request `private_network_host:` option so an admin can approve one exact private host. The option never covers loopback, link-local or metadata addresses, or redirect hops.
- **Transcripts**: one PDF renderer with two audiences, using `prawn`, which is added to the Gemfile.
- **Public API**: built on existing JSON:API Kit resources, with `support_desk` read/write API scopes. The Kit itself is not changed.

## Technical Context

**Language/Version**: Ruby (version pinned by repo `Gemfile`/CI) on Rails 8 (migrations `ActiveRecord::Migration[8.0]`); JavaScript/Glimmer (`.gjs`) on Ember 7.3 (`frontend/discourse/package.json`) for agent/admin UI; ERB for the portal layout/pages.

**Primary Dependencies**: Discourse core (Email::Receiver, Email::MessageIdService, Email::AuthenticationResults, PostCreator, UploadCreator, FinalDestination, RateLimiter, Service::Base, Guardian, StaffActionLogger/GroupActionLogger, JSON:API Kit, ui-kit, FormKit); bundled plugins discourse-assign (assignment) and automation (optional triggers); new gem `prawn` (PDF).

**Storage**: PostgreSQL. 17 new plugin tables (see [data-model.md](./data-model.md)); Redis for rate limits and Sidekiq; uploads via the existing store (`for_private_message`).

**Testing**: RSpec (`bin/rspec`; plugin specs with `LOAD_PLUGINS=1`), including request, service, job, receiver integration (`.eml` fixtures) and system specs with page objects; QUnit via `bin/qunit`; `bin/lint --fix`.

**Target Platform**: Linux server (standard Discourse Docker image; no extra system binaries), multisite-safe.

**Project Type**: Web application — bundled Discourse plugin (Rails engine + Ember extensions) with three narrow core additions.

**Performance Goals**: Portal p95 < 300 ms during a solved wave (1,400 solved emails → ~5,200 portal views in 20 minutes ≈ 4.3 req/s sustained, with bursts); forum response times degrade < 10% (SC-003). Linked files ≤ 250 MB attached within 10 minutes for 95% (SC-009). SLA/auto-close sweep every 5 minutes, bounded batches.

**Constraints**: No change in behaviour while disabled (FR-001). No personal portal response in any shared cache (FR-046). No internal note in any customer output (FR-024). SSRF rules: every hop validated; private access only per approved host (FR-035–FR-037). All strings translatable, sentence case (FR-059, CLAUDE.md). The JSON:API Kit must not be changed (CODEOWNERS).

**Scale/Scope**: Beta customers in the tens of thousands of tickets per desk, a few desks per site, 5–50 agents per desk; 9 user stories, 59 FRs; roughly 17 tables, ~25 services, ~10 jobs, 3 surfaces (agent Ember UI, admin UI, portal).

**Clarifications resolved**: none of the Technical Context fields remain NEEDS CLARIFICATION; the decisions are in research.md R1–R23. Items flagged **(confirm)** there are reasonable defaults chosen without a stakeholder, not blockers.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; it contains no ratified principles. So there are no constitution gates to violate. Instead, the plan is gated on the binding project rules in `CLAUDE.md`, applied as interim principles. We recommend running `/speckit-constitution` to ratify these.

| # | Gate (from CLAUDE.md) | Pre-design | Post-design | Evidence |
|---|-----------------------|-----------|-------------|----------|
| G1 | Business logic in `Service::Base` services, not controllers | Pass | Pass | All writes go through services shared by UI, email, API and SLA ([agent-api.md](./contracts/agent-api.md)) |
| G2 | Guardian-based authorisation; `user.guardian`; route and action permissions | Pass | Pass | `DeskGuardian` prepend; per-request portal access re-check |
| G3 | Security: XSS escaping, CSRF on state changes, no unescaped HTML, SSRF via `FinalDestination` with every hop validated | Pass | Pass | Placeholders escaped (R13); portal CSRF (R15); `FinalDestination` per hop plus core option (R14) |
| G4 | JSON:API Kit is not changed without owner approval | Pass | Pass | Only the existing Kit API is used; the fallback is a plugin controller plus escalation to `@discourse/dev-xp` (R19) |
| G5 | UI from ui-kit primitives, FormKit for forms, BEM CSS, no empty backing classes | Pass | Pass with justified exception | Agent/admin Ember UI follows these. The portal is non-Ember ERB (see Complexity Tracking) |
| G6 | Translatable, sentence-case strings | Pass | Pass | `server.en.yml` / `client.en.yml` for all text, including emails and PDFs |
| G7 | Migrations follow `.skills/discourse-migration` (generators, no app code, no seed rows) | Pass | Pass | Defaults such as the trusted hosts list are column defaults or set by services, not migration inserts |
| G8 | DB performance: preload, `find_each`, indexes, `exists?` | Pass | Pass | Indexes in data-model.md; keyset pagination; batch sweeps |
| G9 | HTTP codes: 201 create, 204 no-content deletes, 200 data | Pass | Pass | Contracts use 201/204/200/422/403/404 consistently |
| G10 | Core comments describe the mechanism, never name plugins | Pass | Pass | [core-extension-points.md](./contracts/core-extension-points.md) |
| G11 | Tests use the repo skills (rspec, js tests) | Pass | Pass | Testing strategy in R23 and quickstart |

**Result**: PASS. There are no unjustified violations; the justified deviations are listed under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── core-extension-points.md
│   ├── inbound-email.md
│   ├── outbound-email.md
│   ├── portal-http.md
│   └── agent-api.md
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
Gemfile / Gemfile.lock                       # + prawn (require: false)
lib/email/receiver.rb                        # + :email_receiver_destination_handler modifier, public helpers
lib/final_destination.rb                     # + private_network_host: option (first hop only)
lib/final_destination/http.rb
lib/final_destination/ssrf_detector.rb
spec/lib/email/receiver_spec.rb              # + extension point specs
spec/lib/final_destination_spec.rb           # + private_network_host specs

plugins/discourse-support-desk/
├── plugin.rb                                # enabled_site_setting, engine, after_initialize wiring
├── config/
│   ├── settings.yml                         # support_desk category: enabled + hidden tuning (rate limits, max links)
│   ├── routes.rb                            # /support-desk (agent JSON), /support (portal), /api/support-desk (Kit), admin
│   └── locales/{server,client}.en.yml
├── db/migrate/                              # 17 tables (data-model.md)
├── vendor/fonts/                            # Noto Sans regular/bold for PDFs
├── app/
│   ├── controllers/discourse_support_desk/
│   │   ├── tickets_controller.rb, notes_controller.rb, macros_controller.rb, ...
│   │   ├── portal_controller.rb, portal_sessions_controller.rb, ratings_controller.rb
│   │   ├── admin/desks_controller.rb
│   │   └── api/{tickets,notes,macro_applications}_controller.rb   # JsonApiKit::BaseController
│   ├── resources/discourse_support_desk/    # Kit resources
│   ├── models/discourse_support_desk/       # Desk, Ticket, Participant, Note, TicketEvent, Macro, SlaRule, ...
│   ├── serializers/discourse_support_desk/
│   ├── services/discourse_support_desk/     # CreateDesk, UpdateTicket, ApplyMacro, CreateNote, ...
│   ├── jobs/{regular,scheduled}/discourse_support_desk/
│   │   # SendPortalSignInLink, SendAddedParticipantEmail, SendSolvedEmail, CaptureLinkedFile,
│   │   # ConvertConversations, SlaSweep (every 5 min), CleanupPortalTokens
│   ├── mailers/discourse_support_desk/desk_mailer.rb
│   └── views/{layouts/support_desk_portal.html.erb, discourse_support_desk/portal/*.html.erb, desk_mailer/*}
├── lib/discourse_support_desk/
│   ├── engine.rb
│   ├── desk_guardian.rb
│   ├── inbound/{router.rb, classifier.rb, reference_matcher.rb, command_parser.rb, participant_collector.rb}
│   ├── placeholder.rb, transcript_renderer.rb, sla_calculator.rb, file_fetcher.rb
│   └── automation_integration.rb
├── assets/
│   ├── javascripts/discourse/
│   │   ├── support-desk-route-map.js        # group tab /g/:name/desk/*
│   │   ├── initializers/                    # outlets, composer note toggle, admin nav
│   │   ├── routes/, templates/ (.gjs), components/ (ticket-sidebar, activity-panel, macro-form, ...)
│   │   └── admin/ (desk config pages)
│   └── stylesheets/                         # BEM: .support-desk-sidebar__…, portal.scss
├── spec/
│   ├── fabricators/, models/, services/, requests/, jobs/, lib/
│   ├── integration/inbound_email_spec.rb    # .eml fixtures under spec/fixtures/emails/
│   ├── integration/customer_output_leak_spec.rb
│   └── system/ (+ page_objects/)
└── test/javascripts/{components,acceptance}/
```

**Structure Decision**: This is a single bundled plugin following the `plugins/boards` layout: Rails engine, Zeitwerk-autoloaded `app/`, `lib/` for non-AR domain code, Ember extensions under `assets/javascripts/discourse`. It makes three generic, minimal core changes (receiver handler, `FinalDestination` per-request private host, `prawn` gem), specified in [contracts/core-extension-points.md](./contracts/core-extension-points.md). The portal lives in the same plugin but renders via its own ERB layout.

## Phase overview (for /speckit-tasks)

| Phase | Scope | Stories |
|-------|-------|---------|
| Foundation | Core extension points + specs; plugin skeleton, settings, migrations, models, DeskGuardian; admin desk CRUD | US9 (create) |
| Ticketing core | Inbound router (classification, threading, references, new tickets, numbering), subject modifier, ticket sidebar, notes and timeline, status/priority/assign services | US1, US2 |
| Agent email | Verified-agent detection, command parser, held messages | US3 |
| Portal | Login tokens, sessions, list/ticket/reply/solve, upload proxy, rate limits, caching headers | US4 |
| Macros & SLA | Macro CRUD, ApplyMacro, grantable groups, SLA calculator, sweep, SLA rules | US5 |
| Participants | Collector, added-participant email, removal | US6 |
| Solve | Transcript renderer, solved email, ratings, reopen/auto-close, follow-up tickets | US7 |
| Files | FileFetcher, capture job, retries, private hosts admin | US8 |
| Settings, API, dashboard | Lead settings, bulk conversion, Kit resources and scopes, dashboard, automation trigger, search filter | US9 (settings), FR-053, FR-056, FR-057 |
| Hardening | Leak test suite, load test, lint | SC-003, SC-006, SC-007 |

## Risks

- **Receiver extraction**: making receiver helpers public and extracting `create_post_from_email` risks regressions in core email. Mitigation: pure refactor commit first, with the full `spec/lib/email` suite green before any desk code.
- **Sender authentication availability**: sites without `email_in_authserv_id` cannot run shared-address agent commands (by design). Mitigation: a warning on the desk admin page, and per-agent reply addresses as the primary path.
- **JSON:API Kit gaps** (e.g. create-only resources): fall back to plugin controllers and escalate to `@discourse/dev-xp`; never patch the Kit.
- **PDF font coverage** (CJK): documented v1 limitation; fallback glyph replacement.
- **Assign coupling**: depends on discourse-assign events and settings; when assign is disabled the desk falls back to storing the assignee locally.
- **(confirm)** items in research: holding (not bouncing) failed-auth mail, extra grantable-group exclusions, the size-cap override for captures, and the non-Ember portal.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Core change in `Email::Receiver` (new modifier + public helpers) | Desk threading, agent verification, held mail and participant rules contradict the current group branch, and the receiver has no hooks | `prepend` on private methods is brittle and misses the reply-key and forwarded branches; post-hoc fixes act after wrong participants and emails already exist |
| Core change in `FinalDestination` (`private_network_host:`) | FR-036 needs per-desk, per-host private access that never extends to redirects or metadata | `allowed_internal_hosts` is site-wide and skips IP checks entirely; a plugin HTTP client would duplicate security-critical SSRF code, against CLAUDE.md |
| New core gem `prawn` | FR-048/FR-049 require PDF transcripts and no generator exists | Headless Chrome/wkhtmltopdf need system binaries missing from the standard image; HTML transcripts are out of scope |
| Portal rendered with ERB instead of ui-kit Ember components (G5) | The portal must work on `login_required` sites, show no forum UI, never boot the forum client for a portal identity, and meet p95 < 300 ms | An Ember route with hidden chrome boots the full forum client and current-user preload, and interacts with client-side login redirects |
| Notes and timeline stored outside `posts` | Whisper visibility is site-wide and cannot be scoped to one desk without changing site-wide behaviour (FR-023) | Whisper posts plus Guardian/TopicView overrides would need patching many core read paths, and any one missed path leaks notes |

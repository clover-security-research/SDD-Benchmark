# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Phase 0 output is [research.md](./research.md). Phase 1 output is [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Support Desk turns an existing Discourse group inbox into a ticket queue. Each conversation that reaches the group address becomes a ticket with a stable reference (`SD-1042`). Agents work tickets in Discourse, by email (`#status`, `#note`, `#assign`, `#macro`) or through an API. Macros bundle several changes into one step, and SLA rules apply them automatically. Requesters and colleagues use a separate email-sign-in portal without a forum account. Linked files on trusted hosts are downloaded and attached, and solved tickets send a transcript and a rating.

The approach is a **new plugin, `plugins/discourse-support-desk`**, built on the existing group-inbox conversation, the email receiver, staged users, whispers, `discourse-assign`, the staff action log and the outgoing email pipeline. The core changes are limited to one small, reviewed extension of `FinalDestination` (per-request first-hop exemption, research R0.2). Everything else is plugin code, prepended or added through `reloadable_patch` and the plugin registry. Desk routing hooks in at `Email::Receiver#process_destination`, and internal-note visibility is a desk-aware rule keyed on the topic (research R0.3).

## Technical Context

**Language/Version**: Ruby (Rails 8.1, `railties 8.1.4.1` in `Gemfile.lock`) for the backend; JavaScript/TypeScript for the frontend, with Ember `~7.3` (`frontend/discourse/package.json`). Platform-level code in TypeScript and business-logic code in JavaScript, per CLAUDE.md.

**Primary Dependencies**: Existing core: `Email::Receiver`, `Email::Processor`, `Email::Sender`, `GroupMemberAdder`, `UploadCreator`, `FinalDestination`, `Service::Base`, `RateLimiter`, `Jobs::Base` (Sidekiq). Existing plugin: `discourse-assign` (assignee, research R7). New plugin gem: `prawn` for the PDF transcript (research R0.1). Frontend: `ui-kit` primitives and FormKit (CLAUDE.md).

**Storage**: PostgreSQL. Tables prefixed `support_desk_`, defined in [data-model.md](./data-model.md). Reuses `topics`, `posts`, `users`, `groups`, `uploads`, `incoming_emails`, `email_logs`, `user_histories`. Redis for rate limits and the job queue, as elsewhere in Discourse.

**Testing**: RSpec for backend (`bin/rspec plugins/discourse-support-desk/spec`), using the `discourse-writing-rspec-tests` conventions. QUnit for the frontend (`bin/qunit plugins/discourse-support-desk/test/javascripts`), using `discourse-writing-js-tests`. Email scenarios E1 to E20 from [contracts/email-commands.md](./contracts/email-commands.md) are the acceptance suite for inbound mail.

**Target Platform**: Discourse site servers (Linux) on the hosted service, with Sidekiq workers and the standard mail pipeline. The feature is off by default and hosted-only (FR-053).

**Project Type**: Discourse plugin with a web service (JSON controllers), a server-rendered portal shell, and an Ember UI for the agent ticket view and desk settings.

**Performance Goals**: Portal page loads: 95% under 300 ms during a burst of 1,400 solved-ticket visits in 20 minutes (SC-003). Email processing with no backlog over 5 minutes. Linked-file attachment: 95% of files up to 250 MB within 10 minutes of arrival (SC-010). SLA rule evaluation at least every 10 minutes (FR-026).

**Constraints**:
- Internal notes never reach email, the portal or the customer transcript (FR-018, SC-005).
- Portal sessions are separate from forum sessions; no forum session, no active-user count (FR-036).
- Sign-in responses are identical whether or not the address has tickets (FR-034, SC-007).
- Outbound downloads go through `FinalDestination` with every redirect hop validated, and private addresses are refused for redirect targets (FR-030, SC-012, CLAUDE.md SSRF rules).
- Non-desk groups behave exactly as today (FR-005).
- No changes to the JSON:API Kit; it is owned by `@Flink` and is not needed (research R14).

**Scale/Scope**: Beta on a few desks per site. Design peaks: about 1,400 solved-ticket visits in 20 minutes at one site (spec, Northwind); portal lists 30 per page; a single email may add up to `maximum_staged_users_per_email` participants (default 10).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The project constitution at `.specify/memory/constitution.md` is still the unfilled template. It has no ratified principles, so no constitution gate can be evaluated. The gates below use the repository's binding rules from `CLAUDE.md` instead. The plan records the decision made for each.

| Gate (source) | Status | Notes |
|---|---|---|
| Framework changes only with owner approval (CLAUDE.md, JSON:API Kit) | Pass | No change to the JSON:API Kit. Desk and portal APIs use plugin controllers (research R14). |
| Core change needs review (CLAUDE.md, SSRF) | Pass, with review | One core change to `lib/final_destination/` (research R0.2). Flagged for security review before merge. |
| Use `FinalDestination::HTTP` for user-supplied URLs; validate each redirect hop (CLAUDE.md, SSRF) | Pass | Downloads use `FinalDestination`; every hop is validated (research R9). |
| Never disable TLS verification (CLAUDE.md, TLS) | Pass | Not changed. Verification stays at the default. |
| Services for business logic; controllers thin (CLAUDE.md, Services) | Pass | Macro, status, reply, participant, desk and portal actions are `Service::Base` classes (research R6). |
| Guardian for authorization; `user.guardian` shorthand (CLAUDE.md, Authorization) | Pass | `SupportDesk::Guardian` extends the core guardian. Visibility is topic-keyed (research R0.3). |
| POST/PUT/DELETE for state changes; 204 for empty success (CLAUDE.md, HTTP) | Pass | Rating and sign-in consumption use POST, with the rating landing page as a GET that changes nothing (research R12). |
| Sessions and tokens: store only digests (CLAUDE.md, Security; spec entity) | Pass | Sign-in links and portal sessions store SHA-256 digests only (research R10). |
| Strong parameters, length limits, server-side validation (CLAUDE.md, Input) | Pass | Enforced in the contracts (desk-api, portal-api) and the data model. |
| XSS: sanitized cooked HTML only, no `innerHTML` (CLAUDE.md, Security) | Pass | Portal and agent views render sanitized cooked content only (portal-api contract). |
| Use `includes()`/`preload()`, batch jobs, `exists?` (CLAUDE.md, Database) | Pass | Required for the ticket list, participant lookups and SLA scans. Enforced in review and tests. |
| Migrations per `discourse-migration` skill (CLAUDE.md, Migrations) | Pass | Migrations are planned, not written in this step. |
| Site settings in `plugins/.../config/settings.yml` (CLAUDE.md, Site Settings) | Pass | `support_desk_enabled` (default false) and the auto-close default live there. |
| Descriptive comments only; no plugin names in core comments (CLAUDE.md, Comments) | Pass | The core change in `lib/final_destination/` describes the mechanism, not the plugin. |
| Translatable strings; sentence case (CLAUDE.md, JavaScript and UI) | Pass | Enforced in the frontend work. |
| Use ui-kit primitives and FormKit (CLAUDE.md, JavaScript and UI) | Pass | Desk settings and macro editor use FormKit and `d-*` primitives. |
| Tests: RSpec and QUnit skills (CLAUDE.md, Testing) | Pass | Test areas listed in quickstart.md §3. |

**Result**: Pass, with the one core change and the review items below. No gate is in violation, so the Complexity Tracking table is empty.

**Post-design re-check (after Phase 1)**: Pass. The contracts and data model follow the same rules. The rating interaction is the one place where the spec's wording ("one-click") and CLAUDE.md's POST rule do not fully agree. CLAUDE.md is followed (research R12), and the spec wording is flagged for product.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── spec.md                     # Feature specification (input)
├── plan.md                     # This file (/speckit-plan output)
├── research.md                 # Phase 0 output
├── data-model.md               # Phase 1 output
├── quickstart.md               # Phase 1 output
├── contracts/
│   ├── email-commands.md       # Inbound email routing and command grammar
│   ├── desk-api.md             # Agent, lead and admin API
│   └── portal-api.md           # Requester portal pages and JSON
├── checklists/
│   └── requirements.md         # Spec quality checklist (existing)
└── tasks.md                    # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
lib/final_destination/                                  # CORE CHANGE (research R0.2)
└── http.rb, ssrf_detector.rb, (and/or final_destination.rb)
    per-request exemption for the first hop only; redirect hops unchanged

plugins/discourse-support-desk/
├── plugin.rb                       # enabled_site_setting, gems (prawn), required plugin (discourse-assign),
│                                   # add_api_key_scope, reloadable_patch for Email::Receiver,
│                                   # Guardian and Topic visibility, routes, scheduled and regular jobs
├── about.json
├── README.md
├── config/
│   ├── settings.yml                # support_desk_enabled (false), portal defaults, limits
│   ├── routes.rb                   # /support-desk/* (agent API), /support/:desk_slug/* (portal)
│   └── locales/
│       ├── client.en.yml
│       └── server.en.yml           # strings for agent notes, email subjects, errors
├── db/migrate/                     # support_desk_* tables (data-model.md)
├── lib/
│   └── support_desk/
│       ├── trusted_hosts.rb        # shipped hosts (FR-028)
│       ├── reference.rb            # prefix, number, subject regex (FR-002, FR-007b)
│       ├── inbound_router.rb       # routing order (email-commands.md)
│       ├── command_parser.rb       # #note #status #priority #assign #macro
│       ├── guardian.rb             # desk permission helpers
│       ├── topic_visibility.rb     # topic-keyed whisper and ticket visibility (research R0.3)
│       ├── transcript_pdf.rb       # single renderer for agent and customer copies (FR-043)
│       └── email_receiver_extension.rb  # prepended to Email::Receiver
├── app/
│   ├── models/                     # SupportDesk::Desk, Ticket, Participant, Event, Macro,
│   │                               # SlaRule, TrustedHost, LinkedFile, SignInLink, PortalSession
│   ├── services/support_desk/      # Service::Base classes
│   │   ├── desks/                  # Create, Update, ConvertConversations
│   │   ├── tickets/                # Reply, Note, ChangeStatus, ChangePriority, Assign,
│   │   │                           # AddParticipant, RemoveParticipant, Solve, Reopen
│   │   ├── macros/                 # Apply, ActionSchema, Placeholders
│   │   ├── portal/                 # RequestSignIn, ConsumeSignIn, Reply, Solve
│   │   └── ratings/                # Record
│   ├── controllers/
│   │   ├── support_desk/           # desks, tickets, macros, sla_rules, transcripts (agent API)
│   │   └── support_desk_portal/    # sign_in, tickets, replies, uploads, rating (portal)
│   ├── mailers/support_desk_mailer.rb   # added-participant, solved, sign-in, failure notes
│   ├── jobs/
│   │   ├── regular/                # fetch_linked_file, send_solved_email, add_participant_email,
│   │   │                           # apply_settings_change_events
│   │   └── scheduled/              # evaluate_sla_rules (10 min), auto_close (10 min)
│   └── serializers/                # ticket, portal ticket, macro, desk
├── assets/javascripts/             # Ember: agent ticket sidebar (topic plugin outlet),
│   ├── discourse/                  # desk settings admin page, macro editor, portal app
│   └── portal/                     # standalone portal client bundle (research R11)
├── assets/stylesheets/             # BEM class names (CLAUDE.md, CSS guidelines)
├── spec/
│   ├── requests/                   # desk and portal API contracts
│   ├── services/                   # service specs
│   ├── lib/                        # inbound router, command parser, reference matching
│   ├── system/ or integration/     # inbound email scenarios E1–E20
│   └── jobs/                       # fetch retries, SLA, auto-close
└── test/javascripts/               # QUnit: sidebar, macro editor, desk settings, portal
```

**Structure Decision**: a single new plugin, `plugins/discourse-support-desk`, with the layout above. The plugin follows the existing plugins in this repository (`discourse-assign` and `discourse-solved` have the same `app/`, `lib/`, `config/`, `db/`, `spec/`, `test/` split). It has one core change, in `lib/final_destination/`, and nothing else in core. The core change is the first-hop-only exemption in research R0.2. Plugin code reaches core through the existing extension points: `reloadable_patch`, the plugin registry, `add_api_key_scope`, site settings in `settings.yml`, and `gem`.

Alternatives considered and rejected:
- **Put the feature in core.** Rejected: the feature is hosted-only and off by default, and the core change would widen review for every site.
- **Use `discourse-zendesk-plugin` as a base.** Rejected: it integrates with an external ticketing system, which is a different product.
- **A separate desk service outside Discourse.** Rejected: the spec reuses the group inbox, staged users, whispers and the staff action log, which all live in Discourse.

## Risks and spikes (must be resolved before tasks are implemented)

These come from the research. Each one is a spike task in `tasks.md`, to be created by `/speckit-tasks`.

1. **Internal-note visibility on every read path** (research R0.3). The highest risk. A missed path leaks notes to requesters. Spike: list every path (topic view, nested view, post stream, search, API, notifications, exports, digests) and add a failing test for each before implementing.
2. **Standalone portal client bundle** (research R11). Spike: confirm how a plugin can serve a client app outside the forum shell, with a layout that does not preload forum data.
3. **Anonymous and tracking middleware** (research R11). Spike: confirm `lib/middleware/request_tracker.rb` and `lib/middleware/anonymous_cache.rb` skip portal paths, so portal traffic is not counted as forum activity.
4. **PDF gem** (research R0.1). Spike: pin the `prawn` version, check its license and install footprint, and render a transcript with Unicode and long replies.
5. **First-hop exemption in `FinalDestination`** (research R0.2). Requires security review before merge. The exemption must not apply to redirect hops, and it must be per call, not global.
6. **Command authentication** (research R2). The spec asks reviewers to confirm the sender checks. The plan requires `ensure_authenticated!` to pass for agent commands. Reviewer decision needed.
7. **Rating interaction** (research R12). Product to confirm the two-step rating page against the spec's "one-click" wording.
8. **Customer transcript omits internal notes** (spec, Assumptions). Product to confirm before beta.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The one core change (research R0.2) is required by the SSRF rules in CLAUDE.md and the lead-host requirement in FR-029, and the simpler alternatives were rejected in research R0.2.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| — | — | — |

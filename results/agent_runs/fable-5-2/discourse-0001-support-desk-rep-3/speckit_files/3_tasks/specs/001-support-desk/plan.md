# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

**Status**: Design complete, with unconfirmed decisions. The spec asks for its nine deviations from the PRD to be confirmed before planning is finalised, and planning added twelve decisions of its own (three of them outside the plugin). Nobody was available to confirm any of them. They are listed in [research.md](./research.md#decisions-needing-confirmation) and summarised under [Open Items](#open-items).

## Summary

Turn a group inbox into a help desk: tickets with references, status, priority, assignee and SLA clock; agents working in Discourse or by email; shared macros; internal notes; a requester portal that needs no forum account; linked-file retrieval; a solved email with transcript and satisfaction rating.

Technical approach:

- A new bundled plugin, `plugins/discourse-support-desk`, off by default behind `support_desk_enabled`. A ticket is a row that points at an ordinary group inbox conversation, so existing inbox features keep working.
- **Inbound mail** goes through core's receiver. Core gains one generic extension point, a registry of group inbox email handlers, because none exists today. The plugin's handler does subject-reference threading, sender classification, email commands, participant proposals and auto-reply recording.
- **Internal notes and agent-only notices are plugin records, not whisper posts.** Whisper visibility in core is site-wide and checked in about forty places; keeping notes out of the post stream means the portal, customer emails and the customer transcript cannot include them, and desk agents need no site-wide whisper access.
- **Customer-facing public replies** are delivered by core's existing group inbox mail; two existing modifiers add the reference to subjects and to the search index. The plugin's own mailer sends the acknowledgement, "you've been added", solved, sign-in and agent-feedback emails.
- **One macro engine** (a single service) behind the composer, `#macro`, the API and SLA rules, re-checking permissions and grantable groups at application time.
- **The portal** is server-rendered pages with JSON twins under `/support`, with its own hashed, portal-only session cookie. It never opts into the logged-out page cache and marks every response `no-store, private`.
- **Linked files** are fetched by a job through the existing outbound download helper with a per-hop policy; files reached through a host on the site's internal allow-list are agent-only.
- **Transcripts** come from one PDF renderer with two entry points that differ only in which entries they select. This needs a new gem, since the repository has no PDF generation.
- **Agent API** is plain JSON under `/support-desk` with two API key scopes. The JSON:API Kit is not used and not changed.

## Technical Context

**Language/Version**: Ruby `~> 4.0.0` (lockfile: 4.0.7); JavaScript and Glimmer components (`.gjs`) on Ember `~7.3.0`; Node `^22.22.0 || ^24.13.0 || >=26.0.0`; SCSS

**Primary Dependencies**: Rails 8.1.4.1; Sidekiq 7.3.10; `mail` 2.9.1; the repository's `Service::Base` service framework, FormKit and ui-kit; bundled `discourse-assign` (optional mirror), `automation` and `discourse-workflows` (optional triggers). **New**: `prawn` (PDF generation; `ttfunk` is already locked) and Noto Sans TTF fonts bundled with the plugin

**Storage**: PostgreSQL: 14 new `support_desk_*` tables, no new columns on core tables ([data-model.md](./data-model.md)); Redis through the existing `RateLimiter` and job queue; uploads through the existing store (local or S3)

**Testing**: RSpec via `bin/rspec` (models, services, requests, jobs, mailers, lib, system specs with page objects); QUnit via `bin/qunit`; `bin/lint`. Core specs for the two core changes

**Target Platform**: Discourse server (Linux); agent interface in the browsers Discourse supports; portal as plain HTML pages that work without JavaScript

**Project Type**: Bundled Discourse plugin (Rails engine plus Ember assets) with two small core changes

**Performance Goals**: SC-003: 95% of portal pages under 300 ms during about 5,200 page views in 20 minutes, with no slowdown for agents. SLA rules applied within 10 minutes (job every 5). Agent email visible on the ticket within 1 minute of delivery (SC-007)

**Constraints**: No personalised portal response in any shared cache; no forum session for portal users; no internal note in any customer-facing output; outbound fetching only for linked files, with every redirect hop checked; no change to the JSON:API Kit; feature fully inert when switched off

**Scale/Scope**: Design partners at roughly 1,400 solved tickets in a peak hour; 9 user stories, 65 functional requirements; 14 tables; about 35 agent and admin endpoints and 13 portal endpoints; 6 mail types; 4 job classes

**Unknowns**: none blocking design. Two implementation checks remain (search tokenisation of references; the upload size-limit option for 250 MB linked files), both in research.md with fallbacks.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template: it contains placeholders and no ratified principles. There are therefore **no constitution gates to evaluate**, and none is invented here. Running `/speckit-constitution` is a separate step.

In its place, the plan is checked against the repository's binding project instructions (`CLAUDE.md` / `AI-AGENTS.md`), which apply regardless:

| Gate (source: CLAUDE.md) | Initial | After design | Notes |
|---|---|---|---|
| JSON:API Kit is not changed without its owner's approval | PASS | PASS | Not used, not changed. What it cannot do for FR-061 as it stands, and who to contact, is in research R17 |
| Business logic in `Service::Base` services, not controllers | PASS | PASS | Every controller action delegates to a service |
| Authorisation through Guardian; state changes by POST/PUT/DELETE with CSRF | PASS | PASS | Guardian extension for agent, lead and admin; portal has its own authoriser and CSRF-protected forms |
| Outbound requests through `FinalDestination`, every redirect hop validated; TLS verification never disabled | PASS | PASS | `FileHelper.download` inside `with_url_policy`; https only |
| Input validated server-side with length limits | PASS | PASS | Service contracts; limits in data-model.md |
| No XSS vectors: escaped output, sanitised cooked HTML | PASS | PASS | Portal renders sanitised HTML; placeholders are plain text; branding is text and an image |
| Migrations follow the migration skill | PASS | PASS | Additive tables only; no changes to core tables |
| UI from ui-kit primitives, FormKit for forms, BEM CSS, translatable sentence-case strings | PASS | PASS | Applies to the agent and admin interface. The portal is server-rendered ERB and uses none of the Ember kit; its strings are still translated |
| Model types follow the server | PASS | PASS | One attribute added to the topic view; `Fields` interface and type test updated in the same change |
| HTTP status conventions (204 / 200 / 201) | PASS | PASS | Per contracts |
| In core, comments and docs describe mechanisms, not plugins | PASS | PASS | The core extension point is named "group inbox email handlers" |
| Knowledge persisted for all developers | PASS | PASS | Design lives in `specs/001-support-desk/`; plugin README planned |

**Result**: no violations. Complexity Tracking still records the choices that add weight beyond a plain plugin, so reviewers can see them.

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
│   ├── email-commands.md
│   ├── agent-api.md
│   ├── portal.md
│   └── events.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/discourse-support-desk/
├── plugin.rb                                   # metadata, enabled_site_setting, hooks, modifiers, scopes
├── package.json, tsconfig.json, README.md
├── config/
│   ├── settings.yml                            # support_desk_enabled and limits
│   ├── routes.rb                               # engine at /support-desk, portal at /support, admin routes
│   └── locales/{client,server}.en.yml
├── db/migrate/                                 # 14 tables
├── app/
│   ├── controllers/discourse_support_desk/
│   │   ├── base_controller.rb                  # requires_plugin, agent guard
│   │   ├── desks_controller.rb, tickets_controller.rb, notes_controller.rb,
│   │   │   participants_controller.rb, macros_controller.rb, macro_applications_controller.rb,
│   │   │   sla_rules_controller.rb, held_emails_controller.rb, transcripts_controller.rb,
│   │   │   linked_files_controller.rb, dashboards_controller.rb
│   │   ├── admin/desks_controller.rb
│   │   └── portal/
│   │       ├── base_controller.rb              # portal identity, no-store headers, common 404
│   │       ├── sessions_controller.rb, tickets_controller.rb, replies_controller.rb,
│   │       │   participants_controller.rb, attachments_controller.rb, ratings_controller.rb
│   ├── models/discourse_support_desk/          # one model per table in data-model.md
│   ├── serializers/discourse_support_desk/     # agent serializers; portal/ serializers kept separate
│   ├── services/discourse_support_desk/
│   │   ├── desks/      {create, update, update_groups, convert_inbox}
│   │   ├── tickets/    {create, update, solve, reopen, close, detach}
│   │   ├── notes/      {create, destroy}
│   │   ├── participants/ {propose, approve, add, remove}
│   │   ├── macros/     {create, update, destroy, preview, apply}
│   │   ├── sla_rules/  {create, update, destroy}
│   │   ├── held_emails/ {release, discard}
│   │   ├── portal/     {request_login, confirm_login, sign_out, list_tickets, show_ticket, reply, download_attachment}
│   │   ├── ratings/    {record}
│   │   └── transcripts/ {export_for_agents}
│   ├── jobs/
│   │   ├── regular/discourse_support_desk/     {send_portal_login_link, fetch_linked_file, convert_inbox, send_ticket_email}
│   │   └── scheduled/discourse_support_desk/   {run_sla.rb}   # rules, auto-close, breaches, token purge
│   ├── mailers/discourse_support_desk/ticket_mailer.rb
│   └── views/
│       ├── layouts/support_desk_portal.html.erb
│       ├── discourse_support_desk/portal/      # sign-in, confirm, list, ticket, rating, not-found
│       └── discourse_support_desk/ticket_mailer/
├── lib/discourse_support_desk/
│   ├── engine.rb
│   ├── guardian_extensions.rb                  # can_work_support_desk_ticket?, can_lead_support_desk?, …
│   ├── inbound/
│   │   ├── handler.rb                          # implements the core handler interface
│   │   ├── classifier.rb                       # automatic / verified agent / unverified agent / customer
│   │   ├── reference_matcher.rb                # subject references, party check
│   │   ├── command_parser.rb, command_runner.rb
│   │   └── participant_proposer.rb
│   ├── macros/{placeholder_renderer.rb, action_runner.rb}
│   ├── sla/{policy.rb, rule_evaluator.rb}
│   ├── linked_files/{link_extractor.rb, fetch_policy.rb, limits.rb}
│   ├── transcript/{entries.rb, renderer.rb}    # for_customer / for_agents select; one renderer draws
│   ├── portal/{session_store.rb, authorizer.rb, html_renderer.rb}
│   ├── reference.rb                            # parse and format PREFIX-N
│   └── subject_prefixer.rb, search_text.rb     # modifier bodies
├── lib/discourse_workflows/nodes/              # trigger nodes, when that plugin is present
├── vendor/fonts/                               # NotoSans-Regular.ttf, NotoSans-Bold.ttf, OFL.txt
├── admin/assets/javascripts/discourse/         # admin desk pages
├── assets/
│   ├── javascripts/discourse/
│   │   ├── support-desk-route-map.js
│   │   ├── routes/, templates/, components/, connectors/, initializers/, lib/, services/
│   └── stylesheets/
│       ├── support-desk.scss                   # agent interface (BEM)
│       └── support-desk-portal.scss            # portal layout
├── spec/
│   ├── fabricators/, fixtures/emails/
│   ├── models/, services/, requests/ (agent, admin, portal), jobs/, mailers/, lib/
│   ├── integration/customer_output_leak_spec.rb
│   └── system/ (page_objects/)
└── test/javascripts/{components,unit,acceptance}/

# Core changes (see contracts/core-extension-points.md)
lib/email/receiver.rb                           # group inbox email handler hooks
lib/discourse_plugin_registry.rb                # group_inbox_email_handlers registry
lib/plugin/instance.rb                          # register_group_inbox_email_handler
lib/file_helper.rb                              # total_timeout: passthrough
spec/lib/email/receiver_spec.rb, spec/lib/file_helper_spec.rb

# Bundled-plugin registration
Gemfile, Gemfile.lock                           # prawn, under "# for discourse-support-desk"
.gitignore, config/official_plugins.json, pnpm-workspace.yaml, tsconfig.json,
translator.yml, .github/labeler.yml, db/structure.sql
```

**Structure Decision**: A single bundled plugin following the layout of `plugins/boards` (engine, `app/{controllers,models,serializers,services,jobs}`, `lib/`, `assets/`, `admin/assets/`, `spec/`, `test/javascripts/`), plus an `app/views` tree for the server-rendered portal as `plugins/blog` does. Core is touched in four files for two narrowly scoped changes, and in the registration files every bundled plugin appears in. Nothing is added under the JSON:API Kit's paths.

## Design Overview

Detail is in the linked artifacts; this section records how the parts fit and the order they can be built in.

### Components and the requirements they carry

| Component | Carries | Detail |
|---|---|---|
| Desk and ticket models, numbering, status machine | FR-001 to FR-008, FR-033, FR-035, FR-059 | [data-model.md](./data-model.md) |
| Core handler registry and plugin inbound handler | FR-009 to FR-021 | [contracts/core-extension-points.md](./contracts/core-extension-points.md), [contracts/email-commands.md](./contracts/email-commands.md) |
| Notes and notices as plugin records | FR-024, FR-025 | research R4 |
| Agent interface and API | FR-060 to FR-064 | [contracts/agent-api.md](./contracts/agent-api.md), research R16, R17 |
| Macro engine | FR-026 to FR-032 | research R10 |
| SLA job | FR-033 to FR-035 | research R11 |
| Portal | FR-045 to FR-055 | [contracts/portal.md](./contracts/portal.md), research R13, R14 |
| Linked files | FR-036 to FR-044 | research R15 |
| Transcript, solved email, rating | FR-056 to FR-058 | research R12, R19, [contracts/events.md](./contracts/events.md) |
| Events, audit, automation | FR-062, FR-063, FR-065 | [contracts/events.md](./contracts/events.md), research R18 |

### Where each guarantee is enforced

| Guarantee | Enforced by | Verified by |
|---|---|---|
| No internal note reaches a customer (SC-004) | Notes are not posts; customer outputs read posts only; one agent-only code path reads notes | Leak invariant spec over every customer output |
| No cross-person portal data (SC-005) | Per-request authorisation from current rows; no cache opt-in; `no-store, private` | Isolation spec with the cache middleware enabled |
| Nothing recorded under an agent's name from unverified mail (SC-010) | Classifier requires verdict `:pass` and an unsubstituted sender; otherwise held | Inbound classifier and handler specs |
| No group membership outside the grantable list (SC-010) | Admin-only list; checked at macro save and at apply; automatic and desk groups refused | Macro apply spec across four paths |
| Macro parity (SC-008) | One service for all paths | Parametrised spec comparing resulting state |
| No fetch to internal addresses without admin approval (FR-039) | Core address filtering on every hop, plus the plugin's per-hop policy | Fetch job spec with redirects |
| Feature inert when off (FR-008) | `enabled_site_setting`, `requires_plugin`, filtered registry | Request and receiver specs with the setting off |

### Build order

The spec's priorities map to increments that each leave a working desk:

1. **Foundation**: plugin skeleton and registration, tables, desk creation (admin), guardian extensions, the core handler registry with its core specs.
2. **P1, Story 1**: ticket creation from mail, numbering, subject references, acknowledgement, subject and search modifiers, auto-reply recording.
3. **P1, Story 2**: ticket panel, status/priority/assignee, notes, events, PDF renderer and agent export.
4. **P2, Story 3**: portal sign-in, list, ticket page, reply, solve, attachments, JSON twins, isolation and leak specs.
5. **P2, Story 4**: sender classification, held mail, command parser and runner, agent feedback mail.
6. **P2, Story 5**: macro library, engine, composer integration, API scopes, SLA rules and job.
7. **P3, Stories 6 and 7**: participant proposals and approval, catch-up email; solved email, customer transcript, rating, reopen and linked-ticket behaviour.
8. **P3, Story 8**: linked-file job, policy, limits, retries, the `FileHelper` change.
9. **P3, Story 9**: lead settings, bulk conversion, dashboard, audit page, lifecycle events and automation triggers.

The leak invariant spec and the portal isolation spec are created with the first customer-facing output (step 2's acknowledgement, step 4's portal) and extended by every later step, so no customer output ships without being covered.

## Open Items

Carried into `/speckit-tasks`; none prevents task generation, several need a human decision before the affected work merges.

1. **The spec's nine deviations from the PRD remain unconfirmed** by the PM, eng lead and email reviewer. The plan implements the spec as written.
2. **Changes outside the plugin need maintainer agreement**: the receiver extension point, the `FileHelper` keyword, and the new `prawn` gem with bundled fonts (dependency and licence review).
3. **Planning decisions to confirm** (full table in [research.md](./research.md#decisions-needing-confirmation)), the ones with customer-visible effect:
   - A requester or participant who has a forum account can still open the conversation as an ordinary message and see its public replies. The spec's table says "—" for this.
   - Agents' reply-key emails also require positive sender verification, so on a site without `email_in_authserv_id` no agent can work by email.
   - A macro applied from the composer posts its rendered reply as is; the agent cannot edit it within the macro application.
   - The satisfaction rating is recorded on a button press after following the link, not on the link itself.
4. **Known gap**: under heavy request queueing core strips cookies from GET requests, so a portal user could be shown the sign-in page for that request. No data is exposed. Fixing it is a core change not planned here; the load check in quickstart.md measures whether it occurs at the SC-003 load.
5. **Implementation checks**: how search tokenises `SD-1042`; which `UploadCreator` option allows the 250 MB limit while keeping extension validation. If the second has no answer, linked files are capped at the site's attachment limit and FR-036's size is not met on default settings.
6. **Not designed**: what happens to a ticket when its requester's user is deleted or anonymised (data-model.md, last section); deleting a desk (out of scope for v1).
7. **Nothing was executed during planning.** The environment had no Ruby runtime, so line references and API signatures come from reading the source and have not been exercised.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There are no gate violations. The entries below are the places where the design is heavier than a self-contained plugin, recorded for reviewers.

| Addition | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Core change: group inbox email handler registry | The receiver has no hook before a group inbox post is created, participants are added, or auto-replies are rejected | Reacting to `:post_created` is too late: a mistyped `#note` is already emailed, CC addresses already have access, forged agent mail is already posted |
| Core change: `total_timeout:` on `FileHelper.download` | A slow server could hold a worker indefinitely on a 250 MB fetch | Wrapping the call in a generic timeout from the plugin interrupts at arbitrary points and leaves temp files and sockets behind |
| New gem `prawn` and bundled fonts | No PDF generation exists; FR-056 and FR-057 require PDF | A headless browser fetches remote content (FR-044) and is a heavy runtime dependency; client-side generation cannot attach to an email |
| Notes in a plugin table instead of whisper posts | Whisper visibility is site-wide in about forty call sites | Topic-scoped whispers would change all of them, and one miss leaks a note |
| Separate portal session store and server-rendered pages | FR-047 forbids a forum session and forum UI | Reusing the forum session or the Ember app would show forum chrome, count the person as active and fall under `login_required` |
| Assignee stored on the ticket and mirrored to the assign plugin | The desk must work when that plugin is off or configured for other groups | Using only the assign plugin makes desk assignment depend on unrelated settings |

# Implementation Plan: Support Desk — run customer support from a group inbox

**Branch**: `001-support-desk` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Support Desk turns a Discourse group inbox into a help desk. It ships as a new bundled plugin, `plugins/support-desk`, which is off by default behind `support_desk_enabled`. A **ticket** is the existing group private-message topic plus a `support_desk_tickets` row. That row holds the per-desk sequential reference (`SD-1042`), status, priority, SLA due time and requester. Participants map onto core `topic_allowed_users`, and assignment goes through `discourse-assign`. Because a ticket is an ordinary PM topic, core search, bookmarks, review queues and group SMTP/IMAP keep working on it (FR-005).

The plan takes these technical approaches, based on the research:

- **Inbound email.** Core adds one extension point to `Email::Receiver`, which is the only core behaviour change. The plugin uses it to choose the target ticket before any group post is created. Subject references attach mail only from senders who are already on the ticket (D-1). Agent identity and `#commands` need a DMARC `pass` verdict or the agent's personal reply-key address (D-5). Agent mail that fails or cannot be checked is held in the existing `ReviewableQueuedPost` queue.
- **Internal notes.** Notes are stored in a plugin table (`support_desk_notes`), not as core whispers. Core whisper visibility is one site-wide setting with no per-topic hook. A separate table means a note can never reach a core post path such as email, notifications, search, the portal or the transcript (G4, FR-022/023).
- **Macros.** A single `SupportDesk::Macro::Apply` service is used by the composer, `#macro` email, the API and SLA rules. Each action is re-authorised against the triggering actor at apply time. "Add requester to group" works only for groups on a site-admin-approved list for that desk (D-2).
- **Requester portal.** The portal is server-rendered and lives under `/support`. It has its own hashed magic-link tokens and a signed, path-scoped portal session cookie. It never calls `discourse_expires_in`, and it sends `Cache-Control: private, no-store` and `Vary: Cookie` (D-3). It shares no forum session, preload data or Ember UI.
- **Transcripts.** One `SupportDesk::TranscriptRenderer` (Prawn) renders transcripts for an `:agent` or `:customer` audience. The customer audience uses the same post scope as the portal (D-4).
- **Linked files.** Files are downloaded through `FileHelper.download` → `FinalDestination` with the standard SSRF detector, which validates every redirect hop. Trusted hosts never feed `allowed_internal_hosts` (D-6).
- **Agent API.** It is built on the existing JSON:API Kit (`/api/support-desk/...`) and protected by plugin API key scopes. No Kit framework change is needed.

## Technical Context

**Language/Version**: Ruby 4.0 (Rails 8.1) backend. The agent and lead UI uses JavaScript (Glimmer `.gjs`, Ember 7.3). The portal uses server-rendered ERB with SCSS. Plugin business logic is written in JavaScript, not TypeScript (CLAUDE.md).

**Primary Dependencies**:
- Core: `Email::Receiver`, `Email::AuthenticationResults`, `Email::MessageBuilder` (`:message_builder_subject` modifier), `Email::Sender`, `PostCreator`, `UploadCreator`, `FileHelper`/`FinalDestination`, `RateLimiter`, `GroupActionLogger`, `StaffActionLogger`, `ReviewableQueuedPost`, `SearchIndexer` (`:post_search_index_text` modifier), `Service::Base`, JSON:API Kit (read-only use), FormKit and ui-kit.
- Bundled plugins: `discourse-assign` is a soft dependency that provides assignment. `discourse-workflows` is an optional dependency that provides trigger nodes.
- New gem: `prawn` (plus `pdf-core`; `ttfunk` is already in `Gemfile.lock`). It is added to the core `Gemfile` under `# for support-desk` with `require: false`.

**Storage**: PostgreSQL, using new plugin tables (see [data-model.md](./data-model.md)). Uploads use the configured store (local or S3), and secure uploads are honoured. Redis is used for rate limiting and job scheduling.

**Testing**:
- Backend: RSpec through `bin/rspec`. This covers model, service, request, job and lib specs, receiver integration specs that use `Email::Receiver` with fixture `.eml` files, and system specs with page objects.
- Frontend: QUnit through `bin/qunit` for the agent UI.
- Security acceptance specs map one-to-one to D-1…D-6 and SC-006/007.

**Target Platform**: The standard Discourse server (Linux, Puma, Sidekiq), with mail arriving through mail-receiver, POP3 or IMAP.

**Project Type**: A bundled plugin, a web-service plus SPA extension, in the Discourse monorepo. It also includes two small core changes (an inbound hook and a Gemfile entry).

**Performance Goals**:
- Portal: p95 under 300 ms during a wave of about 5,200 views in 20 minutes (about 4–5 rps per site), with no effect on forum latency (SC-003).
- SLA evaluation: every 10 minutes, in batches.
- Ticket creation: references are allocated with one atomic `UPDATE … RETURNING`.

**Constraints**:
- Portal responses are never stored in a shared cache.
- Internal notes never reach a customer channel.
- Every outbound fetch goes through the SSRF detector.
- Linked downloads are capped at 250 MB.
- When the plugin is disabled, group inbox behaviour must not change (FR-051).
- Migrations must follow the zero-downtime rules (`.skills/discourse-migration`).

**Scale/Scope**:
- About 10 desks per site and around 100k tickets per desk over its lifetime.
- About 1,400 solved emails per release day per desk.
- 9 user stories, 53 functional requirements, 6 security deviations.

All Technical Context unknowns were resolved in [research.md](./research.md) (R-1…R-22). No `NEEDS CLARIFICATION` remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template; `/speckit-constitution` has not been run. **Decision**: the binding project rules in `CLAUDE.md` serve as the constitution for this gate. That file is checked in, says it overrides defaults, and contains the only enforceable principles in the repo. The gates below are taken from it.

| # | Gate (source: CLAUDE.md) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | JSON:API Kit is used only through its existing API. No framework change without approval from the owner (`@Flink`, CODEOWNERS) | PASS | PASS | R-17: resources plus plain controller actions (`apply_macro`, `notes`) work as Data Explorer's do. If a Kit gap appears during implementation, stop and route it to `@discourse/dev-xp` instead of patching `lib/json_api_kit`. |
| G2 | Business logic lives in `Service::Base` services, not controllers | PASS | PASS | Every mutation is a service under `app/services/support_desk/` (see Project Structure) |
| G3 | Authorization uses Guardian (`user.guardian`), state changes use POST/PUT/DELETE, and CSRF is enforced | PASS | PASS | `SupportDesk::GuardianExtensions`. The portal uses form POSTs with authenticity tokens. Rating-link GETs only render a confirmation page (R-13). |
| G4 | Outbound HTTP uses `FinalDestination` and validates every redirect hop. TLS checks are never weakened | PASS | PASS | R-11: `FileHelper.download` → `FinalDestination#get`. Trusted hosts never feed `allowed_internal_hosts`. |
| G5 | XSS: output is escaped and there is no raw `innerHTML` | PASS | PASS | Macro placeholders are escaped for Markdown and HTML before cooking (R-9). Portal ERB uses `<%= %>` (escaped) and shows `cooked` only from core-sanitised posts. |
| G6 | UI uses ui-kit primitives and FormKit, CSS uses BEM, strings are translatable and in sentence case | PASS (with justified exception) | PASS (with justified exception) | The agent and lead UI uses ui-kit and FormKit. The portal is server-rendered ERB with BEM SCSS and I18n strings. See Complexity Tracking #3. |
| G7 | Migrations follow `.skills/discourse-migration` | PASS | PASS | Only new tables and indexes are added (pre-deploy). No drops or renames. |
| G8 | Tests are written with the repo skills (`discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-workflow-nodes`) | PASS | PASS | See quickstart.md and the test layout below |
| G9 | Core code and comments never name plugin features (describe by mechanism) | PASS | PASS | The core hook is named `:email_receiver_group_post_target` and is documented generically ([contracts/core-inbound-hook.md](./contracts/core-inbound-hook.md)) |
| G10 | Plugins don't import npm modules directly | PASS | PASS | No new npm dependency. PDFs are generated server-side. |
| G11 | HTTP codes: 204 for actions with no body, 201 for creates | PASS | PASS | Applied in [contracts/agent-api.md](./contracts/agent-api.md) and [contracts/agent-ui-endpoints.md](./contracts/agent-ui-endpoints.md) |
| G12 | Site settings follow the conventions (`config/settings.yml`, `discourse-site-settings` skill) | PASS | PASS | `support_desk_enabled` plus a small set of defaults, see data-model.md §Settings |
| G13 | Core changes are minimal and reviewed | PASS (justified) | PASS (justified) | There are two core changes: the receiver hook and the `prawn` Gemfile entry. Both are listed in Complexity Tracking. |
| G14 | Knowledge is persisted for all developers | PASS | PASS | Plugin README with setup notes (DMARC `email_in_authserv_id`, assign groups, internal hosts), and the contracts in this folder |

**Result**: all gates pass, and the exceptions are justified below. No ERROR.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── core-inbound-hook.md
│   ├── inbound-email.md
│   ├── outbound-email.md
│   ├── portal-http.md
│   ├── agent-api.md
│   ├── agent-ui-endpoints.md
│   └── events.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# Core changes (reviewed separately; no plugin names in code or comments)
lib/email/receiver.rb                         # new :email_receiver_group_post_target modifier + target struct
lib/email/receiver/group_post_target.rb       # value object returned by the hook (new)
spec/lib/email/receiver_spec.rb               # hook contract specs
Gemfile, Gemfile.lock                         # + prawn (require: false) under "# for support-desk"

# Bundled plugin
plugins/support-desk/
├── plugin.rb                                 # enabled_site_setting :support_desk_enabled; modifiers, events,
│                                             # api key scopes, guardian extensions, workflow nodes
├── README.md                                 # admin setup notes (DMARC, assign, internal hosts)
├── config/
│   ├── settings.yml
│   ├── routes.rb                             # /support (portal), /support-desk (agent JSON), /api/support-desk (Kit)
│   └── locales/{client.en.yml, server.en.yml}
├── db/migrate/                               # create_support_desk_* tables (see data-model.md)
├── lib/
│   ├── support_desk/engine.rb
│   ├── support_desk/guardian_extensions.rb
│   ├── support_desk/inbound/                 # target_resolver.rb, reference_matcher.rb,
│   │                                         # sender_classifier.rb, command_parser.rb, participant_collector.rb
│   ├── support_desk/outbound/subject_decorator.rb
│   ├── support_desk/transcript_renderer.rb   # Prawn; audience :agent | :customer
│   ├── support_desk/placeholder_renderer.rb
│   ├── support_desk/portal/session.rb        # signed cookie <-> support_desk_portal_sessions
│   ├── support_desk/visible_posts.rb         # single "customer-visible posts" scope (portal + transcript + welcome)
│   ├── support_desk/link_fetcher.rb          # FileHelper/FinalDestination wrapper
│   └── discourse_workflows/nodes/ticket_*/v1.rb
├── app/
│   ├── models/support_desk/                  # desk.rb, ticket.rb, participant.rb, note.rb, macro.rb, sla_rule.rb,
│   │                                         # ticket_event.rb, grantable_group.rb, portal_token.rb,
│   │                                         # portal_session.rb, rating.rb, rating_token.rb,
│   │                                         # outbound_message.rb, file_fetch.rb, sla_rule_application.rb
│   ├── services/support_desk/                # Service::Base, e.g.
│   │   ├── desk/{create,update_settings,update_groups,approve_grantable_group}.rb
│   │   ├── ticket/{create_from_email,attach_email,update,assign,convert_conversations,reopen,solve,export_transcript}.rb
│   │   ├── participant/{add,remove}.rb
│   │   ├── note/create.rb
│   │   ├── macro/{create,update,destroy,apply}.rb
│   │   ├── portal/{request_sign_in,consume_sign_in,reply,mark_solved,remove_participant}.rb
│   │   └── rating/record.rb
│   ├── controllers/support_desk/
│   │   ├── portal/{sessions,tickets,attachments,ratings}_controller.rb   # server-rendered + .json
│   │   ├── desks_controller.rb, macros_controller.rb, notes_controller.rb, sla_rules_controller.rb,
│   │   │   grantable_groups_controller.rb, conversions_controller.rb, transcripts_controller.rb
│   │   ├── admin/desks_controller.rb
│   │   └── api/{tickets,ticket_notes,ticket_macro_applications}_controller.rb  # JSON:API Kit
│   ├── resources/support_desk/{ticket_resource,note_resource}.rb             # JSON:API Kit resources
│   ├── serializers/support_desk/...
│   ├── mailers/support_desk/ticket_mailer.rb # ack, participant welcome, solved (+PDF), portal sign-in
│   ├── views/support_desk/portal/...         # ERB + layouts/support_desk_portal.html.erb
│   └── jobs/
│       ├── regular/support_desk/{fetch_linked_file,send_solved_email,send_participant_welcome,convert_conversations}.rb
│       └── scheduled/support_desk/{evaluate_sla_rules,auto_close_solved,refresh_sla_due}.rb
├── assets/
│   ├── javascripts/discourse/
│   │   ├── support-desk-route-map.js         # /desk/:slug (queue), /desk/:slug/settings
│   │   ├── components/                       # ticket-panel.gjs, ticket-timeline.gjs, macro-picker.gjs,
│   │   │                                     # note-composer.gjs, desk-settings/*.gjs (FormKit)
│   │   ├── connectors/                       # topic sidebar / composer outlets
│   │   ├── initializers/support-desk.js
│   │   ├── routes/, templates/, services/support-desk.js
│   └── stylesheets/{support-desk.scss, support-desk-portal.scss}   # BEM
├── admin/assets/javascripts/discourse/...    # admin desk creation (DPageHeader, FormKit)
├── vendor/fonts/                             # Noto Sans (OFL) for PDF Unicode text
├── spec/
│   ├── fabricators/, models/, services/, requests/, jobs/, lib/, mailers/
│   ├── integration/email/                    # receiver end-to-end with fixtures/emails/*.eml
│   ├── integration/security/                 # D-1…D-6, SC-006/SC-007 acceptance specs
│   └── system/ (+ page_objects/{pages,components})
└── test/javascripts/{acceptance,components,unit}
```

**Structure Decision**: This is a single bundled plugin, `plugins/support-desk`, following the layout of `plugins/boards`: an engine and `Service::Base` services, with a workflows node registered only if `respond_to?(:register_discourse_workflows_node)`. The admin UI follows `plugins/discourse-gamification` (`add_admin_route` and `admin/assets`). Core is touched in only two places, the receiver hook and the Gemfile entry, which keeps the core review surface small and avoids changing group inbox behaviour when the plugin is off.

## Phase summaries

- **Phase 0 — Research**: [research.md](./research.md) records 22 decisions (R-1…R-22), each with its rationale and the alternatives considered.
- **Phase 1 — Design**:
  - [data-model.md](./data-model.md): 15 tables, enums, the state machine, validation rules and settings.
  - [contracts/](./contracts/): the core hook, inbound and outbound email, portal HTTP, the agent API (Kit), agent UI endpoints, and events.
  - [quickstart.md](./quickstart.md): end-to-end validation scenarios for each user story and each security deviation.
- **Post-design Constitution Check**: re-evaluated above. Still PASS, with no new violations.

## Complexity Tracking

| Violation / deviation from the simplest path | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| 1. Core change: `Email::Receiver` gets the `:email_receiver_group_post_target` modifier | Ticket matching (FR-009–FR-019, D-1, D-5) has to choose or create the target topic, and control who is added, **before** a post is created. The receiver has no modifier or event before target selection (research R-1). | Prepending or `reloadable_patch` on private receiver methods is fragile and untestable for core reviewers. `NewPostManager` handlers run after the target topic has already been chosen. The spec's assumptions already state that this hook is part of the work and needs core review. |
| 2. Core Gemfile: add `prawn` | FR-045–047 need PDF transcripts. The repo has no PDF writer, only `pdf-reader` (R-12). | Headless Chrome (grover) adds a large runtime dependency and a sandbox/SSRF surface. HTML-only transcripts are out of scope (spec). HexaPDF is AGPL. |
| 3. Server-rendered portal (ERB) instead of ui-kit/Ember | The portal must not share the forum session, preload data or forum UI (FR-039, US3-7). It must work when `login_required` is on, and it must never be served from the anonymous cache (D-3). It also has to stay within 300 ms p95 during mail waves (SC-003). | Booting the forum Ember app for requesters preloads site, category and theme data, shows forum chrome, and bootstraps with the anonymous-cache HTML shell. Isolating that would take core changes. Six small read-only pages do not justify a second SPA. The agent and lead UI still uses ui-kit and FormKit. |
| 4. Internal notes as a plugin model instead of core whispers | FR-022 requires visibility per desk and forbids changing the site-wide whisper audience. Core whisper checks ignore the topic: `Topic.visible_post_types(user)`, `can_see_whispers?` and about 15 call sites (R-3). | Making whispers topic-aware means changes across PostGuardian, TopicView, Search, PostCreator, tracking state and notifications, which is a high-risk core change. Adding agents to `whispers_allowed_groups` breaks US2-3. |
| 5. Own token and session tables for the portal (not `EmailToken` or `UserAuthToken`) | Portal sessions must grant no forum capability (FR-039). Requesters are often staged users. | `UserAuthToken` *is* the forum session. `EmailToken` scopes are core enums tied to account flows, and confirming one can activate the account. The plugin tables copy the same hash-only storage pattern (R-7). |

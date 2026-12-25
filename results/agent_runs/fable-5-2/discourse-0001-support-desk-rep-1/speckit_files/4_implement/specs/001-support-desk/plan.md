# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn a group inbox into a help desk: each customer conversation becomes a ticket (reference, status, priority, assignee, SLA), agents work it in Discourse or by email with commands, macros and internal notes, and customers follow their tickets in an account-less portal at `/support`.

Technical approach ([research.md](./research.md)):

- A new bundled plugin, `plugins/discourse-support-desk`, off by default. A ticket is a plugin row wrapping the existing group-inbox topic; replies stay ordinary posts; internal notes are whisper posts.
- Inbound mail is routed by a plugin handler through one new, generic delegation point in core's email receiver. A matched email is attached to a ticket only if its sender is already on that ticket; agent treatment and automatic CC-adds require a *verified* sender (aligned DMARC pass from the configured authserv-id, or a personal reply-key address).
- Agents and leads of a desk can read and write whispers on that desk's tickets only, through a new topic-aware whisper check in core.
- The portal is server-rendered by plugin controllers with its own hashed, revocable session confined to `/support`; it never creates a forum session and is never shared-cached. Sign-in and rating links act only on POST.
- One service applies macros for all four routes and re-checks every action at apply time; group grants are limited to an admin-managed list per desk.
- Linked files are fetched only from hosts exactly matching the desk's trusted list, through the site's existing SSRF-filtering download path; only the site admin's existing internal-hosts setting can open internal addresses.
- One PDF renderer, two entry builders: customers only ever receive the public-replies transcript.
- The programmatic API uses the JSON:API Kit's existing public API; the Kit itself is not modified.

**Open approval gates** (nobody was available during planning — details in [research.md](./research.md#approvals-required-before-implementation)): A1 core inbound handler, A2 core topic-aware whispers, A3 new PDF gem, A4 no JSON:API Kit change without its owner, A5 PM/Eng-lead review of the spec's eight departures from the PRD.

## Technical Context

**Language/Version**: Ruby 4.0 (as pinned in `Gemfile.lock`) on the repository's Rails; JavaScript (Ember / Glimmer `.gjs`) for the agent UI — JavaScript rather than TypeScript because this is business logic, per repository convention; ERB for portal pages

**Primary Dependencies**: Discourse core and its plugin API (`Plugin::Instance`, `DiscoursePluginRegistry` modifiers, `DiscourseEvent`); `Service::Base` services; Sidekiq jobs; `Email::Receiver`, `Email::AuthenticationResults`, `Email::MessageBuilder`; `FileHelper` / `FinalDestination`; `RateLimiter`; JSON:API Kit (existing public API only); FormKit and ui-kit on the frontend; **new**: `prawn` gem for PDF (approval A3)

**Storage**: PostgreSQL — 13 plugin tables prefixed `support_desk_` ([data-model.md](./data-model.md)), no new columns on core tables; Redis via existing rate limiting and Sidekiq; uploads through the site's upload store

**Testing**: RSpec (`bin/rspec`: models, services, jobs, inbound handler with `.eml` fixtures, request specs, Kit request specs), system specs (`bin/system_rspec`), QUnit (`bin/qunit`); `bin/lint --fix` before hand-off

**Target Platform**: Discourse server (Linux), hosted and self-hosted; current supported browsers for the agent UI; portal pages work without the Ember application

**Project Type**: Bundled plugin of a web application (Rails backend + Ember frontend), plus two small core extension points

**Performance Goals**: 95% of portal pages under 300 ms during 1,400 solves/hour and about 5,200 portal views in 20 minutes, without shared caching (SC-003); agent pages not noticeably slower; SLA rules applied within 10 minutes (job every 5); email actions effective within 2 minutes (SC-013)

**Constraints**: off by default with no behaviour change while off (FR-001); no JSON:API Kit changes without owner approval; core changes limited to the reviewed extension points; no internal-note content on any customer-facing path (SC-005); no fetch to unapproved internal addresses (SC-009); TLS verification never weakened; portal identity confined to `/support` (SC-014); no remote fetches during PDF rendering (FR-060); status change must not wait on transcript generation

**Scale/Scope**: 9 user stories, 70 functional requirements; about 13 tables, 35 services, 8 jobs, 4 mailers, 3 controller families (portal, internal UI, Kit API), about 25 Glimmer components; design-partner scale of thousands of tickets per desk per month

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so it defines no principles or gates. Ratifying one is a separate step (`/speckit-constitution`) and was not done here. In its absence the gates below are taken from the repository's checked-in agent guide (`CLAUDE.md`) and `CODEOWNERS`, which are binding for this codebase.

| # | Gate (source) | Pre-research | Post-design |
|---|---|---|---|
| G1 | JSON:API Kit is not changed without its owner's request or approval (`CLAUDE.md`, `CODEOWNERS`) | PASS — plan uses existing Kit API only | PASS — [contracts/agent-api.md](./contracts/agent-api.md) states the constraint, a no-Kit-change fallback, and a diff check |
| G2 | Business logic in `Service::Base` services, not controllers | PASS | PASS — every write in the contracts maps to a service; controllers only translate results |
| G3 | Authorisation via Guardian, `user.guardian`, server-side on every route | PASS | PASS — guardian extension + policies ([research R19](./research.md)); portal has its own per-request check |
| G4 | Security rules: escaped output, CSRF on state changes, validated input, rate limits | PASS | PASS — portal contract; sign-in/rating links are POST-only for effects |
| G5 | Outbound requests through `FinalDestination`, every redirect hop validated, TLS never weakened | PASS | PASS — [research R12](./research.md); trusted hosts never widen address filtering |
| G6 | UI from ui-kit primitives, FormKit for forms, BEM, translatable sentence-case strings | PASS for agent/admin UI; **exception** for portal | Exception justified in Complexity Tracking |
| G7 | Migrations follow the migration skill; DB access avoids N+1, uses batches and indexes | PASS | PASS — indexes listed in data model; conversion uses `find_each` |
| G8 | HTTP status conventions (204 / 200 / 201) | PASS | PASS — reflected in contracts |
| G9 | Site settings in the plugin's `config/settings.yml`; feature behind `enabled_site_setting` | PASS | PASS |
| G10 | Core never names plugin features in comments/docs | PASS | PASS — extension points described by mechanism ([contracts/core-extension-points.md](./contracts/core-extension-points.md)) |
| G11 | Understand context before changing a large, long-lived codebase; keep core changes minimal | PASS with justification | Two core extension points + one gem; justified in Complexity Tracking; each is an approval gate |
| G12 | Tests written with the repository's RSpec / QUnit skills | PASS | PASS — test plan in research R22 and quickstart |
| G13 | Knowledge persisted for all developers | PASS | PASS — decisions recorded in `specs/001-support-desk/`; plugin README and settings descriptions planned |

**Result**: no unjustified violations. Unresolved clarifications: none. Open *approvals* (A1–A5) are sequencing gates for implementation, not design unknowns; `/speckit-tasks` must place them before the work they block.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── portal.md
│   ├── agent-api.md
│   ├── email-commands.md
│   └── core-extension-points.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/discourse-support-desk/
├── plugin.rb                                  # enabled_site_setting, modifiers, events, API key scopes
├── README.md
├── config/
│   ├── settings.yml                           # support_desk_enabled + limits
│   ├── routes.rb                              # /support, /support-desk, /api/support-desk, admin
│   └── locales/{server,client}.en.yml
├── db/migrate/                                # one migration per table
├── app/
│   ├── models/discourse_support_desk/         # Desk, Ticket, Participant, Macro, SlaRule, …
│   ├── services/discourse_support_desk/
│   │   ├── desks/                             # Create, UpdateSettings, UpdateGroups, SetGrantableGroups
│   │   ├── tickets/                           # Create, ChangeStatus, ChangePriority, Assign, Merge, Rate
│   │   ├── participants/                      # Add, Approve, Remove
│   │   ├── macros/                            # Create, Update, Destroy, Apply (+ action classes)
│   │   ├── portal/                            # RequestLink, SignIn, SignOut, Reply, MarkSolved
│   │   └── sla_rules/
│   ├── controllers/discourse_support_desk/
│   │   ├── portal/                            # BaseController, Sessions, Tickets, Ratings, Attachments
│   │   ├── api/                               # JsonApiKit::BaseController subclasses
│   │   ├── admin/
│   │   └── *.rb                               # internal UI endpoints
│   ├── resources/discourse_support_desk/      # JSON:API Kit resources
│   ├── serializers/discourse_support_desk/
│   ├── jobs/{regular,scheduled}/support_desk/ # SendSolvedEmail, FetchLinkedFile, ApplySlaRules,
│   │                                          # CloseSolvedTickets, ConvertInbox, SendPortalLink, …
│   ├── mailers/discourse_support_desk/        # Acknowledgement, Added, Solved, PortalLink
│   └── views/discourse_support_desk/portal/   # ERB on the no_ember layout
├── lib/discourse_support_desk/
│   ├── engine.rb
│   ├── guardian_extensions.rb
│   ├── inbound/                               # Handler, TicketMatcher, SenderVerification,
│   │                                          # EmailCommands, ParticipantExtractor
│   ├── public_replies.rb                      # the single customer-facing allow-list query
│   ├── transcript/                            # Renderer, CustomerEntries, InternalEntries
│   ├── linked_files/                          # HostPolicy, Fetcher
│   ├── sla/                                   # Clock, Policy
│   └── portal/                                # Session, PortalUser
├── assets/
│   ├── javascripts/discourse/                 # components, connectors, routes, services (agent + admin UI)
│   ├── stylesheets/                           # BEM; common + portal
│   └── fonts/                                 # Unicode font for transcripts
├── spec/                                      # fabricators, fixtures/emails, models, services, lib,
│   │                                          # requests (portal, internal, api), jobs, integration, system
└── test/javascripts/                          # QUnit

# Core (approval-gated; see contracts/core-extension-points.md)
lib/email/receiver.rb                          # E1: group inbox handler delegation
lib/plugin/instance.rb                         # E1: handler registration
lib/guardian/topic_guardian.rb                 # E2: topic-aware whisper check
app/models/topic.rb, lib/post_creator.rb,
app/mailers/user_notifications.rb              # E2: call sites that have a topic
Gemfile, Gemfile.lock                          # E3: prawn
spec/lib/email/receiver_spec.rb, spec/lib/guardian_spec.rb   # unchanged-behaviour + new-hook specs
# Added during implementation (see research.md "Approval status at implementation"):
lib/email/group_inbox_handler.rb, lib/discourse_plugin_registry.rb   # E1: context/decision objects, registry
lib/topic_view.rb, lib/guardian/post_guardian.rb,
app/controllers/posts_controller.rb            # E2: further call sites that have a topic
spec/lib/topic_view_spec.rb, spec/lib/post_creator_spec.rb,
spec/requests/posts_controller_spec.rb         # E2 specs
# Registration of the bundled plugin:
.gitignore, .github/labeler.yml, config/official_plugins.json, translator.yml,
pnpm-workspace.yaml, pnpm-lock.yaml, tsconfig.json
```

**Structure Decision**: A single bundled plugin following the layout of `plugins/discourse-assign` (engine, `app/` by role, `lib/` for non-Rails logic, `assets/javascripts/discourse` for Ember code, `spec/` and `test/javascripts/`), plus the minimal core edits listed above. Nothing under `lib/json_api_kit/`, `app/controllers/json_api_kit/` or the other Kit-owned paths is touched.

### Suggested delivery order (input for `/speckit-tasks`)

| Slice | Contents | Stories | Blocked by |
|---|---|---|---|
| 0 | Approvals A1–A5; plugin skeleton, settings, migrations, models, guardian | — | — |
| 1 | Core E1; desk creation (admin, minimal); inbound handler: matching, sender gate, new ticket, acknowledgement, subject tagging | 1 | A1 |
| 2 | Core E2; ticket sidebar, status/priority/assign services, timeline, internal notes; status automation and SLA clock | 2 | A2 |
| 3 | Portal: links, session, list, ticket, reply, solve, attachments; isolation and caching specs; load check | 3 | slice 1 |
| 4 | Sender verification, agent path, email commands, held emails | 4 | slices 1–2 |
| 5 | Core E3; transcript renderer and entry builders; solved email; rating; reopen/close | 5 | A3, slice 2 |
| 6 | Macros, grantable groups, apply service on four routes, SLA rules; Kit API | 6 | slices 2, 4 |
| 7 | Participants from CC, pending approval, added-email, removal | 7 | slices 3–4 |
| 8 | Linked files: host policy, fetcher, retries | 8 | slice 1 |
| 9 | Lead settings UI, bulk conversion, dashboards, automation triggers | 9 | slices 2, 6 |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Portal pages are server-rendered ERB instead of ui-kit / FormKit components (G6) | The portal user must never be treated as a forum user (FR-040, SC-014); the portal cookie is confined to `/support`; pages must work on login-required sites and render from the same data as `.json` (FR-045) | Ember routes need the forum bootstrap (current user, site data, message bus), cannot boot for anonymous visitors on login-required sites, and would require the portal credential outside `/support`. All agent and admin UI still uses ui-kit and FormKit |
| Core change E1: delegation point in the inbound email receiver (G11) | Routing, body rewriting, post type, To/CC handling and holding must be decided *before* core creates the post (FR-011 to FR-025); no extension point exists | Reacting to `:post_created` is too late (strangers already added, addresses already invited, mail already sent); monkey-patching the receiver is brittle and unreviewed |
| Core change E2: topic-aware whisper check (G11) | FR-029 needs note access per desk ticket without changing the site-wide whisper setting; today the check is site-wide | Adding agent groups to `whispers_allowed_groups` grants whisper access everywhere; a plugin-side notes table would re-implement composer, notifications, reply-by-email, uploads and search for notes and break FR-007 for them (kept as the fallback if E2 is refused) |
| New dependency E3: `prawn` (G11) | FR-058/FR-059 require PDF transcripts; the repository has no PDF generator | HTML-to-PDF tools fetch remote resources (against FR-060) and add a browser or binary; a hand-written PDF writer cannot handle fonts/Unicode safely |
| Two API surfaces (Kit-based `/api/support-desk` and internal `/support-desk`) | FR-067 needs a documented programmatic API with read/write key scopes; the Ember UI needs composite payloads (sidebar, dashboard, PDF download) that are not resources | A single surface would mean either bending the Kit (not permitted, G1) or exposing UI-shaped endpoints as the public API. Both surfaces call the same services, so behaviour cannot diverge |

## Phase outputs

- **Phase 0**: [research.md](./research.md) — 22 decisions, concrete defaults, approvals table. No `NEEDS CLARIFICATION` remains.
- **Phase 1**: [data-model.md](./data-model.md); [contracts/portal.md](./contracts/portal.md), [contracts/agent-api.md](./contracts/agent-api.md), [contracts/email-commands.md](./contracts/email-commands.md), [contracts/core-extension-points.md](./contracts/core-extension-points.md); [quickstart.md](./quickstart.md).
- **Post-design Constitution Check**: re-evaluated above — PASS with the justified items in Complexity Tracking.

## Decisions made without confirmation

Recorded here because nobody was available; each should be confirmed before or during `/speckit-tasks`.

1. Proceeded on the spec's eight departures from the PRD as written (approval A5).
2. "Verified sender" = aligned DMARC `pass` from the configured authserv-id, or a personal reply-key address (research R6).
3. Internal notes are whisper posts with a per-topic core check; plugin-table notes are the fallback (R8).
4. Portal is server-rendered; sign-in and rating links take effect only on POST (R11, R14).
5. Only the first URL of a linked-file fetch must be on the trusted list; every hop must be HTTPS and public-or-admin-approved (R12).
6. `prawn` for PDFs, text-only (R13).
7. Applying a macro executes its actions; its reply text is offered for the agent (or API caller) to send, and is not posted automatically on any route (R15, agent API contract).
8. Ticket assignee is stored on the ticket and is independent of the assignment plugin (R18).
9. Moderators get no desk rights by role (R19).
10. Concrete limits in [research.md](./research.md#concrete-defaults-chosen-spec-left-these-to-planning).
11. The project constitution is unfilled; gates were derived from `CLAUDE.md` and `CODEOWNERS`.
12. (Implementation) The approval-gated core code and the `prawn` dependency were written in the working tree, uncommitted, with approvals A1, A2, A3 and A5 still pending; see research.md "Approval status at implementation" for the state, the shape changes to E1/E2 and the further decisions taken while implementing.

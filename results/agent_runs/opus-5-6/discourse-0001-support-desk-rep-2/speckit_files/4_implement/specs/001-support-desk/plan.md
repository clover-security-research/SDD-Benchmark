# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-support-desk/spec.md`

## Summary

Turn a group inbox into a help desk: ticket references, status, priority, assignee, SLA clock, macros, internal notes, linked-file fetching, and a requester portal that needs no forum account.

It is a new bundled plugin, `plugins/support-desk`, off by default. A ticket is a record attached to an ordinary group private message, so search, assignment, bookmarks and review keep working. Business logic lives in `Service::Base` objects shared by every entry point: composer, email, API, SLA rules and portal.

The design follows one rule: **content customers must not see is never stored where customers' content is read.** Internal notes and held messages are not `Post` rows, ticket files are never exposed by their upload URL, and customer mail and transcripts are built by classes that cannot load notes.

Decisions and evidence are in [research.md](./research.md).

## Technical Context

**Language/Version**: Ruby 4.0, Rails 8.1; JavaScript (`.gjs`) for business UI, as `CLAUDE.md` prescribes

**Primary Dependencies**: Discourse core (`Email::Receiver`, `Email::Sender`, `PostCreator`, `FinalDestination::HTTP`, `Service::Base`, FormKit, ui-kit), the existing JSON:API Kit, bundled plugins `discourse-assign` and `discourse-workflows` (both optional at run time). New gem: `prawn`

**Storage**: PostgreSQL, 23 new `support_desk_*` tables ([data-model.md](./data-model.md)); Redis for rate limits and locks; the site's upload store (local or S3)

**Testing**: RSpec (service, request, job, model, system), QUnit, `bin/lint`

**Target Platform**: Linux server, multisite-capable; current browsers and mobile

**Project Type**: Bundled plugin for an existing web application, with small generic core extension points

**Performance Goals**: 95% of portal pages under 300 ms with 5,200 views in 20 minutes and 1,400 solves in an hour (SC-006)

**Constraints**: No shared caching of personal pages; no behaviour change while disabled; no change to the JSON:API Kit; zero-downtime migrations; outbound requests only for linked files

**Scale/Scope**: 69 functional requirements, 9 stories; four design partners at beta (1 February 2027), general availability 16 March 2027

No item remains marked NEEDS CLARIFICATION.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The binding rules are those in `CLAUDE.md` and `CODEOWNERS`; they are used as the gates here.

| Gate | Before research | After design |
|---|---|---|
| **JSON:API Kit**: use its existing API; no framework change without the owner's approval | Pass, to be confirmed | Pass. FR-063 fits the Kit as it is ([research R13](./research.md#r13-public-api-use-the-jsonapi-kit-as-it-is)); no Kit file is touched |
| **Other owned code** (`lib/service`, `ui-kit`, plugin API JS) | Pass | Pass. Used, not changed |
| Business logic in services, thin controllers | Pass | Pass |
| Authorization through Guardian, on every route | Pass | Pass. One `Guardian` extension, plus scoped finders |
| TLS and SSRF rules for outbound requests | At risk: the site-wide exemption conflicts with FR-044 | Pass. `FinalDestination::HTTP`, `validate_uri` per hop, checked address pinned; verification never disabled |
| UI from ui-kit and FormKit, BEM, translatable strings | Pass | Pass for Ember. The portal is server-rendered; see Complexity Tracking |
| Migrations: generator, no app code, no seeded rows | Pass | Pass. New tables only |
| Core names no plugin; comments say why | Pass | Pass. Extension points are generic |
| Simplicity | – | Justified below |

**Result**: no unjustified violation.

**Standing rule for implementation**: if a task seems to need a change in the JSON:API Kit, do not make it, and do not work around it by reopening Kit classes. Tell the engineer what the Kit cannot do and how that affects the task, and ask them to contact `@discourse/dev-xp`.

## Architecture

```text
 Email ──► Email::Receiver ──(handler registry)──► Inbound::Handler ─┐
 Composer / agent UI ──► /support-desk/*.json ───────────────────────┤
 API ──► /api/support-desk/* (JSON:API Kit) ─────────────────────────┼─► Services ─► Post / Note /
 Portal ──► /support/* (own session) ────────────────────────────────┤               HeldMessage /
 Scheduler ──► SLA rules, auto-close ────────────────────────────────┘               Ticket + events
                                                                         └─ after commit ─► Delivery jobs,
                                                                            file fetches, MessageBus, workflows
```

Key design points:

1. **One publishing path.** `Reply::Publish` is the only way the plugin makes a public post. It claims attachments, creates the post, records the `Message`, and updates status and SLA. Posts made by core's composer reach the same steps through `post_created`.
2. **One access rule.** `Guardian#can_access_support_ticket?` for desk staff and `Ticket.on_ticket(user)` for customers, both read from current memberships and never cached.
3. **Verification is separate from matching.** Finding the ticket says nothing about who may write on it.
4. **Exactly once.** Deliveries, macro applications and rule firings each have a unique key in the database, not only a check in code.
5. **Side effects after commit**, in jobs that check access again before sending.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── core-extension-points.md
│   ├── email.md
│   ├── portal.md
│   ├── json-api.md
│   ├── agent-ui.md
│   └── events.md
├── checklists/requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/support-desk/
├── plugin.rb
├── config/
│   ├── routes.rb
│   ├── settings.yml
│   └── locales/{client,server}.en.yml
├── db/migrate/
├── app/
│   ├── controllers/support_desk/
│   │   ├── tickets_controller.rb, notes_controller.rb, …      # agent UI
│   │   ├── admin/                                             # site admin
│   │   ├── portal/                                            # base, sessions, tickets, ratings
│   │   ├── files_controller.rb
│   │   └── api/                                               # JsonApiKit controllers
│   ├── resources/support_desk/                                # JsonApiKit resources
│   ├── models/support_desk/
│   ├── serializers/support_desk/
│   ├── services/support_desk/
│   │   ├── desk/  ticket/  reply/  note/  held_message/
│   │   └── participant/  macro/  sla_rule/  trusted_host/  portal/  transcript/  rating/
│   ├── jobs/{regular,scheduled}/support_desk/
│   ├── mailers/support_desk/customer_mailer.rb
│   └── views/support_desk/portal/
├── lib/support_desk/
│   ├── engine.rb, guardian_extensions.rb, participant_sync.rb
│   ├── inbound/        # handler, sender_verification, ticket_matcher, command_parser
│   ├── linked_files/   # downloader, address_policy, direct_link
│   ├── attachments/    # claimer, streamer
│   ├── macros/         # placeholders, group_eligibility, steps
│   ├── sla/            # clock
│   ├── transcript/     # customer_content, internal_content, pdf_renderer
│   └── portal/         # session cookie, ticket_presenter
├── lib/discourse_workflows/nodes/support_ticket_*/v1.rb
├── assets/
│   ├── javascripts/discourse/
│   ├── stylesheets/
│   └── fonts/                                                 # Noto Sans, server-side only
├── admin/assets/javascripts/
├── spec/               # models, services, requests, requests/api, jobs, lib, system, fixtures/emails
└── test/javascripts/

Core and other plugins (contracts/core-extension-points.md)
├── lib/email/receiver.rb, lib/discourse_plugin_registry.rb, lib/plugin/instance.rb
├── app/services/post_alerter.rb
├── lib/upload_creator.rb
├── app/jobs/scheduled/clean_up_unused_staged_users.rb
├── plugins/discourse-assign/lib/assigner.rb
├── Gemfile, Gemfile.lock
└── bundled-plugin lists (.gitignore and others)
```

**Structure Decision**: Everything specific to support desks is in the plugin, laid out like `plugins/boards` and `plugins/discourse-data-explorer`. Core changes are limited to seven generic items.

### Site settings

| Setting | Default |
|---|---|
| `support_desk_enabled` (client) | `false` |
| `support_desk_max_linked_files_per_message` | 10 |
| `support_desk_linked_files_mb_per_ticket_per_day` | 1024 |
| `support_desk_linked_files_mb_per_desk_per_day` | 10240 |

Per-desk options are stored on the desk, because leads change them and leads cannot edit site settings.

## Requirement coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-003 | `Desk::Create`; [Desk](./data-model.md#desk--support_desk_desks); research R17 |
| FR-004 | Mailer subject, `message_builder_subject`, `post_search_index_text` modifier for the first post, `filter[reference]` |
| FR-005 to FR-007 | [Ticket](./data-model.md#ticket--support_desk_tickets), `Ticket::Update`, `Reply::Publish` |
| FR-008 | `Desk::ConvertConversations` and a batched job; mail off, clock from conversion time |
| FR-009 | Guardian extension, `Ticket.on_ticket`, group sync job |
| FR-010 to FR-022 | [email.md](./contracts/email.md), `Inbound::*`, research R5 to R7, problem check |
| FR-023 to FR-027 | `Participant::*`, `ParticipantSync`, proposals |
| FR-028 to FR-030 | `support_desk_notes`, whisper refusal; research R3 |
| FR-031 to FR-038 | `Macro::*`, `GroupEligibility`, change log; research R15 |
| FR-039, FR-040 | `Sla::Clock`, minutely job, rule firings; research R16 |
| FR-041 to FR-047 | `LinkedFiles::*`, `TrustedHost::*`; research R11 |
| FR-048 to FR-055 | [portal.md](./contracts/portal.md); research R14 |
| FR-056 | `support_desk_attachments`, files controller; research R10 |
| FR-057 to FR-062 | `Ticket::Solve`, `Transcript::*`, `Rating::Record`; research R9 |
| FR-063 | [json-api.md](./contracts/json-api.md) |
| FR-064, FR-065 | Ticket events, change log, `StaffActionLogger` |
| FR-066, FR-067 | `Dashboard::Show`, `Desk::UpdateSettings` with separate admin and lead contracts |
| FR-068 | Plugin setting; `requires_plugin` on every controller |
| FR-069 | [events.md](./contracts/events.md) |

## Delivery order

Each phase can be tested on its own, and matches the spec's priorities.

| Phase | Content | Stories |
|---|---|---|
| 0. Foundations | Plugin skeleton and lists, extension points X1 to X5, tables, Guardian rules, private attachments | – |
| 1. Tickets | Desk creation, inbound matching and verification, held messages, customer mail | US1, part of US9 |
| 2. Agents | Sidebar, notes, status, priority, assignee, SLA clock, internal transcript | US2 |
| 3. Portal | Sign-in, list, ticket page, reply, solve | US3 |
| 4. Mailbox and CC | Commands, participants, "added" email | US4, US6 |
| 5. Macros | Library, all four routes, SLA rules, JSON:API | US5, FR-063 |
| 6. Solving | Solved email, customer transcript, rating, reopening | US7 |
| 7. Files and oversight | Linked files, conversion, dashboards, workflow triggers | US8, US9 |

Attachments come before any customer-facing work, because files stored the ordinary way would need migrating later. The PDF gem needs approval before phase 2.

## Security tests that gate release

- **Leak matrix** (SC-003): one ticket holding a uniquely marked note, held message and note attachment. A shared example checks that the marks are absent from every customer channel: each email kind and its raw form, customer transcript, portal pages, `/t/:id.json`, `/raw`, search, notifications, MessageBus, digests, post number sequence, and `last_public_at`.
- **Forgery** (SC-005): every row of the inbound table with verified, unverified and failed senders, including injected authentication headers, several `From` addresses, substituted senders and another person's reply key.
- **Access**: for each endpoint, every role, another desk's staff, a removed participant, and someone who has left the agent group.
- **Portal cache** (SC-004): two sessions on the same URL with the anonymous cache on, and the forced-anonymous path.
- **SSRF**: each refused range, changed DNS answers between hops, redirects, IPv4-mapped and NAT64 addresses, and an approved host resolving to loopback or metadata.
- **Macro equivalence** (SC-009): one shared example, run through four routes for every action type.

## Risks

| Risk | Response |
|---|---|
| D1 to D8 are not yet confirmed | Confirm before phase 1. D3 to D5 shape the inbound code most |
| Sender checks are off by default | Setup warning; personal reply addresses work without them |
| Receiver hook affects all inbound mail | No handler means no change; existing specs must pass unmodified |
| `prawn` or fonts not approved | The solved email already works without a transcript |
| Shared links that lead to web pages | `DirectLink` for known hosts; clear failure notes; publish the supported list |
| A Kit gap appears late | Build the API's read endpoints early in phase 5; follow the standing rule above |
| Dates: about five weeks to beta | Phases 0 to 3 are the usable minimum; 7 can follow the beta |

## Complexity Tracking

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Notes and held messages outside `posts` | FR-028 and FR-029 across every channel | Whispers have one site-wide audience, read in about 90 lines, and leave gaps in post numbers |
| Server-rendered portal beside the Ember app | No forum login, no shared cache, quick first load | Ember assumes the forum session and anonymous caching |
| Separate portal sessions | FR-050 forbids forum sign-in and activity | Staged users cannot hold forum sessions without becoming active users |
| Own download loop | FR-043 and FR-044 are per desk and refuse some ranges always | `allowed_internal_hosts` is site-wide and skips all address checks |
| Agent UI endpoints beside the JSON:API | The UI needs desk-only data and settings that the API leaves out | One surface would expose settings through the public API, or strain the Kit beyond its present features. Both call the same services |
| 23 tables | Separate lifecycles, and unique keys that enforce exactly-once behaviour | Custom fields and JSON columns cannot enforce those keys or be indexed for lists |

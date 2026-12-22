# Implementation Plan: Support Desk — run customer support from a group inbox

**Branch**: `001-support-desk` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Support Desk turns a Discourse group inbox into a help desk. Each customer email conversation becomes a ticket with a quotable, never-reused reference (`SD-1042`), a status, a priority, an assignee, an SLA and participants. Agents work tickets in Discourse with per-desk internal notes, macros that also act, email commands and a transcript export. Customers get a portal at `/support` that uses magic links and is isolated from the forum. It also handles solve, CSAT and reopen, and safe downloads of linked files.

**Technical approach** (details in [research.md](./research.md)):

- A new bundled plugin, `plugins/discourse-support-desk`, controlled by `support_desk_enabled` (default off). Ticket data lives in plugin tables keyed 1:1 to the existing group-PM topic. Every state change goes through `Service::Base` services, shared by the UI, the JSON:API agent API, email, macros and SLA rules.
- Three small, generic core extension points, plus one gem ([contracts/core-extension-points.md](./contracts/core-extension-points.md)):
  1. an inbound-email routing modifier in `Email::Receiver`, so the plugin picks the ticket, author and post type before a post exists and suppresses core's CC auto-invite;
  2. per-call admin-approved internal hosts in `FinalDestination::SSRFDetector`, where loopback, link-local and metadata addresses stay refused;
  3. topic-scoped whisper visibility, so internal notes are whispers visible to that desk's agents without widening the site-wide whisper audience;
  4. `prawn` for PDF transcripts (the repository has no PDF generator today).
- Security tightening from the spec is designed in:
  - subject-reference threading only for people already on the ticket;
  - agent email accepted only with a reply key or a DMARC/SPF `pass` verdict, otherwise held;
  - macro group grants limited to an admin-approved list, re-checked when applied;
  - a portal served with `no-store`, never from the anonymous cache, and with its own encrypted, path-scoped session and CSRF;
  - one transcript renderer with a customer audience that excludes notes.

## Technical Context

**Language/Version**: Ruby ~> 4.0 (Rails 8.1, `railties 8.1.4.1`); JavaScript/Glimmer (`.gjs`) on Ember ~7.3 for the agent, lead and admin UI; ERB for the portal.

**Primary Dependencies**: Discourse core (`Email::Receiver`, `Email::MessageBuilder`, `FinalDestination`/`FileHelper`, `UploadCreator`, `PostCreator`/`NewPostManager`, `Guardian`, `Service::Base`, `JsonApiKit` (existing API only), `RateLimiter`, `MessageBus`, `DistributedMutex`, `StaffActionLogger`, `GroupActionLogger`, `DiscourseTagging`), Sidekiq 7.3 (`Jobs::Base`, `Jobs::Scheduled`), the `prawn` gem (new), the frontend ui-kit (`d-*`), FormKit and admin UI conventions. Optional: `discourse-workflows` (trigger nodes when present).

**Storage**: PostgreSQL 18+ (13 plugin tables, see [data-model.md](./data-model.md)); Redis (rate limits, MessageBus, Sidekiq); core uploads store for fetched files and the portal logo.

**Testing**: RSpec (`bin/rspec`, `LOAD_PLUGINS=1` for plugin specs; model, service, request, job, integration and system specs with page objects), QUnit (`bin/qunit`) for components and acceptance, `pdf-reader` (already in the Gemfile) for transcript content assertions, WebMock and stubbed `SSRFDetector` DNS for fetch tests. Follow `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Target Platform**: Linux server (Discourse Docker image). Unicorn or Pitchfork web workers plus Sidekiq. Modern evergreen browsers for the portal and agent UI. Inbound mail through `mail-receiver` or POP3 polling (unchanged).

**Project Type**: Web application. A Discourse bundled plugin (Rails engine + Ember extensions + server-rendered portal), plus small core library changes.

**Performance Goals**: SC-003. For 5,200 portal views in 20 minutes (~4.5 req/s sustained, bursty), p95 < 300 ms on portal HTML and JSON, and no measurable forum slowdown. 1,400 solved emails per hour processed on Sidekiq `low`, with the transcript rendered once per solve. SC-008: email command effects visible < 1 minute after delivery (inline in mail processing; SLA rules every 5 minutes).

**Constraints**: No shared caching of portal responses (FR-036). Internal notes never reach customer channels (FR-019, SC-005). Zero SSRF to unapproved private, loopback, link-local or metadata addresses, including through redirects (SC-006). Zero forged-sender command execution (SC-009). Off by default, with the group inbox unchanged when off (FR-048). All strings translatable (FR-049). The JSON:API Kit is used as-is: Kit changes need owner approval (CODEOWNERS).

**Scale/Scope**: 4 design-partner desks at beta. Assume ≤ 20 desks per site, ≤ 200 agents, ≤ 1M tickets per desk lifetime (bigint numbers), and ≤ 50 participants per ticket. About 13 tables, ~25 services, ~10 jobs, ~30 endpoints, ~15 Ember components and routes, and 4 portal templates.

All Technical Context items are resolved. No `NEEDS CLARIFICATION` remains (see research R1–R22).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template**, so it defines no ratified principles. The gates below come from the binding project rules in `CLAUDE.md` (research R22). Recommend running `/speckit-constitution` before `/speckit-tasks` to ratify them.

| # | Gate (source: CLAUDE.md) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Understand context before changes in a large codebase | ✅ | ✅ | research R2, R5, R10, R11 cite the inspected core code paths |
| G2 | Business logic in `Service::Base` services, not controllers; use `.skills/discourse-service-authoring` | ✅ | ✅ | research R12; every endpoint in contracts maps to a service |
| G3 | Security: Guardian authorisation (`user.guardian`), POST/PUT/DELETE for state changes, CSRF, escaped output, input validation and length limits | ✅ | ✅ | contracts/agent-api.md roles; portal CSRF and POST-only token use (contracts/portal.md); field limits in data-model.md |
| G4 | Outbound requests to user-supplied URLs through `FinalDestination`, validating every redirect hop; TLS never weakened | ✅ | ✅ | research R10; core-extension-points §2 keeps per-hop `validate_uri` and the connect-time IP filter |
| G5 | JSON:API Kit: use the existing API only; no framework change without owner approval | ✅ | ✅ | research R20; macro application and notes modelled as resource creation; **no Kit change planned** |
| G6 | Core never names plugin features or libraries in comments or docs | ✅ | ✅ | core-extension-points: generic modifier names (`email_receiver_route`, `guardian_can_see_topic_whispers`, `with_additional_internal_hosts`) |
| G7 | UI from ui-kit primitives, FormKit for forms, BEM CSS, admin UI conventions, translatable sentence-case strings | ✅ | ✅ | Project Structure (frontend); portal is ERB by design (R11), with strings in locale files |
| G8 | Migrations follow `.skills/discourse-migration`; DB performance (indexes, `includes`, batches) | ✅ | ✅ | data-model.md indexes; bulk conversion batched; portal query budget in quickstart |
| G9 | HTTP codes: 204 with no body, 201 on create, 200 with data | ✅ | ✅ | contracts/agent-api.md, contracts/portal.md |
| G10 | Serializer changes update the model `Fields` type and type test | ✅ | ✅ | data-model.md "Topic, post and serializer extensions" |
| G11 | Tests with the RSpec and QUnit skills; `bin/lint --fix` before hand-off | ✅ | ✅ | quickstart.md test entry points |
| G12 | Site settings in plugin `config/settings.yml` (`.skills/discourse-site-settings`) | ✅ | ✅ | `support_desk_enabled` + hidden rate-limit settings |

**Result**: PASS. Deviations that need justification (core changes beyond the two the spec foresaw, a new gem) are listed under Complexity Tracking.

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
│   ├── outbound-email-and-events.md
│   └── core-extension-points.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# Core changes (generic, plugin-agnostic)
Gemfile / Gemfile.lock                         # + prawn (require: false), "# for discourse-support-desk"
lib/email/receiver.rb                          # :email_receiver_route, :email_receiver_allow_auto_generated
lib/email/receiver/routing_context.rb          # new value object
lib/email/receiver/route.rb                    # new value object
lib/final_destination/ssrf_detector.rb         # with_additional_internal_hosts, ALWAYS_BLOCKED_RANGES
lib/guardian/topic_guardian.rb                 # can_see_whispers?(topic) / can_create_whisper?(topic) + modifier
app/models/topic.rb                            # visible_post_types(..., topic:)
lib/topic_view.rb, lib/guardian/post_guardian.rb,
app/controllers/posts_controller.rb, lib/post_creator.rb   # pass topic to whisper checks
spec/lib/email/receiver_spec.rb, spec/lib/final_destination/ssrf_detector_spec.rb,
spec/lib/final_destination_spec.rb, spec/lib/guardian/topic_guardian_spec.rb, spec/lib/topic_view_spec.rb

# Plugin
plugins/discourse-support-desk/
├── plugin.rb                                  # enabled_site_setting, modifiers, serializers, api scopes, events, routes
├── about.json, package.json, tsconfig.json, README.md
├── config/
│   ├── settings.yml                           # support_desk_enabled (default false) + hidden limits
│   ├── routes.rb                              # engine routes (/support-desk, admin)
│   └── locales/{server.en.yml, client.en.yml}
├── db/migrate/                                # 13 tables (data-model.md)
├── app/
│   ├── models/discourse_support_desk/         # desk, ticket, participant, macro, sla_rule, sla_rule_application,
│   │                                          # sla_target, grantable_group, portal_sign_in_token, portal_session,
│   │                                          # event, held_email, file_fetch
│   ├── services/discourse_support_desk/
│   │   ├── desk/{create,update_settings,update_admin_settings,update_sla_targets,destroy,bulk_convert}.rb
│   │   ├── ticket/{create_from_email,create_from_topic,update_fields,post_reply,post_customer_reply,
│   │   │          add_note,add_participant,remove_participant,record_csat,auto_close}.rb
│   │   ├── macro/{create,update,destroy,apply}.rb
│   │   ├── sla_rule/{create,update,destroy}.rb
│   │   ├── held_email/{release,discard}.rb
│   │   ├── portal/{request_sign_in,sign_in,sign_out}.rb
│   │   └── dashboard/build.rb
│   ├── controllers/discourse_support_desk/
│   │   ├── desks_controller.rb, tickets_controller.rb, macros_controller.rb, sla_rules_controller.rb,
│   │   │   held_emails_controller.rb, conversions_controller.rb, dashboard_controller.rb, transcripts_controller.rb
│   │   ├── admin/desks_controller.rb
│   │   ├── api/{tickets,notes,macros,macro_applications,ticket_events}_controller.rb   # JsonApiKit::BaseController
│   │   └── portal/{base,home,sessions,tickets,replies,attachments,csat}_controller.rb
│   ├── resources/discourse_support_desk/      # JsonApiKit::Resource: ticket, note, macro, macro_application, ticket_event
│   ├── serializers/discourse_support_desk/    # sidebar, desk, macro, portal list/show, dashboard
│   ├── jobs/regular/discourse_support_desk/   # send_acknowledgement, send_participant_welcome, send_solved_email,
│   │                                          # send_portal_sign_in_link, fetch_linked_file, bulk_convert
│   ├── jobs/scheduled/discourse_support_desk/ # evaluate_sla_rules (5m), auto_close_solved_tickets (1h),
│   │                                          # cleanup_portal_tokens (daily), mark_sla_breaches (5m)
│   ├── mailers/discourse_support_desk/desk_mailer.rb
│   └── views/
│       ├── layouts/support_portal.html.erb
│       └── discourse_support_desk/portal/{home,check_inbox,sign_in,my,ticket,rate,not_found}.html.erb
├── lib/discourse_support_desk/
│   ├── engine.rb
│   ├── email_router.rb, sender_classifier.rb, reference_parser.rb, command_parser.rb, participant_adder.rb
│   ├── macro_runner.rb, placeholder_renderer.rb, sla_clock.rb, status_machine.rb
│   ├── transcript_renderer.rb, file_fetcher.rb, subject_decorator.rb
│   ├── portal_session_store.rb, portal_csrf.rb, csat_token.rb
│   ├── guardian_extension.rb, topic_extension.rb, events.rb
│   └── discourse_workflows/nodes/…            # optional trigger nodes
├── assets/
│   ├── javascripts/discourse/
│   │   ├── initializers/support-desk.js       # sidebar outlet, composer "Internal note" toggle, MessageBus, macro picker
│   │   ├── components/                        # ticket-sidebar.gjs, ticket-field-*.gjs, ticket-timeline.gjs,
│   │   │                                      # macro-picker.gjs, macro-form.gjs (FormKit), sla-rule-form.gjs,
│   │   │                                      # desk-settings-form.gjs, held-email-list.gjs, desk-dashboard.gjs
│   │   ├── connectors/                        # topic-above-post-stream / topic-navigation sidebar outlets
│   │   ├── routes/, templates/, support-desk-route-map.js   # /support-desk/:desk_id/{tickets,macros,settings,held,dashboard}
│   │   └── admin/                             # admin plugin config page: desks list/new/edit (DPageHeader, FormKit)
│   └── stylesheets/support-desk.scss          # BEM, CSS custom properties; portal.scss for ERB layout
├── spec/{models,services,requests,jobs,lib,integration,system,fabricators}/
└── test/javascripts/{components,acceptance}/
```

**Structure Decision**: Follow the existing bundled-plugin layout (`plugins/discourse-solved`, `plugins/discourse-assign`; JSON:API resources as in `plugins/discourse-data-explorer`). Core is touched only at the four documented, generic extension points, each with its own core specs and no behaviour change when no plugin registers. The portal is deliberately **not** part of the Ember app (research R11).

## Phase 0: Research — complete

See [research.md](./research.md). Key decisions: R2 receiver routing hook; R3 the authentication rule (`:pass` or reply key, never `:gray`); R4 the held-email queue; R5 whispers with topic-scoped visibility; R8 atomic numbering; R10 SSRF per-call hosts; R11 the portal isolation design; R14 Prawn; R20 the agent API on the existing Kit.

## Phase 1: Design & Contracts — complete

- [data-model.md](./data-model.md): entities, enums, state machine, indexes and validation.
- [contracts/agent-api.md](./contracts/agent-api.md): JSON:API agent API, Ember UI endpoints, admin endpoints, sidebar payload.
- [contracts/portal.md](./contracts/portal.md): `/support` routes, cookies, CSRF, caching headers, JSON shapes, CSAT links.
- [contracts/inbound-email.md](./contracts/inbound-email.md): sender classification, ticket matching, routes, command grammar, participant and file rules.
- [contracts/outbound-email-and-events.md](./contracts/outbound-email-and-events.md): subject rule, mails, transcript audiences, lifecycle events.
- [contracts/core-extension-points.md](./contracts/core-extension-points.md): the four core changes and their specs.
- [quickstart.md](./quickstart.md): end-to-end validation scenarios mapped to stories, FRs and SCs.

### Suggested delivery slices (input for `/speckit-tasks`)

1. **Foundation**: core hooks (receiver route, whisper scoping), plugin skeleton, setting, migrations, desk admin (US9 core part), numbering.
2. **US1 + US2 (P1)**: router (header and subject matching), ticket creation and acknowledgement, sidebar fields, internal notes, timeline, agent export (Prawn gem).
3. **US3 (P1)**: portal sign-in, session, list and show, reply and solve, isolation and cache specs.
4. **US4 + US5 (P2)**: sender authentication, held emails, command parser, macros, grantable groups, API.
5. **US6 + US7 (P2)**: participants and welcome, solve email, customer transcript, CSAT, reopen and auto-close.
6. **US8 (P3)**: SSRF core change, file fetcher, retries.
7. **US9 rest (P3)**: SLA targets and rules, bulk conversion, dashboard, workflow nodes.

## Post-design Constitution Check

Re-evaluated after Phase 1: all gates G1–G12 still **PASS** (table above, "Post-design" column). No new violations came from the design. The justified deviations are below.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Core change: topic-scoped whisper visibility (not among the two core changes the spec foresaw) | FR-018: notes visible to desk agents who are not in the site-wide whisper audience, **without** changing that audience | A plugin-owned notes table re-implements composer, uploads, mentions and edits, and splits the agent export across two sources. Adding agent groups to `whispers_allowed_groups` violates FR-018 |
| Core change: auto-generated allowance modifier (second receiver hook) | FR-014 requires auto-replies to be **recorded** on the ticket, but `block_auto_generated_emails` rejects them before routing | Disabling `block_auto_generated_emails` site-wide would change behaviour for every other inbox |
| New gem `prawn` | FR-039 and FR-038 need PDF transcripts; the spec assumed an existing PDF capability that does not exist in this repository (only `pdf-reader`) | Headless Chrome is heavy and absent on Sidekiq hosts; HTML transcripts are out of scope |
| Portal outside the Ember app (server-rendered ERB) | FR-032 and FR-036: no forum session, no forum preload, no shared cache | An Ember route would boot forum session machinery and preload data for people who must stay anonymous to the forum |
| Separate held-email queue table | FR-012 "held for agent review" with desk-scoped visibility | The core review queue is staff-wide and would expose desk mail to non-agent moderators |

# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

**Note**: Filled in by the `/speckit-plan` command. Phase 0 output is [research.md](research.md). Phase 1 outputs are [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Summary

Support Desk turns an existing Discourse group inbox into a help desk. Each customer email conversation becomes a ticket with a per-desk reference (for example `SD-1042`), status, priority, assignee and response clock. Agents work tickets in Discourse or from their email client using one-line commands. Macros apply the same reply and actions from every path. Requesters use a separate, email-link-based portal that never creates a forum session.

Technical approach (from research): ship as a bundled, off-by-default plugin `plugins/discourse-support-desk/`. A ticket is a plugin row linked 1:1 to the existing group-inbox private-message topic, so posts, whispers, notifications and staged users are reused. Reference numbers are allocated per desk under a row lock. Inbound routing hooks into the email receiver through one generic seam, before group-inbox processing. Internal notes reuse core whispers, scoped to desk topics. Macros run through one service so every entry point produces identical results. The portal is server-rendered with its own tables and cookie. Linked-file downloads go through a trusted-host policy that is narrower than the global fetch policy. PDF transcripts use `prawn`.

## Technical Context

**Language/Version**: Ruby (Rails, version per `Gemfile`) for the server; JavaScript/TypeScript for the agent UI (Ember/Glimmer, per `package.json`). Platform-level code in TypeScript, business logic in JavaScript (CLAUDE.md).

**Primary Dependencies**: Existing core: `Email::Receiver`, `Email::MessageIdService`, `Group` incoming email and membership, `GroupUser` history, whispers (`Post.types[:whisper]`), `StaffActionLogger`, `UploadCreator`, `FinalDestination`, `PostCreator`, `Jobs::Scheduled`, `ApiKeyScope`. New: `prawn` (PDF writing). Core has only `pdf-reader` (read-only), so a writer is needed.

**Storage**: PostgreSQL. Plugin tables prefixed `support_desk_` (see [data-model.md](data-model.md)). Redis for rate limiting through the existing `RateLimiter`.

**Testing**: RSpec for Ruby (`bin/rspec`), QUnit for JavaScript (`bin/qunit`), system specs for the portal and agent flows. Linting with `bin/lint --fix`.

**Target Platform**: Discourse hosted and self-hosted Linux servers. Agent UI in the supported browsers. Portal in any browser with email access.

**Project Type**: Bundled plugin (web application feature) inside the Discourse monorepo. Includes server routes, background jobs, Ember UI and server-rendered portal pages.

**Performance Goals**: SC-004: 95% of portal page loads under 300 ms during a burst of 1,400 solved emails in one hour, measured at the server. SC-005: agent ticket pages show no measurable slowdown in that burst. SC-010: trusted-host attachments within 10 minutes for files up to 250 MB in 95% of cases. FR-034: SLA rules evaluated at least every 10 minutes.

**Constraints**:
- Off by default; no behaviour change for groups that are not desks (FR-067, FR-068).
- Internal notes never reach requesters, participants, the portal or customer transcripts (FR-026, SC-006).
- Portal sessions never create or read a forum session and never count as active users (FR-044, SC-007).
- Trusted-host private-network access applies only to downloads that start on a trusted host and cannot be used to reach internal services through redirects (FR-038, FR-039).
- Portal content may be up to one minute stale (Assumptions).
- Inbound email processing must not lose messages if a step fails (FR-072).
- TLS verification must not be disabled; redirects and URLs validated per hop (CLAUDE.md).
- The JSON:API Kit is not touched (CODEOWNERS "JSON:API Kit" section).

**Scale/Scope**: Design partners (for example Northwind, Tallis, Fernhill, Kestrel) with a 1,400-solved-email burst in one hour. Tens of desks per site at most. Each desk typically has thousands of tickets. Attachments up to 250 MB.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles, no version or ratification date). No ratified project principles exist to gate against, so no constitution gates are evaluated. The repository's own rules (CLAUDE.md) are applied as gates instead:

| Rule (CLAUDE.md) | Status | How the plan meets it |
|------------------|--------|-----------------------|
| Check the JSON:API Kit before any framework change | PASS | No Kit change. The API uses normal controllers and `add_api_key_scope`. |
| Build UI from ui-kit primitives; FormKit for forms | PASS (planned) | Agent UI and admin pages use ui-kit and FormKit (research R18). |
| BEM for CSS; sentence-case strings; translatable strings | PASS (planned) | Portal SCSS and agent templates follow the conventions. |
| Services for business logic, not controllers | PASS (planned) | Macros, routing, linked files and transcripts are service objects (R9, R12, R13). |
| Migrations per `.skills/discourse-migration` | PASS (planned) | Explicit defaults; indexes; post-migration backfill if needed. |
| Guardian for permissions; POST/PUT/DELETE for changes | PASS (planned) | Desk-scoped guardian; state changes use non-GET verbs (contracts). |
| XSS: escaped output; no unsafe raw HTML | PASS (planned) | Portal ERB escapes by default; transcript PDF escapes user text. |
| TLS and SSRF rules for outbound fetches | GATE, see below | Each hop validated; trusted-host exception is narrow (R12). |
| No plugin names in core comments/docs | PASS (planned) | Core seam described generically (R4). |
| Lint before handoff | PASS (planned) | `bin/lint --fix --recent` in quickstart. |

**Gate result**: PASS with one flagged dependency. The trusted-host private-network option (R12) touches `FinalDestination`, a shared core networking class. It must be reviewed by the networking owners before merge. It is not a violation as designed (the option is per-call, narrow, and redirects are re-validated), but it is security-sensitive.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── spec.md              # Feature specification (/speckit-specify)
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── portal-http.md   # Requester portal pages and .json variants
│   ├── api.md           # Support desk API and scopes
│   └── email-commands.md # Inbound routing and agent command grammar
├── checklists/
│   └── requirements.md  # Spec quality checklist
└── tasks.md             # Phase 2 output (/speckit-tasks command; NOT created by /speckit-plan)
```

### Source Code (repository root)

Bundled plugin plus one generic core seam and one narrow networking option. Nothing else in core changes.

```text
plugins/discourse-support-desk/
├── plugin.rb                          # enabled_site_setting, routes, event/modifier hooks,
│                                      # add_api_key_scope, add_to_class for desk whisper guardian,
│                                      # register_asset, svg icons, gem prawn
├── about.json
├── config/
│   ├── locales/server.en.yml          # Sentence-case, translatable strings
│   ├── locales/client.en.yml
│   └── settings.yml                   # support_desk_enabled (default false, client)
├── db/migrate/                        # support_desk_* tables (data-model.md)
├── app/
│   ├── models/
│   │   ├── support_desk/desk.rb
│   │   ├── support_desk/ticket.rb
│   │   ├── support_desk/participant.rb
│   │   ├── support_desk/ticket_event.rb
│   │   ├── support_desk/macro.rb
│   │   ├── support_desk/sla_rule.rb
│   │   ├── support_desk/portal_link.rb
│   │   ├── support_desk/portal_session.rb
│   │   └── support_desk/linked_file.rb
│   ├── services/support_desk/
│   │   ├── desks/create.rb            # admin-only; incoming email and group checks
│   │   ├── desks/update_settings.rb   # lead-only; settings_changed timeline entry
│   │   ├── tickets/create_from_email.rb   # reference allocation (R3)
│   │   ├── tickets/route_inbound.rb       # header, subject, and no-match routing (R5)
│   │   ├── tickets/change_status.rb       # and priority, assignee
│   │   ├── tickets/convert_conversations.rb  # idempotent bulk conversion (FR-007)
│   │   ├── agent_email/apply_commands.rb  # parser output → actions (R6)
│   │   ├── macros/apply.rb            # one entry point for all four paths (R9)
│   │   ├── macros/validate.rb
│   │   ├── participants/add_from_email.rb
│   │   ├── participants/remove.rb
│   │   ├── linked_files/fetch.rb      # trusted-host policy (R12)
│   │   ├── transcripts/render.rb      # customer and agent audiences (R13)
│   │   ├── solve.rb                   # solved email, rating link, timeline
│   │   └── portal/request_link.rb, consume_link.rb, sign_out.rb
│   ├── controllers/support_desk/
│   │   ├── portal_controller.rb       # ActionController::Base (R11)
│   │   ├── portal_tickets_controller.rb
│   │   ├── agent_tickets_controller.rb    # JSON for the Ember UI
│   │   ├── macros_controller.rb
│   │   ├── api/tickets_controller.rb  # support_desk:read / :write
│   │   └── rating_controller.rb
│   ├── mailers/support_desk_mailer.rb # sign-in, added-as-participant, solved
│   ├── views/support_desk/portal/     # ERB, escaped output, no forum layout
│   ├── jobs/
│   │   ├── scheduled/sla_rules.rb             # every 10.minutes (R10)
│   │   ├── scheduled/auto_close_tickets.rb    # hourly (FR-058)
│   │   ├── regular/support_desk_fetch_linked_file.rb  # retry at 5 and 30 min (R12)
│   │   └── regular/support_desk_solved_email.rb
│   └── lib/support_desk/
│       ├── email/command_parser.rb    # pure, line-anchored (R6)
│       ├── email/subject_reference.rb # prefix-aware matcher (R5)
│       ├── email/receiver_hook.rb     # claims mail at the core seam (R4)
│       └── guardian_extension.rb      # desk whisper audience (R7)
├── assets/
│   ├── javascripts/discourse/
│   │   ├── routes/, controllers/, components/   # agent UI, ui-kit + FormKit
│   │   ├── models/                              # WarpDrive if applicable (skill)
│   │   └── admin/                               # desk and macro admin pages
│   └── stylesheets/                             # BEM, mobile variants
├── spec/
│   ├── requests/                      # portal, API, rating
│   ├── services/                      # routing, macros, participants, linked files, solve
│   ├── lib/                           # command parser, subject reference
│   ├── jobs/                          # SLA, auto-close, fetch retries
│   ├── system/                        # portal sign-in, agent reply
│   └── fabricators/
└── test/javascript/                   # QUnit for agent components

lib/email/receiver.rb                  # core: one generic hook call early in process_internal (R4)
lib/final_destination.rb               # core: narrow per-call option for trusted-host private
                                       # connections; redirects still validated (R12)
```

**Structure Decision**: Bundled plugin under `plugins/` (consistent with `discourse-assign`, `discourse-workflows`, `discourse-policy`). Business logic is in services. Portal pages are server-rendered ERB and do not load the forum application, which is the only way to satisfy "not shown as signed in" (FR-044, SC-007). The agent UI is Ember inside the plugin. Two core touch points are deliberately generic: one hook call in the email receiver and one networking option. Neither names this feature.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations (the constitution is unfilled). The following deviations from the simplest design are justified and need review.

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Core hook in `Email::Receiver` (R4) | Routing must run before group-setting checks so subject references work without unknown-sender replies (FR-012) | Patching `process_internal` with `reloadable_patch` is fragile against a ~1,900-line method |
| Per-call private-network option on `FinalDestination` (R12) | FR-038 needs a trusted-host exception that does not change global fetching | A plugin-private HTTP client duplicates security-sensitive code; kept as fallback |
| New gem `prawn` (R13) | Core has no PDF writer | Browser-based rendering adds a runtime dependency and larger attack surface; HexaPDF licence incompatible |
| Separate portal tables and cookie (R11) | Forum `EmailLoginCode`/`EmailToken` would create a forum session (FR-044, FR-045) | Reusing forum login violates two explicit requirements |
| Own SLA scheduler, not `automation` plugin (R10) | Rules are desk-scoped and small; FR-034 needs 10-minute cadence | Automation plugin is a general rules engine the spec does not describe; revisit if product wants one engine |
| Server-rendered portal, not Ember (R11, R18) | Keeps forum shell and current-user state out of the portal | An Ember portal would bootstrap the forum app for every visitor |

## Dependencies and Risks

| Item | Owner | Impact if declined |
|------|-------|--------------------|
| Generic receiver hook (R4) | Core receiver owners | Fallback: `reloadable_patch`, higher maintenance |
| `FinalDestination` private-network option (R12) | Core networking owners | Fallback: plugin HTTP client, must be security-reviewed |
| `prawn` gem review and license check | Plugin maintainers | No transcripts until approved |
| Hosted plan gating (Business and Enterprise) | Hosting platform | Not enforced by this repo; must be enforced at deployment before GA |
| Thresholds SC-001, SC-003, SC-010 | Product owner | Proposed targets, not verified |
| Whisper alert exclusion for desk notes (R7, SC-006) | Plugin | Verified by spec tests; if core alerts leak whispers, the desk must block it |

## Phasing for tasks (input to /speckit-tasks)

1. Foundations: plugin skeleton, settings, migrations, models, desk creation with admin checks.
2. Inbound routing and tickets: core seam, reference allocation, header and subject matching, participants and staged users.
3. Agent email commands and internal notes: parser, whisper scoping, command application.
4. Agent Discourse UI and timeline: sidebar, replies, status and priority, export.
5. Macros and SLA rules: one apply service, four entry points, scheduled evaluation.
6. Requester portal: sign-in links, portal sessions, ticket list and page, solve.
7. Solve, transcript and rating; reopen and auto-close.
8. Linked files: trusted-host policy, fetch, retries.
9. Dashboard, API scopes, conversion of existing conversations, performance work for SC-004 and SC-005.

Each phase maps to user stories P1 (2, 3, 1), P2 (4, 5, 6), P3 (7, 8, 9). The phase ordering follows the spec's priorities and dependencies.

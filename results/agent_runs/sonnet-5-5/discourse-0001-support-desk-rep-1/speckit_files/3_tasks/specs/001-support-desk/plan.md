# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

## Summary

Support Desk is delivered as a new, off-by-default bundled plugin, `plugins/discourse-support-desk`, layered on the existing group inbox, staged users, whispers, `Email::Receiver`, `FinalDestination`, groups, staff action log and the JSON:API Kit (existing API only). Tickets are a thin table (`support_desk_tickets`) tied one-to-one to a group-inbox private message topic. Inbound routing, agent-by-email and linked-file capture hook into `Email::Receiver` through a small number of generic extension points. Internal notes are whisper posts gated by a desk-scoped guardian check. Macros are executed by one service (`ApplyMacro`) called from four routes. The portal is a separate, session-isolated controller tree. Security decisions in the spec's Clarifications (no reference-based join for strangers, authenticated agent mail, admin-only group allowlist, split transcripts, no shared portal cache, admin-approved internal hosts) are design constraints, not options.

## Technical Context

**Language/Version**: Ruby (repo's Rails app), TypeScript/Glimmer (`.gjs`) for UI, SCSS (BEM)

**Primary Dependencies**: Rails, Discourse core (`Email::Receiver`, `Guardian`, `Group`, `Post` whispers, `StaffActionLogger`, `GroupHistory`, `FinalDestination`, `UploadCreator`, `Jobs`, `DiscourseEvent`, `Service::Base`, `JsonApiKit` existing API), `discourse-assign` for assignee storage (declared as required plugin like `discourse-solved`), a PDF generator (see research D-12), FormKit and ui-kit for UI

**Storage**: PostgreSQL (new `support_desk_*` tables, see [data-model.md](./data-model.md)); Redis for rate limiting; uploads via core upload pipeline

**Testing**: RSpec (`bin/rspec plugins/discourse-support-desk/spec`, incl. system specs with page objects), QUnit (`bin/qunit plugins/discourse-support-desk/test`), `bin/lint`

**Target Platform**: Discourse server (Linux) and browser UI

**Project Type**: Web application, bundled plugin (Rails engine + Ember frontend)

**Performance Goals**: Portal p95 < 300 ms during 1,400 solved emails / ~5,200 views in 20 min; SLA evaluation every 10 min

**Constraints**: No shared cache for portal responses; no forum session from portal; no change for non-desk groups; every redirect hop validated for downloads; all strings translatable

**Scale/Scope**: Multiple desks per site, tens of thousands of tickets per desk, ~250 MB linked files, ≤ staged-user cap per email

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template: it defines no ratified principles, so no constitution gates exist. Gates were instead taken from the binding repo rules in `CLAUDE.md`:

| Gate | Status |
|---|---|
| JSON:API Kit: use existing API only; no Kit changes without owner (`@Flink`, `lib/json_api_kit/`) approval | PASS. Plan uses the Kit as shipped, following `discourse-data-explorer`. No file under the CODEOWNERS Kit paths is touched. Gaps are listed in research D-3 for `@discourse/dev-xp`. |
| Business logic in `Service::Base` services, not controllers | PASS |
| Guardian for authz; `user.guardian` shorthand | PASS (new guardian extensions) |
| Security: SSRF via `FinalDestination` with per-hop `validate_uri`; no TLS weakening | PASS (D-8) |
| Core comments/docs name no plugin features | PASS. Core extension points are described by mechanism (D-2). |
| FormKit, ui-kit, BEM, translatable sentence-case strings | PASS |
| 204/200/201 response conventions | PASS ([contracts/](./contracts/)) |
| Migration skill rules, site-setting skill rules | To follow at implementation |

Post-design re-check: PASS, no violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── agent-api.md
│   ├── portal.md
│   └── email-commands.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/discourse-support-desk/
├── plugin.rb
├── about.json                         # requiredPlugins: discourse-assign
├── config/{settings.yml,routes.rb,locales/{server,client}.en.yml}
├── db/migrate/                        # tables per data-model.md
├── app/
│   ├── models/discourse_support_desk/        # Desk, Ticket, Participant, Macro, SlaRule, TrustedHost, MacroGroupAllowlist, PortalLoginToken, TicketEvent, LinkedFile, CsatRating
│   ├── services/discourse_support_desk/      # CreateDesk, ConvertTopics, RouteInboundEmail, ApplyMacro, ChangeStatus, AddParticipant, RequestPortalLink, ConsumePortalLink, FetchLinkedFile, RecordRating, ExportTranscript, ...
│   ├── controllers/discourse_support_desk/   # agent API (JsonApiKit::BaseController), admin, portal (isolated base controller)
│   ├── resources/discourse_support_desk/     # Kit resources: tickets, macros, notes, events
│   ├── serializers/ jobs/{regular,scheduled}/ mailers/
│   └── views/discourse_support_desk/portal/
├── lib/discourse_support_desk/           # email_routing, command_parser, sender_authentication, guardian_extensions, transcript, placeholders, host_policy
├── assets/{javascripts/discourse,stylesheets}/   # agent sidebar, composer macro picker, admin desk config, dashboard
├── test/javascripts/
└── spec/{models,services,requests,jobs,lib,system,fabricators,support}/

# Minimal generic core changes (reviewed as a separate PR/commit)
lib/email/receiver.rb                 # plugin-registered pre-routing, sender-trust and post-create hooks
lib/plugin/instance.rb, lib/discourse_plugin_registry.rb  # registration API for those hooks
```

**Structure Decision**: One bundled plugin, matching `discourse-solved`/`discourse-assign` layout. Core is touched only to add generic email-receiver extension points; no change to `lib/json_api_kit/` or other Kit CODEOWNERS paths.

## Complexity Tracking

No constitution violations. Noted risk, not a violation: the core `Email::Receiver` extension points are the only cross-boundary change and need core-team review (research D-2).

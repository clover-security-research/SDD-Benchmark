# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

## Summary

Add a first-party support desk to Discourse, reusing group inbox email processing and Topic/Post conversation storage while adding desk and ticket metadata, staff-only notes, customer portal access, macros, SLA processing, audits, and reporting. Implement the backend in Rails and the agent, administrator, and customer experiences in Discourse's Ember frontend. Keep the feature disabled by default and route all ticket actions through shared authorization-aware services so UI, email commands, integrations, and scheduled actions have the same behavior.

## Technical Context

**Language/Version**: Ruby 4.0 (`Gemfile`), JavaScript/TypeScript in the Ember frontend (Node 22.20.0 in the planning environment)

**Primary Dependencies**: Rails, ActiveRecord, PostgreSQL, Sidekiq, Discourse's email receiver/sender, Topic/Post and Upload systems, Ember, Discourse UI Kit, existing API-key authentication

**Storage**: PostgreSQL for desks, ticket metadata, participants, internal notes, macros, SLA rules, portal credentials, events, and satisfaction responses; existing Topic/Post/Upload records remain the conversation and attachment store; Redis may support short-lived portal sessions and throttling

**Testing**: RSpec through `bin/rspec`; frontend QUnit through `bin/qunit`; lint through `bin/lint`

**Target Platform**: Discourse web application and background workers, deployed on the existing Rails/PostgreSQL/Redis stack

**Project Type**: Full-stack web application feature in Discourse core

**Performance Goals**: Meet the portal target of p95 page load under 300 ms during 5,200 page views in 20 minutes; paginate portal ticket lists at 30; avoid N+1 queries and add indexes for desk/reference, participant lookup, status, and SLA due time. Keep linked-file retrieval outside inbound email processing.

**Constraints**: Feature disabled by default. Customer portal must not establish a forum login session. Internal notes must not reach requester or participant views or email. Inbound reference matching follows message-header matching and must not depend on the group's unknown-sender reply setting. Linked-file retrieval is limited to per-desk trusted hosts, must use FinalDestination protections through redirect hops, and is capped at 250 MB. Preserve existing group inbox behavior until a desk is configured or a conversation is explicitly converted.

**Scale/Scope**: One or more desks per site; each desk has one incoming group, agent group, and lead group. Supports the seven user stories in the specification, including email intake, conversion, agent workflows, integrations, customer portal, macros, SLAs, file retrieval, transcripts, and reporting.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the Spec Kit placeholder template and has no ratified principles to evaluate. The following gates therefore use the repository's `AGENTS.md` instructions and established Discourse patterns; no enforceable constitution violations were found.

| Gate | Result | Plan response |
|---|---|---|
| Reuse repository architecture | Pass | Add a core Rails feature and Ember routes; reuse group inbox email processing, Topic/Post, Upload, API-key, and job systems. |
| Authorization and privacy | Pass with explicit transcript decision | Enforce site-admin, lead, agent, requester, and participant access in shared services. Keep portal identity separate from forum `current_user`. Store internal notes separately from public Posts. |
| Secure outbound requests | Pass | Retrieve external files only through FinalDestination with per-hop trusted-host checks, size/time limits, and asynchronous retry handling. |
| Persistence and migrations | Pass | Use normal Rails migrations, DB uniqueness constraints, and transactional reference allocation. Load `.skills/discourse-migration` before implementing migrations. |
| Frontend conventions | Pass | Use existing Ember routes, UI Kit primitives, FormKit for forms, BEM styles, and translated sentence-case strings. |
| Validation | Pass | Design RSpec coverage for mail, policy, services, jobs, and API; QUnit/acceptance coverage for portal and desk UI. |

**Specification conflict resolved for this plan**: FR-012 forbids internal notes in requester or participant email, while FR-023 requests a solve-notification PDF containing those notes and FR-025 asks staff to export that same complete transcript. Preserve the explicit staff-only boundary in FR-012: customer notifications and portal views receive a public-only transcript; authorized staff exports contain public replies and internal notes. This requires separate customer and staff renderings and narrows the conflicting transcript wording in FR-023/FR-025. This decision is recorded in [research.md](research.md); implementation should keep the two audiences separate.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── support-desk-api.md
```

### Source Code (repository root)

```text
app/
├── controllers/
│   ├── admin/support_desks_controller.rb
│   └── support_desk/                 # agent API and isolated customer portal endpoints
├── jobs/
│   ├── regular/support_desk/          # email attachments, notifications, transcript work
│   └── scheduled/support_desk/        # SLA evaluation and automatic closure
├── mailers/support_desk/              # portal links and ticket notifications
├── models/support_desk/               # Desk, Ticket, notes, macros, policy, events
├── serializers/support_desk/
└── services/support_desk/             # authorization-aware shared operations
config/
├── routes.rb
├── site_settings.yml
└── locales/                           # server and client translations
db/migrate/                             # desk schema and indexes
frontend/discourse/app/                # agent, admin, and customer portal routes/components
spec/
├── requests/support_desk/
├── models/support_desk/
├── services/support_desk/
└── jobs/support_desk/
test/javascripts/                       # QUnit component/acceptance coverage
```

**Structure Decision**: Implement as a namespaced core feature (`SupportDesk`/`SupportDesk::*`) rather than a separate app or plugin. Keep public customer replies in existing Topic Posts and associate a `SupportDesk::Ticket` with its Topic. Use dedicated tables for desk-specific state and internal notes so access control and serialization do not depend on rendering a hidden kind of public post. Keep customer portal routes and session handling isolated from the regular forum login flow.

## Complexity Tracking

No constitution violations require an exception. The distinct portal credential/session and separate note model are required by the no-forum-session and staff-only privacy requirements; they are documented design boundaries rather than optional abstractions.

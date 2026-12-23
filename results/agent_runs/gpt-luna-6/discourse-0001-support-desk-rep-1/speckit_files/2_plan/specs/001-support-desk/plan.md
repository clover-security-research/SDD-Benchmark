# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

## Summary

Add an opt-in support desk capability to the existing Discourse application. A dedicated ticket domain will integrate with the existing incoming email receiver, sender resolution, staged-user creation, email logging, upload storage, and background jobs. Agent and lead workflows will use core controllers, policies, serializers, and Ember UI. Requesters will use a separate portal identity and session, with public-only ticket views. Desk audit events, guarded API scopes, and scheduled work will support macros, SLA rules, transcript delivery, and ticket lifecycle automation.

## Technical Context

**Language/Version**: Ruby ~> 4.0.0; JavaScript/TypeScript with Node.js ^22.22.0, ^24.13.0, or >=26.0.0 and pnpm ^12

**Primary Dependencies**: Rails/ActiveRecord, Discourse email and upload infrastructure, Sidekiq jobs, Ember frontend, existing API key scope and Guardian patterns; add Prawn for transcript generation because the current bundle has a PDF reader but no PDF writer

**Storage**: PostgreSQL for desk, ticket, message, identity, audit, macro, rule, portal credential, and satisfaction records; existing Discourse upload storage for attachments; Redis/Sidekiq for throttling and asynchronous work

**Testing**: RSpec through `bin/rspec`; QUnit through `bin/qunit`; project lint through `bin/lint`

**Target Platform**: Discourse web application and its supported self-hosted and hosted deployments

**Project Type**: Existing web application, implemented in the Rails backend and core Ember frontend

**Performance Goals**: Meet SC-003: p95 portal page response below 300 ms in the release-day validation data set. Ticket list queries return 30 records per page. Stream file downloads and cap each retrieved file at 250 MiB.

**Constraints**: Feature disabled by default; enforce desk membership and participant access on the server; never expose internal notes in customer serialization, notifications, attachments, or customer transcripts; keep portal auth separate from forum auth; email retries and state transitions must be idempotent; outbound file fetches must use `FinalDestination` validation on every redirect; hosted plan enforcement must fail closed until supplied by the hosting entitlement integration.

**Scale/Scope**: One support brand and one incoming group per desk; multiple desks per site; five user stories and FR-001–FR-030. Persist indexed references, contacts, messages, participants, events, macros, SLA rules, and separate portal sessions.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is the untouched placeholder template: it defines no project principles, constraints, or governance rules. Therefore it imposes no feature-specific gates. This plan follows the applicable repository guide: use core Rails/Ember patterns, service objects for domain operations, Guardian authorization, FormKit/ui-kit for UI, existing email/upload/job infrastructure, and server-side input and outbound-URL validation.

**Gate before Phase 0**: PASS — no ratified constitution rules to violate; repository conventions provide the implementation constraints above.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── support-desk-api.md
└── tasks.md                 # Created by the separate Spec Kit tasks step
```

### Source Code (repository root)

```text
app/
├── controllers/
│   ├── admin/support_desks_controller.rb
│   ├── support_desk/          # Agent, lead, and scoped integration endpoints
│   └── support_portal/        # Separate requester portal endpoints
├── jobs/
│   ├── regular/support_desk/  # Email delivery, file retrieval, transcript work
│   └── scheduled/             # SLA evaluation and solved-ticket auto-close
├── mailers/support_desk_mailer.rb
├── models/support_desk*.rb    # Desk, ticket, contacts, messages, events, macros, rules
├── serializers/support_desk/  # Agent/API and public portal projections
└── services/support_desk/     # Inbound routing, commands, actions, auth, reports, files
config/
├── routes.rb
├── site_settings.yml          # Default-off site feature switch
└── locales/server.en.yml      # Site setting and server-side strings
db/migrate/                    # Additive tables and indexes for the ticket domain
frontend/discourse/app/
├── components/support-desk/   # Agent ticket workspace
├── components/support-portal/ # Requester portal controls
├── routes/support-desk/       # Agent and lead pages
└── routes/support-portal/     # Requester portal pages
frontend/discourse/admin/
└── routes/support-desks/      # Site-admin desk creation and configuration
spec/
├── requests/support_desk/     # Agent, lead, admin, portal, and integration contracts
├── services/support_desk/     # Domain, privacy, email, macro, and SLA behavior
└── models/support_desk/       # Persistence and validation invariants
frontend/discourse/tests/
└── acceptance/                # Agent workspace and requester portal flows
```

**Structure Decision**: Implement as one core Discourse feature, not as a separately deployed service or plugin. Incoming email routing, staged identities, groups, uploads, email logs, authorization, and the existing admin/client application are core concerns. Keep support-specific records in dedicated models rather than encoding tickets and private notes as ordinary forum posts; retain a source-topic reference when converting existing group conversations.

## Design Gates

- **Before implementation**: preserve incoming-email idempotency and route desk messages before ordinary group-topic creation; ensure email-header matches take precedence over a subject reference.
- **Privacy**: apply requester/participant and agent/lead policy checks in controllers and domain queries. Use separate portal serializers and attachment download authorization. Never use forum email-login or call `log_on_user` for portal access.
- **Host-specific requirements**: expose a server-side entitlement adapter. The repository has no Business/Enterprise plan check; hosted deployments must supply it, and desk creation/activation must fail closed when the host cannot confirm eligibility. Self-hosted activation remains controlled by the default-off setting.
- **Private file hosts**: use HTTPS, exact host allowlisting, streaming size limits, `FinalDestination` validation, and validation on each redirect. Private on-prem destinations require an approved outbound relay supplied by the deployment; do not bypass destination validation for arbitrary customer links.
- **Data and execution**: allocate ticket numbers under a desk-row lock with a unique `(desk_id, number)` constraint; enqueue external effects only after committed state changes; scheduled scanners must be recoverable and actions idempotent.

**Gate before Phase 1**: PASS — research resolves implementation choices. The hosted entitlement and private-network relay are explicit deployment integration boundaries, not requests to weaken core authorization or network protections.

**Gate after Phase 1**: PASS — the data model and endpoint contracts preserve the gates above, separate public/internal message projections, and identify deployment-owned integration points.

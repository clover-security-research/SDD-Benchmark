# Implementation Plan: Support Desk

**Branch**: `001-support-desk` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-support-desk/spec.md`

## Summary

Add an optional Support Desk feature to Discourse core. Each desk is attached to an existing group inbox; a ticket is represented by that group's private conversation and a dedicated ticket record. Reuse Discourse's email receiver, staged-user identity handling, group permissions, post storage, notification infrastructure, background jobs, and API-key authentication, with focused domain services for ticket state, macros, portal access, and service rules. Keep portal credentials separate from forum login and put internal notes in a distinct data model so customer responses, emails, attachments, and transcripts can exclude them by construction.

## Technical Context

**Language/Version**: Ruby 4.0 (`Gemfile`), JavaScript/TypeScript (Discourse Ember frontend)

**Primary Dependencies**: Rails/ActiveRecord, PostgreSQL, Discourse `Email::Receiver` and `Email::Sender`, Guardian, MessageBus, existing attachment and PDF facilities, Ember frontend and UI Kit

**Storage**: PostgreSQL via ActiveRecord; existing `topics`, `posts`, `groups`, `users`, and `incoming_emails`, with new Support Desk domain tables

**Testing**: RSpec through `bin/rspec`; QUnit through `bin/qunit`; repository lint through `bin/lint`

**Target Platform**: Discourse web application and background workers

**Project Type**: Integrated Rails web application with Ember frontend

**Performance Goals**: Requester ticket list and detail pages under 300 ms p95 for the spec's 5,200 portal page views in 20 minutes; first page returns at most 30 tickets

**Constraints**: Feature disabled by default; forum login and portal session remain isolated; internal notes are never exposed to customer surfaces; preserve email idempotency and group inbox behavior; use FinalDestination URL validation for linked-file retrieval; enforce desk role checks server-side; use 24/7 elapsed time for service targets

**Scale/Scope**: Multiple desks per site, at most one desk per group; sequential non-reused ticket numbers within each desk; requester and participant access scoped to current ticket relationships

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains template placeholders and no ratified project principles or gates. No binding constitution violations can therefore be assessed. The design follows the repository guidance: use existing Rails/ActiveRecord and Ember conventions, Guardian authorization, `bin` helpers, the existing email pipeline, secure outbound URL handling, and narrowly scoped changes to shared core behavior. No JSON:API Kit framework change is proposed.

**Gate**: PASS WITH NOTE — no project constitution content is ratified; repository conventions are used as the effective design constraints.

## Project Structure

### Documentation (this feature)

```text
specs/001-support-desk/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── http-api.md
```

### Source Code (repository root)

```text
app/
├── controllers/support_desk/       # Staff, portal, and API request boundaries
├── jobs/regular/support_desk/       # Email follow-up, file retrieval, rules, auto-close
├── mailers/support_desk/            # Acknowledgements, notifications, portal links
├── models/support_desk/             # Desk, ticket, event, participant, macro, rule, portal credentials
├── serializers/support_desk/        # Agent, portal, and integration response shapes
└── services/support_desk/           # Routing, state changes, macros, transcripts, reporting

config/
└── site_settings.yml                # Disabled-by-default feature setting

db/migrate/                          # Support Desk schema changes
lib/email/receiver.rb                # Narrow inbound matching and agent-command integration

frontend/discourse/app/
├── routes/                           # Desk agent and requester portal routes
├── components/                       # Queue, ticket, macro, and portal UI
└── templates/                        # Desk and portal page templates

frontend/discourse/admin/
├── routes/                            # Site-admin desk setup
├── components/                        # Admin and lead configuration UI
└── templates/                         # Admin and lead configuration pages

spec/
├── requests/support_desk/            # Staff, requester portal, and API contracts
├── services/support_desk/            # Domain services and workflow behavior
└── jobs/regular/support_desk/        # Delayed rules, retrieval, and auto-close behavior

test/javascripts/                     # Frontend unit/integration coverage
```

**Structure Decision**: Implement as a namespaced core feature because inbound email precedence, existing group conversations, and forum-independent portal authentication cross core boundaries and need a narrow core receiver integration. Keep business logic in `SupportDesk` models/services/jobs, with separate controllers and serializers for agent, portal, and integration audiences. Do not route this through a plugin adapter or modify the JSON:API Kit.

## Design Decisions

- Keep ticket reference, status, priority, due times, and assignment in a dedicated ticket record linked one-to-one to a group conversation topic. Keep public replies as existing posts. Store internal notes separately from posts to prevent accidental inclusion in customer mail, portal responses, or customer transcripts.
- Resolve inbound references in a Support Desk branch before generic group reply fallback. Prefer a verified email-header match; otherwise accept only a valid reference scoped to the addressed desk. Preserve `IncomingEmail` Message-ID deduplication and normal email validation.
- Use existing staged users and primary/secondary email matching for message authors. Track current ticket participants separately from forum group membership. Participant removal revokes portal visibility and future mail unless another requester/agent relationship applies.
- Add a dedicated portal sign-in token/session model. Store token digests, consume tokens atomically once, expire links after 30 minutes, and issue a 30-day portal-only session. Portal controllers must not set or refresh the Discourse forum session.
- Use one macro-application service for UI, agent email commands, service rules, and the integration API. Store ordered, typed action records and validate all referenced users/groups before applying the sequence.
- Run service rules and auto-close checks as delayed/background work that reloads and rechecks ticket state under a lock before applying changes. Record system as actor for autonomous changes.
- Fetch trusted-host files asynchronously through `FinalDestination`; validate the initial URL and every redirect destination, enforce the 250 MB cap while streaming, and preserve the original link. Retry after 5 and 30 minutes; write diagnostics only as internal notes.
- Use dedicated portal and customer mail serializers/templates that select public posts only. Agent transcript export can combine public posts and internal notes; solved email PDF includes public posts only.
- Enforce integration endpoints with existing Discourse API-key authentication plus the same Guardian desk-role checks. Use a small versioned REST contract; no framework-level JSON:API Kit change is needed.
- Treat commercial eligibility as a deployment-level concern for this v1 implementation. The application adds a disabled-by-default site setting and administrator control, but does not introduce a new billing or entitlement framework absent from this repository.

## Constitution Check (Post-Design)

The post-design review still passes against the repository conventions available in this checkout. Data stays in PostgreSQL/ActiveRecord; request authorization stays in Guardian-aware controller/service boundaries; scheduled work rechecks current state; public and internal content have separate serialization paths; the only shared pipeline change is the minimal email-receiver seam necessary to meet routing requirements. The feature's size is inherent in the supplied scope and does not require a new project or framework.

**Gate**: PASS WITH NOTE — same constitution-file limitation as above; no unjustified architecture exception identified.

## Complexity Tracking

No constitution violation requires an exception. The added domain models and separate portal boundary are required by the supplied privacy, workflow, and identity requirements.

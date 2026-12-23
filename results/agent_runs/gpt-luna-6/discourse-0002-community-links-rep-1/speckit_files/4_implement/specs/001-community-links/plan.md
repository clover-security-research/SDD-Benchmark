# Implementation Plan: Community Links

**Branch**: `001-community-links` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

## Summary

Add an opt-in, core Discourse capability for administrators to link two Discourse sites and for category managers to establish directional category bridges. Implement this as Rails models and services with signed, versioned HTTPS requests, PostgreSQL-backed event/outbox and receipt records, and Sidekiq jobs for delivery, retries, backfill, and reconciliation. Use existing topic/post domain services so received content is rendered and indexed locally. Add admin and category-management flows in Discourse's existing frontend, with Guardian authorization on both sides of every action.

## Technical Context

**Language/Version**: Ruby 4.0, Rails 8.1; JavaScript/Glimmer and TypeScript in the Discourse frontend (Node.js 22/24/26 supported by package.json).

**Primary Dependencies**: Rails/Active Record, Sidekiq jobs, PostgreSQL, Redis, Discourse's `PostCreator`/`PostRevisor`/`PostDestroyer`, Guardian, `FinalDestination`, and `UploadCreator`. No new runtime dependency is planned.

**Storage**: PostgreSQL for links, bridges, category and conversation mappings, remote identities, durable outbound events, inbound receipts, and delivery attempts. Redis/Sidekiq provides job execution and coordination; it is not the source of truth for queued events.

**Testing**: RSpec for models, services, jobs, requests, and two-site protocol behavior; QUnit for admin and category bridge frontend flows. Use `bin/rspec`, `bin/qunit`, and `bin/lint` per repository guidance.

**Target Platform**: Discourse server-to-server over HTTPS and the Discourse web application.

**Project Type**: Existing Rails web application with an Ember/Glimmer frontend.

**Performance Goals**: Meet SC-001: at least 95% of eligible topic/post changes appear at the receiving site within 10 seconds of acceptance for delivery at design-partner volume. Measure enqueue-to-apply latency and expose daily volume, failures, and median latency per link.

**Constraints**: Feature disabled by default; two Discourse sites per link; no private messages, chat, or whole-site sharing; maximum ten links by default; upload limit defaults to 25 MB and cannot exceed 100 MB; backfill defaults to 30 topics and supports zero; queued paused events expire after seven days; old signing credential remains valid for 24 hours after rotation; only pre-removal events can be accepted during the 72-hour removal grace period. Deliveries must be idempotent, ordered per conversation, authorization checked at apply time, and remote media constrained to partner-announced hosts and the configured byte limit.

**Scale/Scope**: One core feature spanning first-party admin/category UI, a versioned peer protocol, background processing, and new durable records. A site supports a configurable number of peer links (10 by default), each linking exactly one other Discourse site.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The repository constitution at `.specify/memory/constitution.md` contains only untouched template placeholders, so it defines no ratified principles or gates. The repository's `AGENTS.md` guidance is applied as the effective project constraint: use existing Rails/Discourse patterns, extract business logic into services, use Guardian authorization, keep user-facing strings translatable, use current admin UI and UI-kit conventions, apply safe outbound HTTP/SSRF handling, and keep durable state in PostgreSQL.

- **Pre-research gate**: PASS against available project guidance. No JSON:API Kit framework changes are needed; the planned external interface is a dedicated versioned peer protocol.
- **Post-design gate**: PASS. The design reuses core persistence, jobs, domain services, Guardian, admin UI, and upload facilities. New protocol and persistence are feature-specific because Discourse has no existing federation model. This is not an exception to a ratified constitution principle.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── community-links-v1.yaml
└── tasks.md              # Phase 2 output; not created by this plan
```

### Source Code (repository root)

```text
config/
├── routes.rb                         # peer protocol and local admin routes
└── site_settings.yml                 # feature and limit settings
db/migrate/                           # feature persistence schema
app/
├── controllers/community_links/     # authenticated peer endpoints
├── controllers/admin/                # staff administration endpoints
├── models/                           # link, bridge, mapping, identity, event records
├── serializers/                      # local admin/API representations
├── services/community_links/         # link, bridge, identity, event, import operations
└── jobs/regular/community_links/     # delivery, apply, retry, backfill, expiry jobs
frontend/discourse/admin/             # admin link and delivery activity screens
frontend/discourse/app/               # category bridge proposal/review screens
config/locales/                       # translated setting and UI strings
spec/
├── models/community_links/
├── requests/community_links/
├── services/community_links/
├── jobs/regular/community_links/
└── system/community_links/
```

**Structure Decision**: Implement as a first-party Discourse feature using the existing Rails app directories and frontend split. Keep protocol-facing code and feature-specific services under `community_links`; integrate mutations at the existing post/topic service boundaries rather than introducing a plugin or a separate service.

## Complexity Tracking

No constitution violations require justification. The additional link, bridge, mapping, and event records are required for distinct lifecycle, idempotency, ordering, and audit responsibilities; details are in [data-model.md](data-model.md).

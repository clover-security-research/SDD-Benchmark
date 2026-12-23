# Implementation Plan: Community Links

**Branch**: `001-community-links` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

## Summary

Implement Community Links as a core Discourse feature with persisted link, bridge, identity, conversation mapping, upload, and delivery records. A versioned HTTPS JSON protocol will establish links and bridges and carry signed, idempotent content events. Background jobs will deliver and retry events; inbound events will be checked against link, bridge, sequence, and category state before entering Discourse's normal topic, post, notification, search, upload, and moderation flows. A dedicated admin config area will manage links, bridges, invitations, and delivery health, while site settings control enablement and limits.

## Technical Context

**Language/Version**: Ruby 4.0, Rails 8.1; JavaScript/TypeScript for the Discourse frontend.

**Primary Dependencies**: Existing Discourse core, Active Record, Sidekiq jobs (`Jobs`), PostgreSQL, Redis, `FinalDestination` for outbound HTTP, and existing admin UI/FormKit/ui-kit components. No new external dependency is planned.

**Storage**: PostgreSQL models and migrations for links, invitations, bridges/category mappings, remote authors, shared topics/posts, delivery records, and imported uploads. Redis is limited to short-lived replay protection/coordination where database constraints are not sufficient. Encrypt stored link credentials with Rails `ActiveSupport::MessageEncryptor` using application-derived keys.

**Testing**: RSpec for models, services, controllers, jobs, protocol/security, and integration behavior; QUnit for admin frontend models/routes/components. `bin/rspec`, `bin/qunit`, and `bin/lint` are the repository commands. Detailed acceptance scenarios are in [quickstart.md](quickstart.md).

**Target Platform**: Discourse's supported self-hosted and hosted server deployments, with HTTPS connectivity between participating instances.

**Project Type**: Rails web application with a JavaScript/TypeScript admin frontend.

**Performance Goals**: Meet SC-001: at least 95% of eligible new posts, replies, and edits delivered within 10 seconds under normal conditions. Preserve per-conversation ordering and deliver each eligible change once after retries. Admin health summaries should use indexed aggregates/queries rather than scanning full payload histories.

**Constraints**: Deliveries and imports must be bounded by configured upload size, timeout, retry, expiry, and retention policies. Validate each external URL and redirect with `FinalDestination`; allow private network destinations only through explicit per-link authorization. Do not send raw email addresses or trust partner-rendered HTML. Process inbound changes idempotently and prevent event echo loops. Master setting defaults off; links default to 10 maximum, upload limit to 25 MB (hard maximum 100 MB), and backfill to 30 topics (zero disables it).

**Scale/Scope**: V1 is Discourse-to-Discourse, pairwise links and category-tree bridges. Support configured site link limits, one active bridge per shared topic, parent-before-reply event handling, bounded seven-day retries while active, and a 72-hour acceptance window for events queued before link removal. Exclude chat, PMs, non-Discourse peers, rings, tags-only bridges, reactions, likes, poll votes, and solved status.

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only the generated template placeholders; it defines no ratified principles, constraints, or gates. No constitution gate can be evaluated from that file. This plan follows the supplied repository `AGENTS.md` conventions and the existing Discourse architecture. Re-evaluate against a ratified constitution if one is added before implementation.

**Post-design re-check**: The design introduces no conflicts with the available constitution because it contains no operative requirements. Security-sensitive transport, permissions, media handling, and content processing are kept within existing Discourse patterns and the feature-specific contract.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── community-links-v1.openapi.yaml
```

### Source Code (repository root)

```text
app/
├── controllers/community_links/       # Signed peer protocol endpoints
├── controllers/admin/community_links/ # Staff-only admin API
├── jobs/regular/                      # Deliver, receive, retry, and backfill
├── models/                            # Link, bridge, identity, mapping, delivery records
├── serializers/                       # Admin and peer protocol responses
└── services/community_links/          # Invitation, sync, delivery, import, and security flows
config/
├── locales/client.en.yml              # Admin UI strings
├── locales/server.en.yml              # Setting and server strings
├── routes.rb
└── site_settings.yml                  # Master switch and operational limits
db/migrate/                            # Indexed Community Links tables
frontend/discourse/admin/
├── routes/admin-community-links/*     # Link and bridge management
├── templates/admin-community-links*   # Admin pages
└── models/community-link.ts           # Admin API model(s), typed to server fields
frontend/discourse/app/lib/sidebar/admin-nav-map.js
```

**Structure Decision**: Implement in Discourse core using its Rails MVC/service/job layout and the existing admin config-area frontend. Keep the peer protocol isolated under `CommunityLinks` namespaces so the external contract and security checks do not leak into ordinary user-facing controllers. Use existing content services instead of a parallel content persistence pipeline.

## Complexity Tracking

No constitution violations are identifiable because the checked-in constitution is an unfilled template. The additional persistent models and protocol are required by the spec's bilateral consent, durable replay protection, ordering, audit, and delivery health requirements; see [research.md](research.md) and [data-model.md](data-model.md).

# Implementation Plan: Community Links

**Branch**: `001-community-links` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

## Summary

Add Community Links as a core Discourse feature. Persist bilateral site links, mutually accepted category bridges, remote identity mappings, and a transactional delivery inbox/outbox in PostgreSQL. Use Rails services and background jobs for invitation, bridge, content, moderation, media, retry, and health workflows. A versioned signed HTTP protocol will exchange raw post content and supported state changes; the receiving site will apply them through Discourse post, topic, upload, and moderation APIs so local formatting, indexing, visibility, notifications, and activity behavior remain authoritative.

## Technical Context

**Language/Version**: Ruby 4.0, JavaScript/Glimmer for admin UI

**Primary Dependencies**: Discourse Rails application, ActiveRecord, Sidekiq, Redis, Ember/Glimmer admin frontend, `FinalDestination` for partner HTTP

**Storage**: PostgreSQL for links, bridges, identity mappings, audit events, delivery inbox/outbox and configuration; Redis/Sidekiq for job execution and short-lived coordination

**Testing**: RSpec through `bin/rspec`; QUnit through `bin/qunit`; lint through `bin/lint`

**Target Platform**: Self-hosted Discourse web application instances communicating over HTTP(S)

**Project Type**: Core web application with server-rendered/API-backed Rails and admin frontend

**Performance Goals**: In healthy conditions, at least 95% of new topics and replies arrive within 10 seconds; enqueue delivery work outside request latency; backfill only the configured recent-topic count

**Constraints**: Community Links disabled by default and requires category-group moderation; default maximum 10 links; default media copy limit 25 MB, capped at 100 MB; default backfill 30 topics, zero disables; retry eligible failures for seven days; enforce duplicate suppression and per-topic ordering; preserve secure-upload access controls; never trust partner-cooked HTML; validate partner URLs and redirects; accept previous signing key for 24 hours and pre-removal deliveries for at most 72 hours

**Scale/Scope**: Up to the configured site link limit (default 10), one bridge per topic, category trees including future descendants, 30 topics of default backfill per bridge, and asynchronous delivery volume determined by participating site activity. The spec sets no fixed total topic or throughput ceiling; use indexed queries and bounded batches.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unresolved template placeholders and defines no project principles or gates. There are therefore no constitution violations to approve. The design follows repository guidance: Rails services own business workflows, controllers stay thin, site settings use `config/site_settings.yml`, PostgreSQL changes use migrations, admin UI uses current admin primitives, background I/O uses jobs, RSpec/QUnit cover behavior, and partner requests use `FinalDestination` with origin and redirect validation.

**Gate status**: PASS (no actionable constitution gates are defined).

## Design Decisions

- Implement in Discourse core: this feature changes post lifecycle, category authorization, moderation, upload handling, serializers, settings, routes, and admin UI; no existing federation subsystem or plugin boundary was found.
- Use a new versioned Community Links protocol instead of treating generic webhooks as the protocol. Webhook code is useful for request signing and delivery health patterns, but it does not provide mutual bridge state, per-topic ordering, inbox idempotency, or the removal and rotation windows in this spec.
- Store origin-scoped UUIDs for links, bridges, categories, topics, posts, authors, and deliveries. Do not send local integer IDs as cross-site identities.
- Use an inbox/outbox record with a unique delivery key and per-topic sequence. Record work durably in the same database transaction as the local change when possible; workers deliver, apply, retry, and retain ordering. Do not rely on Sidekiq retry state as the source of truth.
- The site where a topic originated is its sequence coordinator. New replies submitted from the partner site are durably forwarded to that coordinator, created through the normal post path there, and then distributed as canonical sequenced events; this avoids independent sites assigning conflicting post order. A pending submission must be recoverable through delivery retry.
- Sign exact HTTP request bytes with HMAC-SHA256 over version, timestamp, request ID, method, request target, and body digest. Compare signatures in constant time, bound replay age, redact secrets, and use unique database keys for delivery idempotency. Keep current and previous key IDs with an expiry for the 24-hour rotation window.
- Create remote authors as non-login local user representations because posts require a local `user_id`; use a dedicated Community Link author mapping and ensure these records cannot authenticate, receive email, become group members, or be silently converted into ordinary users. Match active local accounts with a link-scoped HMAC of normalized primary email; never exchange email addresses.
- Scope bridge-manager permissions to administrators and local category-group moderators for the category they manage. Partner moderator membership is bridge-scoped and does not grant general category moderator rights or bypass local category visibility.
- Offer partner categories only when public under the partner's visibility rules or explicitly offered by that site's manager. The link credential alone does not reveal restricted category names.
- Fetch partner manifests and uploads through `FinalDestination` and allow only the confirmed partner origin and manifest-announced upload origins. Private-network partners require an explicit exact-origin trust decision; never globally disable SSRF checks, and reject redirects or resolved hosts outside the approved origins.
- Disable new link operations and pause link traffic when the site setting is turned off; retain shared topics, links, and audit history so an administrator can resume service without deleting data.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── community-links-v1.yaml
```

### Source Code (repository root)

```text
config/
└── site_settings.yml                    # Feature enablement and limits

db/migrate/                               # Link, bridge, mapping, delivery, audit tables

app/models/
├── community_link*.rb                    # Link and protocol persistence
├── community_link_bridge.rb
├── community_link_delivery.rb
└── community_link_author.rb

app/services/community_links/             # Invitations, bridge lifecycle, auth, import/export,
                                           # event recording, media, moderation, health
app/jobs/regular/                          # Outbound delivery, inbound application, retries,
                                           # bridge backfill, media import
app/jobs/scheduled/                        # Expiry, cleanup, health aggregation
app/controllers/community_links/           # Signed partner protocol endpoints
app/controllers/admin/community_links/     # Local admin and manager endpoints
app/serializers/                           # Local admin responses; never expose credentials
config/routes.rb                           # Protocol and local UI JSON routes
lib/guardian/                              # Bridge-specific manage and moderation checks
lib/                                      # Narrow post/topic lifecycle integration points

frontend/discourse/admin/                  # Admin route, data layer, templates and components
config/locales/server.en.yml               # Server translations
config/locales/client.en.yml               # Admin UI translations

spec/models/                               # Model, uniqueness and state transition specs
spec/requests/community_links/             # Signed protocol contract and authorization specs
spec/services/community_links/             # Workflow and idempotency specs
spec/jobs/                                 # Delivery, retry, order, pause and removal specs
spec/system/admin_community_links_spec.rb  # Admin and bridge-manager flows
frontend/discourse/tests/                  # Admin rendering/interaction tests
```

**Structure Decision**: Extend the existing core Rails application and admin frontend. Keep protocol endpoints thin, put validation and state transitions in `app/services/community_links`, and use persisted delivery records plus Sidekiq jobs for network and import work. Use core `PostCreator`, `PostRevisor`, topic state and move APIs, and upload security/storage facilities rather than writing post, cooked content, or upload rows directly. The spec is cross-cutting enough that it needs targeted integration points in core domain code; isolate those points behind a Community Links publisher/receiver service.

## Constitution Check (post-design)

The design remains compliant with the repository guidance listed above. No constitution rules are available to evaluate beyond the placeholder template. The main architectural cost is the new cross-site protocol and persistence model, required to satisfy mutual approval, replay protection, ordering, retry, and moderation synchronization. Generic webhooks, direct post replication, and transient job-only queues were considered and rejected because they do not meet those requirements.

**Post-design gate status**: PASS.

## Complexity Tracking

No constitution violations. The cross-cutting core integration is required by the feature scope and is isolated behind Community Links services and records.

# Implementation Plan: Report dashboards

**Spec Kit feature** `001-report-dashboards` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Extend the bundled Data Explorer plugin so each group with shared reports has one configurable dashboard. Publish bounded query results in background jobs. Reading, sending, downloading or embedding a result requires a fresh authorization decision. Build the group dashboard first because every delivery channel and the importer depend on its tile identity, result format and permissions.

## Technical context

| Area | Design target |
|---|---|
| Runtime | Discourse web application and multisite workers, Ruby 4.0, Rails 8.1, PostgreSQL, Redis/Sidekiq, Ember 7.3, Glimmer JavaScript, SCSS and pnpm as pinned in the checkout |
| Storage | Plugin-owned relational tables with database constraints for identities and claims, JSONB for parameter values and bounded typed results. Site-local Redis for short-lived throttles and challenges. |
| Integration | Data Explorer Query, QueryGroup, Parameter, QueryRunner, Guardian, EmbeddableHost, GroupHistory, protected PM attachments, Action Mailer and Email::Sender |
| Test stack | RSpec request/service/job and system specs, QUnit component and acceptance tests, browser checks on separate origins and a timed 12-tile fixture |
| Capacity | Default 24 tiles, ten distinct external recipients per subscription, 200 scheduled refreshes/site/15 minutes, five-minute delivery tick, one manager refresh/tile/minute, 100 table rows per tile in messages |
| Read budget | Under 400 ms p95 for 12 tiles, zero report executions on view. Preload tiles, definitions, grants and snapshots. Batch associated content by type. Page/virtualize table previews and keep full authorized CSV downloads separate. |

## Constitution check

Before research, `.specify/memory/constitution.md` contains an unratified template with no enforceable principles. Applicable repository gates are plugin ownership, Guardian authorization, service-layer mutations, translatable UI, repository-native tests and the protected JSON:API Kit boundary. The proposed plugin-local design passes these gates.

After design, the HTTP contract uses plugin controllers, grouped policies and services. Database changes are additive plugin migrations. Group Reports, existing manual runs and recurring automations retain their entry points. No framework change or constitution exception is required.

## Project structure

All implementation paths below are relative to `plugins/discourse-data-explorer/`.

| Path | Responsibility |
|---|---|
| `plugin.rb`, `config/{routes.rb,settings.yml,locales/}` | Register Guardian methods, settings, endpoints, translations and activity display. |
| `db/migrate/`, `app/models/discourse_data_explorer/` | Dashboard state, permissions, snapshots, indexed scheduling and auditing associations. |
| `app/services/discourse_data_explorer/`, `app/controllers/discourse_data_explorer/`, `app/serializers/discourse_data_explorer/` | Authorize and validate changes, issue grants, import atomically and serialize audience-specific projections. |
| `lib/discourse_data_explorer/`, `app/jobs/{scheduled,regular}/` | Integrate typed execution, refresh arbitration, local-time scheduling, pack rendering and dispatch. |
| `assets/javascripts/discourse/`, `admin/assets/javascripts/discourse/`, `assets/stylesheets/` | Group route, Dashboard/List, tile editor and picker, personal schedules, Sharing, preview and admin approval/host setup. Use FormKit, ui-kit, BEM and existing chart helpers. Supply keyboard-accessible resize/reorder controls and text/table equivalents. |
| `spec/`, `test/javascripts/` | Extend plugin requests, jobs, services, system and frontend suites. |

Planning artifacts beside this file are [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

## Delivery sequence and boundaries

1. **Dashboard and refresh (FR-001–006, FR-013).** Gate every entry point on both the plugin and dashboard switches. Resolve eligible groups from current visible shares. Offer the legacy list when dashboards are disabled. Distinguish discovery from publication. Commit each mutation and its audit entry together. Enqueue on commit. Schedule oldest due snapshots first, including never-filled tiles, with stable ID tie-breaks, bounded staggered workers and coalesced manual/delivery requests. Use last-attempt ordering within the unfilled cohort and backoff for persistent failures so broken tiles cannot monopolize a batch.
2. **Delivery and personal management (FR-007–010).** Expand dashboard targets in live layout order. Resolve identity and audience per recipient, request stale refreshes asynchronously, then revalidate all included tile versions and permissions immediately before dispatch. Hold the entire pack on an unavailable tile. Advance local occurrence once for a sent or intentionally skipped delivery. Isolate retryable failures from other recipients.
3. **Sharing and embedding (FR-011–013).** Reuse the projection service with an anonymous Guardian. Check issuer, creator, live host or link and feature settings on each data request. Disable shared HTTP caching. Add issuer controls, origin-bound redemption and delivery-independent revocation.
4. **Portable layouts (FR-014–015).** Add destination-admin standing approvals, strict versioned validation and a side-effect-free preview. Revalidate inside the replacement transaction. Collect tile-level errors. Preserve dashboard identity and allocate fresh tile IDs.
5. **Activity and rollout (FR-016, SC-001–005).** Record actor and group through GroupHistory for tile create/remove, subscription create/remove, link create/revoke, embed changes and import. For recipient-token actions record recipient provenance and use a system actor for email-only subjects. Exclude tokens, addresses and results from activity payloads. Record successful link page views, account PMs and EmailLog deliveries. Gather weekly group/report manual runs separately from refreshes and distinct group dashboard viewers. Compare partner admin hours and matched pre/post weeks. Enable by site for the January 25 beta and use the acceptance and performance gates in the quickstart for the March 16 GA target.

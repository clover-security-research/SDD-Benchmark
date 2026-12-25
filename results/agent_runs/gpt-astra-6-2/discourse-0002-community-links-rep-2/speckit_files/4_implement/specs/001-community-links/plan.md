# Implementation Plan: Community Links

**Feature** `001-community-links` · **Date** 2026-12-25 · **Checkout** detached HEAD · [Specification](spec.md)

## Summary

Ship a disabled-by-default bundled plugin that pairs two Discourse sites and lets category managers consent to sharing a category tree. Each site owns ordinary local topics, posts, uploads and review items. Plugin tables record the agreement, provenance and outstanding work. This keeps reading, searching and receiving notifications available locally when a partner is offline.

## Technical Context

| Area | Design |
| --- | --- |
| Runtime | Repository Ruby 4.0.x, Rails engines and Active Record, Ember 7.3/Glimmer, JavaScript, SCSS and YAML locales. Use the checkout’s locked dependencies. |
| Persistence | PostgreSQL for agreements, uniqueness, ordered queues and outcomes. Redis/Sidekiq wakes workers. Use the configured Discourse upload store. |
| Interfaces | JSON over HTTP between paired sites, session-authenticated Rails actions for managers, Ember admin and category UI. |
| Performance | At 20 live text changes/second/site, measure origin commit to partner visibility, p95 ≤5 seconds. Drain independent topics concurrently, serialize changes within a thread, run media and backfill separately. |
| Capacity | Default ten pending/active links per site. Index pending deliveries by next attempt and topic stream. At sustained peak the 30-day receipt window can exceed 51 million events/site. Retain compact receipts, prune payloads after acknowledgement, expire receipts in indexed batches and measure backlog growth. |
| Verification | Plugin RSpec model, service, request, job and system specs, QUnit acceptance/rendering tests, two independently configured sites for transport, interoperability and load checks. |
| Deployment | Hosted and self-hosted Discourse, including approved private-network pairs. Qualify the target 3.7 release separately against the checkout before release. |

## Constitution Check

Before research, inspection of `.specify/memory/constitution.md` found an unratified template with no active principles. Apply the repository guide: bundled plugin layout, Guardian authorization, service objects, existing UI and safe HTTP interfaces.

After design, the proposed contracts keep partner authentication separate from local user permissions, constrain outbound destinations per link, and use existing content and storage services. Plugin-owned tables and routes require no JSON:API Kit changes. No constitution exception is required.

## Project Structure

| Planned location under plugins/discourse-community-links/ | Responsibility |
| --- | --- |
| plugin.rb, config/routes.rb, config/settings.yml, config/locales/ | Engine registration and guarded hooks, routes, settings, translated strings. Validate enablement against enable_category_group_moderation and link to that setting. Gate jobs and ingress as well as UI. |
| app/controllers/, app/services/, app/models/, app/serializers/ | Thin controllers call Service::Base operations with contracts and Guardian policies. Persist agreements, mappings and inbox/outbox state. Serialize local management views separately from peer payloads. |
| db/migrate/, lib/, app/jobs/ | Plugin migrations, protocol adapter, event capture, ordered apply, metadata refresh, retention and reporting. |
| assets/javascripts/discourse/, assets/stylesheets/ | Admin link list/detail, category management, post attribution, original-topic links and ended-sharing context. Follow discourse-assign plugin layout, ui-kit, FormKit and BEM. |
| spec/, test/javascripts/ | Ruby and browser coverage for the protocol, management flows and member experience. |

Feature documentation lives beside this plan: [research](research.md), [data model](data-model.md), [peer contract](contracts/peer.md), [management contract](contracts/management.md) and [validation guide](quickstart.md).

## Implementation sequence

1. Establish plugin settings, persistence, public discovery, invitation and link administration (FR-001–003, 022, 027). Validate pairing and removal independently of post sharing.
2. Add category offers, reciprocal consent, category-scoped moderation groups, immutable enrollment and backfill boundaries (FR-004–007, 017–018, 023).
3. Connect durable capture and replay to content writes, matched/shadow attribution, local rendering and media copy (FR-008–016, 020–021, 024–025). Prove recovery after worker interruption before enabling two-way traffic.
4. Replicate moderation and review decisions, implement pause, resume, bridge removal and unlink grace (FR-006, 019, 026). Exercise concurrent actions and partner outages.
5. Expose health, audit and adoption metrics (FR-002, 028–029). Validate the five user stories on two sites before the February 8 beta. Use the beta data and March 22 GA target to schedule interoperability and capacity checks.

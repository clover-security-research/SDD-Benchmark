# Implementation Plan for Community Links

**Feature** — `001-community-links` · **Date** — 2026-12-08 · [Specification](spec.md)

## Summary

Ship a disabled-by-default bundled plugin for bilateral sharing between Discourse sites. Admins establish links and category managers approve bridges. The plugin tracks conversations across category moves and uses durable, authenticated delivery to replicate eligible changes into ordinary Discourse topics, posts, uploads and review queues.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and framework | Ruby 4.0 and Rails from the root Gemfile, Ember/Glimmer and JavaScript, Node and pnpm from the root package manifest |
| Infrastructure | PostgreSQL for feature state and delivery ledgers, existing Sidekiq infrastructure and Redis for job execution, configured local or object-backed upload storage |
| Application integration | Plugin engine and settings, Guardian and category group moderation, native topic/post lifecycle and review flows, admin UI primitives and FormKit |
| Tests | Plugin RSpec request, service and job specs, browser system tests and QUnit for interactive behavior, two-site acceptance and load runs |
| Platform and scope | Discourse 3.7 hosted Business and Enterprise and self-hosted deployments. One peer per link and one bridge per conversation. |
| Performance | 95% of eligible live topic/reply changes visible within 10 seconds at up to 20 changes/sec per receiver, with identical eligible-post ordering after convergence |
| Time bounds | Seven-day invitation and delivery horizons, 24-hour old-key grace, 30-day delivery dedupe and activity, durable removal markers |

## Constitution Check

The constitution is an unfilled template. The pre-research gate uses AGENTS.md and repository conventions as the applicable constraints. Keep feature code plugin-owned, use existing extension points and protected outbound transport, follow migration and service conventions, localize UI and preserve existing authorization boundaries.

Post-design review passes those design gates. The plan requires independent receiver authorization, server-side input validation, transactional mutation gates and UI permission filtering. Any narrow core extension needed for shadow accounts, stable reply order or atomic event capture must preserve ordinary behavior and have targeted regression coverage. The design needs no JSON:API Kit framework changes.

## Project Structure

```text
specs/001-community-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── interfaces.md

plugins/discourse-community-links/
├── plugin.rb
├── admin/ and assets/          # Admin interface, category management and attribution
├── app/                        # Engine controllers, records, services and jobs
├── config/                     # Routes, settings and locales
├── db/migrate/
├── lib/                        # Transport and lifecycle integration
└── spec/                       # Request, job, service and system coverage
```

Follow the bundled plugin patterns in `plugins/discourse-rss-polling` and `plugins/discourse-workflows`. Put UI strings in plugin locale files. Use Service::Base for domain operations and thin controllers, and follow the relevant repository skills when implementing migrations, settings, frontend and tests.

## Design sequence

1. **Link lifecycle (FR-001–003, FR-014).** Add settings and prerequisite checks, admin link screens, bilateral confirmation, credentials with bounded overlap, and daily metadata refresh under locally approved destination policy.
2. **Category agreements (FR-004–005, FR-015–016).** Authorize both local category owners, validate tree overlap and audience, store complementary directions, and establish pause, resume, removal and catch-up behavior before enabling data exchange.
3. **Conversation replication (FR-006–010, FR-013).** Persist topic and post mappings, capture eligible mutations, perform resumable backfill, and apply through native write paths with scoped delivery context. Add identity, attribution and recipient-controlled uploads. Preserve local category filing outside the agreed trees.
4. **Moderation and operations (FR-011–012, FR-017).** Integrate topic states and shared review items, scope delegated authority, record staff actions and provide Activity and adoption metrics.
5. **Release validation (FR-018, SC-001–005).** Use the [quickstart](quickstart.md) for functional, security and load checks. Validate usability with design partners for the 2027-02-08 beta. Use the 2027-03-22 GA target and 90-day measurement window specified in the spec.

The [research decisions](research.md), [persistent model](data-model.md) and [interfaces](contracts/interfaces.md) define the boundaries for implementation.

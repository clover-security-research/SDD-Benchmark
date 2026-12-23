# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

## Summary

Extend Discourse's existing embeddable-host and topic-embed system into a feature-flagged, host-managed conversation product. Add per-host signed reader identity and narrowly scoped embed API access, map those identities to ordinary Discourse users, and retain standard post validation and category read permissions. Add host-team management, host-scoped moderation authorization, scheduled feed import, engagement reporting, and auditing through Rails services/jobs/controllers and the existing Ember admin/application surfaces. Keep the existing read-only embed behavior when the feature is disabled.

The design extends `EmbeddableHost` and `TopicEmbed`, adds host-reader identity and feed-check persistence, and puts policy in services/Guardian checks rather than broadening category permissions. Feed and article retrieval use bounded parsing and `FinalDestination` protections. The embed receives no general Discourse session cookie: it exchanges the host credential for a host/topic-scoped bearer credential; opening the full discussion uses a one-time top-level session handoff.

## Technical Context

**Language/Version**: Ruby 4.0 (`Gemfile`), Rails 8.1, JavaScript/TypeScript on Node 22+/24+, Ember/Glimmer frontend.

**Primary Dependencies**: Rails, PostgreSQL, Redis/Sidekiq, Ember/Glimmer, JWT gem (already present), `FinalDestination`, and existing `TopicEmbed`/`PostCreator` flows.

**Storage**: PostgreSQL for hosts, identity links, topic association, feed status and engagement aggregates; Redis for short-lived embed credentials, one-time full-discussion tickets, and feed-job coordination.

**Testing**: RSpec through `bin/rspec` for models, services, controllers, jobs and system coverage; QUnit through `bin/qunit` for Ember UI and client services. Use the repository's existing request/system test conventions.

**Target Platform**: Discourse Rails web application and browser iframe clients, deployed on the supported Linux/PostgreSQL/Redis stack.

**Project Type**: Full-stack web application.

**Performance Goals**: Embedded comment response p95 under 300 ms at expected load; support the specified 40,000 article views/minute peak with no more than 5% increase to normal forum response times; new feed articles become available within 15 minutes under normal feed availability.

**Constraints**: Disabled by default; existing embed behavior stays intact when disabled. Respect Guardian/category access before serializing content. Host-team permissions are limited to topics explicitly associated with that host. Reader credentials are host-scoped, short-lived and never grant category-wide privileges. Reports exclude email and IP addresses. Feed response size is at most 5 MB, at most 100 new entries per check, and diagnostics at most 2,000 characters. Private-network fetches remain blocked unless explicitly enabled for that host and still use connection-time destination validation.

**Scale/Scope**: All configured embeddable hosts; one team group per host and a group may own multiple hosts; article discussions and their posts; 15-minute default host feed polling interval with a 5-minute minimum; site-configured minimum trust level and credential maximum age.

## Constitution Check

The checked-in constitution is the untouched Spec Kit placeholder: it contains no ratified project principles, constraints, or workflow gates. No constitution violations can be identified from it. The design follows the repository's existing Rails, Guardian, Sidekiq, `FinalDestination`, and Ember conventions; security-critical host scope and feed policy are recorded below as design requirements.

**Gate result**: PASS (no enforceable constitution gates are defined).

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── host-identity-and-embed-api.md
└── tasks.md                 # Phase 2; not created by this plan
```

### Source Code (repository root)

```text
app/
├── controllers/             # Embed API, host self-service and admin endpoints
├── models/                  # EmbeddableHost, TopicEmbed, host identity/feed records
├── services/                # Identity exchange, host policy, reporting, feed import
├── jobs/                    # Scheduled host feed checks and avatar refresh
├── serializers/             # Host, feed status, engagement and embed payloads
└── views/                   # Existing embed shell plus setup guidance as appropriate
config/
├── routes.rb
├── site_settings.yml
└── locales/{client,server}.en.yml
db/migrate/                  # Additive schema changes and indexes
frontend/discourse/
├── app/                     # Embed client, host management and admin UI
└── tests/                   # QUnit component/service coverage
spec/
├── requests/                # Embed, host, report and moderation request specs
├── models/                  # Host/identity/feed model specs
├── services/                # Policy, import, reporting and identity specs
├── jobs/                    # Feed scheduling/import specs
└── system/                  # Host-management and embed end-to-end coverage
plugins/discourse-rss-polling/ # Existing feed parser/job patterns to reuse selectively
```

**Structure Decision**: Implement in Discourse core because the feature modifies core embed routes, user authentication, Guardian authorization, moderation/reviewable scopes, topic models, site settings and admin surfaces. Reuse RSS polling and topic-import patterns where practical, without making this feature depend on the plugin being enabled. Keep the external host integration contract and examples in feature documentation and the existing WordPress integration path.

## Design Gates

- Reader credentials are scoped to one registered host and audience; forum API credentials are scoped to that host and its topics. They do not set a general browser session or grant generic API access.
- Link an identity only when the signed host credential asserts a verified email. Serialize first-link/create operations to avoid duplicate accounts.
- Check category read access before returning posts, including for host-signed readers. Unauthorized readers receive only the permitted count and teaser fields.
- Add host-specific topic Guardian and reviewable queue scopes. Do not assign a host group as a category moderator because that would expose unrelated topics in a shared category.
- Validate host-team settings and report access on the server. Keep administrator-only host create/delete/team assignment paths separate from team-managed settings.
- Never serialize or audit a raw host key. Return a newly generated key once, persist it encrypted, and keep the previous key valid for one hour.
- Apply a byte limit while streaming feed responses, validate every redirect and fetched URL, and keep private-address blocking enabled by default. Any intranet exception must be confined to that host's configured resources and retain connection-time IP pinning.
- Reuse ordinary post creation/edit/delete services so trust, length, rate, spam, and eligibility rules remain authoritative.

## Constitution Check (Post-Design)

The constitution remains a placeholder with no enforceable principles. The design gates above translate the feature's explicit security, privacy, and compatibility requirements into implementation constraints. No additional architectural exception or constitution violation is identified.

**Post-design gate result**: PASS (no enforceable constitution gates are defined).

## Complexity Tracking

No constitution violations require an exception.

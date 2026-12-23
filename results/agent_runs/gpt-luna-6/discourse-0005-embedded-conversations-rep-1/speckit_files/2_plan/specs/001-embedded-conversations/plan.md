# Implementation Plan: Embedded Conversations

**Branch**: `001-embedded-conversations` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-embedded-conversations/spec.md`

## Summary

Extend Discourse's existing embed host and topic-import pipeline to support host-signed reader authentication, native commenting, host-team configuration and host-scoped moderation, scheduled article-feed imports, activity reporting, and privacy-preserving CSV export. Keep article visibility and post behavior grounded in Guardian, TopicView, and normal post services. Use a short-lived Discourse-signed bearer token inside the cross-origin embed so sign-in does not depend on third-party cookies; keep public embed responses shared-cacheable only when they contain no reader-specific data.

## Technical Context

**Language/Version**: Ruby on Rails (repository-supported Ruby version); Ember/Glimmer JavaScript for existing embed and admin UI.

**Primary Dependencies**: Discourse core, ActiveRecord, Sidekiq jobs, existing `EmbeddableHost` / `TopicEmbed` / `TopicView` pipeline, Guardian and normal post/moderation services, Ruby RSS/XML parsing, and `FinalDestination` HTTP protections.

**Storage**: PostgreSQL for host configuration, host-reader identity links, and bounded recent activity/feed-check data; Redis for existing cache and job infrastructure. Keep signing secrets encrypted at rest.

**Testing**: RSpec request/model/service/system specs and QUnit frontend tests, following the existing embed and admin embedding suites.

**Target Platform**: Self-hosted Discourse web application with publisher pages embedding Discourse in an iframe.

**Project Type**: Rails web application with Ember frontend.

**Performance Goals**: Preserve the existing embed response path and public caching behavior where safe; meet the spec's p95 target of under 300 ms for eligible comment reads. Keep feed work asynchronous and bounded to 5 MB and 100 new entries per host check.

**Constraints**: Feature off by default; evaluate current category visibility on each personalized request; never expose reader email/IP to host users; assertion age is capped at 168 hours; rotated signing keys overlap for one hour; intranet fetching is explicit and host-scoped; personalized responses and bearer credentials must not enter shared caches, URLs, or referrers.

**Scale/Scope**: Existing and newly configured embeddable hosts, their article topics/posts, linked forum users, feed checks, and host-team activity. The spec gives no absolute host or traffic count, so implementation must use indexed host/topic lookups, bounded feed parsing, and aggregate analytics queries.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders and no ratified principles or gates. No constitution-specific gate can be evaluated from it. The repository's `AGENTS.md` conventions remain applicable: reuse Discourse permissions and service patterns, keep frontend strings translatable, use current admin UI and site-setting conventions, protect third-party fetches with `FinalDestination`, and avoid disclosing private reader data.

**Pre-design gate**: Pass. No concrete constitution violation is present. The feature's breadth is required by the approved specification; security-sensitive areas and existing code touchpoints are called out in the design artifacts.

## Project Structure

### Documentation (this feature)

```text
specs/001-embedded-conversations/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── reader-assertion.md
    └── embed-runtime.md
```

### Source Code (repository root)

```text
app/
├── controllers/
│   ├── embed_controller.rb                  # Existing public embed reads; add session/runtime actions
│   └── admin/embeddable_hosts_controller.rb  # Existing admin host CRUD; authorize team management
├── models/
│   ├── embeddable_host.rb                   # Existing host config, signing keys, team and feed state
│   ├── topic_embed.rb                       # Existing article-to-topic mapping and import/update path
│   └── host_reader_identity.rb              # Stable host identity to forum user link
├── services/
│   ├── embedded_conversations/              # Assertion exchange, authz, feed, report, audit services
│   └── staff_action_logger.rb                # Existing action-history integration
└── jobs/
    └── scheduled/                            # Due-feed scheduling and bounded host poll jobs

config/
├── routes.rb                                # Embed runtime and host management routes
├── site_settings.yml                        # Feature, assertion age, feed interval, minimum trust
└── locales/server.en.yml                    # Setting descriptions

db/migrate/                                  # Host fields, identity links, activity/event persistence
docs/developer-guides/docs/06-general-guides/
└── embedded-conversations.md                # Host setup and Node/PHP/Python signing examples
frontend/discourse/
├── app/components/                           # Embed sign-in, composer and conversation states
├── app/services/                             # Embed assertion/session handoff
└── admin/                                    # Host team list, configuration, feed status and activity
spec/
├── requests/                                 # Embed, management, report and access-control coverage
├── models/                                   # Host and identity/feed behavior
└── system/                                   # Admin/team and reader journeys
frontend/discourse/tests/                     # Embed auth and UI behavior
```

**Structure Decision**: Implement in Discourse core by extending the existing embedding feature rather than creating a plugin or separate post store. Current anchors include `app/controllers/embed_controller.rb`, `app/models/embeddable_host.rb`, `app/models/topic_embed.rb`, `lib/topic_retriever.rb`, `app/jobs/regular/retrieve_topic.rb`, `frontend/discourse/app/services/embed-auth-flow.js`, `frontend/discourse/scripts/js/embed-application.js`, and `frontend/discourse/admin/`. Feed polling behavior can follow the in-repository `plugins/discourse-rss-polling` scheduling, parser, and `FinalDestination` patterns while remaining a core capability. Host setup and Node/PHP/Python assertion examples belong in the existing `docs/developer-guides/docs/06-general-guides/` documentation tree and should be linked from the host configuration UI. The WordPress reader sign-in toggle requires a coordinated change in the external WordPress integration, which is not present in this checkout.

## Design Decisions

- Use an HS256-signed host assertion with a required verified email, stable subject, registered host issuer, Discourse audience, issue time, and expiry. The server exchanges it for a Discourse-signed token scoped to the host reader and embed runtime. The token is held in iframe memory and sent only in an Authorization header; a top-level one-use handoff establishes the normal forum session for full-discussion navigation.
- Persist the host/external-reader link uniquely by host and stable subject. Only the first link uses verified-email matching to an existing account or account creation. Later assertions update the provided avatar/profile attributes as specified but do not relink the identity when email changes.
- Reuse `TopicView`, Guardian category-read checks, and native post services for reads, creation, edits, deletes, and moderation. Add host-team policy checks on the normal moderation operations and queues, scoped to topics mapped to that host. Do not grant generic category-group moderator rights, which would expose unrelated discussions in a shared category.
- Extend the existing host management area for administrators and add a host-team view with group-membership-driven access. Group membership remains managed through Discourse's existing group owner controls. Host-category team moderation access is resolved dynamically from current host/team/category relationships.
- Run feed polling from scheduled jobs. Parse RSS/Atom and sitemap input, reject entries not matching the configured host, enforce size and entry bounds, and create/update article conversations through `TopicEmbed`'s import path. Each remote request and redirect is validated; intranet mode permits private addresses only for the exact configured feed/article host associated with that host record.
- Keep latest feed status and a response excerpt capped at 2,000 characters with host configuration. Store activity as bounded, host-scoped events or daily aggregates sufficient to report distinct signed-in readers and full-discussion opens over the previous 30 days. Build commenter CSV from visible post/user fields using an explicit field allowlist.
- Add the four site settings in core with defaults and limits from FR-025; use an area for the feature's settings, add translated admin descriptions, and leave `client: true` off unless frontend code demonstrably needs a setting.

## Constitution Check (post-design)

Pass. The design follows the repository's current Rails/Ember structure, established host/import/post flows, Guardian authorization, site-setting conventions, and `FinalDestination` requirements. It avoids adding a second comment store or a broad category-moderator grant. The required cross-cutting auth, moderation, feed, and analytics records are justified by FR-001–FR-028. No unresolved clarification remains for planning; see [research.md](research.md) for the decisions made where the source PRD had open questions or the implementation had multiple viable approaches.

## Complexity Tracking

No constitution gate violations require an exception. Additional identity, key-overlap, feed-result, and activity persistence are necessary to meet explicit security and reporting requirements; their field-level responsibilities are defined in [data-model.md](data-model.md).

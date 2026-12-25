# Implementation Plan: Embedded Conversations

**Branch** `001-embedded-conversations` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-23 | **Spec** [Embedded Conversations](spec.md)

## Summary

Extend core embedding in place. Bind each discussion to a publisher, authenticate the reader inside the iframe and enforce live forum permissions at every boundary. Use existing posts, reviews and imports. Keep publisher administration separate from ordinary forum privileges.

## Technical Context

- Ruby 4.0, Rails 8.1, ActiveRecord and PostgreSQL. Redis for distributed locks and projections, Sidekiq 7 for jobs, existing jwt gem for signed assertions.
- Browser JavaScript and ERB for lightweight embeds, Ember/Glimmer and existing TypeScript model contracts for administration. Support mobile and desktop with third-party storage blocked.
- RSpec request, model, service, job and browser system coverage plus QUnit via pnpm tooling. See [validation](quickstart.md).
- Four partner desks. Target 40,000 views/minute on one article, p95 under 300 ms, one unchanged list build/minute. Bound decoded feeds to 5 MB and 100 new articles/check.
- Dependencies outside core include trusted identity issuers, an approved intranet gateway for private sites and separate integration release coordination. Fail closed when absent.

## Constitution Check

Before research, the repository constitution contains only template placeholders and imposes no ratified gates. Repository checks pass for a core extension using existing frameworks, Guardian, verified TLS, localized UI and focused tests. No JSON:API Kit changes.

After design, pass. [Contracts](contracts/interfaces.md) isolate sessions and delegated actions, [data model](data-model.md) scopes ownership and projections, and validation includes revocation, concurrency and legacy behavior. No unresolved design questions or constitutional exceptions.

## Project Structure

### Documentation (this feature)

Under `specs/001-embedded-conversations/` keep spec.md, plan.md, [research.md](research.md), data-model.md, contracts/interfaces.md and quickstart.md. Task generation is separate.

### Source Code (repository root)

- `config/routes.rb`, `config/site_settings.yml`, `config/locales/` and `db/migrate/` for routes, validated settings, translations and additive schema.
- `app/models/`, `app/controllers/`, `app/serializers/`, `app/services/embedded_conversations/` and `lib/guardian/` for host ownership, thin controllers, explicit projections and Service::Base operations.
- `public/javascripts/embed.js`, `app/views/embed/` and `app/assets/stylesheets/` for parent handshake, lightweight frame and responsive BEM styles. Keep existing resize, styling and links.
- `frontend/discourse/admin/` extends admin-embedding and embedding.ts with matching type tests. `frontend/discourse/app/` adds user menu, non-admin routes and shared FormKit and UI kit controls. Use translated sentence case and accessible status regions.
- `app/jobs/scheduled/`, `app/jobs/regular/`, `app/models/topic_embed.rb` and existing import callers share discovery. Test in `spec/` and `frontend/discourse/tests/`.

## Delivery design

1. **Foundation (FR-001–002, 010–012, 019)** Deploy additive tables and nullable references before readers. Default feature off, lifetime 24 hours (1–168), poll interval 15 minutes (minimum 5), minimum trust 0 (0–4). Validate server and form. Admin alone changes global settings, trust anchors, approved destinations, host lifecycle and team. Resolve legacy ownership lazily under lock. Preserve legacy topic-only links without granting new authority. Gate every endpoint, job and commit on current configuration. Disable returns to legacy rendering and stops polling and session use. Increment feature generation on disable to invalidate outstanding sessions and queued work.
2. **Reader path (FR-003–009)** Implement assurance, account linking and transfer per contract. Recheck sanctions and access before rendering or mutating. On the activated path use a neutral shell even for topic-ID and full-app variants until access is established. Scope the reply exception as in research. Use ordinary PostRevisor and PostDestroyer with ownership and time checks. Preserve drafts in memory on errors. Refresh the author's list directly from current rows after success.
3. **Hot reads (FR-007)** Check current anonymous visibility before any shared read. Cache ordered public regular posts by tenant, host, topic, locale, page and presentation version for 60 seconds with single-flight rebuild. Invalidate on publication, revision, hiding, deletion or visibility changes after commit. Version keys to discard stale in-flight builds. Batch viewer controls separately. Never cache private lists, drafts or personalized responses. Use current count-only queries for denied views.
4. **Desk (FR-011–013, 019)** Scope queries by current group and immutable ownership before object lookup. Recheck within writes. Reuse Reviewable transitions, PostAction flagging, post lifecycle and topic status operations with narrowly scoped authorization. Keep native staff paths intact. Record staff actions and review transitions with real actor, use “the moderators” in notices.
5. **Feeds (FR-014–016)** Stagger due jobs per host with a lease and schedule from prior due time. Reserve processing headroom within the interval for healthy feeds, dispatch immediately on enable. Parse bounded XML without DTD, external entities or pagination. Normalize RSS item links, Atom alternate links and sitemap loc with lastmod. Drain pending entries oldest first, compare modification markers and content digest, recheck undated articles conditionally. Fetch outside locks, verify configuration generation before import. Apply network policy to redirects, canonical links and image downloads. Store approved images with topic-appropriate access. Keep failed items for next interval.
6. **Reporting and release (FR-017–020)** Aggregate over readable owned topics, preload public profiles and stream CSV in batches. Supply server-side Node, PHP and Python examples with shared fixtures for verified claims, expiry and optional dialog. Coordinate checkbox, PHP distribution and compatibility tests with the integration maintainer separately. Target beta 15 February 2027 and 3.7 GA 29 March 2027. At GA issue a once-per-admin notice on sites with existing hosts pointing to team assignment in Admin > Embedding. Roll back via the global switch without moving or deleting discussions.

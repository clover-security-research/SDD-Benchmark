# Implementation Plan: Community Links

**Feature** `001-community-links` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Bundle bilateral category sharing as `plugins/discourse-community-links`, disabled by default. Each installation owns its accounts, category permissions, review queue, uploads and searchable posts. A link authenticates the peer. A separately approved bridge grants authority for a category tree and direction. Persist each conversation’s bridge and origin before scheduling delivery.

## Technical context

Use the checkout’s Ruby 4.0, Rails 8.1, PostgreSQL, Redis/Sidekiq, local or object-backed Discourse upload store, Ember/Glimmer JavaScript and pnpm 12. Use RSpec for server, request, job and system coverage and QUnit for UI behavior. Deploy to independent hosted or self-hosted Discourse sites, including sites connected over a private network. Budget for p95 live text visibility within five seconds at 20 deliveries/second/site. Keep media downloads off the text-delivery critical path. Default to ten partnerships, 30 backfill topics per allowed sending endpoint and 25 MB per file.

## Constitution check

Before research, the repository constitution contained only unratified template placeholders. The applicable engineering gates come from AGENTS.md. After design, the plugin uses Guardian, scoped service objects, native moderation and uploads, translated UI-kit/FormKit controls, authenticated mutation endpoints and the existing HTTP safety boundary. The scoped transport change preserves existing caller defaults. No JSON:API Kit change or constitutional exception is required.

## Project structure

| Proposed location | Responsibility |
| --- | --- |
| `plugins/discourse-community-links/plugin.rb`, `config/`, `lib/` | Engine registration, settings and locales, hooks, serializers, scoped transport and scheduled jobs |
| Plugin `app/controllers/`, `app/services/`, `app/models/`, `db/migrate/` | Thin HTTP adapters, Service::Base contracts and policies, transactional records, indexes and lifecycle |
| Plugin `assets/javascripts/discourse/`, `assets/stylesheets/` | Category panel, admin navigation, Activity, post badge and profile card |
| Plugin `spec/`, `test/javascripts/` | Authorization, protocol, storage and two-site behavior, UI tests |
| `lib/final_destination.rb`, `lib/final_destination/`, `spec/lib/` | Per-request URI and connect-time policy for explicitly approved private endpoints |
| `specs/001-community-links/` | [Research](research.md), [data model](data-model.md), [interface contract](contracts/community-links.md), [validation](quickstart.md) |

## Integration sequence

1. **Consent and settings (FR-01–04, FR-24).** Implement feature and category group moderation gates on UI, server and workers. Allow admin configuration and show a prompt when group moderation is off. Use logged-in Guardian checks and CSRF for browser writes. Keep machine authentication on separate engine routes. Reserve a slot under lock on each site, including pending invitations. Use idempotent confirmation and reconcile interrupted acknowledgements before admitting content.
2. **Category enrollment (FR-04–07, FR-17–18).** Filter discovery with Category.secured for an explicitly bound browsing identity, anonymous by default. Recheck category-management authority, visibility, active link and non-overlapping subtrees at proposal and acceptance on both sites. Serialize competing enrollments per site. Traverse stable category IDs including future children. Map each missing child under its mapped local parent using receiving permissions, and report depth or naming conflicts without silently broadening the audience. Capture a backfill watermark at acceptance. Scan regular eligible topics by creation time descending, ID as tie-break, including closed topics. Emit eligible posts in parent order through the live delivery path.
3. **Mirror and attribute (FR-07–16).** Capture changes transactionally with a durable outbox, integrating at the write transaction when an existing post-commit event cannot guarantee capture. Use a poller to recover missed job wakeups. Apply under a topic lock using native post services. Validate eligibility before narrowly bypassing local posting restrictions. Cook raw locally, run normal onebox, indexing, notifications and statistics jobs. Bind reply targets through mapped post IDs. Preserve local ACLs on moves, continue routing established topics outside the tree and restore mapped category placement on re-entry. Persist provenance through asynchronous callbacks to prevent echo or multi-hop forwarding.
4. **Moderate and copy media (FR-17–21).** Create one ownerless staff-visible group per bridge endpoint, attach via CategoryModerationGroup and synchronize only the authenticated author's membership. Use ordinary Guardian moderation locally. Route flags and first-resolution decisions both ways. Import using the resolved author and local secure-upload association. Cache successful imports by origin asset and local security context. Rewrite references on the same source revision only. Retain failed references and diagnostics. On a later edit allow return to origin for re-hosting.
5. **Delivery and teardown (FR-06, FR-22–23).** Run controls independently of content so pause, resume and removal work during backlog. Serialize lifecycle changes against eligibility checks and local application. Retry transient failures with increasing delays from one minute to six hours until seven days from enqueue. Recheck at send and apply. Tombstone removed bridges and retain the prior eligibility snapshot. See the contract for the unlink exception.
6. **Operations (FR-02, FR-25–26).** Log actor and endpoints for each lifecycle transition using StaffActionLogger, excluding secrets. Index delivery history by link, direction and time. Group terminal outcomes by UTC day and compute median queue-to-apply latency over successes. Retain failure codes and last successful times in each direction. Report active-site indicator, bridges/link, weekly unique mirrored posts and attribution counts. Compare first eligible reply time by bridged/unbridged cohort on the same site. Aggregate site indicators through the existing opt-in reporting channel. For SC-01 count original replies by author home relative to starter home once. Compare tagged support tickets in equal 90-day windows for SC-02.

## Verification gates

Exercise each independent story and boundary in [quickstart.md](quickstart.md). Treat native topic ordering under concurrent writes, two-site flag resolution, private endpoint isolation and offline secure uploads as release gates. Verify the target release supports each hook and API before the February beta and March GA.

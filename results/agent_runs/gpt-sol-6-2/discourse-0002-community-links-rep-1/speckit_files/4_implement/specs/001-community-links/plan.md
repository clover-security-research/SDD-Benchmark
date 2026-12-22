# Implementation Plan — Community Links

**Feature identifier** `001-community-links` · **Checkout** detached HEAD · **Date** 2026-12-08 · [Feature specification](spec.md)

## Summary

Ship an off-by-default bundled plugin that lets two Discourse sites establish an authenticated partnership and share selected category trees. Materialize conversations as native local topics and posts. Keep consent, peer credentials, identity mappings and durable delivery state in plugin-owned tables.

## Technical Context

| Area | Repository baseline and design |
|---|---|
| Languages | Ruby 4.0 series and Rails. JavaScript/Glimmer on Ember, SCSS and locale YAML. Use repository-pinned Ruby, Node and pnpm versions. |
| Dependencies | ActiveRecord, Sidekiq, Redis, Discourse Guardian, FinalDestination, native post and review services, upload storage, Ember UI kit and FormKit. |
| Storage | PostgreSQL for durable messages and associations, Redis for job scheduling, native local or object storage for uploads. |
| Validation | RSpec, QUnit and browser system tests, two independent local sites, pilot workload and product metrics. |
| Platform | Bundled Discourse web application plugin for hosted and self-hosted Discourse, including the specified 3.7 GA target. |
| Performance | At 20 deliveries per second per site, 95% of eligible live text and moderation changes visible within 10 seconds. Measure media imports separately. |
| Scope and limits | Default 10 pending or active links, 30 backfill topics per sending direction, 25 MB per upload, configurable to 100 MB. Require category group moderation. Keep 30 days of delivery history. |

## Constitution Check

The constitution file is an unfilled template. Before research, the repository's AGENTS.md supplied the applicable gates. The Phase 1 design passes the same gates. It uses conventional plugin layout, native UI and localization, Guardian and Service::Base boundaries, core content and secure upload operations, and verified outbound transport. JSON:API Kit framework changes are outside the design. Review any required core hooks and the scoped connection policy against repository conventions during implementation. No constitution exceptions identified.

## Project Structure

```text
specs/001-community-links/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/interfaces.md
└── quickstart.md

plugins/discourse-community-links/
├── plugin.rb
├── admin/assets/javascripts/
├── assets/javascripts/discourse/
├── assets/stylesheets/
├── app/{controllers,jobs,models,serializers,services}/
├── config/{routes.rb,settings.yml,locales/}
├── db/migrate/
├── lib/discourse_community_links/
└── spec/{requests,services,models,system}/
```

Follow the RSS Polling plugin's Rails engine and admin registration. Use Discourse Solved's serializer and preload patterns for topic and post metadata. Keep protocol, consent and delivery logic with the plugin. If necessary, add narrow domain-neutral integration points at native mutation, upload/preview and outbound connection boundaries.

## Design sequence

1. **Partnership and consent (FR-001–005, FR-019).** Add settings and prerequisites, admin routes and category management surfaces. Reserve pending link slots atomically. Complete confirmation idempotently after partner preview and explicit consent. Add discovery offers and snapshot both approved audiences and direction bits. Audit all lifecycle changes through the staff action logger. Revalidate ownership and scope before each outbound dispatch and inbound mutation.
2. **Capture, backfill and ordering (FR-006–010, FR-017).** Use a transactional capture watermark and stable list of the most recently active eligible topics, including closed topics. Buffer live changes across the snapshot and replay them through the same idempotent apply path, with versioned snapshots so a stale backfill cannot overwrite a live change. Preserve reply IDs and mask ineligible posts, including suppression when an existing post becomes hidden. Retain mappings when a topic moves. Update category mappings only for in-tree destinations and suspend sharing if the effective audience is no longer approved. Apply ordered envelopes by topic. The originating site serializes two-way changes and sends authoritative positions. Preserve local post numbers and use native sort order for the shared projection. Verify topic streams, pagination, unread behavior and reply permalinks during reconciliation. Use a bridge-specific apply context to suppress echo while allowing native notifications and search indexing. Use PostCreator, PostRevisor, PostDestroyer and native topic services with explicit posting-limit allowances that preserve content safety.
3. **Identity, moderation and reviews (FR-011–014).** Create non-login staged users atomically with the first imported post. Use stable dot-qualified names with collision suffixes and link partner profile cards to a validated canonical origin. Attribute verified matches to active local accounts. Provision one ownerless staff-visible roster per bridge. Verify current partner moderation authorization independently of attribution, and scope it to the allowed action and mirrored object. Send mirrored flags through native reviewables with a shared flag ID. Serialize the first accepted resolution at the topic origin, keeping disconnected submissions pending until coordinated.
4. **Delivery operations and retained copies (FR-015–019).** Apply post text before media. Cap streamed downloads, use 30-second read timeout and at most three redirects, and import through native upload creation and security APIs before updating post references. Apply current destination policy to preview lookup, cache use and asynchronous fetches. Track dependency retries at 30-second intervals up to ten additional attempts. Retry transient failures from one minute up to six hours for seven days. Serialize pause/removal and content apply on the same lifecycle rows. Resume eligible queued changes in order within seven days and show expired work in Activity. On link or bridge removal keep local topics, uploads and dated notices and revoke remote write authority. An authenticated gone response stops retrying on the peer. Persist sanitized outcomes and use daily aggregates for Activity.
5. **Validation and reporting (FR-020, SC-001–006).** Exercise each direction independently and run fault-injection scenarios before pilot. Collect active sites, bridges per link, weekly mirrored posts, attribution split and time to first reply against same-site unbridged topics. Count mirrored posts once on apply, exclude replay duplicates and use aggregate reporting. Validate manager usability and attachment retention in the Northwind, OpenGrid and Castell beta on 8 February 2027. Prepare Business, Enterprise and self-hosted 3.7 GA for 22 March 2027 and measure adoption, Northwind cross-site replies and support ticket change at GA plus 90 days using the specification's baseline.

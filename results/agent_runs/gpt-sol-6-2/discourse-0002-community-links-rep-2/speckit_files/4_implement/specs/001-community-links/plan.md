# Implementation Plan for Community Links

**Feature branch identifier** `001-community-links` (detached checkout)  
**Date** 2026-12-08  
**Input** [Community Links specification](spec.md)

## Summary

Ship Community Links as a bundled Discourse plugin. Admins establish authenticated partnerships, category managers approve sharing, and a durable asynchronous delivery pipeline projects authorized changes into ordinary local topics, posts, uploads and review queues.

## Technical Context

| Area | Choice |
|---|---|
| Language and runtime | Ruby 4.0, Rails, Ember/Glimmer JavaScript and SCSS, repository-managed pnpm |
| Dependencies | Active Record, Sidekiq, Guardian, DiscourseEvent, existing upload and review subsystems, Discourse UI kit and FormKit |
| Storage | PostgreSQL for partnership state, mappings and durable event records. Redis and Sidekiq for scheduling. Existing local upload storage for media |
| Testing | RSpec request, service, job and system specs, QUnit for frontend behavior, two-instance end-to-end and load validation |
| Platform | Existing hosted and self-hosted Discourse deployments, including explicitly authorized private routes |
| Performance | At 20 incoming changes/sec/site, at least 95% of eligible live content and moderation changes visible within ten seconds on healthy peers |
| Constraints | Pairwise sharing, disabled by default, link capacity and media limits, authorization at send and apply time, durable convergence across retries |
| Scope | FR-001 through FR-017. Beta usability and adoption outcomes tracked independently of functional acceptance |

## Constitution Check

**Before research.** The constitution file contains template placeholders and supplies no ratified gates. Apply the repository guidance in AGENTS.md. The proposed plugin follows existing application, frontend and testing patterns and requires no JSON:API Kit changes.

**After design.** The artifacts preserve local Guardian checks, transactional state, per-link network policy, existing upload and review primitives, and repository test tooling. The implementation must use the applicable migration, settings, service, admin UI, frontend and testing skills when authoring those changes. No constitution exceptions identified.

## Project Structure

```text
specs/001-community-links/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── federation.md
│   └── ui.md
└── quickstart.md

plugins/discourse-community-links/
├── plugin.rb
├── app/{controllers,models,serializers,services,jobs}/
├── config/{locales,routes.rb,settings.yml}
├── db/migrate/
├── lib/
├── admin/assets/javascripts/admin/
├── assets/{javascripts,stylesheets}/
├── spec/
└── test/
```

Use the bundled plugin layout in `plugins/discourse-assign` and admin route conventions in `plugins/discourse-workflows`. Keep protocol and persistence inside the plugin. Where a normal core action lacks a necessary lifecycle hook or a narrowly scoped import option, add the smallest generic extension point with regression coverage.

## Design and implementation sequence

1. **Partnership and control plane (FR-001–004, FR-016–017).** Register settings and localized admin pages. Gate enablement on category group moderation. Default to disabled, with configurable pending/active capacity of ten links, per-sender backfill of 30 topics (zero disables), and a 25 MB media limit capped at 100 MB. Use transactional link and invitation services, authenticated peer handshake, capacity enforcement, credential renewal, audit history and durable removal notices. Expose offered category names to active partners. Use existing category group moderation checks for proposal and approval. Bind consent to a revision of the category pair, direction and audience.
2. **Content replication (FR-005–009, FR-016).** Capture normal content lifecycle events and persist delivery intent with the mutation wherever possible. Establish the replay boundary at bridge activation, then enumerate eligible topics in descending activity order with a stable tie-break and merge backfill and live work through the same identity mappings. Use per-topic sequencing and stable event identities. Apply local post creation, revision and topic state changes through scoped import services. Suppress export of imported effects, while still emitting local notifications and indexing through normal paths. Preserve access and category alignment using assignment before category discovery, with authorization rechecked after moves.
3. **Identity, moderation and media (FR-010–015).** Integrate shadow and verified local authorship, scoped moderator grants, reviewable state projection and local media import. Treat moderation traffic as its own permissioned stream for shared items. Keep remote identity mappings and audit attribution even when a local account authors the copy. Use destination upload access rules and record recoverable media failures without blocking publication.
4. **Operations and release validation (FR-003, FR-017, SC-001–005).** Aggregate delivery metrics and adoption measures, complete pause, resume and removal coverage, then run the two-site scenarios and latency workload. Provide beta managers a bridge proposal and acceptance exercise. Report active sites, bridges per link, mirrored posts per week, matched versus shadow authorship and time to first reply against local non-bridged topics. Track GA adoption, partner reply share and support ticket baseline through the specified 90-day measurement window.

[Research decisions](research.md), [persistence design](data-model.md), [federation contract](contracts/federation.md), [UI contract](contracts/ui.md) and [validation guide](quickstart.md) define the handoff to task generation.

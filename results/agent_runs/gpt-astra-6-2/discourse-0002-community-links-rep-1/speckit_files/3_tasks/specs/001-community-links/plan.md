# Implementation Plan: Community Links

**Feature** `001-community-links` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Ship a disabled-by-default bundled plugin that lets two admins establish a partnership and two category managers authorize a directional bridge. Each site owns ordinary Discourse topics, posts, uploads and review items. Durable mappings and delivery queues synchronize only the changes covered by the agreement.

## Technical Context

| Aspect | Design baseline |
| --- | --- |
| Language and dependencies | Checkout's Ruby 4.0 family, Rails 8.1, Sidekiq 7.3, Ember 7.3, Glimmer, pnpm, FormKit and Discourse UI kit. Use the versions resolved by each supported checkout. |
| Storage | PostgreSQL for agreements, mappings, scoped identity indexes, ordered deliveries and aggregate counts. Use the configured Discourse upload store. Redis/Sidekiq wakes workers, while PostgreSQL owns retry state. |
| Platform and scope | Bilateral Discourse sites on hosted Business/Enterprise or self-hosted installations. Validate the specified 3.7 release separately before GA. No cross-link forwarding. |
| Performance | At 20 incoming changes/s per healthy site, p95 queue-to-local-visibility ≤5 s. Partition work by topic, use indexed due-work scans and run backfill and file imports with bounded concurrency. |
| Verification | Plugin RSpec service, request, job and system specs, QUnit component/acceptance tests, two-site validation and load trials. |

## Constitution Check

**Before research:** The constitution in `.specify/memory/constitution.md` is an unratified template with no normative gates. Apply the repository guide, including Guardian checks, URL validation at each hop, verified TLS, service objects and localized UI.

**After design:** Pass against those constraints. Use ordinary Rails engine routes and serializers. The design requires no JSON:API Kit changes. Bound the core changes to reusable hooks or options where a plugin cannot preserve the required invariant, and regression-test their existing defaults.

## Project Structure

### Documentation

The specification and this plan sit beside [research decisions](research.md), the [data model](data-model.md), [peer protocol](contracts/peer.md), [management interface](contracts/management.md) and [validation guide](quickstart.md) in `specs/001-community-links/`.

### Source code

Follow the bundled engine layout in `plugins/discourse-solved/`. Planned paths under `plugins/discourse-community-links/`:

```text
plugin.rb                         registration, settings gate and event hooks
config/{routes.rb,settings.yml,locales/}
lib/discourse_community_links/    engine, authorization and transport
app/{models,services,controllers,serializers}/
app/jobs/                         dispatch, apply, refresh and retention
db/migrate/                       plugin-owned tables and indexes
assets/javascripts/discourse/     category settings, attribution and profile
admin/                            admin navigation and plugin management screens
spec/                             request, service, job and system coverage
test/javascripts/                 client interaction coverage
```

Follow bundled-plugin registration conventions including `config/official_plugins.json`. Place generic transport changes with `lib/final_destination*`. Review email-less account lifecycle with `app/models/user.rb` and the scoped posting path with `lib/post_creator.rb`. Keep protocol and partner-specific logic in the plugin.

## Integration sequence

1. Establish settings, schema, Guardian rules, manifest, invite preview/acceptance, credential rotation and the admin views (FR-001–004, 021, 023). Enforce limits under a database lock on both sites. Reconcile handshakes after lost acknowledgments.
2. Build the bridge state machine, category offers, audience-safe descendant mapping and durable event journal (FR-004–009, 012). At acceptance capture a cutoff and latest eligible topic IDs per sending tree, with deterministic creation-time/ID ordering. Snapshot posts in post-number order. Persist stable source revisions so overlapping live edits and deletes supersede stale snapshots. Reconcile missed capture via durable source changes before advancing a cursor.
3. Integrate posting, attribution, moderation groups, secure uploads and rendering (FR-010–011, 013–020). Persist local mutations, mappings and receipt disposition atomically, dispatch external effects after commit. Filter imported mutations at every event producer, including when the receiving tree overlaps a different bridge.
4. Integrate state changes, review resolution, pause and unlink across both sites (FR-006, 019, 022). Serialize apply with lifecycle transitions. A peer that is offline can observe a transition only upon reconnecting. Reconcile control state before releasing queued content.
5. Add audit records, reporting and aggregate measurements (FR-024–025). Validate the four stories and SC-001–004 using the quickstart. Trial Northwind, OpenGrid and Castell for the 8 February 2027 beta. Gate 22 March GA on interoperability, delivery latency, audience isolation and successful offline media reads.

## Complexity Tracking

No constitutional exceptions. Durable queues, scoped network approval and one resolution authority per flag address independent failures on two sites without a shared database.

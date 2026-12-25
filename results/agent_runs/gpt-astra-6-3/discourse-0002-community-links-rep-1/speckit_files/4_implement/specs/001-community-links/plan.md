# Implementation Plan: Community Links

**Branch** `001-community-links` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Community Links](spec.md)

## Summary

Ship a disabled bundled Discourse plugin. Both sites explicitly approve the partnership and both category teams approve each bridge. Store native conversations locally and exchange authenticated changes through durable queues. Keep local permissions authoritative even after a move or unlink.

## Technical Context

- **Language and dependencies** — Ruby 4.0, Rails 8.1, Active Record, Sidekiq, Ember 7.3, JavaScript/Glimmer, FormKit, UI kit, SCSS and YAML translations.
- **Storage** — PostgreSQL for durable state, Redis for job scheduling, native Upload storage for files.
- **Testing** — RSpec service, request, job and system specs, QUnit acceptance and rendering tests, paired-site trials.
- **Platform and scope** — Two mutually reachable Discourse installations per link, hosted and self-hosted. Default ten current links per site. V1 excludes forwarding, chat, reactions and other exclusions in the spec.
- **Performance** — At 20 changes/s/site target live text p95 ≤5 s. Prioritize live work across topics, batch history and preload associations. Measure queue lag separately from network and apply time.
- **Constraints** — Local permission checks, private network isolation, seven-day retries, 30-day deduplication and bounded unlink carryover. Verify release compatibility separately against the targeted 3.7 distribution.

## Constitution Check

Before research — Pass. The constitution contains only template placeholders. Apply AGENTS.md guidance on bundled conventions, Guardian, secure HTTP, native UI and tests. No JSON:API Kit changes.

After design — Pass. Scoped networking preserves existing defaults, peer requests use separate authenticated controllers, and category delegation leaves general editing unchanged. No governance exceptions or unresolved design questions.

## Project Structure

### Documentation (this feature)

Under `specs/001-community-links/` see [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md). Task generation is separate.

### Source code (repository root)

Planned layout follows the existing bundled plugins.

```text
config/official_plugins.json
lib/final_destination.rb
lib/final_destination/{connector,http,resolver,ssrf_detector}.rb
spec/lib/final_destination/
plugins/discourse-community-links/
  plugin.rb
  config/{routes.rb,settings.yml,locales/}
  db/migrate/
  app/{controllers,models,services,serializers}/discourse_community_links/
  app/jobs/{regular,scheduled}/
  lib/discourse_community_links/
  assets/javascripts/discourse/{components,connectors,initializers,routes,templates}/
  assets/stylesheets/
  spec/{requests,services,jobs,system}/
  test/javascripts/{acceptance,integration}/
```

**Structure decision** — Keep lifecycle, persistence and UI in a mounted engine. Limit shared networking changes to the optional destination policy. Prefer plugin serializers and outlets. Update Fields and type tests together if extending typed core payloads.

## Implementation sequence

1. **Partnership (FR-01–05, 19–20)**. Register settings, enforce enabled and enable_category_group_moderation at intake and execution, and keep the prerequisite prompt accessible. Build scoped transport before discovery. Use Service::Base contracts, policies and transactions for lifecycle changes. Serialize capacity checks per site. Refresh metadata daily and suspend traffic on identity mismatch.
2. **Consent (FR-06–09)**. Implement the shared settings panel and reciprocal state machine. At activation capture a high-water mark and start recording live events before scanning eligible history by creation time and ID descending across the entire tree. Include closed topics. Snapshot all eligible posts in parent order and reconcile concurrent changes by revision. Zero history sends minimum root and ancestor context on later replies. Resolve overlapping claims transactionally by earliest acceptance. Create missing relative paths under mapped parents with inherited local restrictions and no wider audience. Report depth or permission conflicts.
3. **Replication (FR-10–15, 21–22)**. Capture native create, revision, tag, topic status, move, destroy and recovery changes with durable outbox writes in the mutation transaction. Audit event timing including post_created and topic_created, using model callbacks where events occur after commit. Dispatch after commit with a scheduled recovery sweep. Mark imported mutations and propagated jobs with event origin to suppress echoes. Never export a foreign mapping through another bridge. Recheck eligibility before sending history or queued text. Exclude PMs, whispers, hidden and small-action posts and withhold replies requiring excluded context. Apply via PostCreator, PostRevisor and native topic operations. Confine posting exemptions to validated imports, cook raw locally, regenerate previews and retain standard jobs. Test current category visibility across search, lists, digests and notifications.
4. **Moderation and files (FR-16–19)**. Use native category group assignments, ReviewableFlaggedPost and native moderation services. Route both local and remote shared review decisions through the home arbiter before side effects. Validate declarations independently of content authorship. Stream files through the scoped client to UploadCreator as resolved author, enforcing byte limits during reads. Rewrite only successful raw references before cooking, associate secure uploads to the local post and repeat on edits. Prevent background remote-image processing from bypassing download policy.
5. **Continuity and measurement (FR-23–26)**. Implement tombstones, cancellation and expiry sweeps, staff action logging and indexed Activity aggregates. Report active-site indicator, bridge counts, weekly distinct mirrored posts and attribution split via existing reporting facilities. Compare creation-to-first-eligible-reply distributions by shared status on each site. Count partner replies over all eligible replies once at topic home. Use aggregate reporting only. Validate adoption and support outcomes per quickstart.

## Complexity Tracking

No constitutional violations.

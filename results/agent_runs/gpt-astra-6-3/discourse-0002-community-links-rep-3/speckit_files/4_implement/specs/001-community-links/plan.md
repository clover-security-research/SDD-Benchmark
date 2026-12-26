# Implementation Plan: Community Links

**Branch** `001-community-links` (Spec Kit identifier, detached checkout) · **Date** 2026-12-25 · **Spec** [Community Links](spec.md)

**Input** specs/001-community-links/spec.md

## Summary

Ship a disabled bundled plugin that connects two verified Discourse sites and replicates explicitly approved category discussions into native local records. Keep delivery, identity, consent and provenance in plugin tables. Use the [research decisions](research.md), [data model](data-model.md), [interface contract](contracts/community-links.md) and [validation guide](quickstart.md) together.

## Technical Context

| Area | Choice |
|---|---|
| Language and dependencies | Ruby 4.0, Rails 8.1, OpenSSL, Ember JavaScript/Glimmer, SCSS, YAML locales |
| Storage | PostgreSQL and native uploads, Redis/Sidekiq for scheduling |
| Testing | RSpec request, service, job and system specs, QUnit, two independent sites |
| Platform and type | Bundled Discourse web plugin for hosted and self-hosted deployments. Verify 3.7 compatibility separately before release. |
| Performance | Healthy live text at 20 changes/s/site, p95 ≤5 seconds through reader visibility. Isolate media and backfill workers from live text. |
| Constraints and scale | Two sites per link, default ten pending unexpired plus active links combined, no relay. Thirty-day retention can reach 51.84 million events/site at sustained target rate. Batch pruning and benchmark indexes and storage. |

## Constitution Check

Before research, pass. The constitution contains unratified template placeholders only. Apply AGENTS.md and the feature requirements. No JSON:API Kit change or new runtime dependency required.

After design, pass. The design isolates private network permissions, keeps local access checks and native content processing, and defines automated and two-site verification. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

`specs/001-community-links/` contains spec.md, plan.md, research.md, data-model.md, contracts/community-links.md and quickstart.md.

### Source Code (repository root)

```text
plugins/discourse-community-links/
  plugin.rb
  config/{settings.yml,routes.rb,locales/}
  app/{controllers,models,services,serializers,jobs}/
  lib/discourse_community_links/
  db/migrate/
  assets/{javascripts/discourse,stylesheets}/
  spec/{requests,services,jobs,system,models}/
  test/javascripts/
lib/final_destination.rb
lib/final_destination/http.rb
```

Follow the tracked plugin layout. Add generic core hooks only where transaction capture, review interception or stream ordering lacks an extension point. Cover core changes with adjacent tests. Keep plugin business logic in Service::Base operations. Use UI kit, FormKit, localized strings, accessible controls and batched serializer preloads. Update affected typed model Fields and type tests with server changes.

## Implementation sequence

1. **Consent and trust (FR-001–006).** Validate settings on change and before work. Suspend both capture/export and application when disabled, reconcile missed eligible revisions before resuming. Serialize capacity and invitation decisions. Implement the signed handshake, private origin approvals and admin UI before exposing bridge controls.
2. **Scope and delivery (FR-007–009, 020–022).** Reserve nonoverlapping trees. At acceptance take a consistent snapshot per permitted sender, newest eligible topics ordered by creation then ID descending, default 30 or zero. Export posts in source order and buffer live deltas behind the snapshot watermark. For a new reply on an unmapped older topic send eligible context first. Never relay imported topics. Lock stream heads, enforce contiguous sequence and recheck scope before effects. Suppress echo by persisted origin event, including deferred callbacks. Retry missing parents ten times every 30 seconds then expose failure without reparenting. Retry sends exponentially from one minute capped at six hours until seven days from queueing. Hold paused work in order for at most seven days, report expirations and mark sequence gaps explicitly. Retire permanently on removal and revoke grants immediately.
3. **Discussion and moderation (FR-010–017).** Filter PMs, whispers, hidden and small-action posts before snapshot and live serialization. Send only a visibility withdrawal for previously shared hidden content. Map moves inside the tree, retain last counterpart path outside and resume mapping on return. Resolve authors before native creation. Restrict posting bypasses to authenticated imports, cook raw locally and regenerate previews. Preserve native notifications, badges and statistics for matches. Enforce current local category visibility across streams, search, digests, notifications and direct URLs. Stage unmatched names as username.handle with numeric collision suffix. Create ownerless staff-visible slug-partner-mods groups and bind only to category moderation. Route native shared flag decisions through the topic authority before applying either queue's outcome.
4. **Media (FR-018–019).** Stream to bounded temporary storage via FinalDestination::HTTP, validating each URI and connection including up to three redirects. Enforce 30-second read timeout and actual byte cap of 25 MB by default, configurable to 100 MB. Import through UploadCreator under resolved author, preserve secure upload associations and rewrite successful raw references only for the current revision. Repeat on edits. Keep failed references with recorded errors and prevent automatic unrestricted refetch.
5. **Operations (FR-023–024).** Audit both local and peer lifecycle actions. Aggregate delivery and adoption measures from unique events and native topic cohorts. Run the validation guide before beta. Roll back by disabling sharing while retaining mappings and local content.

## Complexity Tracking

No gate violations.

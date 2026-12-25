# Implementation Plan: Community Links

**Branch** `001-community-links` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-25 · **Spec** [Community Links](spec.md)

**Input** `specs/001-community-links/spec.md`

## Summary

Build a default-off bundled Discourse plugin. Admins establish verified partnerships, category managers agree on directional bridges and each site maintains native, independently readable conversations. A durable signed exchange carries eligible changes and moderation outcomes. Local permissions govern every read.

## Technical Context

- **Language/Version** — Ruby 4.0, Rails 8.1 components, JavaScript/Glimmer on Ember 7.3, SCSS and YAML from this checkout.
- **Primary dependencies** — Rails engine, Guardian, Service::Base, DiscourseEvent, Sidekiq, FinalDestination, native posts, uploads, groups and reviews. Use existing OpenSSL primitives and encrypted storage.
- **Storage** — Per-site PostgreSQL for authoritative state, Redis for jobs and native upload storage for files.
- **Testing** — RSpec service, request, job, system and integration coverage, QUnit component and acceptance tests, two-site replay and load trials.
- **Target platform** — Hosted and self-hosted Discourse web and worker processes. Verify target 3.7 compatibility separately before rollout.
- **Project type** — Bundled Rails and Ember plugin with narrow core integration points.
- **Performance goals** — Healthy live text p95 ≤5 seconds at 20 changes/second/site. Partition jobs by topic, isolate file and history queues and preload serializer associations.
- **Constraints** — No third-site relay, no account merging or raw email transfer, no global network exceptions. Local writes remain available during outages.
- **Scale/scope** — Ten partnerships by default, configurable history per sending tree, seven-day queue horizon and 30-day delivery ledger. Exclude all non-goals in [spec assumptions](spec.md#assumptions).

## Constitution Check

**Before research — pass.** The repository constitution contains template placeholders only. No ratified gates apply. Use AGENTS.md for repository checks. Stay within existing frameworks, preserve Guardian boundaries, verified TLS and translation support.

**After design — pass.** Plugin-owned data and services isolate changes. Core seams below require focused regression tests and default behavior when disabled. No JSON:API Kit work, new runtime infrastructure or global permission changes. Follow repository migration, service, settings, admin UI, frontend and test skills during implementation, including matching Fields and type tests for any changed model serialization.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/community-links.md
└── quickstart.md
```

### Source code (repository root, proposed)

```text
plugins/discourse-community-links/
├── plugin.rb
├── config/{routes.rb,settings.yml,locales/}
├── db/migrate/
├── app/{controllers,models,services,serializers,jobs}/
├── lib/discourse_community_links/
├── admin/assets/javascripts/
├── assets/{javascripts/discourse,stylesheets}/
├── spec/{requests,services,jobs,integration,system}/
└── test/javascripts/{acceptance,integration}/
```

**Structure decision** — Register engine, settings, event hooks and serializers from plugin.rb. Keep controllers thin and transactions in services. Use FormKit, UI kit, translated sentence case and BEM. Prefer existing extension points. Where absent, introduce opt-in hooks for connection address policy, transaction-bound change capture, ordered topic streams and pre-action review coordination. Cover core defaults with the plugin absent.

## Phase 0 — Research

[Decisions and alternatives](research.md) cover integration, network boundaries, author semantics, ordering and category selection. No open clarification dependencies.

## Phase 1 — Design

Use the [data model](data-model.md) and [browser and peer contracts](contracts/community-links.md) together.

### Consent and lifecycle (FR-01–06, FR-19–21)

Gate discovery, jobs and endpoints on both settings. Persist lifecycle changes and audit entries together. Recheck capacity, partner uniqueness, manager scope and proposal version under locks. On acceptance capture a consistent snapshot per permitted sender, selecting eligible topics across descendants by bumped_at descending then ID, including closed topics. Claim each topic atomically before export. Materialize eligible revisions in post order and buffer later changes past the snapshot boundary until history is acknowledged. Lazily reproduce relative paths, inheriting receiving permissions without widening access. Pause freezes dispatch and application on both sides. Preserve original deadlines and resume from durable cursors. Prioritize lifecycle notices over queued content and check removal under lock immediately before apply.

### Replication (FR-07–10, FR-17–20)

Capture committed local mutations through transaction-bound outbox writes, with after-commit wakeup and periodic due-row sweep. Propagate import provenance through deferred jobs to suppress echoes. Resolve existing ownership before considering the current tree. Filter PMs, whispers, hidden posts and small actions at capture and dispatch. Revalidate eligibility on receipt. Never export excluded parent content. Map reply targets by origin identity.

Serialize each topic's apply under row lock. Allocate monotonic queue timestamps and sequences per sender stream. Exchange idle progress at least once per second for active streams. Merge contiguous prefixes through both watermarks using the common order key, using only the sending watermark for one-way content. Keep native local writes visible while awaiting reconciliation. Compare per-field order keys to avoid reverting newer local state. Use the same order for visible replies, pagination and catch-up. Retry missing parents ten times 30 seconds apart. Back off transfers exponentially from one minute to six hours, stopping at seven days. Record terminal gaps and failures, never silently drop dependent work.

### Local effects (FR-09–16)

Use PostCreator, PostRevisor, native topic actions and recovery paths with verified service-only bypasses. Preserve local cooking, oneboxes, notifications, badges and stats. Enforce category visibility in streams, search, digests, notification recipients and secure uploads. Reconcile moderator membership from latest declarations only, without staff promotion. Coordinate linked Reviewable actions before local side effects, including direct core entry points.

Import files asynchronously under the credited author via native upload creation. Validate each HTTP(S) URI and exact permitted host before FinalDestination::HTTP connects, including up to three redirects. Set verified TLS and 30-second read timeout at connection start. Stream with a hard byte cap even without Content-Length. Rewrite successful references only on the current revision, recook locally without echo or duplicate notifications, retain failed references and log individual reasons. Prevent automatic image localization or preview jobs from bypassing link policy.

### Measurement and release (FR-21–22, SC-01–04)

Aggregate UTC daily traffic and median latency from unique completed deliveries. Report active-site indicator, active bridges per link, weekly unique imported posts by attribution, opposite-origin replies divided by eligible bridged replies and first human reply time by bridged versus unbridged local cohorts. Report unanswered counts separately. Use existing consented reporting for distinct active sites, without content or user identifiers. Validate with [quickstart.md](quickstart.md). Gate 8 February 2027 beta on correctness and load trials, then 22 March GA on all three beta teams' independent completion. Compare Northwind reply share, distinct sites and support counts against the specified 90-day targets. Disable to suspend exchange while retaining maps and local data.

## Complexity Tracking

No constitution violations require exceptions.

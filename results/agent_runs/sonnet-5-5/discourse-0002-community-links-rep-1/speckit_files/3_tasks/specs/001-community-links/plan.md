# Implementation Plan: Community Links — bridge categories between Discourse communities

**Branch**: `001-community-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

## Summary

Ship a new bundled, off-by-default plugin, `plugins/discourse-community-links`, that lets two Discourse sites be linked by admins (invitation code → handshake → shared HMAC secret) and lets category managers bridge categories so topics, replies, edits, status changes, deletions and moves are mirrored. Remote authors are represented by placeholder users or, when verifiably the same person, by a matched local user. Moderator status, flags, uploads and unlinking are handled per the spec.

Technical approach (details in [research.md](research.md)):

- Plugin in Ruby on Rails with Ember/Glimmer admin and category-settings UI; own tables prefixed `community_links_`.
- Partner protocol: JSON over HTTPS, body signed with HMAC-SHA256 using the link secret (stored encrypted), timestamp + delivery id for replay/duplicate protection ([contracts/partner-protocol.md](contracts/partner-protocol.md)).
- Outbound: core event hooks (`DiscourseEvent`: post/topic created, edited, destroyed, recovered, status changed, moved) enqueue an outbox row; a Sidekiq job per topic delivers with backoff (1 min → 6 h, 7 days). Inbound: controller verifies and stores the delivery, then a background job applies it using `PostCreator`/`PostRevisor`/`PostDestroyer`/`TopicsController`-equivalent services, serialised per topic.
- Identity via `community_links_remote_users` and a per-user email fingerprint; moderation via per-bridge staff-only group added to `category_moderation_groups`; flags mirrored via a dedicated Reviewable.
- All outbound fetches go through `FinalDestination`. Per-link private-host approval needs one small generic core extension (a scoped allow-list on `FinalDestination::SSRFDetector`); everything else stays inside the plugin.
- Business logic in `Service::Base` services; admin endpoints use ordinary Discourse controllers (not the JSON:API Kit, and no Kit changes are needed).

## Technical Context

**Language/Version**: Ruby (repo version, Rails), JavaScript/TypeScript with Glimmer `.gjs`/`.gts` (Ember) as in the repo

**Primary Dependencies**: Discourse core (`PostCreator`, `PostRevisor`, `PostDestroyer`, `TopicCreator`, `Reviewable`, `Group`, `CategoryModerationGroup`, `StaffActionLogger`, `UploadCreator`, `FinalDestination`, `Jobs`/Sidekiq, `PluginStore`-free own tables), `OpenSSL` HMAC, Rails `ActiveSupport::MessageEncryptor` keyed from `SECRET_KEY_BASE` for secret-at-rest, FormKit, ui-kit `d-*` components

**Storage**: PostgreSQL, new tables `community_links_links`, `_bridges`, `_mirrored_topics`, `_mirrored_posts`, `_remote_users`, `_deliveries`, `_approved_hosts`, `_flag_links`, `community_links_email_fingerprints` ([data-model.md](data-model.md)); Redis only for transient rate/dedupe helpers

**Testing**: RSpec (models, services, jobs, requests, system with page objects), QUnit for components; two-site integration is simulated in request/service specs by stubbing the partner with signed fixtures, plus a documented two-instance manual run ([quickstart.md](quickstart.md))

**Target Platform**: Linux server (Discourse hosting and self-hosted), modern browsers

**Project Type**: Web application — bundled core plugin (server + Ember client)

**Performance Goals**: ≥20 inbound deliveries/s/site applied in background without degrading site use (FR-029); 95% of changes visible on the partner within 10 s (SC-003)

**Constraints**: Request body cap (default 1 MB, configurable constant); all partner input untrusted; no rendered HTML accepted; secrets never serialised; inbound handler does only verify + persist + enqueue (<50 ms target); background apply serialised per topic; deliveries retained 30 days

**Scale/Scope**: ≤10 links per site (setting, hard ceiling documented), tens of bridges, thousands of mirrored topics, 9 new tables, ~12 services, ~8 jobs

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it imposes no gates. The binding rules are the repository's `CLAUDE.md` and skills; they are used as the constitution for this plan:

| Rule | Status |
|------|--------|
| Understand existing context; reuse core APIs | Pass — uses core creators/revisors/reviewables/groups |
| JSON:API Kit: do not change without owner approval (`CODEOWNERS`: `@Flink`) | Pass — Kit neither used nor modified; no escalation needed |
| Services for business logic (`Service::Base`) | Pass — see structure |
| Guardian-based authorisation, POST/PUT/DELETE for state change, CSRF | Pass — admin/manager endpoints use Guardian; partner endpoints are CSRF-exempt but HMAC-authenticated (FR-005) |
| SSRF/TLS rules: use `FinalDestination`, validate each hop, never weaken TLS | Pass — with the scoped-allow-list core extension (see research R5); plain HTTP only for approved private hosts |
| Frontend: ui-kit, FormKit, BEM, translatable sentence-case strings, no empty backing classes | Pass (to be enforced in tasks) |
| Site settings via `settings.yml` with i18n; migrations per migration skill | Pass |
| Tests via rspec/qunit skills; lint with `bin/lint --fix` | Pass |
| Core must not name plugin features in comments | Pass — the core extension is described by mechanism |
| Spec Kit docs keep standard names | Pass |

**Post-design re-check**: still passes. The only core change (scoped SSRF host allow-list) is generic, small, and justified in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── partner-protocol.md   # site-to-site endpoints, signing, events
│   └── admin-api.md          # admin and bridge-manager endpoints
├── checklists/requirements.md
└── tasks.md                  # created later by /speckit-tasks
```

### Source Code (repository root)

```text
plugins/discourse-community-links/
├── plugin.rb                        # settings gate, event hooks, guardian/reviewable/serializer extensions, routes
├── about.json, package.json
├── config/
│   ├── settings.yml                 # community_links_enabled, _max_links, _max_upload_size_mb, _backfill_count
│   ├── routes.rb                    # admin + partner endpoints
│   └── locales/{server,client}.en.yml
├── db/migrate/                      # tables in data-model.md
├── app/
│   ├── models/community_links/      # link, bridge, mirrored_topic, mirrored_post, remote_user, delivery, approved_host, flag_link, email_fingerprint
│   ├── controllers/community_links/
│   │   ├── partner/{handshake,deliveries,manifest,categories,unlink}_controller.rb   # HMAC-authenticated
│   │   └── admin/{links,bridges,approved_hosts,activity}_controller.rb
│   ├── services/community_links/    # link/*, bridge/*, delivery/*, mirror/* (Service::Base)
│   ├── jobs/{regular,scheduled}/    # deliver, apply, backfill, fetch_upload, refresh_manifest, purge_deliveries, expire_held, sync_fingerprints
│   ├── serializers/community_links/
│   └── reviewables/reviewable_community_links_flag.rb
├── lib/community_links/
│   ├── signature.rb, secret_box.rb, partner_client.rb (FinalDestination/Faraday)
│   ├── outbox.rb, payload_builder.rb, applier.rb, identity_resolver.rb
│   ├── upload_rehoster.rb, visibility.rb, event_listeners.rb
├── assets/javascripts/discourse/
│   ├── routes, components (link list, invite/accept wizard, bridge panel, activity, via-badge, unlink notice)
│   └── connectors (category settings tab, post meta badge, topic notice)
├── assets/stylesheets/               # BEM
├── admin/assets/javascripts/discourse/…   # admin pages (links, activity)
└── spec/                             # models, services, jobs, requests, system, fabricators, page objects
    test/javascripts/                 # QUnit

lib/final_destination/ssrf_detector.rb   # only core change: scoped extra-allowed-hosts helper
spec/lib/final_destination/…             # spec for that helper
```

**Structure Decision**: One bundled plugin following `plugins/discourse-solved` and `plugins/discourse-post-voting` layout. Core is touched in one place only (generic SSRF scoping), because per-link host approval must not widen the global `allowed_internal_hosts` setting (FR-026).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Small core change in `FinalDestination::SSRFDetector` | FR-026 requires per-link, per-host private-network approval; the existing bypass is a global site setting | Adding hosts to the global setting would let every other feature and link reach them; monkey-patching from the plugin is brittle and bypasses core review of a security boundary |
| Nine plugin tables | Spec entities (link, bridge, mirrored topic/post, remote user, delivery, approved host, flag link, fingerprint) have independent lifecycles and indexes | Custom fields cannot express uniqueness, retention, or per-topic ordering at the required throughput |

# Implementation Plan: Community Links — bridge categories between Discourse communities

**Branch**: `001-community-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

## Summary

Ship Community Links as a new bundled plugin, `plugins/discourse-community-links`, disabled by default behind `community_links_enabled`. Two sites are linked by an admin handshake that derives a shared HMAC secret with X25519 key agreement, so the secret is never displayed. Category managers then bridge a category to a partner category. Local post and topic events are written to a per-link outbox and delivered as signed JSON to the partner's inbox endpoint. The receiver verifies the signature, deduplicates by delivery id, acknowledges with 202, and applies the change in a low-priority Sidekiq job. Replies join the same topic through a stable `(origin site, origin topic id)` key kept in mirror tables, so moves never split a conversation. Remote authors resolve to shadow users, or to matched local users when the per-link email-hash matching is on. Moderation travels through a per-bridge staff-only "partner mods" group and shared review items. Files are re-hosted locally through `FinalDestination`.

The plugin needs one small core change. `FinalDestination::SSRFDetector` gets a scoped, per-call allowance for admin-approved private hosts (FR-012). Core only has the site-wide `allowed_internal_hosts` setting, which the spec forbids changing. No JSON:API Kit change is needed (see Constitution Check).

## Technical Context

**Language/Version**: Ruby 3.3+ / Rails (repo version); JavaScript/Glimmer (`.gjs`) frontend. TypeScript only for any new platform-level code (none expected).

**Primary Dependencies**: Discourse core (`PostCreator`, `PostRevisor`, `TopicCreator`, `Reviewable`, `Group`/`CategoryModerationGroup`, `FinalDestination`, `FileHelper`, `UploadCreator`, `StaffActionLogger`, `DistributedMutex`, `Jobs`, `Service::Base`). Ruby stdlib `OpenSSL` (X25519, HKDF, HMAC-SHA256). No new gems and no new npm packages.

**Storage**: PostgreSQL. New plugin tables prefixed `community_links_` (links, bridges, category_mappings, mirrored_topics, mirrored_posts, remote_users, deliveries). Secrets are encrypted at rest with `ActiveSupport::MessageEncryptor` keyed from the site secret. Plugin `PluginStore` holds the site's stable `site_uid`.

**Testing**: RSpec (models, services, requests, jobs, lib, system specs with page objects; fabricators in the plugin), QUnit for the frontend (rendering and acceptance). A two-site integration spec runs two simulated peers in one process: the "remote" is a signed-request stub built from the same protocol library. System specs cover the admin UI and category settings. Follows `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Target Platform**: Linux server, standard Discourse deployment (Sidekiq, Redis, PostgreSQL). Both peers must run this feature at the same protocol version (`v1`).

**Project Type**: Web application, delivered as a bundled Discourse plugin plus one core hook.

**Performance Goals**: 95% of changes visible on the partner within 30 s (FR-026). At least 20 inbound deliveries/s per site (FR-043). The inbox endpoint does only signature verification and one insert, then enqueues. Applying runs in the `low` queue.

**Constraints**: No email addresses cross sites. No partner HTML is stored. Nothing is applied after link removal. Private-network fetches are only allowed for admin-approved hosts, per link. Retries last at most 7 days. Delivery records are kept 30 days.

**Scale/Scope**: Up to 10 links per site by default (configurable). Bridges are per category. Backfill is 30 topics by default.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no project-specific principles. Following the instruction to decide without asking, the gates below come from the binding `CLAUDE.md` rules, which act as the project's de facto constitution.

| Gate (source) | Pre-research | Post-design |
|---|---|---|
| Build as plugin/core with existing conventions, `bin/*` helpers, pnpm/bundle | PASS | PASS |
| **JSON:API Kit**: don't change the framework without owner approval (`CODEOWNERS`, owner `@Flink`) | PASS: Kit not needed | PASS: protocol is a bespoke signed JSON; admin/category UI uses ordinary controllers. If a later task needs a Kit change, stop and ask `@discourse/dev-xp`. |
| Business logic in `Service::Base` services, not controllers | PASS | PASS: all write paths are services (see Project Structure) |
| Guardian for authorization, `user.guardian` shorthand, POST/PUT/DELETE for state changes | PASS | PASS: `can_manage_community_links_bridge?` on Guardian; the inbox is authenticated by signature, not session |
| SSRF/TLS: use `FinalDestination`, validate redirects, no weakened TLS | PASS | PASS, with one core addition: a scoped private-host allowance in `SSRFDetector` (research R-04). Admin-blocked IP ranges still apply. |
| Site settings via `config/settings.yml` plugin file; validators; i18n | PASS | PASS |
| Migrations follow `.skills/discourse-migration` | PASS | PASS |
| UI: ui-kit `d-*`, FormKit, BEM, sentence-case translatable strings, no empty backing classes | PASS | PASS |
| XSS: no partner HTML; render from raw (FR-019) | PASS | PASS: partner `cooked` is never a field in the protocol |
| Tests via skills; lint with `bin/lint --fix` before handoff | PASS | PASS |
| Core must not name plugin features in comments/docs | PASS | PASS: the core hook is documented by mechanism ("scoped allowance for internal hosts") |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── federation-protocol.md   # signed server-to-server protocol (v1)
│   └── admin-api.md             # session-authenticated admin/category-manager endpoints
├── checklists/requirements.md
└── tasks.md                     # created later by /speckit-tasks
```

### Source Code (repository root)

```text
lib/final_destination/ssrf_detector.rb        # core: scoped allowance for approved internal hosts (only core change)
spec/lib/final_destination/ssrf_detector_spec.rb

plugins/discourse-community-links/
├── plugin.rb                                  # enabled_site_setting, engine mount, event hooks, patches
├── config/
│   ├── settings.yml                           # community_links_enabled, _max_links, _max_upload_size_mb, _backfill_topic_count
│   ├── routes.rb
│   └── locales/{server,client}.en.yml
├── db/migrate/                                # one migration per table
├── lib/community_links/
│   ├── engine.rb
│   ├── protocol/{signer,verifier,envelope,events}.rb
│   ├── crypto/{handshake,secret_box}.rb       # X25519 + HKDF, message encryptor
│   ├── current.rb                             # thread-local "applying remote change" context
│   ├── outbound/{capture,serializer}.rb       # event hooks -> deliveries
│   ├── inbound/appliers/{topic,post,status,move,delete,flag,control}.rb
│   ├── identity/{shadow_user,email_matcher,moderator_group}.rb
│   ├── media/{importer,outbound_url}.rb
│   ├── url_policy.rb                          # per-link approved-host policy
│   ├── guardian_extension.rb
│   └── post_alerter_extension.rb              # suppress group mentions from remote authors
├── app/
│   ├── models/community_links/{link,bridge,category_mapping,mirrored_topic,mirrored_post,remote_user,delivery}.rb
│   ├── services/community_links/              # InviteLink, PreviewInvitation, AcceptInvitation, RemoveLink, RotateSecret,
│   │                                          # ProposeBridge, AcceptBridge, PauseBridge, ResumeBridge, RemoveBridge,
│   │                                          # ApproveHosts, ApplyDelivery, SendDelivery, Backfill
│   ├── controllers/community_links/
│   │   ├── inbox_controller.rb                # POST /community-links/v1/inbox, handshake, files, manifest
│   │   ├── admin/{links,activity}_controller.rb
│   │   └── bridges_controller.rb              # category-manager endpoints
│   ├── jobs/{regular,scheduled}/              # deliver, apply, backfill, refresh_manifests, purge_deliveries, release_held
│   ├── serializers/community_links/
│   └── policies/ (inside services)
├── assets/javascripts/discourse/              # via-marker, retired-topic notice, category settings tab, shadow-user card note
├── admin/assets/javascripts/discourse/        # links list, invite/accept wizard, activity page
├── assets/stylesheets/community-links.scss
└── spec/ + test/javascripts/                  # fabricators, requests, services, jobs, lib, system, integration, QUnit
```

**Structure Decision**: A self-contained bundled plugin follows the existing `plugins/*` layout (compare `discourse-post-voting`, `discourse-workflows`). It contains an engine with namespaced tables, services, jobs, and admin and category UI. The only edit outside the plugin is the narrowly scoped SSRF allowance in core, because the plugin cannot express it without changing a site-wide setting.

## Complexity Tracking

No constitution violations to justify.

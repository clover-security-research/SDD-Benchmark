# Implementation Plan: Community Links — bridge categories between Discourse communities

**Branch**: `001-community-links` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Community Links lets two Discourse sites link once (admin-to-admin), then bridge categories so topics, replies, edits and moderation mirror between them within seconds, while treating everything the partner sends as untrusted input.

Technical approach: a new **bundled plugin** `plugins/discourse-community-links`, off by default, behind `community_links_enabled`. It is built only on existing core machinery (`PostCreator`, `PostRevisor`, `PostDestroyer`, `TopicStatusUpdater`, `UploadCreator`, `Reviewable`, `StaffActionLogger`, `FinalDestination::HTTP`, `RateLimiter`, `DistributedMutex`, Sidekiq jobs, category group moderation). It adds plugin-owned tables for links, bridges, mirror mappings, remote users, account links, partner-mod requests and deliveries.

- **Server-to-server protocol** (see [contracts/federation-protocol.md](./contracts/federation-protocol.md)):
  - A public **manifest** and an X25519 ECDH **handshake** authorised by a single-use link code. The link secret is derived on both sides and never travels.
  - Signed HTTPS **inbox** deliveries using a webhook-style `sha256=` HMAC over the raw body, with a 24 h previous-secret grace period after rotation.
  - A signed **offered-categories** endpoint.
- **Outbound**: a transactional outbox. `DiscourseEvent` hooks write delivery rows; a Sidekiq job sends them in order per topic and retries with backoff for up to 7 days.
- **Inbound**: the inbox authenticates the request, deduplicates it, rate-limits per link and persists the delivery. A job then applies it under a per-topic mutex and in sequence order. Every reference is scope-checked against the bridge, raw text is cooked locally, and uploads are re-hosted asynchronously through a plugin downloader built on `FinalDestination::HTTP`. That downloader checks every hop and pins the connection IP for hosts a local admin approved for private access.
- **UI**: an admin plugin page (links, bridges, private-host approvals, activity), a category-settings entry for bridge managers, a user-preferences section for account links, and post and user-card decorations ("via <Partner>", "Member of <Partner>", end-of-sharing notice). All of it uses ui-kit primitives and FormKit.

All 11 security deviations recorded in the spec are designed in (see [research.md](./research.md) §R-01 to §R-14).

## Technical Context

**Language/Version**: Ruby 4.0 (`Gemfile`: `ruby "~> 4.0.0"`), Rails 8.1 (railties 8.1.4.1). JavaScript/Glimmer (`.gjs`) on Ember 7.3 for the UI, which is business-logic code, so it is JS rather than TS (CLAUDE.md "Comments & Types").

**Primary Dependencies**: Discourse core only. No new gems or npm packages. The plugin uses:
- Ruby stdlib `OpenSSL` (X25519, HKDF, HMAC-SHA256) and `ActiveSupport::MessageEncryptor` for secrets at rest.
- Core `Service::Base`, `FinalDestination::HTTP` / `FinalDestination#validate_uri`, `UploadCreator`, `PostCreator` / `PostRevisor` / `PostDestroyer`, `TopicStatusUpdater`, `Reviewable*`, `StaffActionLogger#log_custom`, `RateLimiter`, `DistributedMutex`, `WordWatcher`.
- `DiscoursePluginRegistry` modifiers, including the existing `:expand_group_mention_users`.
- Frontend: ui-kit (`d-*`), FormKit, `DPageHeader` / `DPageSubheader`, plugin outlets and `api.decorateCookedElement` / `api.addPosterIcon` style plugin APIs.

**Storage**: PostgreSQL through plugin migrations (`plugins/discourse-community-links/db/migrate`), with tables prefixed `discourse_community_links_`. Redis is used for rate limiting, mutexes and the short-lived handshake nonce. Uploads use the site's configured store (local/S3) through `UploadCreator`.

**Testing**: RSpec via `bin/rspec plugins/discourse-community-links/spec` (models, services, requests, jobs, lib, system specs with page objects), and QUnit via `bin/qunit plugins/discourse-community-links/test`. Two-site behaviour is tested by signing and replaying deliveries against a single test site with a fabricated "partner" link (the secret is known in the test). Outbound HTTP is stubbed with WebMock. Uses the skills `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Target Platform**: Discourse server (Linux, Puma + Sidekiq, multisite-aware). Desktop and mobile browsers for the UI.

**Project Type**: Web application, as a bundled Discourse plugin (Rails engine + Ember plugin assets) inside the monorepo.

**Performance Goals**:
- SC-001: p95 ≤ 10 s end to end. Outbound is enqueued in `after_commit` and sent at once; inbound is applied in a job right after a 202.
- SC-007: 20 inbound deliveries/s per site without delaying other work. The inbox only verifies and persists. Applying runs on `default`, with at most 4 concurrent jobs per link, and media work runs on `low` (see research R-09). Upload re-hosting runs separately from post creation.

**Constraints**:
- HTTPS with certificate verification for all partner traffic (FR-004).
- Inbound body ≤ 1 MiB; rate limit 1,200 deliveries/min per link (20/s), with a burst allowance.
- Outbound/inbound retry windows: 7 days outbound, 10 × 30 s for a missing parent.
- Deliveries are retained for 30 days.
- Uploads ≤ `community_links_upload_max_size_mb` (25 by default, 100 maximum) and ≤ 3 redirects.
- No changes to the JSON:API Kit (CODEOWNERS) and no changes to core security primitives (see R-07).

**Scale/Scope**:
- ≤ 10 links per site by default.
- Bridges per link are unbounded but expected in the tens.
- Backfill of 30 topics per bridge by default.
- Delivery volume is designed for 20/s sustained per site (~1.7 M/day ceiling, far above the expected load).
- About 12 new tables, about 15 services, about 8 jobs, 3 UI areas.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; no project constitution has been ratified. Ratifying one is a separate Spec Kit step (`/speckit-constitution`) and is outside this step. **Decision:** the binding rules in the repository's `CLAUDE.md` serve as the de-facto constitution for this gate. Each rule is evaluated below.

| # | Gate (source: CLAUDE.md) | Pre-research | Post-design | Notes |
|---|---|---|---|---|
| G1 | JSON:API Kit is not changed without owner approval | PASS | PASS | No Kit changes. Plugin endpoints use conventional controllers and serializers, and the federation endpoints are a signed wire protocol (R-12). |
| G2 | Business logic in `Service::Base` services, not controllers | PASS | PASS | Every mutating action is a service (see the data-model "Service map"). |
| G3 | Authorisation through Guardian (`user.guardian`), POST/PUT/DELETE for state changes, CSRF | PASS | PASS | Guardian extensions `can_manage_community_links?` and `can_manage_bridge?(category)`. Federation endpoints skip CSRF but require an HMAC (they are server-to-server). |
| G4 | Outbound to third-party URLs through `FinalDestination::HTTP`, TLS verification never disabled, every redirect hop validated | PASS | PASS | R-07: plugin `SafeFetcher` with a manual redirect loop. `validate_uri` runs on every hop. Approved private hosts use vetted IP pinning, and link-local, loopback and metadata addresses are always refused. |
| G5 | XSS: no partner HTML, escaped templates | PASS | PASS | Raw text only, cooked locally (FR-021). Partner strings are rendered with `{{}}`. |
| G6 | Input validation server-side, length limits, strong params | PASS | PASS | JSON-schema-style contract validation in `Inbound::ParseDelivery`. Body size cap. Per-field length caps. |
| G7 | Settings in `config/settings.yml` and i18n, sentence case, translatable strings | PASS | PASS | Four settings from FR-044, plus a validator that requires `enable_category_group_moderation`. |
| G8 | Migrations follow `.skills/discourse-migration` | PASS | PASS | Plugin migrations only, with explicit short index names. No core table changes. |
| G9 | UI from ui-kit and FormKit, BEM CSS, no empty backing classes | PASS | PASS | See Project Structure. |
| G10 | Performance: no N+1, batch processing, `exists?` | PASS | PASS | Preloads in serializers, `find_each` for backfill and cleanup, `delete_all` for retention. |
| G11 | 204 / 200 / 201 response-code rules | PASS | PASS | Encoded in [contracts/local-http-api.md](./contracts/local-http-api.md). |
| G12 | Core comments never name plugin features | PASS | PASS | No core code changes are planned. |
| G13 | Knowledge is persisted for all developers | PASS | PASS | Decisions live in `research.md`. A plugin `README.md` covers operators. |

**Result: PASS**, with no violations to justify. Complexity Tracking lists the deliberate complexity that comes from the spec's security requirements.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── federation-protocol.md   # manifest, handshake, inbox, offered categories, signing
│   ├── delivery-events.md       # event envelope + per-event payload schemas
│   └── local-http-api.md        # admin / bridge-manager / user endpoints of this site
├── checklists/requirements.md   # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/discourse-community-links/
├── plugin.rb                          # enabled_site_setting, routes mount, event hooks, serializer additions, modifiers
├── README.md                          # operator notes (key rotation caveat, private-host approvals)
├── config/
│   ├── settings.yml                   # community_links_* (FR-044)
│   ├── routes.rb                      # engine routes (admin, bridge, user, federation)
│   └── locales/{client,server}.en.yml
├── db/migrate/                        # one migration per table (see data-model.md)
├── lib/discourse_community_links/
│   ├── engine.rb
│   ├── guardian_extension.rb          # can_manage_community_links?, can_manage_bridge?, can_link_account?
│   ├── protocol.rb                    # PROTOCOL_VERSION, header names, limits
│   ├── signer.rb                      # HMAC sign/verify (constant time, current+previous secret)
│   ├── secret_box.rb                  # MessageEncryptor wrapper for secrets at rest
│   ├── handshake_crypto.rb            # X25519 + HKDF derivation
│   ├── safe_fetcher.rb                # FinalDestination::HTTP downloader, per-hop checks, IP pinning
│   ├── partner_client.rb              # signed HTTPS calls to partner (inbox, categories, manifest)
│   ├── bridge_scope.rb                # "is this topic/category inside bridge tree" rules (FR-009/015/016)
│   ├── outbound_serializer.rb         # builds event payloads as a reader of the bridged category would see them (FR-014)
│   ├── raw_rewriter.rb                # upload:// → absolute (out); remote URL → local short URL (in)
│   ├── topic_extension.rb / user_extension.rb / post_alerter hooks
│   └── event_hooks.rb                 # DiscourseEvent subscriptions → Outbound::Enqueue
├── app/
│   ├── models/discourse_community_links/
│   │   ├── link.rb  bridge.rb  bridge_included_category.rb  mirrored_topic.rb  mirrored_post.rb
│   │   ├── remote_user.rb  account_link.rb  partner_mod_request.rb  delivery.rb
│   │   ├── private_host_approval.rb  topic_sequence.rb  mirrored_review.rb
│   ├── services/discourse_community_links/
│   │   ├── links/{invite,accept,confirm_handshake,remove,rotate_secret,refresh_manifest}.rb
│   │   ├── private_hosts/{approve,revoke}.rb
│   │   ├── bridges/{propose,accept,pause,resume,remove,include_category}.rb
│   │   ├── account_links/{start,confirm,revoke}.rb
│   │   ├── partner_mods/{approve,decline}.rb
│   │   ├── inbound/{receive,apply_delivery,resolve_author,apply_moderation}.rb
│   │   └── outbound/{enqueue,backfill}.rb
│   ├── controllers/discourse_community_links/
│   │   ├── admin/links_controller.rb  admin/private_hosts_controller.rb  admin/activity_controller.rb
│   │   ├── bridges_controller.rb  partner_mod_requests_controller.rb  account_links_controller.rb
│   │   └── federation/{manifest,handshake,inbox,categories}_controller.rb
│   ├── serializers/discourse_community_links/…
│   └── jobs/
│       ├── regular/discourse_community_links/{deliver_outbound,apply_inbound,import_uploads,backfill_bridge,send_link_removed}.rb
│       └── scheduled/discourse_community_links/{retry_outbound,refresh_manifests,cleanup_deliveries,expire_paused_outbox}.rb
├── admin/assets/javascripts/discourse/
│   ├── routes/admin-plugins/show/discourse-community-links-{links,activity}/…
│   ├── templates/admin-plugins/show/discourse-community-links-{links,activity}/…   # DPageSubheader, d-table, FormKit
│   └── components/{link-invite-form,link-accept-form,link-row,private-host-list,activity-table}.gjs
├── assets/
│   ├── javascripts/discourse/
│   │   ├── initializers/community-links.js        # via badge, end-of-sharing notice, user-card note
│   │   ├── connectors/category-custom-settings/community-links-bridges.gjs
│   │   ├── connectors/user-preferences-account/community-links-account-links.gjs
│   │   └── components/{bridge-propose-form,bridge-list,via-partner-badge,shared-until-notice,partner-mod-requests}.gjs
│   └── stylesheets/community-links.scss          # BEM: .community-links-*
├── spec/                                          # models, services, requests, jobs, lib, system (+ page objects), fabricators
└── test/javascripts/                              # component + acceptance tests
```

**Structure Decision**: This is a single bundled plugin, following the layout of the existing bundled plugins `plugins/discourse-solved` (engine, services, Guardian prepend) and `plugins/discourse-rss-polling` (admin `admin-plugins/show/*` routes with `use_new_show_route`). **No core files are modified.** Every integration goes through public plugin APIs: `DiscourseEvent`, `register_modifier`, `add_to_serializer`, `reloadable_patch` prepends on `Guardian` / `User` / `Topic`, reuse of the existing `ReviewableFlaggedPost` (no new reviewable type), and plugin outlets.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There are no constitution violations. The deliberate complexity below is recorded so that reviewers do not "simplify" it away.

| Complexity | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| X25519 handshake instead of deriving the secret from the code | FR-003 / security decision 6: anyone who saw the code must not be able to forge deliveries | Code-derived secret (PRD): leaks through the email or chat channel the code travels on |
| Own `SafeFetcher` redirect loop with IP pinning | FR-037 / FR-040: per-link private-host approval with checks on every hop; the global `allowed_internal_hosts` would open a host for the whole site and every feature | Adding hosts to `allowed_internal_hosts`: site-wide SSRF widening, not per link, and does not block metadata addresses. Core change to `SSRFDetector`: touches a shared security primitive for one plugin |
| Transactional outbox table + per-topic sequence numbers | FR-022 / FR-023 / FR-010: ordering, 7-day retry, pause-hold, and cancellation on unlink | Firing a Sidekiq job per event: loses ordering, cannot be cancelled or held reliably |
| Separate mapping tables (`mirrored_topics`, `mirrored_posts`, `remote_users`) instead of custom fields | FR-016 scope checks need indexed lookups and uniqueness (one bridge per topic) | Custom fields: no unique constraints, slow scoped lookups |

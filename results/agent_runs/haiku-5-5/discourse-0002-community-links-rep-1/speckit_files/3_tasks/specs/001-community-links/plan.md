# Implementation Plan: Community Links

**Branch**: `001-community-links` (spec directory; no git branch was created in this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

## Summary

Community Links lets two Discourse sites link (after a one-time invite and accept handshake) and then share selected categories ("bridges"). A bridged category's topics, posts, edits, status changes, moves and moderation actions are sent as signed deliveries to the partner site, which applies them to its own copy of the same conversation. Authors who are not local users appear as remote-author profiles; authors with a matching primary-email fingerprint are credited to their existing local account. Images and attachments are copied locally from announced file hosts.

Technical approach (details in [research.md](./research.md)):

- Ship as a **bundled, off-by-default plugin** `plugins/discourse-community-links`, gated by a `community_links_enabled` site setting (the `enabled_site_setting` pattern used by `plugins/discourse-solved`).
- Keep all sync state in plugin-owned tables. Core changes are limited to what the spec cannot avoid: a **per-link, scoped private-network allowance** in the SSRF detector (FR-038), and reuse of existing services for posts, moves, moderation groups, reviewables, uploads and the staff action log.
- Transport: HTTPS JSON deliveries authenticated with an HMAC-SHA256 over the delivery body, timestamp and delivery identifier, keyed by the link secret. Outbound work runs in Sidekiq jobs with a persisted `Delivery` row for retries, duplicate detection and the activity page.
- Inbound work is applied per topic in origin order (per-topic sequence numbers), and outbound events are suppressed while applying inbound changes to prevent echo loops.
- Cooked HTML is never accepted: the sender ships raw Markdown and each site renders with its own pipeline.

## Technical Context

**Language/Version**: Ruby on Rails (Discourse core version of this checkout) for the server; TypeScript for platform-level frontend code (`.ts`/`.gts`), JavaScript for business-logic frontend code, per `CLAUDE.md`.

**Primary Dependencies**: Discourse core services and models (`PostCreator`, `PostRevisor`, `PostDestroyer`, `StaffActionLogger`, `Reviewable`, `CategoryModerationGroup`, `Group`, `UploadCreator`, `FinalDestination`), Sidekiq via `Jobs::Base`, Discourse plugin API (`enabled_site_setting`, `register_reviewable_type`, `add_to_class`, `add_model_callback`, `register_category_update_param_with_callback`, `register_upload_in_use`/`register_upload_unused`), `DiscourseEvent` triggers, Glimmer/Ember with FormKit and ui-kit primitives (`d-*`).

**Storage**: PostgreSQL via plugin migrations in `plugins/discourse-community-links/db/migrate`. Link secrets are stored encrypted at rest (see research.md R-06).

**Testing**: RSpec via `bin/rspec plugins/discourse-community-links/spec` (request, model, service, job and lib specs, with a second in-process fake partner for protocol tests); QUnit via `bin/qunit plugins/discourse-community-links/test` for admin and category-settings UI.

**Target Platform**: Linux server running Discourse (bundled plugin, present in every install, inactive until enabled).

**Project Type**: Bundled Discourse plugin (web application feature with a server-to-server protocol and admin UI).

**Performance Goals**: 95% of new topics, replies and edits visible on the partner within 30 seconds while both sites are reachable (SC-001). Inbound planning load of 20 deliveries/second per site at the largest partner (spec Assumptions). Initial backfill of 30 topics per bridge completes within the delivery retry window.

**Constraints**:
- Off by default; nothing crosses while the plugin or the link is off (FR-048, edge cases).
- Outbound requests to partner-supplied URLs go through `FinalDestination::HTTP`; no weakened TLS modes; outbound retries 1 minute to 6 hours apart for up to 7 days (FR-043).
- File downloads: 30-second timeout, at most 3 redirects, 25 MB default limit, 100 MB ceiling (FR-034, Assumptions).
- Fingerprints and secrets are never logged or shown in the UI (Assumptions, FR-027).
- Remote-author profiles cannot log in and carry no deliverable email address (FR-025).
- Mirrored posts bypass local posting rules (FR-020) but must still pass Discourse content sanitisation on the receiving side (FR-022).

**Scale/Scope**: Up to 10 links per site by default (FR-003, configurable), up to 30 backfilled topics per bridge by default (configurable, 0 disables), 150 linked sites at 90 days after GA (SC-008). Categories only in v1; no PMs, chat, tags as a bridge unit, likes or solved status.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no project principles to gate against. The gates below come from the repository's `CLAUDE.md` and the spec.

| Gate | Source | Status | Notes |
|------|--------|--------|-------|
| JSON:API Kit changes only with owner approval | `CLAUDE.md`, `CODEOWNERS` (`/lib/json_api_kit/` owned by `@Flink`) | PASS | No Kit change is needed. Plugin endpoints use plain Rails controllers and the existing serializer style. |
| Plugin ships off by default and is toggled by a site setting | Spec FR-048 | PASS | `community_links_enabled` defaults to `false` and is admin-only. |
| Use `pnpm`/`bundle` helpers | `CLAUDE.md` Toolset | PASS | Tests run with `bin/rspec` and `bin/qunit`. |
| Outbound requests to user-supplied URLs use `FinalDestination::HTTP` | `CLAUDE.md` Security (TLS, SSRF) | PASS | All partner and file fetches go through `FinalDestination`. Each redirect hop is validated. |
| SSRF: validate every redirect hop | `CLAUDE.md` Security (SSRF) | PASS (with core change) | The per-link allowance (research R-02) must be applied at connect time and to every hop, not only at the first URL. |
| No weakened TLS | `CLAUDE.md` Security (TLS) | PASS | No `verify: false` anywhere. |
| Auth on state-changing requests | `CLAUDE.md` Security (CSRF, Guardian) | PASS with note | Inbound partner endpoints are machine-to-machine and are authenticated by HMAC over the body, not by session or CSRF token. Admin and bridge actions use Guardian and normal CSRF protection. |
| Services for business logic, controllers thin | `CLAUDE.md` Services | PASS | Handshake, bridge lifecycle, delivery application and fetch logic each live in `Service::Base` objects under `app/services`. |
| Site settings in `settings.yml` for plugins | `CLAUDE.md` Site Settings | PASS | All four settings are in `plugins/discourse-community-links/config/settings.yml`. |
| Migrations follow the migration skill | `CLAUDE.md` Migrations | PASS (planned) | To be followed in the implementation step. |
| Staff action logging for admin actions | Spec FR-051 | PASS | Uses `StaffActionLogger#log_custom`. |
| Comments only for "why", no plugin names in core comments | `CLAUDE.md` Comments | PASS (planned) | The core SSRF change must describe the mechanism, not "community links". |
| No empty backing classes for template-only components | `CLAUDE.md` JavaScript and UI | PASS (planned) | |
| Build UI from ui-kit primitives and FormKit | `CLAUDE.md` JavaScript and UI | PASS (planned) | Admin pages use `DPageHeader` and `d-table`; forms use FormKit. |
| Sentence-case, translatable strings | `CLAUDE.md` JavaScript and UI | PASS (planned) | |

**Gate result**: No gate fails. One core-level change (R-02) is required, which is not a JSON:API Kit change and so is not blocked by `CODEOWNERS`. It needs a security review.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output: decisions, rationale, alternatives
├── data-model.md                 # Phase 1 output: entities, fields, states, rules
├── quickstart.md                 # Phase 1 output: validation run guide
├── contracts/
│   ├── partner-protocol.md       # Server-to-server contract (handshake, deliveries, profile, notices)
│   └── admin-api.md              # Staff-facing JSON endpoints and their permissions
├── checklists/
│   └── requirements.md           # Spec quality checklist (existing)
└── tasks.md                      # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
plugins/discourse-community-links/
├── plugin.rb                     # enabled_site_setting, reviewable registration, event hooks, routes
├── about.json
├── config/
│   ├── settings.yml              # community_links_enabled, _max_links, _max_file_size_mb, _backfill_topic_count
│   └── routes.rb                 # partner protocol routes (HMAC) and staff routes
├── db/migrate/                   # tables listed in data-model.md
├── app/
│   ├── models/                   # CommunityLinks::Link, Bridge, MirroredTopic, MirroredPost,
│   │                             # RemoteAuthor, Delivery, PartnerProfile, EmailFingerprint, ReviewMirror
│   ├── services/community_links/ # Handshake::Invite, Handshake::Preview, Handshake::Accept,
│   │                             # Bridge::Propose, Bridge::Accept, Bridge::Pause, Bridge::Remove,
│   │                             # Link::Remove, Link::RotateSecret, Delivery::Apply, Delivery::Enqueue,
│   │                             # Author::Resolve, Media::Fetch, Moderation::SyncMembership
│   ├── controllers/
│   │   ├── community_links/      # partner-facing controllers (HMAC auth), no session
│   │   └── admin/community_links/# staff JSON endpoints
│   ├── jobs/regular/             # DeliverOutbound, ApplyInbound, FetchMedia, RefreshPartnerProfile (daily)
│   └── jobs/scheduled/           # PurgeDeliveries (30 days), ExpireQueuedChanges (7 days)
├── lib/community_links/
│   ├── signing.rb                # HMAC sign and verify with current and previous secret
│   ├── protocol_client.rb        # wraps FinalDestination::HTTP for partner calls
│   ├── fingerprint.rb            # SHA-256 of lowercased primary email
│   └── payload/                  # build and parse topic/post/status/move/moderation payloads
├── assets/javascripts/
│   ├── admin/                    # link list, link detail, activity page, bridge settings on category
│   └── lib/                      # load-* wrappers if a dependency must be exposed
├── spec/                         # RSpec: requests, models, services, jobs, lib, protocol fixtures
└── test/                         # QUnit: admin routes, category bridge panel, FormKit forms

lib/final_destination/ssrf_detector.rb     # core: per-call scoped allowance (research R-02)
lib/final_destination.rb                   # core: pass scoped allowance to connect-time check
spec/lib/final_destination/                # core specs for the scoped allowance
```

**Structure Decision**: A single bundled plugin. Everything that is specific to the feature stays in `plugins/discourse-community-links`. The only core files touched are the SSRF detector and the FinalDestination entry point, because the spec requires a reachability rule the core detector cannot express today (research R-02). No new top-level app directories, no Kit changes.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Core change to SSRF detector (scoped per-link allowance) | FR-038 requires that a link's own partner address and announced file hosts be reachable even on a private network, and nothing else. | Adding partner hosts to the global `allowed_internal_hosts` setting would open them to every outbound fetch on the site, and the current policy hook can only reject URLs, not allow private ones. |
| Placeholder email on remote-author users | The core `User` model requires a primary email, and FR-025 forbids a deliverable address. | Making email optional is a core model change affecting signup, login and every email path. The existing `missing-primary-email.invalid` pattern gives a non-deliverable address with no core change. |
| Plugin tables that duplicate some core concepts (remote-author mapping, mirror mapping, email fingerprints) | The spec's identity and sync rules need stable origin identifiers and per-link mappings that no core table holds. | Storing origin identifiers in custom fields would make ordering and lookups by origin identifier slow and unindexable. |

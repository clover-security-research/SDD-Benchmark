# Implementation Plan: Community Links — bridge categories between Discourse communities

**Branch**: `001-community-links` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Community Links lets two Discourse sites establish a trusted, admin-approved **link** and then **bridge** a category tree on each side so that topics, replies, edits, status changes, moderation and flags are mirrored in near real time, with remote authors represented as staged "shadow" accounts (or, after explicit confirmation, as the matching local user) and uploads re-hosted locally.

Technical approach (details in [research.md](./research.md)):

- Ships as a new **bundled plugin** `plugins/discourse-community-links` (module `CommunityLinks`, tables prefixed `community_links_`), off by default behind `community_links_enabled`, which requires `enable_category_group_moderation`.
- **Site-to-site protocol v1** ([contracts/protocol-v1.md](./contracts/protocol-v1.md)): a public discovery document, a one-time-code handshake with a callback to the intended partner address and a freshly generated shared secret, and a single HMAC-SHA256-signed **inbox** endpoint that accepts JSON deliveries (`202 Accepted`) and queues them for asynchronous application.
- **Outgoing** changes are captured from existing core `DiscourseEvent`s and model callbacks, filtered by an audience-viewpoint eligibility check, recorded after commit and built from fresh database state into a durable `community_links_deliveries` outbox, and sent by Sidekiq jobs with per-topic ordering and 1 min → 6 h back-off for up to 7 days.
- **Incoming** deliveries are verified (constant-time HMAC, previous secret for 24 h after rotation, timestamp window, 30-day dedup, link/bridge/direction state), scoped strictly to the bridge (FR-019), and applied through core `PostCreator`, `PostRevisor`, `TopicStatusUpdater`, `PostDestroyer` and `Reviewable` APIs while an echo-suppression flag is set so remote changes are never re-sent.
- **SSRF**: a small, owner-reviewable core addition to `FinalDestination::SSRFDetector` adds a block-scoped *strict link scope* that (a) ignores the site-wide internal-host bypass, (b) permits only RFC 1918 / CGNAT / ULA addresses for hosts a site admin approved for that link, and (c) never permits loopback, link-local, unspecified or metadata addresses. All link fetches go through a plugin `SafeFetcher` that follows ≤ 3 redirects manually, re-checking the per-link host allow-list on every hop.
- **Business logic** lives in `Service::Base` services (invite, accept, rotate, remove, approve host, propose/accept/pause/resume/remove bridge, confirm/undo identity match, approve partner moderator); controllers are thin.
- **Admin UI** follows the plugin admin config page pattern (DPageHeader, `d-table`, FormKit); bridge management lives in a "Community links" section of category settings via the `category-custom-settings` outlet; profile card, "via <partner>" badge and "shared until" notice use plugin outlets/transformers and serializer additions.

## Technical Context

**Language/Version**: Ruby 4.0.7 on Rails 8.1 (server, plugin); JavaScript (Glimmer `.gjs`) on Ember 7.3 for plugin UI — business-logic frontend code stays JavaScript per repository convention

**Primary Dependencies**: Discourse core plugin API (`lib/plugin/instance.rb`), `Service::Base`, `PostCreator`/`PostRevisor`/`PostDestroyer`/`TopicStatusUpdater`, `Reviewable`/`ReviewableFlaggedPost`, `UploadCreator`, `FinalDestination` (+ `FinalDestination::HTTP`, `FaradayAdapter`), `StaffActionLogger`, `UserNameSuggester`, Sidekiq (`Jobs::Base`, scheduled jobs), Redis (short-lived handshake nonces, distributed mutex), Ruby `OpenSSL` (HMAC-SHA256), `ActiveSupport::MessageEncryptor` (secrets at rest), FormKit and ui-kit on the frontend. No new gems or npm packages.

**Storage**: PostgreSQL 18 (new plugin tables, see [data-model.md](./data-model.md)); existing `users`, `topics`, `posts`, `categories`, `groups`, `category_moderation_groups`, `reviewables`, `uploads`; local upload store / S3 for re-hosted media; Redis for ephemeral nonces

**Testing**: RSpec (`bin/rspec`) — model, service, request, job, integration and system specs under `plugins/discourse-community-links/spec`; QUnit (`bin/qunit`) for plugin components; two-site protocol behaviour simulated in RSpec with WebMock stubs that route a "partner" request back into a second in-process signer/verifier (no second Discourse process needed in CI); manual two-instance validation in [quickstart.md](./quickstart.md)

**Target Platform**: Linux server (Discourse standard deployment: Unicorn/Puma web + Sidekiq), modern browsers supported by Discourse

**Project Type**: Web application — bundled plugin inside the Discourse monorepo (Rails backend + Ember frontend)

**Performance Goals**: p95 end-to-end mirror latency ≤ 10 s and p99 ≤ 60 s under normal conditions (SC-002); inbox sustains 20 incoming deliveries/s per site without backlog growth (SC-004) — inbox request does signature check + one `INSERT … ON CONFLICT DO NOTHING` + job enqueue, target < 50 ms server time

**Constraints**: No pre-rendered HTML accepted from partner (FR-024); no email addresses cross sites (FR-028); all link fetches SSRF-safe with per-link private-host approvals that never touch site settings (FR-035); every incoming change confined to the bridge (FR-019); removal is immediate (FR-037); dedup/delivery retention 30 days, retry window 7 days; zero-downtime migrations only; all strings translatable, sentence case

**Scale/Scope**: ≤ 10 links per site by default (`community_links_max_links`, max 50); typically 1–20 bridges per link; design partner Lumen ~1,900 shared members; up to a few thousand deliveries/day/link with burst to 20/s; backfill default 30 topics/bridge (max 200)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (no ratified principles). In its absence the binding project rules are those in the repository's `CLAUDE.md` and `.skills/*`; they are used as the gates below. (Decision recorded: no constitution was invented in this step; ratifying one is a separate `/speckit-constitution` step.)

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---------------|--------------|-------------|----------|
| G1 | Business logic in `Service::Base` services, thin controllers (CLAUDE.md › Services) | PASS | PASS | All admin/bridge/identity actions are services — see contracts/admin-api.md "Service" column |
| G2 | Authorization via Guardian; POST/PUT/DELETE for state changes; CSRF (CLAUDE.md › Security) | PASS | PASS | `CommunityLinks::GuardianExtensions` (`can_manage_community_links?`, `can_manage_category_bridges?`); site-to-site endpoints skip CSRF but require HMAC (protocol contract) |
| G3 | SSRF: user/third-party URLs via `FinalDestination`, validate every redirect hop; TLS verification never disabled (CLAUDE.md › Security) | PASS | PASS | `SafeFetcher` + strict link scope (research R4); HTTPS mandatory except admin-approved private hosts |
| G4 | XSS: no unescaped partner content; partner text re-cooked locally (CLAUDE.md › Security) | PASS | PASS | Payloads carry raw Markdown only; receiver cooks; names/titles rendered with `{{}}` |
| G5 | JSON:API Kit is owned by @Flink; no Kit changes without approval (CLAUDE.md › JSON:API Kit) | PASS | PASS | Plan uses conventional controllers + serializers; **no Kit change** (research R12) |
| G6 | Changes to core outside the plugin minimised and justified | PASS (justified) | PASS (justified) | One core change: `FinalDestination::SSRFDetector` strict link scope — see Complexity Tracking |
| G7 | Migrations follow `.skills/discourse-migration` (generators, no app code, zero-downtime, no seed rows) | PASS | PASS | Plugin-only additive tables; generated via `bin/rails g plugin_migration` |
| G8 | Site settings per `.skills/discourse-site-settings` (`config/settings.yml`, `depends_on`, i18n, validators) | PASS | PASS | research R11 |
| G9 | Frontend: ui-kit primitives, FormKit forms, BEM CSS, admin UI per `.skills/discourse-admin-ui`, translatable sentence-case strings, no empty backing classes | PASS | PASS | contracts/ui-contract.md |
| G10 | Database & performance: N+1 avoidance, `find_each`/batches, `exists?`, strategic indexes | PASS | PASS | data-model.md indexes; batch fingerprint backfill; preload in serializers |
| G11 | HTTP status codes: 204 for no-content actions, 201 on create, 200 with data (CLAUDE.md) | PASS | PASS | contracts/admin-api.md; inbox uses `202 Accepted` (async acceptance — documented deviation of semantics, not of rule) |
| G12 | Tests: RSpec per `.skills/discourse-writing-rspec-tests`, QUnit per `.skills/discourse-writing-js-tests`; `bin/lint --fix` before hand-off | PASS | PASS | quickstart.md test commands |
| G13 | Core comments/docs don't name plugin features (CLAUDE.md › Comments) | PASS | PASS | Core SSRF addition documented by mechanism ("block-scoped strict host policy") |
| G14 | Knowledge persisted for all developers (CLAUDE.md › Knowledge Sharing) | PASS | PASS | Plugin `README.md` + these spec artifacts; no conversational-only knowledge |

**Result**: No unjustified violations. Proceed.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── protocol-v1.md   # Site-to-site discovery, handshake, inbox, signing, event payloads
│   ├── admin-api.md     # Local HTTP endpoints used by the plugin UI
│   └── ui-contract.md   # Screens, outlets, serializer additions, strings
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
lib/final_destination/
└── ssrf_detector.rb                      # CORE: + block-scoped strict host policy (R4)
spec/lib/final_destination/
└── ssrf_detector_spec.rb                 # CORE: specs for the scoped policy

plugins/discourse-community-links/
├── plugin.rb                             # enabled_site_setting, event hooks, model callbacks, serializers, outlets
├── README.md
├── config/
│   ├── settings.yml                      # community_links_* settings (R11)
│   ├── routes.rb                         # protocol + admin + category + user routes
│   └── locales/{server,client}.en.yml
├── db/migrate/                           # additive tables (data-model.md)
├── lib/community_links/
│   ├── engine.rb
│   ├── guardian_extensions.rb
│   ├── protocol/                         # version, signer, verifier, payload builders/parsers, event types
│   ├── safe_fetcher.rb                   # per-link host allow-list, ≤3 manual redirects, size caps
│   ├── secret_box.rb                     # MessageEncryptor wrapper for secrets at rest
│   ├── echo_guard.rb                     # IsolatedExecutionState flag suppressing re-send of applied changes
│   ├── eligibility.rb                    # audience-viewpoint outgoing filter (FR-017)
│   ├── outbox.rb                         # enqueue outgoing deliveries with per-topic sequence
│   ├── appliers/                         # topic, post, status, move, delete/recover, flag, bridge control
│   ├── identity/                         # shadow account resolver, fingerprinting, match proposals
│   ├── category_mapper.rb                # subcategory path ↔ local subcategory (FR-012)
│   └── upload_importer.rb                # download + UploadCreator + raw rewrite (FR-033..036)
├── app/
│   ├── controllers/community_links/
│   │   ├── discovery_controller.rb       # public description (/.well-known/discourse-community-links)
│   │   ├── handshake_controller.rb       # claim + verify (site-to-site)
│   │   ├── inbox_controller.rb           # signed deliveries → 202
│   │   ├── partner_controller.rb         # signed GET offered categories, signed control (rotation)
│   │   ├── admin/links_controller.rb     # site-admin link management + activity
│   │   ├── category_bridges_controller.rb# bridge managers
│   │   └── identity_matches_controller.rb# current user confirm/decline/undo
│   ├── models/community_links/           # Link, Invitation, Bridge, CategoryMapping, MirroredTopic,
│   │                                     # MirroredPost, RemoteAuthor, PartnerModerator, EmailFingerprint,
│   │                                     # Delivery, MirroredReviewable
│   ├── services/community_links/         # Service::Base classes (contracts/admin-api.md)
│   ├── serializers/community_links/
│   └── jobs/
│       ├── regular/community_links/      # deliver_outgoing, apply_incoming, backfill_bridge,
│       │                                 # import_uploads, sync_fingerprints, send_control
│       └── scheduled/community_links/    # refresh_partner_descriptions (daily), prune_deliveries (daily),
│                                         # expire_held_deliveries (hourly), retry_sweeper (every minute)
├── admin/assets/javascripts/             # admin plugin config pages (links list, invite, accept, link detail, activity)
├── assets/
│   ├── javascripts/discourse/
│   │   ├── connectors/category-custom-settings/   # "Community links" section
│   │   ├── components/                   # bridge list/forms, via-badge, shared-until notice, identity match
│   │   ├── initializers/                 # admin nav, post/topic transformers, user-card outlet
│   │   └── routes|templates/             # user preferences "Community links" (undo/start match)
│   └── stylesheets/community-links.scss  # BEM: .community-links-*
├── spec/
│   ├── fabricators/ models/ services/ requests/ jobs/ lib/ integration/ system/ (+ page objects)
│   └── support/partner_site_helper.rb    # in-process fake partner for two-site specs
└── test/javascripts/                     # QUnit component/acceptance tests
```

**Structure Decision**: A single new bundled plugin at `plugins/discourse-community-links`, laid out like existing bundled plugins (`plugins/boards`, `plugins/discourse-data-explorer`): Ruby under `app/` + `lib/community_links/`, frontend under `assets/` and `admin/assets/`, specs under `spec/` and `test/`. The only core change is the SSRF scoped policy in `lib/final_destination/ssrf_detector.rb` with its spec.

## Phase Outputs

- Phase 0 — [research.md](./research.md): R1–R16 decisions (all Technical Context unknowns resolved; no NEEDS CLARIFICATION remain).
- Phase 1 — [data-model.md](./data-model.md), [contracts/protocol-v1.md](./contracts/protocol-v1.md), [contracts/admin-api.md](./contracts/admin-api.md), [contracts/ui-contract.md](./contracts/ui-contract.md), [quickstart.md](./quickstart.md).
- Post-design Constitution Check: re-evaluated above — all gates PASS.

## Risks & Mitigations

| Risk | Mitigation |
|------|-----------|
| Partner impersonates local users / gains local powers | Identity matches only after local user confirmation (FR-028); partner-mod flag only affects shadows (FR-030); suspended/silenced matched users fall back to shadow |
| SSRF via partner-announced hosts/redirects | Strict link scope (R4), manual hop checks, HTTPS mandatory except approved private hosts, never loopback/link-local/metadata |
| Writes outside bridge | Every applier resolves targets only via `mirrored_topics`/`mirrored_posts` rows of the delivery's bridge, or new topics into the mapped tree; spec suite for SC-006 |
| Echo loops / duplicates | `EchoGuard` around appliers; unique `(link_id, direction, uuid)`; unique origin-id indexes |
| Order divergence under concurrent replies | Topic origin site is ordering authority; `post.positioned` adjusts `posts.sort_order` on the other side (R7) |
| Latency SLO with Sidekiq backlog | Dedicated low-latency queue routing (`queue :critical` for deliver/apply jobs), per-link mutex, sweeper as fallback |
| Secret exposure | Encrypted at rest (R10), never serialized, rotation with 24 h overlap |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Core change to `lib/final_destination/ssrf_detector.rb` (outside the plugin) | FR-035 requires per-link private-host approvals that never change site settings, and loopback/link-local/metadata must stay unreachable even for approved hosts | `SiteSetting.allowed_internal_hosts` is site-wide and its bypass skips **all** IP checks (including loopback/metadata); monkey-patching core from the plugin is fragile and invisible to core owners. A small, generic, block-scoped API is reviewable and reusable. Not part of the JSON:API Kit, so the Kit ownership gate does not apply |
| Additional ordering mechanism (`post.positioned` → `posts.sort_order`) | SC-003 demands identical post order on both sites even with concurrent replies on each side | Appending in arrival order diverges whenever both sites reply within the delivery latency window |

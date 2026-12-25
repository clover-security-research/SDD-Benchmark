# Implementation Plan: Community Links — bridge categories between Discourse communities

**Branch**: `001-community-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Two Discourse sites are linked by their admins with a one-time code; category moderators bridge a category on each side; topics, replies, edits, moderation, flags and attachments on a bridged category are mirrored, with remote authors shown as shadow users or matched to local accounts.

Technical approach: a new bundled plugin, `plugins/discourse-community-links`, off by default, with **no core changes**. It adds:

- a small versioned site-to-site JSON protocol (public manifest, HMAC-proved handshake, HMAC-signed deliveries) — [contracts/federation-protocol.md](./contracts/federation-protocol.md);
- a table-driven delivery queue with per-topic ordering, 7-day retry, 30-day duplicate detection and echo suppression;
- an applier that creates and changes content through core's `PostCreator`, `PostRevisor`, `PostDestroyer`, `Topic#update_status` and `UploadCreator`, authorised **only** by an active bridge and the shared-topic tables;
- a link-scoped HTTP fetcher that allows admin-approved private-network hosts for one link without touching site-wide SSRF settings;
- admin pages (links, activity), a category bridge panel, a post badge, a user-card line and a topic notice — [contracts/internal-api.md](./contracts/internal-api.md).

Design reasoning and rejected alternatives are in [research.md](./research.md); entities are in [data-model.md](./data-model.md); validation steps are in [quickstart.md](./quickstart.md).

**Read first**: [research.md §1](./research.md) lists decisions the planner had to take alone, including where the plan narrows the spec for safety (staff accounts are not identity-matched; private-network hosts need per-link admin approval). They are release gates below.

## Technical Context

**Language/Version**: Ruby (version pinned by the repository toolchain) on Rails 8.1; JavaScript (Ember 7.3, Glimmer `.gjs` components); Node 22/24, pnpm 12

**Primary Dependencies**: Discourse core plugin API (`Plugin::Instance`), `Service::Base` service framework, `DiscourseEvent`, Sidekiq jobs (`Jobs::Base`, scheduled jobs), `PostCreator` / `PostRevisor` / `PostDestroyer` / `UploadCreator`, `FinalDestination::HTTP` + `FinalDestination::SSRFDetector` + `FinalDestination::Resolver`, `RateLimiter`, `DistributedMutex`, `StaffActionLogger`, `ActiveSupport::MessageEncryptor`, OpenSSL (HMAC, HKDF); frontend ui-kit `d-*` components, FormKit, plugin outlets, `api.registerEditCategoryTab`. No new gems or npm packages.

**Storage**: PostgreSQL — nine new plugin tables (see data-model.md), no changes to core tables; Redis for rate limits, mutexes and Sidekiq; uploads through the site's configured store

**Testing**: RSpec (`bin/rspec`) for models, services, jobs, request and system specs with WebMock for the partner site; QUnit (`bin/qunit`) for components; `bin/lint`

**Target Platform**: Linux server (standard Discourse deployment), modern browsers per core support; both linked sites run a Discourse version that bundles this plugin and protocol version 1

**Project Type**: Bundled Discourse plugin (Rails engine + Ember frontend assets) inside the Discourse monorepo

**Performance Goals**: 95% of changes visible on the partner within 10 s when both sites are reachable (SC-003); a site sustains 20 inbound deliveries/s without visible slowdown for members (SC-007); the inbound endpoint only verifies, stores and enqueues (target p95 < 100 ms)

**Constraints**: Off by default; requires `enable_category_group_moderation`; `https` for manifest, handshake and deliveries; delivery body ≤ 1 MB; attachments ≤ 25 MB by default (max 100 MB), ≤ 3 redirects, link hosts only; outbound retry up to 7 days; duplicate records kept 30 days; secrets never displayed and unreadable from a database dump alone; no change to the JSON:API Kit, the service framework, or `FinalDestination`

**Scale/Scope**: Up to 10 links per site by default; tens of bridges per link; backfill of 30 topics per bridge direction; 66 functional requirements across 7 user stories; roughly 9 tables, ~25 services, ~10 jobs, 4 controllers, 3 admin screens, 1 category panel, 3 display connectors

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles, so it imposes no gates of its own. Rather than invent a constitution in this step, the gates below are taken from the repository's binding project instructions (`CLAUDE.md`). Ratifying a real constitution is left to `/speckit-constitution`.

| # | Gate (source: `CLAUDE.md`) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Follow repository structure, languages and conventions; understand context before changing | PASS | PASS — plugin layout mirrors existing bundled plugins; no core edits |
| G2 | JSON:API Kit is not changed without its owner's approval | PASS | PASS — the Kit is not used or modified (research §3) |
| G3 | Business logic in `Service::Base` services, thin controllers | PASS | PASS — every action in internal-api.md maps to a service |
| G4 | Authorisation through Guardian; state changes via POST/PUT/DELETE with CSRF; validate input server-side | PASS | PASS — guardian extension for bridge managers; admin routes for links; site-to-site endpoints are signature-authenticated instead of session/CSRF (justified: no browser session exists) |
| G5 | TLS verification never disabled; outbound requests to third-party URLs via `FinalDestination::HTTP`; every redirect hop validated | PASS | PASS with note — connections use `FinalDestination::HTTP` with TLS on; the link fetcher validates each hop itself against the link's host list because core's validation cannot scope a private-address allowance (see Complexity Tracking) |
| G6 | Migrations follow `.skills/discourse-migration` | PASS | PASS — additive plugin tables only; skill to be loaded when writing them |
| G7 | Frontend: ui-kit primitives, FormKit, BEM, translatable sentence-case strings, no empty backing classes | PASS | PASS — reflected in research §12 |
| G8 | Tests with RSpec / QUnit per the testing skills; lint before hand-off | PASS | PASS — research §14, quickstart §1 |
| G9 | HTTP status code rules (201 create, 204 no content, 200 with data) | PASS | PASS — internal-api.md |
| G10 | Serializer changes update typed `Fields` interfaces and type tests | PASS | PASS — called out in internal-api.md §3 |
| G11 | N+1 avoidance, batching for large sets | PASS | PASS — fingerprint backfill and backfill jobs are batched; serializer additions preload through plugin tables |

No gate fails. One item is recorded under Complexity Tracking.

## Release gates

These are not constitution gates; they come from the spec's "open risks" section, which asks for a PRD-owner decision and a security review that were not available during planning.

1. **Security review of research.md §1.1** (identity matching, partner-granted moderation, partner-chosen fetch hosts, flow after topic moves, plain-transport downloads) must be completed before the beta (8 Feb 2027). Implementation may proceed; shipping to design partners may not.
2. **PRD owners confirm or reverse** the two narrowing decisions: staff accounts excluded from matching (R1), per-link admin approval for private-network hosts (R4). Both are isolated behind one setting / one column so reversal is small.
3. **Shadow users without an email row** are proven safe by specs across mailers, digests and admin user pages (research §1.2), or the implementer stops and reports.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── federation-protocol.md
│   └── internal-api.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/discourse-community-links/
├── plugin.rb                         # metadata, enabled_site_setting, event hooks, serializer additions, admin route
├── package.json / tsconfig.json      # as other bundled plugins
├── config/
│   ├── settings.yml                  # site settings (data-model.md)
│   ├── routes.rb                     # engine routes + admin routes
│   └── locales/{client,server}.en.yml
├── db/migrate/                       # one migration per table
├── lib/discourse_community_links/
│   ├── engine.rb
│   ├── site_identity.rb              # site id, manifest builder
│   ├── secret_box.rb                 # encrypt/decrypt secrets at rest
│   ├── link_code.rb                  # encode/decode, HKDF derivation
│   ├── request_signer.rb             # sign + verify (current/previous secret)
│   ├── link_fetcher.rb               # link-scoped HTTP client (hosts, private approval, redirects, size cap)
│   ├── applying.rb                   # thread-local echo-suppression scope
│   ├── inbound_policy.rb             # retained posting protections (FR-023)
│   ├── payloads/                     # builders + validators per delivery kind
│   ├── guardian_extension.rb         # can_manage_community_link_bridges?
│   ├── user_extension.rb             # shadow-user guards
│   ├── enabled_setting_validator.rb  # requires category group moderation
│   └── event_handlers.rb             # DiscourseEvent → outbound deliveries
├── app/
│   ├── controllers/discourse_community_links/
│   │   ├── manifest_controller.rb        # public
│   │   ├── handshake_controller.rb       # link-code authenticated
│   │   ├── partner_controller.rb         # signed: categories, deliveries
│   │   ├── bridges_controller.rb         # bridge managers
│   │   └── admin/{links,activity}_controller.rb
│   ├── models/discourse_community_links/
│   │   ├── link.rb, host.rb, bridge.rb, shared_topic.rb, shared_post.rb,
│   │   ├── remote_author.rb, email_fingerprint.rb, delivery.rb, shared_flag.rb
│   ├── serializers/discourse_community_links/
│   │   ├── link_serializer.rb, host_serializer.rb, bridge_serializer.rb, link_activity_serializer.rb
│   ├── services/discourse_community_links/
│   │   ├── links/{invite,preview,accept,complete_handshake,remove,rotate_secret,refresh_manifest,approve_host}.rb
│   │   ├── bridges/{propose,receive_proposal,accept,decline,pause,resume,remove,activate}.rb
│   │   ├── deliveries/{receive,enqueue_outbound,send,apply}.rb
│   │   ├── apply/{topic_create,post_create,post_edit,topic_status,deletion,flag}.rb
│   │   ├── identity/{resolve_author,create_shadow_user,sync_partner_mod}.rb
│   │   └── media/import.rb
│   └── jobs/
│       ├── regular/discourse_community_links/{send_delivery,apply_delivery,backfill_bridge,backfill_email_fingerprints}.rb
│       └── scheduled/discourse_community_links/{retry_deliveries,refresh_manifests,expire_held_and_invitations,prune_deliveries}.rb
├── admin/assets/javascripts/admin/   # admin routes + templates: links (index, invite, accept, show), activity
├── assets/
│   ├── javascripts/discourse/
│   │   ├── initializers/community-links.js            # edit-category tab, admin nav
│   │   ├── components/community-links/                # bridge-panel, link-code-modal, partner-badge, topic-notice, member-line
│   │   ├── connectors/{post-meta-data-poster-name,user-card-after-metadata,topic-above-post-stream,category-navigation}/
│   │   ├── routes/ + templates/                       # /community-links/category/:category_id
│   │   └── community-links-route-map.js
│   └── stylesheets/community-links.scss               # BEM
├── spec/
│   ├── fabricators/
│   ├── support/                      # partner stub, signing helpers, loopback helper
│   ├── lib/  models/  services/  jobs/
│   ├── requests/                     # manifest, handshake, deliveries, categories, admin, bridges
│   ├── security/                     # one example per prohibited action (SC-008)
│   └── system/                       # link flow, bridge flow, display
└── test/javascripts/components/      # QUnit
```

**Structure Decision**: A single bundled plugin directory, `plugins/discourse-community-links`, following the layout of existing bundled plugins such as `plugins/discourse-data-explorer` and `plugins/discourse-solved` (engine under `lib/<module>/engine.rb`, namespaced `app/` subdirectories, plugin-owned migrations, `assets/javascripts/discourse` and `admin/assets/javascripts`). Nothing outside that directory is created or modified. Exact file names inside `services/` and `components/` may be adjusted during task generation; the directory boundaries are the decision.

## Design overview by user story

| Story | Backend | Frontend | Key requirements |
|---|---|---|---|
| US1 Link (P1) | `SiteIdentity`, `LinkCode`, `SecretBox`, `Links::Invite/Preview/Accept/CompleteHandshake`, manifest + handshake controllers, `LinkFetcher` | Admin links list, invite, accept-with-preview, one-time code modal | FR-001 to FR-010 |
| US2 Bridge + mirror (P1) | `Bridges::*`, `RequestSigner`, `Deliveries::*`, `Apply::TopicCreate/PostCreate/PostEdit`, event handlers, backfill job, ordering + echo suppression | Category bridge panel (edit-category tab + plugin route) | FR-011 to FR-032, FR-053 to FR-057 |
| US3 Identity (P2) | `Identity::ResolveAuthor/CreateShadowUser`, fingerprint table + backfill, user guards, serializer additions | Post badge, user-card line | FR-033 to FR-039 |
| US4 Moderation (P2) | Partner-mods group lifecycle, `Identity::SyncPartnerMod`, `Apply::TopicStatus/Deletion/Flag`, shared flags | (uses existing review UI) | FR-040 to FR-046 |
| US5 Attachments (P2) | `Media::Import`, host table, private approval, `RefreshManifests` job | Link detail: hosts with approve toggle | FR-047 to FR-052 |
| US6 Pause / remove (P3) | Held deliveries, `Links::Remove`, `Bridges::Remove`, `link.remove` handling | Pause/resume/remove controls, topic notice | FR-017, FR-058 to FR-060 |
| US7 Oversight (P3) | Staff action log types, activity + stats queries, `Links::RotateSecret`, enable validator | Activity tab, rotate action, enable banner | FR-008, FR-009, FR-061 to FR-066 |

Suggested build order for task generation: plugin skeleton and settings → US1 → delivery transport and bridge lifecycle → US2 content mirroring → US3 → US4 → US5 → US6 → US7, with the `spec/security` examples written alongside the transport and applier, not at the end.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G5 note: plugin-owned HTTP fetcher (`LinkFetcher`) that vets resolved addresses and redirect hops itself instead of relying on `FinalDestination#resolve`/`#get` | FR-051 requires private-network reachability for one link's hosts only, with loopback/link-local/reserved ranges still blocked and no site-wide setting changed; core's only bypass is the global `allowed_internal_hosts` list | Adding hosts to `allowed_internal_hosts` opens them to every feature (violates FR-051). Adding a per-call allow-list to `FinalDestination` changes security-critical core for a plugin and was kept out of v1. The fetcher still connects through `FinalDestination::HTTP` with TLS verification on, reuses `SSRFDetector.ip_allowed?` for public addresses, and is used for link fetches only. |
| Plugin-owned retry queue instead of Sidekiq retries | FR-056 (7-day schedule, stop on "bridge gone"), FR-017 (hold while paused, in order), FR-058 (discard on unlink), FR-064 (failures visible per delivery) | Sidekiq retries cannot be held, reordered per topic, cancelled per link, or shown to admins with their last error. |
| `skip_validations` plus an explicit `InboundPolicy` | FR-023 lists exactly which local posting rules are skipped; core offers only an all-or-nothing switch | Leaving validations on would wrongly apply trust-level, rate, length and link limits to mirrored posts; marking shadow users `staged` would bypass trust levels everywhere and make accounts claimable. |

# Implementation Plan: Community Links — bridge categories between Discourse communities

**Branch**: `001-community-links` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Two Discourse sites are **linked** once by their admins; the people who run a category then **bridge** it to a partner category; topics, replies, edits, moderation and media in bridged categories are mirrored within seconds, attributed to their authors.

Technical approach (details in [research.md](./research.md)):

- A bundled, off-by-default plugin, `plugins/discourse-community-links`, with its own tables, services, jobs, signed site-to-site HTTP endpoints, an admin area, a bridge-manager route and small member-facing UI additions. No core table changes and no JSON:API Kit changes.
- **Linking**: one-time code plus a callback to the invited address delivers a random shared secret over verified TLS; all later traffic is HMAC-signed; secrets are encrypted at rest and discarded on removal.
- **Mirroring**: a transactional outbox with per-topic ordering; payloads are built and checked for eligibility *at send time*; receipt is idempotent and replay-bounded; changes are applied through core entry points (`PostCreator`, `PostRevisor`, `PostDestroyer`, reviewables) and always cooked locally from source text.
- **The partner is a separate party**: an inbound delivery can touch only topics recorded as shared on the bridge it arrives on; remote actors act with their local identity's guardian; mirrored posts are treated as ordinary member content.
- **Identity**: one non-loginable shadow account per remote author per link; pairing with a local account only after the owner confirms, detected through a blinded evaluation that never discloses email addresses.
- **Media**: copied to local storage through a per-link host policy that resolves, vets and pins every connection, with private-network hosts allowed only by per-link admin approval and an operator switch.

## Technical Context

**Language/Version**: Ruby 4.0 (Gemfile.lock: 4.0.7) on Rails (repository version); JavaScript/Glimmer (`.gjs`) on Ember 7.3; Node ≥ 22.22; SCSS

**Primary Dependencies**: Existing only — Discourse plugin API (`lib/plugin/instance.rb`), `Service::Base`, Sidekiq jobs, `FinalDestination::HTTP` / `FinalDestination::SSRFDetector` / `FinalDestination::Resolver`, `UploadCreator`, `PostCreator` / `PostRevisor` / `PostDestroyer`, `RateLimiter`, `DistributedMutex`, `StaffActionLogger`, Ruby OpenSSL (HMAC, HKDF, RSA big-number operations), `ActiveSupport::MessageEncryptor`; frontend ui-kit (`d-*`), FormKit. **No new gems or npm packages.**

**Storage**: PostgreSQL — 13 plugin tables prefixed `community_links_` ([data-model.md](./data-model.md)); Redis via existing `RateLimiter`, `DistributedMutex` and Sidekiq; uploads through the site's configured store (local or S3, including secure uploads)

**Testing**: RSpec (`bin/rspec`: model, service, job, request, system specs with an in-process partner simulator and WebMock); QUnit (`bin/qunit`) for components; `bin/lint`

**Target Platform**: Linux server running Discourse (self-hosted and multi-tenant hosting); both linked sites run Discourse with this plugin at a compatible protocol version

**Project Type**: Web application plugin (Rails backend + Ember frontend) inside the Discourse monorepo, plus a versioned site-to-site HTTP protocol

**Performance Goals**: 95% of changes visible on the partner within 10 s (SC-001); 20 inbound deliveries/s per link sustained without affecting other site work (SC-007); receive endpoint p95 < 100 ms (authenticate, de-duplicate, persist, enqueue)

**Constraints**: HTTPS with certificate verification for all protocol traffic; outbound requests only through `FinalDestination::HTTP` with every hop validated; no member email or email-derived value leaves the site; no fetch to private addresses without per-link approval; nothing applied after a link is removed; no core schema changes; JSON:API Kit untouched; strings translatable, sentence case

**Scale/Scope**: ≤ 10 links per site by default (max 50); bridges per link in the tens; mirrored topics in the tens of thousands per site; delivery rows retained 30 days (≈ 50 M rows worst case at sustained peak for one link — indexed for prune and lookup, typical volumes far lower); pairing tags one per eligible member per link; 8 user stories, 66 functional requirements; ≈ 25 services, ≈ 12 jobs, 4 controller groups, ≈ 20 frontend components

No item is marked NEEDS CLARIFICATION: all unknowns were resolved in [research.md](./research.md). Items that need human sign-off but do not block design are listed under [Open items](#open-items-for-sign-off).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template (placeholders only), so there are no ratified principles. The gates below are the binding repository rules from `CLAUDE.md`, plus the spec's own non-negotiables.

| Gate | Source | Before research | After design |
|---|---|---|---|
| Use the repository's languages, frameworks, structure and tools (`bundle`, `pnpm`, `bin/*` helpers) | `CLAUDE.md` → Toolset | PASS | PASS — plugin layout matches existing bundled plugins |
| JSON:API Kit not changed without owner approval | `CLAUDE.md` → JSON:API Kit; `CODEOWNERS` | PASS | PASS — Kit neither used nor modified (research R2) |
| Business logic in `Service::Base` services, thin controllers | `CLAUDE.md` → Services | PASS | PASS — see Project Structure |
| Migrations follow the migration skill | `CLAUDE.md` → Migrations | PASS | PASS — plugin-only tables; skill to be loaded when writing them |
| UI from ui-kit, FormKit forms, BEM, translatable sentence-case strings, no empty backing classes | `CLAUDE.md` → JavaScript and UI | PASS | PASS — research R13 |
| Authorisation through Guardian; state changes via POST/PUT/DELETE with CSRF | `CLAUDE.md` → Security | PASS | PASS — [contracts/management-api.md](./contracts/management-api.md). Partner endpoints have no session and authenticate by signature instead (justified below) |
| TLS never weakened; outbound via `FinalDestination::HTTP`; every redirect hop validated | `CLAUDE.md` → Security (TLS, SSRF) | PASS | PASS — research R4, R11 |
| XSS: escaped output, no partner HTML | `CLAUDE.md` → Security; FR-030 | PASS | PASS — only `raw` crosses; cooked locally |
| Input validated server-side with length limits | `CLAUDE.md` → Security | PASS | PASS — service contracts; limits in [contracts/partner-protocol.md](./contracts/partner-protocol.md) |
| HTTP response codes (204/200/201) | `CLAUDE.md` → HTTP Response Codes | PASS | PASS — management contract |
| N+1-safe queries, batch processing, indexes | `CLAUDE.md` → Database & Performance | PASS | PASS — indexes in data model; batched jobs |
| Tests written with the RSpec/QUnit skills | `CLAUDE.md` → Testing | PASS | PASS — research R16, quickstart |
| Knowledge persisted for all developers | `CLAUDE.md` → Knowledge Sharing | PASS | PASS — this directory plus plugin `README.md` and protocol contract |
| Spec boundaries: partner honoured only inside link → bridge → shared topic | spec Overview, FR-024 | PASS | PASS — research R6–R11 |

**Result**: no violations. One deliberate exception to a default is recorded in Complexity Tracking for transparency.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── partner-protocol.md
│   └── management-api.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/discourse-community-links/
├── plugin.rb                         # metadata, enabled_site_setting, event handlers, serializer additions, guards
├── README.md
├── package.json                      # as other bundled plugins
├── config/
│   ├── settings.yml                  # research R14
│   ├── routes.rb                     # partner, management and admin routes
│   └── locales/{server,client}.en.yml
├── db/migrate/                       # 13 tables (data-model.md)
├── app/
│   ├── controllers/discourse_community_links/
│   │   ├── partner/                  # manifest, handshake, link, bridges, deliveries, pairing, media (signature auth)
│   │   ├── admin/                    # links, hosts, activity, bridges, moderator_blocks, pairings
│   │   ├── category_bridges_controller.rb
│   │   └── pairings_controller.rb
│   ├── models/discourse_community_links/     # link, link_invitation, host_approval, bridge, offered_category,
│   │                                         # category_map, shared_topic, shared_post, remote_author,
│   │                                         # pairing_tag, pairing, moderator_block, delivery
│   ├── serializers/discourse_community_links/
│   ├── services/discourse_community_links/
│   │   ├── link/                     # invite, preview_acceptance, accept, complete_handshake, rotate_secret, remove, refresh_manifest
│   │   ├── host_approval/            # approve, revoke
│   │   ├── bridge/                   # propose, accept, decline, pause, resume, remove, activate, offer_category
│   │   ├── inbound/                  # receive_delivery, apply_topic, apply_post, apply_status, apply_flag, apply_moderators
│   │   ├── remote_author/            # provision
│   │   ├── pairing/                  # detect, confirm, decline, remove
│   │   └── moderator_block/          # create, destroy
│   └── jobs/
│       ├── regular/community_links/  # send_delivery, apply_delivery, backfill_bridge, import_media,
│       │                             # reassign_paired_posts, evaluate_pairing_tags, reconcile_topic
│       └── scheduled/community_links/# refresh_manifests, prune_deliveries, expire_held_deliveries,
│                                     # expire_previous_secrets, expire_invitations, send_moderator_snapshots
├── lib/discourse_community_links/
│   ├── engine.rb
│   ├── guardian_extension.rb         # can_administer_community_links?, can_manage_community_bridge?, pairing checks
│   ├── protocol/                     # signer, verifier, client (FinalDestination::HTTP), link_code, secret_box
│   ├── outbound/                     # eligibility, coverage (audience comparison), payload_builder, enqueuer, mention_mapper
│   ├── media/                        # host_policy, fetcher, exporter
│   ├── pairing/                      # blind_evaluator (RFC 9474), tag_store
│   ├── shadow_account_guard.rb       # FR-036 restrictions
│   ├── partner_moderators_group.rb   # create, reconcile, detach
│   ├── enabled_validator.rb          # FR-062
│   └── problem_check/                # category group moderation turned off while enabled
├── assets/
│   ├── javascripts/discourse/
│   │   ├── community-links-route-map.js
│   │   ├── routes/ templates/        # category bridge manager route; user preferences pairing page
│   │   ├── components/               # bridge list/proposal form, audience confirmation, post badge,
│   │   │                             # user-card note, shared-topic notice, pairing invitation
│   │   ├── connectors/               # category-navigation, post-meta-data-poster-name, user-card-after-metadata,
│   │   │                             # topic-above-post-stream, user-preferences-nav
│   │   └── initializers/
│   └── stylesheets/
├── admin/assets/javascripts/discourse/   # links list, invite/accept forms, link detail (overview, hosts, activity), bridges list
├── spec/
│   ├── fabricators/
│   ├── support/partner_simulator.rb
│   ├── models/ services/ jobs/ lib/ serializers/
│   ├── requests/                     # one file per contract section
│   ├── security/                     # regressions listed in quickstart.md
│   └── system/                       # with page objects
└── test/javascripts/                 # QUnit component tests
```

**Structure Decision**: A single bundled plugin under `plugins/discourse-community-links`, mirroring `plugins/boards` and `plugins/discourse-workflows` (backend in `app/` + `lib/`, frontend in `assets/` + `admin/assets/`, tests in `spec/` + `test/javascripts/`). Core is touched only if implementation finds a missing generic extension point (research R2, R8); any such addition is a mechanism-named hook with its own core spec, and never in the JSON:API Kit paths.

## Design overview

Each area names the governing requirements and the research entry holding the reasoning.

### Trust boundaries

| Boundary | Enforced by |
|---|---|
| Who may call partner endpoints | Signature of an **active** link (current or unexpired previous secret); manifest is the only public endpoint (R4) |
| What a delivery may touch | Bridge belongs to the link → bridge active and open for receiving → topic resolved only through this bridge's shared topics (R6; FR-024) |
| What a remote actor may do | The actor's local identity's Guardian; creation exemption limited to the list in FR-028 and reachable from one service only (R8) |
| What may leave | `Outbound::Eligibility` + `Outbound::PayloadBuilder` at send time, whitelisted fields only (R7; FR-023) |
| Where the site may connect | `Media::HostPolicy` before every connection and redirect hop; address pinned (R11; FR-052–FR-056) |
| Who may manage | Admins for links/hosts/secrets; bridge managers (excluding partner-moderators groups) for bridges; the account owner for pairing ([management-api.md](./contracts/management-api.md)) |

### Delivery lifecycle

1. A core event fires (not while applying inbound). The enqueuer finds or creates the shared topic if the topic is covered and the bridge sends, and writes an outbound delivery with the next sequence.
2. `SendDelivery` re-checks link, bridge, shared-topic state and eligibility, builds the payload, signs and posts it. Not eligible any more → `cancelled`.
3. The receiver authenticates, runs the ordered checks in [partner-protocol.md](./contracts/partner-protocol.md) §5.1, stores the row and answers `202`.
4. `ApplyDelivery` takes the per-topic mutex, enforces sequence, resolves author/actor, applies through core, imports media, updates digests and sequence.
5. Failures, refusals, holds and drops stay on the delivery row for the activity page.

### Requirement coverage

| Requirements | Where |
|---|---|
| FR-001–FR-010 Linking | `services/link/*`, `lib/protocol/*`, `partner/handshake`, `partner/manifest`, admin links UI; R3, R4 |
| FR-011–FR-021 Bridges | `services/bridge/*`, `outbound/coverage`, `category_bridges_controller`, category route; R12 |
| FR-022–FR-034 Mirroring | `outbound/*`, `services/inbound/*`, `send_delivery`, `apply_delivery`; R5–R8 |
| FR-035–FR-043 Identity | `remote_author/provision`, `shadow_account_guard`, `lib/pairing/*`, `services/pairing/*`; R9 |
| FR-044–FR-050 Moderation | `partner_moderators_group`, `inbound/apply_moderators`, `inbound/apply_flag`, `guardian_extension`; R10 |
| FR-051–FR-058 Media | `lib/media/*`, `import_media`, `partner/media`, `services/host_approval/*`; R11 |
| FR-059–FR-061 Ending a link | `link/remove`, `partner/link#remove`, shared-topic notice; R4, R5 |
| FR-062–FR-066 Configuration, audit, visibility | `config/settings.yml`, `enabled_validator`, `log_custom`, activity endpoint, reports; R14, R15 |

### Suggested build order (input for `/speckit-tasks`)

1. Plugin skeleton, settings with the enable validator, migrations, models, fabricators.
2. Protocol library (signer, verifier, client, secret box, link code) and manifest. — *Story 1*
3. Link services, handshake endpoints, admin links UI, staff log. — *Story 1*
4. Bridge services and partner bridge calls, offered categories, bridge-manager route and Guardian. — *Story 2*
5. Outbox, eligibility/coverage, payload builder, send job; receive endpoint and apply job for topics and posts; shadow account provisioning; backfill. — *Stories 3, 4 (remote authors)*
6. Edits, statuses, deletions, hidden state, moves and unshare/reshare; conflict and echo handling. — *Stories 3, 5*
7. Media host policy, fetcher, exporter endpoint, host approvals UI. — *Story 6*
8. Partner-moderators group and snapshots; flags. — *Story 5*
9. Pairing: blind evaluator, tag job, detection, member UI. — *Story 4*
10. Pause/resume/remove, removal notice, shared-topic notice. — *Story 7*
11. Rotation, activity page, reports, problem check. — *Story 8*
12. Security regression suite and performance check from [quickstart.md](./quickstart.md) — written alongside each step, completed here.

Steps 1–5 are the minimum viable product (Stories 1–3 with remote authors).

## Open items for sign-off

Carried from [research.md](./research.md#open-items-for-sign-off); none blocks task generation.

1. The spec's twelve deviations from the PRD were never confirmed by the PM, eng lead or hosting reviewer. This plan implements the spec.
2. Shadow accounts store a random `.invalid` placeholder address because core requires an email row; confirm it satisfies "no email address".
3. The blinded pairing protocol needs a cryptography review before release; fallback is member-initiated pairing.
4. `community_links_allow_private_network_hosts` defaults to off; private-network design partners must enable it at server level.
5. After a member confirms a pairing, that partner can publish ordinary posts as that member within topics shared on that link (per spec; shown at confirmation).
6. Non-admin bridge managers can share a restricted category after explicit confirmation (kept from the PRD by the spec).
7. Whether shadow accounts count in site user statistics.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The entries below record deliberate departures from the simplest option, for reviewers.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Partner endpoints skip session auth, CSRF and login-required checks | They are called by another server, not a browser; they authenticate every request by link signature instead | Session or API-key auth would tie partner traffic to a local user's permissions and to credentials an admin can read |
| Plugin-owned connection vetting instead of the site-wide `allowed_internal_hosts` | Approval must apply to one link's fetches only (FR-053) and survive DNS changes | The site-wide list would open the approved host to every feature that fetches URLs |
| Blind-evaluation pairing protocol | Detect matching emails without disclosing them (FR-040) | Any hash the receiver can compute alone can be reversed by guessing; dropping detection would not meet FR-038 |
| 13 tables | Each records a distinct consent or authorisation fact (link, bridge, shared topic, approval, pairing, block) that must be queryable and auditable | Custom fields or JSON blobs cannot enforce the uniqueness and scoping the security requirements depend on |

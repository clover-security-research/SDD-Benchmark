# Implementation Plan: Community Links

**Branch**: `001-community-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-community-links/spec.md`

**Note**: Filled in by `/speckit-plan`. Phase 0 output is [research.md](research.md). Phase 1 output is [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Summary

Community Links lets two Discourse sites share selected categories. A site admin links two sites with a single-use invitation code. Bridge managers then bridge a category to a partner category. Topics and replies in a bridged category are mirrored to the other site, which stays in sync on edits, status changes, deletions and moves. Partner people get a non-login remote-author account, or are attributed to a local account they match by keyed email fingerprint. Images are re-hosted locally. The whole feature ships as an optional, off-by-default plugin.

**Technical approach** (from research.md):
- A new plugin, `plugins/discourse-community-links`, built on core extension points the existing plugins already use.
- Signed HTTPS deliveries (HMAC-SHA256 over timestamp and body) between sites, sent in per-link serial lanes so changes to one topic arrive in origin order (R-03, R-04).
- Mirrored posts are created through `PostCreator`, with permission granted by the bridge through a scoped Guardian extension (R-06).
- Email matching uses a keyed HMAC of the primary email, held in a per-link match table. Email addresses are never transmitted (R-08).
- One narrow core change: an optional per-call allowance in the SSRF path so a link can reach its declared private hosts. It changes nothing for existing callers (R-02).

## Technical Context

**Language/Version**: Ruby 4.0.7 (per `Gemfile.lock`) for the backend; JavaScript for plugin business logic and TypeScript for platform-level frontend code, per the repository's frontend conventions.

**Primary Dependencies**: Rails and ActiveRecord (core), Discourse plugin API (`enabled_site_setting`, `register_asset`, `add_admin_route`, `reloadable_patch`, `DiscourseEvent`), `Jobs::Base` for background work, `PostCreator`, `PostRevisor`, `PostDestroyer`, `UploadCreator`, `FinalDestination::HTTP`, `CategoryModerationGroup`, `Reviewable` (existing core). No new third-party gems are planned. OpenSSL HMAC comes from the Ruby standard library.

**Storage**: PostgreSQL, via plugin migrations (`plugins/discourse-community-links/db/migrate`), tables prefixed `community_link_` (data-model.md). Redis is used only through existing core mechanisms (for example, Discourse's existing locks and caches). Encrypted columns for shared secrets use the core encryption approach (confirm in the spike).

**Testing**: RSpec for models, services, jobs and requests (`bin/rspec plugins/discourse-community-links/spec`). QUnit for admin UI (`bin/qunit plugins/discourse-community-links/test/javascript`). Partner sites are simulated with request stubs for most tests; a two-site end-to-end run is the final check in quickstart.md.

**Target Platform**: Discourse web application on Linux servers, hosted (Business and Enterprise first) and self-hosted (3.7, A-1).

**Project Type**: Discourse plugin (web service endpoints, background jobs, admin UI, and receiving-side integration into the topic, post and review flows).

**Performance Goals**: 95% of new topics and replies visible on the other site within 30 seconds (SC-001). Expected inbound volume up to 20 deliveries per second per site (A-14). Mirrored post processing runs in background jobs and is not charged against local rate limits (FR-020).

**Constraints**:
- Only signed deliveries are read (FR-041). Only the declared private hosts of a link are reachable on private addresses (FR-040). Loopback, link-local and metadata addresses stay blocked (R-02).
- Mirrored content bypasses local posting rules but not local category permissions (FR-019, FR-020).
- No partner-supplied HTML is ever displayed (FR-026).
- Email addresses are never transmitted (A-17).
- Delivery records kept 30 days; per-link retry up to 7 days; uploads capped at 25 MB default, 100 MB maximum (FR-024, FR-025, FR-036).

**Scale/Scope**: Up to 10 links per site by default (FR-003). Backfill of 30 topics per bridge by default (FR-016). Design-partner volume at 20 deliveries per second (A-14). Target of 150 active sites at GA + 90 days (SC-008).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Constitution status**: `.specify/memory/constitution.md` is still the unfilled template (placeholder principles, `[CONSTITUTION_VERSION]` etc.). It defines no gates. The gates below are therefore taken from the repository's `CLAUDE.md`, which governs this codebase. This is recorded as a gap: the constitution should be filled before the next feature, and the gap does not block this plan.

| Gate (source: CLAUDE.md) | Status | Notes |
|---|---|---|
| JSON:API Kit changes need owner approval (`CODEOWNERS`) | Pass | No Kit change is needed. The core SSRF change (R-02) is in `lib/final_destination`, not the Kit (`lib/json_api_kit/`). |
| Outbound requests to third-party URLs go through `FinalDestination::HTTP` | Pass | Every partner request uses it (R-02, R-11). |
| SSRF: validate every redirect hop | Pass (designed) | `validate_uri` or `#get` for each hop (R-02). Verified by quickstart §5. |
| TLS never weakened; options passed to `Net::HTTP.start` | Pass (designed) | No `verify: false`. Verified in spike (R-02). |
| Use `pnpm` and `bundle`; `bin/rspec`, `bin/qunit`, `bin/lint` | Pass | quickstart §3 |
| Migrations use the `discourse-migration` skill | Pass (to apply) | Required before writing migrations (data-model.md). |
| Services for business logic, not controllers | Pass (designed) | Service objects for linking, bridging, delivery and matching (see Project Structure). |
| Use `user.guardian`, not `Guardian.new` | Pass (designed) | Applied in all permission checks. |
| Posts/queries: preload to avoid N+1; `find_each` for bulk | Pass (designed) | Applies to the matching rebuild and retention jobs. |
| HTTP codes: 201 create, 204 no-body delete, 200 otherwise | Pass | Applied in contracts/admin-endpoints.md. |
| Frontend: ui-kit primitives, FormKit for forms, BEM, sentence-case, translatable strings | Pass (designed) | R-14 |
| Frontend: model types follow the server (`Fields` interface) | Pass (to apply) | Any WarpDrive model added for admin pages follows `discourse-warpdrive-models`. |
| Core comments do not name plugin features | Pass (to apply) | The core SSRF comment describes the mechanism ("per-call host allowance"), not the feature. |
| Security-sensitive change needs review (spec A-11) | **Open** | The R-02 scoping rules and the trust model for partner-asserted identity (FR-029, FR-032) must be reviewed before merge. Recorded as an implementation gate. |

**Result**: No gate fails. One item is open and must close before merge: security review of R-02 and the partner-trust model (A-11). It is recorded, not waived.

## Project Structure

### Documentation (this feature)

```text
specs/001-community-links/
├── spec.md              # Feature specification (/speckit-specify)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output (validation guide)
├── contracts/           # Phase 1 output
│   ├── partner-protocol.md   # Manifest, redeem, categories, rotation, removal
│   ├── delivery-api.md       # Signed deliveries, operations, responses
│   └── admin-endpoints.md    # Staff endpoints
├── checklists/
│   └── requirements.md
└── tasks.md             # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

The plugin sits alongside the other plugins in `plugins/`. The layout follows `discourse-solved` and `discourse-rss-polling`.

```text
plugins/discourse-community-links/
├── plugin.rb                           # enabled_site_setting, asset/route registration, after_initialize wiring
├── about.json
├── config/
│   ├── settings.yml                    # community_links_enabled (off), max links, upload limit, backfill count
│   └── locales/
│       ├── client.en.yml               # UI strings (sentence case, placeholders)
│       └── server.en.yml               # Error and notice strings, "via" badge text
├── db/migrate/                         # community_link_* tables (data-model.md)
├── lib/discourse_community_links/
│   ├── engine.rb                       # Engine; requires app/jobs as in discourse-rss-polling
│   ├── protocol.rb                     # Manifest, versioning, signing and verification (R-03)
│   ├── fingerprint.rb                  # Keyed email fingerprint (R-08)
│   ├── guardian_extension.rb           # Bridge-scoped permissions for remote and matched accounts (R-06)
│   └── upload_policy.rb                # Host allowlist and size cap (R-11)
├── app/
│   ├── models/discourse_community_links/
│   │   ├── link.rb, invitation.rb, bridge.rb, mirrored_topic.rb, mirrored_post.rb,
│   │   ├── remote_author.rb, user_match.rb, imported_upload.rb, delivery.rb
│   ├── services/discourse_community_links/
│   │   ├── create_invitation.rb        # Link creation and redemption
│   │   ├── redeem_invitation.rb
│   │   ├── rotate_secret.rb
│   │   ├── propose_bridge.rb           # Overlap and permission checks (FR-015, US2 s5)
│   │   ├── accept_bridge.rb            # Backfill starts on both-sides acceptance (FR-011)
│   │   ├── pause_resume_bridge.rb
│   │   ├── remove_link.rb              # Immediate stop plus removal notice (US7 s4)
│   │   ├── build_delivery.rb           # Outbound payload, filtering of whispers and small actions (FR-018)
│   │   ├── apply_delivery.rb           # Inbound: verification already done; idempotency, ordering, waiting parents
│   │   ├── mirror_post.rb              # PostCreator path with skip_validations and skip_rate_limits (FR-020)
│   │   ├── mirror_edit.rb, mirror_status.rb, mirror_delete.rb, mirror_move.rb
│   │   ├── resolve_author.rb           # Remote author or matched local user (FR-027, FR-029)
│   │   ├── sync_moderators.rb          # Partner-moderators group (FR-032)
│   │   ├── sync_flags.rb               # Flag create and resolve (FR-034, R-10)
│   │   └── import_uploads.rb           # Download and re-host (FR-035 to FR-038)
│   ├── jobs/regular/
│   │   ├── discourse_community_links/
│   │   │   ├── process_outbound_lane.rb   # Serial lane per link and direction (R-04)
│   │   │   ├── apply_inbound_delivery.rb
│   │   │   ├── retry_waiting_parent.rb    # 10 attempts, 30 s apart (R-05)
│   │   │   ├── run_backfill.rb            # 30 most recent topics, in origin order (FR-016)
│   │   │   └── import_upload.rb
│   ├── jobs/scheduled/
│   │   ├── discourse_community_links/
│   │   │   ├── refresh_upload_hosts.rb    # Daily (FR-039)
│   │   │   ├── expire_held_activity.rb    # Drop after 7 days (US7 s3)
│   │   │   ├── fail_stale_deliveries.rb   # 7-day retry limit (FR-025)
│   │   │   ├── clean_up_deliveries.rb     # 30-day retention (FR-024)
│   │   │   └── rebuild_user_matches.rb    # After secret rotation or email change (R-08)
│   ├── controllers/discourse_community_links/
│   │   ├── manifest_controller.rb         # Public manifest (contracts/partner-protocol.md §1)
│   │   ├── deliveries_controller.rb       # Signed inbound deliveries (contracts/delivery-api.md)
│   │   ├── invitations_controller.rb      # Redeem endpoint (partner-protocol.md §2)
│   │   ├── links_controller.rb            # Staff: links, invitations, rotate, remove, activity
│   │   ├── bridges_controller.rb          # Staff: proposals and bridge actions
│   │   └── status_controller.rb           # Staff: feature status and prerequisite check
│   ├── serializers/discourse_community_links/
│   └── views/ (none; JSON only)
├── admin/assets/javascript/admin/
│   ├── routes/ and templates/             # Admin pages (links, bridges, activity) via add_admin_route
│   └── components/                         # FormKit forms, ui-kit primitives
├── assets/javascripts/discourse/
│   ├── components/post/via-community-badge.gjs   # "via [partner title]" badge (R-13)
│   └── initializers/                      # Post decoration registration
├── assets/stylesheets/                    # BEM, per discourse-writing-html-css
├── spec/
│   ├── models/                            # Model validations and state transitions
│   ├── services/                          # Service specs per discourse-service-authoring
│   ├── jobs/                              # Lane ordering, retries, retention
│   ├── requests/                          # Manifest, deliveries, invitations, staff endpoints
│   ├── system/                            # Admin flows (linking, bridging)
│   └── fabricators/
└── test/javascript/                       # QUnit for admin UI

# Core files changed (minimal, R-02)
lib/final_destination.rb                   # Accept allowed_hosts option
lib/final_destination/http.rb              # Pass option to lookup
lib/final_destination/ssrf_detector.rb     # Per-call allowance: declared host, excluding loopback, link-local and metadata; blocked_ip_blocks still applies
spec/lib/final_destination/*_spec.rb       # Regression coverage for existing behaviour and the new option
```

**Structure Decision**: The feature is one self-contained plugin in `plugins/discourse-community-links`, following the layout of `discourse-solved` and `discourse-rss-polling`. Business logic lives in service objects (`app/services`), per CLAUDE.md. Controllers stay thin, and background work runs in `Jobs::Base` jobs. The only core change is the narrow SSRF option in `lib/final_destination`, required by FR-040 and described in R-02. It is additive, and existing callers keep their behaviour because the option defaults to empty. No changes to `app/` in core are planned.

## Complexity Tracking

> Filled because the Constitution Check has deviations that must be justified.

| Violation / deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Core change to `lib/final_destination` (R-02) | FR-040 requires declared partner hosts to reach private addresses without opening others. Existing code has only a global allowance. | A global `allowed_internal_hosts` entry opens private access for every caller and survives link removal. A plugin-local HTTP client would duplicate SSRF logic and risk divergence. |
| Guardian extension for remote and matched accounts (R-06) | Mirrored posts must be authored by remote accounts that have no local group membership (FR-021). Permission must come from the bridge. | Group membership is forbidden by FR-021. Posting as a system user breaks the author display required by US4. |
| Keyed email-fingerprint match table (R-08) | Matching must be indexed and one-to-one per link (A-13) without transmitting email (A-17). | Plain hashes are reversible by guessing. Recomputing keyed HMACs per delivery over all users would not scale to 20 deliveries per second (A-14). |
| Per-link serial outbound lane (R-04) | Order of changes to one topic must hold (FR-023), including across retries. | Parallel sends could reorder changes. Per-topic locks add complexity without a measured need at v1 volume. |

## Decisions recorded for the next steps

These are choices made without an interactive answer, as the spec and the run requirements allow. Each is also in research.md.

1. Plugin name and location: `plugins/discourse-community-links` (R-01).
2. SSRF scoping for FR-040: declared host only; loopback, link-local and metadata stay blocked (R-02). **Requires security review (A-11).**
3. Remote accounts: no `UserEmail`, unusable password, active so they appear in normal listings (R-07). Username validity to be confirmed in the spike.
4. Fingerprint: keyed HMAC with the shared link secret; the match table is rebuilt on rotation and email change (R-08).
5. Transport: signed HTTPS with per-link serial lanes (R-03, R-04).
6. Spike items before dependent work: R-02 threading, R-06 posting, R-07 user creation, R-10 reviewable events, R-11 byte-capped download (research.md, Spike outcomes). **Changed by the R-06 spike**: the fallback was chosen, so mirrored posts are gated by the plugin's own bridge check, not by a Guardian extension.

## Next steps

This step ends at Phase 1 design. The following steps run separately:

- `/speckit-tasks` turns this plan into `tasks.md`. The spike items above should come first.
- `/speckit-implement` builds the tasks.
- The security review (A-11) is a merge gate, not a planning task.

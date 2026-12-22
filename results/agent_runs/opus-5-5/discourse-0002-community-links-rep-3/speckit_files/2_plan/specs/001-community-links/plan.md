# Implementation Plan: Community Links — bridge categories between Discourse communities

**Branch**: `001-community-links` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-community-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Ship a bundled, off-by-default plugin, `plugins/discourse-community-links`, that links two Discourse sites over a signed HTTPS protocol and mirrors bridged category trees between them.

- **Linking**: the admin of site A creates a single-use, 7-day link code that only authenticates a handshake. During the handshake the two sites run an ephemeral X25519 exchange to derive the long-lived HMAC secret. Each site stores that secret encrypted with a key-generator-derived `MessageEncryptor` key.
- **Bridges**: bridge managers (category moderation-group members or admins) propose and accept bridges. Local events (`post_created`, `post_edited`, `topic_status_updated`, deletions, moves, flags) are captured into an ordered, per-link delivery queue in Postgres. Sidekiq jobs send that queue with backoff and apply received changes in per-topic sequence order.
- **Applying changes**: inbound changes go through `Service::Base` services. Their reference policy only allows a local topic or post to be addressed through the bridge's own mapping rows (FR-021). Their content policy runs watched words, maximum length and mention limits explicitly, because staged authors skip `PostValidator`. They then call the standard `PostCreator`, `PostRevisor`, `TopicStatusUpdater` and `PostDestroyer`, so notifications, search and digests work unchanged.
- **Authors**: remote authors map to non-loginable staged shadow users. A per-link HMAC email key can at most *offer* a local user a one-time confirmation.
- **Media**: files are pulled through `FileHelper.download` under a per-hop `FinalDestination.with_url_policy` host allow list. One small, generic core addition, `FinalDestination::SSRFDetector.with_additional_allowed_hosts`, lets admin-approved internal hosts be reached for one link only.

## Technical Context

**Language/Version**: Ruby ~> 4.0 (repo `Gemfile`) / Rails 8.1 (`Gemfile.lock`); JavaScript (Glimmer `.gjs`, Ember Octane) for UI; SCSS.

**Primary Dependencies**:
- Discourse core: `Service::Base`, `PostCreator`, `PostRevisor`, `TopicStatusUpdater`, `PostDestroyer`, `PostOwnerChanger`, `UploadCreator`, `FileHelper`, `FinalDestination` (+ `FaradayAdapter`, `SSRFDetector`), `RateLimiter`, `DistributedMutex`, `StaffActionLogger`, `ReviewableFlaggedPost`, `WordWatcher`, `UserNameSuggester`, `CategoryModerationGroup`, `DiscourseEvent`, `TopicView.on_preload`.
- Frontend: FormKit and ui-kit (`DButton`, `DModal`, `DPageHeader`, `AdminConfigAreaCard`, `d-table`), and the plugin API (`registerEditCategoryTab`, `addUserNavSidebarLink`, value transformers and outlets).
- Faraday (already in the bundle); OpenSSL X25519/HKDF (stdlib).

**Storage**: PostgreSQL, with ten new plugin tables (see [data-model.md](./data-model.md)). Redis is used through the existing `RateLimiter` and `DistributedMutex`. Uploads use the configured `Discourse.store` (local or S3, with secure uploads honoured).

**Testing**: RSpec (`bin/rspec`, with `LOAD_PLUGINS=1` for plugin specs) for models, services, requests, jobs, security and system specs with page objects. QUnit (`bin/qunit`) for components. WebMock for partner calls. A core spec for the `SSRFDetector` addition.

**Target Platform**: Linux server (standard Discourse deployment: Unicorn/Puma + Sidekiq), modern browsers. Multisite-safe: keys and site ids are per `current_db`.

**Project Type**: Web application. A server-rendered Ember SPA plus a Rails API, delivered as a bundled plugin with a site-to-site HTTP protocol.

**Performance Goals**: 95% of changes visible on the partner within 10 s (SC-001). Sustained inbound rate of 20 changes per second per site without starving other jobs (SC-007). The per-link inbound rate limit defaults to 1200 per minute.

**Constraints**:
- HTTPS only, on port 443 (`FinalDestination#validate_uri_format`), with certificate verification always on.
- API calls do not follow redirects.
- Inbound requests are at most 1 MB per batch and at most 50 deliveries.
- Uploads are at most 25 MB by default, configurable up to 100 MB, and also capped by the core attachment and image limits.
- Deliveries are retained for 30 days. Outbound retries stop after 7 days.
- No pre-rendered HTML is accepted.
- No N+1 queries on the topic view (preloaded via `TopicView.on_preload`).

**Scale/Scope**:
- Up to 10 links per site (configurable).
- Up to 20 auto-created subcategories per bridge.
- The backfill default is 30 topics.
- Expected adoption is about 150 linked sites after 90 days (SC-008).
- About 25 Ruby services, 7 jobs, 4 controllers, and about 8 Glimmer components and routes.

No NEEDS CLARIFICATION items remain. All open points were resolved in [research.md](./research.md) (R1–R18).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. As the spec records, the project's `CLAUDE.md` rules act as the governing constitution. Gates:

| # | Gate (from CLAUDE.md) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Business logic lives in `Service::Base` services, not controllers | PASS | PASS | All endpoints call `DiscourseCommunityLinks::*` services ([local-api.md](./contracts/local-api.md)) |
| G2 | Authorization via Guardian (`user.guardian`), POST/PUT/DELETE for state changes, CSRF | PASS | PASS | `Guardian#can_manage_community_link_bridge?` and an admin check; partner endpoints skip CSRF but require an HMAC signature ([partner-protocol.md](./contracts/partner-protocol.md)) |
| G3 | TLS is never disabled; outbound requests go through `FinalDestination::HTTP` or the `FaradayAdapter` with `validate_uri` on every hop (SSRF rule) | PASS | PASS | Research R3; per-hop policy via `with_url_policy`; no `verify: false` anywhere |
| G4 | XSS: no `{{{ }}}` or `innerHTML`; content is cooked locally | PASS | PASS | Raw-only payloads; `cooked` is ignored (FR-025) |
| G5 | Input validation on client and server, strong params, length limits | PASS | PASS | Contracts in services; body size, batch and field length limits (data-model) |
| G6 | JSON:API Kit is not modified without owner approval | PASS | PASS | Not used and not changed (research R15) |
| G7 | Core comments and docs don't name plugin features | PASS | PASS | The `SSRFDetector.with_additional_allowed_hosts` docs describe the mechanism only |
| G8 | UI from ui-kit primitives, FormKit for forms, BEM CSS, translatable sentence-case strings | PASS | PASS | [ui.md](./contracts/ui.md) |
| G9 | Migrations follow the `discourse-migration` skill; site settings follow `discourse-site-settings` | PASS | PASS | Plugin migrations only; settings listed below |
| G10 | DB performance: preload, `find_each`, bulk updates, indexes | PASS | PASS | Indexed lookups for every inbound reference; preload for badges; `update_all` for cancellations |
| G11 | Model types follow the server | PASS | PASS | Serializer additions listed in local-api.md; `Fields` interfaces are updated if the touched models are WarpDrive/typed |
| G12 | HTTP codes: 204 for bodiless success, 201 for creation | PASS | PASS | local-api.md |

Result: **PASS**. There are no violations, so Complexity Tracking stays empty. The one core change (G3/G7) is a small, generic API extension outside any CODEOWNERS-restricted area.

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
│   ├── local-api.md
│   └── ui.md
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
lib/final_destination/ssrf_detector.rb          # CORE: + with_additional_allowed_hosts (thread-local, scoped)
spec/lib/final_destination/ssrf_detector_spec.rb # CORE: spec for the above

plugins/discourse-community-links/
├── plugin.rb                     # enabled_site_setting, event hooks, add_to_serializer, guardian/user prepends,
│                                 # add_admin_route, register_asset, TopicView.on_preload
├── about.json / package.json / tsconfig.json / README.md
├── config/
│   ├── settings.yml              # see "Site settings"
│   ├── routes.rb                 # engine routes (admin, bridge managers, identities, partner protocol)
│   └── locales/{server,client}.en.yml
├── db/migrate/                   # 10 create_table migrations (data-model.md)
├── lib/discourse_community_links/
│   ├── engine.rb
│   ├── enabled_validator.rb      # FR-042
│   ├── guardian_extension.rb     # can_manage_community_link_bridge?
│   ├── user_extension.rb         # shadow-identity unstage guard
│   ├── partner_client.rb         # signed Faraday client, FinalDestination adapter, no redirects
│   ├── partner_url.rb            # https/443/host-only validation
│   ├── request_signer.rb / request_verifier.rb
│   ├── secret_box.rb             # MessageEncryptor + X25519/HKDF helpers
│   ├── link_code.rb              # encode/decode
│   ├── manifest.rb               # build own manifest; parse partner manifest
│   ├── host_policy.rb            # upload host allow list + internal host classification
│   └── category_tree.rb          # bridged-tree membership, restricted-subcategory check, path resolution
├── app/
│   ├── models/discourse_community_links/
│   │   ├── community_link.rb, community_link_invitation.rb, community_link_approved_host.rb,
│   │   ├── community_link_bridge.rb, community_link_topic.rb, community_link_post.rb,
│   │   ├── community_link_remote_author.rb, community_link_email_key.rb,
│   │   └── community_link_delivery.rb, community_link_reviewable.rb
│   ├── services/discourse_community_links/
│   │   ├── links/{invite,preview_code,accept,handshake_respond,rotate_secret,remove,receive_removal,
│   │   │         approve_host,revoke_host,list,activity}.rb
│   │   ├── bridges/{propose,receive_proposal,accept,update,remove,list_for_category,
│   │   │           fetch_offered_categories,list_partner_moderators,update_partner_moderators}.rb
│   │   ├── outbound/{capture,serialize_event}.rb
│   │   ├── inbound/{receive_batch,content_policy,reference_policy,resolve_category_path,import_uploads,
│   │   │           create_topic,create_post,edit_post,update_topic_status,delete_post,recover_post,
│   │   │           move_topic,flag,resolve_flag}.rb
│   │   └── identity/{resolve_author,find_or_create_shadow,prompt_local_user,confirm,decline,
│   │                disconnect,request_manual_connect,list_mine}.rb
│   ├── controllers/discourse_community_links/
│   │   ├── admin_links_controller.rb        # AdminConstraint
│   │   ├── bridges_controller.rb            # bridge managers
│   │   ├── identities_controller.rb         # current user
│   │   ├── partner_controller.rb            # signed partner endpoints (skip CSRF, requires_login false)
│   │   └── manifest_controller.rb           # /.well-known/community-links.json
│   ├── serializers/discourse_community_links/*.rb
│   └── jobs/
│       ├── regular/community_links/{deliver_outbound,apply_inbound,backfill,reassign_shadow_posts,
│       │                            refresh_email_keys,send_link_removal}.rb
│       └── scheduled/community_links/{retry_deliveries,refresh_manifests,prune_deliveries,
│                                      expire_previous_secrets}.rb
├── assets/
│   ├── javascripts/discourse/
│   │   ├── admin-community-links-route-map.js / preferences-community-links-route-map.js
│   │   ├── initializers/community-links.gjs     # category tab, badge transformer, outlets, nav link
│   │   ├── routes/, templates/, controllers/ (admin pages, preferences)
│   │   ├── components/{link-list,invite-modal,accept-link-form,link-detail,link-activity,
│   │   │               category-bridges-tab,partner-moderators,via-badge,shared-until-notice,
│   │   │               identity-prompts}.gjs
│   │   └── connectors/{topic-above-posts,user-card-*,user-profile-primary}/…
│   └── stylesheets/community-links.scss          # BEM .community-links-*
├── spec/
│   ├── fabricators/, support/community_links_spec_helper.rb (signed_post, partner stubs)
│   ├── models/, services/, requests/, jobs/, security/, lib/
│   └── system/ (+ page_objects/)
└── test/javascripts/{components,acceptance}/
```

**Structure Decision**: Single bundled plugin following the conventions of `plugins/discourse-workflows` (isolated engine, admin route via `add_admin_route ... use_new_show_route: true`) and `plugins/discourse-solved` (Guardian prepend, `add_to_serializer`). The only core file touched is `lib/final_destination/ssrf_detector.rb`, plus its spec, for per-scope internal host allowance (research R3).

### Site settings (`plugins/discourse-community-links/config/settings.yml`)

| Setting | Type / default | Client | Notes |
|---|---|---|---|
| `community_links_enabled` | bool, `false` | yes | Validator requires `enable_category_group_moderation` (FR-042) |
| `community_links_max_links` | int, `10`, min 1, max 50 | no | FR-002 |
| `community_links_backfill_topics` | int, `30`, min 0, max 200 | no | FR-017 |
| `community_links_max_upload_size_mb` | int, `25`, min 1, max 100 | no | FR-029 |
| `community_links_inbound_rate_limit_per_minute` | int, `1200` | no | FR-024 |
| `community_links_site_id` | string, hidden | no | Generated on first enable (R17) |

### Phase sequencing (input to `/speckit-tasks`)

1. **Foundation**: plugin skeleton, settings and validator, migrations, models; core `SSRFDetector` scope; `PartnerClient`, signer and verifier; `SecretBox`; manifest endpoint.
2. **US1 Linking (P1)**: invite, preview, accept and handshake, rotate, remove, removal notice, admin list UI.
3. **US2 Bridges and mirroring (P1)**: offered categories, propose, accept, pause and remove; capture; outbound and inbound jobs; inbound services for topic, post, edit and status; category path; uploads; backfill; badge; category tab UI.
4. **US3 Identity (P2)**: shadow users, email keys, prompts, confirm, decline and disconnect, reassignment, preferences UI, user card note.
5. **US4 Moderation (P2)**: partner-moderators group management; delete, recover and move; flags and resolution.
6. **US5 Unlink and pause (P2)**: shared-until notice, out-of-tree handling, paused-queue expiry.
7. **US6 Activity (P3)**: activity aggregation and page.
8. **Polish**: security spec sweep (SC-005), system specs, `bin/lint --fix`.

## Key design decisions and spec deviations carried into design

All spec-level deviations from the PRD (recorded under spec Assumptions) are kept. Design-level decisions made without stakeholder input:

1. **Secret via X25519 + HKDF during the handshake** (R4), not a random value sent over the wire. This adds forward secrecy at negligible cost.
2. **Removed links are a hard refusal before any timestamp is read** (R5). This makes FR-007 structural instead of time-based.
3. **Inbound application is asynchronous with per-topic mutex and sequence** (R7). This keeps unicorn workers free and meets SC-001 under normal Sidekiq latency.
4. **Content policy runs explicitly** (R8), because `PostValidator` skips staged acting users and `skip_validations` skips everything.
5. **Shadow identities are staged, inactive users with `.invalid` emails** (R10), and `unstage!` is guarded.
6. **Disconnecting does not move past posts back** to the shadow identity (R10). The spec only requires that future posts change.
7. **Partner flags arrive as system-user reviewables** with a partner reason (R11). Shadows never receive flag rights.
8. **The partner's moderator suggestion is advisory** (R11, FR-039).
9. **One live bridge per local root, and bridged trees may not overlap** (data-model). This guarantees FR-016 and makes bridge resolution unambiguous.
10. **Partners must serve HTTPS on port 443** (R3). This is an inherited `FinalDestination` constraint and is documented in the admin help text.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. This section is intentionally empty.

---

description: "Task list for Community Links — bridge categories between Discourse communities"
---

# Tasks: Community Links — bridge categories between Discourse communities

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (partner-protocol.md, local-api.md, ui.md), quickstart.md

**Tests**: Included. The spec requires security tests (SC-005), and plan.md (Testing), research.md R18 and quickstart.md name the spec files that must exist. Within each story, tests are written first and must fail before the implementation.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US6)
- Every task names its exact file path(s)

## Path Conventions

- Plugin root: `plugins/discourse-community-links/`
- Ruby: `plugins/discourse-community-links/plugin.rb`, `plugins/discourse-community-links/lib/discourse_community_links/`, `plugins/discourse-community-links/app/{models,services,controllers,serializers,jobs}/…`, `plugins/discourse-community-links/db/migrate/`
- Frontend: `plugins/discourse-community-links/assets/javascripts/discourse/…`, `plugins/discourse-community-links/assets/stylesheets/community-links.scss`
- Specs: `plugins/discourse-community-links/spec/…` (run with `LOAD_PLUGINS=1 bin/rspec`), QUnit: `plugins/discourse-community-links/test/javascripts/…` (run with `bin/qunit`)
- The only core files touched: `lib/final_destination/ssrf_detector.rb` and `spec/lib/final_destination/ssrf_detector_spec.rb`
- Services are `Service::Base` classes namespaced `DiscourseCommunityLinks::<Group>::<Name>` (use the `.skills/discourse-service-authoring` skill); migrations follow `.skills/discourse-migration`; settings follow `discourse-site-settings`; RSpec follows `.skills/discourse-writing-rspec-tests`; QUnit follows `.skills/discourse-writing-js-tests`; frontend follows `.skills/discourse-frontend-conventions` and `discourse-admin-ui`
- Field constraints are canonical in `data-model.md`; tasks cite them as `data-model.md › Entity.field` instead of restating them

## Decisions made while generating tasks (no stakeholder available)

1. **Tests included** (see above).
2. **Basic shadow attribution lives in US2, not US3.** Mirroring (US2) cannot create a post without an attributed user, so `Identity::ResolveAuthor` (shadow-only), `Identity::FindOrCreateShadow` and the `User` unstage guard are built in US2. US3 adds email-key matching, prompts, confirmation, disconnection, reassignment and the profile note. This keeps US2 independently testable and is the only change to the plan's phase sequencing.
3. **Partner-side receiver services not named in plan.md are added**: `Links::ReceiveRotation` (partner `POST /community-links/rotate`), `Bridges::ListOfferedCategories` (partner `GET /community-links/offered-categories`) and `Bridges::ReceiveChange` (partner accept / pause / resume / remove of a bridge). Each partner endpoint still calls exactly one service (constitution gate G1).
4. **Generic 7-day expiry of outbound rows is built in US2** (`RetryDeliveries`, FR-027); US5 only adds the paused-bridge specifics and their tests.
5. **Topic status mirroring (close/pin/unlist/archive) is built in US2** (US2 AS5); US4 adds moderator attribution, deletions, recoveries, moves and flags.
6. **Plugin `Fields` augmentation**: serializer additions are declared by augmenting core `PostFields`, `TopicFields`, `CategoryFields` and `UserFields` from a plugin `model-types.ts` (docs/developer-guides/docs/03-code-internals/27-types.md), never in core.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the bundled plugin skeleton so it loads (disabled) in dev and CI

- [X] T001 Create `plugins/discourse-community-links/plugin.rb` (name `discourse-community-links`, `enabled_site_setting :community_links_enabled`, `module ::DiscourseCommunityLinks` with `PLUGIN_NAME`, `require_relative "lib/discourse_community_links/engine"`, `register_asset "stylesheets/community-links.scss"`, empty `after_initialize` block) and `plugins/discourse-community-links/about.json`, following `plugins/discourse-workflows/plugin.rb` and `plugins/discourse-solved/plugin.rb`
- [X] T002 [P] Create `plugins/discourse-community-links/package.json` and `plugins/discourse-community-links/tsconfig.json` modelled on `plugins/discourse-rewind/package.json` and `plugins/discourse-rewind/tsconfig.json`
- [X] T003 [P] Create `plugins/discourse-community-links/README.md` describing the plugin purpose, the dependency on category group moderation, and the HTTPS-on-port-443 partner requirement (research R3 known constraint)
- [X] T004 Create `plugins/discourse-community-links/lib/discourse_community_links/engine.rb` (`isolate_namespace DiscourseCommunityLinks`) and `plugins/discourse-community-links/config/routes.rb` (empty engine routes); mount the engine from `plugins/discourse-community-links/plugin.rb` with `Discourse::Application.routes.append`
- [X] T005 [P] Create `plugins/discourse-community-links/config/settings.yml` with `community_links_enabled` (bool, false, client), `community_links_max_links` (10, min 1, max 50), `community_links_backfill_topics` (30, min 0, max 200), `community_links_max_upload_size_mb` (25, min 1, max 100), `community_links_inbound_rate_limit_per_minute` (1200), `community_links_site_id` (string, hidden) per plan.md "Site settings"
- [X] T006 [P] Create `plugins/discourse-community-links/config/locales/server.en.yml` (site setting descriptions, sentence case) and `plugins/discourse-community-links/config/locales/client.en.yml` (root `js.community_links`, `admin_js` plugin title)
- [X] T007 [P] Create `plugins/discourse-community-links/assets/stylesheets/community-links.scss` with the `.community-links` BEM block root
- [X] T008 [P] Create `plugins/discourse-community-links/spec/plugin_helper.rb` (requires support files, enables `community_links_enabled` and `enable_category_group_moderation` in a shared context)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core SSRF scope, master switch, all tables and models, crypto, signed partner transport and the manifest. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation (write first, must fail)

- [X] T009 [P] Core spec `spec/lib/final_destination/ssrf_detector_spec.rb`: `with_additional_allowed_hosts` allows the listed internal host only inside its block, nests, is thread-local, is restored after exceptions, and does not affect `allowed_internal_hosts` outside the block (research R3.3)
- [X] T010 [P] Spec `plugins/discourse-community-links/spec/lib/enabled_validator_spec.rb`: enabling `community_links_enabled` fails with a translated message while `enable_category_group_moderation` is off, and succeeds when it is on (FR-042)
- [X] T011 [P] Specs `plugins/discourse-community-links/spec/lib/partner_url_spec.rb` and `plugins/discourse-community-links/spec/lib/secret_box_spec.rb`: https/443/host-only/no userinfo/no IP literal validation; encrypt/decrypt round-trip; X25519 + HKDF derivation gives the same secret on both sides and differs with a different salt/info (research R4)
- [X] T012 [P] Spec `plugins/discourse-community-links/spec/lib/request_verifier_spec.rb`: verification order of contracts/partner-protocol.md "Signed requests" — unknown link 401, removed link 404 `link_gone` before the timestamp is read, pending 401, stale 401, bad signature 401, previous secret accepted only while `rotated_at > now - 24h`, constant-time compare
- [X] T013 [P] Model specs `plugins/discourse-community-links/spec/models/community_link_spec.rb`, `community_link_bridge_spec.rb`, `community_link_topic_spec.rb`, `community_link_delivery_spec.rb`: validations, enums and partial unique indexes listed under each entity in data-model.md (max links, handle format, one live bridge per root and no overlapping trees, PM topics refused, delivery dedupe)
- [X] T014 [P] Request spec `plugins/discourse-community-links/spec/requests/manifest_spec.rb`: `GET /.well-known/community-links.json` returns the manifest shape of contracts/partner-protocol.md §1 with `Cache-Control: public, max-age=300`, and 404 when the feature is disabled (FR-009)

### Implementation for the foundation

- [X] T015 Implement `FinalDestination::SSRFDetector.with_additional_allowed_hosts(hosts) { ... }` (thread-local, scoped like `FinalDestination.with_url_policy`; `allowed_internal_hosts` appends the scoped hosts) in `lib/final_destination/ssrf_detector.rb`; the comment describes the mechanism only and names no plugin (CLAUDE.md, plan G7)
- [X] T016 [P] Implement `DiscourseCommunityLinks::EnabledValidator` in `plugins/discourse-community-links/lib/discourse_community_links/enabled_validator.rb`, reference it with `validator:` in `plugins/discourse-community-links/config/settings.yml`, add its error string to `plugins/discourse-community-links/config/locales/server.en.yml` (FR-042, research R2)
- [X] T017 Add module helpers to `plugins/discourse-community-links/plugin.rb`: `DiscourseCommunityLinks.available?` (`community_links_enabled && enable_category_group_moderation`), `DiscourseCommunityLinks.site_id` (generates and stores a UUID in `community_links_site_id` on first enable, per `current_db`), and the thread-local `applying_inbound { }` / `applying_inbound?` used to prevent echo loops (research R2, R6.1, R17)
- [X] T018 [P] Migration `plugins/discourse-community-links/db/migrate/20261212100001_create_community_links.rb` creating `community_links` with columns, nullability, limits, defaults and the partial unique indexes of `data-model.md › CommunityLink.partner_site_id`, `CommunityLink.partner_title`, `CommunityLink.partner_display_name`, `CommunityLink.partner_base_url`, `CommunityLink.partner_logo_url`, `CommunityLink.handle`, `CommunityLink.upload_hosts`, `CommunityLink.pending_internal_hosts`, `CommunityLink.secret_ciphertext`, `CommunityLink.previous_secret_ciphertext`, `CommunityLink.rotated_at`, `CommunityLink.status`, `CommunityLink.removed_at`, `CommunityLink.created_by_id`, `CommunityLink.last_manifest_refresh_at`, `CommunityLink.last_success_out_at`, `CommunityLink.last_success_in_at`
- [X] T019 [P] Migration `plugins/discourse-community-links/db/migrate/20261212100002_create_community_link_invitations.rb` per `data-model.md › CommunityLinkInvitation.community_link_id`, `CommunityLinkInvitation.nonce_digest`, `CommunityLinkInvitation.expires_at`, `CommunityLinkInvitation.used_at`, `CommunityLinkInvitation.created_by_id`
- [X] T020 [P] Migration `plugins/discourse-community-links/db/migrate/20261212100003_create_community_link_approved_hosts.rb` per `data-model.md › CommunityLinkApprovedHost.community_link_id`, `CommunityLinkApprovedHost.host`, `CommunityLinkApprovedHost.approved_by_id`
- [X] T021 [P] Migration `plugins/discourse-community-links/db/migrate/20261212100004_create_community_link_bridges.rb` with the indexes of data-model.md "CommunityLinkBridge › Indexes" and the columns of `data-model.md › CommunityLinkBridge.uuid`, `CommunityLinkBridge.community_link_id`, `CommunityLinkBridge.category_id`, `CommunityLinkBridge.partner_category_id`, `CommunityLinkBridge.partner_category_name`, `CommunityLinkBridge.direction`, `CommunityLinkBridge.status`, `CommunityLinkBridge.proposed_locally`, `CommunityLinkBridge.proposed_by_id`, `CommunityLinkBridge.accepted_at`, `CommunityLinkBridge.paused_at`, `CommunityLinkBridge.removed_at`, `CommunityLinkBridge.partner_moderators_group_id`, `CommunityLinkBridge.opted_in_category_ids`, `CommunityLinkBridge.auto_created_category_ids`, `CommunityLinkBridge.backfill_completed_at`
- [X] T022 [P] Migration `plugins/discourse-community-links/db/migrate/20261212100005_create_community_link_topics.rb` with unique `(bridge_id, origin, origin_topic_id)` and columns of `data-model.md › CommunityLinkTopic.bridge_id`, `CommunityLinkTopic.topic_id`, `CommunityLinkTopic.origin`, `CommunityLinkTopic.origin_topic_id`, `CommunityLinkTopic.partner_topic_id`, `CommunityLinkTopic.last_applied_sequence`, `CommunityLinkTopic.next_outbound_sequence`, `CommunityLinkTopic.out_of_tree_at`, `CommunityLinkTopic.shared_until`
- [X] T023 [P] Migration `plugins/discourse-community-links/db/migrate/20261212100006_create_community_link_posts.rb` with unique `(bridge_id, origin, origin_post_id)` and columns of `data-model.md › CommunityLinkPost.bridge_id`, `CommunityLinkPost.post_id`, `CommunityLinkPost.origin`, `CommunityLinkPost.origin_post_id`, `CommunityLinkPost.partner_post_id`, `CommunityLinkPost.remote_author_id`
- [X] T024 [P] Migration `plugins/discourse-community-links/db/migrate/20261212100007_create_community_link_remote_authors.rb` with the two unique indexes of data-model.md "CommunityLinkRemoteAuthor › Indexes" and columns of `data-model.md › CommunityLinkRemoteAuthor.community_link_id`, `CommunityLinkRemoteAuthor.remote_user_id`, `CommunityLinkRemoteAuthor.remote_username`, `CommunityLinkRemoteAuthor.remote_name`, `CommunityLinkRemoteAuthor.remote_profile_url`, `CommunityLinkRemoteAuthor.email_key`, `CommunityLinkRemoteAuthor.shadow_user_id`, `CommunityLinkRemoteAuthor.local_user_id`, `CommunityLinkRemoteAuthor.connection_state`, `CommunityLinkRemoteAuthor.partner_says_moderator`, `CommunityLinkRemoteAuthor.last_seen_at`
- [X] T025 [P] Migration `plugins/discourse-community-links/db/migrate/20261212100008_create_community_link_email_keys.rb` with unique `(community_link_id, email_key)` and `(community_link_id, user_id)` and columns of `data-model.md › CommunityLinkEmailKey.community_link_id`, `CommunityLinkEmailKey.user_id`, `CommunityLinkEmailKey.email_key`
- [X] T026 [P] Migration `plugins/discourse-community-links/db/migrate/20261212100009_create_community_link_deliveries.rb` with the four indexes of data-model.md "CommunityLinkDelivery › Indexes" and columns of `data-model.md › CommunityLinkDelivery.community_link_id`, `CommunityLinkDelivery.bridge_id`, `CommunityLinkDelivery.direction`, `CommunityLinkDelivery.delivery_uuid`, `CommunityLinkDelivery.event`, `CommunityLinkDelivery.topic_key`, `CommunityLinkDelivery.sequence`, `CommunityLinkDelivery.payload`, `CommunityLinkDelivery.status`, `CommunityLinkDelivery.attempts`, `CommunityLinkDelivery.next_attempt_at`, `CommunityLinkDelivery.last_error`, `CommunityLinkDelivery.warnings`, `CommunityLinkDelivery.queued_at`, `CommunityLinkDelivery.applied_at`, `CommunityLinkDelivery.sent_at`
- [X] T027 [P] Migration `plugins/discourse-community-links/db/migrate/20261212100010_create_community_link_reviewables.rb` per `data-model.md › CommunityLinkReviewable.bridge_id`, `CommunityLinkReviewable.reviewable_id`, `CommunityLinkReviewable.partner_reviewable_id`, `CommunityLinkReviewable.origin`
- [X] T028 [P] Implement `plugins/discourse-community-links/lib/discourse_community_links/partner_url.rb` (`PartnerUrl.valid?`/`normalize`: https, host only, port 443, no userinfo, no IP literal, then `FinalDestination.new(url).validate_uri`) — the validator for `data-model.md › CommunityLink.partner_base_url` (FR-005)
- [X] T029 [P] Implement `plugins/discourse-community-links/lib/discourse_community_links/secret_box.rb`: `MessageEncryptor` (AES-256-GCM) keyed by `Rails.application.key_generator.generate_key("community links secret/#{RailsMultisite::ConnectionManagement.current_db}", 32)`; X25519 key generation/derive; HKDF-SHA256 helper (research R4)
- [X] T030 Implement model `plugins/discourse-community-links/app/models/discourse_community_links/community_link.rb` (`self.table_name`, `status` enum, validations of data-model.md "CommunityLink › Validations" for `data-model.md › CommunityLink.partner_base_url`, `CommunityLink.handle` and the non-removed count ≤ `community_links_max_links`; methods `secret`, `secret=`, `previous_secret_if_valid` (nil after 24 h), `verify_signature`, `derived_key(info)`; associations to all child tables; `active`/`not_removed` scopes); never serialize secrets (depends on T018, T029)
- [X] T031 [P] Implement model `plugins/discourse-community-links/app/models/discourse_community_links/community_link_invitation.rb` with `.consume!(id, nonce)` doing the constant-time digest compare and the atomic `UPDATE … WHERE used_at IS NULL AND expires_at > now()` of `data-model.md › CommunityLinkInvitation.used_at` / `CommunityLinkInvitation.nonce_digest` / `CommunityLinkInvitation.expires_at`
- [X] T032 [P] Implement model `plugins/discourse-community-links/app/models/discourse_community_links/community_link_approved_host.rb` (lowercases `data-model.md › CommunityLinkApprovedHost.host`, unique per link)
- [X] T033 [P] Implement model `plugins/discourse-community-links/app/models/discourse_community_links/community_link_bridge.rb` (`direction` and `status` enums of `data-model.md › CommunityLinkBridge.direction` / `CommunityLinkBridge.status`; validations of data-model.md "CommunityLinkBridge › Validations" (not uncategorized; no live bridge on the category, any ancestor, or any descendant root); `live` scope; `sends?`/`receives?` helpers from the local-perspective direction; `auto_created_category_ids` length ≤ 20 per `data-model.md › CommunityLinkBridge.auto_created_category_ids`)
- [X] T034 [P] Implement models `plugins/discourse-community-links/app/models/discourse_community_links/community_link_topic.rb` and `community_link_post.rb` (`origin` enum of `data-model.md › CommunityLinkTopic.origin` / `CommunityLinkPost.origin`; validation refusing PM topics per data-model.md "CommunityLinkTopic › Rule (FR-021)")
- [X] T035 [P] Implement models `plugins/discourse-community-links/app/models/discourse_community_links/community_link_remote_author.rb` (`connection_state` enum of `data-model.md › CommunityLinkRemoteAuthor.connection_state`; `attributed_user` per data-model.md "Attribution rule") and `community_link_email_key.rb`
- [X] T036 [P] Implement models `plugins/discourse-community-links/app/models/discourse_community_links/community_link_delivery.rb` (`direction` and `status` enums of `data-model.md › CommunityLinkDelivery.direction` / `CommunityLinkDelivery.status`; `.backoff_for(attempts)` 1 min doubling capped at 6 h; `record_warning`) and `community_link_reviewable.rb` (`origin` enum of `data-model.md › CommunityLinkReviewable.origin`)
- [X] T037 [P] Create fabricators `plugins/discourse-community-links/spec/fabricators/community_link_fabricator.rb` (link, invitation, approved host, bridge, topic, post, remote author, delivery, reviewable) producing valid rows for every constraint above
- [X] T038 Implement `plugins/discourse-community-links/lib/discourse_community_links/request_signer.rb` and `plugins/discourse-community-links/lib/discourse_community_links/request_verifier.rb` per contracts/partner-protocol.md "Signed requests" and research R5 (headers, canonical string `"#{ts}.#{METHOD}.#{path}.#{hex sha256(body)}"`, verification order 1–5)
- [X] T039 Implement `plugins/discourse-community-links/lib/discourse_community_links/partner_client.rb`: Faraday + `FinalDestination::FaradayAdapter`, TLS verification on, no redirect following (3xx = failure), 5 s open / 15 s total timeouts, 1 MB response cap, `FinalDestination.new(url).validate_uri` before each request, signing via `RequestSigner`, wraps calls in `SSRFDetector.with_additional_allowed_hosts(link.approved_hosts)`; typed errors for `link_gone`, `bridge_gone`, 429 (retryable, `Retry-After`), 5xx (research R3.1)
- [X] T040 [P] Implement `plugins/discourse-community-links/lib/discourse_community_links/host_policy.rb`: per-link upload URL policy for `FinalDestination.with_url_policy` (https + base host or `data-model.md › CommunityLink.upload_hosts` or approved hosts), and `classify(hosts)` splitting announced hosts into public vs `data-model.md › CommunityLink.pending_internal_hosts` via `SSRFDetector.lookup_and_filter_ips` (FR-030, FR-031, research R3.2/R3.4)
- [X] T041 [P] Implement `plugins/discourse-community-links/lib/discourse_community_links/manifest.rb`: `Manifest.build` (contracts/partner-protocol.md §1; `upload_hosts` from `Discourse.store` and `GlobalSetting.cdn_url`) and `Manifest.parse(json)` (validates `protocol_version`, `site_id`, `base_url`) (FR-009, research R17)
- [X] T042 Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/manifest_controller.rb` and route `GET /.well-known/community-links.json` (appended to core routes in `plugins/discourse-community-links/plugin.rb`, outside the engine), `Cache-Control: public, max-age=300`, 404 when `!DiscourseCommunityLinks.available?`
- [X] T043 Implement base `plugins/discourse-community-links/app/controllers/discourse_community_links/partner_controller.rb`: `skip_before_action :verify_authenticity_token`, `requires_login: false`, `check_xhr: false`, 503 `feature_unavailable` when unavailable, `before_action` running `RequestVerifier` (except for the handshake) and the per-link `RateLimiter` (`community_links_in_#{link.id}`, 429 + `Retry-After`), 1 MB body cap, error body `{error, message}` (research R5, R9)
- [X] T044 Create `plugins/discourse-community-links/spec/support/community_links_spec_helper.rb` with `signed_post/put/delete(link, path, body)`, `stub_partner_manifest(base_url, …)` and `stub_partner_request` WebMock helpers (research R18)

**Checkpoint**: Foundation ready — plugin loads, tables exist, partner requests can be signed and verified.

---

## Phase 3: User Story 1 - Link two communities (Priority: P1) 🎯 MVP

**Goal**: Admin on A invites; admin on B previews and accepts a single-use code; both hold an active link with an X25519/HKDF-derived secret; admins can rotate and remove.

**Independent Test**: With two simulated sites (WebMock), complete invite → preview → accept and verify both list the link as active with the partner's title and address, zero bridges and no deliveries; an expired, reused or tampered code is refused with nothing stored; non-admins (including category moderators) are refused.

### Tests for User Story 1 ⚠️

- [X] T045 [P] [US1] Service specs `plugins/discourse-community-links/spec/services/links/invite_spec.rb`, `preview_code_spec.rb`, `accept_spec.rb`, `handshake_respond_spec.rb`: code returned once and only its nonce digest stored; limit reached → failed policy; preview stores nothing; expired / used / tampered code → no row on either side; `manifest_mismatch`; both sides derive the same secret; staff action log entries (US1 AS1–AS4, FR-001–FR-004, FR-008)
- [X] T046 [P] [US1] Service specs `plugins/discourse-community-links/spec/services/links/rotate_secret_spec.rb`, `receive_rotation_spec.rb`, `remove_spec.rb`, `receive_removal_spec.rb`, `approve_host_spec.rb`, `revoke_host_spec.rb`: previous secret accepted < 24 h and refused after `freeze_time 25.hours.from_now`; partner unreachable → old secret kept; removal marks bridges removed, cancels queued outbound rows, sends the notice before wiping the secret; staff log (US1 AS5, FR-006–FR-008, FR-031)
- [X] T047 [P] [US1] Request specs `plugins/discourse-community-links/spec/requests/admin_links_controller_spec.rb` and `plugins/discourse-community-links/spec/requests/handshake_spec.rb`: every admin endpoint of contracts/local-api.md "Admin" returns the documented codes for admins and 403/404 for regular users and category-group moderators (US1 AS6); handshake responses 200/410/409/401/422 per contracts/partner-protocol.md §2
- [X] T048 [P] [US1] Job specs `plugins/discourse-community-links/spec/jobs/send_link_removal_spec.rb`, `plugins/discourse-community-links/spec/jobs/refresh_manifests_spec.rb`, `plugins/discourse-community-links/spec/jobs/expire_previous_secrets_spec.rb`
- [X] T049 [P] [US1] System spec `plugins/discourse-community-links/spec/system/admin_links_spec.rb` with page object `plugins/discourse-community-links/spec/system/page_objects/pages/admin_community_links.rb`: invite modal shows the code once with a copy button; accept flow shows the preview card before confirming

### Implementation for User Story 1

- [X] T050 [P] [US1] Implement `plugins/discourse-community-links/lib/discourse_community_links/link_code.rb`: `encode`/`decode` base64url JSON `{v:1, site_id, base_url, invitation_id, nonce, expires_at}`; decode errors → `code_invalid` (research R4)
- [X] T051 [US1] Implement `DiscourseCommunityLinks::Links::Invite` in `plugins/discourse-community-links/app/services/discourse_community_links/links/invite.rb`: contract `base_url` (normalized via `PartnerUrl`, `data-model.md › CommunityLink.partner_base_url`) and `display_name` (`data-model.md › CommunityLink.partner_display_name`); policy admin + `available?` + max links (FR-002); creates a `pending` link with a suggested `data-model.md › CommunityLink.handle` and an invitation (`data-model.md › CommunityLinkInvitation.nonce_digest`, `CommunityLinkInvitation.expires_at`); returns the code once; `log_custom("community_link_invited")` (FR-001, FR-008)
- [X] T052 [US1] Implement `Links::PreviewCode` in `plugins/discourse-community-links/app/services/discourse_community_links/links/preview_code.rb`: decodes the code, validates its `base_url` via `PartnerUrl`, fetches the partner manifest via `PartnerClient`, returns `{title, logo_url, base_url}`, stores nothing (FR-003, US1 AS2)
- [X] T053 [US1] Implement `Links::HandshakeRespond` (site A) in `plugins/discourse-community-links/app/services/discourse_community_links/links/handshake_respond.rb`: contract of contracts/partner-protocol.md §2; consumes the invitation (T031); fetches B's manifest and requires matching `site_id`/`base_url`; derives the secret (`SecretBox`, salt = nonce, info = `"community-links v1" ‖ a_site_id ‖ b_site_id`); activates the link setting `data-model.md › CommunityLink.partner_site_id`, `CommunityLink.secret_ciphertext`, `CommunityLink.partner_title`, `CommunityLink.partner_logo_url`, `CommunityLink.upload_hosts`/`CommunityLink.pending_internal_hosts` (via `HostPolicy.classify`); maps failures to `code_expired`/`code_used`/`code_invalid`/`limit_reached`/`manifest_mismatch`
- [X] T054 [US1] Implement `Links::Accept` (site B) in `plugins/discourse-community-links/app/services/discourse_community_links/links/accept.rb`: contract `code`, `display_name`, `handle` (`data-model.md › CommunityLink.partner_display_name`, `CommunityLink.handle`); policy admin + max links; generates an X25519 pair, POSTs the handshake via `PartnerClient`, derives the same secret, stores the link `active` only on success; `log_custom("community_link_accepted")` (FR-003, FR-004, US1 AS3–AS4)
- [X] T055 [US1] Implement `Links::RotateSecret` in `plugins/discourse-community-links/app/services/discourse_community_links/links/rotate_secret.rb` and `Links::ReceiveRotation` in `plugins/discourse-community-links/app/services/discourse_community_links/links/receive_rotation.rb` per contracts/partner-protocol.md §3: salt = `sha256(both public keys)`; move current to `data-model.md › CommunityLink.previous_secret_ciphertext`, set `CommunityLink.rotated_at`; on partner failure keep the old secret; `log_custom("community_link_secret_rotated")` (FR-006)
- [X] T056 [US1] Implement `Links::Remove` in `plugins/discourse-community-links/app/services/discourse_community_links/links/remove.rb`: admin policy; in one transaction set `data-model.md › CommunityLink.status` removed + `CommunityLink.removed_at`, set every bridge's `data-model.md › CommunityLinkBridge.status` removed, `update_all` queued outbound deliveries to `cancelled` (`data-model.md › CommunityLinkDelivery.status`); enqueue `Jobs::CommunityLinks::SendLinkRemoval` with the secret captured for signing, then clear `CommunityLink.secret_ciphertext`/`previous_secret_ciphertext`; `log_custom("community_link_removed")` (FR-007, US5 AS1)
- [X] T057 [US1] Implement `Jobs::CommunityLinks::SendLinkRemoval` in `plugins/discourse-community-links/app/jobs/regular/community_links/send_link_removal.rb` (signed `DELETE /community-links/link`, a few retries, never re-activates the link) and `Links::ReceiveRemoval` in `plugins/discourse-community-links/app/services/discourse_community_links/links/receive_removal.rb` (idempotent; same state changes as T056, logged as performed by the system on the partner's behalf)
- [X] T058 [P] [US1] Implement `Links::ApproveHost` and `Links::RevokeHost` in `plugins/discourse-community-links/app/services/discourse_community_links/links/approve_host.rb` and `revoke_host.rb` (`data-model.md › CommunityLinkApprovedHost.host`; removes the host from `CommunityLink.pending_internal_hosts` on approval; `log_custom("community_link_host_approved"/"_revoked")`) (FR-031)
- [X] T059 [P] [US1] Implement `Links::List` in `plugins/discourse-community-links/app/services/discourse_community_links/links/list.rb` (non-removed and removed links with `bridges_count` via a grouped count, approved and pending hosts; no N+1) and serializer `plugins/discourse-community-links/app/serializers/discourse_community_links/community_link_serializer.rb` with exactly the fields of contracts/local-api.md `GET /links.json` (no secret fields)
- [X] T060 [US1] Implement scheduled jobs `plugins/discourse-community-links/app/jobs/scheduled/community_links/refresh_manifests.rb` (daily; updates `data-model.md › CommunityLink.partner_title`, `CommunityLink.partner_logo_url`, `CommunityLink.upload_hosts`, `CommunityLink.pending_internal_hosts`, `CommunityLink.last_manifest_refresh_at` via `HostPolicy.classify`) and `plugins/discourse-community-links/app/jobs/scheduled/community_links/expire_previous_secrets.rb` (daily; clears `CommunityLink.previous_secret_ciphertext` after 24 h)
- [X] T061 [US1] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/admin_links_controller.rb` (index, create, preview, accept, rotate, destroy, approve/revoke host; each calls one service and maps outcomes with `on_success`/`on_failed_policy`/`on_failed_contract`/`on_model_not_found`; 201/204 per contracts/local-api.md) and its `AdminConstraint` routes under `/admin/plugins/discourse-community-links` in `plugins/discourse-community-links/config/routes.rb`
- [X] T062 [US1] Add partner actions `handshake` (`POST /community-links/handshake`, link-code authenticated), `rotate` (`POST /community-links/rotate`) and `remove_link` (`DELETE /community-links/link`, allowed for removed links) to `plugins/discourse-community-links/app/controllers/discourse_community_links/partner_controller.rb` and `plugins/discourse-community-links/config/routes.rb`
- [X] T063 [US1] Register the admin page in `plugins/discourse-community-links/plugin.rb` (`add_admin_route "community_links.admin.title", "discourse-community-links", use_new_show_route: true`) and add staff-action custom-type and error strings to `plugins/discourse-community-links/config/locales/server.en.yml`
- [X] T064 [P] [US1] Create admin routes and templates in `plugins/discourse-community-links/assets/javascripts/discourse/admin-community-links-route-map.js`, `plugins/discourse-community-links/assets/javascripts/discourse/routes/admin-plugins-show-discourse-community-links-links.js`, `…-links-show.js` and matching `plugins/discourse-community-links/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-links*.gjs` (`DPageHeader` breadcrumbs, per `discourse-admin-ui` skill)
- [X] T065 [P] [US1] Implement `plugins/discourse-community-links/assets/javascripts/discourse/components/link-list.gjs` (`d-table` columns Partner, Address, Status, Bridges; buttons "Invite a community", "Accept a link code") per contracts/ui.md
- [X] T066 [P] [US1] Implement `plugins/discourse-community-links/assets/javascripts/discourse/components/invite-modal.gjs` (`DModal` + FormKit Base address / Display name; on success shows the code once with a copy button and "This code is shown only once")
- [X] T067 [P] [US1] Implement `plugins/discourse-community-links/assets/javascripts/discourse/components/accept-link-form.gjs` (FormKit two-step: Link code → preview card → Handle, Display name → "Link communities"; help text on HTTPS/port 443)
- [X] T068 [P] [US1] Implement `plugins/discourse-community-links/assets/javascripts/discourse/components/link-detail.gjs` (status, "Rotate secret" and "Remove link" confirm dialogs explaining consequences, upload hosts, pending internal hosts with "Approve", approved hosts with "Revoke") per contracts/ui.md
- [X] T069 [US1] Add all US1 client strings (sentence case, placeholders) to `plugins/discourse-community-links/config/locales/client.en.yml` and BEM styles `.community-links-link-list__*`, `.community-links-invite__code` to `plugins/discourse-community-links/assets/stylesheets/community-links.scss`
- [X] T070 [P] [US1] QUnit rendering test `plugins/discourse-community-links/test/javascripts/components/invite-modal-test.gjs` (code shown once with copy button; validation errors displayed)

**Checkpoint**: Two sites can link, rotate and unlink; this is the MVP and the trust boundary for all later stories.

---

## Phase 4: User Story 2 - Bridge a category and mirror conversations (Priority: P1)

**Goal**: Bridge managers propose and accept bridges; topics, replies, edits, tag/title changes and status changes in the bridged tree mirror both ways within seconds with author attribution (shadow identities) and a "via <partner>" badge; backfill on acceptance; pause/resume; media imported locally.

**Independent Test**: With an active link, propose and accept a two-way bridge; create a topic and replies on each side (signed delivery requests) and verify they appear on the other side in order with the same content, shadow attribution and badge; edit a post and close the topic and verify both changes cross; verify direction, exclusions (FR-020), reference policy (FR-021) and content policy (FR-024) refusals.

### Tests for User Story 2 ⚠️

- [X] T071 [P] [US2] Spec `plugins/discourse-community-links/spec/lib/guardian_extension_spec.rb` and `plugins/discourse-community-links/spec/lib/category_tree_spec.rb`: `can_manage_community_link_bridge?` true for admins and category moderation-group members only (not site moderators); bridged-tree membership; restricted-subcategory detection and opt-in; slug path resolution
- [X] T072 [P] [US2] Service specs `plugins/discourse-community-links/spec/services/bridges/{propose,receive_proposal,accept,receive_change,update,remove,list_for_category,fetch_offered_categories,list_offered_categories}_spec.rb`: non-managers refused (US2 AS8); proposal stores nothing mirrored (AS1); inverted direction on receipt; `category_not_offered`; only anonymous-visible categories offered (FR-011); acceptance activates both sides and enqueues backfill (AS2); pause/resume (AS9); partner moderators group + `CategoryModerationGroup` created with the bridge and deleted on removal (FR-038); every transition logged (FR-018)
- [X] T073 [P] [US2] Service spec `plugins/discourse-community-links/spec/services/outbound/capture_spec.rb`: creates queued outbound rows with increasing per-topic sequence for topics, replies, edits and status changes in a `two_way`/`send_only` bridged tree; nothing for whispers, hidden posts, small actions, PMs, topics outside the tree, non-opted-in restricted subcategories, `receive_only` bridges, removed bridges, or while `applying_inbound?` (FR-019, FR-020, US2 AS6–AS7)
- [X] T074 [P] [US2] Security spec `plugins/discourse-community-links/spec/security/reference_policy_spec.rb`: deliveries referencing a local topic/post never sent on this bridge, a PM, a topic on another bridge, or a topic now outside the tree are refused with `unknown_reference`/`pm_reference`/`other_bridge`/`out_of_tree` and the targets are unchanged (FR-016, FR-021, SC-005)
- [X] T075 [P] [US2] Service spec `plugins/discourse-community-links/spec/services/inbound/content_policy_spec.rb`: block watched word → `blocked_word`, no post; over `max_post_length` → `too_long`; over `max_mentions_per_post` → `too_many_mentions`; TL0 rate/slow-mode/min-length/new-user-link limits do not apply (FR-024)
- [X] T076 [P] [US2] Service specs `plugins/discourse-community-links/spec/services/inbound/{create_topic,create_post,edit_post,update_topic_status,resolve_category_path,import_uploads}_spec.rb`: local copy + mapping rows created; reply appended in posting order to the tracked topic wherever it sits in the tree (FR-026); topic author, replied-to user and watchers notified (US2 AS4, FR-023); `cooked` ignored and content cooked locally (FR-025); title/body/tag edits and closed/pinned/unlisted/archived applied (AS5); missing subcategory created with root permissions, capped at 20, then filed in root (FR-014); uploads stored locally owned by the attributed user and raw rewritten to `upload://`, redirect to an unlisted host or internal unapproved host refused with original URL kept and a warning recorded (FR-029–FR-032)
- [X] T077 [P] [US2] Service spec `plugins/discourse-community-links/spec/services/identity/find_or_create_shadow_spec.rb`: one shadow per (link, remote user); username `<partner-username>.<handle>` sanitised with numeric suffix on collision; staged, inactive, `.invalid` email, no groups, emails never; cannot log in; `unstage!` raises (FR-033, US3 AS1)
- [X] T078 [P] [US2] Request spec `plugins/discourse-community-links/spec/requests/deliveries_spec.rb`: authentication cases (`-e "authentication"` group per quickstart.md), batch > 50 or body > 1 MB → 422/413, `202 {results}` with `accepted`/`duplicate`/`refused`, `direction` and `bridge_paused` refusals, 429 with `Retry-After` above the per-link rate limit
- [X] T079 [P] [US2] Request specs `plugins/discourse-community-links/spec/requests/bridges_controller_spec.rb` and `plugins/discourse-community-links/spec/requests/partner_bridges_spec.rb` for every bridge-manager endpoint of contracts/local-api.md and partner endpoints of contracts/partner-protocol.md §5–§6
- [X] T080 [P] [US2] Job specs `plugins/discourse-community-links/spec/jobs/deliver_outbound_spec.rb`, `apply_inbound_spec.rb`, `retry_deliveries_spec.rb`, `backfill_spec.rb`, `prune_deliveries_spec.rb`: per-link mutex and queue order; batch ≤ 50; backoff 1 min → 6 h; 7-day expiry → `failed`/`expired`; out-of-order sequence waits; missing parent retried 10 × 30 s then `failed` (`parent_missing`); duplicates ignored; backfill takes the configured number of latest non-archived, non-unlisted topics only when direction allows sending (FR-017, FR-027); rows older than 30 days pruned
- [X] T081 [P] [US2] Serializer spec `plugins/discourse-community-links/spec/serializers/post_serializer_spec.rb`: `community_link_via` present only for remote-origin mirrored posts; topic view preloads it without N+1 (`track_sql_queries`)
- [X] T082 [P] [US2] System spec `plugins/discourse-community-links/spec/system/category_bridges_spec.rb` with page object `plugins/discourse-community-links/spec/system/page_objects/pages/category_community_links_tab.rb`: share a category with a partner (stubbed offered categories), accept a proposal, pause/resume; via badge visible on a mirrored post
- [X] T083 [P] [US2] QUnit tests `plugins/discourse-community-links/test/javascripts/components/via-badge-test.gjs` and `plugins/discourse-community-links/test/javascripts/components/category-bridges-tab-test.gjs`

### Implementation for User Story 2

- [X] T084 [P] [US2] Implement `plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb` (`can_manage_community_link_bridge?(category)` per research R14) and prepend it to `Guardian` in `plugins/discourse-community-links/plugin.rb`
- [X] T085 [P] [US2] Implement `plugins/discourse-community-links/lib/discourse_community_links/category_tree.rb`: `bridge_for(topic)` (mapping row first, else nearest ancestor with a live bridge), `in_tree?(bridge, category)`, `restricted?(root, sub)` per research R12 honouring `data-model.md › CommunityLinkBridge.opted_in_category_ids`, `path_for(bridge, category)` (slugs relative to root)
- [X] T086 [US2] Implement `Bridges::ListOfferedCategories` (partner side) in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/list_offered_categories.rb` (`Category.secured(Guardian.new)`, excluding uncategorized, fields of contracts/partner-protocol.md §5) and `Bridges::FetchOfferedCategories` (local side, signed call, cached 5 min per link) in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/fetch_offered_categories.rb` (FR-011)
- [X] T087 [US2] Implement `Bridges::Propose` in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/propose.rb`: contract `link_id`, `partner_category_id`, `direction` (`data-model.md › CommunityLinkBridge.partner_category_id`, `CommunityLinkBridge.direction`; `partner_category_name` taken from the offered list per `CommunityLinkBridge.partner_category_name`); policies manager + active link + bridge validations (T033); creates the `proposed` bridge with `uuid`, `proposed_locally: true` (`data-model.md › CommunityLinkBridge.uuid`, `CommunityLinkBridge.proposed_locally`), the staff-visible owner-less group `community_link_mods_<bridge_id>` and its `CategoryModerationGroup` row (`CommunityLinkBridge.partner_moderators_group_id`, FR-038); signs `POST /community-links/bridges`; `log_custom("community_link_bridge_proposed")` (FR-010, FR-018)
- [X] T088 [US2] Implement `Bridges::ReceiveProposal` in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/receive_proposal.rb`: `target_category_id` must be in `ListOfferedCategories` else `category_not_offered`; stores the bridge `proposed`, `proposed_locally: false`, inverted direction, with its partner moderators group (FR-011, FR-038)
- [X] T089 [US2] Implement `Bridges::Accept` in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/accept.rb` (only when `proposed_locally` is false; manager policy for the local category; signs `POST /community-links/bridges/:uuid/accept`; sets `active`, `accepted_at`; enqueues `Backfill`; logs) and `Bridges::ReceiveChange` in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/receive_change.rb` (partner accept / pause / resume / remove by uuid; unknown or removed → `bridge_gone`) (FR-012, FR-015)
- [X] T090 [US2] Implement `Bridges::Update` in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/update.rb` (pause/resume with `paused_at`, signed `PUT`; `opted_in_category_ids` limited to restricted subcategories of the root per `data-model.md › CommunityLinkBridge.opted_in_category_ids`; logs `paused`/`resumed`/`subcategories_updated`) and `Bridges::Remove` in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/remove.rb` (signed `DELETE`, status removed, deletes the group's `CategoryModerationGroup` row and the group, cancels queued outbound rows; logs) (FR-013, FR-015, FR-018)
- [X] T091 [P] [US2] Implement `Bridges::ListForCategory` in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/list_for_category.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/community_link_bridge_serializer.rb` (shape of contracts/local-api.md `GET /categories/:category_id/bridges.json`)
- [X] T092 [US2] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/bridges_controller.rb` and routes under `/community-links` in `plugins/discourse-community-links/config/routes.rb` for list, offered categories, propose, accept, update and remove (201/204 per contracts/local-api.md)
- [X] T093 [US2] Add partner actions `offered_categories`, `create_bridge`, `accept_bridge`, `update_bridge`, `destroy_bridge` to `plugins/discourse-community-links/app/controllers/discourse_community_links/partner_controller.rb` and `plugins/discourse-community-links/config/routes.rb` (contracts/partner-protocol.md §5–§6)
- [X] T094 [P] [US2] Implement `Outbound::SerializeEvent` in `plugins/discourse-community-links/app/services/discourse_community_links/outbound/serialize_event.rb` for `topic_created`, `post_created`, `post_edited`, `topic_status` per contracts/partner-protocol.md "Events": raw only (never `cooked`), title, tags, `category_path`, Author object without `email_key` (added in US3), `reply_to` PostRef, upload descriptors with absolute sender URLs
- [X] T095 [US2] Implement `Outbound::Capture` in `plugins/discourse-community-links/app/services/discourse_community_links/outbound/capture.rb` per research R6: skip when `applying_inbound?` or unavailable; resolve the bridge via `CategoryTree`; exclusion filter (FR-020); create the local-origin `CommunityLinkTopic`/`CommunityLinkPost` row on first send only (`data-model.md › CommunityLinkTopic.origin`, `CommunityLinkTopic.origin_topic_id`, `CommunityLinkPost.origin_post_id`); insert an outbound delivery with `delivery_uuid`, `event`, `topic_key`, `sequence` from `data-model.md › CommunityLinkTopic.next_outbound_sequence`, `queued_at` (`data-model.md › CommunityLinkDelivery.delivery_uuid`, `CommunityLinkDelivery.event`, `CommunityLinkDelivery.topic_key`, `CommunityLinkDelivery.payload`, `CommunityLinkDelivery.queued_at`); enqueue `DeliverOutbound` after commit
- [X] T096 [US2] Hook `on(:post_created)`, `on(:post_edited)`, `on(:topic_status_updated)` (and tag/title change events) to `Outbound::Capture` in `plugins/discourse-community-links/plugin.rb`
- [X] T097 [US2] Implement `Jobs::CommunityLinks::DeliverOutbound` in `plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outbound.rb`: `DistributedMutex` per link; skip when unavailable (rows stay queued); sends queued rows of unpaused bridges in id order, ≤ 50 per request; maps `results` to `sent`/`failed`/`last_error`; `bridge_paused` keeps the row queued; 429/5xx → `next_attempt_at` from `CommunityLinkDelivery.backoff_for` without counting 429 as an attempt (`data-model.md › CommunityLinkDelivery.attempts`, `CommunityLinkDelivery.next_attempt_at`, `CommunityLinkDelivery.last_error`); updates `data-model.md › CommunityLink.last_success_out_at`
- [X] T098 [P] [US2] Implement scheduled `plugins/discourse-community-links/app/jobs/scheduled/community_links/retry_deliveries.rb` (every minute; re-enqueues due rows; marks outbound rows with `queued_at < now - 7 days` not yet sent as `failed`/`expired`) and `plugins/discourse-community-links/app/jobs/scheduled/community_links/prune_deliveries.rb` (daily; deletes rows older than 30 days) per data-model.md "CommunityLinkDelivery › Retention / Expiry"
- [X] T099 [US2] Implement `Inbound::ReceiveBatch` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/receive_batch.rb` and partner action `POST /community-links/deliveries` in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner_controller.rb`: ≤ 50 deliveries; per-delivery bridge lookup by uuid (`unknown_bridge`/`bridge_gone`/`bridge_paused`/`direction`); insert `direction: in`, `status: received` with dedupe on `(community_link_id, direction, delivery_uuid)` → `duplicate`; ignore `cooked`; charge the rate limiter per delivery; respond 202 `{results}`; enqueue `ApplyInbound(link_id, topic_key)` (FR-022, FR-027)
- [X] T100 [P] [US2] Implement `Inbound::ReferencePolicy` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/reference_policy.rb`: resolves TopicRef/PostRef only via this bridge's `CommunityLinkTopic`/`CommunityLinkPost` rows (`origin: "receiver"` → local-origin rows; `"sender"` → remote-origin rows); never `Topic.find`; refuses PMs, out-of-tree topics and topics on another bridge (FR-016, FR-021)
- [X] T101 [P] [US2] Implement `Inbound::ContentPolicy` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/content_policy.rb` (`WordWatcher#should_block?`, `max_post_length`, `max_mentions_per_post`, explicit because staged authors skip `PostValidator`) (FR-024, research R8.3)
- [X] T102 [P] [US2] Implement `Inbound::ResolveCategoryPath` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/resolve_category_path.rb` (slug walk under the root limited by `max_category_nesting`; creates missing subcategories as system inheriting the root's `category_groups`; appends to `data-model.md › CommunityLinkBridge.auto_created_category_ids` until its cap, then files in the root) (FR-014)
- [X] T103 [P] [US2] Implement `Inbound::ImportUploads` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/import_uploads.rb`: `FileHelper.download(url, follow_redirect: true, max_file_size:)` inside `FinalDestination.with_url_policy(HostPolicy.for(link))` and `SSRFDetector.with_additional_allowed_hosts(approved hosts)`; size = min(`community_links_max_upload_size_mb`, core attachment/image limits); `UploadCreator#create_for(attributed_user.id)`; rewrite raw to `upload://<short_url>`; failures keep the original URL and append to `data-model.md › CommunityLinkDelivery.warnings` (FR-029–FR-032, research R16)
- [X] T104 [US2] Implement `plugins/discourse-community-links/lib/discourse_community_links/user_extension.rb` (`User#unstage!` raises for shadow identities) and prepend it in `plugins/discourse-community-links/plugin.rb`; implement `Identity::FindOrCreateShadow` in `plugins/discourse-community-links/app/services/discourse_community_links/identity/find_or_create_shadow.rb` per research R10 (staged, inactive, approved, TL0, `.invalid` email, email levels never, `UserNameSuggester.suggest("#{username}.#{link.handle}")`, name truncated to `max_name_length`, avatar via `ImportUploads`) and `Identity::ResolveAuthor` in `plugins/discourse-community-links/app/services/discourse_community_links/identity/resolve_author.rb` (upsert the remote author by `data-model.md › CommunityLinkRemoteAuthor.remote_user_id`, store sanitised `CommunityLinkRemoteAuthor.remote_username`, `CommunityLinkRemoteAuthor.remote_name`, `CommunityLinkRemoteAuthor.remote_profile_url`, `CommunityLinkRemoteAuthor.last_seen_at`, and `CommunityLinkRemoteAuthor.partner_says_moderator` from `is_moderator`; return `attributed_user`) (FR-033)
- [X] T105 [US2] Implement `Inbound::CreateTopic` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/create_topic.rb`: policies link/bridge active + direction; `ResolveCategoryPath`; `ResolveAuthor`; `ImportUploads`; `ContentPolicy`; `PostCreator` with `skip_validations: true, skip_guardian: true` inside `applying_inbound`; writes remote-origin `CommunityLinkTopic` (`origin_topic_id`, `partner_topic_id`) and `CommunityLinkPost` (`remote_author_id`) rows in the same transaction (FR-019, FR-023–FR-025)
- [X] T106 [US2] Implement `Inbound::CreatePost` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/create_post.rb`: topic via `ReferencePolicy`; `reply_to` via `CommunityLinkPost`; missing parent → retryable `parent_missing`; appended to the tracked local topic (FR-026); same author/content/upload pipeline as T105
- [X] T107 [US2] Implement `Inbound::EditPost` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/edit_post.rb` (`PostRevisor` with `bypass_rate_limiter: true`; raw, title, tags, `category_path` within the tree via `ResolveCategoryPath`; content and upload pipeline) and `Inbound::UpdateTopicStatus` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/update_topic_status.rb` (`TopicStatusUpdater` as the actor's attributed user, `skip_guardian` only after bridge and reference policies pass) (FR-019, US2 AS5)
- [X] T108 [US2] Implement `Jobs::CommunityLinks::ApplyInbound` in `plugins/discourse-community-links/app/jobs/regular/community_links/apply_inbound.rb`: `DistributedMutex` per `(link, topic_key)`; applies `received` rows in `sequence` order against `data-model.md › CommunityLinkTopic.last_applied_sequence`; dispatches `event` to the `Inbound::*` service; predecessor missing / `parent_missing` → reschedule in 30 s up to 10 times then `failed`; refusals → `failed` with the refusal code; success → `applied`, `applied_at`, payload pruned to `{}`; updates `data-model.md › CommunityLink.last_success_in_at`; skips when unavailable (FR-027, research R7)
- [X] T109 [US2] Implement `Jobs::CommunityLinks::Backfill` in `plugins/discourse-community-links/app/jobs/regular/community_links/backfill.rb`: when the bridge sends, captures the `community_links_backfill_topics` most recent topics in the tree (open or closed; not archived, unlisted or PM) and their visible posts in order via `Outbound::Capture`; sets `backfill_completed_at` (FR-017)
- [X] T110 [US2] Add `add_to_serializer(:post, :community_link_via)` (`{title, base_url}` for remote-origin rows) with `TopicView.on_preload` preloading `CommunityLinkPost` rows, and `add_to_serializer(:category, :can_manage_community_link_bridges)` in `plugins/discourse-community-links/plugin.rb` (FR-037, plan constraint "No N+1")
- [X] T111 [P] [US2] Create `plugins/discourse-community-links/assets/javascripts/discourse/model-types.ts` augmenting `PostFields` (`community_link_via?: {title: string; base_url: string}`) and `CategoryFields` (`can_manage_community_link_bridges?: boolean`) per docs/developer-guides/docs/03-code-internals/27-types.md (CLAUDE.md "Model types follow the server")
- [X] T112 [P] [US2] Implement `plugins/discourse-community-links/assets/javascripts/discourse/components/via-badge.gjs` (small badge linking to the partner base URL) and render it near the poster name via the value transformer/outlet of `frontend/discourse/app/components/post/meta-data/poster-name.gjs`, registered in `plugins/discourse-community-links/assets/javascripts/discourse/initializers/community-links.gjs`
- [X] T113 [US2] Implement `plugins/discourse-community-links/assets/javascripts/discourse/components/category-bridges-tab.gjs` (bridges list with status and direction; "Share with a partner": link select → offered category select → direction radio; Accept / Pause / Resume / Remove; restricted subcategory opt-in checkboxes) and register it with `api.registerEditCategoryTab` in `plugins/discourse-community-links/assets/javascripts/discourse/initializers/community-links.gjs`, visible only when `can_manage_community_link_bridges`
- [X] T114 [US2] Add US2 client strings to `plugins/discourse-community-links/config/locales/client.en.yml`, server refusal/notice strings to `plugins/discourse-community-links/config/locales/server.en.yml`, and `.community-links-via-badge`, `.community-links-bridges-tab__*` BEM styles to `plugins/discourse-community-links/assets/stylesheets/community-links.scss`

**Checkpoint**: Bridged categories mirror both ways with shadow attribution; US1 + US2 together are the full P1 scope.

---

## Phase 5: User Story 3 - Members active on both sites keep a single identity (Priority: P2)

**Goal**: A person with accounts on both sites confirms, once per link, that the partner account is theirs; later (and past) mirrored posts are attributed to the local account; decline and disconnect work; shadows show a "Member of <partner>" note.

**Independent Test**: Post from A as a user with no account on B → shadow on B. Post from A as a user whose verified email matches an eligible B account → post stays on the shadow and the B user gets one prompt; after confirming, earlier and later posts are attributed to the local account; declining stops prompts; disconnecting reverts future posts to the shadow; staff never get an automatic prompt.

### Tests for User Story 3 ⚠️

- [X] T115 [P] [US3] Service specs `plugins/discourse-community-links/spec/services/identity/{resolve_author,prompt_local_user,confirm,decline,disconnect,request_manual_connect,list_mine}_spec.rb`: single prompt per (link, remote user); staff/staged/inactive/unconfirmed-email users never auto-prompted; only the prompted user can confirm; confirm reassigns; declined never re-prompted; disconnect (user or admin) reverts future attribution; manual connect creates `prompted` only if the partner author exists (US3 AS2–AS5, FR-034, FR-036)
- [X] T116 [P] [US3] Spec `plugins/discourse-community-links/spec/lib/email_key_spec.rb` and job specs `plugins/discourse-community-links/spec/jobs/refresh_email_keys_spec.rb`, `plugins/discourse-community-links/spec/jobs/reassign_shadow_posts_spec.rb`: the same email yields different keys on two links; keys only for verified emails; keys rebuilt after rotation and email change; reassignment moves only that shadow's posts on that link (FR-035)
- [X] T117 [P] [US3] Request spec `plugins/discourse-community-links/spec/requests/identities_controller_spec.rb` (current-user endpoints and admin `DELETE /admin/plugins/discourse-community-links/identities/:id.json`) and system spec `plugins/discourse-community-links/spec/system/identity_confirmation_spec.rb` (notification → preferences → Confirm)

### Implementation for User Story 3

- [X] T118 [US3] Implement `plugins/discourse-community-links/lib/discourse_community_links/email_key.rb`: `EmailKey.for(link, email)` = hex `HMAC-SHA256(link.derived_key("email-match"), email.downcase)`; `eligible?(user)` (active, not staged, not staff, confirmed primary email) per data-model.md "CommunityLinkRemoteAuthor" eligibility (FR-035)
- [X] T119 [US3] Add `email_key` to the Author object in `plugins/discourse-community-links/app/services/discourse_community_links/outbound/serialize_event.rb`, only when the author's primary email is confirmed (contracts/partner-protocol.md "Common objects")
- [X] T120 [US3] Implement `Jobs::CommunityLinks::RefreshEmailKeys` in `plugins/discourse-community-links/app/jobs/regular/community_links/refresh_email_keys.rb` (rebuilds `data-model.md › CommunityLinkEmailKey.email_key` rows for eligible users per link with `find_each`; enqueued on link activation and secret rotation) and hook `on(:user_updated)` / email-change events in `plugins/discourse-community-links/plugin.rb` to refresh one user's rows
- [X] T121 [US3] Extend `Identity::ResolveAuthor` in `plugins/discourse-community-links/app/services/discourse_community_links/identity/resolve_author.rb`: store `data-model.md › CommunityLinkRemoteAuthor.email_key`; when `connection_state` is `none` and the key matches an eligible user's `CommunityLinkEmailKey`, call `PromptLocalUser`; attribute to `local_user` only when `confirmed` (FR-034)
- [X] T122 [US3] Implement `Identity::PromptLocalUser` in `plugins/discourse-community-links/app/services/discourse_community_links/identity/prompt_local_user.rb` (one `Notification.types[:custom]` "Is this you on %{partner}?" linking to `/u/:username/preferences/community-links`; sets `data-model.md › CommunityLinkRemoteAuthor.connection_state` to `prompted` and records the candidate user) 
- [X] T123 [US3] Implement `Identity::Confirm` in `plugins/discourse-community-links/app/services/discourse_community_links/identity/confirm.rb` (only the prompted user; sets `data-model.md › CommunityLinkRemoteAuthor.local_user_id` and `confirmed`, respecting the unique confirmed-per-link index; enqueues reassignment) and `Jobs::CommunityLinks::ReassignShadowPosts` in `plugins/discourse-community-links/app/jobs/regular/community_links/reassign_shadow_posts.rb` (`PostOwnerChanger` for that remote author's `CommunityLinkPost` rows on that link only)
- [X] T124 [P] [US3] Implement `Identity::Decline`, `Identity::Disconnect` (current user or admin; clears `local_user_id`, sets `disconnected`; past posts not moved back per plan decision 6), `Identity::RequestManualConnect` (staff; contract `link_id`, `remote_username` per `data-model.md › CommunityLinkRemoteAuthor.remote_username`) and `Identity::ListMine` in `plugins/discourse-community-links/app/services/discourse_community_links/identity/{decline,disconnect,request_manual_connect,list_mine}.rb`
- [X] T125 [US3] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/identities_controller.rb` and routes under `/community-links/identities` plus the admin `DELETE /identities/:id.json` in `AdminLinksController`/`plugins/discourse-community-links/config/routes.rb` (responses per contracts/local-api.md)
- [X] T126 [US3] Add `add_to_serializer(:user_card, :community_link_member_of)` (`{title, profile_url}` for shadow identities) in `plugins/discourse-community-links/plugin.rb` and augment `UserFields` in `plugins/discourse-community-links/assets/javascripts/discourse/model-types.ts`
- [X] T127 [P] [US3] Implement profile note connectors `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-card-after-username/community-link-member-of.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-profile-primary/community-link-member-of.gjs` ("Member of %{partner}" linking to the remote profile) (FR-033)
- [X] T128 [US3] Implement the preferences page: `plugins/discourse-community-links/assets/javascripts/discourse/preferences-community-links-route-map.js` (`resource: "user.preferences"`), `plugins/discourse-community-links/assets/javascripts/discourse/routes/preferences-community-links.js`, `plugins/discourse-community-links/assets/javascripts/discourse/templates/preferences-community-links.gjs`, `plugins/discourse-community-links/assets/javascripts/discourse/components/identity-prompts.gjs` (pending prompts Confirm / Decline, confirmed Disconnect, staff manual request form in FormKit) and `api.addUserNavSidebarLink("preferences", …)` in `plugins/discourse-community-links/assets/javascripts/discourse/initializers/community-links.gjs`, following `plugins/discourse-rewind`
- [X] T129 [US3] Add US3 strings (notification text, preferences labels) to `plugins/discourse-community-links/config/locales/client.en.yml` / `server.en.yml` and `.community-links-identity-prompts__*` styles to `plugins/discourse-community-links/assets/stylesheets/community-links.scss`

**Checkpoint**: Identity linking works on top of US2 without changing the shadow fallback.

---

## Phase 6: User Story 4 - Moderation travels across the bridge (Priority: P2)

**Goal**: Close/pin/unlist/archive (attributed to the acting moderator), delete, recover, moves within the tree and flags mirror both ways; resolving a flag on one side resolves it on the other; partner moderators group membership is locally controlled.

**Independent Test**: With an active bridge, close and delete a mirrored topic/post on each side and verify the other side follows with "via" attribution; flag a mirrored post on one side, verify review items on both sides, resolve on the other side and verify both resolved; moderation deliveries for non-mirrored topics are refused; the partner cannot change group membership.

### Tests for User Story 4 ⚠️

- [X] T130 [P] [US4] Service specs `plugins/discourse-community-links/spec/services/inbound/{delete_post,recover_post,move_topic,flag,resolve_flag}_spec.rb` and an attribution case in `plugins/discourse-community-links/spec/services/inbound/update_topic_status_spec.rb`: actions applied as the actor's mapped identity with the via marker on the small-action post; first-post delete/recover deletes/recovers the topic; flag creates a `ReviewableFlaggedPost` by the system user with the partner reason and mapping row; resolution transitions the linked reviewable (US4 AS1–AS3, FR-040, FR-041)
- [X] T131 [P] [US4] Security spec `plugins/discourse-community-links/spec/security/moderation_reference_spec.rb`: delete/close/move/flag deliveries targeting local-only topics in the same category, PMs or another bridge's topics are refused and recorded as failed (US4 AS4)
- [X] T132 [P] [US4] Service specs `plugins/discourse-community-links/spec/services/bridges/{list_partner_moderators,update_partner_moderators}_spec.rb` and capture cases in `plugins/discourse-community-links/spec/services/outbound/capture_spec.rb`: only confirmed connections on this link can be added; non-managers refused; `partner_says_moderator` only appears as a suggestion; delete/recover/move/flag/reviewable transitions produce outbound rows (US4 AS5, FR-039)

### Implementation for User Story 4

- [X] T133 [US4] Extend `Outbound::SerializeEvent` in `plugins/discourse-community-links/app/services/discourse_community_links/outbound/serialize_event.rb` with `post_deleted`, `post_recovered`, `topic_moved`, `flag_created`, `flag_resolved` and an `actor` Author on `topic_status`, per contracts/partner-protocol.md "Events"
- [X] T134 [US4] Hook `on(:post_destroyed)`, `on(:post_recovered)`, `on(:topic_trashed)`, `on(:topic_recovered)`, `on(:topic_category_changed)` (moves within the tree), `on(:flag_created)` and `on(:reviewable_transitioned_to)` (only for reviewables with a `CommunityLinkReviewable` row) to `Outbound::Capture` in `plugins/discourse-community-links/plugin.rb`; store the local-origin `CommunityLinkReviewable` row on outbound flags (`data-model.md › CommunityLinkReviewable.reviewable_id`, `CommunityLinkReviewable.origin`)
- [X] T135 [P] [US4] Implement `Inbound::DeletePost` and `Inbound::RecoverPost` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/delete_post.rb` and `recover_post.rb` (`PostDestroyer` as the actor's attributed user, `skip_guardian` after bridge and reference policies)
- [X] T136 [P] [US4] Implement `Inbound::MoveTopic` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/move_topic.rb` for `topic_moved` within the tree (`ResolveCategoryPath`, refuses targets outside the bridged tree)
- [X] T137 [P] [US4] Implement `Inbound::Flag` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/flag.rb` (`ReviewableFlaggedPost.needs_review!(target:, created_by: Discourse.system_user, reviewable_by_moderator: true)` + `add_score(..., reason: "community_links_partner_flag")`; stores `data-model.md › CommunityLinkReviewable.partner_reviewable_id` with remote origin) and `Inbound::ResolveFlag` in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/resolve_flag.rb` (`agreed` → `:agree_and_keep`, `disagreed` → `:disagree`, `ignored` → `:ignore_and_do_nothing`, as the system user inside `applying_inbound`) (research R11)
- [X] T138 [US4] Register the new events in the dispatcher of `plugins/discourse-community-links/app/jobs/regular/community_links/apply_inbound.rb` and mark small-action posts created by inbound moderation with the via marker so `community_link_via` renders on them (US4 AS1)
- [X] T139 [US4] Implement `Bridges::ListPartnerModerators` and `Bridges::UpdatePartnerModerators` in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/list_partner_moderators.rb` and `update_partner_moderators.rb` (manager policy; every username must have a `confirmed` `CommunityLinkRemoteAuthor` on this link; suggestions from `data-model.md › CommunityLinkRemoteAuthor.partner_says_moderator`; group membership changed only here; logs) and add the two endpoints to `plugins/discourse-community-links/app/controllers/discourse_community_links/bridges_controller.rb` and `plugins/discourse-community-links/config/routes.rb` (FR-039)
- [X] T140 [US4] Implement `plugins/discourse-community-links/assets/javascripts/discourse/components/partner-moderators.gjs` (user chooser limited to confirmed connections, suggestions list) inside `category-bridges-tab.gjs`, with strings in `plugins/discourse-community-links/config/locales/client.en.yml` and `.community-links-partner-moderators__*` styles

**Checkpoint**: Moderation is consistent across both sites; partner never gains local moderation rights.

---

## Phase 7: User Story 5 - Unlink and pause cleanly (Priority: P2)

**Goal**: After link or bridge removal nothing crosses; mirrored topics remain readable with a "shared until" notice on both sites; partner "gone" answers stop sending; topics moved out of the tree are closed on the partner; paused queues expire after 7 days.

**Independent Test**: Remove an active link with queued deliveries in both directions; verify nothing further is sent or applied on either side, notices appear on mirrored topics on both sites, and content stays readable; local members can keep replying locally.

### Tests for User Story 5 ⚠️

- [X] T141 [P] [US5] Extend `plugins/discourse-community-links/spec/services/links/remove_spec.rb`, `plugins/discourse-community-links/spec/services/links/receive_removal_spec.rb` and `plugins/discourse-community-links/spec/services/bridges/remove_spec.rb`: `shared_until` set on every mirrored topic; queued inbound rows not applied afterwards (US5 AS1, AS3, SC-004)
- [X] T142 [P] [US5] Extend `plugins/discourse-community-links/spec/jobs/deliver_outbound_spec.rb` and `plugins/discourse-community-links/spec/jobs/retry_deliveries_spec.rb`: `link_gone` → link removed locally; `bridge_gone` → bridge removed; rows on a bridge paused > 7 days become `failed`/`expired` and only unexpired rows are delivered on resume (US5 AS4, US2 AS9)
- [X] T143 [P] [US5] Specs `plugins/discourse-community-links/spec/services/inbound/topic_left_tree_spec.rb` and capture cases in `plugins/discourse-community-links/spec/services/outbound/capture_spec.rb`: move out sends `topic_left_tree` once and nothing afterwards; partner copy closed with notice and `out_of_tree_at` set; move back sends `topic_reentered_tree` and resumes (FR-028)
- [X] T144 [P] [US5] Serializer spec `plugins/discourse-community-links/spec/serializers/topic_view_serializer_spec.rb` (`community_link_shared_until`) and QUnit test `plugins/discourse-community-links/test/javascripts/components/shared-until-notice-test.gjs`

### Implementation for User Story 5

- [X] T145 [US5] Set `data-model.md › CommunityLinkTopic.shared_until` with `update_all` for all of a bridge's topic rows in `Links::Remove`, `Links::ReceiveRemoval`, `Bridges::Remove` and `Bridges::ReceiveChange` (`plugins/discourse-community-links/app/services/discourse_community_links/links/remove.rb`, `links/receive_removal.rb`, `bridges/remove.rb`, `bridges/receive_change.rb`)
- [X] T146 [US5] Handle `link_gone` / `bridge_gone` responses in `plugins/discourse-community-links/lib/discourse_community_links/partner_client.rb` callers (`plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outbound.rb`): mark the link or bridge removed locally via `Links::ReceiveRemoval` / `Bridges::ReceiveChange` semantics and stop sending (US5 AS4)
- [X] T147 [US5] Make `plugins/discourse-community-links/app/jobs/regular/community_links/apply_inbound.rb` re-check link and bridge status before each row and mark rows of removed links/bridges `cancelled` (SC-004)
- [X] T148 [US5] Extend `Outbound::Capture` and `Outbound::SerializeEvent` (`plugins/discourse-community-links/app/services/discourse_community_links/outbound/capture.rb`, `serialize_event.rb`) for `topic_left_tree` (sent once, then nothing while `data-model.md › CommunityLinkTopic.out_of_tree_at` is set) and `topic_reentered_tree` (clears it)
- [X] T149 [US5] Handle `topic_left_tree` (close the copy, post a translated notice, set `out_of_tree_at`) and `topic_reentered_tree` (clear it, move via `ResolveCategoryPath`) in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/move_topic.rb` and register both in the `ApplyInbound` dispatcher (FR-028)
- [X] T150 [US5] Extend `plugins/discourse-community-links/app/jobs/scheduled/community_links/retry_deliveries.rb` so rows of paused bridges are held (not sent) and expire after 7 days from `queued_at`, and `Bridges::Update` resume enqueues `DeliverOutbound` (FR-015, US2 AS9)
- [X] T151 [US5] Add `add_to_serializer(:topic_view, :community_link_shared_until)` (`{title, date}`; plus out-of-tree flag) in `plugins/discourse-community-links/plugin.rb` and augment `TopicFields` in `plugins/discourse-community-links/assets/javascripts/discourse/model-types.ts`
- [X] T152 [P] [US5] Implement `plugins/discourse-community-links/assets/javascripts/discourse/components/shared-until-notice.gjs` and connector `plugins/discourse-community-links/assets/javascripts/discourse/connectors/topic-above-posts/community-links-shared-until.gjs` ("This conversation was shared with %{partner} until %{date}"; "This topic was moved out of the shared category"), strings in `plugins/discourse-community-links/config/locales/client.en.yml`, `.community-links-shared-until` styles

**Checkpoint**: Unlinking and pausing are clean and verifiable on both sides.

---

## Phase 8: User Story 6 - Admin visibility into link activity (Priority: P3)

**Goal**: Link list shows last successful delivery per direction; per-link activity page shows per-day in/out counts, failures with errors, and median latency over 30 days.

**Independent Test**: Fabricate successful and failed deliveries for a link and verify the list and activity page show correct counts, last-success times, errors and median latency.

### Tests for User Story 6 ⚠️

- [X] T153 [P] [US6] Service spec `plugins/discourse-community-links/spec/services/links/activity_spec.rb` and list cases in `plugins/discourse-community-links/spec/services/links/list_spec.rb`: per-day counts by direction, failures with error and attempts, `median_latency_ms` from `applied_at - queued_at`, only the last 30 days; `last_success_in_at` / `last_success_out_at` shown (US6 AS1–AS2, FR-043)
- [X] T154 [P] [US6] QUnit test `plugins/discourse-community-links/test/javascripts/components/link-activity-test.gjs` and a system case in `plugins/discourse-community-links/spec/system/admin_links_spec.rb` for the activity page

### Implementation for User Story 6

- [X] T155 [US6] Implement `Links::Activity` in `plugins/discourse-community-links/app/services/discourse_community_links/links/activity.rb` (grouped counts by `date_trunc('day')` and `data-model.md › CommunityLinkDelivery.direction`; failures from `CommunityLinkDelivery.status` failed with `CommunityLinkDelivery.last_error`, `CommunityLinkDelivery.attempts`; `percentile_cont(0.5)` latency; 30-day window) and the `activity` action/route in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin_links_controller.rb` / `plugins/discourse-community-links/config/routes.rb`
- [X] T156 [P] [US6] Implement `plugins/discourse-community-links/assets/javascripts/discourse/components/link-activity.gjs` (`d-table` per-day in/out, failures list with event, error, attempts and time, median latency) and its route/template `…-links-activity` under `plugins/discourse-community-links/assets/javascripts/discourse/routes/` and `templates/admin-plugins/show/`
- [X] T157 [US6] Add "Last received" / "Last sent" columns to `plugins/discourse-community-links/assets/javascripts/discourse/components/link-list.gjs` and US6 strings to `plugins/discourse-community-links/config/locales/client.en.yml`

**Checkpoint**: All user stories are independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Security sweep, performance, docs and quality gates across all stories

- [X] T158 [P] Security sweep spec `plugins/discourse-community-links/spec/security/partner_boundaries_spec.rb`: no endpoint exposes secrets; removed-link deliveries refused with any claimed `queued_at`; shadows cannot log in or gain groups/flag rights; partner cannot add group members; offered categories never include private categories; all partner endpoints return 503 when category group moderation is turned off after enabling (SC-004, SC-005, FR-022, FR-031, FR-042)
- [X] T159 [P] Multisite spec `plugins/discourse-community-links/spec/lib/multisite_spec.rb`: `site_id` and secret-encryption keys differ per `current_db`
- [X] T160 [P] Load sanity spec `plugins/discourse-community-links/spec/jobs/inbound_throughput_spec.rb`: 1200 deliveries across many topics are accepted within the rate limit and applied without cross-topic mutex contention (SC-007)
- [X] T161 Verify translatable, sentence-case strings and no hard-coded text across `plugins/discourse-community-links/assets/javascripts/discourse/**` and `plugins/discourse-community-links/config/locales/*.en.yml` (FR-044)
- [X] T162 Update `plugins/discourse-community-links/README.md` with admin setup steps (enable category group moderation first, approve internal hosts, HTTPS on 443) from quickstart.md §2
- [X] T163 Run `pnpm lint:types` and fix `plugins/discourse-community-links/assets/javascripts/discourse/model-types.ts` and any typed callers
- [X] T164 Run `bin/lint --fix` on all changed files (`lib/final_destination/ssrf_detector.rb`, `spec/lib/final_destination/ssrf_detector_spec.rb`, `plugins/discourse-community-links/**`)
- [X] T165 Run quickstart.md §1 validation: `LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec`, `bin/rspec spec/lib/final_destination/ssrf_detector_spec.rb`, `bin/qunit plugins/discourse-community-links/test/javascripts`, and record results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational; needs an active link, so its specs fabricate active links (independent of US1 code). End-to-end it follows US1
- **US3 (Phase 5)**: Depends on US2 (extends `ResolveAuthor`, `SerializeEvent`)
- **US4 (Phase 6)**: Depends on US2 (capture, inbound pipeline, partner moderators group created by `Bridges::Propose`); confirmed-only membership uses US3 connections but its specs fabricate `confirmed` rows
- **US5 (Phase 7)**: Depends on US1 (`Links::Remove`) and US2 (capture, delivery jobs); `MoveTopic` file is shared with US4 — do T136 before T149
- **US6 (Phase 8)**: Depends on US1 (admin UI) and on delivery rows from US2 (its specs fabricate them)
- **Polish (Phase 9)**: Depends on all desired stories

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬──────────────────────→ US6
                            └→ US2 ─┬→ US3
                                    ├→ US4 ─→ US5 (shares inbound/move_topic.rb)
                                    └──────→ US5
```

### Within Each User Story

- Tests first; they must fail before implementation
- lib helpers and models → services → controllers/routes → jobs → serializers → frontend
- Same-file tasks are sequential (e.g. `plugins/discourse-community-links/plugin.rb`, `partner_controller.rb`, `routes.rb`, `client.en.yml`, `community-links.scss`, `capture.rb`, `serialize_event.rb`, `apply_inbound.rb`)

### Parallel Opportunities

- Phase 1: T002, T003, T005, T006, T007, T008 in parallel after T001
- Phase 2: all tests T009–T014; all migrations T018–T027; models T031–T036 (after T030 for the base link model where associations are needed); lib helpers T028, T029, T040, T041
- US1: tests T045–T049; T050, T058, T059; frontend components T064–T068, T070
- US2: tests T071–T083; T084, T085, T094, T100–T103, T111, T112
- US3: tests T115–T117; T124, T127
- US4: tests T130–T132; T135–T137
- US5: tests T141–T144; T152
- US6: tests T153–T154; T156
- Polish: T158–T160

---

## Parallel Example: User Story 2

```bash
# Launch the US2 tests together:
Task: "Security spec plugins/discourse-community-links/spec/security/reference_policy_spec.rb"
Task: "Service spec plugins/discourse-community-links/spec/services/outbound/capture_spec.rb"
Task: "Service spec plugins/discourse-community-links/spec/services/inbound/content_policy_spec.rb"
Task: "Request spec plugins/discourse-community-links/spec/requests/deliveries_spec.rb"

# Launch the independent inbound building blocks together:
Task: "Inbound::ReferencePolicy in plugins/discourse-community-links/app/services/discourse_community_links/inbound/reference_policy.rb"
Task: "Inbound::ContentPolicy in plugins/discourse-community-links/app/services/discourse_community_links/inbound/content_policy.rb"
Task: "Inbound::ResolveCategoryPath in plugins/discourse-community-links/app/services/discourse_community_links/inbound/resolve_category_path.rb"
Task: "Inbound::ImportUploads in plugins/discourse-community-links/app/services/discourse_community_links/inbound/import_uploads.rb"
```

## Parallel Example: User Story 1

```bash
Task: "Service specs plugins/discourse-community-links/spec/services/links/{invite,preview_code,accept,handshake_respond}_spec.rb"
Task: "Request specs plugins/discourse-community-links/spec/requests/admin_links_controller_spec.rb and handshake_spec.rb"
Task: "Component plugins/discourse-community-links/assets/javascripts/discourse/components/invite-modal.gjs"
Task: "Component plugins/discourse-community-links/assets/javascripts/discourse/components/accept-link-form.gjs"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 Setup → Phase 2 Foundational (including the core SSRF scope)
2. Phase 3 US1 → **STOP and VALIDATE**: link two (simulated) sites, rotate, remove; refusals for bad codes and non-admins
3. Demo the trust boundary before any content crosses

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. + US1 → linking (MVP)
3. + US2 → mirroring with shadow attribution (full P1 value)
4. + US3 → confirmed identities
5. + US4 → cross-site moderation
6. + US5 → clean unlink/pause notices and out-of-tree handling
7. + US6 → activity reporting
8. Polish → security sweep, lint, quickstart validation

### Parallel Team Strategy

After Foundational: developer A on US1, developer B on US2 (fabricating active links). After US2: US3, US4 and US6 in parallel; US5 after US4's `move_topic.rb` (T136).

---

## Notes

- [P] tasks touch different files and do not depend on incomplete tasks
- Cite `data-model.md` for column limits, nullability, enums and indexes instead of restating them
- Never accept partner `cooked`, never call `Topic.find` with a partner-supplied id, never disable TLS verification
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own

### Implementation decisions (recorded during `/speckit-implement`)

- Partner-moderator groups are named `cl_mods_<bridge id>` because group names are limited by `max_username_length`.
- While a remote author is `prompted` or `declined`, `local_user_id` holds the candidate user; it only drives attribution once `confirmed`. Disconnecting affects future posts only, so reassignment runs on confirm only.
- `Jobs::CommunityLinks::SendLinkRemoval` receives the secret ciphertext (not the plaintext) because the secret is wiped locally as part of the removal.
- Category moves are carried only by `topic_moved` / `topic_left_tree` / `topic_reentered_tree`; `post_edited` never moves a topic. First-post deletion and recovery travel as `post_deleted` / `post_recovered`, so `topic_trashed` / `topic_recovered` need no separate hooks.
- Core announces `flag_created` before the reviewable exists, so the hook enqueues `Jobs::CommunityLinks::CaptureFlag`, which retries briefly until the reviewable is recorded.
- Inbound moderation is authorized by the bridge and reference policies and runs without the actor's guardian (`InboundPostDestroyer`, direct status and category updates); small actions and notices carry the `community_link_id` post custom field so the "via" badge renders on them.
- A missing predecessor sequence or reply parent is waited for 10 × 30 s and then the row is applied (or failed) anyway, so a delivery lost on the sender cannot stall a topic forever.
- The partner endpoints answer `503 feature_unavailable` instead of using `requires_plugin`, so partners always receive a protocol error.

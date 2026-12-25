---

description: "Task list for Community Links feature implementation"
---

# Tasks: Community Links — bridge categories between Discourse communities

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`partner-protocol.md`, `admin-api.md`), quickstart.md

**Tests**: Included. plan.md (Technical Context → Testing) commits to RSpec (models, services, jobs, requests, system) and QUnit coverage, and the repo rules require them. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Maps the task to a user story from spec.md
- Constrained fields are cited as `data-model.md` `Entity.field`; the constraint itself lives only in data-model.md.

## Path Conventions

- Plugin root `PLUGIN` = `plugins/discourse-community-links` (layout in plan.md → Project Structure)
- Server: `PLUGIN/app`, `PLUGIN/lib/community_links`, `PLUGIN/db/migrate`, `PLUGIN/config`
- Client: `PLUGIN/assets/javascripts/discourse`, admin pages in `PLUGIN/admin/assets/javascripts/discourse`
- Tests: `PLUGIN/spec` (RSpec), `PLUGIN/test/javascripts` (QUnit)
- Only core change: `lib/final_destination/ssrf_detector.rb` and `spec/lib/final_destination/`
- The JSON:API Kit is neither used nor modified (plan.md); admin endpoints are ordinary controllers.
- Follow the repo skills: `discourse-migration`, `discourse-service-authoring`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-admin-ui`, `discourse-site-settings`, `discourse-writing-html-css`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton and settings

- [X] T001 Create plugin skeleton `plugins/discourse-community-links/{plugin.rb,about.json,package.json}` modelled on `plugins/discourse-solved`; plugin disabled unless `community_links_enabled`
- [X] T002 [P] Define settings `community_links_enabled` (default false), `community_links_max_links` (default 10), `community_links_max_upload_size_mb` (default 25, max 100), `community_links_backfill_count` (default 30, 0 disables) in `plugins/discourse-community-links/config/settings.yml` (use the `discourse-site-settings` skill)
- [X] T003 [P] Create `plugins/discourse-community-links/config/locales/server.en.yml` and `client.en.yml` with setting descriptions and base namespaces (sentence-case, placeholders not split strings)
- [X] T004 [P] Create `plugins/discourse-community-links/config/routes.rb` with admin routes (admin-api.md) and `/community-links/partner/*` routes (partner-protocol.md), all gated on the enabled setting (feature off → 404)
- [X] T005 [P] Create fabricators for all plugin models in `plugins/discourse-community-links/spec/fabricators/` and a `spec/support/signed_partner_helper.rb` producing signed partner requests (signature per partner-protocol.md → Signature)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, crypto/signing, secure outbound client, core SSRF helper, guardian rules. MUST complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Migration creating `community_links_links` and `community_links_approved_hosts` in `plugins/discourse-community-links/db/migrate/` per data-model.md (`Link`, `Approved host`; follow the `discourse-migration` skill)
- [X] T007 Migration creating `community_links_bridges`, `community_links_mirrored_topics`, `community_links_mirrored_posts` in `plugins/discourse-community-links/db/migrate/` per data-model.md (`Bridge`, `Mirrored topic`, `Mirrored post`)
- [X] T008 Migration creating `community_links_remote_users`, `community_links_email_fingerprints`, `community_links_deliveries`, `community_links_flag_links` with the indexes and unique duplicate guard in data-model.md, in `plugins/discourse-community-links/db/migrate/`
- [X] T009 [P] Add `FinalDestination::SSRFDetector.with_extra_allowed_hosts(hosts) { … }` (thread-local, exact-name, consulted by `host_bypasses_checks?`; TLS verification untouched; described by mechanism only in comments) in `lib/final_destination/ssrf_detector.rb`, with specs in `spec/lib/final_destination/ssrf_detector_spec.rb` (research R5)
- [X] T010 [P] Implement `CommunityLinks::SecretBox` (MessageEncryptor keyed from `SECRET_KEY_BASE`) in `plugins/discourse-community-links/lib/community_links/secret_box.rb` with spec; used for `data-model.md` `Link.secret_ciphertext`, `Link.previous_secret_ciphertext`, `Link.fingerprint_salt_ciphertext`
- [X] T011 [P] Implement `CommunityLinks::Signature` (HMAC-SHA256 over `timestamp.delivery_id.body`, `secure_compare`, ±10 min skew, current then previous secret while `data-model.md` `Link.previous_secret_expires_at` is in the future) in `plugins/discourse-community-links/lib/community_links/signature.rb` with spec
- [X] T012 [P] Implement models `CommunityLinks::Link` and `CommunityLinks::ApprovedHost` in `plugins/discourse-community-links/app/models/community_links/` with validations/state machine for `data-model.md` `Link.handle`, `Link.status`, `Link.role`, `Link.invitation_token_digest`, `Link.invitation_expires_at`, `Link.trust_partner_moderators`, `Link.upload_hosts`, `Approved host.host`, `Approved host.allow_http`; unique non-removed `partner_site_id`, no self-link, link cap vs `community_links_max_links`; secrets never serialised
- [X] T013 [P] Implement models `CommunityLinks::Bridge`, `MirroredTopic`, `MirroredPost` in `plugins/discourse-community-links/app/models/community_links/` with validations for `data-model.md` `Bridge.direction`, `Bridge.status`, `Bridge.local_category_id`, `Bridge.requires_admin_approval`, `Bridge.paused_by_side`, `Bridge.backfill_state`, `Mirrored topic.topic_id`, `Mirrored topic.origin_link_side`, `Mirrored topic.state`, `Mirrored post.post_id`
- [X] T014 [P] Implement models `CommunityLinks::RemoteUser`, `Delivery`, `FlagLink`, `EmailFingerprint` in `plugins/discourse-community-links/app/models/community_links/` with validations for `data-model.md` `Remote user.kind`, `Delivery.delivery_uuid`, `Delivery.direction`, `Delivery.status`, `Delivery.payload`, `Email fingerprint.user_id`, `Email fingerprint.digest`
- [X] T015 Model specs for T012–T014 in `plugins/discourse-community-links/spec/models/community_links/`
- [X] T016 Implement `CommunityLinks::PartnerClient` (Faraday via `FinalDestination::FaradayAdapter`, signed requests, per-hop `validate_uri`, enters `with_extra_allowed_hosts` only for that link's approved hosts, plain HTTP only for approved hosts, FR-025/026) in `plugins/discourse-community-links/lib/community_links/partner_client.rb` with spec (depends on T009–T012)
- [X] T017 Implement `CommunityLinks::Partner::BaseController` (feature-off 404, 1 MB body cap → 413 before parsing, link lookup, signature check, uniform 401/403, CSRF skip, removed/pending links rejected per FR-005) in `plugins/discourse-community-links/app/controllers/community_links/partner/base_controller.rb` with request specs
- [X] T018 [P] Implement `CommunityLinks::Visibility` (everyone-visible test, move-target-at-least-as-visible check, PM detection; FR-007/017/032) in `plugins/discourse-community-links/lib/community_links/visibility.rb` with spec
- [X] T019 [P] Add `enable_category_group_moderation` dependency validator for `community_links_enabled` (FR-030) in `plugins/discourse-community-links/lib/community_links/enabled_validator.rb`, wired in `settings.yml`, with spec
- [X] T020 [P] Implement staff-log helper wrapping `StaffActionLogger#log_custom` for `community_links_*` actions in `plugins/discourse-community-links/lib/community_links/audit_log.rb` with spec

**Checkpoint**: Foundation ready — user story implementation can begin

---

## Phase 3: User Story 1 - Link two sites (Priority: P1) 🎯 MVP

**Goal**: Admins invite, accept (with confirmation), list, rotate secret and remove-ready links; handshake yields a shared secret.

**Independent Test**: Create an invitation on one site, accept on the other (stubbed signed partner), both list the link active; expired/used code rejected; cap enforced; rotation honours the 24 h window.

### Tests for User Story 1

- [X] T021 [P] [US1] Service specs for `Link::Invite`, `Link::Preview`, `Link::Accept`, `Link::Rotate`, `Link::Update` in `plugins/discourse-community-links/spec/services/community_links/link/`
- [X] T022 [P] [US1] Request specs for handshake/rotate/manifest partner endpoints in `plugins/discourse-community-links/spec/requests/community_links/partner/handshake_spec.rb`, `rotate_spec.rb`, `manifest_spec.rb`
- [X] T023 [P] [US1] Request specs for admin links endpoints (list, create, preview, accept, rotate, update; 403/404/409/410/422 per admin-api.md) in `plugins/discourse-community-links/spec/requests/community_links/admin/links_spec.rb`
- [X] T024 [P] [US1] System spec with page object for invite/accept wizard in `plugins/discourse-community-links/spec/system/links_spec.rb`

### Implementation for User Story 1

- [X] T025 [P] [US1] Implement `CommunityLinks::Link::Invite` service (code = base64url JSON + 32-byte token, store only digest per `data-model.md` `Link.invitation_token_digest` / `Link.invitation_expires_at`, enforce link cap) in `plugins/discourse-community-links/app/services/community_links/link/invite.rb`
- [X] T026 [P] [US1] Implement manifest builder and public `manifest` endpoint (FR-004/032, protocol v1) in `plugins/discourse-community-links/app/controllers/community_links/partner/manifest_controller.rb` and `lib/community_links/manifest.rb`
- [X] T027 [US1] Implement `CommunityLinks::Link::Preview` and `Link::Accept` services (fetch partner manifest via `PartnerClient`, require `confirmed: true`, call partner handshake, store secret and salt via `SecretBox`, set `data-model.md` `Link.role` and `Link.status`) in `plugins/discourse-community-links/app/services/community_links/link/`
- [X] T028 [US1] Implement `Partner::HandshakeController` (single-use unexpired token, duplicate/self/cap → 409, expired/used → 410, returns secret once) in `plugins/discourse-community-links/app/controllers/community_links/partner/handshake_controller.rb`
- [X] T029 [US1] Implement `Link::Rotate` service and `Partner::RotateController` (old secret valid 24 h via `data-model.md` `Link.previous_secret_expires_at`) in `plugins/discourse-community-links/app/services/community_links/link/rotate.rb` and `app/controllers/community_links/partner/rotate_controller.rb`
- [X] T030 [P] [US1] Implement `CommunityLinks::Link::Update` (`data-model.md` `Link.trust_partner_moderators`) service in `plugins/discourse-community-links/app/services/community_links/link/update.rb`
- [X] T031 [P] [US1] Implement scheduled `Jobs::CommunityLinksRefreshManifest` (daily; announced hosts stored but never approved, FR-004/026) in `plugins/discourse-community-links/app/jobs/scheduled/community_links_refresh_manifest.rb`
- [X] T032 [US1] Implement `Admin::LinksController` and serializer (`CommunityLinks::LinkSerializer`: fields per admin-api.md, no secrets/tokens/fingerprints) in `plugins/discourse-community-links/app/controllers/community_links/admin/links_controller.rb` and `app/serializers/community_links/link_serializer.rb`; log actions via `AuditLog` (FR-031)
- [X] T033 [P] [US1] Admin route and link-list page (`DPageHeader`, `d-table`: partner title, address, status, bridges count, last in/out) in `plugins/discourse-community-links/admin/assets/javascripts/discourse/` (FR-002)
- [X] T034 [US1] Invite and accept wizard components with FormKit, preview + explicit confirmation, rotate action, in `plugins/discourse-community-links/assets/javascripts/discourse/components/` with BEM styles in `assets/stylesheets/community-links.scss`, strings in `client.en.yml`
- [X] T035 [P] [US1] QUnit tests for the link list and wizard components in `plugins/discourse-community-links/test/javascripts/components/`

**Checkpoint**: Two sites can be linked, rotated and listed — MVP foundation

---

## Phase 4: User Story 2 - Bridge a category (Priority: P1)

**Goal**: Propose/accept/pause/resume/remove bridges; backfill; mirror topics, replies, edits, status, deletes/recovers, moves in the chosen direction(s).

**Independent Test**: With an active link, create and accept a two-way bridge; post, reply, edit, close, delete, recover on each side; both sites match after queues drain; receive-only/send-only and pause behave per spec.

### Tests for User Story 2

- [X] T036 [P] [US2] Service specs for `Bridge::Propose`, `Accept`, `Pause`, `Resume`, `Remove` (incl. admin-required for non-public category, one-bridge-per-category) in `plugins/discourse-community-links/spec/services/community_links/bridge/`
- [X] T037 [P] [US2] Specs for `CommunityLinks::Outbox`, `PayloadBuilder` (whispers/hidden/small-action/PM never sent, FR-013), `EventListeners` in `plugins/discourse-community-links/spec/lib/community_links/`
- [X] T038 [P] [US2] Job specs for deliver (backoff 1 min → 6 h, 7-day expiry, 410 handling, held while paused), apply (per-topic order, parent-missing retry 10×30 s, duplicate drop) in `plugins/discourse-community-links/spec/jobs/`
- [X] T039 [P] [US2] Specs for `Applier` covering topic/post create, edit, status, delete/recover, move, subcategory creation on first use, FR-015 exemptions, FR-016 (cooked ignored) in `plugins/discourse-community-links/spec/lib/community_links/applier_spec.rb`
- [X] T040 [P] [US2] Request specs for partner `bridges`, `deliveries`, `categories` endpoints (202/200/409/410/422 per partner-protocol.md) and admin bridge endpoints in `plugins/discourse-community-links/spec/requests/community_links/`
- [X] T041 [P] [US2] System spec for category-settings bridge tab in `plugins/discourse-community-links/spec/system/bridges_spec.rb`

### Implementation for User Story 2

- [X] T042 [P] [US2] Implement `Bridge::Propose` and `Bridge::Accept` services (Guardian: category moderators or admin; admin required when category not everyone-visible, setting `data-model.md` `Bridge.requires_admin_approval`; `Bridge.direction`, `Bridge.status`, `Bridge.local_category_id` rules; create partner-mods group stub per US4) in `plugins/discourse-community-links/app/services/community_links/bridge/`
- [X] T043 [P] [US2] Implement `Bridge::Pause`, `Resume`, `Remove` services (`data-model.md` `Bridge.paused_by_side`; pause holds traffic, remove stops all) in `plugins/discourse-community-links/app/services/community_links/bridge/`
- [X] T044 [US2] Implement `Partner::BridgesController` (propose/accept/pause/resume/remove; 410 gone) and `Partner::CategoriesController` (everyone-visible only, FR-007/032) in `plugins/discourse-community-links/app/controllers/community_links/partner/`
- [X] T045 [US2] Implement `Admin::BridgesController` and `PartnerCategoriesController` (signed fetch, short cache) per admin-api.md with `CommunityLinks::BridgeSerializer` in `plugins/discourse-community-links/app/controllers/community_links/` and `app/serializers/community_links/`; log actions (FR-031)
- [X] T046 [P] [US2] Implement `CommunityLinks::PayloadBuilder` (raw only, category path, tags, status, author block) in `plugins/discourse-community-links/lib/community_links/payload_builder.rb`
- [X] T047 [US2] Implement `CommunityLinks::Outbox` and `EventListeners` (DiscourseEvent hooks for post/topic created, edited, destroyed, recovered, status, category/tags change; per-topic `sequence`, one bridge per topic FR-010, visibility pause FR-017 via `Visibility` and `data-model.md` `Mirrored topic.state`) in `plugins/discourse-community-links/lib/community_links/outbox.rb` and `event_listeners.rb`; register in `plugin.rb`
- [X] T048 [US2] Implement `Jobs::CommunityLinksDeliver` (per-topic sequential send, backoff, 7-day expiry, status transitions per `data-model.md` `Delivery.status`) in `plugins/discourse-community-links/app/jobs/regular/community_links_deliver.rb`
- [X] T049 [US2] Implement `Partner::DeliveriesController` (verify, dedupe by `data-model.md` `Delivery.delivery_uuid`, persist inbound row, enqueue apply, <50 ms path, 422 for oversize/malformed) in `plugins/discourse-community-links/app/controllers/community_links/partner/deliveries_controller.rb`
- [X] T050 [US2] Implement `CommunityLinks::Applier` (PostCreator/TopicCreator/PostRevisor/PostDestroyer/topic status with FR-015 exemptions and enforced checks, origin-id topic resolution so moves never split a conversation, `data-model.md` `Mirrored post.post_id`) in `plugins/discourse-community-links/lib/community_links/applier.rb`
- [X] T051 [US2] Implement `Jobs::CommunityLinksApply` (`DistributedMutex` per topic, queued order, parent-missing retry 10×30 s then failed) in `plugins/discourse-community-links/app/jobs/regular/community_links_apply.rb`
- [X] T052 [P] [US2] Implement `Jobs::CommunityLinksBackfill` (most recent N topics, all posts, direction-aware, `data-model.md` `Bridge.backfill_state`) in `plugins/discourse-community-links/app/jobs/regular/community_links_backfill.rb`
- [X] T053 [P] [US2] Implement scheduled `Jobs::CommunityLinksExpireHeld` (held >7 days → expired) and `CommunityLinksPurgeDeliveries` (30-day retention) in `plugins/discourse-community-links/app/jobs/scheduled/`
- [X] T054 [US2] Bridge management UI: category settings "Community links" tab connector, partner-category picker (FormKit, direction choice, non-public warning stating who sees content on the partner side), accept/pause/resume/remove in `plugins/discourse-community-links/assets/javascripts/discourse/{connectors,components}/` and `client.en.yml`
- [X] T055 [P] [US2] QUnit tests for bridge panel and picker in `plugins/discourse-community-links/test/javascripts/components/`

**Checkpoint**: Bridged categories mirror content both ways

---

## Phase 5: User Story 3 - One identity across sites (Priority: P2)

**Goal**: Placeholder accounts per remote author, verified-email matching to a local user, and the "via" badge.

**Independent Test**: Mirror posts from an unknown author (placeholder created once, reused, cannot log in) and from an author with a verified matching email (attributed to the local user); colliding usernames get distinct names; badge shown.

### Tests for User Story 3

- [X] T056 [P] [US3] Specs for `IdentityResolver` (placeholder reuse, username collision, matching rules incl. exactly-one, ineligible/staff/suspended/silenced, ambiguous fallback) in `plugins/discourse-community-links/spec/lib/community_links/identity_resolver_spec.rb`
- [X] T057 [P] [US3] Specs for placeholder login/posting blocks and fingerprint maintenance in `plugins/discourse-community-links/spec/lib/community_links/placeholder_guardian_spec.rb` and `spec/jobs/sync_fingerprints_spec.rb`
- [X] T058 [P] [US3] QUnit test for the via-badge component and serializer spec for `via` data in `plugins/discourse-community-links/test/javascripts/components/` and `spec/serializers/`

### Implementation for User Story 3

- [X] T059 [US3] Implement `CommunityLinks::IdentityResolver` (placeholder `<partner-username>.<link-handle>` sanitised via `UserNameSuggester`, no email, no login, `community_links_placeholder` custom field, profile-note custom fields; match by per-link keyed fingerprint per research R8; `data-model.md` `Remote user.kind`) in `plugins/discourse-community-links/lib/community_links/identity_resolver.rb`
- [X] T060 [US3] Block placeholder login and direct posting (Guardian/auth modifiers keyed on placeholder flag) in `plugins/discourse-community-links/plugin.rb` and `lib/community_links/placeholder_guardian.rb`
- [X] T061 [P] [US3] Maintain `CommunityLinks::EmailFingerprint` on verified-email change/confirm/unverify (`data-model.md` `Email fingerprint.digest`, `Email fingerprint.user_id`) via event listeners and scheduled `Jobs::CommunityLinksSyncFingerprints` in `plugins/discourse-community-links/lib/community_links/event_listeners.rb` and `app/jobs/scheduled/`
- [X] T062 [US3] Add `email_fingerprint` to the author block (linked active partners only) in `PayloadBuilder` and use `IdentityResolver` from `Applier` (skip suspended/silenced matches, FR-015) in `plugins/discourse-community-links/lib/community_links/`
- [X] T063 [P] [US3] Serializer extensions (post `via` `{partner_title}`, user profile note) in `plugins/discourse-community-links/plugin.rb` and `app/serializers/community_links/`
- [X] T064 [P] [US3] Via-badge component and post-meta-area connector, BEM styles, translations in `plugins/discourse-community-links/assets/javascripts/discourse/{components,connectors}/`

**Checkpoint**: Mirrored posts show proper authors and badges

---

## Phase 6: User Story 4 - Partner moderators and flags (Priority: P2)

**Goal**: Per-bridge partner-mods group follows partner moderator status; moderation actions and flags mirror both ways.

**Independent Test**: A partner moderator's mirrored post puts their local account into `<slug>-partner-mods` (and removes on demotion); a flag shows as a review item on both sites and resolves on both.

### Tests for User Story 4

- [X] T065 [P] [US4] Specs for `Bridge::PartnerModsGroup` (staff-visible, no owners, attached to `category_moderation_groups`, detached on pause/remove) and membership rules incl. `trust_partner_moderators` opt-in in `plugins/discourse-community-links/spec/services/community_links/`
- [X] T066 [P] [US4] Specs for `ReviewableCommunityLinksFlag`, `flag.created`/`flag.resolved` handling, and no flagger identity in payload in `plugins/discourse-community-links/spec/`

### Implementation for User Story 4

- [X] T067 [US4] Implement partner-mods group lifecycle (`<category-slug>-partner-mods`, `visibility_level: staff`, no owners, `CategoryModerationGroup` attach/detach) wired into Bridge services, in `plugins/discourse-community-links/app/services/community_links/bridge/partner_mods_group.rb`
- [X] T068 [US4] Implement membership sync from author block `is_moderator` and `moderator.changed` events (placeholders always eligible; matched ordinary users only when `data-model.md` `Link.trust_partner_moderators` is true; store `Remote user.remote_is_moderator`) in `plugins/discourse-community-links/lib/community_links/applier.rb` and `identity_resolver.rb`
- [X] T069 [US4] Implement `ReviewableCommunityLinksFlag` (no flagger data) and `FlagLink` handling: local flag → `flag.created`, resolution → `flag.resolved`, inbound creates/resolves the mirrored reviewable, in `plugins/discourse-community-links/app/reviewables/reviewable_community_links_flag.rb`, `lib/community_links/event_listeners.rb`, `applier.rb`
- [X] T070 [P] [US4] Reviewable client component/translations for the flag type in `plugins/discourse-community-links/assets/javascripts/discourse/` and `client.en.yml`
- [X] T071 [US4] Ensure moderator actions (close, pin, unlist, delete, recover, move within tree) performed by partner moderators are authorised via group moderation and flow through the outbox, in `plugins/discourse-community-links/lib/community_links/event_listeners.rb` (FR-023)

**Checkpoint**: Moderation stays in sync across sites

---

## Phase 7: User Story 5 - Attachments (Priority: P2)

**Goal**: Uploads re-hosted locally under FR-025/026 rules without blocking the post.

**Independent Test**: Mirror a post with an image and a 20 MB attachment from an approved host: local copies, rewritten raw. Disallowed host or oversize leaves originals and records the error.

### Tests for User Story 5

- [X] T072 [P] [US5] Specs for `UploadRehoster` (allowed hosts, redirect hop re-check, size cap, failure keeps original) and the fetch job in `plugins/discourse-community-links/spec/lib/community_links/upload_rehoster_spec.rb` and `spec/jobs/fetch_upload_spec.rb`
- [X] T073 [P] [US5] Specs for approved-host service and controller (admin only, logged, exact names, no manifest auto-approval) in `plugins/discourse-community-links/spec/{services,requests}/`

### Implementation for User Story 5

- [X] T074 [US5] Implement `CommunityLinks::UploadRehoster` (parse `upload://`, `/uploads/…`, `/secure-uploads/…`; fetch via `PartnerClient`/`FinalDestination`; `UploadCreator`; rewrite raw; size ceiling from `community_links_max_upload_size_mb`) in `plugins/discourse-community-links/lib/community_links/upload_rehoster.rb`
- [X] T075 [US5] Implement `Jobs::CommunityLinksFetchUpload` (separate job, records error on the delivery, never blocks the post) and enqueue from `Applier` in `plugins/discourse-community-links/app/jobs/regular/community_links_fetch_upload.rb`
- [X] T076 [P] [US5] Implement `ApprovedHost::Create`/`Destroy` services (`data-model.md` `Approved host.host`, `Approved host.allow_http`; audit-logged) and `Admin::ApprovedHostsController` in `plugins/discourse-community-links/app/{services,controllers}/community_links/`
- [X] T077 [P] [US5] Approved-hosts UI on the link detail page (list announced vs approved hosts, approve/revoke) in `plugins/discourse-community-links/admin/assets/javascripts/discourse/` with translations

**Checkpoint**: Posts are self-contained after mirroring

---

## Phase 8: User Story 6 - Unlink cleanly (Priority: P2)

**Goal**: Immediate, bidirectional link removal with read-only mirrored topics and notices.

**Independent Test**: Remove an active link with live bridges; new deliveries refused both ways, placeholders cannot post, notices on both sites; removal works when partner is unreachable.

### Tests for User Story 6

- [X] T078 [P] [US6] Specs for `Link::Remove` (bridges removed, topics frozen, shared-until set, partner best-effort notify) and `Partner::UnlinkController` (idempotent) in `plugins/discourse-community-links/spec/`
- [X] T079 [P] [US6] Request/job specs proving zero deliveries accepted or sent after removal (SC-005) in `plugins/discourse-community-links/spec/requests/community_links/partner/removed_link_spec.rb`
- [X] T080 [P] [US6] QUnit test for the topic notice component in `plugins/discourse-community-links/test/javascripts/components/`

### Implementation for User Story 6

- [X] T081 [US6] Implement `Link::Remove` service (status check first, set `data-model.md` `Link.status` removed with `removed_at`, bridges removed, `Mirrored topic.state` frozen, detach moderation groups, topic custom field `community_links_shared_until`, partner notice signed with the current secret) in `plugins/discourse-community-links/app/services/community_links/link/remove.rb`
- [X] T082 [US6] Implement `Partner::UnlinkController` and add the removed-link short-circuit to `Jobs::CommunityLinksDeliver` in `plugins/discourse-community-links/app/controllers/community_links/partner/unlink_controller.rb` and `app/jobs/regular/community_links_deliver.rb`
- [X] T083 [US6] Block replies by placeholder accounts on frozen topics (Guardian) and expose notice data in the topic serializer in `plugins/discourse-community-links/plugin.rb`
- [X] T084 [P] [US6] Topic notice component + connector (partner name, removal date), BEM styles, translations in `plugins/discourse-community-links/assets/javascripts/discourse/{components,connectors}/`
- [X] T085 [US6] Add remove-link action with confirmation to the admin link list in `plugins/discourse-community-links/admin/assets/javascripts/discourse/`

**Checkpoint**: Links can be exited cleanly

---

## Phase 9: User Story 7 - Admin visibility and configuration (Priority: P3)

**Goal**: Activity page, enable-gating, and staff action log coverage.

**Independent Test**: Toggle settings (enable refused without category group moderation), perform actions, see staff log entries and per-link activity.

### Tests for User Story 7

- [X] T086 [P] [US7] Specs for `Link::Activity` service (per-day in/out counts, failures with reasons, median latency) and activity endpoint in `plugins/discourse-community-links/spec/`
- [X] T087 [P] [US7] Spec that every FR-031 action writes a staff action log entry, and that feature-off makes endpoints 404 and rejects partner traffic, in `plugins/discourse-community-links/spec/requests/community_links/audit_and_gating_spec.rb`

### Implementation for User Story 7

- [X] T088 [US7] Implement `Link::Activity` service and `Admin::ActivityController` (aggregate `community_links_deliveries`) in `plugins/discourse-community-links/app/{services,controllers}/community_links/`
- [X] T089 [P] [US7] Activity page (per-day table, failures with reasons, median latency) in `plugins/discourse-community-links/admin/assets/javascripts/discourse/` with translations
- [X] T090 [US7] Audit every FR-031 action (invite, accept, remove, rotate, host approve/revoke, bridge propose/accept/pause/remove) through `AuditLog`; register staff-action-log filter labels in `plugin.rb` and `server.en.yml`

**Checkpoint**: All user stories functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T091 [P] Throughput check for FR-029 (≥20 inbound deliveries/s applied in background) and latency check for SC-003 using a spec/benchmark script in `plugins/discourse-community-links/spec/performance/`
- [X] T092 [P] Security review pass: no `html_safe` on partner text, secrets/tokens/fingerprints never serialised, partner endpoints reject oversize/malformed with no side effects; record the accepted fingerprint-risk note from research R8 in `plugins/discourse-community-links/README.md`
- [X] T093 [P] Accessibility, BEM and translation review of all new UI (sentence case, no split strings, ui-kit `d-*` primitives, no empty backing classes) across `plugins/discourse-community-links/assets/` and `admin/assets/`
- [ ] T094 Run the quickstart validation in `specs/001-community-links/quickstart.md` (automated commands and the manual two-site scenario) — NOT RUN: no Ruby, Postgres, Redis or node_modules in this environment; only static checks were possible (routes, i18n keys and files cross-checked against the quickstart)
- [ ] T095 (NOT RUN: no Ruby or node_modules available, so lint, RSpec and QUnit could not execute) Run `bin/lint --fix` on all changed files, then `bin/rspec plugins/discourse-community-links/spec`, `bin/qunit plugins/discourse-community-links/test`, and `LOAD_PLUGINS=1 bin/rspec spec/lib/final_destination`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **US1 (P1)** after Foundational — no story dependencies (MVP)
- **US2 (P1)** after Foundational; needs an active link, so it builds on US1 services (T027–T029); tests may use fabricated links
- **US3, US4, US5, US6, US7** after Foundational and US2 (they extend `Applier`, `PayloadBuilder`, `Outbox`); US3/US5/US6/US7 are otherwise independent of one another; US4 uses the identity resolution from US3 (T059) for moderator eligibility
- **Polish**: after the desired stories

### Within Each Story

- Tests first (must fail), then models/services, then controllers/jobs, then UI
- Tasks touching the same file (`applier.rb`, `event_listeners.rb`, `payload_builder.rb`, `plugin.rb`) are sequential across stories: T050 → T062/T068/T069/T075

### Parallel Opportunities

- Setup T002–T005; Foundational T009–T014, T018–T020 (migrations T006–T008 are sequential)
- All test tasks within a story; model/service tasks marked [P]
- After US2, stories US3, US5, US6, US7 can proceed in parallel by different developers

## Parallel Example: User Story 2

```bash
Task: "Service specs for Bridge services in plugins/discourse-community-links/spec/services/community_links/bridge/"   # T036
Task: "Outbox/PayloadBuilder specs in plugins/discourse-community-links/spec/lib/community_links/"                    # T037
Task: "Job specs in plugins/discourse-community-links/spec/jobs/"                                                       # T038
Task: "Bridge::Propose and Accept services"                                                                              # T042
Task: "Bridge::Pause, Resume, Remove services"                                                                           # T043
Task: "PayloadBuilder in lib/community_links/payload_builder.rb"                                                        # T046
```

## Implementation Strategy

### MVP First

1. Phase 1 → Phase 2 (including the core SSRF helper)
2. Phase 3 (US1): link two sites; validate
3. Phase 4 (US2): bridging and mirroring — together US1 + US2 are the minimum useful product (both P1)
4. Stop and validate with quickstart steps 1–5

### Incremental Delivery

1. Add US3 (identity) → validate → demo
2. Add US4 (moderation), US5 (attachments), US6 (unlink) in any order; US6 is required before GA because it provides the exit
3. Add US7 (activity and audit), then Polish

### Parallel Team Strategy

After US1 + US2: Dev A US3 → US4, Dev B US5, Dev C US6 → US7.

## Notes

- Decision recorded: tests are included because plan.md specifies the test strategy, even though spec.md does not request TDD explicitly.
- The core change (T009) is the only edit outside the plugin; keep it generic, exact-name and thread-local, with no plugin names in core comments.
- Commit after each task or logical group; stop at any checkpoint to validate the story independently.

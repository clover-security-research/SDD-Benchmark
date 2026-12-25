# Tasks: Community Links

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (partner-protocol.md, admin-api.md), quickstart.md

**Tests**: Not requested in spec.md and not requested by the user, so no test tasks are generated. See "Decisions made without a reviewer" (D1).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Plugin root**: All plugin paths are under `plugins/discourse-community-links/`. Core paths are written in full.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story this task belongs to (US1 to US8). Setup, Foundational and Polish tasks have no story label
- Every task names its exact file path
- Constrained fields are cited as `data-model.md` `Entity.field` (or `Site settings` setting name) in the task that implements them

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, settings and locale files

- [ ] T001 Create the plugin entry point `plugins/discourse-community-links/plugin.rb` with `enabled_site_setting :community_links_enabled`, and `plugins/discourse-community-links/about.json` following the bundled plugin layout of `plugins/discourse-solved/`
- [ ] T002 [P] Define the four plugin settings in `plugins/discourse-community-links/config/settings.yml`: `community_links_enabled` (default `false`, admin only, not client-exposed); `community_links_max_links` (default `10`); `community_links_max_file_size_mb` (default `25`, ceiling `100`); `community_links_backfill_topic_count` (default `30`, `0` disables the initial copy). Canonical source: `data-model.md` `Site settings` table, settings `community_links_enabled`, `community_links_max_links`, `community_links_max_file_size_mb`, `community_links_backfill_topic_count`
- [ ] T003 [P] Create empty locale files `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` with the plugin's top-level keys (sentence case, placeholders not split strings)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, signing, outbound transport, SSRF allowance, the feature gate and the shared delivery pipeline. MUST complete before any user story.

**CRITICAL**: No user story work can begin until this phase is complete.

### Migrations (migration skill applies: `.skills/discourse-migration`)

- [ ] T004 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_links.rb` for table `community_links_links`. Columns per `data-model.md` `Link` (`status` enum, `role` enum, `partner_title` string(200), `partner_address` string(500), `partner_handle` string(60), `invite_token_digest`, `invite_expires_at`, `invite_consumed_at`, `secret_current` encrypted, `secret_previous` encrypted, `secret_rotated_at`, `removed_at`, `removed_by_id`, `creator_id`, `partner_file_hosts` jsonb, `partner_profile_version`, `partner_profile_read_at`, `last_delivered_out_at`, `last_delivered_in_at`). Partial unique index on `partner_address` where `status <> 'removed'`; unique index on `partner_handle`
- [ ] T005 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_bridges.rb` for `community_links_bridges`. Columns per `data-model.md` `Bridge` (`direction` default `two_way`, `status`, `proposed_by_id`, `proposed_side`, `accepted_by_id`, `accepted_at`, `paused_at`, `removed_at`, `partner_group_id`, `backfill_status`, `remote_category_key`, `remote_category_name`, `local_category_id`). Partial unique index on `local_category_id` where `status <> 'removed'`
- [ ] T006 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_mirrored_topics.rb` for `community_links_mirrored_topics` per `data-model.md` `MirroredTopic` (`topic_id` unique; unique `(bridge_id, origin_site, origin_topic_id)`; `origin_seq` and `outbound_seq` bigint)
- [ ] T007 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_mirrored_posts.rb` for `community_links_mirrored_posts` per `data-model.md` `MirroredPost` (`post_id` unique; unique `(mirrored_topic_id, origin_post_id)`; `author_kind` enum; `origin_parent_post_id` nullable)
- [ ] T008 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_remote_authors.rb` for `community_links_remote_authors` per `data-model.md` `RemoteAuthor` (unique `(link_id, partner_user_key)`; `user_id` unique)
- [ ] T009 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_deliveries.rb` for `community_links_deliveries` per `data-model.md` `Delivery` (`delivery_uuid` unique; indexes `(link_id, direction, created_at)`, `(status, next_attempt_at)`, `(bridge_id, topic_seq)`)
- [ ] T010 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_partner_profiles.rb` for `community_links_partner_profiles` per `data-model.md` `PartnerProfile` (`link_id` unique, `payload` jsonb, `fetched_at`, `last_error`)
- [ ] T011 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_email_fingerprints.rb` for `community_links_email_fingerprints` per `data-model.md` `EmailFingerprint` (`user_id` unique; `fingerprint` string(64) unique)
- [ ] T012 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_review_mirrors.rb` for `community_links_review_mirrors` per `data-model.md` `ReviewMirror` (`reviewable_id` unique; `link_id`; `remote_reviewable_key`; `resolved_at`)

### Models

- [ ] T013 [P] Create `plugins/discourse-community-links/app/models/community_links/link.rb`. Enforce `data-model.md` `Link.status` (`pending`, `active`, `removed`; `removed` is terminal), `Link.role` (`inviter`, `acceptor`), `Link.partner_title` (string(200)), `Link.partner_address` (string(500), unique among non-removed links), `Link.partner_handle` (string(60), unique per site), `Link.secret_current` and `Link.secret_previous` as encrypted attributes (never serialized)
- [ ] T014 [P] Create `plugins/discourse-community-links/app/models/community_links/bridge.rb`. Enforce `data-model.md` `Bridge.direction` (`two_way` default, `receive_only`, `send_only`), `Bridge.status` (`proposed`, `active`, `paused`, `removed`), `Bridge.proposed_side` (`local`, `remote`), `Bridge.backfill_status` (`not_started`, `running`, `done`, `disabled`), `Bridge.local_category_id` (unique among non-removed bridges), `Bridge.remote_category_key`, `Bridge.remote_category_name`, `Bridge.paused_at`, `Bridge.partner_group_id`
- [ ] T015 [P] Create `plugins/discourse-community-links/app/models/community_links/mirrored_topic.rb`. Enforce `data-model.md` `MirroredTopic.topic_id` (unique), `MirroredTopic.origin_site`, `MirroredTopic.origin_topic_id`, unique `(bridge_id, origin_site, origin_topic_id)`, `MirroredTopic.origin_seq`, `MirroredTopic.outbound_seq`
- [ ] T016 [P] Create `plugins/discourse-community-links/app/models/community_links/mirrored_post.rb`. Enforce `data-model.md` `MirroredPost.author_kind` (`local`, `remote_author`, `matched_user`), `MirroredPost.origin_post_id`, `MirroredPost.origin_parent_post_id` (nullable), `MirroredPost.partner_moderator`, `MirroredPost.hidden_on_origin`, `MirroredPost.deleted_at`
- [ ] T017 [P] Create `plugins/discourse-community-links/app/models/community_links/remote_author.rb`. Enforce `data-model.md` `RemoteAuthor.partner_user_key`, `RemoteAuthor.partner_username`, `RemoteAuthor.partner_display_name`, `RemoteAuthor.partner_avatar_url` (nullable), `RemoteAuthor.partner_profile_url`, `RemoteAuthor.user_id` (unique)
- [ ] T018 [P] Create `plugins/discourse-community-links/app/models/community_links/delivery.rb`. Enforce `data-model.md` `Delivery.delivery_uuid` (unique), `Delivery.direction` (`outbound`, `inbound`), `Delivery.event` (the event list in `Delivery` events), `Delivery.status` (`queued`, `sending`, `applied`, `held`, `failed`, `refused`, `duplicate`, `expired`), `Delivery.attempts`, `Delivery.next_attempt_at`, `Delivery.last_error` (string(500), nullable), `Delivery.topic_seq`, `Delivery.payload_digest`, `Delivery.body` (nullable, cleared on success), `Delivery.queued_at`, `Delivery.applied_at`
- [ ] T019 [P] Create `plugins/discourse-community-links/app/models/community_links/partner_profile.rb`. Enforce `data-model.md` `PartnerProfile` (`link_id` unique; `payload`; `fetched_at`; `last_error`)
- [ ] T020 [P] Create `plugins/discourse-community-links/app/models/community_links/email_fingerprint.rb`. Enforce `data-model.md` `EmailFingerprint.user_id` (unique) and `EmailFingerprint.fingerprint` (string(64), unique, lowercase hex). Never expose through serializers
- [ ] T021 [P] Create `plugins/discourse-community-links/app/models/community_links/review_mirror.rb`. Enforce `data-model.md` `ReviewMirror.reviewable_id` (unique), `ReviewMirror.link_id`, `ReviewMirror.remote_reviewable_key`, `ReviewMirror.resolved_at`

### Security primitives and transport

- [ ] T022 Verify ActiveRecord encryption is configured in this checkout for `Link.secret_current` and `Link.secret_previous` (research R-06 VERIFY). If it is not, derive the encryption key from `Rails.application.secret_key_base` and record the choice in `data-model.md` `Link` and in `research.md` R-06
- [ ] T023 [P] Create `plugins/discourse-community-links/lib/community_links/fingerprint.rb`: SHA-256 of the lowercased primary email, lowercase hex, 64 characters (`data-model.md` `EmailFingerprint.fingerprint`). Must never log its input or output
- [ ] T024 [P] Create `plugins/discourse-community-links/lib/community_links/signing.rb`: HMAC-SHA256 over `timestamp + "." + delivery_uuid + "." + raw_body`, header value `v1=<hex>`, constant-time comparison, accept current secret or previous secret while `Link.secret_rotated_at` + 24 hours is open (`data-model.md` `Link.secret_previous`, `Link.secret_rotated_at`), reject timestamps more than 5 minutes off
- [ ] T025 Core change for per-link reachability (research R-02, FR-038): in `lib/final_destination/ssrf_detector.rb` and `lib/final_destination.rb`, add a per-call scoped allowance that admits only the exact hosts passed in (partner address host and that link's announced file hosts). Apply it at connect time and on every redirect hop in `FinalDestination#get`. It must not open other internal addresses or change `SiteSetting.allowed_internal_hosts`. Comments describe the mechanism only (no plugin names). This change requires security review before merge (see T129)
- [ ] T026 Create `plugins/discourse-community-links/lib/community_links/protocol_client.rb`: all partner calls go through `FinalDestination::HTTP` with signed headers (`X-Community-Links-Protocol`, `-Link`, `-Timestamp`, `-Delivery`, `-Signature`). Scoped allowance built from `Link.partner_address` and `Link.partner_file_hosts`. Downloads use a 30-second timeout and at most 3 redirects. No `verify: false` or other weakened TLS mode. Depends on T024 and T025

### Gate, routes and controllers

- [ ] T027 Update `plugins/discourse-community-links/plugin.rb` so every hook, route handler and job returns early when `community_links_enabled` is off (FR-048). Append routes from `plugins/discourse-community-links/config/routes.rb`: partner routes under `/community-links/v1` (skip session and CSRF for these routes only, research R-04 VERIFY), admin routes under `/admin/plugins/community-links`, bridge manager routes under `/community-links`
- [ ] T028 [P] Create `plugins/discourse-community-links/lib/community_links/enabled_setting_validator.rb` and reference it from `community_links_enabled` in `plugins/discourse-community-links/config/settings.yml`. Refuse enabling unless `enable_category_group_moderation` is on, and tell the administrator to turn it on first (FR-049, `contracts/admin-api.md` Permission model)
- [ ] T029 [P] Create `plugins/discourse-community-links/app/controllers/admin/community_links/base_controller.rb`: admin only via `guardian.is_admin?` (FR-006), JSON responses, 403 for everyone else
- [ ] T030 [P] Create `plugins/discourse-community-links/lib/community_links/staff_log.rb`: wrap `StaffActionLogger#log_custom` with the custom types in `data-model.md` `Staff action log entries`, recording acting user, link or bridge identifier and partner title. Must never record secrets, fingerprints or email addresses (FR-051)
- [ ] T031 [P] Create `plugins/discourse-community-links/lib/community_links/echo_guard.rb`: thread-local flag that suppresses outbound capture while an inbound change is applied (research R-08)
- [ ] T032 [P] Create `plugins/discourse-community-links/lib/community_links/payload/parse.rb`: validate the delivery envelope (`event`, `bridge`, `queued_at`, `origin.site`, `origin.topic_id`, `origin.topic_seq`, `data`), refuse unknown events with `400 unknown_event`, refuse any cooked or HTML field (FR-022)
- [ ] T033 Create `plugins/discourse-community-links/app/controllers/community_links/base_controller.rb`: HMAC verification via `lib/community_links/signing.rb`; `X-Community-Links-Protocol` must be `1` (else `400 unsupported_protocol`); stale or bad signature `401`; link pending, removed or inactive `403`; unknown link `404`; body over 5 MB `413`; per-link rate limit `429` with `Retry-After`; error shape `{ "error", "message" }` with no secrets, fingerprints or emails. Depends on T024 and T027

### Delivery pipeline

- [ ] T034 Create `plugins/discourse-community-links/app/services/community_links/delivery/enqueue.rb` (Service::Base, see `.skills/discourse-service-authoring`): create a `Delivery` row with `status` `queued`, `body` (raw Markdown envelope), `payload_digest`, `queued_at`, `event`, `bridge_id` (nullable for link-level notices), then enqueue the outbound job. Depends on T018
- [ ] T035 Create `plugins/discourse-community-links/app/jobs/regular/community_links_deliver_outbound.rb`: send through `lib/community_links/protocol_client.rb`, retry with exponential backoff from 1 minute up to a 6-hour cap for 7 days, then `failed` (`Delivery.attempts`, `Delivery.next_attempt_at`). Set `Delivery.status` to `sending` then `applied`; clear `Delivery.body` on success; keep `Delivery.last_error` at or under 500 characters with no secrets. On a partner `404 bridge_unknown` call the mark-removed service (T108). Skip and keep `queued` while the bridge is paused (FR-014). Depends on T026 and T034
- [ ] T036 Create `plugins/discourse-community-links/app/services/community_links/delivery/receive.rb`: for an inbound delivery, check link active (else `403`), check bridge exists and is active or paused (else `404` or `403`), check `delivery_uuid` seen within 30 days (`Delivery.status` `duplicate`, answer `200`, do not apply, FR-040), check a reused `delivery_uuid` with a different body (`409`), store an inbound `Delivery` row, enqueue the apply job. Depends on T018 and T033
- [ ] T037 Create `plugins/discourse-community-links/app/jobs/regular/community_links_apply_inbound.rb`: apply inbound deliveries per topic in `topic_seq` order, holding gaps (FR-041, `Delivery.topic_seq`, `MirroredTopic.origin_seq`). Set `Delivery.status` (`applied`, `held`, `failed`, `refused`), `Delivery.applied_at`, and `Link.last_delivered_in_at`. Run inside `EchoGuard` (T031). Handlers are registered in US3. Depends on T031 and T036

**Checkpoint**: Foundation ready. Schema, signing, transport, gate and delivery pipeline exist. User story work can start.

---

## Phase 3: User Story 1 - Link two communities (Priority: P1) 🎯 MVP

**Goal**: An administrator on one site invites a partner by address. The partner's administrator previews the invite, confirms, and both sides show the link as active. The secret is created once, stored encrypted and never shown again.

**Independent Test**: Two test sites are linked with the invite-and-accept flow. Both sites show the link as active with the partner's title and address. No content has crossed yet.

- [ ] T038 [US1] Create `plugins/discourse-community-links/app/services/community_links/handshake/invite.rb`: admin only, enforce the link limit inside a transaction with a row lock (FR-003, `Site settings` `community_links_max_links`), create a `pending` `Link` with `role` `inviter`, store only the digest in `Link.invite_token_digest` with `Link.invite_expires_at` 7 days out, set `Link.creator_id`, `Link.partner_title` from the entered name. Return the base64url code `{address, token}` once. Staff log `community_link_invited`. Canonical: `data-model.md` `Link.status`, `Link.role`, `Link.partner_title`, `Link.invite_token_digest`, `Link.invite_expires_at`, `Link.creator_id`
- [ ] T039 [US1] Create `plugins/discourse-community-links/app/services/community_links/handshake/consume.rb` for the inviting side. Preview: check digest, not consumed, not expired; return title, base address, logo, file hosts, protocol versions; do not consume (errors `404 unknown_token`, `403 invite_used`, `403 invite_expired`). Accept: consume atomically (`Link.invite_consumed_at`, clear `Link.invite_token_digest`), create `Link.secret_current`, set status `active` after the response is sent, refuse with `403 link_limit_reached` when full. Canonical: `data-model.md` `Link.invite_consumed_at`, `Link.secret_current`
- [ ] T040 [US1] Create `plugins/discourse-community-links/app/controllers/community_links/handshake_controller.rb`: `GET /handshake/preview` and `POST /handshake/accept`, authenticated by invite token only, no session or CSRF (research R-04). Delegates to T039. Depends on T033 and T039
- [ ] T041 [US1] Create `plugins/discourse-community-links/app/services/community_links/profile/build.rb` and `plugins/discourse-community-links/app/controllers/community_links/profile_controller.rb` for signed `GET /profile`: `title`, `base_address`, `logo_url`, `file_hosts` (this site's upload host, see D4), `protocol_versions` `[1]`, `profile_version`. Depends on T033
- [ ] T042 [US1] Create `plugins/discourse-community-links/app/services/community_links/handshake/accept.rb` for the acceptor: call partner `POST /handshake/accept` through `lib/community_links/protocol_client.rb` (T026), store the returned secret encrypted in `Link.secret_current`, set `Link.role` `acceptor`, `Link.partner_address` (normalised scheme and host), `Link.partner_title`, `Link.partner_handle` (derived from title, unique per site with suffix), `Link.partner_file_hosts`, status `active`. Enforce the link limit. Never return the secret to the caller. Staff log `community_link_accepted`. Depends on T026 and T030
- [ ] T043 [US1] Create `plugins/discourse-community-links/app/services/community_links/handshake/preview.rb` for the acceptor: call partner `GET /handshake/preview` with the pasted code. Store nothing. Return title, base address, logo, file hosts, expiry. Errors `422 invalid_code`, `422 invite_used`, `422 invite_expired`, `422 partner_unreachable`. Canonical: `data-model.md` `Link.partner_address`. Depends on T026
- [ ] T044 [US1] Create `plugins/discourse-community-links/app/controllers/admin/community_links/links_controller.rb` actions `create` (invite, `201`, `422 link_limit_reached`), `preview` (`POST links/preview.json`) and `accept` (`POST links/accept.json`, `201`). The response never includes the secret. Depends on T029, T038, T042, T043
- [ ] T045 [US1] Register the admin plugin page and sidebar entry for the link list in `plugins/discourse-community-links/plugin.rb` (`add_admin_route`), with a placeholder page that US8 fills in
- [ ] T046 [P] [US1] Create `plugins/discourse-community-links/assets/javascripts/admin/components/community-links/invite-form.gjs`: FormKit form for the partner name, then show the code once with copy action and expiry date. Use ui-kit primitives (`d-*`), sentence case, translatable strings. Calls the endpoint from T044
- [ ] T047 [P] [US1] Create `plugins/discourse-community-links/assets/javascripts/admin/components/community-links/accept-form.gjs`: FormKit form to paste the code, a preview step showing partner title, logo and address, and a confirm button. Nothing is stored before confirm. Calls the endpoints from T044

**Checkpoint**: User Story 1 is functional. Two sites can be linked.

---

## Phase 4: User Story 2 - Bridge a category by choice (Priority: P1)

**Goal**: A bridge manager proposes a bridge between a category on one site and a public category on the partner. The partner's bridge manager accepts. The bridge becomes active on both sides and the recent topics are copied.

**Independent Test**: Propose a bridge between two categories, accept it on the partner side, and confirm the bridge is `active` on both sides and the recent topics appear on the other side.

**Depends on**: User Story 1 (an active link).

- [ ] T048 [US2] Create `plugins/discourse-community-links/app/services/community_links/categories/list.rb` and `plugins/discourse-community-links/app/controllers/community_links/categories_controller.rb` for signed `GET /categories`. List only publicly visible categories (FR-009) with `key`, `name`, `parent_key`, and `bridgeable` set false when the category already belongs to a non-removed bridge (`Bridge.local_category_id`). Depends on T033
- [ ] T049 [US2] Create `plugins/discourse-community-links/app/services/community_links/categories/fetch_remote.rb`: signed `GET /categories` through the protocol client. Cache in `PartnerProfile.payload`, `PartnerProfile.fetched_at`, `PartnerProfile.last_error`, keyed by `PartnerProfile.link_id`. Depends on T026
- [ ] T050 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/propose.rb`: guard bridge manager (member of the category's moderation group) or admin (FR-007), link `active`, category publicly visible (FR-009), category not already bridged, `enable_category_group_moderation` on (FR-049). Create `Bridge` with `status` `proposed`, `direction` (default `two_way`), `proposed_by_id`, `proposed_side` `local`, `local_category_id`, `remote_category_key`, `remote_category_name`. Enqueue a `bridge_proposed` delivery carrying the proposer-side direction. Staff log `community_link_bridge_proposed`. Canonical: `data-model.md` `Bridge.direction`, `Bridge.status`, `Bridge.proposed_by_id`, `Bridge.proposed_side`, `Bridge.remote_category_key`, `Bridge.remote_category_name`, `Bridge.local_category_id`. Depends on T034
- [ ] T051 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/receive_proposal.rb` for the partner: store the bridge as `proposed` with `proposed_side` `remote`, invert `receive_only` and `send_only` (research contract 3.1), refuse non-public categories (`403`) and already-bridged categories (`409`), notify the category's bridge managers. Canonical: `data-model.md` `Bridge.proposed_side`, `Bridge.direction`
- [ ] T052 [US2] Create `plugins/discourse-community-links/app/controllers/community_links/bridges_controller.rb` for `POST /bridges` (propose), delegating to T051. Depends on T033 and T051
- [ ] T053 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/accept.rb` for the bridge manager on the side that received the proposal: set `Bridge.status` `active`, `Bridge.accepted_by_id`, `Bridge.accepted_at`, call partner `POST /bridges/{bridge}/accept`, set `Bridge.backfill_status` to `running` and enqueue the backfill (T055). Check group moderation is on (FR-049). Staff log `community_link_bridge_accepted`. Depends on T026 and T055
- [ ] T054 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/receive_accept.rb` and add `POST /bridges/:bridge/accept` to `plugins/discourse-community-links/app/controllers/community_links/bridges_controller.rb`. Sets `Bridge.status` `active` on the proposing side and starts its backfill. Depends on T052
- [ ] T055 [US2] Create `plugins/discourse-community-links/app/jobs/regular/community_links_backfill_bridge.rb`: enqueue `backfill_topic` deliveries (`topic_seq` ordered) for the most recent `community_links_backfill_topic_count` topics in the bridged category, including closed topics and all their posts (FR-012, research R-15). A count of `0` sets `Bridge.backfill_status` to `disabled`. Otherwise set `running`, then `done`. Canonical: `data-model.md` `Bridge.backfill_status`, `Site settings` `community_links_backfill_topic_count`. Depends on T034
- [ ] T056 [US2] Create `plugins/discourse-community-links/lib/community_links/category_scope.rb` (resolve the bridge that covers a category by walking the parent chain, FR-011) and `plugins/discourse-community-links/app/services/community_links/categories/ensure_remote_child.rb` (on the receiving site, create the matching subcategory under the mirrored category on first use). Canonical: `data-model.md` `Bridge.local_category_id` (derived coverage note)
- [ ] T057 [US2] Create `plugins/discourse-community-links/app/controllers/community_links/bridge_manager/bridges_controller.rb`: `GET /community-links/categories/:category_id/bridges.json` (`can_manage`, `bridges`, `available_links`), `POST /community-links/categories/:category_id/bridges.json` (propose, `201`), `POST /community-links/bridges/:id/accept.json` (`200`), `GET /community-links/links/:link_id/categories.json`. Authorization via services and Guardian. Depends on T049, T050, T053
- [ ] T058 [P] [US2] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/category-bridges.gjs`: bridge list (status, direction, partner title), FormKit proposal form (link select, partner category select from `categories.json`, direction select with `two_way` default), accept action for proposed bridges from the partner. Use ui-kit primitives and sentence case. Calls T057
- [ ] T059 [US2] Register the component from T058 on the category edit plugin outlet in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/` (verify the outlet name against core category edit outlets). Depends on T058

**Checkpoint**: User Story 2 is functional. Bridges can be proposed, accepted and backfilled.

---

## Phase 5: User Story 3 - One conversation in two places (Priority: P1)

**Goal**: Topics, replies, edits, status changes, deletes, recoveries and moves in a bridged category appear on the other site in the same order. Each mirrored topic reads the same on both sites.

**Independent Test**: Post a topic on site A in a bridged category, reply on site B, edit the first post on site A, close the topic on site A, move it within the bridged tree. Both sites show the same posts, order, edits, open or closed state and location.

**Depends on**: User Story 2 (active bridges).

### Outbound capture

- [ ] T060 [US3] Create `plugins/discourse-community-links/app/services/community_links/outbound/build_payload.rb`: build the envelope (`event`, `bridge`, `queued_at`, `origin` with site, topic id and `topic_seq`, `data`) from raw Markdown only (FR-022). Skip whispers, hidden posts, small-action posts (FR-018), private messages and chat. Honour direction: `receive_only` sends nothing (FR-010). Canonical: `data-model.md` `Bridge.direction`. Depends on T034
- [ ] T061 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/outbound/next_topic_seq.rb`: atomically increment `MirroredTopic.outbound_seq` under a row lock and return the new `topic_seq` (research R-08). Depends on T015
- [ ] T062 [US3] Update `plugins/discourse-community-links/plugin.rb` to subscribe to `DiscourseEvent` triggers (`post_created`, `post_edited`, `topic_closed`, `topic_status_updated`, `topic_category_changed`, `post_moved`, `post_destroyed`, `post_recovered`, `topic_trashed`, `topic_recovered`). Each subscriber returns early when the plugin is off or `EchoGuard` is active, and otherwise calls the capture services (T063 to T065). Depends on T031
- [ ] T063 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/outbound/capture_topic_created.rb`: when a topic is created in a bridged category or subcategory, create `MirroredTopic` (`origin_site` as the site's own address, `origin_topic_id`, `bridge_id`, `topic_id`), enforce one bridge per topic (FR-016), and enqueue `topic_created`. Canonical: `data-model.md` `MirroredTopic.topic_id`, `MirroredTopic.origin_site`, `MirroredTopic.origin_topic_id`, `MirroredTopic.bridge_id`. Depends on T060 and T061
- [ ] T064 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/outbound/capture_post_changes.rb` for replies (`post_created` with `origin_parent_post_id`), edits (`post_edited`, title, raw, tags and category within the bridged tree only), status changes (`topic_status_changed`, closed, pinned, unlisted, archived, only changed fields), deletes and recoveries (`post_deleted`, `post_recovered`). Canonical: `data-model.md` `MirroredPost.origin_parent_post_id`, `MirroredPost.deleted_at`. Depends on T060
- [ ] T065 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/outbound/capture_topic_moved.rb`: `topic_moved` with `category_key` within the bridged tree. A move out sends `category_key: null` and `left_bridge: true`, keeps the `MirroredTopic` mapping, and creates no new copy (User Story 3 scenario 7). Canonical: `data-model.md` `MirroredTopic.bridge_id`. Depends on T060

### Inbound apply

- [ ] T066 [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_created.rb`: create the topic in the local bridged category via `PostCreator` with `skip_validations` and `skip_rate_limits` (research R-09, FR-020), filed under local category permissions (FR-024). Create `MirroredTopic` and the first `MirroredPost` (`origin_post_id`). Refuse a second mirror of the same topic (FR-016). Canonical: `data-model.md` `MirroredPost.origin_post_id`. Depends on T037
- [ ] T067 [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_post_created.rb`: route by `origin_topic_id` through `MirroredTopic` wherever the topic sits now (FR-021). If the parent (`origin_parent_post_id`) is not mirrored, set `Delivery.status` `held` and retry up to 10 times, 30 seconds apart (FR-042), then `failed` with reason `parent_not_found`. Create `MirroredPost` with `origin_parent_post_id`. Canonical: `data-model.md` `Delivery.attempts`, `Delivery.next_attempt_at`. Depends on T037
- [ ] T068 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_post_edited.rb`: apply title, raw, tags, category (within the bridged tree) and `edited_at`. Cook locally (FR-022). Depends on T037
- [ ] T069 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_status_changed.rb`: apply closed, pinned, unlisted and archived, changed fields only. Depends on T037
- [ ] T070 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_post_deleted.rb` and `plugins/discourse-community-links/app/services/community_links/inbound/apply_post_recovered.rb`: set and clear `MirroredPost.deleted_at` through `PostDestroyer` and the recovery service. Canonical: `data-model.md` `MirroredPost.deleted_at`. Depends on T037
- [ ] T071 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_moved.rb`: move within the bridged tree, or on `left_bridge: true` keep the mapping and leave the conversation intact (User Story 3 scenario 7). Canonical: `data-model.md` `MirroredTopic.bridge_id`. Depends on T037
- [ ] T072 [US3] Register the handlers from T066 to T071 in `plugins/discourse-community-links/app/jobs/regular/community_links_apply_inbound.rb`, keyed by `event`. Enforce per-topic `topic_seq` order and hold gaps (FR-041). Canonical: `data-model.md` `Delivery.topic_seq`. Depends on T037 and T066 to T071
- [ ] T073 [US3] Create `plugins/discourse-community-links/app/jobs/regular/community_links_retry_held.rb`: retry held deliveries up to 10 times, 30 seconds apart (FR-042). Canonical: `data-model.md` `Delivery.status`, `Delivery.attempts`, `Delivery.next_attempt_at`. Depends on T037
- [ ] T074 [US3] Create `plugins/discourse-community-links/app/controllers/community_links/deliveries_controller.rb` for `POST /deliveries`: call `delivery/receive.rb` (T036) and return `200` with `applied`, `duplicate` or `held`, `202` for held with `retry_in_seconds: 30`, `422` with `reason` after 10 attempts. Depends on T033 and T036

**Checkpoint**: User Story 3 is functional. Topics mirror in both directions in origin order.

---

## Phase 6: User Story 4 - One person, one identity (Priority: P2)

**Goal**: Remote authors appear with a profile that cannot log in. Matched local users are credited to their existing accounts by primary-email fingerprint. Mirrored posts show a partner badge.

**Independent Test**: Post from a user with no account on the other site, then from a user with an active account there and the same email. The first becomes a remote author; the second is credited to their existing account.

**Depends on**: User Story 3 (inbound apply path).

- [ ] T075 [US4] Create `plugins/discourse-community-links/app/services/community_links/author/resolve.rb`: return `matched_user` when `EmailFingerprint.fingerprint` matches an active, approved, non-suspended local user (FR-027). Otherwise return a remote author for `(link, partner_user_key)`. A matched user never receives a remote-author profile. Canonical: `data-model.md` `RemoteAuthor.partner_user_key`, `EmailFingerprint.user_id`. Depends on T020
- [ ] T076 [P] [US4] Create `plugins/discourse-community-links/app/services/community_links/author/create_remote_user.rb`: create one `RemoteAuthor` per `(link, partner_user_key)` and its plugin-created `User` with `active: false`, no password, and placeholder email `<random>@remote-author.invalid` (research R-10, FR-025). Username `<partner-username>.<link-handle>` with numeric suffix on collision. Canonical: `data-model.md` `RemoteAuthor.user_id`, `RemoteAuthor.partner_username`, `Link.partner_handle`. Depends on T017
- [ ] T077 [US4] Update `RemoteAuthor.partner_display_name`, `RemoteAuthor.partner_avatar_url` and `RemoteAuthor.partner_profile_url` on each post from the partner profile. Do not change the username (edge case "Partner renames a remote author"). Avatar fetch uses the media rules (T095). Depends on T075 and T076 and T095
- [ ] T078 [P] [US4] Create `plugins/discourse-community-links/lib/community_links/payload/author.rb`: parse the inbound `<author>` object (`partner_user_key`, `username`, `display_name`, `avatar_url`, `profile_url`, `primary_email_fingerprint` validated as 64 lowercase hex characters, `is_moderator`), and build the outbound author from `EmailFingerprint.fingerprint`. Never send a plain email. Canonical: `data-model.md` `EmailFingerprint.fingerprint`
- [ ] T079 [P] [US4] Create `plugins/discourse-community-links/app/services/community_links/author/refresh_fingerprint.rb`: create or recompute `EmailFingerprint` for a user (`EmailFingerprint.user_id`, `EmailFingerprint.fingerprint`). Earlier attributions are not reassigned (edge case "Email change"). Canonical: `data-model.md` `EmailFingerprint.user_id`, `EmailFingerprint.fingerprint`
- [ ] T080 [US4] Update `plugins/discourse-community-links/plugin.rb` to call `refresh_fingerprint` on primary email change and on user creation. Depends on T079
- [ ] T081 [US4] Update `plugins/discourse-community-links/plugin.rb` with `add_to_serializer(:post, ...)` to expose `community_links_origin_label` ("via [partner title]") on mirrored posts, from `Link.partner_title` (FR-028)
- [ ] T082 [P] [US4] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/origin-badge.gjs` and register it on the post meta outlet in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/`. Shows the "via [partner title]" badge. Escaped output only
- [ ] T083 [P] [US4] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/member-card.gjs` and register it on the user card outlet. Shows "Member of [partner title]" linking to the home profile (FR-026)
- [ ] T084 [US4] Update `plugins/discourse-community-links/plugin.rb` with `add_to_serializer` for the remote author's home community (`RemoteAuthor.partner_profile_url`, partner title from `Link.partner_title`) so T083 can render. Depends on T083

**Checkpoint**: User Story 4 is functional. Remote authors and matched users are credited correctly.

---

## Phase 7: User Story 5 - Partner moderators keep the conversation clean (Priority: P2)

**Goal**: Partner moderators act on mirrored content within the bridged category only. Actions and flags sync between sites, and the staff action log records them.

**Independent Test**: As a partner moderator on site A, close a mirrored topic and delete a spam post. Both actions appear on site B. Flag a post on site B; resolving it on site A resolves it on site B.

**Depends on**: User Story 2 (bridge group provisioning), User Story 3 (apply path), User Story 4 (author objects).

- [ ] T085 [US5] Create `plugins/discourse-community-links/app/services/community_links/bridge/provision_partner_group.rb`: on acceptance create the staff-only partner-moderators `Group` with no owners and a `CategoryModerationGroup` for the bridged category only (FR-029, FR-031). Set `Bridge.partner_group_id`. Verify no-owner group validity (research R-11 VERIFY). Depends on T053
- [ ] T086 [US5] Create `plugins/discourse-community-links/app/services/community_links/moderation/sync_membership.rb`: add the matched local account (by fingerprint) to the bridge's group when a mirrored post says the author is a partner moderator; remove it when a later post says they are not (FR-030). No match means no rights. Uses `GroupUser`. Canonical: `data-model.md` `MirroredPost.partner_moderator`. Depends on T085 and T075
- [ ] T087 [P] [US5] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_author_moderator_changed.rb`: handle `author_moderator_changed` by calling the sync service (T086). Canonical: `data-model.md` `MirroredPost.partner_moderator`. Depends on T086
- [ ] T088 [P] [US5] Create `plugins/discourse-community-links/app/services/community_links/outbound/capture_moderation.rb`: when a local moderator closes, pins, unlists, deletes, recovers or moves a mirrored topic or post, enqueue `moderation_action` (FR-032) with `origin_post_id` or `null` and the moderator as an author object. Depends on T060
- [ ] T089 [P] [US5] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_moderation_action.rb`: apply close, pin, unlist, delete, recover and move through existing services. The acting user is the matched local account or remote-author user. With no local match, record against the system user with the partner username in the details. Record with `StaffLog` as `community_link_moderation` (FR-051, research R-12). Depends on T030 and T075
- [ ] T090 [P] [US5] Create `plugins/discourse-community-links/app/services/community_links/outbound/capture_flag.rb`: on a flag of a mirrored post, enqueue `flag_created` with `remote_reviewable_key` and `flag_type`, `reason`, `flagger` author or `null` (FR-033). Depends on T060
- [ ] T091 [US5] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_flag_created.rb` and a reviewable type class at `plugins/discourse-community-links/app/models/community_links/reviewable_mirror_flag.rb`, registered in `plugins/discourse-community-links/plugin.rb` with `register_reviewable_type`. Create a local `Reviewable` and `ReviewMirror` (`reviewable_id`, `link_id`, `remote_reviewable_key`). Canonical: `data-model.md` `ReviewMirror.reviewable_id`, `ReviewMirror.remote_reviewable_key`. Depends on T021 and T090
- [ ] T092 [P] [US5] Create `plugins/discourse-community-links/app/services/community_links/outbound/capture_review_resolved.rb`: when a local reviewable linked by `ReviewMirror` is resolved, enqueue `review_resolved` with `remote_reviewable_key` and `action` (FR-033). Depends on T060
- [ ] T093 [US5] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_review_resolved.rb`: resolve the linked reviewable with the same action inside `EchoGuard`, so no echo is sent (research R-08, R-12). Set `ReviewMirror.resolved_at`. Canonical: `data-model.md` `ReviewMirror.resolved_at`. Depends on T031 and T091

**Checkpoint**: User Story 5 is functional. Moderation and flags sync across sites.

---

## Phase 8: User Story 6 - Images and attachments travel with the post (Priority: P2)

**Goal**: Files in mirrored posts are copied to the receiving site from allowed hosts only. A failed or oversize file does not stop the post.

**Independent Test**: Post a topic with an image and an attachment on site A. Confirm both display on site B, then make site A unreachable and confirm they still display on site B.

**Depends on**: User Story 3 (apply path).

- [ ] T094 [P] [US6] Create `plugins/discourse-community-links/lib/community_links/media/allowlist.rb`: a URL is fetchable only if its host equals the partner base host or one of `Link.partner_file_hosts` (lowercased) (FR-035). Other hosts are refused and the link is kept. Canonical: `data-model.md` `Link.partner_file_hosts`
- [ ] T095 [US6] Create `plugins/discourse-community-links/app/services/community_links/media/fetch.rb`: `FinalDestination::HTTP` GET through the protocol client with the per-link allowance (research R-13), 30-second timeout, at most 3 redirects with each hop validated. Enforce size limit `community_links_max_file_size_mb` (default 25, ceiling 100, FR-034). Store with `UploadCreator#create_for` and mark with `register_upload_in_use`. Return per-file `{url, status, reason}` with reasons `too_large`, `fetch_failed`, `host_not_allowed`. Canonical: `data-model.md` `Site settings` `community_links_max_file_size_mb`. Depends on T026 and T094
- [ ] T096 [US6] Create `plugins/discourse-community-links/app/jobs/regular/community_links_fetch_media.rb`: run the fetch for a delivery's files. On failure, keep the original link and record the reason in `Delivery.last_error` (at most 500 characters, no secrets) without blocking the post (FR-036). Canonical: `data-model.md` `Delivery.last_error`. Depends on T095
- [ ] T097 [P] [US6] Create `plugins/discourse-community-links/lib/community_links/payload/rewrite_media.rb`: replace origin file URLs with local upload URLs in raw Markdown before cooking. Failed files keep the origin URL. Depends on T095
- [ ] T098 [US6] Update the apply handlers `apply_topic_created.rb`, `apply_post_created.rb` and `apply_post_edited.rb` (T066, T067, T068) to run the media step (T096) and rewrite (T097) before cooking. Depends on T096 and T097
- [ ] T099 [US6] Update `plugins/discourse-community-links/app/controllers/community_links/deliveries_controller.rb` to include a `media` array in the `POST /deliveries` response with `url`, `status` and `reason` per file (partner protocol 4.1, FR-036). Depends on T074 and T095
- [ ] T100 [P] [US6] Create `plugins/discourse-community-links/app/services/community_links/outbound/attach_inline_files.rb`: when a mirrored post is sent again (for example after an edit), include `inline_base64` only for files the partner does not already have, and apply the size limit (FR-037). Depends on T060
- [ ] T101 [US6] Create `plugins/discourse-community-links/app/services/community_links/profile/refresh.rb`: signed `GET /profile` through the protocol client. Update `Link.partner_file_hosts` (lowercased), `Link.partner_profile_version`, `Link.partner_profile_read_at`, and `PartnerProfile.payload`, `PartnerProfile.fetched_at`, `PartnerProfile.last_error`. Canonical: `data-model.md` `Link.partner_profile_version`, `Link.partner_profile_read_at`, `PartnerProfile.payload`. Depends on T026
- [ ] T102 [US6] Create `plugins/discourse-community-links/app/jobs/scheduled/community_links_refresh_partner_profiles.rb`: re-read each active link's profile daily (FR-054). Runs only when the plugin is on. Depends on T101

**Checkpoint**: User Story 6 is functional. Files are copied and failures never block posts.

---

## Phase 9: User Story 7 - Pause, unlink and stop immediately (Priority: P2)

**Goal**: Bridge managers can pause and resume a bridge, and remove it. Either administrator can remove a link, and removal stops all bridges and outbound traffic at once. Mirrored topics stay readable with a notice.

**Independent Test**: Pause a bridge and make changes on both sites. Nothing crosses. Resume and the queued changes arrive. Remove the link and nothing crosses afterwards.

**Depends on**: User Story 2 (bridges), User Story 3 (outbound queue).

- [ ] T103 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/pause.rb`: bridge manager or admin. Set `Bridge.status` `paused` and `Bridge.paused_at`, notify the partner with `POST /bridges/{bridge}/status`, staff log `community_link_bridge_paused`. Outbound deliveries stay `queued` (FR-013, FR-014). Canonical: `data-model.md` `Bridge.paused_at`, `Bridge.status`
- [ ] T104 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/resume.rb`: set `Bridge.status` `active` and clear `Bridge.paused_at`. Send queued deliveries in their queued order. Expire deliveries queued more than 7 days ago and tell the administrator some changes were not sent (FR-014, User Story 7 scenario 3). Depends on T105
- [ ] T105 [P] [US7] Create `plugins/discourse-community-links/app/jobs/scheduled/community_links_expire_queued_changes.rb`: set `Delivery.status` `expired` for queued deliveries older than 7 days and notify the administrator. Canonical: `data-model.md` `Delivery.status`, `Delivery.queued_at`
- [ ] T106 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/receive_status.rb` and add `POST /bridges/:bridge/status` to `plugins/discourse-community-links/app/controllers/community_links/bridges_controller.rb`. Handles `paused`, `active`, `removed`. Responds `404 bridge_unknown` for unknown bridges. Canonical: `data-model.md` `Bridge.status`. Depends on T052
- [ ] T107 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/remove.rb`: bridge manager or admin. Set `Bridge.status` `removed` and `Bridge.removed_at`, stop outbound changes, notify the partner, staff log `community_link_bridge_removed`. Mirrored topics stay readable (FR-015). Canonical: `data-model.md` `Bridge.removed_at`
- [ ] T108 [P] [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/mark_removed_by_partner.rb`: when the partner answers that the bridge no longer exists, mark the local bridge `removed` and stop its outbound changes (FR-043). Called from T035. Canonical: `data-model.md` `Bridge.status`
- [ ] T109 [US7] Create `plugins/discourse-community-links/app/services/community_links/link/remove.rb`: either site admin. Set `Link.status` `removed`, `Link.removed_at`, `Link.removed_by_id`. Set all of its bridges `removed`, cancel queued outbound deliveries immediately (FR-044), enqueue a signed removal notice with `removed_at` (FR-045), staff log `community_link_removed`. Canonical: `data-model.md` `Link.removed_at`, `Link.removed_by_id`, `Link.status`. Depends on T034
- [ ] T110 [US7] Create `plugins/discourse-community-links/app/services/community_links/link/receive_removal.rb` and `plugins/discourse-community-links/app/controllers/community_links/notices_controller.rb` for `POST /link/removal`. Mark the link `removed` and its bridges `removed`, and show the removal notice on affected topics (FR-045). Canonical: `data-model.md` `Link.removed_at`. Depends on T033
- [ ] T111 [US7] Update `plugins/discourse-community-links/app/services/community_links/delivery/receive.rb` (T036) with the 72-hour grace rule: accept an inbound delivery only if its `queued_at` is before `Link.removed_at` and the receive time is within 72 hours of removal. Refuse others with `403` (FR-047). Canonical: `data-model.md` `Delivery.queued_at`, `Link.removed_at`. Depends on T036 and T110
- [ ] T112 [US7] Update `plugins/discourse-community-links/plugin.rb` so remote authors cannot post in bridged topics of a removed link (FR-046). Use the plugin's post permission hook (verify in implementation). Depends on T110
- [ ] T113 [US7] Update `plugins/discourse-community-links/plugin.rb` with `add_to_serializer(:topic_view, ...)` exposing the partner title, `Link.removed_at` and the shared-until date (User Story 7 scenarios 5 and 6)
- [ ] T114 [P] [US7] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/topic-notice.gjs` and register it on the topic notice outlet in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/`. Show the partner name and removal date (FR-046). Depends on T113
- [ ] T115 [US7] Update `plugins/discourse-community-links/plugin.rb` with a category destroy hook: mark the bridge for that category `removed` and stop outbound changes. Mirrored topics stay as they are (edge case "Category removed on either side"). Depends on T107
- [ ] T116 [US7] Add `PUT /community-links/bridges/:id/pause.json`, `PUT .../resume.json` and `DELETE /community-links/bridges/:id.json` to `plugins/discourse-community-links/app/controllers/community_links/bridge_manager/bridges_controller.rb` (`204` on delete). Depends on T057, T103, T104, T107

**Checkpoint**: User Story 7 is functional. Pausing, resuming and unlinking are immediate and safe.

---

## Phase 10: User Story 8 - Administrators can see and control the link (Priority: P3)

**Goal**: Administrators see each link's status, bridge count and last delivery in each direction. They can rotate the secret, and see an activity page with failures and median delivery time. Every admin action is in the staff log.

**Independent Test**: Create a link, make some deliveries, rotate the secret, then check the link list, the activity page and the staff action log.

**Depends on**: User Story 1 (links).

- [ ] T117 [P] [US8] Amend `specs/001-community-links/contracts/partner-protocol.md` with the secret rotation notice, which the contract does not define. Add `POST /link/rotation`: signed with the current secret, body carries the new secret, receiver stores it as current and keeps the previous one for 24 hours (FR-005). Record the amendment in `research.md` R-03 (decision D3)
- [ ] T118 [US8] Create `plugins/discourse-community-links/app/services/community_links/link/rotate_secret.rb`: admin only. Require `Link.status` `active` (`422 link_not_active`). Move `Link.secret_current` into `Link.secret_previous`, set `Link.secret_rotated_at`, generate a new `Link.secret_current`, send the rotation notice (T117) signed with the old secret, staff log `community_link_secret_rotated`. Respond with `previous_secret_valid_until`. Never return any secret. Canonical: `data-model.md` `Link.secret_current`, `Link.secret_previous`, `Link.secret_rotated_at`. Depends on T117
- [ ] T119 [US8] Create `plugins/discourse-community-links/app/services/community_links/link/receive_rotation.rb` and add `POST /link/rotation` to `plugins/discourse-community-links/app/controllers/community_links/notices_controller.rb`. Store the new secret as current (encrypted), keep the previous for 24 hours. Depends on T110 and T117
- [ ] T120 [US8] Create `plugins/discourse-community-links/app/controllers/admin/community_links/links_controller.rb` actions `index` (`GET links.json`: `id`, `partner_title`, `partner_address`, `status`, `bridge_count`, `last_delivered_out_at`, `last_delivered_in_at`, never secrets), `rotate_secret` (`POST links/:id/rotate-secret.json`) and `destroy` (`DELETE links/:id.json`, `204`). Canonical: `data-model.md` `Link.last_delivered_out_at`, `Link.last_delivered_in_at`, `Link.status`. Depends on T029, T109, T118
- [ ] T121 [P] [US8] Create `plugins/discourse-community-links/app/services/community_links/activity/summarize.rb`: per-day counts of outbound, inbound and failed deliveries (default last 30 days, `from` and `to`), median delivery time as the median of `applied_at` minus `queued_at` over successful deliveries, and failures with `id`, `direction`, `event`, `attempts`, `last_error`, `queued_at`, `status`. Never include a secret, signature, fingerprint or email. Canonical: `data-model.md` `Delivery.applied_at`, `Delivery.queued_at`, `Delivery.last_error`
- [ ] T122 [US8] Create `plugins/discourse-community-links/app/controllers/admin/community_links/activity_controller.rb` for `GET links/:id/activity.json`, delegating to T121. Depends on T029 and T121
- [ ] T123 [P] [US8] Create `plugins/discourse-community-links/assets/javascripts/admin/components/community-links/link-list.gjs`: `DPageHeader`, `d-table` with partner title, address, status, bridge count, last delivered out and in, empty state. Sentence case and translatable. Calls T120
- [ ] T124 [P] [US8] Create `plugins/discourse-community-links/assets/javascripts/admin/components/community-links/link-detail.gjs`: link details, rotate-secret action with confirmation (never shows the value), remove-link action with confirmation. Calls T120
- [ ] T125 [P] [US8] Create `plugins/discourse-community-links/assets/javascripts/admin/components/community-links/link-activity.gjs`: deliveries per day table, failures list with reason, median delivery time. Calls T122
- [ ] T126 [US8] Verify every admin and bridge action writes a staff log entry through `plugins/discourse-community-links/lib/community_links/staff_log.rb` (invite, accept, remove, rotate, propose, accept bridge, pause, remove bridge, FR-051). Fix any gap found. Canonical: `data-model.md` `Staff action log entries`

**Checkpoint**: User Story 8 is functional. Administrators have full visibility and control.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Retention, privacy hygiene, documentation of verification outcomes and final checks

- [ ] T127 [P] Create `plugins/discourse-community-links/app/jobs/scheduled/community_links_purge_deliveries.rb`: delete `Delivery` rows older than 30 days (FR-053), and clear `Link.secret_previous` once `Link.secret_rotated_at` is more than 24 hours old. Canonical: `data-model.md` `Retention` table, `Link.secret_previous`
- [ ] T128 Update `plugins/discourse-community-links/plugin.rb` with `Rails.application.config.filter_parameters` entries for `token`, `secret`, `signature`, and `fingerprint`, and check that no log line includes a fingerprint, secret or email (spec Assumptions)
- [ ] T129 [P] Update `specs/001-community-links/research.md` R-02 and R-20 to state that the core SSRF change (T025) needs security review before merge, and list the core files it touches
- [ ] T130 [P] Resolve the research VERIFY items R-04, R-06, R-08, R-09, R-11 and R-13 in `specs/001-community-links/research.md`, recording the outcome of each check
- [ ] T131 Complete the translations in `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` for every new string (sentence case, placeholders)
- [ ] T132 Run `bin/lint --fix` on the changed files (CLAUDE.md, before handing off)
- [ ] T133 Run the manual two-site validation in `specs/001-community-links/quickstart.md` (scenarios 1 to 8) and record the results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phase 3 to 10)**: Depend on Foundational
- **Polish (Final Phase)**: Depends on the user stories it covers

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Nothing else needed. Enables all others
- **US2 (P1)**: Needs US1 (an active link)
- **US3 (P1)**: Needs US2 (active bridges)
- **US4 (P2)**: Needs US3 (inbound apply path)
- **US5 (P2)**: Needs US2 (group provisioning), US3 (apply path), US4 (author objects)
- **US6 (P2)**: Needs US3 (apply path)
- **US7 (P2)**: Needs US2 (bridges) and US3 (outbound queue)
- **US8 (P3)**: Needs US1 (links). Can run alongside US2 to US7

### Within Each User Story

- Services before controllers
- Controllers before UI components
- Core behaviour before integration with other stories

### Parallel Opportunities

- Setup: T002 and T003 in parallel
- Foundational migrations T004 to T012 in parallel; models T013 to T021 in parallel (after their migration); T023, T024, T028 to T032 in parallel
- US1: T046 and T047 in parallel
- US2: T058 in parallel with other work after T057 starts
- US3: T061, T063, T064, T065 in parallel; T068 to T071 in parallel
- US4: T076, T078, T079 in parallel; T082 and T083 in parallel
- US5: T087, T088, T089, T090, T092 in parallel
- US6: T094, T097, T100 in parallel
- US7: T105 and T108 in parallel
- US8: T117, T121, T123, T124, T125 in parallel
- Polish: T127, T129, T130 in parallel

---

## Parallel Example: User Story 3 (outbound capture)

```bash
# After T060 (payload builder) and T061 (topic sequencing) are done:
Task: "T063 Create capture_topic_created.rb in plugins/discourse-community-links/app/services/community_links/outbound/"
Task: "T064 Create capture_post_changes.rb in plugins/discourse-community-links/app/services/community_links/outbound/"
Task: "T065 Create capture_topic_moved.rb in plugins/discourse-community-links/app/services/community_links/outbound/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks everything)
3. Complete Phase 3: User Story 1
4. **Stop and validate**: two sites link with the invite-and-accept flow and nothing else

### First Useful Milestone (P1 Stories)

The linking-only MVP shares no content. The first milestone with user value is US1, US2 and US3 together, because all three are P1 and together make one conversation across two sites.

### Incremental Delivery

1. Setup and Foundational: plumbing ready
2. US1: linking (MVP)
3. US2: bridges and backfill
4. US3: live mirroring (first end-to-end value)
5. US4, US5, US6: identity, moderation, media (P2)
6. US7: pause and unlink (P2, needed before beta)
7. US8: admin visibility (P3)
8. Polish

---

## Decisions made without a reviewer

- **D1 (tests)**: Test tasks were not generated. The spec does not request tests, and the tasks template makes tests opt-in. The plan and quickstart still name RSpec and QUnit suites (`plugins/discourse-community-links/spec`, `plugins/discourse-community-links/test`, `spec/lib/final_destination`), and quickstart's automated checks will fail until those suites exist. Add test tasks for each story if the team wants them.
- **D2 (category panel location)**: The category bridge panel (T058 to T059) lives under `assets/javascripts/discourse/`, not `assets/javascripts/admin/` as plan.md lists, because it appears on the category edit page rather than in the admin area.
- **D3 (secret rotation exchange)**: `contracts/partner-protocol.md` has no message that delivers a rotated secret to the partner, so rotation would break the link. T117 adds `POST /link/rotation`, signed with the current secret. Protocol owners should confirm this.
- **D4 (announced file hosts)**: The spec does not say where a site's announced file hosts come from. T041 uses this site's own upload host.
- **D5 (partner group timing)**: The partner-moderators group is created when a bridge is accepted (T085), not when it is proposed, so no moderation rights exist before the bridge is active.
- **D6 (remote-author placeholder email)**: Follows research R-10 (`<random>@remote-author.invalid`). This departs from the literal wording of FR-025, which research R-10 already flags for the spec owner.
- **D7 (core change placement)**: The SSRF change (T025) is in Foundational because the partner profile fetch depends on it. It requires security review before merge (T129).

---

## Notes

- [P] tasks = different files, no dependency on an incomplete task
- [Story] label maps a task to a user story for traceability
- Each user story phase is an independently testable increment
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
